"""Hai bản đồ rộng bằng Chợ Làng: Vườn quýt Bá hộ Tèo và Bờ sông luyện võ. Cách khai báo giống maps.py."""
from __future__ import annotations

import random

import pygame

from ..core import data
from . import maps
from .maps import GameMap, Prop, before_after, footprints


# ------------------------------------------------------------ nền
def _yard(game_map: GameMap, assets, seed: int) -> pygame.Surface:
    """Hàng cây xa, dải cỏ rồi sân đất, rải sỏi và cỏ non."""
    width, height = game_map.size
    picture = pygame.Surface(game_map.size).convert()
    maps._tile(picture, assets.image("tiles/grass"), (0, 0, width, height))
    maps._tile(picture, assets.image("tiles/hedge"), (0, 0, width, 48))
    maps._tile(picture, assets.image("tiles/sand"), (0, game_map.horizon, width, height - game_map.horizon))
    maps._tile(picture, assets.image("tiles/edge_grass"), (0, game_map.horizon - 2, width, 14))
    rng = random.Random(seed)
    for _ in range(width // 30):
        x, y = rng.randrange(12, width - 12), rng.randrange(game_map.horizon + 32, game_map.water_top - 22)
        if rng.random() < 0.45:
            for dx, top in ((-3, 3), (-1, 5), (1, 4), (3, 3)):   # túm cỏ non
                pygame.draw.line(picture, (142, 176, 72), (x + dx // 2, y), (x + dx, y - top))
        else:
            for _dot in range(4):
                spot = (x + rng.randrange(-9, 9), y + rng.randrange(-4, 4))
                pygame.draw.rect(picture, (190, 160, 96), (*spot, 3, 2))
                pygame.draw.rect(picture, (244, 226, 170), (*spot, 2, 1))
    return picture


def orchard_ground(game_map: GameMap, assets) -> pygame.Surface:
    return _yard(game_map, assets, 11)


def dojo_ground(game_map: GameMap, assets) -> pygame.Surface:
    """Góc phải có bãi cỏ lấn vào sân."""
    picture = _yard(game_map, assets, 29)
    patch = ((586, 76, 230, 52), (624, 92, 180, 48), (662, 108, 130, 44))
    grass = pygame.Surface(game_map.size, pygame.SRCALPHA)
    mask = pygame.Surface(game_map.size, pygame.SRCALPHA)
    for color, grow in (((138, 98, 52), 7), ((104, 168, 54), 4)):
        for shape in patch:
            pygame.draw.ellipse(picture, color, pygame.Rect(shape).inflate(grow, grow))
    for shape in patch:
        pygame.draw.ellipse(mask, (255, 255, 255, 255), shape)
    maps._tile(grass, assets.image("tiles/grass"), grass.get_rect())
    grass.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    picture.blit(grass, (0, 0))
    return picture


# ------------------------------------------------------------ Vườn quýt Bá hộ Tèo
def orchard(built=data.PROJECTS) -> GameMap:
    done = "vuon_quyt" in built
    extra, absent = before_after(
        done,
        [Prop("props/rao_gay", x, y) for x, y in ((296, 262), (372, 268), (532, 262))] + [Prop("props/fence", x, 262) for x in (334, 564)]
        + [Prop("props/grass_tuft", x, y) for x, y in ((348, 160), (420, 152), (536, 176), (300, 226), (500, 244))],
        [Prop("props/basket", 672, 146, key="basket_1"), Prop("props/basket", 506, 196, key="basket_2"),
         Prop("props/basket", 396, 160), Prop("props/basket", 540, 170)]
        + [Prop("props/fence", x, 262) for x in (*range(290, 420, 32), *range(500, 600, 32))])
    trees = ((272, 120), (326, 88), (380, 122), (440, 86), (498, 124), (556, 88), (614, 120), (676, 88), (318, 196), (580, 206))
    props = [
        Prop("props/coconut", 16, 88), Prop("props/coconut", 206, 80),
        Prop("props/grass_tuft", 240, 86), Prop("props/grass_tuft", 180, 84),
        Prop("buildings/manor", 104, 126, label="Nhà Bá hộ"),
        Prop("props/peach", 204, 134), Prop("props/jars", 30, 142),
        Prop("", 452, 208, "npc:ba_ho", (420, 216), data.NPCS["ba_ho"].name, npc="ba_ho"),
        Prop("props/sign_orchard", 84, 296, "gate", (128, 294)),
        Prop("props/crate", 688, 306), Prop("props/crate", 652, 302),
        Prop("props/reeds", 16, 336), Prop("props/reeds", 196, 334), Prop("props/reeds", 452, 336), Prop("props/reeds", 700, 334),
        Prop("props/lotus", 320, 346, sway=True, layer=-1), Prop("props/lotus", 590, 350, sway=True, layer=-1),
    ]
    props += [Prop("props/tangerine" if done else "props/quyt_can", x, y, f"pick:{i}", (x, max(124, y + 12))) for i, (x, y) in enumerate(trees)]
    props += extra
    return GameMap("orchard", "Vườn Quýt", (720, 360), (230, 240), pygame.Rect(8, 112, 704, 202), footprints(props), props,
                   water_top=316, horizon=96, paint=orchard_ground, music="farm", absent=absent,
                   homes=((350, 272), (520, 268), (634, 256)))


# ------------------------------------------------------------ Bờ sông luyện võ
def dojo(built=data.PROJECTS) -> GameMap:
    done = "lo_ren" in built
    extra, absent = before_after(done, [Prop("props/rock", 604, 150), Prop("props/grass_tuft", 500, 146), Prop("props/grass_tuft", 590, 156)],
                                 [Prop("props/crate", 606, 152)])
    props = [
        Prop("props/coconut", 18, 84), Prop("props/coconut", 74, 76), Prop("props/coconut", 234, 82),
        Prop("props/coconut", 612, 80), Prop("props/coconut", 702, 88),
        Prop("props/grove", 164, 90), Prop("props/grove", 540, 88), Prop("props/grove", 662, 90),
        Prop("props/grass_tuft", 46, 92), Prop("props/grass_tuft", 356, 84),
        Prop("buildings/hut", 446, 122, label="Lò võ"),
        Prop("buildings/shop_clothes", 325, 121, "shop:fashion", (325, 133), "Cửa hàng quần áo"),
        Prop("", 483, 165, "npc:tu_mom", (453, 173), data.NPCS["tu_mom"].name, npc="tu_mom"),
        Prop("", 556, 298, npc="hoc_tro", drill="train:bag2"),
        Prop("props/bang_vang", 236, 166, "ranks", (236, 180), "Bảng Vàng"),
        Prop("props/lo_ren" if done else "props/lo_ren_hu", 552, 140, "forge", (552, 154), data.PROJECTS["lo_ren"].name if done else ""),
        Prop("props/sign_dojo", 80, 298, "gate", (112, 296)),
        Prop("props/pier", 470, 358, layer=-1), Prop("props/sampan", 534, 348, sway=True, layer=-1),
        Prop("props/reeds", 16, 336), Prop("props/reeds", 620, 334), Prop("props/reeds", 704, 336),
        Prop("props/lotus", 260, 346, sway=True, layer=-1), Prop("props/lotus", 662, 352, sway=True, layer=-1),
        *extra,
    ]
    # Đồ tập rải theo mép sân cho thoáng (ảnh mẫu của chủ dự án), mỗi loại một món; người tập đứng bên trái bao hoặc ngay trước tạ
    props += [Prop(f"props/{image}", x, y, f"train:{tool}", (x, y + 14) if tool.startswith("rack") else (x - 28 if "sandbag" in image else x - 36, y + 2)) for image, tool, x, y in (
        ("sandbag_nau", "bag0", 84, 206), ("sandbag_trang", "bag1", 396, 140), ("barbell_up", "rack", 440, 262), ("sandbag_xanh", "bag2", 520, 290),
        ("dummy", "dummy", 640, 210))]
    return GameMap("dojo", "Bờ Sông Luyện Võ", (720, 360), (400, 214), pygame.Rect(8, 112, 704, 202), footprints(props), props,
                   water_top=316, horizon=96, paint=dojo_ground, music="market", absent=absent)
