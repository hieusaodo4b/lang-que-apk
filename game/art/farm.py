"""Hình riêng của Nông Trại: nhà gỗ hai tầng, ô đất, bảng gỗ, hoa đá ven đường và thanh công cụ làm vườn."""
from __future__ import annotations

import random

import pygame

from . import village
from .pen import INK, WHITE, clip, ellipse, line, mix, new, outline, poly, rect, volume
from .world import LEAF, STRAW, WOOD

LOG = ((112, 66, 36), (176, 114, 62), (224, 166, 100))
TILE = ((138, 34, 28), (208, 62, 40), (246, 120, 74))
STONE = ((120, 116, 122), (172, 168, 170), (218, 214, 208))
PLOT = (40, 32)                         # cỡ một ô đất, các ô nằm sát nhau


# ------------------------------------------------------------ nhà
def _logs(frame, x: int, y: int, width: int, height: int) -> None:
    """Vách ghép thân gỗ nằm ngang, đầu gỗ thò ra hai bên."""
    for top in range(y, y + height, 7):
        volume(frame, lambda s, c: rect(s, c, x, top, width, 7), LOG, ((0, -1), (0, -5)))
        for end in (x - 2, x + width - 3):
            ellipse(frame, LOG[0], end, top, 6, 7)
            ellipse(frame, LOG[2], end + 1, top + 1, 3, 4)


def _tiles(frame, seed: int, *points) -> None:
    """Mái ngói đỏ theo hình đa giác."""
    roof = volume(frame, lambda s, c: poly(s, c, *points), TILE, ((0, -2), (0, -14)))
    marks = new(*frame.get_size())
    top, bottom = min(y for _, y in points), max(y for _, y in points)
    for row, y in enumerate(range(top + 4, bottom + 5, 5)):
        for x in range(-4 + row % 2 * 4, frame.get_width(), 8):
            pygame.draw.arc(marks, TILE[0], (x, y - 5, 9, 8), 3.3, 6.1, 1)
            if (x * 7 + y * 3 + seed) % 5 == 0:
                rect(marks, (255, 168, 112), x + 3, y - 1, 3, 1)
    frame.blit(clip(marks, roof), (0, 0))


def farmhouse() -> pygame.Surface:
    """Nhà gỗ hai tầng mái ngói đỏ của người chơi, có gác lửng và chái bên phải."""
    frame = new(112, 124)
    _logs(frame, 68, 80, 34, 34)                                  # chái bên phải
    rect(frame, WOOD[0], 78, 88, 16, 15)
    rect(frame, (112, 196, 232), 80, 90, 12, 11)
    line(frame, (220, 246, 255), 81, 99, 88, 91)
    line(frame, WOOD[1], 86, 90, 86, 100)
    _tiles(frame, 2, (62, 66), (92, 66), (109, 84), (62, 84))
    _logs(frame, 12, 66, 60, 49)                                  # tầng dưới
    _logs(frame, 20, 28, 44, 30)                                  # tầng trên
    for x in (24, 46):
        rect(frame, WOOD[0], x, 34, 14, 14)
        rect(frame, (58, 44, 60), x + 2, 36, 10, 10)
        rect(frame, (255, 220, 120), x + 2, 41, 10, 5)
        line(frame, WOOD[1], x + 7, 36, x + 7, 45)
    volume(frame, lambda s, c: rect(s, c, 6, 58, 72, 6), LOG, ((0, -1), (0, -4)))      # sàn ban công
    for x in range(8, 78, 7):
        volume(frame, lambda s, c: rect(s, c, x, 48, 3, 11), LOG, ((-1, 0), (-2, 0)))
    volume(frame, lambda s, c: rect(s, c, 5, 46, 74, 4), LOG, ((0, -1), (0, -3)))
    for x in (11, 70):
        volume(frame, lambda s, c: rect(s, c, x, 62, 5, 53), LOG, ((-1, 0), (-3, 0)))
    volume(frame, lambda s, c: (ellipse(s, c, 28, 78, 28, 26), rect(s, c, 28, 91, 28, 24)), STONE, ((-1, -1), (-3, -3)))      # cửa vòm
    door = ((32, 74, 128), (62, 126, 196), (124, 190, 240))
    volume(frame, lambda s, c: (ellipse(s, c, 31, 81, 22, 22), rect(s, c, 31, 92, 22, 23)), door, ((-1, -1), (-5, -3)))
    for x in (38, 45):
        line(frame, door[0], x, 83, x, 114)
    rect(frame, (255, 214, 82), 48, 99, 2, 3)
    volume(frame, lambda s, c: rect(s, c, 6, 114, 98, 7), STONE, ((0, -2), (0, -5)))
    for x in range(16, 102, 13):
        line(frame, STONE[0], x, 115, x, 120)
    for x in (18, 60):                                            # hai chậu hoa
        volume(frame, lambda s, c: poly(s, c, (x, 107), (x + 9, 107), (x + 7, 114), (x + 2, 114)), ((132, 62, 34), (194, 104, 58), (236, 158, 104)))
        ellipse(frame, LEAF[1], x - 1, 100, 11, 8)
        for dx, dy in ((0, 101), (4, 99), (7, 102)):
            rect(frame, (246, 92, 72), x + dx, dy, 3, 3)
            rect(frame, (255, 220, 110), x + dx + 1, dy + 1, 1, 1)
    _tiles(frame, 0, (26, 5), (58, 5), (76, 31), (8, 31))
    volume(frame, lambda s, c: rect(s, c, 23, 2, 38, 5), TILE, ((0, -1), (0, -3)))
    volume(frame, lambda s, c: rect(s, c, 62, 6, 8, 16), STONE, ((-1, 0), (-4, 0)))      # ống khói
    rect(frame, STONE[0], 61, 5, 10, 3)
    return outline(frame)


# ------------------------------------------------------------ ô đất
def plot(kind: str) -> pygame.Surface:
    """Một ô 40x32, viền cỏ lởm chởm để nhiều ô ghép lại thành ruộng."""
    width, height = PLOT
    frame, rng = new(width, height), random.Random({"dry": 4, "wet": 4, "locked": 9}[kind])
    if kind == "locked":                                          # đất chưa mua: cỏ mọc kín
        frame.fill((92, 150, 38))
        volume(frame, lambda s, c: pygame.draw.rect(s, c, (1, 1, width - 2, height - 2), border_radius=6),
               ((104, 162, 40), (140, 194, 50), (170, 214, 66)), ((0, -3), (0, -15)))
        for _ in range(26):
            x, y = rng.randrange(3, width - 4), rng.randrange(5, height - 3)
            line(frame, rng.choice(((112, 168, 42), (184, 224, 80), (126, 182, 46))), x, y, x + rng.choice((-1, 1)), y - 2)
        return frame
    frame.fill((104, 160, 44))
    dark, base, light = {"dry": ((104, 60, 34), (152, 96, 54), (190, 132, 80)), "wet": ((66, 38, 28), (102, 62, 42), (134, 88, 60))}[kind]
    volume(frame, lambda s, c: pygame.draw.rect(s, c, (2, 2, width - 4, height - 4), border_radius=5), (dark, base, light), ((0, -1), (0, -27)))
    for _ in range(34):                                           # đất cày lổn nhổn
        x, y = rng.randrange(5, width - 9), rng.randrange(6, height - 6)
        size = rng.randrange(2, 5)
        rect(frame, dark, x, y + 1, size, 2)
        rect(frame, rng.choice((light, base)), x, y, size, 1)
    for x in range(1, width, 4):                                  # cỏ lấn vào mép
        for y, way in ((0, 1), (height - 1, -1)):
            line(frame, rng.choice(((104, 160, 44), (142, 196, 58))), x, y, x, y + way * rng.randrange(1, 5))
    for y in range(1, height, 4):
        for x, way in ((0, 1), (width - 1, -1)):
            line(frame, rng.choice(((104, 160, 44), (142, 196, 58))), x, y, x + way * rng.randrange(1, 4), y)
    return frame


def board() -> pygame.Surface:
    """Bảng gỗ bầu dục cắm trên ô đất kế tiếp, chữ "Mua" do game viết đè lên."""
    frame = new(36, 30)
    volume(frame, lambda s, c: rect(s, c, 16, 14, 4, 15), WOOD, ((-1, 0), (-3, 0)))
    volume(frame, lambda s, c: ellipse(s, c, 1, 1, 34, 18), WOOD, ((0, -2), (0, -12)))
    for y, x1, x2 in ((7, 6, 14), (13, 20, 30)):
        line(frame, WOOD[0], x1, y, x2, y)
    return outline(frame)


# ------------------------------------------------------------ hoa, đá ven đường (vẽ thẳng vào nền)
def flowers() -> pygame.Surface:
    frame = new(24, 18)
    for x, y in ((3, 9), (10, 11), (16, 8), (8, 5)):
        ellipse(frame, LEAF[0], x - 2, y, 9, 6)
        ellipse(frame, LEAF[1], x - 1, y, 7, 4)
    for x, y in ((3, 6), (10, 9), (16, 5), (9, 2)):
        ellipse(frame, (150, 34, 30), x - 1, y - 1, 7, 7)
        ellipse(frame, (240, 92, 62), x, y, 5, 5)
        rect(frame, (255, 226, 120), x + 2, y + 2, 1, 1)
    return frame


def pebbles() -> pygame.Surface:
    frame = new(30, 16)
    for x, y, width, height in ((2, 5, 12, 8), (15, 7, 12, 7), (9, 1, 12, 7)):
        ellipse(frame, (112, 146, 70), x - 1, y + 1, width + 2, height + 1)
        ellipse(frame, (190, 194, 172), x, y, width, height)
        ellipse(frame, (238, 238, 220), x + 1, y, width - 3, height - 2)
    return frame


# ------------------------------------------------------------ thanh công cụ, khung 20x20 phóng 2x
def _tool(kind: str) -> pygame.Surface:
    frame = new(20, 20)
    metal = ((92, 100, 118), (164, 174, 190), (232, 238, 244))
    if kind == "dig":                                             # bay xúc đất
        volume(frame, lambda s, c: poly(s, c, (2, 18), (4, 9), (8, 7), (13, 12), (11, 16)), metal, ((-1, -1), (-3, -3)))
        line(frame, metal[0], 9, 11, 12, 8, 2)
        volume(frame, lambda s, c: poly(s, c, (11, 7), (16, 1), (19, 4), (13, 9)), ((150, 38, 30), (228, 74, 48), (255, 156, 110)), ((-1, -1), (-2, -2)))
    elif kind == "seed":                                          # túi hạt giống
        volume(frame, lambda s, c: (ellipse(s, c, 2, 7, 16, 12), poly(s, c, (6, 9), (4, 2), (16, 2), (14, 9))),
               ((30, 70, 140), (58, 118, 206), (130, 186, 250)), ((-1, -1), (-4, -4)))
        rect(frame, (250, 206, 90), 5, 7, 10, 2)
        for x, y in ((8, 12), (11, 11), (10, 14)):
            rect(frame, (255, 232, 150), x, y, 2, 2)
        ellipse(frame, LEAF[2], 9, 0, 5, 3)
    elif kind == "water":                                         # bình tưới
        can = ((158, 96, 20), (238, 172, 48), (255, 226, 130))
        pygame.draw.arc(frame, can[0], (10, 5, 9, 11), -1.5, 1.6, 2)
        volume(frame, lambda s, c: (rect(s, c, 6, 8, 9, 10), ellipse(s, c, 6, 5, 9, 5)), can, ((-1, 0), (-5, -1)))
        line(frame, can[1], 6, 14, 2, 8, 2)
        line(frame, can[0], 0, 7, 4, 6, 2)
        for x, y in ((0, 11), (2, 13), (0, 15)):
            rect(frame, (96, 188, 250), x, y, 1, 2)
    elif kind == "feed":                                          # bao phân bón
        volume(frame, lambda s, c: poly(s, c, (4, 4), (16, 3), (17, 18), (3, 18)), ((150, 142, 128), (226, 220, 204), (255, 252, 240)), ((-1, -1), (-4, -4)))
        rect(frame, (206, 52, 46), 4, 5, 13, 3)
        line(frame, LEAF[0], 10, 16, 10, 11)
        ellipse(frame, LEAF[1], 5, 9, 6, 4)
        ellipse(frame, LEAF[2], 10, 10, 6, 4)
        rect(frame, (130, 88, 50), 7, 15, 7, 2)
    else:                                                         # găng tay thu hoạch
        glove = ((156, 162, 176), (226, 230, 238), WHITE)
        volume(frame, lambda s, c: (pygame.draw.rect(s, c, (4, 7, 11, 9), border_radius=3), *(rect(s, c, x, 2 + abs(x - 8) // 3, 2, 8) for x in (5, 8, 11, 13)),
                                    poly(s, c, (4, 13), (0, 9), (2, 7), (6, 10))), glove, ((-1, -1), (-3, -3)))
        for x in (7, 10):
            line(frame, glove[0], x, 5, x, 9)
        rect(frame, (228, 74, 48), 5, 15, 9, 4)
        rect(frame, (255, 156, 110), 5, 15, 9, 1)
    return outline(frame)


def build() -> dict:
    out = {
        "buildings/farmhouse": farmhouse,
        "tiles/plot_dry": lambda: plot("dry"), "tiles/plot_wet": lambda: plot("wet"), "tiles/plot_locked": lambda: plot("locked"),
        "props/bang_mua": board, "tiles/hoa_do": flowers, "tiles/da_lat": pebbles,
        "props/sign_farm": lambda: village.sign("TRỒNG", "TRỌT"),
    }
    for kind in ("dig", "seed", "water", "feed", "harvest"):
        out[f"ui/lam_{kind}"] = lambda k=kind: _tool(k)
    return out
