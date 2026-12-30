"""Hàng icon phím tắt ở mép phải và bảng Thông báo (phím N): việc đang chờ và các tin vừa qua."""
from __future__ import annotations

import pygame

from ..core import barn, data
from . import menu
from .ui import BLUE, BROWN, INK, MUTED, WHITE
from .windows import ArtsWindow, PetWindow, ProfileWindow, QuestWindow, Window
from .signs import SignWindow
from .works import BookWindow

KEEP = 40                                     # giữ lại bấy nhiêu tin gần nhất
SIDE, STEP, LEFT = 36, 40, 918                # cạnh một ô, khoảng cách hai ô, mép trái của hàng


# ================================================================ việc đang chờ
def todo(session) -> list[tuple[str, str]]:
    """Những việc làm được ngay lúc này: (phím mở liên quan, câu chữ)."""
    state, now, rows = session.state, session.now(), []
    if any(entry["progress"] >= data.QUESTS[key].count and not entry["claimed"] for key, entry in state.quests.items()):
        rows.append(("Q", f"Có nhiệm vụ đã xong, gặp {data.NPCS['nam_no'].name} ở Chợ Làng nhận thưởng"))
    if any(cost <= state.active_points and index not in state.active_taken for index, (cost, _prize) in enumerate(data.ACTIVE_GIFTS)):
        rows.append(("Q", "Đủ điểm năng động để đổi quà, bấm Q rồi chọn Năng động"))
    if any(session.stats.book_ready(page) for page in data.BOOK):
        rows.append(("L", "Sổ làng có quà chưa nhận"))
    status = [plot.status(now) for plot in state.plots]
    if status.count("ready"):
        rows.append(("", f"{status.count('ready')} cây ở Nông Trại đã chín"))
    if status.count("dry"):
        rows.append(("", f"{status.count('dry')} ô đất đang khô, cần tưới"))
    for key, animals in state.pens.items():
        if any(animal["ready"] or barn.for_sale(animal) for animal in animals):
            rows.append(("", f"{data.PENS[key].name} có đồ để thu hoặc để bán"))
        if any(map(barn.hungry, animals)):
            rows.append(("", f"{data.PENS[key].name} đang đói"))
    traps = sum(trap["ready_at"] <= now for trap in state.traps)
    if traps:
        rows.append(("", f"{traps} cái lợp ở Bến Thuyền đã đầy"))
    till = sum(kiosk.till for kiosk in state.kiosks)
    if till:
        rows.append(("", f"Sạp đang giữ {data.fmt_money(till)} Thóc tiền bán hàng"))
    if state.level >= data.HUNT_LEVEL and not state.boss_wait("bamboo", now):
        rows.append(("", f"Trộm Gà đang ở Bãi Tre kênh {state.channel}"))
    if session.stats.boar_ready:
        rows.append(("", "Đủ thịt heo rừng rồi, gặp Bá hộ Tèo ở Vườn Quýt nhận thưởng"))
    return rows


class NewsWindow(Window):
    """Trên là việc đang chờ, dưới là các tin vừa qua, tin mới đứng trước."""
    MOST = 6

    def __init__(self, app):
        super().__init__(app)
        app.unread = 0
        self.rows, self.top = todo(self.session), 0

    def draw(self, ui) -> None:
        area = self.frame(ui, 700, 470, "Thông báo")
        ui.text("Việc đang chờ bạn", (area.x, area.y + 4), 17, BROWN)
        for index, (_key, text) in enumerate(self.rows[:self.MOST]):
            y = area.y + 32 + index * 24
            pygame.draw.circle(ui.canvas, (222, 120, 40), (area.x + 10, y + 11), 4)
            ui.text(text, (area.x + 24, y), 16, INK)
        if not self.rows:
            ui.text("Không có việc gì gấp, đi dạo chút đi!", (area.x + 24, area.y + 32), 16, MUTED)
        y = area.y + 188
        pygame.draw.line(ui.canvas, (206, 176, 132), (area.x, y - 6), (area.right, y - 6), 2)
        ui.text("Tin gần đây", (area.x, y), 17, BROWN)
        news, now = self.app.news[::-1], self.session.now()
        self.top = max(0, min(self.top - ui.wheel, len(news) - 7))
        for index, (when, text, bad) in enumerate(news[self.top:self.top + 7]):
            row = y + 28 + index * 25
            ago = now - when
            ui.text("vừa xong" if ago < 60 else f"{data.fmt_time(ago)} trước", (area.x + 118, row + 1), 14, MUTED, align="right")
            line = ui.fonts.wrap(text, 15, area.w - 136)
            ui.text(line[0] + ("..." if len(line) > 1 else ""), (area.x + 130, row), 15, (170, 50, 40) if bad else BLUE)
        if not news:
            ui.text("Từ lúc vào game chưa có tin nào.", (area.x + 24, y + 28), 16, MUTED)
        elif len(news) > 7:
            ui.text("Lăn chuột để xem tin cũ hơn", (area.right, y + 2), 14, MUTED, align="right")
        if ui.tapped((0, 0, 0, 0), pygame.K_n):
            self.close()


# ================================================================ hàng icon
# phím -> (chữ trên icon, tên, hình, việc mở)
SHORTCUTS = {
    pygame.K_m: ("M", "Menu", "ui/tat_menu", menu.RingWindow),
    pygame.K_b: ("B", "Túi đồ", "ui/menu_tui", menu.bag),
    pygame.K_q: ("Q", "Nhiệm vụ", "ui/tat_viec", QuestWindow),
    pygame.K_p: ("P", "Thú cưng", "ui/tat_pet", PetWindow),
    pygame.K_v: ("V", "Võ công", "ui/art_ban_nguyet", ArtsWindow),
    pygame.K_l: ("L", "Sổ làng", "ui/tat_so", BookWindow),
    pygame.K_n: ("N", "Thông báo", "ui/tat_tin", NewsWindow),
    pygame.K_c: ("C", "Hồ sơ", "", ProfileWindow),
    pygame.K_k: ("K", "12 con giáp", "", SignWindow),
}
SHOWN = tuple(key for key, entry in SHORTCUTS.items() if entry[2])


class Strip:
    """Hàng icon: bấm vào thì mở như bấm phím. Chấm đỏ là có việc hoặc tin chưa xem."""

    def __init__(self, app):
        self.app, self.marks, self.checked = app, {}, -9.0
        self._icons: dict[str, pygame.Surface] = {}

    def area(self) -> pygame.Rect:
        top = 146 if self.app.scene.weather.shown else 70      # ở Nông Trại thì nằm dưới khung thời tiết
        return pygame.Rect(LEFT - 2, top - 2, SIDE + 4, STEP * len(SHOWN))

    def _icon(self, name: str) -> pygame.Surface:
        if name not in self._icons:
            picture = self.app.assets.image(name)
            size = 26 / max(picture.get_size())
            self._icons[name] = picture if 0.85 < size < 1.2 else pygame.transform.scale_by(picture, size)
        return self._icons[name]

    def _look(self) -> None:
        """Mỗi giây xem lại một lần chỗ nào có việc."""
        now = pygame.time.get_ticks() / 1000
        if now - self.checked > 1:
            rows = [key for key, _text in todo(self.app.session)]
            self.checked, self.marks = now, {"Q": "Q" in rows, "L": "L" in rows}

    def draw(self) -> None:
        self._look()
        ui, area = self.app.ui, self.area()
        for index, key in enumerate(SHOWN):
            letter, name, picture, make = SHORTCUTS[key]
            rect = pygame.Rect(LEFT, area.y + 2 + index * STEP, SIDE, SIDE)
            pygame.draw.rect(ui.canvas, INK, rect, border_radius=8)
            pygame.draw.rect(ui.canvas, (255, 236, 160) if ui.hover(rect) else (240, 246, 226), rect.inflate(-4, -4), border_radius=6)
            icon = self._icon(picture)
            ui.canvas.blit(icon, icon.get_rect(center=rect.center))
            ui.text(letter, (rect.x + 3, rect.y - 4), 12, WHITE, INK)
            count = self.app.unread if letter == "N" else 0
            if count or self.marks.get(letter):
                pygame.draw.circle(ui.canvas, INK, (rect.right - 5, rect.y + 6), 8 if count else 6)
                pygame.draw.circle(ui.canvas, (222, 52, 44), (rect.right - 5, rect.y + 6), 7 if count else 5)
                if count:
                    ui.text(min(count, 99), (rect.right - 5, rect.y + 5), 11, WHITE, align="center")
            if ui.hover(rect):
                ui.tooltip = f"{name} ({letter})"
            if ui.clicked(rect):
                self.app.audio.play("click")
                self.app.open(make(self.app))