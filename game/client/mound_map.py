"""Gò Ma Đêm Trăng: bãi tha ma rộng dưới ánh trăng, quái từ bốn phía kéo tới. Cách khai báo giống maps.py."""
from __future__ import annotations

import math
import random

import pygame

from ..core import data
from . import maps
from .maps import GameMap, Prop

SIZE = (1280, 860)
SKY = 96                                      # chân rặng cây xa, từ đây trở xuống là bãi cỏ
GRASS = (50, 78, 84)
PATHS = (((40, 470), (300, 430), (640, 470), (960, 420), (1250, 460)), ((640, 120), (600, 300), (640, 470), (700, 640), (660, 850)))
# (ảnh, x, y, nửa bề ngang ô chắn đường, cỡ %); 0 là đi xuyên qua được
FURNITURE = (("props/mo_dat", 220, 250, 26, 100), ("props/mo_dat", 420, 660, 26, 110), ("props/mo_dat", 900, 260, 26, 105), ("props/mo_dat", 1060, 650, 26, 100),
             ("props/bia_mo", 340, 320, 12, 100), ("props/bia_mo", 150, 620, 12, 100), ("props/bia_mo", 780, 700, 12, 105), ("props/bia_mo", 1130, 330, 12, 100),
             ("props/bia_nga", 500, 230, 12, 100), ("props/bia_nga", 1000, 510, 12, 100), ("props/bia_nga", 260, 760, 12, 100), ("props/bia_nga", 830, 560, 12, 95),
             ("props/cay_kho", 110, 210, 9, 110), ("props/cay_kho", 740, 220, 9, 100), ("props/cay_kho", 1190, 560, 9, 115), ("props/cay_kho", 540, 800, 9, 105),
             ("props/den_tru", 560, 420, 8, 100), ("props/den_tru", 740, 520, 8, 100),
             ("props/dong_xuong", 380, 520, 0, 100), ("props/dong_xuong", 960, 380, 0, 100), ("props/dong_xuong", 620, 730, 0, 100), ("props/dong_xuong", 1140, 780, 0, 100),
             ("props/nam_sang", 180, 420, 0, 100), ("props/nam_sang", 1090, 210, 0, 100), ("props/nam_sang", 880, 800, 0, 100), ("props/nam_sang", 320, 600, 0, 100),
             ("props/chum_la", 700, 330, 0, 100), ("props/chum_la", 460, 360, 0, 100))


def _tone(color, amount: float) -> tuple:
    return tuple(max(0, min(255, round(value * amount))) for value in color)


def _oval(picture, color, x: float, y: float, wide: float, tall: float) -> None:
    pygame.draw.ellipse(picture, color, (x - wide / 2, y - tall / 2, wide, tall))


def _way(points):
    """Các điểm dọc theo một lối mòn uốn lượn."""
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        for step in range(26):
            k = step / 26
            soft = k * k * (3 - 2 * k)
            yield x1 + (x2 - x1) * k, y1 + (y2 - y1) * soft


def _sky(picture, rng) -> None:
    """Trời đêm, trăng rằm, dãy gò và rặng cây đen phía xa."""
    for y in range(SKY):
        k = y / SKY
        pygame.draw.line(picture, (round(20 + 34 * k), round(24 + 50 * k), round(58 + 62 * k)), (0, y), (SIZE[0], y))
    for _ in range(90):
        x, y = rng.randrange(SIZE[0]), rng.randrange(60)
        pygame.draw.rect(picture, rng.choice(((214, 226, 255), (150, 170, 220))), (x, y, 1 + (rng.random() < 0.2), 1))
    for size, color in ((46, (52, 66, 112)), (38, (76, 90, 134)), (30, (250, 240, 196)), (27, (255, 250, 222))):
        pygame.draw.circle(picture, color, (640, 40), size)
    for x, y, size in ((630, 32, 6), (650, 46, 8), (636, 54, 4), (654, 28, 4)):
        pygame.draw.circle(picture, (236, 222, 170), (x, y), size)
    for x in range(-40, SIZE[0] + 60, 74):
        _oval(picture, (30, 42, 72), x + rng.randrange(-20, 20), SKY - 2, rng.randrange(110, 190), rng.randrange(36, 66))
    for x in range(-10, SIZE[0] + 20, 17):                # rặng cây
        wide, tall = rng.randrange(24, 42), rng.randrange(20, 46)
        _oval(picture, (18, 30, 48), x, SKY - tall / 3, wide, tall)
        if rng.random() < 0.18:                           # cành khô chĩa lên trời
            for dx, dy in ((-9, -30), (2, -40), (10, -28)):
                pygame.draw.line(picture, (18, 30, 48), (x, SKY - 10), (x + dx, SKY - 14 + dy), 2)
    picture.fill((18, 30, 48), (0, SKY - 8, SIZE[0], 10))


def _field(picture, rng) -> None:
    picture.fill(GRASS, (0, SKY, *SIZE))
    for _ in range(1500):                                 # cỏ loang lổ
        wide = rng.randrange(20, 80)
        _oval(picture, _tone(GRASS, rng.uniform(0.9, 1.09)), rng.randrange(SIZE[0]), rng.randrange(SKY, SIZE[1]), wide, wide * 0.42)
    for points in PATHS:                                  # lối mòn
        spots = [(x + rng.uniform(-3, 3), y + rng.uniform(-3, 3), rng.uniform(0.9, 1.1)) for x, y in _way(points)]
        for color, grow in (((40, 58, 68), 1.14), ((78, 82, 94), 1.0), ((90, 93, 104), 0.7)):
            for x, y, size in spots:
                _oval(picture, color, x, y, 66 * size * grow, 32 * size * grow)
    for _ in range(420):                                  # sỏi trên lối mòn
        x, y = rng.choice([spot for points in PATHS for spot in _way(points)])
        x, y = x + rng.uniform(-22, 22), y + rng.uniform(-9, 9)
        pygame.draw.rect(picture, (58, 62, 76), (x, y + 1, 3, 2))
        pygame.draw.rect(picture, (122, 126, 140), (x, y, 2, 1))
    for _ in range(1700):                                 # ngọn cỏ
        x, y, tone = rng.randrange(SIZE[0]), rng.randrange(SKY + 6, SIZE[1]), rng.choice((0.76, 0.84, 1.2, 1.34))
        for dx, high in ((-2, 4), (0, 6), (2, 4)):
            pygame.draw.line(picture, _tone(GRASS, tone), (x, y), (x + dx, y - high))
    for x, y in ((470, 560), (860, 340), (240, 560), (1080, 460)):      # vũng nước soi trăng
        _oval(picture, (34, 54, 74), x, y, 96, 34)
        _oval(picture, (62, 92, 124), x, y + 1, 88, 28)
        _oval(picture, (92, 126, 158), x - 8, y - 3, 52, 11)
        _oval(picture, (236, 232, 200), x + 16, y + 3, 16, 6)


def _edge(picture, rng) -> None:
    """Bụi rậm đen bao quanh ba phía để biết hết đường."""
    spots = [(rng.uniform(-10, 14), y) for y in range(SKY, SIZE[1], 16)] + [(SIZE[0] + rng.uniform(-14, 10), y) for y in range(SKY, SIZE[1], 16)]
    spots += [(x, SIZE[1] + rng.uniform(-4, 12)) for x in range(0, SIZE[0], 18)]
    for tone, grow in (((20, 34, 50), 1.0), ((28, 48, 62), 0.62)):
        for x, y in spots:
            _oval(picture, tone, x, y - (1 - grow) * 14, 44 * grow, 34 * grow)


def _light(picture) -> None:
    """Quanh gò tối dần ra mép, giữa bãi và hai ngọn đèn sáng hơn."""
    small = pygame.Surface((SIZE[0] // 20, SIZE[1] // 20))
    lamps = [(x, y - 30) for image, x, y, *_rest in FURNITURE if image == "props/den_tru"]
    for cx in range(small.get_width()):
        for cy in range(small.get_height()):
            x, y = cx * 20 + 10, cy * 20 + 10
            dim = 1.0 - 0.34 * min(1.0, math.hypot((x - 640) / 700, (y - 440) / 480) ** 2)
            warm = max(0.0, 1 - min(math.hypot(x - lx, (y - ly) * 1.4) for lx, ly in lamps) / 130)
            small.set_at((cx, cy), (min(255, round(222 * dim + 70 * warm)), min(255, round(226 * dim + 34 * warm)), round(250 * dim)))
    picture.blit(pygame.transform.smoothscale(small, SIZE), (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def ground(_game_map: GameMap, _assets) -> pygame.Surface:
    rng, picture = random.Random(data.MOUND_MAP), pygame.Surface(SIZE).convert()
    _field(picture, rng)
    _edge(picture, rng)
    _light(picture)
    _sky(picture, rng)
    return picture


def mound() -> GameMap:
    props = [Prop("props/sign", 690, 446, "gate", (690, 462))]
    props[0].block = pygame.Rect(682, 437, 16, 9)
    for image, x, y, half, percent in FURNITURE:
        props.append(Prop(image, x, y, layer=0 if half else -1, percent=percent))
        if half:
            props[-1].block = pygame.Rect(x - half, y - 9, half * 2, 10)
    return GameMap(data.MOUND_MAP, data.MOUND_NAME, SIZE, (640, 480), pygame.Rect(24, 118, SIZE[0] - 48, SIZE[1] - 142),
                   [prop.block for prop in props if prop.block], props, water_top=SIZE[1] + 40, paint=ground, music="tower", scale=maps.FAR)