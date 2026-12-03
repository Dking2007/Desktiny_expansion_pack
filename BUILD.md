<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
-->

# Dựng từ mã nguồn

Từ mã nguồn (bản clone hoặc `desktiny-expansion-pack-X.Y.Z.tar.gz`) ra các tệp `.zip` để cài vào Desktiny. Không sửa tệp
mã nguồn nào; lựa chọn đưa qua tham số.

## Cần có

| Hệ điều hành | Cài |
|---|---|
| Ubuntu 24.04, Debian 12 | `sudo apt install make python3 python3-venv ca-certificates` (Python 3.11 trở lên) |
| Windows | Python 3.11 trở lên từ <https://www.python.org/downloads/> |

Lần dựng đầu cần mạng để lấy hai phụ thuộc, không chép sẵn trong kho: SDK `desktiny-plugin` (từ mã nguồn Desktiny theo tag
trong `requirements.txt`) và phông chữ (hai gói npm ghim phiên bản và SHA-256 trong `scripts/phong_chu.py`).

## Dựng

```bash
tar xzf desktiny-expansion-pack-*.tar.gz && cd desktiny-expansion-pack-*/
make dist                                  # tự tạo .venv lần đầu; ra dist/ và dist/HUONG-DAN-CAI.txt
make dist CHON="nhan-su ky-so"             # chỉ vài gói, plugin
make dist HOST=plugins.co-quan.vn          # địa chỉ thật của máy chủ plugin
```

Windows: bấm đúp `build.bat`. Không dùng `make`: tạo môi trường ảo, `pip install -r requirements.txt`, rồi
`python scripts/dong_goi.py`.

## Kiểm thử

```bash
make lint test                             # ruff, pytest (trong .venv)
make test-js                               # cần Node 22
```

`make test-desktiny` cài thật mọi gói vào một bản Desktiny: cần Python đã cài phụ thuộc của Desktiny (xem job
`cai-vao-desktiny` trong `.github/workflows/ci.yml`).

## Cài và chạy ngoài thư mục mã nguồn

Các `.zip` trong `dist/` chép đi đâu cũng cài được ở Quản trị › Gói giao diện và › Plugin. Máy chủ của plugin kết nối nằm
trọn trong `may-chu-plugin-X.Y.Z.zip`: giải nén trên máy chủ rồi chạy Docker Compose theo `HUONG-DAN-CAI.txt`.

Lỗi `externally-managed-environment` khi gõ `pip install` là do Python hệ thống của Ubuntu chặn pip; dùng `make dist` hoặc
một môi trường ảo.
