"""Hình cho Tàng Kinh Các: 10 loại quái, đồ vật trong các và đồ riêng của 5 boss.

Quái: mỗi tấm có 2 cột (hai nhịp), nhìn trái, chân chạm mép dưới; con biết bay được game nâng lên theo Foe.fly.
"""
from __future__ import annotations

from . import avatar
from .pen import INK, WHITE, curve, ellipse, line, new, outline, poly, rect, sheet, volume

SOFT = ((-1, -1), (-4, -5))
PAPER = ((186, 156, 104), (240, 220, 170), (255, 248, 218))
WOOD = ((84, 46, 32), (142, 86, 52), (194, 134, 84))
LACQUER = ((102, 26, 30), (168, 46, 42), (218, 92, 70))
GOLD = ((166, 104, 28), (236, 178, 62), (255, 232, 146))
BRONZE = ((112, 68, 32), (186, 124, 60), (238, 190, 116))
STONE = ((104, 102, 112), (158, 156, 164), (208, 206, 208))
INKY = ((20, 18, 34), (48, 44, 76), (112, 108, 156))


def _eyes(frame, spots, angry=True) -> None:
    """Mắt trắng con ngươi đen, có mày xếch."""
    for x, y in spots:
        rect(frame, WHITE, x, y, 4, 4)
        rect(frame, INK, x, y + 1, 2, 3)
        if angry:
            line(frame, INK, x - 1, y - 2, x + 3, y - 1)


# ------------------------------------------------------------ quái
def mot_sach(step: int):
    """Con mọt mập đeo kính, bò kiểu sâu đo, ngậm mẩu giấy."""
    frame, hump = new(46, 30), step * 3
    body = ((150, 122, 60), (226, 202, 118), (252, 242, 186))
    for index, x in enumerate((32, 25, 18)):
        y = 11 - (hump if index == 1 else 0)
        volume(frame, lambda s, c: ellipse(s, c, x - 2, y, 14, 18 - (0 if index != 1 else 2)), body, SOFT)
        rect(frame, (112, 80, 44), x + 2, 26, 3, 3)
    volume(frame, lambda s, c: ellipse(s, c, 5, 6, 19, 19), body, SOFT)
    for x in (7, 15):                                        # kính tròn
        ellipse(frame, INK, x, 11, 8, 8)
        ellipse(frame, (214, 240, 250), x + 1, 12, 6, 6)
        rect(frame, INK, x + 2, 14, 2, 3)
    line(frame, INK, 14, 14, 15, 14)
    for x in (10, 18):
        line(frame, (112, 80, 44), x, 7, x - 3, 1 + step)
    poly(frame, (252, 248, 232), (1, 20), (9, 19), (10, 24), (3, 27))
    line(frame, (150, 130, 110), 3, 22, 8, 21)
    return outline(frame)


def chuot_kinh(step: int):
    """Chuột xám đội mẩu giấy, ôm cuộn kinh gặm dở."""
    frame = new(44, 32)
    fur = ((72, 74, 92), (124, 128, 150), (188, 192, 208))
    for _t, x, y in curve((32, 25), (42, 28), (40, 12 + step * 3), 16):
        rect(frame, (220, 150, 146), int(x), int(y), 2, 1)
    for x in ((14, 28) if step else (17, 25)):
        rect(frame, (220, 150, 146), x, 27, 5, 3)
    volume(frame, lambda s, c: ellipse(s, c, 13, 11, 23, 18), fur, SOFT)
    volume(frame, lambda s, c: (ellipse(s, c, 7, 9, 16, 14), poly(s, c, (9, 12), (3, 19), (11, 22))), fur, SOFT)
    volume(frame, lambda s, c: ellipse(s, c, 15, 2, 10, 11), fur, ((-1, -1), (-3, -3)))
    ellipse(frame, (236, 172, 164), 17, 5, 5, 6)
    _eyes(frame, ((9, 13),))
    volume(frame, lambda s, c: rect(s, c, 1, 20, 14, 7), PAPER, ((0, -1), (0, -4)))      # cuộn kinh
    for x in (1, 13):
        rect(frame, LACQUER[1], x, 19, 2, 9)
    rect(frame, WHITE, 5, 19, 2, 3)
    return outline(frame)


def doi(step: int):
    frame = new(56, 32)
    skin = ((52, 32, 66), (96, 62, 116), (156, 116, 174))
    lift = -9 if step else 6
    for side in (-1, 1):
        tip = 28 + side * 25
        volume(frame, lambda s, c: poly(s, c, (28 + side * 5, 12), (28 + side * 15, 9 + lift // 2), (tip, 15 + lift),
                                        (28 + side * 20, 19 + lift // 2), (28 + side * 14, 17), (28 + side * 5, 23)),
               skin, ((0, -1), (0, -5)))
    volume(frame, lambda s, c: (ellipse(s, c, 18, 7, 19, 19), poly(s, c, (19, 11), (20, 1), (26, 9)),
                                poly(s, c, (29, 9), (35, 1), (36, 12))), skin, SOFT)
    for x in (21, 28):
        rect(frame, (255, 220, 92), x, 13, 4, 4)
        rect(frame, (190, 40, 36), x, 14, 2, 3)
    line(frame, INK, 21, 20, 30, 20)
    poly(frame, WHITE, (22, 20), (25, 20), (23, 24))
    poly(frame, WHITE, (27, 20), (30, 20), (29, 24))
    return outline(frame)


def ma_den(step: int):
    """Ngọn lửa ma nhảy trên đĩa đèn dầu."""
    frame, sway = new(36, 44), step * 2 - 1
    volume(frame, lambda s, c: poly(s, c, (18 + sway * 3, 0), (26, 10), (31, 20), (27, 31), (9, 31), (5, 20), (11, 12)),
           ((206, 72, 30), (250, 150, 44), (255, 222, 104)), ((-1, 1), (-3, 5)))
    poly(frame, (255, 246, 190), (17 + sway, 13), (24, 22), (22, 29), (12, 29), (11, 22))
    for x in (11, 19):
        rect(frame, INK, x, 19, 3, 5)
        rect(frame, WHITE, x, 19, 1, 2)
    ellipse(frame, (150, 40, 30), 13, 25, 7, 4)
    volume(frame, lambda s, c: (poly(s, c, (4, 30), (32, 30), (27, 38), (9, 38)), rect(s, c, 11, 37, 14, 5)), BRONZE,
           ((-1, -1), (-5, -4)))
    return outline(frame)


def sach_bay(step: int):
    """Cuốn sách mở vỗ hai bìa như cánh, có mắt và răng."""
    frame, lift = new(52, 34), 7 if step else 0
    for side in (-1, 1):
        edge = 26 + side * 24
        volume(frame, lambda s, c: poly(s, c, (26, 14), (edge, 5 + lift), (edge, 25 + lift), (26, 32)),
               ((42, 58, 96), (66, 98, 156), (126, 164, 214)), ((0, -1), (0, -14)))
        volume(frame, lambda s, c: poly(s, c, (26, 12), (edge - side * 2, 3 + lift), (edge - side * 2, 21 + lift), (26, 28)),
               PAPER, ((-1, -1), (-3, -4)))
        for row in range(3):
            line(frame, (164, 134, 96), 26 + side * 15, 9 + row * 4 + lift * 2 // 3, 26 + side * 20, 7 + row * 4 + lift)
    _eyes(frame, ((17, 13), (30, 13)))
    poly(frame, (120, 30, 36), (17, 21), (35, 21), (31, 28), (21, 28))
    for x in (18, 23, 28):
        poly(frame, WHITE, (x, 21), (x + 4, 21), (x + 2, 24))
    return outline(frame)


def yeu_muc(step: int):
    """Vũng mực đội nghiên, cười toe, nhỏ giọt."""
    frame, squash = new(48, 40), step * 3
    volume(frame, lambda s, c: (ellipse(s, c, 9, 9 + squash, 30, 28 - squash), ellipse(s, c, 2, 28, 44, 11),
                                poly(s, c, (21, 12 + squash), (25, 1 + squash), (31, 12 + squash))), INKY, ((-1, -2), (-6, -8)))
    for x in (15, 25):
        ellipse(frame, WHITE, x, 17 + squash, 7, 8)
        rect(frame, (200, 40, 60), x + 1, 20 + squash, 3, 4)
    poly(frame, (236, 236, 250), (14, 28 + squash // 2), (32, 28 + squash // 2), (28, 33), (18, 33))
    for x in (18, 23, 28):
        line(frame, INKY[0], x, 28 + squash // 2, x, 32)
    ellipse(frame, INKY[2], 6, 31, 6, 2)
    return outline(frame)


def moc_nhan(step: int):
    """Cọc gỗ tập võ có tay, nhảy lò cò."""
    frame, hop = new(50, 56), step * 3
    volume(frame, lambda s, c: (rect(s, c, 17, 6 - hop + 3, 17, 41), ellipse(s, c, 17, 1 - hop + 3, 17, 12)), WOOD, ((-2, 0), (-9, 0)))
    for y, left, right in ((21, 3, 44), (31, 6, 47)):
        volume(frame, lambda s, c: rect(s, c, left, y - hop + step * 2, right - left, 5), WOOD, ((0, -1), (0, -3)))
        for x in (left, right - 3):
            rect(frame, (236, 206, 150), x, y - hop + step * 2, 3, 5)
    for y in (17, 41):
        rect(frame, LACQUER[1], 17, y - hop + 3, 17, 3)
    _eyes(frame, ((19, 10 - hop + 3), (26, 10 - hop + 3)))
    line(frame, INK, 21, 16 - hop + 3, 27, 16 - hop + 3)
    volume(frame, lambda s, c: (rect(s, c, 21, 47 - hop + 3, 9, 6 + hop - 3), rect(s, c, 13, 51, 25, 4)), WOOD, ((0, -1), (0, -3)))
    return outline(frame)


def tuong_dat(step: int):
    """Tượng lính đất nung, nứt nẻ, mắt sáng đỏ."""
    frame = new(48, 58)
    clay = ((118, 66, 44), (178, 116, 78), (222, 170, 124))
    for x, lift in ((12, step * 3), (25, 3 - step * 3)):
        volume(frame, lambda s, c: rect(s, c, x, 42, 10, 14 - lift), clay, ((-1, 0), (-5, 0)))
    volume(frame, lambda s, c: (poly(s, c, (10, 24), (37, 24), (40, 46), (7, 46)), ellipse(s, c, 3, 24, 11, 19),
                                ellipse(s, c, 34, 24, 11, 19)), clay, ((-1, -1), (-7, -5)))
    for y in (30, 36, 42):                                    # giáp vảy
        for x in range(14, 35, 5):
            line(frame, clay[0], x, y, x + 3, y)
    volume(frame, lambda s, c: (ellipse(s, c, 11, 5, 25, 22), ellipse(s, c, 20, 0, 9, 9)), clay, ((-1, -1), (-6, -6)))
    rect(frame, clay[0], 11, 12, 24, 2)
    for x in (15, 24):
        rect(frame, INK, x, 15, 6, 4)
        rect(frame, (255, 96, 60), x + 1, 16, 3, 2)
    line(frame, INK, 18, 23, 26, 23)
    for x1, y1, x2, y2 in ((31, 8, 28, 14), (28, 14, 31, 18), (12, 33, 17, 38), (17, 38, 15, 43)):
        line(frame, (76, 40, 32), x1, y1, x2, y2)
    return outline(frame)


def bua_giay(step: int):
    """Lá bùa vàng chữ son, phấp phới."""
    frame, sway = new(34, 46), step * 4 - 2
    volume(frame, lambda s, c: poly(s, c, (6, 3), (27, 3), (28 + sway // 2, 22), (26 + sway, 43), (16 + sway, 39), (7 + sway, 44),
                                    (6 + sway // 2, 22)), ((190, 134, 36), (246, 206, 84), (255, 238, 158)), ((-1, -1), (-4, -4)))
    red = (196, 40, 38)
    _eyes(frame, ((9, 12), (19, 12)))
    line(frame, red, 10, 7, 23, 7, 2)
    ellipse(frame, INK, 13, 19, 8, 6)
    ellipse(frame, (214, 70, 70), 15, 22, 4, 2)
    for points in (((17, 27), (17 + sway, 39)), ((12, 29), (22, 29)), ((12 + sway // 2, 34), (22 + sway // 2, 34))):
        line(frame, red, *points[0], *points[1], 2)
    return outline(frame)


def hon_kinh(step: int):
    """Hồn ma xanh quấn dải kinh."""
    frame, wave = new(46, 52), step * 3
    ghost = ((70, 126, 150), (138, 206, 216), (222, 250, 246))
    volume(frame, lambda s, c: (ellipse(s, c, 8, 2, 29, 30), poly(s, c, (8, 17), (37, 17), (40, 38 + wave), (33, 43 - wave), (27, 50),
                                                                (20, 42 + wave), (13, 48 - wave), (6, 38))), ghost, ((-1, -2), (-6, -7)))
    for x in (14, 24):
        ellipse(frame, (28, 40, 72), x, 13, 6, 9)
        rect(frame, (255, 240, 150), x + 1, 16, 2, 3)
    ellipse(frame, (28, 40, 72), 18, 24, 8, 5)
    for x1, y1, x2, y2 in ((2, 30 + wave, 24, 34), (24, 34, 44, 27 - wave)):       # dải kinh
        poly(frame, PAPER[1], (x1, y1), (x2, y2), (x2, y2 + 6), (x1, y1 + 6))
        for t in (0.25, 0.5, 0.75):
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            rect(frame, (124, 60, 48), int(x), int(y) + 2, 1, 3)
    return outline(frame)


# ------------------------------------------------------------ đồ vật
def ke_sach():
    """Kệ kinh cao, sách và cuộn giấy đủ màu."""
    frame = new(58, 74)
    volume(frame, lambda s, c: rect(s, c, 2, 4, 54, 68), WOOD, ((-1, 0), (-50, 0)))
    volume(frame, lambda s, c: rect(s, c, 1, 1, 56, 6), WOOD, ((0, -1), (0, -4)))
    colors = ((168, 46, 42), (58, 92, 142), (214, 160, 66), (76, 126, 84), (120, 74, 126), (226, 208, 164))
    for row in range(3):
        y = 10 + row * 20
        rect(frame, (52, 30, 30), 6, y, 46, 16)
        x, index = 7, row * 2
        while x < 49:
            if index % 5 == 4:                                # cuộn kinh xếp nằm
                for dx, dy in ((0, 10), (6, 10), (3, 5)):
                    ellipse(frame, PAPER[0], x + dx, y + dy, 6, 6)
                    ellipse(frame, PAPER[2], x + dx + 1, y + dy + 1, 4, 4)
                x += 13
            else:
                color, tall = colors[index % 6], 12 + index % 3
                rect(frame, color, x, y + 16 - tall, 4, tall)
                rect(frame, (255, 236, 180), x, y + 19 - tall, 4, 1)
                line(frame, INK, x + 4, y + 16 - tall, x + 4, y + 15)
                x += 5
            index += 1
        rect(frame, WOOD[2], 4, y + 16, 50, 1)
    return outline(frame)


def den_tru():
    """Trụ đèn dầu cao, đĩa đồng, lửa cháy."""
    frame = new(26, 58)
    volume(frame, lambda s, c: (rect(s, c, 11, 18, 4, 34), poly(s, c, (5, 56), (21, 56), (17, 50), (9, 50))), BRONZE, ((-1, 0), (-3, 0)))
    volume(frame, lambda s, c: poly(s, c, (3, 14), (23, 14), (18, 20), (8, 20)), BRONZE, ((-1, -1), (-6, -3)))
    for color, points in (((236, 96, 34), ((13, 0), (19, 9), (13, 15), (7, 9))), ((255, 196, 70), ((13, 4), (17, 10), (13, 15), (9, 10))),
                          ((255, 250, 210), ((13, 8), (15, 12), (13, 15), (11, 12)))):
        poly(frame, color, *points)
    return outline(frame)


def chong_sach():
    frame = new(36, 28)
    for y, x, width, color in ((19, 3, 29, (76, 98, 150)), (12, 6, 25, (172, 54, 48)), (5, 4, 24, (90, 136, 92))):
        dark, light = tuple(value // 2 for value in color), tuple(min(255, value + 60) for value in color)
        volume(frame, lambda s, c: rect(s, c, x, y, width, 7), (dark, color, light), ((0, -1), (0, -5)))
        rect(frame, PAPER[2], x + width - 6, y + 2, 5, 3)
    return outline(frame)


def lu_huong():
    """Lư hương đồng ba chân, cắm nhang."""
    frame = new(40, 46)
    for x, tip in ((15, 13), (20, 20), (25, 27)):
        line(frame, (150, 60, 50), x, 20, tip, 5)
        rect(frame, (255, 150, 70), tip, 4, 1, 2)
    volume(frame, lambda s, c: (rect(s, c, 9, 38, 5, 7), rect(s, c, 26, 38, 5, 7), ellipse(s, c, 5, 20, 30, 22),
                                rect(s, c, 3, 18, 34, 5)), BRONZE, ((-1, -1), (-7, -5)))
    ellipse(frame, BRONZE[0], 15, 27, 10, 8)
    ellipse(frame, GOLD[1], 17, 29, 6, 4)
    return outline(frame)


def tuong_dong():
    """Tượng đồng nhân đứng tấn trên bệ đá."""
    frame = new(42, 70)
    volume(frame, lambda s, c: rect(s, c, 4, 58, 34, 10), STONE, ((0, -1), (0, -7)))
    volume(frame, lambda s, c: (rect(s, c, 11, 42, 8, 17), rect(s, c, 23, 42, 8, 17), poly(s, c, (11, 22), (31, 22), (32, 45), (10, 45)),
                                poly(s, c, (11, 23), (2, 32), (8, 38), (14, 30)), poly(s, c, (31, 23), (40, 32), (34, 38), (28, 30)),
                                ellipse(s, c, 12, 4, 18, 20)), BRONZE, ((-1, -1), (-6, -6)))
    rect(frame, BRONZE[0], 10, 40, 22, 3)
    for x in (16, 23):
        rect(frame, INK, x, 13, 3, 2)
    line(frame, BRONZE[0], 18, 19, 24, 19)
    return outline(frame)


def cot():
    """Cột sơn son chân đá đứng giữa phòng."""
    frame = new(24, 104)
    volume(frame, lambda s, c: rect(s, c, 5, 0, 14, 96), LACQUER, ((-2, 0), (-9, 0)))
    for y in (6, 80):
        rect(frame, GOLD[1], 5, y, 14, 3)
        rect(frame, GOLD[2], 7, y, 4, 3)
    volume(frame, lambda s, c: (rect(s, c, 2, 94, 20, 8), rect(s, c, 4, 91, 16, 4)), STONE, ((0, -1), (0, -5)))
    return outline(frame)


def chum_la():
    """Đống lá phong đang quét dở."""
    frame = new(44, 24)
    for index in range(46):
        x, y = 3 + index * 17 % 36, 21 - (index * 7 % 17) * (1 - abs(3 + index * 17 % 36 - 20) / 22)
        color = ((214, 92, 36), (240, 150, 50), (190, 56, 40), (250, 196, 84))[index % 4]
        poly(frame, color, (x, y), (x + 3, y - 2), (x + 5, y + 1), (x + 2, y + 2))
    return outline(frame)


def cong(is_open: bool):
    """Cổng lên tầng trên: hai cánh son khóa vàng; mở ra thấy bậc thang sáng."""
    frame = new(76, 92)
    volume(frame, lambda s, c: (rect(s, c, 5, 14, 10, 76), rect(s, c, 61, 14, 10, 76)), LACQUER, ((-1, 0), (-7, 0)))
    volume(frame, lambda s, c: poly(s, c, (1, 8), (75, 8), (70, 18), (6, 18)), GOLD, ((0, -1), (0, -7)))
    volume(frame, lambda s, c: poly(s, c, (8, 9), (68, 9), (60, 1), (16, 1)), ((44, 72, 74), (74, 116, 112), (132, 176, 164)), ((0, -1), (0, -5)))
    if is_open:
        rect(frame, (255, 226, 140), 15, 18, 46, 72)
        for index in range(7):                                # bậc thang đi lên
            y, inset = 82 - index * 8, index * 2
            rect(frame, (255, 246 - index * 4, 200 - index * 10), 16 + inset, y, 44 - inset * 2, 5)
            rect(frame, (206, 146, 70), 16 + inset, y + 5, 44 - inset * 2, 3)
        rect(frame, (255, 252, 226), 28, 18, 20, 16)
        for x in (15, 54):
            volume(frame, lambda s, c: rect(s, c, x, 18, 7, 72), LACQUER, ((-1, 0), (-5, 0)))
    else:
        for x in (15, 38):
            volume(frame, lambda s, c: rect(s, c, x, 18, 23, 72), LACQUER, ((-1, 0), (-20, 0)))
            for y in range(26, 84, 12):
                for dx in (5, 11, 17):
                    rect(frame, GOLD[1], x + dx, y, 2, 2)
        line(frame, INK, 38, 18, 38, 89)
        volume(frame, lambda s, c: rect(s, c, 31, 48, 14, 12), GOLD, ((-1, -1), (-4, -5)))
        rect(frame, INK, 37, 52, 2, 5)
    return outline(frame)


def ruong(is_open: bool):
    frame = new(48, 44)
    if is_open:
        volume(frame, lambda s, c: poly(s, c, (5, 4), (43, 4), (45, 18), (3, 18)), LACQUER, ((0, -1), (0, -9)))
        rect(frame, INK, 5, 17, 38, 6)
        for x in range(8, 40, 5):
            ellipse(frame, GOLD[1 + x % 2], x, 15 + x % 3, 7, 6)
    else:
        volume(frame, lambda s, c: (ellipse(s, c, 3, 8, 42, 22), rect(s, c, 3, 18, 42, 8)), LACQUER, ((0, -1), (0, -10)))
    volume(frame, lambda s, c: rect(s, c, 3, 22, 42, 20), LACQUER, ((-1, -1), (-1, -14)))
    for x in (7, 36):
        rect(frame, GOLD[1], x, 22, 5, 20)
        rect(frame, GOLD[2], x + 1, 22, 1, 20)
        if not is_open:
            rect(frame, GOLD[1], x, 11, 5, 12)
    rect(frame, GOLD[0], 3, 22, 42, 2)
    volume(frame, lambda s, c: rect(s, c, 19, 20, 10, 11), GOLD, ((-1, -1), (-4, -5)))
    rect(frame, INK, 23, 24, 2, 4)
    return outline(frame)


# ------------------------------------------------------------ đồ riêng của boss (khung 64x84 của avatar.py)
W, H = avatar.W, avatar.H


def face_chu_tieu(blink: bool):
    """Mắt nhắm tịt, bong bóng mũi, ba chấm hương trên trán."""
    frame = new(W, H)
    for x in (22, 28, 34):
        rect(frame, (176, 116, 84), x, 25, 2, 2)
    for x, width in ((18, 6), (30, 7)):
        line(frame, INK, x, 41, x + 2, 43)
        line(frame, INK, x + 2, 43, x + width - 2, 43)
        line(frame, INK, x + width - 2, 43, x + width, 41)
        line(frame, (130, 90, 70), x, 36, x + width, 35)
    size = 6 if blink else 8                                  # bong bóng phập phồng
    ellipse(frame, (120, 190, 230), 13 - size // 2, 44, size + 1, size + 1)
    ellipse(frame, (214, 244, 255), 14 - size // 2, 45, size - 1, size - 1)
    rect(frame, (250, 158, 142), 33, 46, 5, 2)
    ellipse(frame, (150, 60, 60), 24, 48, 5, 4)
    return frame


def face_ba_lao(blink: bool):
    """Mắt híp gian, nếp nhăn, miệng móm cười."""
    frame = new(W, H)
    for x, width in ((18, 6), (30, 7)):
        line(frame, (210, 210, 220), x, 36, x + width, 37, 2)
        line(frame, INK, x, 42, x + width - 1, 41)
        if not blink:
            rect(frame, (255, 170, 60), x + 2, 42, 3, 2)
        line(frame, (206, 146, 112), x, 46, x + width - 2, 46)
    for x, y in ((16, 48), (38, 48)):
        line(frame, (206, 146, 112), x, y, x + 2, y + 4)
    line(frame, (140, 54, 56), 21, 50, 32, 49, 2)
    rect(frame, WHITE, 25, 50, 2, 2)
    return frame


def face_do_nho(blink: bool):
    """Mặt lạnh, ria dài, chòm râu dê, vệt mực trên má."""
    frame = new(W, H)
    line(frame, INK, 17, 38, 24, 39, 2)
    line(frame, INK, 30, 39, 38, 37, 2)
    for x, width in ((18, 6), (30, 7)):
        line(frame, INK, x, 42, x + width - 1, 42)
        if not blink:
            rect(frame, WHITE, x, 43, width, 2)
            rect(frame, (84, 56, 150), x + 1, 43, 3, 2)
    for x1, x2 in ((25, 17), (28, 37)):
        line(frame, (46, 40, 58), x1, 49, x2, 53)
    poly(frame, (46, 40, 58), (24, 53), (30, 53), (27, 62))
    line(frame, (150, 70, 70), 25, 51, 29, 51)
    for x, y in ((36, 46), (38, 48), (35, 49)):
        rect(frame, (40, 36, 70), x, y, 2, 2)
    return frame


def face_dong_nhan(blink: bool):
    """Mặt đồng, mày liền, mắt sáng vàng, gầm gừ."""
    frame = new(W, H)
    poly(frame, INK, (16, 34), (27, 38), (39, 33), (39, 36), (27, 41), (16, 37))
    for x, width in ((18, 6), (30, 7)):
        rect(frame, INK, x - 1, 41, width + 2, 5)
        rect(frame, INK if blink else (255, 250, 190), x, 42, width, 3)
        if not blink:
            rect(frame, WHITE, x + 1, 42, 2, 1)
    rect(frame, INK, 20, 49, 14, 5)
    for x in range(21, 33, 3):
        rect(frame, WHITE, x, 49, 2, 2)
        rect(frame, WHITE, x, 52, 2, 2)
    for x in (22, 28, 34):
        rect(frame, (112, 68, 32), x, 25, 2, 2)
    return frame


def face_cac_chu(blink: bool):
    """Mày bạc vểnh, mắt đỏ, râu trắng dài tới ngực."""
    white = ((166, 172, 194), (224, 230, 240), WHITE)
    frame, beard = new(W, H), new(W, H)
    volume(beard, lambda s, c: poly(s, c, (17, 47), (24, 48), (30, 48), (41, 45), (40, 56), (34, 66), (27, 76), (22, 65), (18, 56)),
           white, ((-1, -1), (-6, -4)))
    for x, y in ((24, 64), (28, 71), (33, 62)):
        line(beard, white[0], x, 53, x, y)
    frame.blit(outline(beard, (0, 0, 0)), (0, 0))
    line(frame, (150, 50, 50), 25, 50, 30, 50)
    poly(frame, WHITE, (12, 33), (24, 39), (24, 41), (15, 38))
    poly(frame, WHITE, (30, 41), (30, 39), (43, 32), (40, 38))
    for x, width in ((18, 6), (30, 7)):
        line(frame, INK, x, 42, x + width - 1, 42)
        if not blink:
            rect(frame, (255, 236, 200), x, 43, width, 2)
            rect(frame, (220, 40, 40), x + 1, 43, 3, 2)
    return frame


def boss_weapon(style: str):
    """Chổi tre, bút lông lớn, côn đồng, cuộn kinh phát sáng; cầm ở (23, 66) như đồ của người chơi."""
    frame, x = new(W, H), 23
    if style == "choi":
        line(frame, (176, 130, 68), x + 3, 80, x - 6, 46, 3)
        volume(frame, lambda s, c: poly(s, c, (x - 8, 47), (x - 3, 46), (x + 3, 27), (x - 6, 24), (x - 17, 30)),
               ((150, 96, 38), (214, 162, 74), (250, 216, 132)), ((-1, 0), (-5, 0)))
        for dx in (-13, -8, -3):
            line(frame, (150, 96, 38), x + dx, 30, x - 5, 45)
        line(frame, (190, 50, 44), x - 9, 44, x - 2, 43, 2)
    elif style == "but":
        line(frame, (142, 90, 50), x + 4, 82, x - 7, 40, 3)
        line(frame, (206, 150, 92), x + 3, 82, x - 8, 40)
        volume(frame, lambda s, c: poly(s, c, (x - 12, 41), (x - 4, 39), (x - 7, 30), (x - 14, 19), (x - 15, 32)), INKY, ((-1, 0), (-4, 0)))
        rect(frame, GOLD[1], x - 12, 39, 8, 3)
    elif style == "con":
        line(frame, BRONZE[0], x + 9, 82, x - 13, 26, 4)
        line(frame, BRONZE[1], x + 8, 82, x - 14, 26, 2)
        for px, py in ((x - 13, 28), (x + 6, 77)):
            rect(frame, LACQUER[1], px - 2, py, 6, 4)
    else:
        volume(frame, lambda s, c: poly(s, c, (x - 19, 52), (x + 1, 58), (x - 1, 70), (x - 21, 64)), PAPER, ((-1, -1), (-3, -4)))
        for dx in (-15, -10, -5):
            line(frame, (170, 50, 44), x + dx, 57 + dx // 6 + 2, x + dx - 1, 64 + dx // 6 + 2)
        for px, py in ((x - 22, 50), (x, 56)):
            volume(frame, lambda s, c: rect(s, c, px, py, 4, 17), GOLD, ((-1, 0), (-2, 0)))
    return outline(frame)


FOES = (mot_sach, chuot_kinh, doi, ma_den, sach_bay, yeu_muc, moc_nhan, tuong_dat, bua_giay, hon_kinh)
PROPS = (ke_sach, den_tru, chong_sach, lu_huong, tuong_dong, cot, chum_la)
FACES = (face_chu_tieu, face_ba_lao, face_do_nho, face_dong_nhan, face_cac_chu)
OUTFITS = {"outfit_chu_tieu": ("ba_ba", (214, 136, 58), (150, 86, 46), (120, 62, 40)),
           "outfit_ba_lao": ("tu_than", (78, 62, 92), (48, 38, 60), (232, 128, 54)),
           "outfit_do_nho": ("ao_dai", (52, 48, 78), (226, 226, 236), (120, 108, 176)),
           "outfit_dong_nhan": ("vai", (196, 132, 62), (150, 92, 44), (168, 46, 42)),
           "outfit_cac_chu": ("ao_dai", (150, 34, 48), (250, 214, 110), (250, 204, 84))}
TURBANS = {"hat_do_nho": (44, 40, 62), "hat_cac_chu": (236, 178, 62)}


def build() -> dict:
    out = {f"foes/{draw.__name__}": lambda a=draw: sheet([a(0), a(1)], 2) for draw in FOES}
    out.update({f"props/{draw.__name__}": draw for draw in PROPS})
    for key, draw in (("cong", cong), ("ruong", ruong)):
        out[f"props/{key}_dong"] = lambda a=draw: a(False)
        out[f"props/{key}_mo"] = lambda a=draw: a(True)
    out.update({f"characters/face/{draw.__name__}": lambda a=draw: sheet([a(False), a(True)], 2) for draw in FACES})
    out.update({f"characters/outfit/{key}": lambda a=args: avatar.outfit(*a) for key, args in OUTFITS.items()})
    out.update({f"characters/hat/{key}": lambda a=color: avatar.hat("khan_dong", a) for key, color in TURBANS.items()})
    out["characters/hair/hair_ba_lao"] = lambda: avatar.hair("bun", (206, 208, 220), (232, 128, 54))
    out.update({f"characters/weapon/weapon_{key}": lambda a=key: boss_weapon(a) for key in ("choi", "but", "con", "kinh")})
    return out
