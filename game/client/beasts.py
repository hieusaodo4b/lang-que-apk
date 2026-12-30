"""Boss có tấm hình riêng (Foe.sheet): lúc nào dùng khung nào trong assets/bosses/<mã>.png, cách xếp khung ghi trong SHEETS.

Boss nào cũng nhìn trái, giữa thân ở giữa ô, chân cách đáy ô `foot` pixel.
Chằn Tinh: 6 cột, 5 hàng, mỗi ô 308x152. Các hàng từ trên xuống: đứng thở (6), giơ chùy (5), bổ chùy (3) rồi trúng đòn (1),
choáng (3), rơi mặt nạ rồi tan biến (6). assets/bosses/chan_tinh_bang.png là 3 nhịp băng nổ, mỗi ô 104x104, chỗ nổ ở giữa.
Miêu Tinh: 5 cột, 1 hàng: đứng, bước, giơ vuốt, vồ, choáng.
Vua Xương: 6 cột, 4 hàng: đứng (4) rồi choáng (2), bước (4) rồi trúng đòn (1), giơ chùy (3) rồi bổ (3), gục đổ xương (6).
Trạng Chuột: 6 cột, 4 hàng: đứng (4) rồi choáng (2), bước (4), trúng đòn, nổi khùng, giơ bút (3) rồi bổ (3), loạng choạng và gục (4).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from ..core.beast import front, in_reach, inside, stand      # noqa: F401 (chỗ khác gọi qua beasts.)
from . import maps

WIDE, HIGH, FOOT, COLUMNS, ROWS = 308, 152, 16, 6, 5        # của Chằn Tinh
IDLE, RAISE, SMASH = tuple((i, 0) for i in range(6)), tuple((i, 1) for i in range(5)), ((0, 2), (1, 2), (2, 2))
HURT, DIZZY = (3, 2), ((0, 3), (1, 3))
FALL = ((2, 3), *((i, 4) for i in range(6)))
SMASH_SECONDS = 0.42                          # bổ chùy xong giữ dáng bao lâu
BURST_SECONDS = 0.36
STAR_SECONDS = 0.3                            # sao rơi từ trên cao xuống mất bao lâu
CLAWS = {"star": ((112, 60, 190, 230), (255, 226, 80, 245), (255, 255, 255, 255)),
         "bone": ((60, 54, 78, 220), (226, 216, 190, 240), (255, 255, 255, 255)),
         "ink": ((18, 16, 36, 225), (92, 84, 150, 240), (232, 228, 255, 255))}      # màu ba vệt khi vồ, bổ chùy


@dataclass(frozen=True)
class Sheet:
    """Cách xếp khung trong tấm hình của một boss. Khung là (cột, hàng)."""
    wide: int = WIDE
    high: int = HIGH
    foot: int = FOOT
    columns: int = COLUMNS
    rows: int = ROWS
    idle: tuple = IDLE
    walk: tuple = ()                          # rỗng: không có khung bước chân
    ready: tuple = RAISE                      # lấy đà
    smash: tuple = SMASH
    hurt: tuple = HURT
    dizzy: tuple = DIZZY
    fall: tuple = FALL
    burst: str = "ice"                        # đánh ra gì: ice (băng), star (sao), bone (xương), ink (mực)
    rings: tuple = ((70, 130, 190), (226, 248, 255))       # màu vòng chấn động khi giậm đất
    fury: tuple = ()                          # dáng gầm lên lúc nghỉ khi đang nổi khùng, rỗng là không có


SHEETS = {"chan_tinh": Sheet(),
          "mieu_tinh": Sheet(200, 157, 8, 5, 1, ((0, 0),), ((0, 0), (1, 0)), ((2, 0),), ((3, 0),), (4, 0), ((4, 0),), ((4, 0),), "star",
                             ((96, 52, 168), (255, 232, 110))),
          "vua_xuong": Sheet(240, 184, 8, 6, 4, tuple((i, 0) for i in (0, 0, 1, 1, 2, 2, 3, 3)), tuple((i, 1) for i in range(4)), tuple((i, 2) for i in range(3)),
                             tuple((i, 2) for i in (3, 4, 5, 5)), (4, 1), ((4, 0), (5, 0)), tuple((i, 3) for i in range(6)), "bone",
                             ((70, 62, 84), (240, 232, 208))),
          "trang_chuot": Sheet(236, 132, 3, 6, 4, tuple((i, 0) for i in (0, 0, 1, 1, 2, 2, 3, 3)), tuple((i, 1) for i in range(4)), tuple((i, 2) for i in range(3)),
                               tuple((i, 2) for i in (3, 4, 5, 5)), (4, 1), ((4, 0), (5, 0)), tuple((i, 3) for i in range(4)), "ink",
                               ((40, 34, 70), (190, 184, 240)), (5, 1))}
HURTS = ("chan_tinh", "trang_chuot")          # những boss có khung trúng đòn riêng


def sheet(foe) -> Sheet:
    return SHEETS[foe.kind.id]


def pick(frames, k: float) -> tuple:
    """Khung ở quãng `k` (0 tới 1) của một đoạn."""
    return frames[max(0, min(len(frames) - 1, int(k * len(frames))))]


def pose(foe, time: float, windup: float) -> tuple:
    """Khung của boss lúc đánh thường; `windup` là số giây lấy đà của đòn đang dùng."""
    if foe.state == "windup":
        return pick(sheet(foe).ready, 1 - max(0.0, foe.timer) / windup)
    if foe.done_move and foe.after < SMASH_SECONDS:
        return pick(sheet(foe).smash, foe.after / SMASH_SECONDS)
    if foe.moving and sheet(foe).walk and foe.flash <= 0:
        return sheet(foe).walk[int(foe.walked / 14) % len(sheet(foe).walk)]
    if foe.angry and foe.state == "rest" and sheet(foe).fury:
        return sheet(foe).fury
    return sheet(foe).hurt if foe.flash > 0 and foe.kind.id in HURTS else rest(foe, time)


def rest(foe, time: float) -> tuple:
    """Khung lúc đứng thở."""
    return sheet(foe).idle[int(time * 7) % len(sheet(foe).idle)]


def picture(assets, foe, frame: tuple, way: int, zoom: float = 1) -> pygame.Surface:
    image = maps.resize(assets.cell(f"bosses/{foe.kind.id}", *frame, sheet(foe).columns, sheet(foe).rows), foe.percent, zoom)
    return pygame.transform.flip(image, True, False) if way > 0 else image


def corner(foe) -> tuple[float, float]:
    """Góc trên trái của ô hình khi boss đứng tại chỗ."""
    grow = foe.percent / 100
    return foe.x - round(sheet(foe).wide * grow) / 2, foe.y - round((sheet(foe).high - sheet(foe).foot) * grow)


def burst(brush, assets, key: str, x: float, y: float, t: float) -> None:
    """Băng trồi lên tại (x, y) rồi vỡ; `t` là số giây kể từ lúc nổ."""
    if 0 <= t < BURST_SECONDS:
        k = t / BURST_SECONDS
        brush.oval(x, y, 30, 12, (214, 244, 255, int(150 * (1 - k))))
        brush.stamp(assets.cell(f"bosses/{key}_bang", min(2, int(k * 3)), 0, 3, 1), x, y - 26, center=True)


def star(brush, x: float, y: float, size: float, turn: float, color=(255, 226, 90)) -> None:
    """Ngôi sao năm cánh, tâm ở (x, y)."""
    for grow, tone in ((1.0, (112, 58, 20)), (0.78, color), (0.4, (255, 252, 214))):
        brush.polygon([(x + math.cos(turn + i * math.pi / 5 - math.pi / 2) * size * grow * (1 if i % 2 == 0 else 0.46),
                        y + math.sin(turn + i * math.pi / 5 - math.pi / 2) * size * grow * (1 if i % 2 == 0 else 0.46)) for i in range(10)], tone)


def falling(brush, x: float, y: float, t: float, size: float = 13) -> None:
    """Sao rơi xuống (x, y) rồi vỡ; `t` là số giây kể từ lúc chạm đất, âm là còn đang rơi."""
    if -STAR_SECONDS <= t < 0:
        k = -t / STAR_SECONDS
        px, py = x + 70 * k, y - 8 - 190 * k
        for i in range(1, 6):                             # đuôi sáng
            brush.dot(px + 9 * i, py - 24 * i, max(1, round(size * (0.62 - i * 0.09))), ((255, 226, 90), (190, 120, 255))[i % 2])
        star(brush, px, py, size, t * 14)
    elif 0 <= t < BURST_SECONDS:
        k = t / BURST_SECONDS
        brush.oval(x, y, 12 + 24 * k, 6 + 10 * k, (255, 240, 170, int(170 * (1 - k))))
        brush.ring(x, y, 8 + 34 * k, (190, 130, 255), 3 * (1 - k) + 1)
        for i in range(6):
            turn = i * math.tau / 6 + 0.4
            star(brush, x + math.cos(turn) * 34 * k, y - 6 + math.sin(turn) * 16 * k - 20 * math.sin(k * math.pi), 5 * (1 - k) + 1, turn + k * 6)


def spikes(brush, x: float, y: float, t: float) -> None:
    """Xương nhọn đâm từ dưới đất lên tại (x, y) rồi thụt xuống; `t` là số giây kể từ lúc trồi."""
    if not 0 <= t < BURST_SECONDS:
        return
    k = t / BURST_SECONDS
    high = min(1.0, k / 0.25) * (1 - max(0.0, (k - 0.6) / 0.4))
    brush.oval(x, y, 28, 11, (34, 30, 48, int(190 * (1 - k))))
    for dx, dy, tall, lean in ((-19, 1, 26, -7), (16, -3, 30, 6), (-7, -4, 40, -2), (8, 4, 34, 4), (-1, 6, 22, 0)):
        foot, top = y + dy, (x + dx + lean * high, y + dy - tall * high)
        for half, color in ((6, (38, 32, 48)), (4, (206, 198, 180))):
            brush.polygon(((x + dx - half, foot), top if half == 4 else (top[0], top[1] - 2), (x + dx + half, foot)), color)
        brush.line((x + dx - 1, foot - 2), (top[0], top[1] + 4), (250, 246, 232))
    brush.sparks(x, y - 6, k, 5, 8, 34, ((236, 228, 206), (150, 140, 130)))


def geyser(brush, x: float, y: float, t: float) -> None:
    """Cột mực phun từ dưới đất lên tại (x, y); `t` là số giây kể từ lúc phun."""
    if not 0 <= t < BURST_SECONDS:
        return
    k = t / BURST_SECONDS
    high = 58 * min(1.0, k / 0.3) * (1 - max(0.0, (k - 0.55) / 0.45))
    brush.oval(x, y, 30, 12, (20, 18, 40, int(210 * (1 - k * 0.6))))
    for half, color in ((11, (18, 16, 36)), (7, (60, 54, 104)), (3, (150, 144, 214))):
        brush.polygon(((x - half, y), (x - half * 0.6, y - high * 0.7), (x, y - high), (x + half * 0.6, y - high * 0.7), (x + half, y)), color)
    for i in range(8):                                    # giọt mực văng quanh
        a = i * math.tau / 8 + 0.3
        brush.dot(x + math.cos(a) * 30 * k, y - 12 + math.sin(a) * 12 * k - 34 * math.sin(k * math.pi), 3.5 * (1 - k) + 1, (24, 20, 46))
