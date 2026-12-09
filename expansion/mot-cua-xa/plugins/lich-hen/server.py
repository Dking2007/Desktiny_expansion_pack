# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Lịch hẹn và quầy tiếp dân: book a time, wait less, be called in a fair order, say how it went.

* /cong/dat-lich.html: choose what for, a day and a time that still has room, leave a name and a telephone number; the
  page gives back a code and a secret. /cong/lich.html: with both, see the turn coming up, cancel, or rate the visit.
* At the counter (page "Quầy tiếp dân", people in `nguoi_truc_quay`) whoever arrives gets today's next number. "Call
  next" takes booked people whose time has come, by their time; then people without a booking and those who came after
  their time was over, by arrival; then booked people who came early.
* /cong/bang.html, for a screen in the waiting room: numbers and counters, never a name.
* Desktiny gets `da_dat_lich` for each booking and `danh_gia_thap` for a rating of 1 or 2; a flow may start on either.
* Names, telephone numbers, notes and comments are erased `so_ngay_luu` days after the visit; the figures stay.
"""

from __future__ import annotations

import hmac
import json
import re
import secrets
import sys
from datetime import datetime, timedelta, timezone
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
    require_listed,
    save_assignment,
)
from mo_rong.cong import Challenge, phone, short_code  # noqa: E402
from mo_rong.vn import parse_date  # noqa: E402

VN = timezone(timedelta(hours=7))
SCHEMA = """
PRAGMA secure_delete = ON;
CREATE TABLE IF NOT EXISTS visits (
  id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, secret TEXT NOT NULL, day TEXT NOT NULL, slot TEXT, service TEXT NOT NULL,
  full_name TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', status TEXT NOT NULL,
  ticket INTEGER, counter INTEGER, staff TEXT, created_at TEXT NOT NULL, arrived_at TEXT, called_at TEXT, done_at TEXT,
  rating INTEGER, comment TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS visits_day ON visits (day, status);
CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, type TEXT NOT NULL, data TEXT NOT NULL);
"""
DEFAULTS = {
    "ten_co_quan": "Bộ phận Một cửa",
    "dich_vu": "Hộ tịch (khai sinh, kết hôn, khai tử); Chứng thực; Đất đai, xây dựng; Chính sách, bảo trợ xã hội; Việc khác",
    "gio_lam": "07:30-11:30; 13:30-16:30", "ngay_lam": "2,3,4,5,6", "ngay_nghi": "", "phut_moi_khung": 30, "so_cho_moi_khung": 2,
    "so_ngay_truoc": 14, "so_quay": 2, "so_ngay_luu": 30,
}  # fmt: skip
STATUS = {"booked": "Đã đặt", "waiting": "Đang chờ", "serving": "Đang làm", "done": "Đã xong", "missed": "Vắng mặt", "cancelled": "Đã huỷ"}
OPEN_PER_PHONE = 2


def slots_of(hours: str, minutes: int) -> list[str]:
    """"07:30-11:30; 13:30-16:30" cut into times people can book; a part that cannot be read is left out."""
    found = []
    for start, end in re.findall(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", hours):
        try:
            at, until = (datetime.strptime(t, "%H:%M") for t in (start, end))
        except ValueError:
            continue
        while at + timedelta(minutes=minutes) <= until:
            found.append(at.strftime("%H:%M"))
            at += timedelta(minutes=minutes)
    return sorted(set(found))


def build(settings: Settings | None = None, store: Store | None = None, now=lambda: datetime.now(VN)) -> App:
    app = App("lich-hen", HERE, settings)
    db = store or Store(app.settings.data_dir / "lich-hen.sqlite3", SCHEMA)
    app.store = db
    challenge, bookings, reads = Challenge(), Window(5, 3600), Window(600, 300)  # a whole waiting room shares one address
    lookups, wrong = Window(600, 300), Window(10, 3600)  # wrong secrets per visit: 6 digits are never tried out

    def config() -> dict:
        return app.org_settings(DEFAULTS)

    def number(key: str, low: int, high: int) -> int:
        try:
            return min(high, max(low, int(config()[key])))
        except (TypeError, ValueError):
            return DEFAULTS[key]

    def stamp() -> str:
        return now().isoformat(timespec="seconds")

    def today() -> str:
        return now().date().isoformat()

    def services() -> list[str]:
        return [s.strip() for s in str(config()["dich_vu"]).split(";") if s.strip()]

    def open_days() -> list[str]:
        worked = {{"CN": 6}.get(t.strip().upper(), int(t) - 2 if t.strip().isdigit() else -1) for t in str(config()["ngay_lam"]).split(",")}
        off = {parse_date(t) for t in str(config()["ngay_nghi"]).split(",")}
        days = (now().date() + timedelta(days=i) for i in range(number("so_ngay_truoc", 1, 60) + 1))
        return [d.isoformat() for d in days if d.weekday() in worked and d not in off]

    def times(day: str) -> list[dict]:
        """The times of a day still ahead, with the places left in each."""
        taken = {r["slot"]: r["n"] for r in db.all("SELECT slot, COUNT(*) AS n FROM visits WHERE day = ? AND slot IS NOT NULL "
                                                   "AND status <> 'cancelled' GROUP BY slot", day)}  # fmt: skip
        room, clock = number("so_cho_moi_khung", 1, 100), now().strftime("%H:%M")
        return [{"gio": slot, "con": max(0, room - taken.get(slot, 0))} for slot in
                slots_of(str(config()["gio_lam"]), number("phut_moi_khung", 5, 240)) if day > today() or slot > clock]  # fmt: skip

    def queue_of(rows: list[dict]) -> list[dict]:
        """Waiting people in the order they will be called."""
        clock, grace = now().strftime("%H:%M"), timedelta(minutes=number("phut_moi_khung", 5, 240))

        def turn(v):
            if not v["slot"]:
                return (1, "", v["ticket"])
            if v["slot"] > clock:
                return (2, v["slot"], v["ticket"])
            late = (datetime.strptime(v["slot"], "%H:%M") + grace).strftime("%H:%M") < v["arrived_at"][11:16]
            return (1, "", v["ticket"]) if late else (0, v["slot"], v["ticket"])

        return sorted((v for v in rows if v["status"] == "waiting"), key=turn)

    def of_today() -> list[dict]:
        return db.all("SELECT * FROM visits WHERE day = ? ORDER BY slot, ticket", today())

    def new_visit(**values) -> tuple[str, str]:
        code, secret = f"LH-{now():%y%m}-{short_code(5)}", f"{secrets.randbelow(10**6):06d}"
        row = {"code": code, "secret": secret, "created_at": stamp(), **values}
        db.run(f"INSERT INTO visits ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", *row.values())
        return code, secret

    def next_ticket() -> int:
        return (db.one("SELECT MAX(ticket) AS n FROM visits WHERE day = ?", today())["n"] or 0) + 1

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

    def tidy():
        """Close what past days left open, and erase personal details once their days are over."""
        db.run("UPDATE visits SET status = 'missed' WHERE day < ? AND status IN ('booked', 'waiting')", today())
        db.run("UPDATE visits SET status = 'done' WHERE day < ? AND status = 'serving'", today())
        # Asked directly: when Desktiny does not answer, nothing may be erased by a default.
        days = app.desktiny.settings().get("so_ngay_luu")
        days = int(DEFAULTS["so_ngay_luu"] if days in (None, "") else days)
        if days > 0:
            db.run("UPDATE visits SET full_name = '', phone = '', note = '', comment = '' WHERE day < ? AND (full_name <> '' OR phone <> '' "
                   "OR note <> '' OR comment <> '')", (now().date() - timedelta(days=days)).isoformat())  # fmt: skip

    # ---- Public pages -----------------------------------------------------------------------------------

    @app.route("GET", "/cong")
    @app.route("GET", "/cong/")
    def portal(request):
        return Response(302, b"", "text/plain", {"Location": "dat-lich.html" if request.path.endswith("/") else "cong/dat-lich.html"})

    def allow(request):
        if not reads.allow(request.client_ip or "?"):
            raise HttpError(429, "Bạn mở quá nhiều lần; thử lại sau ít phút.", "too_many")

    def ready():
        """Without the settings the default hours would open days off: better no booking for a while."""
        config()
        if not app.settings_known:
            raise HttpError(503, "Trang đặt lịch chưa sẵn sàng; thử lại sau ít phút.", "not_ready")

    @app.route("GET", "/cong/api/lich")
    def calendar(request):
        allow(request)
        ready()
        return {"co_quan": config()["ten_co_quan"], "dich_vu": services(), "phut": number("phut_moi_khung", 5, 240),
                "ngay": [{"ngay": d, "gio": times(d)} for d in open_days()], "cau_hoi": challenge.new()}  # fmt: skip

    @app.route("POST", "/cong/api/dat")
    def book(request):
        ready()
        body = request.json()
        if not challenge.passed(body):
            raise HttpError(422, "Câu trả lời kiểm tra chưa đúng; trả lời câu mới rồi gửi lại.", "challenge_failed")
        values = {"service": str(body.get("dich_vu", "")).strip(), "day": str(body.get("ngay", "")), "slot": str(body.get("gio", "")),
                  "full_name": " ".join(str(body.get("ho_ten", "")).split())[:120], "phone": phone(body.get("so_dien_thoai")),
                  "note": str(body.get("ghi_chu", "")).strip()[:500]}  # fmt: skip
        if values["service"] not in services():
            raise HttpError(422, "Chọn việc cần làm trong danh sách.")
        if len(values["full_name"]) < 2:
            raise HttpError(422, "Nhập họ và tên.")
        if not values["phone"]:
            raise HttpError(422, "Số điện thoại chưa đúng.")
        if not bookings.allow(request.client_ip or "?"):
            raise HttpError(429, "Bạn đã đặt nhiều lần trong giờ qua; thử lại sau.", "too_many")
        with db.transaction():  # the place must still be free when it is taken
            if db.one("SELECT COUNT(*) AS n FROM visits WHERE phone = ? AND status = 'booked' AND day >= ?", values["phone"], today())["n"] >= OPEN_PER_PHONE:
                raise HttpError(409, f"Số điện thoại này đang có {OPEN_PER_PHONE} lịch hẹn; huỷ bớt rồi đặt lại.", "too_many_open")
            free = {t["gio"]: t["con"] for t in times(values["day"])} if values["day"] in open_days() else {}
            if not free.get(values["slot"]):
                raise HttpError(409, "Giờ này vừa hết chỗ hoặc đã qua; chọn giờ khác.", "slot_full")
            code, secret = new_visit(status="booked", **values)
            queue("da_dat_lich", {"ma_lich": code, "dich_vu": values["service"], "ngay": values["day"], "gio": values["slot"], "ho_ten": values["full_name"],
                                  "so_dien_thoai": values["phone"], "ghi_chu": values["note"]}, f"dat:{code}")  # fmt: skip
        flush()
        return {"ma": code, "ma_bi_mat": secret, "dich_vu": values["service"], "ngay": values["day"], "gio": values["slot"], "co_quan": config()["ten_co_quan"]}

    def opened(request, body: dict) -> dict:
        """The visit whose code and secret the body holds."""
        row = db.one("SELECT * FROM visits WHERE code = ?", str(body.get("ma", "")).strip().upper())
        if not lookups.allow(request.client_ip or "?") or (row and wrong.full(row["code"])):
            raise HttpError(429, "Bạn thử quá nhiều lần; thử lại sau.", "too_many")
        if not row or not hmac.compare_digest(row["secret"].encode(), str(body.get("ma_bi_mat", "")).strip().encode()):
            if row:  # only real codes get a counter, so random codes cannot grow the table of counters
                wrong.allow(row["code"])
            raise HttpError(404, "Mã lịch hẹn hoặc mã bí mật không đúng.")
        return row

    def shown(row: dict) -> dict:
        """What the holder of the code sees: the visit and the turn, nothing about the person."""
        with db.transaction():  # the visit and the queue as they are at one moment
            row = db.one("SELECT * FROM visits WHERE id = ?", row["id"])
            waiting = [v["id"] for v in queue_of(of_today())]
        ahead = waiting.index(row["id"]) if row["id"] in waiting else None
        return {"co_quan": config()["ten_co_quan"], "ma": row["code"], "dich_vu": row["service"], "ngay": row["day"], "gio": row["slot"],
                "trang_thai": row["status"], "nhan": STATUS[row["status"]], "so": row["ticket"], "quay": row["counter"], "con_truoc": ahead,
                "phut": number("phut_moi_khung", 5, 240), "da_cham": row["rating"]}  # fmt: skip

    @app.route("POST", "/cong/api/xem")
    def look(request):
        return shown(opened(request, request.json()))

    @app.route("POST", "/cong/api/huy")
    def cancel(request):
        row = opened(request, request.json())
        with db.transaction():
            if db.one("SELECT status FROM visits WHERE id = ?", row["id"])["status"] != "booked":
                raise HttpError(409, "Lịch hẹn này không còn huỷ được.", "not_booked")
            db.run("UPDATE visits SET status = 'cancelled' WHERE id = ?", row["id"])
        return shown(db.one("SELECT * FROM visits WHERE id = ?", row["id"]))

    @app.route("POST", "/cong/api/danh-gia")
    def rate(request):
        body = request.json()
        row, score = opened(request, body), body.get("diem")
        if type(score) is not int or not 1 <= score <= 5:
            raise HttpError(422, "Chọn từ 1 đến 5 điểm.")
        comment = str(body.get("y_kien", "")).strip()[:1000]
        with db.transaction():
            current = db.one("SELECT status, rating FROM visits WHERE id = ?", row["id"])
            if current["status"] != "done" or current["rating"]:
                raise HttpError(409, "Chỉ chấm điểm một lần, sau khi đã làm xong ở quầy.", "not_ratable")
            db.run("UPDATE visits SET rating = ?, comment = ? WHERE id = ?", score, comment, row["id"])
            if score <= 2:
                queue("danh_gia_thap", {"ma_lich": row["code"], "dich_vu": row["service"], "ngay": row["day"], "diem": score, "y_kien": comment},
                      f"cham:{row['code']}")  # fmt: skip
        flush()
        return shown(db.one("SELECT * FROM visits WHERE id = ?", row["id"]))

    @app.route("GET", "/cong/api/bang")
    def board(request):
        allow(request)
        rows = of_today()
        called = sorted((v for v in rows if v["status"] == "serving"), key=lambda v: v["called_at"], reverse=True)
        return {"co_quan": config()["ten_co_quan"], "goi": [{"so": v["ticket"], "quay": v["counter"], "luc": v["called_at"]} for v in called],
                "tiep": [v["ticket"] for v in queue_of(rows)[:6]], "dang_cho": sum(v["status"] == "waiting" for v in rows)}  # fmt: skip

    # ---- The counter --------------------------------------------------------------------------------------

    def desk() -> dict:
        rows = of_today()
        keep = ("id", "code", "slot", "service", "full_name", "phone", "note", "status", "ticket", "counter", "staff", "arrived_at", "called_at")
        brief = lambda found: [{k: v[k] for k in keep} for v in found]  # noqa: E731
        return {"now": stamp(), "counters": number("so_quay", 1, 50), "services": services(), "waiting": brief(queue_of(rows)),
                "serving": brief(v for v in rows if v["status"] == "serving"), "booked": brief(v for v in rows if v["status"] == "booked"),
                "missed": brief(v for v in rows if v["status"] == "missed"), "done": sum(v["status"] == "done" for v in rows)}  # fmt: skip

    def staff_route(path: str):
        """A counter action: only for the people listed, one at a time, answered with the counter's new state."""

        def wrap(handler):
            @app.route("POST", path, viewer=True)
            def run(request):
                require_listed(app, request, "nguoi_truc_quay")
                with db.transaction():
                    handler(request.json(), request.viewer["user"])
                return desk()

            return run

        return wrap

    def visit(body: dict, *allowed: str) -> dict:
        row = db.one("SELECT * FROM visits WHERE id = ? AND day = ?", int(body.get("id") or 0), today())
        if not row:
            raise HttpError(404, "Không có lượt này trong hôm nay.", "not_found")
        if row["status"] not in allowed:
            raise HttpError(409, f"Lượt này đang ở tình trạng “{STATUS[row['status']]}”; người khác có thể vừa bấm.", "wrong_state")
        return row

    @app.route("GET", "/api/quay", viewer=True)
    def counter(request):
        require_listed(app, request, "nguoi_truc_quay")
        return desk()

    @staff_route("/api/quay/den")
    def arrive(body, user):
        row = visit(body, "booked", "missed")
        db.run("UPDATE visits SET status = 'waiting', ticket = ?, arrived_at = ?, counter = NULL, called_at = NULL WHERE id = ?", next_ticket(), stamp(), row["id"])

    @staff_route("/api/quay/khach")
    def walk_in(body, user):
        if body.get("dich_vu") not in services():
            raise HttpError(422, "Chọn việc cần làm trong danh sách.")
        new_visit(status="waiting", day=today(), service=body["dich_vu"], full_name=" ".join(str(body.get("ho_ten", "")).split())[:120],
                  ticket=next_ticket(), arrived_at=stamp())  # fmt: skip

    @staff_route("/api/quay/goi")
    def call_next(body, user):
        at = int(body.get("quay") or 0)
        if not 1 <= at <= number("so_quay", 1, 50):
            raise HttpError(422, "Chọn quầy của bạn.")
        rows = of_today()
        busy = next((v for v in rows if v["status"] == "serving" and v["counter"] == at), None)
        if busy:
            raise HttpError(409, f"Quầy {at} đang làm cho số {busy['ticket']}; bấm Xong hoặc Vắng trước.", "counter_busy")
        waiting = queue_of(rows)
        if not waiting:
            raise HttpError(409, "Không còn ai đang chờ.", "nobody")
        db.run("UPDATE visits SET status = 'serving', counter = ?, called_at = ?, staff = ? WHERE id = ?", at, stamp(), user["display_name"], waiting[0]["id"])

    @staff_route("/api/quay/xong")
    def finish(body, user):
        db.run("UPDATE visits SET status = 'done', done_at = ? WHERE id = ?", stamp(), visit(body, "serving")["id"])

    @staff_route("/api/quay/vang")
    def miss(body, user):
        db.run("UPDATE visits SET status = 'missed' WHERE id = ?", visit(body, "serving", "waiting")["id"])

    @app.route("POST", "/events", signed=True)
    def events(request):
        if request.json().get("type") == "plugin.settings.changed":
            app.forget_settings()
        return Response(202, b"{}")

    # ---- Administration -------------------------------------------------------------------------------------

    @app.route("GET", "/api/quan-tri", admin=True)
    def overview(request):
        since = (now().date() - timedelta(days=29)).isoformat()
        rows = db.all("SELECT * FROM visits WHERE day >= ? AND day <= ?", since, today())
        waits = sorted((datetime.fromisoformat(v["called_at"]) - datetime.fromisoformat(v["arrived_at"])).total_seconds() / 60
                       for v in rows if v["called_at"] and v["arrived_at"])  # fmt: skip
        due = [v for v in rows if v["slot"] and v["status"] in ("done", "missed", "serving")]
        rated = [v for v in rows if v["rating"]]
        kinds = {s: sum(v["service"] == s and v["status"] == "done" for v in rows) for s in {v["service"] for v in rows}}
        return {
            "done": sum(v["status"] == "done" for v in rows),
            "wait": {"median": round(waits[len(waits) // 2]), "longest": round(waits[-1])} if waits else None,
            "no_show": round(100 * sum(v["status"] == "missed" for v in due) / len(due)) if due else None,
            "rating": {"average": round(sum(v["rating"] for v in rated) / len(rated), 1), "count": len(rated)} if rated else None,
            "services": sorted(kinds.items(), key=lambda item: -item[1]),
            "comments": [{"day": v["day"], "service": v["service"], "rating": v["rating"], "comment": v["comment"]}
                         for v in sorted(rated, key=lambda v: v["day"], reverse=True) if v["comment"]][:50],
            "ahead": db.all("SELECT day, COUNT(*) AS n FROM visits WHERE day >= ? AND status = 'booked' GROUP BY day ORDER BY day", today()),
            "open": bool(open_days() and slots_of(str(config()["gio_lam"]), number("phut_moi_khung", 5, 240))),
            "waiting": db.one("SELECT COUNT(*) AS n FROM outbox")["n"],
        }  # fmt: skip

    @app.route("GET", "/api/quan-tri/phan-cong", admin=True)
    def assigned_people(request):
        return assignment(app, request, "nguoi_truc_quay")

    @app.route("POST", "/api/quan-tri/phan-cong", admin=True)
    def pick_people(request):
        """The admin page's pick of names; it replaces the ids typed in Cấu hình."""
        return save_assignment(app, request, "nguoi_truc_quay")

    app.flush, app.tidy = flush, tidy
    if app.settings.token:
        app.every(lambda: 60, flush)
        app.every(lambda: 3600, tidy)
    return app


if __name__ == "__main__":
    build().run(9211)
