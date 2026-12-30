"""Xưởng hình (F4): tự thêm trang phục từ PNG, căn chỉnh từng món, đổi đồ, đổi tên, đổi hình cho NPC.

Chỉ mở được khi engine.cheats bật, giống chế độ chỉnh vị trí. Dữ liệu nằm ở core/workshop.py, phần ghép hình ở fitting.py.
    Studio       bốn trang: hình mới, trang phục trong game, NPC và dân làng, bảng giá (prices.py)
    FitWindow    căn một hình lên người mẫu
    NameWindow   đặt tên, giá cho món mới
    DressWindow  thay đồ, tên, hình riêng của một NPC
"""
from __future__ import annotations

import copy
import math
import os
import shutil
from pathlib import Path

import pygame

from ..art import arms, avatar
from ..core import data
from ..core.workshop import FIT, NAME_LIMIT, PERCENT, SLOTS
from . import fitting, pose
from .prices import PriceTable
from .ui import BROWN, INK, MUTED, RED, SIZE, WHITE
from .windows import ConfirmWindow, Window, pager, panel, shrink

BAR = pygame.Rect(0, 0, SIZE[0], 50)
BACK, GRASS = (246, 226, 184), (176, 216, 122)
ARROWS = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}
SLOT_WORDS = {"face": "Mắt", "hair": "Tóc", "hat": "Mũ nón", "outfit": "Áo", "bottom": "Quần", "shoes": "Giày", "glove": "Găng", "cape": "Áo choàng",
              "weapon": "Cầm tay"}
ORDER = tuple(SLOT_WORDS)
TOP, PANTS = "outfit_ghi_le_vang", "bottom_ong_loe"        # đồ mặc tạm cho người mẫu khi căn quần, căn áo
MODELS = (("Đầu trọc", {"face": "face_01", "outfit": "outfit_ba_ba"}), ("Tóc rối", {"face": "face_01", "hair": "hair_dinh_nau", "outfit": "outfit_ba_ba"}),
          ("Tóc dài", {"face": "face_02", "hair": "hair_dai_do", "outfit": "outfit_vai_nau"}))
PRICES = (500, 2_000, 5_000, 10_000, 25_000, 50_000)
STEP_WORDS = (("", "Mọi nhịp"), ("0", "Đứng"), ("1", "Bước 1"), ("2", "Bước 2"), ("3", "Bước 3"), ("4", "Bước 4"))


def stand(ui, rect, picture: pygame.Surface, zoom: float, lift: int = 10) -> None:
    """Đặt một người (khung nào cũng được) đứng trong ô."""
    rect = pygame.Rect(rect)
    pygame.draw.rect(ui.canvas, (186, 144, 96), rect, border_radius=8)
    pygame.draw.rect(ui.canvas, GRASS, rect.inflate(-4, -4), border_radius=6)
    ui.canvas.set_clip(rect.inflate(-4, -4))
    foot = avatar.foot(picture)
    high = picture.get_height() - foot - picture.get_bounding_rect(60).y            # mũ cao thì thu nhỏ cho lọt ô
    foot, zoom = foot * min(zoom, (rect.h - lift - 4) / max(1, high)), min(zoom, (rect.h - lift - 4) / max(1, high))
    picture = pygame.transform.scale_by(picture, zoom)
    ui.canvas.blit(picture, picture.get_rect(midbottom=(rect.centerx, rect.bottom - lift + foot)))
    ui.canvas.set_clip(None)


def small_name(ui, words: str, center, width: int, color=INK) -> None:
    """Tên nằm gọn trong ô: dài quá thì chữ nhỏ lại."""
    size = next((size for size in (12, 11, 10) if ui.fonts.font(size).size(words)[0] <= width), 9)
    ui.text(words, center, size, color, align="center")


class Screen(Window):
    """Màn hình phủ kín của Xưởng: nền giấy và thanh tiêu đề."""
    dim, whole = False, True

    def __init__(self, app):
        super().__init__(app)
        self.shop, self.assets = app.workshop, app.assets

    def base(self, ui, title: str) -> None:
        ui.canvas.fill(BACK)
        pygame.draw.rect(ui.canvas, (58, 40, 44), BAR)
        pygame.draw.rect(ui.canvas, INK, (0, BAR.bottom - 3, BAR.w, 3))
        ui.text(title, (14, 24), 18, WHITE, INK, "midleft")

    def commit(self, message: str, unused=()) -> bool:
        """Ghi xuong.json, xóa các hình không còn dùng, nạp lại bảng và hình, cho mọi người trên bản đồ thay theo."""
        try:
            self.shop.save()
            saved = True
            fitting.erase(self.shop.home, *unused)
        except OSError as error:
            self.app.toast(f"Không lưu được: {error}", bad=True, seconds=6)
            saved = False
            self.shop.load()                       # trở về đúng những gì đang có trong file
        self.shop.apply()
        fitting.register(self.shop)
        self.assets.refresh()
        self.app.scene.redress()
        if not saved:
            return False
        self.app.audio.play("ok")
        self.app.toast(message, seconds=4)
        return True


# ================================================================ trang chính
class Studio(Screen):
    TABS = ("Hình mới", "Trang phục", "NPC", "Bảng giá")

    def __init__(self, app):
        super().__init__(app)
        app.scene.player.path, app.scene.pending = [], None
        self.tab, self.page, self.slot = 0, 0, "hat"
        self.held: Path | None = None             # hình đang cầm, chờ chọn món hoặc NPC để thay
        self.table = PriceTable(self)
        self.files, self.small = [], {}           # các PNG của người chơi, hình thu nhỏ đã nạp
        self.reload()

    def reload(self) -> None:
        self.files, self.small = fitting.pictures(self.shop.inbox), {}

    def dropped(self, name: str) -> None:
        """Kéo file từ Windows thả vào cửa sổ game: chép vào thư mục hình rồi mở ra dùng luôn."""
        source = Path(name)
        if source.suffix.lower() not in fitting.SUFFIXES or not source.is_file():
            self.app.toast("Chỉ nhận file hình: PNG, WEBP, JPG, BMP, GIF.", bad=True)
            return
        if self.shop.inbox:
            try:
                self.shop.inbox.mkdir(parents=True, exist_ok=True)
                goal, count = self.shop.inbox / source.name, 2
                if source.resolve().parent != self.shop.inbox.resolve():
                    while goal.exists():
                        goal, count = self.shop.inbox / f"{source.stem}_{count}{source.suffix}", count + 1
                    shutil.copyfile(source, goal)
                source = goal
            except OSError as error:
                self.app.toast(f"Không chép được hình: {error}", bad=True)
                return
            self.reload()
        self.tab, self.page = 0, 0
        self._ask(source)

    def _open_folder(self) -> None:
        try:
            self.shop.inbox.mkdir(parents=True, exist_ok=True)
            os.startfile(self.shop.inbox)                                # type: ignore[attr-defined]
        except (OSError, AttributeError) as error:
            self.app.toast(f"Không mở được thư mục: {error}", bad=True)

    def load(self, path: Path) -> pygame.Surface | None:
        try:
            return fitting.read(path)
        except (pygame.error, OSError, ValueError) as error:
            self.app.toast(f"Không đọc được {path.name}: {error}", bad=True)
            return None

    def _thumb(self, path: Path) -> pygame.Surface | None:
        if path not in self.small:
            try:
                self.small[path] = shrink(fitting.read(path), (84, 66))
            except (pygame.error, OSError, ValueError) as error:
                print(f"[xuong] Bỏ qua {path.name}: {error}")
                self.small[path] = None
        return self.small[path]

    def back(self) -> None:
        if self.held:
            self.held, self.tab, self.page = None, 0, 0
        elif self.table.draft:
            self.app.open(ConfirmWindow(self.app, f"Bạn chưa lưu giá mới của {len(self.table.draft)} món. Thoát luôn chứ?", self.close, "Thoát"))
        else:
            self.close()

    # -------------------------------------------------- dùng một hình
    def _ask(self, path: Path) -> None:
        self.app.open(UseWindow(self.app, self, path))

    def hold(self, path: Path, tab: int) -> None:
        self.held, self.tab, self.page = path, tab, 0

    def make(self, path: Path) -> None:
        source = self.load(path)
        if source:
            slot = next((slot for slot in ORDER if source.get_size() in fitting.READY[slot]), "hat")
            piece = fitting.Piece(slot, source)
            piece.suggest()
            self.app.open(FitWindow(self.app, piece))

    def adjust(self, key: str) -> None:
        """Mở màn căn cho một món có sẵn; đang cầm hình thì thay hình món đó."""
        item, entry = data.ITEMS[key], self.shop.items.get(key)
        if self.held:
            if key in arms.BOWS or key in arms.STRUNG:
                self.app.toast("Cung có hoạt ảnh kéo dây riêng nên chưa thay hình được.", bad=True)
                return
            source, self.held = self.load(self.held), None
            if source:
                piece = fitting.Piece(item.slot, source)
                piece.suggest()
                self.app.open(FitWindow(self.app, piece, key, fresh=True))
            return
        if entry and entry["source"]:
            path = self.shop.find(f"goc/{key}.png")
            try:
                source = pygame.image.load(str(path)).convert_alpha()
            except (pygame.error, OSError, TypeError):
                self.app.toast("Mất hình gốc của món này, hãy thay hình mới cho nó.", bad=True)
                return
            piece = fitting.Piece(item.slot, source, copy.deepcopy(entry["fit"]))
        else:
            piece = fitting.Piece(item.slot, self.assets.original(f"characters/{item.slot}/{key}"), copy.deepcopy(entry["fit"]) if entry else None, sheet=True)
        self.app.open(FitWindow(self.app, piece, key))

    # -------------------------------------------------- vẽ
    def draw(self, ui) -> None:
        self.base(ui, "Xưởng hình")
        for index, label in enumerate(self.TABS):
            if ui.button((180 + index * 136, 6, 130, 36), label, "orange" if index == self.tab else "wood", 16, not self.held or index in (1, 2)):
                self.tab, self.page = index, 0
        if ui.button((830, 6, 120, 36), "Thôi" if self.held else "Thoát", "red", 17):
            self.back()
            return
        (self._draw_files, self._draw_clothes, self._draw_people, self.table.draw)[self.tab](ui)

    def _hint(self, ui, words: str) -> None:
        if self.held:
            thumb = self._thumb(self.held)
            words = "Đang cầm hình này: " + ("bấm vào món muốn thay hình." if self.tab == 1 else "bấm vào người muốn thay hình.")
            if thumb:
                ui.canvas.blit(shrink(thumb, (40, 30)), (20, 57))
        ui.text(words, (70 if self.held else 20, 72), 15, RED if self.held else BROWN, align="midleft")

    def _draw_files(self, ui) -> None:
        name = self.shop.inbox.name if self.shop.inbox else ""
        self._hint(ui, f"Bấm vào một hình để dùng. Hình lấy từ thư mục {name}, hoặc kéo file thả thẳng vào đây.")
        if ui.button((694, 56, 124, 32), "Mở thư mục", "blue", 14, bool(self.shop.inbox)):
            self._open_folder()
        if ui.button((826, 56, 124, 32), "Tải lại", "wood", 14):
            self.reload()
        size, pages = 36, max(1, math.ceil(len(self.files) / 36))
        self.page = min(self.page, pages - 1)
        if not self.files:
            ui.text("Chưa có hình nào.", (SIZE[0] // 2, 280), 20, MUTED, align="center")
        for index, path in enumerate(self.files[self.page * size:(self.page + 1) * size]):
            rect = pygame.Rect(16 + index % 9 * 104, 96 + index // 9 * 100, 98, 94)
            if ui.card(rect):
                self._ask(path)
            thumb = self._thumb(path)
            if thumb:
                ui.canvas.blit(thumb, thumb.get_rect(center=(rect.centerx, rect.y + 38)))
            else:
                ui.text("Hỏng", (rect.centerx, rect.y + 38), 14, RED, align="center")
            label = path.stem if ui.fonts.font(11).size(path.stem)[0] < 90 else f"{path.stem[:11]}..."
            ui.text(label, (rect.centerx, rect.bottom - 12), 11, MUTED, align="center")
            if ui.hover(rect):
                ui.tooltip = path.name
        self.page = pager(ui, (SIZE[0] // 2, 516), self.page, pages)

    def _draw_clothes(self, ui) -> None:
        self._hint(ui, "Bấm vào món muốn căn lại. Dấu xanh: món bạn đã sửa hoặc tự làm.")
        for index, slot in enumerate((*ORDER, "own")):
            if ui.button((16 + index * 93, 94, 89, 32), SLOT_WORDS.get(slot, "Tôi làm"), "orange" if slot == self.slot else "wood", 13):
                self.slot, self.page = slot, 0
        keys = [key for key, item in data.ITEMS.items() if item.slot in SLOTS and (key in self.shop.items if self.slot == "own" else item.slot == self.slot)]
        pages = max(1, math.ceil(len(keys) / 70))
        self.page = min(self.page, pages - 1)
        if not keys:
            ui.text("Bạn chưa sửa món nào.", (SIZE[0] // 2, 290), 20, MUTED, align="center")
        for index, key in enumerate(keys[self.page * 70:(self.page + 1) * 70]):
            rect = pygame.Rect(16 + index % 14 * 66.4, 138 + index // 14 * 70, 62, 64)
            if ui.slot(rect, key):
                self.adjust(key)
            if key in self.shop.items:
                self._tick(ui, rect)
        self.page = pager(ui, (SIZE[0] // 2, 516), self.page, pages)

    def _draw_people(self, ui) -> None:
        self._hint(ui, "Bấm vào một người để thay đồ, đổi tên, hoặc cho dùng hình riêng.")
        for index, (kind, key) in enumerate(self.shop.people()):
            rect = pygame.Rect(16 + index % 9 * 104, 96 + index // 9 * 146, 98, 140)
            if ui.card(rect):
                image, self.held = self.held, None
                source = self.load(image) if image else None
                window = DressWindow(self.app, kind, key)
                self.app.open(window)
                if source:
                    window.place(source)
            stand(ui, (rect.x + 4, rect.y + 4, rect.w - 8, 108), self.assets.avatar(self.shop.look(kind, key), "left", 0), 1)
            small_name(ui, self.shop.name(kind, key), (rect.centerx, rect.bottom - 15), rect.w - 8)
            if kind == "npc" and self.shop.is_boss(key):
                ui.text("boss", (rect.x + 9, rect.y + 6), 11, RED)
            if key in (self.shop.npcs if kind == "npc" else self.shop.folk):
                self._tick(ui, rect)

    @staticmethod
    def _tick(ui, rect) -> None:
        points = [(rect.right - 20, rect.y + 11), (rect.right - 14, rect.y + 17), (rect.right - 6, rect.y + 6)]
        pygame.draw.lines(ui.canvas, INK, False, points, 7)
        pygame.draw.lines(ui.canvas, (104, 214, 84), False, points, 3)


class UseWindow(Window):
    """Vừa bấm vào một hình: dùng nó làm gì?"""

    def __init__(self, app, studio: Studio, path: Path):
        super().__init__(app)
        self.studio, self.path = studio, path

    def draw(self, ui) -> None:
        area = self.frame(ui, 560, 300, "Dùng hình này làm gì?")
        box = panel(ui, (area.x, area.y + 10, 170, 200))
        thumb = self.studio._thumb(self.path)
        if thumb:
            thumb = shrink(thumb, (150, 180))
            ui.canvas.blit(thumb, thumb.get_rect(center=box.center))
        for index, (label, style, action) in enumerate((
                ("Làm món trang phục mới", "green", lambda: self.studio.make(self.path)),
                ("Thay hình một món đang có", "blue", lambda: self.studio.hold(self.path, 1)),
                ("Làm hình riêng cho NPC", "orange", lambda: self.studio.hold(self.path, 2)))):
            if ui.button((box.right + 20, box.y + 6 + index * 66, area.right - box.right - 20, 54), label, style, 18):
                self.close()
                action()


# ================================================================ căn một hình
class FitWindow(Screen):
    """Kéo, phóng, xoay, lật một hình trên người mẫu. `key` rỗng là món mới; `done` có giá trị là đang làm hình riêng cho NPC."""
    VIEW = pygame.Rect(262, 58, 434, 474)
    KEEP = 60                                   # số bước hoàn tác nhớ được

    def __init__(self, app, piece: fitting.Piece, key: str = "", fresh: bool = False, done=None, boss: bool = False):
        super().__init__(app)
        self.piece, self.key, self.fresh, self.done, self.boss = piece, key, fresh, done, boss
        entry = self.shop.items.get(key)
        cover, hood = fitting.usual_cover(key)
        self.options = {name: entry[name] for name in ("cover", "hood", "back", "full")} if entry else {"cover": cover, "hood": hood, "back": True, "full": bool(key) and data.ITEMS[key].full}
        self.first = copy.deepcopy(piece.fit)
        self.undo: list[dict] = []
        self.model, self.zoom, self.way, self.step = 0, 4 if piece.spot().w < 110 else 2, "left", ""
        self.drag = None                         # (chỗ nhấn chuột, cách căn lúc đó)
        self.stamp, self.poser = None, pose.Poser(self.assets)
        self.saved = self._state() if key and not fresh or done else None

    # -------------------------------------------------- trạng thái
    def _state(self):
        return copy.deepcopy((self.piece.slot, self.piece.frames, self.piece.fit, self.options))

    @property
    def dirty(self) -> bool:
        return self.saved != self._state()

    def _mark(self) -> None:
        """Nhớ cách căn hiện tại trước khi đổi."""
        self.undo = [*self.undo, copy.deepcopy(self.piece.fit)][-self.KEEP:]

    def _set(self, **changes) -> None:
        self._mark()
        self.piece.fit.update(changes)

    def _move(self, dx: int, dy: int, base: dict | None = None) -> None:
        """Dời cả món, hoặc chỉ một nhịp bước khi đang chọn riêng nhịp đó."""
        fit, base = self.piece.fit, base or self.piece.fit
        if self.way == "right":
            dx = -dx
        if self.step:
            x, y = base["steps"].get(self.step, (0, 0))
            fit["steps"] = {**base["steps"], self.step: [max(-60, min(60, x + dx)), max(-60, min(60, y + dy))]}
        else:
            fit["x"], fit["y"] = max(-200, min(200, base["x"] + dx)), max(-200, min(200, base["y"] + dy))

    def _grow(self, change: int) -> None:
        percent = self.piece.fit["percent"]
        self._set(percent=max(PERCENT[0], min(PERCENT[1], percent + change * (1 if percent < 30 else 5))))

    def _slot(self, slot: str) -> None:
        """Đổi loại đồ: căn lại từ đầu vì chỗ đặt khác hẳn."""
        flip = self.piece.fit["flip"]
        self.piece = fitting.Piece(slot, self.piece.source)
        self.piece.suggest()
        self.piece.fit["flip"] = flip
        self.first, self.undo, self.step = copy.deepcopy(self.piece.fit), [], ""

    def _frames(self, count: int) -> None:
        fit = copy.deepcopy(self.piece.fit)
        self.piece = fitting.Piece("npc", self.piece.source, fit, count)

    def _look(self) -> dict:
        if self.piece.slot == "npc":
            return {"image": fitting.TRIAL}
        look = dict(self.state.equipped if self.model == len(MODELS) else MODELS[self.model][1])
        look.pop("pet", None)
        worn = data.ITEMS.get(look.get("outfit", ""))
        if self.piece.slot == "bottom" and (not worn or worn.full):
            look["outfit"] = TOP                   # áo liền quần sẽ che mất chiếc quần đang căn
        elif self.piece.slot == "outfit":
            look["bottom"] = "" if self.options["full"] else look.get("bottom") or PANTS
        return {**look, self.piece.slot: fitting.TRIAL}

    def _refresh(self) -> None:
        """Xếp lại tấm hình thử khi có gì vừa đổi."""
        stamp = repr(self._state())
        if stamp != self.stamp:
            self.stamp, sheet = stamp, self.piece.pack(self.options["back"])
            fitting.try_on(self.assets, self.piece.slot, sheet, self.key, self.options["cover"], self.options["hood"])
            self.poser = pose.Poser(self.assets)
            if self.piece.slot == "weapon":
                pose.SWING[fitting.TRIAL] = self.piece.swing()[0]

    # -------------------------------------------------- thao tác
    def _mouse(self, ui) -> None:
        for tap in ui.taps:
            if isinstance(tap, tuple) and self.VIEW.collidepoint(tap):
                self.drag = (tap, copy.deepcopy(self.piece.fit))
        if self.drag:
            start, base = self.drag
            dx, dy = round((ui.mouse[0] - start[0]) / self.zoom), round((ui.mouse[1] - start[1]) / self.zoom)
            self._move(dx, dy, base)
            if ui.click:
                if self.piece.fit != base:
                    self.undo = [*self.undo, base][-self.KEEP:]
                self.drag = ui.click = None
        elif ui.wheel and self.VIEW.collidepoint(ui.mouse):
            self._grow(1 if ui.wheel > 0 else -1)
        for key in () if self.drag else ui.keys:
            if key in ARROWS:
                self._mark()
                self._move(*ARROWS[key])
            elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                self._grow(1)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self._grow(-1)
            elif key == pygame.K_z and pygame.key.get_mods() & pygame.KMOD_CTRL:
                self._undo()

    def _undo(self) -> None:
        if self.undo:
            self.piece.fit = self.undo.pop()

    def back(self) -> None:
        if self.dirty and (self.undo or self.saved):
            self.app.open(ConfirmWindow(self.app, "Bạn chưa lưu cách căn này. Thoát luôn chứ?", self.close, "Thoát"))
        else:
            self.close()

    def save(self) -> None:
        if self.done:
            self.done(self.piece)
            self.close()
        elif self.key:
            self._store(self.key, {})
        else:
            self.app.open(NameWindow(self.app, self.piece, self._create))

    def _create(self, name: str, price: int, gift: bool) -> None:
        self._store(self.shop.new_id(self.piece.slot), {"own": True, "source": True, "name": name, "price": price}, gift)

    def _store(self, key: str, more: dict, gift: bool = False) -> None:
        item, before = data.ITEMS.get(key), self.shop.items.get(key)
        entry = {"own": False, "source": False, "name": item.name if item else "", "price": 0, "full": False, "swing": None,
                 **(before or {}), **self.options, **more}
        entry["source"] = entry["source"] or self.fresh
        try:
            fitting.store_item(self.shop, key, self.piece, entry, fresh_icon=entry["source"])
        except (OSError, pygame.error) as error:
            self.app.toast(f"Không ghi được hình: {error}", bad=True, seconds=6)
            return
        if self.commit(f"Đã lưu {entry['name']}." + (" Có bán ở Cửa hàng quần áo." if more and entry["price"] else "")):
            if gift:
                self.session.request({"type": "cheat", "what": "gear", "item": key})
            self.close()

    def _remove(self) -> None:
        """Xóa món tự làm, hoặc trả món có sẵn về hình gốc."""
        own, name = self.shop.items[self.key]["own"], data.ITEMS[self.key].name

        def go():
            unused = fitting.drop_item(self.shop, self.key)
            if own:
                self.session.request({"type": "cheat", "what": "no_gear", "item": self.key})
            if self.commit(f"Đã xóa {name}." if own else f"{name} đã về hình gốc.", unused):
                self.close()
        if own and self.shop.wearers(self.key):
            self.app.toast(f"{', '.join(self.shop.wearers(self.key))} đang mặc món này, hãy thay món khác trước.", bad=True, seconds=6)
        elif own:
            self.app.open(ConfirmWindow(self.app, f"Xóa hẳn {name}? Món này trong tủ đồ của bạn cũng mất, không lấy lại được.", go, "Xóa"))
        else:
            self.app.open(ConfirmWindow(self.app, f"Bỏ mọi chỉnh sửa của {name}, trở về hình gốc của game?", go, "Về hình gốc"))

    # -------------------------------------------------- vẽ
    def draw(self, ui) -> None:
        if ui.enabled:
            self._mouse(ui)
        self._refresh()
        name = "Hình riêng" if self.piece.slot == "npc" else data.ITEMS[self.key].name if self.key else "Món mới"
        self.base(ui, f"Căn hình: {name}")
        self._draw_view(ui)
        self._draw_tools(ui)
        self._draw_samples(ui)
        if ui.button((500, 6, 104, 36), "Hoàn tác", "blue", 15, bool(self.undo)):
            self._undo()
        if ui.button((610, 6, 104, 36), "Căn lại", "wood", 15, self.piece.fit != self.first):
            self._mark()
            self.piece.fit = copy.deepcopy(self.first)
        if ui.button((720, 6, 110, 36), "Xong" if self.done else "Lưu", "green", 17, self.dirty or bool(self.done)):
            self.save()
        if ui.button((836, 6, 114, 36), "Thoát", "red", 17):
            self.back()

    def _draw_view(self, ui) -> None:
        """Khung lớn ở giữa: người mẫu phóng to và món đang căn."""
        view, zoom, moving = self.VIEW, self.zoom, self.piece.moving
        pygame.draw.rect(ui.canvas, (150, 190, 108), view, border_radius=6)
        ui.canvas.set_clip(view)
        ground = view.bottom - 40
        pygame.draw.ellipse(ui.canvas, (128, 170, 92), (view.centerx - 24 * zoom, ground - 5 * zoom, 48 * zoom, 10 * zoom))
        step = int(self.step or 0) if moving else 0
        if self.piece.slot == "npc":                   # bóng mờ của nhân vật thường, để ước lượng to nhỏ
            ghost = pygame.transform.scale_by(self.assets.avatar({**MODELS[1][1]}, self.way, 0), zoom)
            ghost.set_alpha(80)
            ui.canvas.blit(ghost, ghost.get_rect(midbottom=(view.centerx, ground + 3 * zoom)))
        picture = self.assets.avatar(self._look(), self.way, step, beat=pygame.time.get_ticks() // 125)
        foot = avatar.foot(picture)
        ui.canvas.blit(pygame.transform.scale_by(picture, zoom), (view.centerx - picture.get_width() * zoom // 2, ground + (foot - picture.get_height()) * zoom))
        box = self.piece.spot(step)
        if box.w:
            left = 200 - box.right if self.way == "right" else box.x
            frame = pygame.Rect(view.centerx + (left - 100) * zoom, ground + (box.y - fitting.GROUND) * zoom, box.w * zoom, box.h * zoom)
            if self.drag or ui.hover(view):
                pygame.draw.rect(ui.canvas, WHITE, frame.inflate(4, 4), 1)
        if self.piece.slot == "weapon":                # chấm đỏ: bàn tay cầm
            side = -1 if self.way == "right" else 1
            spot = view.centerx + side * (fitting.PALM[0] - 100) * zoom, ground + (fitting.PALM[1] - fitting.GROUND) * zoom
            pygame.draw.circle(ui.canvas, WHITE, spot, 6)
            pygame.draw.circle(ui.canvas, RED, spot, 4)
        ui.canvas.set_clip(None)
        pygame.draw.rect(ui.canvas, (186, 144, 96), view, 3, border_radius=6)
        words = "Kéo chuột hoặc bấm mũi tên để dời, lăn chuột để đổi cỡ."
        if self.piece.lost:
            words = f"Hình tràn ra ngoài khung, bị cắt {self.piece.lost} pixel. Hãy thu nhỏ hoặc dời vào."
        ui.text(words, (view.centerx, view.bottom - 14), 13, (255, 214, 200) if self.piece.lost else WHITE, INK, "center")

    def _pair(self, ui, y: int, label: str, minus, plus) -> None:
        if ui.button((14, y, 40, 30), "-", "wood", 17):
            minus()
        ui.text(label, (134, y + 15), 15, INK, align="center")
        if ui.button((214, y, 40, 30), "+", "wood", 17):
            plus()

    def _draw_tools(self, ui) -> None:
        piece, fit, slot, entry = self.piece, self.piece.fit, self.piece.slot, self.shop.items.get(self.key)
        panel(ui, (6, 58, 250, 474))
        y = 66
        if slot == "npc":
            ui.text("Hình có mấy nhịp?", (14, y), 14, BROWN)
            for index in range(4):
                if ui.button((14 + index * 61, y + 22, 57, 30), str(index + 1), "orange" if piece.frames == index + 1 else "wood", 15):
                    self._frames(index + 1)
            y = ui.paragraph("Hình có nhiều dáng đứng cạnh nhau thì chọn đúng số dáng, game sẽ cho chuyển động luân phiên.", (14, y + 58, 236, 0), 13, MUTED) + 8
        elif not self.key:
            ui.text("Đây là món gì?", (14, y), 14, BROWN)
            for index, name in enumerate(ORDER):
                if ui.button((14 + index % 3 * 81, y + 20 + index // 3 * 33, 78, 30), SLOT_WORDS[name], "orange" if name == slot else "wood", 13) and name != slot:
                    self._slot(name)
            y += 126
        self._pair(ui, y, f"Cỡ {fit['percent']}%", lambda: self._grow(-1), lambda: self._grow(1))
        if not piece.sheet:
            self._pair(ui, y + 35, f"Xoay {fit['angle']}°", lambda: self._set(angle=(fit["angle"] - 5) % 360), lambda: self._set(angle=(fit["angle"] + 5) % 360))
            if ui.button((14, y + 70, 240, 30), "Lật hình trái, phải", "blue", 14):
                self._set(flip=not fit["flip"])
            y += 70
        y += 38
        if piece.moving:
            ui.text("Dời riêng từng nhịp chân:", (14, y), 14, BROWN)
            for index, (step, label) in enumerate(STEP_WORDS):
                if ui.button((14 + index % 3 * 81, y + 20 + index // 3 * 33, 78, 30), label, "orange" if step == self.step else "wood", 13):
                    self.step = step
            y += 92
        if slot == "outfit" and (not self.key or entry and entry["own"]):
            self._toggle(ui, y, "Áo liền quần", "full")
            y += 36
        if slot == "weapon" and (not self.key or self.key not in data.WEAPONS):
            y = ui.paragraph("Chấm đỏ là bàn tay cầm. Đồ cầm tay loại này chỉ để ngắm, ra Bãi Tre vẫn đánh tay không.", (14, y + 4, 236, 0), 13, MUTED)
        if slot == "hair" and not piece.sheet:
            self._toggle(ui, y, "Đuôi tóc nằm sau lưng", "back")
            y += 36
        if slot == "hat":
            self._toggle(ui, y, "Trùm kín, giấu hết tóc", "hood")
            if not self.options["hood"]:
                self._pair(ui, y + 36, f"Che tóc tới hàng {self.options['cover']}" if self.options["cover"] else "Không che tóc", lambda: self._cover(-1), lambda: self._cover(1))
            y += 72
        if entry and not self.fresh and ui.button((14, 494, 240, 30), "Xóa món này" if entry["own"] else "Về hình gốc của game", "red", 14):
            self._remove()

    def _blade(self) -> str:
        """Vũ khí cầm trong ô xem đánh. Đồ cầm tay chỉ để ngắm thì ra Bãi Tre vẫn đấm tay không."""
        if self.piece.slot != "weapon":
            return "" if self.piece.slot == "npc" else "weapon_kiem_thep"
        if self.key not in data.WEAPONS:
            return ""
        changed = self.fresh or self.shop.items.get(self.key, {}).get("source")
        return fitting.TRIAL if changed else self.key

    def _toggle(self, ui, y: int, label: str, name: str) -> None:
        if ui.button((14, y, 240, 30), f"{label}: {'có' if self.options[name] else 'không'}", "green" if self.options[name] else "wood", 14):
            self.options[name] = not self.options[name]

    def _cover(self, change: int) -> None:
        """Hàng pixel mà tóc phía trên bị giấu đi; lần đầu bấm thì nhảy tới vành mũ thường gặp."""
        cover = self.options["cover"]
        self.options["cover"] = max(0, min(60, 24 if not cover and change > 0 else cover + change))
        if self.options["cover"] < 10:
            self.options["cover"] = 0

    def _draw_samples(self, ui) -> None:
        """Cột phải: người mẫu đứng, đi, đánh, nhìn cả hai bên."""
        look, ticks = self._look(), pygame.time.get_ticks()
        panel(ui, (702, 58, 252, 474))
        step = 1 + ticks // 160 % 4
        for index, (label, way, pace) in enumerate((("Đứng", "left", 0), ("Quay phải", "right", 0), ("Đi", "left", step), ("Đi phải", "right", step))):
            rect = pygame.Rect(710 + index % 2 * 120, 66 + index // 2 * 122, 116, 118)
            stand(ui, rect, self.assets.avatar(look, way, pace, beat=ticks // 125), 1.25)
            ui.text(label, (rect.x + 7, rect.y + 4), 12, WHITE, INK)
        if self.piece.slot != "npc" or self.boss:
            rect = pygame.Rect(710, 310, 236, 104)
            pygame.draw.rect(ui.canvas, (186, 144, 96), rect, border_radius=8)
            pygame.draw.rect(ui.canvas, GRASS, rect.inflate(-4, -4), border_radius=6)
            blade = self._blade()
            stance = (pose.RAISE, pose.CUT1, pose.CUT3)[ticks // 420 % 3]
            if not self.drag:
                self.stance = stance
            ui.canvas.set_clip(rect.inflate(-4, -4))
            for x, way in ((rect.x + 66, -1), (rect.right - 66, 1)):
                picture, dx, dy = self.poser.figure(look, getattr(self, "stance", stance), blade, way, 1)
                ui.canvas.blit(picture, (x + dx, rect.bottom - 10 + dy))
            ui.canvas.set_clip(None)
            ui.text("Đánh", (rect.x + 7, rect.y + 4), 12, WHITE, INK)
        if self.piece.slot != "npc":
            names = [name for name, _look in MODELS] + ["Đồ của tôi"]
            if ui.button((710, 420, 236, 32), f"Người mẫu: {names[self.model]}", "blue", 14):
                self.model = (self.model + 1) % len(names)
        if ui.button((710, 456, 236, 32), "Đang nhìn trái, đổi phải" if self.way == "left" else "Đang nhìn phải, đổi trái", "wood", 14):
            self.way = "right" if self.way == "left" else "left"
        for x, label, change in ((710, "-", -1), (906, "+", 1)):
            if ui.button((x, 492, 40, 32), label, "wood", 17, 2 <= self.zoom + change <= 8):
                self.zoom += change
        ui.text(f"Kính lúp {self.zoom}x", (828, 508), 14, INK, align="center")


class NameWindow(Window):
    """Bước cuối của một món mới: tên, giá và có nhận luôn vào tủ đồ không."""
    guided = False                               # phím chữ dành cho ô nhập tên

    def __init__(self, app, piece: fitting.Piece, done):
        super().__init__(app)
        self.piece, self.done, self.icon = piece, done, shrink(piece.icon(), (84, 84))
        self.name, self.price, self.gift = "", 5_000, True

    def draw(self, ui) -> None:
        area = self.frame(ui, 600, 380, "Đặt tên món mới")
        box = panel(ui, (area.x, area.y + 10, 110, 110))
        ui.canvas.blit(self.icon, self.icon.get_rect(center=box.center))
        left, name = box.right + 16, " ".join(self.name.split())
        self.name = ui.field((left, area.y + 10, area.right - left, 44), self.name, NAME_LIMIT, "Nhập tên món...")
        taken = self.app.workshop.item_name_taken(name)
        ui.text("Tên này đã có món khác dùng." if taken else f"Loại: {SLOT_WORDS[self.piece.slot]}", (left, area.y + 62), 14, RED if taken else MUTED)
        ui.text(f"Giá: {data.fmt_money(self.price)} Thóc" if self.price else "Không bán ở tiệm", (left, area.y + 92), 17, BROWN)
        for index, price in enumerate((0, *PRICES)):
            if ui.button((area.x + index * 78, area.y + 132, 74, 34), data.fmt_money(price) if price else "Không", "orange" if price == self.price else "wood", 13):
                self.price = price
        if ui.button((area.x, area.y + 190, area.w, 34), f"Cho luôn một món vào tủ đồ của tôi: {'có' if self.gift else 'không'}", "blue" if self.gift else "wood", 15):
            self.gift = not self.gift
        ready = len(name) >= 2 and not taken
        if ui.button((area.centerx - 100, area.bottom - 50, 200, 46), "Lưu món này", "green", 19, ready) or ready and ui.enabled and ui.enter:
            self.close()
            self.done(name, self.price, self.gift)


# ================================================================ NPC và dân làng
class DressWindow(Screen):
    """Thay đồ, đổi tên, hoặc cho một người dùng hình riêng."""

    def __init__(self, app, kind: str, key: str):
        super().__init__(app)
        self.kind, self.key, self.boss = kind, key, kind == "npc" and self.shop.is_boss(key)
        entry = (self.shop.npcs if kind == "npc" else self.shop.folk).get(key)
        self.name = self.shop.name(kind, key)
        self.look = {slot: item for slot, item in self.shop.look(kind, key).items() if slot != "image"}
        self.image = copy.deepcopy(entry["image"]) if entry else None      # {"fit", "frames"}
        self.source = self._load_source() if self.image else None
        self.image = self.image if self.source else None
        self.slots = [slot for slot in ORDER if not (self.boss and slot == "weapon")] + (["pet"] if kind == "folk" else [])
        self.slot, self.page, self.way = "hat", 0, "left"
        self.undo: list[tuple] = []
        self.saved = self._state()

    def _load_source(self) -> pygame.Surface | None:
        path = self.shop.find(f"goc/{self.shop.image_id(self.kind, self.key)}.png")
        try:
            return pygame.image.load(str(path)).convert_alpha() if path else None
        except (pygame.error, OSError):
            return None

    def _state(self) -> tuple:
        return copy.deepcopy((self.name, self.look, self.image)) + (self.source,)

    @property
    def dirty(self) -> bool:
        return self._state() != self.saved

    def _change(self) -> None:
        self.undo = [*self.undo, self._state()][-60:]

    def _undo(self) -> None:
        if self.undo:
            self.name, self.look, self.image, self.source = self.undo.pop()
            self._show()

    # -------------------------------------------------- hình riêng
    def place(self, source: pygame.Surface) -> None:
        """Mở màn căn cho hình riêng vừa chọn."""
        size = source.get_size()
        piece = fitting.Piece("npc", source, frames=2 if size[0] > size[1] * 1.7 else 1)
        piece.suggest()
        self.app.open(FitWindow(self.app, piece, done=self._placed, boss=self.boss))

    def _adjust_image(self) -> None:
        self.app.open(FitWindow(self.app, fitting.Piece("npc", self.source, copy.deepcopy(self.image["fit"]), self.image["frames"]), done=self._placed, boss=self.boss))

    def _placed(self, piece: fitting.Piece) -> None:
        self._change()
        self.image, self.source = {"fit": copy.deepcopy(piece.fit), "frames": piece.frames}, piece.source
        self._show()

    def _show(self) -> None:
        """Đưa hình riêng đang sửa vào mã thử để ô xem trước vẽ được."""
        if self.image:
            fitting.try_on(self.assets, "npc", fitting.Piece("npc", self.source, copy.deepcopy(self.image["fit"]), self.image["frames"]).pack())

    # -------------------------------------------------- đồ
    def _wear(self, slot: str, item: str) -> None:
        self._change()
        self.look = {key: value for key, value in self.look.items() if key != slot}
        if item:
            self.look[slot] = item
            top = data.ITEMS.get(self.look.get("outfit", ""))
            if top and top.full:                   # áo liền quần và quần rời không mặc chung
                self.look.pop("bottom" if slot == "outfit" else "outfit" if slot == "bottom" else "", None)

    def _choices(self, slot: str) -> list[str]:
        """Các món chọn được; đồ riêng ban đầu của người này đứng đầu."""
        first = self.shop.first(self.kind, self.key)[1].get(slot, "")
        items = [key for key, item in data.ITEMS.items() if item.slot == slot]
        return ["", *([first] if first and first not in items else []), *items]

    def _reset(self) -> None:
        self._change()
        self.name, self.look = self.shop.first(self.kind, self.key)
        self.image = self.source = None

    def back(self) -> None:
        if self.dirty:
            self.app.open(ConfirmWindow(self.app, "Bạn chưa lưu thay đổi của người này. Thoát luôn chứ?", self.close, "Thoát"))
        else:
            self.close()

    def save(self) -> None:
        name, image, unused = " ".join(self.name.split()), self.shop.image_id(self.kind, self.key), []
        if len(name) < 2 or self.shop.name_taken(name, self.kind, self.key):
            self.app.toast("Tên cần ít nhất 2 ký tự." if len(name) < 2 else "Đã có người khác tên này.", bad=True)
            return
        try:
            if self.image:
                fitting.paint(self.shop.home, f"goc/{image}", self.source)
                fitting.paint(self.shop.home, f"characters/npc/{image}", fitting.Piece("npc", self.source, copy.deepcopy(self.image["fit"]), self.image["frames"]).pack())
            else:
                unused = [f"goc/{image}", f"characters/npc/{image}"]
        except (OSError, pygame.error) as error:
            self.app.toast(f"Không ghi được hình: {error}", bad=True, seconds=6)
            return
        self.name = name
        self.shop.set_person(self.kind, self.key, name, self.look, self.image)
        if self.commit(f"Đã lưu {name}.", unused):
            self.saved = self._state()
            self.close()

    # -------------------------------------------------- vẽ
    def draw(self, ui) -> None:
        self.base(ui, f"Thay đồ: {self.shop.name(self.kind, self.key)}")
        if ui.enabled:
            if any(key == pygame.K_z for key in ui.keys) and pygame.key.get_mods() & pygame.KMOD_CTRL:
                self._undo()
            if self.image:
                self._show_once()
        self._draw_person(ui)
        self._draw_slots(ui)
        self._draw_choices(ui)
        if ui.button((500, 6, 104, 36), "Hoàn tác", "blue", 15, bool(self.undo)):
            self._undo()
        first = self.shop.first(self.kind, self.key)
        if ui.button((610, 6, 104, 36), "Về bộ gốc", "wood", 14, (self.name, self.look) != first or bool(self.image)):
            self._reset()
        if ui.button((720, 6, 110, 36), "Lưu", "green", 17, self.dirty):
            self.save()
        if ui.button((836, 6, 114, 36), "Thoát", "red", 17):
            self.back()

    def _show_once(self) -> None:
        """Mã thử có thể vừa bị màn căn khác dùng hoặc bị xóa khỏi bộ nhớ sau khi lưu."""
        stamp = repr(self.image), id(self.source), id(self.assets._images.get(f"characters/npc/{fitting.TRIAL}"))
        if stamp != getattr(self, "_stamp", None):
            self._show()
            self._stamp = repr(self.image), id(self.source), id(self.assets._images.get(f"characters/npc/{fitting.TRIAL}"))

    def _draw_person(self, ui) -> None:
        panel(ui, (6, 58, 230, 474))
        name = ui.field((14, 66, 214, 40), self.name, NAME_LIMIT, "Tên...")
        if name != self.name:
            if not self.undo or self.undo[-1][1:3] != (self.look, self.image) or self.undo[-1][0] == self.name:
                self._change()
            self.name = name
        look, ticks = {**self.look, **({"image": fitting.TRIAL} if self.image else {})}, pygame.time.get_ticks()
        stand(ui, (14, 112, 214, 250), self.assets.avatar(look, self.way, 0, ticks % 3600 < 130, ticks // 125), 2, 20)
        for index, way in enumerate(("left", "right")):
            stand(ui, (14 + index * 109, 366, 105, 104), self.assets.avatar(look, way, 1 + ticks // 160 % 4, beat=ticks // 125), 1)
        if look.get("pet"):
            pet = self.assets.pet_portrait(look["pet"], "left", 64, 60)
            ui.canvas.blit(pet, pet.get_rect(bottomright=(224, 358)))
        if ui.button((14, 476, 214, 32), "Nhìn sang phải" if self.way == "left" else "Nhìn sang trái", "wood", 14):
            self.way = "right" if self.way == "left" else "left"

    def _draw_slots(self, ui) -> None:
        panel(ui, (242, 58, 206, 474))
        for index, slot in enumerate(self.slots):
            rect, item = pygame.Rect(250, 66 + index * 40, 190, 38), self.look.get(slot, "")
            if ui.card(rect, slot == self.slot, dim=bool(self.image)):
                self.slot, self.page = slot, 0
            if item:
                picture = shrink(self.assets.part_icon(slot, item), (30, 30))
                ui.canvas.blit(picture, picture.get_rect(center=(rect.x + 20, rect.centery)))
            ui.text(SLOT_WORDS.get(slot, "Thú cưng"), (rect.x + 42, rect.centery), 14, INK if item else MUTED, align="midleft")
            if item and ui.button((rect.right - 36, rect.y + 5, 30, 27), "x", "red", 13):
                self._wear(slot, "")
        if self.boss:
            ui.text("Vũ khí của boss gắn với", (250, 432), 12, MUTED)
            ui.text("chiêu đánh nên giữ nguyên.", (250, 447), 12, MUTED)
        if self.image:
            if ui.button((250, 466, 190, 28), "Căn lại hình riêng", "blue", 13):
                self._adjust_image()
            if ui.button((250, 498, 190, 28), "Bỏ hình riêng", "red", 13):
                self._change()
                self.image = self.source = None

    def _draw_choices(self, ui) -> None:
        panel(ui, (454, 58, 500, 474))
        if self.image:
            ui.paragraph("Người này đang dùng hình riêng thay cho cả người, nên quần áo không hiện ra.\n\nMuốn mặc đồ trở lại thì bấm Bỏ hình riêng.",
                         (478, 90, 450, 0), 17, BROWN)
            return
        keys, worn = self._choices(self.slot), self.look.get(self.slot, "")
        pages = max(1, math.ceil(len(keys) / 48))
        self.page = min(self.page, pages - 1)
        for index, key in enumerate(keys[self.page * 48:(self.page + 1) * 48]):
            rect = pygame.Rect(463 + index % 8 * 60.5, 66 + index // 8 * 70, 58, 66)
            if ui.card(rect, key == worn) and key != worn:
                self._wear(self.slot, key)
            if not key:
                ui.text("Bỏ", rect.center, 14, MUTED, align="center")
                continue
            picture = self.assets.part_icon(self.slot, key)
            ui.canvas.blit(picture, picture.get_rect(center=rect.center))
            if ui.hover(rect):
                ui.tooltip = data.ITEMS[key].name if key in data.ITEMS else "Đồ riêng của người này"
        ui.text("Thay cả người: chọn hình ở trang Hình mới.", (464, 510), 11, MUTED, align="midleft")
        self.page = pager(ui, (850, 510), self.page, pages)
