"""Hang Chằn Tinh: hang đá phủ băng, một mình boss đứng cuối hang. Cách khai báo giống maps.py."""
from __future__ import annotations

import random

import pygame

from ..art import world
from ..core import data
from . import maps
from .maps import GameMap, Prop

SIZE = (700, 320)
WALL = 104                                    # chân vách đá, từ đây trở xuống là nền hang
HOME = (500, 214)                             # chỗ Chằn Tinh đứng
ROCK, FLOOR = (52, 58, 84), (92, 102, 126)
SHADE = (150, 160, 200)                       # nhân lên cả nền cho hang tối
TORCHES = ((196, 118), (404, 116), (626, 122))
CRYSTALS = ((300, 126), (560, 118), (668, 258), (212, 286), (372, 292))
FURNITURE = (("props/duoc", 196, 118, 9), ("props/duoc", 404, 116, 9), ("props/duoc", 626, 122, 9),
             ("props/bang_to", 300, 124, 20), ("props/bang_to", 560, 118, 20), ("props/bang_nho", 668, 256, 11), ("props/bang_nho", 212, 288, 11),
             ("props/mang_da", 130, 126, 17), ("props/mang_da", 662, 150, 17), ("props/mang_da", 372, 300, 17), ("props/mang_da", 34, 306, 17),
             ("props/nam_sang", 250, 118, 0), ("props/nam_sang", 478, 114, 0), ("props/nam_sang", 566, 300, 0), ("props/nam_sang", 104, 296, 0))


def _tone(color, amount: float) -> tuple:
    return tuple(max(0, min(255, round(value * amount))) for value in color)


def _wall(picture, rng) -> None:
    """Vách đá xếp lớp, nhũ đá rủ xuống, một thác nước đóng băng sau lưng boss và cửa hang sáng bên trái."""
    picture.fill(_tone(ROCK, 0.6), (0, 0, SIZE[0], WALL))
    for row, y in enumerate(range(6, WALL + 8, 17)):
        for x in range(-(row % 2 * 22), SIZE[0] + 30, 44):
            wide, tall = rng.randrange(46, 62), rng.randrange(24, 32)
            spot = pygame.Rect(x + rng.randrange(-5, 6), y - tall // 2, wide, tall)
            tone = rng.uniform(0.82, 1.08)
            pygame.draw.ellipse(picture, _tone(ROCK, 0.5), spot.move(1, 2))
            pygame.draw.ellipse(picture, _tone(ROCK, tone), spot)
            pygame.draw.ellipse(picture, _tone(ROCK, tone * 1.24), (spot.x + 7, spot.y + 3, wide // 2, tall // 3))
    for low, tone in ((0.62, 0.8), (1.0, 1.0)):           # thác băng: hai lớp cột băng to nhỏ xen nhau, lớp sau tối và ngắn hơn
        x = 446 if low < 1 else 440
        while x < 556:
            half = rng.randrange(4, 9)
            middle = 1 - abs(x - 500) / 78                # giữa thác dài nhất
            long = (34 + 66 * middle) * low * rng.uniform(0.86, 1.05)
            body = ((x - half, 0), (x + half, 0), (x + half - 1, long * 0.6), (x, long), (x - half + 1, long * 0.6))
            pygame.draw.polygon(picture, _tone((96, 164, 210), tone), body)
            pygame.draw.polygon(picture, _tone((160, 216, 242), tone), ((x - half + 1, 0), (x + half // 3, 0), (x, long * 0.82), (x - half + 2, long * 0.58)))
            pygame.draw.line(picture, _tone((226, 246, 254), tone), (x - half + 2, 2), (x - half + 3, long * 0.52))
            x += half + rng.randrange(3, 7)
    for x in range(452, 552, 11):                         # tảng băng dưới chân thác
        wide = rng.randrange(16, 26)
        pygame.draw.ellipse(picture, (96, 160, 206), (x - wide // 2, WALL - 15, wide, 17))
        pygame.draw.ellipse(picture, (176, 224, 244), (x - wide // 2 + 2, WALL - 14, wide - 7, 9))
    for x in range(8, SIZE[0], 26):                       # nhũ đá
        half, long = rng.randrange(6, 11), rng.randrange(16, 40)
        if 40 < x < 92:
            continue
        pygame.draw.polygon(picture, _tone(ROCK, 0.42), ((x - half - 1, 0), (x + half + 1, 0), (x + 1, long + 2)))
        pygame.draw.polygon(picture, _tone(ROCK, 0.86), ((x - half, 0), (x + half, 0), (x, long)))
        pygame.draw.polygon(picture, _tone(ROCK, 1.3), ((x - half + 1, 0), (x - half + 4, 0), (x - 1, long - 4)))
    pygame.draw.rect(picture, _tone(ROCK, 0.4), (0, WALL - 4, SIZE[0], 6))


def _floor(picture, rng) -> None:
    picture.fill(FLOOR, (0, WALL, *SIZE))
    for _ in range(420):                                  # đá mòn loang lổ
        x, y, wide = rng.randrange(-20, SIZE[0]), rng.randrange(WALL, SIZE[1]), rng.randrange(16, 54)
        pygame.draw.ellipse(picture, _tone(FLOOR, rng.uniform(0.9, 1.08)), (x, y, wide, wide * 0.36))
    for x, y, wide, tall in ((330, 176, 96, 26), (560, 252, 116, 30), (150, 236, 74, 20), (440, 276, 66, 16)):      # vũng băng
        pygame.draw.ellipse(picture, (84, 132, 176), (x - 1, y - 1, wide + 2, tall + 3))
        pygame.draw.ellipse(picture, (142, 196, 226), (x, y, wide, tall))
        pygame.draw.ellipse(picture, (176, 220, 240), (x + 6, y + 3, wide - 22, tall // 2))
        for i in range(3):
            pygame.draw.line(picture, (232, 250, 255), (x + 18 + i * 14, y + tall - 6), (x + 28 + i * 14, y + 5))
    for _ in range(26):                                   # vết nứt và sỏi
        x, y = rng.randrange(20, SIZE[0] - 30), rng.randrange(WALL + 14, SIZE[1] - 14)
        pygame.draw.lines(picture, _tone(FLOOR, 0.7), False, ((x, y), (x + 7, y + 3), (x + 12, y + 1), (x + 19, y + 6)))
    for _ in range(90):
        x, y = rng.randrange(8, SIZE[0] - 8), rng.randrange(WALL + 8, SIZE[1] - 6)
        pygame.draw.rect(picture, _tone(FLOOR, 0.66), (x, y + 1, 4, 2))
        pygame.draw.rect(picture, _tone(FLOOR, 1.28), (x, y, 3, 2))


def _light(picture) -> None:
    """Cả hang tối xanh; đuốc sáng vàng, băng sáng lam, cửa hang có nắng hắt vào."""
    layer = pygame.Surface(SIZE)
    layer.fill(SHADE)
    spots = [(spot, 15, 8, (255, 226, 176)) for spot in TORCHES] + [(spot, 9, 5, (190, 236, 255)) for spot in CRYSTALS]
    for step in range(14, 0, -1):                         # từ ngoài vào trong
        glow = pygame.Surface(SIZE)
        for (x, y), wide, tall, warm in (*spots, ((40, 150), 14, 10, (255, 250, 226))):
            tone = tuple(round(value + (top - value) * (1 - step / 15)) for value, top in zip(SHADE, warm))
            pygame.draw.ellipse(glow, tone, (x - step * wide / 1.6, y - step * tall / 1.6, step * wide * 1.25, step * tall * 1.25))
        layer.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_MAX)
    picture.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def _mouth(picture) -> None:
    """Cửa hang: khung đá quanh khoảng trời và rặng tre bên ngoài."""
    hole = pygame.Rect(22, 26, 62, 88)
    outside = pygame.Surface(hole.size)
    outside.fill((196, 232, 246))
    pygame.draw.rect(outside, (150, 204, 110), (0, 52, hole.w, 40))
    grove = world.bamboo(False)                           # hình vẽ sẵn, để nền hang không đổi theo file ảnh
    outside.blit(grove, (hole.w // 2 - grove.get_width() // 2, 66 - grove.get_height()))
    mask = pygame.Surface(hole.size, pygame.SRCALPHA)
    pygame.draw.ellipse(mask, (255, 255, 255, 255), (0, 0, hole.w, 76))
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 38, hole.w, 50))
    cut = outside.convert_alpha()
    cut.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    edge = pygame.mask.from_surface(cut).to_surface(setcolor=(*_tone(ROCK, 0.4), 255), unsetcolor=(0, 0, 0, 0))
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (-3, -3), (3, -3)):
        picture.blit(edge, hole.move(dx, dy))
    picture.blit(cut, hole)


def ground(_game_map: GameMap, _assets) -> pygame.Surface:
    rng, picture = random.Random(data.LAIR_MAP), pygame.Surface(SIZE).convert()
    _floor(picture, rng)
    _wall(picture, rng)
    _light(picture)
    _mouth(picture)
    return picture


def lair() -> GameMap:
    props = [Prop("props/sign", 34, 210, "gate", (56, 216))]
    props[0].block = pygame.Rect(26, 201, 16, 9)
    for image, x, y, half in FURNITURE:
        props.append(Prop(image, x, y, layer=0 if half else -1))
        if half:
            props[-1].block = pygame.Rect(x - half, y - 9, half * 2, 10)
    return GameMap(data.LAIR_MAP, data.GROUNDS[data.LAIR_MAP].name, SIZE, (84, 190), pygame.Rect(10, 112, SIZE[0] - 20, SIZE[1] - 124),
                   [prop.block for prop in props if prop.block], props,
                   water_top=SIZE[1] + 40, homes=(HOME,), paint=ground, music="tower", scale=maps.NEAR)
