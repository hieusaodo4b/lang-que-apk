"""Khai báo Chợ Làng, Bãi Tre và tìm đường. Đơn vị là pixel thế giới (vẽ lên màn hình ở tỷ lệ 2x)."""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

import pygame

from ..art import avatar
from ..core import data
from . import sharp

SCREEN = (960, 540)
FAR, NEAR = 1.5, 2                      # camera xa, gần: một đơn vị thế giới là mấy pixel của SCREEN
CELL = 8


_resized: dict[tuple[int, int, float], tuple] = {}


def harden(picture: pygame.Surface) -> int:
    """Co giãn mịn làm chỗ đặc hơi trong đi (khung hình trước hằn qua): trả về đặc hẳn. Trả về số pixel đặc."""
    solid = pygame.mask.from_surface(picture, 249)
    if picture.get_flags() & pygame.SRCALPHA:
        picture.blit(solid.to_surface(setcolor=(0, 0, 0, 6), unsetcolor=(0, 0, 0, 0)), (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return solid.count()


def resize(picture: pygame.Surface, percent: int, zoom: float = 1) -> pygame.Surface:
    """Phóng to, thu nhỏ hình; zoom là số pixel cho mỗi đơn vị thế giới, lấy từ GameMap.zoom() khi vẽ.

    Kết quả được nhớ lại, nên chỉ đưa vào ảnh đã nhớ sẵn trong Assets.
    """
    if percent == 100 and zoom == 1:
        return picture
    if zoom == sharp.K:
        return sharp.pictures.get(picture, (percent,), lambda: sharp.grown(picture, percent))
    key = (id(picture), percent, zoom)
    if key not in _resized:
        if len(_resized) > 900:
            _resized.clear()
        _resized[key] = picture, grown(picture, percent, zoom)     # giữ ảnh gốc để id không bị dùng lại
    return _resized[key][1]


def grown(picture: pygame.Surface, percent: int, zoom: float = 1) -> pygame.Surface:
    """Như resize nhưng không nhớ lại, cho hình dựng riêng từng lúc."""
    if zoom == sharp.K:
        return sharp.grown(picture, percent)
    size = [round(max(1, round(value * percent / 100)) * zoom) for value in picture.get_size()]
    result = pygame.transform.smoothscale(pygame.transform.scale_by(picture, 4), size)
    harden(result)
    return result


@dataclass
class Prop:
    """Vật thể đứng trên bản đồ, neo ở giữa cạnh đáy."""
    image: str
    x: int
    y: int                              # chân vật thể, dùng cho Y-sorting
    action: str = ""                    # mã hành động khi click
    stand: tuple[int, int] = (0, 0)     # nơi nhân vật đứng khi tương tác
    label: str = ""
    npc: str = ""                       # mã trong data.NPCS, vẽ bằng form nhân vật
    sway: bool = False                  # bập bềnh trên nước
    layer: int = 0                      # -1: luôn vẽ dưới nhân vật
    drill: str = ""                     # NPC đang tập: mã hành động của món đồ mà NPC đánh vào
    percent: int = 100                  # cỡ so với hình gốc
    block: pygame.Rect | None = None    # ô chắn đường dưới chân, xem footprints
    key: str = ""                       # mã riêng trong Layout, dành cho đồ chỉ có trước hoặc sau khi dựng lại công trình

    def picture(self, assets, way="left", blink=False, beat=0, step=0, zoom=1, image="") -> pygame.Surface:
        if not self.npc:
            return resize(assets.image(image or self.image), self.percent, zoom)
        return resize(assets.avatar(data.NPCS[self.npc].look, way, step, blink, beat), self.percent, zoom)

    def rect(self, assets) -> pygame.Rect:
        if self.npc:
            foot = avatar.foot(assets.avatar(data.NPCS[self.npc].look))
            return self.picture(assets).get_rect(midbottom=(self.x, self.y + round(foot * self.percent / 100)))
        return self.picture(assets).get_rect(midbottom=(self.x, self.y))

    def top(self, assets) -> int:
        """Mép trên của phần nhìn thấy, để đặt tên lên trên."""
        return self.rect(assets).y + (self.picture(assets).get_bounding_rect().y if self.npc else 0)


@dataclass
class GameMap:
    id: str
    name: str
    size: tuple[int, int]
    spawn: tuple[int, int]
    walk: pygame.Rect                   # vùng đi lại được
    blocks: list                        # các hình chữ nhật chắn đường
    props: list[Prop]
    plots: list = field(default_factory=list)
    water_top: int = 0
    homes: tuple = ()                   # chỗ ở của từng con quái, cùng thứ tự với data.GROUNDS hoặc data.TOWER
    paint: object = None                # hàm vẽ nền riêng (bản đồ, assets) -> ảnh
    music: str = ""                     # dùng chung bài nhạc của bản đồ khác
    sizes: dict = field(default_factory=dict)   # quái thứ mấy trong homes -> cỡ theo phần trăm, thiếu là 100
    horizon: int = 80                   # hết hàng cây xa và dải cỏ, bắt đầu sân đất
    scale: float = FAR                  # camera xa hay gần
    shore: bool = True                  # sông chảy hết bề ngang từ water_top; False: nền tự khoét chỗ trong suốt làm mặt nước
    pens: dict = field(default_factory=dict)    # chuồng trại: mã trong data.PENS -> khung chuồng, xem barn.py
    extra: object = None                # hàm vẽ thêm lên ảnh toàn cảnh (ảnh, bản đồ, assets)
    absent: tuple = ()                  # mã những món chỉ có ở hình kia (trước hoặc sau khi dựng lại), để Layout giữ chỗ đã chỉnh cho chúng
    boats: bool = False                 # cả vùng đi lại là mặt nước, ai cũng ngồi xuồng
    walls: tuple = ()                   # tường Mê Cung: chắn tầm nhìn và tên bay, khác với blocks chỉ chắn đường đi
    lift: int = 24                      # camera nhắm vào chỗ cao hơn chân người chơi bao nhiêu
    stage: pygame.Rect | None = None    # sàn đấu: khán giả đứng gần thì camera ngả về đây
    fine: bool = False                  # vẽ nét 1920x1080 kèm ánh sáng 2,5D, xem sharp.py
    sharp: bool = False                 # lúc này có đang vẽ nét không (App.draw đặt): mở trang chỉnh vị trí thì vẽ như thường
    _grid: set = field(default_factory=set)

    def __post_init__(self):
        self.sharp = self.fine
        self.rebuild()

    @property
    def view(self) -> tuple[int, int]:
        """Phần bản đồ nhìn thấy trên một màn hình."""
        return round(SCREEN[0] / self.scale), round(SCREEN[1] / self.scale)

    def zoom(self, percent: int) -> float:
        """Vẽ hình cỡ này ở mấy pixel mỗi đơn vị: 1 là vẽ nhỏ rồi phóng 2x (nét tuyệt đối), còn lại vẽ thẳng ở độ phân giải màn hình."""
        return sharp.K if self.sharp else 1 if percent == 100 and self.scale == NEAR else self.scale

    def percent(self, index: int) -> int:
        """Cỡ của con quái thứ `index`; bóng giả của boss (đứng sau chỗ cuối cùng) theo cỡ của boss."""
        return self.sizes.get(min(index, len(self.homes) - 1), 100) if self.homes else self.sizes.get(index, 100)

    def rebuild(self) -> None:
        """Dựng lại lưới tìm đường sau khi có ô chắn đường đổi chỗ."""
        def cells(area) -> set:             # những ô có tâm nằm trong vùng này
            half = CELL // 2
            return {(cx, cy) for cx in range(max(0, -((half - area.left) // CELL)), min(width, -((half - area.right) // CELL)))
                    for cy in range(max(0, -((half - area.top) // CELL)), min(height, -((half - area.bottom) // CELL)))}

        width, height = self.size[0] // CELL + 1, self.size[1] // CELL + 1
        self._grid = {(cx, cy) for cx in range(width) for cy in range(height)} - cells(self.walk)
        for block in self.blocks:
            self._grid |= cells(block)

    def blocked(self, x: float, y: float) -> bool:
        return not self.walk.collidepoint(x, y) or any(b.collidepoint(x, y) for b in self.blocks)

    def sees(self, a, b) -> bool:
        """Từ a nhìn thẳng tới b có bị tường che không."""
        return not any(wall.clipline(a, b) for wall in self.walls)

    def clear(self, a, b) -> bool:
        """Đi thẳng từ a tới b có vướng gì không."""
        return not any(block.clipline(a, b) for block in self.blocks)

    def until_wall(self, x: float, y: float, aim, far: float) -> float:
        """Bay từ (x, y) theo hướng `aim` thì được bao xa trước khi đụng tường, tối đa `far`."""
        end = (x + aim[0] * far, y + aim[1] * far)
        hits = [line[0] for line in (wall.clipline((x, y), end) for wall in self.walls) if line]
        return min((math.dist((x, y), hit) for hit in hits), default=far)

    def free(self, cell) -> bool:
        return cell not in self._grid and 0 <= cell[0] <= self.size[0] // CELL and 0 <= cell[1] <= self.size[1] // CELL

    def nearest_free(self, cell):
        """Ô trống gần nhất, để click vào nhà hay xuống sông vẫn đi tới sát mép."""
        if cell not in self._grid:
            return cell
        free = ((cx, cy) for cx in range(self.size[0] // CELL + 1)
                for cy in range(self.size[1] // CELL + 1) if (cx, cy) not in self._grid)
        return min(free, key=lambda c: (c[0] - cell[0]) ** 2 + (c[1] - cell[1]) ** 2)

    def path(self, start, goal) -> list[tuple[float, float]]:
        """A* trên lưới 8px, không cắt góc vật cản."""
        first = self.nearest_free((int(start[0]) // CELL, int(start[1]) // CELL))
        last = self.nearest_free((int(goal[0]) // CELL, int(goal[1]) // CELL))
        exact = goal if not self.blocked(*goal) else (last[0] * CELL + CELL / 2, last[1] * CELL + CELL / 2)
        if first == last:
            return [exact]
        queue, came, cost = [(0.0, first)], {first: None}, {first: 0.0}
        while queue:
            _, cell = heapq.heappop(queue)
            if cell == last:
                break
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    step = (cell[0] + dx, cell[1] + dy)
                    if step == cell or step in self._grid:
                        continue
                    if dx and dy and ((cell[0] + dx, cell[1]) in self._grid
                                      or (cell[0], cell[1] + dy) in self._grid):
                        continue
                    total = cost[cell] + (1.414 if dx and dy else 1.0)
                    if total < cost.get(step, 1e9):
                        cost[step], came[step] = total, cell
                        guess = max(abs(last[0] - step[0]), abs(last[1] - step[1]))
                        heapq.heappush(queue, (total + guess, step))
        if last not in came:
            return []
        cells, cell = [], last
        while cell is not None:
            cells.append(cell)
            cell = came[cell]
        points = [(cx * CELL + CELL / 2, cy * CELL + CELL / 2) for cx, cy in reversed(cells)]
        return points[1:-1] + [exact]


# ------------------------------------------------------------ vẽ nền
def _tile(target, tile, area) -> None:
    area = pygame.Rect(area)
    target.set_clip(area)
    for x in range(area.x, area.right, tile.get_width()):
        for y in range(area.y, area.bottom, tile.get_height()):
            target.blit(tile, (x, y))
    target.set_clip(None)


def _path_blob(target, tile, shapes) -> None:
    """Lối đi đất có viền mềm, ghép từ nhiều hình elip."""
    layer = pygame.Surface(target.get_size(), pygame.SRCALPHA)
    mask = pygame.Surface(target.get_size(), pygame.SRCALPHA)
    for shape in shapes:
        pygame.draw.ellipse(target, (112, 172, 58), pygame.Rect(shape).inflate(6, 5))
        pygame.draw.ellipse(mask, (255, 255, 255, 255), shape)
    _tile(layer, tile, layer.get_rect())
    layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    target.blit(layer, (0, 0))


def ground(game_map: GameMap, assets) -> pygame.Surface:
    if game_map.paint:
        return game_map.paint(game_map, assets)
    width, height = game_map.size
    picture = pygame.Surface(game_map.size).convert()
    _tile(picture, assets.image("tiles/grass"), (0, 0, width, height))
    _tile(picture, assets.image("tiles/hedge"), (0, 0, width, 48))
    if game_map.id == "market":
        _tile(picture, assets.image("tiles/sand"), (0, game_map.horizon, width, height - game_map.horizon))
        _tile(picture, assets.image("tiles/edge_grass"), (0, game_map.horizon - 2, width, 14))
    elif game_map.id == "bamboo":
        _path_blob(picture, assets.image("tiles/path"),
                   ((13, 230, 190, 58), (150, 246, 220, 42), (318, 226, 210, 48), (470, 234, 200, 42),
                    (596, 182, 236, 132), (206, 142, 108, 46), (242, 154, 46, 112)))
        picture.fill((222, 238, 226), special_flags=pygame.BLEND_RGB_MULT)      # rừng tre râm mát
    return picture


def bank(game_map: GameMap, assets) -> pygame.Surface:
    """Bờ sông, vẽ đè lên mặt nước chuyển động."""
    strip = assets.image("tiles/edge_bank")
    picture = pygame.Surface((game_map.size[0], strip.get_height()), pygame.SRCALPHA)
    for x in range(0, game_map.size[0], strip.get_width()):
        picture.blit(strip, (x, 0))
    return picture


def overview(game_map: GameMap, assets, backdrop=None) -> pygame.Surface:
    """Toàn cảnh bản đồ ở tỷ lệ 1x, có hoặc không có tranh nền riêng."""
    base, water = ground(game_map, assets), assets.cell("tiles/water", 0, 0, 2, 1)
    picture = pygame.Surface(game_map.size).convert()
    if game_map.shore:
        picture.blit(base, (0, 0))
    for x in range(0, game_map.size[0], 32):
        for y in range(game_map.water_top % 32 - 32 if backdrop or not game_map.shore else game_map.water_top, game_map.size[1], 32):
            picture.blit(water, (x, y))
    if backdrop:
        picture.blit(pygame.transform.scale(backdrop.picture, game_map.size), (0, 0))
    elif game_map.shore:
        picture.blit(bank(game_map, assets), (0, game_map.water_top - 20))
    else:
        picture.blit(base, (0, 0))
    for rect in game_map.plots:
        picture.blit(assets.image("tiles/plot_dry"), rect)
    for prop in sorted(game_map.props, key=lambda p: (p.layer, p.y)):
        if prop.npc or not (backdrop and backdrop.full):
            picture.blit(prop.picture(assets), prop.rect(assets))
    if game_map.extra:
        game_map.extra(picture, game_map, assets)
    return picture


# ------------------------------------------------------------ đồ vật
# Chân đồ vật chắn đường: (nửa bề ngang, bề sâu) ở cỡ 100%. Không có trong bảng thì đi xuyên qua được.
FEET = {"buildings/stall_closed": (36, 32), "buildings/shop": (36, 28), "buildings/htx": (57, 32), "buildings/farmhouse": (42, 32),
        "buildings/manor": (70, 26), "buildings/hut": (54, 20), "props/coconut": (10, 9), "props/bamboo": (25, 17),
        "props/grove": (21, 14), "props/sign": (8, 9), "props/sign_orchard": (18, 11), "props/sign_dojo": (18, 10), "props/sign_farm": (10, 8),
        "props/noel_tree": (8, 7), "props/well": (19, 16), "props/scarecrow": (10, 6), "props/fence": (16, 10),
        "props/peach": (14, 12), "props/jars": (21, 18), "props/basket": (16, 12), "props/crate": (16, 18),
        "props/tangerine": (13, 9), "props/rack": (26, 12), "props/dummy": (12, 9), "props/sandbag": (19, 8),
        "props/sandbag_nau": (19, 8), "props/sandbag_trang": (19, 8), "props/sandbag_xanh": (19, 8), "props/bao_dung": (10, 8), "props/bang_vang": (40, 12),
        "props/rock": (17, 9), "props/coop": (39, 34), "buildings/shop_seed": (36, 28), "buildings/shop_clothes": (36, 28),
        "props/gieng_sap": (19, 16), "props/gieng_moi": (19, 16), "props/quyt_can": (13, 9), "props/lo_ren_hu": (46, 22), "props/lo_ren": (47, 22),
        "buildings/ghe_hang": (78, 26), "props/coc_luoi": (34, 14)}


def before_after(done: bool, before: list[Prop], after: list[Prop]) -> tuple[list[Prop], tuple]:
    """Đồ của một công trình chưa dựng (before) hoặc đã dựng (after): những món cần đặt và mã những món vắng mặt."""
    for name, group in (("truoc", before), ("sau", after)):
        for index, prop in enumerate(group):
            prop.key = prop.key or f"{name}_{index + 1}"
    shown, hidden = (after, before) if done else (before, after)
    return shown, tuple(prop.key for prop in hidden)


def footprints(props: list[Prop]) -> list[pygame.Rect]:
    """Đặt ô chắn đường dưới chân từng vật thể và NPC, to nhỏ theo cỡ của nó."""
    for prop in props:
        half, deep = (10, 8) if prop.npc else FEET.get(prop.image, (0, 0))
        if half:
            half, deep = round(half * prop.percent / 100), round(deep * prop.percent / 100)
            prop.block = pygame.Rect(prop.x - half, prop.y - deep, half * 2, deep + 1)
    return [prop.block for prop in props if prop.block]


# ------------------------------------------------------------ Bản đồ 1: Chợ Làng
def market() -> GameMap:
    props = [
        Prop("props/coconut", 83, 66), Prop("props/coconut", 186, 76), Prop("props/coconut", 340, 84),
        Prop("props/coconut", 482, 82), Prop("props/coconut", 604, 76), Prop("props/coconut", 704, 84),
        Prop("props/grass_tuft", 18, 88), Prop("props/grass_tuft", 394, 86), Prop("props/grass_tuft", 536, 88),
        Prop("props/grass_tuft", 660, 84),
        Prop("buildings/stall_closed", 84, 152, "kiosk:0", (84, 164)),
        Prop("buildings/shop", 231, 128, "shop:goods", (231, 140), "Tiệm tạp hóa"),
        Prop("buildings/stall_closed", 437, 136, "kiosk:1", (437, 148)),
        Prop("buildings/stall_closed", 586, 134, "kiosk:2", (586, 146)),
        Prop("buildings/htx", 634, 284, "htx", (654, 292), "Nhà HTX"),
        Prop("props/jars", 286, 134),
        Prop("", 646, 170, "npc:nam_no", (620, 176), data.NPCS["nam_no"].name, npc="nam_no"),
        Prop("", 436, 206, "npc:to_su", (468, 212), data.NPCS["to_su"].name, npc="to_su"),
        Prop("", 326, 222, "npc:tien_nu", (290, 228), data.NPCS["tien_nu"].name, npc="tien_nu"),
        Prop("props/bamboo", 70, 312),
        Prop("props/sign", 122, 296, "gate", (144, 294)),
        Prop("props/noel_tree", 313, 290),
        Prop("props/dock", 412, 362, "wharf", (412, 314), layer=-1),
        Prop("props/boat", 496, 338, sway=True, layer=-1), Prop("props/boat", 560, 356, sway=True, layer=-1),
        Prop("props/lotus", 150, 344, sway=True, layer=-1), Prop("props/lotus", 296, 350, sway=True, layer=-1),
        Prop("props/lotus", 684, 346, sway=True, layer=-1),
    ]
    return GameMap("market", "Chợ Làng", (720, 360), (230, 220), pygame.Rect(8, 110, 704, 207), footprints(props), props,
                   water_top=316, horizon=96)


# ------------------------------------------------------------ Bản đồ 3: Bãi Tre
def bamboo() -> GameMap:
    groves = ((70, 130), (196, 124), (340, 128), (470, 118), (600, 124), (806, 150), (190, 218), (386, 210), (500, 318),
              (262, 346), (680, 350))
    rocks = ((128, 330), (424, 156), (446, 300), (790, 338))
    props = [Prop("props/grove", x, y) for x, y in groves]
    props += [Prop("props/rock", x, y) for x, y in rocks]
    props += [
        Prop("props/sign", 52, 240, "gate", (84, 252)),
        Prop("props/coop", 730, 172),
        Prop("props/grass_tuft", 116, 192), Prop("props/grass_tuft", 540, 206), Prop("props/grass_tuft", 380, 344),
        Prop("props/lotus", 220, 404, sway=True, layer=-1), Prop("props/lotus", 470, 400, sway=True, layer=-1),
        Prop("props/boat", 672, 402, sway=True, layer=-1),
    ]
    homes = ((262, 176), (300, 280), (380, 256),                                # chuột đồng
             (196, 348), (330, 348),                                            # ốc bươu, gần mép nước
             (478, 172), (452, 250),                                            # heo rừng
             (556, 252), (596, 346), (624, 172),                                # chuột, ốc, heo biến dị, đứng xa cổng
             (728, 238))                                                        # Trộm Gà canh chuồng
    return GameMap("bamboo", "Bãi Tre", (840, 420), (109, 260), pygame.Rect(8, 110, 824, 246), footprints(props), props,
                   water_top=360, homes=homes)
