"""Paper-Doll: thân và đầu là nhân vật nguyên bản của người dùng (base_body.py), các lớp khác mặc thêm.

Khung hình 64x84, nhìn trái, bàn chân ở y=80. Hướng phải là ảnh lật ngang.
Thân và áo liền quần có 9 cột: đứng yên, 4 nhịp bước của nhân vật nguyên bản, rồi 4 nhịp bước gốc
(walk_body.py) dành cho lúc mặc đồ vẽ theo dáng đi đó. Đầu, tóc, mũ, đồ cầm tay có 1 cột.
"""
from __future__ import annotations

from functools import lru_cache
from math import cos, pi, sin

import pygame

from . import base_body as base
from . import walk_body
from .pen import (CLEAR, INK, WHITE, bitmap, clip, curve, ellipse, line, mix, new, outline, poly, ramp, rect,
                  sheet, volume)

W, H = 64, 84
OX, OY = 14, 17                         # góc khung gốc 39x64 trong khung 64x84
STEPS = base.COUNT                      # số tư thế trong game: đứng yên và 4 nhịp bước
COLUMNS = STEPS + walk_body.COUNT
WIDE = (200, 128)                       # khung lớn cho mũ cao, trượng dài, lụa bay
WIDE_FOOT = 20                          # khung lớn chừa 20 pixel dưới chân, các khung khác chừa 3
CAPE = (200, 88)                        # khung rộng cho cánh, chân vẫn ở giữa và cách đáy như khung thường
DROP = (0,) * STEPS + walk_body.DROP    # đầu hạ xuống theo nhịp bước
STRIDING = (1, 3)                       # các nhịp sải chân, tay gần vung ra trước
HEAD_ROWS = 35                          # số hàng pixel thuộc phần đầu trong ảnh gốc
HAND = ((0, 0), (4, -2), (0, 0), (4, -2), (0, 0), (-1, -2), (1, -1), (-1, -2), (-3, -6))     # tay cầm đồ dịch bao nhiêu ở từng nhịp
SPREAD = ((0, 0), (-4, 5), (0, 0), (-4, 5), (0, 0), (0, 3), (-1, 4), (1, 1), (-1, 3))   # tà váy xòe theo chân (trái, phải)

TONES = {"light": ((255, 255, 238), (255, 238, 221), (255, 238, 204)),
         "main": ((255, 221, 170), (255, 204, 136)),
         "dark": ((255, 170, 68), (255, 153, 34), (204, 119, 17))}
BLACK = (0, 0, 0)
SKIN_LIGHT = (255, 238, 204)
CLOTH_WHITE = (250, 236, 220)


def _cloth_ramp(color):
    """Sắc độ vải: phần sáng dịu hơn da để màu tối không bị ngả xám."""
    dark, main, light = ramp(color)
    return dark, main, mix(main, light, 0.4)


# ------------------------------------------------------------ cơ thể nguyên bản
@lru_cache(maxsize=1)
def _frames():
    out = []
    for picture in base.frames():
        frame = new(W, H)
        frame.blit(picture, (OX, OY))
        out.append(frame)
    return out


def foot(picture: pygame.Surface) -> int:
    """Khoảng cách từ mặt đất tới đáy khung (ảnh chưa phóng to)."""
    return WIDE_FOOT if picture.get_height() == WIDE[1] else 3


def _bare(step):
    """Phần dưới cổ của khung gốc."""
    if step >= STEPS:
        return walk_body.frames()[step - STEPS]
    frame = _frames()[step].copy()
    frame.fill(CLEAR, (0, 0, W, OY + HEAD_ROWS))
    return frame


def body_legs():
    return sheet([_bare(step) for step in range(COLUMNS)], COLUMNS)


def head():
    frame = _frames()[0].copy()
    frame.fill(CLEAR, (0, OY + HEAD_ROWS, W, H))
    return frame


def _region(step, x, y):
    """Pixel (x, y) của ảnh gốc thuộc bộ phận nào; đuôi _hand là bàn tay để trần."""
    if step in STRIDING:
        if x >= 25 and 39 <= y <= 49:
            return "far" if y < 46 else "far_hand"
        if (37 <= y <= 40 and x >= 20) or (y == 41 and x >= 19):
            return "near"
        edge = {42: 24, 43: 22, 44: 21, 45: 20, 46: 19, 47: 18, 48: 17, 49: 17, 50: 17}.get(y)
        if edge is not None and x <= edge:
            return "near" if x >= 18 else "near_hand"
        return "torso" if y <= 44 else "legs"
    if y >= 44 and y <= 52 and x <= (12 if y < 49 else 13):
        return "far" if y < 46 else "far_hand"
    if (37 <= y <= 45 and x >= 26) or (46 <= y <= 53 and x >= (24 if y < 51 else 25)):
        return "near" if y < 46 else "near_hand"
    return "torso" if y <= 48 else "legs"


@lru_cache(maxsize=None)
def _parts(step):
    source, parts = _bare(step), {}
    names = walk_body.part_names()[step - STEPS] if step >= STEPS else None
    for y in range(H):
        for x in range(W):
            pixel = source.get_at((x, y))
            if pixel.a:
                name = names[x, y] if names else _region(step, x - OX, y - OY)
                parts.setdefault(name, new(W, H)).set_at((x, y), pixel)
    return parts


# ------------------------------------------------------------ khuôn mặt
_FAR_EYE = (".kkk.", "kkkkk", "kwIkk", "kIPIk", ".IPI.", ".IPI.", ".IwI.", "..I..")
_NEAR_EYE = (".kkkk.", "kkkkkk", "kwwIkk", "kwIPIk", ".IPPI.", ".IPPI.", ".IIwI.", "..II..")


def face(iris):
    """Lớp mặt tùy chọn (2 cột: mở mắt, chớp mắt), vẽ đè lên đầu nguyên bản."""
    palette = {"k": INK, "w": (255, 255, 255), "I": iris, "P": mix(iris, (0, 0, 0), 0.6)}
    frames = []
    for blink in (False, True):
        frame = new(W, H)
        for x, rows in ((19, _FAR_EYE), (30, _NEAR_EYE)):
            if blink:
                line(frame, INK, x, 41, x + len(rows[0]) - 1, 41)
                line(frame, INK, x + 1, 42, x + len(rows[0]) - 2, 42)
            else:
                bitmap(frame, rows, palette, x, 37)
        rect(frame, (250, 158, 142), 17, 46, 3, 1)
        rect(frame, (250, 158, 142), 34, 46, 5, 1)
        rect(frame, (188, 84, 78), 25, 48, 3, 1)
        frames.append(frame)
    return sheet(frames, 2)


def face_to_su(blink: bool):
    """Tổ sư ba xạo: mắt cười, mày râu bạc phơ, mũi đỏ, ngậm ống điếu."""
    white = ((176, 180, 194), (226, 230, 238), (255, 255, 255))
    frame, beard, pipe = new(W, H), new(W, H), new(W, H)
    volume(beard, lambda s, c: poly(s, c, (17, 45), (22, 47), (27, 45), (33, 47), (42, 43), (41, 53), (35, 61),
                                    (28, 69), (22, 61), (18, 54)), white, ((-1, -1), (-6, -4)))
    for x, y in ((24, 60), (28, 65), (32, 60), (37, 55)):
        line(beard, white[0], x, 53, x, y)
    frame.blit(outline(beard, BLACK), (0, 0))
    rect(frame, (168, 70, 64), 24, 50, 5, 1)
    line(pipe, (120, 78, 44), 24, 51, 12, 55, 2)
    rect(pipe, (92, 56, 34), 9, 51, 4, 6)
    rect(pipe, (250, 140, 60), 10, 51, 2, 1)
    frame.blit(outline(pipe, BLACK), (0, 0))
    for x, width in ((18, 6), (30, 7)):
        line(frame, white[2], x, 36, x + width, 35, 2)
        line(frame, white[0], x, 38, x + width, 37)
        if blink:
            line(frame, INK, x + 1, 42, x + width - 1, 42)
        else:
            line(frame, INK, x + 1, 42, x + 3, 40)
            line(frame, INK, x + 3, 40, x + width - 1, 42)
    ellipse(frame, (240, 142, 112), 24, 42, 5, 4)
    return frame


def face_nam_no(blink: bool):
    """Năm nổ: mày rậm xếch, mắt lim dim, ria mép, mặt tỉnh bơ."""
    frame = new(W, H)
    line(frame, INK, 18, 36, 24, 38, 2)
    line(frame, INK, 30, 38, 37, 36, 2)
    for x, width in ((19, 5), (30, 6)):
        line(frame, INK, x, 41, x + width - 1, 41)
        if not blink:
            rect(frame, (255, 255, 255), x, 42, width, 2)
            rect(frame, INK, x + 1, 42, 2, 2)
    line(frame, (92, 62, 52), 21, 48, 31, 48)
    rect(frame, (92, 62, 52), 20, 49, 2, 1)
    rect(frame, (92, 62, 52), 31, 49, 2, 1)
    rect(frame, (176, 84, 74), 24, 50, 5, 1)
    return frame


def face_trom_ga(blink: bool):
    """Trộm Gà: khăn đen bịt ngang mắt, cười nham nhở có cái răng vàng."""
    frame = new(W, H)
    poly(frame, (44, 38, 52), (13, 36), (25, 39), (46, 35), (47, 43), (38, 47), (29, 45), (22, 47), (14, 44))
    line(frame, (84, 74, 98), 15, 37, 25, 40)
    line(frame, (84, 74, 98), 27, 40, 45, 36)
    for x, width in ((17, 6), (30, 7)):
        if blink:
            line(frame, (255, 240, 170), x, 42, x + width - 1, 42)
            continue
        poly(frame, (255, 250, 220), (x, 41), (x + width - 1, 40), (x + width - 1, 43), (x, 43))
        rect(frame, (190, 40, 36), x + 1, 41, 2, 2)
    poly(frame, (120, 40, 44), (20, 49), (33, 48), (31, 52), (23, 52))
    rect(frame, (255, 255, 255), 22, 49, 9, 1)
    rect(frame, (255, 206, 62), 26, 49, 2, 2)
    for x, y in ((19, 53), (24, 54), (29, 54), (34, 52)):
        rect(frame, (176, 116, 84), x, y, 1, 1)
    return frame


# ------------------------------------------------------------ trang phục
def _tone(color) -> str:
    """Sắc độ gần nhất của một màu da: light, main hoặc dark."""
    return min(((sum((a - b) ** 2 for a, b in zip(color, sample)), name)
                for name, samples in TONES.items() for sample in samples))[1]


def _dye(part, colors, bottom=H):
    """Nhuộm vải: giữ nguyên bóng đổ của cơ thể gốc, đổi màu da thành màu vải."""
    cloth = dict(zip(("dark", "main", "light"), colors))
    out = part.copy()
    for y in range(min(H, bottom)):
        for x in range(W):
            pixel = out.get_at((x, y))
            if pixel.a and pixel.r + pixel.g + pixel.b > 240:      # chừa lại viền đen
                out.set_at((x, y), cloth[_tone(tuple(pixel)[:3])])
    return out


def outfit(style: str, main, second, trim):
    top, under = _cloth_ramp(main), _cloth_ramp(second)
    trouser = {"vai": 72, "ba_ba": 76, "yem": 62, "ao_dai": 78, "tu_than": 74}[style]
    sleeves = style != "yem"

    def draw(step):
        parts, frame, waist = _parts(step), new(W, H), 63

        def wear(name, colors, bottom=H):
            if name in parts:
                frame.blit(_dye(parts[name], colors, bottom), (0, 0))

        def cloth(colors, half, hem, slit=False):
            """Vạt áo từ eo xuống `hem`, xòe theo sải chân; `slit` là xẻ tà."""
            reach = (hem - waist) / 13
            left = round(33 - half + SPREAD[step][0] * reach)
            right = round(33 + half + SPREAD[step][1] * reach)
            points = [(27, waist - 1), (38, waist - 1), (right, hem)]
            if slit:
                points += [(right - 7, hem), (33, 66), (left + 7, hem)]
            points.append((left, hem))
            layer = new(W, H)
            volume(layer, lambda s, c: poly(s, c, *points), colors, ((-1, 0), (-5, 0)))
            frame.blit(outline(layer, BLACK), (0, 0))
            return left, right

        if sleeves:
            wear("far", top)
        wear("legs", under, trouser)
        wear("torso", top)
        if style == "vai":
            cloth(top, 6.5, 68)
            rect(frame, trim, 27, waist - 2, 11, 2)
            rect(frame, trim, 29, waist, 2, 3)
            poly(frame, SKIN_LIGHT, (29, 53), (33, 53), (31, 56))
        elif style == "ba_ba":
            cloth(top, 7, 70)
            line(frame, top[2], 31, 56, 31, 68)
            for y in (58, 62, 66):
                rect(frame, (222, 190, 96), 32, y, 1, 1)
            rect(frame, trim, 28, 52, 11, 3)
            rect(frame, trim, 28, 55, 3, 8)
            for x, y in ((29, 53), (32, 53), (35, 53), (29, 56), (29, 58), (29, 60)):
                rect(frame, CLOTH_WHITE, x, y, 1, 1)
        elif style == "yem":                           # hở vai, dây đỏ, váy dài
            bare = _parts(step)["torso"].copy()
            bare.fill(CLEAR, (0, 57, W, H))
            frame.blit(bare, (0, 0))
            cloth(under, 8, 75)
            rect(frame, trim, 27, waist - 2, 11, 2)
            line(frame, trim, 28, 57, 37, 57)
            line(frame, trim, 29, 56, 31, 53)
            line(frame, trim, 36, 56, 35, 53)
        elif style == "ao_dai":
            left, right = cloth(top, 9, 76, slit=True)
            line(frame, trim, left + 1, 75, left + 6, 75)
            line(frame, trim, right - 6, 75, right - 1, 75)
            rect(frame, trim, 29, 52, 8, 2)
            for y in (59, 69):
                for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                    rect(frame, trim, 30 + dx, y + dy, 1, 1)
        else:                                          # áo tứ thân, thắt lưng hoa đào
            cloth(top, 9, 74)
            poly(frame, (250, 244, 232), (28, 53), (34, 53), (33, waist - 2), (29, waist - 2))
            poly(frame, under[1], (29, waist), (32, waist), (32, 73), (28, 73))
            rect(frame, trim, 27, waist - 2, 11, 2)
            line(frame, trim, 30, waist, 30, 70, 2)
            line(frame, (86, 168, 96), 33, waist, 33, 68, 2)
        if sleeves:
            wear("near", top)
        else:
            frame.blit(parts["near"], (0, 0))
        frame.blit(parts["near_hand"], (0, 0))
        # Chỉ giữ phần vải: nơi nào trùng với cơ thể gốc thì để trong suốt.
        bare = _bare(step)
        for y in range(H):
            for x in range(W):
                if frame.get_at((x, y)) == bare.get_at((x, y)):
                    frame.set_at((x, y), CLEAR)
        return frame
    return sheet([draw(step) for step in range(COLUMNS)], COLUMNS)


# ------------------------------------------------------------ tóc
def _bangs(s, c):
    poly(s, c, (13, 22), (47, 20), (48, 44), (44, 36), (41, 41), (37, 33), (32, 39), (28, 32),
         (23, 37), (19, 32), (15, 38), (12, 32))


def _hair_shape(style: str):
    def cut_face(s):
        ellipse(s, CLEAR, 13, 29, 32, 36)

    def bob(s, c, low=56):
        ellipse(s, c, 11, 12, 43, 40)
        rect(s, c, 40, 32, 14, low - 36)
        for x in (39, 46):
            ellipse(s, c, x, low - 8, 9, 9)
        cut_face(s)
        poly(s, c, (12, 28), (16, 28), (15, 46), (12, 42))
        _bangs(s, c)

    def spiky(s, c):
        ellipse(s, c, 12, 13, 41, 36)
        for tip, a, b in (((7, 17), (13, 32), (21, 16)), ((17, 6), (16, 20), (27, 13)),
                          ((31, 4), (24, 16), (38, 15)), ((45, 6), (35, 14), (48, 21)),
                          ((57, 16), (44, 17), (52, 30)), ((59, 30), (49, 25), (51, 39)),
                          ((56, 43), (48, 34), (47, 46)), ((6, 29), (13, 24), (14, 37))):
            poly(s, c, tip, a, b)
        cut_face(s)
        rect(s, CLEAR, 40, 47, 24, 20)
        _bangs(s, c)

    def bun(s, c):
        ellipse(s, c, 41, 5, 17, 16)
        ellipse(s, c, 13, 14, 40, 34)
        cut_face(s)
        rect(s, CLEAR, 46, 36, 8, 14)
        poly(s, c, (13, 24), (47, 20), (48, 42), (44, 35), (35, 29), (24, 25), (18, 30), (13, 38))

    def twin(s, c):
        ellipse(s, c, 12, 13, 41, 36)
        ellipse(s, c, 45, 31, 15, 34)
        poly(s, c, (47, 58), (58, 58), (52, 70))
        cut_face(s)
        poly(s, c, (12, 28), (16, 28), (15, 45), (12, 42))
        _bangs(s, c)

    return {"bob": bob, "long": lambda s, c: bob(s, c, 74), "spiky": spiky, "bun": bun, "twin": twin}[style]


def hair(style: str, color, tie=None):
    dark, main, light = ramp(color)
    frame = new(W, H)
    shape = volume(frame, _hair_shape(style), (dark, main, mix(main, light, 0.35)), ((-1, -2), (-5, -9)))
    shine = new(W, H)
    for dx in range(-11, 12):                          # vệt bóng vòng cung
        if (dx + 11) % 6 != 5:
            rect(shine, light, 29 + dx, 20 + dx * dx // 28, 1, 2)
    for x, y1, y2 in ((20, 26, 33), (28, 25, 33), (37, 25, 34), (46, 28, 44), (50, 32, 50)):
        line(shine, dark, x, y1, x, y2)
    if style == "long":
        for x in (43, 47, 51):
            line(shine, dark, x, 48, x, 70)
    frame.blit(clip(shine, shape), (0, 0))
    if tie and style == "twin":
        rect(frame, tie, 47, 31, 6, 4)
    if tie and style == "bun":
        line(frame, tie, 41, 17, 49, 21, 3)
    return outline(frame)


# ------------------------------------------------------------ mũ nón
def hat(style: str, color=(46, 62, 128)):
    frame = new(W, H)
    if style in ("non_la", "non_to_su"):
        dark, main, light = ramp((232, 200, 122) if style == "non_la" else (206, 164, 82))
        volume(frame, lambda s, c: poly(s, c, (31, 3), (58, 26), (49, 30), (13, 30), (4, 26)),
               (dark, main, light), ((-2, -1), (-16, 0)))
        for row in (7, 13, 19):
            half = round(row * 1.17)
            line(frame, dark, 31 - half, 4 + row, 31 + half, 4 + row)
        line(frame, dark, 31, 4, 20, 29)
        line(frame, dark, 31, 4, 42, 29)
        if style == "non_la":                          # quai nón
            line(frame, (224, 110, 130), 46, 31, 33, 51)
    elif style == "hoa_sen":
        for dx, dy in ((0, -5), (5, -1), (3, 5), (-3, 5), (-5, -1)):
            volume(frame, lambda s, c: ellipse(s, c, 43 + dx - 4, 23 + dy - 4, 9, 9),
                   ((226, 112, 150), (255, 178, 204), (255, 226, 236)), ((-1, -1), (-4, -4)))
        ellipse(frame, (255, 214, 82), 41, 21, 6, 6)
    elif style == "noel":
        white = ((196, 204, 220), (240, 244, 252), (255, 255, 255))

        def cap(s, c):
            ellipse(s, c, 12, 8, 39, 30)
            poly(s, c, (24, 9), (44, 9), (57, 21), (52, 25))
            rect(s, CLEAR, 0, 26, W, 20)
        volume(frame, cap, _cloth_ramp((222, 46, 52)))
        volume(frame, lambda s, c: ellipse(s, c, 51, 18, 10, 10), white, ((-1, -1), (-3, -3)))
        volume(frame, lambda s, c: pygame.draw.rect(s, c, (10, 23, 42, 7), border_radius=3), white,
               ((0, -1), (0, -5)))
    elif style == "khan_trum":                         # khăn trùm của Trộm Gà, buộc túm phía sau
        cloth = ((66, 28, 40), (138, 48, 56), (204, 92, 84))
        volume(frame, lambda s, c: (poly(s, c, (48, 26), (62, 20), (59, 29)), poly(s, c, (48, 28), (61, 38), (52, 38))),
               cloth, ((-1, -1), (-3, -4)))

        def wrap(s, c):
            ellipse(s, c, 11, 11, 42, 38)
            rect(s, CLEAR, 0, 32, W, 30)
        volume(frame, wrap, cloth, ((-1, -2), (-6, -9)))
        for x, y in ((19, 19), (28, 16), (37, 20), (24, 26), (33, 27), (43, 28)):
            rect(frame, (250, 214, 120), x, y, 2, 2)
        line(frame, cloth[0], 12, 31, 50, 31)
    else:                                              # khăn đóng
        cloth = ramp(color)
        volume(frame, lambda s, c: (ellipse(s, c, 12, 10, 40, 16), rect(s, c, 12, 18, 40, 6),
                                    ellipse(s, c, 12, 18, 40, 12)), cloth, ((0, -2), (-3, -10)))
        for y in (16, 21, 25):
            line(frame, cloth[0], 13, y, 50, y)
        poly(frame, (240, 200, 80), (24, 15), (27, 20), (24, 25), (21, 20))
    return outline(frame)


# ------------------------------------------------------------ đồ cầm tay (cầm ở tay phía trước)
ROD_TIP = (3, 28)                       # đầu cần câu trong khung 64x84, nơi buộc dây câu
RODS = {"can_cau": ((150, 104, 52), (206, 166, 92), (112, 74, 38)),             # (thân, ngọn, mắt cần)
        "can_truc": ((196, 156, 40), (250, 218, 96), (206, 60, 52)),
        "can_long": ((40, 92, 150), (110, 196, 232), (246, 176, 40))}


def weapon(style: str):
    frame = new(W, H)
    x, y = 23, 66
    if style == "cuoc":
        line(frame, (150, 98, 54), x, 79, x - 4, 46, 2)
        line(frame, (186, 130, 78), x, 79, x - 4, 46)
        volume(frame, lambda s, c: poly(s, c, (x - 13, 47), (x - 3, 44), (x - 3, 49), (x - 13, 53)),
               ((104, 116, 132), (164, 178, 194), (222, 232, 240)), ((0, -1), (0, -4)))
    elif style == "cung":
        points = [(px, py) for _t, px, py in curve((x + 1, y - 15), (x - 15, y), (x + 1, y + 13), 18)]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            line(frame, (124, 142, 58), int(x1), int(y1), int(x2), int(y2), 2)
        for px, py in points[2::4]:
            rect(frame, (196, 206, 112), int(px), int(py), 1, 1)
        line(frame, (244, 240, 224), int(points[0][0]), int(points[0][1]), int(points[-1][0]), int(points[-1][1]))
        rect(frame, (196, 60, 52), x - 8, y - 2, 3, 4)
    elif style == "quat":
        volume(frame, lambda s, c: poly(s, c, (x, 70), (x - 13, 66), (x - 13, 60), (x - 8, 55), (x - 1, 54),
                                        (x + 3, 57)),
               ((150, 30, 40), (218, 58, 62), (246, 130, 112)), ((-1, 0), (-8, 0)))
        for dx, dy in ((-11, 63), (-8, 58), (-3, 56), (1, 57)):
            line(frame, (255, 220, 150), x, 69, x + dx, dy)
    elif style in RODS:
        thick, thin, knot = RODS[style]
        line(frame, thick, 27, 72, 13, 46, 2)
        line(frame, thin, 27, 72, *ROD_TIP)
        for px, py in ((22, 62), (17, 53), (11, 43)):
            rect(frame, knot, px, py, 2, 1)
        if style != "can_cau":                         # cần tốt có ống quấn dây và đầu cần sáng màu
            volume(frame, lambda s, c: ellipse(s, c, 20, 65, 8, 8), ramp(knot), ((-1, -1), (-3, -3)))
            rect(frame, WHITE, 23, 68, 1, 1)
            rect(frame, knot, ROD_TIP[0], ROD_TIP[1], 2, 2)
        if style == "can_long":                        # đầu rồng ở tay cầm
            for px, py in ((25, 75), (28, 71), (19, 59), (15, 51)):
                poly(frame, (255, 226, 96), (px, py), (px + 4, py - 3), (px + 3, py + 2))
    elif style == "bao_ga":                            # bao tải thò đầu con gà
        volume(frame, lambda s, c: (ellipse(s, c, 8, 47, 9, 9), poly(s, c, (10, 53), (16, 52), (18, 62), (9, 62))),
               ((196, 190, 184), (244, 240, 232), WHITE), ((-1, 0), (-3, -2)))
        rect(frame, (218, 44, 44), 10, 45, 2, 3)
        rect(frame, (218, 44, 44), 13, 44, 2, 4)
        poly(frame, (250, 176, 50), (8, 50), (4, 52), (8, 53))
        rect(frame, INK, 10, 50, 2, 2)
        volume(frame, lambda s, c: (ellipse(s, c, 3, 61, 23, 19), poly(s, c, (9, 58), (20, 58), (22, 66), (6, 66))),
               ((116, 80, 46), (182, 138, 84), (226, 190, 132)), ((-1, -1), (-6, -6)))
        line(frame, (92, 56, 34), 8, 63, 21, 63, 2)
        for px, py in ((9, 69), (14, 73), (19, 69), (13, 67)):
            line(frame, (140, 100, 58), px, py, px + 2, py + 2)
    else:                                              # đèn ông sao
        line(frame, (150, 98, 54), x, 68, x - 7, 52, 2)
        star = []
        for i in range(10):
            radius = 9 if i % 2 == 0 else 4
            angle = -pi / 2 + i * pi / 5
            star.append((x - 9 + radius * cos(angle), 48 + radius * sin(angle)))
        volume(frame, lambda s, c: poly(s, c, *star),
               ((200, 40, 40), (250, 92, 54), (255, 214, 92)), ((-1, -1), (-4, -4)))
        rect(frame, (255, 246, 190), x - 10, 47, 3, 3)
    return outline(frame)


# ------------------------------------------------------------ bảng tra cứu
# Món không có trong data.ITEMS là đồ riêng của NPC, người chơi không mua được.
FACE = {"face_01": (92, 120, 196), "face_02": (150, 92, 48)}
NPC_FACE = {"face_to_su": face_to_su, "face_nam_no": face_nam_no, "face_trom_ga": face_trom_ga}
HAIR = {
    "hair_bob_den": ("bob", (58, 52, 72), None),
    "hair_dinh_nau": ("spiky", (150, 92, 52), None),
    "hair_dai_do": ("long", (216, 52, 60), None),
    "hair_bui_den": ("bun", (66, 54, 66), (214, 60, 66)),
    "hair_hai_bim": ("twin", (240, 138, 172), (96, 196, 214)),
    "hair_dai_bach_kim": ("long", (214, 218, 236), None),
    "hair_to_su": ("bun", (222, 226, 236), None),
}
OUTFIT = {
    "outfit_vai_nau": ("vai", (176, 122, 76), (104, 84, 78), (92, 58, 40)),
    "outfit_ba_ba": ("ba_ba", (62, 60, 78), (50, 48, 64), (208, 46, 50)),
    "outfit_yem": ("yem", (250, 244, 236), (72, 64, 84), (220, 60, 70)),
    "outfit_ao_dai": ("ao_dai", (214, 44, 52), (250, 240, 224), (252, 206, 84)),
    "outfit_tu_than": ("tu_than", (142, 84, 60), (70, 52, 60), (236, 100, 134)),
    "outfit_ba_ba_hong": ("ba_ba", (240, 138, 172), (72, 60, 80), (250, 240, 224)),
    "outfit_tu_than_tim": ("tu_than", (134, 84, 176), (62, 48, 82), (250, 206, 96)),
    "outfit_ao_dai_trang": ("ao_dai", (246, 246, 250), (226, 230, 242), (120, 176, 226)),
    "outfit_ao_dai_ngoc": ("ao_dai", (38, 166, 150), (250, 244, 228), (252, 214, 104)),
    "outfit_ao_dai_vang": ("ao_dai", (246, 190, 60), (196, 48, 50), (214, 44, 52)),
    "outfit_to_su": ("ao_dai", (124, 80, 100), (70, 48, 58), (226, 152, 72)),
    "outfit_trom_ga": ("ba_ba", (92, 58, 78), (58, 50, 66), (236, 178, 62)),
    "outfit_nam_no": ("ba_ba", (66, 74, 104), (66, 92, 132), (44, 46, 58)),
}
HAT = {"hat_non_la": "non_la", "hat_hoa_sen": "hoa_sen", "hat_noel": "noel", "hat_khan_dong": "khan_dong",
       "hat_to_su": "non_to_su", "hat_trom_ga": "khan_trum"}
TURBAN = {"hat_khan_dong_do": (206, 46, 52), "hat_khan_dong_tim": (124, 72, 172)}
WEAPON = {"weapon_can_cau": "can_cau", "weapon_can_truc": "can_truc", "weapon_can_long": "can_long", "weapon_cuoc": "cuoc", "weapon_cung": "cung", "weapon_quat": "quat", "weapon_long_den": "long_den",
          "weapon_bao_ga": "bao_ga"}


def build() -> dict:
    """Đường dẫn trong assets/ -> hàm vẽ."""
    out = {
        "characters/body_legs/body_01": body_legs,
        "characters/head/head_01": head,
    }
    for key, iris in FACE.items():
        out[f"characters/face/{key}"] = lambda a=iris: face(a)
    for key, draw in NPC_FACE.items():
        out[f"characters/face/{key}"] = lambda a=draw: sheet([a(False), a(True)], 2)
    for key, args in HAIR.items():
        out[f"characters/hair/{key}"] = lambda a=args: hair(*a)
    for key, args in OUTFIT.items():
        out[f"characters/outfit/{key}"] = lambda a=args: outfit(*a)
    for key, style in HAT.items():
        out[f"characters/hat/{key}"] = lambda a=style: hat(a)
    for key, color in TURBAN.items():
        out[f"characters/hat/{key}"] = lambda a=color: hat("khan_dong", a)
    for key, style in WEAPON.items():
        out[f"characters/weapon/{key}"] = lambda a=style: weapon(a)
    return out
