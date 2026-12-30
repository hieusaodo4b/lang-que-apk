"""Biểu tượng của Menu bung quanh nhân vật và mặt cảm xúc, khung 24x24, game phóng 2x."""
from __future__ import annotations

from .pen import INK, WHITE, ellipse, line, new, outline, poly, rect, volume

SHIFT = ((-1, -1), (-4, -4))
YELLOW = ((214, 132, 30), (255, 198, 58), (255, 236, 140))
RED = ((158, 28, 44), (232, 62, 68), (255, 146, 132))
EMOTES = ("cuoi", "khoc", "gian", "yeu", "ngac_nhien", "buon_ngu", "xau_ho")


def _heart(target, color, x, y, size):
    half = size // 2
    ellipse(target, color, x, y, half + 1, half + 1)
    ellipse(target, color, x + half, y, half + 1, half + 1)
    poly(target, color, (x, y + half * 0.7), (x + size, y + half * 0.7), (x + half, y + size))


def _emote(kind: str):
    frame = new(24, 24)
    skin = RED if kind == "gian" else YELLOW

    def head(s, c):
        ellipse(s, c, 2, 2, 20, 18)
        poly(s, c, (13, 18), (19, 16), (19, 23))              # đuôi bong bóng
    volume(frame, head, skin, SHIFT)
    left, right = 6, 14                                        # cạnh trái của hai mắt
    if kind == "cuoi":
        for x in (left, right):
            line(frame, INK, x, 9, x + 2, 7)
            line(frame, INK, x + 2, 7, x + 4, 9)
        poly(frame, INK, (5, 11), (19, 11), (17, 16), (7, 16))
        rect(frame, WHITE, 7, 12, 10, 3)
        line(frame, INK, 12, 12, 12, 14)
    elif kind == "khoc":
        for x in (left, right):
            line(frame, INK, x, 8, x + 4, 9)
            rect(frame, (96, 188, 250), x + 1, 10, 3, 8)
            rect(frame, WHITE, x + 1, 10, 1, 5)
        ellipse(frame, INK, 10, 13, 5, 5)
    elif kind == "gian":
        line(frame, INK, 5, 6, 10, 9, 2)
        line(frame, INK, 19, 6, 14, 9, 2)
        for x in (7, 15):
            rect(frame, WHITE, x, 9, 3, 3)
            rect(frame, INK, x + 1, 10, 1, 2)
        line(frame, INK, 8, 16, 12, 14, 2)
        line(frame, INK, 12, 14, 16, 16, 2)
    elif kind == "yeu":
        for x in (5, 13):
            _heart(frame, (226, 36, 62), x, 6, 6)
        poly(frame, INK, (7, 13), (17, 13), (12, 18))
        rect(frame, (240, 96, 110), 10, 15, 4, 1)
    elif kind == "ngac_nhien":
        for x in (left - 1, right - 1):
            ellipse(frame, WHITE, x, 6, 6, 6)
            rect(frame, INK, x + 2, 8, 2, 2)
        ellipse(frame, INK, 10, 13, 5, 6)
    elif kind == "buon_ngu":
        for x in (left, right):
            line(frame, INK, x, 10, x + 4, 10)
            line(frame, INK, x + 1, 11, x + 3, 11)
        ellipse(frame, INK, 10, 13, 4, 4)
        for x, y, size in ((17, 1, 5), (14, 0, 3)):
            line(frame, (70, 110, 210), x, y, x + size - 1, y)
            line(frame, (70, 110, 210), x + size - 1, y, x, y + size - 1)
            line(frame, (70, 110, 210), x, y + size - 1, x + size - 1, y + size - 1)
    else:                                                      # xấu hổ
        for x in (left, right):
            rect(frame, INK, x + 1, 8, 2, 3)
            rect(frame, (250, 128, 110), x - 1, 12, 5, 2)
        for x, y in ((9, 15), (11, 16), (13, 15), (15, 16)):
            rect(frame, INK, x, y, 2, 1)
    return outline(frame)


def menu_tui():
    """Tay nải bằng vải hoa buộc túm."""
    frame = new(24, 24)
    cloth = ((150, 62, 36), (226, 116, 54), (255, 186, 104))
    volume(frame, lambda s, c: (poly(s, c, (11, 8), (3, 2), (8, 1), (12, 6)), poly(s, c, (13, 8), (21, 2), (16, 1), (12, 6))),
           cloth, SHIFT)
    volume(frame, lambda s, c: (ellipse(s, c, 2, 7, 20, 16), rect(s, c, 9, 6, 6, 4)), cloth, SHIFT)
    rect(frame, cloth[0], 9, 8, 6, 2)
    for x, y in ((6, 13), (12, 12), (17, 14), (9, 18), (15, 19)):
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            rect(frame, (255, 236, 170), x + dx, y + dy, 1, 1)
    return outline(frame)


def menu_tim():
    frame = new(24, 24)
    volume(frame, lambda s, c: _heart(s, c, 2, 3, 20), RED, SHIFT)
    for x in (8, 15):
        rect(frame, INK, x, 8, 2, 3)
    line(frame, INK, 9, 14, 11, 16)
    line(frame, INK, 11, 16, 14, 16)
    line(frame, INK, 14, 16, 16, 14)
    rect(frame, WHITE, 5, 6, 3, 2)
    return outline(frame)


def menu_chuc_nang():
    """Cuốn sổ tay buộc dây, kẹp bút lông."""
    frame = new(24, 24)
    volume(frame, lambda s, c: rect(s, c, 3, 3, 15, 19), ((34, 78, 124), (62, 134, 190), (134, 196, 232)), SHIFT)
    rect(frame, (252, 246, 226), 6, 6, 10, 13)
    for y in (8, 11, 14):
        line(frame, (150, 130, 112), 8, y, 14, y)
    rect(frame, (214, 60, 52), 3, 11, 3, 2)
    line(frame, (150, 98, 52), 21, 2, 14, 17, 2)
    poly(frame, INK, (13, 16), (16, 17), (12, 21))
    return outline(frame)


def kho():
    """Nhà kho mái ngói đỏ."""
    frame = new(24, 24)
    volume(frame, lambda s, c: rect(s, c, 4, 11, 16, 11), ((150, 98, 52), (214, 160, 92), (244, 208, 146)), SHIFT)
    volume(frame, lambda s, c: poly(s, c, (1, 12), (6, 3), (18, 3), (23, 12)), ((140, 38, 30), (212, 72, 46), (246, 136, 92)), SHIFT)
    for x in (6, 11, 16):
        line(frame, (140, 38, 30), x + (x - 12) // 5, 11, x + 1, 4)
    rect(frame, (92, 56, 32), 9, 14, 6, 8)
    line(frame, (214, 160, 92), 9, 14, 14, 21)
    line(frame, (214, 160, 92), 14, 14, 9, 21)
    return outline(frame)


def build() -> dict:
    out = {"ui/menu_tui": menu_tui, "ui/menu_tim": menu_tim, "ui/menu_chuc_nang": menu_chuc_nang, "ui/kho": kho}
    out.update({f"ui/emote_{kind}": lambda k=kind: _emote(k) for kind in EMOTES})
    return out
