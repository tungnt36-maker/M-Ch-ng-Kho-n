# -*- coding: utf-8 -*-
"""Mô tả ngành: ngành làm gì + yếu tố vĩ mô / chính sách tác động.
Khớp theo từ khóa trong tên ngành ICB (cấp 2/3/4) mà VCI trả về.
Thứ tự quan trọng: nhóm cụ thể (thép, thủy sản...) đứng trước nhóm chung."""

NGANH = [
    {
        "khoa": ["ngân hàng", "bank"],
        "lam_gi": "Huy động tiền gửi rồi cho vay lại, ăn chênh lệch lãi (NIM). Thu thêm từ phí dịch vụ, thẻ, bảo hiểm, ngoại hối.",
        "vi_mo": [
            "Lãi suất điều hành & room tín dụng NHNN giao: room rộng thì lợi nhuận tăng nhanh",
            "Nợ xấu, đặc biệt nợ bất động sản; trích lập dự phòng ăn trực tiếp vào lợi nhuận",
            "Tỷ giá USD/VND: tỷ giá căng thì NHNN hút tiền, lãi suất liên ngân hàng tăng",
            "Thông tư về cơ cấu nợ, Luật Các TCTD, chuyện tăng vốn / chia cổ tức cổ phiếu",
        ],
    },
    {
        "khoa": ["chứng khoán", "môi giới", "dịch vụ tài chính", "financial services", "quản lý quỹ"],
        "lam_gi": "Môi giới, cho vay margin, tự doanh, bảo lãnh phát hành, tư vấn. Lợi nhuận đi theo thanh khoản và độ nóng của thị trường.",
        "vi_mo": [
            "Thanh khoản toàn thị trường: tăng mạnh thì lợi nhuận môi giới & margin tăng",
            "Câu chuyện nâng hạng thị trường (FTSE/MSCI), hệ thống KRX, sản phẩm mới",
            "Lãi suất: thấp thì tiền chảy vào chứng khoán; cao thì tự doanh trái phiếu lỗ",
            "Tăng vốn liên tục để mở rộng margin → pha loãng",
        ],
    },
    {
        "khoa": ["bảo hiểm", "insurance"],
        "lam_gi": "Thu phí bảo hiểm (nhân thọ / phi nhân thọ), đem tiền đi đầu tư tiền gửi, trái phiếu, cổ phiếu.",
        "vi_mo": [
            "Lãi suất tiền gửi: lãi cao thì lãi đầu tư tăng",
            "Thiên tai, tai nạn lớn → bồi thường tăng",
            "Luật Kinh doanh bảo hiểm mới, siết bán bảo hiểm qua ngân hàng",
        ],
    },
    {
        "khoa": ["thép", "kim loại", "steel", "metal"],
        "lam_gi": "Sản xuất thép xây dựng, tôn mạ, ống thép, thép cán nóng (HRC). Đầu vào: quặng sắt, than cốc, thép phế.",
        "vi_mo": [
            "Giá quặng sắt, than cốc, HRC Trung Quốc: chênh lệch giá bán − giá vốn quyết định lãi",
            "Đầu tư công, giải ngân hạ tầng, thị trường bất động sản → nhu cầu thép xây dựng",
            "Thuế chống bán phá giá (VN áp với thép TQ; Mỹ/EU áp với thép VN)",
            "Kinh tế Trung Quốc: TQ dư cung thì xuất khẩu giá rẻ, ép giá thép toàn khu vực",
        ],
    },
    {
        "khoa": ["bất động sản", "real estate", "khu công nghiệp"],
        "lam_gi": "Phát triển dự án nhà ở, khu đô thị; cho thuê đất / nhà xưởng khu công nghiệp (KCN). Lợi nhuận ghi nhận khi bàn giao.",
        "vi_mo": [
            "Lãi suất cho vay mua nhà & room tín dụng bất động sản",
            "Luật Đất đai, Luật Nhà ở, Luật Kinh doanh BĐS; tốc độ cấp phép, gỡ vướng pháp lý dự án",
            "Bảng giá đất mới → tiền sử dụng đất tăng, giá vốn tăng",
            "KCN: dòng vốn FDI, thuế đối ứng của Mỹ, chuyển dịch chuỗi cung ứng khỏi Trung Quốc",
            "Đáo hạn trái phiếu doanh nghiệp",
        ],
    },
    {
        "khoa": ["xi măng", "vật liệu xây dựng", "đá", "gạch"],
        "lam_gi": "Sản xuất xi măng, đá, cát, gạch, kính, vật liệu xây dựng.",
        "vi_mo": [
            "Giải ngân đầu tư công & sức khỏe thị trường bất động sản",
            "Giá than, điện (chi phí lớn nhất của xi măng)",
            "Dư cung trong nước, xuất khẩu sang TQ / Philippines",
        ],
    },
    {
        "khoa": ["xây dựng", "đầu tư công", "construction", "heavy construction"],
        "lam_gi": "Nhà thầu thi công hạ tầng (cao tốc, sân bay, cầu đường), dân dụng, công nghiệp.",
        "vi_mo": [
            "Kế hoạch & tốc độ giải ngân đầu tư công (cao tốc Bắc – Nam, Long Thành, đường sắt tốc độ cao)",
            "Giá vật liệu (thép, nhựa đường, cát đá) ăn vào biên lợi nhuận",
            "Thu hồi công nợ, khoản phải thu lớn là rủi ro thường gặp",
        ],
    },
    {
        "khoa": ["điện nước", "phân phối điện", "điện lực", "thủy điện", "nhiệt điện", "điện, nước", "electricity", "utilities", "năng lượng tái tạo", "nước sạch", "cấp nước"],
        "lam_gi": "Sản xuất điện (thủy điện, nhiệt điện, khí, điện gió, mặt trời), truyền tải; cấp nước sạch.",
        "vi_mo": [
            "Thời tiết: La Nina mưa nhiều → thủy điện lãi; El Nino khô hạn → nhiệt điện được huy động",
            "Quy hoạch điện VIII, cơ chế giá điện, giá bán lẻ EVN điều chỉnh",
            "Giá than, giá khí đầu vào cho nhiệt điện",
            "Cơ chế mua bán điện trực tiếp (DPPA), giá FIT cho năng lượng tái tạo",
        ],
    },
    {
        "khoa": ["dầu khí", "oil", "gas", "khí đốt", "xăng dầu"],
        "lam_gi": "Thăm dò khai thác, khoan, dịch vụ kỹ thuật, vận tải, phân phối khí, lọc hóa dầu, kinh doanh xăng dầu.",
        "vi_mo": [
            "Giá dầu Brent: tăng thì nhóm thượng nguồn (khoan, khai thác) hưởng lợi",
            "Tiến độ dự án Lô B – Ô Môn, Sư Tử Trắng, các dự án LNG",
            "Nghị định điều hành giá xăng dầu, quỹ bình ổn",
            "OPEC+, căng thẳng địa chính trị Trung Đông / Nga",
        ],
    },
    {
        "khoa": ["phân bón", "hóa chất", "chemical", "cao su"],
        "lam_gi": "Sản xuất phân bón (đạm, DAP, NPK), hóa chất cơ bản (phốt pho vàng, xút), săm lốp, cao su tự nhiên.",
        "vi_mo": [
            "Giá urê, DAP thế giới; giá khí đầu vào (đạm Phú Mỹ, Cà Mau)",
            "Luật thuế GTGT: phân bón chịu thuế 5% → được khấu trừ thuế đầu vào",
            "Trung Quốc hạn chế xuất khẩu phân bón → giá thế giới tăng",
            "Giá cao su thế giới, nhu cầu ô tô Trung Quốc",
        ],
    },
    {
        "khoa": ["thủy sản", "fish", "seafood", "nông nghiệp", "chăn nuôi", "farming"],
        "lam_gi": "Nuôi, chế biến, xuất khẩu cá tra, tôm; chăn nuôi heo, gà; trồng trọt.",
        "vi_mo": [
            "Thuế chống bán phá giá & thuế đối ứng của Mỹ với cá tra, tôm",
            "Nhu cầu & tồn kho tại Mỹ, EU, Trung Quốc; tỷ giá USD",
            "Giá thức ăn (ngô, đậu tương); giá heo hơi, dịch bệnh (tả lợn châu Phi)",
        ],
    },
    {
        "khoa": ["thực phẩm", "đồ uống", "food", "beverage", "bia", "sữa", "đường"],
        "lam_gi": "Sản xuất sữa, bia, nước giải khát, thực phẩm chế biến, đường, dầu ăn.",
        "vi_mo": [
            "Sức mua tiêu dùng nội địa; giảm thuế VAT kích cầu",
            "Giá nguyên liệu (sữa bột, lúa mạch, đường thô, nhôm làm vỏ lon)",
            "Nghị định 100 (rượu bia khi lái xe), thuế tiêu thụ đặc biệt với bia & nước ngọt",
        ],
    },
    {
        "khoa": ["bán lẻ", "retail", "phân phối"],
        "lam_gi": "Chuỗi bán lẻ điện thoại, điện máy, bách hóa, nhà thuốc, trang sức; phân phối hàng hóa.",
        "vi_mo": [
            "Sức mua, thu nhập người dân, niềm tin tiêu dùng",
            "Giá vàng (với PNJ), quy định quản lý thị trường vàng",
            "Cạnh tranh từ thương mại điện tử (Shopee, TikTok Shop)",
            "Chính sách giảm VAT, siết hóa đơn điện tử với hộ kinh doanh",
        ],
    },
    {
        "khoa": ["dệt", "may", "textile", "apparel", "giày"],
        "lam_gi": "Sợi, dệt nhuộm, may mặc gia công xuất khẩu (chủ yếu Mỹ, EU, Nhật, Hàn).",
        "vi_mo": [
            "Thuế đối ứng của Mỹ, quy tắc xuất xứ (hàng trung chuyển)",
            "Đơn hàng & tồn kho của các thương hiệu thời trang Mỹ/EU",
            "Tỷ giá USD/VND (mất giá VND có lợi cho xuất khẩu), giá bông",
            "Hiệp định CPTPP, EVFTA",
        ],
    },
    {
        "khoa": ["cảng", "vận tải", "logistics", "hàng không", "airline", "shipping", "transportation", "kho bãi"],
        "lam_gi": "Khai thác cảng biển, vận tải biển (container, dầu), logistics, kho bãi, hàng không, dịch vụ sân bay.",
        "vi_mo": [
            "Giá cước vận tải biển (SCFI, WCI), tình hình Biển Đỏ / kênh Suez",
            "Sản lượng xuất nhập khẩu Việt Nam; thuế đối ứng Mỹ",
            "Giá dầu (chi phí nhiên liệu của hàng không, tàu biển)",
            "Quy hoạch cảng (Cái Mép, Lạch Huyện), sân bay Long Thành; khách du lịch quốc tế",
        ],
    },
    {
        "khoa": ["công nghệ", "phần mềm", "technology", "software", "viễn thông", "telecom"],
        "lam_gi": "Dịch vụ phần mềm xuất khẩu, chuyển đổi số, viễn thông, hạ tầng mạng, trung tâm dữ liệu.",
        "vi_mo": [
            "Chi tiêu CNTT của Nhật, Mỹ, châu Âu (khách hàng phần mềm xuất khẩu); tỷ giá JPY",
            "Chính sách chuyển đổi số, Nghị quyết 57 về khoa học công nghệ, bán dẫn, AI",
            "Đấu giá tần số 5G, đầu tư hạ tầng viễn thông",
        ],
    },
    {
        "khoa": ["y tế", "dược", "health", "pharma"],
        "lam_gi": "Sản xuất & phân phối thuốc, thiết bị y tế, bệnh viện tư.",
        "vi_mo": [
            "Đấu thầu thuốc kênh bệnh viện (ETC), Luật Dược sửa đổi",
            "Giá nguyên liệu nhập khẩu (chủ yếu Trung Quốc, Ấn Độ)",
            "Ngành phòng thủ: ít phụ thuộc chu kỳ kinh tế",
        ],
    },
    {
        "khoa": ["ô tô", "phụ tùng", "automobile", "xe"],
        "lam_gi": "Lắp ráp, phân phối ô tô, xe máy, phụ tùng, săm lốp.",
        "vi_mo": [
            "Lệ phí trước bạ (giảm 50% thì doanh số tăng vọt)",
            "Lãi suất vay mua xe, sức mua",
            "Cạnh tranh từ xe Trung Quốc và xe điện VinFast",
        ],
    },
    {
        "khoa": ["nhựa", "bao bì", "giấy", "gỗ", "hàng cá nhân", "gia dụng", "household", "personal"],
        "lam_gi": "Nhựa, bao bì, giấy, đồ gỗ xuất khẩu, hàng gia dụng & tiêu dùng cá nhân.",
        "vi_mo": [
            "Giá hạt nhựa (đi theo giá dầu), giá bột giấy, giá gỗ",
            "Đơn hàng xuất khẩu đồ gỗ sang Mỹ; thuế đối ứng, điều tra chống bán phá giá",
            "Sức mua nội địa",
        ],
    },
    {
        "khoa": ["du lịch", "giải trí", "travel", "leisure", "khách sạn", "truyền thông", "media"],
        "lam_gi": "Khách sạn, khu nghỉ dưỡng, vui chơi, nhà hàng, quảng cáo, truyền thông.",
        "vi_mo": [
            "Lượng khách quốc tế (Trung Quốc, Hàn Quốc), chính sách miễn thị thực",
            "Sức mua nội địa, mùa vụ lễ Tết",
        ],
    },
    {
        "khoa": ["công nghiệp", "industrial", "thiết bị", "máy móc", "điện tử"],
        "lam_gi": "Hàng & dịch vụ công nghiệp: thiết bị điện, máy móc, dây cáp, dịch vụ công nghiệp.",
        "vi_mo": [
            "Đầu tư công, đầu tư lưới điện (đường dây 500kV), FDI sản xuất",
            "Giá đồng, nhôm (nguyên liệu dây cáp)",
        ],
    },
    {
        "khoa": ["khai khoáng", "mining", "than", "khoáng sản", "tài nguyên"],
        "lam_gi": "Khai thác than, quặng, đá, titan, đất hiếm và các khoáng sản khác.",
        "vi_mo": [
            "Giá hàng hóa thế giới tương ứng",
            "Thuế tài nguyên, giấy phép khai thác, quy định môi trường",
        ],
    },
]

MAC_DINH = {
    "lam_gi": "Chưa có mô tả riêng cho ngành này.",
    "vi_mo": [
        "Lãi suất, tỷ giá, sức mua nội địa",
        "Chính sách thuế & quy định riêng của ngành",
    ],
}


def tra_nganh(*ten):
    """Nhận tên ngành ICB từ cụ thể đến chung (cấp 4, 3, 2).
    Dò cấp cụ thể trước để 'Thép' không bị gộp vào 'Tài nguyên cơ bản'."""
    for t in ten:
        chuoi = str(t or "").lower()
        if not chuoi.strip():
            continue
        for n in NGANH:
            if any(k in chuoi for k in n["khoa"]):
                return {"lam_gi": n["lam_gi"], "vi_mo": n["vi_mo"]}
    return MAC_DINH


# ---------------------------------------------------------------- tin vĩ mô → ngành bị ảnh hưởng
# (từ khóa trong tin, các ngành bị ảnh hưởng (khớp theo tên ngành cấp 2), tác động)
VI_MO_MAP = [
    (["lãi suất", "điều hành", "nhnn", "ngân hàng nhà nước", "tái cấp vốn", "omo", "tín phiếu"],
     ["ngân hàng", "bất động sản", "dịch vụ tài chính", "chứng khoán"],
     "Lãi suất giảm/bơm tiền → tốt cho ngân hàng, BĐS, chứng khoán; hút tiền/tăng lãi suất → ngược lại"),
    (["tín dụng", "room tín dụng", "cho vay"],
     ["ngân hàng", "bất động sản"],
     "Tín dụng tăng nhanh → ngân hàng tăng lợi nhuận, BĐS có vốn"),
    (["tỷ giá", "usd", "đô la", "dxy", "fed"],
     ["ngân hàng", "dịch vụ tài chính", "dệt", "thủy sản", "thực phẩm", "dầu khí"],
     "USD tăng → áp lực lãi suất, khối ngoại bán; doanh nghiệp xuất khẩu lợi, doanh nghiệp vay USD/nhập khẩu thiệt"),
    (["đầu tư công", "giải ngân", "cao tốc", "sân bay", "đường sắt", "hạ tầng"],
     ["xây dựng", "vật liệu", "tài nguyên", "hàng & dịch vụ công nghiệp"],
     "Đẩy giải ngân → nhà thầu, thép, xi măng, đá, nhựa đường có thêm việc"),
    (["thuế đối ứng", "thuế quan", "chống bán phá giá", "tariff", "trump", "xuất khẩu", "xuất nhập khẩu"],
     ["dệt", "thủy sản", "thực phẩm", "bất động sản", "hàng cá nhân", "tài nguyên", "hàng & dịch vụ công nghiệp"],
     "Ảnh hưởng tới đơn hàng xuất khẩu (dệt may, thủy sản, gỗ, thép) và dòng FDI vào KCN"),
    (["fdi", "vốn ngoại", "khu công nghiệp"],
     ["bất động sản", "hàng & dịch vụ công nghiệp"],
     "FDI tăng → KCN cho thuê đất tốt, logistics hưởng lợi"),
    (["giá dầu", "opec", "brent", "xăng dầu"],
     ["dầu khí", "hóa chất", "điện, nước", "hàng & dịch vụ công nghiệp"],
     "Giá dầu tăng → dầu khí thượng nguồn lợi; hàng không, vận tải, nhựa chịu chi phí cao hơn"),
    (["giá điện", "evn", "quy hoạch điện", "năng lượng", "dppa"],
     ["điện, nước", "tài nguyên", "hóa chất"],
     "Điều chỉnh giá điện/cơ chế mới → doanh nghiệp điện hưởng lợi; sản xuất tiêu tốn điện (thép, xi măng) tăng chi phí"),
    (["bất động sản", "luật đất đai", "giá đất", "nhà ở", "chung cư"],
     ["bất động sản", "ngân hàng", "vật liệu", "xây dựng"],
     "Gỡ vướng pháp lý/thị trường ấm lên → BĐS, ngân hàng, vật liệu xây dựng hưởng lợi"),
    (["nâng hạng", "ftse", "msci", "krx", "khối ngoại", "thị trường chứng khoán"],
     ["dịch vụ tài chính", "ngân hàng", "bất động sản"],
     "Nâng hạng/khối ngoại mua → chứng khoán & cổ phiếu vốn hóa lớn hưởng lợi"),
    (["vàng", "giá vàng"],
     ["bán lẻ", "ngân hàng"],
     "Biến động giá vàng → ảnh hưởng PNJ, chính sách quản lý vàng ảnh hưởng ngân hàng"),
    (["cpi", "lạm phát", "gdp", "tăng trưởng kinh tế", "pmi", "bán lẻ hàng hóa", "tiêu dùng", "vat"],
     ["bán lẻ", "thực phẩm", "hàng cá nhân", "ngân hàng"],
     "Tăng trưởng/tiêu dùng tốt → bán lẻ, thực phẩm hưởng lợi; lạm phát cao → áp lực lãi suất"),
    (["thép", "quặng sắt", "hrc"],
     ["tài nguyên", "vật liệu"],
     "Giá thép/quặng biến động → biên lợi nhuận doanh nghiệp thép"),
    (["phân bón", "urê", "ure"],
     ["hóa chất"],
     "Giá phân bón thế giới tăng → doanh nghiệp phân bón lợi"),
    (["cước", "vận tải biển", "cảng", "logistics", "hàng không", "du lịch", "khách quốc tế"],
     ["hàng & dịch vụ công nghiệp", "du lịch", "dầu khí"],
     "Cước vận tải/lượng khách tăng → cảng, vận tải biển, hàng không, du lịch hưởng lợi"),
    (["chứng khoán", "thanh khoản", "margin"],
     ["dịch vụ tài chính"],
     "Thanh khoản thị trường tăng → công ty chứng khoán lợi nhuận tăng"),
]


def gan_nganh_tin(text):
    """Trả về (danh sách từ khóa ngành, danh sách tác động) cho 1 tin vĩ mô."""
    s = text.lower()
    nganh, tac = [], []
    for tu, ng, td in VI_MO_MAP:
        if any(k in s for k in tu):
            for n in ng:
                if n not in nganh:
                    nganh.append(n)
            tac.append(td)
    return nganh, tac[:2]
