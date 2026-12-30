"""Khu chuồng trại ở Nông Trại: vẽ chuồng, cho đàn vật nuôi đi lại, ăn, kêu đói, và cửa sổ chăm sóc.

Luật (lớn, đói, đẻ trứng, bán) nằm ở core/barn.py. Ở đây chỉ đọc dữ liệu rồi vẽ.
"""
from __future__ import annotations

import math
import random

import pygame

from ..core import barn, data
from . import maps
from .ui import BROWN, GREEN, INK, MUTED, RED, WHITE
from .windows import ConfirmWindow, Window

COLUMNS = 6                             # mỗi tấm hình: đứng, nhìn quanh, bước 1, bước 2, ăn 1, ăn 2; mặt nhìn sang trái
BACK, FRONT = 24, 12                    # hàng rào sau, khoảng trống trước hàng rào trước (đơn vị thế giới)
# giống -> (hình lúc lớn, cỡ %, hình lúc nhỏ, cỡ %, hai nhịp chân)
LOOKS = {"ga_mai": ("ga_mai", 78, "ga_con", 72, (0, 2)), "ga_trong": ("ga_trong", 84, "ga_con", 72, (2, 3)),
         "heo": ("heo", 78, "heo_con", 90, (2, 3)), "de": ("de", 68, "de", 44, (2, 3)),
         "bo_sua": ("bo_sua", 84, "be", 90, (0, 2)), "bo_duc": ("bo_duc", 90, "be", 96, (0, 2))}
STILLS = {"ga": ("ga_mai", "ga_trong"), "heo": ("heo", "de"), "bo": ("bo_sua", "bo_duc")}      # con vật trên ảnh toàn cảnh


def look(animal: dict) -> tuple:
    """(mã hình, cỡ theo phần trăm, hai nhịp chân)"""
    big, size, small, little, feet = LOOKS[animal["kind"]]
    if barn.grown(animal):
        return f"animals/{big}", size, feet
    return f"animals/{small}", little, feet if small == big else (0, 2)


def title(animal: dict) -> str:
    kind = data.LIVESTOCK[animal["kind"]]
    return kind.name if barn.grown(animal) else kind.baby


def need_level(pen: str) -> int:
    return min(kind.level for kind in data.LIVESTOCK.values() if kind.pen == pen)


# ---------------------------------------------------------------- chuồng
def yard(assets, size: tuple[int, int]) -> pygame.Surface:
    """Sân chuồng: nền đất, hàng rào phía sau và hai bên. Hàng rào phía trước vẽ riêng để che chân con vật."""
    width, height = size
    picture = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(picture, (122, 168, 62), (0, 14, width, height - 16), border_radius=6)
    pygame.draw.rect(picture, (196, 158, 98), (4, 18, width - 8, height - 24), border_radius=8)
    pygame.draw.rect(picture, (216, 180, 118), (6, 20, width - 12, height - 30), border_radius=8)
    rng = random.Random(width + height)
    for _ in range(width * height // 260):                 # rơm vụn, sỏi
        x, y = rng.randrange(10, width - 14), rng.randrange(26, height - 14)
        pygame.draw.line(picture, rng.choice(((232, 204, 122), (190, 148, 88), (238, 214, 140))), (x, y), (x + rng.randrange(2, 5), y + rng.choice((-1, 0, 1))))
    for x in (0, width - 5):                               # hai bên nhìn từ trên xuống: thanh gỗ dọc và các cọc
        pygame.draw.rect(picture, INK, (x, 16, 5, height - 20))
        pygame.draw.rect(picture, (150, 98, 56), (x + 1, 16, 3, height - 21))
        pygame.draw.line(picture, (196, 142, 88), (x + 1, 16), (x + 1, height - 6))
        for y in range(30, height - 10, 24):
            pygame.draw.rect(picture, INK, (x - 1, y - 8, 7, 13))
            pygame.draw.rect(picture, (176, 120, 70), (x, y - 7, 5, 11))
            pygame.draw.rect(picture, (216, 162, 104), (x + 1, y - 7, 2, 4))
    _rail(picture, assets, 0)
    return picture


def lot(size: tuple[int, int]) -> pygame.Surface:
    """Bãi đất chưa dựng chuồng: bốn cọc căng dây."""
    width, height = size
    picture = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(picture, (150, 206, 68, 150), (6, 20, width - 12, height - 30), border_radius=8)
    spots = ((8, 24), (width - 9, 24), (width - 9, height - 8), (8, height - 8))
    for (x1, y1), (x2, y2) in zip(spots, (*spots[1:], spots[0])):
        steps = max(abs(x2 - x1), abs(y2 - y1)) // 6
        for step in range(0, steps, 2):                    # dây đứt đoạn
            ends = [(x1 + (x2 - x1) * part / steps, y1 - 6 + (y2 - y1) * part / steps) for part in (step, step + 1)]
            pygame.draw.line(picture, (244, 236, 206), *ends)
    for x, y in spots:
        pygame.draw.rect(picture, INK, (x - 3, y - 13, 6, 15))
        pygame.draw.rect(picture, (176, 120, 70), (x - 2, y - 12, 4, 13))
    return picture


def rail(assets, width: int) -> pygame.Surface:
    picture = pygame.Surface((width, assets.image("props/fence").get_height()), pygame.SRCALPHA)
    _rail(picture, assets, 0)
    return picture


def _rail(picture, assets, y: int) -> None:
    tile = assets.image("props/fence")
    for x in range(0, picture.get_width(), tile.get_width()):
        picture.blit(tile, (x, y))


def furniture(assets, pen: str, box: pygame.Rect, full: bool) -> list:
    """Đồ đặt sẵn trong chuồng: (hình, giữa chân x, y)."""
    if pen == "ga":
        return [(assets.image("props/nha_ga"), box.x + 34, box.y + 62), (assets.image("props/o_rom"), box.right - 38, box.y + 56)]
    return [(assets.image("props/mang_day" if full else "props/mang_rong"), box.x + 42, box.y + 66)]


def draw_still(picture: pygame.Surface, game_map, assets) -> None:
    """Vẽ ba chuồng có sẵn vài con lên ảnh toàn cảnh (cửa sổ Khu vực, ảnh mẫu)."""
    for pen, box in game_map.pens.items():
        picture.blit(yard(assets, box.size), box)
        rows = furniture(assets, pen, box, True)
        for index, kind in enumerate(STILLS[pen]):
            name, size, *_rest = LOOKS[kind]
            rows.append((maps.grown(assets.cell(f"animals/{name}", 0, 0, COLUMNS, 1), size), box.x + 50 + index * 56, box.y + 112 + index * 60))
        for image, x, y in rows:
            picture.blit(image, image.get_rect(midbottom=(x, y)))
        front = rail(assets, box.w)
        picture.blit(front, front.get_rect(bottomleft=box.bottomleft))


# ---------------------------------------------------------------- con vật
class Creature:
    """Dáng đi đứng của một con vật trong chuồng; đang đói thì không cúi xuống ăn."""

    def __init__(self, animal: dict, area: pygame.Rect, row: int, rows: int):
        self.animal, self.area = animal, area
        band = area.h / max(1, rows)                       # mỗi con quanh quẩn một dải ngang, đỡ dồn đống
        self.low, self.high = area.y + band * row, area.y + band * (row + 1)
        self.x, self.y = self._spot()
        self.goal, self.wait, self.clock = (self.x, self.y), random.uniform(0, 3), random.uniform(0, 5)
        self.walked, self.moving, self.eating, self.way = 0.0, False, False, random.choice(("left", "right"))

    def _spot(self) -> tuple[float, float]:
        return random.uniform(self.area.x, self.area.right), random.uniform(self.low, self.high)

    def update(self, dt: float) -> None:
        self.clock += dt
        self.moving = False
        self.wait -= dt
        if self.wait > 0:
            return
        dx, dy = self.goal[0] - self.x, self.goal[1] - self.y
        gap, pace = math.hypot(dx, dy), 16 * dt
        if gap > pace:
            self.x, self.y = self.x + dx / gap * pace, self.y + dy / gap * pace
            self.walked, self.moving, self.eating = self.walked + pace, True, False
            if abs(dx) > 1:
                self.way = "right" if dx > 0 else "left"
        else:
            self.wait, self.goal = random.uniform(2, 6), self._spot()
            self.eating = self.animal["fed"] > 0 and random.random() < 0.6

    def picture(self, assets, zoom: float) -> pygame.Surface:
        name, size, feet = look(self.animal)
        if self.moving:
            frame = feet[int(self.walked / 5) % 2]
        elif self.eating:
            frame = 4 + int(self.clock * 2.6) % 2
        else:
            frame = 1 if self.clock % 3 > 2.6 else 0
        picture = maps.resize(assets.cell(name, frame, 0, COLUMNS, 1), size, zoom)
        return pygame.transform.flip(picture, True, False) if self.way == "right" else picture


class Barnyard:
    """Ba chuồng trên bản đồ Nông Trại."""

    def __init__(self, scene):
        self.scene, self.assets = scene, scene.assets
        self.herds: dict[str, list[Creature]] = {}
        self._pictures: dict[tuple, pygame.Surface] = {}

    @property
    def pens(self) -> dict:
        return self.scene.map.pens

    def reset(self) -> None:
        self.herds = {}
        self._pictures.clear()

    def _picture(self, kind: str, size) -> pygame.Surface:
        if (kind, size) not in self._pictures:
            self._pictures[kind, size] = {"yard": lambda: yard(self.assets, size), "lot": lambda: lot(size), "rail": lambda: rail(self.assets, size[0])}[kind]()
        return self._pictures[kind, size]

    def update(self, dt: float) -> None:
        owned = self.scene.session.state.pens
        for pen, box in self.pens.items():
            animals, herd = owned.get(pen, []), self.herds.get(pen, [])
            if len(herd) != len(animals) or any(entry.animal is not animal for entry, animal in zip(herd, animals)):
                known, room = {id(entry.animal): entry for entry in herd}, data.PENS[pen].room
                side = 26 if pen == "ga" else 40
                area = pygame.Rect(box.x + side, box.y + 86, box.w - side * 2, box.h - 86 - FRONT)
                herd = [known.get(id(animal)) or Creature(animal, area, index, room) for index, animal in enumerate(animals)]
                self.herds[pen] = herd
            for creature in herd:
                creature.update(dt)

    # -------------------------------------------------- tương tác
    def front(self, pen: str) -> tuple[int, int]:
        """Chỗ người chơi đứng trước chuồng, gần nhất với chỗ đang đứng."""
        box = self.pens[pen]
        return round(max(box.x + 14, min(box.right - 14, self.scene.player.x))), box.bottom + 14

    def near(self) -> list[tuple[float, str]]:
        player = self.scene.player
        return [(math.hypot(x - player.x, y - player.y), f"pen:{pen}") for pen in self.pens for x, y in (self.front(pen),)]

    def at(self, point) -> str:
        return next((pen for pen, box in self.pens.items() if box.collidepoint(point)), "")

    # -------------------------------------------------- vẽ
    def rows(self, view, queue: list, ox: int, oy: int) -> list:
        """Nền chuồng (nằm dưới mọi thứ); đồ đạc, con vật, hàng rào trước thì xếp vào queue."""
        flat, owned, zoom = [], self.scene.session.state.pens, self.scene.map.zoom(100)
        for pen, box in self.pens.items():
            built = pen in owned
            flat.append((maps.resize(self._picture("yard" if built else "lot", box.size), 100, zoom), box.topleft, zoom))
            if not built:
                board = self.assets.image("props/bang_mua")
                queue.append((box.centery, 440, maps.resize(board, 100, zoom), board.get_rect(midbottom=(box.centerx, box.centery)).topleft, zoom))
                continue
            for image, x, y in furniture(self.assets, pen, box, any(animal["fed"] > 0 for animal in owned[pen])):
                queue.append((y, 440, maps.resize(image, 100, zoom), image.get_rect(midbottom=(x, y)).topleft, zoom))
            front = self._picture("rail", box.size)
            queue.append((box.bottom, 441, maps.resize(front, 100, zoom), front.get_rect(bottomleft=box.bottomleft).topleft, zoom))
        return flat

    def draw(self, view, queue: list, ox: int, oy: int) -> None:
        zoom = self.scene.map.zoom(100)
        for herd in self.herds.values():
            for creature in herd:
                picture = creature.picture(self.assets, zoom)
                width, height = picture.get_width() / zoom, picture.get_height() / zoom
                self.scene.draw_shadow(view, creature.x - ox, creature.y - oy, max(12, round(width * 0.7)))
                queue.append((creature.y, 442, picture, (creature.x - width / 2, creature.y + 1 - height), zoom))

    def draw_labels(self, ui) -> None:
        state, scene = self.scene.session.state, self.scene
        for pen, box in self.pens.items():
            kind, (x, y) = data.PENS[pen], scene.to_canvas(box.centerx, box.y)
            if pen not in state.pens:
                x, y = scene.to_canvas(box.centerx, box.centery)
                ui.text(kind.name, (x, y - 60), 17, WHITE, INK, "center")
                ui.text("Dựng", (x, y - 30), 14, WHITE, INK, "center")
                ui.text(f"{data.fmt_money(kind.thoc)} Thóc", (x, y + 12), 15, (255, 226, 110), INK, "center")
                continue
            animals = state.pens[pen]
            ui.text(f"{kind.name} {len(animals)}/{kind.room}", (x, y + 6), 16, WHITE, INK, "center")
            icons = list(dict.fromkeys(data.LIVESTOCK[animal["kind"]].gives for animal in animals if animal["ready"]))
            icons += ["thoc"] * any(map(barn.for_sale, animals))
            for index, key in enumerate(icons):            # có trứng, sữa chờ thu hoặc có con bán được
                picture = self.assets.scaled("ui/thoc") if key == "thoc" else self.assets.icon(key)
                hop = round(3 * math.sin(scene.time * 4 + index))
                ui.canvas.blit(picture, picture.get_rect(center=(x + (index * 2 - len(icons) + 1) * 26, y + 44 + hop)))
            for creature in self.herds.get(pen, ()):
                if barn.hungry(creature.animal):           # đói: hiện món nó thích ăn trên đầu
                    tall = creature.picture(self.assets, 1).get_height()
                    cx, cy = scene.to_canvas(creature.x, creature.y - tall)
                    pygame.draw.circle(ui.canvas, INK, (cx, cy - 14), 17)
                    pygame.draw.circle(ui.canvas, (255, 236, 226), (cx, cy - 14), 15)
                    food = self.assets.small(data.LIVESTOCK[creature.animal["kind"]].food)
                    ui.canvas.blit(food, food.get_rect(center=(cx, cy - 14)))


# ---------------------------------------------------------------- cửa sổ
def visit(app, pen: str) -> None:
    """Người chơi bấm vào chuồng: chưa dựng thì hỏi dựng, dựng rồi thì mở cửa sổ chăm sóc."""
    kind, state = data.PENS[pen], app.session.state
    if pen in state.pens:
        app.open(PenWindow(app, pen))
        return
    level = need_level(pen)
    if state.level < level:
        app.toast(f"Cần đạt cấp {level} để dựng {kind.name}.", bad=True)
        return
    names = ", ".join(entry.name.lower() for entry in data.LIVESTOCK.values() if entry.pen == pen)

    def build():
        def done(result):
            app.toast(result.message, bad=not result.ok)
            if result.ok:
                app.audio.play("level")
                app.open(PenWindow(app, pen))
        app.session.request({"type": "pen_build", "pen": pen}, done)
    app.open(ConfirmWindow(app, f"Dựng {kind.name} hết {data.fmt_money(kind.thoc)} Thóc? Nuôi được {kind.room} con: {names}.", build, "Dựng"))


class PenWindow(Window):
    """Chăm một chuồng: bên trái là từng con, bên phải là việc của con đang chọn, dưới cùng là việc của cả chuồng."""

    def __init__(self, app, pen: str):
        super().__init__(app)
        self.pen, self.selected = pen, 0

    def draw(self, ui) -> None:
        pen, animals = data.PENS[self.pen], self.state.pens.get(self.pen)
        if animals is None:
            self.close()
            return
        area = self.frame(ui, 820, 452, f"{pen.name} ({len(animals)}/{pen.room})")
        self.selected = min(self.selected, len(animals), pen.room - 1)
        tall = min(100, (area.h - 58) // pen.room)
        for index in range(min(pen.room, len(animals) + 1)):
            rect = pygame.Rect(area.x, area.y + index * tall, 372, tall - 5)
            if ui.card(rect, index == self.selected, pick=True):
                self.selected = index
            if index < len(animals):
                self._row(ui, rect, animals[index])
            else:
                ui.text("+ Mua con giống", rect.center, 17, MUTED, align="center")
        side = pygame.Rect(area.x + 392, area.y, area.w - 392, area.h - 58)
        if self.selected < len(animals):
            self._animal(ui, side, animals[self.selected])
        else:
            self._market(ui, side)
        self._chores(ui, pygame.Rect(area.x, area.bottom - 46, area.w, 46), animals)

    @staticmethod
    def _portrait(ui, box: pygame.Rect, animal: dict) -> None:
        name, _size, _feet = look(animal)
        picture = ui.assets.cell(name, 0, 0, COLUMNS, 1)
        ratio = min(2, box.w / picture.get_width(), box.h / picture.get_height())
        if ratio < 2:
            picture = maps.grown(picture, round(ratio * 100))
        else:
            picture = pygame.transform.scale_by(picture, 2)
        ui.canvas.blit(picture, picture.get_rect(midbottom=(box.centerx, box.bottom)))

    @staticmethod
    def _status(animal: dict) -> tuple[str, tuple]:
        kind = data.LIVESTOCK[animal["kind"]]
        if barn.for_sale(animal):
            return f"Đã lớn, bán được {data.fmt_money(kind.sell)}", GREEN
        if animal["ready"]:
            return f"Có {animal['ready']} {data.ITEMS[kind.gives].name.lower()} chờ thu", GREEN
        if barn.hungry(animal):
            return "Đói rồi, đang chờ ăn", RED
        if not barn.grown(animal):
            return f"Lớn sau {data.fmt_time(barn.wait(animal))}", BROWN
        if kind.gives:
            return f"Lứa tới sau {data.fmt_time(barn.wait(animal))}", BROWN
        return "Đang canh đàn", BROWN

    def _row(self, ui, rect, animal: dict) -> None:
        kind = data.LIVESTOCK[animal["kind"]]
        self._portrait(ui, pygame.Rect(rect.x + 6, rect.y + 5, 74, rect.h - 10), animal)
        middle = rect.centery
        ui.text(title(animal), (rect.x + 90, middle - 24), 17)
        words, color = self._status(animal)
        ui.text(words, (rect.x + 90, middle), 14, color)
        if not barn.for_sale(animal):
            ui.text("Độ no", (rect.right - 12, middle - 22), 13, MUTED, align="right")
            ui.bar((rect.right - 92, middle + 6, 80, 7), animal["fed"] / (kind.meal * kind.meals), (244, 170, 60))

    def _animal(self, ui, side, animal: dict) -> None:
        kind, food = data.LIVESTOCK[animal["kind"]], data.ITEMS[data.LIVESTOCK[animal["kind"]].food]
        pygame.draw.rect(ui.canvas, (186, 144, 96), (side.x, side.y, 150, 128), border_radius=8)
        pygame.draw.rect(ui.canvas, (176, 216, 122), (side.x + 2, side.y + 2, 146, 124), border_radius=6)
        self._portrait(ui, pygame.Rect(side.x + 8, side.y + 8, 134, 108), animal)
        x, wide = side.x + 164, side.w - 164
        ui.text(title(animal), (x, side.y), 21)
        words, color = self._status(animal)
        ui.paragraph(words, (x, side.y + 30, wide, 0), 15, color)
        ui.paragraph(kind.note, (x, side.y + 72, wide, 0), 15, MUTED)
        grow, done = animal["age"] / kind.grow, barn.for_sale(animal)
        for row, (label, ratio, tint, note) in enumerate((
                ("Lớn", grow, (120, 214, 84), "đã lớn" if grow >= 1 else f"{int(grow * 100)}%"),
                *([] if done else [("Độ no", animal["fed"] / (kind.meal * kind.meals), (244, 170, 60), f"no {data.fmt_time(animal['fed'])}" if animal["fed"] > 0 else "đói")]),
                *([("Lứa tới", animal["work"] / kind.every, (120, 190, 240), f"còn {data.fmt_time(barn.wait(animal))}")] if kind.gives and grow >= 1 else []))):
            y = side.y + 142 + row * 26
            ui.text(label, (side.x, y), 15, BROWN)
            ui.bar((side.x + 74, y + 6, 160, 9), ratio, tint)
            ui.text(note, (side.x + 246, y), 14, MUTED)
        if not done:
            ui.canvas.blit(ui.assets.icon(food.id), (side.x, side.y + 222))
            ui.text(f"Mỗi phần {kind.bite} {food.name}, no {data.fmt_time(kind.meal)}.", (side.x + 58, side.y + 224), 15, BROWN)
            ui.text(f"Trong túi có {self.state.count(food.id)}.", (side.x + 58, side.y + 246), 15, MUTED)
        money, index = barn.price(animal), self.selected
        meals = barn.spare_meals(animal)
        enough = self.state.count(food.id) >= kind.bite
        if ui.button((side.x, side.bottom - 48, 190, 42), "Cho con này ăn" if meals else "Khỏi cho ăn" if done else "Đang no", "wood", 16, meals > 0 and enough):
            self.send({"type": "pen_feed", "pen": self.pen, "index": index}, "harvest")
        order = {"type": "pen_sell", "pen": self.pen, "index": index, "animal": animal["kind"]}
        if ui.button((side.x + 200, side.bottom - 48, side.w - 200, 42), f"Bán {data.fmt_money(money)}", "orange", 16):
            if barn.for_sale(animal):
                self.send(order, "coin")
            else:
                self.app.open(ConfirmWindow(self.app, f"Bán lại {title(animal)} chỉ được {data.fmt_money(money)} Thóc, bằng nửa giá con giống. Bán luôn không?",
                                            lambda: self.send(order, "coin"), "Bán", "Để nuôi tiếp"))

    def _market(self, ui, side) -> None:
        """Chỗ trống: chọn giống để mua."""
        ui.text("Mua con giống", side.topleft, 20)
        for row, kind in enumerate(entry for entry in data.LIVESTOCK.values() if entry.pen == self.pen):
            box = pygame.Rect(side.x, side.y + 34 + row * 148, side.w, 140)
            pygame.draw.rect(ui.canvas, (222, 196, 150), box, border_radius=8)
            self._portrait(ui, pygame.Rect(box.x + 8, box.y + 10, 92, 74), {"kind": kind.id, "age": float(kind.grow)})
            x, wide = box.x + 110, box.w - 120
            ui.text(kind.name, (x, box.y + 6), 18)
            grows = f"{kind.note} Ăn {kind.bite} {data.ITEMS[kind.food].name} mỗi {data.fmt_time(kind.meal)}, lớn sau {data.fmt_time(kind.grow)}."
            if kind.sell:
                grows += f" Bán được {data.fmt_money(kind.sell)} Thóc."
            ui.paragraph(grows, (x, box.y + 30, wide, 0), 14, BROWN)
            locked = self.state.level < kind.level
            label = f"Cần cấp {kind.level}" if locked else f"Mua, {data.fmt_money(kind.thoc)} Thóc"
            if ui.button((x, box.bottom - 42, wide, 36), label, "orange", 16, not locked and self.state.thoc >= kind.thoc):
                self.send({"type": "pen_buy", "animal": kind.id}, "coin")

    def _chores(self, ui, bar, animals: list) -> None:
        """Hai việc của cả chuồng. Việc nào làm được thì màu xanh, Enter nhảy tới đó."""
        need: dict = {}
        for animal in animals:
            kind = data.LIVESTOCK[animal["kind"]]
            if barn.spare_meals(animal):
                need[kind.food] = need.get(kind.food, 0) + kind.bite * barn.spare_meals(animal)
        ready: dict = {}
        for animal in animals:
            if animal["ready"]:
                gives = data.LIVESTOCK[animal["kind"]].gives
                ready[gives] = ready.get(gives, 0) + animal["ready"]
        words = ", ".join(f"{count} {data.ITEMS[key].name.lower()}" for key, count in need.items())
        able = any(self.state.count(food) >= min(kind.bite for kind in data.LIVESTOCK.values() if kind.food == food and kind.pen == self.pen) for food in need)
        half = (bar.w - 12) // 2
        gives = any(kind.gives for kind in data.LIVESTOCK.values() if kind.pen == self.pen)
        if ui.button((bar.x, bar.y, half if gives else bar.w, bar.h), f"Cho cả đàn ăn no ({words})" if need else "Cả đàn đang no" if animals else "Chuồng còn trống",
                     "green" if able and not ready else "wood", 16, able):
            self.send({"type": "pen_feed", "pen": self.pen}, "harvest", self._next)
        if gives:
            got = ", ".join(f"{count} {data.ITEMS[key].name.lower()}" for key, count in ready.items())
            if ui.button((bar.x + half + 12, bar.y, half, bar.h), f"Thu hoạch ({got})" if ready else "Chưa có gì để thu", "green", 16, bool(ready)):
                self.send({"type": "pen_collect", "pen": self.pen}, "harvest", self._next)

    def _next(self, _result) -> None:
        """Xong một việc thì khung chọn về lại con vật, Enter lần nữa là nhảy tới việc kế tiếp."""
        self.app.ui.focus = None
