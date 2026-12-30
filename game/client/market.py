"""Sạp cho thuê: danh sách trắng phủ màn hình, thao tác bằng ba chữ dưới đáy. Các cửa hàng nằm ở shop.py.

Mũi tên lên xuống để chọn, Enter để làm việc ghi ở giữa, ESC để lùi một bước.
"""
from __future__ import annotations

import pygame

from ..core import data
from ..core.engine import GameEngine
from .menu import OK_KEYS, PICK, arrow
from .ui import BLUE, INK, MUTED, RED, SIZE, WHITE
from .windows import ConfirmWindow, Window, slide_in, sorted_bag, strip

SOFT = (214, 228, 255)                        # chữ phụ trên hàng đang chọn
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)


def price_text(thoc: int, gold: int = 0) -> str:
    return " + ".join(f"{data.fmt_money(amount)} {unit}" for amount, unit in ((thoc, "thóc"), (gold, "gold")) if amount)


def amount_keys(ui, x: int, y: int, value: int, top: int) -> int:
    """Hàng nút chỉnh số lượng, rộng 290: -10, -1, số, +1, +10, Tối đa. Phím lên xuống đổi 1, trái phải đổi 10."""
    change = {"up": 1, "down": -1, "right": 10, "left": -10}.get(arrow(ui), 0)
    for label, dx, width, step in (("-10", 0, 40, -10), ("-1", 44, 34, -1), ("+1", 148, 34, 1), ("+10", 186, 40, 10), ("Tối đa", 232, 58, top)):
        rect = pygame.Rect(x + dx, y, width, 26)
        pygame.draw.rect(ui.canvas, INK, rect, border_radius=6)
        pygame.draw.rect(ui.canvas, (255, 240, 170) if ui.hover(rect) else WHITE, rect.inflate(-4, -4), border_radius=4)
        ui.text(label, (rect.centerx, rect.centery - 1), 14, BLUE, align="center")
        if ui.clicked(rect):
            ui.audio.play("click")
            change = step
    value = max(1, min(top, value + change))
    ui.text(data.fmt_money(value), (x + 113, y + 12), 17, WHITE, INK, "center")
    return value


# ================================================================ danh sách phủ màn hình
class ListWindow(Window):
    dim = False
    ROW, HEAD = 52, 34

    def __init__(self, app):
        super().__init__(app)
        self.index, self.scroll, self.goal, self.born = 0, 0.0, 0.0, pygame.time.get_ticks()

    @property
    def whole(self) -> bool:
        """Trượt vào xong thì che kín, khỏi vẽ cảnh chơi phía sau."""
        return pygame.time.get_ticks() - self.born > 220

    # ---- lớp con viết lại
    def title(self) -> str:
        raise NotImplementedError

    def rows(self) -> list[str]:
        raise NotImplementedError

    def lines(self, key: str) -> tuple:
        """(dòng tên, dòng giá, ghi chú bên phải, có làm mờ không)."""
        raise NotImplementedError

    def reset(self) -> None:
        self.index, self.scroll, self.goal = 0, 0.0, 0.0

    def pick(self, index: int, total: int) -> None:
        view = 490 - self.HEAD
        self.index = max(0, min(total - 1, index))
        top = self.index * self.ROW
        self.goal = max(top - view + self.ROW, min(self.goal, top))

    def listing(self, ui, note_width=440) -> tuple[str, bool]:
        """Vẽ danh sách. Trả về (mã đang chọn, có vừa bấm lại vào đúng hàng đó không)."""
        rows, way, again = self.rows(), arrow(ui), False
        if way in ("up", "down"):
            self.pick((self.index + (1 if way == "down" else -1)) % max(1, len(rows)), len(rows))      # hết danh sách thì vòng lại đầu kia
        self.index = max(0, min(self.index, len(rows) - 1))
        area = pygame.Rect(0, self.HEAD, SIZE[0], 490 - self.HEAD)
        limit = max(0, len(rows) * self.ROW - area.h)
        self.goal = max(0.0, min(self.goal - (ui.wheel * self.ROW if ui.enabled else 0), limit))
        self.scroll += (self.goal - self.scroll) * 0.35
        if abs(self.goal - self.scroll) < 0.5:
            self.scroll = self.goal
        drift = slide_in(self.born, SIZE[0])
        pygame.draw.rect(ui.canvas, (252, 252, 254), (drift, 0, *SIZE))
        for index, key in enumerate(rows):
            rect = pygame.Rect(0, area.y + index * self.ROW - round(self.scroll), SIZE[0], self.ROW)
            seen = rect.clip(area)
            if seen.h <= 0:
                continue
            if ui.clicked(seen):
                ui.audio.play("click")
                again = index == self.index
                self.pick(index, len(rows))
            ui.canvas.set_clip(area)
            self._row(ui, rect.move(drift, 0), key, index == self.index, ui.hover(seen), note_width)
            ui.canvas.set_clip(None)
        if limit:
            whole = len(rows) * self.ROW
            pygame.draw.rect(ui.canvas, (244, 150, 48), (SIZE[0] - 4, area.y + round(area.h * self.scroll / whole), 4, round(area.h * area.h / whole)))
        pygame.draw.rect(ui.canvas, (66, 132, 232), (drift, 0, SIZE[0], 34))
        ui.text(self.title(), (drift + SIZE[0] // 2, 16), 19, WHITE, align="center")
        return rows[self.index] if rows else "", again

    def _row(self, ui, rect, key: str, chosen: bool, hot: bool, note_width: int) -> None:
        name, price, note, faded = self.lines(key)
        if chosen or hot:
            pygame.draw.rect(ui.canvas, PICK if chosen else (232, 239, 252), rect)
        pygame.draw.line(ui.canvas, (210, 210, 198), (rect.x, rect.bottom - 1), (rect.right, rect.bottom - 1), 2)
        icon = ui.assets.icon(key)
        if faded:
            icon = icon.copy()
            icon.set_alpha(120)
        ui.canvas.blit(icon, icon.get_rect(center=(rect.x + 30, rect.centery - 1)))
        ui.text(name, (rect.x + 64, rect.y + 3), 17, WHITE if chosen else MUTED if faded else BLUE)
        if price:
            ui.text(price, (rect.x + 64, rect.y + 26), 15, SOFT if chosen else MUTED if faded else BLUE)
        if note:
            parts = note.split("\n")                         # vũ khí có hai dòng: hiệu ứng rồi tới chỉ số
            for row, part in enumerate(parts):
                size = 12 if row else 14
                line = ui.fonts.wrap(part, size, note_width)[0]
                ui.text(line, (rect.x + 400, rect.y + (16 if len(parts) == 1 else 5 + row * 22)), size, SOFT if chosen else MUTED)


class PickWindow(Window):
    """Bảng lựa chọn nền đen, dòng đang chọn màu cam, nằm ở góc trái dưới."""
    dim = False
    ROW = 28

    def __init__(self, app, options: list):
        super().__init__(app)
        self.options, self.index = options, 0      # [(chữ, việc cần làm)]

    def draw(self, ui) -> None:
        way, chosen = arrow(ui), False
        if way in ("up", "down"):
            self.index = (self.index + (1 if way == "down" else -1)) % len(self.options)
        box = pygame.Rect(4, 0, 420, self.ROW * len(self.options) + 8)
        box.bottom = 488
        pygame.draw.rect(ui.canvas, (28, 32, 42), box)
        pygame.draw.rect(ui.canvas, (120, 130, 150), box, 1)
        for index, (label, _action) in enumerate(self.options):
            rect = pygame.Rect(box.x + 4, box.y + 4 + index * self.ROW, box.w - 8, self.ROW)
            if ui.clicked(rect):
                self.index, chosen = index, True
            if index == self.index:
                pygame.draw.rect(ui.canvas, (248, 156, 20), rect)
            ui.text(label, (rect.x + 8, rect.y + 3), 16, WHITE)
        if ui.softkey("middle", "Chọn") or chosen or ui.tapped((0, 0, 0, 0), *OK_KEYS):
            self.close()
            self.options[self.index][1]()
        elif ui.softkey("right", "Thôi"):
            self.back()


# ================================================================ sạp cho thuê
def rent_stall(app, index: int) -> None:
    """Dải hỏi thuê sạp; thuê xong thì biển đổi thành tên người chơi."""
    state = app.session.state
    price, moving, room = data.kiosk_rent(index, state.level), any(kiosk.rented for kiosk in state.kiosks), data.KIOSK_SLOTS[index]
    if moving:
        price = app.session.engine.kiosk_move_fee(index)

    def rent():
        def done(result):
            if not result.ok:
                app.toast(result.message, bad=True)
                return
            app.audio.play("coin")
            app.fly_money(-price)
            if moving:
                app.show_notice("Đã chuyển sạp", ("Hàng, giá, tiền bán và giờ thuê còn lại đã theo sang sạp mới.", "Sạp cũ đã trả lại cho người khác thuê.", result.message))
                return
            app.show_notice("Thuê sạp thành công", ("Bấm Quản lý để định giá và bày hàng lên sạp.",
                                                    "Khách trong làng tự ghé mua, kể cả khi bạn tắt game.",
                                                    "Hết 24 giờ, hàng ế và tiền bán được tự trả về cho bạn."))
        app.session.request({"type": "kiosk_rent", "kiosk": index}, done)
    app.open(ConfirmWindow(app, f"Chuyển sang sạp này, bày được {room} món? " + (f"Thêm {price_text(price)}. " if price else "Không mất phí. ") + "Hàng và giờ thuê đi theo, sạp cũ trả lại." if moving
                           else f"Bạn muốn thuê sạp hàng này? Giá {price_text(price)} cho 24 giờ, bày được {room} món.", rent, "OK", "Thôi"))


class StallWindow(ListWindow):
    """Cửa hàng của người chơi: mọi món trong túi và trên sạp, món nào định giá thì được bày bán."""

    def __init__(self, app, index: int):
        super().__init__(app)
        self.stall, self.room = index, data.KIOSK_SLOTS[index]
        self.saved = self.on_sale()
        self.draft = dict(self.saved)              # món -> (số lượng, đơn giá), chỉ có hiệu lực khi lưu
        self.order = [*self.saved, *(key for key in sorted_bag(self.state) if key not in self.saved and data.ITEMS[key].tradable)]

    @property
    def kiosk(self):
        return self.state.kiosks[self.stall]

    def on_sale(self) -> dict:
        goods: dict = {}
        for entry in self.kiosk.listings:
            count, price = goods.get(entry.item, (0, entry.price))
            goods[entry.item] = (count + entry.qty, price)
        return goods

    def total(self, key: str) -> int:
        """Số lượng có thể bày: trong túi cộng với đang nằm trên sạp."""
        return self.state.count(key) + sum(entry.qty for entry in self.kiosk.listings if entry.item == key)

    @property
    def dirty(self) -> bool:
        return self.draft != self.saved

    def title(self) -> str:
        return f"Cửa hàng của {self.state.name}"

    def rows(self) -> list[str]:
        return [key for key in self.order if self.total(key)]

    def lines(self, key: str) -> tuple:
        name = f"{data.ITEMS[key].name} (x{data.fmt_money(self.total(key))})"
        if key not in self.draft:
            return name, "", "", False
        count, price = self.draft[key]
        words = selling_words(key, price)
        return name, f"Định giá: {price_text(price)}, khách trả {data.fmt_money(data.kiosk_pay(price))}", f"Bày bán {data.fmt_money(min(count, self.total(key)))}. {words}", False

    def draw(self, ui) -> None:
        if not self.kiosk.rented:                  # hết hạn thuê khi đang mở
            self.close()
            return
        if not self.dirty:                         # khách vừa mua thì số trên sạp giảm theo
            self.saved = self.on_sale()
            self.draft = dict(self.saved)
        key, again = self.listing(ui)
        drift = slide_in(self.born, SIZE[0])
        ui.text(f"Bày {len(self.draft)}/{self.room} món", (drift + 12, 7), 15, WHITE)
        left = data.fmt_time(self.kiosk.rented_until - self.session.now())
        ui.text(f"Tiền bán: {data.fmt_money(self.kiosk.till)}   Còn {left}", (drift + SIZE[0] - 12, 7), 15, WHITE, align="right")
        if not key:
            ui.text("Túi chưa có gì để bán. Hãy ra Nông Trại trồng trọt nhé!", (drift + SIZE[0] // 2, 200), 18, MUTED, align="center")
        if not ui.enabled:
            return
        if key and (ui.softkey("middle", "Định giá") or again or ui.tapped((0, 0, 0, 0), *OK_KEYS)):
            if key in self.draft or len(self.draft) < self.room:
                self.app.audio.play("click")
                self.app.open(PriceWindow(self.app, self, key))
            else:
                self.app.toast(f"Sạp chỉ bày được {self.room} món. Vào Menu để bỏ bớt.", bad=True)
        elif ui.softkey("left", "Menu"):
            self.app.open(PickWindow(self.app, self._options(key)))
        elif ui.softkey("right", "Đóng"):
            self.back()

    def _options(self, key: str) -> list:
        options = [(f"Thu tiền bán hàng ({price_text(self.kiosk.till) or '0 thóc'})", self._collect)]
        if key in self.draft:
            options.append((f"Bỏ bán {data.ITEMS[key].name}", lambda: self.draft.pop(key, None)))
        if self.draft:
            options.append(("Cất hết hàng về túi", self.draft.clear))
        return options

    def _collect(self) -> None:
        money = self.kiosk.till
        self.send({"type": "kiosk_collect", "kiosk": self.stall}, "coin", lambda _result: self.app.fly_money(money))

    def back(self) -> None:
        if self.dirty and self.kiosk.rented:
            self.app.open(ConfirmWindow(self.app, "Bạn có muốn lưu không?", self._save, "OK", "Không", self.close))
        else:
            self.close()

    def _save(self) -> None:
        goods = [{"item": key, "qty": count, "price": price} for key, (count, price) in self.draft.items()]

        def done(result):
            if not result.ok:
                self.app.toast(result.message, bad=True)
                return
            self.close()
            self.app.audio.play("ok")
            self.app.open(ConfirmWindow(self.app, result.message, lambda: None, "OK", ""))
        self.session.request({"type": "kiosk_stock", "kiosk": self.stall, "goods": goods}, done)


def selling_words(key: str, price: int) -> str:
    chance = GameEngine.buy_chance(key, price)
    return ("Bán rất nhanh" if chance > 0.7 else "Bán khá đều" if chance > 0.4 else "Bán chậm" if chance > 0.12
            else "Giá quá cao, khó bán" if chance else "Đắt quá, dân làng không mua")


class PriceWindow(Window):
    """Dải xanh ở đáy để gõ giá. Bỏ trống là lấy giá gốc, số 0 là không bán món này nữa."""
    dim, toast_y = False, 400

    def __init__(self, app, stall: StallWindow, key: str):
        super().__init__(app)
        self.stall, self.key, self.born = stall, key, pygame.time.get_ticks()
        count, price = stall.draft.get(key, (stall.total(key), 0))
        self.qty, self.typed = count, str(price) if price else ""

    def draw(self, ui) -> None:
        item, limit = data.ITEMS[self.key], self.stall.total(self.key)
        if not limit or not self.stall.kiosk.rented:
            self.close()
            return
        if ui.enabled:
            for char in ui.typed:
                if char == "\b":
                    self.typed = self.typed[:-1]
                elif char in "0123456789" and len(self.typed) < 9:
                    self.typed += char
        box = pygame.Rect(6 + slide_in(self.born, 960), 402, 948, 84)
        strip(ui, box)
        ui.text(f"Định giá: {item.name}", (box.x + 14, box.y + 11), 17, WHITE)
        ui.text("Số lượng", (box.right - 316, box.y + 11), 16, WHITE, align="right")
        self.qty = amount_keys(ui, box.right - 304, box.y + 9, min(self.qty, limit), limit)
        field = pygame.Rect(box.x + 10, box.y + 42, box.w - 20, 32)
        pygame.draw.rect(ui.canvas, (40, 120, 190), field)
        pygame.draw.rect(ui.canvas, WHITE, field.inflate(-4, -4))
        price = int(self.typed) if self.typed else item.value
        blink = "|" if ui.enabled and pygame.time.get_ticks() // 450 % 2 else ""
        end = ui.text(self.typed + blink, (field.x + 8, field.y + 3), 18)
        if not self.typed:
            ui.text(f"{data.fmt_money(item.value)} (giá gốc)", (end.right + 6, field.y + 3), 18, (170, 170, 178))
        folk = price <= item.value * data.KIOSK_FOLK_LIMIT
        words, color = ("Không bán món này", MUTED) if not price else (
            f"Khách trả {data.fmt_money(data.kiosk_pay(price))} một món (thuế {data.KIOSK_TAX}%). {selling_words(self.key, price)}. Bạn thu {price_text(price * self.qty)}", MUTED if folk else RED)
        ui.text(words, (field.right - 10, field.y + 6), 15, color, align="right")
        if ui.softkey("middle", "OK") or ui.tapped((0, 0, 0, 0), *ENTER_KEYS):
            self._set(price)
        elif ui.softkey("left", "Thôi"):
            self.back()

    def _set(self, price: int) -> None:
        self.app.audio.play("click")
        if price:
            self.stall.draft[self.key] = (self.qty, price)
        else:
            self.stall.draft.pop(self.key, None)
        self.close()
