"""Quái ở Bãi Tre. Mỗi tấm có 2 cột (hai nhịp chân), nhìn trái, chân chạm mép dưới; game tự lật sang phải.

Boss không nằm ở đây: boss dùng chung form nhân vật (xem NPC_FACE, HAT, WEAPON trong avatar.py).
"""
from __future__ import annotations

from .pen import INK, WHITE, mix, curve, ellipse, line, new, outline, poly, rect, sheet, volume

SOFT = ((-1, -1), (-4, -5))


def chuot(step: int):
    """Chuột đồng ôm bụng chạy, đuôi dài."""
    frame = new(40, 28)
    fur = ((92, 70, 60), (150, 118, 96), (206, 176, 146))
    for _t, x, y in curve((29, 20), (38, 24), (37, 9 + step * 2), 16):
        rect(frame, (214, 140, 132), int(x), int(y), 2, 1)
    for x in ((11, 24) if step else (14, 21)):
        rect(frame, (214, 140, 132), x, 23, 5, 3)
    volume(frame, lambda s, c: ellipse(s, c, 10, 8, 22, 17), fur, SOFT)
    volume(frame, lambda s, c: (ellipse(s, c, 4, 9, 15, 12), poly(s, c, (6, 11), (1, 17), (8, 19))), fur, SOFT)
    volume(frame, lambda s, c: ellipse(s, c, 12, 3, 9, 9), fur, ((-1, -1), (-3, -3)))
    ellipse(frame, (232, 164, 156), 14, 5, 5, 5)
    rect(frame, INK, 7, 12, 2, 3)
    rect(frame, WHITE, 7, 12, 1, 1)
    rect(frame, (214, 96, 104), 1, 16, 2, 2)
    rect(frame, WHITE, 4, 19, 2, 3)
    return outline(frame)


def oc(step: int):
    """Ốc bươu vàng, vỏ xoắn, mắt trên cuống."""
    frame = new(44, 34)
    body = ((150, 120, 52), (214, 186, 92), (246, 230, 156))
    reach = step * 2
    volume(frame, lambda s, c: (poly(s, c, (4 - reach + 2, 32), (8, 24), (34, 24), (42, 32)),
                                ellipse(s, c, 3 - reach + 2, 18, 12, 13)), body, ((0, -1), (-2, -5)))
    for x in (5, 11):
        line(frame, body[1], x + 2 - reach, 20, x - reach, 11 + step, 2)
        ellipse(frame, WHITE, x - 2 - reach + 1, 8 + step, 5, 5)
        rect(frame, INK, x - 1 - reach, 10 + step, 2, 2)
    line(frame, (150, 84, 60), 5 - reach + 2, 27, 9 - reach + 2, 27)
    shell = ((142, 78, 22), (226, 146, 44), (255, 212, 112))
    volume(frame, lambda s, c: ellipse(s, c, 14, 4, 26, 25), shell, ((-1, -2), (-5, -8)))
    for box in ((18, 8, 18, 17), (22, 11, 10, 10)):
        ring = new(44, 34)
        ellipse(ring, shell[0], *box)
        ellipse(ring, (0, 0, 0, 0), box[0] + 1, box[1] + 1, box[2] - 3, box[3] - 3)
        frame.blit(ring, (0, 0))
    rect(frame, shell[0], 26, 15, 3, 2)
    return outline(frame)


def heo(step: int):
    """Heo rừng lông bờm dựng, nanh cong."""
    frame = new(60, 44)
    fur = ((52, 36, 38), (100, 70, 60), (156, 116, 92))
    for x, lift in ((15, step), (23, 1 - step), (38, step), (46, 1 - step)):
        volume(frame, lambda s, c: rect(s, c, x, 30, 6, 12 - lift * 2), fur, ((-1, 0), (-3, 0)))
        rect(frame, INK, x, 40 - lift * 2, 6, 2)
    volume(frame, lambda s, c: (ellipse(s, c, 12, 9, 42, 26), ellipse(s, c, 8, 12, 22, 22)), fur, SOFT)
    for x in range(16, 46, 4):
        poly(frame, (38, 26, 32), (x, 12), (x + 3, 4 + abs(x - 28) // 6), (x + 6, 12))
    volume(frame, lambda s, c: poly(s, c, (3, 21), (12, 18), (15, 31), (4, 31)), ((128, 78, 72), (186, 124, 110), (226, 172, 152)), SOFT)
    rect(frame, INK, 4, 24, 2, 3)
    rect(frame, INK, 8, 24, 2, 3)
    volume(frame, lambda s, c: poly(s, c, (20, 14), (27, 5), (29, 16)), fur, ((-1, 0), (-2, -2)))
    line(frame, INK, 11, 15, 17, 18, 2)
    rect(frame, (255, 226, 90), 13, 19, 3, 2)
    rect(frame, (200, 30, 30), 13, 19, 1, 2)
    poly(frame, (255, 250, 230), (10, 31), (14, 32), (9, 22 + step), (8, 26))
    line(frame, fur[0], 53, 18, 57, 24 - step * 3, 2)
    return outline(frame)


def mutant(draw, step: int):
    """Bản biến dị: cùng hình nhưng ngả tím, mắt đỏ rực, lưng nổi đốm độc."""
    frame = draw(step)
    dark, base, light = (62, 24, 92), (148, 74, 204), (232, 186, 255)
    for x in range(frame.get_width()):
        for y in range(frame.get_height()):
            color = frame.get_at((x, y))
            glow = (color.r * 3 + color.g * 5 + color.b * 2) / 10
            if color.a and color[:3] != INK and glow < 238:
                frame.set_at((x, y), mix(dark, base, glow / 118) if glow < 118 else mix(base, light, (glow - 118) / 120))
    spots, eyes = {
        "chuot": (((18, 11, 4), (24, 14, 5), (21, 19, 3)), ((6, 12, 3, 3),)),
        "oc": (((20, 8, 5), (31, 11, 4), (29, 21, 5), (18, 20, 3)), ((4 - step * 2, 10 + step, 3, 3), (10 - step * 2, 10 + step, 3, 3))),
        "heo": (((24, 14, 5), (35, 12, 6), (43, 19, 5), (32, 23, 4)), ((13, 19, 4, 3),)),
    }[draw.__name__]
    for x, y, size in spots:
        ellipse(frame, (54, 150, 74), x, y, size, size)
        ellipse(frame, (150, 255, 130), x, y, size - 1, size - 1)
    for box in eyes:
        rect(frame, (255, 40, 48), *box)
        rect(frame, (255, 214, 120), box[0], box[1], 1, 1)
    return frame


def build() -> dict:
    out = {f"foes/{draw.__name__}": lambda a=draw: sheet([a(0), a(1)], 2) for draw in (chuot, oc, heo)}
    out.update({f"foes/{draw.__name__}_bd": lambda a=draw: sheet([mutant(a, 0), mutant(a, 1)], 2) for draw in (chuot, oc, heo)})
    return out
