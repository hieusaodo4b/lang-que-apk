"""Hình của những tầng trên cùng Tàng Kinh Các (từ tầng 6): vườn đào, phòng gương, lầu chuông."""
from __future__ import annotations

import math
import random

import pygame

from .pen import INK, WHITE, clip, curve, ellipse, line, mix, new, outline, poly, rect, silhouette, volume

SOFT = ((-1, -1), (-4, -5))
STONE = ((96, 100, 120), (158, 162, 176), (218, 220, 224))
WOOD = ((92, 50, 34), (152, 92, 54), (206, 146, 92))
RED = ((118, 24, 30), (188, 44, 40), (236, 100, 74))
GOLD = ((158, 96, 28), (236, 178, 60), (255, 238, 156))
BRONZE = ((78, 58, 40), (150, 112, 62), (222, 184, 112))
PAPER = ((196, 168, 118), (246, 230, 188), (255, 250, 226))
LEAF = ((28, 92, 62), (62, 152, 84), (150, 210, 116))
PINK = ((206, 84, 128), (246, 146, 176), (255, 214, 224))
SILVER = ((86, 92, 122), (158, 168, 196), (232, 238, 250))


def may(width: int = 90, seed: int = 1, tone=((150, 166, 214), (222, 230, 248), WHITE)):
    """Cụm mây cuộn."""
    high = width * 2 // 5 + 8; s, rng = new(width + 8, high), random.Random(seed)

    def puff(t, c):
        r = random.Random(seed)
        ellipse(t, c, 4, high * 6 // 10, width, high * 4 // 10 - 2)
        for k in range(6):
            size = r.randrange(width // 5, width // 3 + 4); x = 6 + k * (width - size) // 6 + r.randrange(-2, 5); lift = round((1 - abs(k - 2.6) / 3.4) * high * .4)
            ellipse(t, c, x, high * 6 // 10 - lift, size, size * 4 // 5)
    volume(s, puff, tone, ((-1, -2), (-4, -6)))
    clean = new(*s.get_size()); clean.blit(s, (0, 0)); shade = silhouette(s, tone[0]); edge = new(*s.get_size())
    for offset in ((1, 0), (-1, 0), (0, 1), (0, -1)): edge.blit(shade, offset)
    edge.blit(clean, (0, 0))
    return edge


def qua_dao():
    """Quả đào tiên chín, rơi xuống sân."""
    s = new(20, 22)
    volume(s, lambda t, c: (ellipse(t, c, 2, 5, 16, 14), poly(t, c, (6, 15), (14, 15), (10, 21))), ((214, 74, 96), (252, 146, 132), (255, 220, 178)), ((-1, -1), (-4, -4)))
    for _t, x, y in curve((10, 6), (13, 12), (10, 19), 12): rect(s, (226, 96, 108), int(x), int(y), 1, 1)
    volume(s, lambda t, c: poly(t, c, (10, 6), (16, 1), (19, 4), (14, 7)), LEAF, ((-1, -1), (-2, -2))); line(s, WOOD[0], 10, 6, 9, 2)
    return outline(s)


def cay_dao_tien():
    """Cây đào tiên già: thân vặn, tán hoa hồng, quả chín."""
    s, rng = new(132, 136), random.Random(6)

    def trunk(t, c):
        poly(t, c, (54, 132), (60, 112), (52, 92), (60, 72), (72, 72), (70, 90), (80, 112), (86, 132))
        for a, b, d, w in (((62, 92), (44, 80), (30, 60), 6), ((68, 86), (88, 78), (104, 56), 6), ((66, 78), (66, 56), (60, 40), 7)):
            for _k, x, y in curve(a, b, d, 30): pygame.draw.circle(t, c, (int(x), int(y)), max(1, round(w * (1 - _k * .55) / 1.4)))
        poly(t, c, (56, 122), (42, 134), (62, 132)); poly(t, c, (82, 122), (98, 134), (78, 132))
    volume(s, trunk, ((82, 44, 44), (138, 82, 66), (194, 136, 98)), ((-1, 0), (-5, 0)))
    for y in range(82, 128, 9): line(s, (82, 44, 44), 62 + rng.randrange(6), y, 70 + rng.randrange(6), y + 4)
    blobs = ((8, 40, 40, 30), (34, 14, 46, 36), (66, 10, 42, 36), (88, 34, 40, 32), (24, 46, 42, 28), (60, 42, 46, 30), (46, 30, 44, 32))
    for x, y, w, h in blobs:
        volume(s, lambda t, c: [ellipse(t, c, x + dx * w // 5, y + dy, w * 3 // 5, h * 3 // 4) for dx, dy in ((0, 6), (2, 6), (1, 0), (1, 8))], PINK, ((-1, -2), (-6, -8)))
    body = pygame.mask.from_surface(s, 60)
    for _ in range(190):                                       # từng bông hoa
        x, y = rng.randrange(8, 126), rng.randrange(10, 78)
        if body.get_at((x, y)):
            color = rng.choice((PINK[2], PINK[2], PINK[0], (255, 240, 244)))
            rect(s, color, x - 1, y, 3, 1); rect(s, color, x, y - 1, 1, 3)
    for x, y in ((20, 58), (42, 70), (78, 64), (100, 60), (60, 34), (90, 40)):
        ellipse(s, INK, x - 1, y - 1, 11, 11); volume(s, lambda t, c: ellipse(t, c, x, y, 9, 9), ((214, 74, 96), (252, 146, 132), (255, 220, 178)), ((-1, -1), (-3, -3)))
        line(s, LEAF[1], x + 5, y - 1, x + 9, y - 3, 2)
    return outline(s)


def ban_da():
    """Bàn đá bày đào và ấm trà."""
    s = new(66, 46)
    volume(s, lambda t, c: (rect(t, c, 27, 22, 12, 18), ellipse(t, c, 20, 36, 26, 9)), STONE, ((-1, 0), (-5, 0)))
    volume(s, lambda t, c: ellipse(t, c, 3, 14, 60, 20), STONE, ((0, -3), (-6, -7))); ellipse(s, mix(STONE[2], STONE[1], .4), 9, 16, 46, 12)
    for x, y in ((18, 10), (28, 7), (25, 13)): volume(s, lambda t, c: ellipse(t, c, x, y, 10, 10), ((214, 74, 96), (252, 146, 132), (255, 220, 178)), ((-1, -1), (-3, -3)))
    volume(s, lambda t, c: (ellipse(t, c, 40, 10, 13, 11), line(t, c, 52, 15, 57, 11, 2)), ((40, 84, 120), (90, 150, 190), (196, 230, 240)), ((-1, -1), (-3, -3)))
    return outline(s)


def _glass(s, shape_draw, seed: int):
    """Mặt gương: chuyển màu lạnh, vài vệt sáng chéo."""
    w, h = s.get_size(); glass, shape, rng = new(w, h), new(w, h), random.Random(seed)
    for y in range(h): line(glass, mix((92, 104, 168), (206, 226, 248), y / h), 0, y, w, y)
    for x in (rng.randrange(-h // 2, 0), rng.randrange(6, w // 2)):
        poly(glass, (226, 238, 255), (x + h // 2, 0), (x + h // 2 + 7, 0), (x + 7, h), (x, h)); poly(glass, (240, 248, 255), (x + h // 2 + 10, 0), (x + h // 2 + 12, 0), (x + 12, h), (x + 10, h))
    shape_draw(shape, WHITE); s.blit(clip(glass, shape), (0, 0))


def guong_dung():
    """Gương đứng khung vàng chạm mây."""
    s = new(56, 88)
    volume(s, lambda t, c: (poly(t, c, (10, 78), (46, 78), (52, 87), (4, 87)), rect(t, c, 16, 70, 24, 10)), WOOD, ((-1, -1), (-3, -4)))
    volume(s, lambda t, c: (ellipse(t, c, 4, 6, 48, 40), rect(t, c, 4, 26, 48, 50)), GOLD, ((-1, -1), (-3, -4)))
    volume(s, lambda t, c: [ellipse(t, c, x, y, 12, 10) for x, y in ((22, 0), (13, 4), (31, 4), (0, 24), (44, 24), (0, 66), (44, 66))], GOLD, SOFT)
    ellipse(s, INK, 9, 11, 38, 34); rect(s, INK, 9, 28, 38, 44)
    _glass(s, lambda t, c: (ellipse(t, c, 10, 12, 36, 34), rect(t, c, 10, 28, 36, 43)), 3)
    ellipse(s, RED[1], 25, 3, 6, 5)
    return outline(s)


def guong_vo():
    """Gương vỡ: còn khung và mấy mảnh nhọn, mảnh rơi dưới chân."""
    s = new(56, 88); s.blit(guong_dung(), (0, 0))
    hole = new(56, 88); ellipse(hole, (34, 28, 58), 10, 12, 36, 34); rect(hole, (34, 28, 58), 10, 28, 36, 43); s.blit(hole, (0, 0))
    for pts in (((10, 71), (10, 48), (20, 60), (24, 71)), ((46, 71), (46, 52), (38, 62), (32, 71)), ((12, 22), (20, 13), (24, 30), (11, 38)), ((44, 20), (34, 13), (36, 26), (45, 34))):
        poly(s, (168, 190, 232), *pts); pygame.draw.polygon(s, WHITE, pts, 1)
    for x, y in ((2, 82), (22, 83), (44, 81)): poly(s, (206, 226, 248), (x, y + 4), (x + 4, y - 2), (x + 9, y + 4)); line(s, WHITE, x + 4, y - 1, x + 1, y + 3)
    return outline(s)


def den_nguyet():
    """Đèn trăng: quả cầu ngọc phát sáng trên chân bạc."""
    s = new(34, 72)
    volume(s, lambda t, c: (rect(t, c, 15, 28, 4, 38), ellipse(t, c, 7, 62, 20, 9), ellipse(t, c, 10, 26, 14, 7)), SILVER, ((-1, -1), (-2, -3)))
    volume(s, lambda t, c: ellipse(t, c, 5, 4, 24, 24), ((150, 150, 226), (214, 216, 255), WHITE), ((-1, -1), (-6, -6)))
    return outline(s, (40, 34, 74))


def dai_chuong():
    """Đại hồng chung treo trên giá gỗ son."""
    s = new(120, 128)
    for x in (6, 104): volume(s, lambda t, c: (rect(t, c, x, 14, 10, 108), rect(t, c, x - 4, 118, 18, 9)), RED, ((-1, 0), (-5, 0)))
    volume(s, lambda t, c: (rect(t, c, 0, 12, 120, 9), poly(t, c, (0, 12), (8, 2), (112, 2), (120, 12))), WOOD, ((0, -1), (0, -5)))
    for x in range(12, 112, 12): rect(s, GOLD[1], x, 15, 5, 3)
    volume(s, lambda t, c: (rect(t, c, 54, 18, 12, 10), ellipse(t, c, 50, 22, 20, 12)), BRONZE, ((-1, -1), (-3, -3)))

    def bell(t, c):
        ellipse(t, c, 30, 28, 60, 40); poly(t, c, (30, 48), (90, 48), (94, 88), (102, 106), (18, 106), (26, 88)); ellipse(t, c, 18, 98, 84, 16)
    shape = volume(s, bell, BRONZE, ((-3, -1), (-26, -4)))
    band = new(120, 128)
    for y in (50, 53, 84, 87): line(band, BRONZE[0], 10, y, 110, y)
    line(band, BRONZE[2], 10, 51, 60, 51); line(band, BRONZE[2], 10, 85, 60, 85)
    for x in (42, 60, 78): line(band, BRONZE[0], x, 54, x + (x - 60) // 6, 84)
    for y in (59, 66, 73):
        for x in (33, 38, 48, 54, 66, 72, 82, 87): ellipse(band, BRONZE[2], x, y, 3, 3); rect(band, BRONZE[0], x + 1, y + 3, 2, 1)
    s.blit(clip(band, shape), (0, 0))
    ellipse(s, BRONZE[0], 22, 100, 76, 11); ellipse(s, (44, 32, 30), 27, 102, 66, 8)
    volume(s, lambda t, c: ellipse(t, c, 53, 88, 14, 14), GOLD, ((-1, -1), (-4, -4)))
    return outline(s)


def trong_dai():
    """Trống đại trên giá, mặt trống vẽ mặt trời."""
    s = new(78, 88)
    for x in (10, 60): volume(s, lambda t, c: poly(t, c, (x, 40), (x + 7, 40), (x + (13 if x > 30 else 1), 86), (x + (4 if x > 30 else -8), 86)), WOOD, ((-1, 0), (-4, 0)))
    volume(s, lambda t, c: ellipse(t, c, 6, 4, 66, 66), RED, ((-1, -2), (-5, -7)))
    for k in range(20):
        a = k * math.tau / 20; rect(s, GOLD[1], round(38 + 30 * math.cos(a)), round(36 + 30 * math.sin(a)), 3, 3)
    volume(s, lambda t, c: ellipse(t, c, 13, 11, 52, 52), PAPER, ((-1, -1), (-10, -12)))
    for k in range(12):
        a = k * math.tau / 12; line(s, (206, 138, 70), 39 + 9 * math.cos(a), 37 + 9 * math.sin(a), 39 + 17 * math.cos(a), 37 + 17 * math.sin(a), 2)
    pygame.draw.circle(s, (206, 138, 70), (39, 37), 7); pygame.draw.circle(s, (206, 138, 70), (39, 37), 21, 1)
    return outline(s)


def build() -> dict:
    return {f"props/{draw.__name__}": draw for draw in (qua_dao, cay_dao_tien, ban_da, guong_dung, guong_vo, den_nguyet, dai_chuong, trong_dai)}
