# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Tiếp nhận trực tuyến: people outside the organisation file a request and follow it, without an account.

* /cong/nop.html: choose the procedure, fill in the details, answer a small sum; the page gives back a tracking
  code and a secret. Other systems (a kiosk, another portal) send the same through /api/ngoai/ho-so with a key.
* Each request becomes the event `ho_so_truc_tuyen` in Desktiny; a flow starting on it creates the dossier
  (the "Tạo hồ sơ" step, with the dossier's field `ma_tra_cuu` = {trigger.ma_tra_cuu}).
* Desktiny then tells the plugin about that dossier (submitted, at a step, sent back, approved, rejected, closed);
  the plugin reads its tracking code and keeps the request's status.
* /cong/tra-cuu.html: the code and the secret show the status and its dates, never the dossier's content. Both go in
  the body of a POST: an address ends up in histories and proxy logs.
* While a dossier is sent back, the same page takes a written supplement. It waits here for the staff, who read it
  beside the dossier and hand the dossier in again themselves; `bo_sung_truc_tuyen` lets a flow tell them.
* Personal details are erased some days after the request is settled (`so_ngay_luu`); the dossier in Desktiny stays.
* Each default procedure has a short guide for the citizen (papers to bring, usual time); the usual time gives an
  expected return date counted in working days (weekends only: holidays are not known here, so it is indicative).

The plugin's server must be reachable from outside for the two public pages; Desktiny itself stays inside.
"""

from __future__ import annotations

import hmac
import re
import secrets
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "lib"))

from desktiny_plugin import PluginError  # noqa: E402
from mo_rong import App, HttpError, Response, Settings, Store, Window  # noqa: E402
from mo_rong.cong import Challenge  # noqa: E402

VN = timezone(timedelta(hours=7))
SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
  code TEXT PRIMARY KEY, secret TEXT NOT NULL, procedure TEXT NOT NULL, full_name TEXT NOT NULL, id_number TEXT NOT NULL,
  phone TEXT NOT NULL, address TEXT NOT NULL DEFAULT '', content TEXT NOT NULL DEFAULT '', source TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'received', case_id TEXT, case_code TEXT, step TEXT, created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, code TEXT NOT NULL, status TEXT NOT NULL, note TEXT, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pending (code TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS supplements (id INTEGER PRIMARY KEY, code TEXT NOT NULL, content TEXT NOT NULL, at TEXT NOT NULL,
  sent INTEGER NOT NULL DEFAULT 0);
"""
DEFAULTS = {
    "ten_co_quan": "Bộ phận Một cửa",
    "danh_sach_thu_tuc": "Đăng ký khai sinh; Đăng ký kết hôn; Chứng thực bản sao từ bản chính; "
    "Xác nhận tình trạng hôn nhân; Đăng ký khai tử; Đề nghị hoà giải",
    "so_ngay_luu": 90,
}
SETTLED = ("approved", "handed", "rejected", "cancelled")
MAX_SUPPLEMENTS = 3  # each time the dossier is sent back
STATUS = {
    "received": "Đã nhận, chờ cán bộ tiếp nhận",
    "processing": "Đang xử lý",
    "needs_revision": "Cần bổ sung giấy tờ",
    "ready": "Đã có kết quả, mời đến nhận",
    "approved": "Đã có kết quả, mời đến nhận",
    "handed": "Đã trả kết quả",
    "rejected": "Không giải quyết",
    "cancelled": "Đã huỷ",
}
EVENT_STATUS = {"case.submitted": "processing", "case.step_entered": "processing", "case.needs_revision": "needs_revision",
                "case.approved": "approved", "case.rejected": "rejected"}  # fmt: skip
HANDOVER_STEP = "tra_ket_qua"  # the pack's last step: the result waits at the counter until it is handed over
# What a citizen reads before choosing: papers to bring and the usual time, in working days for the expected date
# (None: no date can be promised). Reference only, like the pack's knowledge; keyed by the names in
# `danh_sach_thu_tuc`, so a procedure the organisation adds without an entry here simply shows no guide.
GUIDE = {
    "Đăng ký khai sinh": {"thoi_han": "Trong ngày làm việc nếu đủ giấy tờ", "ngay": 1, "giay_to": [
        "Giấy chứng sinh (bản chính) hoặc giấy tờ thay giấy chứng sinh", "Căn cước của người đi đăng ký",
        "Giấy chứng nhận kết hôn của cha mẹ (nếu có)"]},
    "Đăng ký kết hôn": {"thoi_han": "Trong ngày; cần xác minh thì lâu hơn", "ngay": 1, "giay_to": [
        "Căn cước của hai bên", "Giấy xác nhận tình trạng hôn nhân, nếu một bên không thường trú tại xã",
        "Hai bên cùng có mặt khi nhận giấy chứng nhận"]},
    "Chứng thực bản sao từ bản chính": {"thoi_han": "Trong ngày; nộp sau 15 giờ thì ngày làm việc tiếp theo", "ngay": 1,
                                        "giay_to": ["Bản chính giấy tờ cần chứng thực", "Bản sao cần chứng thực, nếu đã tự sao",
                                                    "Căn cước của người yêu cầu"]},
    "Xác nhận tình trạng hôn nhân": {"thoi_han": "Khoảng 3 ngày làm việc", "ngay": 3, "giay_to": [
        "Căn cước của người yêu cầu", "Giấy tờ chứng minh đã ly hôn hoặc vợ, chồng đã mất (nếu có)"]},
    "Đăng ký khai tử": {"thoi_han": "Trong ngày làm việc", "ngay": 1, "giay_to": [
        "Giấy báo tử hoặc giấy tờ thay giấy báo tử", "Căn cước của người đi khai tử"]},
    "Đề nghị hoà giải": {"thoi_han": "Thường trong 15 ngày; tổ hoà giải sẽ hẹn ngày", "ngay": None, "giay_to": [
        "Căn cước của người yêu cầu", "Giấy tờ liên quan đến việc tranh chấp (nếu có)"]},
}  # fmt: skip
ID_NUMBER = re.compile(r"^\d{12}$")
PHONE = re.compile(r"^(0|\+84)\d{9,10}$")


def expected(procedure: str, filed: str) -> str | None:
    """The expected return date ('YYYY-MM-DD'): the procedure's usual working days after the day it was filed."""
    days = (GUIDE.get(procedure) or {}).get("ngay")
    if not days:
        return None
    day = date.fromisoformat(filed[:10])
    while days:
        day += timedelta(days=1)
        days -= day.weekday() < 5
    return day.isoformat()


def build(settings: Settings | None = None, store: Store | None = None, now=lambda: datetime.now(VN)) -> App:
    app = App("tiep-nhan", HERE, settings)
    db = store or Store(app.settings.data_dir / "tiep-nhan.sqlite3", SCHEMA)
    app.store = db
    db.run("PRAGMA secure_delete = ON")  # erased details are overwritten in the file, not only unlinked
    challenge = Challenge()
    window = Window(5, 3600)
    pages = Window(300, 300)  # each page holds an open sum, and the sums kept are limited
    lookup = Window(20, 600)  # tracking lookups per client address
    guesses = Window(10, 3600)  # lookups per existing code: the 6-digit secret must not be guessable

    def config() -> dict:
        return app.org_settings(DEFAULTS)

    def procedures() -> list[str]:
        return [p.strip() for p in re.split(r"[;\n]", str(config()["danh_sach_thu_tuc"])) if p.strip()]

    def stamp() -> str:
        return now().isoformat(timespec="seconds")

    def deliver(code: str):
        """Tell Desktiny about a saved request; the key makes a repeat harmless. Leaves `pending` only on success."""
        r = db.one("SELECT * FROM requests WHERE code = ?", code)
        app.desktiny.send_event("ho_so_truc_tuyen", {"ma_tra_cuu": code, "thu_tuc": r["procedure"], "ho_ten": r["full_name"],
                                                     "so_cccd": r["id_number"], "so_dien_thoai": r["phone"], "dia_chi": r["address"],
                                                     "noi_dung": r["content"][:1000]}, key=f"nop:{code}")  # fmt: skip
        db.run("DELETE FROM pending WHERE code = ?", code)

    def announce(supplement: dict):
        """Say that a supplement came, not what it says: the text stays here, for those who may read the dossier."""
        r = db.one("SELECT procedure, case_code FROM requests WHERE code = ?", supplement["code"])
        app.desktiny.send_event("bo_sung_truc_tuyen", {"ma_tra_cuu": supplement["code"], "thu_tuc": r["procedure"],
                                                       "ma_ho_so": r["case_code"] or ""}, key=f"bo-sung:{supplement['id']}")  # fmt: skip
        db.run("UPDATE supplements SET sent = 1 WHERE id = ?", supplement["id"])

    def flush():
        for row in db.all("SELECT code FROM pending"):
            deliver(row["code"])
        for row in db.all("SELECT id, code FROM supplements WHERE sent = 0"):
            announce(row)

    def erase() -> int:
        """Clear the personal details of requests settled more than `so_ngay_luu` days ago; returns how many."""
        # Asked directly, not through `org_settings`: when Desktiny does not answer, nothing may be erased by a default.
        days = app.desktiny.settings().get("so_ngay_luu")
        days = int(DEFAULTS["so_ngay_luu"] if days in (None, "") else days)
        if days <= 0:
            return 0
        before = (now() - timedelta(days=days)).isoformat(timespec="seconds")
        due = db.all("SELECT code FROM requests WHERE status IN (?, ?, ?, ?) AND updated_at < ? AND full_name <> '' "
                     "AND code NOT IN (SELECT code FROM pending)", *SETTLED, before)  # fmt: skip
        for row in due:
            with db.transaction():
                db.run("UPDATE requests SET full_name = '', id_number = '', phone = '', address = '', content = '' WHERE code = ?", row["code"])
                db.run("DELETE FROM supplements WHERE code = ?", row["code"])
        return len(due)

    def receive(body: dict, source: str) -> dict:
        procedure = str(body.get("thu_tuc", "")).strip()
        if procedure not in procedures():
            raise HttpError(422, "Chọn thủ tục trong danh sách.")
        name = " ".join(str(body.get("ho_ten", "")).split())[:120]
        id_number, phone = str(body.get("so_cccd", "")).strip(), str(body.get("so_dien_thoai", "")).replace(" ", "")
        if len(name) < 3:
            raise HttpError(422, "Nhập họ và tên.")
        if not ID_NUMBER.match(id_number):
            raise HttpError(422, "Số định danh cá nhân (CCCD) gồm 12 chữ số.")
        if not PHONE.match(phone):
            raise HttpError(422, "Số điện thoại chưa đúng.")
        address, content = str(body.get("dia_chi", "")).strip()[:300], str(body.get("noi_dung", "")).strip()[:2000]
        code = f"TN-{now():%y%m}-{secrets.token_hex(3).upper()}"
        secret = f"{secrets.randbelow(10**6):06d}"
        db.run("INSERT INTO requests (code, secret, procedure, full_name, id_number, phone, address, content, source, created_at, "
               "updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", code, secret, procedure, name, id_number, phone, address,
               content, source, stamp(), stamp())  # fmt: skip
        db.run("INSERT INTO history (code, status, note, at) VALUES (?, 'received', ?, ?)", code, f"Nộp qua {source}", stamp())
        if app.settings.token:
            db.run("INSERT INTO pending (code) VALUES (?)", code)
            try:
                deliver(code)
            except (PluginError, OSError):
                pass  # saved: the citizen is done, `flush` sends it again within a minute
        filed = stamp()
        return {"ma_tra_cuu": code, "ma_bi_mat": secret, "thu_tuc": procedure, "ngay_nop": filed,
                "hen_tra": expected(procedure, filed), "giay_to": (GUIDE.get(procedure) or {}).get("giay_to", [])}  # fmt: skip

    # ---- Public pages ---------------------------------------------------------------------------

    @app.route("GET", "/cong")
    @app.route("GET", "/cong/")
    def portal(request):
        # People type the portal's address without a page name; send them to the filing page.
        # Relative, as the server sits behind a proxy that strips its prefix (/tiep-nhan).
        return Response(302, b"", "text/plain", {"Location": "nop.html" if request.path.endswith("/") else "cong/nop.html"})

    @app.route("GET", "/cong/api/thong-tin")
    def info(request):
        if not pages.allow(request.client_ip or "?"):
            raise HttpError(429, "Bạn mở trang quá nhiều lần; thử lại sau ít phút.", "too_many")
        guide = {p: {"thoi_han": GUIDE[p]["thoi_han"], "giay_to": GUIDE[p]["giay_to"]} for p in procedures() if p in GUIDE}
        return {"co_quan": config()["ten_co_quan"], "thu_tuc": procedures(), "huong_dan": guide,
                "cau_hoi": challenge.new()}  # fmt: skip

    @app.route("POST", "/cong/api/nop")
    def submit(request):
        body = request.json()
        if not challenge.passed(body):
            raise HttpError(422, "Câu trả lời kiểm tra chưa đúng; tải lại trang để có câu mới.", "challenge_failed")
        if not window.allow(request.client_ip or "?"):
            raise HttpError(429, "Bạn đã nộp nhiều lần trong giờ qua; thử lại sau.", "too_many")
        return receive(body, "cổng trực tuyến")

    def opened(request, body: dict) -> dict:
        """The request whose code and secret the body holds."""
        row = db.one("SELECT * FROM requests WHERE code = ?", str(body.get("ma", "")).strip().upper())
        # Only real codes get a counter, so random codes cannot grow the table of counters.
        if not lookup.allow(request.client_ip or "?") or (row and not guesses.allow(row["code"])):
            raise HttpError(429, "Bạn tra cứu quá nhiều lần; thử lại sau.", "too_many")
        if not row or not hmac.compare_digest(row["secret"].encode(), str(body.get("ma_bi_mat", "")).strip().encode()):
            raise HttpError(404, "Mã tra cứu hoặc mã bí mật không đúng.")
        return row

    def supplements_now(code: str) -> list[dict]:
        """What came since the dossier was last sent back."""
        return db.all("SELECT at FROM supplements WHERE code = ? AND at >= (SELECT MAX(at) FROM history WHERE code = ? "
                      "AND status = 'needs_revision') ORDER BY id", code, code)  # fmt: skip

    @app.route("POST", "/cong/api/tra-cuu")
    def track(request):
        row = opened(request, request.json())
        sent = supplements_now(row["code"]) if row["status"] == "needs_revision" else []
        return {
            "ma_tra_cuu": row["code"], "thu_tuc": row["procedure"], "ngay_nop": row["created_at"][:10],
            "trang_thai": STATUS.get(row["status"], row["status"]), "ma_ho_so": row["case_code"], "buoc": row["step"],
            # For the page's timeline and stamp: the status key, the expected date and the office's name; still
            # nothing about the person or the dossier's content.
            "trang_thai_ma": row["status"], "hen_tra": expected(row["procedure"], row["created_at"]),
            "co_quan": config()["ten_co_quan"],
            "bo_sung": {"da_gui": [s["at"] for s in sent], "con_lai": MAX_SUPPLEMENTS - len(sent)} if row["status"] == "needs_revision" else None,
            "lich_su": [{"trang_thai": STATUS.get(h["status"], h["status"]), "luc": h["at"], "ghi_chu": h["note"], "ma": h["status"]}
                        for h in db.all("SELECT * FROM history WHERE code = ? ORDER BY id", row["code"])],
        }  # fmt: skip

    @app.route("POST", "/cong/api/bo-sung")
    def supplement(request):
        body = request.json()
        code = opened(request, body)["code"]
        content = str(body.get("noi_dung", "")).strip()
        if len(content) < 5:
            raise HttpError(422, "Ghi rõ nội dung bổ sung.")
        if len(content) > 2000:
            raise HttpError(422, "Nội dung bổ sung dài quá 2000 ký tự.")
        with db.transaction():  # the status and the count must still hold when the line is written
            if db.one("SELECT status FROM requests WHERE code = ?", code)["status"] != "needs_revision":
                raise HttpError(409, "Hồ sơ hiện không cần bổ sung.", "not_needed")
            if len(supplements_now(code)) >= MAX_SUPPLEMENTS:
                raise HttpError(429, "Bạn đã gửi đủ số lần bổ sung; hãy liên hệ Bộ phận Một cửa.", "too_many")
            added = db.run("INSERT INTO supplements (code, content, at) VALUES (?, ?, ?)", code, content, stamp())
        if app.settings.token:
            try:
                announce({"id": added, "code": code})
            except (PluginError, OSError):
                pass  # saved: `flush` says it again within a minute
        return {"da_gui": [s["at"] for s in supplements_now(code)]}

    @app.route("POST", "/api/ngoai/ho-so")
    def from_system(request):
        key = str(config().get("khoa_he_thong_ngoai") or "")
        if not key or not hmac.compare_digest(key, request.header("x-api-key")):
            raise HttpError(401, "Sai khoá hệ thống ngoài.", "api_key_invalid")
        return receive(request.json(), str(request.json().get("nguon") or "hệ thống ngoài")[:60])

    # ---- From Desktiny: the dossier's progress ------------------------------------------------------

    @app.route("POST", "/events", signed=True)
    def events(request):
        body = request.json()
        kind, subject = body.get("type"), body.get("subject") or {}
        if kind == "plugin.settings.changed":
            app.forget_settings()
        if subject.get("type") != "case" or kind not in {*EVENT_STATUS, "case.closed"}:
            return Response(202, b"{}")
        try:
            case = app.desktiny.case(subject["id"])
        except PluginError:
            return Response(202, b"{}")
        code = str((case.get("payload") or {}).get("ma_tra_cuu") or "").strip().upper()
        row = db.one("SELECT * FROM requests WHERE code = ?", code)
        if not row:
            return Response(202, b"{}")
        status = EVENT_STATUS.get(kind) or ("cancelled" if case["status"] == "cancelled" else row["status"])
        if kind == "case.step_entered" and (body.get("data") or {}).get("node_id") == HANDOVER_STEP:
            status = "ready"
        elif kind == "case.approved" and row["status"] == "ready":
            status = "handed"  # approved after the handover step: already collected, not "come and collect"
        step = (body.get("data") or {}).get("step") or row["step"]
        db.run("UPDATE requests SET status = ?, case_id = ?, case_code = ?, step = ?, updated_at = ? WHERE code = ?",
               status, case["id"], case.get("code"), step, stamp(), code)  # fmt: skip
        if status != row["status"]:
            db.run("INSERT INTO history (code, status, note, at) VALUES (?, ?, ?, ?)", code, status, case.get("code"), stamp())
        return Response(202, b"{}")

    # ---- Inside Desktiny ----------------------------------------------------------------------------

    @app.route("GET", "/api/ho-so/{case_id}", viewer=True)
    def for_case(request):
        case = app.as_viewer(request).case(request.params["case_id"])
        code = str((case.get("payload") or {}).get("ma_tra_cuu") or "").strip().upper()
        row = db.one("SELECT code, procedure, full_name, phone, address, content, source, status, created_at, updated_at "
                     "FROM requests WHERE code = ?", code)  # fmt: skip
        if not row:
            return {"request": None}
        history = db.all("SELECT status, at FROM history WHERE code = ? ORDER BY id", code)
        supplements = db.all("SELECT content, at FROM supplements WHERE code = ? ORDER BY id DESC", code)
        return {"request": {**row, "supplements": supplements, "status_label": STATUS.get(row["status"]), "expected": expected(row["procedure"], row["created_at"]),
                            "history": [{**h, "label": STATUS.get(h["status"], h["status"])} for h in history]}}  # fmt: skip

    @app.route("GET", "/api/quan-tri", admin=True)
    def overview(request):
        status = request.query.get("trang_thai")
        sql = ("SELECT code, procedure, full_name, phone, source, status, case_id, case_code, created_at, updated_at, "
               "(SELECT COUNT(*) FROM supplements s WHERE s.code = requests.code) AS supplements FROM requests")  # fmt: skip
        rows = db.all(sql + (" WHERE status = ?" if status else "") + " ORDER BY created_at DESC LIMIT 500", *([status] if status else []))
        items = [{**r, "status_label": STATUS.get(r["status"]), "expected": expected(r["procedure"], r["created_at"])} for r in rows]
        return {"items": items, "statuses": STATUS, "today": now().date().isoformat()}

    app.flush, app.erase = flush, erase
    if app.settings.token:
        app.every(lambda: 60, flush)
        app.every(lambda: 3600, erase)
    return app


if __name__ == "__main__":
    build().run(9206)
