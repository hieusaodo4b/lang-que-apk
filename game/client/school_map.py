"""Phu Tử Trận: sân trường làng dưới Gác Khuê, giữa sân có trận đồ vẽ bằng mực. Cách khai báo giống maps.py."""
from __future__ import annotations

import math
import random

import pygame

from ..art.pen import INK, WHITE, ellipse, line, mix, new, poly, rect
from ..art.school import NIGHT, PAPER, STONE, TILE, scribble
from ..core import data
from ..core.verse import BOSS_SIZE, DOORS, spots      # noqa: F401 (chỗ khác gọi qua school_map)
from . import maps
from .maps import GameMap, Prop

SIZE = (1200, 780)
SKY = 104                                     # chân tường gạch, từ đây trở xuống là cỏ
YARD = pygame.Rect(120, 214, 960, 486)        # sân gạch, cũng là vùng đi lại
CIRCLE = (362, 316)                           # góc trên trái của trận đồ mực
LAWN, EDGE, CURB = (122, 164, 70), (112, 90, 70), (206, 196, 180)
# (ảnh, x, y, nửa bề ngang ô chắn đường, cỡ %); 0 là đi xuyên qua được
FURNITURE = (("gac_khue", 600, 210, 0, 100), ("cau_doi", 452, 214, 0, 100), ("cau_doi", 748, 214, 0, 100),
             ("bia_rua", 160, 262, 24, 100), ("bia_rua", 250, 236, 24, 100), ("bia_thi_si", 340, 224, 30, 125),
             ("bia_rua", 860, 224, 24, 100), ("bia_rua", 950, 236, 24, 100), ("bia_rua", 1040, 262, 24, 100),
             ("lu_huong", 600, 250, 12, 80), ("ban_do", 600, 300, 44, 100), ("chong_sach", 676, 292, 10, 100), ("chong_sach", 526, 296, 10, 100),
             ("ghe_hoc", 236, 400, 24, 100), ("ghe_hoc", 190, 470, 24, 100), ("ghe_hoc", 964, 400, 24, 100), ("ghe_hoc", 1010, 470, 24, 100),
             ("nghien", 330, 604, 40, 100), ("nghien", 880, 604, 40, 100),
             ("hang_chuot", 156, 640, 24, 100), ("hang_chuot", 1044, 640, 24, 100), ("hang_chuot", 500, 706, 0, 100), ("hang_chuot", 716, 706, 0, 100),
             ("peach", 90, 330, 0, 130), ("peach", 1112, 330, 0, 130), ("peach", 60, 520, 0, 120), ("peach", 1142, 520, 0, 120),
             ("tre_ma", 52, 236, 0, 100), ("tre_ma", 1150, 236, 0, 100),
             ("jars", 130, 740, 0, 100), ("jars", 1070, 740, 0, 100), ("grass_tuft", 250, 748, 0, 100), ("grass_tuft", 380, 740, 0, 100), ("grass_tuft", 820, 744, 0, 100))
LOTUS = ((50, 620), (66, 700), (1130, 610), (1150, 690))


def _sky(picture, rng) -> None:
    """Trời chiều, mây, rặng cây và tường gạch mái ngói."""
    wide = SIZE[0]
    for y in range(SKY):
        pygame.draw.line(picture, mix((250, 176, 110), (255, 232, 176), y / SKY), (0, y), (wide, y))
    for x, y, r in ((214, 30, 26), (250, 24, 32), (292, 34, 22), (900, 40, 24), (940, 30, 30), (984, 42, 20)):
        ellipse(picture, (255, 244, 214), x - r, y - r // 2, r * 2, r)
    for x in range(-40, wide, 90):
        ellipse(picture, (214, 170, 122), x, 58 + rng.randrange(14), 190, 90)
    for x in range(-20, wide, 26):
        r, color = rng.randrange(24, 40), rng.choice(((94, 126, 60), (110, 142, 64), (84, 112, 58)))
        ellipse(picture, mix(color, INK, 0.3), x, SKY - 34, r + 12, 52)
        ellipse(picture, color, x + 2, SKY - 38 + rng.randrange(6), r + 8, 34)


def _lawn(picture, rng) -> None:
    picture.fill(LAWN, (0, SKY, *SIZE))
    for _ in range(900):
        wide = rng.randrange(18, 70)
        color = mix(LAWN, rng.choice(((96, 138, 58), (152, 190, 86))), rng.uniform(0.2, 0.7))
        ellipse(picture, color, rng.randrange(-20, SIZE[0]), rng.randrange(SKY, SIZE[1]), wide, wide * 0.4)
    for _ in range(1500):
        x, y, color = rng.randrange(SIZE[0]), rng.randrange(SKY + 4, SIZE[1]), rng.choice(((88, 128, 54), (170, 204, 96)))
        for dx, tall in ((-2, 3), (0, 5), (2, 3)):
            line(picture, color, x, y, x + dx, y - tall)


def _wall(picture) -> None:
    """Tường gạch hoa hai bên Gác Khuê."""
    for left, right in ((0, 508), (692, SIZE[0])):
        wide = right - left
        for color, y, tall in (((214, 184, 140), SKY - 8, 40), ((242, 222, 180), SKY - 8, 30), ((150, 112, 84), SKY + 30, 4)):
            rect(picture, color, left, y, wide, tall)
        for x in range(left + 24, right - 20, 62):
            rect(picture, (178, 138, 98), x, SKY + 2, 26, 16)
            for k in (0, 8, 16):
                line(picture, (242, 222, 180), x + k, SKY + 2, x + k + 8, SKY + 17, 2)
        for x in range(left, right, 9):
            poly(picture, TILE[1], (x, SKY - 20), (x + 9, SKY - 20), (x + 9, SKY - 6), (x + 4, SKY - 3), (x, SKY - 6))
            line(picture, TILE[0], x, SKY - 20, x, SKY - 6)
            line(picture, TILE[2], x + 3, SKY - 18, x + 3, SKY - 10)
        rect(picture, STONE[2], left, SKY - 23, wide, 4)
        rect(picture, STONE[0], left, SKY - 19, wide, 1)


def _bricks(picture) -> None:
    """Sân gạch Bát Tràng viền đá, có lối dẫn lên gác."""
    rng, layer, mask = random.Random(3), pygame.Surface(SIZE), new(*SIZE)
    layer.fill((150, 84, 58))
    for row, y in enumerate(range(0, SIZE[1], 16)):
        for x in range(-(row % 2) * 14, SIZE[0], 28):
            color = mix((206, 128, 86), rng.choice(((186, 106, 72), (226, 154, 108), (198, 120, 88))), rng.random())
            rect(layer, color, x + 1, y + 1, 26, 14)
            rect(layer, mix(color, WHITE, 0.16), x + 1, y + 1, 26, 2)
    for color, grow in ((EDGE, 12), (CURB, 8), ((150, 138, 126), 1)):
        pygame.draw.rect(picture, color, YARD.inflate(grow * 2, grow * 2), border_radius=26)
    rect(picture, CURB, 548, 190, 104, 60)
    pygame.draw.rect(mask, WHITE, YARD, border_radius=20)
    rect(mask, WHITE, 556, 186, 88, 60)
    layer = layer.convert_alpha()
    layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    picture.blit(layer, (0, 0))


def _ponds(picture) -> None:
    for x, y, wide, tall in ((16, 560, 86, 176), (1098, 560, 86, 176)):
        for grow, color in ((9, EDGE), (6, CURB), (0, (44, 120, 150))):
            pygame.draw.rect(picture, color, pygame.Rect(x, y, wide, tall).inflate(grow * 2, grow * 2), border_radius=14)
        for k in range(7):
            line(picture, (104, 180, 200), x + 8 + k * 13 % 34, y + 14 + k * 23, x + 34 + k * 13 % 34, y + 14 + k * 23)


def _litter(picture, rng) -> None:
    """Cánh đào rụng và mấy tờ giấy bay trên sân."""
    for _ in range(46):
        x, y = rng.randrange(YARD.left, YARD.right), rng.randrange(YARD.top, YARD.bottom)
        color = rng.choice(((226, 120, 150), (246, 170, 190), (214, 170, 60)))
        ellipse(picture, mix(color, INK, 0.35), x, y + 1, 5, 3)
        ellipse(picture, color, x, y, 5, 3)
    for x, y, turn in ((250, 330, 12), (842, 610, -20), (380, 640, 30), (930, 340, -8), (300, 520, -25)):
        page = new(30, 22)
        poly(page, PAPER[0], (3, 5), (26, 3), (28, 18), (5, 20))
        poly(page, PAPER[1], (3, 4), (26, 2), (27, 16), (5, 18))
        for k in (8, 14, 20):
            scribble(page, k, 6, 11, NIGHT[1], rng, 3)
        picture.blit(pygame.transform.rotate(page, turn), (x, y))


def _light(picture) -> None:
    """Nắng chiều: giữa sân sáng, mép tối."""
    small = pygame.Surface((60, 39))
    for x in range(60):
        for y in range(39):
            dim = min(1.0, math.hypot((x - 30) / 38, (y - 22) / 25)) ** 2.4
            small.set_at((x, y), (int(255 - 30 * dim), int(250 - 52 * dim), int(238 - 66 * dim)))
    picture.blit(pygame.transform.smoothscale(small, SIZE), (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def ground(_game_map: GameMap, assets) -> pygame.Surface:
    rng, picture = random.Random(7), pygame.Surface(SIZE).convert()
    _sky(picture, rng)
    _lawn(picture, rng)
    _wall(picture)
    _bricks(picture)
    picture.blit(assets.image("props/tran_do"), CIRCLE)      # vẽ sẵn ra PNG vì giữa trận có chữ "Thơ"
    _ponds(picture)
    _litter(picture, rng)
    _light(picture)
    return picture


def school() -> GameMap:
    props = [Prop("props/sign", 420, 330, "gate", (420, 346)), Prop("", 600, 278, "npc:thay_do", (600, 314), "Thầy Đồ", npc="thay_do")]
    props[0].block = pygame.Rect(412, 321, 16, 9)
    for image, x, y, half, percent in FURNITURE:
        props.append(Prop(f"props/{image}", x, y, percent=percent))
        if half:
            props[-1].block = pygame.Rect(x - half, y - 10, half * 2, 11)
        if image == "bia_thi_si":
            props[-1].action, props[-1].stand, props[-1].label = "poets", (x, y + 14), "Bia Thi Sĩ"
    props += [Prop("props/lotus", x, y, layer=-1) for x, y in LOTUS]
    props[1].block = pygame.Rect(576, 262, 48, 30)
    return GameMap(data.VERSE_MAP, data.VERSE_NAME, SIZE, (600, 540), YARD.inflate(-20, -20), [prop.block for prop in props if prop.block], props,
                   water_top=SIZE[1] + 40, paint=ground, music="market", scale=maps.FAR)
