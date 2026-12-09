# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from conftest import call, load, signed

PERSON = {"thu_tuc": "Đăng ký khai sinh", "ho_ten": "Phạm Thị Hoa", "so_cccd": "001190012345",
          "so_dien_thoai": "0912345678", "dia_chi": "Thôn Đông", "noi_dung": "Khai sinh cho con"}  # fmt: skip


def answer(app):
    info = app.handle("GET", "/cong/api/thong-tin").data
    a, b = map(int, re.findall(r"\d+", info["cau_hoi"]["noi_dung"]))
    return info, {"cau_hoi_id": info["cau_hoi"]["id"], "tra_loi": str(a + b)}


def track(app, code, secret, ip=""):
    return app.handle("POST", "/cong/api/tra-cuu", {}, json.dumps({"ma": code, "ma_bi_mat": secret}).encode(), ip)


def add(app, code, secret, text, ip="10.2.0.1"):
    return app.handle("POST", "/cong/api/bo-sung", {}, json.dumps({"ma": code, "ma_bi_mat": secret, "noi_dung": text}).encode(), ip)


def filed_dossier(app, desktiny, case_id="hs-9"):
    _, check = answer(app)
    filed = call(app, "POST", "/cong/api/nop", {**PERSON, **check}).data
    desktiny.cases[case_id] = {"id": case_id, "code": "HS-000009", "status": "processing", "payload": {"ma_tra_cuu": filed["ma_tra_cuu"]}}
    return filed["ma_tra_cuu"], filed["ma_bi_mat"], lambda kind: signed(app, "/events", {"type": kind, "subject": {"type": "case", "id": case_id}})


def test_a_citizen_files_and_follows_a_request_as_the_dossier_moves(make_app, desktiny):
    app = make_app("tiep-nhan")
    info, check = answer(app)
    assert "Đăng ký khai sinh" in info["thu_tuc"]
    wrong = call(app, "POST", "/cong/api/nop", {**PERSON, "cau_hoi_id": check["cau_hoi_id"], "tra_loi": "99"})
    assert wrong.status == 422 and wrong.data["error"] == "challenge_failed"
    _, check = answer(app)
    bad_id = call(app, "POST", "/cong/api/nop", {**PERSON, **check, "so_cccd": "123"})
    assert bad_id.status == 422
    _, check = answer(app)
    filed = call(app, "POST", "/cong/api/nop", {**PERSON, **check})
    assert filed.status == 200, filed.body
    code, secret = filed.data["ma_tra_cuu"], filed.data["ma_bi_mat"]
    event = [c for c in desktiny.calls if c[0] == "send_event"][0]
    assert event[2][0] == "ho_so_truc_tuyen" and event[2][1]["ma_tra_cuu"] == code and event[3]["key"] == f"nop:{code}"
    assert track(app, code, "000000").status == 404
    # The flow created the dossier with the tracking code; Desktiny reports its progress.
    desktiny.cases["hs-7"] = {"id": "hs-7", "code": "HS-000007", "title": "Khai sinh", "status": "processing",
                              "payload": {"ma_tra_cuu": code}}  # fmt: skip
    for kind in ("case.submitted", "case.needs_revision", "case.approved"):
        assert signed(app, "/events", {"type": kind, "subject": {"type": "case", "id": "hs-7"}}).status == 202
    tracked = track(app, code.lower(), secret).data
    assert tracked["trang_thai"].startswith("Đã có kết quả") and tracked["ma_ho_so"] == "HS-000007"
    assert [h["trang_thai"][:7] for h in tracked["lich_su"]] == ["Đã nhận", "Đang xử", "Cần bổ ", "Đã có k"]
    assert "ho_ten" not in tracked and "Phạm" not in str(tracked)  # no personal data in the public answer
    side = call(app, "GET", "/api/ho-so/hs-7", session="phien-an").data["request"]
    assert side["code"] == code and side["source"] == "cổng trực tuyến"
    assert call(app, "GET", "/api/quan-tri", session="phien-an").status == 403
    assert len(call(app, "GET", "/api/quan-tri", session="phien-qt").data["items"]) == 1


def test_outside_systems_need_the_key_and_the_page_limits_repeats(make_app, desktiny):
    app = make_app("tiep-nhan")
    assert app.handle("POST", "/api/ngoai/ho-so", {"X-Api-Key": "x"}, b"{}").status == 401
    desktiny.settings = {"khoa_he_thong_ngoai": "khoa-ki-ot"}
    app.forget_settings()
    sent = app.handle("POST", "/api/ngoai/ho-so", {"X-Api-Key": "khoa-ki-ot"}, json.dumps({**PERSON, "nguon": "Ki-ốt"}).encode())
    assert sent.status == 200 and sent.data["ma_tra_cuu"].startswith("TN-")
    for _ in range(5):
        _, check = answer(app)
        assert call(app, "POST", "/cong/api/nop", {**PERSON, **check}).status == 200
    _, check = answer(app)
    assert call(app, "POST", "/cong/api/nop", {**PERSON, **check}).status == 429
    assert app.handle("GET", "/cong/nop.html").status == 200


def test_the_citizen_gets_a_guide_and_an_expected_date_and_the_lookup_still_shows_nothing_personal(make_app, desktiny):
    module = load("tiep-nhan")
    friday = lambda: datetime(2026, 11, 27, 9, 30, tzinfo=module.VN)  # noqa: E731
    app = make_app("tiep-nhan", now=friday)
    info, check = answer(app)
    guide = info["huong_dan"]["Đăng ký khai sinh"]
    assert guide["thoi_han"] and any("chứng sinh" in paper for paper in guide["giay_to"])
    assert set(info["huong_dan"]) <= set(info["thu_tuc"])
    filed = call(app, "POST", "/cong/api/nop", {**PERSON, **check}).data
    # Filed on a Friday: one working day later is the Monday.
    assert filed["hen_tra"] == "2026-11-30" and filed["ngay_nop"].startswith("2026-11-27") and filed["giay_to"] == guide["giay_to"]
    assert module.expected("Xác nhận tình trạng hôn nhân", "2026-11-26T10:00:00+07:00") == "2026-12-01"
    assert module.expected("Đề nghị hoà giải", "2026-11-26") is None and module.expected("Thủ tục riêng", "2026-11-26") is None
    code, secret = filed["ma_tra_cuu"], filed["ma_bi_mat"]
    tracked = track(app, code, secret).data
    assert tracked["trang_thai_ma"] == "received" and tracked["hen_tra"] == "2026-11-30"
    assert tracked["co_quan"] == "Bộ phận Một cửa" and [h["ma"] for h in tracked["lich_su"]] == ["received"]
    for private in ("Phạm", PERSON["so_cccd"], PERSON["so_dien_thoai"], "Thôn Đông", "Khai sinh cho con"):
        assert private not in str(tracked)
    desktiny.cases["hs-8"] = {"id": "hs-8", "code": "HS-000008", "status": "processing", "payload": {"ma_tra_cuu": code}}
    signed(app, "/events", {"type": "case.submitted", "subject": {"type": "case", "id": "hs-8"}})
    side = call(app, "GET", "/api/ho-so/hs-8", session="phien-an").data["request"]
    assert side["full_name"] == "Phạm Thị Hoa" and side["phone"] == "0912345678" and side["expected"] == "2026-11-30"
    assert [h["status"] for h in side["history"]] == ["received", "processing"] and side["history"][1]["label"] == "Đang xử lý"
    admin = call(app, "GET", "/api/quan-tri", session="phien-qt").data
    assert admin["today"] == "2026-11-27" and admin["items"][0]["expected"] == "2026-11-30"
    assert admin["items"][0]["case_code"] == "HS-000008" and "updated_at" in admin["items"][0]
    assert call(app, "GET", "/api/quan-tri?trang_thai=received", session="phien-qt").data["items"] == []


def test_lookups_are_limited_per_address_and_per_code(make_app):
    app = make_app("tiep-nhan")
    _, check = answer(app)
    filed = call(app, "POST", "/cong/api/nop", {**PERSON, **check}).data
    code, secret = filed["ma_tra_cuu"], filed["ma_bi_mat"]
    other = "000000" if secret != "000000" else "000001"
    for n in range(10):  # ten wrong secrets from ten addresses
        assert track(app, code, other, f"10.0.0.{n}").status == 404
    right = track(app, code, secret, "10.0.1.1")
    assert right.status == 429 and right.data["error"] == "too_many"
    statuses = {track(app, "TN-0000-AAAAAA", "1", "10.9.9.9").status for _ in range(30)}
    assert statuses == {404, 429}

def test_a_request_is_kept_and_resent_when_desktiny_is_down(make_app, desktiny, monkeypatch):
    from conftest import FakeClient

    from desktiny_plugin import PluginError

    app = make_app("tiep-nhan")
    sent, down = [], [True]

    def send_event(self, event_type, data=None, key=None):
        if down[0]:
            raise PluginError(503, "unavailable", "x")
        sent.append((data["ma_tra_cuu"], key))
        return {"accepted": True}

    monkeypatch.setattr(FakeClient, "send_event", send_event)
    _, check = answer(app)
    filed = call(app, "POST", "/cong/api/nop", {**PERSON, **check})
    assert filed.status == 200  # saved, so the citizen is not asked to file again
    code = filed.data["ma_tra_cuu"]
    assert app.store.all("SELECT code FROM pending") == [{"code": code}] and not sent
    down[0] = False
    app.flush()
    assert sent == [(code, f"nop:{code}")] and app.store.all("SELECT code FROM pending") == []
    assert app.store.one("SELECT COUNT(*) AS n FROM requests")["n"] == 1

def test_the_portal_root_leads_to_the_filing_page(make_app):
    """Relative: behind a proxy that strips /tiep-nhan an absolute /cong/nop.html is a 404."""
    app = make_app("tiep-nhan")
    assert call(app, "GET", "/cong/").headers["Location"] == "nop.html"
    assert call(app, "GET", "/cong").headers["Location"] == "cong/nop.html"


def test_the_codes_are_never_read_from_an_address(make_app, desktiny):
    app = make_app("tiep-nhan")
    code, secret, _ = filed_dossier(app, desktiny)
    assert app.handle("GET", f"/cong/api/tra-cuu?ma={code}&ma_bi_mat={secret}").status == 404
    assert app.handle("POST", f"/cong/api/tra-cuu?ma={code}&ma_bi_mat={secret}", {}, b"{}").status == 404
    assert track(app, code, "mật khẩu").status == 404 and track(app, code, int(secret) if secret[0] != "0" else secret).status == 200


def test_a_citizen_adds_to_a_dossier_sent_back_and_the_staff_read_it_there(make_app, desktiny):
    clock = [datetime(2026, 12, 1, 9, 0, tzinfo=load("tiep-nhan").VN)]
    app = make_app("tiep-nhan", now=lambda: clock[0])
    code, secret, event = filed_dossier(app, desktiny)
    event("case.submitted")
    assert add(app, code, secret, "Bổ sung sớm").status == 409 and track(app, code, secret).data["bo_sung"] is None
    event("case.needs_revision")
    clock[0] += timedelta(minutes=5)
    assert track(app, code, secret).data["bo_sung"] == {"da_gui": [], "con_lai": 3}
    wrong = "000000" if secret != "000000" else "000001"
    assert add(app, code, wrong, "Bổ sung của người khác").status == 404
    assert add(app, code, secret, "  ab ").status == 422 and add(app, code, secret, "x" * 2001).status == 422
    assert add(app, code, secret, "Tên mẹ là Trần Thị Mai").status == 200
    # A flow is told that something came, never what it says.
    said = [c for c in desktiny.calls if c[0] == "send_event"][-1]
    assert said[2] == ("bo_sung_truc_tuyen", {"ma_tra_cuu": code, "thu_tuc": PERSON["thu_tuc"], "ma_ho_so": "HS-000009"})
    side = call(app, "GET", "/api/ho-so/hs-9", session="phien-an").data["request"]
    assert [s["content"] for s in side["supplements"]] == ["Tên mẹ là Trần Thị Mai"]
    tracked = track(app, code, secret).data
    assert len(tracked["bo_sung"]["da_gui"]) == 1 and "Trần" not in str(tracked)
    # Handed in again: the box closes. Sent back once more: it opens with a fresh count.
    event("case.submitted")
    assert add(app, code, secret, "Thêm nữa nhé").status == 409
    clock[0] += timedelta(minutes=5)
    event("case.needs_revision")
    assert track(app, code, secret).data["bo_sung"] == {"da_gui": [], "con_lai": 3}


def test_supplements_are_limited_and_resent_when_desktiny_is_down(make_app, desktiny, monkeypatch):
    from conftest import FakeClient

    from desktiny_plugin import PluginError

    app = make_app("tiep-nhan")
    code, secret, event = filed_dossier(app, desktiny)
    event("case.needs_revision")
    sent, down = [], [True]

    def send_event(self, event_type, data=None, key=None):
        if down[0]:
            raise PluginError(503, "unavailable", "x")
        sent.append(key)

    monkeypatch.setattr(FakeClient, "send_event", send_event)
    assert [add(app, code, secret, f"Bổ sung lần {n}").status for n in range(4)] == [200, 200, 200, 429]
    assert not sent
    down[0] = False
    app.flush()
    app.flush()
    assert sent == ["bo-sung:1", "bo-sung:2", "bo-sung:3"]


def test_personal_details_are_erased_some_days_after_the_end(make_app, desktiny, monkeypatch, tmp_path):
    from conftest import FakeClient

    from desktiny_plugin import PluginError

    start = datetime(2026, 12, 1, 9, 0, tzinfo=load("tiep-nhan").VN)
    clock = [start]
    app = make_app("tiep-nhan", now=lambda: clock[0])
    code, secret, event = filed_dossier(app, desktiny)
    open_code, _, still_open = filed_dossier(app, desktiny, "hs-10")
    event("case.needs_revision")
    add(app, code, secret, "Tên mẹ là Trần Thị Mai")
    event("case.approved")
    still_open("case.submitted")
    clock[0] = start + timedelta(days=89)
    assert app.erase() == 0
    clock[0] = start + timedelta(days=400)
    desktiny.settings = {"so_ngay_luu": 0}
    assert app.erase() == 0  # 0: the organisation keeps them
    desktiny.settings = {"so_ngay_luu": 365}

    def unreachable(self):
        raise PluginError(503, "unavailable", "x")

    with monkeypatch.context() as m:
        m.setattr(FakeClient, "settings", unreachable)
        try:
            app.erase()  # the organisation's own number is unknown: nothing goes by the default
        except PluginError:
            pass
        assert app.store.one("SELECT full_name FROM requests WHERE code = ?", code)["full_name"] == PERSON["ho_ten"]
    assert app.erase() == 1 and app.erase() == 0
    row = app.store.one("SELECT * FROM requests WHERE code = ?", code)
    assert [row[k] for k in ("full_name", "id_number", "phone", "address", "content")] == [""] * 5
    assert app.store.all("SELECT * FROM supplements") == []
    assert "Trần Thị Mai".encode() not in (tmp_path / "tiep-nhan.sqlite3").read_bytes()
    # The citizen still sees the outcome; a request in progress keeps its details.
    assert track(app, code, secret).data["trang_thai_ma"] == "approved"
    assert app.store.one("SELECT phone FROM requests WHERE code = ?", open_code)["phone"] == PERSON["so_dien_thoai"]


def test_the_register_of_an_earlier_version_still_opens(make_app, desktiny, tmp_path):
    """1.1.0 had no table of supplements; its file is taken as it is."""
    old = sqlite3.connect(tmp_path / "tiep-nhan.sqlite3")
    old.executescript(re.sub(r"CREATE TABLE IF NOT EXISTS supplements.*?;\n", "", load("tiep-nhan").SCHEMA, flags=re.S))
    old.execute("INSERT INTO requests (code, secret, procedure, full_name, id_number, phone, source, status, created_at, updated_at) VALUES "
                "('TN-2611-AAAAAA', '123456', 'Đăng ký khai sinh', 'Phạm Thị Hoa', '1', '2', 'x', 'needs_revision', '2026-11-01', '2026-11-02')")  # fmt: skip
    old.execute("INSERT INTO history (code, status, at) VALUES ('TN-2611-AAAAAA', 'needs_revision', '2026-11-02')")
    old.commit()
    old.close()
    app = make_app("tiep-nhan")
    assert add(app, "TN-2611-AAAAAA", "123456", "Bổ sung cho hồ sơ cũ").status == 200


def test_the_citizen_is_invited_when_the_result_waits_at_the_counter_and_told_once_it_is_handed_over(make_app, desktiny):
    """With the pack's last step "Trả kết quả" the dossier is approved only after the handover: the portal must
    invite the citizen when that step starts, not keep saying "nothing to do"."""
    app = make_app("tiep-nhan")
    code, secret, _ = filed_dossier(app, desktiny)

    def event(kind, **data):
        return signed(app, "/events", {"type": kind, "subject": {"type": "case", "id": "hs-9"}, "data": data})

    event("case.step_entered", node_id="ky", step="Lãnh đạo UBND ký")
    assert track(app, code, secret).data["trang_thai_ma"] == "processing"
    event("case.step_entered", node_id="tra_ket_qua", step="Trả kết quả cho người dân tại quầy")
    ready = track(app, code, secret).data
    assert ready["trang_thai_ma"] == "ready" and ready["trang_thai"].startswith("Đã có kết quả, mời đến nhận")
    event("case.approved")
    handed = track(app, code, secret).data
    assert handed["trang_thai_ma"] == "handed" and handed["trang_thai"] == "Đã trả kết quả"
    page = (next(Path(__file__).resolve().parents[1].glob("expansion/*/plugins/tiep-nhan")) / "cong/tra-cuu.html").read_text(encoding="utf-8")
    assert "ready:" in page and "handed:" in page
