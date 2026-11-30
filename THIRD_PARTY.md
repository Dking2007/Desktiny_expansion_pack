<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
-->

# Thành phần bên thứ ba

Repo này không có thư viện phụ thuộc nào được cài kèm trong bản phân phối. Phần được sao chép nguyên văn từ bên ngoài:

## Vì sao chép vào repo

Trang plugin chạy trong iframe `sandbox` của Desktiny, origin `null`: trang không tải được tệp từ Desktiny hay từ một
plugin khác (không cookie, không cùng origin). Vì vậy mỗi gói, mỗi plugin phải tự mang SDK trang và phông chữ trong
`.zip` của mình; `scripts/dong_goi.py` chép `sdk/desktiny-plugin-sdk.js` và `sdk/phong-chu/*.woff2` vào `ui/` của từng
gói. Các tệp này chép **nguyên văn, không sửa** (chỉ khác ký tự xuống dòng), giữ header và giấy phép gốc; không phải mã
của nhóm và không tính là phần đóng góp của repo ([#8](https://github.com/Dking2007/Desktiny_expansion_pack/issues/8)).

Mỗi `.zip` do `scripts/dong_goi.py` tạo đều mang theo giấy phép để chuyển đi một mình vẫn đủ: `LICENSE` (Apache-2.0) và
`NOTICE` ở gốc mọi gói; plugin có SDK trang và phông thêm `THIRD_PARTY_NOTICES.md` (bảng thành phần bên thứ ba) và hai
bản OFL (`ui/phong-chu/OFL-BeVietnamPro.txt`, `ui/phong-chu/OFL-SourceSans3.txt`) cạnh phông; gói máy chủ plugin thêm
`THIRD_PARTY.md`. `tests/test_dong_goi.py` mở từng `.zip` sau khi đóng gói để kiểm.

## Phông chữ (`sdk/phong-chu/`)

| Thành phần | Giấy phép | Nguồn | Tệp |
|---|---|---|---|
| Be Vietnam Pro, © 2021 The Be Vietnam Pro Project Authors | SIL OFL 1.1 ([bản đầy đủ](sdk/phong-chu/OFL-BeVietnamPro.txt)) | https://github.com/bettergui/BeVietnamPro | `be-vietnam-pro-{latin,vietnamese}-{400,600,700}-normal.woff2` |
| Source Sans 3, © 2023 Adobe, tên dành riêng "Source" | SIL OFL 1.1 ([bản đầy đủ](sdk/phong-chu/OFL-SourceSans3.txt)) | https://github.com/adobe-fonts/source-sans | `source-sans-3-{latin,vietnamese}-{400,600}-normal.woff2` |

Nguồn chép: gói npm `@fontsource/be-vietnam-pro` **5.1.1** và `@fontsource/source-sans-3` **5.1.1** (đúng bản
Desktiny v0.5.0 và v0.5.1 ghim trong `apps/shared/package.json`), thư mục `files/`. Các tệp `.woff2` là bản tập con
(latin, vietnamese) của phông gốc, giữ nguyên tên tệp; đã so 29/11: trùng từng byte với `files/` của hai gói này. Giấy
phép OFL yêu cầu giữ thông báo bản quyền và không bán riêng phông chữ; hai tệp giấy phép nằm cạnh phông.

## Mã của Desktiny

SDK Python `desktiny-plugin` là phụ thuộc, cài từ mã nguồn Desktiny theo `requirements.txt`, không chép vào repo.

| Tệp trong repo | Nguồn | Bản | Giấy phép |
|---|---|---|---|
| `sdk/desktiny-plugin-sdk.js` (SDK trang) | `packages/plugin-sdk/desktiny-plugin-sdk.js` của [DXOS_Desktiny](https://github.com/Dking2007/DXOS_Desktiny) | tag `v0.5.0` ghim trong `requirements.txt` (trùng nguyên văn `v0.5.1`) | Apache-2.0, © 2026 Desktiny contributors |

SDK trang không có trong gói Python nên không cài được như phụ thuộc. Test `tests/desktiny/test_ban_chep_sdk.py` so
bản chép với tệp của Desktiny theo tag trong `requirements.txt` (bỏ qua khác biệt CRLF/LF); chạy thật ở job CI
`cai-vao-desktiny`, ô `v0.5.0`. Khi nâng tag trong `requirements.txt`, chép lại tệp từ tag mới.
