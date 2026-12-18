"""
ocr.py - Đọc chữ từ ảnh trang bằng Tesseract.

Dùng thư viện tesserocr (đã đóng gói sẵn Tesseract) nên không phải cài phần mềm ngoài Python.
Tesseract nhả GIL khi nhận dạng, vì vậy chạy nhiều luồng trong một tiến trình là đủ nhanh
mà không tốn RAM như chạy nhiều tiến trình.
"""
import os

os.environ.setdefault("OMP_THREAD_LIMIT", "1")   # mỗi luồng 1 nhân, tránh tranh CPU lẫn nhau

import threading
from dataclasses import dataclass

import numpy as np
import tesserocr
from PIL import Image

import config

_local = threading.local()


@dataclass(slots=True)
class Word:
    """Một từ trên trang. Tọa độ tính bằng point của PDF, gốc ở góc trên bên trái."""
    text: str
    x0: float
    top: float
    x1: float
    bottom: float
    conf: float = 100.0      # độ tin cậy 0-100; chữ lấy từ lớp chữ của PDF luôn là 100


def _api(tessdata, psm):
    """Mỗi luồng giữ một bộ nhận dạng riêng cho từng (mô hình, chế độ), không phải nạp lại."""
    cache = getattr(_local, "apis", None)
    if cache is None:
        cache = _local.apis = {}
    key = (str(tessdata), psm)
    if key not in cache:
        if not (tessdata / f"{config.OCR_LANG}.traineddata").exists():
            raise FileNotFoundError(
                f"Thiếu mô hình OCR {config.OCR_LANG}.traineddata trong {tessdata}. "
                "Hãy chạy: python tools/download_models.py")
        cache[key] = tesserocr.PyTessBaseAPI(path=str(tessdata), lang=config.OCR_LANG, psm=psm)
    return cache[key]


def remove_red(image):
    """Lấy kênh đỏ của ảnh màu: dấu mộc đỏ thành gần trắng, chữ đen giữ nguyên."""
    if image.mode == "L":
        return image
    return image.convert("RGB").getchannel("R")


def skew_angle(gray, limit=2.0, step=0.25):
    """Góc nghiêng của trang (độ). Xoay thử từng góc, góc đúng cho các dòng chữ tách bạch nhất."""
    small = gray.resize((gray.width * 700 // gray.height, 700), Image.BILINEAR)
    ink = 255 - np.asarray(small, dtype=np.uint8)
    ink = Image.fromarray(np.where(ink > 90, 255, 0).astype(np.uint8))
    best_angle, best_score = 0.0, -1.0
    for angle in np.arange(-limit, limit + step / 2, step):
        rows = np.asarray(ink.rotate(float(angle), Image.NEAREST), dtype=np.float32).sum(axis=1)
        score = float(np.square(np.diff(rows)).sum())
        if score > best_score * 1.02:        # chỉ đổi khi tốt hơn rõ rệt, tránh xoay vì nhiễu
            best_angle, best_score = float(angle), score
    return best_angle


def read_words(image, dpi, fast=False, psm=6, digits_only=False):
    """OCR một ảnh, trả về danh sách Word (tọa độ đổi về point: 72 point = 1 inch)."""
    gray = remove_red(image)
    if not fast:
        angle = skew_angle(gray)
        if abs(angle) >= 0.25:
            gray = gray.rotate(angle, Image.BICUBIC, fillcolor=255)
    api = _api(config.TESSDATA_FAST if fast else config.TESSDATA_BEST, psm)
    api.SetVariable("tessedit_char_whitelist", "0123456789.,()-" if digits_only else "")
    api.SetImage(gray)
    api.SetSourceResolution(int(dpi))
    scale = 72.0 / dpi
    words = []
    for line in api.GetTSVText(0).splitlines():
        cols = line.split("\t")
        if len(cols) < 12 or cols[0] != "5" or not cols[11].strip():   # mức 5 = từ
            continue
        left, top, width, height = (int(c) for c in cols[6:10])
        words.append(Word(cols[11].strip(), left * scale, top * scale, (left + width) * scale,
                          (top + height) * scale, float(cols[10])))
    return words
