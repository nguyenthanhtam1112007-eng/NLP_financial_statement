"""
taxonomy.py - Danh mục chỉ tiêu cần lấy và cách nhận ra chúng.

Mỗi chỉ tiêu có:
  key     : tên dùng trong code và file kết quả
  name    : tên tiếng Việt hiển thị
  labels  : các cách gọi thường gặp trong báo cáo (viết có dấu bình thường, bước so khớp tự bỏ dấu)
  tt200   : mã số theo Thông tư 200/2014 và 202/2014 (kỳ kế toán trước 2026)
  tt99    : mã số theo Thông tư 99/2025 (kỳ kế toán bắt đầu từ 01/01/2026)

Vì sao phải giữ hai cột mã số: hai thông tư dùng CÙNG con số cho chỉ tiêu KHÁC nhau.
  mã 270: TT200 = Tổng cộng tài sản                 TT99 = Tài sản dài hạn khác (tổng tài sản là 280)
  mã 21 : TT200 = Doanh thu hoạt động tài chính     TT99 = Lãi/lỗ bán, thanh lý bất động sản đầu tư
Tra mã mà không biết chế độ kế toán sẽ ra số sai nhưng trông vẫn hợp lý.

Thứ tự trong mỗi danh sách là thứ tự xuất hiện trên mẫu biểu. Bước so khớp dựa vào thứ tự này để phân
biệt các dòng trùng tên, ví dụ ngân hàng có hai dòng "Cho vay khách hàng": dòng ròng rồi đến dòng gộp.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    key: str
    name: str
    labels: tuple
    tt200: str = ""
    tt99: str = ""

    def code(self, regime):
        return {"TT200": self.tt200, "TT99": self.tt99}.get(regime, "")


def _item(key, name, *labels, tt200="", tt99=""):
    return Item(key, name, (name, *labels), tt200, tt99)


# ---------------------------------------------------------------- DOANH NGHIỆP
CORP_BALANCE = [
    _item("ts_ngan_han", "Tài sản ngắn hạn", tt200="100", tt99="100"),
    _item("tien", "Tiền và các khoản tương đương tiền", tt200="110", tt99="110"),
    _item("dt_tc_ngan_han", "Đầu tư tài chính ngắn hạn", "Các khoản đầu tư tài chính ngắn hạn", tt200="120", tt99="120"),
    _item("phai_thu_ngan_han", "Các khoản phải thu ngắn hạn", tt200="130", tt99="130"),
    _item("hang_ton_kho", "Hàng tồn kho", tt200="140", tt99="140"),
    _item("ts_sinh_hoc_nh", "Tài sản sinh học ngắn hạn", tt99="150"),
    _item("ts_ngan_han_khac", "Tài sản ngắn hạn khác", tt200="150", tt99="160"),
    _item("ts_dai_han", "Tài sản dài hạn", tt200="200", tt99="200"),
    _item("phai_thu_dai_han", "Các khoản phải thu dài hạn", tt200="210", tt99="210"),
    _item("ts_co_dinh", "Tài sản cố định", tt200="220", tt99="220"),
    _item("ts_sinh_hoc_dh", "Tài sản sinh học dài hạn", tt99="230"),
    _item("bds_dau_tu", "Bất động sản đầu tư", tt200="230", tt99="240"),
    _item("ts_do_dang", "Tài sản dở dang dài hạn", tt200="240", tt99="250"),
    _item("dt_tc_dai_han", "Đầu tư tài chính dài hạn", "Các khoản đầu tư tài chính dài hạn", tt200="250", tt99="260"),
    _item("ts_dai_han_khac", "Tài sản dài hạn khác", tt200="260", tt99="270"),
    _item("tong_tai_san", "Tổng cộng tài sản", "Tổng tài sản", tt200="270", tt99="280"),
    _item("no_phai_tra", "Nợ phải trả", tt200="300", tt99="300"),
    _item("no_ngan_han", "Nợ ngắn hạn", tt200="310", tt99="310"),
    _item("vay_ngan_han", "Vay và nợ thuê tài chính ngắn hạn", "Vay ngắn hạn", "Vay và nợ ngắn hạn",
          tt200="320", tt99="321"),
    _item("no_dai_han", "Nợ dài hạn", tt200="330", tt99="330"),
    _item("vay_dai_han", "Vay và nợ thuê tài chính dài hạn", "Vay dài hạn", "Vay và nợ dài hạn",
          tt200="338", tt99="339"),
    _item("von_chu_so_huu", "Vốn chủ sở hữu", "Nguồn vốn chủ sở hữu", tt200="400", tt99="400"),
    _item("tong_nguon_von", "Tổng cộng nguồn vốn", "Tổng nguồn vốn", tt200="440", tt99="440"),
]

CORP_INCOME = [
    _item("doanh_thu_gop", "Doanh thu bán hàng và cung cấp dịch vụ", "Doanh thu bán hàng",
          "Doanh thu cung cấp dịch vụ", "Tổng doanh thu bán hàng và cung cấp dịch vụ", tt200="01", tt99="01"),
    _item("giam_tru", "Các khoản giảm trừ doanh thu", "Giảm trừ doanh thu", tt200="02", tt99="02"),
    _item("doanh_thu_thuan", "Doanh thu thuần về bán hàng và cung cấp dịch vụ", "Doanh thu thuần",
          "Doanh thu thuần về bán hàng", tt200="10", tt99="10"),
    _item("gia_von", "Giá vốn hàng bán", "Giá vốn hàng bán và dịch vụ cung cấp",
          "Giá vốn bán hàng và cung cấp dịch vụ", tt200="11", tt99="11"),
    _item("loi_nhuan_gop", "Lợi nhuận gộp về bán hàng và cung cấp dịch vụ", "Lợi nhuận gộp",
          tt200="20", tt99="20"),
    _item("lai_bds_dau_tu", "Lãi/lỗ của hoạt động bán, thanh lý bất động sản đầu tư",
          "Lãi/(lỗ) từ bán, thanh lý bất động sản đầu tư", tt99="21"),
    _item("dt_tai_chinh", "Doanh thu hoạt động tài chính", tt200="21", tt99="22"),
    _item("cp_tai_chinh", "Chi phí tài chính", tt200="22", tt99="23"),
    _item("cp_lai_vay", "Trong đó: Chi phí lãi vay", "Chi phí lãi vay", "Trong đó: Chi phí đi vay", "Chi phí đi vay",
          tt200="23", tt99="24"),
    _item("lai_lien_ket", "Phần lãi trong công ty liên doanh, liên kết", "Phần lãi/(lỗ) trong công ty liên kết",
          "Phần lãi hoặc lỗ trong công ty liên doanh, liên kết", "Phần lãi từ công ty liên kết",
          "Lãi/(lỗ) được chia từ công ty liên kết", tt200="24"),
    _item("cp_ban_hang", "Chi phí bán hàng", tt200="25", tt99="25"),
    _item("cp_quan_ly", "Chi phí quản lý doanh nghiệp", tt200="26", tt99="26"),
    _item("ln_hdkd", "Lợi nhuận thuần từ hoạt động kinh doanh", tt200="30", tt99="30"),
    _item("tn_khac", "Thu nhập khác", tt200="31", tt99="31"),
    _item("cp_khac", "Chi phí khác", tt200="32", tt99="32"),
    _item("ln_khac", "Lợi nhuận khác", "Lỗ khác", "Lợi nhuận/(lỗ) khác", "Kết quả từ các hoạt động khác",
          tt200="40", tt99="40"),
    _item("ln_truoc_thue", "Tổng lợi nhuận kế toán trước thuế", "Lợi nhuận kế toán trước thuế",
          "Lợi nhuận trước thuế", tt200="50", tt99="50"),
    _item("thue_hien_hanh", "Chi phí thuế thu nhập doanh nghiệp hiện hành", "Chi phí thuế TNDN hiện hành",
          tt200="51", tt99="51"),
    _item("thue_hoan_lai", "Chi phí thuế thu nhập doanh nghiệp hoãn lại", "Chi phí thuế TNDN hoãn lại",
          "Thu nhập thuế thu nhập doanh nghiệp hoãn lại", "(Lợi ích)/chi phí thuế TNDN hoãn lại",
          "Lợi ích thuế thu nhập doanh nghiệp hoãn lại", tt200="52", tt99="52"),
    _item("ln_sau_thue", "Lợi nhuận sau thuế thu nhập doanh nghiệp", "Lợi nhuận sau thuế",
          "Lợi nhuận sau thuế TNDN", "Lợi nhuận thuần sau thuế", tt200="60", tt99="60"),
    _item("ln_cd_me", "Lợi nhuận sau thuế của cổ đông công ty mẹ", "Lợi nhuận sau thuế của công ty mẹ",
          "Cổ đông của công ty mẹ", "Cổ đông của Công ty", "Phân bổ cho cổ đông của công ty mẹ", tt200="61", tt99="61"),
    _item("ln_ctd_thieu_so", "Lợi nhuận sau thuế của cổ đông không kiểm soát", "Cổ đông không kiểm soát",
          "Lợi ích cổ đông không kiểm soát", "Cổ đông thiểu số", tt200="62", tt99="62"),
    _item("eps", "Lãi cơ bản trên cổ phiếu", tt200="70", tt99="70"),
]

# ------------------------------------------------------------------- NGÂN HÀNG
BANK_BALANCE = [
    _item("tien_mat", "Tiền mặt, vàng bạc, đá quý", "Tiền mặt, vàng", "Tiền mặt, chứng từ có giá, vàng bạc, đá quý"),
    _item("tg_nhnn", "Tiền gửi tại Ngân hàng Nhà nước", "Tiền gửi tại Ngân hàng Nhà nước Việt Nam (NHNN)",
          "Tiền gửi tại NHNN"),
    _item("tctd_rong", "Tiền gửi và cho vay các tổ chức tín dụng khác", "Tiền gửi tại và cho vay các tổ chức tín dụng khác",
          "Tiền gửi và cấp tín dụng cho các tổ chức tín dụng khác", "Tiền gửi tại và cho vay các TCTD khác",
          "Tiền, vàng gửi tại các tổ chức tín dụng khác và cho vay các tổ chức tín dụng khác",
          "Tiền gửi và cho vay các tổ chức tín dụng (TCTD) khác",
          "Tiền gửi và cấp tín dụng cho các tổ chức tín dụng (TCTD) khác"),
    _item("tg_tctd", "Tiền gửi tại các tổ chức tín dụng khác", "Tiền gửi tại các TCTD khác",
          "Tiền, vàng gửi tại các tổ chức tín dụng khác", "Tiền, vàng gửi tại các TCTD khác"),
    _item("cv_tctd", "Cho vay các tổ chức tín dụng khác", "Cho vay các TCTD khác", "Cấp tín dụng cho các TCTD khác",
          "Cấp tín dụng cho các tổ chức tín dụng khác"),
    _item("ck_kinh_doanh_rong", "Chứng khoán kinh doanh"),
    _item("ck_kinh_doanh", "Chứng khoán kinh doanh"),
    _item("phai_sinh_ts", "Các công cụ tài chính phái sinh và các tài sản tài chính khác"),
    _item("cho_vay_rong", "Cho vay khách hàng"),
    _item("cho_vay_gop", "Cho vay khách hàng", "Cho vay và cho thuê tài chính khách hàng"),
    _item("du_phong_cho_vay", "Dự phòng rủi ro cho vay khách hàng", "Dự phòng rủi ro cho vay và cho thuê tài chính khách hàng"),
    _item("mua_no_rong", "Hoạt động mua nợ"),
    _item("mua_no", "Mua nợ"),
    _item("ck_dau_tu_rong", "Chứng khoán đầu tư"),
    _item("ck_san_sang_ban", "Chứng khoán đầu tư sẵn sàng để bán"),
    _item("ck_giu_dao_han", "Chứng khoán đầu tư giữ đến ngày đáo hạn"),
    _item("gop_von", "Góp vốn, đầu tư dài hạn"),
    _item("ts_co_dinh", "Tài sản cố định"),
    _item("bds_dau_tu", "Bất động sản đầu tư"),
    _item("ts_khac", "Tài sản Có khác"),
    _item("tong_tai_san", "Tổng tài sản Có", "Tổng tài sản", "Tổng cộng tài sản"),
    _item("no_cp_nhnn", "Các khoản nợ Chính phủ và Ngân hàng Nhà nước", "Các khoản nợ Chính phủ và NHNN",
          "Các khoản nợ Chính phủ và NHNN Việt Nam"),
    _item("tg_vay_tctd", "Tiền gửi và vay các tổ chức tín dụng khác", "Tiền gửi và vay các TCTD khác",
          "Tiền gửi và vay các tổ chức tài chính, các TCTD khác",
          "Tiền gửi và vay các tổ chức tài chính, tổ chức tín dụng khác"),
    _item("tien_gui_kh", "Tiền gửi của khách hàng"),
    _item("phai_sinh_no", "Các công cụ tài chính phái sinh và các khoản nợ tài chính khác"),
    _item("von_tai_tro", "Vốn tài trợ, ủy thác đầu tư, cho vay tổ chức tín dụng chịu rủi ro",
          "Vốn tài trợ, ủy thác đầu tư, cho vay mà TCTD chịu rủi ro"),
    _item("giay_to_co_gia", "Phát hành giấy tờ có giá"),
    _item("no_khac", "Các khoản nợ khác"),
    _item("no_phai_tra", "Tổng nợ phải trả"),
    _item("von_chu_so_huu", "Tổng vốn chủ sở hữu", "Vốn chủ sở hữu", "Vốn và các quỹ", "Tổng vốn và các quỹ",
          "Vốn của tổ chức tín dụng và các quỹ"),
    _item("tong_nguon_von", "Tổng nợ phải trả và vốn chủ sở hữu", "Tổng nợ phải trả, vốn chủ sở hữu",
          "Tổng nợ phải trả, vốn chủ sở hữu và lợi ích của cổ đông không kiểm soát"),
]

BANK_INCOME = [
    _item("thu_lai", "Thu nhập lãi và các khoản thu nhập tương tự"),
    _item("chi_lai", "Chi phí lãi và các chi phí tương tự", "Chi phí lãi và các khoản chi phí tương tự"),
    _item("thu_nhap_lai_thuan", "Thu nhập lãi thuần"),
    _item("thu_dich_vu", "Thu nhập từ hoạt động dịch vụ"),
    _item("chi_dich_vu", "Chi phí hoạt động dịch vụ", "Chi phí từ hoạt động dịch vụ"),
    _item("lai_dich_vu", "Lãi thuần từ hoạt động dịch vụ", "Lãi/lỗ thuần từ hoạt động dịch vụ"),
    _item("lai_ngoai_hoi", "Lãi thuần từ hoạt động kinh doanh ngoại hối", "Lãi/(lỗ) thuần từ hoạt động kinh doanh ngoại hối",
          "Lãi thuần từ hoạt động kinh doanh ngoại hối và vàng"),
    _item("lai_ck_kinh_doanh", "Lãi thuần từ mua bán chứng khoán kinh doanh",
          "Lãi/(lỗ) thuần từ mua bán chứng khoán kinh doanh"),
    _item("lai_ck_dau_tu", "Lãi thuần từ mua bán chứng khoán đầu tư", "Lãi/(lỗ) thuần từ mua bán chứng khoán đầu tư"),
    _item("thu_khac", "Thu nhập từ hoạt động khác", "Thu nhập hoạt động khác"),
    _item("chi_khac", "Chi phí hoạt động khác", "Chi phí từ hoạt động khác"),
    _item("lai_khac", "Lãi thuần từ hoạt động khác", "Lãi/(lỗ) thuần từ hoạt động khác"),
    _item("thu_gop_von", "Thu nhập từ góp vốn, mua cổ phần", "Thu nhập từ góp vốn mua cổ phần"),
    _item("tong_thu_nhap_hd", "Tổng thu nhập hoạt động", "Tổng thu nhập hoạt động kinh doanh"),
    _item("chi_phi_hd", "Chi phí hoạt động", "Tổng chi phí hoạt động", "Chi phí quản lý chung", "Chi phí quản lý"),
    _item("ln_truoc_du_phong", "Lợi nhuận thuần từ hoạt động kinh doanh trước chi phí dự phòng rủi ro tín dụng",
          "Lợi nhuận thuần từ HĐKD trước chi phí dự phòng rủi ro tín dụng"),
    _item("chi_phi_du_phong", "Chi phí dự phòng rủi ro tín dụng"),
    _item("ln_truoc_thue", "Tổng lợi nhuận trước thuế", "Lợi nhuận trước thuế", "Tổng lợi nhuận kế toán trước thuế"),
    _item("thue_hien_hanh", "Chi phí thuế thu nhập doanh nghiệp hiện hành", "Chi phí thuế TNDN hiện hành"),
    _item("thue_hoan_lai", "Chi phí thuế thu nhập doanh nghiệp hoãn lại", "Chi phí thuế TNDN hoãn lại",
          "(Chi phí)/thu nhập thuế thu nhập doanh nghiệp hoãn lại",
          "Thu nhập/(chi phí) thuế thu nhập doanh nghiệp hoãn lại", "Lợi ích thuế thu nhập doanh nghiệp hoãn lại"),
    _item("chi_phi_thue", "Chi phí thuế thu nhập doanh nghiệp", "Chi phí thuế TNDN",
          "Tổng chi phí thuế thu nhập doanh nghiệp"),
    _item("ln_sau_thue", "Lợi nhuận sau thuế", "Lợi nhuận thuần trong năm", "Lợi nhuận thuần trong kỳ",
          "Lợi nhuận sau thuế thu nhập doanh nghiệp"),
    _item("ln_ctd_thieu_so", "Lợi ích của cổ đông không kiểm soát", "Lợi ích cổ đông không kiểm soát",
          "Lợi ích của cổ đông thiểu số"),
    _item("ln_cd_me", "Lợi nhuận thuần của cổ đông Ngân hàng", "Lợi nhuận thuần của chủ sở hữu",
          "Lợi nhuận thuần của cổ đông của Ngân hàng", "Lợi nhuận thuần trong kỳ của Ngân hàng"),
    _item("eps", "Lãi cơ bản trên cổ phiếu"),
]

# Thuyết minh "Phân tích chất lượng dư nợ cho vay" - nguồn tính nợ xấu (nhóm 3, 4, 5)
BANK_LOAN_GROUPS = [
    _item("nhom1", "Nợ đủ tiêu chuẩn", "Nhóm 1 - Nợ đủ tiêu chuẩn", "Nợ đủ tiêu chuẩn (Nhóm 1)"),
    _item("nhom2", "Nợ cần chú ý", "Nhóm 2 - Nợ cần chú ý", "Nợ cần chú ý (Nhóm 2)"),
    _item("nhom3", "Nợ dưới tiêu chuẩn", "Nhóm 3 - Nợ dưới tiêu chuẩn", "Nợ dưới tiêu chuẩn (Nhóm 3)"),
    _item("nhom4", "Nợ nghi ngờ", "Nhóm 4 - Nợ nghi ngờ", "Nợ nghi ngờ (Nhóm 4)"),
    _item("nhom5", "Nợ có khả năng mất vốn", "Nhóm 5 - Nợ có khả năng mất vốn", "Nợ có khả năng mất vốn (Nhóm 5)"),
]

# Thuyết minh "Tiền gửi của khách hàng" - nguồn tính CASA
BANK_DEPOSITS = [
    _item("tg_khong_ky_han", "Tiền gửi không kỳ hạn", "Tiền, vàng gửi không kỳ hạn", "Tiền gửi không kỳ hạn bằng VND"),
    _item("tg_co_ky_han", "Tiền gửi có kỳ hạn", "Tiền, vàng gửi có kỳ hạn"),
    _item("tg_tiet_kiem", "Tiền gửi tiết kiệm"),
    _item("tg_von_chuyen_dung", "Tiền gửi vốn chuyên dùng", "Tiền gửi cho những mục đích riêng biệt",
          "Tiền gửi cho mục đích riêng biệt"),
    _item("tg_ky_quy", "Tiền gửi ký quỹ", "Tiền ký quỹ", "Tiền gửi đảm bảo thanh toán"),
]

TEMPLATES = {
    "bank": {"balance": BANK_BALANCE, "income": BANK_INCOME, "loans": BANK_LOAN_GROUPS, "deposits": BANK_DEPOSITS},
    "corp": {"balance": CORP_BALANCE, "income": CORP_INCOME},
}
STATEMENT_NAMES = {"balance": "Cân đối kế toán", "income": "Kết quả kinh doanh",
                   "loans": "Thuyết minh nhóm nợ", "deposits": "Thuyết minh tiền gửi khách hàng"}
NAMES = {item.key: item.name for group in TEMPLATES.values() for items in group.values() for item in items}
NAMES.update(cho_vay_rong="Cho vay khách hàng (sau dự phòng)", cho_vay_gop="Cho vay khách hàng (trước dự phòng)",
             ck_kinh_doanh_rong="Chứng khoán kinh doanh (sau dự phòng)",
             ck_kinh_doanh="Chứng khoán kinh doanh (trước dự phòng)")
