"""
table_parser.py - Bước 3: dựng lại bảng từ các từ có tọa độ.

BCTC Việt Nam hầu như không kẻ ô, nên không dựa vào đường kẻ mà dựa vào hình học:
  - các từ cùng độ cao là một hàng;
  - cột số được canh phải, nên mép phải của các số lớn gom lại thành từng cụm = từng cột.
Cách này dùng chung cho cả PDF có lớp chữ và trang scan đã OCR.
"""
import re
from dataclasses import dataclass, field
from statistics import median

from bctc.ocr import Word
from bctc.vn_numbers import clean_token, is_dash, is_decimal, is_grouped, parse_amount, strip_accents

COLUMN_GAP = 16          # point: hai mép phải cách nhau hơn mức này là hai cột khác nhau
CODE = re.compile(r"^\(?(\d{2,3})([a-d]?)\)?$")
YEAR = re.compile(r"^\(?(?:19|20)\d\d\)?$")


@dataclass
class Cell:
    text: str
    value: int | None
    well_formed: bool
    conf: float
    box: tuple           # (x0, top, x1, bottom) trên trang logic


@dataclass
class Row:
    label: str
    code: str            # Mã số, ví dụ "270"; rỗng nếu không có
    note: str            # Thuyết minh
    cells: list          # một Cell hoặc None cho mỗi cột số
    top: float
    bottom: float
    page: object = None  # LogicalPage, gán ở pipeline

    @property
    def has_value(self):
        return any(c is not None and c.value is not None for c in self.cells)


@dataclass
class Column:
    left: float          # khoảng hoành độ mà các số trong cột chiếm
    right: float         # mép phải, dùng để canh cột


@dataclass
class Table:
    page: object
    columns: list        # các Column, từ trái sang phải
    headers: list        # chữ tiêu đề phía trên từng cột
    rows: list
    header_text: str     # toàn bộ chữ phía trên dòng số đầu tiên (tên bảng, kỳ, đơn vị)
    lines: list = field(default_factory=list)


def group_lines(words):
    """Gom các từ thành dòng theo độ cao của tâm chữ."""
    words = [w for w in words if w.text.strip()]
    if not words:
        return []
    height = median(w.bottom - w.top for w in words)
    words = [w for w in words if w.bottom - w.top < 4 * height]      # bỏ con dấu, hình vẽ bị đọc thành chữ
    lines, centers = [], []
    for w in sorted(words, key=lambda w: (w.top + w.bottom) / 2):
        center = (w.top + w.bottom) / 2
        if lines and center - centers[-1] <= 0.5 * height:
            lines[-1].append(w)
            centers[-1] += (center - centers[-1]) / len(lines[-1])
        else:
            lines.append([w])
            centers.append(center)
    return [sorted(line, key=lambda w: w.x0) for line in lines]


def _join(a, b):
    return Word(a.text + b.text, a.x0, min(a.top, b.top), b.x1, max(a.bottom, b.bottom), min(a.conf, b.conf))


def merge_numbers(line):
    """
    Nối các mảnh của cùng một số bị tách rời: '(181' '.150)' hoặc '1.192.344' '.137'.
    Chỉ nối khi khoảng hở nhỏ và kết quả nối là một số đúng dạng hơn từng mảnh.
    """
    out = []
    for w in line:
        if out:
            prev = out[-1]
            gap = w.x0 - prev.x1
            char = max(1.0, (prev.x1 - prev.x0) / max(1, len(prev.text)))
            numeric = re.fullmatch(r"[\d.,()\-]+", prev.text) and re.fullmatch(r"[\d.,()\-]+", w.text)
            if numeric and gap < 1.6 * char:
                joined = prev.text + w.text
                broken = (prev.text[-1] in ".,(" or w.text[0] in ".,)" or
                          not (is_grouped(prev.text) and is_grouped(w.text)))
                if broken and is_grouped(joined) and not (is_grouped(prev.text) and len(prev.text) > 9
                                                          and is_grouped(w.text)):
                    out[-1] = _join(prev, w)
                    continue
        out.append(w)
    return out


def split_glued(line):
    """Tách hai số dính liền do OCR: '257.899.200.817.547224.489.707.553.981'."""
    out = []
    for w in line:
        m = re.fullmatch(r"(\(?\d{1,3}(?:[.,]\d{3}){2,}\)?)(\(?\d{1,3}(?:[.,]\d{3}){2,}\)?)", w.text)
        if m and not is_grouped(w.text):
            cut = w.x0 + (w.x1 - w.x0) * len(m[1]) / len(w.text)
            out += [Word(m[1], w.x0, w.top, cut, w.bottom, w.conf), Word(m[2], cut, w.top, w.x1, w.bottom, w.conf)]
        else:
            out.append(w)
    return out


def _edge(word):
    """Mép phải để canh cột. Số âm có dấu ) thò ra ngoài mép cột một chút."""
    return word.x1 - (3 if word.text.endswith(")") else 0)


def find_columns(lines, width):
    """Tìm các cột số bằng cách gom cụm mép phải của những số có phân cách hàng nghìn."""
    numbers = sorted((w for line in lines for w in line if is_grouped(w.text) and w.x1 > 0.3 * width), key=_edge)
    clusters = []
    for w in numbers:
        if clusters and _edge(w) - _edge(clusters[-1][-1]) <= COLUMN_GAP / 2 \
                and _edge(w) - _edge(clusters[-1][0]) <= 2 * COLUMN_GAP:
            clusters[-1].append(w)
        else:
            clusters.append([w])
    if not clusters:
        return []
    enough = max(2, 0.2 * max(len(c) for c in clusters))
    columns = []
    for cluster in clusters:
        if len(cluster) < enough:
            continue
        column = Column(min(w.x0 for w in cluster), median(_edge(w) for w in cluster))
        if columns and column.right - columns[-1].right < COLUMN_GAP:   # cụm quá sát nhau là cùng một cột
            columns[-1].left = min(columns[-1].left, column.left)
        else:
            columns.append(column)
    return columns


def _cell(word):
    value, ok = parse_amount(word.text)
    return Cell(word.text, value, ok, word.conf, (word.x0, word.top, word.x1, word.bottom))


def _pick_code(words, code_x):
    """
    Tách phần bên trái cột số thành (nhãn, mã số, thuyết minh).
    code_x: hoành độ cột 'Mã số' nếu bảng có cột này (doanh nghiệp), None nếu không (ngân hàng).
    """
    if code_x is None:
        tail = []
        # Thuyết minh kiểu 5 / 7.1 / 15(a) / V.1 nằm cuối phần nhãn và cách nhãn một khoảng rõ rệt
        while words and re.fullmatch(r"[\dIVXivx]{1,4}(?:[.,]\d{1,2})*\.?(?:\([a-zđ0-9]{1,3}\))?,?|\([a-zđ]\)", words[-1].text) \
                and (len(words) == 1 or words[-1].x0 - words[-2].x1 > 6 or tail) and len(words) > 1:
            tail.insert(0, words[-1].text)
            words = words[:-1]
        return " ".join(w.text for w in words), "", " ".join(tail)

    label, code, note = [], "", []
    for w in words:
        token = clean_token(w.text).replace("..", "")
        glued = re.fullmatch(r"(\d{3})[.,](\d{1,2})", token)           # mã số dính thuyết minh: '230.14'
        center = (w.x0 + w.x1) / 2
        if not code and abs(center - code_x) < 22 and (CODE.match(token) or glued):
            if glued:
                code, note = glued[1], [glued[2]]
            else:
                m = CODE.match(token)
                code = m[1] + m[2]
        elif center > code_x + 10 and code:
            note.append(w.text)
        elif set(w.text) <= set(".…·"):
            continue
        else:
            label.append(w.text)
    return " ".join(label), code, " ".join(note)


def find_code_column(lines, columns):
    """
    Hoành độ cột 'Mã số' (chỉ báo cáo của doanh nghiệp có), hoặc None.
    Số thuyết minh của ngân hàng (10, 11, 12...) cũng thẳng hàng, nên nếu không thấy tiêu đề 'Mã số'
    thì phải có đủ nhiều mã 3 chữ số (100, 270...) hoặc mã bắt đầu bằng 0 (01, 02) mới công nhận.
    """
    if not columns:
        return None
    header, centers, typical = None, [], 0
    for line in lines:
        for i, w in enumerate(line):
            if w.x1 > columns[0].right - 20:
                break
            flat = strip_accents(w.text).lower()
            follow = strip_accents(line[i + 1].text).lower() if i + 1 < len(line) else ""
            if header is None and (flat == "ma" and follow.startswith("so") or re.fullmatch(r"maso.{0,2}", flat)):
                header = (w.x0 + (line[i + 1].x1 if flat == "ma" else w.x1)) / 2
            token = clean_token(w.text).replace("..", "")
            if i and CODE.match(token):
                centers.append((w.x0 + w.x1) / 2)
                typical += len(re.sub(r"\D", "", token)) == 3 or token.startswith("0")
    if header is None and typical < 4:
        return None
    best, votes = None, 0
    for c in centers:
        near = [x for x in centers if abs(x - c) < 10]
        if len(near) > votes and (header is None or abs(c - header) < 40):
            best, votes = median(near), len(near)
    return best if votes >= 3 else None


def parse_table(words, page):
    """Dựng bảng của một trang. Trang không có cột số thì trả về Table không có hàng nào."""
    words = [w for w in words if not (w.conf < 25 and not any(c.isalnum() for c in w.text))]
    lines = [split_glued(merge_numbers(line)) for line in group_lines(words)]
    columns = find_columns(lines, page.width)
    plain = "\n".join(" ".join(w.text for w in line) for line in lines)
    if not columns:
        return Table(page, [], [], [], plain, lines)
    code_x = find_code_column(lines, columns)

    rows, first_data = [], None
    for number, line in enumerate(lines):
        cells, rest = _assign_columns(line, columns)
        label, code, note = _pick_code(rest, code_x)
        rows.append(Row(label, code, note, cells, min(w.top for w in line), max(w.bottom for w in line), page))
        if first_data is None and any(c is not None and is_grouped(c.text) for c in cells):
            first_data = number

    first_data = first_data or 0
    headers = _column_headers(lines[:first_data], columns)
    header_text = "\n".join(" ".join(w.text for w in line) for line in lines[:first_data + 1])
    return Table(page, columns, headers, rows, header_text, lines)


def _assign_columns(line, columns):
    """Chia các từ của một dòng thành ô số (mỗi cột một ô) và phần còn lại (nhãn, mã số, thuyết minh)."""
    cells, rest = [None] * len(columns), []
    for w in line:
        near = min(range(len(columns)), key=lambda k: abs(columns[k].right - _edge(w)))
        column, center = columns[near], (w.x0 + w.x1) / 2
        distance = abs(column.right - _edge(w))
        inside = column.left - 3 <= center <= column.right + 4
        token = clean_token(w.text)
        if is_grouped(w.text):
            fits = distance < COLUMN_GAP + 4 or inside
        elif is_dash(w.text):
            fits = inside
        elif is_decimal(w.text) or YEAR.match(token):
            fits = False
        elif re.fullmatch(r"\(?\d{1,3}\)?", token):                     # số nhỏ không có dấu chấm: 529, (59)
            fits = inside
        else:                                                          # số bị OCR làm méo dạng
            fits = distance < 12 and sum(c.isdigit() for c in token) >= 4 and parse_amount(w.text)[0] is not None
        if fits and cells[near] is None:
            cells[near] = _cell(w)
        elif not (is_decimal(w.text) and center > columns[0].left):    # cột % xen giữa các cột tiền thì bỏ
            rest.append(w)

    # Có báo cáo in số lệch hẳn khỏi cột. Số lớn còn thừa được đưa vào cột trống theo thứ tự trái -> phải.
    for w in [w for w in rest if is_grouped(w.text) and sum(c.isdigit() for c in w.text) >= 5]:
        for k, cell in enumerate(cells):
            after_left = all(c is None or c.box[0] < w.x0 for c in cells[:k])
            before_right = all(c is None or c.box[0] > w.x0 for c in cells[k + 1:])
            if cell is None and after_left and before_right and any(cells):
                cells[k] = _cell(w)
                rest.remove(w)
                break
    return cells, [w for w in rest if w.x0 < columns[0].left + 5]


def _column_headers(lines, columns):
    """
    Chữ tiêu đề của từng cột. Tiêu đề gộp ('Quý 3' trùm 2 cột con) được gán cho mọi cột nó trùm:
    khi một dòng tiêu đề có ít cụm chữ hơn số cột, mỗi cột nhận cụm gần nó nhất.
    """
    if not lines:
        return [""] * len(columns)
    rights = [c.right for c in columns]
    widths = [b - a for a, b in zip(rights, rights[1:])]
    span = min(widths) if widths else 110
    centers = [x - span * 0.35 for x in rights]
    headers = [[] for _ in columns]
    for line in lines[-9:]:
        phrases = []
        for w in line:
            if w.x1 < rights[0] - span * 1.05:
                continue
            if phrases and w.x0 - phrases[-1][-1].x1 < 9:
                phrases[-1].append(w)
            else:
                phrases.append([w])
        if not phrases:
            continue
        for k, c in enumerate(centers):
            phrase = min(phrases, key=lambda p: abs((p[0].x0 + p[-1].x1) / 2 - c))
            reach = span * (0.75 if len(phrases) >= len(columns) else 1.15)
            if abs((phrase[0].x0 + phrase[-1].x1) / 2 - c) <= reach:
                headers[k].append(" ".join(w.text for w in phrase))
    return [" | ".join(h) for h in headers]
