"""Xưởng hình, phần ghép: làm sạch một PNG bất kỳ, dời, phóng, xoay, lật rồi xếp thành tấm hình đúng khung của game.

Mọi thứ được tính trên khung lớn 200x128 (avatar.WIDE), chân ở (100, 108); khung thường 64x84 nằm lọt ở (68, 27).
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import pygame

from ..art import arms, avatar
from ..core import data
from ..core.workshop import FIT, Workshop
from . import layers, pose
from . import assets as stock

BIG = pygame.Rect(0, 0, *avatar.WIDE)
CELLS = {"frame": pygame.Rect(68, 27, avatar.W, avatar.H), "cape": pygame.Rect(0, 23, *avatar.CAPE), "wide": BIG}
GROUND = BIG.h - avatar.WIDE_FOOT
PALM = arms.HAND[0] + 68, arms.HAND[1] + 27        # bàn tay cầm vũ khí lúc đứng yên
LARGEST = 220                                      # hình to hơn thế này thì thu lại ngay khi nạp
SUFFIXES = (".png", ".webp", ".jpg", ".jpeg", ".bmp", ".gif")
# ô -> (tâm hình, cạnh so, cỡ vừa mắt) khi hình mới được đặt vào lần đầu
PLACE = {"face": ((96, 67), 0, 24), "hair": ((102, 59), 0, 54), "hat": ((100, 49), 0, 46), "outfit": ((100, 92), 0, 34), "bottom": ((100, 99), 0, 24),
         "shoes": ((99, 104), 0, 26), "glove": ((100, 93), 0, 36), "cape": ((106, 87), 0, 70), "weapon": ((88, 82), 1, 56)}
MOVING = ("outfit", "bottom", "shoes", "glove", "cape")      # những ô có hình riêng cho từng nhịp bước
READY = {"face": {(128, 84)}, "hair": {(64, 84), (192, 84), (200, 128), (600, 128)}, "hat": {(64, 84), (128, 84), (200, 128), (400, 128)},
         "outfit": {(320, 84), (320, 168), (320, 252), (576, 84)}, "bottom": {(320, 84), (576, 84)}, "shoes": {(320, 84)}, "glove": {(320, 168)},
         "cape": {(1000, 88), (1000, 176)}, "weapon": {(64, 84), (200, 128)}, "npc": set()}
TRIAL = "xuong_thu"                                # mã tạm của món đang căn, chỉ nằm trong bộ nhớ
_COVERS, _HOODS, _LONG = dict(stock.HAT_COVERS_HAIR), set(stock.HOODS), dict(pose.LONG)


def blank(size) -> pygame.Surface:
    return pygame.Surface(size, pygame.SRCALPHA)


# ------------------------------------------------------------ nạp và làm sạch
def _drop_background(picture: pygame.Surface) -> None:
    """Hình không có nền trong suốt mà bốn góc cùng một màu: xóa phần nền nối liền với góc."""
    width, height = picture.get_size()
    corners = [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)]
    tones = [picture.get_at(spot) for spot in corners]
    whole = picture.copy()
    if any(tone.a < 250 or max(abs(tone[i] - tones[0][i]) for i in range(3)) > 24 for tone in tones):
        return
    back = pygame.mask.from_threshold(picture, tones[0], (24, 24, 24, 255))
    for spot in corners:
        if back.get_at(spot):
            area = back.connected_component(spot)
            _keep_only(picture, area, inside=False)
            back.erase(area, (0, 0))
    if not picture.get_bounding_rect(12).w:        # cả hình một màu: đó là món đồ chứ không phải nền
        picture.blit(whole, (0, 0))


def _keep_only(picture: pygame.Surface, area: pygame.mask.Mask, inside=True) -> None:
    """Giữ phần nằm trong (hoặc ngoài) vùng này, phần kia thành trong suốt."""
    on, off = ((255, 255, 255, 255), (0, 0, 0, 0)) if inside else ((0, 0, 0, 0), (255, 255, 255, 255))
    picture.blit(area.to_surface(setcolor=on, unsetcolor=off), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)


def read(path) -> pygame.Surface:
    """Nạp một hình người chơi đưa vào. Hình đúng khung của game thì giữ nguyên, còn lại được xóa nền và cắt gọn."""
    picture = pygame.image.load(str(path))
    if max(picture.get_size()) > 6000:
        raise ValueError("hình quá lớn")
    picture = picture.convert_alpha()
    if any(picture.get_size() in sizes for sizes in READY.values()):
        return picture
    _drop_background(picture)
    box = picture.get_bounding_rect(12)
    if box.w < 2 or box.h < 2:
        raise ValueError("hình trống")
    picture = picture.subsurface(box).copy()
    ratio = LARGEST / max(picture.get_size())
    if ratio < 1:
        picture = _solid(picture, [max(1, round(value * ratio)) for value in picture.get_size()])
    return picture


def _solid(picture: pygame.Surface, size) -> pygame.Surface:
    """Đổi cỡ mà viền vẫn sắc, không ám màu nền: màu lấy từ hình đã nới viền ra, còn hình dáng lấy từ độ trong của hình gốc."""
    under = blank(picture.get_size())
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            under.blit(picture, (dx, dy))
    under.blit(picture, (0, 0))
    shape = pygame.mask.from_surface(pygame.transform.smoothscale(picture, size), 110)
    return shape.to_surface(setsurface=pygame.transform.smoothscale(under, size), unsetcolor=(0, 0, 0, 0))


def turned(picture: pygame.Surface, percent: int, angle: int, flip: bool) -> pygame.Surface:
    if flip:
        picture = pygame.transform.flip(picture, True, False)
    if percent == 100 and not angle:
        return picture
    size, big = picture.get_size(), pygame.transform.scale_by(picture, 4 if max(picture.get_size()) <= 110 else 2)
    ratio = percent / 100 * size[0] / big.get_width()
    if angle:
        big = pygame.transform.rotate(big, angle)
    return _solid(big, [max(1, round(value * ratio)) for value in big.get_size()])


# ------------------------------------------------------------ một món đang căn
class Piece:
    """Một món đồ và cách căn nó. `source`: hình rời, hoặc tấm hình đã xếp sẵn đúng khung của game."""

    def __init__(self, slot: str, source: pygame.Surface, fit: dict | None = None, frames: int = 1, sheet: bool | None = None):
        self.slot, self.source, self.frames = slot, source, frames
        self.fit = {**FIT, "steps": {}, **(fit or {})}
        self.sheet = source.get_size() in READY[slot] if sheet is None else sheet
        self.kind = self._kind()
        self.lost = 0                              # bao nhiêu pixel bị khung cắt mất ở lần xếp gần nhất
        self._turned: dict[tuple, pygame.Surface] = {}
        self.cells = self._split() if self.sheet else self._loose()

    def _kind(self) -> str:
        if self.source.get_height() == BIG.h and self.sheet or self.slot == "npc":
            return "wide"
        return "cape" if self.slot == "cape" else "frame"

    def _split(self) -> list[list[pygame.Rect]]:
        """Các ô của tấm hình có sẵn, theo hàng rồi theo cột."""
        area = CELLS[self.kind]
        return [[pygame.Rect(column * area.w, row * area.h, area.w, area.h) for column in range(self.source.get_width() // area.w)]
                for row in range(self.source.get_height() // area.h)]

    def _loose(self) -> list[list[pygame.Rect]]:
        width = self.source.get_width() // self.frames
        return [[pygame.Rect(column * width, 0, width, self.source.get_height()) for column in range(self.frames)]]

    @property
    def moving(self) -> bool:
        """Có hình riêng cho từng nhịp bước không; lụa bay (khung lớn) thì các cột là nhịp gió."""
        return self.slot in MOVING and self.kind != "wide"

    def suggest(self) -> None:
        """Cỡ vừa mắt cho hình mới: hình vẽ đúng tỷ lệ pixel thì giữ 100%, hình quá to hoặc quá nhỏ thì co giãn."""
        if self.sheet:
            return
        if self.slot == "npc":
            tall = self.source.get_height()
            self.fit["percent"] = 100 if 40 <= tall <= 100 else max(5, round(8000 / tall))
            return
        _center, side, usual = PLACE[self.slot]
        size = self.source.get_size()[side]
        self.fit["percent"] = 100 if usual * 0.6 <= size <= usual * 1.6 else max(5, min(400, round(usual * 100 / size)))

    @property
    def center(self) -> tuple[float, float]:
        """Điểm đứng yên khi phóng to, xoay; cũng là tâm của hình rời lúc chưa dời."""
        if self.sheet:
            box = self._box(self.cells[0][0]) or self._box(self.cells[-1][0]) or pygame.Rect(0, 0, *CELLS[self.kind].size)
            area = CELLS[self.kind]
            return area.x + box.x + box.w / 2, area.y + box.y + box.h / 2
        if self.slot == "npc":                     # chân luôn chạm đất
            return 100, GROUND - self.cells[0][0].h * self.fit["percent"] / 200
        return PLACE[self.slot][0]

    def _box(self, cell: pygame.Rect) -> pygame.Rect | None:
        box = self.source.subsurface(cell).get_bounding_rect()
        return box if box.w else None

    def _draw(self, target: pygame.Surface, cell: pygame.Rect, step, extra=(0, 0)) -> pygame.Rect:
        """Vẽ một ô đã căn lên khung lớn, trả về vùng nó chiếm."""
        fit, box = self.fit, self._box(cell)
        if not box:
            return pygame.Rect(0, 0, 0, 0)
        key = (tuple(cell), fit["percent"], fit["angle"], fit["flip"])
        if key not in self._turned:
            if len(self._turned) > 80:
                self._turned.clear()
            self._turned[key] = turned(self.source.subsurface(cell).subsurface(box), *key[1:])
        part, center, ratio = self._turned[key], self.center, fit["percent"] / 100
        if self.sheet:
            area = CELLS[self.kind]
            dx, dy = area.x + box.x + box.w / 2 - center[0], area.y + box.y + box.h / 2 - center[1]
        else:
            dx, dy = box.x + box.w / 2 - cell.w / 2, box.y + box.h / 2 - cell.h / 2
        if fit["flip"]:
            dx = -dx
        a = math.radians(fit["angle"])
        dx, dy = (dx * math.cos(a) + dy * math.sin(a)) * ratio, (dy * math.cos(a) - dx * math.sin(a)) * ratio
        own = fit["steps"].get(str(step), (0, 0)) if step is not None else (0, 0)
        spot = (math.floor(center[0] + dx - part.get_width() / 2 + 0.5) + fit["x"] + own[0] + extra[0],
                math.floor(center[1] + dy - part.get_height() / 2 + 0.5) + fit["y"] + own[1] + extra[1])
        target.blit(part, spot)
        return part.get_rect(topleft=spot)

    def _cell(self, cell, area: pygame.Rect, step=None, extra=(0, 0)) -> pygame.Surface:
        """Một ô đã căn, cắt theo khung `area`; đếm luôn phần bị khung cắt mất."""
        big = blank((BIG.w + 200, BIG.h + 200))          # chừa lề để biết có gì tràn ra ngoài không
        room = big.subsurface((0, 0, *big.get_size()))
        self._draw(room, cell, step, (extra[0] + 100, extra[1] + 100))
        whole = pygame.mask.from_surface(big, 60).count()
        result = big.subsurface(area.move(100, 100)).copy()
        self.lost += whole - pygame.mask.from_surface(result, 60).count()
        return result

    def spot(self, step: int = 0) -> pygame.Rect:
        """Vùng món đồ chiếm trên khung lớn ở nhịp này, để vẽ khung chọn."""
        row = next((row for row in self.cells if self._box(row[0])), self.cells[0])
        column = step if self.sheet and self.moving and step < len(row) else 0
        return self._draw(blank(BIG.size), row[column], step if self.moving else None)

    # -------------------------------------------------- xếp thành tấm
    def pack(self, back: bool = True) -> pygame.Surface:
        """Tấm hình đúng khung của game. `back`: phần tóc dài nằm sau lưng."""
        self.lost = 0
        return self._pack_sheet() if self.sheet else self._pack_loose(back)

    def _pack_sheet(self) -> pygame.Surface:
        area, moving = CELLS[self.kind], self.moving
        if self.slot in ("hat", "weapon") and self.kind == "frame" and len(self.cells[0]) == 1:
            whole = self._cell(self.cells[0][0], BIG)
            return self._smallest(whole)
        sheet = blank(self.source.get_size())
        for row in self.cells:
            for column, cell in enumerate(row):
                step = (column if column < avatar.STEPS else column - avatar.STEPS + 1) if moving else None
                sheet.blit(self._cell(cell, area, step), cell)
        return sheet

    @staticmethod
    def _smallest(whole: pygame.Surface) -> pygame.Surface:
        """Vừa khung thường thì dùng khung thường, tràn ra thì dùng khung lớn."""
        area = CELLS["frame"]
        return whole.subsurface(area).copy() if area.contains(whole.get_bounding_rect()) else whole

    def _pack_loose(self, back: bool) -> pygame.Surface:
        slot, cell, area = self.slot, self.cells[0][0], CELLS[self.kind]
        if slot in ("hat", "weapon"):
            return self._smallest(self._cell(cell, BIG))
        if slot == "npc":
            return self._row([self._cell(entry, BIG) for entry in self.cells[0]])
        if slot in MOVING:
            drop = (0, *avatar.DROP[avatar.STEPS:]) if slot in ("outfit", "glove", "cape") else (0,) * avatar.STEPS      # thân nhún theo nhịp chân
            row = self._row([self._cell(cell, area, step, (0, drop[step])) for step in range(avatar.STEPS)])
            if slot != "glove":
                return row
            sheet = blank((row.get_width(), row.get_height() * 2))      # hàng hai: găng nằm trên tay áo
            sheet.blit(row, (0, row.get_height()))
            return sheet
        frame = self._cell(cell, area)
        if slot == "face":
            return self._row([frame, frame])
        if not back:
            return frame
        return self._row(hair_columns(frame))

    @staticmethod
    def _row(pictures) -> pygame.Surface:
        width, height = pictures[0].get_size()
        sheet = blank((width * len(pictures), height))
        for index, picture in enumerate(pictures):
            sheet.blit(picture, (index * width, 0))
        return sheet

    def icon(self) -> pygame.Surface:
        """Hình trong tiệm và tủ đồ: chính món đó, chỉ lấy phần có nét vẽ."""
        cell = next((row[0] for row in self.cells if self._box(row[0])), self.cells[0][0])
        picture = blank((BIG.w + 200, BIG.h + 200))
        self._draw(picture, cell, None, (100, 100))
        return picture.subsurface(picture.get_bounding_rect()).copy()

    def swing(self) -> list[int]:
        """(góc, độ dài) của vũ khí tính từ bàn tay tới mũi, để lúc đánh xoay đúng chiều."""
        whole = blank(BIG.size)
        self._draw(whole, self.cells[0][0], None)
        points = pygame.mask.from_surface(whole, 60).outline() or [(PALM[0], PALM[1] - 20)]
        x, y = max(points, key=lambda spot: math.hypot(spot[0] - PALM[0], spot[1] - PALM[1]))
        return [round(math.degrees(math.atan2(PALM[1] - y, x - PALM[0]))) % 360, round(math.hypot(x - PALM[0], y - PALM[1]))]


def hair_columns(frame: pygame.Surface) -> list[pygame.Surface]:
    """Tóc ba cột: phần trước mặt, phần trước mặt khi đội mũ, phần rũ sau lưng."""
    skin = pygame.mask.from_surface(stock.BUILDERS["characters/head/head_01"](), 60)
    low = pygame.mask.Mask(frame.get_size(), fill=True)
    low.erase(pygame.mask.Mask((frame.get_width(), 40), fill=True), (0, 0))
    low.erase(skin, (0, 0))                        # ngang hàm trở xuống và không nằm trên mặt
    front, behind = frame.copy(), frame.copy()
    _keep_only(front, low, inside=False)
    _keep_only(behind, low)
    capped = front.copy()
    capped.fill((0, 0, 0, 0), (0, 0, frame.get_width(), 27))
    return [front, capped, behind]


# ------------------------------------------------------------ thử và lưu
def tune(key: str, cover: int, hood: bool) -> None:
    """Mũ này che tóc tới hàng nào, có trùm kín đầu không."""
    stock.HAT_COVERS_HAIR.pop(key, None)
    stock.HOODS.discard(key)
    if cover:
        stock.HAT_COVERS_HAIR[key] = cover
    if hood:
        stock.HOODS.add(key)


def usual_cover(key: str) -> tuple[int, bool]:
    return _COVERS.get(key, 0), key in _HOODS


def try_on(assets, slot: str, sheet: pygame.Surface, like: str = "", cover: int = 0, hood: bool = False) -> None:
    """Cho mã TRIAL mang hình này, xếp lớp giống món `like`, để xem trước bằng đúng cách ghép của game."""
    assets.lend(f"characters/{slot}/{TRIAL}", sheet)
    stock.LAYERS.pop(TRIAL, None)
    stock.CAPE_OVER_HAIR.discard(TRIAL)
    if like in stock.LAYERS:
        stock.LAYERS[TRIAL] = stock.LAYERS[like]
    if like in stock.CAPE_OVER_HAIR:
        stock.CAPE_OVER_HAIR.add(TRIAL)
    layers.CAPS.pop(TRIAL, None)
    if like in layers.CAPS:
        layers.CAPS[TRIAL] = cover
    tune(TRIAL, cover, hood)


def register(shop: Workshop) -> None:
    """Báo cho phần vẽ biết mũ nào che tóc, vũ khí nào đã đổi hình."""
    for key in {*stock.HAT_COVERS_HAIR, *stock.HOODS} - {*_COVERS, *_HOODS}:
        tune(key, 0, False)
    for key in {*_COVERS, *_HOODS}:
        tune(key, *usual_cover(key))
    layers.CAPS.pop(TRIAL, None)
    pose.SWING.clear()
    pose.LONG.clear()
    pose.LONG.update(_LONG)
    for key, entry in shop.items.items():
        if entry["slot"] == "hat":
            tune(key, entry["cover"], entry["hood"])
        elif entry["slot"] == "weapon" and entry["source"] and entry["swing"] and key in data.WEAPONS:
            pose.SWING[key], pose.LONG[key] = entry["swing"]


def paint(folder: Path, name: str, picture: pygame.Surface) -> None:
    """Ghi PNG qua file tạm, để mất điện giữa chừng cũng không còn file dở dang."""
    path = folder / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_name(f"_{path.name}")
    pygame.image.save(picture, str(draft))
    os.replace(draft, path)


def erase(folder: Path, *names: str) -> None:
    for name in names:
        (folder / f"{name}.png").unlink(missing_ok=True)


def store_item(shop: Workshop, key: str, piece: Piece, entry: dict, fresh_icon: bool) -> None:
    """Ghi hình đã căn của một món và ghi nhận nó vào Xưởng (chưa ghi xuong.json)."""
    if entry["source"]:
        paint(shop.home, f"goc/{key}", piece.source)
    paint(shop.home, f"characters/{piece.slot}/{key}", piece.pack(entry["back"]))
    if fresh_icon:
        paint(shop.home, f"items/{key}", piece.icon())
    shop.items[key] = {**entry, "slot": piece.slot, "fit": {**piece.fit, "steps": {step: list(move) for step, move in piece.fit["steps"].items() if any(move)}},
                       "swing": piece.swing() if piece.slot == "weapon" else None}


def drop_item(shop: Workshop, key: str) -> list[str]:
    """Bỏ món tự làm, hoặc trả món có sẵn về hình gốc. Trả về các hình cần xóa sau khi đã ghi xong xuong.json."""
    entry = shop.items.pop(key, None)
    return [f"goc/{key}", f"items/{key}", f"characters/{entry['slot']}/{key}"] if entry else []


def pictures(folder: Path | None) -> list[Path]:
    """Các hình trong thư mục của người chơi, mới nhất đứng trước."""
    if not folder or not folder.is_dir():
        return []
    found = [path for path in folder.rglob("*") if path.suffix.lower() in SUFFIXES and path.is_file()]
    return sorted(found, key=lambda path: (-path.stat().st_mtime, path.name))[:2000]
