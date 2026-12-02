# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Fonts come from two pinned npm packages at build time; nothing of them is in Git."""

import re
from pathlib import Path

import phong_chu
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_every_face_the_stylesheet_names_is_fetched():
    named = set(re.findall(r"phong-chu/([\w-]+\.woff2)", (ROOT / "sdk/giao-dien.css").read_text(encoding="utf-8")))
    fetched = {file for name, _, _, licence, weights in phong_chu.PACKAGES for file in phong_chu.members(name, licence, weights)}
    assert named == {file for file in fetched if file.endswith(".woff2")}


def test_a_tampered_package_is_refused_and_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(phong_chu, "download", lambda url: b"khac")
    with pytest.raises(SystemExit, match="SHA-256"):
        phong_chu.ensure(tmp_path / "phong")
    assert not (tmp_path / "phong").exists()


def test_no_network_is_explained_and_a_complete_folder_needs_none(tmp_path, monkeypatch):
    def offline(url):
        raise OSError("mất mạng")

    monkeypatch.setattr(phong_chu, "download", offline)
    with pytest.raises(SystemExit, match="cần mạng"):
        phong_chu.ensure(tmp_path)
    for name, _, _, licence, weights in phong_chu.PACKAGES:
        for file in phong_chu.members(name, licence, weights):
            (tmp_path / file).write_bytes(b"x")
    assert phong_chu.ensure(tmp_path) == tmp_path
