"""Tất cả cửa sổ trong game. Mỗi cửa sổ có `draw(ui)` và đọc dữ liệu từ `app.session`."""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import datetime

import pygame

from ..art import avatar, wharf
from ..core import data
from . import charms
from .ui import BLUE, BROWN, CREAM, GREEN, INK, MUTED, RED, WHITE


class Window:
    closable = True                     # đóng được bằng ESC hoặc nút X
    dim = True                          # làm tối cảnh phía sau; False thì cửa sổ tự lo ba chữ ở đáy màn hình

    toast_y = 486                       # mép dưới của chồng thông báo khi cửa sổ này ở trên cùng
    whole = False                       # True thì cửa sổ che hết màn hình, khỏi vẽ cảnh chơi phía sau

    @property
    def guided(self) -> bool:
        """Dùng khung chọn chung bằng phím di chuyển (UI.guide). Cửa sổ không khung thì tự lo phím."""
        return self.dim

    def __init__(self, app):
        self.app, self.session = app, app.session

    @property
    def state(self):
        return self.session.state

    def close(self) -> None:
        self.app.close(self)

    def back(self) -> None:
        """ESC hoặc "Thôi": lùi một bước, mặc định là đóng luôn."""
        self.close()

    def send(self, command: dict, sound="ok", then=None) -> None:
        """Gửi lệnh, tự hiện thông báo và phát âm thanh theo kết quả."""
        def done(result):
            if result.message:
                self.app.toast(result.message, bad=not result.ok)
            if result.ok:
                self.app.audio.play(sound)
                if then:
                    then(result)
        self.session.request(command, done)

    def frame(self, ui, width, height, title) -> pygame.Rect:
        area, closed = ui.window(width, height, title, self.closable)
        if closed:
            self.close()
        return area

    def draw(self, ui) -> None:
        raise NotImplementedError


def _grid(area, columns, size, gap, count):
    for index in range(count):
        yield index, pygame.Rect(area[0] + index % columns * (size + gap),
                                 area[1] + index // columns * (size + gap), size, size)


def slide_in(born: int, distance: int, seconds=0.18) -> int:
    """Còn cách chỗ đứng bao nhiêu pixel khi trượt vào, tính từ lúc mở (pygame.time.get_ticks)."""
    left = 1 - min(1.0, (pygame.time.get_ticks() - born) / 1000 / seconds)
    return round(distance * left * left)


def strip(ui, rect) -> None:
    """Nền xanh viền trắng của dải hỏi và khung thanh toán."""
    pygame.draw.rect(ui.canvas, INK, rect, border_radius=8)
    pygame.draw.rect(ui.canvas, WHITE, rect.inflate(-4, -4), border_radius=7)
    pygame.draw.rect(ui.canvas, (74, 122, 158), rect.inflate(-8, -8), border_radius=6)


def sorted_bag(state) -> list[str]:
    """Đồ trong túi, nông sản và cá đứng trước, hạt giống đứng sau."""
    order = {"crop": 0, "fish": 1, "consumable": 2, "material": 3, "seed": 4}
    return sorted((key for key, count in state.inventory.items() if count),
                  key=lambda key: order[data.ITEMS[key].kind])


def panel(ui, rect) -> pygame.Rect:
    rect = pygame.Rect(rect)
    pygame.draw.rect(ui.canvas, (186, 144, 96), rect, border_radius=8)
    pygame.draw.rect(ui.canvas, CREAM, rect.inflate(-4, -4), border_radius=6)
    return rect


def pager(ui, center, page: int, total: int) -> int:
    """Nút lật trang; lăn chuột cũng lật."""
    page = max(0, min(page, total - 1))
    if total < 2:
        return page
    x, y = center
    if ui.button((x - 96, y - 16, 44, 32), "<", "wood", 16, page > 0) or ui.enabled and ui.wheel > 0 and page > 0:
        return page - 1
    ui.text(f"Trang {page + 1}/{total}", (x, y), 14, BROWN, align="center")
    if ui.button((x + 52, y - 16, 44, 32), ">", "wood", 16, page < total - 1) or ui.enabled and ui.wheel < 0 and page < total - 1:
        return page + 1
    return page


def shrink(picture: pygame.Surface, size) -> pygame.Surface:
    """Thu hoặc phóng cho lọt khung, phóng tối đa 2 lần."""
    ratio = min(2, size[0] / picture.get_width(), size[1] / picture.get_height())
    if ratio in (1, 2):
        return pygame.transform.scale_by(picture, ratio)
    return pygame.transform.smoothscale(picture, [max(1, round(value * ratio)) for value in picture.get_size()])


def _pages(ui, x, y, page: int, total: int) -> int:
    """Nút chuyển trang, chỉ hiện khi có nhiều hơn 1 trang."""
    if total <= 1:
        return 0
    page = min(page, total - 1)
    if ui.button((x, y, 36, 30), "<", "wood", 16, page > 0):
        page -= 1
    ui.text(f"{page + 1}/{total}", (x + 62, y + 15), 15, BROWN, align="center")
    if ui.button((x + 88, y, 36, 30), ">", "wood", 16, page < total - 1):
        page += 1
    return page


# ================================================================ bắt đầu
class CreateWindow(Window):
    closable, guided = False, False         # phím chữ dành cho ô nhập tên
    LOOKS = (("Nguyên bản", {}),
             ("Tóc bob đen", {"face": "face_01", "hair": "hair_bob_den", "outfit": "outfit_vai_nau"}),
             ("Tóc rối nâu", {"face": "face_02", "hair": "hair_dinh_nau", "outfit": "outfit_vai_nau"}),
             ("Phượng hoàng", data.TRIAL_LOOK))

    def __init__(self, app):
        super().__init__(app)
        self.name, self.look = "", 0

    def draw(self, ui) -> None:
        area = self.frame(ui, 520, 380, "Tạo nhân vật")
        ui.text("Bạn tên là gì?", (area.x + 190, area.y + 14), 18, BROWN)
        self.name = ui.field((area.x + 190, area.y + 42, 262, 44), self.name, data.NAME_MAX, "Nhập tên...")
        ui.text(f"{data.NAME_MIN} đến {data.NAME_MAX} ký tự", (area.x + 190, area.y + 92), 14, MUTED)
        for key in ui.keys if ui.enabled else ():
            if key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.look = (self.look + (1 if key == pygame.K_RIGHT else -1)) % len(self.LOOKS)
        name, look = self.LOOKS[self.look]
        ui.text(f"Kiểu: {name}", (area.x + 190, area.y + 122), 18, BROWN)
        for index, (_name, parts) in enumerate(self.LOOKS):
            rect = pygame.Rect(area.x + 190 + index * 72, area.y + 150, 68, 68)
            if ui.slot(rect, parts.get("hair", ""), selected=index == self.look):
                self.look = index
            if not parts:
                head = ui.assets.image("characters/head/head_01")
                head = head.subsurface(head.get_bounding_rect())
                ui.canvas.blit(head, head.get_rect(center=rect.center))
        preview(ui, pygame.Rect(area.x, area.y + 10, 168, 212), look)
        ready = len(self.name.strip()) >= data.NAME_MIN
        if ui.button((area.centerx - 100, area.bottom - 60, 200, 48), "Vào làng", "green", 20, ready) \
                or (ready and ui.enabled and ui.enter):
            for slot in data.SLOTS:
                self.session.request({"type": "equip", "slot": slot, "item": look.get(slot, "")})
            self.send({"type": "set_name", "name": self.name}, "level", self._start)

    def _start(self, _result) -> None:
        self.session.save()
        self.close()
        self.app.open(DialogWindow(
            self.app, "to_su",
            "Mừng con về làng! Trong túi có sẵn hạt lúa rồi đó.\n"
            "Hãy click bảng gỗ KHU VỰC để ra Nông Trại, gieo hạt, tưới nước rồi thu hoạch. "
            "Có nông sản thì đem ra sạp bán, hoặc vào Nhà HTX chế đồ.",
            [("Con đã hiểu!", None)]))


def preview(ui, rect, look, way="left", skin=str) -> None:
    """Nhân vật bước tại chỗ kèm thú cưng, phóng to 2 hoặc 3 lần tùy khung. `skin`: mã thú cưng -> mã hình của dạng đã tiến hóa."""
    pygame.draw.rect(ui.canvas, (186, 144, 96), rect, border_radius=8)
    pygame.draw.rect(ui.canvas, (176, 216, 122), rect.inflate(-4, -4), border_radius=6)
    pygame.draw.ellipse(ui.canvas, (138, 182, 90), (rect.centerx - 44, rect.bottom - 24, 88, 18))
    zoom = 3 if rect.h >= 270 and not look.get("cape") else 2
    ui.canvas.set_clip(rect.inflate(-4, -4))                 # cánh rộng không tràn ra ngoài khung
    step = 1 + pygame.time.get_ticks() // 160 % 4
    picture = ui.assets.avatar(look, way, step, beat=pygame.time.get_ticks() // 125)
    ground = rect.bottom - 8 + (avatar.foot(picture) - 3) * zoom
    picture = pygame.transform.scale_by(picture, zoom)
    ui.canvas.blit(picture, picture.get_rect(midbottom=(rect.centerx, ground)))
    if look.get("pet"):
        pet = ui.assets.pet_portrait(skin(look["pet"]), "left", 64, 60)
        ui.canvas.blit(pet, pet.get_rect(bottomright=(rect.right - 4, rect.bottom - 6)))
    ui.canvas.set_clip(None)


# ================================================================ hội thoại
class DialogWindow(Window):
    """Hội thoại với một NPC trong data.NPCS (hoặc thứ gì có `name` và `look`, xem people.py), kèm ảnh bán thân."""

    def __init__(self, app, npc, text, choices):
        super().__init__(app)
        self.npc, self.text, self.choices = data.NPCS[npc] if isinstance(npc, str) else npc, text, choices

    def draw(self, ui) -> None:
        area = self.frame(ui, 660, 300, self.npc.name)
        box = pygame.Rect(area.x, area.y + 8, 176, area.h - 8)
        pygame.draw.rect(ui.canvas, (186, 144, 96), box, border_radius=8)
        pygame.draw.rect(ui.canvas, (176, 216, 122), box.inflate(-4, -4), border_radius=6)
        inside = box.inflate(-4, -4)
        blink = pygame.time.get_ticks() % 3600 < 130
        picture = ui.assets.avatar(self.npc.look, "right", 0, blink, pygame.time.get_ticks() // 125)
        # khung lớn có thêm khoảng trống phía trên đầu, kéo lên để vừa thấy trọn mũ cao
        above = 18 if picture.get_height() == avatar.WIDE[1] else 0
        ui.canvas.set_clip(inside)
        ui.canvas.blit(pygame.transform.scale_by(picture, 3),
                       (box.centerx - picture.get_width() * 3 // 2, inside.y + 4 - above * 3))
        ui.canvas.set_clip(None)
        left = box.right + 16
        ui.paragraph(self.text, (left, area.y + 14, area.right - left, 0), 18)
        width = (area.right - left - 10 * (len(self.choices) - 1)) // len(self.choices)
        for index, (label, action) in enumerate(self.choices):
            style = "green" if index == 0 else "wood"
            if ui.button((left + index * (width + 10), area.bottom - 52, width, 44), label, style, 17):
                self.close()
                if action:
                    action()


class ConfirmWindow(Window):
    """Câu hỏi có hoặc không: dải xanh trượt vào ngang đáy màn hình. `no` rỗng thì chỉ còn một nút."""
    dim, toast_y = False, 396

    def __init__(self, app, text, on_yes, yes="Đồng ý", no="Không", on_no=None):
        super().__init__(app)
        self.text, self.on_yes, self.yes, self.born = text, on_yes, yes, pygame.time.get_ticks()
        self.no, self.on_no = no, on_no

    def draw(self, ui) -> None:
        lines = ui.fonts.wrap(self.text, 18, 860)
        height = 26 * len(lines) + 38
        rect = pygame.Rect(6 + slide_in(self.born, 960), 484 - height, 948, height)
        strip(ui, rect)
        for row, line in enumerate(lines):
            ui.text(line, (rect.centerx, rect.y + 32 + row * 26), 18, WHITE, align="center")
        if ui.softkey("middle", self.yes) or (ui.enabled and ui.enter):
            self.close()
            self.on_yes()
        elif self.no and ui.softkey("right", self.no):
            self.back()
            if self.on_no:
                self.on_no()


# ================================================================ HTX
class CraftWindow(Window):
    PER_PAGE = 8

    def __init__(self, app):
        super().__init__(app)
        self.selected, self.times, self.page = next(iter(data.RECIPES)), 1, 0

    def draw(self, ui) -> None:
        area = self.frame(ui, 780, 440, "Nhà HTX - Chế tạo")
        if ui.button((area.x + 246, area.bottom - 30, 102, 34), "Rèn vũ khí", "orange", 14):
            self.close()
            self.app.open(ForgeWindow(self.app))
        recipes = list(data.RECIPES.values())
        self.page = _pages(ui, area.x + 112, area.bottom - 28, self.page, -(-len(recipes) // self.PER_PAGE))
        shown = recipes[self.page * self.PER_PAGE:(self.page + 1) * self.PER_PAGE]
        for index, recipe in enumerate(shown):
            rect = pygame.Rect(area.x + index % 2 * 178, area.y + 2 + index // 2 * 82, 170, 76)
            item = data.ITEMS[recipe.result]
            locked = self.state.level < recipe.level
            if ui.card(rect, recipe.id == self.selected, locked, pick=True):
                self.selected, self.times = recipe.id, 1
            ui.canvas.blit(ui.assets.icon(item.id), (rect.x + 8, rect.y + 14))
            for row, line in enumerate(ui.fonts.wrap(item.name, 15, 104)[:2]):
                ui.text(line, (rect.x + 62, rect.y + 10 + row * 18), 15)
            note = f"Cần Lv.{recipe.level}" if locked else "Đã có" if item.id in self.state.wardrobe else ""
            if note:
                ui.text(note, (rect.x + 62, rect.bottom - 24), 13, RED if locked else GREEN)
        side = pygame.Rect(area.x + 376, area.y + 8, area.w - 376, area.h - 8)
        recipe = data.RECIPES[self.selected]
        item = data.ITEMS[recipe.result]
        ui.slot((side.x, side.y, 72, 72), item.id, spot=False)
        ui.text(f"{item.name} x{recipe.amount}" if recipe.amount > 1 else item.name, (side.x + 86, side.y + 4), 20)
        ui.paragraph(item.desc if item.kind != "cosmetic" else data.gear_note(item.id),
                     (side.x + 86, side.y + 32, side.w - 86, 0), 15, MUTED)
        ui.text("Nguyên liệu", (side.x, side.y + 88), 17, BROWN)
        price = (self.session.stats.get_equipment_cost(recipe.thoc) if item.kind == "cosmetic" else recipe.thoc) * self.times
        enough = self.state.thoc >= price
        y = side.y + 114
        for need, amount in recipe.needs.items():
            have, want = self.state.count(need), amount * self.times
            enough = enough and have >= want
            ui.canvas.blit(ui.assets.icon(need), (side.x, y))
            ui.text(data.ITEMS[need].name, (side.x + 58, y + 12), 17)
            ui.text(f"{have}/{want}", (side.right, y + 12), 18, GREEN if have >= want else RED, align="right")
            y += 52 if len(recipe.needs) < 3 else 44
        ui.text(f"Nhận {self.session.stats.get_exp(recipe.exp * self.times)} EXP", (side.x, y + 6), 16, BLUE)
        if recipe.thoc:
            ui.text("Công thợ:", (side.x + 150, y + 6), 16, BROWN)
            ui.money(side.x + 230, y + 6, price, size=16)
        owned = item.id in self.state.wardrobe
        if item.kind != "cosmetic":
            self.times = ui.stepper(side.x, side.bottom - 92, self.times, 1, 99)
        locked = self.state.level < recipe.level
        cost = data.STAMINA_COST["craft"] * self.times
        rested = self.session.stats.stamina >= cost
        label = ("Đã sở hữu" if owned else f"Cần cấp {recipe.level}" if locked else "Thiếu nguyên liệu" if not enough
                 else f"Chế tạo (-{cost} Thể lực)" if rested else f"Cần {cost} Thể lực")
        if ui.button((side.x, side.bottom - 46, side.w, 44), label, "green", 19, enough and rested and not owned and not locked):
            self.send({"type": "craft", "recipe": recipe.id, "times": self.times}, "harvest")


class ForgeWindow(Window):
    """Rèn vũ khí ở HTX bằng nguyên liệu nhặt được ở Bãi Tre."""
    PAGE = 9                                                  # mỗi trang mấy món

    def __init__(self, app):
        super().__init__(app)
        self.selected = self.state.equipped["weapon"]
        owned = [key for key in data.WEAPONS if key in self.state.wardrobe]
        self.page = owned.index(self.selected) // self.PAGE if self.selected in owned else 0

    def draw(self, ui) -> None:
        there = self.state.map_id == "dojo"                  # đứng ở Lò rèn của Thầy tư móm
        area = self.frame(ui, 740, 420, "Lò rèn" if there else "Nhà HTX - Rèn vũ khí")
        if not there and ui.button((area.x, area.bottom - 34, 130, 36), "< Chế tạo", "wood", 16):
            self.close()
            self.app.open(CraftWindow(self.app))
            return
        owned = [key for key in data.WEAPONS if key in self.state.wardrobe]
        if not owned:
            ui.paragraph("Bạn chưa có vũ khí nào. Mua Cuốc sắt ở Cửa hàng quần áo (Bờ Sông) hoặc làm Cung tre ở HTX trước nhé!",
                         (area.x + 10, area.y + 40, area.w - 20, 0), 18, MUTED)
            return
        if self.selected not in owned:
            self.selected = owned[0]
        pages = -(-len(owned) // self.PAGE)
        self.page = min(self.page, pages - 1)
        if pages > 1:                                         # nhiều vũ khí quá thì lật trang
            foot = area.bottom - 33
            if ui.button((area.x + 176, foot, 40, 30), "<", "wood", 16, self.page > 0):
                self.page -= 1
            ui.text(f"{self.page + 1}/{pages}", (area.x + 238, foot + 5), 16, BROWN, align="center")
            if ui.button((area.x + 260, foot, 40, 30), ">", "wood", 16, self.page < pages - 1):
                self.page += 1
        shown = owned[self.page * self.PAGE:][:self.PAGE]
        tight, pitch = len(owned) > 5, min(62, (290 if pages > 1 else 316) // len(shown)) if pages < 2 else 32      # nhiều vũ khí thì mỗi món một dòng thấp
        for index, key in enumerate(shown):
            rect = pygame.Rect(area.x, area.y + 6 + index * pitch, 300, pitch - (4 if tight else 6))
            if ui.card(rect, key == self.selected, pick=True):
                self.selected = key
            icon = ui.assets.icon(key)
            if tight:
                icon = pygame.transform.smoothscale(icon, (rect.h - 4, rect.h - 4))
                ui.canvas.blit(icon, (rect.x + 6, rect.y + 2))
                name, size = data.ITEMS[key].name, 15
                while size > 11 and ui.fonts.font(size).size(name)[0] > rect.w - rect.h - 20 - 20 * len(data.FORGE):
                    size -= 1
                ui.text(name, (rect.x + rect.h + 8, rect.centery - 11 + (15 - size) // 2), size)
                self._stars(ui, rect.right - 6 - 20 * len(data.FORGE), rect.centery - 6, self.state.forged.get(key, 0), len(data.FORGE))
                continue
            ui.canvas.blit(icon, (rect.x + 8, rect.y + 4))
            ui.text(data.ITEMS[key].name, (rect.x + 66, rect.y + 6), 17)
            self._stars(ui, rect.x + 68, rect.y + 34, self.state.forged.get(key, 0), len(data.FORGE))
        side = pygame.Rect(area.x + 326, area.y + 8, area.w - 326, area.h - 8)
        weapon, rank = data.WEAPONS[self.selected], self.state.forged.get(self.selected, 0)
        ui.slot((side.x, side.y, 72, 72), weapon.id, spot=False)
        ui.text(data.ITEMS[weapon.id].name, (side.x + 86, side.y + 2), 20)
        ui.paragraph(weapon.note, (side.x + 86, side.y + 32, side.w - 86, 0), 15, MUTED)
        now = self.session.stats.get_total_attack(weapon.id)
        if rank >= self.session.stats.forge_top:
            ui.text(f"Sức đánh: {now}", (side.x, side.y + 82), 18, BROWN)
            if rank >= len(data.FORGE):
                ui.text("Đã rèn tới bậc cao nhất!", (side.x, side.y + 124), 18, GREEN)
                self._arts(ui, side, side.y + 160, weapon.id, rank)
                return
            lines = ui.paragraph(f"Lò ở Nhà HTX chỉ rèn tới bậc {data.FORGE_FREE}. Dựng lại {data.PROJECTS['lo_ren'].name} ở Bờ Sông Luyện Võ để rèn lên bậc {rank + 1}.",
                                 (side.x, side.y + 118, side.w, 0), 17, BLUE)
            self._arts(ui, side, lines + 12, weapon.id, rank)
            return
        better = self.session.stats.get_total_attack(weapon.id, rank + 1)
        ui.text(f"Sức đánh: {now}", (side.x, side.y + 82), 18, BROWN)
        ui.text(f"lên {better}", (side.x + 140, side.y + 82), 18, GREEN)
        old, new = (data.gear_values(weapon.id, level)[1] for level in (rank, rank + 1))
        ui.text(f"P.thủ: +{old}", (side.x, side.y + 105), 15, BROWN)
        ui.text(f"lên +{new}", (side.x + 140, side.y + 105), 15, GREEN)
        needs, thoc = data.FORGE[rank]
        thoc = self.session.stats.get_forge_cost(thoc)
        enough, y = self.state.thoc >= thoc, side.y + 128
        for need, amount in needs.items():
            have = self.state.count(need)
            enough = enough and have >= amount
            ui.canvas.blit(ui.assets.icon(need), (side.x, y))
            ui.text(data.ITEMS[need].name, (side.x + 58, y + 12), 17)
            ui.text(f"{have}/{amount}", (side.right, y + 12), 18, GREEN if have >= amount else RED, align="right")
            y += 52
        ui.text("Công thợ:", (side.x, y + 8), 17, BROWN)
        ui.money(side.x + 90, y + 8, thoc, size=17, color=INK if self.state.thoc >= thoc else RED)
        self._arts(ui, side, y + 26, weapon.id, rank, short=True)
        if ui.button((side.x, side.bottom - 42, side.w, 40), f"Rèn lên bậc {rank + 1}" if enough else "Chưa đủ nguyên liệu",
                     "green", 19, enough):
            self.send({"type": "forge", "weapon": weapon.id}, "level")

    @staticmethod
    def _arts(ui, side, y: int, weapon: str, rank: int, short=False) -> None:
        """Bậc nào mở võ công gì; `short` thì chỉ ghi những chiêu chưa mở."""
        rows = [art for art in data.weapon_arts(weapon) if not short or art.forged > rank]
        if short and len(rows) > 2:                       # chỗ hẹp: chiêu sắp mở và chiêu cuối của món này
            rows = [rows[0], rows[-1]]
        for art in rows:
            opened = art.forged <= rank
            icon = pygame.transform.scale(ui.assets.image(f"ui/art_{art.id}"), (22, 22))
            ui.canvas.blit(icon, (side.x, y))
            ui.text(f"Bậc {art.forged}: {art.name}" + (" (đã mở)" if opened else ""), (side.x + 28, y), 15, GREEN if opened else BLUE)
            y += 24

    @staticmethod
    def _stars(ui, x: int, y: int, rank: int, top: int) -> None:
        for index in range(top):
            box = pygame.Rect(x + index * 20, y, 15, 12)
            pygame.draw.rect(ui.canvas, INK, box, border_radius=3)
            pygame.draw.rect(ui.canvas, (255, 196, 52) if index < rank else (214, 196, 164), box.inflate(-4, -4), border_radius=2)


# ================================================================ võ công
class ArtsWindow(Window):
    """Các chiêu võ công: cách mở, đặt vào phím 2, 3, 4 và luyện lên bậc ở Bờ Sông Luyện Võ."""

    def __init__(self, app):
        super().__init__(app)
        stats = self.session.stats
        self.selected = next((key for key in data.ARTS if stats.art_rank(key)), next(iter(data.ARTS)))

    def draw(self, ui) -> None:
        area, stats, state = self.frame(ui, 780, 440, "Võ công"), self.session.stats, self.state
        for index, art in enumerate(data.ARTS.values()):
            rect, rank = pygame.Rect(area.x, area.y + index * 44, 330, 40), stats.art_rank(art.id)
            if ui.card(rect, art.id == self.selected, dim=not rank, pick=True):
                self.selected = art.id
            icon = pygame.transform.scale(ui.assets.image(f"ui/art_{art.id}"), (32, 32))
            if not rank:
                icon.set_alpha(120)
            ui.canvas.blit(icon, (rect.x + 5, rect.y + 4))
            ui.text(art.name, (rect.x + 44, rect.y + 9), 16, INK if rank else MUTED)
            if art.id in state.art_slots and rank:
                ui.text(f"Phím {state.art_slots.index(art.id) + 2}", (rect.right - 10, rect.y + 10), 14, BLUE, align="right")
            elif not rank:
                ui.text("Chưa mở", (rect.right - 10, rect.y + 10), 14, MUTED, align="right")
        side, art = pygame.Rect(area.x + 352, area.y, area.w - 352, area.h), data.ARTS[self.selected]
        rank = stats.art_rank(art.id)
        ui.canvas.blit(ui.assets.scaled(f"ui/art_{art.id}"), side.topleft)
        ui.text(art.name, (side.x + 68, side.y + 2), 20)
        ui.text(f"{data.ART_FAMILY[art.family]} - {art.qi} Nội lực, hồi chiêu {art.rest:g} giây", (side.x + 68, side.y + 30), 14, BROWN)
        ui.paragraph(art.note, (side.x, side.y + 66, side.w, 0), 16, MUTED)
        if not rank:
            ui.text("Cách mở:", (side.x, side.y + 134), 17, BROWN)
            ui.paragraph(data.art_need(art) + (" ở Nhà HTX." if art.family != "fist" else ". Đấm bao cát ở Bờ Sông Luyện Võ."), (side.x, side.y + 160, side.w, 0), 17, RED)
            return
        weapon = stats.art_weapon(art.id)
        if art.blows:
            power = stats.get_art_power(art.id, weapon)
            hurt = " + ".join(dict.fromkeys(f"{sum(1 for blow in art.blows if blow == part)} x {round(power * part)}" for part in art.blows))
            ui.text(f"Sát thương mỗi con: {hurt}", (side.x, side.y + 120), 15, BROWN)
            ui.text(f"{'Cầm ' + data.ITEMS[weapon].name if weapon else 'Đánh tay không'}, trúng tối đa {art.targets} con", (side.x, side.y + 142), 15, BROWN)
        ui.text("Đặt vào phím:", (side.x, side.y + 180), 16, BROWN)
        for slot in range(data.ART_SLOTS):
            here = state.art_slots[slot] == art.id
            if ui.button((side.x + 128 + slot * 62, side.y + 172, 56, 36), str(slot + 2), "orange" if here else "wood", 17):
                self.send({"type": "art_slot", "slot": slot, "art": art.id})
        if not art.blows:
            return
        ui.text(f"Bậc {rank}/{data.ART_MAX}", (side.x, side.y + 232), 17, BROWN)
        ForgeWindow._stars(ui, side.x + 84, side.y + 236, rank, data.ART_MAX)
        if rank >= data.ART_MAX:
            ui.text("Đã luyện tới bậc cao nhất!", (side.x, side.y + 262), 17, GREEN)
            return
        need, have = data.ART_PAGES[rank - 1], state.count("bi_kip")
        ui.canvas.blit(ui.assets.icon("bi_kip"), (side.x, side.y + 262))
        ui.text(f"Trang bí kíp {have}/{need}", (side.x + 56, side.y + 264), 16, GREEN if have >= need else RED)
        ui.text(f"Lên bậc: thêm {round(data.ART_BONUS * 100)}% sát thương", (side.x + 56, side.y + 286), 14, MUTED)
        there = state.map_id == "dojo"
        label = f"Luyện lên bậc {rank + 1}" if there and have >= need else "Hạ boss để nhặt bí kíp" if there else "Tới Bờ Sông Luyện Võ để luyện"
        if ui.button((side.x, side.bottom - 46, side.w, 44), label, "green", 17, there and have >= need):
            self.send({"type": "learn", "art": art.id}, "level")


# ================================================================ thú cưng
class PetWindow(Window):
    """Các thú cưng đang có: cấp, độ no, chiêu riêng, dắt theo và cho ăn. Phím P mở và đóng."""
    PER_PAGE = 8

    def __init__(self, app):
        super().__init__(app)
        self.selected, self.food, self.page = self.state.equipped["pet"], "", 0

    def draw(self, ui) -> None:
        area, state = self.frame(ui, 780, 496, "Thú cưng"), self.state
        if ui.tapped((0, 0, 0, 0), pygame.K_p):
            self.close()
            return
        owned = [key for key in data.PETS if key in state.wardrobe or key == state.equipped["pet"]]
        if not owned:
            ui.paragraph("Bạn chưa có thú cưng nào. Mua ở Cửa hàng quần áo bên Bờ Sông Luyện Võ nhé: Gà con chỉ cần cấp 2 và "
                         f"có đủ tiền, giá {data.price_words(data.ITEMS['pet_ga'])}.", (area.x + 10, area.y + 40, area.w - 20, 0), 18, MUTED)
            return
        if self.selected not in owned:
            self.selected = owned[0]
        for index, key in enumerate(owned):
            rect = pygame.Rect(area.x, area.y + 4 + index * 78, 220, 72)
            if ui.card(rect, key == self.selected, pick=True):
                self.selected, self.food, self.page = key, "", 0
            picture = ui.assets.pet_portrait(state.pet_skin(key), "right", 60, 56)
            ui.canvas.blit(picture, picture.get_rect(midbottom=(rect.x + 36, rect.bottom - 10)))
            ui.text(state.pet_name(key), (rect.x + 74, rect.y + 6), 17)
            ui.text(f"Lv.{state.pet_level(key)}", (rect.x + 74, rect.y + 28), 14, BROWN)
            if key == state.equipped["pet"]:
                ui.text("Đang dắt", (rect.right - 10, rect.y + 28), 13, GREEN, align="right")
            self._belly(ui, (rect.x + 74, rect.y + 52, 134, 8), key)
        self._detail(ui, pygame.Rect(area.x + 244, area.y + 4, area.w - 244, area.h - 4), self.selected)

    def _belly(self, ui, rect, key: str) -> None:
        fed = self.state.pet_fed(key)
        ui.bar(rect, fed / data.PET_FULL, (244, 170, 60) if fed > data.PET_PECKISH else (226, 80, 70))

    def _detail(self, ui, side, key: str) -> None:
        state, pet, skill = self.state, data.PETS[key], data.PET_SKILLS[key]
        level, name = state.pet_level(key), state.pet_name(key)
        ui.text(name, side.topleft, 21)
        worn = state.equipped["pet"] == key
        if ui.button((side.right - 120, side.y - 2, 120, 34), "Cất đi" if worn else "Dắt theo", "wood" if worn else "orange", 16):
            self.send({"type": "equip", "slot": "pet", "item": "" if worn else key})
        exp, need = state.pets.get(key, {}).get("exp", 0), data.pet_exp_to_next(level)
        ui.text(f"Cấp {level}", (side.x, side.y + 32), 15, BROWN)
        ui.bar((side.x + 74, side.y + 38, 200, 8), exp / need, (120, 190, 240))
        ui.text("chờ bạn lên cấp" if level >= state.level and exp >= need else f"{exp}/{need} EXP", (side.x + 284, side.y + 32), 14, MUTED)
        ui.text("Độ no", (side.x, side.y + 54), 15, BROWN)
        self._belly(ui, (side.x + 74, side.y + 60, 200, 8), key)
        fed = state.pet_fed(key)
        ui.text("đói lả, chỉ đi theo" if fed <= 0 else f"{int(fed)}/{data.PET_FULL}", (side.x + 284, side.y + 54), 14, RED if fed <= data.PET_PECKISH else MUTED)
        hurt = round(self.session.stats.get_pet_power(key))
        ui.paragraph(f"{pet.note} Máu {data.fmt_money(self.session.stats.get_pet_hp(key))}, mỗi đòn khoảng {hurt} sát thương, {pet.cooldown:g} giây một đòn.", (side.x, side.y + 80, side.w, 0), 15, MUTED)
        ui.text(f"Chiêu {skill.name} (phím R, hồi {skill.rest:g} giây)", (side.x, side.y + 124), 16, BLUE)
        note = skill.note
        if not skill.targets:
            note += f" Hiện hồi {self.session.stats.get_pet_crow(key)}."
        elif skill.power:
            note += f" Khoảng {round(hurt * skill.power * self.session.stats.get_pet_boost(key))} sát thương."
        else:
            note += f" Giữ chân {data.PET_LURE * self.session.stats.get_pet_boost(key):.1f} giây."
        ui.paragraph(note, (side.x, side.y + 146, side.w, 0), 15, MUTED)
        self._evolve(ui, pygame.Rect(side.x, side.y + 192, side.w, 52), key, level)
        self._meals(ui, pygame.Rect(side.x, side.y + 254, side.w, side.h - 254), key, name, fed)

    def _evolve(self, ui, box, key: str, level: int) -> None:
        """Dạng kế tiếp, cái giá và nút tiến hóa."""
        state, form, names = self.state, self.state.pet_form(key), data.PET_FORMS[key]
        pygame.draw.rect(ui.canvas, (250, 226, 170), box, border_radius=8)
        if form >= len(names):
            ui.text(f"Đã tiến hóa từ {data.ITEMS[key].name}: chiêu mạnh thêm {round(data.PET_BOOST * form * 100)}%", (box.x + 10, box.y + 16), 15, GREEN)
            return
        need, thoc, items = data.PET_EVOLVE[form]
        ui.text(f"Lên {names[form]}: chiêu mạnh thêm {round(data.PET_BOOST * (form + 1) * 100)}%", (box.x + 10, box.y + 5), 15, BROWN)
        rich = state.thoc >= thoc and all(state.count(item) >= amount for item, amount in items.items())
        cost = ", ".join([f"{data.fmt_money(thoc)} Thóc", *(f"{data.ITEMS[item].name} {state.count(item)}/{amount}" for item, amount in items.items())])
        ui.text(cost, (box.x + 10, box.y + 28), 13, GREEN if rich else RED)
        ready = level >= need
        if ui.button((box.right - 124, box.y + 7, 116, 38), "Tiến hóa" if ready else f"Cần cấp {need}", "orange", 16, ready and rich):
            self.send({"type": "pet_evolve", "pet": key}, "level")

    def _meals(self, ui, box, key: str, name: str, fed: float) -> None:
        foods, state = [food for food in data.pet_foods(key) if self.state.count(food)], self.state
        ui.text("Cho ăn", box.topleft, 17, BROWN)
        if not foods:
            likes = "cá, tôm cua, ốc dưới sông" if "fish" in data.PETS[key].foods else ", ".join(data.ITEMS[food].name.lower() for food in data.PETS[key].foods)
            ui.paragraph(f"Trong túi chưa có món {name} ăn được. Nó thích: {likes}.", (box.x, box.y + 30, box.w, 0), 16, RED)
            return
        self.page = _pages(ui, box.right - 124, box.y - 2, self.page, -(-len(foods) // self.PER_PAGE))
        if self.food not in foods:
            self.food = foods[0]
        for index, rect in _grid((box.x, box.y + 30), self.PER_PAGE, 54, 5, min(self.PER_PAGE, len(foods) - self.page * self.PER_PAGE)):
            food = foods[self.page * self.PER_PAGE + index]
            if ui.slot(rect, food, state.count(food), selected=food == self.food):
                self.food = food
        meal, full = data.pet_meal(self.food), fed > data.PET_FULL - 1
        enough = min(state.count(self.food), max(1, math.ceil((data.PET_FULL - fed) / meal)))
        ui.text("Đang no căng, để dành nhé." if full else f"{data.ITEMS[self.food].name}: mỗi món no thêm {meal}", (box.x, box.y + 92), 15, MUTED)
        for x, wide, label, qty, style in ((0, 150, "Ăn 1 món", 1, "wood"), (160, box.w - 160, f"{'Ăn no' if fed + meal * enough >= data.PET_FULL - 1 else 'Ăn hết'} ({enough} món)", enough, "green")):
            if ui.button((box.x + x, box.bottom - 42, wide, 40), label, style, 17, not full):
                self.send({"type": "pet_feed", "pet": key, "item": self.food, "qty": qty}, "harvest")


# ================================================================ đố vui
class QuizWindow(Window):
    """Hiện từng câu hỏi; đáp án do engine chấm."""

    def __init__(self, app, question: dict, npc: str):
        super().__init__(app)
        self.npc = npc
        self.question, self.reply, self.choice, self.wait, self.sent = question, None, -1, 0, False

    def _answer(self, choice: int) -> None:
        self.choice, self.sent = choice, True

        def done(result):
            if not result.ok:
                self.app.toast(result.message, bad=True)
                self.close()
                return
            self.reply = result.payload
            self.wait = pygame.time.get_ticks() + int(data.QUIZ_REVEAL * 1000)
            self.app.audio.play("coin" if self.reply["correct"] else "error")
        self.session.request({"type": "quiz_answer", "choice": choice}, done)

    def draw(self, ui) -> None:
        area = self.frame(ui, 640, 380, f"{data.NPCS[self.npc].name} ra câu đố")
        question = self.question
        left = max(0.0, min(question["deadline"] - self.session.now(), data.QUIZ_SECONDS))
        if not self.sent and left <= 0:
            self._answer(-1)
        ui.text(f"Câu {question['number']}/{question['total']}", (area.x, area.y + 8), 17, BROWN)
        ui.text(f"{int(left + 0.99)}s", (area.right, area.y + 8), 18, RED if left < 5 else BROWN, align="right")
        ui.bar((area.x + 90, area.y + 15, area.w - 140, 9), left / data.QUIZ_SECONDS, (250, 170, 60))
        ui.paragraph(question["text"], (area.x, area.y + 48, area.w, 0), 21)
        for index, answer in enumerate(question["answers"]):
            rect = (area.x + index % 2 * 296, area.y + 134 + index // 2 * 66, 286, 56)
            style = "blue"
            if self.reply:
                style = "green" if index == self.reply["right"] else "red" if index == self.choice else "off"
            if ui.button(rect, answer, style, 18) and not self.sent:
                self._answer(index)
        if self.reply:
            text = "Chính xác!" if self.reply["correct"] else "Hết giờ rồi!" if self.choice < 0 else "Sai mất rồi!"
            ui.text(text, (area.centerx, area.bottom - 16), 20, GREEN if self.reply["correct"] else RED, align="center")
            if pygame.time.get_ticks() >= self.wait:
                self._next()

    def _next(self) -> None:
        if self.reply["question"]:
            # Engine đã cộng sẵn thời gian xem đáp án vào hạn trả lời của câu mới.
            self.question, self.reply, self.choice, self.sent = self.reply["question"], None, -1, False
            return
        total = self.reply["summary"]
        self.close()
        praise = ("Con còn phải học nhiều!", "Tạm được, cố thêm nhé!", "Khá lắm!", "Giỏi! Đúng là hậu sinh khả úy!")
        text = f"{praise[min(3, total['correct'])]}\nĐúng {total['correct']}/{total['total']} câu."
        if total["correct"]:
            text += (f"\nPhần thưởng: +{total['iq']} điểm IQ." if total["iq"]
                     else f"\nPhần thưởng: {total['thoc']} Thóc và {total['exp']} EXP.")
        thanks = "Cảm ơn thầy" if self.npc == "tu_mom" else "Cảm ơn Tổ sư"
        self.app.open(DialogWindow(self.app, self.npc, text, [(thanks, None)]))


# ================================================================ câu cá
class FishingWindow(Window):
    """Quăng cần, chờ cá cắn rồi giật khi vạch chạy vào vùng xanh. Trúng hay trượt do engine chấm."""
    dim = False
    BAIT_PACK = 5
    SIZE = (340, 440)
    CALM = 0.4                          # bỏ qua cú bấm thừa ngay sau khi quăng cần hoặc vừa kéo cá lên
    KEYS = (pygame.K_SPACE, pygame.K_e, pygame.K_RETURN)

    def __init__(self, app):
        super().__init__(app)
        self.phase = "idle"               # idle: rảnh tay, wait: chờ cá, fight: đang giật cần
        self.round, self.sent, self.caught = None, False, ""
        self.note, self.tone = "Quăng cần, chờ phao chìm rồi giật đúng vùng xanh.", BROWN
        self.since = self.session.now()
        self.bait = next((key for key in data.BAITS if self.state.count(key)), data.BAIT)
        self.odd = False                  # Sổ cá đang mở trang cá biến dị
        app.scene.angler = self
        app.scene.player.path = []
        self.center = (786 if app.scene.settled_x() <= 520 else 174, 250)      # khung nằm bên trống để không che phao

    def age(self) -> float:
        """Số giây từ lúc chuyển sang trạng thái hiện tại."""
        return max(0.0, self.session.now() - self.since)

    def close(self) -> None:
        self.session.request({"type": "fish_stop"})
        self.app.scene.angler = None
        super().close()

    def _turn(self, phase: str, note: str, tone=BROWN) -> None:
        self.phase, self.note, self.tone, self.since = phase, note, tone, self.session.now()

    def _cast(self) -> None:
        player = self.app.scene.player

        def done(result):
            self.sent = False
            if not result.ok:
                self.app.toast(result.message, bad=True)
                return
            self.round, self.caught = result.payload["round"], ""
            self.app.audio.play("cast")
            if result.payload["school"]:
                self._turn("wait", "Giữa đàn cá! Cá sắp cắn câu rồi...", GREEN)
            else:
                self._turn("wait", "Suỵt! Đang chờ cá cắn câu...")
        self.sent = True
        self.session.request({"type": "fish_cast", "bait": self.bait, "x": player.x, "y": player.y}, done)

    def _pull(self) -> None:
        def done(result):
            self.sent = False
            if not result.ok:                         # đang nghỉ giữa hai lượt giật
                return
            reply = result.payload
            tone = GREEN if reply["hit"] else RED
            if reply["outcome"] == "fight":
                self.round, self.note, self.tone = reply["round"], result.message, tone
                self.app.audio.play("reel" if reply["hit"] else "error")
                return
            self.round = None
            self._turn("idle", result.message, tone)
            if reply["outcome"] != "caught":
                self.app.audio.play("error")
                return
            self.caught, self.odd = reply["fish"], reply["mutant"]
            self.app.fly_money(reply["thoc"])
            self.app.audio.play("level" if reply["first"] or reply["mutant"] or reply["record"] else "harvest")
            if reply["first"]:
                self.app.toast(f"Loài mới trong Sổ cá: {data.ITEMS[self.caught].name}!", seconds=4)
            elif reply["record"]:
                self.app.toast(f"Kỷ lục mới! {data.ITEMS[self.caught].name} nặng {data.fmt_weight(reply['grams'])}", seconds=4)
        self.sent = True
        self.session.request({"type": "fish_pull"}, done)

    def draw(self, ui) -> None:
        area, closed = ui.window(*self.SIZE, "Câu cá", center=self.center)
        if closed:
            self.close()
            return
        now = self.session.now()
        if self.phase == "wait" and now >= self.round["start"]:
            if self.round.get("slip"):                # cá rỉa mất mồi, không có gì để giật
                if not self.sent:
                    self._pull()
            else:
                self.app.audio.play("bite")
                self._turn("fight", "Cá cắn rồi! Giật ngay!", RED)
        elif self.phase == "fight" and not self.sent and now > self.round["deadline"]:
            self._pull()                              # hết giờ của lượt này, engine tính là trượt
        ui.paragraph(self.note, (area.x, area.y + 6, area.w, 0), 17, self.tone)
        self._meter(ui, pygame.Rect(area.x + 4, area.y + 60, area.w - 8, 30), now)

        idle = self.phase == "idle"
        if idle:
            self._baits(ui, area)
        bait = self.state.count(self.bait)
        rect = pygame.Rect(area.x, area.y + 118, area.w, 48)
        label = ("Quăng cần (Space)" if bait else f"Hết {data.ITEMS[self.bait].name}") if idle else "Giật cần! (Space)"
        ui.button(rect, label, "green" if idle else "orange", 19, bool(bait) or not idle)
        if ui.tapped(rect, *self.KEYS) and not self.sent and (self.phase == "fight" or self.age() >= self.CALM):
            if not idle:
                self._pull()
            elif bait:
                self._cast()
        if not idle:
            self._baits(ui, area)
        ui.text(data.ITEMS[self.session.stats.rod.id].name, (area.x, area.y + 226), 15, BROWN)
        sold = data.ITEMS[self.bait]
        price, purse, coin = (sold.buy_gold, self.state.gold, "ui/gold") if sold.buy_gold else (sold.buy_thoc, self.state.thoc, "ui/thoc")
        price *= self.BAIT_PACK
        if ui.button((area.right - 150, area.y + 220, 150, 32), f"Mua {self.BAIT_PACK} mồi: {price}" if price else "Tiệm không bán", "wood", 14,
                     0 < price <= purse, ui.assets.image(coin)):
            self.send({"type": "buy", "item": self.bait, "qty": self.BAIT_PACK}, "coin")
        self._book(ui, area)

    def _baits(self, ui, area) -> None:
        """Ba loại mồi; phím trái phải đổi mồi khi đang rảnh tay."""
        idle, kinds = self.phase == "idle", list(data.BAITS)
        for key in ui.keys if ui.enabled and idle else ():
            step = {pygame.K_LEFT: -1, pygame.K_a: -1, pygame.K_RIGHT: 1, pygame.K_d: 1}.get(key, 0)
            self.bait = kinds[(kinds.index(self.bait) + step) % len(kinds)]
        for index, key in enumerate(kinds):
            rect = pygame.Rect(area.x + index * 97, area.y + 172, 90, 42)
            if ui.card(rect, key == self.bait, dim=not self.state.count(key)) and idle:
                self.bait = key
            picture = ui.assets.small(key)
            ui.canvas.blit(picture, picture.get_rect(center=(rect.x + 20, rect.y + 21)))
            ui.text(f"x{self.state.count(key)}", (rect.x + 38, rect.y + 11), 15, BROWN)
            if ui.hover(rect):
                ui.tooltip = f"{data.ITEMS[key].name}: {data.ITEMS[key].desc}"

    def _meter(self, ui, bar, now) -> None:
        """Thanh lực: vùng xanh là chỗ phải giật, vạch trắng chạy qua chạy lại."""
        canvas, turn = ui.canvas, self.round
        pygame.draw.rect(canvas, INK, bar.inflate(6, 6), border_radius=7)
        pygame.draw.rect(canvas, (92, 74, 78), bar, border_radius=5)
        if self.phase != "fight":
            words = "..." if self.phase == "wait" else "Thanh lực"
            ui.text(words, bar.center, 15, (206, 190, 180), align="center")
            return
        zone = pygame.Rect(bar.x + round(bar.w * turn["zone"]), bar.y, round(bar.w * turn["width"]), bar.h)
        pygame.draw.rect(canvas, (86, 190, 74), zone, border_radius=4)
        pygame.draw.rect(canvas, (168, 236, 130), (zone.x + 2, zone.y + 3, zone.w - 4, 4), border_radius=2)
        spot = bar.x + round(bar.w * data.fish_marker(now - turn["start"], turn["period"]))
        pygame.draw.rect(canvas, INK, (spot - 4, bar.y - 6, 8, bar.h + 12), border_radius=3)
        pygame.draw.rect(canvas, WHITE, (spot - 2, bar.y - 4, 4, bar.h + 8), border_radius=2)
        left = max(0.0, min(1.0, (turn["deadline"] - now) / data.FISH_SECONDS))
        ui.text(f"Kéo {turn['number']}/{turn['total']}", (bar.x, bar.bottom + 7), 15, BROWN)
        chance = "Còn 1 lần trượt" if turn["chances"] else "Đừng trượt nữa!"
        ui.text(chance, (bar.right, bar.bottom + 7), 15, BROWN if turn["chances"] else RED, align="right")
        ui.bar((bar.x + 70, bar.bottom + 14, 78, 6), left, (250, 170, 60))

    def _book(self, ui, area) -> None:
        log, page = self.state.fish_log, tuple(data.MUTANTS) if self.odd else data.FISH_BOOK
        name = "Cá biến dị" if self.odd else "Sổ cá"
        ui.text(f"{name}: {sum(key in log for key in page)}/{len(page)} loài", (area.x, area.y + 264), 16, BROWN)
        if ui.button((area.right - 104, area.y + 260, 104, 28), "Sổ cá" if self.odd else "Biến dị", "wood", 14):
            self.odd = not self.odd
        for index, key in enumerate(page):
            rect = pygame.Rect(area.x + index % 5 * 58, area.y + 294 + index // 5 * 42, 52, 38)
            ui.card(rect, key == self.caught)
            picture = ui.assets.small(key)
            if key not in log:                        # chưa câu được thì chỉ thấy bóng
                picture = pygame.mask.from_surface(picture, 60).to_surface(setcolor=(176, 150, 120, 255),
                                                                           unsetcolor=(0, 0, 0, 0))
            ui.canvas.blit(picture, picture.get_rect(center=rect.center))
            if ui.hover(rect):
                fish = data.FISH[data.MUTANTS.get(key, key)]
                thoc = fish.thoc * (data.MUTANT_FISH[0] if self.odd else 1)
                best = self.state.fish_best.get(key)
                heavy = f", nặng nhất {data.fmt_weight(best)}" if best else ""
                ui.tooltip = (f"{data.ITEMS[key].name}: {log[key]} con{heavy}, mỗi con thưởng {thoc} Thóc" if key in log
                              else f"Chưa câu được (từ cấp {fish.level})")


class TrapWindow(Window):
    """Chọn mồi rồi thả lợp ngay cạnh mũi xuồng; bên dưới là các lợp đang thả."""

    def __init__(self, app):
        super().__init__(app)
        self.bait = next((key for key in data.BAITS if self.state.count(key)), data.BAIT)

    def draw(self, ui) -> None:
        area, state, now = self.frame(ui, 600, 410, "Thả lợp"), self.state, self.session.now()
        limit, have = data.BOATS[state.boat].traps, state.count(data.TRAP)
        ui.canvas.blit(ui.assets.icon(data.TRAP), (area.x, area.y + 2))
        ui.text(f"Trong túi: {have} cái lợp", (area.x + 60, area.y + 4), 17, BROWN)
        ui.text(f"Đang thả: {len(state.traps)}/{limit}", (area.x + 60, area.y + 28), 15, MUTED)
        ui.paragraph("Thả xong cứ đi làm việc khác, tắt game lợp vẫn đầy.", (area.x + 270, area.y + 4, area.w - 270, 0), 15, MUTED)
        for index, bait in enumerate(data.BAITS.values()):
            rect = pygame.Rect(area.x + index * 178, area.y + 62, 170, 74)
            if ui.card(rect, bait.id == self.bait, dim=not state.count(bait.id), pick=True):
                self.bait = bait.id
            ui.canvas.blit(ui.assets.icon(bait.id), (rect.x + 4, rect.y + 13))
            ui.text(f"{data.ITEMS[bait.id].name} x{state.count(bait.id)}", (rect.x + 54, rect.y + 7), 14)
            ui.text(f"{bait.catch} mẻ", (rect.x + 54, rect.y + 28), 15, GREEN)
            ui.text(data.fmt_time(data.TRAP_SECONDS * bait.wait), (rect.x + 54, rect.y + 48), 14, BLUE)
        x, y = self.app.scene.trap_spot()
        crowded = any(pygame.Vector2(trap["x"], trap["y"]).distance_to((x, y)) < data.TRAP_GAP for trap in state.traps)
        label = ("Chưa có lợp" if not have else f"Hết {data.ITEMS[self.bait].name}" if not state.count(self.bait) else "Đã thả hết số lợp"
                 if len(state.traps) >= limit else "Gần đây đã có lợp" if crowded else "Thả lợp xuống đây")
        if ui.button((area.x, area.y + 146, area.w, 44), label, "green", 18, label == "Thả lợp xuống đây"):
            self.close()
            self.app.scene.drop_trap(self.bait)
            return
        recipe = next(entry for entry in data.RECIPES.values() if entry.result == data.TRAP)
        needs = ", ".join(f"{amount} {data.ITEMS[key].name}" for key, amount in recipe.needs.items())
        ui.text(f"Đan lợp ở Nhà HTX: {needs} và {recipe.thoc} Thóc. Kéo lên thì dùng lại được.", (area.x, area.y + 200), 14, MUTED)
        for index in range(limit):
            rect = pygame.Rect(area.x + index * 106, area.y + 228, 100, 112)
            pygame.draw.rect(ui.canvas, (186, 144, 96), rect, border_radius=7)
            pygame.draw.rect(ui.canvas, (250, 234, 198), rect.inflate(-4, -4), border_radius=5)
            if index >= len(state.traps):
                ui.text("Trống", rect.center, 15, MUTED, align="center")
                continue
            trap = state.traps[index]
            left, whole = trap["ready_at"] - now, data.TRAP_SECONDS * data.BAITS[trap["bait"]].wait
            ui.canvas.blit(ui.assets.icon(data.TRAP if left > 0 else "cua_dong"), (rect.centerx - 24, rect.y + 8))
            ui.bar((rect.x + 12, rect.y + 64, 76, 8), 1 - max(0.0, left) / whole, (120, 200, 84))
            ui.text(data.fmt_time(left) if left > 0 else "Đầy rồi!", (rect.centerx, rect.y + 90), 15, BROWN if left > 0 else GREEN, align="center")


class BoatWindow(Window):
    """Ba chiếc xuồng: chèo nhanh hơn và lo được nhiều lợp hơn."""

    def draw(self, ui) -> None:
        area, state, order = self.frame(ui, 720, 390, "Xuồng của bạn"), self.state, list(data.BOATS)
        for index, boat in enumerate(data.BOATS.values()):
            rect = pygame.Rect(area.x + index * 222, area.y + 6, 212, 290)
            mine = boat.id == state.boat
            pygame.draw.rect(ui.canvas, (96, 176, 84) if mine else (186, 144, 96), rect, border_radius=8)
            pygame.draw.rect(ui.canvas, (250, 234, 198), rect.inflate(-6, -6), border_radius=6)
            pygame.draw.rect(ui.canvas, (108, 190, 226), (rect.x + 8, rect.y + 8, rect.w - 16, 92), border_radius=5)
            name, _foot = wharf.HULLS[boat.id]
            for part in ("sau", "truoc"):
                picture = ui.assets.scaled(f"{name}_{part}", 2 if boat.id == order[0] else 1)
                picture = pygame.transform.scale(picture, (182, round(182 * picture.get_height() / picture.get_width())))
                ui.canvas.blit(picture, picture.get_rect(center=(rect.centerx, rect.y + 54)))
            ui.text(boat.name, (rect.centerx, rect.y + 118), 19, align="center")
            faster = round((boat.speed - 1) * 100)
            ui.text(f"Nhanh hơn {faster}%" if faster else "Tốc độ thường", (rect.centerx, rect.y + 144), 16, BLUE, align="center")
            ui.text(f"Thả được {boat.traps} cái lợp", (rect.centerx, rect.y + 166), 16, GREEN, align="center")
            ui.paragraph(boat.note, (rect.x + 14, rect.y + 182, rect.w - 28, 0), 14, MUTED)
            if mine or index < order.index(state.boat):
                ui.text("Đang đi" if mine else "Đã có xuồng tốt hơn", (rect.centerx, rect.bottom - 28), 16, GREEN if mine else MUTED, align="center")
            elif ui.button((rect.x + 14, rect.bottom - 52, rect.w - 28, 42), data.fmt_money(boat.thoc), "orange", 18,
                           state.thoc >= boat.thoc, ui.assets.image("ui/thoc")):
                self.app.open(ConfirmWindow(self.app, f"Mua {boat.name} với giá {data.fmt_money(boat.thoc)} Thóc? Xuồng cũ không bán lại được.",
                                            lambda key=boat.id: self.send({"type": "boat_buy", "boat": key}, "level"), "Mua"))
        ui.text("Mua chiếc nào thì đi luôn chiếc đó ở Bến Thuyền.", (area.centerx, area.bottom - 12), 15, MUTED, align="center")


# ================================================================ nhiệm vụ
class QuestWindow(Window):
    """`at_npc`: chỉ khi nói chuyện với Năm nổ mới nhận thưởng được."""

    def __init__(self, app, at_npc=False):
        super().__init__(app)
        self.at_npc = at_npc

    def draw(self, ui) -> None:
        area = self.frame(ui, 660, 460, f"{data.NPCS['nam_no'].name} giao việc" if self.at_npc else "Nhiệm vụ hôm nay")
        ActiveWindow.tabs(self, ui, area)
        area = pygame.Rect(area.x, area.y + 40, area.w, area.h - 40)
        for index, (key, entry) in enumerate(self.state.quests.items()):
            quest = data.QUESTS[key]
            rect = pygame.Rect(area.x, area.y + 10 + index * 86, area.w, 78)
            pygame.draw.rect(ui.canvas, (186, 144, 96), rect, border_radius=7)
            pygame.draw.rect(ui.canvas, (250, 234, 198), rect.inflate(-4, -4), border_radius=5)
            ui.text(quest.text, (rect.x + 14, rect.y + 8), 18)
            ui.bar((rect.x + 16, rect.y + 40, 170, 10), entry["progress"] / quest.count, (120, 200, 84))
            ui.text(f"{entry['progress']}/{quest.count}", (rect.x + 196, rect.y + 33), 16, BROWN)
            ui.money(rect.x + 250, rect.y + 33, quest.thoc, size=16)
            ui.text(f"+{self.session.stats.get_exp(quest.exp)} EXP", (rect.x + 330, rect.y + 33), 16, BLUE)
            finished = entry["progress"] >= quest.count
            if entry["claimed"]:
                ui.text("Đã nhận", (rect.right - 70, rect.centery), 17, GREEN, align="center")
            elif self.at_npc:
                if ui.button((rect.right - 134, rect.y + 18, 122, 42), "Nhận thưởng", "green", 15, finished):
                    self.send({"type": "quest_claim", "quest": key}, "coin")
            elif finished:
                ui.text("Hoàn thành", (rect.right - 70, rect.centery), 17, GREEN, align="center")
        y = area.y + 276
        ui.text("Thưởng thêm khi nhận đủ 3 nhiệm vụ:", (area.x, y), 16, BROWN)
        ui.money(area.x + 306, y, gold=data.ALL_QUESTS_GOLD, size=17)
        every = all(entry["claimed"] for entry in self.state.quests.values())
        if self.state.quest_bonus:
            ui.text("Đã nhận", (area.right - 70, y + 10), 17, GREEN, align="center")
        elif self.at_npc and ui.button((area.right - 134, y - 8, 122, 40), "Nhận Gold", "orange", 15, every):
            self.send({"type": "quest_bonus"}, "level")
        note = "Nhiệm vụ làm mới mỗi ngày." if self.at_npc else f"Gặp {data.NPCS['nam_no'].name} ở Chợ Làng để nhận thưởng."
        project = self.state.project
        if self.at_npc and project and project.npc == "nam_no":
            if ui.button((area.right - 220, area.bottom - 40, 220, 40), f"Góp sức dựng {project.name}", "orange", 15):
                self.close()
                self.app.open_action("works", project.id)
            ui.text(note, (area.x, area.bottom - 28), 15, MUTED)
        else:
            ui.text(note, (area.centerx, area.bottom - 14), 15, MUTED, align="center")


# ================================================================ hồ sơ nhân vật
class ActiveWindow(Window):
    """Bảng năng động: hạ boss, xong phó bản thì có điểm, điểm đổi quà. Sang ngày mới mọi thứ về 0."""

    def __init__(self, app, at_npc=False):
        super().__init__(app)
        self.at_npc = at_npc                # mở từ chỗ Năm nổ thì lật lại trang nhiệm vụ vẫn nhận thưởng được

    @staticmethod
    def tabs(window, ui, area) -> None:
        """Hai trang Nhiệm vụ và Năng động, bấm là lật sang trang kia."""
        for index, (kind, name) in enumerate(((QuestWindow, "Nhiệm vụ"), (ActiveWindow, "Năng động"))):
            here = isinstance(window, kind)
            if ui.button((area.x + index * 142, area.y, 136, 34), name, "orange" if here else "wood", 16) and not here:
                window.close()
                window.app.open(kind(window.app, window.at_npc))

    def draw(self, ui) -> None:
        area, state = self.frame(ui, 740, 470, "Bảng năng động"), self.state
        ui.text(f"Điểm hôm nay: {state.active_points}", (area.right - 4, area.y + 6), 20, BLUE, align="right")
        left = pygame.Rect(area.x, area.y + 42, 372, area.h - 70)
        panel(ui, left)
        for row, task in enumerate(data.TASKS.values()):
            y, count = left.y + 10 + row * 34, state.active.get(task.id, 0)
            full = count >= task.times
            ui.text(task.text, (left.x + 12, y + 4), 14, MUTED if full else BROWN)
            ui.text(f"{count}/{task.times}", (left.right - 62, y + 4), 14, GREEN if full else BROWN, align="right")
            ui.text(f"+{task.points}", (left.right - 12, y + 3), 15, MUTED if full else BLUE, align="right")
        for index, (cost, prize) in enumerate(data.ACTIVE_GIFTS):
            rect = pygame.Rect(left.right + 10, left.y + index * 67, area.right - left.right - 10, 61)
            panel(ui, rect)
            taken = index in state.active_taken
            ui.text(f"{cost} điểm", (rect.x + 12, rect.y + 8), 16, MUTED if taken else BLUE)
            for line, words in enumerate(data.prize_words(prize).split(", ")):
                ui.text(words, (rect.x + 88, rect.y + 9 + line * 20), 14, MUTED if taken else BROWN)
            if taken:
                ui.text("Đã đổi", (rect.right - 48, rect.centery), 15, GREEN, align="center")
            elif ui.button((rect.right - 84, rect.y + 12, 74, 37), "Đổi", "green", 16, state.active_points >= cost):
                self.send({"type": "active_pick", "gift": index}, "coin")
        ui.text("Mức Dễ, Thường, Khó đều tính điểm như nhau. Sang ngày mới điểm về 0, quà đổi lại được từ đầu.", (area.centerx, area.bottom - 14), 14, MUTED, align="center")
        self.tabs(self, ui, area)


class ProfileWindow(Window):
    """Bảng Hồ sơ: nhân vật đứng trên mép bảng trắng, bên dưới là các dòng chỉ số cuộn được."""
    dim = False
    PANEL = pygame.Rect(260, 100, 440, 392)
    LIST = pygame.Rect(276, 198, 408, 282)
    ROW = 23
    BLUE = (42, 74, 158)

    def __init__(self, app):
        super().__init__(app)
        self.scroll = self.goal = 0.0
        self.grab = None                    # đang kéo danh sách: (y chuột, vị trí cuộn lúc bắt đầu)
        self.seen: list[str] = []
        self.born = pygame.time.get_ticks()
        self.fresh: dict[int, int] = {}     # dòng vừa đổi -> thời điểm đổi, để nháy sáng

    def close(self) -> None:
        self.session.request({"type": "stat_test", "undo": True})      # trả lại chỉ số nếu vừa bấm thử
        super().close()

    def draw(self, ui) -> None:
        canvas, drift = ui.canvas, slide_in(self.born, 700)
        panel, seen = self.PANEL.move(drift, 0), self.LIST.move(drift, 0)
        pygame.draw.rect(canvas, (44, 52, 74), panel, border_radius=10)
        pygame.draw.rect(canvas, (250, 251, 253), panel.inflate(-4, -4), border_radius=8)
        self._portrait(ui, panel.centerx, panel.y + 58)
        name = ui.text(self.state.name, (panel.centerx, panel.y + 74), 18, self.BLUE, align="center")
        line = name.inflate(28, 0)
        pygame.draw.line(canvas, (120, 158, 222), (line.x, name.bottom), (line.right, name.bottom), 2)

        toggled = bool(self.seen) and ui.tapped((0, 0, 0, 0), pygame.K_c)      # bỏ qua chính lần bấm C để mở bảng
        rows, now = self.session.stats.profile_rows(), pygame.time.get_ticks()
        texts = [text for text, _tip in rows]
        self.fresh.update({i: now for i, (old, new) in enumerate(zip(self.seen, texts)) if old != new})
        self.seen = texts
        self._scroll(ui, len(rows) * self.ROW - self.LIST.h)
        canvas.set_clip(seen)
        for index, (text, tip) in enumerate(rows):
            rect = pygame.Rect(seen.x, seen.y + index * self.ROW - round(self.scroll), seen.w - 14, self.ROW)
            if not rect.colliderect(seen):
                continue
            glow = 1 - (now - self.fresh.get(index, -10000)) / 900
            if glow > 0:
                pygame.draw.rect(canvas, tuple(round(250 - (250 - c) * glow) for c in (186, 240, 170)), rect, border_radius=5)
            elif ui.hover(rect.clip(seen)):
                pygame.draw.rect(canvas, (230, 238, 252), rect, border_radius=5)
            if ui.hover(rect.clip(seen)):
                ui.tooltip = tip
            pygame.draw.circle(canvas, (34, 112, 44), (rect.x + 9, rect.centery), 4)
            pygame.draw.circle(canvas, (104, 206, 92), (rect.x + 9, rect.centery - 1), 3)
            ui.text(text, (rect.x + 20, rect.y), 16, self.BLUE)
        canvas.set_clip(None)
        if ui.softkey("right", "Thôi") or toggled:
            self.close()
        elif self.session.engine.cheats and ui.tapped((0, 0, 0, 0), pygame.K_t):
            self.session.request({"type": "stat_test"})

    def _portrait(self, ui, x: int, ground: int) -> None:
        look, beat = self.state.equipped, pygame.time.get_ticks() // 125
        blink = pygame.time.get_ticks() % 3600 < 130
        pygame.draw.ellipse(ui.canvas, (214, 220, 232), (x - 42, ground - 10, 84, 16))
        if look.get("pet"):
            pet = ui.assets.pet_portrait(self.state.pet_skin(look["pet"]), "left", 64, 60)
            ui.canvas.blit(pet, pet.get_rect(midbottom=(x + 78, ground + 4)))
        picture = ui.assets.avatar(look, "left", 0, blink, beat)
        foot = avatar.foot(picture)
        picture = pygame.transform.scale_by(picture, 2)
        ui.canvas.blit(picture, picture.get_rect(midbottom=(x, ground + foot * 2)))

    def _scroll(self, ui, limit: int) -> None:
        """Cuộn bằng con lăn, phím lên xuống hoặc kéo chuột."""
        self.goal -= ui.wheel * self.ROW * 2
        for key, step in ((pygame.K_UP, -1), (pygame.K_DOWN, 1), (pygame.K_PAGEUP, -8), (pygame.K_PAGEDOWN, 8)):
            if key in ui.taps:
                self.goal += step * self.ROW
        if ui.tapped(self.LIST):
            self.grab = (ui.mouse[1], self.goal)
        if self.grab and pygame.mouse.get_pressed()[0]:
            self.goal = self.grab[1] + self.grab[0] - ui.mouse[1]
        else:
            self.grab = None
        self.goal = max(0.0, min(limit, self.goal))
        self.scroll += (self.goal - self.scroll) * 0.35
        if abs(self.goal - self.scroll) < 0.5:
            self.scroll = self.goal
        if slide_in(self.born, 700):                      # chưa trượt tới nơi
            return
        track = pygame.Rect(self.LIST.right - 7, self.LIST.y, 5, self.LIST.h)
        size = round(track.h * track.h / (track.h + limit))
        pygame.draw.rect(ui.canvas, (226, 230, 238), track, border_radius=3)
        pygame.draw.rect(ui.canvas, (150, 168, 206),
                         (track.x, track.y + round((track.h - size) * self.scroll / limit), track.w, size), border_radius=3)


# ================================================================ nông trại
class SeedWindow(Window):
    def __init__(self, app, plot: int):
        super().__init__(app)
        self.plot = plot

    def draw(self, ui) -> None:
        area = self.frame(ui, 810, 452, "Chọn hạt giống")
        speed = self.session.stats.get_work_speed_multiplier()
        for index, crop in enumerate(data.CROPS.values()):
            rect = pygame.Rect(area.x + index % 4 * 190, area.y + 8 + index // 4 * 88, 182, 82)
            count, locked = self.state.count(crop.seed), self.state.level < crop.level
            if ui.card(rect, crop.seed == self.app.scene.seed, locked or not count):
                if locked:
                    self.app.toast(f"Cần đạt cấp {crop.level} để trồng {crop.name}.", bad=True)
                elif not count:
                    self.app.toast(f"Hết {data.ITEMS[crop.seed].name}. Mua thêm ở Tiệm hạt giống.", bad=True)
                else:
                    self.close()
                    self.app.scene.plant(self.plot, crop.seed) if self.plot >= 0 else self._pick(crop.seed)
            ui.canvas.blit(ui.assets.icon(crop.seed), (rect.x + 8, rect.y + 18))
            ui.text(crop.name, (rect.x + 64, rect.y + 10), 17)
            ui.text(f"Lớn: {data.fmt_time(crop.grow_seconds * speed)}", (rect.x + 64, rect.y + 33), 14, MUTED)
            ui.text(f"Cần Lv.{crop.level}" if locked else f"Còn: {count}", (rect.x + 64, rect.y + 53), 15,
                    RED if locked or not count else GREEN)
        ui.text("Hạt vừa chọn được nhớ lại: click ô trống khác để gieo tiếp.", (area.centerx, area.bottom - 20),
                15, MUTED, align="center")

    def _pick(self, seed: str) -> None:
        self.app.scene.seed = seed


class PlotWindow(Window):
    def __init__(self, app, plot: int):
        super().__init__(app)
        self.plot = plot

    def draw(self, ui) -> None:
        plot, now = self.state.plots[self.plot], self.session.now()
        if plot.status(now) != "growing":
            self.close()
            return
        crop = data.CROPS[plot.crop]
        area = self.frame(ui, 500, 270, f"Ô đất {self.plot + 1}: {crop.name}")
        ui.canvas.blit(ui.assets.icon(crop.produce), (area.x + 4, area.y + 16))
        ui.text(f"Chín sau: {data.fmt_time(plot.remaining(now))}", (area.x + 70, area.y + 16), 19)
        ui.bar((area.x + 72, area.y + 50, area.w - 80, 12), plot.progress(now), (120, 214, 84))
        sky = self.session.stats.sky_at(plot.ready_at)
        ui.text(f"Theo dự báo thì chín lúc {sky.name.lower()}." if sky else "Phân bón giảm nửa thời gian còn lại, Phân bón thần thì chín ngay.",
                (area.centerx, area.y + 90), 15, GREEN if sky and sky.word else BROWN, align="center")
        for index, (kind, word, style) in enumerate((("phan_bon", "Phân bón", "green"), ("phan_than", "Phân thần", "orange"))):
            have = self.state.count(kind)
            if ui.button((area.x + index * (area.w // 2 + 4), area.bottom - 52, area.w // 2 - 4, 46), f"{word} ({have})", style, 18, have > 0):
                self.send({"type": "fertilize", "plot": self.plot, "item": kind}, "plant", lambda result: self.app.scene.chore("bon", self.plot))


class AreaWindow(Window):
    """Bản đồ khu vực: chọn một khu để tới thẳng đó."""
    COLUMNS, WIDE = 6, 144

    def draw(self, ui) -> None:
        area = self.frame(ui, 924, 456, "Bản đồ khu vực")
        left = area.centerx - (self.COLUMNS * self.WIDE - 6) // 2
        for index, (key, note) in enumerate((("market", "Mua bán, chế tạo"), ("farm", "Trồng trọt, thu hoạch"),
                                             ("wharf", "Chèo thuyền, câu cá"),
                                             ("bamboo", f"Kênh {self.state.channel}: cấp {data.LINES[self.state.channel].level} trở lên"),
                                             ("orchard", "Săn heo, hái quýt"),
                                             ("dojo", "Tập võ, mua quần áo"),
                                             ("tower1", f"{len(data.TOWER)} tầng quái và boss"),
                                             (data.LAIR_MAP, f"Một mình đấu boss, tốn {data.STAMINA_COST['lair']} Thể lực"),
                                             ("maze1", f"{len(data.MAZE)} tầng, mỗi tầng hai cổng"),
                                             (data.MOUND_MAP, "Trụ giữa bầy quái, chọn bùa"),
                                             (data.VERSE_MAP, "Đánh chuột xếp câu thơ"),
                                             (data.ARENA_MAP, "Lên sàn thi đấu hoặc đứng xem"))):
            game_map = self.app.scene.maps[key]
            rect = pygame.Rect(left + index % self.COLUMNS * self.WIDE, area.y + 10 + index // self.COLUMNS * 192, self.WIDE - 6, 180)
            tower, maze = key in data.TOWER_MAPS, key in data.MAZE_MAPS
            here = self.state.map_id in data.TOWER_MAPS if tower else self.state.map_id in (*data.MAZE_MAPS, data.MAZE_ROOM, data.SECRET_MAP) if maze else key == self.state.map_id
            name = "Tàng Kinh Các" if tower else "Mê Cung" if maze else game_map.name
            need = {"bamboo": data.HUNT_LEVEL, "tower1": data.TOWER_LEVEL, data.LAIR_MAP: data.LAIR_LEVEL, "maze1": data.MAZE_LEVEL, data.MOUND_MAP: data.MOUND_LEVEL, data.VERSE_MAP: data.VERSE_LEVEL}.get(key, 1)
            away = self.state.boss_wait(key, self.app.session.now()) if key == data.LAIR_MAP else 0
            if away:
                note = f"Boss về sau {math.ceil(away / 60)} phút"
            locked = self.state.level < need
            hit = ui.card(rect, here, locked)
            whole, middle = self.app.scene.thumbnails(key), game_map.size[0] // 2
            part = pygame.Rect(0, 0, min(whole.get_width(), whole.get_height() * 122 // 90), whole.get_height())   # khu dài thì chỉ lấy khúc giữa
            part.centerx = middle
            small = pygame.transform.smoothscale(whole.subsurface(part), (122, 90))
            ui.canvas.blit(small, (rect.x + 8, rect.y + 8))
            size = next(size for size in (16, 15, 14, 13) if ui.fonts.font(size).size(name)[0] <= rect.w - 10 or size == 13)      # tên dài thì chữ nhỏ lại
            ui.text(name, (rect.centerx, rect.y + 113), size, align="center")
            words = "Bạn đang ở đây" if here else f"Cần đạt cấp {need}" if locked else note
            for row, line in enumerate(ui.fonts.wrap(words, 13, rect.w - 12)[:3]):
                ui.text(line, (rect.centerx, rect.y + 134 + row * 15), 13, GREEN if here else RED if locked else MUTED, align="center")
            if hit and locked:
                self.app.toast(f"Cần đạt cấp {need} để vào {name}.", bad=True)
            elif hit and (tower or maze or key in (data.MOUND_MAP, data.VERSE_MAP)):
                self.close()
                self.app.open((TowerWindow if tower else MazeWindow if maze else MoundWindow if key == data.MOUND_MAP else VerseWindow)(self.app))
            elif hit and not here:
                self.close()
                self.app.scene.travel(key)


# ================================================================ Đấu Trường
class ArenaWindow(Window):
    """Trọng tài: ghi danh, mời đối thủ máy ở ba mức độ khó, hoặc chỉ xem máy đấu với nhau."""

    def __init__(self, app):
        super().__init__(app)
        self.mode, self.count = data.MODE, 1

    def draw(self, ui) -> None:
        area, hunt = self.frame(ui, 640, 430, "Đấu Trường"), self.app.scene.hunt
        bout = hunt.bout if hunt else None
        if not bout:
            self.close()
            return
        free, signed, low = bout["phase"] in ("idle", "call"), bout["role"] == "queue", self.state.level < data.PK_LEVEL
        for row, line in enumerate((f"Đủ hai người ghi danh là vào trận, mỗi lượt tối đa {data.BOUT_MAX} người.",
                                    "Mạnh ai nấy đánh, ai trụ lại cuối cùng thì thắng và giữ đài.",
                                    "Vào trận ai cũng đầy máu. Thua không mất gì, ra ngoài sàn xem tiếp.")):
            ui.text(line, (area.centerx, area.y + 14 + row * 24), 15, BROWN, align="center")
        words = f"{bout['queue']} người đang chờ" if free else f"Đang có trận, còn {len(bout['fighters'])} người trên sàn"
        ui.text(words + (f". Giữ đài: {bout['champ']}" if bout["champ"] else ""), (area.centerx, area.y + 92), 15, GREEN, align="center")
        if ui.button((area.centerx - 130, area.y + 108, 260, 46), f"Cần đạt cấp {data.PK_LEVEL} để lên sàn" if low else "Rút tên" if signed else "Ghi danh lên sàn", "red" if signed else "green", 18, not low and bout["role"] != "fight"):
            self.close()
            self.app.scene.toggle_bout()
        ui.text("Chưa có ai? Mời đối thủ máy", (area.centerx, area.y + 180), 17, BLUE, align="center")
        for index, mode in enumerate(data.MODES.values()):
            if ui.button((area.centerx - 170 + index * 116, area.y + 198, 108, 38), mode.name, "orange" if mode.id == self.mode else "wood", 17):
                self.mode = mode.id
        ui.text("Số người", (area.centerx - 170, area.y + 253), 16, BROWN)
        for index in range(1, 6):
            if ui.button((area.centerx - 82 + (index - 1) * 52, area.y + 244, 46, 38), str(index), "orange" if index == self.count else "wood", 17):
                self.count = index
        if ui.button((area.centerx - 240, area.y + 298, 234, 46), "Đấu với máy", "green", 18, free and not low):
            self.invite(self.count, True)
        if ui.button((area.centerx + 6, area.y + 298, 234, 46), "Xem máy đấu", "wood", 18, free):
            self.invite(max(2, self.count), False)

    def invite(self, count: int, join: bool) -> None:
        def told(result):
            self.app.audio.play("bell" if result.ok else "error")
            self.app.toast(result.message, bad=not result.ok, seconds=4)

        def call(result):
            if result is None or result.ok:
                self.app.session.request({"type": "bout_bots", "count": count, "mode": self.mode}, told)
            else:
                told(result)
        self.close()
        if join:
            self.app.session.request({"type": "bout", "on": True}, call)
        else:
            call(None)


# ================================================================ Tàng Kinh Các
class ModeWindow(Window):
    """Khung chọn tầng của một phó bản có ba mức độ khó. Phó bản mới thì kế thừa lớp này, vẽ các tầng rồi gọi mode_bar."""
    place = ""                          # mã trong data.MODE_PLACES

    def __init__(self, app):
        super().__init__(app)
        self.mode = self.state.modes[self.place]

    @property
    def run(self) -> dict:
        return self.state.run(self.place, self.mode)

    def here(self, map_id: str) -> bool:
        """Đang đứng ở khu này, đúng mức đang xem."""
        return map_id == self.state.map_id and self.mode == self.state.modes[self.place]

    def level(self, spot) -> int:
        return data.mode_level(self.place, spot.level, self.mode)

    def mode_bar(self, ui, area) -> None:
        """Ba nút Dễ, Thường, Khó trên cùng. Gọi sau khi vẽ các tầng để khung chọn bằng phím bắt đầu ở tầng, không phải ở nút Dễ."""
        for index, mode in enumerate(data.MODES.values()):
            if ui.button((area.x + index * 112, area.y + 2, 106, 38), mode.name, "orange" if mode.id == self.mode else "wood", 18):
                self.mode = mode.id
        mode, rate = data.MODES[self.mode], lambda value: f"{round(value * 100)}%"
        for row, line in enumerate((f"Máu quái {rate(mode.hp)}, sát thương {rate(mode.damage)}", f"Phần thưởng {rate(mode.reward)}" + ("" if mode.title else ", không có danh hiệu"))):
            ui.text(line, (area.x + 348, area.y + 3 + row * 19), 14, BROWN if row == 0 else GREEN)


class TowerWindow(ModeWindow):
    """Chọn tầng để vào. Tầng đã mở trong ngày thì vào thẳng được, tầng ngay trên Các Chủ thì mở mãi khi đã hạ được ông."""
    place, COLUMNS = "tower", 2

    def draw(self, ui) -> None:
        area, state, deep = self.frame(ui, 924, 496, "Tàng Kinh Các"), self.state, self.run["deep"]
        wide = (area.w - 10) // self.COLUMNS
        for index, spot in enumerate(data.TOWER):
            number = index + 1
            rect = pygame.Rect(area.x + index % 2 * (wide + 10), area.y + 50 + index // 2 * 66, wide, 62)
            locked, here = not state.tower_opens(number, self.mode), self.here(spot.map)
            hit = ui.card(rect, here, locked)
            small = pygame.transform.smoothscale(self.app.scene.thumbnails(spot.map), (104, 47))
            ui.canvas.blit(small, (rect.x + 8, rect.y + 7))
            ui.text(f"Tầng {number}: {spot.name}", (rect.x + 122, rect.y + 5), 17)
            weak = state.level < self.level(spot)
            ui.text(f"Boss: {data.FOES[spot.boss].name}", (rect.x + 122, rect.y + 26), 13, MUTED)
            ui.text(f"Nên có cấp {self.level(spot)}", (rect.x + 122, rect.y + 42), 13, RED if weak else MUTED)
            words, color = ("Chưa mở", MUTED) if locked else ("Đang ở đây", GREEN) if here else ("Vào", BLUE)
            ui.text(words, (rect.right - 14, rect.y + 5), 16, color, align="right")
            taken = number in state.tower_bosses
            ui.text("Đã nhận hôm nay" if taken else "Quà: trang phục" if spot.gift == "gear" else "Quà: bí kíp", (rect.right - 14, rect.y + 42), 13,
                    MUTED if taken else GREEN, align="right")
            if hit and locked:
                goal = data.TOWER_KEEP if number == data.TOWER_KEEP + 1 else deep
                self.app.toast(f"Hạ boss tầng {goal} ở mức {data.MODES[self.mode].name} để mở " + ("tầng này." if goal == number - 1 else "tầng tiếp theo."), bad=True)
            elif hit and not here:
                self.close()
                self.app.scene.travel(spot.map, self.mode)
        cost = data.STAMINA_COST["tower"]
        top = data.TOWER_KEEP + 1
        for row, line in enumerate((f"Mỗi lần vào tốn {cost} Thể lực, qua cổng thì không tốn. Sang ngày mới leo lại từ tầng 1.",
                                    f"Đã hạ {data.NPCS['cac_chu'].name} ở mức nào thì từ đó luôn vào thẳng được tầng {top} của mức ấy.",
                                    "Mỗi mức leo riêng. Đồ và quà mỗi ngày chỉ nhận một lần, tính theo mức lúc nhận.")):
            ui.text(line, (area.centerx, area.bottom - 58 + row * 19), 14, BROWN, align="center")
        self.mode_bar(ui, area)


class MazeWindow(ModeWindow):
    """Chọn chỗ vào Mê Cung: tầng 1, hoặc tầng 5, 9 nếu hôm nay đã đi tới đó."""
    place = "maze"

    def draw(self, ui) -> None:
        area, state, run = self.frame(ui, 700, 464, "Mê Cung"), self.state, self.run
        for index, number in enumerate(data.MAZE_DOORS):
            spot, last = data.MAZE[number - 1], (*data.MAZE_DOORS, len(data.MAZE) + 1)[index + 1] - 1
            rect = pygame.Rect(area.x, area.y + 50 + index * 84, area.w, 78)
            locked, here = number > run["deep"], self.here(spot.map)
            hit = ui.card(rect, here, locked)
            whole = self.app.scene.thumbnails(spot.map)
            ui.canvas.blit(pygame.transform.smoothscale(whole, (104, 62)), (rect.x + 8, rect.y + 8))
            ui.text(f"Vào từ tầng {number}: {spot.name}", (rect.x + 124, rect.y + 10), 18)
            ui.text(f"Nên có cấp {self.level(spot)}", (rect.x + 124, rect.y + 42), 14, RED if state.level < self.level(spot) else MUTED)
            for step, floor in enumerate(range(number, last + 1)):      # bốn chấm: tầng nào hôm nay đã dọn sạch quái
                x, done = rect.x + 262 + step * 40, floor in run["cleared"]
                pygame.draw.circle(ui.canvas, BROWN, (x, rect.y + 50), 13)
                pygame.draw.circle(ui.canvas, (120, 196, 96) if done else CREAM, (x, rect.y + 50), 11)
                ui.text(floor, (x, rect.y + 50), 13, WHITE if done else MUTED, align="center")
            words, color = (f"Tới tầng {number} mới mở", MUTED) if locked else ("Đang ở đây", GREEN) if here else ("Vào", BLUE)
            ui.text(words, (rect.right - 16, rect.y + 10), 17 if not locked else 14, color, align="right")
            gift = data.MAZE_GIFTS.get(last)
            taken = last in state.maze_gifts
            ui.text(("Đã nhận quà" if taken else f"Qua tầng {last}: {data.fmt_money(data.reward(gift, self.mode))} Thóc" if gift else "Qua tầng cuối: Kho báu"),
                    (rect.right - 16, rect.y + 42), 14, MUTED if taken else GREEN, align="right")
            if hit and locked:
                self.app.toast(f"Hôm nay bạn chưa tới tầng {number} ở mức {data.MODES[self.mode].name}.", bad=True)
            elif hit and not here:
                self.close()
                self.app.scene.travel(spot.map, self.mode)
        cost = data.STAMINA_COST["maze"]
        for row, line in enumerate(("Hạ hết quái thì hai cổng mở: một cổng đi tiếp, một cổng đưa về tầng cũ.", "Đom đóm hay bay quanh cổng đúng, nhưng thỉnh thoảng cũng lầm.",
                                    f"Mỗi lần vào tốn {cost} Thể lực, qua cổng thì không tốn. Ngày mới cổng xáo lại, đi lại từ tầng 1.",
                                    f"Mỗi ngày có {len(data.MAZE) // data.SECRET_SPAN} lối ẩn dẫn tới mê cung bí ẩn, hôm nay đã mở {len(state.maze_secrets)} rương.",
                                    "Mỗi mức đi riêng từ tầng 1. Quà mỗi ngày chỉ nhận một lần, tính theo mức lúc nhận.")):
            ui.text(line, (area.centerx, area.y + 312 + row * 20), 14, BROWN, align="center")
        self.mode_bar(ui, area)


class MoundWindow(ModeWindow):
    """Vào Gò Ma: chọn mức, xem kỷ lục và phần thưởng."""
    place = data.MOUND_MAP

    def draw(self, ui) -> None:
        area, state = self.frame(ui, 700, 420, data.MOUND_NAME), self.state
        rect = pygame.Rect(area.x, area.y + 50, area.w, 128)
        inside, best, level = state.map_id == data.MOUND_MAP, state.goma_best.get(self.mode, 0), data.mode_level(self.place, data.MOUND_LEVEL, self.mode)
        hit = ui.card(rect, False)
        whole = self.app.scene.thumbnails(data.MOUND_MAP)
        ui.canvas.blit(pygame.transform.smoothscale(whole, (164, 110)), (rect.x + 9, rect.y + 9))
        ui.text("Vào từ đầu đêm" if inside else "Vào Gò Ma", (rect.x + 188, rect.y + 12), 20, BLUE)
        ui.text(f"Nên có cấp {level}", (rect.x + 188, rect.y + 42), 15, RED if state.level < level else MUTED)
        ui.text(f"Kỷ lục mức {data.MODES[self.mode].name}: {best // 60}:{best % 60:02d}" if best else f"Chưa có kỷ lục mức {data.MODES[self.mode].name}", (rect.x + 188, rect.y + 66), 15, GREEN if best else MUTED)
        taken = state.goma_day == datetime.fromtimestamp(self.session.now()).strftime("%Y-%m-%d")
        prize = data.mode_prize(data.MOUND_PRIZE, self.mode)
        ui.text("Đã nhận rương hôm nay" if taken else f"Rương hôm nay: {data.fmt_money(prize['thoc'])} Thóc, {prize['gold']} Gold và một món đồ", (rect.x + 188, rect.y + 92), 14, MUTED if taken else GREEN)
        minutes, every = data.MOUND_GOAL // 60, data.MOUND_BOSS_EVERY // 60
        for row, line in enumerate((f"Trụ đủ {minutes} phút là qua ải, sau đó đánh tiếp bao lâu cũng được để phá kỷ lục.",
                                    "Quái gục để lại đốm sáng. Nhặt đầy thanh thì chọn một trong ba lá bùa.",
                                    "Bùa chọn trùng thì lên bậc, và chỉ dùng trong lượt đó.",
                                    f"Cứ {every} phút {data.FOES[data.MOUND_BOSS].name} ra một lần. Hạ được thì cả bầy tan theo.",
                                    f"Mỗi lần vào tốn {data.STAMINA_COST[data.MOUND_MAP]} Thể lực, thua không mất gì.")):
            ui.text(line, (area.centerx, area.y + 202 + row * 26), 15, BROWN, align="center")
        self.mode_bar(ui, area)
        if hit:
            self.close()
            self.app.scene.travel(data.MOUND_MAP, self.mode)


class VerseWindow(ModeWindow):
    """Vào Phu Tử Trận: chọn mức, xem quà từng hạng theo tốc độ và kỷ lục."""
    place = data.VERSE_MAP
    WORDS = {"de": "câu 6 chữ dễ thuộc", "thuong": "câu 8 chữ", "kho": "cặp lục bát 14 chữ"}

    def draw(self, ui) -> None:
        area, state = self.frame(ui, 700, 446, data.VERSE_NAME), self.state
        rect = pygame.Rect(area.x, area.y + 50, area.w, 112)
        inside, best, level = state.map_id == data.VERSE_MAP, state.phutu_best.get(self.mode, 0), data.mode_level(self.place, data.VERSE_FIT, self.mode)
        hit = ui.card(rect, False)
        ui.canvas.blit(pygame.transform.smoothscale(self.app.scene.thumbnails(data.VERSE_MAP), (146, 95)), (rect.x + 9, rect.y + 9))
        ui.text("Vào lại với những câu thơ khác" if inside else "Vào Phu Tử Trận", (rect.x + 172, rect.y + 12), 20, BLUE)
        ui.text(f"Nên có cấp {level}. Giải {data.VERSE_LINES} {self.WORDS[self.mode]} thì boss ra.", (rect.x + 172, rect.y + 44), 15, RED if state.level < level else MUTED)
        ui.text(f"Nhanh nhất: {best // 60}:{best % 60:02d}, hạng {data.VERSE_RANKS[data.verse_rank(self.mode, best) - 1]}" if best else f"Chưa xong lần nào ở mức {data.MODES[self.mode].name}",
                (rect.x + 172, rect.y + 72), 15, GREEN if best else MUTED)
        today = datetime.fromtimestamp(self.session.now()).strftime("%Y-%m-%d")
        got = state.phutu_rank if state.phutu_day == today else 0
        ui.text("Xong càng nhanh, đỗ càng cao, quà càng nhiều. Hạng cao gồm cả quà hạng dưới.", (area.centerx, area.y + 182), 15, BROWN, align="center")
        for row in range(len(data.VERSE_RANKS)):
            rank = len(data.VERSE_RANKS) - row
            box = pygame.Rect(area.x, area.y + 198 + row * 36, area.w, 33)
            pygame.draw.rect(ui.canvas, (186, 144, 96), box, border_radius=7)
            pygame.draw.rect(ui.canvas, (226, 240, 200) if rank <= got else (250, 234, 198), box.inflate(-4, -4), border_radius=5)
            limit = data.VERSE_TIMES[self.mode][rank - 2] if rank > 1 else 0
            ui.text(data.VERSE_RANKS[rank - 1], (box.x + 14, box.y + 6), 16, BLUE)
            ui.text(f"trong {limit // 60}:{limit % 60:02d}" if limit else "xong là được", (box.x + 138, box.y + 8), 14, BROWN)
            prize = data.verse_prize(self.mode, rank - 1, rank)
            words = [f"+{data.fmt_money(prize['thoc'])} Thóc", f"{prize['gold']} Gold", *(f"{amount} {data.ITEMS[key].name}" for key, amount in prize["items"].items())]
            words += ["1 món đồ"] if rank == data.VERSE_GEAR_RANK else []
            ui.text("Đã nhận hôm nay" if rank <= got else ", ".join(words), (box.right - 14, box.y + 8), 14, MUTED if rank <= got else GREEN, align="right")
        for row, line in enumerate(("Mỗi phần quà nhận một lần mỗi ngày: đi lại nhanh hơn thì nhận thêm phần còn thiếu.",
                                    f"Mỗi lần vào tốn {data.STAMINA_COST[data.VERSE_MAP]} Thể lực, thua không mất gì. Bí chữ thì hỏi Thầy Đồ.")):
            ui.text(line, (area.centerx, area.y + 352 + row * 20), 14, BROWN, align="center")
        self.mode_bar(ui, area)
        if hit:
            self.close()
            self.app.scene.travel(data.VERSE_MAP, self.mode)


class VerseResultWindow(Window):
    """Kết quả một lượt Phu Tử Trận: hạng, thời gian, trọn câu thơ. Đóng lại thì mở rương."""

    def __init__(self, app, loot: dict):
        super().__init__(app)
        self.loot = loot

    def draw(self, ui) -> None:
        news = self.loot["verse"]
        area = self.frame(ui, 640, 356, f"Đỗ {data.VERSE_RANKS[news['rank'] - 1]}!")
        for row, (line, source) in enumerate(news["lines"]):
            ui.text(f"{line} ({source})", (area.centerx, area.y + 10 + row * 22), 15, (150, 30, 34), align="center")
        seconds, mode = news["seconds"], self.app.scene.hunt.mode if self.app.scene.hunt else data.MODE
        ui.text(f"Xong trong {seconds // 60}:{seconds % 60:02d}" + (", kỷ lục mới!" if news["record"] else ""), (area.centerx, area.y + 124), 20, BLUE, align="center")
        words = ["Không đánh sai chữ nào!" if not news["mistakes"] else f"Đánh sai {news['mistakes']} lần."]
        words[0] += f" Thưởng thêm {news['iq']} điểm IQ." if news["iq"] else ""
        if news["rank"] < len(data.VERSE_RANKS):
            limit = data.VERSE_TIMES[mode][news["rank"] - 1]
            words.append(f"Xong trong {limit // 60}:{limit % 60:02d} thì đỗ {data.VERSE_RANKS[news['rank']]}.")
        words.append("Rương quà đang chờ bạn." if news["fresh"] else "Hôm nay bạn đã nhận hết quà của hạng này.")
        if self.loot.get("title"):
            words.append(f"Dân làng gọi bạn là {self.loot['title']}! Đổi danh hiệu trong Sổ làng (phím L).")
        for row, line in enumerate(words):
            ui.text(line, (area.centerx, area.y + 156 + row * 24), 15, BROWN, align="center")
        if ui.button((area.centerx - 100, area.bottom - 48, 200, 46), "Mở rương" if news["fresh"] else "Xong", "green", 19):
            self.back()

    def back(self) -> None:
        self.close()
        self.app.offer_prize(data.VERSE_MAP)


class CharmWindow(Window):
    """Gò Ma: chọn một trong ba lá bùa. Không đóng được, phải chọn mới đánh tiếp."""
    closable = False
    CALM = 450                          # mở ra bấy nhiêu mili giây mới nhận phím, để khỏi chọn nhầm khi đang bấm dồn

    def __init__(self, app):
        super().__init__(app)
        self.born = pygame.time.get_ticks()

    def draw(self, ui) -> None:
        night = self.app.scene.hunt.night if self.app.scene.hunt else None
        if not night or not night.status["offer"]:
            self.close()
            return
        offer = night.status["offer"]
        area = self.frame(ui, 700, 356, "Chọn một lá bùa")
        ready, left = pygame.time.get_ticks() - self.born >= self.CALM, area.centerx - (len(offer) * 212 - 10) // 2
        for index, key in enumerate(offer):
            rect = pygame.Rect(left + index * 212, area.y + 6, 202, 256)
            hit = charms.charm_card(ui, rect, key, night.status["charms"].get(key, 0), False)
            ui.text(index + 1, (rect.x + 12, rect.y + 7), 16, MUTED)
            if ready and (hit or ui.enabled and pygame.K_1 + index in ui.taps):
                self.pick(night, key)
                return
        words = f"Còn {math.ceil(night.status.get('left', 0))} giây, quá giờ thì rút đại một lá. Bấm phím 1, 2, 3" if self.app.scene.hunt.mates else "Bấm phím 1, 2, 3, hoặc phím di chuyển rồi Enter"
        ui.text(words, (area.centerx, area.bottom - 6), 14, BROWN, align="center")

    def pick(self, night, key: str) -> None:
        def done(result):
            self.close()
            if result.ok:
                self.app.audio.play("level")
                night.chosen(key, result.payload["charms"][key])
            else:
                self.app.toast(result.message, bad=True)
        self.session.request({"type": "mound_charm", "charm": key}, done)


def _worn_with(state, key: str) -> dict:
    """Bộ đồ đang mặc nếu thay thêm món `key`."""
    item, look = data.ITEMS[key], dict(state.equipped)
    look[item.slot] = key
    if item.full:
        look["bottom"] = ""
    elif item.slot == "bottom" and look["outfit"] and data.ITEMS[look["outfit"]].full:
        look["outfit"] = ""
    return look


class GearWindow(Window):
    """Món trang phục boss vừa cho."""

    def __init__(self, app, item: str):
        super().__init__(app)
        self.item = item

    def draw(self, ui) -> None:
        item, area = data.ITEMS[self.item], self.frame(ui, 460, 330, "Boss rơi vũ khí!" if self.item in data.WEAPONS else "Boss rơi trang phục!")
        preview(ui, pygame.Rect(area.x, area.y + 14, 170, 216), _worn_with(self.state, self.item), skin=self.state.pet_skin)
        x = area.x + 190
        ui.slot((x, area.y + 16, 68, 68), self.item, spot=False)
        y = area.y + 96
        for text, size, color in ((item.name, 19, BLUE), (data.SLOT_NAMES[item.slot], 15, MUTED), (data.gear_note(self.item), 15, GREEN)):
            for line in ui.fonts.wrap(text, size, area.right - x):
                ui.text(line, (x, y), size, color)
                y += size + 7
        if ui.button((x, area.bottom - 46, 104, 42), "Mặc ngay", "green", 16):
            self.send({"type": "equip", "slot": item.slot, "item": self.item})
            self.close()
        elif ui.button((x + 112, area.bottom - 46, 92, 42), "Để sau", "wood", 16):
            self.close()


class PrizeWindow(Window):
    """Rương quà phó bản: chọn 1 món, kèm Thóc, Gold và nguyên liệu. Đóng lại thì rương vẫn còn đó."""

    PLACES = {"tower": ("Quà phó bản", "Bạn đã chinh phục Tàng Kinh Các!", data.TOWER_PRIZE),
              "maze": ("Kho báu", "Bạn đã vượt qua Mê Cung!", data.MAZE_PRIZE),
              data.MOUND_MAP: ("Rương Gò Ma", f"Bạn đã trụ đủ {data.MOUND_GOAL // 60} phút ở Gò Ma!", data.MOUND_PRIZE),
              data.VERSE_MAP: ("Rương Phu Tử Trận", "Thầy Đồ thưởng cho người thuộc thơ!", None)}      # None: trong rương có gì thì xem state.phutu_chest

    def __init__(self, app, place: str = "tower"):
        super().__init__(app)
        self.picked, self.place = "", place

    def draw(self, ui) -> None:
        name, words, prize = self.PLACES[self.place]
        prize = data.mode_prize(prize, self.state.prize_modes[self.place]) if prize else self.state.phutu_chest
        area = self.frame(ui, 640, 446, name)
        left = [key for key in getattr(self.state, f"{self.place}_picks") if key not in self.state.wardrobe]
        if self.picked not in left:
            self.picked = ""
        ui.text(f"{words} Chọn một món:" if left else words,
                (area.centerx, area.y + 12), 17, BROWN, align="center")
        for index, key in enumerate(left):
            rect = pygame.Rect(area.x + 2 + index * 200, area.y + 32, 190, 246)
            if ui.card(rect, key == self.picked, pick=True):
                self.picked = key
            preview(ui, pygame.Rect(rect.x + 14, rect.y + 10, 162, 172), _worn_with(self.state, key), skin=self.state.pet_skin)
            ui.text(data.ITEMS[key].name, (rect.centerx, rect.y + 198), 15, BLUE, align="center")
            for row, line in enumerate(ui.fonts.wrap(data.gear_note(key), 12, rect.w - 16)[:2]):
                ui.text(line, (rect.centerx, rect.y + 219 + row * 14), 12, GREEN, align="center")
        extra = ", ".join(f"{amount} {data.ITEMS[key].name}" for key, amount in prize["items"].items())
        for row, line in enumerate(ui.fonts.wrap(f"Kèm {data.fmt_money(prize['thoc'])} Thóc, {prize['gold']} Gold, {extra}", 15, area.w - 10)):
            ui.text(line, (area.centerx, area.y + 300 + row * 20), 15, BROWN, align="center")
        if ui.button((area.centerx - 100, area.bottom - 48, 200, 46), "Nhận quà", "green", 19, bool(self.picked) or not left):
            self.send({"type": f"{self.place}_pick", "item": self.picked}, "level")
            self.close()


# ================================================================ kênh, chat, tùy chọn
class ChannelWindow(Window):
    def draw(self, ui) -> None:
        if data.line_of(self.state.map_id, 1):
            self._grounds(ui)
            return
        area = self.frame(ui, 520, 360, "Chọn kênh")
        for index in range(data.CHANNEL_COUNT):
            channel = index + 1
            here = channel == self.state.channel
            rect = (area.x + index % 2 * 236, area.y + 12 + index // 2 * 62, 226, 54)
            if ui.button(rect, f"Kênh {channel}" + (" (đang ở)" if here else ""), "orange" if here else "wood", 18) \
                    and not here:
                self.send({"type": "channel", "channel": channel}, then=self._moved)
        ui.paragraph("Bản chơi đơn: dân làng ở mỗi kênh do máy điều khiển. "
                     "Người chơi thật sẽ có khi lên bản Multiplayer.",
                     (area.x, area.bottom - 58, area.w, 0), 15, MUTED)

    def _grounds(self, ui) -> None:
        """Bãi Tre: mỗi kênh một bầy quái, thấp cấp thì vẫn vào được nhưng có nhắc."""
        area = self.frame(ui, 700, 452, "Chọn kênh Bãi Tre")
        for row, (channel, line) in enumerate(data.LINES.items()):
            rect, here = pygame.Rect(area.x, area.y + 8 + row * 72, area.w, 66), channel == self.state.channel
            low = self.state.level < line.level
            if ui.card(rect, here) and not here:
                self.send({"type": "channel", "channel": channel}, then=self._moved)
            ui.text(f"Kênh {channel}", (rect.x + 14, rect.y + 10), 19)
            ui.text("đang ở đây" if here else f"cấp {line.level} trở lên", (rect.x + 14, rect.y + 36), 15, GREEN if here else RED if low else BROWN)
            kinds = list(dict.fromkeys(key for key in line.herd if not data.FOES[key].strength))
            left = rect.x + 150
            for key in kinds[:-1]:
                icon = self._picture(key)
                ui.canvas.blit(icon, icon.get_rect(midbottom=(left + 24, rect.bottom - 8)))
                left += 56
            left = rect.x + 330
            ui.text(", ".join(line.foes[key].name for key in kinds[:-1]), (left, rect.y + 10), 16)
            boss = line.foes[kinds[-1]]
            ui.text(f"{boss.name} {data.fmt_money(boss.hp)} máu, mỗi quái chừng {line.foes[kinds[-2]].exp} EXP", (left, rect.y + 36), 14, MUTED)
        ui.text("Gold của Trộm Gà chỉ nhận một lần mỗi ngày, hạ ở kênh nào cũng tính.", (area.x, area.bottom - 24), 15, MUTED)

    def _picture(self, key: str) -> pygame.Surface:
        """Hình nhỏ của một loại quái."""
        kind = data.FOES[key]
        picture = self.app.assets.cell(f"foes/{key}", 0, 0, kind.poses, kind.coats)
        picture = picture.subsurface(picture.get_bounding_rect())
        rate = min(1, 48 / max(picture.get_size()))
        return pygame.transform.smoothscale_by(picture, rate) if rate < 1 else picture

    def _moved(self, result) -> None:
        scene = self.app.scene
        if "hunt" in result.payload:                      # Bãi Tre: sang bầy quái của kênh kia
            scene.enter(self.state.map_id, result.payload["hunt"])
            scene.herald()
        scene.fill_channel()
        scene.fade = 1.0
        self.close()


def read_cheat(text: str) -> dict | None:
    """Đổi "/tiền 100k" thành lệnh cho engine; None nếu gõ sai. Có dấu hay không dấu đều được."""
    plain = "".join(char for char in unicodedata.normalize("NFD", text.lower().replace("đ", "d")) if not unicodedata.combining(char))
    word, _space, rest = plain.strip().partition(" ")
    what, need_number = ChatWindow.CHEATS.get(word, ("", False))
    if not what:
        return None
    if not need_number:
        return {"type": "cheat", "what": what}
    number = re.fullmatch(r"([+-]?)(\d+)(k|tr)?", re.sub(r"[\s.,_]", "", rest))
    if not number:
        return None
    sign, digits, unit = number.groups()
    amount = int(digits) * {"k": 1000, "tr": 1000000}.get(unit, 1)
    return {"type": "cheat", "what": what, "amount": -amount if sign == "-" else amount}


class ChatWindow(Window):
    guided = False                      # phím chữ dành cho ô nhập
    CHEATS = {"/tien": ("thoc", True), "/thoc": ("thoc", True), "/gold": ("gold", True), "/cap": ("level", True),
              "/theluc": ("stamina", False), "/chin": ("ripe", False), "/tang": ("floor", True), "/mecung": ("maze", True), "/bian": ("secret", True), "/ren": ("forge", True), "/pet": ("pet", True), "/langmoi": ("village", False), "/troi": ("sky", True), "/goma": ("mound", True), "/tho": ("verse", False), "/dongdoi": ("buddy", False), "/doithu": ("rival", True), "/canh": ("sign", True)}
    HELP = ("/tien 100k: thêm Thóc (100k, 5tr)", "/gold 50: thêm Gold", "/cap 20: lên cấp 20",
            "/theluc: hồi đầy Thể lực", "/chin: cây trồng chín ngay", "/tang 3: tới tầng 3 Tàng Kinh Các",
            "/ren 5: rèn mọi vũ khí đang có lên bậc 5", "/pet 10: thú cưng đang dắt lên cấp 10",
            "/langmoi: làng trước và sau khi dựng", "/mecung 7: tới tầng 7 Mê Cung",
            f"/bian 1: mê cung bí ẩn (1 tới {len(data.SECRETS)})", "/troi 3: đổi trời ở Nông Trại, số 1 tới 5",
            "/goma 7: đang ở Gò Ma thì tua tới phút 7", "/tho: xem đáp án Phu Tử Trận",
            "/dongdoi: ở Bãi Tre, gọi bạn máy tới đánh cùng", "/doithu 2: tập PK, 1 dễ 2 thường 3 khó 0 về",
            "/canh 5: đổi canh, từ 1 Tý tới 12 Hợi")

    def __init__(self, app):
        super().__init__(app)
        self.text = ""

    def draw(self, ui) -> None:
        cheats = self.session.engine.cheats
        area = self.frame(ui, 680, 400 if cheats else 170, "Trò chuyện")
        if cheats:
            ui.text("Lệnh thử (đổi thật vào file lưu):", (area.x, area.y + 82), 15, BROWN)
            for index, line in enumerate(self.HELP):
                ui.text(line, (area.x + index % 2 * 330, area.y + 108 + index // 2 * 24), 15, MUTED)
        self.text = ui.field((area.x, area.y + 22, area.w - 110, 46), self.text, 60, "Nhập lời muốn nói...")
        send = ui.button((area.right - 100, area.y + 22, 100, 46), "Gửi", "green", 18, bool(self.text.strip()))
        if send or (ui.enabled and ui.enter):
            text = self.text.strip()
            if cheats and text.startswith("/"):
                command = read_cheat(text)
                if command:                                # để khung mở, chỉ xóa chữ, tiện gõ lệnh tiếp
                    self.send(command, "coin", {"floor": self._go, "maze": self._go, "secret": self._dive, "village": self._renew}.get(command["what"]))
                    self.text = ""
                else:
                    self.app.toast("Không hiểu lệnh này, xem mẫu bên dưới nhé.", bad=True)
                return
            if text:
                self.app.scene.player.say(text, 5)
                self.session.say(text)
            self.close()


    def _renew(self, _result) -> None:
        """Lệnh /langmoi: đóng khung chat để nhìn thấy làng vừa đổi."""
        self.close()
        self.app.scene.renew()

    def _dive(self, result) -> None:
        """Lệnh /bian: vào thẳng một mê cung bí ẩn."""
        self.close()
        self.app.scene.dive(result.payload)

    def _go(self, result) -> None:
        """Lệnh /tang, /mecung: đóng khung chat rồi tới thẳng tầng đó."""
        self.close()
        self.app.scene.travel(result.payload["map"])


class OptionsWindow(Window):
    def draw(self, ui) -> None:
        cheats, hunt = self.session.engine.cheats, self.app.scene.hunt
        area = self.frame(ui, 360, 498 if cheats else 366, "Tùy chọn")
        rows = [pygame.Rect(area.x + 20, area.y + 22 + index * 66, area.w - 40, 54) for index in range(6)]
        busy = bool(hunt) and hunt.hot > 0                    # vừa trúng đòn thì không được bỏ chạy bằng bản đồ
        if ui.button(rows.pop(0), "Đang giao chiến!" if busy else "Bản đồ khu vực", "blue", 20, not busy):
            self.close()
            self.app.open(AreaWindow(self.app))
        if ui.button(rows.pop(0), "Lưu game", "green", 20):
            saved = self.session.save()
            self.app.toast("Đã lưu game." if saved else "Không lưu được, hãy kiểm tra ổ đĩa!", bad=not saved)
        if ui.button(rows.pop(0), "Cài đặt", "orange", 20):
            self.close()
            self.app.open(SettingsWindow(self.app))
        if cheats and ui.button(rows.pop(0), "Chỉnh vị trí (F3)", "wood", 20):
            self.close()
            self.app.edit_layout()
        if cheats and ui.button(rows.pop(0), "Xưởng hình (F4)", "wood", 20):
            self.close()
            self.app.open_studio()
        if ui.button(rows.pop(0), "Thoát", "red", 20):
            self.close()
            self.app.open(ConfirmWindow(self.app, "Game sẽ tự lưu trước khi thoát. Bạn muốn nghỉ tay chứ?",
                                        self.app.quit, "Thoát"))


class SettingsWindow(Window):
    def draw(self, ui) -> None:
        area = self.frame(ui, 480, 476, "Cài đặt")
        settings = self.state.settings
        for row, (key, label) in enumerate((("volume", "Hiệu ứng"), ("music", "Nhạc nền"))):
            y, level = area.y + 16 + row * 52, settings[key]
            ui.text(label if level else f"{label} (tắt)", (area.x, y + 8), 18)
            if ui.button((area.x + 180, y, 44, 40), "-", "wood", 20, level > 0):
                self._set(key, level - 1)
            ui.bar((area.x + 236, y + 14, 124, 12), level / 10, (120, 200, 84))
            if ui.button((area.x + 374, y, 44, 40), "+", "wood", 20, level < 10):
                self._set(key, level + 1)
        for row, (key, label) in enumerate((("fullscreen", "Toàn màn hình (F11)"), ("show_names", "Hiện tên dân làng"), ("shortcuts", "Hàng icon phím tắt"))):
            y = area.y + 126 + row * 56
            ui.text(label, (area.x, y + 9), 18)
            if ui.button((area.right - 110, y, 110, 42), "Bật" if settings[key] else "Tắt",
                         "green" if settings[key] else "wood", 17):
                self._set(key, not settings[key])
        ui.text("Sao lưu theo ngày", (area.x, area.y + 303), 18)
        if ui.button((area.right - 110, area.y + 294, 110, 42), "Xem", "blue", 17):
            self.close()
            self.app.open(BackupWindow(self.app))
        ui.text("Đi và chọn mục: WASD hoặc mũi tên. Bấm: Enter hoặc E.", (area.centerx, area.bottom - 14), 15, MUTED,
                align="center")

    def _set(self, key, value) -> None:
        self.session.request({"type": "setting", "key": key, "value": value},
                             lambda _result: self.app.apply_settings())


class BackupWindow(Window):
    """Các bản sao lưu theo ngày, chọn một bản để quay lại."""

    def __init__(self, app):
        super().__init__(app)
        self.rows = self.session.store.archives()

    def draw(self, ui) -> None:
        area = self.frame(ui, 640, 156 + 42 * max(2, len(self.rows)), "Sao lưu theo ngày")
        if not self.rows:
            ui.text("Chưa có bản nào. Mai chơi lại là có bản của hôm nay.", (area.centerx, area.y + 44), 17, BROWN, align="center")
        for index, (file, name, state) in enumerate(self.rows):
            y = area.y + 8 + index * 42
            ui.text(name, (area.x, y + 8), 17)
            ui.text(f"Cấp {state.level}, {data.fmt_money(state.thoc)} Thóc", (area.x + 200, y + 9), 16, MUTED)
            if ui.button((area.right - 120, y, 120, 38), "Khôi phục", "orange", 15):
                self.app.open(ConfirmWindow(self.app, f"Quay lại bản \"{name}\"? Tiến trình đang chơi được cất riêng, đổi ý thì vào đây lấy lại.",
                                            lambda file=file: self.app.restore(file), "Khôi phục", "Thôi"))
        ui.text("Game tự cất một bản cho mỗi ngày chơi, giữ 7 bản gần nhất.", (area.centerx, area.bottom - 14), 15, MUTED, align="center")
