"""
vn_numbers.py - Đọc số và đơn vị tiền theo cách viết trong báo cáo Việt Nam.

Quy ước: dấu chấm ngăn hàng nghìn, dấu phẩy ngăn thập phân, số âm đặt trong ngoặc đơn:
    1.234.567   -> 1234567        (1.234)  -> -1234        98,34 -> 98.34 (tỷ lệ, không phải tiền)
Một số báo cáo viết kiểu Anh (1,234,567) nên dấu phẩy + đúng 3 chữ số cũng được coi là hàng nghìn.
"""
import re
import unicodedata

# Ký tự hay bị OCR đọc nhầm trong một cụm toàn số
OCR_DIGIT_FIX = str.maketrans({"O": "0", "o": "0", "Q": "0", "D": "0", "l": "1", "I": "1", "|": "1", "i": "1",
                               "Z": "2", "S": "5", "s": "5", "B": "8", "[": "(", "{": "(", "]": ")", "}": ")"})
GROUPED = re.compile(r"^\(?-?\d{1,3}(?:[.,]\d{3})+\)?$")
PLAIN = re.compile(r"^\(?-?\d{1,3}\)?$")
DECIMAL = re.compile(r"^\(?-?\d{1,4}[.,]\d{1,2}\)?%?$")
DASHES = {"-", "–", "—", "_", "−", "-)", "(-", "(-)"}

UNITS = {"tỷ": 10**9, "nghìn tỷ": 10**12, "ngàn tỷ": 10**12, "triệu": 10**6, "nghìn": 10**3, "ngàn": 10**3, "đồng": 1}


def strip_accents(text):
    """Bỏ dấu tiếng Việt: 'Nợ xấu' -> 'No xau'."""
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.replace("đ", "d").replace("Đ", "D")


def clean_token(text):
    """Dọn một cụm nghi là số: sửa ký tự OCR nhầm, bỏ dấu thừa ở hai đầu."""
    text = text.strip().strip("'`‘’\"“”*:;~^°").rstrip(".,")
    digits = sum(c.isdigit() for c in text)
    if digits and digits >= 0.6 * sum(c.isalnum() for c in text):
        text = text.translate(OCR_DIGIT_FIX)
    return text


def is_dash(text):
    """Dấu gạch thay cho số 0 trong báo cáo."""
    return text.strip(" .,'`") in DASHES


def is_grouped(text):
    """Đúng dạng số có phân cách hàng nghìn, ví dụ 4.360.821 hoặc (181.150)."""
    return bool(GROUPED.match(clean_token(text)))


def is_decimal(text):
    """Dạng tỷ lệ: 98,34 hoặc 0,53%."""
    return bool(DECIMAL.match(clean_token(text)))


def parse_amount(text):
    """
    Đọc một số tiền. Trả về (giá trị, đúng_dạng).
    đúng_dạng = False khi các nhóm không đủ 3 chữ số (dấu hiệu OCR rơi hoặc thừa chữ số):
    vẫn trả giá trị đọc được nhưng bước kiểm tra chéo sẽ nghi ngờ nó.
    """
    if is_dash(text):
        return 0, True
    token = clean_token(text)
    digits = re.sub(r"\D", "", token)
    if not digits or re.search(r"[^\d.,()\-\s]", token):
        return None, False
    well_formed = bool(GROUPED.match(token) or PLAIN.match(token))
    negative = "(" in token or ")" in token or token.startswith("-")
    value = int(digits)
    return (-value if negative else value), well_formed


def parse_decimal(text):
    """Đọc tỷ lệ phần trăm: '1,13%' -> 1.13. Không đọc được thì trả None."""
    token = clean_token(text).rstrip("%")
    if not re.match(r"^\(?-?\d+(?:[.,]\d+)?\)?$", token):
        return None
    negative = token.startswith("(") or token.startswith("-")
    value = float(token.strip("()-").replace(",", "."))
    return -value if negative else value


def find_unit(text):
    """
    Tìm đơn vị tiền ghi trong phần đầu bảng. Trả về hệ số nhân ra đồng, hoặc None nếu không thấy.
    Nhận cả chữ OCR dính liền hay mất dấu: 'Triệu VND', 'triệu đồng', 'Đơnvị:VND'.
    """
    flat = re.sub(r"[^a-z]", "", strip_accents(text).lower())
    for pattern, factor in ((r"t[yi](?:dong|vnd)", 10**9), (r"tri[eé]u(?:dong|vnd|d[o0]ng|vietnam)", 10**6),
                            (r"trd(?:ong)?", 10**6), (r"ng(?:hin|an)(?:dong|vnd)", 10**3),
                            (r"(?:donvi(?:tinh|tien|tiente)?|dvt)(?:la)?(?:vnd|dong|vietnamdong)", 1),
                            (r"vnd", 1)):
        if re.search(pattern, flat):
            return factor
    return None
