# -*- coding: utf-8 -*-
# Điều kiện riêng từng mã (bổ sung 12/2026 – 29 mã): "thuận lợi khi|...", "khó khăn khi|..."
DK = {
# DẦU KHÍ
"CNG": ("Giá khí đầu vào giảm|Nhà máy chuyển sang dùng khí sạch tăng", "Giá dầu, giá khí tăng mạnh|Ngành gốm sứ, thép giảm sản lượng"),
# BẤT ĐỘNG SẢN / KCN
"PXL": ("GELEX hoàn tất góp vốn|KCN Long Sơn được giao đất, khởi công", "Tăng vốn bị chậm|Cổ phiếu tiếp tục bị cảnh báo"),
"DTD": ("Dự án Văn Xá – Chợ Lương mở bán thuận lợi|Nhận thêm quỹ đất BT", "Thị trường đất nền tỉnh chững lại|Tiến độ giao đất chậm"),
"ITC": ("Pháp lý dự án tồn đọng được tháo gỡ|Khách sạn có công suất cao", "Khiếu nại, giải tỏa kéo dài|Pha loãng, lợi nhuận đi ngang"),
"LHG": ("KCN mới có pháp lý, cho thuê được đất|Nhà xưởng xây sẵn lấp đầy", "Thiếu quỹ đất sẵn sàng cho thuê|FDI chững lại"),
"D2D": ("Dự án dân cư được duyệt giá đất, mở bán|Hạ tầng Long Thành hoàn thành", "Thủ tục đất chậm|Thị trường BĐS Đồng Nai trầm lắng"),
"CKG": ("Bán hàng Rạch Giá, Phú Quốc tốt, đạt kế hoạch|Hạ tầng Phú Quốc (APEC 2027) đẩy giá đất", "Doanh thu tiếp tục giảm như quý 1/2026|Thanh khoản BĐS tỉnh yếu"),
# XÂY DỰNG / VẬT LIỆU
"DHA": ("Đầu tư công phía Nam giải ngân mạnh, giá đá tăng", "Mỏ hết trữ lượng, chậm cấp phép mỏ mới"),
"G36": ("Giải ngân đầu tư công mạnh, trúng thầu mới", "Phải thu, dòng tiền âm|Cổ đông lớn bán ra"),
"CSC": ("Dự án BĐS bàn giao, quyết toán xong", "Quyết toán chậm, doanh thu trồi sụt"),
"VCS": ("Nhà ở Mỹ phục hồi|Mỹ tăng thuế đá thạch anh từ Trung Quốc, Ấn Độ", "Thuế đối ứng Mỹ lên hàng Việt Nam|Nhu cầu sửa nhà ở Mỹ giảm"),
# CAO SU
"VHG": ("Có nhà đầu tư mới tái cấu trúc", "Tiếp tục lỗ, nguy cơ hủy đăng ký giao dịch"),
# MAY MẶC
"GIL": ("Có khách hàng lớn mới|Mảng BĐS công nghiệp cho thuê tốt", "Đơn hàng Mỹ giảm do thuế|Tranh chấp kéo dài"),
"STK": ("Nhãn hàng tăng đặt sợi tái chế|Dệt may xuất khẩu hồi phục", "Sợi Trung Quốc bán phá giá|Giá dầu tăng nhanh"),
# THỦY SẢN
"CMX": ("Giá tôm tăng, đơn hàng châu Âu, Nhật tốt", "Giá tôm giảm|Lãi vay tăng"),
"FMC": ("Giá tôm phục hồi, Nhật – Mỹ đặt hàng nhiều", "Mỹ tăng thuế tôm|Dịch bệnh tôm nuôi"),
"MPC": ("Giá tôm tăng, Mỹ giảm thuế tôm Việt Nam", "Mỹ áp thuế tôm cao|Tồn kho, giá bán giảm"),
# CẢNG
"SGP": ("Cái Mép tăng sản lượng|Chuyển đổi đất cảng cũ được duyệt", "Xuất nhập khẩu chậm lại"),
"PHP": ("Xuất nhập khẩu miền Bắc tăng|Bến Lạch Huyện đầy tàu", "Cạnh tranh giảm giá bốc xếp"),
# CÔNG NGHỆ
"ITD": ("Có thêm hợp đồng ITS cao tốc", "Dự án giao thông chậm triển khai"),
"SAM": ("Cáp quang tiêu thụ tốt|Dự án BĐS ghi nhận lợi nhuận", "Biên thương mại thu hẹp|Dự án BĐS tiếp tục chậm"),
"TTN": ("Becamex mở rộng KCN, KĐT|Thuê data center tăng", "Becamex chậm đầu tư"),
# HÓA CHẤT / NHỰA
"HCD": ("Huy động vốn thành công, xử lý xong nợ thuế", "Rủi ro pháp lý của lãnh đạo|Giá hạt nhựa biến động mạnh"),
# ĐIỆN NƯỚC
"VSH": ("Mưa nhiều (La Niña)|Giá điện tăng", "Khô hạn (El Niño)|Lãi suất tăng"),
# DƯỢC PHẨM
"DHG": ("Thuốc Japan-GMP trúng thầu bệnh viện|Chia cổ tức cao", "Tăng trưởng chậm, cạnh tranh giá"),
"DBD": ("Nhà máy EU-GMP đi vào hoạt động|Ưu tiên thuốc nội khi đấu thầu", "Trượt thầu|Chi phí khấu hao nhà máy mới"),
# HÀNG KHÔNG
"NCT": ("Hàng hóa hàng không Nội Bài tăng", "Mất thị phần cho nhà ga hàng hóa mới"),
"AST": ("Khách quốc tế tăng|Mở điểm bán ở sân bay mới", "Không gia hạn được mặt bằng sân bay"),
# THỰC PHẨM
"LSS": ("Giá đường tăng|Siết chặt đường nhập lậu", "Đường lậu, đường giá rẻ tràn vào"),
}
