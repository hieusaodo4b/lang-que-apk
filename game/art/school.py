"""Hình của Phu Tử Trận: chuột chữ, boss Trạng Chuột, Thầy Đồ và đồ đạc trong sân trường."""
from __future__ import annotations

import math
import random

import pygame

from . import avatar
from .pen import INK, WHITE, clip, curve, ellipse, line, mix, new, outline, poly, rect, sheet, volume

FURS = {"nau": ((104, 70, 56), (172, 124, 92), (226, 190, 150)), "xam": ((74, 78, 98), (132, 138, 162), (200, 206, 222)),
        "kem": ((168, 126, 84), (232, 198, 146), (255, 240, 206))}
RAGE = ((96, 18, 32), (196, 48, 46), (255, 140, 96))
SKIN, SKIN2 = (238, 160, 152), (196, 108, 110)
SOFT = ((-1, -1), (-4, -5))
CW, CH = 62, 44


def mouse(fur="nau", stretch=0, hop=0, legs=(0, 0, 0, 0), tail=0, eye="mo", mouth=False, rage=False, squash=0, sweat=False, sniff=0):
    """Nhìn trái, chân chạm mép dưới. legs: độ lệch ngang bốn chân; hop: nhấc khỏi đất."""
    s, c3 = new(CW, CH), RAGE if rage else FURS[fur]
    g = CH - 2 - hop; bx = 19 - stretch // 2; bw = 25 + stretch; by = g - 21 + squash; bh = 18 - squash
    for _t, x, y in curve((bx + bw - 3, g - 6), (bx + bw + 7, g - 2), (bx + bw + 5, g - 17 + tail), 22):
        rect(s, SKIN if _t > .15 else SKIN2, int(x), int(y), 2, 2)
    for i, (x, far) in enumerate(((bx + 5, 1), (bx + bw - 9, 1), (bx + 1, 0), (bx + bw - 5, 0))):
        x += legs[i]; col = SKIN2 if far else SKIN
        rect(s, c3[0] if far else c3[1], x, g - 6, 4, 4); rect(s, col, x - 2, g - 2 - (1 if far else 0), 6, 3)
    volume(s, lambda t, c: ellipse(t, c, bx, by, bw, bh), c3, SOFT)
    belly = new(CW, CH); ellipse(belly, mix(c3[2], WHITE, .45), bx + 2, by + bh - 7, bw - 6, 9)
    shape = new(CW, CH); ellipse(shape, WHITE, bx + 1, by, bw - 2, bh - 1); s.blit(clip(belly, shape), (0, 0))
    hx, hy = bx - 11, by - 5 + sniff + squash // 2
    volume(s, lambda t, c: ellipse(t, c, hx + 14, hy - 3, 10, 11), c3, ((-1, -1), (-3, -3))); ellipse(s, SKIN2, hx + 16, hy - 1, 6, 7)
    volume(s, lambda t, c: (ellipse(t, c, hx + 3, hy + 3, 20, 16), poly(t, c, (hx + 6, hy + 6), (hx, hy + 13), (hx + 9, hy + 18))), c3, SOFT)
    volume(s, lambda t, c: ellipse(t, c, hx + 5, hy - 5, 12, 13), c3, ((-1, -1), (-3, -4))); ellipse(s, SKIN, hx + 7, hy - 3, 8, 9)
    rect(s, (232, 96, 108), hx - 1, hy + 11, 3, 3)
    ex, ey = hx + 8, hy + 9
    if eye == "mo":
        ellipse(s, INK, ex, ey, 4, 5); rect(s, WHITE, ex, ey + 1, 2, 2)
    elif eye == "gian":
        ellipse(s, (255, 236, 90), ex - 1, ey, 6, 5); rect(s, (190, 10, 20), ex, ey + 1, 2, 3); line(s, INK, ex - 3, ey - 1, ex + 5, ey - 4, 2)
    elif eye == "so":
        ellipse(s, WHITE, ex - 1, ey - 1, 6, 7); rect(s, INK, ex, ey + 1, 2, 3); line(s, INK, ex, ey - 4, ex + 5, ey - 2)
    elif eye == "nham":
        line(s, INK, ex - 1, ey + 1, ex + 1, ey + 3); line(s, INK, ex + 1, ey + 3, ex + 4, ey + 1)
    elif eye == "x":
        line(s, INK, ex - 1, ey, ex + 3, ey + 4, 2); line(s, INK, ex + 3, ey, ex - 1, ey + 4, 2)
    if mouth:
        poly(s, (64, 6, 22), (hx + 1, hy + 15), (hx + 10, hy + 15), (hx + 8, hy + 21), (hx + 3, hy + 20)); rect(s, WHITE, hx + 2, hy + 14, 2, 4); rect(s, WHITE, hx + 5, hy + 14, 2, 3)
    else:
        rect(s, WHITE, hx + 2, hy + 15, 3, 3)
    ellipse(s, (250, 150, 140), ex + 5, ey + 4, 4, 3)
    out = outline(s, (60, 6, 20) if rage else INK)
    for dy in (0, 2): line(out, mix(c3[0], INK, .4), hx + 3, hy + 13 + dy, hx - 3, hy + 12 + dy * 2)
    if sweat:
        for x, y in ((hx + 22, hy - 4), (hx + 26, hy)): poly(out, (120, 210, 250), (x, y), (x + 2, y + 4), (x - 1, y + 4))
    return out


def lie(fur, flat):
    """Gục: nằm ngửa, bốn chân chổng lên."""
    s = pygame.transform.flip(mouse(fur, eye="x", legs=(-1, 1, 0, 0), stretch=2, tail=8, squash=flat), False, True)
    box = s.get_bounding_rect(); out = new(CW, CH); out.blit(s.subsurface(box), (box.x, CH - box.h)); return out


def mouse_frames(fur):
    run = lambda rage: [mouse(fur, 4, 2, (-6, 6, -7, 5), 6, "gian" if rage else "so", rage, rage), mouse(fur, 0, 4, (1, -1, 3, -4), 0, "gian" if rage else "so", rage, rage),
                        mouse(fur, -3, 1, (5, -6, 6, -7), -4, "gian" if rage else "so", rage, rage), mouse(fur, 1, 3, (-2, 3, -3, 2), 2, "gian" if rage else "so", rage, rage)]
    return [mouse(fur), mouse(fur, sniff=-1, tail=4), mouse(fur, sniff=0, eye="nham", squash=1, sweat=True), mouse(fur, sniff=1, eye="nham", squash=3, sweat=True),
            *run(False), *run(True),
            mouse(fur, 6, 7, (-9, 3, -10, 6), 8, "gian", True, True), mouse(fur, 0, 3, (3, -2, 5, -3), -5, "x", True), lie(fur, 0), lie(fur, 4)]


# ------------------------------------------------------------ boss
BW, BH = 236, 132
GREY = ((66, 60, 74), (126, 118, 132), (190, 184, 190))
ROBE = ((112, 18, 34), (192, 38, 44), (240, 104, 78)); ROBE2 = ((70, 12, 34), (140, 24, 42), (190, 60, 60))
GOLD = ((168, 98, 26), (240, 178, 56), (255, 236, 150)); BLACK = ((14, 12, 24), (40, 38, 60), (98, 96, 134))
WOOD = ((102, 58, 36), (168, 104, 60), (222, 164, 104)); INKY = ((14, 12, 30), (40, 36, 70), (104, 100, 156))


def brush_pen(s, px, py, ang, long=52, drip=True):
    """Bút lông khổng lồ: cầm ở (px, py), góc 0 chĩa sang trái, 90 chĩa lên."""
    a = math.radians(ang); dx, dy = -math.cos(a), -math.sin(a); nx, ny = -dy, dx
    at = lambda d, w: (px + dx * d + nx * w, py + dy * d + ny * w)
    volume(s, lambda t, c: poly(t, c, at(-24, -2.5), at(long, -2.5), at(long, 2.5), at(-24, 2.5)), WOOD, ((-1, -1), (-2, -3)))
    volume(s, lambda t, c: poly(t, c, at(long - 2, -5), at(long + 6, -6), at(long + 6, 6), at(long - 2, 5)), GOLD, ((-1, -1), (-3, -3)))
    volume(s, lambda t, c: poly(t, c, at(long + 5, -6), at(long + 12, -9), at(long + 20, -6), at(long + 31, 1), at(long + 20, 7), at(long + 12, 9), at(long + 5, 6)), INKY, ((-1, -2), (-4, -5)))
    volume(s, lambda t, c: poly(t, c, at(-24, -4), at(-29, -3), at(-29, 3), at(-24, 4)), GOLD, ((-1, -1), (-2, -2)))
    return at(long + 28, 0)


def boss(hd=(0, 0), bd=0, squash=0, ang=80, hand=(-20, -2), step=(0, 0), eye="mo", mouth=0, wing=0, lift=0, hat=(0, 0), rage=False, arm2=0, ink=False, armed=True):
    """Trạng Chuột đứng hai chân, nhìn trái. Chân ở (118, BH-2)."""
    s, g, cx = new(BW, BH), BH - 3 - lift, 118
    fur = ((96, 40, 52), (164, 74, 74), (232, 148, 128)) if rage else GREY
    for _t, x, y in curve((cx + 20, g - 12), (cx + 48, g + 2), (cx + 46, g - 34 + bd * 2), 60):       # đuôi
        w = 4 if _t < .6 else 3; rect(s, mix(SKIN2, SKIN, _t), int(x), int(y), w, w)
    for x, off in ((cx + 8, step[1]), (cx - 16, step[0])):                                                 # bàn chân
        volume(s, lambda t, c: ellipse(t, c, x - 7 + off, g - 8 - (3 if off < 0 else 0), 21, 9), ((166, 88, 92), SKIN, (255, 206, 196)), ((-1, -1), (-3, -3)))
        for k in (0, 5, 10): rect(s, WHITE, x - 7 + off + k, g - 3 - (3 if off < 0 else 0), 2, 2)
    ty = g - 58 + bd + squash
    # tay sau vung
    volume(s, lambda t, c: poly(t, c, (cx + 18, ty + 10), (cx + 30, ty + 18 - arm2), (cx + 36, ty + 36 - arm2 * 2), (cx + 24, ty + 40 - arm2 * 2), (cx + 14, ty + 26)), ROBE2, ((-1, -1), (-4, -3)))
    volume(s, lambda t, c: ellipse(t, c, cx + 24, ty + 34 - arm2 * 2, 10, 9), fur, ((-1, -1), (-3, -3)))
    # áo thụng
    robe = volume(s, lambda t, c: (ellipse(t, c, cx - 26, ty + 4, 52, 46 - squash), poly(t, c, (cx - 22, ty + 20), (cx + 22, ty + 20), (cx + 29, g - 5), (cx - 29, g - 5))), ROBE, ((-2, -2), (-9, -8)))
    trim = new(BW, BH); rect(trim, GOLD[0], 0, g - 10, BW, 6); rect(trim, GOLD[1], 0, g - 10, BW, 4)
    for x in range(cx - 30, cx + 30, 7): poly(trim, ROBE[0], (x, g - 7), (x + 3, g - 10), (x + 6, g - 7))
    for x in (cx - 13, cx + 17): line(trim, ROBE[0], x, ty + 36, x - 2, g - 11, 2)
    s.blit(clip(trim, robe), (0, 0))
    volume(s, lambda t, c: rect(t, c, cx - 17, ty + 17, 23, 20 - squash // 2), GOLD, ((-1, -1), (-9, -9)))              # bổ tử
    rect(s, (32, 74, 120), cx - 14, ty + 20, 17, 14 - squash // 2)
    ellipse(s, (232, 72, 60), cx - 8, ty + 21, 6, 6)
    for k in (0, 6, 12): poly(s, (150, 214, 236), (cx - 14 + k, ty + 33 - squash // 2), (cx - 12 + k, ty + 28), (cx - 9 + k, ty + 33 - squash // 2))
    volume(s, lambda t, c: poly(t, c, (cx - 27, ty + 38 - squash), (cx + 27, ty + 38 - squash), (cx + 28, ty + 43 - squash), (cx - 28, ty + 43 - squash)), ((22, 70, 74), (46, 132, 126), (130, 210, 190)), ((0, -1), (0, -3)))
    # đầu
    x0, y0 = cx - 30 + hd[0], ty - 34 + hd[1]
    volume(s, lambda t, c: ellipse(t, c, x0 + 40, y0 + 0, 19, 20), fur, ((-1, -1), (-4, -4))); ellipse(s, SKIN2, x0 + 43, y0 + 4, 12, 13)
    volume(s, lambda t, c: (ellipse(t, c, x0 + 8, y0 + 6, 45, 36), poly(t, c, (x0 + 14, y0 + 14), (x0 - 8, y0 + 28), (x0 - 4, y0 + 36), (x0 + 20, y0 + 40))), fur, ((-2, -2), (-8, -9)))
    if mouth:
        poly(s, (110, 16, 30), (x0 - 2, y0 + 36), (x0 + 20, y0 + 34), (x0 + 16, y0 + 37 + mouth * 2), (x0 + 2, y0 + 36 + mouth * 2)); ellipse(s, (230, 90, 100), x0 + 4, y0 + 33 + mouth * 2, 10, 4)
    volume(s, lambda t, c: ellipse(t, c, x0 - 6, y0 + 25, 24, 14), tuple(mix(k, WHITE, .35) for k in fur), ((-1, -1), (-4, -4)))
    for k in (0, 5): rect(s, (170, 160, 120), x0 - 1 + k, y0 + 37, 5, 8); rect(s, (255, 252, 230), x0 - 1 + k, y0 + 37, 4, 7)
    volume(s, lambda t, c: ellipse(t, c, x0 - 10, y0 + 23, 10, 9), ((150, 40, 60), (236, 92, 108), (255, 190, 190)), ((-1, -1), (-3, -3)))
    volume(s, lambda t, c: ellipse(t, c, x0 + 22, y0 - 6, 20, 22), fur, ((-1, -1), (-4, -5))); ellipse(s, SKIN, x0 + 25, y0 - 2, 13, 15)
    for ex in (x0 + 3, x0 + 16):
        ey = y0 + 15
        if eye in ("mo", "gian"):
            ellipse(s, INK, ex - 1, ey - 1, 10, 11); ellipse(s, (255, 244, 170) if eye == "mo" else (255, 214, 60), ex, ey, 8, 9)
            ellipse(s, (180, 16, 24) if eye == "gian" else INK, ex + 1, ey + 3, 4, 5); rect(s, WHITE, ex + 1, ey + 3, 2, 2)
            poly(s, INK, (ex - 3, ey - 2), (ex + 8, ey + (3 if ex < x0 + 10 else -1)), (ex + 8, ey - 2), (ex - 2, ey - 6)) if ex < x0 + 10 else poly(s, INK, (ex - 2, ey + 3), (ex + 11, ey - 5), (ex + 9, ey - 8), (ex - 3, ey - 2))
        elif eye == "nham":
            line(s, INK, ex, ey + 2, ex + 3, ey + 6, 2); line(s, INK, ex + 3, ey + 6, ex + 7, ey + 2, 2)
        else:
            for w in (5, 2): pygame.draw.circle(s, INK if w == 5 else WHITE, (ex + 4, ey + 4), w)
            pygame.draw.circle(s, INK, (ex + 4, ey + 4), 5, 2)
    # mũ cánh chuồn
    hx, hy = x0 + 9 + hat[0], y0 - 12 + hat[1]
    for side, tip in ((-1, (hx - 27, hy + 7 + wing)), (1, (hx + 63, hy + 7 - wing))):
        root = hx + (2 if side < 0 else 34)
        volume(s, lambda t, c: (ellipse(t, c, tip[0] - (2 if side < 0 else 17), tip[1] - 5, 20, 10), poly(t, c, (root, hy + 10), (tip[0] + (12 if side < 0 else -10), tip[1] - 2), (tip[0] + (12 if side < 0 else -10), tip[1] + 3), (root, hy + 14))), BLACK, ((-1, -1), (-3, -4)))
        ellipse(s, GOLD[1], tip[0] + (4 if side < 0 else -11), tip[1] - 2, 7, 4)
    volume(s, lambda t, c: ellipse(t, c, hx + 12, hy - 10, 22, 22), BLACK, ((-1, -1), (-5, -6)))
    volume(s, lambda t, c: (rect(t, c, hx, hy + 6, 36, 10), ellipse(t, c, hx, hy, 36, 14)), BLACK, ((-1, -1), (-7, -6)))
    rect(s, GOLD[0], hx + 1, hy + 13, 34, 3); rect(s, GOLD[1], hx + 1, hy + 13, 33, 2)
    volume(s, lambda t, c: ellipse(t, c, hx + 9, hy + 4, 9, 9), GOLD, ((-1, -1), (-3, -3))); rect(s, (230, 50, 50), hx + 12, hy + 7, 3, 3)
    # tay trước cầm bút
    hxx, hyy = cx - 22 + hand[0], ty + 30 + hand[1]
    tip = brush_pen(s, hxx, hyy, ang) if armed else (0, 0)
    volume(s, lambda t, c: poly(t, c, (cx - 8, ty + 8), (cx + 4, ty + 14), (hxx + 12, hyy + 11), (hxx + 1, hyy + 9), (hxx + 1, hyy - 5)), ROBE, ((-1, -2), (-5, -5)))
    poly(s, GOLD[1], (hxx, hyy - 6), (hxx + 3, hyy - 7), (hxx + 4, hyy + 9), (hxx + 1, hyy + 9))
    volume(s, lambda t, c: ellipse(t, c, hxx - 6, hyy - 5, 11, 11), fur, ((-1, -1), (-3, -3)))
    out = outline(s, (48, 4, 18) if rage else INK)
    for dy in (0, 3, 6): line(out, (40, 30, 40), x0 + 2, y0 + 30 + dy // 2, x0 - 15, y0 + 27 + dy * 2)
    if ink:                                            # vệt mực văng khi bổ bút
        for k, (dx, dy, r) in enumerate(((-2, -2, 6), (-9, -8, 4), (7, -9, 4), (-15, -3, 3), (13, -4, 3), (2, -15, 2), (-12, -16, 2))):
            pygame.draw.circle(out, INKY[1], (int(max(4, tip[0] + dx)), int(min(BH - 4, tip[1] + dy))), r); pygame.draw.circle(out, INKY[2], (int(max(4, tip[0] + dx)) - 1, int(min(BH - 4, tip[1] + dy)) - 1), max(1, r // 3))
    return out


def fallen(k):
    s = boss(eye="xoay", ang=100, squash=8, mouth=2, armed=False); s = pygame.transform.rotate(pygame.transform.scale2x(s), -[24, 58, 84][k])
    s = pygame.transform.scale(s, (s.get_width() // 2, s.get_height() // 2)); b = s.get_bounding_rect(); out = new(BW, BH); out.blit(s.subsurface(b), ((BW - b.w) // 2 + 6 * k, BH - b.h)); return out


def boss_frames():
    return [boss(), boss(bd=1, hd=(0, 1), wing=2, ang=76), boss(bd=2, hd=(0, 1), wing=3, ang=75), boss(bd=1, wing=1, ang=77),
            boss(eye="xoay", hd=(-2, 3), ang=20, hand=(0, 6), wing=5, mouth=2), boss(eye="xoay", hd=(2, 3), ang=17, hand=(0, 6), wing=-4, mouth=2),
            boss(step=(-5, 4), bd=-1, wing=-3, arm2=3, ang=80), boss(bd=1, wing=3, ang=76), boss(step=(5, -5), bd=-1, wing=-3, arm2=-2, ang=80), boss(bd=1, wing=3, ang=76), boss(eye="nham", hd=(6, -1), ang=86, wing=-5, mouth=2), boss(eye="gian", rage=True, mouth=4, wing=-4, hd=(0, -2), ang=84, arm2=6),
            boss(eye="gian", hd=(3, 0), bd=2, squash=3, ang=96, hand=(-14, -6), wing=3), boss(eye="gian", hd=(5, -2), bd=-1, ang=124, hand=(12, -16), wing=-4, mouth=2, arm2=6), boss(eye="gian", hd=(6, -3), bd=-2, ang=138, hand=(14, -20), wing=-6, mouth=3, arm2=9),
            boss(eye="gian", hd=(-3, 1), ang=62, hand=(-2, -8), wing=4, mouth=3), boss(eye="gian", hd=(-7, 5), bd=3, squash=4, ang=-14, hand=(-4, 0), wing=7, mouth=4, ink=True), boss(eye="gian", hd=(-7, 6), bd=3, squash=5, ang=-15, hand=(-4, 1), wing=5, mouth=3, ink=True),
            boss(eye="xoay", hd=(4, 2), squash=5, ang=62, hand=(-20, 4), mouth=3, hat=(0, -6)), fallen(0), fallen(1), fallen(2)]


# ------------------------------------------------------------ đồ đạc
STONE = ((104, 106, 122), (160, 162, 172), (214, 214, 214)); OAK = ((92, 50, 34), (152, 92, 54), (206, 146, 92))
RED = ((118, 24, 30), (188, 44, 40), (236, 100, 74)); GILT = ((166, 104, 28), (240, 184, 62), (255, 236, 150))
TILE = ((126, 48, 34), (196, 84, 50), (240, 138, 86)); PAPER = ((196, 168, 118), (246, 230, 188), (255, 250, 226)); NIGHT = ((18, 18, 34), (46, 44, 72), (112, 108, 150))
CREAM = ((206, 180, 140), (246, 228, 190), (255, 248, 224))


def scribble(s, x, y, tall, color, rng, wide=5):
    """Một cột chữ viết tay."""
    while tall > 5:
        for _ in range(3):
            a = x + rng.randrange(wide); b = y + rng.randrange(5)
            line(s, color, a, b, x + rng.randrange(wide), y + rng.randrange(5))
        y += 7; tall -= 7


def gac_khue():
    """Gác Khuê: cổng lầu hai tầng, cửa sổ tròn tỏa tia."""
    s = new(190, 206)
    volume(s, lambda t, c: rect(t, c, 12, 186, 166, 18), STONE, ((0, -2), (0, -11)))
    for x in range(12, 178, 21): line(s, STONE[0], x, 192, x, 203)
    volume(s, lambda t, c: rect(t, c, 70, 192, 50, 12), STONE, ((0, -2), (0, -6)))
    for x in (24, 142):                                       # bốn trụ gạch
        volume(s, lambda t, c: rect(t, c, x, 122, 24, 66), CREAM, ((-2, 0), (-12, 0)))
        rect(s, RED[1], x + 6, 130, 12, 50); rect(s, GILT[1], x + 6, 130, 12, 2); rect(s, GILT[1], x + 6, 178, 12, 2); scribble(s, x + 9, 136, 40, GILT[2], random.Random(x))
    rect(s, (60, 34, 40), 48, 126, 94, 60); [line(s, mix((250, 190, 120), (255, 236, 186), k / 40), 55, 130 + k, 135, 130 + k) for k in range(40)]
    for x, w in ((52, 30), (76, 26), (96, 28), (116, 24)): ellipse(s, (96, 126, 64), x, 150, w, 22)
    rect(s, (128, 168, 74), 55, 164, 81, 22); poly(s, (224, 176, 124), (88, 164), (102, 164), (116, 186), (74, 186)); rect(s, TILE[1], 86, 152, 18, 5); rect(s, CREAM[1], 89, 157, 12, 8); rect(s, RED[0], 93, 159, 4, 6)
    for x in (48, 136): volume(s, lambda t, c: rect(t, c, x, 122, 7, 66), RED, ((-1, 0), (-4, 0)))
    volume(s, lambda t, c: rect(t, c, 20, 112, 150, 12), RED, ((0, -2), (0, -7)))
    for x in range(26, 166, 12): rect(s, GILT[1], x, 116, 5, 3)

    def roof(y, half, tall, lift):
        volume(s, lambda t, c: poly(t, c, (95 - half + 18, y), (95 + half - 18, y), (95 + half - 4, y + tall - 8), (95 + half + 6, y + tall - lift), (95 + half - 2, y + tall + 3), (95 - half + 2, y + tall + 3), (95 - half - 6, y + tall - lift), (95 - half + 4, y + tall - 8)), TILE, ((-1, -2), (-6, -9)))
        for x in range(int(95 - half + 10), int(95 + half - 8), 7): line(s, TILE[0], x, y + tall, int(95 + (x - 95) * .74), y + 4)
        rect(s, STONE[2], 95 - half + 16, y - 4, half * 2 - 32, 5); rect(s, STONE[0], 95 - half + 16, y, half * 2 - 32, 1)
        for d in (-1, 1): poly(s, STONE[1], (95 + d * (half - 16), y + 1), (95 + d * (half - 10), y - 10), (95 + d * (half - 22), y - 4))
    roof(82, 80, 28, 10)
    volume(s, lambda t, c: rect(t, c, 48, 38, 94, 44), RED, ((-2, -1), (-20, -4)))
    for x in (48, 134): volume(s, lambda t, c: rect(t, c, x, 38, 8, 44), OAK, ((-1, 0), (-4, 0)))
    pygame.draw.circle(s, GILT[0], (95, 60), 20); pygame.draw.circle(s, GILT[1], (95, 59), 19); pygame.draw.circle(s, (255, 244, 190), (95, 60), 14)
    for k in range(12):
        a = k * math.pi / 6; line(s, RED[0], int(95 + 5 * math.cos(a)), int(60 + 5 * math.sin(a)), int(95 + 14 * math.cos(a)), int(60 + 14 * math.sin(a)), 2)
    pygame.draw.circle(s, RED[1], (95, 60), 5)
    rect(s, NIGHT[1], 74, 84, 42, 14); rect(s, GILT[1], 74, 84, 42, 2); rect(s, GILT[1], 74, 96, 42, 2)
    for x in (80, 92, 104): scribble(s, x, 88, 8, GILT[2], random.Random(x), 8)
    roof(12, 62, 28, 11)
    volume(s, lambda t, c: ellipse(t, c, 89, 0, 12, 12), GILT, ((-1, -1), (-4, -4)))
    return outline(s)


def bia_rua():
    """Bia đá đội trên lưng rùa."""
    s = new(60, 74)
    volume(s, lambda t, c: (ellipse(t, c, 1, 54, 14, 12), rect(t, c, 8, 58, 8, 8)), STONE, SOFT); rect(s, INK, 5, 58, 2, 2)
    volume(s, lambda t, c: (ellipse(t, c, 9, 48, 46, 24), rect(t, c, 12, 62, 8, 10), rect(t, c, 42, 62, 8, 10)), STONE, ((-2, -2), (-8, -8)))
    for x in (20, 30, 40): line(s, STONE[0], x, 64, x + 4, 58); line(s, STONE[0], x + 4, 58, x + 9, 64)
    volume(s, lambda t, c: (ellipse(t, c, 17, 2, 30, 26), rect(t, c, 17, 14, 30, 42)), STONE, ((-1, -1), (-24, -2)))
    ellipse(s, STONE[0], 27, 6, 10, 9); ellipse(s, STONE[1], 29, 8, 6, 5)
    for x in (22, 28, 34, 40): scribble(s, x, 19, 34, (112, 114, 130), random.Random(x), 3)
    return outline(s)


def cau_doi():
    """Trụ treo đôi câu đối đỏ và đèn lồng."""
    s = new(46, 92)
    volume(s, lambda t, c: rect(t, c, 21, 8, 5, 82), OAK, ((-1, 0), (-3, 0))); volume(s, lambda t, c: rect(t, c, 2, 12, 42, 4), OAK, ((0, -1), (0, -2)))
    for x in (4, 29):
        volume(s, lambda t, c: rect(t, c, x, 18, 13, 52), RED, ((-1, 0), (-9, 0))); rect(s, GILT[1], x, 18, 13, 3); rect(s, GILT[1], x, 67, 13, 3); scribble(s, x + 3, 25, 42, INK, random.Random(x + 3), 7)
    volume(s, lambda t, c: ellipse(t, c, 14, 0, 18, 13), ((176, 60, 26), (250, 150, 50), (255, 236, 150)), SOFT); rect(s, GILT[0], 20, 12, 7, 2)
    volume(s, lambda t, c: ellipse(t, c, 14, 82, 19, 9), STONE, SOFT)
    return outline(s)


def ban_do():
    """Bàn thấp của Thầy Đồ: giấy, nghiên, ống bút, ấm trà."""
    s = new(92, 50)
    for x in (8, 76): volume(s, lambda t, c: poly(t, c, (x, 28), (x + 8, 28), (x + 10, 48), (x - 2, 48)), OAK, ((-1, 0), (-4, 0)))
    volume(s, lambda t, c: poly(t, c, (10, 14), (82, 14), (90, 30), (2, 30)), OAK, ((0, -1), (-4, -9))); rect(s, OAK[0], 2, 30, 88, 4)
    volume(s, lambda t, c: poly(t, c, (28, 16), (58, 16), (61, 28), (25, 28)), PAPER, ((-1, 0), (-4, -3)))
    for x in (33, 39, 45, 51): scribble(s, x, 18, 11, NIGHT[1], random.Random(x), 3)
    volume(s, lambda t, c: ellipse(t, c, 62, 20, 15, 8), NIGHT, SOFT)
    volume(s, lambda t, c: rect(t, c, 12, 10, 10, 14), ((44, 84, 130), (92, 146, 196), (190, 226, 246)), ((-1, 0), (-5, 0)))
    for x, h in ((14, 0), (17, 3), (20, 1)): line(s, OAK[2], x, 10, x - 1 + h // 2, h + 2); rect(s, NIGHT[1], x - 2 + h // 2, h, 3, 4)
    volume(s, lambda t, c: ellipse(t, c, 76, 10, 11, 10), RED, SOFT)
    return outline(s)


def ghe_hoc():
    """Bàn học trò với quyển vở."""
    s = new(54, 30)
    for x in (6, 42): rect(s, OAK[0], x, 14, 5, 15)
    volume(s, lambda t, c: poly(t, c, (6, 8), (48, 8), (53, 17), (1, 17)), OAK, ((0, -1), (-3, -5))); rect(s, OAK[0], 1, 17, 52, 3)
    volume(s, lambda t, c: poly(t, c, (17, 8), (36, 8), (38, 14), (16, 14)), PAPER, ((-1, 0), (-3, -2))); line(s, PAPER[0], 27, 8, 27, 14)
    volume(s, lambda t, c: ellipse(t, c, 40, 8, 8, 5), NIGHT, SOFT)
    return outline(s)


def nghien():
    """Nghiên mực khổng lồ, cây bút gác ngang."""
    s = new(98, 56)
    volume(s, lambda t, c: ellipse(t, c, 4, 14, 84, 40), ((40, 40, 56), (82, 82, 102), (146, 146, 164)), ((-2, -3), (-9, -10)))
    ellipse(s, (30, 30, 46), 14, 18, 64, 25); ellipse(s, (20, 18, 44), 16, 21, 60, 21); ellipse(s, (70, 68, 120), 24, 24, 26, 6); ellipse(s, (150, 150, 206), 28, 25, 10, 2)
    volume(s, lambda t, c: poly(t, c, (40, 26), (93, 3), (95, 8), (43, 31)), OAK, ((-1, -1), (-2, -3))); volume(s, lambda t, c: poly(t, c, (43, 24), (47, 31), (34, 36), (24, 36), (33, 28)), NIGHT, SOFT); rect(s, GILT[1], 42, 25, 4, 5)
    return outline(s)


def hang_chuot():
    s = new(56, 34)
    volume(s, lambda t, c: (ellipse(t, c, 2, 6, 52, 46), rect(t, (0, 0, 0, 0), 0, 32, 56, 10)), ((106, 70, 46), (160, 112, 72), (212, 164, 112)), ((-1, -2), (-6, -8)))
    ellipse(s, (34, 18, 22), 17, 14, 24, 32); rect(s, (0, 0, 0, 0), 0, 33, 56, 1)
    for x, y in ((6, 28), (46, 29), (12, 14)): ellipse(s, STONE[1], x, y - 2, 7, 5)
    poly(s, PAPER[1], (40, 30), (50, 27), (52, 31), (43, 33)); line(s, NIGHT[1], 44, 30, 49, 29)
    return outline(s)


def the_chu(width):  # vẽ nửa cỡ rồi phóng 2x
    """Tấm giấy dán tên từ trên lưng chuột; `width` theo bề ngang chữ."""
    s = new(width, 18)
    volume(s, lambda t, c: poly(t, c, (2, 2), (width - 4, 1), (width - 2, 8), (width - 3, 15), (width // 2 + 3, 15), (width // 2, 17), (width // 2 - 3, 15), (3, 15), (1, 9)), PAPER, ((0, -1), (-1, -4)))
    return outline(s)



def face_thay_do(blink):
    """Kính tròn, mày trắng hiền, râu bạc ba chòm."""
    s = new(64, 84); white = ((160, 164, 186), (222, 226, 236), WHITE); beard = new(64, 84)
    volume(beard, lambda t, c: poly(t, c, (20, 50), (35, 50), (34, 58), (30, 68), (27, 73), (24, 67), (21, 58)), white, ((-1, -1), (-5, -3)))
    for x, y in ((25, 63), (29, 66)): line(beard, white[0], x, 54, x, y)
    s.blit(outline(beard, (0, 0, 0)), (0, 0))
    poly(s, WHITE, (26, 48), (15, 51), (12, 57), (18, 54), (27, 52)); poly(s, WHITE, (28, 48), (38, 50), (42, 56), (36, 54), (27, 52)); line(s, white[0], 15, 54, 26, 51); line(s, white[0], 28, 51, 39, 54)
    line(s, (170, 70, 66), 25, 53, 30, 53)
    for x, w in ((15, 11), (29, 12)):
        ellipse(s, (70, 52, 40), x, 37, w, 11); ellipse(s, (232, 244, 248), x + 1, 38, w - 2, 9)
        if blink: line(s, INK, x + 3, 43, x + w - 4, 43)
        else: rect(s, INK, x + 3, 41, 3, 5); rect(s, WHITE, x + 3, 41, 1, 2)
        rect(s, WHITE, x + w - 5, 39, 2, 2)
    line(s, (70, 52, 40), 25, 41, 30, 41); line(s, (70, 52, 40), 40, 41, 46, 39)
    poly(s, WHITE, (13, 34), (24, 32), (25, 35), (15, 37)); poly(s, WHITE, (29, 35), (30, 32), (41, 33), (42, 37))
    return s


def quat_nan():
    """Quạt giấy có chữ."""
    s = new(64, 84); pts = [(23, 69)] + [(int(23 + 21 * math.cos(math.radians(a))), int(69 - 21 * math.sin(math.radians(a)))) for a in range(80, 201, 12)]
    volume(s, lambda t, c: poly(t, c, *pts), PAPER, ((-1, 0), (-4, -4)))
    for a in range(90, 200, 22): line(s, OAK[1], 23, 69, int(23 + 19 * math.cos(math.radians(a))), int(69 - 19 * math.sin(math.radians(a))))
    for x, y in ((10, 56), (14, 52), (19, 52), (7, 62)): rect(s, NIGHT[1], x, y, 3, 2)
    return outline(s)


def bia_thi_si() -> pygame.Surface:
    """Bia Thi Sĩ: bia rùa với chữ thiếp vàng, trán bia vàng và dải lụa đỏ."""
    s = bia_rua()
    rect(s, STONE[2], 20, 18, 24, 35)
    for x, tall in ((22, 31), (28, 34), (34, 30), (40, 33)):
        scribble(s, x, 20, tall, (206, 142, 22), random.Random(x * 3), 3)
    volume(s, lambda t, c: ellipse(t, c, 26, 5, 12, 11), GILT, SOFT)
    ellipse(s, RED[1], 29, 8, 6, 5)
    rect(s, GILT[2], 31, 10, 2, 1)
    ribbon = new(*s.get_size())
    volume(ribbon, lambda t, c: (poly(t, c, (15, 15), (20, 12), (20, 38), (17, 44), (13, 40)), poly(t, c, (45, 12), (50, 15), (52, 40), (48, 44), (45, 38))), RED, ((-1, 0), (-2, 0)))
    s.blit(outline(ribbon), (0, 0))
    picture = new(s.get_width(), s.get_height() + 16)     # chừa chỗ trống trên nóc để bảng tên không đè lên bia
    picture.blit(s, (0, 16))
    return picture


def build() -> dict:
    out = {f"props/{draw.__name__}": draw for draw in (gac_khue, bia_rua, bia_thi_si, cau_doi, ban_do, ghe_hoc, nghien, hang_chuot)}
    out["foes/chuot_chu"] = lambda: sheet([frame for fur in FURS for frame in mouse_frames(fur)], 16)      # mỗi màu lông một hàng
    out["bosses/trang_chuot"] = lambda: sheet(boss_frames(), 6)
    out["characters/face/face_thay_do"] = lambda: sheet([face_thay_do(False), face_thay_do(True)], 2)
    out["characters/outfit/outfit_thay_do"] = lambda: avatar.outfit("ao_dai", (54, 104, 138), (246, 242, 230), (240, 200, 96))
    out["characters/hat/hat_thay_do"] = lambda: avatar.hat("khan_dong", (52, 66, 116))
    out["characters/hair/hair_thay_do"] = lambda: avatar.hair("bun", (226, 228, 236), (60, 80, 130))
    out["characters/weapon/weapon_quat_nan"] = quat_nan
    return out
