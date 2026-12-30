"""Đồ vật ở Đấu Trường: cột rồng, ngọn lửa, cờ hội, tượng hộ pháp, đèn đá, cây tùng, khán đài gỗ, thác nước."""
from __future__ import annotations

import math
import random

import pygame

from .pen import INK, WHITE, ellipse, line, mix, new, outline, poly, rect, sheet, volume

STONE = ((92, 88, 92), (142, 138, 138), (196, 192, 186))
DEEP = ((62, 60, 68), (98, 96, 102), (140, 138, 142))
GOLD = ((150, 88, 22), (232, 168, 50), (255, 232, 140))
NAVY = ((26, 30, 58), (48, 58, 100), (96, 112, 160))
MOSS = ((50, 86, 40), (88, 132, 56), (146, 184, 84))
WOOD = ((88, 52, 34), (142, 90, 56), (188, 132, 84))
RED = ((112, 22, 26), (186, 40, 38), (232, 92, 70))
BARK = ((62, 38, 30), (104, 68, 50), (150, 106, 74))
PENNANTS = ((206, 52, 44), (240, 190, 60), (74, 140, 84), (62, 120, 196), (236, 128, 52))
ROUND = ((-1, 0), (-4, -1))
STEPS = 4                                     # khán đài mấy bậc
STAND = (244, 220)                            # cỡ hình khán đài
A, B, C, D = (14, 116), (134, 54), (230, 148), (110, 210)      # bốn góc chân khán đài trong hình: sau trái, sau phải, trước phải, trước trái


# ------------------------------------------------------------ cột rồng và lửa
def cot_rong():
    """Cột đá có rồng vàng quấn quanh, trên đỉnh là chậu lửa bằng đồng."""
    s = new(60, 150)
    for x, y, wide, tall in ((4, 136, 52, 13), (9, 126, 42, 11)):      # đế hai bậc
        volume(s, lambda t, c: rect(t, c, x, y, wide, tall), DEEP, ((0, -2), (0, -tall + 3)))
    volume(s, lambda t, c: rect(t, c, 16, 28, 28, 99), STONE, ((-5, 0), (-17, 0)))
    rng = random.Random(4)
    for _ in range(26):                                   # đá sần
        x, y = rng.randrange(17, 42), rng.randrange(34, 124)
        rect(s, mix(STONE[1], STONE[0], 0.6), x, y, rng.randrange(1, 4), 1)
    volume(s, lambda t, c: rect(t, c, 12, 22, 36, 8), STONE, ((0, -2), (0, -5)))
    volume(s, lambda t, c: rect(t, c, 14, 72, 32, 9), NAVY, ((0, -2), (0, -6)))
    for x in range(16, 46, 6):
        rect(s, GOLD[1], x, 75, 2, 2)
    for turn, base in ((0, 40), (1, 58), (2, 88)):        # thân rồng quấn ba vòng
        for step in range(34):
            k = step / 33
            x, y = 13 + 34 * k, base + 15 * k + 2 * math.sin(k * 9)
            rect(s, GOLD[0], round(x) - 1, round(y) - 1, 5, 7)
            rect(s, GOLD[1], round(x) - 1, round(y) - 1, 4, 5)
            if step % 4 == 1:
                rect(s, GOLD[2], round(x), round(y), 2, 2)
    volume(s, lambda t, c: (ellipse(t, c, 6, 34, 18, 11), poly(t, c, (4, 40), (10, 34), (12, 44)), poly(t, c, (18, 36), (30, 28), (26, 38)),
                            poly(t, c, (14, 36), (20, 26), (20, 37))), GOLD, ((-1, -1), (-2, -4)))      # đầu rồng ngẩng ra ngoài
    rect(s, (150, 24, 24), 11, 37, 2, 2)
    for x in (19, 32):                                    # hai lá bùa vàng
        rect(s, GOLD[0], x, 104, 10, 21)
        rect(s, (246, 200, 84), x + 1, 104, 8, 19)
        for y in (107, 111, 115, 119):
            line(s, RED[1], x + 3, y, x + 6, y + (y % 4 == 3))
    for x, y in ((14, 122), (20, 127), (40, 124), (45, 131), (10, 133)):      # rêu bám chân cột
        volume(s, lambda t, c: ellipse(t, c, x - 5, y - 4, 12, 9), MOSS, ((-1, -1), (-2, -4)))
    volume(s, lambda t, c: (ellipse(t, c, 9, 8, 42, 16), rect(t, (0, 0, 0, 0), 9, 0, 42, 14), ellipse(t, c, 9, 9, 42, 9)), GOLD, ((-1, -2), (-8, -5)))
    ellipse(s, (120, 40, 16), 13, 11, 34, 5)
    return outline(s)


def lua_dai():
    """Ngọn lửa trên đỉnh cột, bốn nhịp."""
    frames = []
    for beat in range(4):
        s = new(48, 58)
        for color, wide, tall in (((226, 92, 24), 34, 52), ((250, 150, 40), 27, 42), ((255, 214, 92), 19, 30), ((255, 248, 206), 10, 17)):
            for shift, high in ((-0.32, 0.72), (0.3, 0.8), (0.0, 1.0)):
                lean = math.sin(beat * math.tau / 4 + shift * 7) * 5
                x, half, top = 24 + shift * wide, wide * 0.3, 56 - tall * high * (0.92 + 0.08 * math.cos(beat * math.tau / 4 + shift * 5))
                poly(s, color, (x - half, 50), (x - half * 0.9, 40), (x - half * 0.25 + lean * 0.5, (top + 50) / 2 - 3), (x + lean, top),
                     (x + half * 0.7 + lean * 0.4, (top + 50) / 2), (x + half, 42), (x + half, 50))
            ellipse(s, color, 24 - wide / 2, 42, wide, 14)
        for spark in range(3):                            # tàn lửa bay lên
            y = (46 - beat * 11 - spark * 17) % 46
            rect(s, (255, 206, 96), 12 + spark * 11 + (beat + spark) % 3, y, 2, 2)
        frames.append(s)
    return sheet(frames, 4)


# ------------------------------------------------------------ cờ hội
def co_hoi():
    """Cờ hội ngũ sắc bay sang trái, bốn nhịp phất. Chân cột ở giữa cạnh dưới."""
    frames, side, top = [], 46, 14
    cloth = new(side + 8, side + 8)
    fringe = [(8 + side, 4)]
    for index in range(12):                               # diềm răng cưa đỏ ở ba cạnh
        fringe += [(8 + side - (index + 0.5) * side / 12, 0), (8 + side - (index + 1) * side / 12, 4)]
    for index in range(12):
        fringe += [(1, 4 + (index + 0.5) * side / 12), (7, 4 + (index + 1) * side / 12)]
    for index in range(12):
        fringe += [(8 + (index + 0.5) * side / 12, side + 8), (8 + (index + 1) * side / 12, side + 4)]
    poly(cloth, (202, 36, 42), *fringe)
    for inset, color in ((3, (52, 120, 100)), (8, (246, 216, 66)), (13, (96, 142, 50)), (17, (208, 40, 38))):
        rect(cloth, color, 8 + inset, 4 + inset, side - inset * 2, side - inset * 2)
    for beat in range(4):
        s = new(124, 142)
        volume(s, lambda t, c: rect(t, c, 60, 8, 5, 126), RED, ((-1, 0), (-3, 0)))
        for y in (58, 84, 110):
            rect(s, GOLD[1], 60, y, 5, 3)
        volume(s, lambda t, c: poly(t, c, (62, 0), (66, 6), (64, 11), (60, 11), (58, 6)), GOLD, ((-1, 0), (-2, -1)))
        volume(s, lambda t, c: rect(t, c, 52, 133, 21, 8), STONE, ((0, -2), (0, -5)))
        for x in range(cloth.get_width()):                # vải gợn: càng xa cột càng dập dềnh
            far = 1 - x / cloth.get_width()
            wave = math.sin(far * 6 - beat * math.tau / 4)
            strip = cloth.subsurface((x, 0, 1, cloth.get_height())).copy()
            light = round(20 * wave * min(1, far * 2))
            strip.fill((abs(light),) * 3, special_flags=pygame.BLEND_RGB_ADD if light > 0 else pygame.BLEND_RGB_SUB)
            s.blit(strip, (61 - cloth.get_width() + x, top + round(wave * 3 * far)))
        frames.append(outline(s))
    return sheet(frames, 4)


# ------------------------------------------------------------ tượng, đèn, cây
def tuong_ho_phap():
    """Tượng hộ pháp bằng đá chống kiếm."""
    s = new(68, 122)
    for x, y, wide, tall in ((4, 104, 60, 17), (10, 95, 48, 11)):
        volume(s, lambda t, c: rect(t, c, x, y, wide, tall), DEEP, ((0, -3), (0, -tall + 3)))
    volume(s, lambda t, c: poly(t, c, (16, 96), (20, 52), (48, 52), (52, 96)), DEEP, ((-2, 0), (-9, -2)))      # tà giáp
    for y in range(58, 94, 6):                            # vảy giáp
        for x in range(20 + y % 4, 48, 6):
            pygame.draw.arc(s, DEEP[0], (x, y, 7, 7), math.pi, math.tau, 1)
    volume(s, lambda t, c: (ellipse(t, c, 7, 34, 20, 20), ellipse(t, c, 41, 34, 20, 20)), STONE, ((-1, -2), (-4, -7)))      # giáp vai
    volume(s, lambda t, c: poly(t, c, (17, 36), (51, 36), (48, 60), (20, 60)), STONE, ((-2, -2), (-10, -6)))
    volume(s, lambda t, c: (ellipse(t, c, 9, 48, 16, 18), ellipse(t, c, 43, 48, 16, 18)), DEEP, ((-1, -2), (-4, -6)))
    rect(s, DEEP[0], 20, 58, 28, 4)
    volume(s, lambda t, c: ellipse(t, c, 24, 16, 20, 24), STONE, ((-1, -1), (-5, -7)))      # mặt
    volume(s, lambda t, c: (poly(t, c, (20, 24), (24, 12), (34, 7), (44, 12), (48, 24), (34, 20)), poly(t, c, (31, 10), (34, 0), (37, 10))), DEEP, ((-1, -1), (-5, -3)))
    for x in (28, 36):
        rect(s, INK, x, 26, 5, 2)
        line(s, DEEP[0], x - 1, 23, x + 5, 24)
    line(s, DEEP[0], 30, 34, 38, 34)
    volume(s, lambda t, c: poly(t, c, (32, 58), (37, 58), (36, 94), (34, 98), (32, 94)), STONE, ((-1, 0), (-3, 0)))      # kiếm
    volume(s, lambda t, c: (rect(t, c, 26, 55, 17, 4), ellipse(t, c, 28, 48, 13, 9)), STONE, ((0, -1), (-2, -4)))
    for x, y in ((12, 40), (50, 62), (18, 92), (54, 102), (8, 108)):
        volume(s, lambda t, c: ellipse(t, c, x - 4, y - 2, 10, 6), MOSS, ((-1, -1), (-2, -3)))
    return outline(s)


def den_da():
    """Đèn đá có ô cửa sáng vàng."""
    s = new(34, 60)
    volume(s, lambda t, c: rect(t, c, 5, 52, 24, 7), DEEP, ((0, -2), (0, -5)))
    volume(s, lambda t, c: rect(t, c, 13, 36, 8, 17), STONE, ((-2, 0), (-5, 0)))
    volume(s, lambda t, c: rect(t, c, 7, 33, 20, 5), STONE, ((0, -1), (0, -3)))
    rect(s, DEEP[1], 9, 18, 16, 15)
    rect(s, (255, 206, 92), 11, 20, 12, 12)
    rect(s, (255, 244, 190), 13, 22, 5, 7)
    line(s, DEEP[0], 17, 19, 17, 32)
    line(s, DEEP[0], 10, 26, 24, 26)
    volume(s, lambda t, c: poly(t, c, (1, 19), (9, 9), (14, 6), (20, 6), (25, 9), (33, 19)), STONE, ((-1, -1), (-6, -4)))
    volume(s, lambda t, c: ellipse(t, c, 13, 0, 8, 9), STONE, ((-1, -1), (-2, -3)))
    return outline(s)


def cay_tung():
    """Cây tùng già thân cong, tán xòe thành từng cụm."""
    s, rng = new(196, 172), random.Random(11)

    def limb(points, wide) -> None:
        for color, grow, shift in ((BARK[0], 0, 0), (BARK[1], -2, -1), (BARK[2], -wide * 0.7, -wide * 0.2)):
            for (x1, y1), (x2, y2) in zip(points, points[1:]):
                count = int(math.dist((x1, y1), (x2, y2)))
                for step in range(count + 1):
                    k = step / max(1, count)
                    size = max(1, (wide + grow) * (1 - 0.35 * k))
                    pygame.draw.circle(s, color, (x1 + (x2 - x1) * k + shift, y1 + (y2 - y1) * k), size / 2)

    volume(s, lambda t, c: poly(t, c, (82, 171), (98, 150), (118, 150), (142, 171), (118, 166), (108, 170)), BARK, ((-1, -1), (-5, -3)))
    limb(((110, 164), (114, 130), (104, 104)), 24)
    limb(((108, 116), (78, 96), (46, 84)), 12)
    limb(((108, 108), (128, 78), (152, 64)), 13)
    limb(((104, 104), (98, 74), (92, 52)), 13)
    limb(((80, 97), (60, 108), (36, 112)), 7)
    ellipse(s, BARK[0], 108, 126, 10, 13)
    ellipse(s, INK, 110, 128, 6, 9)
    for x, y, wide, tall in ((48, 112, 52, 28), (56, 78, 66, 38), (152, 60, 78, 42), (118, 92, 40, 22), (92, 40, 92, 48), (128, 30, 66, 36), (62, 52, 54, 30)):
        puffs = [(x + rng.uniform(-0.42, 0.42) * wide, y + rng.uniform(-0.3, 0.3) * tall, rng.uniform(13, 20)) for _ in range(9)]
        volume(s, lambda t, c: [ellipse(t, c, px - r, py - r * 0.7, r * 2, r * 1.4) for px, py, r in puffs], ((38, 76, 36), (74, 124, 46), (128, 170, 66)), ((-1, -3), (-4, -9)))
        for _ in range(26):                               # lá kim lấm tấm
            px, py, r = rng.choice(puffs)
            lx, ly = px + rng.uniform(-0.7, 0.7) * r, py + rng.uniform(-0.5, 0.4) * r
            line(s, rng.choice(((44, 104, 44), (150, 206, 92), (92, 160, 62))), lx, ly, lx + 2, ly - 2)
    return outline(s, (30, 40, 28))


# ------------------------------------------------------------ khán đài
def spot(along: float, down: float, high: float = 0) -> tuple[float, float]:
    """Điểm trên khán đài: `along` từ trái sang phải, `down` từ bậc sau xuống bậc trước (đều 0 tới 1), cao hơn mặt đất `high`."""
    return A[0] + (B[0] - A[0]) * along + (D[0] - A[0]) * down, A[1] + (B[1] - A[1]) * along + (D[1] - A[1]) * down - high


def step_high(row: int) -> int:
    """Mặt ghế của bậc thứ `row` (0 là bậc sau cùng) cao bao nhiêu."""
    return 12 + (STEPS - 1 - row) * 11


def _post(s, along, down, high) -> None:
    x, y = spot(along, down)
    volume(s, lambda t, c: rect(t, c, x - 4, y - high, 8, high + 3), WOOD, ((-2, 0), (-5, 0)))
    rect(s, WOOD[2], x - 5, y - high - 2, 10, 4)


def _beam(s, start, end, wide=5) -> None:
    for color, shift, size in ((WOOD[0], 1, wide), (WOOD[1], 0, wide - 1), (WOOD[2], -1, 1)):
        line(s, color, start[0], start[1] + shift, end[0], end[1] + shift, size)


def khan_dai():
    """Khán đài gỗ nhìn chéo: khung, bốn bậc ghế, dây cờ phía sau. Lan can trước nằm riêng ở khan_dai_truoc."""
    s, rng = new(*STAND), random.Random(6)
    poly(s, (52, 32, 24), spot(0, 0, 10), spot(1, 0, 10), spot(1, 1), spot(0, 1))      # gầm tối
    for row in range(STEPS):
        high, near, far = step_high(row), (row + 0.98) / STEPS, (row + 0.06) / STEPS
        poly(s, WOOD[0], spot(0, near, high), spot(1, near, high), spot(1, near, high - 11), spot(0, near, high - 11))
        poly(s, WOOD[1], spot(0, far, high), spot(1, far, high), spot(1, near, high), spot(0, near, high))
        for cut in (0.35, 0.68):                          # khe giữa các tấm ván
            down = far + (near - far) * cut
            line(s, WOOD[0], *spot(0, down, high), *spot(1, down, high))
        line(s, WOOD[2], *spot(0, near, high), *spot(1, near, high), 2)
        for _ in range(9):
            along, down = rng.uniform(0, 0.85), far + (near - far) * rng.uniform(0.1, 0.9)
            line(s, mix(WOOD[1], WOOD[2], 0.6), *spot(along, down, high), *spot(along + 0.12, down, high))
    _beam(s, spot(0, 0, 48), spot(1, 0, 48), 5)
    _beam(s, spot(1, 0, 48), spot(1, 1, 26), 5)
    for along, down, high in ((0, 0, 78), (0.33, 0, 50), (0.66, 0, 50), (1, 0, 48), (1, 0.33, 42), (1, 0.66, 34)):
        _post(s, along, down, high)
    last = None
    for step in range(13):                                # dây cờ đuôi nheo
        k = step / 12
        x, y = spot(k, 0, 74 - 24 * k - 14 * math.sin(math.pi * k))
        if last:
            line(s, (70, 44, 30), *last, x, y)
            mx, my, color = (last[0] + x) / 2, (last[1] + y) / 2, PENNANTS[step % 5]
            poly(s, mix(color, INK, 0.35), (mx - 5, my + 2), (mx + 6, my - 2), (mx + 1, my + 12))
            poly(s, color, (mx - 5, my + 2), (mx + 4, my - 2), (mx, my + 10))
        last = x, y
    return outline(s, (48, 28, 24))


def khan_dai_truoc():
    """Lan can bên trái và phía trước khán đài, treo lụa đỏ; vẽ đè lên chân khán giả."""
    s = new(*STAND)
    _beam(s, spot(0, 0, 46), spot(0, 1, 24), 5)
    poly(s, WOOD[0], spot(0, 1, 12), spot(1, 1, 12), spot(1, 1), spot(0, 1))
    _beam(s, spot(0, 1, 24), spot(1, 1, 24), 5)
    for index in range(4):
        left, right, dip = spot(index / 4 + 0.03, 1, 21), spot(index / 4 + 0.22, 1, 21), spot(index / 4 + 0.125, 1, 3)
        poly(s, RED[0], left, right, dip)
        poly(s, RED[1], left, right, (dip[0], dip[1] - 3))
        line(s, GOLD[1], *left, dip[0], dip[1] - 2)
        line(s, GOLD[1], dip[0], dip[1] - 2, *right)
    for along, down, high in ((0, 0.33, 42), (0, 0.66, 34), (0, 1, 32), (0.25, 1, 28), (0.5, 1, 28), (0.75, 1, 28), (1, 1, 32)):
        _post(s, along, down, high)
    return outline(s, (48, 28, 24))


# ------------------------------------------------------------ thác nước nhỏ
def thac_nho():
    """Dòng nước đổ từ vách đá xuống hồ, bốn nhịp."""
    frames = []
    for beat in range(4):
        s = new(34, 66)
        poly(s, (120, 214, 226), (12, 0), (22, 0), (23, 56), (10, 56))
        poly(s, (176, 238, 242), (14, 0), (19, 0), (20, 56), (13, 56))
        for index in range(7):
            y = (index * 9 + beat * 7) % 56
            line(s, WHITE, 13 + index * 3 % 8, y, 13 + index * 3 % 8, min(56, y + 7))
        for wide in (14, 24 + beat):
            pygame.draw.ellipse(s, (226, 250, 250), (17 - wide / 2, 57 - wide / 6, wide, wide / 3), 1)
        for index in range(5):
            rect(s, WHITE, 8 + (index * 5 + beat * 3) % 19, 52 + (index + beat) % 4, 3, 2)
        frames.append(s)
    return sheet(frames, 4)


def build() -> dict:
    return {f"props/{draw.__name__}": draw for draw in (cot_rong, lua_dai, co_hoi, tuong_ho_phap, den_da, cay_tung, khan_dai, khan_dai_truoc, thac_nho)}
