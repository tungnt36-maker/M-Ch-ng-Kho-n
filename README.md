# Sổ tay mã cổ phiếu – bản độc lập

Không cần vnstock, không cần cài thư viện. Chạy được với Python 3.14.
Lấy thẳng API Vietcap như vnstock (nguồn VCI): giá, KQKD 8 quý, P/E-P/B-ROE, tin, sự kiện; TCBS/VNDirect dự phòng.
Khối ngoại (CafeF → VNDirect) và tự doanh (CafeF) lấy trực tiếp, có bảng top mua/bán ròng 5 phiên.
Có bộ nhớ đệm `cache/`: tin, KQKD 9 quý (Vietcap), chỉ số lấy mới mỗi ngày 1 lần.
Nhận định CTCK lấy từ kho báo cáo Baocaocongtyck-1986. Có khóa Gemini (file khoa_gemini.txt) thì AI viết chi tiết từng mã.

## Cài đặt (1 lần)
Bấm đúp **cai_dat.bat**: chép vào `%USERPROFILE%\SoTayMa`, tạo 2 biểu tượng trên Desktop
("So tay ma co phieu", "Quet so lieu so tay") và hẹn giờ tự quét 17h45 mỗi ngày. Gỡ: `go_cai_dat.bat`.

## Dùng trên máy
- Xem sổ tay: bấm đúp **So tay ma co phieu.html**
- Quét số liệu mới (giá, KQKD 8 quý, P/E, tin, sự kiện, tin vĩ mô): bấm đúp **quet_so_lieu.bat** (~10–20 phút)
- Nếu số liệu trống: bấm đúp **kiem_tra_nguon.bat**, chụp màn hình gửi lại
- Chỉ dựng lại sổ tay sau khi sửa nội dung chữ: `python build_so_tay_tinh.py`

## Sửa nội dung
- Danh sách mã: `danh_sach_ma.txt`
- Mô tả, ưu điểm, khó khăn từng mã: `noi_dung/nhom_1.py` … `nhom_4.py`
- Nhóm ngành: `nhom_nganh.py`
- Bối cảnh ngành, tin vĩ mô soạn sẵn: `build_so_tay_tinh.py`
- AI Gemini (tùy chọn): tạo file `khoa_gemini.txt`, mỗi dòng 1 khóa

## Đăng GitHub
Bản web (`index.html`) nhẹ: chi tiết từng mã nằm ở `ma/<MÃ>.json`, bấm vào mã mới tải. `So tay ma co phieu.html` vẫn đủ dữ liệu trong 1 file để mở trên máy.
Upload cả thư mục lên repo Public → Settings → Pages bật branch `main`.
Quét tự động 6 lần/ngày: 07:13, 10:13, 12:43, 15:23, 18:13, 21:43 giờ VN (tab Actions → Run workflow để chạy ngay). Mỗi lượt lấy tin mới; mã không có tin mới thì giữ bài AI cũ, không gọi Gemini lại; KQKD và chỉ số lấy 1 lần/ngày. Khóa Gemini: Secrets → `GEMINI_API_KEY`.
