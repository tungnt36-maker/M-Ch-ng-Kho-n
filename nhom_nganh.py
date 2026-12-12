# -*- coding: utf-8 -*-
"""NHÓM NGÀNH theo trang chungkhoanso.com.vn/thong-ke-nganh/
Mỗi nhóm: "ma" = danh sách mã gán cứng (ưu tiên), "icb" = từ khóa tên ngành ICB để tự gom các mã còn lại.
Sửa / thêm mã ở đây là xong. Thứ tự nhóm = thứ tự hiện trên mục lục. Một mã chỉ thuộc 1 nhóm (nhóm đứng trước được ưu tiên).
Mã không thuộc nhóm nào → xếp vào "KHÁC – <ngành ICB>" ở cuối mục lục.
"""

NHOM = [
    ("PHÂN BÓN",     {"ma": ["DPM", "DCM", "BFC", "LAS", "DDV", "SFG", "VAF"], "icb": ["phân bón"]}),
    ("ĐIỆN NƯỚC",    {"ma": ["POW", "NT2", "PPC", "QTP", "REE", "PC1", "GEG", "HDG", "BWE", "TTA", "GEX", "GEL", "GEE", "HID",
                             "TV1", "TV2", "VIW", "VSH", "CHP", "KHP", "SBA", "HND", "TMP"],
                      "icb": ["phân phối điện", "điện lực", "thủy điện", "nhiệt điện", "nước sạch", "cấp nước"]}),
    ("HỌ VIN",       {"ma": ["VIC", "VHM", "VRE", "VPL"], "icb": []}),
    ("NHỰA",         {"ma": ["BMP", "AAA", "NTP", "APH", "VTZ", "TDP", "HII", "PLP", "DAG", "RDP", "PCH"], "icb": ["nhựa"]}),
    ("VẬN TẢI",      {"ma": ["HAH", "VOS", "VTO", "VIP", "TCO", "PVP", "VNS", "MVN", "GSP"], "icb": ["vận tải", "logistics", "kho bãi"]}),
    ("DẦU KHÍ",      {"ma": ["GAS", "PLX", "PVS", "PVD", "BSR", "OIL", "PVC", "PVB", "PVT", "PET", "ASP", "PPT", "CNG", "PGC"],
                      "icb": ["dầu khí", "khí đốt", "xăng dầu"]}),
    ("CÔNG NGHỆ",    {"ma": ["FPT", "CMG", "ELC", "FOX", "ITD", "SGT", "SAM", "TTN"], "icb": ["phần mềm", "công nghệ", "viễn thông"]}),
    ("THÉP",         {"ma": ["HPG", "HSG", "NKG", "TLH", "SMC", "TVN", "VGS", "POM", "HMC", "TIS"], "icb": ["thép"]}),
    ("MAY MẶC",      {"ma": ["TCM", "TNG", "MSH", "VGT", "STK", "GIL", "ADS"], "icb": ["dệt", "may mặc", "giày"]}),
    ("CAO SU",       {"ma": ["GVR", "PHR", "DPR", "DRI", "DRC", "CSM", "TRC", "SRC", "VHG"], "icb": ["cao su", "lốp"]}),
    ("NGÂN HÀNG",    {"ma": ["VCB", "BID", "CTG", "TCB", "MBB", "ACB", "VPB", "HDB", "STB", "SHB", "LPB", "TPB", "VIB",
                             "MSB", "OCB", "EIB", "SSB", "NAB", "ABB", "BVB", "KLB", "NVB", "VAB"], "icb": ["ngân hàng"]}),
    ("THỦY SẢN",     {"ma": ["VHC", "ANV", "IDI", "ASM", "FMC", "CMX", "ACL", "MPC"], "icb": ["thủy sản"]}),
    ("HÓA CHẤT",     {"ma": ["DGC", "CSV", "PAT", "HCD"], "icb": ["hóa chất"]}),
    ("HÀNG KHÔNG",   {"ma": ["HVN", "VJC", "ACV", "SCS", "AST", "NCT"], "icb": ["hàng không"]}),
    ("CHỨNG KHOÁN",  {"ma": ["SSI", "VND", "HCM", "VCI", "SHS", "MBS", "VIX", "FTS", "CTS", "BSI", "VDS", "ORS", "AGR",
                             "APS", "APG", "AAS", "BVS", "PSI", "DSE", "SBS", "TCX", "VFS", "BMS", "VPX", "TCI", "VCK"],
                      "icb": ["môi giới", "chứng khoán"]}),
    ("CẢNG",         {"ma": ["GMD", "VSC", "DXP", "PHP", "SGP", "CDN", "DVP", "PDN"], "icb": ["cảng"]}),
    ("XÂY DỰNG",     {"ma": ["CTD", "HBC", "VC2", "VC3", "VC7", "L40", "C69", "DC4", "SCI", "HTN", "MST", "VNE", "CDC", "VPG", "TLD", "S99", "DSH", "TSA", "CSC", "VCS"],
                      "icb": ["xây dựng", "xi măng", "vật liệu"]}),
    ("BẤT ĐỘNG SẢN", {"ma": ["NVL", "KDH", "NLG", "DXG", "DIG", "PDR", "CEO", "DXS", "HDC", "HPX", "HQC", "IJC", "KBC",
                             "IDC", "SZC", "BCM", "SIP", "VGC", "KHG", "LDG", "NTL", "SCR", "TCH", "TDC", "TDH", "VPI",
                             "TIG", "NHA", "NDN", "QCG", "HAR", "AGG", "TAL", "CRE", "DRH", "IDJ", "NRC", "THD", "SGR",
                             "FIR", "API", "OGC", "EVG", "AAV", "PIV", "D2D", "PXL",
                             "DTD", "ITC", "LHG", "CKG"],
                      "icb": ["bất động sản", "khu công nghiệp"]}),
    ("ĐẦU TƯ CÔNG",  {"ma": ["VCG", "HHV", "C4G", "LCG", "CII", "KSB", "PLC", "DPG", "CTI", "HUT", "FCN", "HT1", "DHA", "DGT", "G36"], "icb": []}),
    ("HỌ VIETTEL",   {"ma": ["VGI", "CTR", "VTP", "VTK"], "icb": []}),
    ("DƯỢC PHẨM",    {"ma": ["DCL", "JVC", "TNH", "DHG", "IMP", "DBD", "TRA"], "icb": ["dược", "y tế"]}),
]

THU_TU = [n for n, _ in NHOM]

_MA = {}
for _ten, _g in NHOM:
    for _m in _g["ma"]:
        _MA.setdefault(_m, _ten)


def xep_nhom(ma, n2="", n3="", n4=""):
    """Trả về tên nhóm cho 1 mã. Ưu tiên danh sách gán cứng, sau đó ICB cấp 4 → 3 → 2."""
    if ma in _MA:
        return _MA[ma]
    for cap in (n4, n3, n2):
        s = str(cap or "").lower()
        if not s.strip():
            continue
        for ten, g in NHOM:
            if any(k in s for k in g["icb"]):
                return ten
    return "KHÁC – " + (n2 or "Chưa phân ngành")
