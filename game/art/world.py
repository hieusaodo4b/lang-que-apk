"""Sprite bối cảnh làng quê: gạch nền, nhà cửa, cây cối, ô đất, cây trồng."""
from __future__ import annotations

import random
from math import pi, sin

import pygame

from .pen import (CLEAR, INK, bitmap, carve, clip, curve, ellipse, line, mix, new, outline, poly,
                  ramp, rect, sheet, volume)

STRAW = ((150, 98, 34), (206, 152, 56), (242, 202, 98))
WOOD = ((92, 56, 32), (150, 98, 52), (196, 142, 82))
BAMBOO = ((60, 122, 40), (112, 178, 56), (188, 226, 104))
LEAF = ((24, 96, 40), (62, 160, 52), (152, 218, 84))


# ------------------------------------------------------------ gạch nền 32x32
def _speckle(base, spots, seed, size=32, count=70):
    rng = random.Random(seed)
    tile = new(size, size)
    tile.fill(base)
    for _ in range(count):
        rect(tile, rng.choice(spots), rng.randrange(size), rng.randrange(size), rng.choice((1, 1, 2)), 1)
    return tile


def tile_grass():
    tile = _speckle((156, 212, 72), ((144, 202, 66), (170, 222, 86), (150, 207, 69)), 3, count=80)
    rng = random.Random(8)
    for _ in range(5):
        x, y = rng.randrange(2, 29), rng.randrange(4, 30)
        for dx, height in ((-1, 2), (0, 3), (1, 2)):
            line(tile, (112, 180, 58), x + dx, y, x + dx, y - height)
    return tile


def tile_sand():
    return _speckle((226, 200, 124), ((216, 188, 110), (234, 210, 138), (220, 193, 116)), 5, count=60)


def tile_path():
    return _speckle((206, 170, 104), ((194, 156, 92), (216, 182, 116), (182, 146, 86)), 6, count=60)


def tile_water():
    """Hai khung hình xếp ngang: sóng nước lăn tăn."""
    frames = []
    for frame in range(2):
        tile = _speckle((40, 130, 220), ((34, 118, 208), (48, 142, 228)), 9, count=60)
        rng = random.Random(4)
        for _ in range(7):
            x = (rng.randrange(32) + frame * 5) % 32
            y, width = rng.randrange(2, 30), rng.randrange(3, 8)
            for i in range(width):
                tile.set_at(((x + i) % 32, y), (126, 206, 250))
            tile.set_at(((x + 1) % 32, y - 1), (226, 246, 255))
        frames.append(tile)
    return sheet(frames, 2)


def tile_hedge():
    """Rặng cây rậm phía xa, 64x48, nối ngang được."""
    tile = new(64, 48)
    rng = random.Random(12)
    for y in range(48):
        shade = mix((34, 116, 44), (156, 212, 72), max(0.0, (y - 14) / 34))
        line(tile, shade, 0, y, 63, y)
    for _ in range(150):
        x, y = rng.randrange(64), rng.randrange(38)
        color = mix(rng.choice(((22, 94, 38), (62, 152, 54), (44, 130, 48))), (156, 212, 72), y / 52)
        for i in range(rng.randrange(2, 6)):
            tile.set_at(((x + i) % 64, min(47, y + i // 2)), color)
    return tile


def edge_grass():
    """Mép cỏ tiếp giáp nền cát, 64x14, nối ngang được."""
    strip = new(64, 14)
    rng = random.Random(21)
    heights = [6 + int(3 * sin(x / 64 * 2 * pi * 3)) + rng.randrange(0, 2)
               for x in range(64)]
    for x, height in enumerate(heights):
        line(strip, (156, 212, 72), x, 0, x, height)
        line(strip, (104, 168, 54), x, height, x, height + 1)
        line(strip, (138, 98, 52), x, height + 2, x, height + 3)
        if x % 3:
            strip.set_at((x, height + 4), (196, 164, 96))
    return strip


def edge_bank():
    """Bờ sông có rễ đất uốn lượn và cỏ, 64x36, nối ngang được."""
    strip = new(64, 36)
    rng = random.Random(33)
    for x in range(64):
        wave = sin(x / 64 * 2 * pi * 2)
        low = 22 + int(4 * wave)
        line(strip, (170, 196, 84), x, 3, x, low)
        line(strip, (126, 176, 60), x, 9 + rng.randrange(3), x, low)
        line(strip, (78, 138, 44), x, low - 3, x, low)
        line(strip, (214, 148, 84), x, low + 1, x, low + 2)
        line(strip, (150, 88, 48), x, low + 3, x, low + 5)
        strip.set_at((x, low + 6), INK)
        if x % 4 < 2:
            strip.set_at((x, low + 8), (190, 232, 255))
    for x in range(0, 64, 3):
        height = rng.randrange(2, 6)
        line(strip, (134, 186, 66), x, 6, x + rng.choice((-1, 0, 1)), 6 - height)
        line(strip, (92, 152, 50), x + 1, 7, x + 1, 7 - height // 2)
    return strip


def fence():
    frame = new(32, 24)
    for y in (8, 15):
        volume(frame, lambda s, c: rect(s, c, 0, y, 32, 3), WOOD, ((0, -1), (0, -2)))
    for x in (3, 19):
        volume(frame, lambda s, c: (rect(s, c, x, 4, 5, 18), poly(s, c, (x, 4), (x + 2, 1), (x + 4, 4))),
               WOOD, ((-1, 0), (-3, 0)))
    return outline(frame)


# ------------------------------------------------------------ cây cối
def _frond(frame, start, bend, tip, colors, wide=6):
    """Một tàu lá có răng cưa."""
    dark, base, light = colors
    steps = 26
    for t, x, y in curve(start, bend, tip, steps):
        span = wide * (1 - abs(2 * t - 0.8) ** 2 * 0.75) if t < 0.95 else 1
        teeth = 1.5 if int(t * steps) % 3 == 0 else 0
        line(frame, dark, int(x), int(y), int(x), int(y + span + 1 - teeth))
        line(frame, base, int(x), int(y - span * 0.5 + teeth), int(x), int(y + span * 0.6 - teeth))
        frame.set_at((max(0, min(frame.get_width() - 1, int(x))),
                      max(0, min(frame.get_height() - 1, int(y - span * 0.2)))), light)


def coconut():
    frame = new(88, 84)
    trunk = ((96, 60, 34), (150, 102, 58), (196, 150, 94))
    volume(frame, lambda s, c: poly(s, c, (40, 34), (47, 34), (49, 74), (54, 81), (34, 81), (39, 74)),
           trunk, ((-1, 0), (-6, 0)))
    for y in range(40, 80, 5):
        line(frame, trunk[0], 38, y, 49, y + 1)
    for bend, tip in (((24, 2), (4, 34)), ((66, 2), (84, 34)), ((28, 18), (12, 52)),
                      ((60, 18), (76, 52)), ((36, -4), (18, 10)), ((54, -4), (72, 10)),
                      ((44, 8), (44, 2))):
        _frond(frame, (44, 26), bend, tip, LEAF)
    for x, y in ((37, 34), (46, 35), (42, 38)):
        volume(frame, lambda s, c: ellipse(s, c, x, y, 7, 7), ((96, 58, 30), (158, 104, 54), (208, 158, 98)))
    return outline(frame)


def bamboo(crackers=True):
    """Bụi tre, treo dây pháo đỏ nếu là tre ở chợ."""
    frame = new(76, 116)
    stems = ((20, 18), (27, 8), (34, 14), (41, 24))
    for x, top in stems:
        volume(frame, lambda s, c: rect(s, c, x, top, 5, 110 - top), BAMBOO, ((-1, 0), (-3, 0)))
        for y in range(top + 8, 108, 13):
            line(frame, BAMBOO[0], x, y, x + 4, y)
            line(frame, BAMBOO[2], x, y + 1, x + 3, y + 1)
    rng = random.Random(7)
    for _ in range(64):
        x, y = rng.randrange(6, 60), rng.randrange(6, 52)
        dx, dy = rng.choice((-1, 1)) * rng.randrange(6, 11), rng.randrange(-1, 5)
        color = rng.choice((LEAF[1], (88, 180, 54), LEAF[0], (128, 204, 72)))
        poly(frame, color, (x, y - 1), (x + dx // 2, y + dy // 2 - 2), (x + dx, y + dy),
             (x + dx // 2, y + dy // 2 + 1))
    for x, top in ((16, 104), (22, 100), (44, 101), (50, 105)):
        line(frame, LEAF[1], x, 112, x + (x - 33) // 6, top, 2)
    if not crackers:
        return outline(frame)
    line(frame, (92, 56, 32), 46, 40, 61, 44, 2)
    line(frame, (236, 210, 120), 60, 44, 60, 86)
    for i, y in enumerate(range(46, 82, 4)):
        for x in (56, 61):
            volume(frame, lambda s, c: rect(s, c, x + i % 2, y, 4, 4),
                   ((150, 20, 28), (224, 40, 42), (255, 120, 90)), ((-1, 0), (-3, 0)))
    rect(frame, (255, 214, 82), 58, 82, 5, 4)
    return outline(frame)


def rock():
    frame = new(36, 24)
    volume(frame, lambda s, c: poly(s, c, (2, 21), (5, 10), (13, 3), (24, 5), (33, 13), (34, 21)),
           ((92, 96, 104), (146, 150, 154), (204, 208, 206)), ((-1, -2), (-6, -7)))
    line(frame, (92, 96, 104), 18, 6, 22, 14)
    line(frame, (92, 96, 104), 22, 14, 19, 19)
    for x, y in ((6, 17), (9, 14), (27, 18)):
        rect(frame, LEAF[1], x, y, 4, 2)
    return outline(frame)


def coop():
    """Sào huyệt Trộm Gà: chuồng gà lợp rơm, bên trong còn nhốt gà."""
    frame = new(88, 76)
    volume(frame, lambda s, c: rect(s, c, 10, 32, 68, 38), WOOD, ((-1, 0), (-1, -30)))
    rect(frame, (52, 34, 36), 15, 38, 58, 28)
    for x, color in ((20, (244, 240, 232)), (39, (222, 140, 62)), (56, (244, 240, 232))):
        volume(frame, lambda s, c: (ellipse(s, c, x, 51, 14, 12), ellipse(s, c, x, 44, 8, 9)),
               (mix(color, (60, 40, 60), 0.3), color, WHITE_WARM), ((-1, -1), (-3, -4)))
        rect(frame, (218, 44, 44), x + 2, 42, 3, 3)
        rect(frame, (250, 176, 50), x - 2, 48, 3, 2)
        rect(frame, INK, x + 2, 47, 1, 2)
    for x in range(14, 76, 7):
        rect(frame, WOOD[2], x, 38, 2, 28)
    for y in (36, 64):
        volume(frame, lambda s, c: rect(s, c, 9, y, 70, 4), WOOD, ((0, -1), (0, -2)))
    _straw_roof(frame, 6, 30, 3, 85, 14, 41)
    return outline(frame)


WHITE_WARM = (255, 252, 240)


def grass_tuft():
    frame = new(34, 36)
    for tip, bend in (((2, 14), (8, 8)), ((9, 4), (12, 12)), ((17, 1), (17, 14)), ((25, 4), (22, 12)),
                      ((32, 14), (26, 8)), ((5, 22), (10, 18)), ((29, 22), (24, 18))):
        for _t, x, y in curve((17, 34), bend, tip, 22):
            rect(frame, LEAF[1], int(x), int(y), 2, 2)
            frame.set_at((int(x), int(y)), LEAF[2])
    return outline(frame, (28, 84, 36))


def noel_tree():
    frame = new(30, 40)
    rect(frame, WOOD[1], 13, 33, 4, 5)
    for y, half in ((23, 12), (15, 10), (8, 7)):
        volume(frame, lambda s, c: poly(s, c, (15, y - 6), (15 + half, y + 11), (15 - half, y + 11)),
               ((16, 84, 50), (32, 132, 66), (86, 186, 94)), ((-1, -1), (-5, -2)))
    for x, y, color in ((10, 18, (255, 80, 80)), (18, 22, (255, 214, 82)), (13, 28, (108, 200, 255)),
                        (21, 31, (255, 80, 80)), (8, 32, (255, 214, 82)), (16, 13, (255, 160, 210))):
        rect(frame, color, x, y, 2, 2)
    for dx, dy in ((0, -2), (0, -1), (-1, 0), (0, 0), (1, 0), (-2, 0), (2, 0), (-1, 1), (1, 1)):
        rect(frame, (255, 226, 96), 15 + dx, 4 + dy, 1, 1)
    return outline(frame)


def lotus():
    frame = new(34, 16)
    for x, y in ((1, 6), (18, 7)):
        ellipse(frame, LEAF[0], x, y, 15, 8)
        ellipse(frame, LEAF[1], x, y, 14, 7)
        line(frame, LEAF[2], x + 3, y + 2, x + 8, y + 2)
    for points in (((14, 9), (11, 4), (15, 3)), ((19, 9), (22, 4), (18, 3)), ((14, 9), (17, 1), (20, 9))):
        poly(frame, (255, 162, 196), *points)
    line(frame, (255, 226, 236), 17, 3, 17, 7)
    return outline(frame, (20, 74, 60))


# ------------------------------------------------------------ nhà cửa
def _straw_roof(frame, top, bottom, left, right, inset, seed):
    rng = random.Random(seed)

    def shape(s, c):
        poly(s, c, (left + inset, top), (right - inset, top), (right, bottom), (left, bottom))
    roof = volume(frame, shape, STRAW, ((0, -3), (0, -(bottom - top) // 2)))
    strokes = new(*frame.get_size())
    middle = (left + right) / 2
    for _ in range((right - left) * 4):
        x, y = rng.randrange(left, right), rng.randrange(top, bottom)
        lean = (x - middle) / (right - left) * 5
        line(strokes, rng.choice((STRAW[0], STRAW[2], (228, 176, 74), (180, 126, 42))),
             x, y, int(x + lean), y + rng.randrange(4, 9))
    frame.blit(clip(strokes, roof), (0, 0))
    volume(frame, lambda s, c: rect(s, c, left + inset - 2, top - 2, right - left - 2 * inset + 4, 4),
           STRAW, ((0, -1), (0, -2)))
    for x in range(left, right, 3):                    # diềm lá trắng xám phía dưới mái
        height = rng.randrange(4, 8)
        rect(frame, rng.choice(((214, 206, 188), (178, 168, 154), (236, 230, 214))), x, bottom, 2, height)
        rect(frame, (112, 98, 88), x + 2, bottom, 1, height - 1)


def _stall(closed: bool, edge=True):
    frame = new(76, 76)
    rect(frame, (66, 42, 34), 11, 34, 54, 24)                    # khoang trong
    rect(frame, (92, 60, 44), 11, 48, 54, 10)
    for x in (9, 36, 64):
        volume(frame, lambda s, c: rect(s, c, x, 32, 4, 40), (WOOD[0], (206, 164, 82), (242, 210, 132)),
               ((-1, 0), (-2, 0)))
    volume(frame, lambda s, c: rect(s, c, 6, 57, 64, 7), (WOOD[0], (206, 164, 82), (242, 210, 132)),
           ((0, -2), (0, -5)))
    for x in range(12, 66, 6):
        line(frame, WOOD[0], x, 58, x, 63)
    rect(frame, (112, 74, 42), 13, 64, 50, 4)
    if closed:                                                   # sạp trống, treo mành tre
        for y in range(36, 54, 3):
            rect(frame, (214, 178, 100), 14, y, 21, 2)
            rect(frame, (196, 158, 84), 41, y, 22, 2)
    else:
        volume(frame, lambda s, c: ellipse(s, c, 13, 44, 16, 14), ((122, 62, 30), (184, 108, 54), (220, 154, 92)))
        for x, y in ((15, 45), (19, 43), (23, 45), (20, 47)):
            ellipse(frame, (232, 78, 52), x, y, 4, 4)
        poly(frame, (90, 170, 226), (38, 46), (50, 44), (52, 51), (40, 54))
        line(frame, (190, 228, 250), 40, 48, 50, 46)
        for x in range(52, 66, 4):
            ellipse(frame, LEAF[1], x, 48, 6, 7)
            rect(frame, LEAF[2], x + 2, 49, 1, 2)
            rect(frame, (240, 240, 226), x + 2, 54, 2, 3)
        ellipse(frame, (222, 60, 48), 46, 52, 6, 6)
        rect(frame, (246, 220, 120), 30, 39, 5, 6)
        rect(frame, (210, 90, 70), 42, 37, 5, 5)
    volume(frame, lambda s, c: ellipse(s, c, 2, 58, 11, 12), ((122, 78, 34), (190, 134, 62), (232, 188, 110)))
    line(frame, WOOD[0], 3, 64, 11, 64)
    _straw_roof(frame, 5, 30, 4, 72, 11, 17 if closed else 19)
    return outline(frame) if edge else frame


def shop():
    """Tiệm tạp hóa: cùng kiểu sạp tranh, thêm lồng đèn và bao gạo."""
    base = _stall(False, edge=False)
    for x in (4, 66):
        volume(base, lambda s, c: ellipse(s, c, x, 38, 8, 9), ((160, 24, 30), (232, 54, 48), (255, 150, 96)))
        rect(base, (255, 214, 82), x + 3, 47, 2, 3)
    volume(base, lambda s, c: ellipse(s, c, 60, 60, 13, 13), ((176, 150, 104), (226, 206, 160), (250, 238, 206)))
    line(base, (196, 60, 50), 64, 66, 69, 66)
    return outline(base)


def htx():
    """Nhà hợp tác xã: mái ngói đỏ, tường vàng kem, lò rèn đỏ lửa."""
    frame = new(116, 104)
    volume(frame, lambda s, c: rect(s, c, 84, 4, 14, 26), ((112, 62, 50), (168, 98, 76), (206, 142, 112)),
           ((-1, 0), (-7, 0)))
    for y in (10, 16, 22):
        line(frame, (112, 62, 50), 84, y, 97, y)
    rect(frame, (126, 116, 120), 82, 3, 18, 4)
    volume(frame, lambda s, c: rect(s, c, 9, 46, 98, 48), ((196, 160, 98), (242, 222, 166), (255, 244, 208)),
           ((0, 4), (-40, 8)))
    for x in (8, 52, 104):
        volume(frame, lambda s, c: rect(s, c, x, 46, 5, 46), WOOD, ((-1, 0), (-3, 0)))
    rect(frame, WOOD[0], 17, 56, 28, 22)                         # cửa sổ
    rect(frame, (88, 172, 226), 19, 58, 24, 18)
    line(frame, (196, 234, 252), 21, 73, 33, 59, 2)
    line(frame, WOOD[1], 31, 58, 31, 75, 2)
    line(frame, WOOD[1], 19, 67, 42, 67, 2)
    rect(frame, (54, 34, 34), 58, 56, 45, 37)                    # cửa chính
    volume(frame, lambda s, c: rect(s, c, 76, 68, 24, 24), ((82, 76, 84), (128, 120, 126), (172, 166, 170)))
    ellipse(frame, (40, 20, 20), 80, 72, 16, 18)
    poly(frame, (232, 78, 34), (81, 89), (82, 79), (86, 83), (88, 73), (92, 82), (95, 78), (95, 89))
    poly(frame, (255, 206, 74), (84, 89), (86, 83), (88, 79), (91, 84), (92, 89))
    rect(frame, (74, 76, 88), 61, 80, 13, 4)                     # đe
    rect(frame, (52, 52, 62), 65, 84, 5, 8)
    volume(frame, lambda s, c: rect(s, c, 4, 92, 108, 9), ((104, 100, 110), (154, 150, 158), (198, 194, 198)),
           ((0, -2), (0, -6)))
    for x in range(12, 110, 12):
        line(frame, (104, 100, 110), x, 93, x, 100)
    for x, color in ((18, (232, 82, 60)), (26, (250, 206, 84)), (34, (108, 190, 96))):
        rect(frame, color, x, 84, 6, 8)
        rect(frame, mix(color, (255, 255, 255), 0.5), x + 1, 85, 1, 5)
    roof = volume(frame, lambda s, c: poly(s, c, (22, 18), (94, 18), (113, 50), (3, 50)),
                  ((150, 34, 30), (216, 62, 44), (244, 108, 70)), ((0, -2), (0, -20)))
    tiles = new(*frame.get_size())
    for row, y in enumerate(range(18, 52, 6)):
        for x in range(-4 + (row % 2) * 4, 118, 8):
            pygame.draw.arc(tiles, (150, 34, 30), (x, y - 5, 9, 10), 3.3, 6.1, 1)
            tiles.set_at((max(0, min(115, x + 3)), y), (255, 160, 112))
    frame.blit(clip(tiles, roof), (0, 0))
    volume(frame, lambda s, c: rect(s, c, 19, 14, 78, 6), ((130, 28, 26), (190, 50, 38), (236, 104, 72)),
           ((0, -2), (0, -4)))
    volume(frame, lambda s, c: rect(s, c, 42, 44, 32, 13), WOOD, ((0, -1), (0, -9)))
    carve(frame, "HTX", 50, 48, (255, 246, 214), WOOD[0])
    return outline(frame)


def sign(text: str):
    """Bảng gỗ chỉ đường: 'KHU VỰC'."""
    frame = new(44, 52)
    volume(frame, lambda s, c: rect(s, c, 19, 3, 6, 46), WOOD, ((-1, 0), (-4, 0)))
    for y, left, right in ((8, 3, 39), (22, 5, 41)):
        volume(frame, lambda s, c: poly(s, c, (left, y + 1), (right, y), (right, y + 12), (left, y + 13)),
               WOOD, ((-1, -1), (-1, -10)))
        line(frame, WOOD[0], left + 2, y + 9, right - 8, y + 8)
    first, second = text.split()
    carve(frame, first, 12, 12, (255, 248, 226), (70, 40, 24))
    carve(frame, second, 13, 25, (255, 248, 226), (70, 40, 24))
    for x in (13, 16, 26, 29):
        line(frame, LEAF[1], x, 50, x + (x - 21) // 5, 45)
    return outline(frame)


def dock():
    frame = new(36, 54)
    for x in (3, 29):
        rect(frame, WOOD[0], x, 6, 4, 46)
    for y in range(3, 50, 6):
        volume(frame, lambda s, c: rect(s, c, 2, y, 32, 5), ((150, 106, 54), (202, 154, 84), (236, 198, 128)),
               ((0, -1), (0, -3)))
        for x in (5, 29):
            rect(frame, WOOD[0], x, y + 2, 1, 1)
    return outline(frame)


def boat():
    """Xuồng ba lá có mui."""
    frame = new(126, 32)
    volume(frame, lambda s, c: poly(s, c, (2, 12), (22, 17), (104, 17), (124, 10), (108, 27), (20, 28)),
           ((74, 44, 26), (134, 84, 44), (186, 128, 72)), ((0, -3), (0, -9)))
    line(frame, (214, 160, 98), 4, 13, 24, 18)
    line(frame, (214, 160, 98), 24, 18, 104, 18)
    line(frame, (214, 160, 98), 104, 18, 122, 11)
    volume(frame, lambda s, c: (ellipse(s, c, 48, 3, 34, 26), rect(s, CLEAR, 40, 19, 60, 13)),
           ((104, 64, 34), (164, 112, 58), (210, 162, 98)))
    for x in range(54, 80, 5):
        line(frame, (104, 64, 34), x, 5, x, 18)
    ellipse(frame, (56, 34, 26), 76, 8, 6, 11)
    line(frame, WOOD[2], 92, 4, 114, 22, 2)
    return outline(frame)


def well():
    frame = new(40, 46)
    for x in (5, 31):
        volume(frame, lambda s, c: rect(s, c, x, 8, 4, 24), WOOD, ((-1, 0), (-2, 0)))
    volume(frame, lambda s, c: poly(s, c, (8, 3), (32, 3), (39, 12), (1, 12)), STRAW, ((0, -1), (0, -6)))
    line(frame, (236, 222, 180), 20, 12, 20, 24)
    volume(frame, lambda s, c: (rect(s, c, 4, 28, 32, 12), ellipse(s, c, 4, 34, 32, 10)),
           ((96, 96, 110), (148, 148, 160), (198, 198, 206)))
    ellipse(frame, (178, 178, 188), 4, 23, 32, 11)
    ellipse(frame, (32, 78, 130), 8, 25, 24, 7)
    volume(frame, lambda s, c: rect(s, c, 17, 20, 7, 7), WOOD, ((-1, 0), (-4, 0)))
    for x, y in ((8, 35), (18, 38), (27, 34)):
        line(frame, (96, 96, 110), x, y, x + 6, y)
    return outline(frame)


def scarecrow():
    frame = new(40, 52)
    rect(frame, WOOD[1], 19, 18, 3, 32)
    rect(frame, WOOD[1], 4, 25, 32, 3)
    volume(frame, lambda s, c: poly(s, c, (10, 22), (30, 22), (29, 40), (11, 40)),
           ((60, 86, 140), (92, 128, 190), (142, 176, 226)), ((-1, 0), (-8, 0)))
    rect(frame, (222, 92, 70), 22, 31, 5, 5)
    for x in (4, 33):
        for y in (22, 25, 28):
            line(frame, STRAW[2], x, 26, x + (3 if x > 20 else -3), y)
    volume(frame, lambda s, c: ellipse(s, c, 12, 9, 17, 15), ((198, 164, 104), (238, 214, 160), (255, 240, 202)))
    for x in (16, 23):
        rect(frame, INK, x, 15, 2, 2)
    line(frame, INK, 17, 20, 24, 20)
    volume(frame, lambda s, c: poly(s, c, (20, 1), (35, 12), (5, 12)), STRAW, ((-1, -1), (-7, 0)))
    return outline(frame)


# ------------------------------------------------------------ cây trồng 40x44 (ô đất nằm trong farm.py)
def _crop_frame(kind: str, stage: int):
    frame = new(40, 44)
    ground = 40
    if stage == 0:                                               # vừa gieo: các ụ đất và hạt
        for x in (8, 19, 30):
            ellipse(frame, (92, 56, 38), x - 4, ground - 5, 9, 5)
            rect(frame, (246, 226, 150), x - 1, ground - 5, 2, 1)
            rect(frame, (246, 226, 150), x + 1, ground - 3, 1, 1)
        return frame
    if stage == 1:                                               # mầm non
        for x in (8, 19, 30):
            line(frame, LEAF[1], x, ground - 1, x, ground - 7)
            poly(frame, LEAF[2], (x, ground - 6), (x - 5, ground - 10), (x - 1, ground - 9))
            poly(frame, LEAF[1], (x, ground - 6), (x + 5, ground - 10), (x + 1, ground - 9))
        return outline(frame, (24, 78, 34))
    ripe = stage == 3
    if kind == "lua":
        stalk = (222, 186, 70) if ripe else LEAF[1]
        for index, x in enumerate(range(4, 38, 4)):
            top = ground - (25 if ripe else 17) + index % 3 * 2
            line(frame, mix(stalk, (60, 70, 20), 0.3), x, ground - 1, x, top)
            line(frame, stalk, x + 1, ground - 1, x + 1, top)
            line(frame, LEAF[2] if not ripe else (204, 196, 84), x, ground - 8, x - 3, ground - 14)
            if ripe:
                for i in range(5):
                    rect(frame, (250, 214, 92) if i % 2 else (226, 168, 48), x + 1 + i // 2, top + i * 2 - 2, 3, 2)
    elif kind == "rau":
        height = 15 if ripe else 9
        for x in range(4, 38, 5):
            line(frame, LEAF[1], x, ground - 1, x, ground - height)
            for dx, dy in ((-4, 0), (4, -1), (-3, -5), (3, -6)):
                if height + dy > 5:
                    poly(frame, LEAF[2] if dx < 0 else (90, 190, 66), (x, ground - height - dy + 2),
                         (x + dx, ground - height - dy - 2), (x + dx // 2, ground - height - dy + 3))
    elif kind == "ngo":
        for x in (9, 20, 31):
            top = ground - (33 if ripe else 20)
            line(frame, LEAF[1], x, ground - 1, x, top, 2)
            for y in range(ground - 6, top + 3, -7):
                line(frame, LEAF[2], x, y, x - 5, y - 4)
                line(frame, LEAF[1], x + 1, y - 3, x + 6, y - 7)
            if ripe:
                volume(frame, lambda s, c: ellipse(s, c, x, ground - 22, 6, 12),
                       ((206, 142, 32), (250, 208, 70), (255, 238, 150)), ((-1, 0), (-3, -2)))
                line(frame, (200, 110, 60), x + 2, ground - 23, x + 4, ground - 25)
                line(frame, (232, 210, 130), x, top, x - 3, top - 4)
                line(frame, (232, 210, 130), x, top, x + 3, top - 4)
    elif kind in ("cachua", "ot"):
        for x in (11, 29):
            size = 9 if ripe else 6
            line(frame, WOOD[1], x, ground - 1, x, ground - size * 3)
            volume(frame, lambda s, c: (ellipse(s, c, x - size, ground - size * 3, size * 2, size * 2),
                                        ellipse(s, c, x - size + 1, ground - size * 2, size * 2 - 2, size + 5)),
                   LEAF, ((-1, -2), (-4, -6)))
            if ripe and kind == "cachua":
                for dx, dy in ((-6, -20), (1, -23), (3, -14), (-4, -11)):
                    volume(frame, lambda s, c: ellipse(s, c, x + dx, ground + dy, 6, 6),
                           ((176, 26, 28), (236, 62, 46), (255, 150, 120)), ((-1, -1), (-3, -3)))
            elif ripe:
                for dx, dy in ((-6, -20), (0, -22), (5, -17), (-3, -13), (3, -11)):
                    line(frame, (226, 40, 36), x + dx, ground + dy, x + dx - 1, ground + dy + 5, 2)
                    rect(frame, (255, 150, 120), x + dx, ground + dy + 1, 1, 2)
    elif kind == "khoai":                                        # dây khoai, củ nhô lên mặt đất
        for x, y in ((2, 8), (9, 13), (17, 10), (24, 14), (31, 9)):
            poly(frame, (112, 70, 116), (x, ground - y), (x + 9, ground - y), (x + 4, ground - y + 8))
            poly(frame, LEAF[1], (x + 1, ground - y - 1), (x + 8, ground - y - 1), (x + 4, ground - y + 6))
            rect(frame, LEAF[2], x + 3, ground - y, 2, 2)
        if ripe:
            for x in (4, 16, 27):
                volume(frame, lambda s, c: ellipse(s, c, x, ground - 8, 11, 8),
                       ((130, 40, 70), (196, 74, 104), (240, 150, 160)), ((-1, -1), (-3, -3)))
    elif kind == "lac":                                          # bụi lạc, củ quanh gốc
        for x in (12, 27):
            size = 7 if ripe else 6
            for dx in (-size, 0, size - 2):
                line(frame, LEAF[0], x, ground - 2, x + dx // 2, ground - size - 6)
                volume(frame, lambda s, c: ellipse(s, c, x + dx - 4, ground - size - 11 - (dx == 0) * 4, 9, 10),
                       LEAF, ((-1, -1), (-4, -4)))
            if ripe:
                for dx, dy in ((-9, -6), (-2, -5), (5, -6)):
                    volume(frame, lambda s, c: (ellipse(s, c, x + dx, ground + dy, 5, 5),
                                                ellipse(s, c, x + dx + 3, ground + dy + 1, 4, 4)),
                           ((162, 112, 56), (222, 176, 104), (250, 222, 160)), ((-1, -1), (-3, -3)))
                rect(frame, (255, 214, 70), x - 1, ground - 19, 3, 2)
    elif kind == "mia":                                          # khóm mía cao, có đốt
        cane = ((86, 40, 74), (140, 70, 112), (204, 140, 168)) if ripe else ((60, 110, 46), (112, 168, 70), (178, 214, 110))
        for x, top in ((8, 27), (18, 31), (28, 28)) if ripe else ((8, 14), (18, 17), (28, 15)):
            for dx in (-7, 7):
                line(frame, LEAF[1], x + 1, ground - top + 3, x + dx, ground - top - 5)
                line(frame, LEAF[2], x + 1, ground - top + 1, x + dx // 2, ground - top - 7)
            volume(frame, lambda s, c: rect(s, c, x, ground - top, 4, top), cane, ((-1, 0), (-2, 0)))
            for y in range(ground - 5, ground - top, -6):
                line(frame, cane[0], x, y, x + 3, y)
    elif kind == "thanhlong":                                    # leo trụ, cành rủ, trái hồng
        rect(frame, WOOD[1], 18, ground - 26, 5, 26)
        rect(frame, WOOD[2], 18, ground - 26, 2, 26)
        reach = 1 if ripe else 0.62
        for side in (-1, 1):
            for width, drop, lift in ((9, 14, 6), (15, 8, 9)):
                points = [(px, py) for _t, px, py in curve((20, ground - 24), (20 + side * width * reach, ground - 27 - lift),
                                                          (20 + side * width * reach, ground - 24 + drop * reach), 12)]
                for (x1, y1), (x2, y2) in zip(points, points[1:]):
                    line(frame, LEAF[1], int(x1), int(y1), int(x2), int(y2), 3)
                    line(frame, LEAF[2], int(x1), int(y1), int(x2), int(y2))
        if ripe:
            for x, y in ((1, 17), (9, 11), (24, 11), (32, 17)):
                volume(frame, lambda s, c: ellipse(s, c, x, ground - y, 8, 9),
                       ((166, 26, 92), (236, 66, 130), (255, 160, 190)), ((-1, -1), (-3, -4)))
                line(frame, (150, 214, 90), x + 1, ground - y + 2, x - 1, ground - y - 1)
                line(frame, (150, 214, 90), x + 6, ground - y + 2, x + 8, ground - y - 1)
    elif kind == "sen":                                          # lá sen và hoa hồng
        for x, y, width in ((2, 6, 15), (22, 7, 16), (13, 13, 14)):
            line(frame, LEAF[0], x + width // 2, ground - 1, x + width // 2, ground - y)
            volume(frame, lambda s, c: ellipse(s, c, x, ground - y - 2, width, 7), LEAF, ((0, -1), (-2, -4)))
        for x, y in ((10, 22), (28, 26)) if ripe else ((20, 21),):
            line(frame, LEAF[1], x, ground - 8, x, ground - y, 2)
            pink = ((216, 84, 130), (252, 158, 190), (255, 224, 234))
            if ripe:
                volume(frame, lambda s, c: (poly(s, c, (x - 8, ground - y - 3), (x, ground - y + 3), (x - 3, ground - y + 3)),
                                            poly(s, c, (x + 8, ground - y - 3), (x, ground - y + 3), (x + 3, ground - y + 3)),
                                            ellipse(s, c, x - 5, ground - y - 6, 11, 10),
                                            poly(s, c, (x, ground - y - 10), (x - 4, ground - y), (x + 4, ground - y))),
                       pink, ((-1, -1), (-4, -4)))
                rect(frame, (255, 214, 82), x - 1, ground - y - 1, 3, 2)
            else:
                volume(frame, lambda s, c: poly(s, c, (x, ground - y - 7), (x + 4, ground - y), (x, ground - y + 3), (x - 4, ground - y)),
                       pink, ((-1, -1), (-3, -3)))
    elif kind == "bido":                                         # bí đỏ bò sát đất
        for _t, x, y in curve((3, ground - 4), (20, ground - 20), (37, ground - 4), 22):
            rect(frame, LEAF[0], int(x), int(y), 2, 1)
        for x, y in ((6, 12), (19, 17), (32, 12)):
            volume(frame, lambda s, c: ellipse(s, c, x - 6, ground - y - 3, 12, 10), LEAF, ((-1, -1), (-4, -4)))
        if ripe:
            for x, y, width in ((2, 13, 18), (21, 12, 17)):
                volume(frame, lambda s, c: ellipse(s, c, x, ground - y, width, 12),
                       ((176, 82, 20), (240, 140, 40), (255, 206, 110)), ((-1, -1), (-4, -4)))
                for dx in (5, 9, 13):
                    line(frame, (190, 92, 26), x + dx, ground - y + 2, x + dx, ground - y + 10)
                rect(frame, (92, 120, 50), x + width // 2, ground - y - 2, 2, 3)
        else:
            rect(frame, (255, 206, 70), 13, ground - 9, 3, 3)
    else:                                                        # dưa hấu bò sát đất
        for _t, x, y in curve((3, ground - 4), (20, ground - 18), (37, ground - 4), 22):
            rect(frame, LEAF[0], int(x), int(y), 2, 1)
        for x, y in ((5, 9), (13, 14), (22, 14), (31, 9)):
            volume(frame, lambda s, c: ellipse(s, c, x - 4, ground - y - 3, 9, 7), LEAF, ((-1, -1), (-3, -3)))
        if ripe:
            for x, y, width in ((4, 14, 16), (21, 12, 15)):
                volume(frame, lambda s, c: ellipse(s, c, x, ground - y, width, 12),
                       ((22, 92, 40), (58, 150, 60), (134, 204, 104)), ((-1, -1), (-4, -4)))
                for dx in (4, 8, 11):
                    line(frame, (22, 92, 40), x + dx, ground - y + 1, x + dx, ground - y + 10)
    return outline(frame, (44, 58, 24))


def crop(kind: str):
    """4 giai đoạn: vừa gieo, nảy mầm, đang lớn, chín."""
    return sheet([_crop_frame(kind, stage) for stage in range(4)], 4)


def build() -> dict:
    out = {
        "tiles/grass": tile_grass, "tiles/sand": tile_sand, "tiles/path": tile_path,
        "tiles/water": tile_water, "tiles/hedge": tile_hedge, "tiles/edge_grass": edge_grass,
        "tiles/edge_bank": edge_bank,
        "buildings/stall_open": lambda: _stall(False), "buildings/stall_closed": lambda: _stall(True),
        "buildings/shop": shop, "buildings/htx": htx,
        "props/sign": lambda: sign("KHU VỰC"), "props/dock": dock, "props/boat": boat,
        "props/coconut": coconut, "props/bamboo": bamboo, "props/grass_tuft": grass_tuft,
        "props/noel_tree": noel_tree, "props/lotus": lotus, "props/well": well,
        "props/scarecrow": scarecrow, "props/fence": fence,
        "props/grove": lambda: bamboo(False), "props/rock": rock, "props/coop": coop,
    }
    for kind in ("lua", "rau", "ngo", "cachua", "ot", "duahau", "khoai", "lac", "bido", "mia", "thanhlong", "sen"):
        out[f"crops/{kind}"] = lambda k=kind: crop(k)
    return out
