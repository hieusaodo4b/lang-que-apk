"""Icon vật phẩm 24x24 và icon giao diện."""
from __future__ import annotations

import pygame

from .pen import (INK, WHITE, bitmap, ellipse, line, mix, new, outline, poly, ramp, rect, volume)
from .world import BAMBOO, LEAF, WOOD

SHIFT = ((-1, -1), (-4, -4))


def _lua(frame, ox=0, oy=0):
    for _i, (x1, y1, x2, y2) in enumerate(((6, 21, 14, 5), (9, 22, 19, 9))):
        line(frame, (150, 160, 52), x1 + ox, y1 + oy, x2 + ox, y2 + oy)
        for step in range(5):
            x = x1 + (x2 - x1) * (0.45 + step * 0.13)
            y = y1 + (y2 - y1) * (0.45 + step * 0.13)
            ellipse(frame, (226, 168, 48), int(x) - 3 + ox, int(y) - 1 + oy, 4, 4)
            ellipse(frame, (255, 220, 100), int(x) + 1 + ox, int(y) - 2 + oy, 4, 4)


def _rau(frame):
    for x, top in ((7, 5), (12, 3), (17, 6)):
        line(frame, (170, 214, 120), 12, 21, x, top + 4, 2)
        volume(frame, lambda s, c: ellipse(s, c, x - 4, top, 8, 10), LEAF, SHIFT)
    rect(frame, (214, 60, 60), 9, 17, 7, 2)


def _ngo(frame):
    volume(frame, lambda s, c: ellipse(s, c, 8, 2, 9, 17), ((206, 142, 32), (250, 208, 70), (255, 238, 150)), SHIFT)
    for y in range(5, 15, 3):
        line(frame, (222, 164, 44), 9, y, 15, y)
    volume(frame, lambda s, c: (poly(s, c, (4, 9), (11, 22), (9, 22)), poly(s, c, (4, 8), (12, 16), (12, 22), (8, 21)),
                                poly(s, c, (20, 8), (12, 16), (12, 22), (16, 21))), LEAF, SHIFT)


def _cachua(frame):
    volume(frame, lambda s, c: ellipse(s, c, 3, 6, 18, 15), ((176, 26, 28), (236, 62, 46), (255, 130, 100)), SHIFT)
    rect(frame, WHITE, 7, 9, 2, 2)
    for tip in ((6, 6), (10, 3), (15, 4), (18, 7), (12, 10)):
        line(frame, LEAF[1], 12, 7, *tip, 2)


def _ot(frame):
    volume(frame, lambda s, c: poly(s, c, (7, 6), (14, 5), (17, 12), (20, 20), (13, 18), (8, 13)),
           ((160, 20, 26), (228, 44, 38), (255, 138, 110)), SHIFT)
    line(frame, LEAF[1], 10, 6, 7, 1, 3)


def _duahau(frame):
    volume(frame, lambda s, c: ellipse(s, c, 2, 4, 20, 17), ((22, 92, 40), (58, 150, 60), (124, 200, 98)), SHIFT)
    for x in (7, 12, 17):
        line(frame, (22, 92, 40), x, 5, x, 19)
    line(frame, WOOD[1], 12, 5, 14, 1, 2)


def _khoai(frame):
    volume(frame, lambda s, c: (ellipse(s, c, 3, 8, 13, 13), ellipse(s, c, 9, 4, 11, 12)),
           ((130, 40, 70), (196, 74, 104), (240, 150, 160)), SHIFT)
    for x, y in ((7, 13), (12, 10), (11, 17), (16, 7)):
        rect(frame, (130, 40, 70), x, y, 2, 1)
    line(frame, LEAF[1], 18, 5, 21, 2, 2)


def _lac(frame):
    for x, y in ((3, 10), (11, 3)):
        volume(frame, lambda s, c: (ellipse(s, c, x, y + 3, 8, 8), ellipse(s, c, x + 3, y, 8, 8)),
               ((162, 112, 56), (222, 176, 104), (250, 222, 160)), SHIFT)
        for dx, dy in ((3, 6), (6, 3), (5, 8), (8, 5)):
            rect(frame, (162, 112, 56), x + dx, y + dy, 1, 1)


def _bido(frame):
    volume(frame, lambda s, c: ellipse(s, c, 2, 7, 20, 14), ((176, 82, 20), (240, 140, 40), (255, 206, 110)), SHIFT)
    for x in (7, 12, 17):
        line(frame, (190, 92, 26), x, 9, x, 19)
    line(frame, (92, 120, 50), 12, 7, 14, 3, 3)


def _mia(frame):
    for x in (4, 10, 16):
        volume(frame, lambda s, c: rect(s, c, x, 3, 5, 18), ((86, 40, 74), (140, 70, 112), (204, 140, 168)),
               ((-1, 0), (-3, 0)))
        for y in (8, 14):
            line(frame, (86, 40, 74), x, y, x + 4, y)
    rect(frame, (240, 220, 150), 3, 11, 19, 2)


def _thanhlong(frame):
    volume(frame, lambda s, c: ellipse(s, c, 4, 5, 16, 17), ((166, 26, 92), (236, 66, 130), (255, 160, 190)), SHIFT)
    for (x1, y1), (x2, y2) in (((6, 10), (2, 6)), ((18, 10), (22, 6)), ((5, 16), (1, 14)), ((19, 16), (22, 14)),
                               ((10, 6), (8, 1)), ((14, 6), (16, 1)), ((12, 12), (9, 9))):
        line(frame, (150, 214, 90), x1, y1, x2, y2, 2)


def _sen(frame):
    pink = ((216, 84, 130), (252, 158, 190), (255, 224, 234))
    for tips in (((1, 10), (12, 20), (7, 20)), ((22, 10), (12, 20), (17, 20)), ((5, 5), (13, 20), (6, 17)),
                 ((18, 5), (11, 20), (18, 17)), ((12, 2), (17, 13), (12, 20), (7, 13))):
        petal = new(24, 24)
        volume(petal, lambda s, c: poly(s, c, *tips), pink, SHIFT)
        frame.blit(outline(petal, (190, 70, 116)), (0, 0))
    rect(frame, LEAF[1], 8, 20, 9, 2)


def _tre(frame):
    for x, top in ((4, 5), (10, 2), (16, 6)):
        volume(frame, lambda s, c: rect(s, c, x, top, 5, 21 - top), BAMBOO, ((-1, 0), (-3, 0)))
        for y in (9, 15):
            line(frame, BAMBOO[0], x, y, x + 4, y)


def _vai(frame):
    volume(frame, lambda s, c: rect(s, c, 3, 8, 18, 12), ((150, 128, 104), (214, 194, 164), (244, 232, 208)), SHIFT)
    ellipse(frame, (244, 232, 208), 3, 4, 18, 8)
    ellipse(frame, (190, 168, 138), 8, 6, 8, 4)
    line(frame, (190, 90, 80), 3, 16, 20, 16)


def _la_dong(frame):
    volume(frame, lambda s, c: poly(s, c, (4, 21), (4, 10), (12, 2), (20, 3), (20, 11), (13, 19)), LEAF, SHIFT)
    line(frame, LEAF[2], 4, 20, 19, 4)
    for x in (8, 12, 16):
        line(frame, LEAF[0], x, 24 - x, x + 3, 25 - x)


def _gao(frame):
    volume(frame, lambda s, c: (ellipse(s, c, 3, 7, 18, 15), rect(s, c, 8, 3, 8, 6)),
           ((176, 150, 104), (226, 206, 160), (250, 238, 206)), SHIFT)
    line(frame, (190, 80, 60), 7, 8, 16, 8, 2)
    for x, y in ((9, 13), (13, 12), (11, 16), (15, 16), (8, 17)):
        rect(frame, WHITE, x, y, 2, 1)


def _phan_bon(frame):
    volume(frame, lambda s, c: rect(s, c, 4, 4, 16, 17), ((62, 100, 60), (104, 156, 88), (166, 206, 130)), SHIFT)
    rect(frame, (240, 236, 210), 7, 9, 10, 8)
    line(frame, LEAF[1], 12, 16, 12, 12)
    line(frame, LEAF[1], 12, 13, 9, 10)
    line(frame, LEAF[1], 12, 13, 15, 10)


def _phan_than(frame):
    volume(frame, lambda s, c: rect(s, c, 4, 4, 16, 17), ((168, 104, 24), (236, 170, 48), (255, 224, 128)), SHIFT)
    rect(frame, (255, 248, 220), 7, 9, 10, 8)
    for x1, y1, x2, y2 in ((12, 10, 12, 16), (9, 13, 15, 13)):       # ngôi sao
        line(frame, (232, 92, 60), x1, y1, x2, y2, 2)
    for x, y in ((3, 2), (20, 5), (19, 19)):                        # lấp lánh
        rect(frame, (255, 255, 210), x, y, 2, 2)


def _banh_chung(frame):
    volume(frame, lambda s, c: rect(s, c, 3, 4, 18, 17), ((26, 88, 44), (62, 140, 62), (132, 194, 98)), SHIFT)
    for offset in (8, 14):
        rect(frame, (252, 232, 170), offset, 4, 2, 17)
        rect(frame, (252, 232, 170), 3, offset, 18, 2)


def _canh_rau(frame):
    ellipse(frame, (226, 236, 240), 2, 7, 20, 9)
    ellipse(frame, (134, 190, 74), 4, 8, 16, 6)
    for x, y in ((7, 9), (11, 11), (14, 9)):
        ellipse(frame, LEAF[0], x, y, 4, 2)
    volume(frame, lambda s, c: poly(s, c, (2, 12), (22, 12), (17, 21), (7, 21)),
           ((120, 150, 190), (206, 222, 238), (250, 252, 255)), SHIFT)
    line(frame, (74, 110, 180), 5, 16, 18, 16)
    for x in (8, 13):
        line(frame, (240, 244, 250), x, 5, x + 1, 2)


def _nuoc_dua(frame):
    volume(frame, lambda s, c: poly(s, c, (6, 7), (18, 7), (16, 21), (8, 21)),
           ((190, 40, 56), (246, 92, 96), (255, 176, 164)), SHIFT)
    rect(frame, (236, 246, 250), 6, 5, 13, 2)
    line(frame, (90, 190, 220), 13, 7, 17, 0, 2)
    for x, y in ((10, 11), (13, 15), (11, 18)):
        rect(frame, INK, x, y, 1, 2)


def _quyt(frame):
    volume(frame, lambda s, c: ellipse(s, c, 3, 6, 18, 16), ((196, 88, 16), (250, 146, 34), (255, 212, 112)), SHIFT)
    rect(frame, WHITE, 7, 9, 2, 2)
    for x, y in ((12, 17), (16, 13), (9, 14), (14, 10)):
        rect(frame, (222, 112, 22), x, y, 1, 1)
    line(frame, WOOD[0], 12, 7, 13, 3, 2)
    volume(frame, lambda s, c: poly(s, c, (13, 5), (18, 1), (22, 3), (17, 7)), LEAF, SHIFT)


def _nuoc_quyt(frame):
    volume(frame, lambda s, c: poly(s, c, (6, 7), (18, 7), (16, 21), (8, 21)),
           ((206, 104, 18), (252, 166, 48), (255, 220, 130)), SHIFT)
    rect(frame, (236, 246, 250), 6, 5, 13, 2)
    line(frame, (92, 176, 74), 9, 7, 6, 0, 2)
    ellipse(frame, (250, 146, 34), 13, 2, 9, 9)                      # lát quýt cài miệng ly
    ellipse(frame, (255, 226, 150), 15, 4, 5, 5)


def _khoai_nuong(frame):
    volume(frame, lambda s, c: ellipse(s, c, 2, 7, 20, 14), ((70, 38, 34), (122, 68, 56), (178, 112, 90)), SHIFT)
    ellipse(frame, (250, 176, 62), 6, 9, 13, 8)
    ellipse(frame, (255, 222, 120), 8, 10, 7, 4)
    for x in (8, 14):
        line(frame, (240, 244, 250), x, 5, x + 1, 2)


def _keo_lac(frame):
    volume(frame, lambda s, c: poly(s, c, (2, 12), (11, 5), (22, 10), (13, 19)),
           ((150, 84, 28), (222, 146, 60), (255, 206, 120)), SHIFT)
    for x, y in ((7, 11), (11, 8), (12, 13), (16, 10), (13, 16), (9, 14)):
        rect(frame, (252, 232, 184), x, y, 2, 2)


def _plate(frame):
    volume(frame, lambda s, c: ellipse(s, c, 1, 10, 22, 12), ((150, 166, 190), (226, 234, 244), WHITE), SHIFT)
    ellipse(frame, (206, 216, 230), 4, 12, 16, 7)


def _cucai_kho(frame):
    """Nồi đất kho củ cải."""
    volume(frame, lambda s, c: (rect(s, c, 0, 12, 24, 3), poly(s, c, (2, 12), (22, 12), (19, 22), (5, 22))), ((96, 44, 30), (170, 88, 56), (224, 144, 96)), SHIFT)
    ellipse(frame, (112, 56, 24), 3, 8, 18, 7)
    for x, y in ((4, 7), (10, 5), (15, 8), (9, 9)):
        ellipse(frame, (206, 150, 76), x, y + 1, 6, 4)
        ellipse(frame, (250, 226, 170), x, y, 6, 4)
    for x, y in ((8, 7), (14, 6), (17, 11)):
        rect(frame, LEAF[1], x, y, 2, 1)


def _khoaitay_chien(frame):
    """Hộp giấy đỏ cắm khoai chiên."""
    for x, top, tone in ((5, 5, 0), (8, 1, 1), (11, 3, 0), (14, 0, 1), (17, 4, 0)):
        rect(frame, (222, 156, 40), x, top, 3, 14)
        rect(frame, ((250, 208, 84), (255, 228, 128))[tone], x, top, 2, 14)
    volume(frame, lambda s, c: poly(s, c, (3, 10), (8, 12), (15, 12), (21, 10), (18, 23), (6, 23)), ((150, 26, 30), (226, 58, 48), (255, 132, 108)), SHIFT)
    ellipse(frame, (255, 236, 190), 9, 15, 6, 5)


def _huongduong_rang(frame):
    """Đĩa hạt hướng dương rang."""
    _plate(frame)
    for x, y in ((9, 5), (4, 9), (13, 9), (8, 13), (16, 13)):
        poly(frame, (58, 48, 56), (x, y + 2), (x + 3, y - 1), (x + 6, y), (x + 6, y + 3), (x + 3, y + 4))
        line(frame, (240, 232, 214), x + 1, y + 2, x + 5, y + 1)
    for x, y in ((1, 4), (18, 5)):                         # hai cánh hoa cho biết là hạt gì
        poly(frame, (255, 206, 48), (x, y), (x + 3, y - 2), (x + 5, y + 1), (x + 2, y + 3))


def _bowl(frame, soup, bits, color):
    """Bát chè: `soup` là màu nước, `bits` là vị trí các miếng."""
    ellipse(frame, (240, 240, 244), 2, 7, 20, 9)
    ellipse(frame, soup, 4, 8, 16, 6)
    volume(frame, lambda s, c: poly(s, c, (2, 12), (22, 12), (17, 21), (7, 21)),
           ((170, 96, 96), (236, 200, 190), (255, 246, 240)), SHIFT)
    line(frame, (206, 70, 74), 5, 16, 18, 16)
    for x, y in bits:
        rect(frame, color, x, y, 3, 2)


def _che_bido(frame):
    _bowl(frame, (236, 160, 60), ((7, 9), (11, 11), (15, 9)), (255, 206, 90))


def _che_sen(frame):
    _bowl(frame, (246, 232, 190), ((7, 9), (11, 11), (15, 10)), (255, 252, 236))
    volume(frame, lambda s, c: poly(s, c, (12, 1), (17, 6), (12, 10), (7, 6)),
           ((216, 84, 130), (252, 158, 190), (255, 224, 234)), SHIFT)


def _duong(frame):
    volume(frame, lambda s, c: (ellipse(s, c, 2, 11, 20, 10), poly(s, c, (4, 15), (12, 3), (20, 15))),
           ((186, 134, 78), (240, 206, 146), (255, 242, 210)), SHIFT)
    for x, y in ((9, 10), (13, 8), (12, 14), (7, 16), (16, 15)):
        rect(frame, WHITE, x, y, 1, 1)


def _egg(colors):
    def draw(frame):
        volume(frame, lambda s, c: (ellipse(s, c, 6, 7, 13, 14), ellipse(s, c, 8, 3, 9, 12)), colors, SHIFT)
        ellipse(frame, WHITE, 9, 7, 3, 4)
    return draw


def _milk(label, cap):
    """Bình sữa thủy tinh; `label` là màu nhãn, `cap` là màu nắp."""
    def draw(frame):
        volume(frame, lambda s, c: (rect(s, c, 6, 10, 12, 12), poly(s, c, (6, 11), (9, 6), (15, 6), (18, 11)), rect(s, c, 9, 3, 6, 5)),
               ((170, 186, 210), (240, 246, 252), WHITE), SHIFT)
        rect(frame, cap, 8, 1, 8, 3)
        rect(frame, label, 6, 13, 12, 5)
        rect(frame, WHITE, 10, 14, 4, 1)
        rect(frame, WHITE, 11, 15, 2, 2)
    return draw


def _trung_chien(frame):
    volume(frame, lambda s, c: ellipse(s, c, 1, 8, 22, 14), ((150, 166, 190), (226, 234, 244), WHITE), SHIFT)
    ellipse(frame, (214, 220, 226), 3, 9, 18, 10)
    for x, y in ((3, 9), (11, 11)):
        ellipse(frame, (255, 255, 250), x, y, 11, 7)
        ellipse(frame, (232, 140, 30), x + 3, y + 1, 5, 5)
        ellipse(frame, (255, 196, 60), x + 3, y + 1, 4, 3)
    line(frame, (90, 176, 70), 14, 9, 18, 7, 2)


def _banh_flan(frame):
    volume(frame, lambda s, c: ellipse(s, c, 1, 13, 22, 9), ((150, 166, 190), (226, 234, 244), WHITE), SHIFT)
    ellipse(frame, (150, 76, 30), 4, 14, 16, 6)
    volume(frame, lambda s, c: (poly(s, c, (7, 7), (17, 7), (19, 17), (5, 17)), ellipse(s, c, 5, 14, 14, 5)),
           ((206, 146, 60), (250, 206, 104), (255, 236, 168)), SHIFT)
    ellipse(frame, (124, 58, 26), 6, 4, 12, 6)
    ellipse(frame, (190, 104, 46), 8, 5, 6, 2)
    for x, y in ((7, 9), (12, 9), (16, 8)):                # nước đường chảy xuống
        line(frame, (150, 76, 30), x, y - 1, x, y + 2)


def _nuoc_thanh_long(frame):
    volume(frame, lambda s, c: poly(s, c, (6, 7), (18, 7), (16, 21), (8, 21)),
           ((166, 26, 92), (236, 86, 150), (255, 180, 206)), SHIFT)
    rect(frame, (236, 246, 250), 6, 5, 13, 2)
    line(frame, (120, 200, 90), 13, 7, 17, 0, 2)
    for x, y in ((10, 11), (13, 14), (11, 17), (14, 10)):
        rect(frame, WHITE, x, y, 1, 1)


def _fish(colors, fin, long=False, whiskers=False, spots=False):
    """Một con cá nhìn ngang, đầu quay trái. `long`: thân thon dài."""
    def draw(frame):
        top, height = (9, 8) if long else (6, 13)
        middle = top + height // 2
        volume(frame, lambda s, c: (poly(s, c, (15, middle), (22, middle - 6), (20, middle), (22, middle + 6))),
               ramp(fin), SHIFT)
        volume(frame, lambda s, c: (poly(s, c, (7, top + 2), (12, top - 3), (16, top + 2)),
                                    poly(s, c, (9, top + height - 2), (13, top + height + 2), (14, top + height - 3))),
               ramp(fin), SHIFT)
        volume(frame, lambda s, c: ellipse(s, c, 1, top, 18, height), colors, ((0, -2), (-2, -height // 2)))
        line(frame, colors[0], 7, top + 2, 7, top + height - 3)
        for x in (10, 13):
            rect(frame, colors[0], x, middle - 1, 1, 2)
        if spots:
            for x, y in ((9, middle - 3), (12, middle + 2), (15, middle - 1)):
                rect(frame, fin, x, y, 2, 2)
        rect(frame, WHITE, 3, middle - 2, 2, 2)
        rect(frame, INK, 3, middle - 1, 1, 1)
        if whiskers:
            line(frame, INK, 2, middle + 2, 0, middle + 6)
            line(frame, INK, 5, middle + 3, 4, middle + 7)
    return draw


def _tep(frame):
    shell = ((186, 96, 70), (240, 156, 116), (255, 214, 184))
    for x, y, size in ((15, 15, 6), (14, 10, 7), (10, 6, 8), (4, 5, 9)):
        volume(frame, lambda s, c: ellipse(s, c, x, y, size, size), shell, SHIFT)
    poly(frame, (226, 110, 80), (15, 19), (12, 22), (19, 22))
    for x in (7, 10, 13):
        line(frame, (186, 96, 70), x, 14, x - 1, 17)
    line(frame, (186, 96, 70), 5, 7, 1, 2)
    line(frame, (186, 96, 70), 7, 6, 6, 1)
    rect(frame, INK, 6, 8, 2, 2)


def _dep_to_ong(frame):
    volume(frame, lambda s, c: (ellipse(s, c, 5, 1, 14, 12), rect(s, c, 6, 7, 12, 10), ellipse(s, c, 6, 11, 12, 12)),
           ((166, 150, 120), (236, 226, 200), (255, 252, 240)), SHIFT)
    ellipse(frame, (206, 190, 156), 9, 16, 6, 4)
    volume(frame, lambda s, c: poly(s, c, (3, 9), (6, 5), (17, 5), (20, 9), (20, 14), (3, 14)),
           ((176, 116, 40), (238, 178, 76), (255, 224, 146)), SHIFT)
    for x, y in ((7, 7), (11, 7), (15, 7), (5, 10), (9, 10), (13, 10), (17, 10), (7, 12), (11, 12), (15, 12)):
        rect(frame, (140, 84, 30), x, y, 2, 1)


def _moi_cau(frame):
    volume(frame, lambda s, c: (rect(s, c, 4, 10, 16, 9), ellipse(s, c, 4, 15, 16, 7)),
           ((104, 116, 132), (166, 180, 196), (224, 234, 242)), ((-1, 0), (-6, 0)))
    ellipse(frame, (104, 116, 132), 4, 7, 16, 7)
    ellipse(frame, (92, 58, 40), 5, 8, 14, 5)
    for points in (((8, 10), (6, 5), (9, 3), (11, 6)), ((14, 10), (13, 6), (16, 4), (18, 7))):
        pygame.draw.lines(frame, (226, 112, 128), False, points, 2)


def _pack(frame, color):
    """Gói mồi có hình lưỡi câu."""
    volume(frame, lambda s, c: rect(s, c, 4, 4, 16, 18), ramp(color), SHIFT)
    for x in range(4, 20, 3):
        rect(frame, WHITE, x, 3, 2, 2)
    pygame.draw.lines(frame, WHITE, False, ((14, 7), (14, 15), (12, 18), (9, 18), (7, 15), (7, 12)), 2)
    rect(frame, WHITE, 6, 13, 4, 1)


def _moi_deo(frame):
    _pack(frame, (110, 180, 90))
    ellipse(frame, (44, 100, 44), 5, 9, 5, 4)


def _moi_thom(frame):
    _pack(frame, (246, 150, 60))
    ellipse(frame, (190, 40, 36), 5, 9, 5, 4)
    for x in (7, 14):
        line(frame, (255, 236, 200), x, 2, x + 1, 0)


def _tra_da(frame):
    volume(frame, lambda s, c: poly(s, c, (5, 4), (19, 4), (17, 21), (7, 21)), ((150, 92, 30), (222, 154, 62), (255, 220, 140)), SHIFT)
    rect(frame, (236, 246, 250), 5, 3, 15, 2)
    for x, y in ((8, 7), (13, 6), (10, 12), (14, 13)):
        rect(frame, (236, 246, 252), x, y, 4, 4)
        rect(frame, (176, 210, 226), x + 2, y + 2, 2, 2)


def _banh_mi(frame):
    volume(frame, lambda s, c: poly(s, c, (1, 15), (5, 9), (18, 3), (23, 6), (20, 13), (7, 20)), ((160, 92, 34), (226, 156, 72), (255, 214, 136)), SHIFT)
    line(frame, LEAF[1], 4, 14, 20, 7, 2)
    line(frame, (222, 74, 60), 6, 15, 19, 9)
    for x, y in ((8, 8), (12, 6), (16, 5)):
        line(frame, (160, 92, 34), x, y, x + 2, y + 2)


def _com_tam(frame):
    volume(frame, lambda s, c: ellipse(s, c, 1, 7, 22, 15), ((150, 166, 190), (226, 234, 244), WHITE), SHIFT)
    ellipse(frame, (250, 248, 236), 4, 8, 13, 9)
    volume(frame, lambda s, c: ellipse(s, c, 11, 6, 10, 8), ((116, 56, 34), (184, 98, 52), (232, 160, 100)), SHIFT)
    ellipse(frame, (255, 255, 250), 6, 12, 8, 6)
    ellipse(frame, (255, 190, 50), 8, 13, 4, 4)
    for y in (15, 17):
        line(frame, (110, 190, 80), 15, y, 19, y - 1, 2)


def _canh_chua(frame):
    _bowl(frame, (232, 128, 62), ((7, 9), (15, 9)), LEAF[1])
    volume(frame, lambda s, c: poly(s, c, (8, 10), (12, 3), (17, 1), (15, 7), (14, 11)),
           ((74, 84, 100), (128, 142, 160), (196, 208, 220)), SHIFT)


def _ca_nuong(frame):
    _fish(((84, 48, 34), (142, 84, 50), (206, 142, 86)), (110, 62, 40), long=True)(frame)
    line(frame, WOOD[2], 0, 19, 23, 6)
    for x in (6, 12):
        line(frame, (240, 244, 250), x, 5, x + 1, 1)


def _ca_kho(frame):
    ellipse(frame, (96, 50, 34), 2, 6, 20, 9)
    ellipse(frame, (176, 84, 34), 4, 7, 16, 6)
    ellipse(frame, (118, 128, 140), 6, 7, 9, 4)
    rect(frame, (228, 44, 38), 14, 9, 3, 1)
    volume(frame, lambda s, c: (rect(s, c, 2, 11, 20, 4), ellipse(s, c, 3, 9, 18, 13)),
           ((92, 46, 32), (156, 86, 56), (208, 138, 96)), SHIFT)
    ellipse(frame, (96, 50, 34), 3, 7, 18, 7)
    ellipse(frame, (186, 92, 38), 4, 8, 16, 5)
    ellipse(frame, (140, 150, 162), 6, 8, 9, 3)
    rect(frame, (228, 44, 38), 15, 9, 3, 1)


def _mang_tre(frame):
    volume(frame, lambda s, c: poly(s, c, (12, 1), (18, 12), (18, 22), (6, 22), (6, 12)),
           ((132, 94, 44), (206, 168, 88), (248, 228, 158)), SHIFT)
    for y in (9, 14, 19):
        poly(frame, (122, 152, 62), (6, y + 2), (12, y - 5), (13, y + 2))
        line(frame, (132, 94, 44), 6, y + 2, 18, y)


def _vo_oc(frame):
    volume(frame, lambda s, c: (ellipse(s, c, 3, 4, 18, 17), poly(s, c, (3, 13), (2, 21), (14, 21))),
           ((142, 78, 22), (226, 146, 44), (255, 212, 112)), SHIFT)
    for x, y, size in ((8, 7, 10), (11, 9, 5)):
        pygame.draw.ellipse(frame, (142, 78, 22), (x, y, size, size), 1)
    ellipse(frame, (92, 48, 26), 4, 15, 7, 5)


def _nanh_heo(frame):
    volume(frame, lambda s, c: poly(s, c, (4, 3), (6, 12), (12, 18), (21, 20), (17, 13), (12, 10), (9, 6)),
           ((178, 156, 116), (244, 234, 206), (255, 252, 240)), SHIFT)
    volume(frame, lambda s, c: ellipse(s, c, 14, 13, 8, 8), ((92, 42, 40), (156, 82, 70), (206, 136, 112)), SHIFT)


def _long_ga(frame):
    volume(frame, lambda s, c: poly(s, c, (5, 19), (5, 11), (11, 4), (20, 1), (19, 10), (13, 17)),
           ((206, 118, 20), (255, 196, 52), (255, 242, 160)), SHIFT)
    line(frame, (170, 96, 24), 2, 22, 17, 5)
    for x, y in ((7, 17), (10, 14), (13, 10)):
        line(frame, (206, 118, 20), x, y, x + 5, y - 1)


def _mang_xao(frame):
    _bowl(frame, (150, 104, 56), ((6, 9), (10, 11), (14, 9)), (248, 228, 158))
    for x, y in ((8, 10), (13, 11), (16, 10)):
        rect(frame, LEAF[1], x, y, 2, 1)
    for x in (8, 14):
        line(frame, (240, 244, 250), x, 5, x + 1, 2)


def _lop(frame):
    """Lợp tre: ống đan nằm nghiêng, miệng có hom."""
    volume(frame, lambda s, c: poly(s, c, (3, 9), (8, 5), (21, 3), (23, 9), (21, 16), (9, 21), (4, 18)), BAMBOO, SHIFT)
    for x in (10, 14, 18):
        line(frame, BAMBOO[0], x, 5, x + 1, 19 - (x - 10) // 2)
    for y in (9, 14):
        line(frame, BAMBOO[2], 5, y + 1, 21, y - 2)
    ellipse(frame, (70, 44, 26), 2, 8, 7, 12)
    for x, y in ((3, 10), (5, 9), (7, 10)):
        line(frame, BAMBOO[2], x, y, 6, 14)


def _oc_dong(frame):
    volume(frame, lambda s, c: (ellipse(s, c, 3, 6, 18, 16), poly(s, c, (10, 8), (17, 1), (20, 11))),
           ((62, 66, 40), (118, 122, 70), (196, 200, 130)), SHIFT)
    for x, y, size in ((8, 8, 11), (12, 6, 7)):
        pygame.draw.ellipse(frame, (62, 66, 40), (x, y, size, size), 1)
    ellipse(frame, (240, 214, 170), 3, 13, 9, 8)
    ellipse(frame, (96, 64, 46), 5, 15, 5, 5)


def _cua_dong(frame):
    shell = ((112, 64, 28), (186, 120, 54), (244, 190, 110))
    for x, way in ((5, -1), (18, 1)):                            # chân cua
        for y in (13, 16, 19):
            line(frame, shell[0], x, y, x + way * 4, y + 2, 2)
    for x, tip in ((1, 4), (16, 19)):                            # hai càng
        volume(frame, lambda s, c: ellipse(s, c, x, 2, 7, 8), shell, SHIFT)
        poly(frame, (0, 0, 0, 0), (tip, 1), (tip + 1, 6), (tip - 1, 6))
    line(frame, shell[1], 5, 9, 8, 12, 2)
    line(frame, shell[1], 18, 9, 15, 12, 2)
    volume(frame, lambda s, c: ellipse(s, c, 4, 10, 16, 11), shell, ((-1, -1), (-3, -5)))
    for x in (8, 14):
        rect(frame, WHITE, x, 9, 2, 3)
        rect(frame, INK, x, 10, 2, 1)
    line(frame, shell[0], 9, 17, 14, 17)


def _eel(colors, thick):
    """Mình dài uốn khúc, đầu ở góc trái trên."""
    def draw(frame):
        spots = [(4, 6), (8, 4), (13, 5), (16, 8), (14, 12), (9, 13), (6, 16), (9, 20), (14, 20), (18, 18), (21, 14)]
        for tone, shift, slim in ((colors[0], 0, 0), (colors[1], 0, 1), (colors[2], -1, max(2, thick - 2))):
            for index, (x1, y1) in enumerate(spots[:-1]):
                x2, y2 = spots[index + 1]
                for step in range(5):
                    size = max(1, round(thick * (1 - index / 16)) - slim)
                    pygame.draw.circle(frame, tone, (round(x1 + (x2 - x1) * step / 5) + shift, round(y1 + (y2 - y1) * step / 5) + shift), size / 2 + .5)
        rect(frame, WHITE, 3, 5, 2, 2)
        rect(frame, INK, 3, 5, 1, 1)
    return draw


def _oc_xao(frame):
    _bowl(frame, (176, 96, 44), ((6, 10), (15, 10)), (96, 170, 70))
    for x in (5, 10, 14):
        volume(frame, lambda s, c: ellipse(s, c, x, 5, 6, 6), ((62, 66, 40), (128, 126, 76), (214, 210, 146)), SHIFT)
        rect(frame, (240, 214, 170), x + 1, 8, 2, 2)
    rect(frame, (228, 44, 38), 9, 10, 4, 1)


def _bun_rieu(frame):
    _bowl(frame, (232, 110, 54), ((6, 11), (15, 11)), (96, 170, 70))
    for y in (8, 10):
        line(frame, (255, 250, 236), 6, y, 12, y - 1)
    ellipse(frame, (206, 128, 74), 11, 6, 6, 5)
    ellipse(frame, (236, 66, 50), 7, 9, 5, 3)
    for x in (8, 14):
        line(frame, (240, 244, 250), x, 4, x + 1, 1)


def _chao_luon(frame):
    _bowl(frame, (250, 240, 206), ((7, 11), (14, 11)), (96, 170, 70))
    for x, y in ((6, 9), (10, 8), (14, 9)):
        line(frame, (134, 82, 44), x, y, x + 3, y - 1, 2)
    for x in (8, 14):
        line(frame, (240, 244, 250), x, 4, x + 1, 1)


def boat_tool():
    """Nút Xuồng trên thanh công cụ ở Bến Thuyền."""
    frame = new(24, 24)
    line(frame, WOOD[2], 19, 1, 12, 11, 2)                       # mái chèo gác trong lòng xuồng
    poly(frame, (84, 50, 32), (1, 9), (6, 7), (17, 7), (22, 9), (18, 14), (5, 14))
    line(frame, WOOD[2], 14, 8, 11, 13, 2)
    volume(frame, lambda s, c: poly(s, c, (0, 9), (5, 13), (18, 13), (23, 9), (19, 20), (5, 20)), WOOD, ((0, -1), (0, -4)))
    return outline(frame)


def _sac(frame):
    _fish(((126, 116, 74), (196, 188, 128), (244, 238, 196)), (166, 128, 70))(frame)
    for x in (8, 11, 14):
        line(frame, (104, 92, 56), x, 8, x, 16)


def _tai_tuong(frame):
    """Mình dẹp cao, vây dài."""
    volume(frame, lambda s, c: poly(s, c, (16, 12), (22, 6), (20, 12), (22, 18)), ramp((104, 96, 84)), SHIFT)
    volume(frame, lambda s, c: (poly(s, c, (6, 5), (12, 1), (18, 6)), poly(s, c, (6, 18), (14, 22), (18, 17))), ramp((104, 96, 84)), SHIFT)
    volume(frame, lambda s, c: ellipse(s, c, 1, 3, 18, 18), ((84, 82, 78), (152, 148, 134), (222, 216, 190)), ((-1, -1), (-3, -7)))
    for x in (8, 11, 14):
        line(frame, (92, 88, 82), x, 7, x, 16)
    rect(frame, WHITE, 3, 9, 2, 2)
    rect(frame, INK, 3, 10, 1, 1)
    line(frame, (226, 160, 60), 6, 17, 5, 22)


def _ho(frame):
    """Cá hô: to, vảy lớn ánh đồng."""
    volume(frame, lambda s, c: poly(s, c, (17, 12), (22, 5), (21, 12), (22, 19)), ramp((176, 60, 46)), SHIFT)
    volume(frame, lambda s, c: (poly(s, c, (8, 5), (12, 1), (17, 6)), poly(s, c, (9, 18), (13, 22), (15, 17))), ramp((176, 60, 46)), SHIFT)
    volume(frame, lambda s, c: ellipse(s, c, 1, 3, 18, 17), ((92, 74, 50), (170, 140, 92), (240, 214, 158)), ((0, -2), (-2, -8)))
    for x, y in ((8, 8), (12, 7), (16, 9), (10, 12), (14, 12), (8, 15), (12, 16)):
        rect(frame, (112, 88, 56), x, y, 2, 2)
    rect(frame, WHITE, 3, 9, 2, 2)
    rect(frame, INK, 3, 10, 1, 1)


FISH = {"ca_ro": _fish(((74, 92, 52), (128, 148, 84), (208, 216, 150)), (94, 104, 60)),
        "ca_loc": _fish(((42, 48, 44), (84, 92, 78), (186, 186, 156)), (52, 58, 50), long=True, spots=True),
        "ca_tre": _fish(((54, 50, 66), (98, 92, 112), (190, 182, 190)), (66, 60, 78), long=True, whiskers=True),
        "ca_chep": _fish(((126, 100, 64), (196, 170, 116), (246, 234, 196)), (206, 104, 62)),
        "ca_lang": _fish(((92, 108, 130), (154, 172, 194), (232, 240, 246)), (112, 128, 156), long=True, whiskers=True),
        "ca_chep_vang": _fish(((206, 104, 20), (255, 180, 44), (255, 238, 150)), (240, 84, 40), spots=True),
        "ca_sac": _sac, "ca_me": _fish(((112, 126, 140), (186, 198, 206), (246, 250, 252)), (150, 150, 160)),
        "ca_tai_tuong": _tai_tuong, "ca_ho": _ho}


def _mutant(draw):
    """Cá biến dị: vảy ngả tím, mắt đỏ, lưng có đốm xanh độc."""
    def make():
        frame, dark, base, light = _wrap(draw)(), (62, 24, 92), (156, 78, 214), (236, 196, 255)
        for x in range(24):
            for y in range(24):
                color = frame.get_at((x, y))
                if color[:3] == WHITE and x < 7:
                    frame.set_at((x, y), (255, 48, 48))
                elif color.a and color[:3] != INK:
                    glow = (color.r * 3 + color.g * 5 + color.b * 2) / 10
                    frame.set_at((x, y), mix(dark, base, glow / 128) if glow < 128 else mix(base, light, (glow - 128) / 128))
        for x, y in ((9, 9), (13, 12), (16, 10)):
            rect(frame, (150, 255, 130), x, y, 2, 2)
        return frame
    return make


def seed_pack(plant):
    """Gói hạt giống 40x40 in hình nông sản đúng từng pixel, không thu nhỏ: thu nhỏ là nhòe. Hình in cao, rộng tối đa 30."""
    frame = new(40, 40)
    rect(frame, (44, 26, 30), 3, 2, 34, 36)
    rect(frame, (253, 240, 208), 4, 3, 32, 34)
    rect(frame, (236, 208, 150), 34, 8, 2, 29)
    rect(frame, (236, 208, 150), 4, 35, 32, 2)
    for color, y, tall in (((206, 66, 52), 3, 5), ((238, 120, 96), 3, 1), ((150, 40, 40), 7, 1)):
        rect(frame, color, 4, y, 32, tall)
    plant = plant.subsurface(plant.get_bounding_rect())
    frame.blit(plant, plant.get_rect(center=(19, 21)) if plant.get_height() < 27 else plant.get_rect(midbottom=(19, 36)))
    return frame


def coin_gold():
    frame = new(24, 24)
    volume(frame, lambda s, c: ellipse(s, c, 2, 2, 20, 20), ((186, 116, 20), (248, 196, 48), (255, 236, 130)), SHIFT)
    ellipse(frame, (206, 140, 28), 5, 5, 14, 14)
    ellipse(frame, (252, 208, 66), 6, 6, 12, 12)
    bitmap(frame, (".###.", "#....", "#....", "#.###", "#...#", ".###."), {"#": (150, 88, 14)}, 10, 9)
    return outline(frame)


def chat_bubble():
    frame = new(28, 26)
    volume(frame, lambda s, c: (pygame.draw.rect(s, c, (2, 2, 24, 17), border_radius=5),
                                poly(s, c, (7, 17), (13, 17), (7, 24))),
           ((24, 122, 196), (62, 178, 240), (156, 226, 255)), ((0, -2), (0, -12)))
    for x in (9, 17):
        rect(frame, (20, 60, 110), x, 7, 2, 4)
    line(frame, (20, 60, 110), 11, 14, 16, 14)
    frame.set_at((10, 13), (20, 60, 110))
    frame.set_at((17, 13), (20, 60, 110))
    return outline(frame)


def droplet():
    frame = new(16, 18)
    volume(frame, lambda s, c: (poly(s, c, (8, 1), (13, 10), (3, 10)), ellipse(s, c, 2, 6, 12, 11)),
           ((24, 104, 196), (66, 168, 244), (170, 226, 255)), ((-1, -1), (-4, -3)))
    return outline(frame)


def quest_mark():
    frame = new(12, 20)
    volume(frame, lambda s, c: (rect(s, c, 4, 2, 5, 10), rect(s, c, 4, 14, 5, 4)),
           ((206, 128, 20), (255, 206, 58), (255, 240, 150)), ((-1, 0), (-3, 0)))
    return outline(frame)


def slot_empty():
    frame = new(24, 24)
    line(frame, (176, 150, 120), 6, 6, 17, 17, 2)
    line(frame, (176, 150, 120), 17, 6, 6, 17, 2)
    return frame


def missing():
    frame = new(24, 24)
    rect(frame, (200, 190, 180), 3, 3, 18, 18)
    bitmap(frame, (".##.", "#..#", "...#", "..#.", "....", "..#."), {"#": INK}, 10, 8)
    return outline(frame)


def _wrap(draw):
    def make():
        frame = new(24, 24)
        draw(frame)
        return outline(frame)
    return make


def build() -> dict:
    produce = {"lua": _lua, "rau": _rau, "ngo": _ngo, "cachua": _cachua, "ot": _ot, "duahau": _duahau,
               "khoai": _khoai, "lac": _lac, "bido": _bido, "mia": _mia, "thanhlong": _thanhlong, "sen": _sen}
    goods = {"tre": _tre, "vai": _vai, "la_dong": _la_dong, "gao": _gao, "phan_bon": _phan_bon, "phan_than": _phan_than,
             "banh_chung": _banh_chung, "canh_rau": _canh_rau, "nuoc_dua": _nuoc_dua,
             "khoai_nuong": _khoai_nuong, "keo_lac": _keo_lac, "che_bido": _che_bido, "cucai_kho": _cucai_kho, "khoaitay_chien": _khoaitay_chien, "huongduong_rang": _huongduong_rang, "duong": _duong,
             "nuoc_thanh_long": _nuoc_thanh_long, "che_sen": _che_sen,
             "trung": _egg(((176, 178, 196), (238, 238, 244), WHITE)), "trung_nau": _egg(((158, 84, 34), (220, 138, 68), (250, 190, 120))),
             "sua_bo": _milk((92, 156, 226), (60, 118, 196)), "sua_de": _milk((116, 186, 92), (222, 160, 60)), "trung_chien": _trung_chien, "banh_flan": _banh_flan,
             "quyt": _quyt, "nuoc_quyt": _nuoc_quyt, "tep": _tep, **FISH, "dep_to_ong": _dep_to_ong, "moi_cau": _moi_cau, "moi_deo": _moi_deo, "moi_thom": _moi_thom,
             "tra_da": _tra_da, "banh_mi": _banh_mi, "com_tam": _com_tam,
             "mang_tre": _mang_tre, "vo_oc": _vo_oc, "nanh_heo": _nanh_heo, "long_ga": _long_ga,
             "mang_xao": _mang_xao, "lop": _lop, "oc_dong": _oc_dong, "cua_dong": _cua_dong,
             "luon": _eel(((82, 54, 30), (156, 108, 56), (236, 196, 116)), 5), "ca_chach": _eel(((78, 74, 58), (146, 138, 104), (224, 216, 176)), 3),
             "oc_xao": _oc_xao, "bun_rieu": _bun_rieu, "chao_luon": _chao_luon, "canh_chua": _canh_chua, "ca_nuong": _ca_nuong, "ca_kho": _ca_kho}
    out = {f"items/{key}": _wrap(draw) for key, draw in {**produce, **goods}.items()}
    for key, draw in FISH.items():
        out[f"items/{key}_bd"] = _mutant(draw)
    for key, draw in produce.items():
        out[f"items/seed_{key}"] = lambda a=draw: seed_pack(_wrap(a)())
    out.update({"ui/lam_xuong": boat_tool, "ui/thoc": _wrap(_lua), "ui/gold": coin_gold, "ui/chat": chat_bubble,
                "ui/droplet": droplet, "ui/quest_mark": quest_mark, "ui/slot_empty": slot_empty,
                "ui/missing": missing})
    return out
