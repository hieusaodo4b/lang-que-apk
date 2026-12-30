"""Đồ vật ở Gò Ma (bia mộ, nấm mồ, cây khô, đống xương) và 12 hình nhỏ trên các lá bùa."""
from __future__ import annotations

import math

import pygame

from .pen import INK, WHITE, ellipse, line, new, outline, poly, rect, volume

STONE = ((58, 66, 88), (104, 114, 138), (166, 178, 200))
MOSS = ((36, 70, 62), (66, 112, 84), (120, 166, 110))
SOIL = ((40, 40, 52), (70, 68, 76), (112, 106, 108))
BARK = ((38, 32, 46), (72, 60, 74), (118, 102, 112))
BONE = ((150, 144, 138), (212, 206, 192), (248, 244, 230))
GOLD = ((168, 98, 26), (240, 178, 56), (255, 236, 150))
NIGHT = (22, 22, 40)                       # viền của đồ vật ban đêm


def _slab(frame, x: int, y: int, wide: int, tall: int) -> None:
    """Tấm bia đầu tròn."""
    volume(frame, lambda s, c: (ellipse(s, c, x, y, wide, wide), rect(s, c, x, y + wide // 2, wide, tall - wide // 2)), STONE, ((-1, 0), (-wide + 5, -2)))


def bia_mo():
    frame = new(36, 46)
    _slab(frame, 7, 4, 22, 36)
    for y, long in ((16, 10), (21, 12), (26, 8)):         # chữ khắc đã mòn
        line(frame, STONE[0], 18 - long // 2, y, 18 + long // 2, y)
    line(frame, STONE[0], 23, 7, 20, 13)
    volume(frame, lambda s, c: rect(s, c, 3, 38, 30, 6), STONE, ((0, -1), (0, -4)))
    volume(frame, lambda s, c: (ellipse(s, c, 2, 36, 12, 8), ellipse(s, c, 24, 34, 9, 9)), MOSS)
    return outline(frame, NIGHT)


def bia_nga():
    """Tấm bia nứt nghiêng về một bên."""
    frame = new(44, 44)
    volume(frame, lambda s, c: poly(s, c, (9, 40), (14, 12), (20, 6), (30, 8), (35, 16), (31, 40)), STONE, ((-1, -1), (-9, -3)))
    pygame.draw.lines(frame, STONE[0], False, ((27, 8), (23, 17), (28, 23), (22, 31)), 2)
    for y in (19, 25):
        line(frame, STONE[0], 14, y, 20, y + 1)
    volume(frame, lambda s, c: (ellipse(s, c, 3, 34, 16, 9), ellipse(s, c, 25, 35, 15, 8)), MOSS)
    return outline(frame, NIGHT)


def mo_dat():
    """Nấm mồ đắp đất, trước mặt có bia nhỏ và ba nén nhang."""
    frame = new(74, 44)
    volume(frame, lambda s, c: (ellipse(s, c, 3, 8, 68, 44), rect(s, (0, 0, 0, 0), 0, 40, 74, 6)), SOIL, ((-2, -2), (-6, -9)))
    for x, y in ((14, 18), (26, 12), (48, 13), (60, 22), (36, 9)):
        poly(frame, MOSS[1], (x - 3, y + 3), (x - 1, y - 4), (x + 1, y + 2), (x + 4, y - 3), (x + 5, y + 3))
    _slab(frame, 28, 16, 17, 25)
    for y in (24, 28, 32):
        line(frame, STONE[0], 33, y, 40, y)
    for x in (50, 53, 56):
        line(frame, (150, 60, 50), x, 32, x, 40)
        rect(frame, (255, 176, 70), x, 31, 1, 2)
    return outline(frame, NIGHT)


def cay_kho():
    """Cây chết khô, cành khẳng khiu."""
    frame = new(92, 104)

    def limbs(target, color):
        poly(target, color, (38, 100), (42, 70), (40, 44), (45, 40), (51, 46), (52, 72), (58, 100))
        for width, points in ((6, ((44, 52), (30, 34), (16, 28))), (4, ((30, 35), (26, 18), (30, 8))), (3, ((18, 29), (8, 18), (6, 10))),
                              (6, ((48, 50), (60, 32), (74, 28))), (4, ((61, 32), (60, 16), (68, 6))), (3, ((73, 28), (84, 16))), (3, ((27, 20), (18, 12))),
                              (4, ((46, 42), (45, 22), (50, 10)))):
            pygame.draw.lines(target, color, False, points, width)
    volume(frame, limbs, BARK, ((-1, 0), (-3, -1)))
    ellipse(frame, INK, 43, 58, 7, 10)                    # hốc cây
    for x, y in ((38, 98), (54, 99), (30, 101)):
        volume(frame, lambda s, c: ellipse(s, c, x - 6, y - 3, 14, 6), BARK)
    return outline(frame, NIGHT)


def dong_xuong():
    frame = new(36, 20)
    for x1, y1, x2, y2 in ((4, 15, 22, 10), (8, 8, 26, 16)):
        line(frame, BONE[1], x1, y1, x2, y2, 3)
        for x, y in ((x1, y1), (x2, y2)):
            pygame.draw.circle(frame, BONE[1], (x, y - 1), 2)
            pygame.draw.circle(frame, BONE[2], (x, y + 2), 2)
    volume(frame, lambda s, c: (ellipse(s, c, 18, 3, 13, 11), rect(s, c, 21, 11, 7, 5)), BONE)
    for x in (21, 26):
        rect(frame, INK, x, 8, 3, 3)
    return outline(frame, NIGHT)


# ------------------------------------------------------------ hình trên lá bùa
def _song_tien(s):
    for dx, dy in ((0, 0), (7, 5)):
        line(s, (176, 116, 62), 3 + dx, 17 + dy, 14 + dx, 6 + dy, 2)
        poly(s, (214, 232, 246), (17 + dx, 2 + dy), (16 + dx, 9 + dy), (10 + dx, 4 + dy))
        poly(s, (226, 74, 60), (2 + dx, 14 + dy), (6 + dx, 14 + dy), (5 + dx, 19 + dy), (1 + dx, 19 + dy))


def _vong_lua(s):
    for color, box, width in (((206, 62, 34), (1, 6, 24, 17), 4), ((255, 176, 56), (2, 7, 22, 15), 2)):
        pygame.draw.ellipse(s, color, box, width)
    for x, y in ((5, 10), (13, 7), (21, 10), (9, 21), (18, 21)):
        poly(s, (232, 96, 36), (x - 3, y), (x, y - 7), (x + 3, y))
        poly(s, (255, 226, 120), (x - 1, y), (x, y - 4), (x + 2, y))


def _hon_dang(s):
    rect(s, GOLD[1], 9, 3, 8, 3)
    volume(s, lambda t, c: ellipse(t, c, 4, 5, 18, 15), ((150, 30, 36), (222, 62, 52), (255, 150, 110)))
    ellipse(s, (255, 236, 150), 10, 8, 6, 9)
    rect(s, GOLD[1], 9, 19, 8, 2)
    for x in (10, 13, 15):
        line(s, GOLD[0], x, 21, x, 24)


def _sam(s):
    poly(s, (255, 190, 40), (15, 1), (5, 14), (12, 14), (8, 25), (21, 10), (14, 10), (19, 1))
    poly(s, (255, 246, 180), (15, 3), (8, 13), (12, 12), (17, 3))


def _chuong(s):
    rect(s, GOLD[0], 11, 1, 4, 4)
    volume(s, lambda t, c: (ellipse(t, c, 6, 3, 14, 14), rect(t, c, 6, 10, 14, 7), poly(t, c, (6, 14), (20, 14), (23, 21), (3, 21))), GOLD, ((-1, -1), (-5, -3)))
    line(s, GOLD[0], 6, 13, 20, 13)
    rect(s, GOLD[0], 11, 21, 4, 3)


def _hut_mau(s):
    volume(s, lambda t, c: (poly(t, c, (13, 1), (5, 13), (21, 13)), ellipse(t, c, 4, 8, 18, 16)), ((130, 14, 36), (214, 36, 54), (255, 124, 124)), ((-1, -1), (-5, -4)))
    ellipse(s, WHITE, 8, 13, 3, 4)


def _luc(s):
    line(s, (92, 108, 140), 7, 19, 21, 5, 5)
    line(s, (222, 234, 246), 7, 18, 21, 4, 2)
    line(s, GOLD[1], 4, 14, 12, 22, 3)
    line(s, (140, 70, 46), 6, 20, 2, 24, 3)


def _phong(s):
    for color, width in (((70, 150, 196), 4), ((214, 246, 255), 2)):
        for box, start, end in (((3, 3, 16, 10), -1.4, 2.6), ((8, 10, 15, 10), -1.4, 2.4), ((2, 14, 13, 9), -1.6, 2.4)):
            pygame.draw.arc(s, color, box, start, end, width)
        line(s, color, 1, 13, 12, 13, width // 2)
        line(s, color, 5, 20, 17, 20, width // 2)


def _giap(s):
    volume(s, lambda t, c: poly(t, c, (13, 1), (23, 5), (22, 15), (13, 25), (4, 15), (3, 5)), ((38, 78, 150), (78, 138, 220), (170, 214, 255)), ((-1, -1), (-6, -3)))
    rect(s, GOLD[1], 12, 5, 3, 15)
    rect(s, GOLD[1], 7, 9, 13, 3)


def _duong_sinh(s):
    volume(s, lambda t, c: (ellipse(t, c, 3, 4, 11, 11), ellipse(t, c, 12, 4, 11, 11), poly(t, c, (4, 12), (22, 12), (13, 23))),
           ((34, 120, 66), (86, 190, 92), (190, 244, 150)), ((-1, -1), (-4, -3)))
    rect(s, WHITE, 11, 7, 4, 11)
    rect(s, WHITE, 8, 11, 10, 4)


def _nam_cham(s):
    pygame.draw.arc(s, (214, 48, 52), (3, 1, 20, 20), 0, math.pi, 6)
    for x in (3, 17):
        rect(s, (214, 48, 52), x, 10, 6, 7)
        rect(s, (226, 234, 244), x, 17, 6, 6)


def _than_hanh(s):
    poly(s, (150, 86, 48), (7, 5), (15, 5), (15, 14), (24, 17), (24, 22), (7, 22))
    poly(s, (206, 138, 82), (8, 6), (12, 6), (12, 15), (20, 18), (8, 18))
    rect(s, (84, 46, 32), 7, 22, 17, 2)
    for i in range(3):
        line(s, (232, 246, 255), 0, 9 + i * 4, 5, 8 + i * 4, 2)


def _charm(draw):
    def build():
        frame = new(28, 28)
        layer = new(28, 28)
        draw(layer)
        frame.blit(layer, (1, 1))
        return outline(frame)
    return build


def build() -> dict:
    marks = (_song_tien, _vong_lua, _hon_dang, _sam, _chuong, _hut_mau, _luc, _phong, _giap, _duong_sinh, _nam_cham, _than_hanh)
    return {**{f"props/{draw.__name__}": draw for draw in (bia_mo, bia_nga, mo_dat, cay_kho, dong_xuong)},
            **{f"ui/bua{draw.__name__}": _charm(draw) for draw in marks}}