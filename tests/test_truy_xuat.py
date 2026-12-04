# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Truy xuất nguồn gốc: the diary only grows, publishing goes through the flow step, the seal tells a rewritten database."""

import base64
import json
import math
import re
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from conftest import call, load, signed

from mo_rong import Window, qr
from mo_rong.cong import Challenge, phone

VN = timezone(timedelta(hours=7))
NOW = datetime(2026, 12, 5, 9, 0, tzinfo=VN)
PICTURE = base64.b64encode(b"\xff\xd8\xff" + b"anh" * 20).decode()
PRODUCT = {"code": "GOM", "name": "Bình gốm men lam", "producer": "HTX Gốm Mẫu", "address": "Làng Mẫu", "place_code": "XUONG-01",
           "standards": "TCCS 01:2026", "image": PICTURE, "stages": [
               {"name": "Nhập đất", "kind": "nguyen_lieu", "required": True},
               {"name": "Nung", "kind": "san_xuat", "required": True, "sensor": True},
               {"name": "Giao hàng", "kind": "giao_hang", "required": False}]}  # fmt: skip


def curve(shift=0.0, count=90):
    return [{"at": f"{i}", "value": round(700 + 500 * math.sin(i / 30) + shift * math.sin(i * 1.7), 1)} for i in range(count)]


@pytest.fixture
def app(make_app, desktiny):
    desktiny.settings = {"nguoi_ghi_nhat_ky": "u-an", "dia_chi_cong": "https://truy-xuat.vi-du.vn/", "so_ngay_luu": 90}
    made = make_app("truy-xuat", now=lambda: NOW, fetch=lambda device, *_: curve(*made.kiln.get(device, (0.0,))))
    made.kiln = {}
    return made


def product(app, **changes):
    response = call(app, "POST", "/api/quan-tri/san-pham", {**PRODUCT, **changes}, session="phien-qt")
    assert response.status == 200, response.body
    return next(p for p in call(app, "GET", "/api/lo", session="phien-an").data["products"] if p["code"] == changes.get("code", "GOM"))["id"]


def lot(app, product_id):
    response = call(app, "POST", "/api/lo", {"san_pham": product_id, "so_luong": "120 chiếc"}, session="phien-an")
    assert response.status == 200, response.body
    return response.data["code"]


def write(app, code, stage, session="phien-an", at="2026-12-04T08:00", **more):
    return call(app, "POST", f"/api/lo/{code}/nhat-ky", {"cong_doan": stage, "luc": at, **more}, session=session)


SENSOR = {"thiet_bi": "lo-nung-1", "chi_so": "nhiet_do", "tu": "2026-12-03T20:00", "den": "2026-12-04T06:00"}


def publish(app, code):
    body = {"config": {"ma_lo": code}, "subject": {"type": "case", "id": "hs-1"}}
    return signed(app, "/nodes/cong-bo-lo", body).data


def ready(app, product_id=None):
    code = lot(app, product_id or product(app))
    assert write(app, code, "Nhập đất", at="2026-12-01T08:00").status == 200
    assert write(app, code, "Nung", cam_bien=SENSOR).status == 200
    return code


def public(app, code, **kw):
    return call(app, "GET", f"/cong/api/lo/{code}", **kw)


def test_only_assigned_people_write_and_only_past_work(app, desktiny):
    code = lot(app, product(app))
    assert re.fullmatch(r"GOM-2612-[2-9A-HJ-NP-Z]{4}", code) and len(code) <= 20  # GS1 lot numbers hold 20 characters
    assert write(app, code, "Nhập đất", session="phien-binh").status == 403
    assert write(app, code, "Không có").status == 422
    assert write(app, code, "Nhập đất", at="2026-12-06T08:00").status == 422
    assert write(app, code, "Nhập đất", at="hôm qua").status == 422
    desktiny.settings["nguoi_ghi_nhat_ky"] = ""
    app.forget_settings()
    assert write(app, code, "Nhập đất").data["error"] == "not_assigned"


def test_a_lot_opens_to_buyers_only_through_the_flow_step_and_only_when_complete(app):
    code = lot(app, product(app, standards="", place_code=""))
    assert public(app, code).status == public(app, "GOM-2612-ZZZZ").status == 404  # a draft looks like no lot at all
    assert call(app, "POST", "/nodes/cong-bo-lo", {"config": {"ma_lo": code}}).status == 401  # unsigned
    write(app, code, "Nhập đất")
    write(app, code, "Nung")
    refused = publish(app, code)
    assert refused["branch"] == "error"
    for gap in ("Tiêu chuẩn áp dụng", "Mã địa điểm", "“Nung” chưa có số đo"):
        assert gap in refused["message"]
    assert publish(app, "GOM-KHONG-CO")["branch"] == "error"

    code = ready(app, product(app, code="GOM2"))
    done = publish(app, code)
    assert done["branch"] == "success" and done["output"]["dia_chi"] == f"https://truy-xuat.vi-du.vn/cong/lo.html?ma={code}"
    assert publish(app, code)["output"] == done["output"]  # a repeated call changes nothing
    page = public(app, code)
    assert page.status == 200 and page.data["dau_niem"] == done["output"]["dau_niem"] and page.data["chuoi_nguyen"]
    assert "Nguyễn Văn An" not in page.body.decode() and "u-an" not in page.body.decode() and "lo-nung-1" not in page.body.decode()


def test_the_approver_and_the_buyer_see_the_same_version(app):
    def step(name, **config):
        return signed(app, f"/nodes/{name}", {"config": config, "subject": {"type": "case", "id": "hs-1"}}).data

    code = lot(app, product(app))
    write(app, code, "Nhập đất", at="2026-12-01T08:00")
    short = step("kiem-lo", ma_lo=code)
    assert short["branch"] == "error" and "Nung" in short["output"]["con_thieu"]
    assert step("kiem-lo", ma_lo="KHONG-CO")["branch"] == "error"
    write(app, code, "Nung", cam_bien=SENSOR)
    checked = step("kiem-lo", ma_lo=code)
    assert checked["branch"] == "success" and checked["output"]["san_pham"] == "Bình gốm men lam"
    write(app, code, "Nung", ghi_chu="Thêm sau khi người duyệt đã xem", cam_bien=SENSOR)
    late = step("cong-bo-lo", ma_lo=code, ban_kiem=checked["output"]["ban_kiem"])
    assert late["branch"] == "error" and "đã thay đổi" in late["message"] and public(app, code).status == 404
    assert step("cong-bo-lo", ma_lo=code, ban_kiem=step("kiem-lo", ma_lo=code)["output"]["ban_kiem"])["branch"] == "success"


def test_a_published_lot_takes_only_deliveries_and_keeps_its_product_as_approved(app):
    code = ready(app)
    seal = publish(app, code)["output"]["dau_niem"]
    assert write(app, code, "Nhập đất").status == 409
    assert write(app, code, "Giao hàng").status == 200
    stored = next(p for p in call(app, "GET", "/api/quan-tri", session="phien-qt").data["products"])
    edited = {**PRODUCT, "id": stored["id"], "name": "Tên khác", "image": base64.b64encode(b"\x89PNG" + b"x" * 9).decode()}
    assert call(app, "POST", "/api/quan-tri/san-pham", edited, session="phien-qt").status == 200
    page = public(app, code).data
    assert page["san_pham"]["name"] == "Bình gốm men lam" and page["dau_niem"] == seal and len(page["nhat_ky"]) == 3
    assert call(app, "GET", f"/cong/api/anh/{code}").content_type == "image/jpeg"


def test_the_diary_cannot_be_changed_and_a_rewritten_one_shows(app):
    code = ready(app)
    seal = publish(app, code)["output"]["dau_niem"]
    for statement in ("UPDATE entries SET note = 'x'", "DELETE FROM entries"):
        with pytest.raises(sqlite3.Error):
            app.store.run(statement)
    # Somebody holding the database file can drop the triggers; the chain then no longer fits.
    app.store.run("DROP TRIGGER entries_fixed")
    app.store.run("UPDATE entries SET at = '2026-11-01T08:00:00+07:00' WHERE seq = 1")
    assert public(app, code).data["chuoi_nguyen"] is False
    # Even with every hash worked out again, the seal differs from the one printed on the labels.
    server, prev = load("truy-xuat"), ""
    for row in app.store.all("SELECT * FROM entries ORDER BY seq"):
        entry = {**row, "sensor": json.loads(row["sensor"]), "prev": prev}
        app.store.run("UPDATE entries SET prev = ?, hash = ? WHERE seq = ?", prev, server.entry_hash(entry), row["seq"])
        prev = server.entry_hash(entry)
    page = public(app, code).data
    assert page["chuoi_nguyen"] is True and page["dau_niem"] != seal


def test_a_recording_used_for_two_firings_is_flagged_but_one_firing_may_hold_two_lots(app):
    product_id = product(app)
    first, second, third, fourth = (lot(app, product_id) for _ in range(4))
    write(app, first, "Nung", cam_bien=SENSOR)
    flags = lambda response: response.data["entries"][-1]["sensor"]["giong_lo"]  # noqa: E731
    assert flags(write(app, second, "Nung", cam_bien=SENSOR)) == []  # the same hours in the same kiln
    other = {**SENSOR, "tu": "2026-12-01T20:00", "den": "2026-12-02T06:00"}
    assert flags(write(app, third, "Nung", cam_bien=other)) == sorted([first, second])
    app.kiln["lo-nung-2"] = (25.0,)  # a real second firing: same shape, its own noise
    assert flags(write(app, fourth, "Nung", cam_bien={**other, "thiet_bi": "lo-nung-2"})) == []
    assert write(app, fourth, "Nung", cam_bien={**other, "den": "2026-11-30T06:00"}).status == 422


def test_a_buyer_reports_a_problem_and_the_lot_is_recalled(app, desktiny):
    code = ready(app)
    publish(app, code)

    def send(**more):
        challenge = public(app, code).data["cau_hoi"]
        total = sum(map(int, re.findall(r"\d+", challenge["noi_dung"])))
        body = {"ma_lo": code, "noi_dung": "Bình bị nứt ở đáy", "cau_hoi_id": challenge["id"], "tra_loi": str(total), **more}
        return call(app, "POST", "/cong/api/bao", body)

    assert send(tra_loi="99").data["error"] == "challenge_failed"
    assert send(so_dien_thoai="abc").status == 422
    assert send(noi_dung="ngắn").status == 422
    assert send(so_dien_thoai="0912 345 678").status == 200
    event = [c for c in desktiny.calls if c[0] == "send_event"][0]
    assert event[2][0] == "phan_anh_san_pham" and event[2][1]["ma_lo"] == code and event[2][1]["so_dien_thoai"] == "0912345678"
    assert [send().status for _ in range(6)][-1] == 429

    assert call(app, "POST", "/api/quan-tri/thu-hoi", {"ma_lo": code, "ly_do": "Men chưa đạt"}, session="phien-an").status == 403
    assert call(app, "POST", "/api/quan-tri/thu-hoi", {"ma_lo": code, "ly_do": ""}, session="phien-qt").status == 422
    assert call(app, "POST", "/api/quan-tri/thu-hoi", {"ma_lo": code, "ly_do": "Men chưa đạt"}, session="phien-qt").status == 200
    assert call(app, "POST", "/api/quan-tri/thu-hoi", {"ma_lo": code, "ly_do": "Men chưa đạt"}, session="phien-qt").status == 409
    page = public(app, code).data
    assert page["trang_thai"] == "recalled" and page["ly_do"] == "Men chưa đạt"
    assert write(app, code, "Giao hàng").status == 409 and publish(app, code)["branch"] == "error"
    assert desktiny.calls[-1][2][0] == "thu_hoi_lo" and desktiny.calls[-1][3]["key"] == f"thu-hoi:{code}"


def test_reports_are_erased_after_their_days_and_never_when_desktiny_is_silent(app, desktiny):
    app.store.run("INSERT INTO reports (lot, content, phone, at) VALUES ('X', 'cũ', '0912345678', ?)", (NOW - timedelta(days=91)).isoformat())
    working = desktiny.client
    app.client_factory = lambda token: (_ for _ in ()).throw(OSError("mất mạng"))
    with pytest.raises(OSError):
        app.erase()
    assert app.store.one("SELECT COUNT(*) AS n FROM reports")["n"] == 1
    app.client_factory = working
    app.erase()
    assert app.store.one("SELECT COUNT(*) AS n FROM reports")["n"] == 0


def test_gtin_is_checked_never_made_up_and_gives_a_digital_link(app):
    bad = call(app, "POST", "/api/quan-tri/san-pham", {**PRODUCT, "gtin": "8936001230019"}, session="phien-qt")
    assert bad.status == 422 and "số kiểm tra" in bad.data["message"]
    code = ready(app, product(app, gtin="4006381333931"))
    link = publish(app, code)["output"]["dia_chi"]
    assert link == f"https://truy-xuat.vi-du.vn/01/04006381333931/10/{code}"
    moved = call(app, "GET", f"/01/04006381333931/10/{code}")
    assert moved.status == 302 and moved.headers["Location"].endswith(f"lo.html?ma={code}")
    assert call(app, "GET", f"/01/00000000000000/10/{code}").status == 404
    document = json.loads(call(app, "GET", f"/cong/api/epcis/{code}").body)
    events = document["epcisBody"]["eventList"]
    assert [e["bizStep"] for e in events] == ["receiving", "transforming"] and [e["action"] for e in events] == ["ADD", "OBSERVE"]
    assert events[0]["quantityList"] == [{"epcClass": f"https://id.gs1.org/01/04006381333931/10/{code}"}]
    assert events[1]["sensorElementList"][0]["sensorReport"][0]["uom"] == "CEL"


def test_scans_are_counted_by_day_without_the_label_page(app):
    code = ready(app)
    publish(app, code)
    public(app, code)
    label = app.handle("GET", f"/cong/api/lo/{code}?tem=1", {}, b"").data
    assert label["qr"].startswith("<svg") and public(app, code).data["qr"] is None
    assert call(app, "GET", "/api/quan-tri", session="phien-qt").data["scans"] == [{"day": "2026-12-05", "n": 2}]


def test_the_approver_sees_the_lot_of_the_dossier_and_the_assistant_what_is_missing(app, desktiny):
    code = lot(app, product(app))
    desktiny.cases["hs-1"] = {"id": "hs-1", "payload": {"ma_lo": code.lower()}}
    side = call(app, "GET", "/api/ho-so/hs-1", session="phien-binh").data
    assert side["lot"]["code"] == code and "Công đoạn “Nhập đất” chưa ghi" in side["lot"]["missing"]
    assert call(app, "GET", "/api/ho-so/hs-khac", session="phien-binh").status == 404
    answer = signed(app, "/tools/tra-cuu-lo", {"arguments": {"ma_lo": code}, "user": {"id": "u-an"}}).data["result"]
    assert answer["trang_thai"] == "Đang sản xuất" and answer["con_thieu"]


def test_the_product_code_is_fixed_and_pictures_are_checked(app):
    product_id = product(app)
    post = lambda **more: call(app, "POST", "/api/quan-tri/san-pham", {**PRODUCT, **more}, session="phien-qt")  # noqa: E731
    assert post().status == 409  # another product under the same code
    assert post(id=product_id, code="KHAC").status == 409
    assert post(code="GOM3", image=base64.b64encode(b"<svg onload=alert(1)>").decode()).status == 422
    assert post(code="GOM3", image="@@").status == 422
    assert post(code="GOM3", stages=[{"name": "A", "kind": "san_xuat"}]).status == 422  # nothing required
    assert post(code="gốm").status == 422


def test_the_readings_come_from_the_sensor_plugin_with_the_shared_key(make_app, desktiny):
    desktiny.settings = {"khoa_chia_se": "khoa-chung", "nguong": ""}
    sensors = make_app("cam-bien", now=lambda: NOW)
    key = call(sensors, "POST", "/api/quan-tri/thiet-bi", {"ma": "lo-nung-1", "ten": "Lò 1", "vi_tri": "X"}, session="phien-qt").data["khoa"]
    body = json.dumps({"thiet_bi": "lo-nung-1", "chi_so": "nhiet_do", "gia_tri": 1180}).encode()
    assert sensors.handle("POST", "/api/so-do", {"X-Device-Key": key, "Content-Type": "application/json"}, body).status == 200
    path = "/share/so-do?thiet_bi=lo-nung-1&chi_so=nhiet_do&tu=2026-12-05T08:00:00%2B07:00&den=2026-12-05T09:00:00%2B07:00"
    assert sensors.handle("GET", path, {}, b"").status == 401
    assert sensors.handle("GET", path, {"X-Share-Key": "sai-khoá"}, b"").status == 401
    assert [r["value"] for r in sensors.handle("GET", path, {"X-Share-Key": "khoa-chung"}, b"").data["items"]] == [1180]
    desktiny.settings["khoa_chia_se"] = ""
    sensors.forget_settings()
    assert sensors.handle("GET", path, {"X-Share-Key": ""}, b"").status == 401  # no key set: closed


def test_a_sum_works_once_and_the_sums_kept_are_bounded():
    sums = Challenge(most=3)
    asked = sums.new()
    right = {"cau_hoi_id": asked["id"], "tra_loi": str(sum(map(int, re.findall(r"\d+", asked["noi_dung"]))))}
    assert sums.passed(right) and not sums.passed(right) and not sums.passed({})
    for _ in range(9):
        sums.new()
    assert len(sums.open) == 3


def test_a_qr_code_has_its_fixed_patterns_and_limits():
    for text, size in (("A", 21), ("x" * 100, 41), ("x" * 213, 57)):  # versions 1, 6 and 10
        m = qr.matrix(text)
        assert len(m) == size and all(len(row) == size for row in m)
        for row, col in ((0, 0), (0, size - 7), (size - 7, 0)):
            assert all(m[row][col + i] and m[row + 6][col + i] and m[row + i][col] and m[row + 3][col + 3] for i in range(7))
        assert all(m[6][i] == (i % 2 == 0) for i in range(8, size - 8)) and m[size - 8][8] == 1
    with pytest.raises(ValueError, match="quá dài"):
        qr.matrix("x" * 214)


def test_the_seal_covers_the_picture_buyers_are_served(app):
    code = ready(app)
    assert publish(app, code)["branch"] == "success"
    seal = public(app, code).data["dau_niem"]
    assert re.fullmatch(r"([2-9A-HJKMNP-Z]{4}-){2}[2-9A-HJKMNP-Z]{4}", seal)
    app.store.run("UPDATE lots SET image = ? WHERE code = ?", b"\xff\xd8\xffanh khac", code)
    assert public(app, code).data["dau_niem"] != seal


def test_malformed_input_is_refused_without_a_server_error(app):
    assert app.handle("POST", "/cong/api/bao", {}, b'{"a":' * 100_000).status == 400
    code = lot(app, product(app))
    assert write(app, code, "Nung", cam_bien="lo-nung-1").status == 422
    assert write(app, code, "Nhập đất", at="0001-01-01T00:00+14:00").status == 422


def test_limits_count_an_ipv6_home_as_one_and_forget_old_addresses(monkeypatch):
    window = Window(2, 60)
    assert [window.allow(f"2001:db8:1:2::{i}") for i in range(3)] == [True, True, False]
    assert window.allow("2001:db8:1:3::1") and window.allow("203.0.113.7") and window.allow("lo-nung-1")
    assert [window.allow(f"::ffff:203.0.113.{i}") for i in (8, 8, 8)] == [True, True, False] and not window.full("203.0.113.9")
    monkeypatch.setattr(Window, "KEYS", 3)
    clock = window.hits["203.0.113.7"][0]
    monkeypatch.setattr("mo_rong.server.time.monotonic", lambda: clock + 120)
    window.allow("198.51.100.1")
    assert set(window.hits) == {"198.51.100.1"}


def test_a_telephone_number_has_one_form():
    assert {phone(x) for x in ("0912345678", "0912345678\n", "+84912345678", "0912 345.678")} == {"0912345678"}
    assert {phone(x) for x in ("", None, "12345", "٠٩١٢٣٤٥٦٧٨", "0912345678x")} == {""}
