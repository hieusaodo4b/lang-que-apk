"""Bản đồ Nông Trại: nhà gỗ, ruộng liền khối, lối đất uốn quanh ốc đảo có giếng, ao sen, rồi tới ba chuồng trại ở phía đông. Khai báo giống maps.py."""
from __future__ import annotations

import random

import pygame

from ..core import data
from . import barn, maps
from .maps import GameMap, Prop, before_after, footprints

COLUMNS, CELL_W, CELL_H = 5, 40, 32
FIELD = pygame.Rect(290, 158, COLUMNS * CELL_W, 4 * CELL_H)            # 5x4 ô: 18 ô trồng, 2 ô cuối là chỗ bù nhìn
WIDTH = 1272
PENS = {"ga": pygame.Rect(768, 106, 160, 214), "heo": pygame.Rect(932, 106, 160, 214), "bo": pygame.Rect(1096, 106, 160, 214)}      # ba chuồng ở phía đông
# Ao sen: (y, mép trái, mép phải), nối các hàng lại thành hình; trên là lạch nhỏ, dưới tràn ra bờ nam.
POND = ((298, 562, 584), (314, 556, 594), (330, 520, 640), (346, 470, 690), (362, 442, 722), (380, 432, 736), (400, 428, 742))
PATH = ((532, -30, 84, 110), (520, 36, 104, 92), (498, 98, 148, 88), (472, 138, 200, 128), (488, 204, 176, 104), (404, 288, 158, 62), (300, 316, 180, 56),
        (180, 330, 190, 50), (40, 322, 190, 60), (18, 300, 110, 74), (604, 264, 76, 66),
        (640, 284, 150, 52), (744, 322, 270, 48), (920, 324, 330, 46))
ISLAND = (516, 160, 112, 74)
HEDGES = ((-14, 176, 62, 104), (684, 176, 60, 104))                    # hai rặng cây rậm, rặng bên phải ngăn ruộng với chuồng trại
FLOWERS = ((150, 88), (146, 172), (112, 212), (250, 312), (352, 132), (486, 74), (636, 72), (532, 170), (612, 170), (96, 292), (668, 156),
           (398, 306), (690, 306), (64, 160), (756, 150), (756, 226), (1262, 190), (820, 386), (1012, 388), (1180, 384))
PEBBLES = ((372, 104), (150, 248), (92, 238), (214, 306), (330, 306), (536, 214), (606, 212), (676, 118), (196, 228), (440, 120),
           (54, 292), (890, 382), (1090, 386), (760, 292), (1240, 376))


def _edges(y: float) -> tuple[float, float] | None:
    """Mép trái, mép phải của ao ở hàng y."""
    for (top, left, right), (low, left2, right2) in zip(POND, POND[1:]):
        if top <= y <= low:
            part = (y - top) / (low - top)
            return left + (left2 - left) * part, right + (right2 - right) * part
    return None


def _pond_blocks() -> list[pygame.Rect]:
    blocks = []
    for y in range(POND[0][0] - 2, POND[-1][0], 8):
        left, right = _edges(min(POND[-1][0], max(POND[0][0], y + 4)))
        blocks.append(pygame.Rect(round(left) - 6, y, round(right - left) + 12, 8))
    return blocks


# ------------------------------------------------------------ nền
def _spread(mask: pygame.mask.Mask, size: int) -> pygame.mask.Mask:
    """Nở hình ra mọi phía."""
    out = pygame.mask.Mask(mask.get_size())
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)):
        out.draw(mask, (round(dx * size), round(dy * size)))
    return out


def _paint(picture, mask, color) -> None:
    picture.blit(mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0)), (0, 0))


def _fill(picture, mask, tile) -> None:
    layer = pygame.Surface(picture.get_size(), pygame.SRCALPHA)
    maps._tile(layer, tile, layer.get_rect())
    picture.blit(mask.to_surface(setsurface=layer, unsetcolor=(0, 0, 0, 0)), (0, 0))


def _tufts(picture, mask, rng, colors, step: int = 4, tall: int = 5) -> None:
    """Cỏ lởm chởm mọc dọc theo mép hình."""
    for part in mask.connected_components(60):
        for x, y in part.outline(step):
            for dx in (-2, 0, 2):
                pygame.draw.line(picture, rng.choice(colors), (x + dx, y + 2), (x + dx + rng.choice((-1, 0, 1)), y - rng.randrange(1, tall)))


def _ovals(size, shapes) -> pygame.mask.Mask:
    layer = pygame.Surface(size, pygame.SRCALPHA)
    for shape in shapes:
        pygame.draw.ellipse(layer, (255, 255, 255), shape)
    return pygame.mask.from_surface(layer)


def farm_ground(game_map: GameMap, assets) -> pygame.Surface:
    """Cỏ non, rặng cây, lối đất và ao; mặt ao để trong suốt cho thấy nước chảy bên dưới."""
    size, rng = game_map.size, random.Random(17)
    width, height = size
    picture = pygame.Surface(size, pygame.SRCALPHA)
    maps._tile(picture, assets.image("tiles/grass"), (0, 0, width, height))
    bright = _ovals(size, ((70, 66, 210, 120), (300, 60, 180, 90), (110, 230, 170, 90), (640, 70, 90, 100), (760, 352, 220, 60), (1010, 356, 230, 60)))
    _paint(picture, bright, (178, 226, 82))                           # những khoảng cỏ sáng màu
    _tufts(picture, bright, rng, ((178, 226, 82), (150, 206, 68)), 3, 7)
    for _ in range(width * 5 // 24):                                  # búi cỏ rải rác
        x, y = rng.randrange(6, width - 6), rng.randrange(64, height - 8)
        for dx, tall in ((-2, 3), (0, 5), (2, 3)):
            pygame.draw.line(picture, (126, 190, 58), (x + dx, y), (x + dx * 2, y - tall))
    maps._tile(picture, assets.image("tiles/hedge"), (0, 0, width, 48))
    leaf, shade = ((58, 138, 40), (44, 116, 34), (84, 164, 50)), pygame.Surface(size, pygame.SRCALPHA)
    for box in HEDGES:
        pygame.draw.rect(shade, (255, 255, 255), box, border_radius=12)
    bush = pygame.mask.from_surface(shade)
    _paint(picture, _spread(bush, 4), (118, 182, 56))
    _paint(picture, bush, (42, 112, 34))
    for box in HEDGES:
        for _ in range(170):
            x, y = rng.randrange(max(0, box[0]), min(width, box[0] + box[2])), rng.randrange(box[1] + 4, box[1] + box[3] - 2)
            pygame.draw.line(picture, rng.choice(leaf), (x, y), (x + rng.randrange(1, 4), y + rng.choice((-1, 0, 1))))
    _tufts(picture, bush, rng, leaf, 3, 7)

    path = _ovals(size, PATH)
    path.erase(_ovals(size, (ISLAND, (ISLAND[0] + 34, ISLAND[1] + 40, 46, 46))), (0, 0))      # ốc đảo có mũi đất phía dưới
    _paint(picture, _spread(path, 5), (110, 170, 52))
    _paint(picture, _spread(path, 3), (138, 96, 52))
    _fill(picture, path, assets.image("tiles/path"))
    inner = path.copy()
    inner.invert()
    rim = _spread(inner, 3)
    rim = rim.overlap_mask(path, (0, 0))
    _paint(picture, rim, (186, 146, 86))                              # mép lối đi sẫm hơn lòng đường
    _tufts(picture, _spread(path, 4), rng, ((126, 190, 58), (156, 212, 72), (104, 164, 48)), 4, 6)

    pond = pygame.Surface(size, pygame.SRCALPHA)
    outline = [(left, y) for y, left, _ in POND] + [(right, y) for y, _, right in reversed(POND)]
    pygame.draw.polygon(pond, (255, 255, 255), outline)
    for (y, left, right) in POND:                                     # bờ ao lượn tròn
        pygame.draw.circle(pond, (255, 255, 255), (left + 2, y), 7)
        if right < width:
            pygame.draw.circle(pond, (255, 255, 255), (right - 2, y), 7)
    water = pygame.mask.from_surface(pond)
    for grow, color in ((9, (110, 170, 52)), (7, (138, 96, 52)), (5, (214, 168, 104)), (2, (120, 78, 44))):
        _paint(picture, _spread(water, grow), color)
    picture.blit(water.to_surface(setcolor=(0, 0, 0, 0), unsetcolor=(255, 255, 255, 255)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

    border = pygame.Surface(size, pygame.SRCALPHA)                    # bờ cỏ quanh ruộng
    pygame.draw.rect(border, (255, 255, 255), FIELD.inflate(10, 10), border_radius=7)
    grass = pygame.mask.from_surface(border)
    _paint(picture, grass, (104, 160, 44))
    _tufts(picture, grass, rng, ((104, 160, 44), (84, 140, 38), (142, 196, 58)), 3, 6)
    for index in range(len(game_map.plots), COLUMNS * 4):
        picture.blit(assets.image("tiles/plot_locked"), (FIELD.x + index % COLUMNS * CELL_W, FIELD.y + index // COLUMNS * CELL_H))
    for key, spots in (("tiles/hoa_do", FLOWERS), ("tiles/da_lat", PEBBLES)):
        stamp = assets.image(key)
        for x, y in spots:
            picture.blit(stamp, stamp.get_rect(center=(x, y)))
    return picture


# ------------------------------------------------------------ Nông Trại
def farm(built=data.PROJECTS) -> GameMap:
    """`built`: các công trình đã dựng lại, xem data.PROJECTS."""
    done = "gieng" in built
    extra, absent = before_after(done, [Prop("props/grass_tuft", 548, 210), Prop("props/grass_tuft", 598, 212), Prop("props/rock", 606, 196)],
                                 [Prop("props/mang_nuoc", 524, 206), Prop("props/vung_nuoc", 484, 200)])
    plots = [pygame.Rect(FIELD.x + index % COLUMNS * CELL_W, FIELD.y + index // COLUMNS * CELL_H, CELL_W, CELL_H)
             for index in range(data.MAX_PLOTS)]
    props = [
        Prop("props/coconut", 44, 122), Prop("props/coconut", 676, 98), Prop("props/coconut", 512, 312),
        Prop("props/grass_tuft", 104, 100), Prop("props/grass_tuft", 412, 98), Prop("props/grass_tuft", 460, 88),
        Prop("buildings/farmhouse", 226, 180, "house", (212, 192), "Nhà của bạn"),
        Prop("buildings/shop_seed", 632, 150, "shop:seed", (632, 162), "Tiệm hạt giống"),
        Prop("props/gieng_moi" if done else "props/gieng_sap", 572, 206, "well", (572, 246)),
        Prop("props/scarecrow", FIELD.right - CELL_W, FIELD.bottom - 5, "scarecrow", (FIELD.right - CELL_W, FIELD.bottom + 8)),
        Prop("props/sign_farm", 262, 300),
        Prop("props/sign", 74, 320, "gate", (104, 332)),
        Prop("props/lotus", 504, 366, sway=True, layer=-1), Prop("props/lotus", 588, 350, sway=True, layer=-1),
        Prop("props/lotus", 650, 380, sway=True, layer=-1), Prop("props/lotus", 556, 392, sway=True, layer=-1),
        Prop("props/lotus", 690, 396, sway=True, layer=-1),
        Prop("props/coconut", 752, 116), Prop("props/basket", 776, 350), Prop("props/jars", 1248, 350),
        *extra,
    ]
    hedges = [pygame.Rect(box).inflate(-4, -4) for box in HEDGES]
    boxes = list(PENS.values())
    fold = boxes[0].unionall(boxes[1:])                               # đứng ngoài chăm, không đi vào chuồng
    return GameMap("farm", "Nông Trại", (WIDTH, 400), (150, 346), pygame.Rect(8, 108, WIDTH - 16, 284), footprints(props) + _pond_blocks() + hedges + [fold],
                   props, plots, water_top=300, paint=farm_ground, shore=False, pens=dict(PENS), extra=barn.draw_still, absent=absent)
