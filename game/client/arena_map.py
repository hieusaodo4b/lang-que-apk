"""Đấu Trường: đài đá tròn giữa hồ sen, ba cây cầu đá, hai khán đài gỗ. Luật ở core/bout.py, hình hồ và đài ở core/field.py. Cách khai báo giống maps.py."""
from __future__ import annotations

import math
import random

import pygame

from ..art import avatar, stadium
from ..art.pen import INK, WHITE, mix
from ..core import data, field
from . import maps
from .maps import GameMap, Prop

SIZE = (1200, 675)                            # đúng tỷ lệ 16:9 của tranh mẫu chủ dự án đưa
RING = pygame.Rect(data.BOUT_RING)            # khung bao quanh mặt sàn đấu
MID = RING.center
CLIFF = 34                                    # vách đá phía trên hồ cao bao nhiêu
WALL = 36                                     # thành đài phía trước cao bao nhiêu
NORTH, SOUTH, EAST, PLANK = (pygame.Rect(bridge) for bridge in field.BRIDGES)
SAND, CRACK = (212, 156, 92), (166, 112, 64)
ROCK = ((108, 50, 34), (172, 92, 54), (222, 142, 84))
PAVE = ((112, 104, 98), (176, 164, 148), (206, 196, 180))
BLUSH = (152, 116, 102)                       # vài viên đá lát ngả nâu đỏ
RED, GOLD = (158, 34, 32), (240, 186, 72)
FLAGS = stadium.PENNANTS
STAND_AT = ((140, 30), (1084 - stadium.STAND[0], 30))      # góc trên trái của hai khán đài
PILLARS = ((352, 534), (846, 536), (972, 456), (838, 106))
BANNERS = ((432, 212, False), (768, 212, True), (432, 436, False), (768, 436, True))      # chân cột cờ, có lật hình không
FALLS = ((470, 90), (744, 88), (884, 230), (292, 268), (20, 258))
# (ảnh, x, y, nửa bề ngang ô chắn đường); 0 là đi xuyên qua được
FURNITURE = (("tuong_ho_phap", 1040, 288, 28), ("tuong_ho_phap", 1040, 420, 28), ("cay_tung", 170, 602, 15), ("cay_tung", 1132, 206, 15),
             ("den_da", 72, 222, 11), ("den_da", 206, 238, 11), ("den_da", 538, 624, 11), ("den_da", 662, 624, 11), ("den_da", 1172, 300, 11), ("den_da", 1172, 420, 11),
             ("bamboo", 942, 606, 25), ("bamboo", 40, 130, 25), ("trong_dai", 726, 612, 22), ("rock", 300, 560, 17), ("rock", 1070, 560, 17),
             ("grass_tuft", 90, 480, 0), ("grass_tuft", 360, 610, 0), ("grass_tuft", 820, 640, 0), ("grass_tuft", 1100, 480, 0), ("grass_tuft", 60, 180, 0), ("grass_tuft", 1020, 640, 0))
LOTUS = ((512, 150), (700, 146), (846, 262), (512, 566), (360, 330), (700, 552))

LINES = {
    "idle": ("Ai lên sàn đi chứ!", "Chờ hoài chưa thấy ai đấu.", "Hôm nay ai giữ đài ta?", "Mua bịch đậu phộng ngồi coi nè!"),
    "call": ("Sắp đánh rồi, sắp đánh rồi!", "Ghi danh lẹ đi bà con!", "Lần này đông vui à nha."),
    "ready": ("Thủ thế kìa!", "Hồi hộp quá!", "Tui đặt {name} thắng!", "{name} ơi, đừng run nghen!"),
    "fight": ("Đánh đẹp!", "Trời ơi, hụt rồi!", "Coi chừng sau lưng!", "Cố lên {name}!", "{name} né đi!", "{name} tung chiêu đi!", "Đẹp lắm {name}!",
              "{name} vô địch!", "Bà con ơi, cổ vũ {name} nào!"),
    "art": ("{name} tung {art} kìa!", "Trời, {art} của {name} đó!", "{art}! Đẹp quá {name} ơi!"),
    "low": ("{name} sắp gục rồi, lùi lại đi!", "Ráng lên {name}, còn chút xíu máu à!", "{name} ơi, coi chừng!"),
    "down": ("Ối, {name} xuống sàn rồi!", "Đòn đó đau à nha {name}!", "{name} thua rồi, tiếc quá!"),
    "end": ("Hay quá trời hay!", "Vỗ tay đi bà con!", "Nữa đi, nữa đi!"),
    "won": ("{name} thắng rồi!", "{name} vô địch!", "Hoan hô {name}!"),
}
CALLS = {                                     # lời của trọng tài, luôn hiện trên đầu ông
    "idle": ("Ai muốn lên sàn thì bấm G nghen!", "Chưa có ai đấu? Tới đây tui kêu người đấu với bạn!", "Lên đài nào, thua cũng không mất gì!"),
    "call": ("Đủ người rồi! Còn ai lên sàn nữa không?",),
    "ready": ("Vào vị trí! Thủ thế!",),
    "bell": ("Bắt đầu! ĐÁNH!",),
    "down": ("{name} bị loại!",),
    "won": ("{name} thắng! Vỗ tay bà con ơi!",),
    "draw": ("Hết giờ! Hai bên hòa nhau!",),
}
LOW = 0.3                                     # còn dưới phần máu này thì bà con lo giùm


# ------------------------------------------------------------ nền đất
def _mask(points) -> pygame.mask.Mask:
    layer = pygame.Surface(SIZE, pygame.SRCALPHA)
    pygame.draw.polygon(layer, WHITE, points)
    return pygame.mask.from_surface(layer)


def _cut(picture: pygame.Surface, mask, color) -> None:
    picture.blit(mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0)), (0, 0))


def _stone(picture, x, y, wide, tall, tone, rng) -> None:
    """Một hòn đá tròn cạnh, sáng ở trên trái."""
    turn = rng.uniform(0, 1)
    def ring(grow, dx=0.0, dy=0.0):
        return [(x + dx + math.cos(k * math.tau / 9 + turn) * wide / 2 * grow * (0.86 + 0.14 * math.sin(k * 5 + turn * 9)),
                 y + dy + math.sin(k * math.tau / 9 + turn) * tall / 2 * grow * (0.86 + 0.14 * math.sin(k * 5 + turn * 9))) for k in range(9)]
    pygame.draw.polygon(picture, mix(CRACK, INK, 0.3), ring(1.14, 0, 1.5))
    pygame.draw.polygon(picture, mix(tone, INK, 0.3), ring(1))
    pygame.draw.polygon(picture, tone, ring(0.86, -wide * 0.03, -tall * 0.07))
    pygame.draw.polygon(picture, mix(tone, (255, 240, 200), 0.32), ring(0.5, -wide * 0.12, -tall * 0.18))


def _earth(picture, rng) -> None:
    """Đất khô nứt nẻ, vạt cỏ, đá lát cũ."""
    picture.fill(SAND)
    for _ in range(420):
        wide = rng.randrange(24, 110)
        tone = mix(SAND, rng.choice(((190, 130, 72), (232, 182, 116), (200, 146, 84))), rng.uniform(0.2, 0.6))
        pygame.draw.ellipse(picture, tone, (rng.randrange(-40, SIZE[0]), rng.randrange(-20, SIZE[1]), wide, wide * 0.45))
    spots = {}
    for row in range(-1, 36):
        for column in range(-1, 46):
            spots[column, row] = column * 28 + (row % 2) * 14 + rng.uniform(-8, 8), row * 20 + rng.uniform(-6, 6)
    for (column, row), spot in spots.items():             # vết nứt nối các đỉnh thành ô như tổ ong
        for near in ((column + 1, row), (column + row % 2, row + 1)):
            if near in spots and rng.random() < 0.72:
                end = spots[near]
                bend = (spot[0] + end[0]) / 2 + rng.uniform(-3, 3), (spot[1] + end[1]) / 2 + rng.uniform(-3, 3)
                pygame.draw.lines(picture, mix(SAND, WHITE, 0.22), False, [(x, y + 1) for x, y in (spot, bend, end)])
                pygame.draw.lines(picture, mix(SAND, CRACK, rng.uniform(0.5, 1)), False, (spot, bend, end))
    lawns = ((60, 60, 150, 90), (30, 190, 120, 60), (150, 110, 90, 60), (90, 480, 230, 110), (30, 600, 160, 90), (430, 610, 150, 60), (880, 620, 200, 70), (1090, 560, 170, 90),
             (1010, 480, 110, 70), (1130, 180, 180, 100), (800, 74, 90, 30), (1060, 60, 130, 50), (430, 72, 110, 22), (700, 640, 120, 40), (1100, 350, 70, 50))
    for x, y, wide, tall in lawns:
        for _ in range(int(wide * tall / 260)):
            turn, far = rng.uniform(0, math.tau), math.sqrt(rng.random())
            cx, cy, size = x + math.cos(turn) * far * wide / 2, y + math.sin(turn) * far * tall / 2, rng.uniform(16, 34)
            pygame.draw.ellipse(picture, rng.choice(((134, 156, 62), (120, 148, 56), (150, 168, 72))), (cx - size / 2, cy - size * 0.24, size, size * 0.48))
        for _ in range(int(wide * tall / 26)):
            turn, far = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 1.08
            cx, cy = x + math.cos(turn) * far * wide / 2, y + math.sin(turn) * far * tall / 2
            pygame.draw.line(picture, rng.choice(((92, 128, 44), (170, 196, 84), (112, 150, 54), (196, 212, 104))), (cx, cy), (cx + rng.randrange(-2, 3), cy - rng.randrange(3, 8)))
    for x, y in [(x, 14 + rng.randrange(-6, 7)) for x in range(10, 1200, 36)] + [(1112 + rng.randrange(-10, 60), y) for y in range(230, 600, 17)] + \
            [(1010 + index * 24, 336 + rng.randrange(-22, 24)) for index in range(6)] + [(600 + rng.randrange(-70, 71), y) for y in range(612, 676, 11) for _ in range(3)] + \
            [(x, 664 + rng.randrange(-5, 8)) for x in range(230, 1180, 42)] + [(140 + rng.randrange(-40, 41), y) for y in range(20, 236, 24)]:
        if rng.random() < 0.82:                           # đá lát cũ dọc các lối đi
            _slab(picture, x, y, rng.randrange(20, 34), rng.randrange(13, 20), rng)
    for _ in range(300):
        x, y = rng.randrange(SIZE[0]), rng.randrange(SIZE[1])
        pygame.draw.rect(picture, rng.choice(((176, 120, 70), (240, 200, 140))), (x, y, 2, 2))


def _slab(picture, x, y, wide, tall, rng) -> None:
    tone = mix(PAVE[1], rng.choice((PAVE[0], PAVE[2], (190, 160, 126))), rng.uniform(0.1, 0.5))
    area = pygame.Rect(x - wide // 2, y - tall // 2, wide, tall)
    pygame.draw.rect(picture, mix(CRACK, INK, 0.25), area.inflate(2, 2).move(0, 1), border_radius=5)
    pygame.draw.rect(picture, tone, area, border_radius=4)
    pygame.draw.line(picture, mix(tone, WHITE, 0.35), (area.x + 4, area.y + 1), (area.right - 5, area.y + 1))
    if rng.random() < 0.5:
        pygame.draw.line(picture, mix(tone, INK, 0.3), (area.centerx, area.y + 3), (area.centerx + rng.randrange(-6, 7), area.bottom - 3))


# ------------------------------------------------------------ hồ
def _lake(picture, rng) -> None:
    """Khoét hồ: vách đá dựng ở mép trên, mặt nước trong để lộ sóng chuyển động, bọt trắng ven bờ, sỏi đá quanh mép dưới."""
    hole = _mask(field.LAKE)
    rocks, x = pygame.Surface(SIZE, pygame.SRCALPHA), 0
    while x < SIZE[0]:                                    # từng cột đá, so le như thạch trụ
        wide, y = rng.randrange(9, 17), 0
        middle, tone = min(SIZE[0] - 1, x + wide // 2), mix(ROCK[1], rng.choice((ROCK[0], ROCK[2], (190, 104, 66))), rng.uniform(0, 0.35))
        while y < SIZE[1]:
            if hole.get_at((middle, y)) and not (y and hole.get_at((middle, y - 1))):
                tall = CLIFF + rng.randrange(-4, 7)
                area = pygame.Rect(x, y - 5, wide, tall + 5)
                pygame.draw.rect(rocks, ROCK[0], area, border_radius=4)
                pygame.draw.rect(rocks, tone, (x + 1, y - 4, wide - 3, tall), border_radius=4)
                pygame.draw.rect(rocks, mix(tone, ROCK[2], 0.6), (x + 2, y - 3, max(2, wide // 3), tall - 6), border_radius=2)
                pygame.draw.rect(rocks, mix(ROCK[2], SAND, 0.5), (x, y - 6, wide, 5), border_radius=2)
                for _ in range(2):
                    cut = y + rng.randrange(6, tall - 4)
                    pygame.draw.line(rocks, mix(ROCK[0], tone, 0.3), (x + 2, cut), (x + wide - 3, cut + rng.randrange(-1, 2)))
            y += 1
        x += wide
    dry = pygame.mask.from_surface(rocks)
    water = hole.copy()
    water.erase(dry, (0, 0))
    picture.blit(water.to_surface(setcolor=(0, 0, 0, 0), unsetcolor=(255, 255, 255, 255)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    tint = pygame.Surface(SIZE, pygame.SRCALPHA)          # màu ngọc lam, sát vách thì sẫm lại
    _cut(tint, water, (84, 204, 206, 206))
    for drop, color in ((16, (52, 164, 182, 214)), (8, (34, 124, 156, 226))):
        shade = dry.copy()
        for step in range(1, drop + 1, 3):
            shade.draw(dry, (0, step))
        shade = shade.overlap_mask(water, (0, 0))
        tint.blit(shade.to_surface(setcolor=(0, 0, 0, 0), unsetcolor=(255, 255, 255, 255)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        _cut(tint, shade, color)
    for _ in range(150):                                  # vệt sáng lăn tăn
        cx, cy, long = rng.randrange(SIZE[0]), rng.randrange(80, 584), rng.randrange(5, 18)
        if water.get_at((cx, cy)) and water.get_at((min(SIZE[0] - 1, cx + long), cy)):
            pygame.draw.line(tint, (176, 236, 238, 230), (cx, cy), (cx + long, cy))
    for part in water.connected_components(40):           # bọt trắng
        edge = part.outline()
        if len(edge) > 2:
            pygame.draw.lines(tint, (140, 222, 226, 255), True, edge, 5)
            pygame.draw.lines(tint, (234, 250, 246, 255), True, edge, 2)
    picture.blit(tint, (0, 0))
    picture.blit(rocks, (0, 0))
    for (x1, y1), (x2, y2) in zip(field.LAKE, field.LAKE[1:]):      # sỏi đá ven bờ
        lower = x2 < x1
        for step in range(int(math.dist((x1, y1), (x2, y2)) // (15 if lower else 34))):
            k = rng.random()
            cx, cy = x1 + (x2 - x1) * k + rng.uniform(-5, 5), y1 + (y2 - y1) * k + (rng.uniform(-2, 7) if lower else rng.uniform(-13, -6))
            size = rng.uniform(9, 26 if lower else 17)
            _stone(picture, cx, cy, size, size * 0.72, rng.choice(((206, 120, 66), (196, 104, 58), (222, 160, 104), (176, 132, 104))), rng)


def _lilies(picture, rng) -> None:
    for x, y in ((498, 158), (532, 150), (688, 158), (722, 152), (720, 160), (868, 268), (830, 252), (372, 350), (352, 398), (346, 300), (60, 330), (300, 340),
                 (488, 572), (536, 560), (470, 540), (430, 528), (712, 548), (686, 560), (880, 440), (900, 416), (240, 330)):
        for _ in range(rng.randrange(1, 3)):
            cx, cy, size = x + rng.randrange(-9, 10), y + rng.randrange(-5, 6), rng.randrange(11, 19)
            area = pygame.Rect(cx - size // 2, cy - size // 4, size, size * 0.58)
            pygame.draw.ellipse(picture, (36, 108, 130), area.move(1, 2))
            pygame.draw.ellipse(picture, (48, 118, 44), area)
            pygame.draw.ellipse(picture, (106, 178, 66), area.inflate(-4, -3).move(-1, -1))
            pygame.draw.polygon(picture, (66, 176, 192), (area.center, (area.right, area.y + 1), (area.right, area.centery)))
    for x, y in ((380, 316), (226, 320), (884, 430), (560, 560)):
        for wide in (26, 14):
            pygame.draw.ellipse(picture, (190, 240, 240), (x - wide / 2, y - wide / 4, wide, wide / 2), 1)


# ------------------------------------------------------------ cầu
def _shade(picture, area, dark=70) -> None:
    layer = pygame.Surface(pygame.Rect(area).size, pygame.SRCALPHA)
    layer.fill((14, 50, 80, dark))
    picture.blit(layer, pygame.Rect(area).topleft)


def _paving(picture, area, rng, side=29) -> None:
    """Mặt cầu lát đá vuông."""
    area = pygame.Rect(area)
    pygame.draw.rect(picture, PAVE[0], area)
    for x in range(area.x, area.right, side):
        for y in range(area.y, area.bottom, side):
            tile = pygame.Rect(x + 1, y + 1, side - 1, side - 1).clip(area)
            if not (tile.w and tile.h):
                continue
            tone = mix(PAVE[1], rng.choice((PAVE[2], (160, 146, 130))), rng.uniform(0, 0.45))
            pygame.draw.rect(picture, tone, tile)
            pygame.draw.line(picture, mix(tone, WHITE, 0.3), tile.topleft, (tile.right - 1, tile.y))
            for _ in range(3):
                cx, cy = rng.randrange(tile.x, tile.right), rng.randrange(tile.y, tile.bottom)
                pygame.draw.rect(picture, mix(tone, PAVE[0], 0.4), (cx, cy, rng.randrange(1, 5), 1))


def _post(picture, x, y, tall=20) -> None:
    """Trụ lan can đá búp sen."""
    pygame.draw.rect(picture, (70, 66, 70), (x - 5, y - tall, 10, tall + 1), border_radius=2)
    pygame.draw.rect(picture, stadium.STONE[1], (x - 4, y - tall + 1, 8, tall - 1))
    pygame.draw.rect(picture, stadium.STONE[2], (x - 4, y - tall + 1, 3, tall - 1))
    pygame.draw.ellipse(picture, (70, 66, 70), (x - 5, y - tall - 9, 10, 12))
    pygame.draw.ellipse(picture, stadium.STONE[2], (x - 4, y - tall - 8, 7, 9))


def _bricks(picture, area, rng) -> None:
    area = pygame.Rect(area)
    pygame.draw.rect(picture, (66, 60, 62), area)
    for row, y in enumerate(range(area.y, area.bottom, 9)):
        for x in range(area.x - row % 2 * 11, area.right, 22):
            stone = pygame.Rect(x + 1, y + 1, 21, 8).clip(area)
            if stone.w > 0:
                pygame.draw.rect(picture, mix((122, 114, 110), (92, 86, 88), rng.random()), stone)


def _causeway(picture, area, rng) -> None:
    """Cầu đá thẳng đứng, hai bên có gờ."""
    _paving(picture, area, rng)
    for x in (area.x, area.right - 8):
        pygame.draw.rect(picture, (74, 68, 70), (x - 1, area.y, 10, area.h))
        pygame.draw.rect(picture, stadium.STONE[1], (x, area.y, 8, area.h))
        pygame.draw.rect(picture, stadium.STONE[2], (x + 1, area.y, 3, area.h))
        for y in range(area.y + 24, area.bottom, 29):
            pygame.draw.line(picture, (92, 86, 88), (x, y), (x + 7, y))


def _causeways(picture, rng) -> None:
    """Cầu đá bắc và đông, vẽ trước đài. Cầu đông có vòm cho nước chảy qua."""
    _shade(picture, (NORTH.right, NORTH.y + CLIFF + 10, 10, 80))
    _causeway(picture, NORTH, rng)
    front = pygame.Rect(EAST.x, EAST.bottom, EAST.w - 8, 30)
    _shade(picture, (front.x + 14, front.bottom, front.w - 30, 16), 80)
    _bricks(picture, front, rng)
    arch = pygame.Rect(front.centerx - 24, front.y + 9, 86, 48)
    picture.set_clip(front)
    pygame.draw.ellipse(picture, (66, 60, 62), arch.inflate(8, 8))
    pygame.draw.ellipse(picture, (30, 92, 120), arch)
    picture.set_clip(None)
    _paving(picture, EAST, rng)
    for y in (EAST.y, EAST.bottom - 2):                   # lan can hai bên cầu đông
        pygame.draw.rect(picture, (74, 68, 70), (EAST.x, y - 9, EAST.w, 11))
        pygame.draw.rect(picture, stadium.STONE[1], (EAST.x, y - 8, EAST.w, 8))
        pygame.draw.rect(picture, stadium.STONE[2], (EAST.x, y - 8, EAST.w, 2))
        for x in range(EAST.x + 24, EAST.right, 34):
            _post(picture, x, y + 1)


def _planks(picture, rng) -> None:
    """Cầu gỗ phía tây bắc qua dòng nước, tay vịn dây thừng."""
    _shade(picture, (PLANK.right - 6, PLANK.y + 40, 12, PLANK.h - 52))
    y = PLANK.y
    while y < PLANK.bottom:
        tall, dx, tone = rng.randrange(7, 10), rng.randrange(-2, 3), mix(stadium.WOOD[1], rng.choice((stadium.WOOD[0], stadium.WOOD[2])), rng.uniform(0, 0.4))
        pygame.draw.rect(picture, (58, 34, 26), (PLANK.x + 2 + dx, y, PLANK.w - 4, tall + 1))
        pygame.draw.rect(picture, tone, (PLANK.x + 3 + dx, y, PLANK.w - 6, tall - 1))
        pygame.draw.line(picture, mix(tone, WHITE, 0.25), (PLANK.x + 4 + dx, y), (PLANK.right - 6 + dx, y))
        if rng.random() < 0.4:
            pygame.draw.line(picture, (58, 34, 26), (PLANK.x + rng.randrange(16, 70), y), (PLANK.x + 40, y + tall - 1))
        y += tall + 1
    for x in (PLANK.x + 1, PLANK.right - 2):
        for shift, color in ((1, (96, 66, 38)), (0, (214, 176, 112))):
            for step in range(4):
                top, high = PLANK.y + step * PLANK.h / 4, PLANK.h / 4
                pygame.draw.lines(picture, color, False, [(x + shift + 3 * math.sin(math.pi * k / 6), top + high * k / 6 - 8) for k in range(7)], 2)
        for y in (PLANK.y + 2, PLANK.y + PLANK.h // 2, PLANK.bottom - 2):
            pygame.draw.rect(picture, (58, 34, 26), (x - 5, y - 22, 10, 24), border_radius=2)
            pygame.draw.rect(picture, stadium.WOOD[1], (x - 4, y - 21, 7, 22))
            pygame.draw.rect(picture, stadium.WOOD[2], (x - 4, y - 21, 3, 22))


# ------------------------------------------------------------ đài
def _oval(grow: float = 0, down: float = 0, part: float = 1.0) -> list:
    """Đường viền mặt sàn (nới ra `grow`, thu nhỏ còn `part`), 96 điểm. Cùng công thức với field.ring_half."""
    wide, high, points = (RING.w / 2 + grow) * part, (RING.h / 2 + grow) * part, []
    for index in range(96):
        turn = math.tau * index / 96
        c, s = math.cos(turn), math.sin(turn)
        far = (abs(c) ** 3 + abs(s) ** 3) ** (-1 / 3)
        points.append((MID[0] + wide * c * far, MID[1] + high * s * far + down))
    return points


def _emblem() -> pygame.Surface:
    """Mặt trống giữa sàn: vành hoa văn, tám quẻ Bát quái, hoa sen, ngôi sao. Vẽ to gấp bốn trên hình tròn rồi ép dẹt cho mịn."""
    size = 1000
    disc, c, dark = pygame.Surface((size, size), pygame.SRCALPHA), size // 2, (112, 20, 24)

    def at(turn, far):
        return c + math.cos(turn) * far, c + math.sin(turn) * far

    for far, color in ((500, (92, 24, 22)), (492, GOLD), (480, RED), (408, GOLD), (400, dark), (394, RED), (262, GOLD), (254, dark), (248, RED)):
        pygame.draw.circle(disc, color, (c, c), far)
    rng = random.Random(8)
    for index in range(36):                               # vành ngoài: hoa văn chữ triện
        turn, side = math.tau * index / 36, 21
        x, y = at(turn, 444)
        ax, ay, bx, by = math.cos(turn) * side, math.sin(turn) * side, -math.sin(turn) * side, math.cos(turn) * side
        spot = lambda u, v: (x + ax * u + bx * v, y + ay * u + by * v)
        for u in rng.choice(((-1, 0), (0, 1), (-0.5, 0.5), (0,))):      # nét sổ đối xứng hai bên, thêm vài nét ngang
            pygame.draw.line(disc, GOLD, spot(u, -0.9), spot(u, 0.9), 7)
        for u in rng.sample((-1, -0.5, 0, 0.5, 1), 3):
            reach = rng.choice((0.45, 0.8))
            pygame.draw.line(disc, GOLD, spot(u, -reach), spot(u, reach), 7)
    for index, trigram in enumerate(((1, 1, 1), (1, 1, 0), (0, 1, 0), (1, 0, 0), (0, 0, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1))):      # tám quẻ
        turn = math.tau * index / 8 - math.pi / 2
        nx, ny = -math.sin(turn), math.cos(turn)
        for row, whole in enumerate(trigram):
            x, y = at(turn, 294 + row * 34)
            for start, stop in (((-62, 62),) if whole else ((-62, -10), (10, 62))):
                pygame.draw.line(disc, GOLD, (x + nx * start, y + ny * start), (x + nx * stop, y + ny * stop), 19)
        edge = turn + math.pi / 8
        pygame.draw.line(disc, GOLD, at(edge, 268), at(edge, 392), 5)
    for count, far, petal in ((16, 214, 42), (12, 158, 40)):      # hai lớp cánh sen
        for index in range(count):
            x, y = at(math.tau * index / count + (0.13 if count == 12 else 0), far)
            pygame.draw.circle(disc, GOLD, (x, y), petal)
            pygame.draw.circle(disc, (196, 84, 40), (x, y), petal - 7)
            for shift in (-14, 0, 14):
                pygame.draw.circle(disc, GOLD, (x + shift, y - abs(shift) * 0.4), 6)
    for far, color in ((146, GOLD), (136, dark), (128, RED)):      # hình tám cạnh
        pygame.draw.polygon(disc, color, [at(math.tau * (index + 0.5) / 8, far) for index in range(8)])
    pygame.draw.polygon(disc, (255, 214, 104), [at(math.tau * index / 24 - math.pi / 2, 118 if index % 2 == 0 else 46) for index in range(24)])
    pygame.draw.circle(disc, (255, 240, 176), (c, c), 26)
    return pygame.transform.smoothscale(disc, (248, 184))


def _pennants(picture, points) -> None:
    """Cờ đuôi nheo treo giữa hai trụ lan can."""
    for index, (start, end) in enumerate(zip(points, points[1:])):
        for step in range(2):
            k = (step + 0.5) / 2
            x, y, color = start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k + 2, FLAGS[(index * 2 + step) % 5]
            pygame.draw.polygon(picture, mix(color, INK, 0.4), ((x - 7, y - 1), (x + 7, y - 1), (x, y + 12)))
            pygame.draw.polygon(picture, color, ((x - 6, y), (x + 5, y), (x, y + 10)))
        pygame.draw.line(picture, (84, 60, 50), start, end)


def _stage(picture, rng) -> None:
    """Đài đá: bóng đổ trên nước, thành đài xây gạch, bờ đài khắc hồi văn, mặt sàn lát đá vòng tròn."""
    rim = field.RIM
    shade = pygame.Surface(SIZE, pygame.SRCALPHA)
    pygame.draw.polygon(shade, (16, 76, 112, 120), _oval(rim + 6, WALL + 12))
    picture.blit(shade, (0, 0))
    wall = pygame.Surface(SIZE, pygame.SRCALPHA)          # thành đài: từng lớp gạch xếp từ dưới lên
    pygame.draw.polygon(wall, (224, 246, 244), _oval(rim + 2, WALL + 3))
    for down in range(WALL, 0, -1):
        layer = (WALL - down) // 9
        base = ROCK[1] if layer == 0 else (112, 104, 102)
        pygame.draw.polygon(wall, mix(base, INK, 0.5 if down % 9 == 0 else 0.1 + 0.05 * (down % 9)), _oval(rim, down))
    edge = [point for point in _oval(rim) if point[1] > MID[1]]
    for row in range(4):                                  # mạch gạch đứng
        for index, (x, y) in enumerate(edge):
            if (index + row) % 2 == 0:
                pygame.draw.line(wall, (62, 54, 56), (x, y + row * 9 + 1), (x, y + row * 9 + 9))
    picture.blit(wall, (0, 0))
    pygame.draw.polygon(picture, (74, 68, 70), _oval(rim + 1))
    pygame.draw.polygon(picture, stadium.STONE[2], _oval(rim - 1))
    pygame.draw.polygon(picture, stadium.STONE[1], _oval(rim - 4))
    path = _oval(rim / 2 + 1)
    for (x1, y1), (x2, y2) in zip(path, (*path[1:], path[0])):      # hồi văn
        x, y = (x1 + x2) / 2, (y1 + y2) / 2
        for color, shift in (((222, 216, 206), 1), ((96, 90, 92), 0)):
            pygame.draw.lines(picture, color, False, [(x + dx, y + dy + shift) for dx, dy in ((-5, 5), (-5, -5), (4, -5), (4, 2), (-1, 2), (-1, -1))])
    pygame.draw.polygon(picture, (66, 58, 58), _oval(3))
    pygame.draw.polygon(picture, PAVE[0], _oval(0))
    rows = (1.0, 0.86, 0.72, 0.58, 0.44)
    for row, (outer, inner) in enumerate(zip(rows, rows[1:])):      # đá lát xếp vòng, mỗi viên một sắc
        far, near, step = _oval(-1, part=outer), _oval(-1, part=inner), 4 if row < 2 else 6
        for index in range(0, 96, step):
            shift = index + (row % 2) * step // 2
            corners = [far[(shift + k) % 96] for k in range(step + 1)] + [near[(shift + k) % 96] for k in range(step, -1, -1)]
            tone = mix(BLUSH, PAVE[1], rng.uniform(0, 0.3)) if rng.random() < 0.13 else mix(PAVE[1], rng.choice((PAVE[2], (158, 148, 134))), rng.uniform(0, 0.55))
            pygame.draw.polygon(picture, tone, corners)
            pygame.draw.lines(picture, mix(tone, WHITE, 0.28), False, [(x, y + 1) for x, y in corners[:step + 1]])
            pygame.draw.polygon(picture, (104, 94, 88), corners, 1)
            for _ in range(3):
                k = rng.random()
                a, b = corners[rng.randrange(step + 1)], corners[-1 - rng.randrange(step + 1)]
                pygame.draw.rect(picture, mix(tone, PAVE[0], 0.45), (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, 2, 1))
    for area in ((RING.x, MID[1] - 4, RING.w, 8), (MID[0] - 5, RING.y, 10, RING.h)):      # hai đường chỉ vàng bắt chéo
        area = pygame.Rect(area)
        pygame.draw.rect(picture, (128, 92, 44), area)
        pygame.draw.rect(picture, (226, 182, 92), area.inflate(*((0, -4) if area.w > area.h else (-4, 0))))
    low = pygame.Rect(SOUTH.x, RING.bottom + rim - 2, SOUTH.w, SOUTH.bottom - RING.bottom - rim + 2)      # cầu nam gác lên thành đài
    _shade(picture, (low.right, low.y + 30, 12, low.h - 62))
    _causeway(picture, low, rng)
    pygame.draw.rect(picture, (74, 68, 70), (low.x - 2, low.bottom - 4, low.w + 4, 6))
    disc = _emblem()
    picture.blit(disc, disc.get_rect(center=MID))
    top, low = _oval(rim - 2), _oval(rim - 2, 2)
    back = [top[index] for index in range(52, 93, 5)]
    front = [low[index] for index in range(3, 46, 4)]
    for posts, gap in ((back, NORTH), (front, SOUTH)):
        for group in ([p for p in posts if p[0] < gap.x], [p for p in posts if p[0] > gap.right]):
            _pennants(picture, [(x, y - 14) for x, y in group])
            for x, y in group:
                _post(picture, x, y, 16)
    for area in (NORTH, SOUTH):                           # hai trụ lớn ở mỗi đầu cầu, dây lụa đỏ chắn ngang
        y = RING.y - 4 if area is NORTH else RING.bottom + rim - 2
        for x in (area.x + 3, area.right - 4):
            _post(picture, x, y, 22)
        _rope(picture, (area.x + 6, y - 14), (area.right - 7, y - 14), 6)
    _rope(picture, (RING.right + rim - 8, EAST.y + 2), (RING.right + rim - 8, EAST.bottom - 4), 0)
    for y in (EAST.y + 6, EAST.bottom):
        _post(picture, RING.right + rim - 8, y, 22)


def _rope(picture, start, end, sag) -> None:
    points = [(start[0] + (end[0] - start[0]) * k / 8, start[1] + (end[1] - start[1]) * k / 8 + sag * math.sin(math.pi * k / 8)) for k in range(9)]
    pygame.draw.lines(picture, (104, 18, 24), False, [(x, y + 1) for x, y in points], 4)
    pygame.draw.lines(picture, (206, 48, 44), False, points, 3)


def _shadows(picture, props) -> None:
    """Bóng của cây, tượng, cột đổ xuống đất."""
    layer = pygame.Surface(SIZE, pygame.SRCALPHA)
    for x, y, wide in [(prop.x, prop.y, 30 if prop.block is None else prop.block.w * (4 if prop.image == "props/cay_tung" else 1.7)) for prop in props if prop.image and prop.layer >= 0]:
        pygame.draw.ellipse(layer, (70, 36, 20, 80), (x - wide * 0.42, y - wide * 0.16, wide, wide * 0.32))
    for stand in field.STANDS:
        pygame.draw.polygon(layer, (70, 36, 20, 80), [(x + 9, y + 8) for x, y in stand])
    picture.blit(layer, (0, 0))


def ground(game_map: GameMap, assets) -> pygame.Surface:
    rng, picture = random.Random(data.ARENA_MAP), pygame.Surface(SIZE, pygame.SRCALPHA).convert_alpha()
    _earth(picture, rng)
    _lake(picture, rng)
    _lilies(picture, rng)
    _planks(picture, rng)
    _causeways(picture, rng)
    _stage(picture, rng)
    _shadows(picture, game_map.props)
    return picture


# ------------------------------------------------------------ khán giả và những thứ chuyển động
class Crowd:
    """Bà con trên khán đài: chỉ để vẽ, không phải người chơi. Có đòn hay thì nhún nhảy và la lên. Lo luôn lửa, cờ, thác nước."""

    def __init__(self, game_map: GameMap):
        rng = random.Random(3)
        self.pillars = [prop for prop in game_map.props if prop.image == "props/cot_rong"]      # dời cột bằng F3 thì lửa đi theo
        self.seats, names = [], []                        # (tên, x, y chỗ đặt chân, nhịp riêng)
        for side, (left, top) in enumerate(STAND_AT):
            for row in range(stadium.STEPS):
                for seat in range(4):
                    x, y = stadium.spot((seat + 0.5) / 4, (row + 0.55) / stadium.STEPS, stadium.step_high(row))
                    names = names or rng.sample(list(data.FOLK), len(data.FOLK))
                    self.seats.append((names.pop(), left + (stadium.STAND[0] - x if side else x), top + y, rng.uniform(0, math.tau)))
        self.time, self.heat = 0.0, 0.0                   # heat: đang hò reo tới mức nào (0 đến 1)
        self.voice, self.quiet = None, 2.0                # (chỗ ngồi, câu nói, còn hiện bao lâu); bao lâu nữa mới có người nói tiếp
        self._mirror: dict = {}                           # ảnh -> ảnh lật ngang
        self.shown: list[int] = []                        # những ghế đang nằm trong màn hình, ưu tiên cho người ở đó nói
        self.phase, self.call, self.patter = "", None, 3.0      # nhịp của lượt đấu; trọng tài đang nói [câu, còn bao lâu]; bao lâu nữa ông lại mời người lên sàn
        self.names, self.warned = [], set()               # tên những người trên sàn; số của ai đã được nhắc là sắp gục

    def rouse(self, how: float, topic: str = "", name: str = "", art: str = "") -> None:
        """Vừa có chuyện hay: hò reo tới mức `how`, có `topic` thì một người nói một câu trong LINES về người tên `name`.

        Tung chiêu, sắp gục thì hay xảy ra nên câu trước phải hiện được một lúc rồi mới nói câu mới.
        """
        self.heat = min(1.0, max(self.heat, how))
        if topic and not (topic in ("art", "low") and self.voice and self.voice[2] > 1.2):
            self.speak(topic, name, art)

    def speak(self, topic: str, name: str = "", art: str = "") -> None:
        """Không có tên ai thì chỉ chọn những câu nói chung. Sau này đánh theo đội thì đưa tên đội vào `name`."""
        lines = [line for line in LINES[topic] if name or "{name}" not in line] or LINES["fight"][:3]
        seat = random.choice(self.shown or range(len(self.seats)))
        self.voice, self.quiet = [seat, random.choice(lines).format(name=name, art=art), 2.6], random.uniform(3.5, 7)

    def announce(self, topic: str, name: str = "") -> None:
        """Trọng tài hô một câu trong CALLS."""
        self.call = [random.choice(CALLS[topic]).format(name=name), 4.0]

    def follow(self, fighters: list) -> None:
        """Danh sách người trên sàn (bout.view): ai vừa còn ít máu thì có người la lên, mỗi người một lần mỗi trận."""
        self.names = [who["name"] for who in fighters]
        weak = {who["id"]: who["name"] for who in fighters if 0 < who["part"] < LOW}
        fresh = [key for key in weak if key not in self.warned]
        self.warned = (self.warned | set(fresh)) & {who["id"] for who in fighters}
        if fresh:
            self.rouse(0.8, "low", weak[fresh[0]])

    def update(self, dt: float, phase: str) -> None:
        self.time += dt
        self.heat = max(0.25 if phase == "fight" else 0.0, self.heat - dt * 0.4)
        self.quiet -= dt
        self.patter -= dt
        if phase != self.phase:
            self.phase, self.patter = phase, random.uniform(9, 16)
            if phase in ("call", "ready"):
                self.announce(phase)
        if self.call:
            self.call[1] -= dt
            if self.call[1] <= 0:
                self.call = None
        elif phase == "idle" and self.patter <= 0:
            self.patter = random.uniform(12, 20)
            self.announce("idle")
        if self.voice:
            self.voice[2] -= dt
            if self.voice[2] <= 0:
                self.voice = None
        if self.quiet <= 0:
            self.speak(phase, random.choice(self.names) if self.names and phase in ("ready", "fight") else "")

    def _turned(self, picture):
        if picture not in self._mirror:
            self._mirror[picture] = pygame.transform.flip(picture, True, False)
        return self._mirror[picture]

    def folk(self, assets, zoom: float, gone=()) -> list:
        """Hình bà con đang ngồi xem, xếp như rows."""
        queue = []
        for name, x, y, turn in self.seats:
            if name in gone:
                continue
            look = {slot: item for slot, item in data.FOLK[name].items() if slot not in ("pet", "weapon")}
            hop = abs(math.sin(self.time * (5 + turn / 3) + turn)) * 9 * self.heat
            step = 1 if hop > 5 else 0                    # đang hò reo thì vung tay
            picture = assets.avatar(look, "right" if x < SIZE[0] / 2 else "left", step)
            queue.append((y, 380, maps.resize(picture, 100, zoom), (x - picture.get_width() // 2, y + avatar.foot(picture) - picture.get_height() - hop), zoom))
        return queue

    def rows(self, assets, zoom: float, gone=()) -> list:
        """Các hình để xếp vào hàng vẽ của Scene. `gone`: tên những người đang ở dưới sân nên ghế trống."""
        def put(line, picture, x, y, turned=False):
            queue.append((line, 380, maps.resize(self._turned(picture) if turned else picture, 100, zoom), (x, y), zoom))

        def frame(name, shift=0, speed=8.0):
            return assets.cell(f"props/{name}", int(self.time * speed + shift) % 4, 0, 4, 1)

        queue = self.folk(assets, zoom, gone)
        for side, (left, top) in enumerate(STAND_AT):     # khung khán đài ở sau lưng bà con, lan can ở trước mặt
            put(84, assets.image("props/khan_dai"), left, top, bool(side))
            put(242, assets.image("props/khan_dai_truoc"), left, top, bool(side))
        for index, prop in enumerate(self.pillars):
            put(prop.y + 1, frame("lua_dai", index), prop.x - 24, prop.y - 58 - 134 * prop.percent / 100)
        for index, (x, y, turned) in enumerate(BANNERS):
            put(y, frame("co_hoi", index, 5), x - 62, y - 141, turned)
        for index, (x, y) in enumerate(FALLS):
            put(0, frame("thac_nho", index), x - 17, y - 3)
        return queue

    def draw_labels(self, scene, ui, gone=()) -> None:
        spots = [scene.to_canvas(x, y - 72) for _name, x, y, _turn in self.seats]
        self.shown = [index for index, (x, y) in enumerate(spots) if 90 < x < 830 and (104 if x < 330 else 40) < y < 480 and self.seats[index][0] not in gone]      # góc trái trên có tên khu
        if self.voice and self.voice[0] in self.shown:    # ai nói thì chữ ở trên đầu người đó, khuất ngoài màn hình thì thôi
            scene._bubble(ui, self.voice[1], *spots[self.voice[0]])
        referee = next((prop for prop in scene.map.props if prop.npc == "trong_tai"), None)
        if self.call and referee:
            x, y = scene.to_canvas(referee.x, referee.top(scene.assets))
            if 0 < x < 960 and 40 < y < 540:
                scene._bubble(ui, self.call[0], x, y - 22)


def _cast(picture, game_map, assets) -> None:
    """Ảnh toàn cảnh cũng có khán giả, cờ và lửa."""
    rows = [*Crowd(game_map).rows(assets, 1), *((prop.y, 0, prop.picture(assets), prop.rect(assets).topleft, 1) for prop in game_map.props if prop.layer >= 0)]
    for _y, _order, figure, spot, _zoom in sorted(rows, key=lambda entry: entry[:2]):
        picture.blit(figure, spot)


def arena() -> GameMap:
    props = [Prop("props/sign", 440, 612, "gate", (466, 620)),
             Prop("", 498, 598, "npc:trong_tai", (498, 616), data.NPCS["trong_tai"].name, npc="trong_tai")]
    maps.footprints(props)
    for image, x, y, half in (*FURNITURE, *(("cot_rong", x, y, 26) for x, y in PILLARS)):
        props.append(Prop(f"props/{image}", x, y))
        if half:
            props[-1].block = pygame.Rect(x - half, y - 11, half * 2, 12)
    props += [Prop("props/lotus", x, y, sway=True, layer=-1) for x, y in LOTUS]
    return GameMap(data.ARENA_MAP, "Đấu Trường", SIZE, (600, 636), pygame.Rect(8, 56, 1184, 608),
                   [prop.block for prop in props if prop.block] + [pygame.Rect(block) for block in field.LAKE_BLOCKS], props,
                   water_top=64, shore=False, paint=ground, music="bamboo", extra=_cast, lift=40, stage=RING)
