"""Bộ công cụ giao diện kiểu immediate-mode: vẽ và nhận click trong cùng một lời gọi."""
from __future__ import annotations

import os
from pathlib import Path

import pygame

from .. import paths
from ..core import data

SIZE = (960, 540)
CORNER = (0, 0, 298, 94)                    # góc trái trên: chân dung, tên, thanh máu; bấm vào thì mở Hồ sơ
INK = (38, 24, 28)
CREAM = (255, 244, 216)
PAPER = (246, 226, 184)
BROWN = (104, 64, 36)
MUTED = (134, 100, 72)
WHITE = (255, 255, 255)
RED = (206, 52, 46)
GREEN = (44, 128, 58)
BLUE = (36, 78, 176)
OK_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e)
WAYS = {pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
        pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0)}
STYLES = {                                  # (nền, sáng, tối)
    "green": ((86, 176, 74), (142, 216, 108), (48, 116, 52)),
    "orange": ((238, 146, 52), (255, 192, 98), (170, 90, 30)),
    "red": ((218, 76, 62), (246, 130, 104), (144, 38, 40)),
    "blue": ((70, 142, 220), (128, 190, 248), (38, 88, 156)),
    "wood": ((164, 108, 62), (206, 152, 96), (106, 64, 38)),
    "off": ((176, 164, 150), (200, 190, 178), (130, 120, 110)),
}


class Fonts:
    """Font đậm có đủ dấu tiếng Việt; ưu tiên assets/fonts/*.ttf của người dùng."""

    def __init__(self, folders: list[Path]):
        windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        options = [path for folder in folders for path in sorted((folder / "fonts").glob("*.[to]tf"))]
        options += [windows / name for name in ("segoeuib.ttf", "tahomabd.ttf", "arialbd.ttf")]
        options += [Path("/system/fonts") / name for name in ("Roboto-Bold.ttf", "NotoSans-Bold.ttf", "DroidSans-Bold.ttf")]
        self.path = None
        for path in options:
            if not path.is_file():
                continue
            try:
                pygame.font.Font(str(path), 16)
            except (pygame.error, OSError) as error:
                print(f"[font] Bỏ qua {path}: {error}")
                continue
            self.path = str(path)
            break
        self._fonts: dict[int, pygame.font.Font] = {}
        self._texts: dict[tuple, pygame.Surface] = {}

    def font(self, size: int) -> pygame.font.Font:
        if size not in self._fonts:
            self._fonts[size] = pygame.font.Font(self.path, size)
        return self._fonts[size]

    def render(self, text: str, size: int, color=INK, edge=None) -> pygame.Surface:
        key = (text, size, color, edge)
        cached = self._texts.get(key)
        if cached is not None:
            return cached
        face = self.font(size).render(text, True, color)
        if edge is not None:
            width = 2 if size >= 16 else 1
            back = self.font(size).render(text, True, edge)
            picture = pygame.Surface((face.get_width() + 2 * width, face.get_height() + 2 * width),
                                     pygame.SRCALPHA)
            for dx in range(-width, width + 1):
                for dy in range(-width, width + 1):
                    if abs(dx) + abs(dy) <= width + 1:
                        picture.blit(back, (width + dx, width + dy))
            picture.blit(face, (width, width))
            face = picture
        if len(self._texts) > 900:
            self._texts.clear()
        self._texts[key] = face
        return face

    def wrap(self, text: str, size: int, width: int) -> list[str]:
        font, lines = self.font(size), []
        for paragraph in text.split("\n"):
            current = ""
            for word in paragraph.split(" "):
                trial = f"{current} {word}" if current else word
                if current and font.size(trial)[0] > width:
                    lines.append(current)
                    current = word
                else:
                    current = trial
            lines.append(current)
        return lines


class UI:
    def __init__(self, canvas: pygame.Surface, fonts: Fonts, assets, audio):
        self.canvas, self.fonts, self.assets, self.audio = canvas, fonts, assets, audio
        self.mouse = (0, 0)
        self.press = None                    # nơi nhấn chuột xuống
        self.click = None                    # nơi vừa thả chuột trong khung hình này
        self.wheel = 0
        self._dragging = False               # đang vuốt dọc trên màn hình cảm ứng
        self._drag_y = 0.0
        self._dragged = False                # đã di chuyển quá ngưỡng vuốt, không tính là click khi nhả
        self.field_rects: list[pygame.Rect] = []   # các ô nhập chữ đang hiện (để bật bàn phím ảo Android)
        self.typed: list[str] = []           # ký tự đã gõ; "\b" là xóa lùi
        self.enter = False
        self.keys: list[int] = []            # như trên nhưng chỉ phím và tính cả máy lặp phím, dùng để duyệt danh sách
        self.taps: list = []                 # phím và vị trí chuột vừa nhấn xuống trong khung hình này
        self._held: set[int] = set()         # phím đang giữ, để không tính lại khi máy lặp phím
        self.enabled = True                  # chỉ cửa sổ trên cùng được nhận click
        self.tooltip = ""
        self._panels: dict[tuple, pygame.Surface] = {}
        # khung chọn bằng phím di chuyển, xem guide()
        self.focus: tuple | None = None      # ô đang có khung
        self._owner = None                   # cửa sổ đang được dẫn
        self._spots: dict[tuple, bool] = {}  # các ô bấm được của khung hình này -> có đang sáng không
        self._start: tuple | None = None     # ô nên có khung lúc vừa mở: thẻ đang chọn
        self._main: tuple | None = None      # nút xanh lá cuối cùng: việc chính của cửa sổ
        self._fire: tuple | None = None      # ô vừa được chọn bằng Enter, coi như vừa được click
        self._moved = False                  # khung vừa sang ô khác trong khung hình này
        self._jump = False                   # vừa Enter trên thẻ kiểu pick: khung nhảy sang nút việc chính
        self._rest = (0, 0)                  # chỗ con trỏ chuột đứng ở khung hình trước

    # -------------------------------------------------- nhập liệu
    def begin(self) -> None:
        self.click, self.wheel, self.typed, self.enter, self.taps, self.keys = None, 0, [], False, [], []
        self.field_rects = []

    def handle(self, event, to_canvas) -> None:
        is_touch = bool(getattr(event, "touch", False)) or paths.ANDROID
        if event.type == pygame.MOUSEMOTION:
            pos = to_canvas(event.pos)
            if self._dragging and is_touch and self.press is not None:
                dy = pos[1] - self.mouse[1]
                if abs(pos[0] - self.press[0]) > 14 or abs(pos[1] - self.press[1]) > 14:
                    self._dragged = True
                if self._dragged:
                    self._drag_y += dy
                    while self._drag_y >= 28:
                        self.wheel += 1
                        self._drag_y -= 28
                    while self._drag_y <= -28:
                        self.wheel -= 1
                        self._drag_y += 28
            self.mouse = pos
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.mouse = self.press = to_canvas(event.pos)
            self._dragging = is_touch
            self._drag_y = 0.0
            self._dragged = False
            self.taps.append(self.press)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.mouse = to_canvas(event.pos)
            self.click = None if self._dragged else self.mouse
            self._dragging = False
            self._drag_y = 0.0
            self._dragged = False
        elif event.type == pygame.MOUSEWHEEL:
            self.wheel += event.y
        elif event.type == pygame.TEXTINPUT:
            self.typed.extend(event.text)
        elif event.type == pygame.KEYUP:
            self._held.discard(event.key)
        elif event.type == pygame.KEYDOWN:
            self.keys.append(event.key)
            if event.key not in self._held:
                self._held.add(event.key)
                self.taps.append(event.key)
            if event.key == pygame.K_BACKSPACE:
                self.typed.append("\b")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.enter = True

    def hover(self, rect) -> bool:
        return self.enabled and pygame.Rect(rect).collidepoint(self.mouse)

    def tapped(self, rect, *keys) -> bool:
        """Vừa nhấn chuột xuống trong vùng hoặc vừa nhấn phím; dùng khi cần canh đúng thời điểm."""
        return self.enabled and any(tap in keys if isinstance(tap, int) else pygame.Rect(rect).collidepoint(tap)
                                    for tap in self.taps)

    def clicked(self, rect) -> bool:
        """Click trọn vẹn (nhấn và thả) trong vùng; mỗi click chỉ được dùng một lần."""
        rect = pygame.Rect(rect)
        if self.enabled and self._fire == tuple(rect):
            self._fire = None
            return True
        if (self.enabled and self.click and self.press
                and rect.collidepoint(self.click) and rect.collidepoint(self.press)):
            self.click = None
            return True
        return False

    # -------------------------------------------------- chọn bằng phím di chuyển
    def guide(self, window) -> None:
        """Gọi trước khi vẽ cửa sổ trên cùng: phím di chuyển dời khung sang ô gần nhất, Enter là bấm vào ô đó.

        Các ô là những nút và thẻ mà cửa sổ đã vẽ ở khung hình trước. `window` là None thì thôi dẫn.
        """
        self._fire, self._moved, self._jump = None, False, False
        if window is not self._owner:
            self._owner, self.focus = window, None
        elif window and self.focus:
            for key in self.keys:
                if key in WAYS:
                    goal = self._beside(self.focus, WAYS[key])
                    if goal == self.focus and WAYS[key][1]:
                        goal = self._around(self.focus, WAYS[key][1])
                    self._moved = self._moved or goal != self.focus
                    self.focus = goal
            if self.mouse != self._rest:                      # rê chuột tới đâu thì khung theo tới đó
                self.focus = next((spot for spot in self._spots if pygame.Rect(spot).collidepoint(self.mouse)), self.focus)
            if any(tap in OK_KEYS for tap in self.taps if isinstance(tap, int)):
                self._fire = self.focus
        self._rest = self.mouse
        self._spots, self._start, self._main = {}, None, None

    def _beside(self, spot: tuple, way: tuple) -> tuple:
        """Ô gần nhất theo hướng này, ưu tiên ô thẳng hàng; không có thì đứng yên."""
        here, best, least = pygame.Rect(spot), spot, None
        for other, lit in self._spots.items():
            there = pygame.Rect(other)
            dx, dy = there.centerx - here.centerx, there.centery - here.centery
            ahead, aside = dx * way[0] + dy * way[1], abs(dx * way[1] + dy * way[0])
            if not lit or other == spot or ahead <= 0:
                continue
            if way[0]:
                gap, off = max(there.left - here.right, here.left - there.right, 0), max(there.top - here.bottom, here.top - there.bottom, -1) + 1
            else:
                gap, off = max(there.top - here.bottom, here.top - there.bottom, 0), max(there.left - here.right, here.left - there.right, -1) + 1
            if off > ahead * 2 + 60 or not gap and off:       # lệch quá xa hoặc nằm chéo ngay bên cạnh: không tính là hướng này
                continue
            cost = gap + off * 3 + aside * 0.2
            if least is None or cost < least:
                best, least = other, cost
        return best

    def _around(self, spot: tuple, way: int) -> tuple:
        """Đang ở ô đầu mà bấm lên, hoặc ô cuối mà bấm xuống: vòng sang đầu kia của cột đó."""
        here = pygame.Rect(spot)
        column = [other for other, lit in self._spots.items() if lit and other[0] < here.right and other[0] + other[2] > here.left]
        return min(column, key=lambda other: (other[1] * way, abs(other[0] + other[2] / 2 - here.centerx)), default=spot)

    def settle(self) -> None:
        """Gọi sau khi vẽ cửa sổ trên cùng: giữ khung nằm đúng trên một ô rồi vẽ khung."""
        if not self._owner or not self._spots:
            self.focus = None if not self._spots else self.focus
            return
        lit = [spot for spot, ready in self._spots.items() if ready] or list(self._spots)
        if self.focus is None:
            self.focus = self._start or lit[0]
        elif self.focus not in self._spots:                   # ô cũ vừa biến mất: sang ô gần đó nhất
            x, y = pygame.Rect(self.focus).center
            self.focus = min(lit, key=lambda spot: abs(pygame.Rect(spot).centerx - x) + abs(pygame.Rect(spot).centery - y))
        elif self._jump and self._main:
            self.focus = self._main
        rect = pygame.Rect(self.focus).inflate(6, 6)
        if pygame.time.get_ticks() // 350 % 2:
            rect.inflate_ip(2, 2)
        pygame.draw.rect(self.canvas, INK, rect.inflate(2, 2), 5, border_radius=10)
        pygame.draw.rect(self.canvas, (255, 214, 60), rect, 3, border_radius=9)

    def _spot(self, rect, ready: bool, main=False, chosen=False) -> None:
        """Ghi lại một ô bấm được của cửa sổ trên cùng."""
        if self.enabled and self._owner:
            spot = tuple(rect)
            self._spots[spot] = ready
            if chosen:
                self._start = self._start or spot
            if main and ready:
                self._main = spot

    # -------------------------------------------------- chữ
    def text(self, text, pos, size=16, color=INK, edge=None, align="left") -> pygame.Rect:
        picture = self.fonts.render(str(text), size, color, edge)
        rect = picture.get_rect()
        setattr(rect, {"left": "topleft", "center": "center", "right": "topright",
                       "midtop": "midtop", "midleft": "midleft"}[align], pos)
        self.canvas.blit(picture, rect)
        return rect

    def paragraph(self, text, rect, size=16, color=INK) -> int:
        rect = pygame.Rect(rect)
        y = rect.y
        for row in self.fonts.wrap(text, size, rect.width):
            self.text(row, (rect.x, y), size, color)
            y += self.fonts.font(size).get_linesize()
        return y

    # -------------------------------------------------- khung và nút
    def shade(self) -> None:
        veil = self._panels.get("veil")
        if veil is None:
            veil = pygame.Surface(SIZE, pygame.SRCALPHA)
            veil.fill((20, 12, 24, 120))
            self._panels["veil"] = veil
        self.canvas.blit(veil, (0, 0))

    def window(self, width, height, title, closable=True, center=(SIZE[0] // 2, SIZE[1] // 2 + 8)) -> tuple[pygame.Rect, bool]:
        """Khung gỗ nền giấy. Trả về (vùng nội dung, có bấm nút đóng không)."""
        key = (width, height)
        panel = self._panels.get(key)
        if panel is None:
            panel = pygame.Surface(key, pygame.SRCALPHA)
            full = panel.get_rect()
            for color, inset, radius in ((INK, 0, 12), ((150, 98, 52), 3, 10), ((196, 142, 82), 6, 8),
                                         ((92, 56, 32), 12, 6), (CREAM, 15, 5)):
                pygame.draw.rect(panel, color, full.inflate(-2 * inset, -2 * inset), border_radius=radius)
            for x, y in ((8, 8), (width - 12, 8), (8, height - 12), (width - 12, height - 12)):
                pygame.draw.rect(panel, (255, 220, 130), (x, y, 4, 4))
            self._panels[key] = panel
        rect = panel.get_rect(center=center)
        self.canvas.blit(panel, rect)
        label = self.fonts.render(title, 20, WHITE, INK)
        ribbon = pygame.Rect(0, 0, max(180, label.get_width() + 60), 36)
        ribbon.center = (rect.centerx, rect.y + 6)
        pygame.draw.rect(self.canvas, INK, ribbon.inflate(6, 6), border_radius=9)
        pygame.draw.rect(self.canvas, (196, 58, 48), ribbon, border_radius=7)
        pygame.draw.rect(self.canvas, (232, 104, 80), (ribbon.x + 4, ribbon.y + 3, ribbon.w - 8, 5),
                         border_radius=3)
        self.canvas.blit(label, label.get_rect(center=ribbon.center))
        closed = closable and self.button((rect.right - 40, rect.y - 6, 38, 34), "X", "red", 18, spot=False)
        return pygame.Rect(rect.x + 28, rect.y + 36, width - 56, height - 62), closed

    def button(self, rect, label, style="green", size=17, enabled=True, icon=None, spot=True) -> bool:
        """Nút bấm. `spot=False`: khung chọn bằng phím không ghé vào nút này."""
        rect = pygame.Rect(rect)
        if spot:
            self._spot(rect, enabled, main=style == "green")
        base, light, dark = STYLES[style if enabled else "off"]
        hot = enabled and self.hover(rect)
        down = hot and pygame.mouse.get_pressed()[0]
        pygame.draw.rect(self.canvas, INK, rect, border_radius=8)
        inner = rect.inflate(-4, -4)
        pygame.draw.rect(self.canvas, dark, inner, border_radius=6)
        face = pygame.Rect(inner.x, inner.y + (2 if down else 0), inner.w, inner.h - (2 if down else 4))
        pygame.draw.rect(self.canvas, light if hot else base, face, border_radius=6)
        pygame.draw.rect(self.canvas, light, (face.x + 4, face.y + 2, face.w - 8, 3), border_radius=2)
        color = WHITE if enabled else (236, 230, 222)
        picture = self.fonts.render(label, size, color, INK)
        space = picture.get_width() + (icon.get_width() + 4 if icon else 0)
        x = face.centerx - space // 2
        if icon:
            self.canvas.blit(icon, (x, face.centery - icon.get_height() // 2))
            x += icon.get_width() + 4
        self.canvas.blit(picture, (x, face.centery - picture.get_height() // 2))
        if self.clicked(rect):
            self.audio.play("click" if enabled else "error")
            return enabled
        return False

    def softkey(self, side: str, label: str, key: str = "") -> bool:
        """Một trong ba chữ ở đáy màn hình (left, middle, right), `key` là tên phím ghi nhỏ phía trên. Trả về True khi được bấm."""
        rect = pygame.Rect({"left": 0, "middle": 390, "right": 780}[side], 494, 180, 46)
        color = (255, 230, 120) if self.hover(rect) else WHITE
        pos, align = {"left": ((10, 502), "left"), "middle": ((480, 518), "center"), "right": ((950, 502), "right")}[side]
        self.text(label, pos, 21, color, INK, align)
        if key:
            self.text(key, (pos[0], pos[1] - (22 if side == "middle" else 13)), 12, (226, 236, 255), INK, align)
        if self.clicked(rect):
            self.audio.play("click")
            return True
        return False

    def tabs(self, x, y, labels: list[str], current: int, width=130) -> int:
        for index, label in enumerate(labels):
            if self.button((x + index * (width + 6), y, width, 34), label,
                           "orange" if index == current else "wood", 16):
                current = index
        return current

    def card(self, rect, selected=False, dim=False, pick=False, spot=True) -> bool:
        """Ô chọn được. Trả về True khi được click.

        `pick`: chỉ cần khung chạy tới là coi như đã chọn, Enter thì nhảy sang nút việc chính của cửa sổ.
        """
        rect = pygame.Rect(rect)
        if spot:
            self._spot(rect, True, chosen=selected)
        if pick and self.enabled and self.focus == tuple(rect):
            if self._moved and not selected:
                self.audio.play("click")
                return True
            if self._fire == self.focus:
                self._fire, self._jump = None, True
        color = (255, 236, 160) if selected else ((255, 250, 232) if self.hover(rect) else PAPER)
        if dim and not selected:
            color = (226, 212, 188)
        pygame.draw.rect(self.canvas, (222, 120, 40) if selected else (186, 144, 96), rect, border_radius=7)
        pygame.draw.rect(self.canvas, color, rect.inflate(-4, -4), border_radius=5)
        if self.clicked(rect):
            self.audio.play("click")
            return True
        return False

    def slot(self, rect, item_id="", count=None, selected=False, dim=False, spot=True) -> bool:
        rect = pygame.Rect(rect)
        hit = self.card(rect, selected, dim, spot=spot)
        if item_id:
            icon = self.assets.icon(item_id)
            if dim:
                icon = icon.copy()
                icon.set_alpha(110)
            self.canvas.blit(icon, icon.get_rect(center=rect.center))
            if count is not None:
                self.text(count, (rect.right - 3, rect.bottom - 23), 14, WHITE, INK, "right")
            if self.hover(rect):
                self.tooltip = data.ITEMS[item_id].name
        return hit

    def stepper(self, x, y, value: int, low: int, high: int, big=10) -> int:
        """Bộ chỉnh số: -big, -1, giá trị, +1, +big. Rộng 256px."""
        change = 0
        for index, (label, delta) in enumerate(((f"-{big}", -big), ("-1", -1))):
            if self.button((x + index * 46, y, 42, 32), label, "wood", 14, value > low):
                change = delta
        pygame.draw.rect(self.canvas, WHITE, (x + 94, y + 2, 68, 28), border_radius=5)
        pygame.draw.rect(self.canvas, BROWN, (x + 94, y + 2, 68, 28), 2, border_radius=5)
        self.text(data.fmt_money(value), (x + 128, y + 15), 16, INK, align="center")
        for index, (label, delta) in enumerate((("+1", 1), (f"+{big}", big))):
            if self.button((x + 168 + index * 46, y, 42, 32), label, "wood", 14, value < high):
                change = delta
        return max(low, min(high, value + change))

    def bar(self, rect, ratio: float, color=(74, 178, 240), back=(66, 50, 56)) -> None:
        rect = pygame.Rect(rect)
        pygame.draw.rect(self.canvas, INK, rect.inflate(4, 4), border_radius=4)
        pygame.draw.rect(self.canvas, back, rect, border_radius=3)
        width = int(rect.width * max(0.0, min(1.0, ratio)))
        if width:
            pygame.draw.rect(self.canvas, color, (rect.x, rect.y, width, rect.height), border_radius=3)
            pygame.draw.rect(self.canvas, WHITE, (rect.x + 2, rect.y + 1, max(1, width - 4), 2))

    def meter(self, rect, ratio: float, color, words="") -> None:
        """Thanh dày ở góc trái trên (máu, Thể lực, Nội lực): viền xanh đen, nửa trên sáng hơn, `words` ghi giữa thanh."""
        rect = pygame.Rect(rect)
        pygame.draw.rect(self.canvas, (22, 34, 58), rect, border_radius=4)
        inner = rect.inflate(-4, -4)
        pygame.draw.rect(self.canvas, (64, 62, 78), inner, border_radius=2)
        width = round(inner.w * max(0.0, min(1.0, ratio)))
        if ratio > 0:
            full = pygame.Rect(inner.x, inner.y, max(2, width), inner.h)
            light = tuple(round(value + (255 - value) * 0.38) for value in color)
            pygame.draw.rect(self.canvas, tuple(round(value * 0.8) for value in color), full, border_radius=2)
            pygame.draw.rect(self.canvas, color, (full.x, full.y, full.w, full.h - 3), border_radius=2)
            pygame.draw.rect(self.canvas, light, (full.x, full.y + 1, full.w, 3))
        if words:
            self.text(words, rect.center, 13, WHITE, INK, "center")

    def field(self, rect, value: str, limit: int, hint="", secret=False) -> str:
        """Ô nhập chữ, tương thích Unikey (nhận cả chuỗi xóa lùi rồi gõ lại). `secret`: mật khẩu, chỉ vẽ dấu sao."""
        rect = pygame.Rect(rect)
        if self.enabled:
            self.field_rects.append(rect)
        pygame.draw.rect(self.canvas, INK, rect, border_radius=7)
        pygame.draw.rect(self.canvas, WHITE, rect.inflate(-4, -4), border_radius=5)
        if self.enabled:
            for char in self.typed:
                if char == "\b":
                    value = value[:-1]
                elif char.isprintable() and len(value) < limit:
                    value += char
        blink = "|" if self.enabled and pygame.time.get_ticks() // 450 % 2 else ""
        if value or not hint:
            self.text(("*" * min(len(value), 32) if secret else value) + blink, (rect.x + 12, rect.centery - 13), 18)
        else:
            self.text(hint, (rect.x + 12, rect.centery - 13), 18, (170, 156, 142))
        return value

    def money(self, x, y, thoc=0, gold=0, size=16, color=INK) -> int:
        """Vẽ giá tiền kèm icon, trả về tọa độ x kết thúc."""
        for amount, key in ((thoc, "ui/thoc"), (gold, "ui/gold")):
            if not amount:
                continue
            icon = self.assets.image(key)
            self.canvas.blit(icon, (x, y - 1))
            x = self.text(data.fmt_money(amount), (x + 26, y), size, color).right + 10
        return x

    def draw_tooltip(self) -> None:
        if not self.tooltip:
            return
        picture = self.fonts.render(self.tooltip, 15, WHITE)
        rect = picture.get_rect(topleft=(self.mouse[0] + 16, self.mouse[1] + 18)).inflate(14, 8)
        rect.clamp_ip((4, 4, SIZE[0] - 8, SIZE[1] - 8))
        pygame.draw.rect(self.canvas, (58, 40, 44), rect, border_radius=5)
        self.canvas.blit(picture, picture.get_rect(center=rect.center))
        self.tooltip = ""
