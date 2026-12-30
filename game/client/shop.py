"""Các cửa hàng (tạp hóa, hạt giống, quần áo, ghe đồ câu): bên trái là phòng thử đồ hoặc hình lớn của món, bên phải là lưới hàng.

Phím mũi tên dời ô chọn, đi lên quá hàng đầu thì sang hàng nhóm; Tab đổi nhóm; 1 xếp thứ tự, 2 lọc, 3 xoay người; Enter mua hoặc mặc.
"""
from __future__ import annotations

import pygame

from ..art import avatar
from ..core import data
from ..core.engine import GameEngine
from . import layers, maps
from .market import amount_keys, price_text
from .menu import OK_KEYS, PICK, arrow
from .ui import BLUE, GREEN, INK, MUTED, RED, SIZE, WHITE
from .windows import Window, slide_in, sorted_bag, strip

BAR, TABS_H = 36, 50                          # chiều cao dải tiêu đề, hàng nhóm
SIDE = pygame.Rect(8, 44, 254, 446)           # khung bên trái
GRID = pygame.Rect(270, 118, 684, 374)        # vùng lưới hàng, phần dưới dành cho ba chữ ở đáy
COLUMNS, CARD, STEP_X, STEP_Y = 5, (130, 119), 135, 125
PAGE, LINE, SKY = (240, 244, 252), (204, 214, 234), (206, 222, 250)
ORANGE, LEAF, FADE = (240, 138, 36), (226, 244, 222), (150, 156, 172)
UP, DOWN = (30, 140, 66), (206, 70, 56)
STATS = ("Tấn công", "Phòng thủ", "Sang trọng", "May mắn", "Tốc độ")
MARKS = {"": "ui/kho", "new": "", "sell": "ui/thoc", "goods": "ui/kho", "seed": "ui/lam_seed", "fishing": "ca_chep",       # hình của từng nhóm
         "face": "face_01", "hair": "hair_x3_002", "hat": "hat_non_la", "outfit": "outfit_x1", "bottom": "bottom_x3_003", "glove": "glove_m1082520",
         "shoes": "shoes_ung_do", "cape": "cape_x6", "weapon": "weapon_quat", "pet": "pet_ga"}


def fit_text(ui, text: str, size: int, width: int) -> str:
    """Cắt bớt chữ cho vừa bề rộng, thêm dấu ba chấm."""
    font = ui.fonts.font(size)
    if font.size(text)[0] <= width:
        return text
    while text and font.size(text + "...")[0] > width:
        text = text[:-1]
    return text.rstrip() + "..."


class ShopWindow(Window):
    """Cửa hàng `shop` là phần sau dấu hai chấm của mã hành động "shop:goods"; tiệm nào cũng có nhóm Bán đồ."""
    dim = False
    KINDS = (("Tất cả", ""), ("Mới về", "new"), *((data.SLOT_NAMES[slot], slot) for slot in data.SLOTS))        # các nhóm trang phục
    SHOPS = {"goods": ("Tiệm tạp hóa", (("Vật phẩm", "goods"),)), "seed": ("Tiệm hạt giống", (("Hạt giống", "seed"),)),
             "fashion": ("Cửa hàng quần áo", KINDS), "fishing": ("Ghe đồ câu", (("Đồ câu", "fishing"),))}
    ORDERS = ("Mặc định", "Giá thấp trước", "Giá cao trước", "Sang trọng nhất")
    FILTERS = ("Tất cả", "Chưa có", "Đủ tiền mua", "Đã có")

    def __init__(self, app, shop="goods", tab=None):
        super().__init__(app)
        self.name, goods = self.SHOPS[shop]
        self.TABS = (*goods, ("Bán đồ", "sell"))
        self.tab = tab if tab is not None else 1 if shop == "fashion" else 0      # tiệm quần áo mở ra ở Mới về
        self.index, self.scroll, self.goal, self.born = 0, 0.0, 0.0, pygame.time.get_ticks()
        self.on_tabs = False                       # khung chọn đang ở hàng nhóm
        self.order = self.filter = 0
        self.tried: dict[str, str] = {}            # ô -> món đang mặc thử
        self.way = "left"
        self._thumbs: dict[tuple, pygame.Surface] = {}
        self._listed: tuple = ((), [])             # (điều kiện, danh sách) của lần tính gần nhất

    @property
    def whole(self) -> bool:
        """Trượt vào xong thì che kín, khỏi vẽ cảnh chơi phía sau."""
        return pygame.time.get_ticks() - self.born > 220

    # -------------------------------------------------- hàng hóa
    @property
    def kind(self) -> str:
        return self.TABS[self.tab][1]

    @property
    def fashion(self) -> bool:
        return self.kind in ("", "new") or self.kind in data.SLOTS

    def rows(self) -> list[str]:
        """Các món của nhóm đang mở, đã lọc và xếp thứ tự."""
        if self.kind == "sell":
            return [key for key in sorted_bag(self.state) if data.ITEMS[key].tradable]
        if not self.fashion:
            return list(data.SHOP_TABS[self.kind])
        state = self.state
        about = (self.tab, self.order, self.filter, len(state.wardrobe), (state.thoc, state.gold) if self.filter == 2 else 0)
        if self._listed[0] != about:
            fresh, trying = {key: spot for spot, key in enumerate(data.NEW_ARRIVALS)}, set(self.tried.values())      # món vừa mua còn ở lại để bấm Mặc luôn
            goods = sorted(data.SHOP_TABS["fashion"], key=lambda key: fresh.get(key, len(fresh)))           # hàng mới đứng trước
            goods = [key for key in goods if self.kind in ("", data.ITEMS[key].slot) or self.kind == "new" and key in fresh]
            goods = [key for key in goods if (True, key not in state.wardrobe or key in trying, key not in state.wardrobe and self.affordable(key) or key in trying,
                                              key in state.wardrobe)[self.filter]]
            if self.order:
                goods.sort(key=(None, self._worth, lambda key: -self._worth(key), lambda key: -data.gear_values(key)[2])[self.order])
            self._listed = about, goods
        return self._listed[1]

    @staticmethod
    def _worth(key: str) -> int:
        """Giá để xếp thứ tự; món bán bằng Gold đứng trên mọi món bán bằng Thóc."""
        item = data.ITEMS[key]
        return item.buy_thoc + item.buy_gold * 1_000_000

    def affordable(self, key: str) -> bool:
        item = data.ITEMS[key]
        return self.state.thoc >= item.buy_thoc and self.state.gold >= item.buy_gold and self.state.level >= item.level

    # -------------------------------------------------- chọn
    def pick(self, index: int, total: int) -> None:
        self.index = max(0, min(total - 1, index))
        top = self.index // COLUMNS * STEP_Y
        self.goal = max(top + STEP_Y - GRID.h, min(self.goal, top))

    def wear(self, key: str) -> None:
        """Mặc thử một món. Áo liền quần và quần rời không mặc chung."""
        item = data.ITEMS[key]
        if item.kind == "cosmetic":
            self.tried[item.slot] = key
            other = "bottom" if item.full else "outfit" if item.slot == "bottom" and data.ITEMS.get(self.tried.get("outfit"), item).full else ""
            self.tried.pop(other, None)

    def turn(self, tab: int, key: str = "") -> None:
        """Sang nhóm khác, đứng ở món `key` hoặc món đang mặc thử của nhóm đó."""
        self.tab = tab % len(self.TABS)
        self.index, self.scroll, self.goal = 0, 0.0, 0.0
        rows, key = self.rows(), key or self.tried.get(self.kind, "")
        if key in rows:
            self.pick(rows.index(key), len(rows))
            self.scroll = self.goal

    def _refresh(self) -> None:
        """Đổi thứ tự hoặc bộ lọc: trở về đầu danh sách."""
        self.app.audio.play("click")
        self.index, self.scroll, self.goal = 0, 0.0, 0.0

    def look(self, key: str = "", tried=True) -> dict:
        """Bộ đồ để vẽ: đồ đang mặc, đồ đang thử rồi tới món `key`. Món nào che mất `key` thì tạm cất đi."""
        look = {**self.state.equipped, **(self.tried if tried else {})}
        item = data.ITEMS.get(key)
        if item and item.kind == "cosmetic":
            look[item.slot] = key
            top = data.ITEMS.get(look["outfit"])
            if item.slot in ("hair", "face") and not (tried and "hat" in self.tried):
                look["hat"] = ""
            if item.slot == "shoes" and look["bottom"] in layers.WHOLE_LEGS:
                look["bottom"] = ""
            if top and top.full:
                look["outfit" if item.slot == "bottom" else "bottom"] = ""
        elif self.tried.get("outfit") and data.ITEMS[self.tried["outfit"]].full:
            look["bottom"] = ""
        return look

    # -------------------------------------------------- vẽ
    def draw(self, ui) -> None:
        drift, rows = slide_in(self.born, SIZE[0]), self.rows()
        self.index = max(0, min(self.index, len(rows) - 1))
        again = self._keys(ui, rows)
        rows = self.rows()
        pygame.draw.rect(ui.canvas, PAGE, (drift, 0, *SIZE))
        again = self._grid(ui, rows, drift) or again
        self._header(ui, drift)
        self._tabs(ui, drift)
        if self.fashion:
            self._tools(ui, drift, len(rows))
        rows = self.rows()
        self.index = max(0, min(self.index, len(rows) - 1))
        key = rows[self.index] if rows else ""
        if not rows:
            words = "Túi đồ chưa có gì để bán." if self.kind == "sell" else "Không có món nào hợp với bộ lọc này."
            ui.text(words, (drift + GRID.centerx, 270), 18, MUTED, align="center")
        if not drift:
            self._side(ui, key)
        if not ui.enabled:                                         # đang mở khung thanh toán phía trên
            return
        word = self._word(key)
        if key and ((not self.on_tabs and ui.softkey("middle", word)) or again):
            self._deal(key)
        elif self.tried and ui.softkey("left", "Bỏ đồ thử"):
            self.tried.clear()
        elif ui.softkey("right", "Đóng"):
            self.back()

    def _keys(self, ui, rows) -> bool:
        """Xử lý phím. Trả về True khi vừa bấm Enter trên món đang chọn."""
        if not ui.enabled:
            return False
        way, moved = arrow(ui), self.index
        if pygame.K_TAB in ui.keys:
            ui.audio.play("click")
            self.turn(self.tab + 1)
        elif self.fashion and pygame.K_1 in ui.keys:
            self.order = (self.order + 1) % len(self.ORDERS)
            self._refresh()
        elif self.fashion and pygame.K_2 in ui.keys:
            self.filter = (self.filter + 1) % len(self.FILTERS)
            self._refresh()
        elif pygame.K_3 in ui.keys:
            self.way = "right" if self.way == "left" else "left"
        if self.on_tabs:
            if way in ("left", "right"):
                self.turn(self.tab + (1 if way == "right" else -1))
            elif way in ("up", "down") or ui.tapped((0, 0, 0, 0), *OK_KEYS):
                self.on_tabs = False
                if way == "up":                            # lên nữa thì vòng xuống cuối danh sách
                    self.pick(len(rows) - 1, len(rows))
            return False
        if way == "up" and self.index < COLUMNS:
            self.on_tabs = True
        elif way in ("left", "right"):
            self.pick(self.index + (1 if way == "right" else -1), len(rows))
        elif way in ("up", "down"):
            last = way == "down" and self.index // COLUMNS == (len(rows) - 1) // COLUMNS
            self.pick(self.index % COLUMNS if last else self.index + (COLUMNS if way == "down" else -COLUMNS), len(rows))      # xuống quá hàng cuối thì về đầu
        if self.index != moved and rows:
            self.wear(rows[self.index])
        return ui.tapped((0, 0, 0, 0), *OK_KEYS)

    def _header(self, ui, drift: int) -> None:
        pygame.draw.rect(ui.canvas, (66, 132, 232), (drift, 0, SIZE[0], BAR))
        ui.text(self.name, (drift + 14, 17), 20, WHITE, align="midleft")
        ui.text("Tab: đổi nhóm  •  Mũi tên: chọn món  •  Enter: " + ("mua, mặc" if self.fashion else "bán" if self.kind == "sell" else "mua"), (drift + 500, 18), 13, (206, 224, 255), align="center")
        x = drift + SIZE[0] - 14
        for name, amount in (("ui/gold", self.state.gold), ("ui/thoc", self.state.thoc)):
            x = ui.text(data.fmt_money(amount), (x, 5), 18, WHITE, align="right").x - 26
            ui.canvas.blit(ui.assets.image(name), (x, 6))
            x -= 16

    def _mark(self, ui, kind: str, center, size: int) -> None:
        """Hình nhỏ của một nhóm hàng."""
        x, y = center
        if kind == "":                                             # bốn ô vuông: tất cả
            for dx, dy, color in ((-9, -9, (238, 146, 52)), (1, -9, (86, 176, 74)), (-9, 1, (70, 142, 220)), (1, 1, (218, 76, 62))):
                pygame.draw.rect(ui.canvas, color, (x + dx, y + dy, 8, 8), border_radius=2)
        elif kind == "new":
            star = ((0, -12), (4, -4), (12, -3), (6, 3), (8, 11), (0, 7), (-8, 11), (-6, 3), (-12, -3), (-4, -4))
            pygame.draw.polygon(ui.canvas, (255, 196, 40), [(x + dx, y + dy) for dx, dy in star])
            pygame.draw.polygon(ui.canvas, (196, 120, 20), [(x + dx, y + dy) for dx, dy in star], 2)
        else:
            name = MARKS[kind]
            picture = ui.assets.scaled(name) if name.startswith("ui/lam") else ui.assets.image(name) if "/" in name else ui.assets.icon(name)
            key = ("mark", kind)
            if key not in self._thumbs:
                box = picture.get_bounding_rect()
                ratio = min(1.0, size / max(box.size))
                self._thumbs[key] = pygame.transform.smoothscale(picture.subsurface(box), [max(1, round(value * ratio)) for value in box.size])
            ui.canvas.blit(self._thumbs[key], self._thumbs[key].get_rect(center=center))

    def _tabs(self, ui, drift: int) -> None:
        width = min(150, GRID.w / len(self.TABS))
        pygame.draw.rect(ui.canvas, SKY, (drift + GRID.x - 4, BAR, SIZE[0] - GRID.x + 4, TABS_H))
        for index, (label, kind) in enumerate(self.TABS):
            rect = pygame.Rect(GRID.x + round(index * width), BAR + 3, round(width) - 2, TABS_H - 3)
            chosen = index == self.tab
            if chosen or ui.hover(rect):
                pygame.draw.rect(ui.canvas, PAGE if chosen else (228, 238, 254), rect.move(drift, 0), border_top_left_radius=8, border_top_right_radius=8)
            self._mark(ui, kind, (drift + rect.centerx, rect.y + 16), 26)
            size = next((size for size in (13, 12, 11) if ui.fonts.font(size).size(label)[0] <= rect.w), 10)
            ui.text(label, (drift + rect.centerx, rect.y + 38), size, BLUE if chosen else (92, 108, 146), align="center")
            if chosen:
                pygame.draw.rect(ui.canvas, ORANGE, (drift + rect.x + 6, rect.y, rect.w - 12, 3), border_radius=2)
            if chosen and self.on_tabs and ui.enabled:
                pygame.draw.rect(ui.canvas, ORANGE, rect.inflate(2, 2).move(drift, 0), 3, border_radius=8)
            if ui.clicked(rect):
                ui.audio.play("click")
                self.on_tabs = False
                self.turn(index)

    def _tools(self, ui, drift: int, total: int) -> None:
        """Dải trên lưới: xếp thứ tự, lọc, số món."""
        for x, width, label, names, value, at in ((GRID.x, 214, "Xếp: ", self.ORDERS, "order", "1"), (GRID.x + 222, 196, "Lọc: ", self.FILTERS, "filter", "2")):
            rect, now = pygame.Rect(x, 90, width, 24), getattr(self, value)
            pygame.draw.rect(ui.canvas, (150, 170, 210), rect.move(drift, 0), border_radius=12)
            pygame.draw.rect(ui.canvas, (255, 240, 176) if now else (228, 238, 254) if ui.hover(rect) else WHITE, rect.move(drift, 0).inflate(-2, -2), border_radius=11)
            ui.text(label + names[now], (drift + rect.x + 12, rect.centery - 1), 13, BLUE, align="midleft")
            ui.text(f"[{at}]", (drift + rect.right - 24, rect.centery), 11, FADE, align="center")
            if ui.clicked(rect):
                setattr(self, value, (now + 1) % len(names))
                self._refresh()
        ui.text(f"{total} món", (drift + GRID.right - 8, 93), 14, MUTED, align="right")

    def _grid(self, ui, rows, drift: int) -> bool:
        """Lưới hàng. Trả về True khi bấm lại vào món đang chọn."""
        area, again = GRID if self.fashion else pygame.Rect(GRID.x, 94, GRID.w, GRID.bottom - 94), False
        lines = -(-len(rows) // COLUMNS)
        limit = max(0, lines * STEP_Y - area.h)
        self.goal = max(0.0, min(self.goal - (ui.wheel * STEP_Y / 2 if ui.enabled else 0), limit))
        self.scroll += (self.goal - self.scroll) * 0.35
        if abs(self.goal - self.scroll) < 0.5:
            self.scroll = self.goal
        first = int(self.scroll // STEP_Y) * COLUMNS
        for index in range(first, min(len(rows), first + (area.h // STEP_Y + 2) * COLUMNS)):
            rect = pygame.Rect(area.x + index % COLUMNS * STEP_X, area.y + 2 + index // COLUMNS * STEP_Y - round(self.scroll), *CARD)
            seen = rect.clip(area)
            if seen.h <= 0:
                continue
            if ui.clicked(seen):
                ui.audio.play("click")
                again = index == self.index and not self.on_tabs
                self.on_tabs = False
                self.pick(index, len(rows))
                self.wear(rows[index])
            ui.canvas.set_clip(area)
            self._card(ui, rect.move(drift, 0), rows[index], index == self.index, ui.hover(seen))
            ui.canvas.set_clip(None)
        if limit:
            whole = lines * STEP_Y
            pygame.draw.rect(ui.canvas, LINE, (drift + SIZE[0] - 7, area.y, 5, area.h), border_radius=2)
            pygame.draw.rect(ui.canvas, ORANGE, (drift + SIZE[0] - 7, area.y + round(area.h * self.scroll / whole), 5, round(area.h * area.h / whole)), border_radius=2)
        return again

    def _status(self, key: str) -> tuple[str, tuple]:
        """Nhãn ở góc ô hàng: (chữ, màu nền)."""
        if self.kind == "sell":
            return f"x{data.fmt_money(self.state.count(key))}", (70, 142, 220)
        item = data.ITEMS[key]
        if item.kind == "cosmetic" and self.state.equipped[item.slot] == key:
            return "Đang mặc", (44, 128, 58)
        if key in self.state.wardrobe:
            return "Đã có", (86, 160, 84)
        if self.state.level < item.level:
            return f"Cấp {item.level}", (140, 144, 160)
        if key in data.NEW_ARRIVALS and self.kind != "new":
            return "Mới", (226, 84, 60)
        have = self.state.count(key) if item.kind != "cosmetic" else 0
        return (f"Có {data.fmt_money(have)}", (70, 142, 220)) if have else ("", ())

    def _card(self, ui, rect, key: str, chosen: bool, hot: bool) -> None:
        item = data.ITEMS[key]
        selling, owned = self.kind == "sell", key in self.state.wardrobe
        locked = not selling and self.state.level < item.level
        pygame.draw.rect(ui.canvas, ORANGE if chosen else (140, 168, 220) if hot else LINE, rect, border_radius=9)
        pygame.draw.rect(ui.canvas, (255, 246, 208) if chosen else LEAF if owned else WHITE, rect.inflate(-6, -6) if chosen else rect.inflate(-2, -2), border_radius=8)
        shelf = pygame.Rect(rect.x + 5, rect.y + 5, rect.w - 10, 74)
        picture = self._thumb(ui, key, shelf.size)
        if locked:
            picture = picture.copy()
            picture.set_alpha(120)
        ui.canvas.blit(picture, shelf)
        size = next((size for size in (13, 12, 11) if ui.fonts.font(size).size(item.name)[0] <= rect.w - 8), 11)
        ui.text(fit_text(ui, item.name, size, rect.w - 8), (rect.centerx, rect.y + 86), size, MUTED if locked else INK, align="center")
        thoc, gold = (GameEngine.shop_price(key), 0) if selling else (item.buy_thoc, item.buy_gold)
        words = data.fmt_money(gold or thoc)
        coin = ui.assets.image("ui/gold" if gold else "ui/thoc")
        x = rect.centerx - (ui.fonts.font(15).size(words)[0] + 22) // 2
        ui.canvas.blit(pygame.transform.smoothscale(coin, (18, 18)), (x, rect.y + 96))
        poor = not selling and not owned and (self.state.thoc < item.buy_thoc or self.state.gold < item.buy_gold)
        ui.text(words, (x + 22, rect.y + 94), 15, FADE if owned else RED if poor else BLUE)
        label, color = self._status(key)
        if label:
            width = ui.fonts.font(11).size(label)[0] + 10
            tag = pygame.Rect(rect.right - width - 4, rect.y + 4, width, 16)
            pygame.draw.rect(ui.canvas, color, tag, border_radius=8)
            ui.text(label, (tag.centerx, tag.centery - 1), 11, WHITE, align="center")

    def _thumb(self, ui, key: str, size) -> pygame.Surface:
        """Hình trong ô hàng: chính nhân vật mặc món đó, cắt đúng chỗ cần nhìn. Vật phẩm thì dùng icon."""
        item, about = data.ITEMS[key], tuple(self.state.equipped.values())
        if (key, about) in self._thumbs:
            return self._thumbs[key, about]
        if len(self._thumbs) > 700:
            self._thumbs.clear()
        picture = pygame.Surface(size, pygame.SRCALPHA)
        if item.kind != "cosmetic":
            icon = ui.assets.sharp(key, (min(96, size[0]), size[1]))
            picture.blit(icon, icon.get_rect(center=(size[0] // 2, size[1] // 2)))
        elif item.slot in ("pet", "weapon"):
            icon = ui.assets.icon(key)
            box = icon.get_bounding_rect()
            icon = pygame.transform.scale_by(icon.subsurface(box), 1.5 if max(box.size) <= 46 else 1.4)
            picture.blit(icon, icon.get_rect(center=(size[0] // 2, size[1] // 2)))
        else:
            look = self.look(key, tried=False) | {"weapon": ""}
            if item.slot != "cape":
                look["cape"] = ""
            figure = ui.assets.avatar(look, "left", 0)
            foot = figure.get_height() - avatar.foot(figure)       # hàng pixel ở mặt đất
            if item.slot in ("outfit", "bottom", "shoes", "glove"):      # từ cổ xuống chân; giày thì chỉ lấy đôi chân
                zoom, bottom = 3 if item.slot == "shoes" else 2, foot + 2
            elif item.slot == "cape":
                box = figure.get_bounding_rect(40)
                zoom, bottom = min(1.0, size[0] / box.w, size[1] / box.h), box.bottom
            else:                                                  # đầu; mũ cao thì thu nhỏ cho thấy trọn
                box = figure.get_bounding_rect(60)
                bottom = foot - 26
                zoom = min(1.6, (size[1] - 2) / (bottom - box.y), size[0] / box.w)
            shown = pygame.transform.scale_by(figure, zoom) if zoom in (2, 3) else figure if zoom == 1 else maps.grown(figure, 100, zoom)
            picture.blit(shown, (round(size[0] / 2 - shown.get_width() / 2), round(size[1] - bottom * zoom)))
            if zoom == 2:
                picture.fill((0, 0, 0, 0), (0, 0, size[0], 8))      # bỏ viền cằm còn sót ở mép trên
        self._thumbs[key, about] = picture
        return picture

    # -------------------------------------------------- bên trái
    def _side(self, ui, key: str) -> None:
        pygame.draw.rect(ui.canvas, LINE, SIDE, border_radius=10)
        pygame.draw.rect(ui.canvas, WHITE, SIDE.inflate(-2, -2), border_radius=9)
        stage = pygame.Rect(SIDE.x + 6, SIDE.y + 6, SIDE.w - 12, 226)
        pygame.draw.rect(ui.canvas, (196, 226, 250), stage, border_radius=8)
        pygame.draw.rect(ui.canvas, (176, 216, 122), (stage.x, stage.bottom - 44, stage.w, 44), border_bottom_left_radius=8, border_bottom_right_radius=8)
        item = data.ITEMS.get(key)
        if self.fashion or not item:
            self._mannequin(ui, stage, key if self.fashion else "")
        else:
            icon = ui.assets.sharp(key, (170, 150))
            pygame.draw.ellipse(ui.canvas, (138, 182, 90), (stage.centerx - 60, stage.bottom - 36, 120, 22))
            ui.canvas.blit(icon, icon.get_rect(midbottom=(stage.centerx, stage.bottom - 24)))
        y = stage.bottom + 6
        if self.fashion:
            y = self._trying(ui, y)
        if not item:
            return
        left, width = SIDE.x + 12, SIDE.w - 24
        for row in ui.fonts.wrap(item.name, 18, width)[:2]:
            ui.text(row, (left, y), 18, INK)
            y += 23
        if item.kind == "cosmetic":
            self._facts(ui, item, left, y, width)
        else:
            for line, color in self._story(item):
                for row in ui.fonts.wrap(line, 14, width):
                    ui.text(row, (left, y), 14, color)
                    y += 19
                y += 3
        self._cost(ui, item, left)

    def _mannequin(self, ui, stage, key: str) -> None:
        """Nhân vật mặc đồ đang thử: lúc đứng, lúc bước tại chỗ để thấy đồ ở mọi dáng."""
        ticks, look = pygame.time.get_ticks(), self.look(key)
        still = ui.assets.avatar(look, "left", 0)
        box, foot = still.get_bounding_rect(60), still.get_height() - avatar.foot(still)
        zoom = 3 if (foot - box.y) * 3 <= stage.h - 24 and box.w * 3 <= stage.w - 6 else 2
        step = 1 + ticks // 160 % 4 if ticks % 5000 > 2400 else 0
        picture = ui.assets.avatar(look, self.way, step, ticks % 3600 < 130, ticks // 125)
        pygame.draw.ellipse(ui.canvas, (138, 182, 90), (stage.centerx - 22 * zoom, stage.bottom - 26, 44 * zoom, 18))
        ui.canvas.set_clip(stage)
        large = pygame.transform.scale_by(picture, zoom)
        ui.canvas.blit(large, large.get_rect(midbottom=(stage.centerx, stage.bottom - 16 + avatar.foot(picture) * zoom)))
        if look.get("pet"):
            pet = pygame.transform.scale_by(ui.assets.pet(self.state.pet_skin(look["pet"]), self.way, step % 2), 2)
            ui.canvas.blit(pet, pet.get_rect(midbottom=(stage.right - 34 if self.way == "left" else stage.x + 34, stage.bottom - 10)))
        ui.canvas.set_clip(None)
        turn = pygame.Rect(stage.right - 62, stage.y + 6, 56, 22)
        pygame.draw.rect(ui.canvas, WHITE if ui.hover(turn) else (232, 242, 252), turn, border_radius=11)
        ui.text("Xoay [3]", turn.center, 12, BLUE, align="center")
        if ui.clicked(turn):
            ui.audio.play("click")
            self.way = "right" if self.way == "left" else "left"

    def _trying(self, ui, y: int) -> int:
        """Hàng icon các món đang mặc thử; bấm vào thì quay lại món đó. Mỗi hàng chứa 8 món."""
        worn = [self.tried[slot] for slot in data.SLOTS if slot in self.tried]
        if not worn:
            ui.text("Bấm vào món nào là mặc thử món đó.", (SIDE.centerx, y + 9), 12, MUTED, align="center")
            return y + 22
        size = min(30, (SIDE.w - 16) // len(worn) - 2)
        for index, key in enumerate(worn):
            rect = pygame.Rect(SIDE.x + 8 + index * (size + 2), y, size, 30)
            pygame.draw.rect(ui.canvas, ORANGE if ui.hover(rect) else LINE, rect, border_radius=6)
            pygame.draw.rect(ui.canvas, LEAF if key in self.state.wardrobe else (250, 251, 254), rect.inflate(-2, -2), border_radius=5)
            mark = ("tried", key)
            if mark not in self._thumbs:
                icon = ui.assets.icon(key)
                box = icon.get_bounding_rect()
                ratio = min(1.0, 22 / max(box.size))
                self._thumbs[mark] = pygame.transform.smoothscale(icon.subsurface(box), [max(1, round(value * ratio)) for value in box.size])
            ui.canvas.blit(self._thumbs[mark], self._thumbs[mark].get_rect(center=rect.center))
            if ui.hover(rect):
                ui.tooltip = data.ITEMS[key].name
            if ui.clicked(rect):
                ui.audio.play("click")
                self.on_tabs, self.filter = False, 0
                self.turn(next(index for index, (_label, kind) in enumerate(self.TABS) if kind == data.ITEMS[key].slot), key)
        return y + 36

    def _facts(self, ui, item, left: int, y: int, width: int) -> None:
        """Mô tả và chỉ số, kèm phần hơn kém so với món đang mặc ở cùng ô."""
        fighter = data.WEAPONS.get(item.id) or data.PETS.get(item.id)
        for row in ui.fonts.wrap(fighter.note if fighter else item.desc, 13, width)[:2]:
            ui.text(row, (left, y), 13, MUTED)
            y += 17
        y += 3
        worn = self.state.equipped[item.slot]
        mine = data.gear_values(item.id, self.state.forged.get(item.id, 0))
        now = data.gear_values(worn, self.state.forged.get(worn, 0)) if worn else (0,) * len(STATS)
        for label, value, old in zip(STATS, mine, now):
            if not value and not old:
                continue
            ui.text(label, (left, y), 13, INK)
            ui.text(str(value), (left + 104, y), 13, BLUE, align="right")
            if worn != item.id:
                gap = value - old
                ui.text(f"tăng {gap}" if gap > 0 else f"giảm {-gap}" if gap else "như cũ", (left + 116, y), 13, UP if gap > 0 else DOWN if gap else FADE)
            y += 17

    def _story(self, item) -> list[tuple]:
        """Vài dòng cần biết của một vật phẩm: (chữ, màu)."""
        lines = [(item.desc, MUTED)] if item.desc else []
        if item.heal:
            lines.append((f"Hồi {item.heal} Thể lực.", GREEN))
        crop = next((crop for crop in data.CROPS.values() if crop.seed == item.id), None)
        if crop:
            fruit = GameEngine.shop_price(crop.produce)
            lines.append((f"Thu {crop.yield_min} tới {crop.yield_max} {data.ITEMS[crop.produce].name}, tiệm mua lại {data.fmt_money(fruit)} mỗi món.", GREEN))
        if self.kind == "sell":
            lines.append((f"Bày ở sạp của mình thì bán được {data.fmt_money(item.value)} mỗi món.", GREEN))
        else:
            lines.append((f"Trong túi đang có {data.fmt_money(self.state.count(item.id))}.", INK))
        return lines

    def _cost(self, ui, item, left: int) -> None:
        """Giá ở đáy khung trái, thiếu bao nhiêu thì ghi rõ."""
        y = SIDE.bottom - 32
        pygame.draw.line(ui.canvas, LINE, (left, y - 5), (SIDE.right - 12, y - 5), 2)
        if item.id in self.state.wardrobe:
            worn = self.state.equipped[item.slot] == item.id
            ui.text("Đang mặc trên người" if worn else "Đã có trong tủ đồ", (left, y), 16, GREEN)
            return
        selling = self.kind == "sell"
        thoc, gold = (GameEngine.shop_price(item.id), 0) if selling else (item.buy_thoc, item.buy_gold)
        end = ui.money(left, y, thoc, gold, 18, BLUE)
        short = "" if selling else (f"cần cấp {item.level}" if self.state.level < item.level else
                                    f"thiếu {data.fmt_money(gold - self.state.gold)}" if self.state.gold < gold else
                                    f"thiếu {data.fmt_money(thoc - self.state.thoc)}" if self.state.thoc < thoc else "")
        if short:
            ui.text(short, (end, y + 3), 13, RED)
        elif selling:
            ui.text("mỗi món", (end, y + 3), 13, MUTED)

    # -------------------------------------------------- mua, mặc, bán
    def _word(self, key: str) -> str:
        if self.kind == "sell":
            return "Bán"
        if key and key in self.state.wardrobe:
            return "Cởi ra" if self.state.equipped[data.ITEMS[key].slot] == key else "Mặc luôn"
        return "Mua"

    def _deal(self, key: str) -> None:
        item, buying = data.ITEMS[key], self.kind != "sell"
        if buying and key in self.state.wardrobe:
            off = self.state.equipped[item.slot] == key

            def worn(_result):
                self.tried.pop(item.slot, None)
            self.send({"type": "equip", "slot": item.slot, "item": "" if off else key}, "ok", worn)
        elif buying and self.state.level < item.level:
            self.app.toast(f"Cần đạt cấp {item.level} để mua.", bad=True)
        else:
            self.app.audio.play("click")
            self.app.open(DealWindow(self.app, key, buying))


class DealWindow(Window):
    """Khung Thanh toán trượt vào giữa màn hình. Mua xong vẫn mở để mua tiếp."""
    dim, toast_y = False, 408

    def __init__(self, app, key: str, buying: bool):
        super().__init__(app)
        self.key, self.buying, self.qty, self.born = key, buying, 1, pygame.time.get_ticks()

    def draw(self, ui) -> None:
        item = data.ITEMS[self.key]
        limit = 1 if item.kind == "cosmetic" else 99 if self.buying else self.state.count(self.key)
        if not limit:
            self.close()
            return
        box = pygame.Rect(0, 0, 320, 124 if limit > 1 else 90)
        box.midbottom = (SIZE[0] // 2 + slide_in(self.born, 640), 396)
        strip(ui, box)
        ui.text("Thanh toán" if self.buying else "Bán cho tiệm", (box.centerx, box.y + 19), 17, WHITE, align="center")
        pygame.draw.line(ui.canvas, (150, 190, 216), (box.x + 50, box.y + 33), (box.right - 50, box.y + 33))
        if limit > 1:
            self.qty = amount_keys(ui, box.x + 15, box.y + 84, self.qty, limit)
        self.qty = min(self.qty, limit)
        thoc, gold = (item.buy_thoc * self.qty, item.buy_gold * self.qty) if self.buying else (GameEngine.shop_price(self.key) * self.qty, 0)
        pygame.draw.rect(ui.canvas, PICK, (box.x + 8, box.y + 42, box.w - 16, 30))
        end = ui.money(box.x + 18, box.y + 45, thoc, gold, 17, WHITE)
        if self.buying and (self.state.thoc < thoc or self.state.gold < gold):
            ui.text("không đủ", (end + 4, box.y + 47), 14, (255, 190, 170))
        bar = pygame.Rect(6 - slide_in(self.born, 960), 410, 948, 74)
        strip(ui, bar)
        many = f"{self.qty} " if limit > 1 else ""
        ui.text(f"Bạn có muốn {'mua' if self.buying else 'bán'} {many}{item.name} không?", bar.center, 18, WHITE, align="center")
        if ui.softkey("middle", "Mua" if self.buying else "Bán") or ui.tapped((0, 0, 0, 0), *OK_KEYS):
            sign = -1 if self.buying else 1

            def done(_result):
                self.app.fly_money(sign * thoc, sign * gold)
                if item.kind == "cosmetic" or not self.buying and not self.state.count(self.key):
                    self.close()
            self.send({"type": "buy" if self.buying else "sell", "item": self.key, "qty": self.qty}, "coin", done)
        elif ui.softkey("right", "Thôi"):
            self.back()
