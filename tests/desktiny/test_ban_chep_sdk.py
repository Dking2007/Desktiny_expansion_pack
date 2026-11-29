# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""sdk/desktiny-plugin-sdk.js is a verbatim copy of Desktiny's page SDK (#8): check it against the copy shipped in the
Desktiny tag pinned by requirements.txt, ignoring line endings.

The Desktiny file comes from, in order: the installed desktiny_plugin package (if it ships the JS), the checkout at
DESKTINY_DIR when it is that version, or `git show <tag>:…` in DESKTINY_DIR. Skipped when none has it.

    DESKTINY_DIR=/path/to/Desktiny python -m pytest tests/desktiny/test_ban_chep_sdk.py
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
COPY = ROOT / "sdk" / "desktiny-plugin-sdk.js"
SOURCE = "packages/plugin-sdk/desktiny-plugin-sdk.js"


def pinned_tag() -> str:
    """The Desktiny tag requirements.txt installs the Python SDK from (…/archive/refs/tags/<tag>.tar.gz…)."""
    text = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    match = re.search(r"DXOS_Desktiny/archive/refs/tags/(v[0-9][^/]*?)\.tar\.gz", text)
    assert match, "requirements.txt không ghim Desktiny theo tag"
    return match.group(1)


def from_installed_package() -> bytes | None:
    try:
        import desktiny_plugin
    except ImportError:
        return None
    path = Path(desktiny_plugin.__file__).parent / "desktiny-plugin-sdk.js"
    return path.read_bytes() if path.is_file() else None


def from_checkout(tag: str) -> tuple[bytes | None, str]:
    if not os.environ.get("DESKTINY_DIR"):
        return None, "chưa đặt DESKTINY_DIR"
    base = Path(os.environ["DESKTINY_DIR"]).resolve()
    try:
        version = json.loads((base / "package.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        version = None
    if version == tag.removeprefix("v") and (base / SOURCE).is_file():
        return (base / SOURCE).read_bytes(), ""
    shown = subprocess.run(["git", "-C", str(base), "show", f"{tag}:{SOURCE}"], capture_output=True, check=False)
    if shown.returncode == 0:
        return shown.stdout, ""
    return None, f"DESKTINY_DIR là Desktiny {version or '?'}, không phải {tag}, và không có tag {tag} trong git"


def lines(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def test_ban_chep_sdk_trang_trung_voi_desktiny_da_ghim():
    tag = pinned_tag()
    original = from_installed_package()
    reason = "gói desktiny_plugin đã cài không kèm SDK trang"
    if original is None:
        original, why = from_checkout(tag)
        reason += f"; {why}"
    if original is None:
        pytest.skip(f"Không có {SOURCE} của Desktiny {tag} để so: {reason}.")
    assert lines(COPY.read_bytes()) == lines(original), f"sdk/desktiny-plugin-sdk.js khác bản trong Desktiny {tag}"
