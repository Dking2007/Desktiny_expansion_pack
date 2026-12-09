# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""#19: the admin page shows whom a plugin's "người được phân công" setting lists, by name, and flags entries that
match nobody (a login name typed instead of a user id)."""

import pytest
from conftest import call

from desktiny_plugin import PluginError

PLUGINS = [("so-van-ban", "nguoi_cap_so"), ("ky-so", "nguoi_duoc_ky"), ("luong-kpi", "nguoi_cham_kpi"),
           ("lich-hen", "nguoi_truc_quay"), ("truy-xuat", "nguoi_ghi_nhat_ky")]


@pytest.mark.parametrize(("plugin", "key"), PLUGINS)
def test_the_admin_page_names_the_assigned_people_and_flags_a_login_name(make_app, desktiny, plugin, key):
    desktiny.settings[key] = "u-binh, manager"
    app = make_app(plugin)
    seen = call(app, "GET", "/api/quan-tri/phan-cong", session="phien-qt")
    assert seen.status == 200
    assert [p["display_name"] for p in seen.data["assigned"]] == ["Trần Thị Bình"]
    assert seen.data["unknown"] == ["manager"]
    assert {p["id"] for p in seen.data["people"]} == {"u-an", "u-binh", "u-admin"}
    assert seen.data["note"] == ""


@pytest.mark.parametrize(("plugin", "key"), PLUGINS)
def test_only_an_administrator_sees_the_assignment(make_app, desktiny, plugin, key):
    app = make_app(plugin)
    assert call(app, "GET", "/api/quan-tri/phan-cong", session="phien-an").status == 403


def test_without_the_directory_permission_the_page_says_so_instead_of_guessing(make_app, desktiny, monkeypatch):
    from conftest import FakeClient

    def refused(self, **_):
        raise PluginError(403, "forbidden", "people.list")

    monkeypatch.setattr(FakeClient, "people", refused)
    desktiny.settings["nguoi_cap_so"] = "u-binh"
    seen = call(make_app("so-van-ban"), "GET", "/api/quan-tri/phan-cong", session="phien-qt").data
    assert seen["people"] == [] and seen["unknown"] == [] and seen["listed"] == ["u-binh"]
    assert "Liệt kê danh bạ" in seen["note"]


@pytest.mark.parametrize(("plugin", "key"), PLUGINS)
def test_an_administrator_picks_the_people_by_name_and_the_pick_outlives_a_restart(make_app, desktiny, plugin, key):
    """Ticking names on the admin page replaces typing user ids in Cấu hình; the pick wins over that box."""
    desktiny.settings[key] = "u-binh"
    app = make_app(plugin)
    picked = call(app, "POST", "/api/quan-tri/phan-cong", {"ids": ["u-an", "u-admin"]}, session="phien-qt")
    assert picked.status == 200, picked.body
    assert [p["id"] for p in picked.data["assigned"]] == ["u-an", "u-admin"] and picked.data["picked"] is True
    again = call(make_app(plugin), "GET", "/api/quan-tri/phan-cong", session="phien-qt").data
    assert again["listed"] == ["u-an", "u-admin"] and again["picked"] is True
    assert call(app, "POST", "/api/quan-tri/phan-cong", {"ids": ["u-an"]}, session="phien-an").status == 403


@pytest.mark.parametrize(("plugin", "key"), PLUGINS[:1])
def test_a_pick_of_someone_not_in_the_directory_is_refused(make_app, desktiny, plugin, key):
    app = make_app(plugin)
    for body in ({"ids": ["u-an", "manager"]}, {"ids": "u-an"}, {}):
        refused = call(app, "POST", "/api/quan-tri/phan-cong", body, session="phien-qt")
        assert refused.status == 422, body
    assert call(app, "GET", "/api/quan-tri/phan-cong", session="phien-qt").data["picked"] is False


def test_the_counter_follows_the_pick_not_the_old_setting(make_app, desktiny):
    desktiny.settings["nguoi_truc_quay"] = "u-binh"
    app = make_app("lich-hen")
    assert call(app, "GET", "/api/quay", session="phien-an").status == 403
    assert call(app, "GET", "/api/quay", session="phien-binh").status == 200
    call(app, "POST", "/api/quan-tri/phan-cong", {"ids": ["u-an"]}, session="phien-qt")
    assert call(app, "GET", "/api/quay", session="phien-an").status == 200
    assert call(app, "GET", "/api/quay", session="phien-binh").status == 403
    call(app, "POST", "/api/quan-tri/phan-cong", {"ids": []}, session="phien-qt")  # nobody, on purpose
    assert call(app, "GET", "/api/quay", session="phien-an").status == 403
