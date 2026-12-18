"""Cấu hình chung của dự án. Muốn đổi thư mục hay ngưỡng nào, chỉ sửa ở đây."""
import os
from pathlib import Path

ROOT = Path(__file__).parent
RAW_DIR = ROOT / "data" / "raw"          # PDF đầu vào, mỗi báo cáo một thư mục con
CACHE_DIR = ROOT / "data" / "cache"      # kết quả OCR đã lưu, xóa đi thì lần sau OCR lại
LABEL_DIR = ROOT / "data" / "labels"     # đáp án gán tay (bảng số và NER)
OUTPUT_DIR = ROOT / "output"             # Excel/CSV/JSON kết quả
MODEL_DIR = ROOT / "models"

# --- OCR -------------------------------------------------------------------
# Hai mô hình tiếng Việt của Tesseract: bản nhỏ để quét nhanh cả file tìm trang,
# bản đầy đủ để đọc kỹ các trang có bảng cần lấy.
TESSDATA_FAST = MODEL_DIR / "tessdata_fast"
TESSDATA_BEST = MODEL_DIR / "tessdata"
OCR_LANG = "vie"
FAST_DPI = 130
BEST_DPI = 300
OCR_THREADS = max(1, min(6, (os.cpu_count() or 4) - 2))

# --- Nhận biết lớp chữ của PDF ---------------------------------------------
MIN_TEXT_CHARS = 80          # trang có ít ký tự hơn mức này coi như ảnh scan
MIN_COMMON_WORD_RATIO = 0.07 # tỷ lệ từ tiếng Việt thông dụng; thấp hơn là lớp chữ hỏng

# --- So khớp nhãn và kiểm tra chéo ------------------------------------------
LABEL_THRESHOLD = 78         # điểm giống nhau tối thiểu (0-100) để nhận một dòng là chỉ tiêu
# Báo cáo làm tròn tới đơn vị trình bày nên tổng có thể lệch vài đơn vị ở số cuối.
ROUNDING_TOLERANCE = 3       # tính theo đơn vị trình bày của báo cáo (đồng hoặc triệu đồng)
