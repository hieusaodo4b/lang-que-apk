"""Lưu và tải `save_data.json` an toàn: ghi file tạm rồi thay thế, kèm bản dự phòng và mỗi ngày một bản sao lưu."""
from __future__ import annotations

import json
import os
import re
import shutil
from datetime import date
from pathlib import Path

from .state import PlayerState

KEEP_DAYS = 7                     # giữ bản sao lưu của mấy ngày chơi gần nhất
DAILY = re.compile(r"save_data_\d{4}-\d{2}-\d{2}\.json")


class SaveStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.backup = self.path.with_suffix(".bak")
        self.archive = self.path.parent / "sao_luu"          # save_data_<ngày>.json, và bản trước lần khôi phục gần nhất
        self.undo = self.archive / "save_data_truoc_khoi_phuc.json"
        self.notice = ""              # thông báo cho người chơi sau khi tải

    def _read(self, path: Path) -> PlayerState | None:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return PlayerState.from_dict(raw) if isinstance(raw, dict) else None

    def load(self) -> PlayerState:
        state = self._read(self.path)
        if state is not None:
            return state
        damaged = self.path.exists()
        if damaged:
            # Giữ lại file hỏng để còn cứu dữ liệu bằng tay.
            try:
                os.replace(self.path, self.path.with_suffix(".hong.json"))
            except OSError as error:
                print(f"[save] Không đổi tên được file hỏng: {error}")
        state = self._read(self.backup)
        if state is not None:
            self.notice = "File lưu bị lỗi, đã khôi phục từ bản dự phòng."
            return state
        if damaged:
            self.notice = "File lưu bị lỗi, bắt đầu trò chơi mới."
        return PlayerState()

    def save(self, state: PlayerState) -> bool:
        temp = self.path.with_suffix(".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(temp, "w", encoding="utf-8") as handle:
                json.dump(state.to_dict(), handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            if self.path.exists():
                self._keep_day()
                shutil.copyfile(self.path, self.backup)
            os.replace(temp, self.path)
            return True
        except OSError as error:
            print(f"[save] Không lưu được: {error}")
            return False

    # -------------------------------------------------- sao lưu theo ngày
    def _keep_day(self) -> None:
        """Lần lưu đầu tiên của một ngày mới: cất bản cuối cùng của ngày chơi trước, rồi bỏ bớt bản quá cũ."""
        try:
            day = date.fromtimestamp(self.path.stat().st_mtime)
            if day >= date.today():
                return
            self.archive.mkdir(exist_ok=True)
            shutil.copyfile(self.path, self.archive / f"save_data_{day}.json")
            for old in self._days()[KEEP_DAYS:]:
                old.unlink()
        except OSError as error:                  # không sao lưu được thì vẫn phải lưu game
            print(f"[save] Không sao lưu được: {error}")

    def _days(self) -> list[Path]:
        """Các bản theo ngày, mới nhất đứng trước."""
        return sorted((path for path in self.archive.glob("save_data_*.json") if DAILY.fullmatch(path.name)), reverse=True)

    def archives(self) -> list[tuple[Path, str, PlayerState]]:
        """(file, tên gọi, trạng thái) của các bản khôi phục được."""
        found = [(self.undo, "Trước khi khôi phục")] if self.undo.exists() else []
        found += [(path, "Ngày " + "/".join(reversed(path.stem.removeprefix("save_data_").split("-")))) for path in self._days()]
        return [(path, name, state) for path, name in found if (state := self._read(path)) is not None]

    def restore(self, file: Path) -> bool:
        """Quay lại một bản sao lưu; bản đang chơi được cất vào `undo` để đổi ý được."""
        state = self._read(Path(file))
        if state is None:
            return False
        try:
            if self.path.exists():
                self.archive.mkdir(exist_ok=True)
                shutil.copyfile(self.path, self.undo)
        except OSError as error:                  # chưa cất được bản đang chơi thì không đè lên nó
            print(f"[save] Không cất được bản đang chơi: {error}")
            return False
        return self.save(state)
