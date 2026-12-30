"""Cửa sổ Bảng Vàng Ghi Danh và Bia Thi Sĩ. Thứ hạng do bộ luật tính, xem core/ranking.py."""
from __future__ import annotations

import pygame

from ..art import avatar
from .ui import BROWN, GREEN, INK, MUTED
from .windows import Window

MEDALS = ((250, 196, 52), (196, 206, 220), (222, 150, 92))      # vàng, bạc, đồng
SHOWN = 6                             # mỗi trang hiện mấy hàng
ROW = 48


def show(app, board: str) -> None:
    """Hỏi bộ luật thứ hạng mới nhất rồi mở cửa sổ. `board` là mã trong ranking.BOARDS."""
    def done(result):
        if result.ok:
            app.open({"village": BoardWindow, "poets": PoetWindow}[board](app, result.payload["pages"]))
        else:
            app.toast(result.message, bad=True)
    app.session.request({"type": "ranks", "board": board}, done)


def shown(page: dict) -> list[dict]:
    """Các hàng hiện ra: những người đứng đầu, và luôn có hàng của người chơi ở cuối nếu họ đứng thấp hơn."""
    rows = page["rows"][:SHOWN]
    return rows if page["place"] <= SHOWN else [*rows[:-1], page["rows"][page["place"] - 1]]


def _portrait(assets, look: dict, side: int = 44) -> pygame.Surface:
    picture = assets.avatar({slot: item for slot, item in look.items() if slot not in ("pet", "weapon")}, "right")
    box = pygame.Surface((46, 44), pygame.SRCALPHA)
    box.blit(picture, (23 - picture.get_width() // 2, 68 - picture.get_height() + avatar.foot(picture)))
    return pygame.transform.scale(box, (side, side * 44 // 46))


def _row(app, ui, rect, row: dict) -> None:
    ui.card(rect, row["me"], spot=False)
    spot = (rect.x + 24, rect.centery)
    if row["place"] <= len(MEDALS):
        pygame.draw.circle(ui.canvas, INK, spot, 15)
        pygame.draw.circle(ui.canvas, MEDALS[row["place"] - 1], spot, 13)
    ui.text(str(row["place"]), spot, 17, INK, align="center")
    ui.canvas.blit(_portrait(app.assets, row["look"]), (rect.x + 46, rect.y + 1))
    ui.text(row["name"] + (" (bạn)" if row["me"] else ""), (rect.x + 100, rect.centery - 11), 17, GREEN if row["me"] else INK)
    ui.text(row["text"], (rect.right - 14, rect.centery - 11), 17, BROWN, align="right")


class BoardWindow(Window):
    """Bảng Vàng Ghi Danh: năm trang Lực chiến, Danh hiệu, IQ, Thú chiến, Cấp."""

    def __init__(self, app, pages: list[dict]):
        super().__init__(app)
        self.pages, self.page = pages, 0

    def draw(self, ui) -> None:
        area = self.frame(ui, 700, 470, "Bảng Vàng Ghi Danh")
        self.page = ui.tabs(area.x, area.y + 2, [page["name"] for page in self.pages], self.page, width=(area.w - 24) // len(self.pages))
        page = self.pages[self.page]
        ui.text("Hạng", (area.x + 6, area.y + 44), 14, MUTED)
        ui.text(page["what"], (area.right - 14, area.y + 44), 14, MUTED, align="right")
        for index, row in enumerate(shown(page)):
            _row(self.app, ui, pygame.Rect(area.x, area.y + 64 + index * ROW, area.w, 44), row)
        ui.text((f"Hạng của bạn: {page['place']}. " if page["place"] > 1 else "") + page["hint"], (area.x + 4, area.bottom - 28), 15, BROWN)


class PoetWindow(Window):
    """Bia Thi Sĩ: chọn mức độ, bên trái xếp theo số câu đã giải, bên phải xếp theo thời gian."""

    def __init__(self, app, pages: list[dict]):
        super().__init__(app)
        self.pages = pages
        hunt = app.scene.hunt
        self.page = next((index for index, page in enumerate(pages) if hunt and page["mode"] == hunt.mode), 1)

    def draw(self, ui) -> None:
        area = self.frame(ui, 800, 470, "Bia Thi Sĩ")
        self.page = ui.tabs(area.x, area.y + 2, [page["name"] for page in self.pages], self.page, width=120)
        half = (area.w - 16) // 2
        for side, column in enumerate(self.pages[self.page]["columns"]):
            x = area.x + side * (half + 16)
            ui.text(column["what"], (x + half // 2, area.y + 52), 18, BROWN, align="center")
            for index, row in enumerate(shown(column)):
                _row(self.app, ui, pygame.Rect(x, area.y + 68 + index * ROW, half, 44), row)
            ui.text(column["hint"], (x + 4, area.bottom - 26), 14, BROWN)
