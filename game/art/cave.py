"""Đồ vật trong Hang Chằn Tinh: tinh thể băng, măng đá, đuốc, nấm phát sáng."""
from __future__ import annotations

from .pen import WHITE, ellipse, line, new, outline, poly, rect, volume

ICE = ((62, 126, 188), (130, 200, 236), (224, 248, 255))
SLATE = ((44, 48, 68), (82, 90, 116), (138, 148, 172))
WOOD = ((84, 46, 32), (142, 86, 52), (194, 134, 84))
FROST = (30, 52, 92)                       # viền của băng, dịu hơn viền đen


def _shard(frame, x: int, foot: int, half: int, tall: int, lean: int) -> None:
    """Một ngọn tinh thể: mặt tối bên phải, mặt sáng bên trái, chóp vát."""
    top, side = (x + lean, foot - tall), round(tall * 0.72)
    poly(frame, ICE[1], (x - half, foot), (x - half + lean // 2, foot - side), top, (x + half + lean // 2, foot - side), (x + half, foot))
    poly(frame, ICE[0], (x + 1, foot), (x + 1 + lean // 2, foot - side + 3), top, (x + half + lean // 2, foot - side), (x + half, foot))
    poly(frame, ICE[2], (x - half + 1, foot - 3), (x - half + 1 + lean // 2, foot - side), (x - half + 3 + lean // 2, foot - side + 1), (x - half + 3, foot - 5))
    line(frame, WHITE, x - half + 2 + lean // 2, foot - side - 1, top[0], top[1] + 2)


def bang_to():
    frame = new(58, 66)
    for spot in ((14, 60, 7, 32, -7), (44, 60, 7, 38, 7), (29, 63, 10, 60, 1), (20, 64, 5, 20, -3), (39, 64, 5, 17, 3)):
        _shard(frame, *spot)
    return outline(frame, FROST)


def bang_nho():
    frame = new(34, 34)
    for spot in ((9, 30, 4, 15, -3), (25, 30, 4, 18, 4), (17, 32, 6, 29, 0)):
        _shard(frame, *spot)
    return outline(frame, FROST)


def mang_da():
    """Hai ngọn măng đá mọc sát nhau."""
    frame = new(46, 58)
    volume(frame, lambda s, c: poly(s, c, (4, 56), (10, 40), (15, 14), (18, 3), (22, 16), (27, 38), (32, 56)), SLATE, ((-2, 0), (-7, 0)))
    volume(frame, lambda s, c: poly(s, c, (24, 56), (30, 44), (34, 28), (38, 44), (43, 56)), SLATE, ((-2, 0), (-6, 0)))
    for x, y, long in ((13, 36, 9), (12, 46, 13), (32, 48, 7)):
        line(frame, SLATE[0], x, y, x + long, y + 2)
    return outline(frame)


def duoc():
    """Ngọn đuốc cắm trên giá đá; ánh lửa do lair_map vẽ sẵn trên nền."""
    frame = new(24, 52)
    volume(frame, lambda s, c: poly(s, c, (4, 50), (7, 40), (17, 40), (20, 50)), SLATE, ((-1, -1), (-4, -2)))
    volume(frame, lambda s, c: rect(s, c, 10, 18, 4, 24), WOOD, ((-1, 0), (-2, 0)))
    rect(frame, (70, 60, 66), 8, 18, 8, 4)
    for color, points in (((206, 62, 34), ((5, 18), (6, 9), (10, 11), (12, 1), (15, 8), (18, 7), (19, 18))),
                          ((252, 168, 52), ((7, 18), (9, 12), (12, 6), (15, 12), (17, 18))),
                          ((255, 240, 170), ((10, 18), (12, 12), (14, 18)))):
        poly(frame, color, *points)
    return outline(frame)


def nam_sang():
    """Cụm nấm phát sáng xanh."""
    frame = new(30, 24)
    for x, y, half in ((8, 12, 6), (21, 9, 8), (15, 17, 5)):
        rect(frame, (214, 226, 232), x - 1, y, 3, 22 - y)
        volume(frame, lambda s, c: (ellipse(s, c, x - half, y - 6, half * 2, 10), rect(s, (0, 0, 0, 0), x - half, y + 1, half * 2, 4)),
               ((26, 116, 128), (62, 196, 190), (190, 255, 236)), ((-1, -1), (-3, -2)))
        rect(frame, (226, 255, 246), x + 1, y - 3, 2, 1)
    return outline(frame)


PROPS = (bang_to, bang_nho, mang_da, duoc, nam_sang)


def build() -> dict:
    return {f"props/{draw.__name__}": draw for draw in PROPS}
