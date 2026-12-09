<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
-->

<img src="packs/mot-cua-xa/assets/logo.svg" width="72" align="right" alt="Logo">

# Bản mẫu: Một cửa cấp xã

> Gói `vn.mo-rong.mot-cua-xa` **1.3.0** · **6** plugin riêng · Cần Desktiny **0.4.0** trở lên · Giấy phép Apache-2.0

<p align="center">
  <img src="anh/dang-nhap.webp" alt="Trang đăng nhập của cán bộ" width="49%">
  <img src="anh/trang-chu.webp" alt="Trang chủ với gói Một cửa" width="49%">
</p>

Bản mở rộng mẫu cho **bộ phận một cửa của UBND cấp xã**. Bản này lo trọn đường đi của một hồ sơ thủ tục:
- người dân đặt lịch hẹn, nộp trực tuyến hoặc tại quầy;
- quầy gọi số theo thứ tự, người dân theo dõi lượt trên điện thoại;
- cán bộ đọc giấy tờ để điền sẵn hồ sơ;
- tự tính hạn theo ngày làm việc;
- lãnh đạo duyệt;
- cấp số văn bản và ký số;
- cán bộ tiếp nhận trả kết quả tại quầy, ghi ngày trả và người nhận;
- người dân tra cứu kết quả và kiểm tra mã ký.

**Bắt đầu từ đâu:** trang chủ có khối *Quầy hôm nay* ghi ba bước (gọi số → lập hồ sơ → theo dõi hạn và trả kết quả)
cùng nút mở quầy. Ở quầy, số đang phục vụ có nút **Lập hồ sơ** mở ngay hộp tạo hồ sơ.

Đây là **bản mẫu**: các thủ tục, thời hạn và ngày lễ chỉ là mặc định, còn ký số là mô phỏng. Muốn dùng thật, hãy đối
chiếu với bộ thủ tục hành chính đang áp dụng, hoặc chép thư mục này làm điểm xuất phát (xem
[Tự tạo bản mở rộng](../../README.md#tự-tạo-bản-mở-rộng)).

```
expansion/mot-cua-xa/
├── packs/mot-cua-xa/         gói giao diện “Một cửa cấp xã”
└── plugins/
    ├── so-van-ban/           Sổ văn bản                (plugin kết nối, cổng 9203)
    ├── ky-so/                Ký số văn bản             (plugin kết nối, cổng 9204)
    ├── tiep-nhan/            Tiếp nhận trực tuyến      (plugin kết nối, cổng 9206)
    ├── lich-hen/             Lịch hẹn và quầy tiếp dân (plugin kết nối, cổng 9211)
    ├── tinh-han/             Tính hạn theo ngày làm việc (plugin đóng gói)
    └── doc-giay-to/          Đọc giấy tờ, điền sẵn     (plugin đóng gói)
```

Sổ văn bản, Ký số và Tính hạn cũng được bản [Văn thư – điều hành](../van-thu/README.md) dùng chung. Sửa các plugin
này thì nhớ kiểm tra cả bản đó.

## Ảnh màn hình

<table>
  <tr>
    <td width="50%" valign="top"><a href="anh/cong-nop-ho-so.webp"><img src="anh/cong-nop-ho-so.webp" alt="Trang công khai Nộp hồ sơ: chọn thủ tục, xem giấy tờ cần mang" width="100%"></a><br><sub>Trang công khai <b>Nộp hồ sơ</b>: chọn thủ tục, xem giấy tờ cần mang</sub></td>
    <td width="50%" valign="top"><a href="anh/cong-tra-cuu.webp"><img src="anh/cong-tra-cuu.webp" alt="Trang công khai Tra cứu: phiếu tiếp nhận, dòng thời gian, ngày hẹn trả" width="100%"></a><br><sub>Trang công khai <b>Tra cứu</b>: phiếu tiếp nhận, dòng thời gian, ngày hẹn trả</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="anh/tiep-nhan.webp"><img src="anh/tiep-nhan.webp" alt="Quản trị Hồ sơ nộp trực tuyến: số liệu 14 ngày, theo thủ tục, sổ tiếp nhận" width="100%"></a><br><sub>Quản trị <b>Hồ sơ nộp trực tuyến</b>: số liệu 14 ngày, theo thủ tục, sổ tiếp nhận</sub></td>
    <td width="50%" valign="top"><a href="anh/tinh-han.webp"><img src="anh/tinh-han.webp" alt="Tính hạn giải quyết theo ngày làm việc, trên tờ lịch" width="100%"></a><br><sub><b>Tính hạn giải quyết</b> theo ngày làm việc, trên tờ lịch</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="anh/so-van-ban.webp"><img src="anh/so-van-ban.webp" alt="Sổ văn bản: sổ kẻ dòng theo năm, dải 12 tháng, số mới nhất được đánh dấu" width="100%"></a><br><sub><b>Sổ văn bản</b>: sổ kẻ dòng theo năm, dải 12 tháng, số mới nhất được đánh dấu</sub></td>
    <td width="50%" valign="top"><a href="anh/cap-so.webp"><img src="anh/cap-so.webp" alt="Cấp số văn bản trên hồ sơ: chọn sổ, xem trước phần đầu văn bản" width="100%"></a><br><sub><b>Cấp số văn bản</b> trên hồ sơ: chọn sổ, xem trước phần đầu văn bản</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="anh/ky-so.webp"><img src="anh/ky-so.webp" alt="Ký số trên hồ sơ: chọn tài liệu, nhập PIN, phiếu xác nhận có mã" width="100%"></a><br><sub><b>Ký số</b> trên hồ sơ: chọn tài liệu, nhập PIN, phiếu xác nhận có mã</sub></td>
    <td width="50%" valign="top"><a href="anh/cong-xac-thuc.webp"><img src="anh/cong-xac-thuc.webp" alt="Trang công khai Xác thực chữ ký số: nhập hoặc quét mã" width="100%"></a><br><sub>Trang công khai <b>Xác thực chữ ký số</b>: nhập hoặc quét mã</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="anh/quy-trinh.webp"><img src="anh/quy-trinh.webp" alt="Quy trình Đăng ký khai sinh trên canvas của Desktiny" width="100%"></a><br><sub>Quy trình <b>Đăng ký khai sinh</b> trên canvas của Desktiny</sub></td>
    <td width="50%" valign="top"><a href="anh/bang-goi-so.webp"><img src="anh/bang-goi-so.webp" alt="Bảng gọi số ở phòng chờ: chỉ hiện số và quầy" width="100%"></a><br><sub><b>Bảng gọi số</b> ở phòng chờ: chỉ hiện số và quầy, không hiện họ tên</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="anh/dat-lich.webp"><img src="anh/dat-lich.webp" alt="Trang công khai Đặt lịch hẹn và phiếu hẹn trên điện thoại" width="100%"></a><br><sub>Trang công khai <b>Đặt lịch hẹn</b> và phiếu hẹn trên điện thoại</sub></td>
    <td width="50%" valign="top"><a href="anh/quay-tiep-dan.webp"><img src="anh/quay-tiep-dan.webp" alt="Quầy tiếp dân: người đang làm việc, hàng chờ, cấp số cho người không hẹn" width="100%"></a><br><sub><b>Quầy tiếp dân</b>: người đang làm việc, hàng chờ, cấp số cho người không hẹn</sub></td>
  </tr>
</table>

<sub>Ảnh chụp từ bản chạy thử với dữ liệu mẫu: tên người, cơ quan, số liệu là giả. Plugin nhận màu của gói giao diện đang dùng nên đổi theo màu gói.</sub>

## Gói giao diện `vn.mo-rong.mot-cua-xa`

| Phần | Nội dung |
|---|---|
| Giao diện | Trang chủ đặt khối plugin (*Quầy hôm nay*) lên đầu. Màu đỏ – vàng, logo, trang đăng nhập “Cổng làm việc của cán bộ” với nút “Đăng nhập cán bộ” và ghi chú cho người dân. Đổi “Hồ sơ” thành “Hồ sơ thủ tục”. Ẩn Nhắn tin. |
| Quy trình và biểu mẫu | Đăng ký khai sinh, kết hôn, khai tử; Chứng thực bản sao; Xác nhận tình trạng hôn nhân; Hoà giải ở cơ sở; mẫu “Lấy ý kiến ban, ngành”. Sau bước ký, người lập hồ sơ nhận thông báo “Đã có kết quả, mời người dân đến nhận”, rồi làm bước **Trả kết quả cho người dân tại quầy** (ghi ngày trả, người nhận; không đặt hạn vì người dân tự chọn ngày đến). Hồ sơ chỉ đóng khi bước này xong. Cổng tra cứu báo “mời đến nhận” khi kết quả về quầy và “Đã trả kết quả” khi đã trao |
| Luồng tự động (cài ở trạng thái **tắt**) | Nhắc hồ sơ bị trả lại mà 1 ngày chưa bổ sung; Cảnh báo hồ sơ quá hạn; Báo lãnh đạo khi hồ sơ bị từ chối |
| Kiến thức cho trợ lý AI | Hướng dẫn tiếp nhận, thời hạn giải quyết, hồ sơ nộp trực tuyến |

Biểu mẫu có sẵn các trường mà plugin dùng. Đổi mã trường thì phải đổi cả plugin:

| Trường | Plugin dùng |
|---|---|
| `ho_ten`, `ngay_sinh`, `so_cccd`, `noi_thuong_tru` | Đọc giấy tờ |
| `so_van_ban`, `ngay_van_ban` | Sổ văn bản |
| `ma_tra_cuu` | Tiếp nhận trực tuyến |
| `so_ngay_giai_quyet` | Tính hạn |

## Plugin

| Plugin | Dạng | Làm gì | Gắn vào Desktiny |
|---|---|---|---|
| **Sổ văn bản** `so-van-ban` | kết nối | Sổ theo loại văn bản, số liên tục theo năm, không nhảy số, không trùng; số đã huỷ vẫn giữ trong sổ | Bước **Cấp số văn bản**; nút *Cấp số văn bản* trên hồ sơ (ghi số và ngày vào hồ sơ); tab *Số văn bản*; trang *Sổ văn bản* |
| **Ký số văn bản** `ky-so` | kết nối | Ký tài liệu của hồ sơ bằng mã PIN cá nhân, gắn phiếu xác nhận (Word) có mã; trang công khai để kiểm mã | Bước chạy lâu **Ký số văn bản** (chờ người ký); trang *Văn bản chờ ký*; nút *Ký số* |
| **Tiếp nhận trực tuyến** `tiep-nhan` | kết nối | Trang công khai để nộp yêu cầu và tra cứu tình trạng bằng mã tra cứu và mã bí mật (không cần tài khoản); nhận hồ sơ từ hệ thống ngoài bằng khoá | Sự kiện **có yêu cầu nộp trực tuyến** để luồng tạo hồ sơ; **người nộp đã gửi bổ sung** để luồng báo cán bộ; cập nhật tình trạng theo sự kiện của hồ sơ; khung trên hồ sơ |
| **Lịch hẹn và quầy tiếp dân** `lich-hen` | kết nối | Người dân đặt giờ đến không cần tài khoản, theo dõi còn mấy lượt, huỷ hẹn, chấm điểm; cán bộ cấp số và gọi lượt; bảng gọi số đọc thành tiếng ở phòng chờ | Trang *Quầy tiếp dân*; trang quản trị (thời gian chờ, tỉ lệ vắng hẹn, điểm hài lòng); sự kiện **có lịch hẹn mới**, **người dân chấm 1 hoặc 2 điểm** |
| **Tính hạn theo ngày làm việc** `tinh-han` | đóng gói | Tính hạn bỏ cuối tuần và ngày lễ, có tính ngày làm bù | Trang *Tính hạn giải quyết*; khung *Hạn giải quyết* trên hồ sơ |
| **Đọc giấy tờ, điền sẵn** `doc-giay-to` | đóng gói | Đọc lớp chữ của tài liệu đã nộp (văn bản, PDF có chữ) hoặc nội dung dán vào; nhận ra họ tên, ngày sinh, số định danh, quê quán, nơi thường trú, MST, điện thoại | Nút *Đọc giấy tờ* trên hồ sơ: cán bộ xem, sửa, xác nhận rồi mới ghi vào hồ sơ |

### Giao diện các trang

Các trang dùng bộ giao diện chung `sdk/giao-dien.css` và `sdk/bieu-do.js`, có phông chữ của Desktiny đi kèm. Mỗi trang
có một vật thể giấy làm điểm nhấn: sổ đăng ký văn bản, văn bản trình bày theo thể thức Nghị định 30, phiếu tiếp nhận,
tờ lịch; dấu mực đỏ chỉ cho biết trạng thái (đã ký số, đã cấp số, đã tiếp nhận), không mô phỏng con dấu thật.

| Trang | Thấy và làm được gì |
|---|---|
| *Sổ văn bản* | Sổ đăng ký kẻ dòng theo năm và từng sổ, dải 12 tháng bấm để lọc, tìm ngay khi gõ, số mới nhất được đánh dấu, số đã huỷ gạch đỏ kèm lý do; xuất bảng để sao chép |
| *Cấp số văn bản* | Chọn sổ (thấy số tiếp theo), xem trước phần đầu văn bản với số sắp cấp; cấp xong số hiện lớn và đóng dấu “Đã cấp số” |
| Quản trị *Sổ văn bản* | Mỗi sổ một thẻ: ký hiệu, số tiếp theo, cách đánh số, số đã cấp và đã huỷ; sửa có xem trước; huỷ số có lý do |
| *Văn bản chờ ký*, *Ký số* | Danh sách theo hạn ký, xem văn bản, nhập PIN, ký xong đóng dấu “Đã ký số” và hiện mã xác thực từng tệp |
| Trang công khai *Xác thực chữ ký số* | Nhập hoặc quét mã, xem phiếu xác nhận kèm dấu hợp lệ / không hợp lệ; có thể chọn tệp của mình để so dấu vân SHA-256 ngay trên máy |
| Trang công khai *Nộp hồ sơ* | Bốn bước có kiểm tra từng trường; nộp xong in phiếu tiếp nhận có mã tra cứu, mã bí mật, ngày hẹn trả và giấy tờ cần mang |
| Trang công khai *Tra cứu* | Nhập mã, xem tình trạng theo dòng thời gian, dấu trạng thái hiện tại và việc cần làm tiếp; hồ sơ bị trả lại thì ghi nội dung bổ sung ngay tại đây |
| Khung *Nộp trực tuyến*, Quản trị *Tiếp nhận* | Người nộp, kênh, tiến độ và ngày hẹn; số liệu hôm nay và 7 ngày, biểu đồ 14 ngày và theo thủ tục, sổ tiếp nhận có lọc và sắp “cần xử lý trước” |
| *Tính hạn giải quyết* | Ngày nhận, số ngày làm việc (có mức thường gặp), hạn trả trên tờ lịch; lịch tháng đánh dấu ngày được tính, cuối tuần, ngày lễ; bấm một ngày để giải thích |
| Khung *Hạn giải quyết* | Hạn trên tờ lịch nhỏ, đếm ngược và thanh ngày đã dùng, đỏ khi quá hạn |
| *Đọc giấy tờ* | Chọn tệp của hồ sơ, kéo thả hoặc dán chữ; giấy tờ hiện cạnh từng trường kèm độ chắc chắn và giá trị hồ sơ đang có; sửa, chọn trường rồi ghi vào hồ sơ có hỏi lại |

## Cài đặt

Cài theo [hướng dẫn chung](../../README.md#cài-vào-desktiny), với các điểm riêng sau:

1. Đóng gói cả bản: `build.bat mot-cua-xa` (hoặc `python scripts/dong_goi.py mot-cua-xa`).
2. **Tính hạn** và **Đọc giấy tờ** là plugin đóng gói, không cần máy chủ. Khi duyệt quyền cho Đọc giấy tờ, cấp đủ các
   trường được ghi.
3. Bốn plugin kết nối cần máy chủ plugin. Biến trong `deploy/.env`:

   | Plugin | Cổng | Biến |
   |---|---|---|
   | Sổ văn bản | 9203 | `SO_VAN_BAN_TOKEN`, `SO_VAN_BAN_SECRET` |
   | Ký số văn bản | 9204 | `KY_SO_TOKEN`, `KY_SO_SECRET` |
   | Tiếp nhận trực tuyến | 9206 | `TIEP_NHAN_TOKEN`, `TIEP_NHAN_SECRET`; `TIEP_NHAN_TRUST_PROXY=1` chỉ khi đặt sau reverse proxy |
   | Lịch hẹn và quầy tiếp dân | 9211 | `LICH_HEN_TOKEN`, `LICH_HEN_SECRET`; `LICH_HEN_TRUST_PROXY=1` chỉ khi đặt sau reverse proxy |

4. **Cấu hình**:
   - **Ký số**: khoá ký của cơ quan (bắt buộc, một chuỗi ngẫu nhiên dài).
   - **Sổ văn bản**: ký hiệu cơ quan.
   - **Tiếp nhận**: tên cơ quan, danh sách thủ tục, khoá cho hệ thống ngoài, số ngày giữ thông tin cá nhân sau khi hồ
     sơ kết thúc (mặc định 90; 0 là không tự xoá).
   - **Lịch hẹn**: giờ tiếp dân, ngày nghỉ, số chỗ mỗi khung giờ, số quầy. Người trực quầy chọn theo tên ở trang quản trị của
     Lịch hẹn, mục *Người được phân công* (chưa chọn ai thì chưa ai gọi được).
5. **Trang công khai** cần mở ra Internet qua reverse proxy:
   - của Tiếp nhận trực tuyến (cổng 9206): `/cong/nop.html` và `/cong/tra-cuu.html`;
   - của Lịch hẹn (cổng 9211): `/cong/dat-lich.html` và `/cong/lich.html`; bảng phòng chờ là `/cong/bang.html`;
   - trang kiểm mã ký số (cổng 9204): `/cong/xac-thuc.html`.

   Phần còn lại của máy chủ plugin chỉ cần Desktiny gọi tới được. Ví dụ Nginx cho cổng tiếp nhận, trên một tên miền
   riêng có HTTPS; chạy máy chủ plugin với `TIEP_NHAN_TRUST_PROXY=1` và chặn cổng 9206 từ bên ngoài:

   ```nginx
   absolute_redirect off;
   location = / { return 302 /cong/nop.html; }
   location ~ ^/(cong/|ui/(chung\.css|giao-dien\.css|phong-chu/)) {
     proxy_pass http://127.0.0.1:9206;
     proxy_set_header X-Forwarded-For $remote_addr;
     client_max_body_size 64k;
   }
   location / { return 404; }
   ```

   Lịch hẹn dùng cùng mẫu này trên tên miền riêng, đổi cổng thành 9211 và trang đầu thành `/cong/dat-lich.html`.

   Bản chạy thử thì ghi rõ trong *tên cơ quan* là bản thử, đừng nhập CCCD thật.

## Luồng gợi ý

| Mục đích | Bắt đầu | Các bước |
|---|---|---|
| Hồ sơ từ cổng trực tuyến | Sự kiện *Tiếp nhận trực tuyến: Có yêu cầu nộp trực tuyến* | **Tạo hồ sơ** theo một biểu mẫu tiếp nhận chỉ bắt buộc những gì cổng gửi (`ho_ten`, `so_cccd`, `so_dien_thoai`, `ma_tra_cuu`…), điền `{trigger.ho_ten}`, `{trigger.ma_tra_cuu}`…. Biểu mẫu thủ tục trong gói còn bắt buộc trường mà cổng không hỏi (ví dụ họ tên trẻ), nên dùng thẳng thì bước này dừng và không có hồ sơ |
| Báo có bổ sung | Sự kiện *Tiếp nhận trực tuyến: Người nộp đã gửi bổ sung* | **Gửi thông báo** cho cán bộ tiếp nhận: `Hồ sơ {trigger.ma_ho_so} có bổ sung`; cán bộ đọc ở khung *Nộp trực tuyến*, sửa rồi trình lại |
| Giao việc chuẩn bị trước buổi hẹn | Sự kiện *Lịch hẹn: Có lịch hẹn mới* | **Gửi thông báo** cho cán bộ phụ trách: `{trigger.dich_vu}, {trigger.gio} ngày {trigger.ngay}` |
| Xem lại buổi tiếp dân bị chấm thấp | Sự kiện *Lịch hẹn: Người dân chấm 1 hoặc 2 điểm* | **Gửi thông báo** cho lãnh đạo: `{trigger.dich_vu}: {trigger.diem} điểm. {trigger.y_kien}` |
| Trả kết quả một cửa | Gắn vào quy trình thủ tục | Sau bước lãnh đạo: **Cấp số văn bản** (sổ `GXN`) → **Ký số văn bản** → thông báo `Số {cap_so.so_van_ban}` |

## An toàn riêng của bản này

- Mã PIN ký số được lưu dạng PBKDF2 và bị khoá sau 5 lần nhập sai.
- Trang nộp công khai có câu hỏi kiểm tra và giới hạn 5 lần/giờ cho mỗi địa chỉ. Trang tra cứu không hiện nội dung
  hồ sơ; hai mã gửi trong thân yêu cầu, không nằm trên địa chỉ; giới hạn 20 lần/10 phút cho mỗi địa chỉ và 10 lần/giờ cho
  mỗi mã.
- Nội dung người nộp bổ sung nằm ở máy chủ plugin, chỉ người đọc được hồ sơ mới thấy; cổng không sửa hồ sơ.
- Thông tin cá nhân ở cổng tự xoá sau khi hồ sơ kết thúc một số ngày (mặc định 90).
- Lịch hẹn: mỗi địa chỉ đặt tối đa 5 lần/giờ, mỗi số điện thoại tối đa 2 lịch đang chờ; nhập sai mã bí mật 10 lần/giờ thì
  lịch đó tạm khoá tra cứu. Họ tên và số điện thoại tự xoá sau ngày hẹn (mặc định 30 ngày).
- Sổ văn bản: người dùng chỉ thấy số của hồ sơ họ mở được và số họ tự cấp. Cả sổ chỉ xem được ở trang quản trị.

## Cần sửa trước khi dùng thật

- **Ký số đang là mô phỏng** (HMAC bằng khoá của cơ quan) để chạy trọn quy trình. Muốn có giá trị pháp lý, phải thay
  `Signer` trong `plugins/ky-so/server.py` bằng chữ ký từ chứng thư số của tổ chức cung cấp dịch vụ được cấp phép.
- **Ngày lễ** (`plugins/tinh-han/ui/ngay-lam-viec.js`) và thời hạn thủ tục chỉ là mặc định. Sửa theo thông báo nghỉ lễ
  hằng năm và bộ thủ tục đang áp dụng, rồi đóng gói lại.
- **Lịch hẹn** không gửi tin nhắn nhắc lịch (người dân tự thêm vào lịch điện thoại) và chỉ chấm điểm được cho người có
  hẹn; người lấy số tại quầy không có mã để chấm. Câu tính và
  giới hạn theo địa chỉ chỉ chặn máy gửi tự động đơn giản: mở ra Internet thì đặt thêm lớp chống bot ở reverse proxy.
- **Bước trả kết quả giao cho người sở hữu hồ sơ.** Hồ sơ lập tại quầy thì đó là cán bộ tiếp nhận. Hồ sơ do luồng tự
  động tạo (ví dụ từ cổng trực tuyến) thì thuộc người tạo luồng, nên hãy để cán bộ tiếp nhận tạo luồng đó. Nếu tài
  khoản người sở hữu bị khoá, bước này không giao được và hồ sơ dừng ở “Đang xử lý”; cần sửa quy trình (ví dụ giao
  theo vai trò) trước khi khoá tài khoản cán bộ nghỉ việc.
- **Đọc giấy tờ** chỉ đọc được lớp chữ. Với ảnh quét, cần dùng ứng dụng quét có nhận dạng chữ rồi dán nội dung vào.
  Mọi giá trị đều cần cán bộ kiểm tra trước khi ghi.
- **Kiến thức** trong `packs/mot-cua-xa/knowledge/` là mẫu, cần đối chiếu với văn bản hiện hành.
- Với Desktiny 0.4.0, chủ hồ sơ chưa trình được hồ sơ do bước **Tạo hồ sơ** của luồng tạo ra (Core chưa cấp quyền
  bản ghi cho người đó), và hồ sơ của các thủ tục kẹt ở “Đang xử lý” sau bước ký. Cả hai đã sửa ở Desktiny nhánh
  `tich-hop/olp-2026-11-28`: hồ sơ do luồng tạo trình được, khi trình thì sổ tiếp nhận gắn mã hồ sơ (trước đó sổ ghi
  “Chưa trình hồ sơ”); hồ sơ đóng sau bước duyệt cuối.
