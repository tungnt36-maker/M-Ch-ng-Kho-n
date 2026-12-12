# -*- coding: utf-8 -*-
"""Dựng SỔ TAY HTML TĨNH (không cần vnstock, không cần mạng).
Nội dung: noi_dung/nhom_*.py (từng mã) + bối cảnh nhóm ngành + tin vĩ mô tuần (sửa trong file này).
Chạy:  python build_so_tay_tinh.py   → tạo "So tay ma co phieu.html"
"""
import sys, json, datetime as dt
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC / "noi_dung"))
import nhom_1, nhom_2, nhom_3, nhom_4, nhom_5
import sau_1, sau_2, sau_3, sau_4, sau_5, sau_6, sau_7
import kd_1, kd_2, kd_3, kd_4
KD = {**kd_1.KD, **kd_2.KD, **kd_3.KD, **kd_4.KD}
from nganh_sau import NGANH_SAU
from vi_mo_nganh import VI_MO_NGANH
from dk_nganh import DK_NGANH
import dk_ma, dk_ma_2
dk_ma.DK.update(dk_ma_2.DK)   # 12/2026: điều kiện riêng 29 mã bổ sung
SAU = {**sau_1.SAU, **sau_2.SAU, **sau_3.SAU, **sau_4.SAU, **sau_5.SAU, **sau_6.SAU, **sau_7.SAU}
from nhom_nganh import xep_nhom, THU_TU
from nganh import tra_nganh

MA = {**nhom_1.MA, **nhom_2.MA, **nhom_3.MA, **nhom_4.MA, **nhom_5.MA}
CHUA_RO = nhom_4.CHUA_RO
NGAY = "05/12/2026"

# ---------------------------------------------------------------- nhóm KHÁC (mã ngoài 21 nhóm của web)
KHAC = {
    "BÁN LẺ": ["MWG", "FRT", "DGW", "PNJ"],
    "THỰC PHẨM, NÔNG NGHIỆP": ["MSN", "VNM", "SAB", "KDC", "MCH", "QNS", "SBT", "PAN", "BAF", "DBC", "HNG", "HAG",
                                      "NAF", "HNM", "VHE", "TSC", "ABS", "HSL", "LSS"],
    "BẢO HIỂM, TÀI CHÍNH": ["BVH", "MIG", "BMI", "EVF"],
    "Ô TÔ, CÔNG NGHIỆP, VẬT LIỆU": ["HAX", "CTF", "HHS", "VEA", "SHI", "NSH", "PAC", "NAG", "VVS", "HVH", "PTB", "TTF",
                                           "MSR", "KSV", "AAH", "DHC", "HHP", "MZG"],
    "ĐA NGÀNH": ["YEG", "FIT", "DL1", "DLG", "MBG", "CRC", "BIG", "STH", "VTD"] + CHUA_RO,
}
KHAC_MA = {m: g for g, ds in KHAC.items() for m in ds}
TU_KHOA_KHAC = {"BÁN LẺ": "bán lẻ", "THỰC PHẨM, NÔNG NGHIỆP": "thực phẩm",
                "BẢO HIỂM, TÀI CHÍNH": "bảo hiểm", "Ô TÔ, CÔNG NGHIỆP, VẬT LIỆU": "ô tô", }

# ---------------------------------------------------------------- bối cảnh nhóm ngành (thuận lợi / khó khăn / chính sách hiện tại)
CTX = {
    "PHÂN BÓN": (["Thuế VAT 5% cho phân bón → được khấu trừ thuế đầu vào", "Vụ Đông Xuân cuối năm – đầu năm là mùa tiêu thụ cao"],
                 ["Giá khí đầu vào cao, giá năng lượng biến động do xung đột Trung Đông", "Giá urê thế giới biến động"],
                 "Chính sách thuế VAT phân bón; giá khí đầu vào cho nhà máy đạm."),
    "ĐIỆN NƯỚC": (["Chuẩn bị điều chỉnh Quy hoạch điện VIII → nhu cầu đầu tư nguồn, lưới tăng", "Nhu cầu điện tăng theo GDP cao"],
                  ["Giá nhiên liệu (khí, than) biến động do Trung Đông", "Phải thu EVN, cơ chế giá điện tái tạo chưa rõ"],
                  "Điều chỉnh Quy hoạch điện VIII, giá bán lẻ điện, cơ chế mua bán điện trực tiếp (DPPA)."),
    "HỌ VIN": (["Nhiều đại dự án BĐS, hạ tầng mới", "Khả năng huy động vốn mạnh"],
               ["Lãi suất huy động tăng, cho vay BĐS bị siết hơn", "VinFast cần vốn lớn"],
               "Luật Đất đai, tín dụng BĐS, chính sách hạ tầng – đường sắt."),
    "NHỰA": (["Đầu tư công, xây dựng dân dụng kéo nhu cầu ống nhựa"], ["Giá hạt nhựa đi theo giá dầu – biến động"],
             "Đầu tư hạ tầng, giá dầu."),
    "VẬN TẢI": (["Xuất nhập khẩu tăng trưởng", "Cước vận tải biển còn cao khi tuyến Biển Đỏ bất ổn"],
                ["Thuế đối ứng của Mỹ ảnh hưởng hàng xuất khẩu", "Giá nhiên liệu tàu biển"], "Thương mại Việt – Mỹ, tình hình Trung Đông."),
    "DẦU KHÍ": (["Giá năng lượng biến động mạnh do xung đột Trung Đông → nhóm thượng nguồn hưởng lợi khi dầu tăng", "Dự án Lô B – Ô Môn, LNG triển khai"],
                ["Giá dầu đảo chiều giảm thì lợi nhuận giảm", "Tiến độ dự án lớn hay chậm"],
                "Giá dầu Brent, OPEC+, nghị định điều hành giá xăng dầu."),
    "CÔNG NGHỆ": (["Chính sách thúc đẩy khoa học công nghệ, chuyển đổi số, AI, bán dẫn", "Nâng hạng FTSE: FPT thuộc nhóm được dòng vốn ngoại quan tâm"],
                  ["Định giá cao", "Chi tiêu CNTT toàn cầu, tỷ giá Yên Nhật"], "Nghị quyết về khoa học công nghệ, chuyển đổi số."),
    "THÉP": (["Đầu tư công nước rút cuối năm (giải ngân 77,3% kế hoạch đến 19/11)", "Thuế chống bán phá giá thép Trung Quốc bảo vệ thị trường nội"],
             ["Thép Trung Quốc dư cung, giá rẻ", "Xuất khẩu bị điều tra chống bán phá giá"],
             "Thuế chống bán phá giá HRC, giải ngân đầu tư công, BĐS."),
    "MAY MẶC": (["Đơn hàng mùa lễ hội cuối năm", "USD mạnh có lợi cho xuất khẩu"], ["Thuế đối ứng của Mỹ, quy tắc xuất xứ"],
                "Đàm phán thương mại Việt – Mỹ."),
    "CAO SU": (["Chuyển đổi đất cao su sang KCN theo dòng FDI"], ["Giá cao su thế giới biến động theo nhu cầu Trung Quốc"],
               "Chính sách chuyển đổi đất, FDI."),
    "NGÂN HÀNG": (["Tín dụng tăng nhanh theo mục tiêu GDP cao", "Nâng hạng FTSE: ngân hàng chiếm tỷ trọng lớn trong rổ"],
                  ["Lãi suất huy động tăng (cao nhất 6–12 tháng bình quân ~7,2%) → NIM chịu áp lực", "Thanh khoản hệ thống căng cuối năm, tỷ giá chịu sức ép"],
                  "Điều hành lãi suất, tỷ giá của NHNN; room tín dụng."),
    "THỦY SẢN": (["USD mạnh, nhu cầu mùa cuối năm"], ["Thuế đối ứng và chống bán phá giá của Mỹ"], "Thương mại Việt – Mỹ."),
    "HÓA CHẤT": (["Nhu cầu hóa chất cho bán dẫn, pin"], ["Giá phốt pho, hóa chất biến động"], "Giá hàng hóa thế giới."),
    "HÀNG KHÔNG": (["Khách quốc tế tăng", "Sân bay Long Thành, nhà ga mới"], ["Giá nhiên liệu bay biến động do Trung Đông", "Thiếu máy bay"],
                   "Chính sách thị thực, tiến độ Long Thành."),
    "CHỨNG KHOÁN": (["Nâng hạng FTSE có hiệu lực 21/9/2026, dòng vốn thụ động vào theo 4 đợt đến 9/2027", "Kỳ vọng MSCI đưa vào danh sách theo dõi 2027–2028"],
                    ["VN-Index giảm 3 tháng liên tiếp, thanh khoản thấp", "Lãi suất cao làm giảm sức hút chứng khoán"],
                    "Nâng hạng thị trường, hệ thống KRX, sản phẩm mới."),
    "CẢNG": (["Sản lượng hàng qua cảng tăng theo xuất nhập khẩu", "Cảng nước sâu Cái Mép, Lạch Huyện mở rộng"], ["Thuế đối ứng Mỹ"],
             "Quy hoạch cảng biển, thương mại."),
    "XÂY DỰNG": (["Đầu tư công nước rút cuối năm", "Vốn FDI → thầu nhà xưởng"], ["Biên lợi nhuận mỏng, giá vật liệu", "Thị trường BĐS phục hồi chậm"],
                 "Giải ngân đầu tư công, Luật Đất đai."),
    "BẤT ĐỘNG SẢN": (["Nhiều dự án được gỡ vướng pháp lý", "KCN hưởng lợi FDI"],
                     ["Lãi suất cho vay mua nhà tăng theo lãi huy động", "Bảng giá đất mới → chi phí tiền sử dụng đất tăng", "Đáo hạn trái phiếu"],
                     "Luật Đất đai, tín dụng BĐS, bảng giá đất."),
    "ĐẦU TƯ CÔNG": (["Kế hoạch đầu tư công 2026 hơn 1,1 triệu tỷ, giải ngân 77,3% đến 19/11 → nước rút tháng 12", "Nhiều cao tốc mới khởi công (Bắc Kạn – Cao Bằng 29.300 tỷ dự kiến 12/2026)"],
                    ["Biên mỏng, giá vật liệu", "Một số đơn vị giải ngân chậm"], "Thủ tướng chấm điểm tiến độ giải ngân; dự án cao tốc, đường sắt."),
    "HỌ VIETTEL": (["Hạ tầng 5G, chuyển đổi số"], ["Định giá cao"], "Chính sách viễn thông, 5G."),
    "DƯỢC PHẨM": (["Ngành phòng thủ khi thị trường biến động"], ["Đấu thầu thuốc bệnh viện"], "Luật Dược, đấu thầu thuốc."),
    "BÁN LẺ": (["Tổng mức bán lẻ tăng ~14% (số liệu công bố 12/11)", "Mùa mua sắm cuối năm, Tết"], ["Cạnh tranh TMĐT", "Giá vàng giảm mạnh 3 tháng (ảnh hưởng PNJ)"],
                      "Chính sách VAT, quản lý thị trường vàng."),
    "THỰC PHẨM, NÔNG NGHIỆP": (["Tiêu dùng nội địa, mùa Tết"], ["Giá nguyên liệu, dịch bệnh chăn nuôi"], "Thuế tiêu thụ đặc biệt (bia, nước ngọt)."),
    "BẢO HIỂM, TÀI CHÍNH": (["Lãi suất cao → lợi nhuận đầu tư tăng"], ["Siết bán bảo hiểm qua ngân hàng"], "Luật Kinh doanh bảo hiểm."),
    "Ô TÔ, CÔNG NGHIỆP, VẬT LIỆU": (["Sức mua ô tô cuối năm"], ["Lãi vay mua xe tăng"], "Lệ phí trước bạ, thuế đối ứng (gỗ)."),
    "ĐA NGÀNH": ([], [], ""),
}

# ---------------------------------------------------------------- tin vĩ mô tuần (sửa / thêm ở đây)
VI_MO = [
    {"tieu_de": "VN-Index mất khoảng 5,11% trong tháng 11/2026 – tháng giảm thứ 3 liên tiếp; ngân hàng, bảo hiểm, công nghệ đỡ thị trường phiên 30/11",
     "ngay": "30/11", "nguon": "tapchikinhtetaichinh.vn", "link": "https://tapchikinhtetaichinh.vn/sac-xanh-lan-rong-du-vn-index-giam-nhe-cuoi-phien-174031.html",
     "nganh": ["ngân hàng", "chứng khoán", "công nghệ", "bảo hiểm"], "muc_do": "tiêu cực",
     "tac_dong": "Tâm lý thận trọng; dòng tiền tìm về nhóm vốn hóa lớn có câu chuyện (ngân hàng, công nghệ). Chứng khoán chịu áp lực vì thanh khoản thấp."},
    {"tieu_de": "Tuần 23–27/11 VN-Index giảm 2,1% về 1.654 điểm, vùng 1.600 điểm là hỗ trợ then chốt tuần đầu tháng 12",
     "ngay": "30/11", "nguon": "baophapluat.vn", "link": "https://doanhnhan.baophapluat.vn/vn-index-duy-tri-xu-huong-giam-ngan-han-moc-1-600-diem-tro-thanh-vung-ho-tro-then-chot-tuan-dau-thang-12.html",
     "nganh": ["chứng khoán"], "muc_do": "tiêu cực",
     "tac_dong": "Xu hướng ngắn hạn vẫn giảm; giữ được 1.600 kèm dòng vốn ngoại quay lại thì mới có cơ sở hồi phục."},
    {"tieu_de": "Tỷ giá trung tâm 1/12/2026 ở 25.685 VND/USD; Vietcombank bán USD 26.050; lãi suất liên ngân hàng có thể biến động mạnh cuối năm",
     "ngay": "01/12", "nguon": "tapchikinhtetaichinh.vn", "link": "https://tapchikinhtetaichinh.vn/lai-suat-ty-gia-hom-nay-nhung-chuyen-dong-moi-trong-thang-cuoi-nam-174067.html",
     "nganh": ["ngân hàng", "chứng khoán", "may", "thủy sản", "dầu khí", "hàng không"], "muc_do": "tiêu cực",
     "tac_dong": "Tỷ giá căng → NHNN khó hạ lãi suất, khối ngoại dè dặt; doanh nghiệp xuất khẩu (dệt may, thủy sản) có lợi, doanh nghiệp vay USD / nhập nhiên liệu (hàng không) thiệt."},
    {"tieu_de": "Lãi suất huy động cao nhất kỳ hạn 6–12 tháng bình quân 8 tháng 2026 lên 7,2%/năm (2025: 5,5%); CPI 2026 ước 4,6%",
     "ngay": "18/11", "nguon": "tapchikinhtetaichinh.vn", "link": "https://tapchikinhtetaichinh.vn/on-dinh-kinh-te-vi-mo-nam-2026-mot-so-van-de-dat-ra-cho-nam-2027-va-trung-han-172847.html",
     "nganh": ["ngân hàng", "bất động sản", "chứng khoán", "bảo hiểm"], "muc_do": "tiêu cực",
     "tac_dong": "Lãi suất cao: NIM ngân hàng bị ép, BĐS khó bán (lãi vay mua nhà tăng), tiền gửi cạnh tranh với chứng khoán; bảo hiểm hưởng lợi lãi đầu tư."},
    {"tieu_de": "Giá năng lượng thế giới biến động mạnh sau khi xung đột Trung Đông nổ ra",
     "ngay": "18/11", "nguon": "tapchikinhtetaichinh.vn", "link": "https://tapchikinhtetaichinh.vn/on-dinh-kinh-te-vi-mo-nam-2026-mot-so-van-de-dat-ra-cho-nam-2027-va-trung-han-172847.html",
     "nganh": ["dầu khí", "hàng không", "vận tải", "phân bón", "điện nước", "nhựa"], "muc_do": "trung tính",
     "tac_dong": "Dầu tăng: dầu khí thượng nguồn (PVS, PVD, GAS) lợi; hàng không, vận tải, nhựa, phân bón (giá khí) chịu chi phí cao hơn."},
    {"tieu_de": "Giải ngân đầu tư công đến 19/11/2026 đạt 748.807 tỷ đồng, 77,3% kế hoạch; riêng 1 tuần tăng 18.800 tỷ",
     "ngay": "26/11", "nguon": "thoibaotaichinhvietnam.vn", "link": "https://thoibaotaichinhvietnam.vn/giai-ngan-von-dau-tu-cong-dat-77-3-tang-them-18-800-ty-dong-trong-mot-tuan-207564.html",
     "nganh": ["đầu tư công", "xây dựng", "thép", "nhựa"], "muc_do": "tích cực",
     "tac_dong": "Tháng 12 là cao điểm nước rút → nhà thầu hạ tầng (VCG, HHV, C4G, LCG), đá (KSB), nhựa đường (PLC), thép (HPG) có thêm việc."},
    {"tieu_de": "Chuẩn bị điều chỉnh Quy hoạch điện VIII",
     "ngay": "01/12", "nguon": "cafef.vn", "link": "https://cafef.vn/dia-phuong-nao-dan-dau-giai-ngan-dau-tu-cong-188261201133619646.chn",
     "nganh": ["điện nước", "dầu khí", "xây dựng"], "muc_do": "tích cực",
     "tac_dong": "Mở thêm dư địa đầu tư nguồn điện (khí LNG, tái tạo) và lưới điện → POW, PC1, GEE, REE, nhóm tư vấn điện (TV1, TV2) được chú ý."},
    {"tieu_de": "Giá vàng thế giới giảm khoảng 6% trong tháng 11/2026, thấp nhất kể từ 8/2025; SJC 131–136 triệu/lượng; Fed họp 8–9/12",
     "ngay": "01/12", "nguon": "tapchikinhtetaichinh.vn", "link": "https://tapchikinhtetaichinh.vn/gia-vang-hom-nay-thang-12-mo-dau-voi-phien-giam-gia-cua-sjc-174095.html",
     "nganh": ["bán lẻ", "ngân hàng"], "muc_do": "trung tính",
     "tac_dong": "Vàng giảm: PNJ có thể bị ảnh hưởng doanh thu vàng miếng; USD mạnh gần đỉnh 52 tuần gây sức ép tỷ giá. Kết quả họp Fed là sự kiện cần theo dõi."},
    {"tieu_de": "Thông báo 603/TB-VPCP (30/11/2026): Thủ tướng yêu cầu điều hành chủ động, linh hoạt chính sách tài khóa – tiền tệ cuối năm",
     "ngay": "30/11", "nguon": "tapchikinhtetaichinh.vn", "link": "https://tapchikinhtetaichinh.vn/lai-suat-ty-gia-hom-nay-nhung-chuyen-dong-moi-trong-thang-cuoi-nam-174067.html",
     "nganh": ["ngân hàng", "đầu tư công"], "muc_do": "trung tính",
     "tac_dong": "Thông điệp ưu tiên ổn định vĩ mô; theo dõi NHNN hỗ trợ thanh khoản cuối năm (OMO) – yếu tố quyết định lãi suất liên ngân hàng."},
]
TONG_QUAN = ("Thị trường bước vào tháng 12 sau 3 tháng giảm liên tiếp, VN-Index quanh vùng 1.600–1.650, thanh khoản thấp. "
             "Vĩ mô có 2 lực kéo ngược nhau: (1) tiêu cực – lãi suất huy động đã lên ~7%, tỷ giá căng (USD gần đỉnh 52 tuần), thanh khoản ngân hàng căng cuối năm, giá năng lượng biến động do Trung Đông; "
             "(2) tích cực – đầu tư công nước rút tháng 12 (đã giải ngân 77%), chuẩn bị điều chỉnh Quy hoạch điện VIII, dòng vốn ETF từ nâng hạng FTSE vào theo từng đợt. "
             "Nhóm cần chú ý: đầu tư công – xây dựng – thép, điện, dầu khí (theo giá dầu), ngân hàng vốn hóa lớn trong rổ FTSE. Sự kiện cần theo dõi: Fed họp 8–9/12, lãi suất liên ngân hàng cuối năm.")


def tach(x):
    return [i.strip() for i in (x or "").split("|") if i.strip()]


def tao_du_lieu():
    """Dữ liệu nền (chưa có số liệu) – quet_doc_lap.py dùng lại hàm này."""
    ds = [x.strip().upper() for x in (GOC / "danh_sach_ma.txt").read_text(encoding="utf-8").splitlines()]
    ds = [x for x in dict.fromkeys(ds) if len(x) == 3]
    ma_out, dem = [], {}
    for ma in ds:
        nhom = KHAC_MA.get(ma) or xep_nhom(ma)
        if nhom.startswith("KHÁC – Chưa"):
            nhom = "ĐA NGÀNH"
        ten, mo_ta, uu, kho, luu, du_an = MA.get(ma, ("", "Chưa có thông tin chi tiết – cần bổ sung.", "", "", "", ""))
        ctx = CTX.get(nhom, ([], [], ""))
        nganh_mt = tra_nganh(nhom, TU_KHOA_KHAC.get(nhom, ""))
        vm = [v for v in VI_MO if any(k in nhom.lower() or k == TU_KHOA_KHAC.get(nhom) for k in v["nganh"])]
        uu_l, kho_l = tach(uu), tach(kho)
        pt_text = ""
        if uu_l or kho_l:
            pt_text = f"{ten or ma} thuộc nhóm {nhom}. "
            if uu_l: pt_text += f"Điểm mạnh chính: {uu_l[0].lower()}. "
            if kho_l: pt_text += f"Rủi ro lớn nhất: {kho_l[0].lower()}. "
            if ctx[0]: pt_text += f"Bối cảnh ngành hiện tại: {ctx[0][0].lower()}"
            if ctx[1]: pt_text += f"; nhưng {ctx[1][0].lower()}."
        m = {
            "ma": ma, "ten": ten, "san": "", "n2": "", "n3": "", "n4": "", "nhom": nhom,
            "gia_dl": {}, "kqkd": [], "chi_so": {}, "tin_tuc": [], "su_kien": [],
            "gioi_thieu": mo_ta, "nganh_mt": nganh_mt,
            "pt": {"uu_diem": uu_l, "van_de": kho_l, "luu_y": tach(luu), "du_an": tach(du_an),
                   "thuan_loi": ctx[0], "kho_khan": ctx[1], "chinh_sach": ctx[2],
                   "tin_tuc_pt": vm[:4], "phan_tich": pt_text, "nguon_pt": "nội dung nền"},
        }
        if KD.get(ma):
            m["pt"]["kinh_doanh"] = KD[ma]
        if dk_ma.DK.get(ma):
            m["pt"]["dk_tot"], m["pt"]["dk_xau"] = tach(dk_ma.DK[ma][0]), tach(dk_ma.DK[ma][1])
        sau = SAU.get(ma)
        if sau:
            vt, hl, kk, da, td = sau
            m["pt"].update({"vi_the": vt, "huong_loi": tach(hl), "kho_khan_rieng": tach(kk), "theo_doi": tach(td),
                            "nguon_pt": "Claude soạn"})
            if tach(da) and da.strip() != "—":
                m["pt"]["du_an"] = tach(da)
            ns = NGANH_SAU.get(nhom, {})
            m["pt"]["phan_tich"] = (f"{vt} Ngành: {ns.get('chu_ky', '')} "
                                    + (f"Điểm hưởng lợi chính của {ma}: {tach(hl)[0].lower()}. " if tach(hl) else "")
                                    + (f"Khó khăn lớn nhất: {tach(kk)[0].lower()}." if tach(kk) else "")).strip()
        m["cau_chuyen"] = {"kqkd": "Chưa có số liệu – sẽ tự điền khi chạy quét",
                           "du_an": "; ".join(tach(du_an)) or "Chưa có thông tin dự án mới",
                           "chinh_sach": ctx[2] or (nganh_mt["vi_mo"][0] if nganh_mt["vi_mo"] else ""),
                           "dong_tien": ""}
        ma_out.append(m)
        dem[nhom] = dem.get(nhom, 0) + 1
    # trong mỗi nhóm: mã lớn đứng trước (theo thứ tự trong nhom_nganh.py / KHAC)
    from nhom_nganh import NHOM
    thu_tu_ma = {}
    for _, g in NHOM:
        for i, x in enumerate(g["ma"]):
            thu_tu_ma.setdefault(x, i)
    for g, lst in KHAC.items():
        for i, x in enumerate(lst):
            thu_tu_ma.setdefault(x, i)
    ma_out.sort(key=lambda m: thu_tu_ma.get(m["ma"], 999))
    nganh = [{"nganh": n, "so_ma": c, "hang": i + 1, "thay_doi": None, "gt5_ty": None, "t1": None}
             for i, (n, c) in enumerate(dem.items())]
    du_lieu = {"cap_nhat": NGAY + " (nội dung nền – chưa có số liệu giá & KQKD)", "nguong_ty": 1, "theo_ds": True,
               "vi_mo": VI_MO, "tong_quan_vi_mo": TONG_QUAN, "nganh": nganh, "hut_tien": None,
               "thu_tu": THU_TU + list(KHAC), "ma": ma_out, "nganh_sau": NGANH_SAU, "vi_mo_nganh": VI_MO_NGANH, "dk_nganh": DK_NGANH}
    return du_lieu


def _ban_nhe(m):
    """Phần nhỏ của 1 mã đủ cho danh sách, bộ lọc, tờ lịch; phần chi tiết nằm ở ma/<MÃ>.json, bấm vào mới tải."""
    nhe = {k: v for k, v in m.items() if k not in ("pt", "dinh_gia", "tin_tuc", "ctck", "kqkd", "nganh_mt")}
    pt = m.get("pt") or {}
    nhe["pt"] = {"uu_diem": (pt.get("uu_diem") or [])[:1],
                 "tin_tuc_pt": [{"muc_do": x.get("muc_do")} for x in (pt.get("tin_tuc_pt") or [])[:1] if isinstance(x, dict)]}
    if m.get("ctck"):
        nhe["ctck"] = {"dong_thuan": (m["ctck"] or {}).get("dong_thuan")}
    nhe["kqkd"] = [{"gln": q.get("gln")} for q in (m.get("kqkd") or [])[-2:] if isinstance(q, dict)]
    return nhe


def xuat_html(du_lieu, ten="So tay ma co phieu.html", ten_web="index.html"):
    """Ghi 2 bản: `ten` đủ dữ liệu trong 1 file (mở bằng bấm đúp trên máy) và
    `ten_web` bản nhẹ cho GitHub Pages: chi tiết từng mã tách ra ma/<MÃ>.json, bấm vào mã mới tải → mở trang nhanh."""
    import hashlib, shutil
    mau = (GOC / "template.html").read_text(encoding="utf-8")
    nhung = lambda d: mau.replace("/*__DU_LIEU__*/null", json.dumps(d, ensure_ascii=False).replace("</", "<\\/"))
    out = GOC / ten
    out.write_text(nhung(du_lieu), encoding="utf-8")
    if ten_web:
        thu_muc = GOC / "ma"
        shutil.rmtree(thu_muc, ignore_errors=True)
        thu_muc.mkdir()
        for m in du_lieu["ma"]:
            (thu_muc / f"{m['ma']}.json").write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        web = dict(du_lieu, ma=[_ban_nhe(m) for m in du_lieu["ma"]])
        web["tach"] = hashlib.md5(json.dumps(du_lieu["ma"], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]
        (GOC / ten_web).write_text(nhung(web), encoding="utf-8")
    return out


def main():
    d = tao_du_lieu()
    out = xuat_html(d)
    print("Xong:", out.name, len(d["ma"]), "mã,", len(d["nganh"]), "nhóm")


if __name__ == "__main__":
    main()
