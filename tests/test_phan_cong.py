# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""#19: the admin page shows whom a plugin's "người được phân công" setting lists, by name, and flags entries that
match nobody (a login name typed instead of a user id)."""

import pytest
from conftest import call

from desktiny_plugin import PluginError

PLUGINS = [("so-van-ban", "nguoi_cap_so"), ("ky-so", "nguoi_duoc_ky"), ("luong-kpi", "nguoi_cham_kpi")]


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
