"""
page_finder.py - Bước 2: trong file 50-200 trang, tìm vài trang chứa bảng cần lấy.

Không dựa vào tiêu đề trang (tiêu đề hay bị con dấu đè, OCR sai, hoặc lặp lại ở phần thuyết minh).
Thay vào đó đếm xem trang có bao nhiêu chỉ tiêu KHÁC NHAU của mẫu biểu và có đủ con số hay không:
trang cân đối kế toán thật luôn có nhiều chỉ tiêu hơn hẳn mọi trang nhắc lại nó.
"""
import re
from dataclasses import dataclass

from rapidfuzz import fuzz

from bctc.matcher import normalize_label
from bctc.taxonomy import TEMPLATES
from bctc.vn_numbers import strip_accents

BIG_NUMBER = re.compile(r"\d{1,3}(?:[.,]\s?\d{3}){1,}")


@dataclass
class PageScan:
    """Bản rút gọn của một trang, đủ để chấm điểm."""
    flat: str            # chữ đã bỏ dấu, bỏ khoảng trắng
    lines: list          # từng dòng, đã chuẩn hóa như nhãn
    numbers: int


def scan_page(text):
    lines = [normalize_label(line) for line in text.splitlines()]
    return PageScan(re.sub(r"[^a-z0-9/]", "", strip_accents(text).lower()), [x for x in lines if len(x) >= 5],
                    len(BIG_NUMBER.findall(text)))


def count_items(scan, items, min_score=86):
    """Số chỉ tiêu khác nhau của mẫu biểu xuất hiện thành một dòng riêng trên trang."""
    found = set()
    for item in items:
        for target in {normalize_label(label) for label in item.labels}:
            if len(target) < 6:
                continue
            if any(abs(len(line) - len(target)) <= 0.35 * len(target) + 2
                   and fuzz.ratio(line, target) >= min_score for line in scan.lines):
                found.add(item.key)
                break
            if len(target) >= 14 and target in scan.flat:
                found.add(item.key)
                break
    return found


def _best_window(found_by_page, scans, size, min_numbers):
    """Đoạn trang liên tiếp phủ được nhiều chỉ tiêu nhất. Hòa thì lấy đoạn ngắn hơn, rồi đến đoạn đứng trước."""
    best = (0, 0, 0, [])
    for start in range(len(scans)):
        covered, pages = set(), []
        for k in range(start, min(start + size, len(scans))):
            if scans[k].numbers >= min_numbers and len(found_by_page[k]) >= 2:
                new = found_by_page[k] - covered
                if new or not pages:
                    covered |= found_by_page[k]
                    pages.append(k)
        candidate = (len(covered), -len(pages), -start, pages)
        if candidate[:3] > best[:3]:
            best = candidate
    return best[0], best[3]


def detect_kind(scans):
    """Ngân hàng hay doanh nghiệp: xem mẫu biểu nào phủ được tỷ lệ chỉ tiêu cao hơn."""
    shares = {}
    for kind, statements in TEMPLATES.items():
        total = 0.0
        for statement in ("balance", "income"):
            items = statements[statement]
            found = [count_items(s, items) if s.numbers >= 8 else set() for s in scans]
            total += _best_window(found, scans, 4, 8)[0] / len(items)
        shares[kind] = total
    return max(shares, key=shares.get), shares


def find_statement(scans, items, max_pages):
    """Các trang (chỉ số trang logic) của một báo cáo, kèm số chỉ tiêu nhận ra."""
    found = [count_items(s, items) if s.numbers >= 8 else set() for s in scans]
    return _best_window(found, scans, max_pages, 8)


def find_note(scans, items, context, min_items, limit=4):
    """
    Các trang có thể chứa một thuyết minh, trang nhiều khả năng nhất đứng trước.
    Bảng nhóm nợ xuất hiện nhiều lần (cho vay khách hàng, liên ngân hàng, chứng khoán...) nên trả về
    vài ứng viên; bước sau đối chiếu tổng với bảng cân đối để chọn đúng bảng.
    """
    candidates = []
    for k, scan in enumerate(scans):
        if scan.numbers < 4:
            continue
        found = count_items(scan, items, min_score=82)
        if len(found) >= min_items:
            bonus = sum(word in scan.flat for word in context)
            candidates.append((len(found) + 0.5 * bonus, scan.numbers >= 10, -k))
    candidates.sort(reverse=True)
    return [-c[2] for c in candidates[:limit]]
