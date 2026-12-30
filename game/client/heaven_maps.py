"""Ba phòng trên Đỉnh Các: Vườn Đào Tiên, Phòng Gương, Lầu Chuông. Rộng hơn năm tầng dưới (tower_maps.py) để có chỗ cho luật riêng của từng phòng (core/rules.py)."""
from __future__ import annotations

import math
import random

import pygame

from ..art import heaven
from ..art.pen import INK, WHITE, ellipse, line, mix, new, poly, rect
from ..core import data, rules
from . import maps
from .maps import GameMap, Prop

W, H, WALL = 760, 340, 112                    # cỡ phòng, chân tường
GATE = 700                                    # tâm cổng lên tầng
GOLD = (236, 178, 62)
WALK = pygame.Rect(10, 118, 740, 200)
# đồ đạc: (ảnh, x, y chân, nửa bề ngang ô chắn đường, 0 là đi xuyên qua được)
FURNITURE = {
    "tower6": (*(("props/cay_dao_tien", x, y, 14) for x, y in rules.TREES), ("props/ban_da", 250, 280, 24), ("props/rock", 60, 290, 17),
               ("props/lu_huong", 636, 128, 15), ("props/grass_tuft", 470, 306, 0), ("props/grass_tuft", 90, 200, 0)),
    "tower7": (("props/guong_dung", 150, 190, 25), ("props/guong_dung", 270, 312, 25), ("props/guong_vo", 500, 180, 25), ("props/guong_dung", 610, 306, 25),
               ("props/den_nguyet", 96, 302, 10), ("props/den_nguyet", 380, 142, 10), ("props/den_nguyet", 730, 210, 10)),
    "tower8": (("props/dai_chuong", 380, 160, 56), ("props/trong_dai", 170, 146, 34), ("props/trong_dai", 590, 146, 34), ("props/lu_huong", 270, 138, 15),
               ("props/lu_huong", 490, 138, 15), ("props/den_tru", 70, 146, 11), ("props/chong_sach", 690, 300, 11)),
}
# chỗ đứng của 4 con loại một, 3 con loại hai, rồi tới boss
HOMES = {"tower6": ((240, 200), (320, 240), (440, 200), (480, 270), (370, 300), (540, 200), (670, 250), (650, 190)),
         "tower7": ((230, 180), (310, 240), (420, 190), (460, 290), (380, 230), (550, 240), (650, 170), (590, 200)),
         "tower8": ((230, 200), (290, 270), (440, 210), (480, 290), (380, 240), (550, 200), (640, 260), (600, 200))}


def tone(color, k): return tuple(max(0, min(255, round(v * k))) for v in color[:3])


def grad(s, area, colors, step=4):
    """Chuyển màu theo từng dải, giữ chất pixel."""
    x, y, w, h = area
    for k in range(0, h, step):
        t = k / max(1, h - 1) * (len(colors) - 1); i = min(len(colors) - 2, int(t)); rect(s, mix(colors[i], colors[i + 1], t - i), x, y + k, w, min(step, h - k))


def glow(s, x, y, rx, ry, color, power=.5, steps=9):
    """Quầng sáng cộng vào cảnh."""
    layer = pygame.Surface((rx * 2, ry * 2))
    for k in range(steps):
        t = (k + 1) / steps; pygame.draw.ellipse(layer, tone(color, power * t * t), (rx * (1 - (1 - k / steps)), ry * (k / steps), rx * 2 * (1 - k / steps), ry * 2 * (1 - k / steps)))
    s.blit(layer, (x - rx, y - ry), special_flags=pygame.BLEND_RGB_ADD)


def shade(s, x, y, rx, ry, dark=70):
    layer = new(rx * 2, ry * 2); pygame.draw.ellipse(layer, (16, 10, 34, dark), (0, 0, rx * 2, ry * 2)); s.blit(layer, (x - rx, y - ry))


def vignette(s, color, sides=True):
    """Hai bên và mép dưới tối dần để mắt nhìn vào giữa sân."""
    layer = pygame.Surface((W, H)); layer.fill(WHITE)
    for k in range(18):
        c = mix(color, WHITE, k / 18); pygame.draw.rect(layer, c, (k * 4 if sides else 0, 0, W - (k * 8 if sides else 0), H - k * 2), 4 if sides else 2)
        if sides: rect(layer, c, 0, H - k * 2 - 2, W, 2) if k < 10 else None
    s.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def slabs(s, color, rng, w=48, h=24, top=WALL, crack=.1, joint=.74):
    for row, y in enumerate(range(top, H, h)):
        for x in range(-(row % 2 * w // 2), W, w):
            c = tone(color, rng.uniform(.95, 1.05)); rect(s, c, x, y, w, h); line(s, tone(c, 1.13), x + 1, y + 1, x + w - 2, y + 1); line(s, tone(c, 1.07), x + 1, y + 1, x + 1, y + h - 2)
            pygame.draw.rect(s, tone(color, joint), (x, y, w + 1, h + 1), 1)
            for _ in range(3): rect(s, tone(c, .93), x + rng.randrange(4, w - 6), y + rng.randrange(4, h - 4), rng.randrange(2, 5), 1)
            if rng.random() < crack:
                px, py = x + rng.randrange(8, w - 12), y + 5; pygame.draw.lines(s, tone(color, joint), False, ((px, py), (px + 4, py + 5), (px + 2, py + 10), (px + 6, py + 14)))


def planks(s, color, rng, top=WALL):
    for row, y in enumerate(range(top, H, 12)):
        for x in range(-(row * 37 % 90), W, 90):
            c = tone(color, rng.uniform(.92, 1.06)); rect(s, c, x, y, 90, 12); line(s, tone(c, 1.13), x, y, x + 89, y); line(s, tone(color, .66), x, y, x, y + 11)
            for _ in range(2): px = x + rng.randrange(6, 60); line(s, tone(c, .9), px, y + rng.randrange(4, 10), px + rng.randrange(8, 26), y + rng.randrange(4, 10))
        line(s, tone(color, .7), 0, y + 11, W, y + 11)


def pillar(s, x, top, foot, c3, w=18, bands=True):
    rect(s, tone(c3[0], .7), x - w // 2 - 1, top, w + 2, foot - top); rect(s, c3[0], x - w // 2, top, w, foot - top); rect(s, c3[1], x - w // 2, top, w * 6 // 10, foot - top); rect(s, c3[2], x - w // 2 + 2, top, 2, foot - top)
    if bands:
        for y in (top + 14, foot - 16): rect(s, GOLD, x - w // 2 - 1, y, w + 2, 3); rect(s, tone(GOLD, .7), x - w // 2 - 1, y + 3, w + 2, 1)
    rect(s, heaven.STONE[0], x - w // 2 - 4, foot - 8, w + 8, 10); rect(s, heaven.STONE[1], x - w // 2 - 4, foot - 8, w + 8, 7); rect(s, heaven.STONE[2], x - w // 2 - 4, foot - 8, w + 8, 2)


def hill(s, base, color, rng, tall, step=70, y0=None):
    pts = [(0, base)]; x = -20
    while x < W + step: pts.append((x, (y0 or base) - rng.randrange(tall // 2, tall))); x += rng.randrange(step // 2, step)
    pts += [(W, base)]; poly(s, color, *pts)


def vuon_dao(s, rng):
    grad(s, (0, 0, W, 84), ((120, 178, 226), (190, 214, 236), (255, 222, 216)))
    pygame.draw.circle(s, (255, 246, 214), (560, 30), 15)
    for w, x, y, k in ((110, 60, 8, 1), (80, 240, 22, 2), (130, 380, 2, 3), (90, 630, 20, 5)): c = heaven.may(w, k, ((226, 196, 214), (250, 232, 238), WHITE)); c.set_alpha(210); s.blit(c, (x, y))
    hill(s, 90, (164, 176, 214), rng, 58, 110); hill(s, 92, (132, 168, 176), rng, 38, 80)
    for x in range(-10, W, 22): r = rng.randrange(13, 20); pygame.draw.circle(s, (232, 128, 164) if rng.random() < .55 else (250, 176, 198), (x, 78), r)
    for _ in range(260): rect(s, rng.choice(((255, 220, 230), (214, 98, 142), (255, 196, 212))), rng.randrange(W), rng.randrange(62, 86), 2, 2)
    grad(s, (0, WALL, W, H - WALL), ((118, 178, 92), (98, 162, 82), (82, 144, 78)))
    for _ in range(120):                                       # mảng cỏ đậm nhạt
        x, y = rng.randrange(W), rng.randrange(WALL, H); ellipse(s, rng.choice(((110, 172, 88), (90, 152, 78), (126, 186, 96), (104, 166, 84))), x - 20, y - 5, rng.randrange(24, 62), rng.randrange(7, 14))
    for _ in range(420):
        x, y = rng.randrange(W), rng.randrange(WALL + 4, H - 3); c = rng.choice(((68, 128, 70), (146, 204, 108))); line(s, c, x, y, x - 1, y - 3); line(s, c, x + 2, y, x + 3, y - 2)
    wall = (244, 228, 204)                                     # tường vườn mái ngói, cửa trăng
    rect(s, wall, 0, 78, W, WALL - 78); rect(s, tone(wall, .86), 0, 80, W, 3); rect(s, (142, 128, 140), 0, WALL - 9, W, 9); rect(s, (182, 170, 178), 0, WALL - 9, W, 2)
    for x in range(0, W, 9): rect(s, (54, 108, 112), x, 70, 8, 12); rect(s, (96, 168, 160), x + 1, 70, 4, 11); pygame.draw.circle(s, (40, 84, 92), (x + 4, 82), 4); rect(s, (128, 196, 184), x + 2, 71, 1, 8)
    rect(s, (44, 80, 88), 0, 66, W, 5); rect(s, (120, 180, 176), 0, 66, W, 1)
    for x in range(80, W, 120):
        if abs(x - GATE) < 50: continue
        pygame.draw.circle(s, (120, 74, 72), (x, 95), 11); pygame.draw.circle(s, (120, 186, 150), (x, 95), 9)
        for k in range(3): line(s, (120, 74, 72), x - 9 + k * 6 + 3, 87, x - 9 + k * 6 + 3, 103); line(s, (120, 74, 72), x - 9, 91 + k * 4, x + 8, 91 + k * 4)
    pts = [(-10, 244), (90, 232), (200, 214), (330, 222), (470, 208), (600, 186), (GATE, 150), (GATE, 114)]     # lối đá tới cổng
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) // 24))
        for k in range(n):
            x, y = a[0] + (b[0] - a[0]) * k / n + rng.randrange(-3, 4), a[1] + (b[1] - a[1]) * k / n + rng.randrange(-4, 5); shade(s, x + 1, y + 2, 14, 7, 80); ellipse(s, (166, 160, 172), x - 13, y - 7, 26, 13); ellipse(s, (204, 200, 206), x - 13, y - 8, 25, 11); ellipse(s, (222, 218, 222), x - 9, y - 7, 14, 5)
    for x0 in range(-10, W + 1, 8):                            # suối nhỏ phía trước
        y = 322 + round(5 * math.sin(x0 / 60)); rect(s, (150, 128, 96), x0, y - 4, 8, 30); rect(s, (72, 156, 190), x0, y, 8, 30); rect(s, (150, 214, 230), x0, y, 8, 2)
        if rng.random() < .3: rect(s, (190, 234, 242), x0, y + rng.randrange(5, 12), 7, 1)
    for _ in range(300):
        x, y = rng.randrange(W), rng.randrange(WALL + 2, H); c = rng.choice(((255, 196, 214), (246, 146, 176), (255, 226, 234))); rect(s, c, x, y, 3, 1); rect(s, c, x + 1, y + 1, 2, 1)


def phong_guong(s, rng):
    grad(s, (0, 0, W, WALL), ((34, 26, 66), (62, 48, 106), (78, 62, 128)))
    for x in range(0, W, 16): line(s, (48, 36, 86), x, 0, x, WALL); line(s, (92, 76, 146), x + 1, 14, x + 1, WALL - 10)
    size = 40                                                  # sàn ô cờ bóng loáng
    for row, y in enumerate(range(WALL, H, size // 2)):
        for col, x in enumerate(range(-size, W + size, size)):
            dark = (row + col) % 2; c = tone((58, 52, 104) if dark else (150, 152, 206), rng.uniform(.96, 1.04)); rect(s, c, x, y, size, size // 2)
            line(s, tone(c, 1.2), x, y, x + size, y); line(s, tone(c, .82), x, y + size // 2 - 1, x + size, y + size // 2 - 1)
            poly(s, tone(c, 1.13), (x + 24, y + 2), (x + 31, y + 2), (x + 17, y + size // 2 - 3), (x + 10, y + size // 2 - 3))
    for x in range(54, W, 108):                                # dãy gương lớn trên tường
        if abs(x - GATE) < 40: continue
        rect(s, (90, 56, 30), x - 33, 13, 66, 92); rect(s, GOLD, x - 32, 14, 64, 90); rect(s, (255, 232, 150), x - 32, 14, 64, 2); rect(s, (255, 232, 150), x - 32, 14, 2, 90); rect(s, INK, x - 27, 19, 54, 80)
        glass = pygame.Surface((52, 78)); grad(glass, (0, 0, 52, 78), ((70, 84, 156), (134, 156, 212), (214, 226, 248)), 3)
        k = rng.randrange(-20, 20)
        for a, b in ((0, 9), (14, 3)): poly(glass, (232, 240, 255), (k + a + 40, 0), (k + a + b + 40, 0), (k + a + b, 78), (k + a, 78))
        for row in range(4): rect(glass, tone((120, 124, 184), .9 + .06 * row), 0, 60 + row * 5, 52, 2)
        s.blit(glass, (x - 26, 20))
        for px, py in ((x - 32, 14), (x + 26, 14), (x - 32, 98), (x + 26, 98)): rect(s, (255, 240, 180), px, py, 6, 6); rect(s, (188, 48, 60), px + 2, py + 2, 2, 2)
        mirror = pygame.transform.flip(s.subsurface((x - 33, 14, 66, 90)), False, True).copy(); mirror.set_alpha(70); s.blit(mirror, (x - 33, WALL + 2))
    for x in range(0, W + 1, 108):                             # rèm lụa
        poly(s, (104, 40, 112), (x - 24, 0), (x + 24, 0), (x + 10, 40), (x + 16, WALL - 8), (x - 16, WALL - 8), (x - 10, 40)); poly(s, (160, 72, 156), (x - 18, 0), (x + 4, 0), (x - 1, 40), (x + 2, WALL - 8), (x - 12, WALL - 8), (x - 7, 40)); rect(s, GOLD, x - 11, 38, 22, 4)
    rect(s, (28, 20, 54), 0, 0, W, 9); rect(s, GOLD, 0, 9, W, 2); rect(s, (30, 22, 58), 0, WALL - 6, W, 6); rect(s, (142, 124, 200), 0, WALL - 6, W, 1)
    for r, c in ((120, (188, 176, 246)), (112, (104, 92, 170)), (74, (188, 176, 246))): pygame.draw.ellipse(s, c, (380 - r, 226 - r * 46 // 100, r * 2, r * 92 // 100), 2)
    for k in range(8): a = k * math.pi / 4; x, y = 380 + 93 * math.cos(a), 226 + 43 * math.sin(a); poly(s, (226, 220, 255), (x, y - 4), (x + 5, y), (x, y + 4), (x - 5, y))
    for x, y in ((120, 214), (640, 214), (380, 150), (380, 306)): glow(s, x, y, 110, 54, (120, 130, 220), .34)
    vignette(s, (150, 140, 200))


def lau_chuong(s, rng):
    grad(s, (0, 0, W, WALL), ((250, 176, 96), (255, 208, 136), (255, 232, 184)))      # gác chuông mở bốn phía, trời chiều
    pygame.draw.circle(s, (255, 246, 204), (200, 56), 20); glow(s, 200, 56, 90, 60, (120, 70, 20), .7)
    hill(s, WALL, (222, 148, 118), rng, 74, 120); hill(s, WALL, (186, 112, 104), rng, 50, 90); hill(s, WALL, (138, 84, 92), rng, 30, 60)
    for x, y in ((90, 30), (112, 24), (520, 34), (540, 26), (558, 36)): pygame.draw.lines(s, (92, 56, 70), False, ((x - 5, y - 2), (x, y + 1), (x + 5, y - 2)))
    planks(s, (164, 106, 66), rng)
    wood, red = (118, 68, 46), heaven.RED
    for x in range(0, W, 12): rect(s, tone(wood, .8), x, 88, 4, 20); rect(s, wood, x, 88, 3, 20)            # lan can
    for y, h in ((82, 7), (104, 8)): rect(s, tone(wood, .7), 0, y, W, h); rect(s, tone(wood, 1.15), 0, y, W, h - 3); rect(s, tone(wood, 1.4), 0, y, W, 1)
    for x in range(0, W + 1, 126):
        if x != 378: pillar(s, x, 0, WALL + 2, red, 20)
    rect(s, tone(wood, .6), 0, 0, W, 16); rect(s, wood, 0, 0, W, 13); rect(s, GOLD, 0, 13, W, 2)
    for x in range(20, W, 42): poly(s, tone(wood, 1.3), (x, 15), (x + 12, 15), (x + 9, 22), (x + 3, 22)); rect(s, GOLD, x + 5, 17, 2, 3)
    for x in range(63, W, 126): line(s, (92, 50, 40), x, 16, x, 28); rect(s, heaven.BRONZE[1], x - 4, 28, 9, 9); rect(s, heaven.BRONZE[2], x - 4, 28, 3, 8); rect(s, heaven.BRONZE[0], x - 5, 36, 11, 2); line(s, heaven.RED[1], x, 38, x, 46)     # chuông gió
    cx, cy = 380, 232                                          # vành đồng khảm sàn: ba vòng ứng với ba tiếng chuông
    for r, c, w in ((190, (112, 70, 44), 5), (188, (226, 178, 98), 2), (128, (112, 70, 44), 5), (126, (226, 178, 98), 2), (66, (112, 70, 44), 5), (64, (226, 178, 98), 2)): pygame.draw.ellipse(s, c, (cx - r, cy - r * 46 // 100, r * 2, r * 92 // 100), w)
    for k in range(24): a = k * math.tau / 24; line(s, (206, 156, 88), cx + 130 * math.cos(a), cy + 60 * math.sin(a), cx + 182 * math.cos(a), cy + 84 * math.sin(a), 2 if k % 3 == 0 else 1)
    for k in range(8): a = k * math.pi / 4; x, y = cx + 97 * math.cos(a), cy + 45 * math.sin(a); ellipse(s, (112, 70, 44), x - 8, y - 4, 16, 9); ellipse(s, (240, 196, 116), x - 7, y - 4, 14, 7)
    for x in range(40, W, 126): poly(light := new(W, H), (255, 226, 150, 46), (x, WALL), (x + 80, WALL), (x + 10, H), (x - 90, H)); s.blit(light, (0, 0))      # nắng xiên
    vignette(s, (214, 170, 150))


PAINTERS = {"tower6": vuon_dao, "tower7": phong_guong, "tower8": lau_chuong}


def ground(game_map: GameMap, _assets) -> pygame.Surface:
    picture = pygame.Surface((W, H)).convert()
    PAINTERS[game_map.id](picture, random.Random(data.TOWER_MAPS.index(game_map.id) * 7 + 7))
    return picture


def floor_map(number: int) -> GameMap:
    """Bản đồ của tầng `number`, từ tầng 6 trở lên."""
    spot = data.TOWER[number - 1]
    props = [Prop("props/sign", 30, 268, "gate", (52, 276)), Prop("props/cong_dong", GATE, 118, "climb", (GATE, 132))]
    props[0].block = pygame.Rect(22, 259, 16, 9)
    for image, x, y, half in FURNITURE[spot.map]:
        props.append(Prop(image, x, y, layer=0 if half else -1))
        if half:
            props[-1].block = pygame.Rect(x - half, y - 9, half * 2, 10)
    return GameMap(spot.map, f"Tầng {number}: {spot.name}", (W, H), (72, 226), WALK, [prop.block for prop in props if prop.block], props,
                   water_top=H + 40, homes=HOMES[spot.map], paint=ground, music="tower", scale=maps.NEAR)
