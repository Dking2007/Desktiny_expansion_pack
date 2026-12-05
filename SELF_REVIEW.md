<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
-->

# Tự rà soát PoF – Desktiny Expansion Pack – OLP PMNM 2026

| | |
|---|---|
| Bản được rà | Lần 1: `main` (`eb59b8b`, `e63c8e8`) và bản `v1.0.0`. Lần 2: `v1.3.1`, rồi `v1.3.2` (sửa sáu plugin và quyền tệp trong `.zip`), rồi **bản nộp `v1.3.3`** (sửa chấm lại KPI; dùng cùng Desktiny `v1.0.1`) |
| Lần rà | 29/11/2026 (lần 1), **03/12/2026** (lần 2, tag cuối), 04/12/2026 (lần 2 trên `v1.2.0`), 05/12/2026 (lần 2 trên `v1.3.1`, `v1.3.2`, rồi bản nộp `v1.3.3`) |
| Người rà | Mỗi mục do thành viên phụ trách chạy lại và ký ở [mục 6](#6-phân-công-rà-lại-và-ký) |
| Cách rà lại | Kịch bản chung của nhóm: [KICH_BAN.md](https://github.com/Dking2007/DXOS_Desktiny/blob/main/docs/tu-ra-soat/KICH_BAN.md) (mục 5) và [mẫu ghi kết quả](https://github.com/Dking2007/DXOS_Desktiny/blob/main/docs/tu-ra-soat/MAU.md) |
| Sản phẩm chính | [Desktiny](https://github.com/Dking2007/DXOS_Desktiny) (có `SELF_REVIEW.md` riêng); bản chạy trực tuyến <https://desktiny.cloud/> |

> Bản khai trung thực. Mỗi dòng "Đã kiểm" ghi ngày, commit và lệnh đã chạy; "Chưa kiểm" là việc còn mở, có người
> chịu trách nhiệm ở mục 4. Lượt sau thêm dòng mới, không xóa dòng cũ.

## 1. Giấy phép

- Giấy phép: **Apache-2.0** ([LICENSE](LICENSE), [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt), [NOTICE](NOTICE)).
  Ảnh và tài liệu: CC-BY-4.0 ([LICENSES/CC-BY-4.0.txt](LICENSES/CC-BY-4.0.txt)). Phông chữ trong các `.zip`
  đóng gói: OFL-1.1, toàn văn cạnh phông; kho không chứa phông.
- Tệp mã có header SPDX; tệp không chèn được chú thích (JSON, ảnh, Markdown) khai trong [REUSE.toml](REUSE.toml).
- **Đã kiểm 29/11 (`main`):** `reuse lint` trên `git archive` (không qua `core.autocrlf`): **230/230** tệp có bản
  quyền và giấy phép, đạt REUSE 3.3. Repo đã đăng ký với REUSE API (huy hiệu trên README hiện sau khi xác nhận e-mail).
- 30/11/2026: đã xác nhận e-mail nhưng máy chủ REUSE vẫn trả `uninitialised`, nên huy hiệu trên README đổi sang workflow
  `reuse.yml` (`fsfe/reuse-action` chạy `reuse lint` trên mỗi lần push và PR; trước đó CI của kho này chưa có bước REUSE).
- **Đã kiểm 29/11, lần 1 (Dking2007, bản clone mới `main` `e63c8e8`):** `reuse lint` trên `git archive`: **232/232** tệp,
  đạt REUSE 3.3.
- **Đã kiểm 04/12, lần 2 (Dking2007, clone mới tag `v1.2.0` `16f22fa`):** `reuse lint` trên `git archive`: **228/228** tệp,
  đạt REUSE 3.3; CI `reuse` trên tag xanh.
- **Chưa kiểm**: ScanCode.

## 2. Thành phần bên ngoài

Danh sách: [THIRD_PARTY.md](THIRD_PARTY.md).

| Thành phần | Giấy phép | Cách dùng |
|---|---|---|
| `desktiny-plugin` (SDK Python của Desktiny) | Apache-2.0 | **Phụ thuộc**, cài từ mã nguồn Desktiny theo [requirements.txt](requirements.txt) (từ #5, trước đó chép vào repo) |
| `sdk/desktiny-plugin-sdk.js` (SDK trang của Desktiny) | Apache-2.0 | **Chép nguyên văn** từ `packages/plugin-sdk/desktiny-plugin-sdk.js`, Desktiny tag `v0.5.0` ghim trong `requirements.txt` (trùng `v0.5.1`) |
| Be Vietnam Pro, Source Sans 3 (`sdk/phong-chu/`) | OFL-1.1 | **Tải lúc đóng gói** từ `@fontsource/be-vietnam-pro` 5.1.1 và `@fontsource/source-sans-3` 5.1.1, ghim SHA-256 (`scripts/phong_chu.py`); từ `v1.1.3` không còn chép trong kho |
| pytest, ruff | MIT | chỉ để kiểm thử, cài lúc chạy, không vào bản phân phối |

- Đã kiểm 29/11: không có `vendor/`, `node_modules/` hay thư viện của bên khác ngoài hai mục chép ở trên.
- **Đã kiểm 02/12 (1.1.3):** trong `ubuntu:24.04` sạch, từ gói nguồn: `make dist` ra 19 tệp, `make test` 100 đạt; các gói
  giao diện và plugin chỉ khác bản đóng từ `v1.1.2` ở tệp `NOTICE`, riêng plugin Tính hạn và Đọc giấy tờ (1.1.2) có thêm hai bản
  sửa hiển thị trong SDK trang. CI chạy lại việc này ở job `may-sach`.
- **Đã kiểm 05/12, lần 2 (tag `v1.3.1` `e0abc2d`, Raphael-Fug):** trong kho không có phông, `vendor/` hay `node_modules/`; `sdk/desktiny-plugin-sdk.js`
  trùng từng byte với Desktiny `v0.8.6`, `tests/desktiny/test_ban_chep_sdk.py` đạt; cả 24 tệp `.zip` đóng ra đều có `LICENSE` và `NOTICE`.
- **Đã kiểm 05/12, lần 2 (tag `v1.3.3` `2f8c67d`, bản nộp, Raphael-Fug):** trong kho không có phông, `vendor/` hay `node_modules/`;
  `sdk/desktiny-plugin-sdk.js` trùng từng byte (bỏ qua kiểu xuống dòng) với `packages/plugin-sdk/desktiny-plugin-sdk.js` của Desktiny `v1.0.1`,
  `tests/desktiny/test_ban_chep_sdk.py` đạt; cả 24 tệp `.zip` đóng ra đều có `LICENSE` và `NOTICE`.
- Vì sao trước `v1.1.3` giữ hai mục chép ([#8](https://github.com/Dking2007/Desktiny_expansion_pack/issues/8)): trang plugin chạy
  trong iframe `sandbox` của Desktiny (origin `null`), không tải được tệp từ Desktiny hay gói khác, nên mỗi gói, mỗi
  plugin phải tự mang SDK trang và phông trong `.zip` (`scripts/dong_goi.py` chép vào `ui/`). Đây là yêu cầu của định
  dạng plugin, không phải đính kèm thư viện để dùng thay phụ thuộc: tệp chép nguyên văn, không sửa, ghi rõ nguồn, bản
  và giấy phép ở [THIRD_PARTY.md](THIRD_PARTY.md); SDK trang không có trong gói Python nên không cài được qua
  `requirements.txt`.
- **Đã kiểm 29/11:** bản chép SDK trang trùng `v0.5.0` và `v0.5.1` của Desktiny (bỏ qua CRLF/LF); 10 tệp `.woff2` trùng
  từng byte với `@fontsource/*` 5.1.1. Test `tests/desktiny/test_ban_chep_sdk.py` so lại SDK trang với tag trong
  `requirements.txt`, chạy ở job CI `cai-vao-desktiny` (ô `v0.5.0`).

## 3. Đóng gói từ mã nguồn, phát hành, tài liệu

- Đóng gói: `build.sh` / `build.bat` / `make dist` gọi `scripts/dong_goi.py`, kiểm manifest như Desktiny rồi ghi
  `.zip` vào `dist/`; `--host` đổi địa chỉ máy chủ plugin khi cài lên máy thật. Cài vào Desktiny bằng giao diện Quản
  trị, không sửa mã Desktiny (README, mục Cài vào Desktiny).
- **Đã kiểm 29/11 (`eb59b8b`, Windows 11, Python 3.13, Node 24):** `ruff check .` sạch; `pytest -q tests
  --ignore=tests/desktiny` 86 đạt; `node --test tests/js/*.test.mjs` 8/8; `scripts/dong_goi.py` đóng được 19 tệp (5 bản
  mở rộng và máy chủ plugin với 9 plugin kết nối).
- Đã kiểm 28/11: job CI `cai-vao-desktiny` cài mọi gói và plugin vào Desktiny tag `v0.4.0` rồi chạy luồng (6 đạt,
  2 bỏ qua vì cần bản sửa của Desktiny 0.5.0).
- CI GitHub ([ci.yml](.github/workflows/ci.yml)): job `test` (lint, pytest, test JS, đóng gói) và
  `cai-vao-desktiny` xanh trên `main`.
- Phát hành: [v1.0.0](https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.0.0) ngày 29/11/2026,
  ngay sau Desktiny `v0.5.0`. Workflow [release.yml](.github/workflows/release.yml) kiểm số phiên bản
  (`scripts/kiem_phien_ban.py`) rồi đính kèm mã nguồn `.tar.gz` và `SHA256SUMS`; từ `v1.1.1` không còn tệp gói cài chứa
  các `.zip` (định dạng mở), các gói đóng từ mã nguồn bằng `make dist`.
- Tài liệu: [README.md](README.md), [README_EN.md](README_EN.md), [CHANGELOG.md](CHANGELOG.md) (Keep a Changelog,
  SemVer), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md),
  README riêng cho từng bản trong `expansion/`, mẫu issue và PR trong `.github/`.
- Giao tiếp: [Issues](https://github.com/Dking2007/Desktiny_expansion_pack/issues) (từ 29/11, có nhãn và milestone);
  6 PR đã merge ([danh sách](https://github.com/Dking2007/Desktiny_expansion_pack/pulls?q=is%3Apr)).
- **Đã kiểm 29/11 (Release `v1.0.0`):** tải `desktiny-expansion-pack-goi-cai-1.0.0.tar.gz`, `SHA256SUMS` khớp; giải nén
  ra 19 tệp `.zip`; 4 gói giao diện (`goi-mot-cua-xa-1.2.1`, `goi-nhan-su-1.2.1`, `goi-van-hanh-1.0.0`,
  `goi-van-thu-1.1.1`) qua bước xem trước `POST /workspace/v1/packs/preview` của Desktiny 0.5.0 chạy trên máy (200).
- **Đã kiểm 29/11 (tag `v1.0.0` `0c90b0e`, Raphael-Fug; Windows 11, Python 3.13.5 venv mới, Node 22.17.0, không
  Docker):** `pip install pytest ruff -r requirements.txt` (`desktiny-plugin` 0.3.1 từ Desktiny `v0.5.0`); `ruff check .`
  sạch; `pytest -q tests --ignore=tests/desktiny` **89 đạt**, 0 bỏ qua; `node --test tests/js/*.test.mjs` **8/8**;
  `scripts/dong_goi.py --out <thư mục tạm>` đóng 19 tệp `.zip`, kho không đổi; `kiem_phien_ban.py --tag v1.0.0` đạt (15 gói
  và plugin), nhưng trên console Windows mặc định (cp1252) lỗi `UnicodeEncodeError`, phải đặt `PYTHONIOENCODING=utf-8`.
  Ảnh trong 8 README: 78 tham chiếu tới 51 tệp (4,34 MB), **0 thiếu**; 88 link cục bộ và 37 neo, **0 hỏng**; huy hiệu và
  link ngoài chưa kiểm.
- **Chưa kiểm**: cài các plugin `.zip` tải từ Release lên một Desktiny 0.5.0 mới (CI `cai-vao-desktiny` đã cài bản
  dựng từ cùng mã vào `v0.5.0`, 8/8).
- **Đã kiểm 29/11 (tag `v1.0.0` `0c90b0e`, Mai1174; Ubuntu 22.04, Docker 29.8, Python 3.13.5, Node 22, clone mới):**
  `ruff check .` sạch; `PYTHONPATH=lib pytest -q tests --ignore=tests/desktiny` **89 đạt**; `node --test
  tests/js/*.test.mjs` **8/8**; `python scripts/dong_goi.py` đóng **19** tệp `.zip` (chạy đúng lệnh của `make lint`,
  `make test`, `make dist` vì máy rà không có `make`); `kiem_phien_ban.py --tag v1.0.0` đạt (15 gói và plugin);
  `reuse lint` trên `git archive` đạt REUSE 3.3. Tải lại hai tệp của Release, `sha256sum -c SHA256SUMS` **OK**.
- **Đã kiểm 29/11 (cài từ Release lên Desktiny `v0.5.1` sạch, Mai1174):** Compose profile `workspace` trên máy Linux,
  `bootstrap.py` mới, `seed.py`, `seed_demo.py`. Bằng tài khoản `director`, qua đúng API của trang Quản trị:
  gói `goi-mot-cua-xa-1.2.1` cài và bật (201); `plugin-so-van-ban-1.1.0`, `plugin-ky-so-1.1.0` xem trước (200), cài
  (201), duyệt quyền (200, nhận token và khoá ký một lần, chép vào `deploy/.env`); khai người được phân công (200).
  Máy chủ plugin dựng từ `may-chu-plugin-1.0.0.zip` (`so-van-ban`, `ky-so`). Kết quả trên trang hồ sơ thật:
  - người **không** được phân công bấm Cấp số → máy chủ plugin trả **403**; người được phân công → **200**, số
    `1/UBND`, trường `so_van_ban` ghi vào hồ sơ;
  - người lập hồ sơ (không được phân công) ký → **403** "Bạn không được phân công làm việc này."; người được phân
    công đặt PIN, ký → **200** "Đã ký 1 tệp", có mã xác nhận, phiếu xác nhận gắn vào hồ sơ; người lập tự ký hồ sơ của
    mình → **403**.
  - **Không chạy được như hướng dẫn trên Linux** ([#18](https://github.com/Dking2007/Desktiny_expansion_pack/issues/18)):
    máy chủ plugin không phân giải `host.docker.internal`, Desktiny trong container không tới được `localhost:92xx`.
    Kết quả trên có được sau khi nối tay: máy chủ plugin vào mạng `dx` của Desktiny (`DESKTINY_URL=http://gateway`),
    `socat` chuyển `localhost:9203`, `9204` trong `workspace-api`, `workspace-worker`.
  - Ô người được phân công cần **mã người dùng**, khai tên đăng nhập thì chính người đó bị 403; Sổ văn bản không báo
    lý do khi từ chối ([#19](https://github.com/Dking2007/Desktiny_expansion_pack/issues/19)).

- **Đã kiểm 29/11, lần 1 (Dking2007, `e63c8e8`, Windows 11, Python 3.13.16, Node 24.21.0):** `ruff check .` sạch;
  `pytest -q tests --ignore=tests/desktiny` 89 đạt; `node --test tests/js/*.test.mjs` 8/8; `scripts/dong_goi.py` đóng 19
  tệp; `kiem_phien_ban.py --tag v1.0.0`: 15 gói và plugin đúng dạng; CI `main` xanh. Tải lại hai tệp của Release
  `v1.0.0`, `SHA256SUMS` khớp cả hai.
- **Đã kiểm 03/12, lần 2 (`ba2802a`, nội dung giống hệt tag `v1.1.4`, clone mới, Mai1174; Ubuntu 22.04, Python 3.13.5 trong container, Node 22.23.5):**
  `ruff check .` sạch; `pytest -q tests --ignore=tests/desktiny` **100 đạt**; `node --test tests/js/*.test.mjs` **8/8**;
  `scripts/dong_goi.py` đóng **19** tệp `.zip`; `kiem_phien_ban.py --tag v1.1.4 --since v1.1.3` đạt (15 gói và plugin); `reuse lint` trên
  `git archive` **228/228**, đạt REUSE 3.3; CI `cai-vao-desktiny` xanh với Desktiny `v0.4.0` tới `v0.8.1`.
- **Đã kiểm 03/12 (tệp phát hành `v1.1.3` trên Desktiny `v0.8.1`, Mai1174):** gỡ gói Một cửa, cài gói Nhân sự rồi ngược lại, mỗi lần
  chạy trọn một hồ sơ qua trình duyệt, 14/14 bước. Lượt này thấy chữ “null” trong khung *Hạn giải quyết*; sửa ở `v1.1.4`, chạy lại
  từ tệp phát hành `v1.1.4` thì hết, đổi gói hai chiều vẫn 14/14 bước. **Chưa kiểm** trên máy chạy thật: trang của Nhắc hạn, Sổ văn bản, Sổ văn bản đến sau bản sửa.
- **Đã kiểm 04/12, lần 2 (Dking2007, clone mới tag `v1.2.0` `16f22fa`; Windows 11, Python 3.13.16, Node 24.21.0):** `ruff check .`
  sạch; `pytest -q tests --ignore=tests/desktiny` **105 đạt**; `node --test` hai tệp trong `tests/js` **8/8**; `scripts/dong_goi.py`
  đóng **19** tệp; `kiem_phien_ban.py --tag v1.2.0`: 15 gói và plugin đúng dạng. Release `v1.2.0`: tải
  `desktiny-expansion-pack-1.2.0.tar.gz`, `sha256sum -c SHA256SUMS` đạt. CI trên tag xanh: `test`, `reuse`, `may-sach`,
  `release`, `cai-vao-desktiny` với Desktiny `v0.4.0` tới `v0.8.3` (9/9).
- **Đã kiểm 05/12, lần 2 (tag `v1.3.1` `e0abc2d`, từ `git archive` và tệp phát hành, Mai1174; Ubuntu 22.04, Python 3.13 trong container, Node 22):** tải
  `desktiny-expansion-pack-1.3.1.tar.gz`, `sha256sum -c SHA256SUMS` đạt, nội dung trùng tag; `ruff check .` sạch; `pytest -q tests --ignore=tests/desktiny`
  **135 đạt**; `node --test` **8/8**; `scripts/dong_goi.py` đóng **24** tệp; `kiem_phien_ban.py --tag v1.3.1 --since v1.3.0`: 18 gói và plugin đúng dạng;
  `reuse lint` **271/271**; CI trên tag xanh, `cai-vao-desktiny` với Desktiny `v0.4.0` tới `v0.8.5` (11/11). Cài vào Core `v0.8.6` từ tệp phát hành: đổi gói
  Một cửa và Nhân sự hai chiều, mỗi chiều một hồ sơ qua trình duyệt 14/14 bước
  ([biên bản](https://github.com/Dking2007/DXOS_Desktiny/blob/main/docs/nghiem-thu.md)). Ba plugin kết nối Cảm biến, Truy xuất, Lịch hẹn chạy thật trên stack 0.8.5
  trước khi phát hành 1.3.0. **Chưa kiểm** lượt này trên máy chạy thật: các plugin kết nối còn lại.
- **Đã kiểm 05/12, lần 2 (tag `v1.3.3` `2f8c67d`, bản nộp, từ `git archive` và tệp phát hành, Mai1174; Ubuntu 22.04, Python 3.13 trong container, Node 22):**
  `desktiny-expansion-pack-1.3.3.tar.gz`: `sha256sum -c SHA256SUMS` đạt, nội dung trùng tag; `ruff check .` sạch; `pytest -q tests --ignore=tests/desktiny`
  **136 đạt**; `node --test` **8/8**; `scripts/dong_goi.py` đóng **24** tệp; `kiem_phien_ban.py --tag v1.3.3 --since v1.3.2`: 18 gói và plugin đúng dạng;
  `reuse lint` **271/271**; CI và workflow phát hành trên commit của tag xanh. Cài vào Core `v1.0.1` từ tệp phát hành: gói giao diện Một cửa và
  plugin đóng gói qua trình duyệt, đổi gói Một cửa và Nhân sự hai chiều, Core giữ nguyên 14 container
  ([kết quả](https://github.com/Dking2007/DXOS_Desktiny/pull/150#issuecomment-7431673237)). **Chưa kiểm** lượt này trên máy chạy thật: các plugin
  kết nối (CI `cai-vao-desktiny` cài thử vào `v1.0.1`); sửa chấm lại KPI của Tiền lương và KPI 1.2.3 đã chạy qua trình duyệt khi làm #50.
- **Đã kiểm 05/12, lần 2 (tag `v1.3.1` `e0abc2d`, Raphael-Fug; Windows 11, Python 3.13.5 venv mới, Node 22.17.0, clone mới, không Docker):** `ruff check .`
  sạch; `pytest -q tests --ignore=tests/desktiny` **135 đạt**; `node --test tests/js/*.test.mjs` **8/8**; `scripts/dong_goi.py` đóng **24** tệp, kho không
  đổi; `kiem_phien_ban.py --tag v1.3.1`: 18 gói và plugin đúng dạng, nhưng console Windows mặc định vẫn lỗi `UnicodeEncodeError`, phải đặt
  `PYTHONIOENCODING=utf-8`. Ảnh trong 9 README: 89 tham chiếu tới 60 tệp, **0 thiếu**; 98 link cục bộ, **0 hỏng**; link ngoài chưa kiểm.
- **Đã kiểm 05/12, lần 2 (tag `v1.3.3` `2f8c67d`, bản nộp, Raphael-Fug; Windows 11, Python 3.13.5 venv mới, Node 22.17.0, clone mới, không Docker):**
  `ruff check .` sạch; `pytest -q tests` **136 đạt**, 2 bỏ qua (cần `DESKTINY_DIR`; `test_cai_vao_desktiny.py` cần thêm phụ thuộc Python của Desktiny, CI
  `cai-vao-desktiny` chạy phần này); `node --test tests/js/*.test.mjs` **8/8**; `scripts/dong_goi.py` đóng **24** tệp, kho không đổi;
  `kiem_phien_ban.py --tag v1.3.3 --since v1.3.2`: 18 gói và plugin đúng dạng. Ảnh trong 9 README: 99 tham chiếu, **0 thiếu**; 98 link cục bộ (39 neo),
  **0 hỏng**; link ngoài chưa kiểm.
- **Đã kiểm 05/12 (bản trực tuyến, Desktiny `v0.8.6`, Raphael-Fug):** nâng plugin Văn thư lên bản của `v1.3.1`. Trang của Tính hạn 1.1.4 (đóng gói), Sổ văn
  bản 1.2.1, Ký số 1.2.0, Sổ văn bản đến 1.1.1 mở được; ba plugin kết nối qua kiểm tra sức khỏe. Máy chủ plugin dựng từ `may-chu-plugin-1.3.1.zip` lúc đầu
  không chạy (`Permission denied`: `dong_goi.py` ghi quyền `0600` cho tệp trong `.zip`, giải nén bằng `root` thì người dùng của container không đọc được), chạy `chmod -R a+rX lib sdk expansion` rồi dựng lại
  thì đạt. **Chưa kiểm** lượt này: cấp số, ký số, vào sổ trên bản trực tuyến; plugin Đọc giấy tờ trên máy chạy thật.
- **Đã kiểm 05/12, lần 2 (bản trực tuyến, Raphael-Fug):** gắn lần lượt sáu bản mở rộng của `v1.3.2` (đóng từ tệp phát hành) vào Desktiny `v1.0.0` trên
  desktiny.cloud, mỗi bản tắt trước khi gắn bản sau, rồi trả dữ liệu về bản chụp: Văn thư 21/21, Một cửa 29/29 (gồm liên kết trang nộp của Tiếp nhận và
  ngày nhận của Tính hạn với hồ sơ lập 03:05 giờ Việt Nam), Nhân sự 25/25, Vận hành 10/10, Làng nghề 16/16, Quản trị dữ liệu 6/6. Làng nghề cài sau Nhân
  sự thì Nhắc hạn chưa đọc biểu mẫu *Giấy chứng nhận OCOP* cho tới khi cấp thêm quyền (README sửa ở #54). Từ `v1.3.2` lên `v1.3.3` chỉ đổi plugin Tiền lương
  và KPI; plugin đóng gói Tính hạn 1.1.5 và Đọc giấy tờ 1.1.3 không đổi. Bản trực tuyến nay chạy Tính hạn 1.1.5. **Chưa kiểm** trên máy chạy thật: sửa chấm
  lại KPI của Tiền lương và KPI 1.2.3.
- **Đã kiểm 05/12, lần 2 (Dking2007, tag `v1.3.2` `8174ad6`, tệp phát hành; Windows 11 + Docker Desktop, Python 3.13):** CI trên tag và workflow
  `release` xanh; `cai-vao-desktiny` cài vào Desktiny `v0.4.0` tới `v1.0.0` (13 bản) đạt. Tải `desktiny-expansion-pack-1.3.2.tar.gz`, `sha256sum -c
  SHA256SUMS` đạt; giải nén so với `git archive v1.3.2`: 275 tệp, không khác; `kiem_phien_ban.py`: 18 gói và plugin đúng dạng; `dong_goi.py` đóng
  **24** tệp từ mã nguồn trong tệp phát hành. Cài vào Desktiny `v1.0.0` dựng từ tệp phát hành của nó (`scripts/chay_that.sh`): gỡ gói Một cửa, hồ sơ
  cũ vẫn mở được, cài gói Nhân sự và plugin Tính hạn (trang tải đủ 15 tệp), một hồ sơ qua trình duyệt 14/14 bước, 14 container của Core giữ nguyên
  ([biên bản](https://github.com/Dking2007/DXOS_Desktiny/blob/main/docs/nghiem-thu.md)). **Chưa kiểm** lượt này: plugin kết nối trên máy chạy thật.
- **Đã kiểm 05/12, lần 2 (Dking2007, tag `v1.3.3` `2f8c67d`, bản nộp, tệp phát hành; Windows 11 + Docker Desktop, Python 3.13):** CI của PR trên đúng
  cây tệp của tag xanh 33/33, `cai-vao-desktiny` cài vào Desktiny `v0.4.0` tới `v1.0.1` (14 bản) đạt; workflow `release` xanh. Tải
  `desktiny-expansion-pack-1.3.3.tar.gz`, `sha256sum -c SHA256SUMS` đạt; giải nén so với `git archive v1.3.3`: 275 tệp, không khác; `kiem_phien_ban.py
  --tag v1.3.3 --since v1.3.2`: 18 gói và plugin đúng dạng, chạy được cả với console `cp1252`; `pytest` 136 đạt; `node --test` 8/8; `dong_goi.py` đóng
  **24** tệp từ mã nguồn trong tệp phát hành. Cài vào Desktiny `v1.0.1` dựng từ tệp phát hành của nó (`scripts/chay_that.sh`): đạt toàn bộ
  ([biên bản](https://github.com/Dking2007/DXOS_Desktiny/blob/main/docs/nghiem-thu.md)). **Chưa kiểm** lượt này: plugin kết nối trên máy chạy thật.

## 4. Rủi ro còn lại và cách xử lý

| Rủi ro | Mức | Việc cần làm | Người | Hạn |
|---|---|---|---|---|
| Chưa có Release (tiêu chí 3, 5 điểm) | Đã xử lý | `v1.0.0` phát hành 29/11/2026 ngay sau Desktiny `v0.5.0` ([#7](https://github.com/Dking2007/Desktiny_expansion_pack/issues/7)) | Dking2007 | xong |
| `requirements.txt` ghim một commit Desktiny, chưa phải tag | Đã xử lý | Đổi sang tag `v0.5.0` ([#7](https://github.com/Dking2007/Desktiny_expansion_pack/issues/7)) | Dking2007 | xong |
| SDK trang và phông chữ chép vào repo (tiêu chí 5) | Đã xử lý | `v1.1.3` bỏ phông khỏi kho, tải lúc đóng gói; SDK trang là mã của chính nhóm, test so với Desktiny đã ghim ([#8](https://github.com/Dking2007/Desktiny_expansion_pack/issues/8)) | Raphael-Fug | xong |
| Gói cài từ Release không nối được với Desktiny chạy bằng Docker trên Linux (`host.docker.internal`, `localhost:92xx`) | Trung bình | Thêm `extra_hosts` cho máy chủ plugin, ghi cách chạy trên một máy ([#18](https://github.com/Dking2007/Desktiny_expansion_pack/issues/18)) | Dking2007 | đã đóng #18 |
| Người được phân công phải khai bằng mã người dùng; Sổ văn bản không báo khi từ chối | Thấp | Nhận tên đăng nhập hoặc bộ chọn người; hiện lỗi trong khung ([#19](https://github.com/Dking2007/Desktiny_expansion_pack/issues/19)) | Mai1174 | đã đóng #19 |
| Hai luồng cần bản sửa của Desktiny sau 0.4.0 | Thấp | Dùng Desktiny 0.5.0; CI `cai-vao-desktiny` chạy với cả `v0.4.0` và `v0.5.0` | Mai1174 | 03/12 |

## 5. Đối chiếu tiêu chí PoF

| Tiêu chí (tối đa) | Lỗi bị trừ theo thể lệ | Bằng chứng | Trạng thái |
|---|---|---|---|
| 1. Quản lý mã nguồn (5) | không web viewer, không truy cập mở, không thực sự dùng | Kho công khai; commit không tính merge: Dking2007 32, Mai1174 29, Raphael-Fug 10 (29/11); PR #1–#6 | Đạt |
| 2. Giấy phép OSI (10) | thiếu giấy phép từng tệp; không tương thích; thiếu thông báo mục đích; thiếu toàn văn | Apache-2.0, `reuse lint` 230/230, toàn văn trong `LICENSES/`, NOTICE; README mục Giấy phép | Đạt |
| 3. Release (5) | không có; không theo phiên bản; định dạng không mở | [Releases](https://github.com/Dking2007/Desktiny_expansion_pack/releases) từ `v1.0.0` theo SemVer, `.tar.gz` kèm `SHA256SUMS` | Đạt |
| 4. Biên dịch từ mã nguồn (10) | thiếu hướng dẫn; công cụ đóng; không cấu hình được | [BUILD.md](BUILD.md); `build.sh`, `build.bat`, `make dist`; `--host`, chọn gói qua `CHON` | Đạt |
| 5. Thư viện, gói đính kèm (10) | đính kèm gói dự án khác; sửa mã gói đính kèm | SDK Python và phông chữ là phụ thuộc, lấy lúc dựng; trong kho chỉ có SDK trang của chính Desktiny, nguyên văn, ghi trong THIRD_PARTY | Đạt |
| 6. Tài liệu, giao tiếp (10) | thiếu bug tracker; thiếu changelog; thiếu README | README hai thứ tiếng, CHANGELOG, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT; Issues có nhãn, milestone | Đạt |

## 6. Phân công rà lại và ký

| Thành viên | Mục phụ trách | Lần 1 (trước 01/12) | Lần 2 (03/12, sau `v1.0.0`) |
|---|---|---|---|
| Dking2007 | 1 Giấy phép · 3 Phát hành · CI | Dking2007, 29/11/2026 | Dking2007, 05/12/2026 (`v1.2.0`, `v1.3.2`, `v1.3.3`) |
| Mai1174 | 3 Đóng gói, cài vào Desktiny · gói giao diện, plugin kết nối · `requirements.txt` | Mai1174, 29/11/2026 | Mai1174, 05/12/2026 (`v1.3.1`, `v1.3.3`) |
| Raphael-Fug | 2 Thành phần bên ngoài (#8) · plugin đóng gói · ảnh chụp trong README | Raphael-Fug, 29/11/2026 | Raphael-Fug, 05/12/2026 (`v1.3.1`, `v1.3.3`) |

Chúng tôi đã tự rà soát và khai báo trung thực theo thể lệ OLP PMNM 2026.
