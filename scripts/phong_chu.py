# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Tải phông chữ của trang plugin vào sdk/phong-chu/ (không nằm trong Git) từ hai gói npm đã ghim phiên bản và SHA-256.

Trang plugin chạy trong iframe cô lập nên mỗi gói cài phải tự mang phông. Kho không chép phông của dự án khác: bước
đóng gói gọi `ensure()`, lần đầu cần mạng, các lần sau dùng lại tệp đã tải. Thiếu phông thì trang vẫn chạy với phông
của máy (sdk/giao-dien.css có phông dự phòng).

    python scripts/phong_chu.py        (hoặc make phong-chu)
"""

from __future__ import annotations

import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "sdk" / "phong-chu"
# gói npm, phiên bản, SHA-256 của tệp .tgz, tên tệp giấy phép, các tập con và độ đậm dùng trong sdk/giao-dien.css
PACKAGES = [
    ("be-vietnam-pro", "5.1.1", "4c16aac4558cf1c6be665ef17d59b2a44d11a163ade1eae3a65a489bbc7a8796", "OFL-BeVietnamPro.txt",
     (400, 600, 700)),
    ("source-sans-3", "5.1.1", "026394fc4a8b562cb49c766f47ec8487877f9e1cab6d2af8b6c0a5fd2eff740a", "OFL-SourceSans3.txt",
     (400, 600)),
]  # fmt: skip


def members(name: str, licence: str, weights: tuple[int, ...]) -> dict[str, str]:
    """Tệp cần lấy: tên trong sdk/phong-chu/ -> đường dẫn trong gói npm."""
    files = {f"{name}-{subset}-{weight}-normal.woff2" for subset in ("latin", "vietnamese") for weight in weights}
    return {licence: "package/LICENSE"} | {file: f"package/files/{file}" for file in sorted(files)}


def download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def ensure(target: Path = TARGET) -> Path:
    """Đủ phông trong `target`, tải phần còn thiếu; tệp tải về sai SHA-256 thì dừng, không ghi gì."""
    for name, version, digest, licence, weights in PACKAGES:
        wanted = members(name, licence, weights)
        if all((target / file).is_file() for file in wanted):
            continue
        url = f"https://registry.npmjs.org/@fontsource/{name}/-/{name}-{version}.tgz"
        try:
            data = download(url)
        except OSError as exc:
            raise SystemExit(f"✗ Không tải được phông chữ {url}: {exc}. Lần đóng gói đầu tiên cần mạng.") from exc
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"✗ {url} sai SHA-256, không dùng.")
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            content = {file: archive.extractfile(path).read() for file, path in wanted.items()}
        target.mkdir(parents=True, exist_ok=True)
        for file, body in content.items():
            (target / file).write_bytes(body)
    return target


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    folder = ensure()
    print(f"✓ {len(list(folder.glob('*.woff2')))} tệp phông trong {folder}")
