<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
-->

# Changelog

Định dạng theo [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), đánh số theo [SemVer](https://semver.org/lang/vi/);
mức tăng cho repo và cho từng gói, plugin ghi ở [CONTRIBUTING](CONTRIBUTING.md#đánh-phiên-bản-và-phát-hành). Số của repo
độc lập với số của Desktiny.

## [Unreleased]

### Added
- Hướng dẫn tự tạo bản mở rộng thêm **Bước 6**: khoá của plugin kết nối trên Desktiny thật — lúc nào token và
  khoá ký đổi, dấu hiệu máy chủ còn giữ khoá cũ (khung trắng, `401 plugin_token_invalid`), cách đổi khoá và nạp lại
  bằng `docker compose … up -d`, gỡ rồi cài lại thì mất gì, giữ gì (#62).
- Chọn **người được phân công** theo tên: trang quản trị của Sổ văn bản 1.3.0, Ký số 1.3.0, Lịch hẹn 1.2.0, Tiền lương
  và KPI 1.3.0, Truy xuất 1.1.0 có danh bạ để đánh dấu rồi **Lưu phân công**, thay cho gõ mã người dùng ở Cấu hình (ô cũ
  chỉ dùng khi chưa chọn). Lựa chọn lưu ở dữ liệu của plugin (`phan-cong.json`). Tính hạn 1.1.6, Đọc giấy tờ 1.1.4 chỉ
  đổi theo tệp dùng chung.
- Lịch hẹn 1.1.0: khối trang chủ *Quầy hôm nay* (ba bước bắt đầu, số đang gọi, đang chờ, đã xong, nút mở quầy);
  nút **Lập hồ sơ** trên số đang phục vụ ở quầy.

### Changed
- Lịch hẹn: bảng gọi số phòng chờ làm lại cho TV — nền đỏ sẫm, số đang mời rất lớn kèm quầy, cột *Vừa gọi*, dải
  *Tiếp theo*, đồng hồ, nháy khi có số mới, giữ màn hình khi mất kết nối.
- Gói Một cửa 1.3.0: sáu quy trình thêm bước *Trả kết quả cho người dân tại quầy* (ghi ngày trả, người nhận; không
  đặt hạn) sau thông báo “Đã có kết quả”; hồ sơ chỉ đóng khi đã trả. Trang chủ đặt khối plugin lên đầu.
- Tiếp nhận 1.3.0: cổng tra cứu có hai trạng thái mới, *Có kết quả, mời đến nhận* (khi hồ sơ tới bước trả) và
  *Đã trả kết quả*; quy trình không có bước trả vẫn hiện như cũ.
- README: mục *Đội* bỏ cột số commit, chỉ giữ phần phụ trách chính.

### Fixed
- Tiếp nhận: mở `/tiep-nhan/cong/` sau reverse proxy không còn 404 (chuyển hướng tương đối tới trang nộp).

## [1.3.3] - 2026-12-05

**PATCH**: một plugin sửa lỗi, gói giao diện giữ nguyên; không cần quyền mới. Khuyên dùng với Desktiny **1.0.1**.

### Changed
- Job CI `cai-vao-desktiny` cài thử thêm vào Desktiny `v1.0.1`.
- Làng nghề: README thêm bước cấp cho **Nhắc hạn** quyền đọc biểu mẫu *Giấy chứng nhận OCOP*. Cài Làng nghề sau bản Nhân sự thì Nhắc hạn
  không theo dõi giấy chứng nhận OCOP cho tới khi quản trị viên chọn thêm biểu mẫu này (gặp khi thử 1.3.2 trên máy chủ thật).
- CHANGELOG theo đúng các mục của Keep a Changelog: mục *Tương thích* của 1.0.0 gộp vào *Changed*.

### Fixed
- **Tiền lương và KPI** 1.2.2 → 1.2.3: chấm lại về đúng mức điểm đã từng ghi (90 → 70 → 90) thì hồ sơ giữ điểm ở giữa, vì lần ghi cuối trùng khoá
  chống gửi trùng với lần đầu nên Desktiny không ghi lại.
- `scripts/kiem_phien_ban.py` báo `UnicodeEncodeError` trên console Windows mặc định; nay tự ghi ra UTF-8 như `dong_goi.py`.

Cập nhật: dựng lại máy chủ plugin rồi cập nhật plugin *Tiền lương và KPI* ở *Quản trị › Plugin*.

## [1.3.2] - 2026-12-05

**PATCH**: sửa lỗi gặp khi gắn lần lượt sáu bản mở rộng lên máy chủ thật, và quyền tệp trong `.zip`. Sáu plugin tăng số, gói giao diện giữ nguyên; không cần quyền mới.

### Fixed
- Tệp trong các `.zip` đóng ra có quyền `0644` thay vì `0600`. Trước đây giải nén `may-chu-plugin-*.zip` trên Linux rồi dựng image thì mọi máy chủ
  plugin dừng với `Permission denied`. Với bản 1.3.1 trở về trước: chạy `chmod -R a+rX lib sdk expansion` trước khi dựng, hoặc dùng `make up` từ mã nguồn.

- **Tiền lương và KPI** 1.2.1 → 1.2.2:
  - Nút *Lưu bậc lương* và *Lưu hồ sơ lương* bấm không có tác dụng (nút nằm ngoài biểu mẫu), nên không khai được lương trên giao diện.
  - Ghi điểm KPI luôn báo “Dữ liệu gửi lên không hợp lệ”: khoá chống gửi trùng chứa chữ có dấu, không gửi được trong tiêu đề HTTP.
- **Chấm công GPS** 1.1.0 → 1.1.1: *Xuất CSV* gọi sai địa chỉ khi máy chủ plugin nằm sau một tiền tố đường dẫn (`https://máy-chủ/cham-cong/`).
- **Tiếp nhận trực tuyến** 1.2.1 → 1.2.2: địa chỉ trang nộp hồ sơ hiện ở trang quản trị thiếu tiền tố đó.
- Ngày tính theo giờ Việt Nam, không theo UTC. Trước đây từ 0 giờ đến 7 giờ sáng thì lệch một ngày:
  - **Tính hạn** 1.1.4 → 1.1.5: khung *Hạn giải quyết* ghi ngày nhận là hôm trước, hồ sơ làm trong ngày báo quá hạn ngay khi lập.
  - **Nhắc hạn** 1.1.1 → 1.1.2: số ngày còn lại dư một ngày.
  - **Cảm biến thiết bị** 1.1.0 → 1.1.1: *Thời điểm đo* trong phiếu sự cố ghi theo `+07:00`.
- `HUONG-DAN-CAI.txt` ghi rõ bản Làng nghề phải cài plugin Truy xuất nguồn gốc trước gói (Desktiny từ chối gói nếu làm ngược lại).
- README bản Một cửa: luồng tạo hồ sơ từ cổng trực tuyến cần một biểu mẫu tiếp nhận riêng. Biểu mẫu thủ tục bắt buộc những trường cổng không hỏi nên
  luồng dừng và không tạo hồ sơ.

Cập nhật: dựng lại máy chủ plugin rồi cập nhật sáu plugin trên ở *Quản trị › Plugin*; không cần quyền mới.

### Changed
- Khuyên dùng với Desktiny **1.0.0** (cùng mã chạy với 0.8.6, cam kết API và định dạng gói ổn định). Job CI `cai-vao-desktiny` cài thử thêm vào
  Desktiny `v0.8.6` và `v1.0.0`.

## [1.3.1] - 2026-12-05

**PATCH**: nút của plugin đọc rõ ở chế độ tối của Desktiny 0.8.6. *Đọc giấy tờ* 1.1.2 → 1.1.3, *Tính hạn* 1.1.3 → 1.1.4;
gói và plugin khác không đổi. Cập nhật hai plugin ở *Quản trị › Plugin*.

### Fixed
- `sdk/chung.css`: nút dùng chữ `--dk-on-teal` (Desktiny 0.8.6 gửi kèm theme: trắng ở chế độ sáng, sẫm ở chế độ tối)
  thay chữ trắng cố định; ở chế độ tối nền nút là màu sáng nên chữ trắng chỉ còn khoảng 2,5:1. Desktiny cũ không gửi biến
  này thì vẫn là chữ trắng như trước.
- Đóng gói bằng Python cũ hơn 3.11 (ví dụ Ubuntu 22.04) báo rõ cần bản nào thay vì lỗi `No module named 'tomllib'`.

## [1.3.0] - 2026-12-04

**MINOR**: thêm một bản mẫu và hai plugin; các gói đã có giữ nguyên. Cài đè được 1.2.0, không cần quyền mới: thay máy chủ plugin rồi cập nhật manifest
của Cảm biến và Tiếp nhận trực tuyến ở *Quản trị › Plugin*. Plugin mới thì cài như thường lệ, thêm biến của chúng vào `deploy/.env`.

### Added
- Bản mẫu **Làng nghề và sản phẩm OCOP** (`expansion/lang-nghe`): gói giao diện với bốn quy trình, và plugin **Truy xuất nguồn gốc lô hàng**
  (`truy-xuat` 1.0.0, cổng 9210): nhật ký công đoạn chỉ ghi thêm và nối bằng mã băm, gắn số đo của cảm biến, chỉ công bố qua bước quy trình đã duyệt,
  tem QR có dấu niêm, trang người mua, phản ánh, thu hồi lô, dữ liệu theo GS1 EPCIS 2.0.
- Plugin **Lịch hẹn và quầy tiếp dân** cho bản Một cửa (`lich-hen` 1.0.0, cổng 9211): đặt lịch không cần tài khoản, cấp số và gọi lượt, bảng phòng chờ
  có giọng đọc, theo dõi lượt trên điện thoại, chấm điểm, số liệu chờ và vắng hẹn.
- Cảm biến thiết bị 1.1.0: cấu hình `khoa_chia_se` và đường `GET /share/so-do` để plugin khác đọc số đo; mặc định tắt.
- `lib/mo_rong`: tạo mã QR (`qr`), câu hỏi chống máy gửi tự động và mã ngắn cho trang công khai (`cong`).
- CI cài thử thêm vào Desktiny `v0.8.4`. Trang của plugin đóng gói (Tính hạn, Đọc giấy tờ) không mở được trên riêng bản Desktiny này; dùng 0.8.5 trở lên.

### Changed
- Tiếp nhận trực tuyến 1.2.1: dùng phần trang công khai chung (`sdk/cong.css`, `sdk/giay.js`, `mo_rong.cong`); chức năng không đổi.
- Mọi máy chủ plugin: Desktiny chưa trả lời thì dùng tiếp cấu hình đọc được lần trước thay vì về mặc định.

### Security
- Giới hạn theo địa chỉ ở trang công khai tính cả dải IPv6 /64 là một nơi và tự quên địa chỉ cũ; trang *Nộp hồ sơ* giới hạn số lần mở.
- JSON lồng quá sâu hoặc sai kiểu bị từ chối (400, 422) thay vì gây lỗi máy chủ.

## [1.2.0] - 2026-12-04

**MINOR**: cổng công dân của Tiếp nhận trực tuyến (1.1.0 → 1.2.0) có thêm chức năng và một cấu hình; các gói và plugin khác giữ nguyên. Cài đè được
1.1.4, không cần quyền mới: thay máy chủ plugin rồi cập nhật manifest của plugin ở *Quản trị › Plugin*.

### Added
- Hồ sơ bị trả lại thì người nộp ghi nội dung bổ sung ngay ở trang *Tra cứu* bằng hai mã (tối đa 3 lần mỗi lượt trả lại, 2000 ký tự, không nhận tệp).
  Cán bộ đọc ở khung *Nộp trực tuyến* của hồ sơ rồi tự sửa và trình lại; cổng không ghi gì vào hồ sơ.
- Sự kiện *Người nộp đã gửi bổ sung* (`bo_sung_truc_tuyen`) để luồng tự động báo cán bộ; chỉ mang mã và tên thủ tục, không mang nội dung.
- Tự xoá họ tên, CCCD, điện thoại, địa chỉ và nội dung ở cổng sau khi hồ sơ kết thúc: cấu hình `so_ngay_luu`, **mặc định 90 ngày, áp dụng cả cho yêu cầu
  cũ**; đặt 0 để không tự xoá. Mã và tình trạng vẫn tra được; hồ sơ trong Desktiny không đổi.

### Security
- Tra cứu gửi hai mã trong thân yêu cầu (`POST /cong/api/tra-cuu`) thay vì trên địa chỉ, nên mã bí mật không còn nằm trong nhật ký của proxy.
  `GET /cong/api/tra-cuu` không còn nữa.

## [1.1.4] - 2026-12-03

**PATCH**: chỉ sửa lỗi hiển thị ở bốn plugin; gói giao diện và các plugin khác giữ nguyên. Tương thích như 1.1.3.

### Fixed
- Chữ “null” hiện trên trang plugin ở chỗ không có gì để hiện: khung *Hạn giải quyết* của mọi hồ sơ đã kết thúc và ô ngày được chọn (Tính hạn
  1.1.3), widget trang chủ khi danh sách ngắn (Nhắc hạn 1.1.1, Sổ văn bản đến 1.1.1), trang quản trị (Nhắc hạn, Sổ văn bản 1.2.1).

## [1.1.3] - 2026-12-03

**PATCH**: đổi cách dựng, tài liệu và hai lỗi hiển thị trong SDK trang. Plugin Tính hạn và Đọc giấy tờ 1.1.1 → 1.1.2 vì mang
SDK; các `.zip` khác chỉ khác 1.1.2 ở tệp `NOTICE`. Tương thích: Desktiny tối thiểu 0.4.0, khuyên dùng 0.8.1; CI cài thật vào Desktiny
`v0.4.0` tới `v0.8.1`.

### Changed
- Kho và gói nguồn không còn chứa phông chữ của dự án khác (10 tệp `.woff2`, OFL-1.1): `scripts/phong_chu.py` tải từ hai
  gói npm `@fontsource` ghim phiên bản và SHA-256 khi đóng gói (#8).
- `make dist`, `make test`, `make lint`, `build.sh`, `build.bat` tự tạo `.venv` khi Python chưa có SDK; không cài gì vào
  Python hệ thống.

### Fixed
- Dựng theo README trên Ubuntu 24.04 sạch không chạy được: `pip install` bị chặn (`externally-managed-environment`),
  `build.sh` thiếu quyền chạy. Thêm [BUILD.md](BUILD.md) và job CI `may-sach` dựng từ gói nguồn trong `ubuntu:24.04`.
- Quốc hiệu tràn khỏi tờ văn bản xem trước khi khung hẹp (Cấp số văn bản): khung hẹp thì xếp thành một cột.
- Trang Phân công ký số, cấp số hiện chữ “null” khi mọi người được khai đều hợp lệ.

## [1.1.2] - 2026-11-30

**PATCH**: đổi cách đóng gói, tài liệu và một bản vá nhỏ ở plugin Lương KPI (1.2.1). Các `.zip` khác giữ nguyên tên;
nội dung chỉ thêm tệp giấy phép. Tương thích: Desktiny tối thiểu 0.4.0, khuyên dùng 0.8.0; CI cài thật vào Desktiny `v0.4.0` tới
`v0.8.0`.

### Added
- Mỗi `.zip` tự mang giấy phép: `LICENSE` và `NOTICE` ở mọi gói giao diện, plugin và gói máy chủ; plugin có SDK trang và
  phông thêm `THIRD_PARTY_NOTICES.md` cùng hai bản SIL OFL 1.1 cạnh phông; gói máy chủ thêm `THIRD_PARTY.md`. Trước đây
  phông OFL và SDK Apache-2.0 nằm trong `.zip` mà không kèm văn bản giấy phép. Test mở từng `.zip` sau khi đóng gói.

### Changed
- Tài liệu: bước `pip install -r requirements.txt` trước khi đóng gói (README, ghi chú phát hành); bảng tương thích
  thêm 1.1.2; bỏ nhắc tác vụ VS Code không có trong kho; `SECURITY.md` hỗ trợ dòng 1.1.x.
- CI: token chỉ đọc, ghim phiên bản `pytest` và `ruff`.
- Huy hiệu REUSE lấy từ workflow `reuse.yml` (`fsfe/reuse-action` chạy `reuse lint` trên mỗi lần push và PR), thay
  huy hiệu của api.reuse.software: kho đã đăng ký và xác nhận e-mail nhưng máy chủ REUSE chưa trả kết quả
  (`uninitialised`).

### Security
- Plugin Lương KPI 1.2.0 → 1.2.1: chỉ gọi địa chỉ plugin Chấm công bằng `http` hoặc `https` (không đọc `file:`, `ftp:`
  từ cấu hình). Tên tệp đổi thành `plugin-luong-kpi-1.2.1.zip`; các gói và plugin khác giữ nguyên tên.

## [1.1.1] - 2026-11-30

**PATCH**: cách phát hành, gói và plugin không đổi.

### Changed
- Release chỉ đính kèm mã nguồn `desktiny-expansion-pack-<số>.tar.gz` và `SHA256SUMS`, không còn tệp gói cài chứa các
  `.zip` (định dạng mở, theo yêu cầu bản phát hành của thể lệ). Các gói cài đóng từ mã nguồn bằng `make dist`
  (Windows: `build.bat`); workflow vẫn chạy `dong_goi.py` để kiểm đóng gói được. README, CONTRIBUTING cập nhật theo.

## [1.1.0] - 2026-11-29

**MINOR**: trang quản trị chỉ rõ người được phân công (tính năng mới), Ký số có trang quản trị; sửa triển khai cùng máy
với Desktiny chạy bằng Docker trên Linux. Plugin: Sổ văn bản, Ký số, Tiền lương và KPI 1.2.0; Đọc giấy tờ, Tính hạn
1.1.1 (chỉ đổi tệp CSS dùng chung đóng kèm). CI cài thật vào Desktiny 0.4.0 đến 0.6.0.

### Added
- Trang quản trị của Sổ văn bản, Ký số, Tiền lương và KPI có khối **Người được phân công**: ai đang được phân công
  (theo tên), mục nào không khớp người nào (ví dụ gõ tên đăng nhập thay cho mã), danh bạ có nút sao chép mã để dán vào
  ô cấu hình. Ký số có trang quản trị mới, kèm mở khoá PIN từng người. Sổ văn bản và Ký số xin thêm quyền
  `people.list` (quản trị duyệt lại khi cập nhật). Sổ văn bản, Ký số, Tiền lương và KPI lên 1.2.0 (#19).

### Changed
- `THIRD_PARTY.md` ghi rõ vì sao giữ bản chép SDK trang và phông chữ (trang plugin chạy trong iframe cô lập), nguồn và
  bản chính xác; thêm test so `sdk/desktiny-plugin-sdk.js` với Desktiny ghim trong `requirements.txt` (#8).

### Fixed
- Sổ văn bản: cấp số bị từ chối (người không được phân công) nay hiện thông báo ngay cạnh nút và trên Desktiny,
  không còn trông như nút không có tác dụng khi khung thấp hơn form (#19).
- Máy chủ plugin chạy cùng máy với Desktiny dựng bằng Docker Compose (Linux): `deploy/compose.yaml` ánh xạ
  `host.docker.internal`; thêm `deploy/compose.cung-may.yaml` cho máy chủ plugin vào mạng của Desktiny và gọi
  `http://gateway`; README và `HUONG-DAN-CAI.txt` hướng dẫn đóng gói với `--host` và ánh xạ tên máy bên Desktiny (#18).
- Workflow phát hành cài `requirements.txt` trước khi kiểm số phiên bản và đóng gói (SDK Python là phụ thuộc từ #5,
  lần chạy theo tag `v1.0.0` lỗi vì thiếu bước này); chạy tay được cho một tag đã có (`workflow_dispatch`, đầu vào `tag`).

## [1.0.0] - 2026-11-29

Bản phát hành đầu tiên. Cần Desktiny **0.4.0** trở lên, khuyên dùng **0.5.0** (hai luồng cần bản sửa có từ 0.5.0, xem
Tương thích bên dưới).

### Added
- **Năm bản mở rộng mẫu** (`expansion/<bản>/`, mỗi bản một README, logo, ảnh màn hình):

  | Bản | Gói giao diện | Plugin |
  |---|---|---|
  | Nhân sự | `vn.mo-rong.nhan-su` 1.2.1: 7 quy trình, 3 luồng tự động, quy chế cho trợ lý | Chấm công GPS, Tiền lương và KPI, Nhắc hạn hồ sơ (1.1.0) |
  | Một cửa cấp xã | `vn.mo-rong.mot-cua-xa` 1.2.1: 6 thủ tục, 3 luồng tự động | Tiếp nhận trực tuyến, Sổ văn bản, Ký số (mô phỏng), Tính hạn, Đọc giấy tờ (1.1.0) |
  | Văn thư – điều hành | `vn.mo-rong.van-thu` 1.1.1: văn bản đến, đi, nộp lưu | Sổ văn bản đến (1.1.0); dùng chung Sổ văn bản, Ký số, Tính hạn |
  | Vận hành – giám sát thiết bị | `vn.mo-rong.van-hanh` 1.0.0: quy trình sự cố, mẫu luồng | Cảm biến thiết bị (1.0.0) |
  | Quản trị dữ liệu (minh họa) | — | Lưu trữ lịch sử hồ sơ (1.0.0): JSONL theo tháng, chuỗi sha256, truy nguồn |

  Quy trình của các gói có bước Kết thúc rõ ràng; luồng tự động cài ở trạng thái tắt. Mặc định lương theo Nghị định
  161/2026/NĐ-CP, thuế thu nhập cá nhân 5 bậc theo Luật 109/2025/QH15.
- **Công cụ**: `scripts/dong_goi.py` (`build.bat`, `build.sh`, `make build`) kiểm manifest như Desktiny rồi đóng gói,
  chọn được bản, gói, plugin, dùng chung plugin giữa các bản (`dung-chung.json`); `scripts/kiem_phien_ban.py` kiểm số
  phiên bản khi phát hành; `scripts/gia_lap_cam_bien.py` giả lập thiết bị.
- **Bộ khung plugin**: máy chủ plugin dùng chung `lib/mo_rong` (kiểm chữ ký HMAC, phiên người xem, giới hạn tần suất,
  lỗi dạng JSON, SQLite); SDK Python `desktiny-plugin` 0.3.1 là phụ thuộc cài theo `requirements.txt`; SDK và giao diện cho trang
  plugin (`sdk/`), cấu hình triển khai Docker Compose (`deploy/`).
- **An toàn**: chỉ người quản trị khai trong cấu hình plugin mới cấp số, ký (khi bước không chỉ định người ký), chốt
  KPI; danh sách để trống thì không ai làm được, cài mới không mở cho mọi người; người tạo không tự ký; CSV xuất ra chặn công thức; cổng
  công khai giới hạn tần suất, chỉ tin `X-Forwarded-For` khi bật `TRUST_PROXY=1`; sổ văn bản chỉ hiện số của hồ sơ
  người xem mở được; Tiếp nhận và Cảm biến giữ sự kiện trong hàng chờ, gửi lại khi Desktiny lỗi; container chạy bằng
  người dùng thường, hệ tệp chỉ đọc.
- **Kiểm thử và CI**: test máy chủ plugin với Desktiny giả, test đóng gói, test trang (Node), test cài thật vào
  Desktiny (`tests/desktiny`, chạy trong CI với Desktiny `v0.4.0`).
- **Tài liệu**: README tiếng Việt và tiếng Anh (banner, sơ đồ động, ảnh màn hình, GIF), hướng dẫn tự tạo bản mở rộng,
  CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, mẫu issue và PR.
- `SELF_REVIEW.md`: tự rà soát theo tiêu chí PoF của thể lệ, rủi ro còn lại có người và hạn; README có link bản chạy
  trực tuyến <https://desktiny.cloud/>.

### Changed
- Desktiny 0.4.0: cài và chạy được mọi gói, plugin. Hai luồng cần bản sửa có từ Desktiny 0.5.0: chủ hồ sơ trình được
  hồ sơ do luồng tạo (luồng cảm biến → hồ sơ sự cố; sổ tiếp nhận gắn mã hồ sơ), và hồ sơ không kẹt khi quy trình kết
  thúc bằng thông báo (các gói mẫu đã có bước Kết thúc nên không bị ảnh hưởng). Test cài thật tự bỏ qua hai ca này,
  kèm lý do, khi chạy với 0.4.0.
- Desktiny 0.5.0: chạy đủ mọi ca. CI cài thật vào cả hai bản (`v0.4.0`, `v0.5.0`); SDK Python lấy từ tag `v0.5.0`.

### Fixed
- SDK trang plugin (`sdk/mo-rong.js`): `server('/api/…')` ghép đường dẫn vào gốc của plugin (phần trước `/ui/`)
  thay vì gốc tên miền, nên plugin kết nối chạy sau reverse proxy có tiền tố (`https://máy-chủ/ky-so/`) gọi đúng máy
  chủ của mình; trước đây trình duyệt báo lỗi CORS do gọi nhầm `https://máy-chủ/api/…`.

[Unreleased]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.3.3...HEAD
[1.3.3]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.3.2...v1.3.3
[1.3.2]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.3.1...v1.3.2
[1.3.1]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.1.4...v1.2.0
[1.1.4]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.1.3...v1.1.4
[1.1.3]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.1.2...v1.1.3
[1.1.2]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/Dking2007/Desktiny_expansion_pack/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/Dking2007/Desktiny_expansion_pack/releases/tag/v1.0.0
