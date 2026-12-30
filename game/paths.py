"""Đường dẫn dùng chung cho cả bản chạy bằng Python và bản .exe."""
from __future__ import annotations

import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ
# Thư mục chứa main.py hoặc file .exe
BASE = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent.parent
# PyInstaller giải nén dữ liệu đóng gói vào thư mục này
BUNDLE = Path(getattr(sys, "_MEIPASS", BASE))

# Lệnh thử (/tien, /cap..., phím T): luôn có khi chạy từ mã nguồn; bản .exe phải có file này nằm cạnh.
CHEAT_FILE = "thu_nghiem.txt"
CHEATS = (not FROZEN and not ANDROID) or (BASE / CHEAT_FILE).is_file()

# Ưu tiên assets/ nằm cạnh .exe để thay ảnh mà không cần đóng gói lại.
ASSET_DIRS = list(dict.fromkeys((BASE / "assets", BUNDLE / "assets")))

# Xưởng hình: nơi cất đồ tự làm, và thư mục để người chơi bỏ PNG mới vào.
WORKSHOP_DIRS = [folder / "xuong" for folder in ASSET_DIRS]
INBOX = BASE / "ĐỒ MỚI LÀM"


def save_path() -> Path:
    """save_data.json cạnh game; trên Android lưu ở ANDROID_PRIVATE để không mất khi cập nhật APK."""
    if ANDROID:
        private = os.environ.get("ANDROID_PRIVATE")
        folder = (Path(private) if private else Path.home()) / "LangQueFarm"
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "save_data.json"
    probe = BASE / f".ghi_thu_{os.getpid()}"
    try:
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return BASE / "save_data.json"
    except OSError:
        return Path.home() / "LangQueFarm" / "save_data.json"
