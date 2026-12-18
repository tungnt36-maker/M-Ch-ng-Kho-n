# -*- coding: utf-8 -*-
"""
QUÉT SỔ TAY – BẢN ĐỘC LẬP (không cần vnstock, không cần cài thêm gì, chạy được Python 3.14)
Chỉ dùng thư viện có sẵn của Python. Lấy thẳng từ API Vietcap (như vnstock nguồn VCI, như web chứng khoán số),
nguồn nào lỗi tự chuyển nguồn khác:
  - Giá:           Vietcap trading → VNDirect → TCBS
  - KQKD 8 quý:    Vietcap IQ (financial-statement) → TCBS
  - P/E, P/B, ROE: Vietcap IQ (statistics-financial, TTM) → TCBS
  - Tin, sự kiện:  Vietcap IQ → TCBS
  - Khối ngoại:    CafeF → VNDirect (lấy trực tiếp, không qua thư viện trung gian)
  - Tự doanh:      CafeF
  - Nhận định CTCK: kho báo cáo của bạn (tungnt36-maker.github.io/Baocaocongtyck-1986/reports.json)
  - AI Gemini (nếu có khóa): viết chi tiết ngành, dự án, ưu điểm, vấn đề, thuận lợi, khó khăn, vĩ mô cho từng mã
Quét mỗi ngày: tin, KQKD, chỉ số giữ trong bộ nhớ đệm 20 tiếng → mỗi ngày lấy mới 1 lần.
Có bộ nhớ đệm thư mục cache/: số liệu tài chính giữ 7 ngày (trừ khi tới mùa BCTC quý mới), tin giữ 1 ngày
→ lần quét sau nhanh hơn nhiều, ít bị chặn.
  - Tin vĩ mô:    RSS CafeF, VnExpress, Vietstock (lỗi thì giữ tin vĩ mô soạn sẵn)
Nội dung chữ (doanh nghiệp làm gì, ưu điểm, khó khăn...) lấy từ thư mục noi_dung/.
Có khóa Gemini (biến GEMINI_API_KEY hoặc file khoa_gemini.txt, mỗi dòng 1 khóa) thì AI viết thêm phân tích.

Chạy:
  python quet_doc_lap.py            quét toàn bộ → "So tay ma co phieu.html"
  python quet_doc_lap.py kiemtra    thử từng nguồn với mã HPG, báo nguồn nào dùng được
  python quet_doc_lap.py 10         quét thử 10 mã đầu
"""
import os, sys, re, json, time, ssl, html as H, datetime as dt, statistics as st
import urllib.request, urllib.error, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))
import build_so_tay_tinh as NEN
from nganh import gan_nganh_tin

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
SO_LUONG = 6            # số luồng chạy song song
_CTX = ssl.create_default_context()
NGUON_OK = {}           # thống kê nguồn nào trả dữ liệu


def log(*a):
    print(dt.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- gọi HTTP
def http(url, data=None, ref=None, timeout=20, lan=2):
    h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*", "Accept-Language": "vi-VN,vi;q=0.9"}
    if ref:
        h["Referer"] = ref
        h["Origin"] = ref.rstrip("/")
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    for i in range(lan):
        try:
            req = urllib.request.Request(url, data=body, headers=h, method="POST" if body else "GET")
            with urllib.request.urlopen(req, timeout=timeout, context=_CTX) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(10 * (i + 1))
                continue
            return None
        except Exception:
            time.sleep(2)
    return None


def jget(url, data=None, ref=None):
    raw = http(url, data, ref)
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8", "ignore"))
    except Exception:
        return None


def so(x):
    try:
        v = float(x)
        return None if v != v else v
    except Exception:
        return None


# ---------------------------------------------------------------- BỘ NHỚ ĐỆM
CACHE = GOC / "cache"
TTL = {"kqkd": 20 * 3600, "chiso": 20 * 3600, "tin": 2 * 3600,   # tin: quét lại mỗi lượt (6 lượt/ngày); KQKD, chỉ số: 1 lần/ngày
       "dongtien": 10 * 3600, "ai": 20 * 3600, "ai2": 20 * 3600, "tkquy": 20 * 3600, "vmn": 20 * 3600}
SO_PHIEN = 5 * 260 + 20         # ~5 năm giá ngày để tính định giá P/E, P/B
CHUOI, TKQ = {}, {}             # chuỗi giá & số liệu quý theo mã (dùng cho định giá, RS)
SO_QUY = 9                      # số quý KQKD hiển thị


def quy_mong_doi():
    """Quý BCTC gần nhất lẽ ra đã có (quý trước)."""
    d = dt.date.today()
    k = d.year * 4 + (d.month - 1) // 3 - 1
    return k // 4, k % 4 + 1


def doc_cache(ma, loai):
    f = CACHE / f"{ma}_{loai}.json"
    if not f.exists():
        return None
    tuoi = time.time() - f.stat().st_mtime
    if tuoi > TTL[loai]:
        return None
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None
    if loai == "kqkd" and d and len(d) < SO_QUY:
        return None
    return d


def ghi_cache(ma, loai, d):
    if not d:
        return
    CACHE.mkdir(exist_ok=True)
    try:
        (CACHE / f"{ma}_{loai}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------- VIETCAP
VCI_TRADING = "https://trading.vietcap.com.vn/api"
VCI_IQ = "https://iq.vietcap.com.vn/api/iq-insight-service/v1"
REF_VCI = "https://trading.vietcap.com.vn/"


def du_lieu(j):
    """Vietcap có lúc trả {data: ...}, có lúc trả thẳng."""
    return j.get("data") if isinstance(j, dict) and "data" in j else j


def _yq(r):
    y = so(r.get("yearReport", r.get("year")))
    q = so(r.get("lengthReport", r.get("quarter")))
    return (int(y), int(q)) if y and q and 1 <= q <= 4 else None


def ds_dict(x):
    """Tìm danh sách dict đầu tiên trong JSON (data, data.content, data.items...)."""
    if isinstance(x, list):
        return [r for r in x if isinstance(r, dict)]
    if isinstance(x, dict):
        for k in ("quarters", "content", "items", "data", "list", "news", "events"):
            if k in x:
                r = ds_dict(x[k])
                if r:
                    return r
        for v in x.values():
            r = ds_dict(v)
            if r:
                return r
    return []


def ten_truong(meta):
    """Đọc bảng mô tả chỉ tiêu Vietcap → {mã trường: tên VN/EN}."""
    out = {}
    def duyet(x):
        if isinstance(x, dict):
            ma = next((x[k] for k in ("field", "code", "key", "name") if isinstance(x.get(k), str)
                       and re.fullmatch(r"[a-z]{2,4}\d{1,3}", x[k])), None)
            ten = " | ".join(str(x[k]) for k in x if k.lower().startswith(("title", "label", "vi", "en", "name"))
                             and isinstance(x[k], str) and x[k] != ma)
            if ma and ten:
                out[ma] = ten.lower()
            for v in x.values():
                duyet(v)
        elif isinstance(x, list):
            for v in x:
                duyet(v)
    duyet(meta)
    return out


TU_DT = ["doanh thu thuần", "net sales", "net revenue", "tổng thu nhập hoạt động", "total operating income",
         "thu nhập lãi thuần", "net interest income", "doanh thu hoạt động", "operating revenue"]
TU_LN = ["cổ đông của công ty mẹ", "cổ đông công ty mẹ", "attributable to parent", "owners of the parent",
         "parent company", "lợi nhuận sau thuế", "net profit after tax", "profit after tax"]
_MAP_VCI = {}                                   # cache bảng chỉ tiêu theo loại DN


def chon_truong(rows, meta_map, tu, du_phong):
    keys = set().union(*(r.keys() for r in rows))
    for t in tu:
        for k, ten in meta_map.items():
            if k in keys and t in ten and "tăng trưởng" not in ten and "growth" not in ten and "%" not in ten:
                return k
    return next((k for k in du_phong if k in keys and any(so(r.get(k)) for r in rows)), None)


def kqkd_vci(ma, chan_doan=False):
    j = jget(f"{VCI_IQ}/company/{ma}/financial-statement?section=INCOME_STATEMENT", ref=REF_VCI)
    rows = [r for r in ds_dict(du_lieu(j)) if _yq(r)]
    if not rows:
        return []
    keys = frozenset(k for r in rows for k in r)
    loai = "bank" if any(k.startswith("isb") for k in keys) else "sec" if any(k.startswith("iss") for k in keys) else \
           "ins" if any(k.startswith("isi") for k in keys) else "corp"
    if loai not in _MAP_VCI:
        _MAP_VCI[loai] = ten_truong(jget(f"{VCI_IQ}/company/{ma}/financial-statement/metrics", ref=REF_VCI) or {})
    mp = _MAP_VCI[loai]
    f_dt = chon_truong(rows, mp, TU_DT, ["isa3", "isa1", "isb38", "isb27", "iss1", "isi1"])
    f_ln = chon_truong(rows, mp, TU_LN, ["isa22", "isa20", "isb41", "isb43", "iss30", "isi20"])
    if chan_doan:
        print(f"    VCI KQKD {ma}: loại {loai}, {len(rows)} quý, trường DT={f_dt} ({mp.get(f_dt, '?')[:50]}), "
              f"LN={f_ln} ({mp.get(f_ln, '?')[:50]}), có {len(mp)} tên chỉ tiêu")
    if not f_ln:
        return []
    m = {}
    for r in rows:
        m[_yq(r)] = (so(r.get(f_dt)) if f_dt else None, so(r.get(f_ln)))
    vals = [abs(v) for p in m.values() for v in p if v]
    chia = 1e9 if vals and st.median(vals) > 1e7 else 1.0          # đồng → tỷ
    return [(y, q, (d / chia if d is not None else None), (l / chia if l is not None else None))
            for (y, q), (d, l) in sorted(m.items())]


def lay_tkquy(ma):
    """Số liệu quý Vietcap (P/E, P/B, vốn hóa, số CP... TTM) – có cache."""
    c = doc_cache(ma, "tkquy")
    if c is None:
        j = jget(f"{VCI_IQ}/company/{ma}/statistics-financial", ref=REF_VCI)
        c = [r for r in ds_dict(du_lieu(j)) if _yq(r)]
        ghi_cache(ma, "tkquy", c)
    TKQ[ma] = c or []
    return TKQ[ma]


def chiso_vci(ma):
    rows = lay_tkquy(ma)
    if not rows:
        return {}
    k = next((k for k in ("ratioType", "type", "periodType") if any(k in r for r in rows)), None)
    if k:
        ttm = [r for r in rows if "TTM" in str(r.get(k, "")).upper()]
        rows = ttm or rows
    r = sorted(rows, key=_yq)[-1]
    def lay(*ks):
        for x in ks:
            v = so(r.get(x))
            if v is not None:
                return v
    roe = lay("roe", "ROE")
    bien = lay("netProfitMargin", "netMargin", "postTaxMargin")
    nv = lay("debtToEquity", "debtOnEquity", "de", "liabilitiesToEquity", "totalLiabilitiesToEquity")
    return {"pe": lay("pe", "PE"), "pb": lay("pb", "PB"),
            "roe": round(roe * 100, 1) if roe is not None and abs(roe) < 2 else roe,
            "no_von": round(nv, 2) if nv is not None else None,
            "bien_ln": round(bien * 100, 1) if bien is not None and abs(bien) < 2 else bien}


def tin_vci(ma):
    tin, sk = [], []
    for duoi in (f"company/{ma}/news?page=0&size=10&languageId=1", f"company/{ma}/news"):
        rows = ds_dict(du_lieu(jget(f"{VCI_IQ}/{duoi}", ref=REF_VCI)))
        for x in rows[:10]:
            t = next((x[k] for k in ("newsTitle", "title", "name", "headline") if x.get(k)), "")
            if t:
                tin.append({"tieu_de": H.unescape(re.sub(r"<[^>]+>", "", str(t))).strip(), "tom_tat": "",
                            "ngay": ngay_vn(next((x[k] for k in ("publicDate", "publishDate", "createdDate", "date") if x.get(k)), "")),
                            "link": str(x.get("newsSourceLink") or x.get("url") or "")})
        if tin:
            break
    for duoi in (f"company/{ma}/events?page=0&size=10&languageId=1", f"company/{ma}/events"):
        rows = ds_dict(du_lieu(jget(f"{VCI_IQ}/{duoi}", ref=REF_VCI)))
        for x in rows[:10]:
            t = next((x[k] for k in ("eventTitle", "eventName", "title", "name") if x.get(k)), "")
            if t:
                sk.append({"ngay": ngay_vn(next((x[k] for k in ("publicDate", "issueDate", "exrightDate", "displayDate1", "date") if x.get(k)), "")),
                           "loai": str(x.get("eventListName") or x.get("eventCode") or ""), "noi_dung": str(t)[:200]})
        if sk:
            break
    return tin, sk


# ---------------------------------------------------------------- KHỐI NGOẠI & TỰ DOANH (lấy trực tiếp)
def _ngay_key(r):
    for k in r:
        kl = k.lower()
        if kl in ("ngay", "date", "tradingdate", "ngaygd", "time") or kl.startswith("ngay"):
            return k
    return None


def _gia_tri_rong(r):
    """Giá trị mua ròng (đồng) của 1 dòng: ưu tiên cột 'ròng', không có thì mua − bán."""
    low = {k.lower(): k for k in r}
    for kl, k in low.items():
        if ("rong" in kl or "net" in kl) and ("gt" in kl or "val" in kl or "giatri" in kl):
            v = so(str(r[k]).replace(",", ""))
            if v is not None:
                return v
    mua = next((so(str(r[k]).replace(",", "")) for kl, k in low.items()
                if ("mua" in kl or "buy" in kl) and ("gt" in kl or "val" in kl)), None)
    ban = next((so(str(r[k]).replace(",", "")) for kl, k in low.items()
                if ("ban" in kl or "sell" in kl) and ("gt" in kl or "val" in kl)), None)
    return mua - ban if mua is not None and ban is not None else None


def ngay_ngan(x):
    """Chuẩn hóa ngày về dd/mm/yyyy (CafeF, VNDirect, timestamp...)."""
    t = str(x).strip()
    m = re.search(r"/Date\((\d+)", t)
    if m:
        return dt.datetime.fromtimestamp(int(m.group(1)) / 1000).strftime("%d/%m/%Y")
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", t)
    if m:
        return f"{m.group(3)}/{m.group(2)}/{m.group(1)}"
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if m:
        return f"{int(m.group(1)):02d}/{int(m.group(2)):02d}/{m.group(3)}"
    return t[:10]


def _chuoi_rong(rows):
    out = []
    for r in rows:
        k = _ngay_key(r)
        v = _gia_tri_rong(r)
        if k and v is not None:
            out.append((ngay_ngan(r[k]), v))
    if not out:
        return []
    vals = [abs(v) for _, v in out if v]
    chia = 1e9 if vals and st.median(vals) > 1e5 else (1e3 if vals and st.median(vals) > 50 else 1)  # → tỷ đồng
    return [(d, round(v / chia, 2)) for d, v in out]


def kn_cafef(ma):
    j = jget(f"https://s.cafef.vn/Ajax/PageNew/DataHistory/GDKhoiNgoai.ashx?Symbol={ma}&StartDate=&EndDate=&PageIndex=1&PageSize=20",
             ref="https://s.cafef.vn/")
    return _chuoi_rong(ds_dict(j))


def kn_vnd(ma):
    tu = (dt.date.today() - dt.timedelta(days=40)).isoformat()
    j = jget(f"https://finfo-api.vndirect.com.vn/v4/foreigns?q=code:{ma}~tradingDate:gte:{tu}&sort=tradingDate:desc&size=20",
             ref="https://dstock.vndirect.com.vn/")
    return _chuoi_rong(ds_dict(j))


def td_cafef(ma):
    j = jget(f"https://s.cafef.vn/Ajax/PageNew/DataHistory/GDTuDoanh.ashx?Symbol={ma}&StartDate=&EndDate=&PageIndex=1&PageSize=20",
             ref="https://s.cafef.vn/")
    return _chuoi_rong(ds_dict(j))


def tom_tat_rong(chuoi):
    if not chuoi:
        return {}
    v = [x for _, x in chuoi]                      # mới nhất đứng đầu
    return {"r1": v[0], "r5": round(sum(v[:5]), 1), "r20": round(sum(v[:20]), 1),
            "chuoi": chuoi[:10], "ngay": chuoi[0][0]}


def lay_dong_tien(ma):
    c = doc_cache(ma, "dongtien")
    if c:
        return c.get("kn", {}), c.get("td", {})
    kn = kn_cafef(ma)
    if kn:
        NGUON_OK["CafeF-KhoiNgoai"] = NGUON_OK.get("CafeF-KhoiNgoai", 0) + 1
    else:
        kn = kn_vnd(ma)
        if kn:
            NGUON_OK["VND-KhoiNgoai"] = NGUON_OK.get("VND-KhoiNgoai", 0) + 1
    td = td_cafef(ma)
    if td:
        NGUON_OK["CafeF-TuDoanh"] = NGUON_OK.get("CafeF-TuDoanh", 0) + 1
    kq = {"kn": tom_tat_rong(kn), "td": tom_tat_rong(td)}
    ghi_cache(ma, "dongtien", kq if (kn or td) else None)
    return kq["kn"], kq["td"]


# ---------------------------------------------------------------- NHẬN ĐỊNH CÔNG TY CHỨNG KHOÁN
BC_URL = "https://tungnt36-maker.github.io/Baocaocongtyck-1986/reports.json"
NHOM_TU_KHOA = [("ngân hàng", "NGÂN HÀNG"), ("chứng khoán", "CHỨNG KHOÁN"), ("khu công nghiệp", "BẤT ĐỘNG SẢN"), ("kcn", "BẤT ĐỘNG SẢN"),
                ("bất động sản", "BẤT ĐỘNG SẢN"), ("bđs", "BẤT ĐỘNG SẢN"), ("thép", "THÉP"), ("dầu khí", "DẦU KHÍ"), ("điện", "ĐIỆN NƯỚC"),
                ("bán lẻ", "BÁN LẺ"), ("thủy sản", "THỦY SẢN"), ("dệt may", "MAY MẶC"), ("cảng", "CẢNG"), ("logistics", "CẢNG"),
                ("vận tải", "VẬN TẢI"), ("hàng không", "HÀNG KHÔNG"), ("phân bón", "PHÂN BÓN"), ("cao su", "CAO SU"), ("xi măng", "XÂY DỰNG"),
                ("vật liệu", "XÂY DỰNG"), ("xây dựng", "XÂY DỰNG"), ("đầu tư công", "ĐẦU TƯ CÔNG"), ("công nghệ", "CÔNG NGHỆ"),
                ("nhựa", "NHỰA"), ("hóa chất", "HÓA CHẤT"), ("dược", "DƯỢC PHẨM"), ("bảo hiểm", "BẢO HIỂM, TÀI CHÍNH"),
                ("thực phẩm", "THỰC PHẨM, NÔNG NGHIỆP"), ("tiêu dùng", "THỰC PHẨM, NÔNG NGHIỆP")]
REC_LOAI = {"buy": "mua", "add": "mua", "outperform": "mua", "hold": "giữ", "neutral": "giữ", "sell": "bán", "underperform": "bán"}
REC_CHU = [("mua", "mua"), ("khả quan", "mua"), ("tích lũy", "mua"), ("tăng tỷ trọng", "mua"), ("outperform", "mua"), ("buy", "mua"),
           ("nắm giữ", "giữ"), ("trung lập", "giữ"), ("theo dõi", "giữ"), ("hold", "giữ"), ("neutral", "giữ"),
           ("giảm tỷ trọng", "bán"), ("kém khả quan", "bán"), ("bán", "bán"), ("sell", "bán")]


def loai_kn(r):
    rk = REC_LOAI.get(str(r.get("rec_kind") or "").lower())
    if rk:
        return rk
    t = str(r.get("rec") or "").lower()
    for k, v in REC_CHU:          # "kém khả quan", "giảm tỷ trọng" đứng sau nên kiểm tra riêng
        if k in ("giảm tỷ trọng", "kém khả quan") and k in t:
            return "bán"
    for k, v in REC_CHU:
        if k in t:
            return v
    return ""


def _bc(r, dich):
    t = r.get("title") or ""
    t = dich.get(t, dich.get(r.get("title_en", ""), t))
    link = r.get("pdf_url") or r.get("doc") or r.get("link") or r.get("url") or ""
    return {"ngay": ngay_ngan(r.get("date", "")), "_d": r.get("date", ""), "ctck": r.get("source", ""), "kn": r.get("rec") or "",
            "loai": loai_kn(r), "gia_mt": so(r.get("target")),
            "gia_bc": so(r.get("price")), "upside": so(r.get("upside")), "tieu_de": H.unescape(t)[:600], "link": link,
            "pdf": r.get("pdf_url") or "", "trang": r.get("url") or r.get("link") or r.get("doc") or ""}


def lay_bao_cao_ctck(ds_ma):
    """→ (theo mã, theo nhóm ngành, vĩ mô). Chỉ lấy báo cáo trong 365 ngày."""
    j = jget(BC_URL)
    if not isinstance(j, dict):
        log("Báo cáo CTCK: không tải được")
        return {}, {}, []
    dich = j.get("dich") or {}
    rows = j.get("reports") or {}
    rows = list(rows.values()) if isinstance(rows, dict) else rows
    moc = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    theo_ma, theo_nhom, vm = {}, {}, []
    for r in rows:
        if not isinstance(r, dict) or (r.get("date") or "") < moc:
            continue
        b = _bc(r, dich)
        kind, ma = r.get("kind"), (r.get("ticker") or "").upper()
        if ma and ma in ds_ma:
            theo_ma.setdefault(ma, []).append(b)
        elif kind == "nganh":
            t = b["tieu_de"].lower()
            for k, nhom in NHOM_TU_KHOA:
                if k in t:
                    theo_nhom.setdefault(nhom, []).append(b)
                    break
        elif kind == "vm":
            vm.append(b)
    sap = lambda L: sorted(L, key=lambda x: x["_d"], reverse=True)
    theo_ma = {k: sap(v)[:12] for k, v in theo_ma.items()}
    theo_nhom = {k: sap(v)[:10] for k, v in theo_nhom.items()}
    NGUON_OK["BaoCaoCTCK"] = sum(len(v) for v in theo_ma.values())
    log(f"Báo cáo CTCK: {len(theo_ma)} mã có nhận định, {len(theo_nhom)} nhóm ngành, {len(vm)} báo cáo vĩ mô")
    return theo_ma, theo_nhom, sap(vm)[:15]


def dong_thuan(ds):
    """Đồng thuận 6 tháng gần nhất: mỗi CTCK lấy báo cáo mới nhất."""
    moc = (dt.date.today() - dt.timedelta(days=180)).isoformat()
    moi = {}
    for b in ds:
        if b["_d"] >= moc and b["ctck"] not in moi:
            moi[b["ctck"]] = b
    if not moi:
        return {}
    L = list(moi.values())
    gmt = [b["gia_mt"] for b in L if b["gia_mt"]]
    up = [b["upside"] for b in L if b["upside"] is not None]
    return {"so_ctck": len(L), "mua": sum(b["loai"] == "mua" for b in L), "giu": sum(b["loai"] == "giữ" for b in L),
            "ban": sum(b["loai"] == "bán" for b in L), "gia_mt_tb": round(sum(gmt) / len(gmt)) if gmt else None,
            "upside_tb": round(sum(up) / len(up), 1) if up else None}


# ---------------------------------------------------------------- GIÁ (3 nguồn)
def _ts(x):
    v = so(x)
    if v:
        return dt.datetime.fromtimestamp(v / 1000 if v > 1e11 else v).date()
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except Exception:
        return None


def gia_vci(ma, n=SO_PHIEN):
    to = int(time.time()) + 86400
    j = du_lieu(jget(f"{VCI_TRADING}/chart/OHLCChart/gap-chart",
                     {"timeFrame": "ONE_DAY", "symbols": [ma], "to": to, "countBack": n}, ref=REF_VCI))
    if isinstance(j, list) and j and isinstance(j[0], dict) and j[0].get("c"):
        d = j[0]
        t = d.get("t") or [None] * len(d["c"])
        return [_ts(x) for x in t], [float(x) for x in d["c"]], [float(x) for x in d["v"]]
    return None


def gia_vnd(ma, n=SO_PHIEN):
    to = int(time.time()) + 86400
    fr = to - int(n * 1.5) * 86400
    j = jget(f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={ma}&from={fr}&to={to}",
             ref="https://dchart.vndirect.com.vn/")
    if isinstance(j, dict) and j.get("c"):
        t = j.get("t") or [None] * len(j["c"])
        return [_ts(x) for x in t][-n:], [float(x) for x in j["c"]][-n:], [float(x) for x in j["v"]][-n:]
    return None


def gia_tcbs(ma, n=SO_PHIEN):
    to = int(time.time()) + 86400
    j = jget(f"https://apipubaws.tcbs.com.vn/stock-insight/v2/stock/bars-long-term?ticker={ma}&type=stock&resolution=D&to={to}&countBack={n}",
             ref="https://tcinvest.tcbs.com.vn/")
    if isinstance(j, dict) and j.get("data"):
        d = j["data"]
        return [_ts(x.get("tradingDate")) for x in d], [float(x["close"]) for x in d], [float(x["volume"]) for x in d]
    return None


def dem_vol(v, n, he_so=2.0):
    """Số phiên trong n phiên gần nhất có khối lượng ≥ 2 lần trung bình 20 phiên trước đó (phiên nổ vol)."""
    dem = 0
    for i in range(max(20, len(v) - n), len(v)):
        tb = sum(v[i - 20:i]) / 20
        if tb and v[i] >= he_so * tb:
            dem += 1
    return dem


def lay_gia(ma):
    for ten, f in (("VCI", gia_vci), ("VNDirect", gia_vnd), ("TCBS", gia_tcbs)):
        r = f(ma)
        if r and len(r[0]) >= 5:
            NGUON_OK[ten] = NGUON_OK.get(ten, 0) + 1
            t, c, v = r
            k = 1000.0 if st.median(c) < 1000 else 1.0      # quy về đồng
            c = [x * k for x in c]
            CHUOI[ma] = (t, c, v)
            c, v = c[-130:], v[-130:]                       # chỉ số ngắn hạn tính trên ~6 tháng
            gt = [a * b for a, b in zip(c, v)]
            def pct(n):
                return round((c[-1] / c[-1 - n] - 1) * 100, 1) if len(c) > n and c[-1 - n] else None
            gt5 = sum(gt[-5:]) / min(5, len(gt))
            truoc = gt[-25:-5] if len(gt) >= 25 else gt
            return {"gia": round(c[-1] / 1000, 2), "t1": pct(5), "t4": pct(20), "t12": pct(60),
                    "gt20_ty": round(sum(gt[-20:]) / min(20, len(gt)) / 1e9, 1),
                    "gt5": gt5, "gt_truoc": sum(truoc) / len(truoc),
                    "ma50": round(sum(c[-50:]) / 50 / 1000, 2) if len(c) >= 50 else None,
                    "dinh": round(max(c) / 1000, 2), "nguon": ten,
                    "v10": dem_vol(v, 10), "v20": dem_vol(v, 20)}
    return {}


# ---------------------------------------------------------------- ĐỊNH GIÁ P/E, P/B (giống tab Định giá web chứng khoán số)
LAG = 30          # BCTC quý áp dụng sau cuối quý 30 ngày
PE_TOI_DA = 300


def so_lieu_quy(ma):
    raw = TKQ.get(ma) or []
    key = next((k for k in ("ratioType", "type", "periodType") if any(k in r for r in raw)), None)
    if key:
        ttm = [r for r in raw if "TTM" in str(r.get(key, "")).upper()]
        raw = ttm or raw
    m = {}
    for r in raw:
        yq = _yq(r)
        mc, sh = so(r.get("marketCap")), so(r.get("numberOfSharesMktCap"))
        if not yq or not mc or not sh or sh <= 0:
            continue
        pe, pb = so(r.get("pe")), so(r.get("pb"))
        y, q = yq
        cuoi = dt.date(y + (q == 4), (q * 3) % 12 + 1, 1) - dt.timedelta(days=1)
        m[yq] = {"y": y, "q": q, "tu": cuoi + dt.timedelta(days=LAG), "sh": sh,
                 "ln": mc / pe if pe else None, "csh": mc / pb if pb else None}
    return [m[k] for k in sorted(m)]


def _tk(vals):
    vals = [x for x in vals if x is not None]
    if len(vals) < 20:
        return None
    tb = sum(vals) / len(vals)
    sd = (sum((x - tb) ** 2 for x in vals) / len(vals)) ** 0.5
    return {"tb": round(tb, 2), "sd": round(sd, 2), "thap": round(min(vals), 2), "cao": round(max(vals), 2)}


def dinh_gia(ma):
    if ma not in CHUOI:
        return {}
    t, c, _ = CHUOI[ma]
    qs = so_lieu_quy(ma)
    if not qs or not t or t[0] is None:
        return {}
    sh_now = qs[-1]["sh"]
    ngay, pe_s, pb_s, qi = [], [], [], 0
    for d, p in zip(t, c):
        while qi + 1 < len(qs) and qs[qi + 1]["tu"] <= d:
            qi += 1
        q = qs[qi]
        if q["tu"] > d:
            continue
        eps = q["ln"] / sh_now if q["ln"] else None
        bvps = q["csh"] / sh_now if q["csh"] else None
        pe = p / eps if eps and eps > 0 and p / eps < PE_TOI_DA else None
        pb = p / bvps if bvps and bvps > 0 else None
        ngay.append(d); pe_s.append(pe); pb_s.append(pb)
    if not ngay:
        return {}
    q = qs[-1] if qs[-1]["tu"] <= ngay[-1] else qs[max(0, len(qs) - 2)]
    eps = q["ln"] / sh_now if q["ln"] else None
    bvps = q["csh"] / sh_now if q["csh"] else None
    het = ngay[-1]
    def theo_nam(s, n):
        moc = het - dt.timedelta(days=365 * n)
        return [v for d, v in zip(ngay, s) if d >= moc]
    out = {"eps": round(eps) if eps else None, "bvps": round(bvps) if bvps else None,
           "gia": round(c[-1]), "quy": f"Q{q['q']}/{q['y']}", "tu_nam": ngay[0].year,
           "pe": round(pe_s[-1], 2) if pe_s[-1] else None, "pb": round(pb_s[-1], 2) if pb_s[-1] else None,
           "pe_tk": {str(n): _tk(theo_nam(pe_s, n)) for n in (1, 3, 5)},
           "pb_tk": {str(n): _tk(theo_nam(pb_s, n)) for n in (1, 3, 5)}}
    # chuỗi rút gọn theo tuần (mỗi 5 phiên) để vẽ biểu đồ
    idx = list(range(len(ngay) - 1, -1, -5))[::-1]
    out["chuoi"] = {"ngay": [ngay[i].strftime("%d/%m/%y") for i in idx],
                    "pe": [round(pe_s[i], 2) if pe_s[i] else None for i in idx],
                    "pb": [round(pb_s[i], 2) if pb_s[i] else None for i in idx]}
    return out


def rs_rating(ds):
    """RS kiểu IBD (1–99): 40% hiệu suất 3 tháng + 20% mỗi mốc 6, 9, 12 tháng, xếp hạng phần trăm trong danh sách."""
    diem = {}
    for m in ds:
        if m["ma"] not in CHUOI:
            continue
        c = CHUOI[m["ma"]][1]
        def r(n):
            return c[-1] / c[-1 - n] - 1 if len(c) > n and c[-1 - n] else None
        parts = [(0.4, r(63)), (0.2, r(126)), (0.2, r(189)), (0.2, r(252))]
        if parts[0][1] is None:
            continue
        diem[m["ma"]] = sum(w * (x if x is not None else parts[0][1]) for w, x in parts)
    xep = sorted(diem, key=diem.get)
    n = len(xep)
    return {ma: max(1, min(99, round((i + 1) / n * 99))) for i, ma in enumerate(xep)} if n else {}


# ---------------------------------------------------------------- KQKD, CHỈ SỐ, TIN, SỰ KIỆN (TCBS)
TCBS = "https://apipubaws.tcbs.com.vn/tcanalysis/v1"
REF_TCBS = "https://tcinvest.tcbs.com.vn/"


def kqkd_tcbs(ma):
    j = jget(f"{TCBS}/finance/{ma}/incomestatement?yearly=0&isAll=true", ref=REF_TCBS)
    if not isinstance(j, list) or not j:
        return []
    out = []
    for x in j:
        y, q = x.get("year"), x.get("quarter")
        if not y or not q or not (1 <= int(q) <= 4):
            continue
        ln = so(x.get("shareHolderIncome"))
        out.append((int(y), int(q), so(x.get("revenue")), ln if ln is not None else so(x.get("postTaxProfit"))))
    return out


def lay_kqkd(ma):
    c = doc_cache(ma, "kqkd")
    if c:
        NGUON_OK["cache"] = NGUON_OK.get("cache", 0) + 1
        return c
    raw, nguon = kqkd_vci(ma), "VCI-KQKD"
    if not raw:
        raw, nguon = kqkd_tcbs(ma), "TCBS-KQKD"
    if not raw:
        return []
    NGUON_OK[nguon] = NGUON_OK.get(nguon, 0) + 1
    rows = {(y, q): (d, l) for y, q, d, l in raw}
    out = []
    for y, q in sorted(rows)[-SO_QUY:]:
        d, l = rows[(y, q)]
        cu = rows.get((y - 1, q))
        def g(a, b):
            return round((a / b - 1) * 100, 1) if a is not None and b not in (None, 0) and b > 0 else None
        out.append({"ky": f"Q{q}/{str(y)[2:]}", "dt": round(d, 1) if d is not None else None,
                    "ln": round(l, 1) if l is not None else None,
                    "gdt": g(d, cu[0]) if cu else None, "gln": g(l, cu[1]) if cu else None})
    ghi_cache(ma, "kqkd", out)
    return out


def lay_chi_so(ma):
    lay_tkquy(ma)                      # số liệu quý cho định giá (có cache)
    c = doc_cache(ma, "chiso")
    if c:
        return c
    r = chiso_vci(ma)
    if r and r.get("pe") is not None:
        NGUON_OK["VCI-ChiSo"] = NGUON_OK.get("VCI-ChiSo", 0) + 1
    else:
        r = chiso_tcbs(ma)
    ghi_cache(ma, "chiso", r)
    return r


def chiso_tcbs(ma):
    j = jget(f"{TCBS}/finance/{ma}/financialratio?yearly=0&isAll=false", ref=REF_TCBS)
    if not isinstance(j, list) or not j:
        return {}
    x = sorted(j, key=lambda r: (r.get("year") or 0, r.get("quarter") or 0))[-1]
    roe = so(x.get("roe"))
    bien = so(x.get("postTaxMargin"))
    return {"pe": so(x.get("priceToEarning")), "pb": so(x.get("priceToBook")),
            "roe": round(roe * 100, 1) if roe is not None and abs(roe) < 2 else roe,
            "no_von": so(x.get("debtOnEquity")),
            "bien_ln": round(bien * 100, 1) if bien is not None and abs(bien) < 2 else bien}


def ngay_vn(s):
    v = so(s)
    if v and v > 1e9:
        return dt.datetime.fromtimestamp(v / 1000 if v > 1e11 else v).strftime("%d/%m/%Y")
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "")[:19]).strftime("%d/%m/%Y")
    except Exception:
        return str(s)[:10]


GIO_VN = dt.timezone(dt.timedelta(hours=7))


def _doc_item(it):
    """1 tin RSS → (tiêu đề, mô tả, link, ngày datetime|None, nguồn)."""
    t = H.unescape(re.sub(r"<[^>]+>", "", it.findtext("title") or "")).strip()
    mo = H.unescape(re.sub(r"<[^>]+>", " ", it.findtext("description") or "")).strip()
    try:
        ng = parsedate_to_datetime(it.findtext("pubDate") or "")
        if ng.tzinfo is None:
            ng = ng.replace(tzinfo=GIO_VN)
    except Exception:
        ng = None
    src = (it.findtext("source") or "").strip()
    return t, re.sub(r"\s+", " ", mo), (it.findtext("link") or "").strip(), ng, src


def tin_google(ma, so_ngay=30):
    """Google News: tin mới nhất trên mọi báo có nhắc mã (tiêu đề phải chứa mã)."""
    q = urllib.parse.quote(f'"{ma}" cổ phiếu')
    raw = http(f"https://news.google.com/rss/search?q={q}+when:{so_ngay}d&hl=vi&gl=VN&ceid=VN:vi", ref=None)
    if not raw:
        return []
    try:
        root = ET.fromstring(raw)
    except Exception:
        return []
    out, da, khop = [], set(), re.compile(rf"(?<![A-Z0-9]){ma}(?![A-Z0-9])")
    for it in root.iter("item"):
        t, mo, link, ng, src = _doc_item(it)
        if " - " in t and (not src or t.endswith(src)):
            t, src2 = t.rsplit(" - ", 1)
            src = src or src2
        if not t or t in da or not khop.search(t):
            continue
        da.add(t)
        out.append({"tieu_de": t, "tom_tat": "", "link": link, "nguon": src,
                    "ngay": ng.astimezone(GIO_VN).strftime("%d/%m/%Y") if ng else ""})
        if len(out) >= 10:
            break
    if out:
        NGUON_OK["GoogleNews"] = NGUON_OK.get("GoogleNews", 0) + 1
    return out


def lay_tin(ma):
    c = doc_cache(ma, "tin")
    if c:
        return c["tin"], c["sk"]
    tin, sk = tin_vci(ma)
    if tin or sk:
        NGUON_OK["VCI-Tin"] = NGUON_OK.get("VCI-Tin", 0) + 1
    else:
        tin, sk = tin_tcbs(ma)
    try:
        tin = tin + tin_google(ma)
    except Exception:
        pass
    ghi_cache(ma, "tin", {"tin": tin, "sk": sk} if (tin or sk) else None)
    return tin, sk


def tin_tcbs(ma):
    tin, sk = [], []
    j = jget(f"{TCBS}/ticker/{ma}/activity-news?page=0&size=10", ref=REF_TCBS)
    for x in (j or {}).get("listActivityNews", []) if isinstance(j, dict) else []:
        t = H.unescape(str(x.get("title") or "")).strip()
        if t:
            tin.append({"tieu_de": t, "tom_tat": "", "ngay": ngay_vn(x.get("publishDate")), "link": ""})
    j = jget(f"{TCBS}/ticker/{ma}/events-news?page=0&size=10", ref=REF_TCBS)
    for x in (j or {}).get("listEventNews", []) if isinstance(j, dict) else []:
        t = H.unescape(str(x.get("eventName") or x.get("eventDesc") or "")).strip()
        if t:
            sk.append({"ngay": ngay_vn(x.get("notifyDate") or x.get("exerDate")), "loai": str(x.get("eventCode") or ""),
                       "noi_dung": t[:200]})
    if tin or sk:
        NGUON_OK["TCBS-Tin"] = NGUON_OK.get("TCBS-Tin", 0) + 1
    return tin, sk


# ---------------------------------------------------------------- TIN VĨ MÔ (RSS)
RSS = ["https://cafef.vn/vi-mo-dau-tu.rss", "https://cafef.vn/tai-chinh-ngan-hang.rss",
       "https://cafef.vn/thi-truong-chung-khoan.rss", "https://cafef.vn/doanh-nghiep.rss",
       "https://cafef.vn/bat-dong-san.rss", "https://cafef.vn/hang-hoa-nguyen-lieu.rss",
       "https://vnexpress.net/rss/kinh-doanh.rss", "https://vietstock.vn/761/kinh-te/vi-mo.rss",
       "https://vietstock.vn/830/chung-khoan/co-phieu.rss", "https://vietstock.vn/737/doanh-nghiep/hoat-dong-kinh-doanh.rss",
       "https://vneconomy.vn/chung-khoan.rss", "https://vneconomy.vn/tai-chinh.rss", "https://vneconomy.vn/thi-truong.rss",
       "https://baodautu.vn/rss/chung-khoan.rss", "https://thanhnien.vn/rss/kinh-te.rss",
       "https://tuoitre.vn/rss/kinh-doanh.rss", "https://nld.com.vn/rss/kinh-te.rss"]
TAT_CA_MA = set()
BAO = []                                   # mọi tin quét được từ các báo (dò mã ở bước sau)
TOT = ["tăng trưởng", "kỷ lục", "giải ngân", "khởi công", "hỗ trợ", "giảm lãi suất", "bơm", "nâng hạng", "mua ròng", "vượt",
       "gỡ vướng", "lãi tăng", "lãi lớn", "lãi kỷ lục", "tăng mạnh", "bứt phá", "trúng thầu", "hợp đồng lớn", "cổ tức", "khả quan",
       "phục hồi", "lợi nhuận tăng", "doanh thu tăng", "tăng trần", "mở rộng", "thông qua", "phê duyệt"]
XAU = ["lỗ", "phạt", "sụt", "bán ròng", "căng thẳng", "lạm phát", "khởi tố", "chậm", "tăng lãi suất", "đình chỉ", "giảm mạnh",
       "lao dốc", "giảm sàn", "nợ xấu", "cảnh báo", "kiểm soát", "bán tháo", "thua lỗ", "lợi nhuận giảm", "doanh thu giảm", "bắt", "điều tra"]


def muc_do(text):
    s = text.lower()
    a, b = sum(k in s for k in TOT), sum(k in s for k in XAU)
    return "tích cực" if a > b else "tiêu cực" if b > a else "trung tính"


VM_CO = re.compile(r"lãi suất|tỷ giá|NHNN|Ngân hàng Nhà nước|\bFed\b|CPI|lạm phát|GDP|tăng trưởng kinh tế|tín dụng|thanh khoản hệ thống|"
                   r"giải ngân|đầu tư công|ngân sách|thuế (quan|đối ứng|nhập khẩu|xuất khẩu|GTGT|giá trị gia tăng|VAT|tiêu thụ đặc biệt|thu nhập doanh nghiệp|chứng khoán|bất động sản|tài sản)|đánh thuế|tăng phí|chống bán phá giá|phòng vệ thương mại|xuất khẩu|nhập khẩu|cán cân|FDI|"
                   r"khối ngoại|nâng hạng|FTSE|MSCI|tài khoản chứng khoán|thị trường chứng khoán|VN-?Index|"
                   r"giá (dầu|xăng|vàng|thép|điện|khí|urê|phân bón|cao su|gạo|cà phê|heo|đường|than|quặng|nhà)|OPEC|Brent|"
                   r"nghị định|nghị quyết|luật|quy hoạch|thông tư|Chính phủ|Thủ tướng|Quốc hội|Bộ (Tài chính|Xây dựng|Công Thương|Kế hoạch)|"
                   r"nhà ở xã hội|sân bay|cảng hàng không|dự án giao thông|cao tốc|đường sắt|cảng biển|khu công nghiệp", re.I)
# tin riêng của một doanh nghiệp (đã có ở trang từng mã) và tin giật tít
VM_DN = re.compile(r"vinh danh|giải thưởng|Awards|\btop \d+|bổ nhiệm|nhân sự|đồng hành|ra mắt|mở rộng giải pháp|ưu đãi|"
                   r"công bố thông tin|con trai|ái nữ|kế hoạch kinh doanh|ký kết hợp tác|ký thỏa thuận|bốc đầu|nâng sở hữu|chào bán|"
                   r"Chi cục Thuế|dấu ấn|\bDeal\b|cá mập|quá khủng|quá nhanh|đại công trường|siêu dự án|nhà đầu tư nào sẽ mua|"
                   r"đọc BCTC|chưa dùng hết|thêm [\d.,]+ tỷ đồng trái phiếu|phạt [\d.,]+ (triệu|tỷ)", re.I)
VM_RAC = re.compile(r"thiệt mạng|tử vong|tai nạn|cháy|nổ|đuối nước|marathon|giải chạy|bóng đá|thể thao|ca sĩ|hoa hậu|showbiz|"
                    r"kiểm điểm|kỷ luật|bắt giữ|lừa đảo|khuyến mãi|hoàn tiền|Apple Pay|tặng quà|gọi vốn|startup|khởi nghiệp|"
                    r"lễ khai mạc|lễ hội|tuyển sinh|thời tiết|ẩm thực|tiền mã hóa|tiền số|bitcoin|"
                    r"hộ kinh doanh|môn bài|kiều bào|Việt kiều|người nộp thuế|sai sót|kiểm tra thuế|trốn thuế|Shark|bị hại|"
                    r"vé tàu|tài xế|cắt giảm.{0,20}công việc|công việc có khả năng|tinh giản|thủ tục hành chính|bộ máy|cuộc gặp|hội đàm|"
                    r"vàng miếng|vàng nhẫn|SJC|9999|Phú Quý|Bảo Tín|giá vàng hôm nay|vàng, bạc|vàng bạc|"
                    r"Nhịp đập|Theo dấu dòng tiền|giúp VN-Index|VN-Index (ngừng|đảo chiều|phục hồi|tăng|giảm)|phiên VN-Index|"
                    r"^Chứng khoán (tăng|giảm)|chọn cổ phiếu", re.I)
TEN_DN = re.compile(r"ông [A-ZĐ]\w* [A-ZĐ]|\bFLC\b|\b[A-Z][A-Za-z]*Bank\b|Tập đoàn [A-ZĐ]|Công ty|CTCP|Chứng khoán [A-ZĐ]|\([A-Z]{3}\)|Vingroup|Vinhomes|Hòa Phát|FPT|Bảo Việt|Masan|Viettel")
VM_MANH = re.compile(r"lãi suất|tỷ giá|NHNN|\bFed\b|CPI|lạm phát|GDP|thuế (quan|đối ứng|nhập khẩu|xuất khẩu)|chống bán phá giá|xuất khẩu|nhập khẩu|FDI|khối ngoại|nâng hạng|"
                     r"nghị định|nghị quyết|luật|quy hoạch|Chính phủ|Thủ tướng|Quốc hội|giá (dầu|vàng|thép|điện|khí|urê)", re.I)


def la_vi_mo(t, co_ma=False):
    """Tin vĩ mô thật: chính sách / kinh tế / ngành – không phải tin riêng một doanh nghiệp."""
    if VM_RAC.search(t) or VM_DN.search(t) or not VM_CO.search(t):
        return False
    if (co_ma or TEN_DN.search(t)) and not VM_MANH.search(t):
        return False                       # tin riêng doanh nghiệp → để ở trang mã
    return True


def bo_trung_vm(ds):
    """Bỏ tin trùng chủ đề (nhiều báo cùng đưa 1 tin) và chỉ giữ 1 tin giá vàng."""
    out, cu, vang = [], [], False
    for v in ds:
        w = {x for x in re.findall(r"\w+", v["tieu_de"].lower()) if len(x) > 1 and not x.isdigit()}
        if any(len(w & c) >= 0.65 * min(len(w), len(c)) for c in cu if c):
            continue
        if re.search(r"giá vàng", v["tieu_de"], re.I):
            if vang:
                continue
            vang = True
        cu.append(w); out.append(v)
    return out


def loc_vi_mo_ai(ds):
    """Gemini duyệt: chỉ giữ tin ảnh hưởng tới thị trường/ngành niêm yết, gắn ngành cho đúng (1 lượt)."""
    if not (KHOA and con_ai() and ds):
        return ds
    nhom = ", ".join(NEN.THU_TU + list(NEN.KHAC)) if hasattr(NEN, "THU_TU") else ""
    pr = ("Bạn là biên tập viên tin chứng khoán Việt Nam. Dưới đây là danh sách tin (số thứ tự. tiêu đề). "
          "Đây là mục TIN VĨ MÔ: chỉ giữ tin về chính sách, kinh tế vĩ mô (lãi suất, tỷ giá, tín dụng, lạm phát, thuế, ngân sách, đầu tư công), "
          "xuất nhập khẩu, giá hàng hóa, dòng vốn toàn thị trường, hạ tầng do Nhà nước làm, tin ảnh hưởng CẢ MỘT NGÀNH. "
          "LOẠI: tin riêng của một doanh nghiệp (vinh danh, nhân sự, kế hoạch kinh doanh, phát hành, giao dịch cổ đông, bị phạt, dự án riêng, hợp tác riêng, cổ phiếu riêng lẻ), "
          "tin xã hội, tai nạn, thể thao, sự kiện, khuyến mãi, chuyện nước ngoài không liên quan Việt Nam. Thà ít mà đúng.\n"
          f"Nhóm ngành hợp lệ: {nhom}\n"
          'Trả JSON {"giu":[{"i":số thứ tự,"nganh":["tên nhóm ngành chịu tác động, viết thường"],"muc_do":"tích cực|tiêu cực|trung tính"}]}\n'
          + "\n".join(f"{i}. {v['tieu_de']}" for i, v in enumerate(ds)))
    j = ai(pr, 3000)
    if not j or not isinstance(j.get("giu"), list):
        return ds
    out = []
    for x in j["giu"]:
        try:
            v = dict(ds[int(x["i"])])
        except Exception:
            continue
        if isinstance(x.get("nganh"), list) and x["nganh"]:
            v["nganh"] = [str(n).lower() for n in x["nganh"]][:4]
        if x.get("muc_do") in ("tích cực", "tiêu cực", "trung tính"):
            v["muc_do"] = x["muc_do"]
        out.append(v)
    log(f"Gemini duyệt tin vĩ mô: giữ {len(out)}/{len(ds)}")
    return out or ds


def lay_vi_mo():
    moc = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=10)
    out, da = [], set()
    def mot(url):
        raw = http(url, ref=None, timeout=15, lan=1)
        if not raw:
            return url, []
        try:
            return url, list(ET.fromstring(raw).iter("item"))
        except Exception:
            return url, []
    with ThreadPoolExecutor(6) as ex:
        kq = list(ex.map(mot, RSS))
    for url, items in kq:
        nguon = url.split("/")[2].replace("www.", "")
        for it in items:
            t, mo, link, ng, _ = _doc_item(it)
            if not t or t in da or (ng and ng < moc):
                continue
            da.add(t)
            ngay = ng.astimezone(GIO_VN) if ng else None
            BAO.append({"tieu_de": t, "tom_tat": mo[:300], "link": link, "nguon": nguon,
                        "ngay": ngay.strftime("%d/%m/%Y") if ngay else ""})
            nganh, tac = gan_nganh_tin(t + " " + mo)
            co_ma = any(re.search(rf"(?<![A-Z0-9]){x}(?![A-Z0-9])", t) for x in TAT_CA_MA) if TAT_CA_MA else False
            if not la_vi_mo(t, co_ma):
                continue                     # không phải tin vĩ mô (tin riêng doanh nghiệp, xã hội, giật tít…)
            out.append({"tieu_de": t, "tom_tat": mo[:250], "link": link,
                        "ngay": ngay.strftime("%d/%m") if ngay else "", "_ng": ngay.timestamp() if ngay else 0,
                        "nguon": nguon, "nganh": nganh,
                        "tac_dong": "", "muc_do": muc_do(t + " " + mo)})
    out.sort(key=lambda x: -x.pop("_ng"))
    out = bo_trung_vm(out)
    log(f"Tin các báo: {len(BAO)} tin, {len(out)} tin liên quan thị trường")
    return loc_vi_mo_ai(out[:80])[:60]


TONG_HOP = re.compile(r"cổ phiếu (cần|nên|đáng) (quan tâm|chú ý|mua)|cổ phiếu tâm điểm|nhận định thị trường|góc nhìn|khuyến nghị (mua|bán)|"
                      r"điểm tin|top \d+|lướt sóng|nhịp đập|phiên (sáng|chiều)|chứng khoán (sáng|chiều|tuần)|vn-?index|thị trường chứng khoán|"
                      r"\d+ cổ phiếu|loạt cổ phiếu|nhóm cổ phiếu|dòng tiền (tuần|phiên)|cổ phiếu (ngân hàng|chứng khoán|bất động sản) ", re.I)


def loc_tin(ma, ten, tin, tat_ca):
    """Bỏ bài tổng hợp nhắc nhiều mã; ưu tiên tin có mã/tên công ty ở đầu tiêu đề."""
    ten_ngan = re.sub(r"^(Tập đoàn|Tổng công ty|Công ty|CTCP|Ngân hàng|Chứng khoán)\s+", "", ten or "").split("(")[0].strip().lower()
    khop = re.compile(rf"(?<![A-Z0-9]){ma}(?![A-Z0-9])")
    out = []
    for t in tin:
        td = t.get("tieu_de", "")
        cac_ma = {x for x in re.findall(r"(?<![A-Z0-9])[A-Z]{3}(?![A-Z0-9])", td) if x in tat_ca}
        if len(cac_ma) >= 3 or (TONG_HOP.search(td) and not td.strip().startswith(ma)):
            continue
        diem = 0
        m0 = khop.search(td)
        if m0 and m0.start() < 30:
            diem += 2
        elif m0:
            diem += 1
        if ten_ngan and len(ten_ngan) >= 3 and ten_ngan in td.lower():
            diem += 2
        if not m0 and not (ten_ngan and ten_ngan in td.lower()) and not (t.get("tom_tat") and khop.search(t["tom_tat"])):
            if not t.get("_vci"):
                continue
        out.append((diem, t))
    def ngay(t):
        try:
            return dt.datetime.strptime(t.get("ngay", ""), "%d/%m/%Y").timestamp()
        except Exception:
            return 0
    out.sort(key=lambda x: (min(x[0], 2), ngay(x[1])), reverse=True)
    return [t for _, t in out]


def tin_bao_ma(ma):
    """Dò kho tin các báo: tin nào nhắc tới mã (tiêu đề hoặc sapo)."""
    khop = re.compile(rf"(?<![A-Z0-9]){ma}(?![A-Z0-9])")
    return [dict(t) for t in BAO if khop.search(t["tieu_de"]) or khop.search(t["tom_tat"])][:10]


def tom_tat_vi_mo(vm):
    """Tóm tắt tuần dạng gạch đầu dòng. Dòng bắt đầu '■' là tiêu đề nhóm, '•' là ý.
    Còn lượt Gemini thì Gemini viết, hết lượt thì Python tự gom."""
    if KHOA and con_ai():
        j = ai("Chuyên gia vĩ mô & chứng khoán Việt Nam. Từ các tin tuần này, viết tóm tắt để nói trên livestream, "
               "GẠCH ĐẦU DÒNG, mỗi ý 1 câu ngắn dưới 25 chữ, lời dễ hiểu, có số liệu nếu tin có, không bịa số.\n"
               "Trả JSON: {\"diem_chinh\":[\"3-4 ý: lãi suất, tỷ giá, dòng tiền, chính sách nổi bật nhất tuần\"],"
               "\"nganh_loi\":[\"2-3 ý: ngành nào hưởng lợi và vì sao\"],\"nganh_hai\":[\"2-3 ý: ngành nào bất lợi và vì sao\"],"
               "\"theo_doi\":[\"2-3 sự kiện cần theo dõi tuần tới\"]}\n"
               + "\n".join("- " + v["tieu_de"] for v in vm[:35]), 1800)
        if j and any(j.get(k) for k in ("diem_chinh", "nganh_loi", "nganh_hai", "theo_doi")):
            out = []
            for k, ten in (("diem_chinh", "Điểm chính tuần"), ("nganh_loi", "Ngành hưởng lợi"), ("nganh_hai", "Ngành bất lợi"), ("theo_doi", "Cần theo dõi")):
                if isinstance(j.get(k), list) and j[k]:
                    out.append("■ " + ten)
                    out += ["• " + str(x).lstrip("•- ").strip() for x in j[k]]
            return "\n".join(out)
    VI_MO_TU = re.compile(r"lãi suất|tỷ giá|USD/VND|Fed|NHNN|tín dụng|CPI|lạm phát|GDP|giải ngân|đầu tư công|xuất khẩu|nhập khẩu|FDI|"
                          r"thuế|ngân sách|trái phiếu|thanh khoản|dòng vốn|khối ngoại|nâng hạng|giá dầu|giá điện|quy hoạch|nghị định|nghị quyết", re.I)
    chinh = [v for v in vm if VI_MO_TU.search(v["tieu_de"])] or vm
    tot = [v for v in chinh if v.get("muc_do") == "tích cực"][:3]
    xau = [v for v in chinh if v.get("muc_do") == "tiêu cực"][:3]
    dem = {}
    for v in vm:
        for n in v.get("nganh", []):
            dem[n] = dem.get(n, 0) + 1
    nong = ", ".join(n for n, _ in sorted(dem.items(), key=lambda x: -x[1])[:4])
    ngan = lambda t, n=110: t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"
    out = ["■ Điểm chính tuần",
           f"• {len(vm)} tin vĩ mô – ngành được nhắc nhiều nhất: {nong}",
           f"• Tâm lý tin: {sum(1 for v in vm if v.get('muc_do') == 'tích cực')} tích cực, "
           f"{sum(1 for v in vm if v.get('muc_do') == 'tiêu cực')} tiêu cực"]
    if tot:
        out.append("■ Tin tốt")
        out += [f"• {ngan(v['tieu_de'], 140)}" for v in tot]
    if xau:
        out.append("■ Tin cần lưu ý")
        out += [f"• {ngan(v['tieu_de'], 140)}" for v in xau]
    return "\n".join(out)


# ---------------------------------------------------------------- GEMINI (tùy chọn)
def khoa_gemini():
    ks = os.getenv("GEMINI_API_KEY", "").replace(",", " ").split()
    f = GOC / "khoa_gemini.txt"
    if f.exists():
        ks += f.read_text(encoding="utf-8").split()
    f2 = GOC / "khoa_gemini.dat"           # khóa mã hóa nhẹ (để chạy trên GitHub khi không dùng Secrets)
    if f2.exists() and not [k for k in ks if k.strip()]:
        try:
            import base64
            ks += base64.b64decode(f2.read_text().strip()[::-1]).decode()[::-1].replace(",", " ").split()
        except Exception:
            pass
    return [k.strip() for k in ks if k.strip()]


KHOA = []
_HET = set()


AI_HAN = [0.0]         # hạn chót cho phần Gemini (để GitHub không bị ngắt giữa chừng)
AI_LOI = {}            # chẩn đoán lỗi Gemini: mã lỗi -> số lần + mẫu thông báo
_MODEL = {}


def ds_model(k):
    """Hỏi Google các model khóa này dùng được, ưu tiên flash mới nhất, rồi flash-lite."""
    if k in _MODEL:
        return _MODEL[k]
    ds = []
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": k})
        with urllib.request.urlopen(req, timeout=30, context=_CTX) as r:
            j = json.loads(r.read().decode())
        for x in j.get("models", []):
            ten = x.get("name", "").split("/")[-1]
            if "generateContent" not in x.get("supportedGenerationMethods", []):
                continue
            if not re.match(r"gemini-\d", ten) or re.search(r"image|tts|live|audio|embed|vision|thinking-exp|exp-\d|preview-tts", ten):
                continue
            ds.append(ten)
    except urllib.error.HTTPError as e:
        bao_loi(e, "listModels")
    except Exception as e:
        AI_LOI["mạng"] = AI_LOI.get("mạng", 0) + 1
    def diem(t):
        v = re.findall(r"gemini-(\d+(?:\.\d+)?)", t)
        so = float(v[0]) if v else 0
        return (("flash" in t and "lite" not in t) * 2 + ("lite" in t) * 1 + ("pro" in t) * 0.5, so, "preview" not in t and "exp" not in t)
    ds = sorted(set(ds), key=diem, reverse=True)
    flash = [t for t in ds if "flash" in t and "lite" not in t][:2]
    lite = [t for t in ds if "lite" in t][:1]
    _MODEL[k] = (flash + lite) or ["gemini-2.5-flash", "gemini-2.5-flash-lite"]
    return _MODEL[k]


def bao_loi(e, noi=""):
    try:
        msg = e.read().decode()[:160]
    except Exception:
        msg = ""
    key = f"{getattr(e, 'code', '?')}"
    x = AI_LOI.setdefault(key, {"so": 0, "mau": f"{noi}: {msg}"})
    x["so"] += 1


def het_gio():
    return AI_HAN[0] and time.time() > AI_HAN[0]


def con_ai():
    if het_gio():
        return False
    return any((k, md) not in _HET for k in KHOA for md in ds_model(k))


def cache_cu(ma, loai, so_ngay=7):
    """Bài AI cũ (≤7 ngày) – dùng khi hôm nay khóa Gemini hết lượt."""
    f = CACHE / f"{ma}_{loai}.json"
    if f.exists() and time.time() - f.stat().st_mtime < so_ngay * 86400:
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def ai(prompt, max_tok=1500):
    for k in KHOA:
        for model in ds_model(k):
            if (k, model) in _HET:
                continue
            body = {"contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"maxOutputTokens": max_tok, "temperature": 0.4, "responseMimeType": "application/json"}}
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                data=json.dumps(body).encode(), headers={"x-goog-api-key": k, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=90, context=_CTX) as r:
                    j = json.loads(r.read().decode())
                txt = "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])
                return json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
            except urllib.error.HTTPError as e:
                bao_loi(e, f"ai {model}")
                if e.code == 429:
                    if not het_gio():
                        time.sleep(15)
                        try:
                            with urllib.request.urlopen(req, timeout=90, context=_CTX) as r:
                                j = json.loads(r.read().decode())
                            txt = "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])
                            return json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
                        except Exception:
                            pass
                    _HET.add((k, model))
                elif e.code in (401, 403):
                    _HET.update({(k, md) for md in ds_model(k)})
                elif e.code in (400, 404):
                    _HET.add((k, model))
            except Exception:
                pass
    return None


_HET_TIM = set()


def ai_tim(prompt, max_tok=3000):
    """Gemini + Google Search: tự tìm tin mới trên mạng rồi phân tích. Trả (json, [nguồn])."""
    for k in KHOA:
        for model in ds_model(k):
            if (k, model) in _HET_TIM or (k, model) in _HET:
                continue
            body = {"contents": [{"parts": [{"text": prompt}]}], "tools": [{"google_search": {}}],
                    "generationConfig": {"maxOutputTokens": max_tok, "temperature": 0.3}}
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                data=json.dumps(body).encode(), headers={"x-goog-api-key": k, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=120, context=_CTX) as r:
                    j = json.loads(r.read().decode())
                c = j["candidates"][0]
                txt = "".join(p.get("text", "") for p in c["content"]["parts"])
                nguon = [{"uri": g["web"].get("uri", ""), "title": g["web"].get("title", "")}
                         for g in (c.get("groundingMetadata") or {}).get("groundingChunks", []) if g.get("web")]
                return json.loads(txt[txt.index("{"): txt.rindex("}") + 1]), nguon
            except urllib.error.HTTPError as e:
                bao_loi(e, f"tìm {model}")
                if e.code == 429:
                    _HET_TIM.add((k, model))
                elif e.code in (401, 403):
                    _HET.update({(k, md) for md in ds_model(k)})
                elif e.code in (400, 404):
                    _HET_TIM.add((k, model))      # model/khóa không hỗ trợ Google Search
            except Exception:
                pass
    return None, []


def con_tim():
    if het_gio():
        return False
    return any((k, md) not in _HET_TIM and (k, md) not in _HET for k in KHOA for md in ds_model(k))


# ---------- Python tự nhận xét tin (dùng khi Gemini hết lượt)
LUAT_TIN = [
    (r"lãi kỷ lục|lợi nhuận (tăng|kỷ lục)|lãi (tăng|lớn|gấp)|vượt kế hoạch|doanh thu (tăng|kỷ lục)", "tích cực", "Kết quả kinh doanh tốt – nền tảng hỗ trợ giá, xem lợi nhuận có bền không (cốt lõi hay đột biến)."),
    (r"lỗ|lợi nhuận giảm|lãi giảm|doanh thu giảm|sụt giảm|không đạt kế hoạch", "tiêu cực", "Kết quả kinh doanh xấu đi – áp lực lên giá, cần xem nguyên nhân tạm thời hay kéo dài."),
    (r"trúng thầu|ký hợp đồng|hợp đồng (lớn|mới)|khởi công|đơn hàng", "tích cực", "Thêm việc, thêm hợp đồng – doanh thu các quý tới có cơ sở tăng."),
    (r"cổ tức|chia thưởng|trả cổ tức", "tích cực", "Có cổ tức – hút dòng tiền trước ngày chốt quyền, giá thường điều chỉnh sau ngày giao dịch không hưởng quyền."),
    (r"phát hành|tăng vốn|chào bán|ESOP|chuyển đổi trái phiếu", "trung tính", "Tăng vốn – có tiền mở rộng nhưng pha loãng EPS, xem giá phát hành so giá thị trường."),
    (r"khối ngoại (mua|gom)|mua ròng", "tích cực", "Dòng tiền lớn đang mua vào – hỗ trợ giá ngắn hạn."),
    (r"khối ngoại bán|bán ròng|xả", "tiêu cực", "Dòng tiền lớn đang bán ra – áp lực cung ngắn hạn."),
    (r"thoái vốn|bán vốn|đấu giá cổ phần", "trung tính", "Thay đổi cổ đông – có thể kéo nhà đầu tư chiến lược, nhưng cũng tạo nguồn cung cổ phiếu."),
    (r"mua lại cổ phiếu|cổ phiếu quỹ|lãnh đạo (mua|đăng ký mua)|cổ đông lớn mua", "tích cực", "Người trong cuộc mua vào – tín hiệu tự tin về giá trị doanh nghiệp."),
    (r"(lãnh đạo|cổ đông lớn|người nhà).*(bán|đăng ký bán)|bán giải chấp", "tiêu cực", "Người trong cuộc hoặc cổ đông lớn bán ra – tạo cung và tâm lý e ngại."),
    (r"khởi tố|bắt|điều tra|xử phạt|vi phạm|thanh tra", "tiêu cực", "Rủi ro pháp lý – ảnh hưởng tâm lý mạnh, cần theo dõi mức độ liên quan tới hoạt động kinh doanh."),
    (r"hạn chế giao dịch|cảnh báo|kiểm soát|hủy niêm yết|đình chỉ", "tiêu cực", "Bị đưa vào diện cảnh báo/hạn chế – không được margin, thanh khoản giảm."),
    (r"thoát (diện|khỏi)|ra khỏi diện|được (giao dịch|margin) trở lại", "tích cực", "Thoát diện hạn chế – được margin trở lại, dòng tiền quay lại."),
    (r"tím trần|tăng trần|bứt phá|tăng mạnh|đỉnh", "tích cực", "Giá đang mạnh – xem vol có xác nhận không, tránh mua đuổi khi đã tăng nóng."),
    (r"giảm sàn|lao dốc|giảm mạnh|đáy", "tiêu cực", "Giá đang yếu – chờ tín hiệu cầu bắt đáy rõ ràng."),
    (r"định giá (thấp|rẻ|hấp dẫn)|bắt đáy|chiết khấu", "tích cực", "Được đánh giá rẻ – hấp dẫn dòng tiền giá trị nếu lợi nhuận không xấu đi."),
    (r"nâng hạng|ETF|vào rổ", "tích cực", "Liên quan rổ chỉ số/ETF – có dòng tiền thụ động mua vào."),
]


def nhan_xet_tin(t):
    td = (t.get("tieu_de", "") + " " + t.get("tom_tat", "")).lower()
    for mau, md, cau in LUAT_TIN:
        if re.search(mau, td):
            return md, cau
    return muc_do(td), ""


def tom_tat_tin_python(ma, tins):
    if not tins:
        return ""
    a = sum(1 for t in tins if t.get("muc_do") == "tích cực")
    b = sum(1 for t in tins if t.get("muc_do") == "tiêu cực")
    xu = "tâm lý nghiêng tích cực" if a > b else "tâm lý nghiêng tiêu cực" if b > a else "tin trái chiều"
    nong = tins[0]
    return (f"{len(tins)} tin gần đây về {ma}: {a} tích cực, {b} tiêu cực → {xu}. "
            f"Tin mới nhất ({nong.get('ngay', '')}): “{nong['tieu_de']}”" + (f" – {nong['tac_dong']}" if nong.get("tac_dong") else ""))


# ---------------------------------------------------------------- GHÉP DỮ LIỆU
def quet_ma(m):
    ma = m["ma"]
    g = lay_gia(ma)
    q = lay_kqkd(ma)
    cs = lay_chi_so(ma)
    tin, sk = lay_tin(ma)
    kn, td = lay_dong_tien(ma)
    return ma, g, q, cs, tin, sk, kn, td


def lam_giau(m, g, q, cs, tin, sk, vm_nhom):
    m["gia_dl"], m["kqkd"], m["chi_so"], m["tin_tuc"], m["su_kien"] = g, q, cs, tin, sk
    pt, cc = m["pt"], m["cau_chuyen"]
    if q:
        x = q[-1]
        f = lambda v: f"{v or 0:,.0f}".replace(",", ".")
        cc["kqkd"] = f"{x['ky']}: DT {f(x['dt'])} tỷ ({(x['gdt'] or 0):+.0f}%), LN {f(x['ln'])} tỷ ({(x['gln'] or 0):+.0f}%)"
    # tin doanh nghiệp + đánh giá tác động
    def _ng(t):
        try:
            return dt.datetime.strptime(t.get("ngay", ""), "%d/%m/%Y")
        except Exception:
            return dt.datetime(1970, 1, 1)
    moc = dt.datetime.now() - dt.timedelta(days=90)
    tin = sorted([t for t in tin if _ng(t) >= moc or _ng(t).year == 1970], key=_ng, reverse=True)
    m["tin_tuc"] = tin
    tin_pt = []
    for t in tin[:8]:
        md, cau = nhan_xet_tin(t)
        tin_pt.append({**t, "muc_do": md, "tac_dong": cau})
    if tin_pt:
        pt["tom_tat_tin"] = tom_tat_tin_python(m["ma"], tin_pt)
        pt["nguon_tin"] = "Python tự nhận xét"
    da = {t["tieu_de"] for t in tin_pt}
    pt["tin_tuc_pt"] = tin_pt + [v for v in vm_nhom if v["tieu_de"] not in da][:3]
    # điểm lưu ý từ số liệu
    luu = list(pt.get("luu_y") or [])
    if g.get("gia") and g.get("dinh"):
        cach = (g["gia"] / g["dinh"] - 1) * 100
        luu.append("Giá sát đỉnh 6 tháng – theo dõi vượt đỉnh có vol" if cach > -3 else f"Giá cách đỉnh 6 tháng {cach:.0f}%")
    if g.get("ma50"):
        luu.append(f"MA50 quanh {g['ma50']:,.2f} – " + ("giá đang trên MA50" if g["gia"] > g["ma50"] else "giá đang dưới MA50"))
    for s in sk[:2]:
        luu.append(f"Sự kiện: {s['ngay']} {s['noi_dung'][:90]}")
    pt["luu_y"] = luu
    # phân tích chung
    p = []
    if q and q[-1]["gln"] is not None:
        p.append(f"KQKD {q[-1]['ky']}: lợi nhuận {q[-1]['gln']:+.0f}% so cùng kỳ.")
    if g.get("t4") is not None:
        p.append(f"Giá 1 tháng {g['t4']:+.1f}%, 3 tháng {(g.get('t12') or 0):+.1f}%.")
    if cs.get("pe"):
        p.append(f"P/E {cs['pe']:.1f}, P/B {(cs.get('pb') or 0):.1f}, ROE {(cs.get('roe') or 0):.1f}%.")
    pt["phan_tich"] = " ".join(p) + (" " + pt["phan_tich"] if pt.get("phan_tich") else "")
    pt["nguon_pt"] = "số liệu + nội dung nền"
    # dòng tiền của mã
    if g.get("gt5") and g.get("gt_truoc"):
        r = (g["gt5"] / g["gt_truoc"] - 1) * 100
        cc["dong_tien"] = f"GTGD tuần {r:+.0f}% so 4 tuần trước" + (
            " → tiền vào mạnh" if r > 50 and (g.get("t1") or 0) > 0 else " → có lực bán/xả" if r > 50 else
            " → tiền rút, cạn thanh khoản" if r < -40 else "")
    kn, td = m.get("khoi_ngoai") or {}, m.get("tu_doanh") or {}
    them = []
    if kn.get("r5") is not None:
        them.append(f"Khối ngoại 5 phiên {kn['r5']:+,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") + " tỷ")
    if td.get("r5") is not None:
        them.append(f"Tự doanh 5 phiên {td['r5']:+,.1f}".replace(",", "X").replace(".", ",").replace("X", ".") + " tỷ")
    if them:
        cc["dong_tien"] = "; ".join(([cc["dong_tien"]] if cc.get("dong_tien") else []) + them)


def nhin_nhanh(m):
    """Tóm tắt máy tính tự chấm: định giá, xu hướng, nợ vay (không cần AI)."""
    out = {}
    dg, g, cs = m.get("dinh_gia") or {}, m.get("gia_dl") or {}, m.get("chi_so") or {}
    bank = m.get("nhom") in ("NGÂN HÀNG", "CHỨNG KHOÁN")
    for loai in (("pb", "pe") if bank or m.get("nhom") == "BẤT ĐỘNG SẢN" else ("pe", "pb")):
        tk = (dg.get(loai + "_tk") or {}).get("3") or (dg.get(loai + "_tk") or {}).get("1")
        if dg.get(loai) and tk and tk.get("tb"):
            lech = (dg[loai] / tk["tb"] - 1) * 100
            z = (dg[loai] - tk["tb"]) / (tk["sd"] or 1)
            muc = "Rẻ" if z <= -1 else "Hơi rẻ" if z < -0.3 else "Đắt" if z >= 1 else "Hơi đắt" if z > 0.3 else "Hợp lý"
            out["dinh_gia"] = {"muc": muc, "loai": loai.upper().replace("PE", "P/E").replace("PB", "P/B"),
                               "cur": round(dg[loai], 2), "tb": tk["tb"], "lech": round(lech, 1)}
            break
    gia, ma50, t12, rs = g.get("gia"), g.get("ma50"), g.get("t12"), g.get("rs")
    if gia and ma50:
        muc = "Tăng" if (gia > ma50 and (t12 or 0) > 0 and (rs or 50) >= 50) else "Giảm" if (gia < ma50 and (t12 or 0) < 0) else "Đi ngang"
        cach_dinh = (gia / g["dinh"] - 1) * 100 if g.get("dinh") else None
        out["xu_huong"] = {"muc": muc, "tren_ma50": gia > ma50, "t12": t12, "rs": rs,
                           "cach_dinh": round(cach_dinh, 1) if cach_dinh is not None else None}
    nv = cs.get("no_von")
    if bank:
        out["no_vay"] = {"muc": "Đặc thù", "txt": "Ngân hàng/CTCK dùng đòn bẩy là bản chất – xem chất lượng tài sản, nợ xấu, margin."}
    elif nv is not None:
        muc = "Thấp" if nv < 0.5 else "Vừa" if nv < 1 else "Khá cao" if nv < 2 else "Cao"
        out["no_vay"] = {"muc": muc, "so": round(nv, 2), "txt": f"Nợ/VCSH {nv:.2f} lần".replace(".", ",")}
    return out


def _slug(t):
    import unicodedata
    t = unicodedata.normalize("NFD", t.replace("Đ", "D").replace("đ", "d"))
    return re.sub(r"[^A-Za-z0-9]+", "_", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip("_")


def _vmn_python(nhom, ds_ma, bc, tin, tl, kk):
    """Không có AI: tự ghép tóm tắt ngành từ báo cáo CTCK, tin báo, giá và dòng tiền."""
    cau, tl, kk = [], list(tl), list(kk)
    if bc:
        ten = list(dict.fromkeys(b.get("ctck", "") for b in bc if b.get("ctck")))[:4]
        kn = [loai_kn({"rec": b.get("kn", "")}) for b in bc]
        dem = {"mua": kn.count("mua"), "giu": kn.count("giữ"), "ban": kn.count("bán")}
        cau.append(f"{len(bc)} báo cáo ngành gần đây của {', '.join(ten)}"
                   + (f" ({dem['mua']} tích cực, {dem['giu']} trung lập, {dem['ban']} tiêu cực)" if sum(dem.values()) else "")
                   + f"; mới nhất {bc[0].get('ctck','')} {bc[0].get('ngay','')}: {bc[0].get('tieu_de','')[:150]}.")
    if tin:
        tot = [t for t in tin if t.get("muc_do") == "tích cực"]
        xau = [t for t in tin if t.get("muc_do") == "tiêu cực"]
        cau.append(f"Tin báo 10 ngày: {len(tin)} tin liên quan, {len(tot)} tích cực, {len(xau)} tiêu cực"
                   + (" → tâm lý nghiêng tích cực." if len(tot) > len(xau) else " → tâm lý thận trọng." if len(xau) > len(tot) else "."))
    g = [m.get("gia_dl") or {} for m in ds_ma]
    t1 = [x["t1"] for x in g if x.get("t1") is not None]
    t4 = [x["t4"] for x in g if x.get("t4") is not None]
    if t1:
        vn = lambda v: f"{v:+.1f}".replace(".", ",")
        cau.append(f"Giá nhóm: 1 tuần TB {vn(st.mean(t1))}% ({sum(v > 0 for v in t1)}/{len(t1)} mã tăng)"
                   + (f", 1 tháng TB {vn(st.mean(t4))}%" if t4 else "") + ".")
    kn5 = [((m.get("khoi_ngoai") or {}).get("r5"), m["ma"]) for m in ds_ma]
    kn5 = [x for x in kn5 if x[0] is not None]
    if kn5:
        tong = sum(v for v, _ in kn5)
        cau.append(f"Khối ngoại 5 phiên {'mua' if tong >= 0 else 'bán'} ròng {abs(tong):,.0f} tỷ cả nhóm.".replace(",", "."))
    manh = sorted([(x.get("t4"), m["ma"]) for m, x in zip(ds_ma, g) if x.get("t4") is not None], reverse=True)
    rs = sorted([(x.get("rs"), m["ma"]) for m, x in zip(ds_ma, g) if x.get("rs") is not None], reverse=True)
    tdm = []
    if manh:
        tdm.append("Mạnh nhất 1 tháng: " + ", ".join(f"{ma} {v:+.0f}%" for v, ma in manh[:3]))
        if len(manh) > 3:
            tdm.append("yếu nhất: " + ", ".join(f"{ma} {v:+.0f}%" for v, ma in manh[-2:]))
    if rs:
        tdm.append("RS cao nhất: " + ", ".join(f"{ma} ({v})" for v, ma in rs[:3]))
    if kn5:
        kn5.sort(reverse=True)
        if kn5[0][0] > 0:
            tdm.append(f"khối ngoại gom mạnh nhất: {kn5[0][1]} ({kn5[0][0]:+.0f} tỷ)")
    return " ".join(cau), tl, kk, "; ".join(tdm) + ("." if tdm else "")


VM_KHOA = ("lãi suất", "tỷ giá", "lạm phát", "cpi", "gdp", "tăng trưởng", "tín dụng", "fed", "usd", "đô la", "xuất khẩu",
           "nhập khẩu", "thuế", "fdi", "đầu tư công", "nâng hạng", "ftse", "khối ngoại", "ngân hàng nhà nước", "nhnn",
           "chính sách", "nghị quyết", "giá dầu", "giá vàng", "trái phiếu", "thanh khoản", "kinh tế", "pmi", "bán lẻ")


def vm_chung(d, n=10):
    """Tin vĩ mô chung (lãi suất, tỷ giá, tăng trưởng, chính sách…) – dùng cho mọi mã, mọi ngành."""
    ds = [v for v in d.get("vi_mo", []) if any(k in (v.get("tieu_de", "") + " " + v.get("tom_tat", "")).lower() for k in VM_KHOA)]
    return ds[:n]


VM_YEU_CAU = ("lãi suất (huy động, cho vay, điều hành NHNN, FED), tỷ giá USD/VND, tăng trưởng tín dụng, GDP – mục tiêu tăng trưởng, "
              "lạm phát, đầu tư công, xuất khẩu – thuế Mỹ, giá hàng hóa (dầu, thép, phân bón…), dòng vốn ngoại – nâng hạng thị trường, chính sách ngành")


def vi_mo_nganh(d):
    """Vĩ mô từng nhóm ngành: ưu tiên báo cáo ngành CTCK, rồi tin các báo. Còn lượt AI thì AI viết, hết thì Python tự ghép."""
    out = {}
    for nhom in dict.fromkeys(m["nhom"] for m in d["ma"]):
        tl, kk, cs = NEN.CTX.get(nhom, ([], [], ""))
        ds_ma = [m for m in d["ma"] if m["nhom"] == nhom]
        bc = (d.get("ctck_nganh") or {}).get(nhom, [])
        tin = [v for v in d.get("vi_mo", []) if any(k in nhom.lower() for k in v.get("nganh", []))]
        tom, tl2, kk2, tdm = _vmn_python(nhom, ds_ma, bc, tin, tl, kk)
        o = {"thuan_loi": tl2, "kho_khan": kk2, "chinh_sach": cs, "tom_tat": tom, "tac_dong_ma": tdm,
             "so_lieu": tom, "nguon": "Python tổng hợp từ báo cáo CTCK, tin báo, giá & dòng tiền"}
        khoa = ["bc:" + _khoa_tin({"tieu_de": f"{b.get('ngay','')}{b.get('ctck','')}{b.get('tieu_de','')}"}) for b in bc[:10]] + [_khoa_tin(t) for t in tin[:12]]
        c = doc_ai_luu(_slug(nhom), "vmn") if KHOA else None
        if c and c.get("_v") != 2:
            c = None
        if c and not con_dung_duoc(c, _slug(nhom), "vmn", khoa):   # có tin/báo cáo ngành mới → viết lại
            c = None
        if KHOA and not c and (bc or tin) and con_ai():
            ma = ", ".join(m["ma"] for m in ds_ma)
            pr = f"""Bạn là chuyên viên phân tích ngành ở công ty chứng khoán Việt Nam. Viết tiếng Việt dễ hiểu, cụ thể, chỉ dùng dữ liệu dưới đây,
không bịa số, không khuyến nghị mua bán. Nhóm ngành: {nhom}. Các mã: {ma}.
1) Báo cáo ngành của các công ty chứng khoán (nguồn ưu tiên):
""" + "\n".join(f"- {b.get('ngay','')} {b.get('ctck','')}: {b.get('tieu_de','')}" for b in bc[:10]) + """
2) Tin các báo uy tín gần đây:
""" + "\n".join(f"- {t.get('ngay','')} [{t.get('nguon','')}] {t['tieu_de']} – {t.get('tom_tat','')[:160]}" for t in tin[:12]) + """
2b) Tin vĩ mô chung của nền kinh tế:
""" + "\n".join(f"- {t.get('ngay','')} {t['tieu_de']} – {t.get('tom_tat','')[:140]}" for t in vm_chung(d)) + f"""
3) Số liệu nhóm: {tom} {tdm}
4) Luận điểm cốt lõi của ngành (đã có, KHÔNG viết lại, chỉ đối chiếu): {NEN.NGANH_SAU.get(nhom, {}).get('chu_ky', '')}

Trả về đúng JSON:
{{"tom_tat":"4-6 câu: điểm tin & báo cáo CTCK MỚI NHẤT về ngành – có gì mới, CTCK đang nhìn ngành thế nào, tin mới củng cố hay làm yếu luận điểm cốt lõi",
"thuan_loi":["3-4 điểm thuận lợi MỚI từ tin, ít nhất 2 điểm là yếu tố VĨ MÔ (lãi suất, tỷ giá, tín dụng, tăng trưởng, chính sách, giá hàng hóa, dòng vốn ngoại) và nói rõ vì sao có lợi cho ngành"],
"kho_khan":["3-4 điểm khó khăn MỚI từ tin, ít nhất 2 điểm là yếu tố VĨ MÔ và nói rõ vì sao bất lợi cho ngành"],
"chinh_sach":"4-5 câu: bức tranh vĩ mô hiện tại ({VM_YEU_CAU}) – yếu tố nào đang tác động mạnh nhất tới ngành, theo hướng nào",
"tac_dong_ma":"2-3 câu: mã nào trong nhóm hưởng lợi / chịu ảnh hưởng nhiều nhất và vì sao"}}"""
            c = ai(pr, 3000)
            if c:
                c["_v"], c["_tin"] = 2, sorted(set(khoa))
                ghi_cache(_slug(nhom), "vmn", c)
        moi = bool(c)
        if not c and KHOA:
            c = cache_cu(_slug(nhom), "vmn")
            if c and c.get("_v") != 2:
                c = None
        if c:
            for k in ("tom_tat", "chinh_sach", "tac_dong_ma"):
                if c.get(k):
                    o[k] = c[k]
            for k in ("thuan_loi", "kho_khan"):
                if isinstance(c.get(k), list) and c[k]:
                    o[k] = c[k]
            o["nguon"] = "AI Gemini tổng hợp từ báo cáo CTCK & tin báo" + ("" if moi else " (bản gần nhất)")
        out[nhom] = o
    return out


def dau_nen(m):
    """Dấu vân tay nội dung nền của mã: sửa điều kiện/luận điểm thì bài AI cũ bị bỏ."""
    import hashlib
    pt = m["pt"]
    x = json.dumps([pt.get(k) for k in ("kinh_doanh", "vi_the", "huong_loi", "kho_khan_rieng", "dk_tot", "dk_xau")], ensure_ascii=False)
    return "v4" + hashlib.md5(x.encode("utf-8")).hexdigest()[:10]


AI_DEM = {"dung_lai": 0, "viet_moi": 0}
LUU_AI_NGAY = 30      # bài AI giữ tối đa 30 ngày; trong thời gian đó chỉ viết lại khi có tin mới


def _khoa_tin(t):
    return re.sub(r"\W+", "", (t.get("tieu_de") or "").lower())[:60]


def doc_ai_luu(ten, loai):
    """Bài AI đã viết (không tính hạn 20 giờ) – dùng lại nếu chưa có tin mới."""
    f = CACHE / f"{ten}_{loai}.json"
    if not f.exists() or time.time() - f.stat().st_mtime > LUU_AI_NGAY * 86400:
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return None


def con_dung_duoc(c, ten, loai, khoa):
    """True nếu bài AI cũ vẫn dùng được: không có tin/báo cáo/quý mới so với lúc viết.
    Bài cũ chưa ghi danh sách tin (bản trước) thì nhận luôn danh sách hôm nay, khỏi tốn lượt viết lại."""
    if c is None:
        return False
    if "_tin" not in c:
        c["_tin"] = sorted(set(khoa))
        ghi_cache_giu_gio(ten, loai, c)
        return True
    return not (set(khoa) - set(c["_tin"]))


def ghi_cache_giu_gio(ten, loai, d):
    """Ghi lại file cache nhưng giữ nguyên giờ viết bài (để hạn 30 ngày tính từ lúc AI viết)."""
    f = CACHE / f"{ten}_{loai}.json"
    try:
        tg = f.stat()
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        os.utime(f, (tg.st_atime, tg.st_mtime))
    except Exception:
        pass


def khoa_tin_ma(m):
    """Dấu hiệu 'có gì mới' của 1 mã: tiêu đề tin doanh nghiệp, báo cáo CTCK, quý KQKD mới nhất."""
    k = [_khoa_tin(t) for t in (m.get("tin_tuc") or [])[:10] if t.get("tieu_de")]
    k += ["bc:" + _khoa_tin({"tieu_de": f"{b.get('ngay','')}{b.get('ctck','')}{b.get('tieu_de','')}"}) for b in ((m.get("ctck") or {}).get("ds") or [])[:8]]
    if m.get("kqkd"):
        k.append("q:" + str(m["kqkd"][-1].get("ky", "")))
    return k


def ai_ma(m, vm_nhom, vm_c=()):
    dau = dau_nen(m)
    khoa = khoa_tin_ma(m)
    c = doc_ai_luu(m["ma"], "ai2")
    if c and c.get("_dau") != dau:
        c = None
    if con_dung_duoc(c, m["ma"], "ai2", khoa):      # không có tin mới → dùng lại bài cũ, không tốn lượt
        ap_ai(m, c)
        AI_DEM["dung_lai"] += 1
        return
    AI_DEM["viet_moi"] += 1
    pt = m["pt"]
    q = "; ".join(f"{x['ky']}: DT {x['dt']} tỷ ({x['gdt']}%), LN {x['ln']} tỷ ({x['gln']}%)" for x in m["kqkd"])
    tin = "\n".join(f"- {t['ngay']} [{t.get('nguon','')}] {t['tieu_de']}" + (f" – {t['tom_tat'][:160]}" if t.get('tom_tat') else "") for t in m["tin_tuc"][:10])
    bc = "\n".join(f"- {b['ngay']} {b['ctck']}: {b['kn']} giá MT {b['gia_mt']} – {b['tieu_de']}" for b in (m.get("ctck") or {}).get("ds", [])[:8])
    vm = "\n".join("- " + v["tieu_de"] for v in vm_nhom[:8])
    da_vm = {v["tieu_de"] for v in vm_nhom[:8]}
    vmc = "\n".join("- " + v["tieu_de"] + (f" – {v['tom_tat'][:120]}" if v.get("tom_tat") else "") for v in vm_c if v["tieu_de"] not in da_vm)
    pr = f"""Bạn là chuyên viên phân tích cổ phiếu Việt Nam. Nhiệm vụ: PHÂN TÍCH TIN MỚI của mã {m['ma']} – {m['ten']} (nhóm {m['nhom']}).
Viết tiếng Việt dễ hiểu, cụ thể, chỉ dùng dữ liệu dưới đây, không bịa số, không khuyến nghị mua bán.
Kinh doanh chính: {pt.get('kinh_doanh','')}
Luận điểm cốt lõi đã có (KHÔNG viết lại, chỉ dùng để đối chiếu tin): vị thế: {pt.get('vi_the','')}; hưởng lợi: {pt.get('huong_loi')}; khó khăn: {pt.get('kho_khan_rieng')}
KQKD các quý gần nhất (% so cùng kỳ): {q[-400:] if q else 'chưa có'}
Điều kiện thuận lợi: {pt.get('dk_tot') or NEN.DK_NGANH.get(m['nhom'], ([], []))[0]}
Điều kiện khó khăn: {pt.get('dk_xau') or NEN.DK_NGANH.get(m['nhom'], ([], []))[1]}
Máy tự chấm (định giá, xu hướng, nợ vay): {json.dumps(m.get('nhin_nhanh') or {}, ensure_ascii=False)}
Tin doanh nghiệp mới nhất:
{tin or '(không có)'}
Báo cáo công ty chứng khoán gần đây:
{bc or '(không có)'}
Tin vĩ mô / ngành liên quan:
{vm or '(không có)'}
Tin vĩ mô chung của nền kinh tế:
{vmc or '(không có)'}

Trả về đúng JSON:
{{"tom_tat_tin":"4-6 câu: tuần này có tin gì đáng chú ý về mã và ngành, tin nào nóng nhất; nói thêm bối cảnh vĩ mô hiện tại đang hỗ trợ hay gây áp lực cho mã; tác động chung là tích cực hay tiêu cực",
"nguyen_nhan":{{"doanh_nghiep":"3-4 câu: CÂU CHUYỆN RIÊNG của {m['ma']} lúc này – doanh nghiệp đang làm gì nổi bật (dự án, sản phẩm, hợp đồng, mở rộng, tái cơ cấu, cổ đông lớn, cổ tức, pháp lý), điều gì đang tốt lên hoặc xấu đi và vì sao",
"kinh_doanh":"1-2 câu: VÌ SAO lợi nhuận quý gần nhất tăng/giảm (doanh thu, giá bán, biên gộp, chi phí lãi vay, dự phòng, bàn giao dự án, khoản bất thường…)",
"nganh":"1-2 câu: ngành của mã đang ở giai đoạn nào lúc này (cung cầu, giá sản phẩm, chính sách ngành) và tác động cụ thể tới {m['ma']}",
"vi_mo":"1-2 câu: bối cảnh vĩ mô hiện tại (lãi suất, tỷ giá, tín dụng, tăng trưởng, đầu tư công, thuế Mỹ, giá hàng hóa, dòng vốn ngoại) đang hỗ trợ hay gây áp lực cho {m['ma']} và vì sao",
"ket_luan":"thuận lợi|khó khăn|giằng co",
"ly_do":"1 câu: kết luận dựa trên câu chuyện doanh nghiệp + ngành + vĩ mô, KHÔNG dựa vào giá cổ phiếu hay chỉ báo kỹ thuật"}},
"vi_mo_ma":[{{"yeu_to":"tên yếu tố vĩ mô ngắn gọn","huong":"tích cực|tiêu cực|trung tính","tac_dong":"1-2 câu: yếu tố này đang diễn biến ra sao và tác động cụ thể tới doanh thu, lợi nhuận, chi phí vốn hoặc định giá của {m['ma']}"}}],
"tac_dong_tin":[{{"tieu_de":"giữ nguyên tiêu đề (tối đa 6 tin nóng nhất)","muc_do":"tích cực|tiêu cực|trung tính","tac_dong":"1-2 câu: tác động tới lợi nhuận, dòng tiền, giá cổ phiếu"}}],
"cung_co":"1-2 câu: tin mới củng cố hay làm yếu luận điểm hưởng lợi/khó khăn ở trên",
"nhan_dinh_ctck":"2-3 câu tóm tắt các CTCK đang nhìn doanh nghiệp thế nào (bỏ trống nếu không có báo cáo)",
"can_chu_y":["2-3 điều cần chú ý ngay từ tin mới: sự kiện sắp tới, mốc giá, rủi ro"],
"dk_danh_dau":[{{"dk":"chép NGUYÊN VĂN từng điều kiện thuận lợi/khó khăn ở trên","trang_thai":"đang xảy ra|một phần|chưa|không rõ","ly_do":"dưới 15 chữ, dẫn tin/số liệu làm căn cứ"}}]}}
QUY TẮC câu chuyện: mỗi cổ phiếu có câu chuyện riêng – "nguyen_nhan" phải nói về DOANH NGHIỆP + NGÀNH + VĨ MÔ hiện tại, dựa vào tin, báo cáo CTCK và đặc thù kinh doanh của chính doanh nghiệp; KHÔNG phân tích kỹ thuật (MA, RS, đỉnh, khối lượng), không viết chung chung kiểu "cần xem do chi phí"; không có căn cứ thì để chuỗi rỗng, không bịa.
QUY TẮC vĩ mô: "vi_mo_ma" ghi 3-5 yếu tố vĩ mô ảnh hưởng thật tới mã này, chọn trong: {VM_YEU_CAU}; ưu tiên yếu tố có tin làm căn cứ, chỉ nói đúng mức, không bịa số.
QUY TẮC đánh dấu: điều kiện có nhiều ý (ngăn bởi dấu phẩy) thì chỉ ghi "đang xảy ra" khi Ý CHÍNH (ý đầu) đúng; chỉ ý phụ đúng thì ghi "một phần".
Hai điều kiện ngược nhau (ví dụ "giá X tăng" và "giá X giảm") KHÔNG được cùng "đang xảy ra". Không có tin/số liệu làm căn cứ thì ghi "không rõ"."""
    # 1) Gemini tự tìm tin trên Google + phân tích
    if con_tim():
        pr_tim = (f"Dùng Google Search tìm TIN MỚI NHẤT (30 ngày gần đây, hôm nay {dt.date.today():%d/%m/%Y}) về cổ phiếu {m['ma']} – {m['ten']} "
                  "trên báo tài chính uy tín Việt Nam (CafeF, Vietstock, VnEconomy, Báo Đầu tư, Người Quan Sát, Thanh Niên, VnExpress…): "
                  "kết quả kinh doanh, dự án, hợp đồng, cổ tức, phát hành, giao dịch cổ đông lớn, pháp lý, nhận định CTCK; "
                  "tìm rõ CÂU CHUYỆN RIÊNG của doanh nghiệp hiện tại và NGUYÊN NHÂN lợi nhuận quý gần nhất tăng/giảm; "
                  "đồng thời tìm bối cảnh VĨ MÔ mới nhất tác động tới ngành của mã (lãi suất, tỷ giá, tín dụng, tăng trưởng, chính sách, giá hàng hóa, thuế Mỹ, dòng vốn ngoại). "
                  "Bỏ qua bài tổng hợp nhiều mã chỉ nhắc thoáng qua. Chỉ dùng tin có thật tìm được, không bịa.\n\n" + pr +
                  '\n\nThêm khóa "tin_moi":[{"tieu_de":"","ngay":"dd/mm/yyyy","nguon":"tên báo","muc_do":"tích cực|tiêu cực|trung tính","tac_dong":"1-2 câu"}] '
                  "(tối đa 6 tin mới nhất tìm được). Chỉ trả về JSON, không giải thích thêm.")
        j, nguon = ai_tim(pr_tim, 3500)
        if j:
            j["_nguon"], j["_dau"], j["_tin"] = nguon, dau, sorted(set(khoa))
            ghi_cache(m["ma"], "ai2", j)
            ap_ai(m, j)
            return
    # 2) Gemini phân tích tin Python đã quét (không tìm thêm)
    # mã nhỏ ít tin: vẫn cho AI viết câu chuyện từ KQKD + ngành + vĩ mô chung, khỏi để trống mục Gemini
    if not m["tin_tuc"] and not (m.get("ctck") or {}).get("ds") and not vm_nhom and not vm_c:
        return
    j = ai(pr, 4000) if con_ai() else None
    if j:
        j["_dau"], j["_tin"] = dau, sorted(set(khoa))
        ghi_cache(m["ma"], "ai2", j)
        ap_ai(m, j)
        return
    # 3) Hết lượt: dùng bài Gemini gần nhất (≤7 ngày), không có thì giữ nhận xét của Python
    cu = cache_cu(m["ma"], "ai2")
    if cu and cu.get("_dau") != dau:      # bài cũ viết theo nội dung nền đã sửa → bỏ
        cu = None
    if cu:
        ap_ai(m, cu)
        m["pt"]["nguon_tin"] = "AI Gemini (bản gần nhất)"


def ap_ai(m, j):
    """Gemini chỉ bổ sung phần TIN MỚI – không ghi đè nội dung cốt lõi."""
    pt = m["pt"]
    for k in ("tom_tat_tin", "cung_co", "nhan_dinh_ctck"):
        if j.get(k):
            pt[k] = j[k]
    nn = j.get("nguyen_nhan")
    if isinstance(nn, dict) and any(isinstance(v, str) and v.strip() for v in nn.values()):
        pt["nguyen_nhan"] = {k: v.strip() for k, v in nn.items() if isinstance(v, str) and v.strip()}
    vmm = [x for x in (j.get("vi_mo_ma") or []) if isinstance(x, dict) and x.get("yeu_to")]
    if vmm:
        pt["vi_mo_ma"] = vmm[:5]
    if isinstance(j.get("can_chu_y"), list) and j["can_chu_y"]:
        pt["can_chu_y"] = j["can_chu_y"]
    if isinstance(j.get("dk_danh_dau"), list):
        pt["dk_dd"] = [x for x in j["dk_danh_dau"] if isinstance(x, dict) and x.get("dk")]
    moi = []
    for x in (j.get("tin_moi") or [])[:6]:
        if not isinstance(x, dict) or not x.get("tieu_de"):
            continue
        link = ""
        for g in j.get("_nguon") or []:
            if x.get("nguon") and x["nguon"].lower().split()[0] in (g.get("title", "") or "").lower():
                link = g.get("uri", ""); break
        moi.append({"tieu_de": x["tieu_de"], "ngay": x.get("ngay", ""), "nguon": (x.get("nguon") or "") + " · Gemini tìm",
                    "link": link, "muc_do": x.get("muc_do", ""), "tac_dong": x.get("tac_dong", ""), "ai": True})
    if moi:
        k = lambda t: re.sub(r"\W+", "", t.get("tieu_de", "").lower())[:50]
        da = {k(t) for t in moi}
        cu = [t for t in pt.get("tin_tuc_pt", []) if not t.get("nganh") and k(t) not in da]
        nganh = [t for t in pt.get("tin_tuc_pt", []) if t.get("nganh")]
        pt["tin_tuc_pt"] = moi + cu[:max(0, 8 - len(moi))] + nganh
        m["tin_tuc"] = moi + [t for t in m.get("tin_tuc", []) if k(t) not in da]
    goc = {t["tieu_de"]: t for t in pt.get("tin_tuc_pt", [])}
    for x in j.get("tac_dong_tin", []) or []:
        if x.get("tieu_de") in goc:
            goc[x["tieu_de"]].update({"muc_do": x.get("muc_do", ""), "tac_dong": x.get("tac_dong", ""), "ai": True})
    pt["nguon_tin"] = "AI Gemini tự tìm & phân tích" if moi else "AI Gemini"


def main(gioi_han=0):
    global KHOA
    KHOA = khoa_gemini()
    if KHOA:
        AI_HAN[0] = time.time() + float(os.getenv("AI_PHUT", "75")) * 60
    d = NEN.tao_du_lieu()
    ds = d["ma"][:gioi_han] if gioi_han else d["ma"]
    log(f"Quét {len(ds)} mã, {SO_LUONG} luồng" + (f", AI Gemini {len(KHOA)} khóa" if KHOA else ", không dùng AI"))
    global TAT_CA_MA
    TAT_CA_MA = {m["ma"] for m in d["ma"]}
    vm = lay_vi_mo()
    if len(vm) >= 5:                          # quét được tin mới → bỏ hẳn tin soạn sẵn (đã cũ)
        d["vi_mo"] = vm
        d["tong_quan_vi_mo"] = tom_tat_vi_mo(vm)
    elif vm:
        d["vi_mo"] = vm + d["vi_mo"]
    bc_ma, bc_nhom, bc_vm = lay_bao_cao_ctck({m["ma"] for m in ds})
    d["ctck_nganh"], d["ctck_vm"] = bc_nhom, bc_vm
    kq = {}
    with ThreadPoolExecutor(SO_LUONG) as ex:
        fs = [ex.submit(quet_ma, m) for m in ds]
        for i, f in enumerate(as_completed(fs), 1):
            try:
                r = f.result()
                kq[r[0]] = r
            except Exception as e:
                log("  lỗi:", e)
            if i % 20 == 0:
                log(f"  {i}/{len(ds)} mã")
    for m in ds:
        if m["ma"] in kq:
            _, g, q, cs, tin, sk, kn, td = kq[m["ma"]]
            m["khoi_ngoai"], m["tu_doanh"] = kn, td
            try:
                m["dinh_gia"] = dinh_gia(m["ma"])
            except Exception as e:
                log("  định giá lỗi", m["ma"], e)
            vm_nhom = [v for v in d["vi_mo"] if any(k in m["nhom"].lower() for k in v.get("nganh", []))]
            gop, da = [], set()
            tin = [dict(t, _vci=True) for t in (tin or []) if "nguon" not in t] + [t for t in (tin or []) if "nguon" in t]
            for t in loc_tin(m["ma"], m.get("ten", ""), tin + tin_bao_ma(m["ma"]), TAT_CA_MA):
                k = re.sub(r"\W+", "", t.get("tieu_de", "").lower())[:60]
                if k and k not in da:
                    da.add(k); gop.append(t)
            lam_giau(m, g, q, cs, gop, sk, vm_nhom)
        if m["ma"] in bc_ma:
            dsb = bc_ma[m["ma"]]
            m["ctck"] = {"ds": dsb, "dong_thuan": dong_thuan(dsb)}
            dtn = m["ctck"]["dong_thuan"]
            if dtn:
                khac = dtn['so_ctck'] - dtn['mua'] - dtn['giu'] - dtn['ban']
                txt = f"{dtn['so_ctck']} CTCK (6 tháng): {dtn['mua']} mua/khả quan, {dtn['giu']} giữ, {dtn['ban']} bán" + (f", {khac} không xếp hạng" if khac else "")
                if dtn.get("gia_mt_tb"):
                    txt += f"; giá mục tiêu TB {dtn['gia_mt_tb']:,.0f}".replace(",", ".")
                if dtn.get("upside_tb") is not None:
                    txt += f" (upside {dtn['upside_tb']:+.0f}%)"
                m["cau_chuyen"]["ctck"] = txt
    rs = rs_rating(ds)
    for m in ds:
        if m["ma"] in rs:
            m["gia_dl"]["rs"] = rs[m["ma"]]
    for m in ds:
        m["nhin_nhanh"] = nhin_nhanh(m)
    try:
        d["vm_nganh"] = vi_mo_nganh(d)
        log("Vĩ mô ngành:", sum(1 for v in d["vm_nganh"].values() if v["nguon"].startswith("AI")), "nhóm AI viết, còn lại Python tự tổng hợp")
    except Exception as e:
        log("  vĩ mô ngành lỗi:", e)
    if KHOA:
        log("AI viết phân tích...")
        vmc = vm_chung(d)
        thu_tu = sorted(ds, key=lambda m: -((m.get("gia_dl") or {}).get("gt20_ty") or 0))
        for i, m in enumerate(thu_tu, 1):
            vm_nhom = [v for v in d["vi_mo"] if any(k in m["nhom"].lower() for k in v.get("nganh", []))]
            ai_ma(m, vm_nhom, vmc)
            if i % 20 == 0:
                log(f"  AI {i}/{len(ds)}")
    # dòng tiền theo nhóm + top mã hút tiền
    nh = {}
    for m in ds:
        g = m["gia_dl"]
        n = nh.setdefault(m["nhom"], {"gt5": 0, "truoc": 0, "t1": []})
        n["gt5"] += g.get("gt5") or 0
        n["truoc"] += g.get("gt_truoc") or 0
        if g.get("t1") is not None:
            n["t1"].append(g["t1"])
    for n in d["nganh"]:
        x = nh.get(n["nganh"])
        if x and x["truoc"]:
            n["thay_doi"] = round((x["gt5"] / x["truoc"] - 1) * 100)
            n["gt5_ty"] = round(x["gt5"] / 1e9)
            n["t1"] = round(sum(x["t1"]) / len(x["t1"]), 1) if x["t1"] else None
    xep = sorted([n for n in d["nganh"] if n.get("thay_doi") is not None], key=lambda n: -n["thay_doi"])
    for i, n in enumerate(xep, 1):
        n["hang"] = i
    d["nganh"] = xep + [n for n in d["nganh"] if n.get("thay_doi") is None]   # bảng hút tiền: mạnh nhất lên đầu
    ht = []
    for m in ds:
        g = m["gia_dl"]
        if g.get("gt5") and g.get("gt_truoc"):
            ht.append({"ma": m["ma"], "nganh": m["nhom"], "t1": g.get("t1"), "gt5_ty": round(g["gt5"] / 1e9, 1),
                       "thay_doi": round((g["gt5"] / g["gt_truoc"] - 1) * 100)})
    if ht:
        d["hut_tien"] = {"vao": sorted([x for x in ht if (x["t1"] or 0) > 0 and x["thay_doi"] > 0], key=lambda x: -x["thay_doi"])[:20],
                         "xa": sorted([x for x in ht if (x["t1"] or 0) < 0 and x["thay_doi"] > 20], key=lambda x: -x["thay_doi"])[:10]}
    def top(key, chieu, n=10):
        x = [{"ma": m["ma"], "nganh": m["nhom"], "r5": m[key]["r5"], "r20": m[key].get("r20"), "t1": m["gia_dl"].get("t1")}
             for m in ds if (m.get(key) or {}).get("r5") is not None]
        x = [i for i in x if (i["r5"] > 0 if chieu > 0 else i["r5"] < 0)]
        return sorted(x, key=lambda i: -chieu * i["r5"])[:n]
    if any(m.get("khoi_ngoai") for m in ds) or any(m.get("tu_doanh") for m in ds):
        if not d.get("hut_tien"):
            d["hut_tien"] = {}
        d["hut_tien"].update({"kn_mua": top("khoi_ngoai", 1), "kn_ban": top("khoi_ngoai", -1),
                              "td_mua": top("tu_doanh", 1), "td_ban": top("tu_doanh", -1)})
    co_so = sum(1 for m in ds if m["gia_dl"])
    if KHOA:
        log(f"AI từng mã: dùng lại {AI_DEM['dung_lai']} bài (chưa có tin mới), {AI_DEM['viet_moi']} mã có tin mới cần AI viết lại")
    d["chan_doan_ai"] = {"dung_lai": AI_DEM["dung_lai"], "viet_moi": AI_DEM["viet_moi"], "so_khoa": len(KHOA), "model": {k[-4:]: v for k, v in _MODEL.items()}, "loi": AI_LOI,
                         "ma_ai": sum(1 for m in ds if str(m["pt"].get("nguon_tin", "")).startswith("AI"))}
    if KHOA:
        log("Chẩn đoán Gemini:", json.dumps(d["chan_doan_ai"], ensure_ascii=False)[:600])
    d["cap_nhat"] = dt.datetime.now().strftime("%d/%m/%Y %H:%M") + f" • số liệu {co_so}/{len(ds)} mã"
    (GOC / "data").mkdir(exist_ok=True)
    (GOC / "data" / "so_tay.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    out = NEN.xuat_html(d)
    log("XONG →", out.name, "| nguồn trả dữ liệu:", NGUON_OK or "KHÔNG NGUỒN NÀO (xem: python quet_doc_lap.py kiemtra)")


def kiem_tra():
    print("Thử từng nguồn với mã HPG:\n")
    for ten, f in (("Giá – Vietcap", lambda: gia_vci("HPG")), ("Giá – VNDirect", lambda: gia_vnd("HPG")),
                   ("Giá – TCBS", lambda: gia_tcbs("HPG")),
                   ("KQKD – Vietcap", lambda: kqkd_vci("HPG", True)[-1:]), ("KQKD NH – Vietcap", lambda: kqkd_vci("VCB", True)[-1:]),
                   ("KQKD – TCBS", lambda: kqkd_tcbs("HPG")[-1:]),
                   ("Chỉ số – Vietcap", lambda: chiso_vci("HPG") if chiso_vci("HPG").get("pe") else None),
                   ("Chỉ số – TCBS", lambda: chiso_tcbs("HPG")),
                   ("Tin – Vietcap", lambda: tin_vci("HPG")), ("Tin – TCBS", lambda: tin_tcbs("HPG")), ("Tin – Google News", lambda: tin_google("HPG")),
                   ("Khối ngoại – CafeF", lambda: kn_cafef("HPG")[:2]), ("Khối ngoại – VND", lambda: kn_vnd("HPG")[:2]),
                   ("Tự doanh – CafeF", lambda: td_cafef("HPG")[:2]),
                   ("Báo cáo CTCK", lambda: (lambda r: r[0].get("HPG", [None])[:1])(lay_bao_cao_ctck({"HPG"}))),
                   ("Tin vĩ mô RSS", lay_vi_mo)):
        try:
            r = f()
            ok = bool(r and (r[0] if isinstance(r, tuple) else r))
        except Exception as e:
            ok, r = False, e
        mau = ""
        if ok:
            mau = str(r[0][-1] if isinstance(r, tuple) and isinstance(r[0], list) and r[0] and not isinstance(r[0][0], dict) else
                      (r[-1] if isinstance(r, list) else r))[:90]
        print(f"  {'OK   ' if ok else 'LỖI  '} {ten:16} {mau}")
    print("\nChụp màn hình này gửi lại nếu có dòng LỖI.")


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "kiemtra":
        kiem_tra()
    else:
        main(int(a) if a.isdigit() else 0)
