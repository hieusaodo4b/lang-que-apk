"""12 tầng Mê Cung, phòng Kho báu và mê cung bí ẩn (sinh ngẫu nhiên). Cách khai báo giống maps.py.

Tường, chỗ quái đứng, đồ trang trí nằm ở core/labyrinth.py vì bộ luật cũng cần; ở đây chỉ lo phần nhìn thấy.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, replace
from functools import partial

import pygame

from ..core import data, labyrinth
from ..core.labyrinth import DEEP, PLANS, THICK, TOP, WIDE      # noqa: F401
from . import maps
from .maps import GameMap, Prop


@dataclass(frozen=True)
class Zone:
    """Vẻ ngoài của một khu ba tầng."""
    floor: tuple                              # màu nền
    wall: tuple | None                        # nhuộm gạch: (nhân, cộng thêm); None là hàng rào cây
    shade: tuple                              # nhân lên cả nền, trắng là không tối


ZONES = (
    Zone((36, 128, 60), None, (150, 170, 190)),
    Zone((92, 84, 88), ((165, 140, 125), (0, 0, 0)), (215, 205, 222)),
    Zone((204, 172, 112), ((255, 225, 160), (20, 10, 0)), (235, 214, 200)),
    Zone((176, 208, 232), ((190, 225, 255), (30, 40, 40)), (235, 240, 255)),
)


def _tone(color, amount: float) -> tuple:
    return tuple(max(0, min(255, round(value * amount))) for value in color)


def _tint(picture, times, plus=(0, 0, 0)) -> pygame.Surface:
    picture = picture.copy()
    picture.fill(times, special_flags=pygame.BLEND_RGB_MULT)
    picture.fill(plus, special_flags=pygame.BLEND_RGB_ADD)
    return picture


# ------------------------------------------------------------ đọc bản vẽ
def cell(column: int, row: int) -> pygame.Rect:
    """Lòng của một ô, chưa tính tường."""
    return pygame.Rect(labyrinth.cell(column, row))


def read(plan: str) -> tuple[tuple, list, dict]:
    """(cỡ bản đồ, các khúc tường, chữ -> những ô có chữ đó)."""
    size, walls, marks = labyrinth.read(plan)
    return size, [pygame.Rect(wall) for wall in walls], marks


# ------------------------------------------------------------ vẽ nền
def _floor(picture, zone: Zone, assets, rng) -> None:
    width, height = picture.get_size()
    if zone.wall is None:
        tiles = [assets.image(f"tiles/{name}") for name in ("me_co", "me_co", "me_co_hoa", "me_co", "me_co_hoa")]
        for y in range(0, height, 32):
            for x in range(0, width, 32):
                picture.blit(rng.choice(tiles), (x, y))
        return
    picture.fill(zone.floor)
    for _ in range(width * height // 5200):               # loang lổ cho nền khỏi phẳng lì
        wide = rng.randrange(22, 60)
        pygame.draw.ellipse(picture, _tone(zone.floor, rng.uniform(0.94, 1.05)), (rng.randrange(-20, width), rng.randrange(TOP, height), wide, wide * 0.36))
    stone = _tint(assets.image("tiles/da_lat"), _tone(zone.floor, 1.1))
    for _ in range(width * height // 5000):
        picture.blit(stone, (rng.randrange(-10, width), rng.randrange(TOP, height)))


def _walls(picture, walls, zone: Zone, assets) -> None:
    if zone.wall is None:
        brick = assets.image("tiles/me_hang_rao")
        foot, edge = (16, 40, 22), (104, 150, 52)
    else:
        brick = _tint(assets.image("tiles/me_gach"), *zone.wall)
        foot, edge = _tone(brick.get_at((8, 4))[:3], 0.4), (240, 240, 240)
    for wall in walls:                                    # chân tường tối vẽ trước để khúc nằm dưới che lên
        pygame.draw.rect(picture, foot, (wall.x, wall.bottom, wall.w, 5))
    for wall in walls:
        picture.set_clip(wall)
        for x in range(wall.x - wall.x % brick.get_width(), wall.right, brick.get_width()):
            for y in range(wall.y - (wall.y - TOP) % THICK if zone.wall is None else wall.y - wall.y % 32, wall.bottom, brick.get_height()):
                picture.blit(brick, (x, y))
        picture.set_clip(None)
    for wall in walls:                                    # mép sáng phía trên, trừ chỗ tường khác nối vào
        above = [other for other in walls if other is not wall and other.y < wall.y <= other.bottom]
        for x in range(wall.x, wall.right):
            if not any(other.x <= x < other.right for other in above):
                picture.set_at((x, wall.y), edge)
    pygame.draw.line(picture, edge, (0, 0), (picture.get_width(), 0))


def ground(game_map: GameMap, assets, zone: Zone | None = None) -> pygame.Surface:
    room = game_map.id == data.MAZE_ROOM
    zone, rng = zone or (ZONES[2] if room else ZONES[data.MAZE_MAPS.index(game_map.id) // 3]), random.Random(game_map.id)
    picture = pygame.Surface(game_map.size).convert()
    _floor(picture, zone, assets, rng)
    if room:
        _carpet(picture)
    _walls(picture, game_map.walls, zone, assets)
    if zone.wall is None:                                 # rặng tre cao phía sau hàng rào trên cùng
        bamboo = _tint(pygame.transform.scale_by(assets.image("props/tre_ma"), 0.55), (150, 175, 175))
        for x in range(8, game_map.size[0], 22):
            picture.blit(bamboo, (x - bamboo.get_width() // 2, TOP + 6 - bamboo.get_height() - rng.randrange(6)))
    if room:
        _hoard(picture, rng)
    picture.fill(zone.shade if not room else (255, 244, 226), special_flags=pygame.BLEND_RGB_MULT)
    return picture


# ------------------------------------------------------------ phòng Kho báu
ROOM = (520, 288)
GOLD = ((150, 92, 24), (240, 182, 52), (255, 236, 140))


def _carpet(picture) -> None:
    area = pygame.Rect(96, 178, ROOM[0] - 150, 44)
    for color, less in (((92, 22, 28), 0), ((168, 40, 44), 4), ((236, 178, 62), 10), ((150, 32, 38), 12)):
        pygame.draw.rect(picture, color, area.inflate(-less, -less))


def _hoard(picture, rng) -> None:
    """Những đống tiền vàng, đá quý hai bên rương."""
    for x, y, half in ((112, 92, 40), (212, 82, 30), (312, 92, 30), (468, 116, 26), (452, 250, 34), (330, 254, 26), (74, 250, 30)):
        for i in range(half * 4):
            far = rng.uniform(-1, 1)
            px, py = x + far * half, y - rng.uniform(0, 1) * (1 - abs(far)) * half * 0.6
            pygame.draw.ellipse(picture, GOLD[0], (px - 3, py - 1, 7, 5))
            pygame.draw.ellipse(picture, GOLD[1], (px - 3, py - 2, 7, 4))
            pygame.draw.line(picture, GOLD[2], (px - 1, py - 1), (px + 1, py - 1))
        for _ in range(half // 7):
            px, py, color = x + rng.uniform(-0.7, 0.7) * half, y - rng.uniform(0, 0.3) * half, rng.choice(((220, 50, 70), (60, 150, 240), (70, 200, 120), (180, 90, 230)))
            pygame.draw.polygon(picture, _tone(color, 0.5), ((px - 5, py), (px, py - 6), (px + 5, py), (px, py + 5)))
            pygame.draw.polygon(picture, color, ((px - 4, py), (px, py - 5), (px + 4, py), (px, py + 4)))
            pygame.draw.line(picture, (255, 255, 255), (px - 2, py - 1), (px, py - 3))


def treasury() -> GameMap:
    """Phòng Kho báu sau cổng đúng của tầng cuối."""
    walls = [pygame.Rect(0, 0, ROOM[0], TOP), pygame.Rect(0, ROOM[1] - THICK, ROOM[0], THICK),
             pygame.Rect(0, 0, THICK, ROOM[1]), pygame.Rect(ROOM[0] - THICK, 0, THICK, ROOM[1])]
    props = [Prop("props/sign", 48, 168, "gate", (72, 174)), Prop("props/ruong_kho", 400, 206, "hoard", (346, 208), "Kho báu", percent=220),
             Prop("props/den_tru", 160, 112), Prop("props/den_tru", 356, 104), Prop("props/den_tru", 444, 104), Prop("props/thap_da", 258, 116)]
    props[0].block, props[1].block = pygame.Rect(40, 159, 16, 9), pygame.Rect(370, 186, 60, 21)
    _feet(props)
    return GameMap(data.MAZE_ROOM, "Kho báu", ROOM, (110, 200), pygame.Rect(THICK + 6, TOP + 62, ROOM[0] - THICK * 2 - 12, ROOM[1] - TOP - THICK - 64),
                   [prop.block for prop in props if prop.block], props, water_top=ROOM[1] + 40, paint=ground, music="maze", scale=maps.NEAR, walls=tuple(walls))


# ------------------------------------------------------------ dựng bản đồ
def _feet(props) -> None:
    for prop in props:
        block = labyrinth.foot(prop.image.rpartition("/")[2], prop.x, prop.y)
        if block and prop.block is None:
            prop.block = pygame.Rect(block)


def _build(plan: labyrinth.Plan, props: list, **more) -> GameMap:
    """`props`: những món riêng của mê cung này; đồ trang trí, tường và chỗ quái đứng lấy từ `plan`."""
    props += [Prop(f"props/{name}", x, y, layer=0 if solid else -1) for name, x, y, solid in plan.decor]
    _feet(props)
    return GameMap(size=plan.size, spawn=plan.spawn, walk=pygame.Rect(plan.walk), blocks=[pygame.Rect(block) for block in plan.blocks], props=props,
                   water_top=plan.size[1] + 40, homes=plan.homes, music="maze", scale=maps.NEAR, walls=tuple(pygame.Rect(wall) for wall in plan.walls), **more)


def floor_map(number: int) -> GameMap:
    """Bản đồ của tầng `number` (1 tới 12)."""
    spot, plan = data.MAZE[number - 1], labyrinth.floor(number)
    x, y, stand = plan.door
    props = [Prop("props/sign", x, y, "gate", stand)]
    props[0].block = pygame.Rect(x - 8, y - 9, 16, 9)
    props += [Prop("props/cong_xanh", x, y, f"maze:{gate}", stand, percent=50) for gate, (x, y, stand) in enumerate(plan.gates)]
    return _build(plan, props, id=spot.map, name=f"Tầng {number}: {spot.name}", paint=ground)


# ------------------------------------------------------------ mê cung bí ẩn
VEIL = (206, 186, 236)                        # nhuộm tím để biết đang ở chỗ lạ


def nook(game_map: GameMap, roll: float) -> tuple[int, int]:
    """Chỗ giấu lối ẩn của một tầng, `roll` từ 0 tới 1 do GameEngine rút."""
    busy = [prop.stand if prop.action else (prop.x, prop.y) for prop in game_map.props if prop.action != "nook"] + list(game_map.homes)
    return labyrinth.nook(game_map.size, game_map.spawn, game_map.blocked, busy, roll)


def secret_map(kind_id: str, seed: int, floor: int) -> GameMap:
    """Bản đồ mê cung bí ẩn: cùng loại, cùng hạt giống, cùng tầng thì luôn ra một bản đồ."""
    zone, plan = ZONES[(floor - 1) // 3], labyrinth.secret(kind_id, seed, floor)
    zone = replace(zone, shade=tuple(one * two // 255 for one, two in zip(zone.shade, VEIL)))
    x, y, stand = plan.door
    props = [Prop("props/cong_bian", x, y, "leave", stand, percent=50)]
    for index, (x, y, stand) in enumerate(plan.chests):
        props.append(Prop("props/ruong_kho", x, y, f"secret:{index}", stand, percent=110))
        props[-1].block = pygame.Rect(x - 16, y - 10, 32, 11)
    return _build(plan, props, id=data.SECRET_MAP, name=data.SECRETS[kind_id].name, paint=partial(ground, zone=zone))


def floors() -> dict:
    return {**{spot.map: floor_map(number) for number, spot in enumerate(data.MAZE, 1)}, data.MAZE_ROOM: treasury()}
