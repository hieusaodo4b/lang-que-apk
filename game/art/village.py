"""Hình cho hai bản đồ Vườn quýt Bá hộ Tèo và Bờ sông luyện võ: nhà, cây, đồ vật, heo, đồ riêng của NPC."""
from __future__ import annotations

import random

import pygame

from . import avatar
from .pen import INK, WHITE, bitmap, clip, curve, ellipse, line, mix, new, outline, poly, ramp, rect, sheet, volume
from .world import BAMBOO, LEAF, STRAW, WOOD, _straw_roof

SOFT = ((-1, -1), (-4, -5))
ORANGE = ((196, 88, 16), (250, 146, 34), (255, 212, 112))
CLAY = ((122, 58, 34), (184, 98, 56), (228, 152, 100))
SACK = ((128, 98, 62), (188, 154, 104), (226, 200, 150))
STEEL = ((74, 78, 90), (136, 142, 154), (212, 218, 224))
STONE = ((110, 106, 112), (164, 160, 162), (212, 208, 204))

# ------------------------------------------------------------ chữ có dấu khắc trên bảng gỗ
LETTERS = {
    "A": (".##.", "#..#", "####", "#..#", "#..#"), "B": ("###.", "#..#", "###.", "#..#", "###."),
    "E": ("###", "#..", "##.", "#..", "###"), "G": (".###", "#...", "#.##", "#..#", ".###"),
    "H": ("#..#", "#..#", "####", "#..#", "#..#"), "K": ("#..#", "#.#.", "##..", "#.#.", "#..#"), "L": ("#..", "#..", "#..", "#..", "###"),
    "N": ("#..#", "##.#", "#.##", "#..#", "#..#"), "O": (".##.", "#..#", "#..#", "#..#", ".##."),
    "Q": (".##.", "#..#", "#..#", "#.#.", ".#.#"), "R": ("###.", "#..#", "###.", "#.#.", "#..#"), "S": (".###", "#...", ".##.", "...#", "###."),
    "T": ("###", ".#.", ".#.", ".#.", ".#."), "U": ("#..#", "#..#", "#..#", "#..#", ".##."),
    "V": ("#.#", "#.#", "#.#", "#.#", ".#."), "Y": ("#.#", "#.#", ".#.", ".#.", ".#."),
}
# chữ -> (chữ gốc, các pixel dấu tính từ góc trên trái của chữ)
ACCENTS = {
    "Ư": ("U", ((4, -1), (4, 0))), "Ờ": ("O", ((4, -1), (4, 0), (1, -3), (2, -2))),
    "Ý": ("Y", ((2, -3), (1, -2))), "Á": ("A", ((2, -3), (1, -2))), "È": ("E", ((0, -3), (1, -2))),
    "Ô": ("O", ((1, -2), (2, -2), (0, -1), (3, -1))), "Ộ": ("O", ((1, -2), (2, -2), (0, -1), (3, -1), (1, 6), (2, 6))),
    "Ệ": ("E", ((1, -2), (0, -1), (2, -1), (1, 6))), "Õ": ("O", ((0, -2), (1, -3), (2, -2), (3, -3))),
    "Ế": ("E", ((1, -2), (0, -1), (2, -1), (3, -3))), "Ề": ("E", ((1, -2), (0, -1), (2, -1), (0, -4), (1, -3))),
    "Ê": ("E", ((1, -2), (0, -1), (2, -1))), "À": ("A", ((1, -3), (2, -2))),
    "Ồ": ("O", ((1, -2), (2, -2), (0, -1), (3, -1), (4, -3), (5, -2))), "Ọ": ("O", ((1, 6), (2, 6))), "Ả": ("A", ((1, -3), (2, -3), (2, -2))),
}


def _letters(text: str):
    """Lần lượt (các pixel của chữ, bề rộng)."""
    for char in text:
        if char == " ":
            yield (), 2
            continue
        base, marks = ACCENTS.get(char, (char, ()))
        rows = LETTERS[base]
        dots = [(x, y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == "#"]
        yield (*dots, *marks), max(len(rows[0]), 1 + max((x for x, _ in marks), default=0))


def sign(first: str, second: str) -> pygame.Surface:
    """Bảng gỗ hai dòng tên khu."""
    widths = [sum(size + 1 for _, size in _letters(text)) - 1 for text in (first, second)]
    width = max(widths) + 14
    frame = new(width, 56)
    volume(frame, lambda s, c: rect(s, c, width // 2 - 3, 2, 6, 52), WOOD, ((-1, 0), (-4, 0)))
    volume(frame, lambda s, c: poly(s, c, (2, 8), (width - 4, 6), (width - 2, 37), (4, 38)), WOOD, ((-1, -1), (-1, -28)))
    line(frame, WOOD[0], 4, 22, width - 5, 21)
    for x, y in ((5, 11), (width - 8, 10), (6, 34), (width - 7, 33)):
        rect(frame, WOOD[0], x, y, 1, 1)
    for text, size, y in ((first, widths[0], 13), (second, widths[1], 28)):
        x = (width - size) // 2
        for dots, step in _letters(text):
            for dx, dy in dots:
                rect(frame, WOOD[0], x + dx, y + dy + 1, 1, 1)
            for dx, dy in dots:
                rect(frame, (255, 248, 226), x + dx, y + dy, 1, 1)
            x += step + 1
    for x in (-6, -3, 4, 7):
        line(frame, LEAF[1], width // 2 + x, 54, width // 2 + x + x // 3, 49)
    return outline(frame)


# ------------------------------------------------------------ nhà
def manor() -> pygame.Surface:
    """Nhà ngói của Bá hộ: mái cong, cột gỗ chân đá, thềm gạch."""
    frame = new(136, 106)
    volume(frame, lambda s, c: rect(s, c, 14, 48, 108, 40), ((190, 172, 132), (240, 228, 194), (255, 250, 228)),
           ((0, 5), (-50, 9)))
    brick = ((136, 58, 42), (190, 92, 66), (226, 140, 106))
    volume(frame, lambda s, c: rect(s, c, 6, 86, 124, 15), brick, ((0, -1), (0, -12)))
    for row, y in enumerate((90, 95)):
        line(frame, brick[0], 7, y, 128, y)
        for x in range(10 + row * 5, 128, 11):
            line(frame, brick[0], x, y, x, y + 4)
    volume(frame, lambda s, c: rect(s, c, 54, 94, 28, 9), brick, ((0, -1), (0, -6)))
    line(frame, brick[0], 55, 99, 80, 99)
    rect(frame, (58, 26, 26), 56, 54, 24, 33)                    # cửa chính hai cánh
    for x in (57, 69):
        volume(frame, lambda s, c: rect(s, c, x, 55, 10, 32), ((84, 34, 28), (134, 58, 40), (176, 92, 62)), ((-1, 0), (-8, 0)))
        rect(frame, (84, 34, 28), x + 2, 58, 6, 11)
        rect(frame, (84, 34, 28), x + 2, 73, 6, 11)
    rect(frame, (250, 206, 92), 66, 71, 1, 2)
    rect(frame, (250, 206, 92), 69, 71, 1, 2)
    for x in (25, 91):                                           # cửa sổ con tiện
        rect(frame, (96, 44, 32), x, 57, 20, 20)
        rect(frame, (58, 34, 34), x + 2, 59, 16, 16)
        for bar in range(x + 3, x + 18, 4):
            rect(frame, (162, 86, 56), bar, 59, 2, 16)
        rect(frame, (162, 86, 56), x + 2, 66, 16, 2)
    for x in (14, 48, 82, 116):
        volume(frame, lambda s, c: rect(s, c, x, 46, 6, 36), ((92, 42, 30), (148, 72, 46), (196, 116, 76)), ((-1, 0), (-4, 0)))
        volume(frame, lambda s, c: rect(s, c, x - 1, 81, 8, 6), STONE, ((0, -1), (0, -4)))
    rect(frame, (90, 50, 44), 12, 47, 112, 3)                    # bóng mái đổ xuống tường

    def tiled(s, c):
        poly(s, c, (26, 12), (110, 12), (121, 38), (133, 42), (130, 49), (6, 49), (3, 42), (15, 38))
    red = ((142, 34, 30), (206, 62, 44), (240, 112, 74))
    roof = volume(frame, tiled, red, ((0, -2), (0, -26)))
    tiles = new(*frame.get_size())
    for x in range(4, 134, 6):                                   # ngói ống chạy dọc, xòe theo mái
        top = 68 + (x - 68) * 0.66
        line(tiles, red[0], int(top), 13, x, 49)
        line(tiles, (232, 98, 66), int(top) + 1, 13, x + 1, 49)
    for y in (20, 28, 36, 43):
        for x in range(5, 132, 6):
            rect(tiles, red[0], x + (y // 4) % 3, y, 3, 1)
    frame.blit(clip(tiles, roof), (0, 0))
    ridge = ((112, 100, 104), (160, 150, 150), (208, 200, 194))
    volume(frame, lambda s, c: (rect(s, c, 24, 8, 88, 6), poly(s, c, (24, 14), (15, 3), (20, 2), (30, 9)),
                                poly(s, c, (112, 14), (121, 3), (116, 2), (106, 9))), ridge, ((0, -1), (0, -4)))
    for side in (-1, 1):                                         # bờ chảy và đầu đao cong lên
        x = 68 + side * 43
        volume(frame, lambda s, c: poly(s, c, (x, 13), (x + side * 11, 38), (x + side * 24, 41), (x + side * 28, 34),
                                        (x + side * 24, 46), (x + side * 9, 42), (x - side * 3, 14)), ridge, ((0, -1), (0, -3)))
    return outline(frame)


def hut() -> pygame.Surface:
    """Chòi tre của lò võ, mái rơm dày."""
    frame = new(112, 92)
    volume(frame, lambda s, c: rect(s, c, 10, 38, 92, 46), BAMBOO_DRY, ((-1, 0), (-88, 0)))
    for x in range(14, 102, 5):
        line(frame, BAMBOO_DRY[0], x, 38, x, 83)
    for y in (50, 72):
        line(frame, (112, 74, 34), 10, y, 101, y, 2)
        line(frame, BAMBOO_DRY[2], 10, y - 1, 101, y - 1)
    rect(frame, (48, 30, 28), 40, 44, 24, 40)
    volume(frame, lambda s, c: rect(s, c, 62, 45, 12, 39), WOOD, ((-1, 0), (-10, 0)))         # cánh cửa mở
    line(frame, WOOD[0], 66, 46, 66, 83)
    line(frame, WOOD[0], 70, 46, 70, 83)
    rect(frame, WOOD[0], 80, 52, 18, 16)
    rect(frame, (58, 38, 34), 82, 54, 14, 12)
    for x in (84, 88, 92):
        rect(frame, BAMBOO_DRY[2], x, 54, 1, 12)
    for x in (8, 35, 74, 99):
        volume(frame, lambda s, c: rect(s, c, x, 36, 5, 51), BAMBOO_DRY, ((-1, 0), (-3, 0)))
        for y in (46, 60, 74):
            line(frame, BAMBOO_DRY[0], x, y, x + 4, y)
    _straw_roof(frame, 7, 38, 2, 110, 12, 57)
    for x in (20, 38, 56, 74, 92):                               # nẹp tre giữ nóc
        line(frame, BAMBOO_DRY[0], x, 3, x, 9, 2)
    return outline(frame)


BAMBOO_DRY = ((130, 90, 40), (196, 150, 76), (234, 200, 124))


# ------------------------------------------------------------ cây trái
def tangerine(fruit: bool = True) -> pygame.Surface:
    """Cây quýt tán tròn; bản không trái dùng khi vừa hái xong."""
    frame = new(76, 82)
    bark = ((84, 50, 32), (138, 90, 54), (186, 136, 88))
    volume(frame, lambda s, c: (poly(s, c, (34, 46), (42, 46), (43, 68), (50, 78), (40, 75), (36, 79), (33, 75), (25, 78), (33, 67)),
                                poly(s, c, (35, 56), (20, 42), (24, 40), (38, 50)),
                                poly(s, c, (41, 56), (55, 42), (51, 40), (38, 50))), bark, ((-1, 0), (-4, 0)))
    green = ((22, 88, 38), (48, 142, 48), (126, 200, 74))
    blobs = ((4, 20, 28, 28), (44, 20, 28, 28), (12, 6, 30, 28), (34, 5, 30, 28), (16, 26, 44, 28), (22, 2, 30, 24))
    crown = volume(frame, lambda s, c: [ellipse(s, c, *blob) for blob in blobs], green, ((-1, -3), (-60, -60)))
    leaves, rng = new(76, 82), random.Random(15)
    for _ in range(230):                                         # lá từng chùm, sáng dần về góc trên trái
        x, y = rng.randrange(3, 73), rng.randrange(2, 54)
        glow = 1 - (x * 0.5 + y) / 86
        tone = mix(green[0], green[2], max(0.0, min(1.0, glow + rng.uniform(-0.28, 0.28))))
        poly(leaves, tone, (x, y), (x + 3, y - 2), (x + 5, y), (x + 2, y + 2))
        leaves.set_at((min(75, x + 1), y), mix(tone, (24, 70, 30), 0.35))
    frame.blit(clip(leaves, crown), (0, 0))
    if fruit:
        for x, y in ((9, 27), (17, 38), (19, 15), (28, 26), (34, 8), (37, 40), (44, 21), (52, 11), (54, 34), (62, 26), (27, 45)):
            dot = new(76, 82)
            volume(dot, lambda s, c: ellipse(s, c, x, y, 8, 8), ORANGE, ((-1, -1), (-4, -4)))
            frame.blit(outline(dot, (120, 52, 18)), (0, 0))
            rect(frame, green[2], x + 3, y - 1, 2, 1)
    return outline(frame)


def peach() -> pygame.Surface:
    """Cây đào nở hoa trước sân."""
    frame = new(66, 70)
    bark = (92, 54, 42)
    for points, width in ((((32, 66), (34, 54), (28, 42), (32, 30)), 5), (((30, 46), (18, 38), (12, 26)), 3),
                          (((31, 38), (44, 30), (50, 20)), 3), (((32, 32), (28, 20), (32, 10)), 3),
                          (((42, 32), (54, 34), (58, 30)), 2), (((20, 39), (10, 40), (6, 36)), 2)):
        pygame.draw.lines(frame, bark, False, points, width)
        pygame.draw.lines(frame, (148, 96, 70), False, [(x - 1, y) for x, y in points])
    for x in (26, 38):
        line(frame, bark, 33, 63, x, 67, 2)
    pink, rng = ((214, 64, 112), (246, 122, 160), (255, 196, 214)), random.Random(24)
    for cx, cy, spread in ((12, 24, 9), (6, 36, 5), (30, 11, 11), (50, 19, 10), (57, 31, 6), (40, 28, 7), (22, 32, 6), (20, 14, 7), (42, 9, 7)):
        for _ in range(spread * 3):
            x, y = cx + rng.randint(-spread, spread), cy + rng.randint(-spread, spread) * 3 // 4
            if 2 <= x < 62 and 2 <= y < 60:
                rect(frame, pink[0], x, y + 1, 3, 2)
                rect(frame, rng.choice(pink[1:]), x, y, 3, 2)
                rect(frame, (255, 232, 150), x + 1, y, 1, 1)
    return outline(frame, (92, 32, 52))


def reeds() -> pygame.Surface:
    """Khóm lau sậy mọc mép sông."""
    frame, rng = new(34, 46), random.Random(6)
    for index in range(15):
        base = 7 + index * 20 // 14
        tip = (max(1, min(32, base + (index - 7) * 1.1 + rng.randint(-2, 2))), rng.randint(6, 24))
        for t, x, y in curve((base, 45), (base, 26), tip, 34):
            rect(frame, mix(LEAF[0], LEAF[2], t * 0.9), int(x), int(y), 2 if t < 0.6 else 1, 2)
    for x, y in ((9, 6), (24, 3)):
        line(frame, LEAF[1], x, y + 8, x + 1, 44)
        volume(frame, lambda s, c: rect(s, c, x - 1, y, 3, 9), ((96, 56, 30), (156, 98, 52), (204, 148, 88)), ((-1, 0), (-2, 0)))
    return outline(frame, (30, 88, 40))


# ------------------------------------------------------------ đồ vật vườn quýt
def jars() -> pygame.Surface:
    frame = new(44, 32)
    for x, y in ((2, 3), (19, 8)):
        volume(frame, lambda s, c: (ellipse(s, c, x, y + 3, 21, 18), rect(s, c, x + 5, y + 16, 11, 6)), CLAY, SOFT)
        volume(frame, lambda s, c: ellipse(s, c, x + 3, y, 15, 6), CLAY, ((0, -1), (-2, -3)))
        ellipse(frame, (74, 36, 28), x + 5, y + 1, 11, 4)
        line(frame, CLAY[0], x + 2, y + 10, x + 18, y + 10)
    return outline(frame)


def basket() -> pygame.Surface:
    """Rổ quýt vừa hái."""
    frame = new(38, 36)
    pygame.draw.arc(frame, BAMBOO_DRY[0], (5, 1, 28, 36), 0.1, 3.04, 3)
    pygame.draw.arc(frame, BAMBOO_DRY[2], (6, 2, 26, 34), 0.1, 3.04, 1)
    for x, y in ((6, 11), (14, 8), (22, 10), (10, 14), (18, 14), (25, 14)):
        dot = new(38, 36)
        volume(dot, lambda s, c: ellipse(s, c, x, y, 9, 9), ORANGE, ((-1, -1), (-4, -4)))
        frame.blit(outline(dot, (120, 52, 18)), (0, 0))
    rect(frame, LEAF[1], 16, 7, 4, 2)
    weave = volume(frame, lambda s, c: poly(s, c, (3, 18), (35, 18), (30, 33), (8, 33)), BAMBOO_DRY, ((-1, -1), (-3, -12)))
    lines = new(38, 36)
    for x in range(2, 38, 4):
        line(lines, BAMBOO_DRY[0], x, 18, x + (19 - x) // 5, 33)
    for y in (22, 26, 30):
        line(lines, BAMBOO_DRY[0], 2, y, 36, y)
    frame.blit(clip(lines, weave), (0, 0))
    line(frame, BAMBOO_DRY[2], 3, 18, 34, 18)
    return outline(frame)


def crate() -> pygame.Surface:
    frame = new(32, 30)
    for y in (3, 10, 17, 23):
        volume(frame, lambda s, c: rect(s, c, 2, y, 28, 6), WOOD, ((0, -1), (0, -4)))
    for x in (3, 25):
        volume(frame, lambda s, c: rect(s, c, x, 2, 4, 27), WOOD, ((-1, 0), (-3, 0)))
        for y in (6, 13, 20, 26):
            rect(frame, (236, 226, 200), x + 1, y, 1, 1)
    return outline(frame)


def pig(step: int) -> pygame.Surface:
    """Heo nhà hồng, đuôi xoắn; cùng quy cách với quái: nhìn trái, chân chạm mép dưới."""
    frame, skin = new(44, 32), ((206, 110, 118), (248, 172, 174), (255, 216, 210))
    for x, lift in ((11, step), (17, 1 - step), (27, step), (32, 1 - step)):
        volume(frame, lambda s, c: rect(s, c, x, 22, 5, 9 - lift * 2), skin, ((-1, 0), (-2, 0)))
        rect(frame, (150, 74, 84), x, 29 - lift * 2, 5, 1)
    volume(frame, lambda s, c: (ellipse(s, c, 9, 6, 30, 20), ellipse(s, c, 4, 7, 18, 17)), skin, SOFT)
    volume(frame, lambda s, c: ellipse(s, c, 2, 14, 8, 8), ((206, 96, 110), (240, 142, 150), (255, 190, 190)), ((-1, -1), (-3, -3)))
    rect(frame, (150, 58, 74), 4, 17, 1, 2)
    rect(frame, (150, 58, 74), 7, 17, 1, 2)
    rect(frame, INK, 10, 13, 2, 3)
    rect(frame, WHITE, 10, 13, 1, 1)
    rect(frame, (246, 132, 144), 12, 18, 3, 2)
    volume(frame, lambda s, c: poly(s, c, (13, 9), (17, 2), (21, 9), (17, 12)), skin, ((-1, 0), (-3, -2)))
    line(frame, INK, 11, 23, 9, 22)
    for x, y in ((39, 13), (40, 12), (41, 11), (41, 10), (40, 9), (39, 10), (40, 11 + step)):
        rect(frame, skin[0], x, y, 1, 1)
    return outline(frame)


# ------------------------------------------------------------ đồ tập võ
def sandbag() -> pygame.Surface:
    """Bao cát treo trên cột gỗ chữ L."""
    frame = new(42, 74)
    volume(frame, lambda s, c: rect(s, c, 5, 3, 6, 67), WOOD, ((-1, 0), (-4, 0)))
    volume(frame, lambda s, c: rect(s, c, 1, 8, 36, 5), WOOD, ((0, -1), (0, -3)))
    line(frame, WOOD[1], 11, 23, 20, 13, 3)
    for y in (6, 9, 12):
        line(frame, (236, 222, 180), 4, y, 11, y + 2)
    for y in range(13, 24, 3):                                   # dây xích
        rect(frame, STEEL[1], 27, y, 2, 2)
        rect(frame, STEEL[2], 27, y, 1, 1)
    volume(frame, lambda s, c: (ellipse(s, c, 18, 24, 20, 14), rect(s, c, 18, 31, 20, 20), ellipse(s, c, 18, 43, 20, 16)), SACK, ((-1, -1), (-7, -3)))
    volume(frame, lambda s, c: poly(s, c, (24, 21), (32, 21), (30, 27), (26, 27)), SACK, ((-1, 0), (-3, 0)))
    line(frame, SACK[0], 24, 27, 31, 27)
    for x1, y1, x2, y2 in ((21, 35, 23, 50), (33, 33, 34, 48), (26, 44, 29, 54)):
        line(frame, mix(SACK[0], SACK[1], 0.4), x1, y1, x2, y2)
    for x in (2, 6, 11, 14):
        line(frame, LEAF[1], x, 71, x + (x - 8) // 4, 66)
    return outline(frame)


def dummy() -> pygame.Surface:
    """Mộc nhân: khúc gỗ tròn có ba tay một chân."""
    frame = new(44, 56)
    log = ((102, 62, 34), (162, 108, 60), (212, 158, 100))
    volume(frame, lambda s, c: rect(s, c, 18, 40, 6, 14), log, ((-1, 0), (-4, 0)))
    for x1, y1, x2, y2 in ((15, 22, 3, 25), (27, 19, 40, 13), (27, 32, 38, 42)):
        limb = new(44, 56)
        line(limb, log[1], x1, y1, x2, y2, 4)
        line(limb, log[2], x1, y1 - 1, x2, y2 - 1)
        frame.blit(outline(limb), (0, 0))
    trunk = new(44, 56)
    volume(trunk, lambda s, c: (rect(s, c, 13, 7, 16, 35), ellipse(s, c, 13, 38, 16, 7)), log, ((-1, 0), (-10, 0)))
    ellipse(trunk, (232, 190, 132), 13, 3, 16, 8)
    ellipse(trunk, log[1], 17, 5, 8, 4)
    for y in (16, 30):
        line(trunk, log[0], 13, y, 28, y)
    line(trunk, log[0], 22, 18, 21, 27)
    frame.blit(outline(trunk), (0, 0))
    return outline(frame)


def _weight(frame, x: int, y: int, size: int) -> None:
    volume(frame, lambda s, c: ellipse(s, c, x - size, y - size, size * 2, size * 2), STEEL, ((-1, -1), (-size, -size)))


def rack() -> pygame.Surface:
    """Giá tạ tay ba tầng."""
    frame = new(54, 42)
    for x in (3, 45):
        volume(frame, lambda s, c: rect(s, c, x, 3, 5, 37), WOOD, ((-1, 0), (-3, 0)))
    for y, size in ((10, 4), (21, 5), (33, 5)):
        volume(frame, lambda s, c: rect(s, c, 4, y + size - 1, 46, 3), WOOD, ((0, -1), (0, -2)))
        line(frame, STEEL[1], 16, y, 37, y, 2)
        for x in (15, 38):
            dot = new(54, 42)
            _weight(dot, x, y, size)
            frame.blit(outline(dot), (0, 0))
    return outline(frame)


def barbell(up: bool) -> pygame.Surface:
    """Đòn tạ nằm trên đất; `up` là chếch lên phải."""
    frame = new(48, 30)
    line(frame, STEEL[1], 8, 7, 39, 22, 3)
    line(frame, STEEL[2], 8, 6, 39, 21)
    for x, y in ((8, 7), (39, 22)):
        for shift, size in ((-4, 4), (0, 6), (4, 4)):
            plate = new(48, 30)
            volume(plate, lambda s, c: ellipse(s, c, x + shift - 2, y + shift // 2 - size, 5, size * 2), STEEL, ((-1, 0), (-3, -2)))
            frame.blit(outline(plate), (0, 0))
    return pygame.transform.flip(outline(frame), True, False) if up else outline(frame)


def pier() -> pygame.Surface:
    """Cầu ván có bốn cọc và dây neo."""
    frame = new(58, 58)
    for y in range(10, 50, 6):
        volume(frame, lambda s, c: rect(s, c, 7, y, 34, 5), ((150, 106, 54), (202, 154, 84), (236, 198, 128)), ((0, -1), (0, -3)))
        for x in (11, 36):
            rect(frame, WOOD[0], x, y + 2, 1, 1)
    for x, y in ((4, 2), (38, 2), (4, 34), (38, 34)):
        volume(frame, lambda s, c: rect(s, c, x, y, 6, 21), WOOD, ((-1, 0), (-4, 0)))
        ellipse(frame, (226, 180, 122), x, y - 1, 6, 4)
        line(frame, (236, 222, 180), x, y + 7, x + 5, y + 8)
    for _t, x, y in curve((44, 10), (50, 30), (56, 46), 40):
        frame.set_at((int(x), int(y)), (236, 222, 180))
    return outline(frame)


def sampan() -> pygame.Surface:
    """Xuồng nhỏ không mui."""
    frame = new(62, 26)
    hull = ((92, 54, 28), (156, 100, 52), (208, 152, 90))
    volume(frame, lambda s, c: poly(s, c, (2, 6), (12, 12), (48, 14), (60, 10), (50, 23), (14, 22)), hull, ((0, -2), (0, -7)))
    poly(frame, (84, 50, 32), (6, 7), (16, 5), (48, 8), (56, 10), (47, 13), (13, 11))
    pygame.draw.lines(frame, hull[2], True, ((2, 6), (16, 4), (48, 7), (60, 10), (48, 14), (12, 12)))
    for x in (20, 34):
        line(frame, hull[2], x, 5, x + 3, 13, 3)
    return outline(frame)


# ------------------------------------------------------------ NPC (khung nhân vật 64x84, nhìn trái)
W, H = avatar.W, avatar.H


def face_ba_ho(blink: bool) -> pygame.Surface:
    """Bá hộ Tèo: kính tròn gọng vàng, ria vểnh, chòm râu nhỏ. Mắt luôn lim dim nên không cần chớp."""
    frame = new(W, H)
    line(frame, INK, 18, 35, 23, 36, 2)
    line(frame, INK, 31, 36, 38, 34, 2)
    for x, width in ((17, 8), (29, 10)):
        ellipse(frame, INK, x, 38, width, 9)
        ellipse(frame, (226, 176, 70), x, 38, width, 9)
        ellipse(frame, (54, 58, 78), x + 1, 39, width - 2, 7)
        line(frame, (150, 170, 200), x + 2, 42, x + 4, 40)
    line(frame, (226, 176, 70), 25, 41, 29, 41)
    line(frame, (226, 176, 70), 39, 41, 47, 39)
    line(frame, (62, 44, 44), 25, 48, 18, 46, 2)
    line(frame, (62, 44, 44), 28, 48, 36, 46, 2)
    rect(frame, (188, 84, 78), 25, 50 + blink, 4, 1)
    poly(frame, (62, 44, 44), (25, 52), (29, 52), (27, 56))
    return frame


def face_tu_mom(blink: bool) -> pygame.Surface:
    """Thầy tư móm: kính đen, mày bạc rậm, miệng móm hõm vào."""
    frame = new(W, H)
    for x, width in ((17, 8), (29, 9)):
        poly(frame, (118, 120, 134), (x - 1, 37), (x + width, 34), (x + width + 1, 37), (x, 39))
        line(frame, (236, 238, 244), x, 37, x + width - 1, 35, 2)
        poly(frame, INK, (x, 39), (x + width, 39), (x + width - 1, 45), (x + 2, 46))
        line(frame, (120, 130, 156), x + 2, 41, x + 4, 40)
    line(frame, INK, 24, 40, 30, 40)
    line(frame, INK, 38, 39, 47, 38)
    fold = (196, 124, 74)
    line(frame, fold, 22, 47, 20, 50)
    line(frame, fold, 32, 47, 35, 50)
    line(frame, (150, 78, 60), 24, 50 + blink, 30, 50 + blink)
    line(frame, fold, 25, 52, 29, 52)
    return frame


def hair_tu_mom() -> pygame.Surface:
    """Tóc bạc hai bên mai, đỉnh đầu hói."""
    frame = new(W, H)
    grey = ((112, 114, 128), (174, 178, 190), (232, 234, 240))
    volume(frame, lambda s, c: (ellipse(s, c, 40, 22, 13, 15), ellipse(s, c, 43, 28, 12, 11), ellipse(s, c, 36, 18, 13, 10)), grey, SOFT)
    volume(frame, lambda s, c: ellipse(s, c, 11, 25, 6, 11), grey, ((-1, -1), (-3, -3)))
    for x, y in ((44, 26), (48, 31), (42, 22)):
        line(frame, grey[0], x, y, x + 4, y + 2)
    return outline(frame)


def turban(color, gem) -> pygame.Surface:
    """Khăn xếp: nhiều vòng vải quấn chồng, hở đỉnh đầu, gài ngọc phía trước."""
    frame, cloth = new(W, H), ramp(color)
    volume(frame, lambda s, c: ellipse(s, c, 16, 11, 32, 12), (mix(cloth[0], INK, 0.3), cloth[0], cloth[0]), ((0, -1), (0, -2)))
    for index in range(4):                                       # từng vòng, vòng dưới trùm lên vòng trên
        band = new(W, H)
        spread = index * 0.7
        volume(band, lambda s, c: (ellipse(s, c, 14 - spread, 13 + index * 2, 36 + spread * 2, 12),
                                   ellipse(s, (0, 0, 0, 0), 15 - spread, 9 + index * 2, 34 + spread * 2, 11)), cloth, ((0, -1), (-10, -2)))
        frame.blit(outline(band, cloth[0]), (0, 0))
    volume(frame, lambda s, c: ellipse(s, c, 23, 19, 8, 8), ((168, 108, 24), (246, 200, 74), (255, 240, 168)), ((-1, -1), (-3, -3)))
    ellipse(frame, gem, 25, 21, 4, 4)
    rect(frame, WHITE, 26, 22, 1, 1)
    return outline(frame)


def beret() -> pygame.Surface:
    """Mũ nồi đen của thầy võ."""
    frame, cloth = new(W, H), ((24, 22, 32), (54, 52, 66), (112, 112, 130))
    volume(frame, lambda s, c: (ellipse(s, c, 9, 8, 44, 17), poly(s, c, (14, 18), (48, 18), (47, 27), (15, 27))), cloth, ((-1, -1), (-9, -9)))
    line(frame, cloth[0], 14, 23, 47, 23)
    rect(frame, cloth[1], 31, 5, 3, 4)
    return outline(frame)


def fan() -> pygame.Surface:
    """Quạt giấy trắng xòe trước ngực."""
    frame = new(W, H)
    x, y = 22, 68
    volume(frame, lambda s, c: poly(s, c, (x, y + 2), (x - 15, y - 6), (x - 13, y - 13), (x - 7, y - 17), (x + 1, y - 17), (x + 5, y - 13)),
           ((182, 150, 104), (240, 224, 188), (255, 252, 236)), ((-1, 0), (-9, 0)))
    for dx, dy in ((-13, -7), (-11, -12), (-6, -15), (0, -15), (3, -13)):
        line(frame, (182, 134, 84), x, y + 1, x + dx, y + dy)
    return outline(frame)


def _with_pattern(sheet_surface, marks) -> pygame.Surface:
    """Thêu hoa văn lên áo ở mọi tư thế; chỉ thêu chỗ có vải."""
    for step in range(avatar.COLUMNS):
        for x, y, color in marks:
            spot = (step * W + x, y)
            pixel = sheet_surface.get_at(spot)
            if pixel.a and pixel.r + pixel.g + pixel.b > 200:
                sheet_surface.set_at(spot, color)
    return sheet_surface


def outfit_ba_ho() -> pygame.Surface:
    """Áo gấm xanh thêu chữ thọ tròn."""
    light = (176, 222, 250)
    ring = [(dx, dy) for dx, dy in ((-1, -2), (0, -2), (1, -2), (-2, -1), (2, -1), (-2, 0), (0, 0), (2, 0), (-2, 1), (2, 1), (-1, 2), (0, 2), (1, 2))]
    marks = [(cx + dx, cy + dy, light) for cx, cy in ((33, 58), (30, 69), (37, 72)) for dx, dy in ring]
    return _with_pattern(avatar.outfit("ao_dai", (44, 118, 196), (244, 240, 230), (250, 206, 92)), marks)


def outfit_tu_mom() -> pygame.Surface:
    """Áo bà ba đen của thầy võ, khuy vải trắng."""
    return avatar.outfit("ba_ba", (58, 56, 70), (236, 232, 222), (74, 72, 88))


def outfit_hoc_tro() -> pygame.Surface:
    return avatar.outfit("vai", (122, 84, 58), (74, 58, 52), (210, 60, 52))


# ------------------------------------------------------------ Bảng Vàng Ghi Danh
GILT, SILK = ((168, 104, 20), (244, 186, 48), (255, 240, 160)), ((112, 20, 30), (184, 40, 44), (232, 92, 74))
ROOF = ((120, 40, 28), (196, 78, 44), (240, 140, 84))


def _words(s, text, x, y, color, shade) -> None:
    for dots, step in _letters(text):
        for dx, dy in dots:
            rect(s, shade, x + dx, y + dy + 1, 1, 1)
        for dx, dy in dots:
            rect(s, color, x + dx, y + dy, 1, 1)
        x += step + 1


def _wide(text) -> int:
    return sum(size + 1 for _, size in _letters(text)) - 1


def bang_vang():
    """Bảng Vàng Ghi Danh: mái ngói, khung vàng, nền đỏ, năm hàng tên."""
    s = new(92, 92)
    for x in (12, 74):
        volume(s, lambda t, c: rect(t, c, x, 18, 6, 70), WOOD, ((-1, 0), (-4, 0)))
        volume(s, lambda t, c: ellipse(t, c, x - 4, 83, 14, 8), STONE, SOFT)
    volume(s, lambda t, c: rect(t, c, 14, 24, 64, 50), GILT, ((-1, -1), (-60, -46)))
    volume(s, lambda t, c: rect(t, c, 18, 28, 56, 42), SILK, ((-1, -1), (-52, -38)))
    title = "BẢNG VÀNG"
    _words(s, title, 46 - _wide(title) // 2, 33, GILT[2], SILK[0])
    rect(s, GILT[1], 24, 41, 44, 1)
    for row in range(4):
        y = 45 + row * 6
        tone = (GILT[1], (214, 220, 230), (222, 150, 92), (240, 214, 190))[row]
        rect(s, tone, 23, y, 3, 3)
        rect(s, GILT[2], 29, y + 1, 22 - row * 3, 2)
        rect(s, GILT[2], 60, y + 1, 9, 2)
    volume(s, lambda t, c: poly(t, c, (46, 1), (88, 20), (84, 27), (8, 27), (4, 20)), ROOF, ((-1, -1), (-3, -14)))
    for x in range(12, 84, 7):
        line(s, ROOF[0], 46 + (x - 46) // 3, 7, x, 25)
    volume(s, lambda t, c: ellipse(t, c, 41, 0, 10, 9), GILT, SOFT)
    for x in (3, 81):
        volume(s, lambda t, c: poly(t, c, (x, 20), (x + 8, 20), (x + (0 if x < 9 else 8), 13)), GILT, ((-1, 0), (0, -4)))
    for x in (20, 66):
        volume(s, lambda t, c: ellipse(t, c, x, 72, 7, 8), SILK, SOFT)
        rect(s, GILT[1], x + 3, 80, 1, 5)
    picture = new(92, 108)                    # chừa chỗ trống trên nóc để bảng tên không đè lên mái
    picture.blit(outline(s), (0, 16))
    return picture


# ------------------------------------------------------------ bảng tra cứu
def build() -> dict:
    """Đường dẫn trong assets/ -> hàm vẽ."""
    return {
        "buildings/manor": manor, "buildings/hut": hut,
        "props/tangerine": tangerine, "props/tangerine_picked": lambda: tangerine(False), "props/peach": peach,
        "props/reeds": reeds, "props/jars": jars, "props/basket": basket, "props/crate": crate,
        "props/sandbag": sandbag, "props/sandbag_nau": sandbag, "props/sandbag_trang": sandbag, "props/sandbag_xanh": sandbag, "props/bao_dung": dummy, "props/dummy": dummy, "props/rack": rack,
        "props/barbell_down": lambda: barbell(False), "props/barbell_up": lambda: barbell(True),
        "props/bang_vang": bang_vang, "props/pier": pier, "props/sampan": sampan,
        "props/sign_orchard": lambda: sign("VƯỜN QUÝT", "BÁ HỘ TÈO"),
        "props/sign_dojo": lambda: sign("BỜ SÔNG", "KHU LUYỆN VÕ"),
        "foes/heo_nha": lambda: sheet([pig(0), pig(1)], 2),
        "characters/face/face_ba_ho": lambda: sheet([face_ba_ho(False), face_ba_ho(True)], 2),
        "characters/face/face_tu_mom": lambda: sheet([face_tu_mom(False), face_tu_mom(True)], 2),
        "characters/hair/hair_tu_mom": hair_tu_mom,
        "characters/hair/hair_hoc_tro": lambda: avatar.hair("spiky", (58, 52, 64)),
        "characters/hat/hat_ba_ho": lambda: turban((40, 104, 190), (226, 60, 56)),
        "characters/hat/hat_tu_mom": beret,
        "characters/weapon/weapon_ba_ho": fan,
        "characters/outfit/outfit_ba_ho": outfit_ba_ho,
        "characters/outfit/outfit_tu_mom": outfit_tu_mom,
        "characters/outfit/outfit_hoc_tro": outfit_hoc_tro,
    }
