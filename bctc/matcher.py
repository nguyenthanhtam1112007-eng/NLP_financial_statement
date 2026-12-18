"""
matcher.py - Bước 4: gán mỗi dòng của bảng vào một chỉ tiêu trong danh mục.

Nhãn trong báo cáo không bao giờ khớp y nguyên danh mục: viết tắt (TCTD, TNDN), xuống dòng giữa chừng,
OCR dính chữ ("Chiphísảnxuất") hay sai dấu ("Chỉ phí"). Vì vậy:
  - so nhãn trên chuỗi đã bỏ dấu và bỏ khoảng trắng, chấm điểm giống nhau 0-100;
  - thử ghép nhãn với dòng liền trên / liền dưới để nối nhãn bị xuống dòng;
  - mã số (nếu có) cộng hoặc trừ điểm, không quyết định một mình;
  - chọn cách gán có TỔNG điểm cao nhất mà vẫn giữ đúng thứ tự mẫu biểu (quy hoạch động, giống bài toán
    dãy con chung dài nhất). Nhờ thứ tự mà phân biệt được các dòng trùng tên.
"""
import re
from dataclasses import dataclass
from functools import lru_cache

from rapidfuzz import fuzz

import config
from bctc.vn_numbers import strip_accents

ABBREVIATIONS = (("tctd", "tochuctindung"), ("tndn", "thunhapdoanhnghiep"), ("nhnn", "nganhangnhanuoc"),
                 ("hdkd", "hoatdongkinhdoanh"), ("tcktkd", "tochuckinhte"), ("vcsh", "vonchusohuu"))
NUMBERING = re.compile(r"^(?:[^a-z0-9]+|(?:[ivxl]{1,5}|[a-z]|\d{1,2}(?:\.\d{1,2})*)(?=[\s.,):\-]))+")


@lru_cache(maxsize=20000)
def normalize_label(text):
    """'II. Tiền gửi tại NHNN (“NHNN”) (*)' -> 'tienguitainganhangnhanuoc'."""
    text = strip_accents(text).lower()
    text = re.sub(r"\([^()]*[\d=*][^()]*\)?", " ", text)               # (270 = 100 + 200), (*), (a1)
    text = re.sub(r"\(\W*(?:nhnn|tctd|hdkd|tndn)\W*\)?", " ", text)     # phần giải thích chữ viết tắt
    text = NUMBERING.sub("", text.strip())
    text = re.sub(r"[^a-z]", "", text)
    for short, full in ABBREVIATIONS:
        text = text.replace(short, full)
    return text


@lru_cache(maxsize=200000)
def similarity(label, target):
    """Điểm giống nhau 0-100 giữa hai nhãn đã chuẩn hóa."""
    if not label or not target:
        return 0.0
    return fuzz.ratio(label, target)


@dataclass
class Match:
    item: object
    row: object
    score: float
    label: str           # nhãn đã dùng để khớp (có thể ghép từ nhiều dòng)


def label_variants(rows, i):
    """Các cách đọc nhãn của dòng i: chính nó, ghép dòng trên, ghép dòng dưới, ghép cả hai."""
    row = rows[i]
    height = max(6.0, row.bottom - row.top)

    def neighbour(k, step):
        """Dòng liền kề chỉ có chữ, đủ gần và không phải của trang khác."""
        j = k + step
        if not 0 <= j < len(rows):
            return None
        other = rows[j]
        if other.has_value or other.code or not other.label or other.page is not row.page:
            return None
        gap = rows[max(k, j)].top - rows[min(k, j)].bottom
        return other.label if gap < 1.4 * height else None

    above, below = neighbour(i, -1), neighbour(i, +1)
    above2 = neighbour(i - 1, -1) if above else None
    variants = [row.label]
    if above:
        variants.append(f"{above} {row.label}")
    if below:
        variants.append(f"{row.label} {below}")
    if above and below:
        variants.append(f"{above} {row.label} {below}")
    if above2:
        variants.append(f"{above2} {above} {row.label}")
    return variants


def score_row(rows, i, item, regime):
    """Điểm của việc gán dòng i cho chỉ tiêu item, kèm nhãn tốt nhất."""
    row = rows[i]
    best, best_label = 0.0, row.label
    for variant in label_variants(rows, i):
        label = normalize_label(variant)
        for target in item.labels:
            value = similarity(label, normalize_label(target))
            if value > best:
                best, best_label = value, variant
    expected = item.code(regime)
    if expected and row.code:
        if row.code == expected:
            # Đúng mã số thì chấp nhận nhãn bị OCR làm hỏng nhiều hơn
            best = best + 15 if best >= 45 else 0.0
        else:
            best -= 15
    return best, best_label


def align(rows, items, regime="", threshold=None):
    """Gán dòng -> chỉ tiêu, giữ đúng thứ tự mẫu biểu. Trả về dict {key: Match}."""
    threshold = config.LABEL_THRESHOLD if threshold is None else threshold
    usable = [i for i, r in enumerate(rows) if r.has_value]
    n, m = len(usable), len(items)
    scores = [[score_row(rows, i, item, regime) for item in items] for i in usable]

    best = [[0.0] * (m + 1) for _ in range(n + 1)]
    for a in range(1, n + 1):
        for b in range(1, m + 1):
            value = scores[a - 1][b - 1][0]
            take = best[a - 1][b - 1] + value if value >= threshold else -1.0
            best[a][b] = max(best[a - 1][b], best[a][b - 1], take)

    matches, a, b = {}, n, m
    while a and b:
        if best[a][b] == best[a - 1][b]:
            a -= 1
        elif best[a][b] == best[a][b - 1]:
            b -= 1
        else:
            value, label = scores[a - 1][b - 1]
            matches[items[b - 1].key] = Match(items[b - 1], rows[usable[a - 1]], value, label)
            a, b = a - 1, b - 1

    # Vòng 2: chỉ tiêu còn thiếu vì báo cáo xếp khác thứ tự mẫu -> nhận nếu nhãn gần như trùng khớp.
    taken = {id(match.row) for match in matches.values()}
    for b, item in enumerate(items):
        if item.key in matches:
            continue
        options = [(scores[a][b][0], -a) for a in range(n) if id(rows[usable[a]]) not in taken]
        if options and max(options)[0] >= 94:
            value, a = max(options)
            row = rows[usable[-a]]
            matches[item.key] = Match(item, row, value, scores[-a][b][1])
            taken.add(id(row))
    return matches


def detect_regime(rows, items, text):
    """Chế độ kế toán của doanh nghiệp: thử cả hai bộ mã số, bộ nào khớp nhiều dòng hơn thì chọn."""
    votes = {}
    for regime in ("TT200", "TT99"):
        matches = align(rows, items, regime)
        votes[regime] = sum(m.row.code == m.item.code(regime) != "" for m in matches.values())
    flat = re.sub(r"\s", "", text)
    votes["TT99"] += 3 * ("99/2025" in flat)
    votes["TT200"] += 3 * ("200/2014" in flat or "202/2014" in flat)
    return max(votes, key=votes.get) if any(votes.values()) else ""
