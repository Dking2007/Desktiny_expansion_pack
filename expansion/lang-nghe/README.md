<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
-->

<img src="packs/lang-nghe/assets/logo.svg" width="72" align="right" alt="Logo">

# Bản mẫu: Làng nghề và sản phẩm OCOP

> Gói `vn.mo-rong.lang-nghe` **1.0.0** · **1** plugin riêng, 2 plugin dùng chung · Cần Desktiny **0.4.0** trở lên · Giấy phép Apache-2.0

<p align="center">
  <img src="anh/trang-nguoi-mua.webp" alt="Trang người mua thấy khi quét mã: ảnh, dấu niêm, đường nhiệt độ lò nung, hành trình của lô" width="70%">
</p>

Bản mở rộng mẫu cho **hợp tác xã, cơ sở sản xuất ở làng nghề**. Bản này lo đường đi của một lô hàng:
- người thợ ghi nhật ký từng công đoạn, gắn số đo của lò nung, máy sấy vào công đoạn;
- máy kiểm lô đã đủ thông tin chưa, rồi phụ trách chất lượng và lãnh đạo duyệt;
- duyệt xong, trang của lô mới mở cho người mua; in tem có mã QR;
- người mua quét mã, đối chiếu tem, gửi phản ánh; có vấn đề thì thu hồi lô;
- chuẩn bị hồ sơ đánh giá OCOP và nhắc trước khi giấy chứng nhận hết hạn.

Đây là **bản mẫu**: tên hợp tác xã, sản phẩm, số đo là giả. Muốn dùng thật, đọc [Giới hạn](#giới-hạn).

```
expansion/lang-nghe/
├── packs/lang-nghe/          gói giao diện “Làng nghề và sản phẩm OCOP”
├── plugins/truy-xuat/        Truy xuất nguồn gốc lô hàng   (plugin kết nối, cổng 9210)
└── dung-chung.json           dùng chung Cảm biến (bản Vận hành) và Nhắc hạn (bản Nhân sự)
```

## Ảnh màn hình

<table>
  <tr>
    <td width="50%" valign="top"><a href="anh/lo-hang.webp"><img src="anh/lo-hang.webp" alt="Trang Lô hàng: tạo lô, danh sách lô, nhật ký công đoạn" width="100%"></a><br><sub><b>Lô hàng</b>: tạo lô, ghi từng công đoạn</sub></td>
    <td width="50%" valign="top"><a href="anh/duyet-cong-bo.webp"><img src="anh/duyet-cong-bo.webp" alt="Hồ sơ công bố lô: người duyệt đọc nhật ký của lô ngay cạnh hồ sơ" width="100%"></a><br><sub>Người duyệt đọc nhật ký của lô ngay cạnh hồ sơ công bố</sub></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><a href="anh/khai-san-pham.webp"><img src="anh/khai-san-pham.webp" alt="Khai sản phẩm và các công đoạn, điền sẵn theo nghề" width="100%"></a><br><sub><b>Khai sản phẩm</b>: công đoạn điền sẵn theo nghề, sửa được</sub></td>
    <td width="50%" valign="top"><a href="anh/in-tem.webp"><img src="anh/in-tem.webp" alt="Trang in tem 60 × 32 mm có mã QR, mã lô và dấu niêm" width="100%"></a><br><sub><b>In tem</b> 60 × 32 mm: mã QR, mã lô, dấu niêm</sub></td>
  </tr>
</table>

<sub>Ảnh chụp từ bản chạy thử với dữ liệu mẫu. Plugin nhận màu của gói giao diện đang dùng.</sub>

## Vì sao người mua tin được

| Chuyện có thể xảy ra | Cách xử lý |
|---|---|
| Sửa nhật ký sau khi đã ghi | Cơ sở dữ liệu từ chối sửa, xoá dòng nhật ký; ghi nhầm thì thêm dòng đính chính. Mỗi dòng mang mã băm của dòng trước |
| Sửa thẳng tệp dữ liệu trên máy chủ | Trang tính lại **dấu niêm** từ dữ liệu đang lưu mỗi lần mở. Dữ liệu đổi thì mười hai ký tự khác với tem đã in, và trang báo nhật ký không còn khớp |
| Công bố lô chưa kiểm | Trang của lô chỉ mở qua bước **Công bố lô hàng** của quy trình. Lô đổi sau lúc người duyệt xem thì bước này từ chối |
| Chép số đo của mẻ nung này cho mẻ khác | Trang người duyệt cảnh báo khi hai lô có đường số đo gần như trùng nhau mà không cùng một lần đo |
| Lô có lỗi sau khi bán | **Thu hồi**: ai quét mã cũng thấy cảnh báo và lý do; không quay lại được |

## Plugin `truy-xuat` (Truy xuất nguồn gốc lô hàng)

| Phần | Nội dung |
|---|---|
| Trang *Lô hàng* | Tạo lô (mã như `GOM-2612-A7KD`), ghi công đoạn, xem còn thiếu gì, mở trang người mua, in tem. Chỉ người được phân công ghi được |
| Khung *Lô hàng* trên hồ sơ | Hồ sơ có trường `ma_lo` thì hiện nhật ký, số đo và cảnh báo của lô cho người duyệt |
| Trang quản trị | Khai sản phẩm và công đoạn, lượt xem 30 ngày, phản ánh, thu hồi lô |
| Bước quy trình | **Kiểm lô hàng** trả về `con_thieu`, `ban_kiem`, `san_pham`. **Công bố lô hàng** nhận `ma_lo`, `ban_kiem`; trả về `ma_lo`, `dia_chi`, `dau_niem` |
| Sự kiện | **Người mua báo sản phẩm có vấn đề** (`phan_anh_san_pham`); **Lô hàng bị thu hồi** (`thu_hoi_lo`) |
| Trợ lý AI | Công cụ `tra_cuu_lo`: tình trạng, công đoạn đã ghi, thông tin còn thiếu |
| Trang công khai | `/cong/lo.html` (người mua), `/cong/tem.html` (in tem) |
| Dữ liệu mở | `/cong/api/epcis/<mã lô>` theo chuẩn GS1 EPCIS 2.0; sản phẩm có GTIN thì mã QR là GS1 Digital Link (`/01/<GTIN>/10/<mã lô>`) |

Lô chỉ công bố được khi có đủ dữ liệu theo khoản 3 Điều 6 Thông tư 02/2024/TT-BKHCN: tên và hình ảnh sản phẩm, đơn vị
và địa chỉ sản xuất, các công đoạn kèm thời gian và mã địa điểm. Plugin **không tự đặt mã GTIN**: chỉ nhận mã đã được cấp
và kiểm số cuối.

## Gói `vn.mo-rong.lang-nghe`

| Phần | Nội dung |
|---|---|
| Giao diện | Xanh men lam, logo chiếc bình, trang đăng nhập của hợp tác xã |
| Quy trình | Công bố lô hàng; Chuẩn bị hồ sơ đánh giá OCOP; Ghi nhận giấy chứng nhận OCOP; Xử lý phản ánh sản phẩm |
| Mẫu luồng tự động | Phản ánh của người mua → hồ sơ *Xử lý phản ánh sản phẩm* |
| Kiến thức cho trợ lý AI | Ghi nhật ký sản xuất; tiêu chí OCOP; trả lời phản ánh |

## Cài đặt

Cài theo [hướng dẫn chung](../../README.md#cài-vào-desktiny), với các điểm riêng sau:

1. Đóng gói: `build.bat lang-nghe` (hoặc `python scripts/dong_goi.py lang-nghe`).
2. **Cài và bật plugin Truy xuất nguồn gốc trước, rồi mới cài gói.** Quy trình *Công bố lô hàng* có hai bước của plugin
   này; chưa có plugin thì Desktiny từ chối cài gói.
3. Máy chủ plugin: cổng **9210**, biến `TRUY_XUAT_TOKEN`, `TRUY_XUAT_SECRET` trong `deploy/.env`. Cảm biến (9208) và Nhắc
   hạn (9205) chỉ cần khi dùng tới. Sao lưu volume `truy-xuat`: nhật ký và dấu niêm của tem đã in nằm ở đó.
4. **Nhắc hạn đọc giấy chứng nhận OCOP.** Plugin chỉ đọc hồ sơ của các biểu mẫu được chọn khi duyệt quyền. Đã cài Nhắc
   hạn từ bản Nhân sự (trước khi có gói này) thì nó chưa thấy giấy chứng nhận OCOP: sau khi cài gói, vào *Quản trị ›
   Plugin › Nhắc hạn hồ sơ* → **Quyền**, chọn thêm biểu mẫu **Giấy chứng nhận OCOP** rồi duyệt. Duyệt lại cấp token và
   khoá ký mới: chép vào `NHAC_HAN_TOKEN`, `NHAC_HAN_SECRET` trong `deploy/.env` rồi khởi động lại máy chủ Nhắc hạn. Cài
   Nhắc hạn lần đầu sau gói thì chọn biểu mẫu này ngay khi duyệt.
5. **Cấu hình** plugin: tên hiện trên trang, địa chỉ công khai (in vào mã QR, đổi sau này thì tem cũ hỏng), người được ghi
   nhật ký.
6. Muốn gắn số đo: đặt cùng một *khoá chia sẻ số đo* (chuỗi ngẫu nhiên dài) ở plugin Cảm biến và plugin này, khai địa chỉ
   máy chủ Cảm biến. Khoá này chỉ đọc được số đo.
7. *Quản trị › Plugin › Truy xuất nguồn gốc* → **Thêm sản phẩm**.
8. Muốn phản ánh thành hồ sơ: *Quy trình nghiệp vụ* → tạo luồng từ mẫu **Người mua phản ánh → hồ sơ xử lý**, chọn biểu mẫu
   *Phiếu phản ánh sản phẩm* ở bước Tạo hồ sơ rồi bật.

Trang công khai cần một tên miền riêng có HTTPS. Ví dụ Nginx, chạy máy chủ plugin với `TRUY_XUAT_TRUST_PROXY=1` và chặn
cổng 9210 từ bên ngoài:

```nginx
absolute_redirect off;
location = / { return 302 /cong/lo.html; }
location ~ ^/(01/|cong/|ui/(chung\.css|giao-dien\.css|phong-chu/)) {
  proxy_pass http://127.0.0.1:9210;
  proxy_set_header X-Forwarded-For $remote_addr;
  client_max_body_size 64k;
}
location / { return 404; }
```

## Thử nhanh

1. Khai sản phẩm, điền sẵn công đoạn **Gốm sứ**; tạo một lô và ghi các công đoạn bắt buộc. Công đoạn *Nung* cần số đo:
   dùng `scripts/gia_lap_cam_bien.py` ([cách chạy](../van-hanh/README.md)), hoặc bỏ dấu *Cần số đo* khi khai sản phẩm.
2. Lập hồ sơ **Công bố lô hàng** với mã lô, trình và duyệt hai cấp.
3. Mở lại *Lô hàng* → **In tem**, quét thử bằng điện thoại.

## Giới hạn

- Dấu niêm phát hiện dữ liệu bị sửa **sau khi in tem**. Nó không chứng minh điều người thợ ghi là đúng, và không chống được
  việc sao chép nguyên một chiếc tem thật.
- Plugin tin số đo mà Cảm biến trả về lúc gắn vào nhật ký; số đo bị sửa trước lúc đó thì không phát hiện được.
- Một mã cho cả lô, chưa có mã riêng cho từng sản phẩm.
- Chưa nối với Cổng thông tin truy xuất nguồn gốc quốc gia; tệp EPCIS là dữ liệu để nối sau này.
- Số điện thoại người gửi phản ánh lưu không mã hoá và tự xoá sau 90 ngày (đổi được). Bản sao lưu phải xoá riêng.
- Kiến thức về OCOP trong `packs/lang-nghe/knowledge/` là bản tóm tắt để tham khảo. Đối chiếu với văn bản gốc còn hiệu lực
  trước khi nộp hồ sơ.
