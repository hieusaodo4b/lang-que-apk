"""Trang Bảng giá của Xưởng hình (F4): đổi giá mọi món hàng, con giống, chuồng và sạp ngay trong game.

Sửa bao nhiêu món cũng được, bấm Lưu mới có hiệu lực. Giá mới nằm trong xuong.json, xem Workshop.set_price; mã nguồn không bị đụng tới.
"""
from __future__ import annotations

import copy
import math
import unicodedata

import pygame

from ..core import data
from ..core.workshop import PRICE_LIMIT, YARD
from .shop import fit_text
from .ui import BLUE, BROWN, GREEN, INK, MUTED, RED
from .windows import pager, panel, shrink

GROUPS = (*((slot, data.SLOT_NAMES[slot]) for slot in data.SLOTS), ("seed", "Hạt giống"), ("crop", "Nông sản"), ("fish", "Cá"), ("goods", "Vật phẩm"),
          ("yard", "Chuồng, sạp"), ("changed", "Đã đổi giá"))
COLUMNS, PAGE = 6, 24
SIDE = pygame.Rect(658, 122, 296, 410)
ORANGE = (206, 92, 20)
ARROWS = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -COLUMNS, pygame.K_DOWN: COLUMNS}
UNITS = {"thoc": "Thóc", "gold": "Gold", "value": "Thóc", "sell": "Thóc"}


def plain(text: str) -> str:
    """Bỏ dấu để gõ "ca chua" cũng ra Cà chua."""
    text = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(char for char in text if not unicodedata.combining(char))


def tidy(value: float) -> int:
    """Làm tròn cho giá đẹp: 1.987 thành 1.990, 8.712 thành 8.700."""
    step = 100 if value >= 2000 else 10 if value >= 200 else 1
    return max(1, min(PRICE_LIMIT, round(value / step) * step))


class PriceTable:
    def __init__(self, screen):
        self.app, self.shop, self.assets = screen.app, screen.shop, screen.assets
        self.group, self.page, self.find = GROUPS[0][0], 0, ""
        self.draft: dict[str, dict] = {}         # giá đã sửa mà chưa lưu
        self.undo: list[dict] = []
        self.mark = None                         # (mã, ô) đang gõ dở: gõ nhiều số liền nhau chỉ tính một bước hoàn tác
        self.key, self.focus, self.unit = "", "", "thoc"
        self.fresh = True                        # số gõ đầu tiên thay luôn giá cũ
        self._icons: dict[str, pygame.Surface] = {}

    # -------------------------------------------------- dữ liệu
    def now(self, key: str) -> dict:
        return self.draft.get(key) or self.shop.price(key)

    def name(self, key: str) -> str:
        group, _, name = key.partition(":")
        return (data.ITEMS[key].name if not name else f"Dựng {data.PENS[name].name.lower()}" if group == "pen"
                else f"{data.LIVESTOCK[name].name} giống" if group == "beast" else f"Thuê sạp {int(name) + 1}")

    def _in_group(self, key: str) -> bool:
        item = data.ITEMS[key]
        return self.group == (item.slot or {"material": "goods", "consumable": "goods"}.get(item.kind, item.kind))

    def keys(self) -> list[str]:
        """Các mục đang liệt kê. Có gõ chữ tìm thì tìm trong mọi nhóm."""
        if self.find:
            wanted = plain(" ".join(self.find.split()))
            return [key for key in (*data.ITEMS, *YARD) if wanted in plain(self.name(key))]
        if self.group == "yard":
            return list(YARD)
        if self.group == "changed":
            return [key for key in (*data.ITEMS, *YARD) if key in self.draft or key in self.shop.prices]
        return [key for key in data.ITEMS if self._in_group(key)]

    def change(self, key: str, values: dict, mark=None) -> None:
        if not mark or mark != self.mark:
            self.undo = [*self.undo, copy.deepcopy(self.draft)][-80:]
        self.mark = mark
        if values == self.shop.price(key):
            self.draft.pop(key, None)
        else:
            self.draft[key] = values

    def step_back(self) -> None:
        if self.undo:
            self.draft, self.mark = self.undo.pop(), None
            self.select(self.key)

    def scale(self, keys: list[str], ratio: float) -> None:
        """Tăng giảm cả danh sách: giá mua và giá bán ra cùng đổi, nên không sinh ra chỗ mua đi bán lại có lời."""
        self.mark = None
        for key in keys:
            self.change(key, {name: tidy(value * ratio) if value else 0 for name, value in self.now(key).items()}, "scale")
        self.mark = None

    def select(self, key: str) -> None:
        self.key, self.fresh, self.mark = key, True, None
        if key:
            values = self.now(key)
            self.unit = "gold" if values.get("gold") else "thoc" if values.get("thoc") or "gold" not in values else ""
            fields = self.fields(key)
            self.focus = self.focus if self.focus in (*fields, "find") else fields[0] if fields else ""

    def fields(self, key: str) -> list[str]:
        """Các ô số đang hiện: giá mua theo loại tiền đang chọn, rồi giá bán ra."""
        return [name for name in self.now(key) if name not in ("thoc", "gold") or name == self.unit]

    def save(self) -> None:
        count = len(self.draft)
        for key, values in self.draft.items():
            self.shop.set_price(key, values)
        try:
            self.shop.save()
        except OSError as error:
            self.app.toast(f"Không lưu được: {error}", bad=True, seconds=6)
            self.shop.load()                     # về lại giá trong file; phần đang sửa vẫn còn để bấm Lưu lần nữa
            return
        self.shop.apply()
        self.draft, self.undo, self.mark = {}, [], None
        self.select(self.key)
        self.app.audio.play("ok")
        self.app.toast(f"Đã lưu giá {count} món.", seconds=4)

    # -------------------------------------------------- vẽ
    def draw(self, ui) -> None:
        self.draft = {key: values for key, values in self.draft.items() if self.shop.usual(key)}      # món tự làm vừa bị xóa
        for index, (group, label) in enumerate(GROUPS):
            rect = (8 + index % 8 * 118.5, 55 + index // 8 * 33, 114, 30)
            if ui.button(rect, label, "orange" if group == self.group and not self.find else "wood", 13):
                self.group, self.page, self.find = group, 0, ""
        self._draw_find(ui)
        keys = self.keys()
        if self.key not in keys:
            self.page, self.focus = 0, "find" if self.focus == "find" and self.find else ""
            self.select(keys[0] if keys else "")
        if ui.enabled:
            self._keyboard(ui, keys)
        for x, label, ratio in ((394, "Giảm hết 10%", 0.9), (524, "Tăng hết 10%", 1.1)):
            if ui.button((x, 122, 126, 32), label, "blue", 13, bool(keys)):
                self.scale(keys, ratio)
                self.select(self.key)
        if not keys:
            ui.text("Không có món nào tên như vậy." if self.find else "Chưa đổi giá món nào.", (330, 300), 18, MUTED, align="center")
        pages = max(1, math.ceil(len(keys) / PAGE))
        self.page = min(self.page, pages - 1)
        for index, key in enumerate(keys[self.page * PAGE:(self.page + 1) * PAGE]):
            self._draw_card(ui, pygame.Rect(8 + index % COLUMNS * 107.5, 160 + index // COLUMNS * 85, 104, 82), key)
        page = pager(ui, (330, 518), self.page, pages)
        if page != self.page:
            self.page = page
            self.select(keys[page * PAGE])
        panel(ui, SIDE)
        if self.key:
            self._draw_side(ui, self.key)
        if ui.button((722, 6, 102, 36), f"Lưu {len(self.draft)} món" if self.draft else "Lưu", "green", 15, bool(self.draft)) or ui.enabled and ui.enter and self.draft:
            self.save()

    def _keyboard(self, ui, keys: list[str]) -> None:
        for code in ui.keys:
            if code in ARROWS and self.key:
                index = keys.index(self.key) + ARROWS[code]
                if 0 <= index < len(keys):
                    self.page = index // PAGE
                    self.focus = "" if self.focus == "find" else self.focus
                    self.select(keys[index])
            elif code == pygame.K_TAB and self.key:
                order = self.fields(self.key)
                if order:
                    self.focus, self.fresh = order[(order.index(self.focus) + 1) % len(order) if self.focus in order else 0], True
            elif code == pygame.K_z and pygame.key.get_mods() & pygame.KMOD_CTRL:
                self.step_back()

    def _field(self, ui, rect, name: str, text: str, limit: int, hint: str = "", digits: bool = False) -> str:
        """Ô gõ chữ; trang có nhiều ô nên chỉ ô đang chọn mới nhận phím."""
        if ui.clicked(rect):
            self.focus, self.fresh, self.mark = name, True, None
        typed, enabled, chosen = ui.typed, ui.enabled, self.focus == name
        ui.enabled = enabled and chosen
        if digits:
            ui.typed = [char for char in typed if char in "\b0123456789"]
            if ui.enabled and ui.typed and self.fresh:
                text, self.fresh = text if ui.typed[0] == "\b" else "", False
        text = ui.field(rect, text, limit, hint)
        ui.typed, ui.enabled = typed, enabled
        if chosen:
            pygame.draw.rect(ui.canvas, (240, 138, 36), rect, 3, border_radius=7)
        return text

    def _draw_find(self, ui) -> None:
        rect = pygame.Rect(8, 122, 378, 32)
        find = self._field(ui, rect, "find", self.find, 24, "Tìm tên món, không cần gõ dấu...")
        if find != self.find:
            self.find, self.page = find, 0
        if self.find and ui.button((rect.right - 34, rect.y + 4, 28, 24), "x", "red", 12):
            self.find = ""

    def _icon(self, key: str) -> pygame.Surface:
        if ":" not in key:
            return self.assets.icon(key)
        if key not in self._icons:
            group, name = key.split(":")
            picture = (self.assets.cell(f"animals/{name}", 0, 0, 6, 1) if group == "beast"
                       else self.assets.image("props/nha_ga" if name == "ga" else "props/mang_day" if group == "pen" else "buildings/stall_open"))
            self._icons[key] = shrink(picture.subsurface(picture.get_bounding_rect()), (64, 46))
        return self._icons[key]

    def _tag(self, ui, center, key: str) -> None:
        """Giá ghi dưới mỗi món: cam là vừa sửa chưa lưu, xanh dương là khác giá gốc của game."""
        values = self.now(key)
        name = next((name for name in ("gold", "thoc", "value") if values.get(name)), "")
        if "gold" in values and name == "value":
            name = ""
        words, color = data.fmt_money(values[name]) if name else "Không bán", ORANGE if key in self.draft else BLUE if key in self.shop.prices else INK if name else MUTED
        width = ui.fonts.font(14).size(words)[0]
        if name:
            coin = pygame.transform.smoothscale(self.assets.image("ui/gold" if name == "gold" else "ui/thoc"), (16, 16))
            ui.canvas.blit(coin, (center[0] - width // 2 - 11, center[1] - 8))
        ui.text(words, (center[0] + (9 if name else 0), center[1]), 14, color, align="center")

    def _draw_card(self, ui, rect, key: str) -> None:
        if ui.card(rect, key == self.key):
            self.focus = "" if self.focus == "find" else self.focus
            self.select(key)
        icon = self._icon(key)
        ui.canvas.blit(icon, icon.get_rect(center=(rect.centerx, rect.y + 27)))
        ui.text(fit_text(ui, self.name(key), 11, rect.w - 10), (rect.centerx, rect.y + 56), 11, INK, align="center")
        self._tag(ui, (rect.centerx, rect.y + 71), key)
        if ui.hover(rect):
            ui.tooltip = self.name(key)

    def _draw_side(self, ui, key: str) -> None:
        left, y, width = SIDE.x + 12, SIDE.y + 10, SIDE.w - 24
        icon, values, usual = self._icon(key), self.now(key), self.shop.usual(key)
        ui.canvas.blit(icon, icon.get_rect(center=(left + 32, y + 28)))
        lines = ui.fonts.wrap(self.name(key), 17, width - 78)[:2]
        for index, line in enumerate(lines):
            ui.text(line, (left + 76, y + 4 + index * 21), 17, INK)
        item = data.ITEMS.get(key)
        if item and "gold" in usual and item.level > 1:
            ui.text(f"Cần cấp {item.level} để mua", (left + 76, y + 6 + len(lines) * 21), 12, MUTED)
        y += 68
        if "gold" in usual:
            ui.text("Giá mua ở tiệm", (left, y), 14, BROWN)
            for index, (unit, label) in enumerate((("thoc", "Thóc"), ("gold", "Gold"), ("", "Không bán"))):
                if ui.button((left + index * 92, y + 20, 88, 28), label, "orange" if unit == self.unit else "wood", 13) and unit != self.unit:
                    self._switch(key, unit)
                    values = self.now(key)
            y += 54
        else:
            ui.text({"pen": "Tiền dựng chuồng", "beast": "Giá mua con giống", "stall": "Tiền thuê ở cấp 1, lên cấp tăng dần"}.get(key.partition(":")[0], ""), (left, y), 14, BROWN)
            y += 20 if ":" in key else 0
        for name in self.fields(key):
            if name in ("value", "sell"):
                ui.text("Giá gốc khi người chơi bán ra" if name == "value" else "Bán được khi đã lớn", (left, y), 14, BROWN)
                y += 20
            text = self._field(ui, pygame.Rect(left, y, width, 34), name, str(values[name]) if values[name] else "", 8, "0", digits=True)
            number = min(PRICE_LIMIT, int(text or 0))
            if number != values[name]:
                values = {**values, name: number}
                self.change(key, values, (key, name))
            words = f"= {data.fmt_money(number)} {UNITS[name]}" if number else "Để trống là không bán" if name in ("thoc", "gold") and "gold" in usual else "Ít nhất là 1"
            was = f"   (ban đầu {data.fmt_money(usual[name])})" if usual[name] and usual[name] != number else ""
            ui.text(words + was, (left, y + 37), 13, ORANGE if key in self.draft else MUTED)
            y += 60
        for words, color in self.notes(key):
            y = ui.paragraph(words, (left, y, width, 0), 13, color) + 3
        half = (width - 8) // 2
        if ui.button((left, SIDE.bottom - 40, half, 32), "Về ban đầu", "wood", 14, values != usual):
            self.change(key, usual)
            self.select(key)
        if ui.button((left + half + 8, SIDE.bottom - 40, half, 32), "Hoàn tác", "blue", 14, bool(self.undo)):
            self.step_back()

    def _switch(self, key: str, unit: str) -> None:
        """Đổi loại tiền. Số mới lấy theo giá gốc, chưa có thì ước 1 Gold bằng 1.000 Thóc rồi người dùng sửa lại."""
        values, usual = self.now(key), self.shop.usual(key)
        guess = {"thoc": usual["thoc"] or values["gold"] * 1000 or 1000, "gold": usual["gold"] or max(1, values["thoc"] // 1000), "": 0}[unit]
        self.change(key, {**values, "thoc": 0, "gold": 0, **({unit: guess} if unit else {})})
        self.focus = unit
        self.select(key)

    def notes(self, key: str) -> list[tuple]:
        """Lời nhắc giúp định giá: (chữ, màu). Đỏ là chỗ người chơi kiếm lời vô hạn hoặc càng làm càng lỗ."""
        def trade(item):
            return max(1, int(self.now(item)["value"] * data.SHOP_SELL_RATE))
        values, notes = self.now(key), []
        if values.get("value"):
            notes.append((f"Tiệm thu mua {data.fmt_money(trade(key))}, bày ở sạp được {data.fmt_money(values['value'])}.", MUTED))
            if 0 < values.get("thoc", 0) < values["value"]:
                notes.append(("Giá bán ra cao hơn giá mua: người chơi mua đi bán lại là có lời mãi.", RED))
        crop = next((crop for crop in data.CROPS.values() if key in (crop.seed, crop.produce)), None)
        if crop and self.now(crop.seed)["thoc"]:
            gain = round((crop.yield_min + crop.yield_max) / 2 * trade(crop.produce) - self.now(crop.seed)["thoc"])
            notes.append((f"Trồng một ô rồi bán cho tiệm: {'lãi' if gain > 0 else 'lỗ'} khoảng {data.fmt_money(abs(gain))}.", GREEN if gain > 0 else RED))
        if "sell" in values:
            beast = data.LIVESTOCK[key.partition(":")[2]]
            food = math.ceil(beast.grow / beast.meal) * beast.bite * trade(beast.food)
            gain = values["sell"] - values["thoc"] - food
            notes.append((f"Nuôi lớn rồi bán: {'lãi' if gain > 0 else 'lỗ'} khoảng {data.fmt_money(abs(gain))}, đã trừ thức ăn.", GREEN if gain > 0 else RED))
        if data.ITEMS.get(key) and data.ITEMS[key].kind == "cosmetic":
            notes.append(("Đổi giá ở đây thì chỉ số của món vẫn giữ nguyên.", MUTED))
        return notes
