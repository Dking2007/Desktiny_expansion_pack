# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Lịch hẹn và quầy tiếp dân: places are never given twice, the queue is fair, the public pages show nobody's name."""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from conftest import call, load

VN = timezone(timedelta(hours=7))
PERSON = {"dich_vu": "Chứng thực", "ho_ten": "Phạm Thị Hoa", "so_dien_thoai": "0912 345 678", "ghi_chu": "Sao y 3 bản"}


@pytest.fixture
def clock():
    return [datetime(2026, 12, 7, 8, 10, tzinfo=VN)]  # a Monday


@pytest.fixture
def app(make_app, desktiny, clock):
    desktiny.settings = {"nguoi_truc_quay": "u-an, u-binh", "so_cho_moi_khung": 2, "ngay_nghi": "09/12/2026", "so_ngay_luu": 30}
    return make_app("lich-hen", now=lambda: clock[0])


def book(app, gio="08:30", ngay="2026-12-07", ip="10.0.0.1", **more):
    asked = app.handle("GET", "/cong/api/lich").data["cau_hoi"]
    answer = {"cau_hoi_id": asked["id"], "tra_loi": str(sum(map(int, re.findall(r"\d+", asked["noi_dung"]))))}
    return app.handle("POST", "/cong/api/dat", {}, json.dumps({**PERSON, "ngay": ngay, "gio": gio, **answer, **more}).encode(), ip)


def desk(app, path="", body=None, session="phien-an"):
    return call(app, "POST" if path else "GET", f"/api/quay{path}", body if path else None, session=session)


def holder(app, path, booked, **more):
    return call(app, "POST", f"/cong/api/{path}", {"ma": booked["ma"], "ma_bi_mat": booked["ma_bi_mat"], **more})


def test_only_open_days_and_times_with_room_are_offered(app):
    days = app.handle("GET", "/cong/api/lich").data["ngay"]
    assert [d["ngay"] for d in days[:4]] == ["2026-12-07", "2026-12-08", "2026-12-10", "2026-12-11"]  # the 9th is a day off
    assert all(datetime.fromisoformat(d["ngay"]).weekday() < 5 for d in days)
    today, tomorrow = days[0]["gio"], days[1]["gio"]
    assert today[0] == {"gio": "08:30", "con": 2} and tomorrow[0]["gio"] == "07:30" and tomorrow[-1]["gio"] == "16:00"
    assert {t["gio"] for t in tomorrow} & {"11:30", "12:00", "13:00"} == set()
    slots_of = load("lich-hen").slots_of
    assert slots_of("7:30-8:30; hỏng; 25:00-26:00; 9:00-9:20", 30) == ["07:30", "08:00"]


def test_days_off_stay_closed_while_desktiny_is_silent(make_app, desktiny, clock):
    def silent(token):
        raise OSError("không tới được Desktiny")

    desktiny.settings = {"ngay_nghi": "07/12/2026"}
    started = make_app("lich-hen", now=lambda: clock[0])
    answers, started.client_factory = started.client_factory, silent
    assert call(started, "GET", "/cong/api/lich").status == 503  # the defaults would open the day off
    started.client_factory = answers
    started.forget_settings()
    assert call(started, "GET", "/cong/api/lich").data["ngay"][0]["ngay"] == "2026-12-08"
    started.client_factory = silent
    started.forget_settings()
    assert call(started, "GET", "/cong/api/lich").data["ngay"][0]["ngay"] == "2026-12-08"  # the last settings still serve


def test_a_place_is_never_given_twice(app):
    assert book(app, ip="1").status == 200 and book(app, ip="2", so_dien_thoai="0912345679").status == 200
    full = book(app, ip="3", so_dien_thoai="0912345670")
    assert full.status == 409 and full.data["error"] == "slot_full"
    assert book(app, "07:30", ip="4").status == book(app, "08:30", "2026-12-09", ip="5").status == 409  # past; day off
    assert book(app, "08:45", ip="6").status == 409  # not a time of the office
    assert book(app, "09:00", ip="7").status == 200
    assert book(app, "09:30", ip="8").data["error"] == "too_many_open"  # the third for one telephone number


def test_the_booking_form_refuses_robots_and_bad_details(app):
    assert book(app, tra_loi="99").data["error"] == "challenge_failed"
    assert book(app, dich_vu="Không có").status == book(app, ho_ten=" ").status == book(app, so_dien_thoai="12").status == 422
    for i in range(5):
        book(app, "10:00", so_dien_thoai=f"09000000{i:02d}")
    assert book(app, "10:30").status == 429


def test_the_holder_sees_the_turn_and_cancels_and_a_wrong_secret_opens_nothing(app, desktiny):
    booked = book(app).data
    event = desktiny.calls[-1]
    assert event[2][0] == "da_dat_lich" and event[2][1]["ho_ten"] == "Phạm Thị Hoa" and event[3]["key"] == f"dat:{booked['ma']}"
    assert holder(app, "xem", {**booked, "ma_bi_mat": "000000" if booked["ma_bi_mat"] != "000000" else "1"}).status == 404
    seen = holder(app, "xem", booked)
    assert seen.data["trang_thai"] == "booked" and "Hoa" not in seen.body.decode() and "0912" not in seen.body.decode()
    assert holder(app, "huy", booked).data["trang_thai"] == "cancelled" and holder(app, "huy", booked).status == 409
    assert app.handle("GET", "/cong/api/lich").data["ngay"][0]["gio"][0]["con"] == 2  # the place is free again
    assert app.handle("GET", f"/cong/api/xem?ma={booked['ma']}&ma_bi_mat={booked['ma_bi_mat']}").status in (404, 405)


def test_secrets_cannot_be_tried_out_and_looking_often_is_fine(app):
    booked = book(app).data
    assert {holder(app, "xem", booked).status for _ in range(60)} == {200}  # the page refreshes itself while waiting
    tried = [holder(app, "xem", {**booked, "ma_bi_mat": f"x{i}"}).status for i in range(12)]
    assert tried == [404] * 10 + [429] * 2 and holder(app, "xem", booked).status == 429


def test_the_queue_takes_booked_people_at_their_time_then_arrivals(app, clock):
    late, early, punctual = (book(app, gio, ip=gio, so_dien_thoai=f"09123456{i}0").data for i, gio in enumerate(("08:30", "10:00", "09:00")))
    ids = {v["code"]: v["id"] for v in desk(app).data["booked"]}
    desk(app, "/den", {"id": ids[early["ma"]]})  # number 1, an hour and a half early
    desk(app, "/khach", {"dich_vu": "Việc khác"})  # number 2
    clock[0] = clock[0].replace(hour=9, minute=5)
    desk(app, "/den", {"id": ids[punctual["ma"]]})  # number 3, at the time booked
    desk(app, "/khach", {"dich_vu": "Việc khác"})  # number 4
    desk(app, "/den", {"id": ids[late["ma"]]})  # number 5, after 08:30–09:00 was over
    assert [v["ticket"] for v in desk(app).data["waiting"]] == [3, 2, 4, 5, 1]
    assert holder(app, "xem", late).data["con_truoc"] == 3
    called = desk(app, "/goi", {"quay": 1}).data["serving"]
    assert [(v["ticket"], v["counter"]) for v in called] == [(3, 1)]
    assert desk(app, "/goi", {"quay": 1}).data["error"] == "counter_busy"
    assert [v["ticket"] for v in desk(app, "/goi", {"quay": 2}, session="phien-binh").data["serving"]] == [2, 3]
    assert desk(app, "/goi", {"quay": 9}).status == 422
    board = app.handle("GET", "/cong/api/bang")
    assert {(c["so"], c["quay"]) for c in board.data["goi"]} == {(3, 1), (2, 2)} and board.data["tiep"] == [4, 5, 1]
    assert "Hoa" not in board.body.decode() and "LH-" not in board.body.decode()


def test_only_people_assigned_to_the_counter_see_and_call(app, desktiny):
    assert desk(app, session="phien-qt").status == desk(app, "/goi", {"quay": 1}, session="phien-qt").status == 403
    desktiny.settings["nguoi_truc_quay"] = ""
    app.forget_settings()
    assert desk(app).data["error"] == "not_assigned"


def test_a_visit_is_rated_once_after_it_is_done_and_a_low_rating_is_an_event(app, desktiny, clock):
    booked = book(app).data
    visit = desk(app).data["booked"][0]["id"]
    assert holder(app, "danh-gia", booked, diem=1).status == 409  # not yet
    desk(app, "/den", {"id": visit})
    assert desk(app, "/den", {"id": visit}).data["error"] == "wrong_state"
    clock[0] += timedelta(minutes=12)
    assert desk(app, "/xong", {"id": visit}).status == 409
    desk(app, "/goi", {"quay": 1})
    assert desk(app, "/xong", {"id": visit}).data["done"] == 1
    assert holder(app, "danh-gia", booked, diem=6).status == holder(app, "danh-gia", booked, diem=True).status == 422
    assert holder(app, "danh-gia", booked, diem=2, y_kien="Chờ lâu").data["da_cham"] == 2
    assert holder(app, "danh-gia", booked, diem=5).status == 409
    low = desktiny.calls[-1]
    assert low[2][0] == "danh_gia_thap" and low[2][1]["y_kien"] == "Chờ lâu" and "ho_ten" not in low[2][1]
    figures = call(app, "GET", "/api/quan-tri", session="phien-qt").data
    assert figures["wait"] == {"median": 12, "longest": 12} and figures["rating"] == {"average": 2.0, "count": 1} and figures["no_show"] == 0
    assert call(app, "GET", "/api/quan-tri", session="phien-an").status == 403


def test_past_days_are_closed_and_personal_details_erased_but_figures_stay(app, desktiny, clock):
    booked = book(app).data
    missed = desk(app, "/den", {"id": desk(app).data["booked"][0]["id"]}).data["waiting"][0]["id"]
    desk(app, "/vang", {"id": missed})
    assert desk(app, "/den", {"id": missed}).data["waiting"][0]["ticket"] == 2  # came back: the next number
    clock[0] += timedelta(days=31)
    working = app.client_factory
    app.client_factory = lambda token: (_ for _ in ()).throw(OSError("mất mạng"))
    with pytest.raises(OSError):
        app.tidy()
    assert app.store.one("SELECT full_name FROM visits")["full_name"] == "Phạm Thị Hoa"
    app.client_factory = working
    app.tidy()
    row = app.store.one("SELECT * FROM visits")
    assert (row["full_name"], row["phone"], row["note"], row["status"]) == ("", "", "", "missed") and row["code"] == booked["ma"]
    assert "Phạm Thị Hoa".encode() not in open(app.store.path, "rb").read()


def test_bookings_are_kept_and_resent_when_desktiny_is_down(app, desktiny):
    from conftest import FakeClient

    from desktiny_plugin import PluginError

    class Down(FakeClient):
        def send_event(self, *args, **kwargs):
            raise PluginError(503, "down", "x")

    working = app.client_factory
    app.client_factory = lambda token: Down(desktiny, token)
    assert book(app).status == 200
    app.client_factory = working
    app.flush()
    app.flush()
    assert [c[0] for c in desktiny.calls].count("send_event") == 1


def test_the_counter_leads_to_a_new_dossier_and_the_home_page_shows_the_counter(app):
    """The person served at the counter gets a dossier in one click; the home page says where to start."""
    plugin = next(Path(__file__).resolve().parents[1].glob("expansion/*/plugins/lich-hen"))
    manifest = json.loads((plugin / "desktiny-plugin.json").read_text(encoding="utf-8"))
    assert {"slot": "home.widget", "title": "Quầy hôm nay", "url": "/ui/widget.html", "height": 300} in manifest["ui"]
    assert manifest["permissions"] == ["people.list"], "no new permission"
    assert "/cases?create=1" in (plugin / "ui/quay.html").read_text(encoding="utf-8")
    page = app.handle("GET", "/ui/widget.html")
    text = page.body.decode("utf-8")
    assert page.status == 200
    for step in ("Gọi số", "Lập hồ sơ", "Theo dõi hạn", "Bạn chưa được phân trực quầy", "Chưa xem được số liệu của quầy"):
        assert step in text, step
