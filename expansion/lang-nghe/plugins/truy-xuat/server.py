# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Truy xuất nguồn gốc: what was done to each lot, shown to whoever buys it.

* A product holds what Circular 02/2024/TT-BKHCN asks for (name, picture, producer, address, place code, standards)
  and the stages its lots go through. A lot is one batch of it.
* The diary of a lot only grows: each line is hashed together with the one before it, and the tables refuse changes.
  A mistake is corrected by another line. A line may carry a device's readings, read from the Cảm biến plugin and kept
  here, because that plugin deletes its readings after some weeks.
* A lot opens to the public only through the flow step `cong_bo_lo`, so only after its dossier was approved, and only
  with everything the circular and the product ask for. The step `kiem_lo` checks the same before anybody is asked, and
  names the version it saw; given that version, `cong_bo_lo` refuses a lot that changed while people were deciding.
  What buyers see of the product is frozen when the lot is published.
* Publishing gives the lot a seal, twelve characters of a hash over that product and the diary so far. It is printed on
  the label; the public page works it out again from what is stored. Rewriting the database, triggers and hashes
  included, changes the seal on the page but not on labels already on the shelf.
* Buyers open /cong/lo.html by QR code, may report a problem (event `phan_anh_san_pham`), and see a warning on a lot
  that was recalled (event `thu_hoi_lo`). Scans are counted by day; nothing about the person scanning is kept.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import importlib.util
import json
import re
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "lib"))

from desktiny_plugin import PluginError  # noqa: E402
from mo_rong import (  # noqa: E402
    App,
    HttpError,
    Response,
    Settings,
    Store,
    Window,
    assignment,
    qr,
    require_listed,
    save_assignment,
)
from mo_rong.cong import ALPHABET, Challenge, phone, short_code  # noqa: E402

_spec = importlib.util.spec_from_file_location("truy_xuat_gs1", HERE / "gs1.py")
gs1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gs1)

VN = timezone(timedelta(hours=7))
SCHEMA = """
PRAGMA secure_delete = ON;
CREATE TABLE IF NOT EXISTS products (
  id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, data TEXT NOT NULL, image BLOB, image_type TEXT, updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lots (
  code TEXT PRIMARY KEY, product INTEGER NOT NULL REFERENCES products(id), quantity TEXT NOT NULL DEFAULT '', expires TEXT NOT NULL DEFAULT '',
  serial TEXT NOT NULL DEFAULT '', state TEXT NOT NULL DEFAULT 'draft', created_by TEXT NOT NULL, created_at TEXT NOT NULL,
  published_at TEXT, published_seq INTEGER, snapshot TEXT, image BLOB, image_type TEXT, case_id TEXT, recalled_at TEXT, reason TEXT
);
CREATE TABLE IF NOT EXISTS entries (
  lot TEXT NOT NULL REFERENCES lots(code), seq INTEGER NOT NULL, stage TEXT NOT NULL, kind TEXT NOT NULL, at TEXT NOT NULL,
  place TEXT NOT NULL, place_code TEXT NOT NULL, note TEXT NOT NULL, sensor TEXT NOT NULL, by_id TEXT NOT NULL, by_name TEXT NOT NULL,
  created_at TEXT NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL, PRIMARY KEY (lot, seq)
);
CREATE TRIGGER IF NOT EXISTS entries_fixed BEFORE UPDATE ON entries BEGIN SELECT RAISE(ABORT, 'nhật ký chỉ thêm, không sửa'); END;
CREATE TRIGGER IF NOT EXISTS entries_kept BEFORE DELETE ON entries BEGIN SELECT RAISE(ABORT, 'nhật ký chỉ thêm, không xoá'); END;
CREATE TABLE IF NOT EXISTS scans (lot TEXT NOT NULL, day TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (lot, day));
CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY, lot TEXT NOT NULL, content TEXT NOT NULL, phone TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, type TEXT NOT NULL, data TEXT NOT NULL);
"""
DEFAULTS = {"ten_don_vi": "Hợp tác xã làng nghề", "dia_chi_cong": "", "so_ngay_luu": 90}
KINDS = {"nguyen_lieu": "Nguyên liệu", "san_xuat": "Sản xuất", "kiem_tra": "Kiểm tra", "dong_goi": "Đóng gói", "giao_hang": "Giao hàng"}
STATES = {"draft": "Đang sản xuất", "published": "Đã công bố", "recalled": "Đã thu hồi"}
TEXTS = {"name": 160, "brand": 80, "producer": 160, "address": 240, "place_code": 40, "standards": 300, "gtin": 14, "story": 2000}
CODE = re.compile(r"^[A-Z0-9]{2,8}$")
SEAL = 12  # characters, about 59 bits: rewriting a lot until the seal comes out the same is out of reach
IMAGES = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG": "image/png", b"RIFF": "image/webp"}
MAX_IMAGE = 600_000
CURVE = 60  # points of a device's curve kept in the diary
SAME = 0.004  # two curves closer than this share of their range are one recording used twice


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


FIELDS = ("lot", "seq", "stage", "kind", "at", "place", "place_code", "note", "sensor", "by_id", "by_name", "created_at", "prev")


def entry_hash(entry: dict) -> str:
    return digest({key: entry[key] for key in FIELDS})


def broken_at(entries: list[dict]) -> int | None:
    """The first line whose number, link or hash does not hold; None when the chain is whole."""
    prev = ""
    for seq, entry in enumerate(entries, 1):
        if entry["seq"] != seq or entry["prev"] != prev or entry["hash"] != entry_hash(entry):
            return seq
        prev = entry["hash"]
    return None


def resample(values: list[float], points: int = CURVE) -> list[float]:
    """At most `points` values spread evenly over the curve, its highest one kept."""
    if len(values) <= points:
        return [round(v, 2) for v in values]
    size = len(values) / points
    parts = [values[int(i * size) : max(int(i * size) + 1, int((i + 1) * size))] for i in range(points)]
    peak = max(values)
    return [round(peak if peak in part else sum(part) / len(part), 2) for part in parts]


def same_curve(a: list[float], b: list[float]) -> bool:
    """Two firings never follow each other to a few thousandths of their range, point by point."""
    if len(a) != len(b) or len(a) < 20:
        return False
    span = max(a) - min(a)
    return span > 0 and sum(abs(x - y) for x, y in zip(a, b, strict=True)) / len(a) < SAME * span


def build(settings: Settings | None = None, store: Store | None = None, now=lambda: datetime.now(VN), fetch=None) -> App:
    app = App("truy-xuat", HERE, settings)
    db = store or Store(app.settings.data_dir / "truy-xuat.sqlite3", SCHEMA)
    app.store = db
    challenge, views, pictures, reports = Challenge(), Window(120, 600), Window(240, 600), Window(5, 3600)

    def config() -> dict:
        return app.org_settings(DEFAULTS)

    def stamp() -> str:
        return now().isoformat(timespec="seconds")

    def base() -> str:
        url = str(config()["dia_chi_cong"]).strip().rstrip("/")
        return url if re.match(r"^https?://[^/\s]+", url) else ""

    def moment(value) -> str:
        try:
            at = datetime.fromisoformat(str(value))
        except ValueError:
            raise HttpError(422, "Thời điểm chưa đúng dạng ngày giờ.") from None
        at = at if at.tzinfo else at.replace(tzinfo=VN)
        if at > now() + timedelta(minutes=5):
            raise HttpError(422, "Thời điểm ở tương lai: chỉ ghi việc đã làm.")
        return at.astimezone(VN).isoformat(timespec="seconds")

    # ---- Events to Desktiny, kept until delivered -------------------------------------------------

    def queue(kind: str, data: dict, key: str):
        db.run("INSERT OR IGNORE INTO outbox (key, type, data) VALUES (?, ?, ?)", key, kind, json.dumps(data, ensure_ascii=False))

    def flush():
        if not app.settings.token:
            return
        for row in db.all("SELECT * FROM outbox ORDER BY id LIMIT 100"):
            try:
                app.desktiny.send_event(row["type"], json.loads(row["data"]), key=row["key"])
            except (PluginError, OSError):
                return  # kept; tried again within a minute
            db.run("DELETE FROM outbox WHERE id = ?", row["id"])

    def erase():
        # Asked directly: when Desktiny does not answer, nothing may be erased by a default.
        days = app.desktiny.settings().get("so_ngay_luu")
        days = int(DEFAULTS["so_ngay_luu"] if days in (None, "") else days)
        if days > 0:
            db.run("DELETE FROM reports WHERE at < ?", (now() - timedelta(days=days)).isoformat(timespec="seconds"))

    # ---- Reading ----------------------------------------------------------------------------------

    def product_of(row: dict) -> dict:
        return {**json.loads(row["data"]), "id": row["id"], "code": row["code"], "has_image": bool(row["has_image"])}

    def products() -> list[dict]:
        return [product_of(r) for r in db.all("SELECT id, code, data, image IS NOT NULL AS has_image FROM products ORDER BY code")]

    def product(product_id: int) -> dict:
        row = db.one("SELECT id, code, data, image IS NOT NULL AS has_image FROM products WHERE id = ?", product_id)
        if not row:
            raise HttpError(404, "Không có sản phẩm này.", "not_found")
        return product_of(row)

    def find(code) -> dict:
        row = db.one("SELECT code, product, quantity, expires, serial, state, created_by, created_at, published_at, published_seq, snapshot, "
                     "case_id, recalled_at, reason FROM lots WHERE code = ?", str(code or "").strip().upper())  # fmt: skip
        if not row:
            raise HttpError(404, "Không có lô hàng mang mã này.", "not_found")
        return row

    def diary(code: str) -> list[dict]:
        return [{**e, "sensor": json.loads(e["sensor"])} for e in db.all("SELECT * FROM entries WHERE lot = ? ORDER BY seq", code)]

    def missing(lot: dict, item: dict, entries: list[dict]) -> list[str]:
        """What keeps the lot from being published: Circular 02/2024/TT-BKHCN, article 6(3), then the product's own stages."""
        need = {"name": "Tên sản phẩm", "producer": "Tên đơn vị sản xuất", "address": "Địa chỉ đơn vị sản xuất",
                "standards": "Tiêu chuẩn áp dụng"}  # fmt: skip
        gaps = [f"{label} (khai ở sản phẩm)" for key, label in need.items() if not item[key]]
        if not item["has_image"]:
            gaps.insert(1, "Hình ảnh sản phẩm (khai ở sản phẩm)")
        if any(not e["place_code"] for e in entries):
            gaps.append("Mã địa điểm của từng công đoạn (khai ở sản phẩm hoặc ở dòng nhật ký)")
        done = {e["stage"] for e in entries}
        measured = {e["stage"] for e in entries if e["sensor"]}
        for stage in item["stages"]:
            if stage["required"] and stage["name"] not in done:
                gaps.append(f"Công đoạn “{stage['name']}” chưa ghi")
            elif stage["sensor"] and stage["name"] in done - measured:
                gaps.append(f"Công đoạn “{stage['name']}” chưa có số đo cảm biến")
        if not entries:
            gaps.append("Nhật ký chưa có dòng nào")
        if broken_at(entries):
            gaps.append(f"Chuỗi nhật ký không khớp từ dòng {broken_at(entries)}: có dòng đã bị sửa ngoài phần mềm")
        return gaps

    def frozen(item: dict, lot: dict, image: bytes | None) -> dict:
        """The product and lot as buyers will see them from now on."""
        return {key: item[key] for key in TEXTS} | {"quantity": lot["quantity"], "expires": lot["expires"], "serial": lot["serial"],
                                                    "image": hashlib.sha256(image or b"").hexdigest()}  # fmt: skip

    def seal_of(code: str, snapshot: dict, entries: list[dict], seq: int) -> str:
        """Worked out from what is stored now, so it only matches the printed one while nothing was rewritten."""
        chain = ""
        for entry in entries[:seq]:
            chain = digest([chain, {key: entry[key] for key in FIELDS}])
        picture = db.one("SELECT image FROM lots WHERE code = ?", code)["image"]  # the one served, not only its hash of then
        left, text = int(digest([code, snapshot | {"image": hashlib.sha256(picture or b"").hexdigest()}, seq, chain]), 16), ""
        for _ in range(SEAL):
            left, at = divmod(left, len(ALPHABET))
            text += ALPHABET[at]
        return "-".join(text[i:i + 4] for i in range(0, SEAL, 4))

    def view(lot: dict) -> dict:
        """A lot for the people inside."""
        item, entries = product(lot["product"]), diary(lot["code"])
        shown = {k: v for k, v in lot.items() if k != "snapshot"} | {"state_label": STATES[lot["state"]], "product": item, "entries": entries,
                                                                     "broken_at": broken_at(entries)}  # fmt: skip
        if lot["state"] == "draft":
            return shown | {"missing": missing(lot, item, entries), "seal": None, "url": None}
        address = base() + gs1.lot_path(json.loads(lot["snapshot"])["gtin"], lot["code"]) if base() else None
        return shown | {"missing": [], "seal": seal_of(lot["code"], json.loads(lot["snapshot"]), entries, lot["published_seq"]), "url": address}

    # ---- Inside Desktiny: lots and their diary ------------------------------------------------------

    @app.route("GET", "/api/lo", viewer=True)
    def lots(request):
        rows = db.all("SELECT l.code, l.state, l.quantity, l.created_at, l.published_at, l.created_by, p.data, "
                      "(SELECT COUNT(*) FROM entries e WHERE e.lot = l.code) AS entries, "
                      "(SELECT MAX(at) FROM entries e WHERE e.lot = l.code) AS last_at, "
                      "(SELECT COALESCE(SUM(n), 0) FROM scans s WHERE s.lot = l.code) AS scans "
                      "FROM lots l JOIN products p ON p.id = l.product ORDER BY l.created_at DESC, l.code LIMIT 500")  # fmt: skip
        items = [{**{k: v for k, v in r.items() if k != "data"}, "product": json.loads(r["data"])["name"], "state_label": STATES[r["state"]]} for r in rows]
        allowed = {x.strip() for x in str(config().get("nguoi_ghi_nhat_ky") or "").split(",")}
        return {"items": items, "products": products(), "kinds": KINDS, "may_write": request.viewer["user"]["id"] in allowed,
                "sensors": bool(config().get("url_cam_bien"))}  # fmt: skip

    @app.route("GET", "/api/lo/{code}", viewer=True)
    def lot_detail(request):
        return view(find(request.params["code"]))

    @app.route("POST", "/api/lo", viewer=True)
    def new_lot(request):
        require_listed(app, request, "nguoi_ghi_nhat_ky")
        body = request.json()
        item = product(int(body["san_pham"]))
        expires = str(body.get("han_dung") or "").strip()
        if expires:
            try:
                expires = date.fromisoformat(expires).isoformat()
            except ValueError:
                raise HttpError(422, "Hạn sử dụng chưa đúng dạng ngày.") from None
        while True:  # the last three characters are random: lots cannot be counted or guessed from a label
            code = f"{item['code']}-{now():%y%m}-{short_code(4)}"
            try:
                db.run("INSERT INTO lots (code, product, quantity, expires, serial, created_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", code,
                       item["id"], str(body.get("so_luong") or "").strip()[:60], expires, str(body.get("so_seri") or "").strip()[:60],
                       request.viewer["user"]["display_name"], stamp())  # fmt: skip
                return view(find(code))
            except sqlite3.IntegrityError:
                continue

    def readings(device: str, metric: str, start: str, end: str) -> list[dict]:
        if fetch:
            return fetch(device, metric, start, end)
        url, key = str(config().get("url_cam_bien") or ""), str(config().get("khoa_cam_bien") or "")
        if not url or not key:
            raise HttpError(409, "Chưa nối plugin Cảm biến (Quản trị › Plugin › Cấu hình).", "sensor_missing")
        if urllib.parse.urlsplit(url).scheme not in ("http", "https"):  # never file: or ftp: from a setting
            raise HttpError(409, "Địa chỉ plugin Cảm biến phải là http hoặc https.", "sensor_missing")
        query = urllib.parse.urlencode({"thiet_bi": device, "chi_so": metric, "tu": start, "den": end})
        call = urllib.request.Request(f"{url.rstrip('/')}/share/so-do?{query}", headers={"X-Share-Key": key})
        try:
            with urllib.request.urlopen(call, timeout=10) as response:  # noqa: S310 (an administrator's URL)
                return json.loads(response.read())["items"]
        except (urllib.error.URLError, OSError, ValueError, KeyError) as exc:
            if getattr(exc, "code", 0) == 422:  # too long a stretch, an unknown measure: its words say what to change
                raise HttpError(422, f"Plugin Cảm biến: {json.loads(exc.read()).get('message', 'khoảng đo chưa hợp lệ')}", "sensor_refused") from exc
            raise HttpError(502, "Không đọc được số đo từ plugin Cảm biến; kiểm tra địa chỉ và khoá.", "sensor_failed") from exc

    def measured(body: dict, lot: str) -> dict:
        """A device's readings over a stage, boiled down to what is kept for good."""
        device, metric = str(body.get("thiet_bi", "")).strip().lower(), str(body.get("chi_so") or "nhiet_do").strip()
        start, end = moment(body.get("tu")), moment(body.get("den"))
        if start >= end:
            raise HttpError(422, "Khoảng đo: giờ kết thúc phải sau giờ bắt đầu.")
        rows = readings(device, metric, start, end)
        if len(rows) < 2:
            raise HttpError(422, f"Thiết bị “{device}” không có đủ số đo “{metric}” trong khoảng này.")
        values = [float(r["value"]) for r in rows]
        curve, twins = resample(values), []
        for other in db.all("SELECT lot, sensor FROM entries WHERE sensor <> 'null' AND lot <> ?", lot):
            seen = json.loads(other["sensor"])
            # One firing may hold several lots: the same hours of the same device are not a copy.
            overlap = seen["thiet_bi"] == device and seen["tu"] < end and start < seen["den"]
            if seen["chi_so"] == metric and not overlap and same_curve(curve, seen["duong"]):
                twins.append(other["lot"])
        return {"thiet_bi": device, "chi_so": metric, "tu": start, "den": end, "so_mau": len(values), "thap": min(values), "cao": max(values),
                "trung_binh": round(sum(values) / len(values), 2), "duong": curve, "giong_lo": sorted(set(twins))}  # fmt: skip

    @app.route("POST", "/api/lo/{code}/nhat-ky", viewer=True)
    def write(request):
        require_listed(app, request, "nguoi_ghi_nhat_ky")
        lot, body, user = find(request.params["code"]), request.json(), request.viewer["user"]
        item = product(lot["product"])
        stage = next((s for s in item["stages"] if s["name"] == str(body.get("cong_doan", "")).strip()), None)
        if not stage:
            raise HttpError(422, "Chọn công đoạn trong danh sách của sản phẩm.")
        at = moment(body.get("luc"))
        sensor = measured(body["cam_bien"], lot["code"]) if body.get("cam_bien") else None
        entry = {"lot": lot["code"], "stage": stage["name"], "kind": stage["kind"], "at": at,
                 "place": str(body.get("dia_diem") or item["address"]).strip()[:200],
                 "place_code": str(body.get("ma_dia_diem") or item["place_code"]).strip()[:40],
                 "note": str(body.get("ghi_chu") or "").strip()[:1000], "sensor": sensor, "by_id": user["id"],
                 "by_name": user["display_name"][:120], "created_at": stamp()}  # fmt: skip
        with db.transaction():  # the state, the number and the link must still hold when the line is written
            state = db.one("SELECT state FROM lots WHERE code = ?", lot["code"])["state"]
            if state == "recalled":
                raise HttpError(409, "Lô đã thu hồi: nhật ký đã khép.", "closed")
            if state == "published" and stage["kind"] != "giao_hang":
                raise HttpError(409, "Lô đã công bố: chỉ ghi thêm được công đoạn giao hàng.", "closed")
            last = db.one("SELECT seq, hash FROM entries WHERE lot = ? ORDER BY seq DESC LIMIT 1", lot["code"])
            entry |= {"seq": last["seq"] + 1 if last else 1, "prev": last["hash"] if last else ""}
            db.run(f"INSERT INTO entries ({', '.join(FIELDS)}, hash) VALUES ({', '.join('?' * (len(FIELDS) + 1))})",
                   *[canonical(entry[k]) if k == "sensor" else entry[k] for k in FIELDS], entry_hash(entry))  # fmt: skip
        return view(find(lot["code"]))

    @app.route("GET", "/api/ho-so/{case_id}", viewer=True)
    def of_case(request):
        case = app.as_viewer(request).case(request.params["case_id"])  # the viewer must be able to see the dossier
        code = str((case.get("payload") or {}).get("ma_lo") or "").strip().upper()
        return {"code": code, "lot": view(find(code)) if code and db.one("SELECT 1 FROM lots WHERE code = ?", code) else None}

    # ---- The flow steps and the assistant -------------------------------------------------------------

    def version_of(lot: dict, item: dict, entries: list[dict]) -> str:
        """Names exactly what would be published now: the product as it is declared and the diary so far."""
        picture = db.one("SELECT image FROM products WHERE id = ?", item["id"])["image"]
        return digest([frozen(item, lot, picture), [e["hash"] for e in entries]])[:16]

    @app.route("POST", "/nodes/kiem-lo", signed=True)
    def check(request):
        try:
            lot = find((request.json().get("config") or {}).get("ma_lo"))
        except HttpError as exc:
            return {"branch": "error", "message": exc.message, "output": {"con_thieu": exc.message}}
        item, entries = product(lot["product"]), diary(lot["code"])
        gaps = missing(lot, item, entries) if lot["state"] == "draft" else [f"Lô đang ở tình trạng “{STATES[lot['state']]}”"]
        if gaps:
            return {"branch": "error", "message": "; ".join(gaps)[:900], "output": {"con_thieu": "; ".join(gaps)[:900]}}
        return {"branch": "success", "output": {"con_thieu": "", "ban_kiem": version_of(lot, item, entries), "san_pham": item["name"]}}

    @app.route("POST", "/nodes/cong-bo-lo", signed=True)
    def publish(request):
        body = request.json()
        subject = body.get("subject") or {}
        try:
            lot = find((body.get("config") or {}).get("ma_lo"))
        except HttpError as exc:
            return {"branch": "error", "message": exc.message}
        if lot["state"] == "recalled":
            return {"branch": "error", "message": f"Lô {lot['code']} đã thu hồi, không công bố lại được."}
        with db.transaction():
            lot = find(lot["code"])
            if lot["state"] == "draft":  # a repeated call changes nothing
                item, entries = product(lot["product"]), diary(lot["code"])
                gaps = missing(lot, item, entries)
                if gaps:
                    return {"branch": "error", "message": f"Lô {lot['code']} chưa công bố được. Còn thiếu: {'; '.join(gaps)}."[:900]}
                checked = str(body["config"].get("ban_kiem") or "").strip()
                if checked and checked != version_of(lot, item, entries):
                    return {"branch": "error", "message": f"Lô {lot['code']} đã thay đổi từ lúc kiểm: trình lại để duyệt đúng bản mới."}
                picture = db.one("SELECT image, image_type FROM products WHERE id = ?", item["id"])
                db.run("UPDATE lots SET state = 'published', published_at = ?, published_seq = ?, snapshot = ?, image = ?, image_type = ?, case_id = ? "
                       "WHERE code = ?", stamp(), len(entries), canonical(frozen(item, lot, picture["image"])), picture["image"],
                       picture["image_type"], subject.get("id") if subject.get("type") == "case" else None, lot["code"])  # fmt: skip
        shown = view(find(lot["code"]))
        return {"branch": "success", "output": {"ma_lo": lot["code"], "dia_chi": shown["url"] or "", "dau_niem": shown["seal"]}}

    @app.route("POST", "/tools/tra-cuu-lo", signed=True)
    def tool(request):
        try:
            lot = view(find((request.json().get("arguments") or {}).get("ma_lo")))
        except HttpError as exc:
            return {"result": {"trang_thai": exc.message}}
        return {"result": {"ma_lo": lot["code"], "san_pham": lot["product"]["name"], "trang_thai": lot["state_label"],
                           "cong_doan_da_ghi": [f"{e['stage']} ({e['at'][:10]})" for e in lot["entries"]], "con_thieu": lot["missing"]}}  # fmt: skip

    @app.route("POST", "/events", signed=True)
    def events(request):
        if request.json().get("type") == "plugin.settings.changed":
            app.forget_settings()
        return Response(202, b"{}")

    # ---- Administration -------------------------------------------------------------------------------

    @app.route("GET", "/api/quan-tri", admin=True)
    def overview(request):
        since = (now().date() - timedelta(days=29)).isoformat()
        return {"products": products(), "kinds": KINDS, "address": base(), "unit": config()["ten_don_vi"],
                "lots": db.all("SELECT l.code, l.state, l.published_at, l.reason, l.recalled_at FROM lots l WHERE l.state <> 'draft' "
                               "ORDER BY l.published_at DESC LIMIT 200"),
                "scans": db.all("SELECT day, SUM(n) AS n FROM scans WHERE day >= ? GROUP BY day ORDER BY day", since),
                "reports": db.all("SELECT * FROM reports ORDER BY id DESC LIMIT 100"),
                "waiting": db.one("SELECT COUNT(*) AS n FROM outbox")["n"]}  # fmt: skip

    @app.route("POST", "/api/quan-tri/san-pham", admin=True)
    def save_product(request):
        body = request.json()
        code = str(body.get("code", "")).strip().upper()
        if not CODE.match(code):
            raise HttpError(422, "Mã sản phẩm gồm 2 đến 8 chữ không dấu hoặc số, ví dụ GOM.")
        data = {key: str(body.get(key) or "").strip()[:size] for key, size in TEXTS.items()}
        if not data["name"]:
            raise HttpError(422, "Nhập tên sản phẩm.")
        if data["gtin"] and not gs1.valid(data["gtin"]):
            raise HttpError(422, "Mã GTIN sai số kiểm tra. Để trống nếu chưa được cấp mã; không tự đặt số.")
        stages, seen = [], set()
        for stage in list(body.get("stages") or [])[:20]:
            name = " ".join(str(stage.get("name", "")).split())[:80]
            if not name or stage.get("kind") not in KINDS or name in seen:
                raise HttpError(422, "Mỗi công đoạn cần một tên riêng và một loại.")
            seen.add(name)
            stages.append({"name": name, "kind": stage["kind"], "required": bool(stage.get("required")), "sensor": bool(stage.get("sensor"))})
        if not any(s["required"] for s in stages):
            raise HttpError(422, "Cần ít nhất một công đoạn bắt buộc.")
        data["stages"] = stages
        picture = kind = None
        if body.get("image"):
            try:
                picture = base64.b64decode(str(body["image"]), validate=True)
            except (binascii.Error, ValueError):
                raise HttpError(422, "Không đọc được ảnh.") from None
            kind = next((t for head, t in IMAGES.items() if picture.startswith(head)), None)
            if not kind or len(picture) > MAX_IMAGE:
                raise HttpError(422, "Ảnh là JPEG, PNG hoặc WebP, tối đa 600 KB.")
        with db.transaction():
            row = db.one("SELECT id, data FROM products WHERE code = ?", code)
            if row and not body.get("id"):
                raise HttpError(409, f"Đã có sản phẩm mã “{code}”.", "product_exists")
            if row and row["id"] != body["id"] or not row and body.get("id"):
                raise HttpError(409, "Không đổi được mã sản phẩm: mã đã nằm trong mã lô.", "code_fixed")
            if row:
                db.run("UPDATE products SET data = ?, updated_at = ? WHERE id = ?", canonical(data), stamp(), row["id"])
            else:
                db.run("INSERT INTO products (code, data, updated_at) VALUES (?, ?, ?)", code, canonical(data), stamp())
            if picture:
                db.run("UPDATE products SET image = ?, image_type = ? WHERE code = ?", picture, kind, code)
        return {"code": code}

    @app.route("POST", "/api/quan-tri/thu-hoi", admin=True)
    def recall(request):
        body = request.json()
        lot, reason = find(body.get("ma_lo")), str(body.get("ly_do", "")).strip()[:500]
        if len(reason) < 5:
            raise HttpError(422, "Nêu lý do thu hồi: người mua sẽ đọc dòng này.")
        with db.transaction():
            if db.one("SELECT state FROM lots WHERE code = ?", lot["code"])["state"] != "published":
                raise HttpError(409, "Chỉ thu hồi được lô đang công bố.", "not_published")
            db.run("UPDATE lots SET state = 'recalled', recalled_at = ?, reason = ? WHERE code = ?", stamp(), reason, lot["code"])
            queue("thu_hoi_lo", {"ma_lo": lot["code"], "san_pham": json.loads(lot["snapshot"])["name"], "ly_do": reason,
                                 "nguoi_thu_hoi": request.viewer["user"]["display_name"]}, f"thu-hoi:{lot['code']}")  # fmt: skip
        flush()
        return {"ok": True}

    @app.route("GET", "/api/quan-tri/phan-cong", admin=True)
    def assigned_people(request):
        return assignment(app, request, "nguoi_ghi_nhat_ky")

    @app.route("POST", "/api/quan-tri/phan-cong", admin=True)
    def pick_people(request):
        return save_assignment(app, request, "nguoi_ghi_nhat_ky")

    # ---- Public pages -----------------------------------------------------------------------------------

    def opened(code) -> dict:
        """A lot buyers may see. A draft answers like a code that does not exist."""
        lot = find(code)
        if lot["state"] == "draft":
            raise HttpError(404, "Không có lô hàng mang mã này.", "not_found")
        return lot

    def allow(request, window=views):
        if not window.allow(request.client_ip or "?"):
            raise HttpError(429, "Bạn mở quá nhiều lần; thử lại sau ít phút.", "too_many")

    @app.route("GET", "/cong")
    @app.route("GET", "/cong/")
    def portal(request):
        return Response(302, b"", "text/plain", {"Location": "lo.html" if request.path.endswith("/") else "cong/lo.html"})

    @app.route("GET", "/01/{gtin}/10/{code}")
    def digital_link(request):
        allow(request)
        lot = opened(request.params["code"])
        gtin = json.loads(lot["snapshot"])["gtin"]
        if not gtin or gtin.zfill(14) != request.params["gtin"].zfill(14):
            raise HttpError(404, "Không có lô hàng mang mã này.", "not_found")
        return Response(302, b"", "text/plain", {"Location": f"../../../cong/lo.html?ma={lot['code']}"})  # the plugin may sit under a path

    @app.route("GET", "/cong/api/lo/{code}")
    def public_lot(request):
        allow(request)
        lot = opened(request.params["code"])
        snapshot, entries = json.loads(lot["snapshot"]), diary(lot["code"])
        if request.query.get("tem") != "1":  # the label page is not a buyer
            db.run("INSERT INTO scans (lot, day, n) VALUES (?, ?, 1) ON CONFLICT (lot, day) DO UPDATE SET n = n + 1", lot["code"], stamp()[:10])
        seal, path = seal_of(lot["code"], snapshot, entries, lot["published_seq"]), gs1.lot_path(snapshot["gtin"], lot["code"])
        return {
            "don_vi": config()["ten_don_vi"], "ma_lo": lot["code"], "trang_thai": lot["state"], "san_pham": snapshot,
            "cong_bo_luc": lot["published_at"], "thu_hoi_luc": lot["recalled_at"], "ly_do": lot["reason"],
            "dau_niem": seal, "chuoi_nguyen": broken_at(entries) is None, "dia_chi": base() + path if base() else None,
            "qr": qr.svg(base() + path) if base() and request.query.get("tem") == "1" else None,
            # What was done, when and where; never who did it.
            "nhat_ky": [{"cong_doan": e["stage"], "loai": e["kind"], "luc": e["at"], "dia_diem": e["place"], "ma_dia_diem": e["place_code"],
                         "ghi_chu": e["note"], "ma_bam": e["hash"], "so_do": e["sensor"] and {k: e["sensor"][k] for k in
                         ("chi_so", "tu", "den", "so_mau", "thap", "cao", "trung_binh", "duong")}} for e in entries],
            "cau_hoi": challenge.new(),
        }  # fmt: skip

    @app.route("GET", "/cong/api/anh/{code}")
    def picture(request):
        allow(request, pictures)
        lot = opened(request.params["code"])
        row = db.one("SELECT image, image_type FROM lots WHERE code = ?", lot["code"])
        return Response(200, row["image"], row["image_type"])

    @app.route("GET", "/cong/api/epcis/{code}")
    def epcis(request):
        allow(request)
        lot = opened(request.params["code"])
        if not base():
            raise HttpError(409, "Đơn vị chưa khai địa chỉ công khai.", "no_address")
        document = gs1.epcis(lot["code"], json.loads(lot["snapshot"]), diary(lot["code"]), base(), stamp())
        return Response(200, json.dumps(document, ensure_ascii=False, indent=1).encode(), "application/ld+json; charset=utf-8",
                        {"Content-Disposition": f'attachment; filename="{lot["code"]}.epcis.jsonld"'})  # fmt: skip

    @app.route("POST", "/cong/api/bao")
    def report(request):
        body = request.json()
        if not challenge.passed(body):
            raise HttpError(422, "Câu trả lời kiểm tra chưa đúng; tải lại trang để có câu mới.", "challenge_failed")
        lot = opened(body.get("ma_lo"))
        content, caller = str(body.get("noi_dung", "")).strip(), phone(body.get("so_dien_thoai"))
        if not 10 <= len(content) <= 1000:
            raise HttpError(422, "Mô tả vấn đề trong 10 đến 1000 ký tự.")
        if not caller and str(body.get("so_dien_thoai") or "").strip():
            raise HttpError(422, "Số điện thoại chưa đúng; có thể để trống.")
        if not reports.allow(request.client_ip or "?"):
            raise HttpError(429, "Bạn đã gửi nhiều lần trong giờ qua; thử lại sau.", "too_many")
        with db.transaction():
            number = db.run("INSERT INTO reports (lot, content, phone, at) VALUES (?, ?, ?, ?)", lot["code"], content, caller, stamp())
            queue("phan_anh_san_pham", {"ma_lo": lot["code"], "san_pham": json.loads(lot["snapshot"])["name"], "noi_dung": content,
                                        "so_dien_thoai": caller}, f"phan-anh:{number}:{stamp()}")  # fmt: skip
        flush()
        return {"ok": True}

    app.flush, app.erase = flush, erase
    if app.settings.token:
        app.every(lambda: 60, flush)
        app.every(lambda: 3600, erase)
    return app


if __name__ == "__main__":
    build().run(9210)
