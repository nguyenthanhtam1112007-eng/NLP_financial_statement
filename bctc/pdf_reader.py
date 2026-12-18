"""
pdf_reader.py - Bước 1: biến file PDF thành các "trang logic" gồm danh sách từ có tọa độ.

Ba vấn đề thường gặp của báo cáo Việt Nam được xử lý ở đây, để các bước sau không cần biết:
  - Trang scan (không có lớp chữ)            -> OCR.
  - Lớp chữ có nhưng hỏng ("c6nc rY co")     -> nhận ra và OCR lại.
  - Trang đôi: 2 trang giấy trên 1 trang PDF -> cắt đôi, nếu không hàng bên trái dính hàng bên phải.
"""
import hashlib
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium

import config
from bctc.ocr import Word, read_words

COMMON_WORDS = set(
    "của và các cho được tại ngày tháng năm tài chính không theo trong với này là có từ đến khoản "
    "tiền phải chi phí hoạt động công ty ngân hàng hợp nhất thuyết minh báo cáo giá trị".split())


@dataclass(frozen=True)
class LogicalPage:
    index: int           # thứ tự trong danh sách trang logic
    pdf_page: int        # số trang trong file PDF, đếm từ 1
    side: str            # "" = trang đơn, "L"/"R" = nửa trái/phải của trang đôi
    x_offset: float      # nửa phải bắt đầu ở hoành độ này trên trang gốc
    width: float
    height: float
    is_scan: bool        # True: phải OCR

    @property
    def name(self):
        half = {"L": " (nửa trái)", "R": " (nửa phải)"}.get(self.side, "")
        return f"{self.pdf_page}{half}"


def common_word_ratio(text):
    """Tỷ lệ từ tiếng Việt thông dụng. Chữ thật thường trên 0,15; lớp chữ hỏng thường dưới 0,05."""
    tokens = re.findall(r"[^\W\d_]+", text.lower())
    if not tokens:
        return 0.0
    return sum(t in COMMON_WORDS for t in tokens) / len(tokens)


class PdfReader:
    """Đọc một file PDF. Kết quả OCR được lưu vào data/cache nên lần chạy sau gần như tức thì."""

    def __init__(self, path, use_cache=True):
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(f"Không thấy file: {self.path}")
        digest = hashlib.sha1(self.path.read_bytes()).hexdigest()[:12]
        self.cache_dir = config.CACHE_DIR / f"{self.path.stem[:40]}_{digest}"
        self.use_cache = use_cache
        self._pdf = pdfium.PdfDocument(str(self.path))
        self._plumber = None
        self._raw_text = [self._page_text(i) for i in range(len(self._pdf))]
        self.pages = self._split_pages()
        self._words = {}

    # ------------------------------------------------------------------ trang
    def _page_text(self, i):
        text = self._pdf[i].get_textpage().get_text_bounded()
        return unicodedata.normalize("NFC", text)

    def _needs_ocr(self, text):
        return (len(text.strip()) < config.MIN_TEXT_CHARS
                or common_word_ratio(text) < config.MIN_COMMON_WORD_RATIO)

    def _split_pages(self):
        pages = []
        for i, text in enumerate(self._raw_text):
            width, height = self._pdf[i].get_size()
            scan = self._needs_ocr(text)
            # A4 ngang (842x595) là một trang bảng rộng; trang đôi là 2 tờ A4 dọc (1191x842).
            if width > 1000 and width / height > 1.2:
                half = width / 2
                for side, offset in (("L", 0.0), ("R", half)):
                    pages.append(LogicalPage(len(pages), i + 1, side, offset, half, height, scan))
            else:
                pages.append(LogicalPage(len(pages), i + 1, "", 0.0, width, height, scan))
        return pages

    def image(self, page, dpi):
        """Ảnh của trang logic (đã cắt nửa nếu là trang đôi)."""
        full = self._pdf[page.pdf_page - 1].render(scale=dpi / 72).to_pil()
        if not page.side:
            return full
        left = round(page.x_offset * dpi / 72)
        return full.crop((left, 0, left + round(page.width * dpi / 72), full.height))

    # ------------------------------------------------------------------- chữ
    def _cache_file(self, page, kind):
        return self.cache_dir / f"p{page.pdf_page:03d}{page.side}_{kind}.json"

    def _ocr_many(self, pages, fast):
        """OCR nhiều trang cùng lúc. Dựng ảnh lần lượt (pdfium không an toàn đa luồng), nhận dạng song song."""
        kind = f"fast{config.FAST_DPI}" if fast else f"best{config.BEST_DPI}"
        dpi = config.FAST_DPI if fast else config.BEST_DPI
        result, todo = {}, []
        for page in pages:
            cached = self._cache_file(page, kind)
            if self.use_cache and cached.exists():
                result[page.index] = [Word(**w) for w in json.loads(cached.read_text("utf-8"))]
            else:
                todo.append(page)
        if todo:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            with ThreadPoolExecutor(config.OCR_THREADS) as pool:
                step = config.OCR_THREADS * 2          # từng đợt nhỏ để không giữ hàng trăm ảnh trong RAM
                for start in range(0, len(todo), step):
                    batch = todo[start:start + step]
                    images = [self.image(p, dpi) for p in batch]
                    for page, words in zip(batch, pool.map(lambda im: read_words(im, dpi, fast), images)):
                        result[page.index] = words
                        data = json.dumps([asdict(w) for w in words], ensure_ascii=False)
                        self._cache_file(page, kind).write_text(data, "utf-8")
        return result

    def _text_words(self, page):
        """Từ lấy trực tiếp từ lớp chữ của PDF."""
        if self._plumber is None:
            self._plumber = pdfplumber.open(self.path)
        source = self._plumber.pages[page.pdf_page - 1]
        left, top, right, bottom = source.bbox
        if page.side:
            middle = (left + right) / 2
            left, right = (left, middle) if page.side == "L" else (middle, right)
            source = source.crop((left, top, right, bottom))
        # dedupe_chars: một số file in chồng chữ để giả in đậm, đọc ra thành "CCôônngg ttyy"
        raw = source.dedupe_chars().extract_words(x_tolerance=1.5, y_tolerance=2, keep_blank_chars=False)
        return [Word(unicodedata.normalize("NFC", w["text"]), w["x0"] - left, w["top"] - top,
                     w["x1"] - left, w["bottom"] - top) for w in raw]

    def quick_texts(self, on_progress=None):
        """Chữ của mọi trang, đủ để tìm trang cần đọc. Trang scan dùng OCR nhanh."""
        texts = {}
        scans = [p for p in self.pages if p.is_scan]
        for start in range(0, len(scans), 24):
            chunk = scans[start:start + 24]
            for index, words in self._ocr_many(chunk, fast=True).items():
                texts[index] = words_to_text(words)
            if on_progress:
                on_progress(min(start + 24, len(scans)), len(scans))
        for page in self.pages:
            if not page.is_scan:
                texts[page.index] = self._raw_text[page.pdf_page - 1]
        return [texts[p.index] for p in self.pages]

    def words(self, pages):
        """Danh sách từ của từng trang, đọc kỹ. Trả về dict {page.index: [Word]}."""
        need = [p for p in pages if p.index not in self._words]
        self._words.update(self._ocr_many([p for p in need if p.is_scan], fast=False))
        for page in need:
            if not page.is_scan:
                self._words[page.index] = self._text_words(page)
        return {p.index: self._words[p.index] for p in pages}

    def close(self):
        if self._plumber is not None:
            self._plumber.close()
        self._pdf.close()


def words_to_text(words):
    """Ghép từ thành các dòng chữ, từ cùng độ cao nằm trên một dòng."""
    from bctc.table_parser import group_lines      # nhập muộn để tránh vòng lặp import
    return "\n".join(" ".join(w.text for w in line) for line in group_lines(words))
