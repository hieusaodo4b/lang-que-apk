"""Màn hình vào làng khi chơi online: đăng nhập hoặc tạo tài khoản.

File game gửi cho bạn bè đã có sẵn địa chỉ máy chủ (assets/may_chu.txt, do `server.py --dia-chi` ghi) nên họ chỉ thấy ô tên và mật khẩu.
"""
from __future__ import annotations

import json
import os

import pygame

from .. import paths
from ..core import data
from ..core.accounts import LONG, SHORT
from ..core.online import Lost, NetworkSession
from . import mobile
from .assets import Assets
from .audio import Audio
from .ui import BROWN, MUTED, SIZE, UI, Fonts

RED = (190, 40, 36)
HOME = "may_chu.txt"                          # nằm trong assets/ để được đóng gói theo game


def home() -> str:
    """Địa chỉ máy chủ có sẵn trong bản game này, rỗng nếu chưa đặt."""
    for folder in paths.ASSET_DIRS:
        try:
            return (folder / HOME).read_text(encoding="utf-8-sig").strip()
        except (OSError, ValueError):
            continue
    return ""


def _file():
    return paths.save_path().with_name("vao_lang.json")


def remembered() -> tuple[str, str]:
    """(địa chỉ, tên) của lần vào trước."""
    try:
        raw = json.loads(_file().read_text(encoding="utf-8"))
        return str(raw["address"])[:60], str(raw["name"])[:data.NAME_MAX]
    except (OSError, ValueError, KeyError, TypeError):
        return "", ""


def remember(address: str, name: str) -> None:
    try:
        target = _file()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"address": address, "name": name}, ensure_ascii=False), encoding="utf-8")
    except OSError as error:
        print(f"[vao_lang] Không ghi được: {error}")


class JoinScreen:
    def __init__(self, words: str = ""):
        """`words`: lời báo đỏ, ví dụ vừa mất kết nối."""
        pygame.init()
        pygame.key.set_repeat(380, 45)
        if paths.ANDROID:
            os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "1")
            try:
                self.screen = pygame.display.set_mode(SIZE, pygame.FULLSCREEN | pygame.SCALED)
            except pygame.error:
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(SIZE, pygame.RESIZABLE)
        pygame.display.set_caption("Làng Quê Farm Online")
        self.canvas = pygame.Surface(SIZE).convert()
        self.ui = UI(self.canvas, Fonts(paths.ASSET_DIRS), Assets(paths.ASSET_DIRS), Audio(0, 0, paths.ASSET_DIRS))
        self.keyboard = mobile.SoftKeyboard()
        place, name = remembered()
        self.fixed = home() if paths.FROZEN else ""       # chủ làng chạy từ mã nguồn thì vẫn được chọn địa chỉ
        default_place = self.fixed or place or home() or ("" if paths.ANDROID else "127.0.0.1")
        self.values = {"place": default_place, "name": name, "password": "", "again": ""}
        self.new, self.words = False, words               # đang ở phần tạo tài khoản
        self.focus = "place" if (paths.ANDROID and not default_place) else ("password" if name else "name")
        if not paths.ANDROID:
            pygame.key.start_text_input()

    def _view(self) -> pygame.Rect:
        width, height = self.screen.get_size()
        scale = min(width / SIZE[0], height / SIZE[1])
        size = max(1, int(SIZE[0] * scale)), max(1, int(SIZE[1] * scale))
        return pygame.Rect((width - size[0]) // 2, (height - size[1]) // 2, *size)

    def _to_canvas(self, pos) -> tuple[int, int]:
        view = self._view()
        return int((pos[0] - view.x) * SIZE[0] / view.w), int((pos[1] - view.y) * SIZE[1] / view.h)

    def _show(self) -> None:
        view = self._view()
        if view.size == SIZE:
            self.screen.blit(self.canvas, view)
        else:
            self.screen.fill((16, 12, 18))
            scaler = pygame.transform.scale if paths.ANDROID else pygame.transform.smoothscale
            self.screen.blit(scaler(self.canvas, view.size), view)
        pygame.display.flip()

    def _rows(self) -> list[tuple]:
        """Các ô đang hiện: (khóa, tên ô, dài nhất, gợi ý)."""
        rows = [] if self.fixed else [("place", "Địa chỉ máy chủ", 80, "127.0.0.1 nếu máy chủ ở ngay máy này")]
        rows += [("name", "Tên tài khoản", data.NAME_MAX, "Chữ và số"), ("password", "Mật khẩu", LONG, f"Ít nhất {SHORT} ký tự")]
        return rows + [("again", "Gõ lại mật khẩu", LONG, "")] if self.new else rows

    def draw(self) -> bool:
        """Trả về True khi bấm nút chính."""
        ui, rows = self.ui, self._rows()
        self.canvas.fill((122, 178, 108))
        height = 196 + 72 * len(rows)
        center = (SIZE[0] // 2, max(height // 2 + 12, SIZE[1] // 2 - 22)) if paths.ANDROID else (SIZE[0] // 2, SIZE[1] // 2 + 8)
        area, _closed = ui.window(560, height, "Tạo tài khoản" if self.new else "Đăng nhập", False, center=center)
        typed = ui.typed
        for index, (key, title, limit, hint) in enumerate(rows):
            rect = pygame.Rect(area.x + 20, area.y + 32 + index * 72, area.w - 40, 40)
            if ui.tapped(rect) or ui.clicked(rect):
                self.focus = key
            ui.text(title, (rect.x, rect.y - 25), 15, BROWN)
            if key == self.focus:
                pygame.draw.rect(self.canvas, (255, 190, 60), rect.inflate(8, 8), border_radius=9)
            ui.typed = typed if key == self.focus else []
            self.values[key] = ui.field(rect, self.values[key], limit, hint, key in ("password", "again"))
        ui.typed = typed
        top = area.y + 32 + 72 * len(rows) - 18
        for row, line in enumerate(ui.fonts.wrap(self.words, 14, area.w - 40)[:2] if self.words else ()):
            ui.text(line, (area.centerx, top + row * 19), 14, RED, align="center")
        if not self.words:
            tip = "Chạm ô để gõ, chạm nền xanh để ẩn bàn phím." if paths.ANDROID else "Bấm Tab để đổi ô, Enter để vào."
            ui.text(tip, (area.centerx, top + 4), 14, MUTED, align="center")
        if ui.button((area.x + 20, area.bottom - 54, 220, 46), "Đăng nhập" if self.new else "Tạo tài khoản", "blue", 17):
            self.new, self.words, self.values["again"] = not self.new, "", ""
            self.focus = "password" if self.values["name"] else "name"
            return False
        ready = all(self.values[key].strip() for key, *_rest in rows)
        return ui.button((area.right - 240, area.bottom - 54, 220, 46), "Tạo và vào làng" if self.new else "Vào làng", "green", 17, ready) or ready and ui.enter

    def _check(self) -> str:
        """Lỗi thấy được ngay, khỏi phải hỏi máy chủ."""
        if len(self.values["name"].strip()) < data.NAME_MIN:
            return f"Tên cần ít nhất {data.NAME_MIN} ký tự."
        if len(self.values["password"]) < SHORT:
            return f"Mật khẩu cần ít nhất {SHORT} ký tự."
        if self.new and self.values["again"] != self.values["password"]:
            return "Hai lần gõ mật khẩu không giống nhau."
        return ""

    def run(self) -> NetworkSession | None:
        """None là người chơi đóng cửa sổ."""
        clock = pygame.time.Clock()
        while True:
            self.ui.begin()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.keyboard.close()
                    return None
                if event.type == pygame.KEYDOWN and (event.key == pygame.K_ESCAPE or mobile.is_back_key(event.key)):
                    if self.keyboard.active:
                        self.keyboard.close()
                        continue
                    return None
                if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                    keys = [row[0] for row in self._rows()]
                    self.focus = keys[(keys.index(self.focus) + (-1 if event.mod & pygame.KMOD_SHIFT else 1)) % len(keys)]
                    continue
                self.ui.handle(event, self._to_canvas)
            submitted = self.draw()
            tap_pos = next((tap for tap in self.ui.taps if not isinstance(tap, int)), None)
            self.keyboard.sync(self.ui.field_rects, tap_pos, self._view(), SIZE)
            if submitted:
                self.keyboard.close()
                self.words = self._check()
                if not self.words:
                    self.words = "Đang gọi máy chủ..."
                    self.ui.begin()
                    self.draw()
                    self._show()
                    place, name = self.values["place"].strip(), self.values["name"].strip()
                    try:
                        session = NetworkSession(place, name, self.values["password"], self.new)
                    except Lost as error:
                        self.words = str(error)
                    else:
                        remember(place, name)             # chỉ nhớ địa chỉ và tên, không bao giờ ghi mật khẩu ra ổ đĩa
                        return session
            self._show()
            clock.tick(60)
