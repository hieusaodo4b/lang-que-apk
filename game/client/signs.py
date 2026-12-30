"""12 con giáp: ô canh giờ ở mép trái màn hình và bảng thỉnh linh phù. Luật nằm ở data.SIGNS và engine._run_signs."""
from __future__ import annotations

from functools import lru_cache

import pygame

from ..art.pen import INK, WHITE
from ..core import data
from .windows import BLUE, BROWN, GREEN, MUTED, ConfirmWindow, Window, panel

CHIP = pygame.Rect(6, 192, 60, 66)             # ô canh giờ, ngay trên nút Trò chuyện


@lru_cache(maxsize=32)
def _seal(picture: pygame.Surface, size: tuple, faded: bool) -> pygame.Surface:
    picture = pygame.transform.smoothscale(picture, size) if picture.get_size() != size else picture
    if not faded:
        return picture
    grey = picture.copy()                      # tự tính từng điểm: pygame.transform.grayscale làm thủng lỗ chỗ ảnh có nền trong
    for x in range(grey.get_width()):
        for y in range(grey.get_height()):
            color = grey.get_at((x, y))
            tone = (color.r * 3 + color.g * 5 + color.b * 2) // 10
            grey.set_at((x, y), (tone, tone, tone, color.a))
    return grey


def seal(assets, key: str, size: tuple = (64, 72), faded: bool = False) -> pygame.Surface:
    """Linh phù của một con giáp; `faded` là xám màu vì chưa ai có."""
    return _seal(assets.image(f"signs/{key}"), size, faded)


def thanks(state, key: str, giver: str) -> str:
    """Linh phù đang che chở là của ai."""
    return "của bạn" if key in state.signs else f"của {giver}"


def left_words(left: float) -> str:
    return f"{int(left) // 60}:{int(left) % 60:02d}"


def draw_chip(app) -> None:
    """Canh lúc này, còn bao lâu. Linh phù xám là canh này chưa ai cho bùa."""
    ui, stats = app.ui, app.session.stats
    sign, left = stats.sign
    giver = stats.sign_giver(sign.id)
    picture = seal(app.assets, sign.id, (44, 50), not giver)
    ui.canvas.blit(picture, picture.get_rect(midtop=(CHIP.centerx, CHIP.y)))
    ui.text(left_words(left), (CHIP.centerx, CHIP.bottom - 14), 13, WHITE if giver else (206, 206, 206), INK, "center")
    if ui.hover(CHIP):
        note = f"{sign.note(sign.id in app.session.state.signs)}, nhờ linh phù {thanks(app.session.state, sign.id, giver)}" if giver else f"chưa ai có linh phù {sign.animal} nên không có bùa"
        ui.tooltip = f"Canh {sign.hour}: {note}. Bấm để xem 12 con giáp (K)"
    if ui.clicked(CHIP):
        app.open(SignWindow(app))


class SignWindow(Window):
    """12 linh phù: con nào đã có, bùa làm gì, thỉnh bằng Gold."""
    WIDE, TALL = 136, 180

    def draw(self, ui) -> None:
        area, stats, state = self.frame(ui, 872, 484, "12 con giáp"), self.session.stats, self.state
        now, left = stats.sign
        giver = stats.sign_giver(now.id)
        extra = f", riêng bạn {now.note(True).rpartition(' ')[2]}" if now.id in state.signs else ""
        words = f"Cả làng đang được: {now.note()}{extra} (linh phù {thanks(state, now.id, giver)})" if giver else f"Chưa ai có linh phù {now.animal} nên canh này không có bùa"
        ui.text(f"Canh {now.hour}, còn {left_words(left)}. {words}", (area.centerx, area.y + 2), 17, GREEN if giver else BROWN, align="center")
        for index, sign in enumerate(data.SIGNS.values()):
            rect = pygame.Rect(area.centerx - 3 * self.WIDE - 5 + index % 6 * (self.WIDE + 2), area.y + 26 + index // 6 * (self.TALL + 4), self.WIDE, self.TALL)
            mine = sign.id in state.signs
            panel(ui, rect)
            if sign is now:
                pygame.draw.rect(ui.canvas, (240, 160, 40), rect, 3, border_radius=8)
            picture = seal(ui.assets, sign.id, faded=not stats.sign_giver(sign.id))
            ui.canvas.blit(picture, picture.get_rect(midtop=(rect.centerx, rect.y + 7)))
            ui.text(f"{sign.hour} ({sign.animal})", (rect.centerx, rect.y + 81), 15, BLUE, align="center")
            for row, line in enumerate(ui.fonts.wrap(sign.note(mine), 13, self.WIDE - 14)[:2]):
                ui.text(line, (rect.centerx, rect.y + 102 + row * 16), 13, BROWN, align="center")
            if mine:
                ui.text("Đã có", (rect.centerx, rect.bottom - 30), 15, GREEN, align="center")
            elif ui.button((rect.x + 16, rect.bottom - 40, self.WIDE - 32, 32), f"{sign.gold} Gold", "green", 15, state.gold >= sign.gold):
                self.app.open(ConfirmWindow(self.app, f"Thỉnh linh phù {sign.animal} với {sign.gold} Gold? Cứ tới canh {sign.hour} là cả làng được: {sign.note()}. Riêng bạn được: {sign.note(True)}.",
                                            lambda key=sign.id: self.send({"type": "sign_buy", "sign": key}, "level"), "Thỉnh", "Thôi"))
        ui.text("Mỗi canh 10 phút. Boss cũng có thể rơi linh phù, nhưng rất hiếm. Bùa không tính khi người đánh người.", (area.centerx, area.bottom - 16), 14, MUTED, align="center")