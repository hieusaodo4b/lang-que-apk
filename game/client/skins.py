"""Hình vẽ riêng cho boss dạng người (hiện có Các Chủ): chỉ thay hình, luật đánh vẫn như boss dạng người.

Khung hình nằm ở assets/bosses/<mã>/<bộ>_<hàng><cột>.webp, đã làm nét và dựng khối sẵn ở 4 điểm ảnh mỗi đơn vị, mặt quay trái.
khung.json ghi góc trên trái của từng khung so với chân. Bộ `xanh` là lúc thường, `hong` là lúc cuồng nộ.
Các hàng: 0 đứng thở, 1 đi, 2 đấm chưởng, 3 trúng đòn - loạng choạng - quỵ gối - gục, 4 bùng nổ nội lực, 5 sét giáng, 6 băng giáng.
"""
from __future__ import annotations

import json
import math
import random

import pygame

from ..art.pen import INK
from ..core.arena import CUT, MAD             # tranh cuồng nộ lướt qua màn hình mấy giây, còn bao nhiêu phần máu thì cuồng nộ
from . import sharp
from .fx import ease, out

BAKED = 4                                   # các khung hình được dựng sẵn ở mấy điểm ảnh mỗi đơn vị
BOSSES = ("cac_chu",)                       # boss nào có hình riêng
SMALL = ((255, 120, 200), (255, 226, 244))  # màu chữ và viền của tranh cuồng nộ
BOLT = (((96, 70, 255, 120), (176, 160, 255, 220), (255, 255, 255, 255)), ((255, 40, 150, 120), (255, 150, 214, 220), (255, 255, 255, 255)))


class Skin:
    """Các khung hình của một boss."""

    def __init__(self, assets, key: str):
        self.assets, self.key = assets, key
        self.folder = next((folder / "bosses" / key for folder in assets.sources if (folder / "bosses" / key / "khung.json").is_file()), None)
        self.spots = json.loads((self.folder / "khung.json").read_text("utf-8")) if self.folder else {}
        self.reset()

    def reset(self) -> None:
        """Chưa nạp khung nào ở cỡ vẽ đang dùng."""
        self.k, self.cells = sharp.K, {}
        self.waiting = sorted(self.spots, reverse=True)     # khung chưa nạp, nạp dần lúc còn đánh quái nhỏ
        self.art: pygame.Surface | None = None

    def warm(self) -> None:
        """Nạp sẵn một khung; gọi mỗi khung hình để lúc boss ra đòn không bị khựng."""
        if self.k != sharp.K:                                # vừa đổi cỡ cửa sổ
            self.reset()
        if self.waiting:
            self.cell(self.waiting.pop(), -1, 100)
        elif self.art is None:
            self.banner()

    def cell(self, name: str, way: int, percent: int) -> tuple[pygame.Surface, float, float]:
        """(ảnh, dx, dy): góc trên trái của ảnh cách chân bao nhiêu đơn vị thế giới. way = 1 là nhìn sang phải."""
        if self.k != sharp.K:
            self.reset()
        key = name, way > 0, percent
        if key not in self.cells:
            if way > 0 or percent != 100:
                picture, left, top = self.cell(name, -1, 100)
                if percent != 100:
                    picture = pygame.transform.smoothscale(picture, [max(1, value * percent // 100) for value in picture.get_size()])
                    left, top = left * percent / 100, top * percent / 100
                if way > 0:
                    picture, left = pygame.transform.flip(picture, True, False), -left - picture.get_width() / sharp.K
                self.cells[key] = picture, left, top
            else:
                picture = pygame.image.load(str(self.folder / f"{name}.webp")).convert_alpha()
                if sharp.K != BAKED:
                    picture = pygame.transform.smoothscale(picture, [sharp.scaled(value) for value in picture.get_size()])
                self.cells[key] = picture, self.spots[name][0] / BAKED, self.spots[name][1] / BAKED
        return self.cells[key]

    def portrait(self) -> pygame.Surface:
        """Hình đứng cỡ thường, cho Sổ làng và trang chỉnh vị trí."""
        picture = self.cell("xanh_00", -1, 100)[0]
        return pygame.transform.smoothscale(picture, [value // sharp.K for value in picture.get_size()])

    def banner(self) -> pygame.Surface:
        """Tranh cuồng nộ cắt thành dải chéo, hai mép viền hồng."""
        if self.art is None:
            source = pygame.image.load(str(self.folder / "cuong_no.webp")).convert()
            wide, high, slant = *(sharp.scaled(value) for value in (1920, 540, 52)),
            self.art = pygame.Surface((wide, high), pygame.SRCALPHA)
            band = ((0, slant), (wide, 0), (wide, high - slant), (0, high))
            pygame.draw.polygon(self.art, (255, 255, 255, 255), band)
            self.art.blit(pygame.transform.smoothscale(source, (wide, high)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            for a, b in ((band[0], band[1]), (band[3], band[2])):
                pygame.draw.line(self.art, (255, 60, 190), a, b, sharp.scaled(12))
                pygame.draw.line(self.art, (255, 214, 240), a, b, sharp.scaled(3))
        return self.art


_skins: dict[str, Skin] = {}


def skin(assets, key: str) -> Skin | None:
    if key not in BOSSES:
        return None
    if key not in _skins or _skins[key].assets is not assets:
        _skins[key] = Skin(assets, key)
    return _skins[key] if _skins[key].spots else None


# ------------------------------------------------------------ khung nào cho lúc nào
def mad(foe) -> bool:
    return foe.hp <= foe.kind.hp * MAD


def name(foe, row: int, column: int) -> str:
    return f"{'hong' if mad(foe) else 'xanh'}_{row}{column}"


def pose(foe, time: float, windup: float) -> str:
    """Khung lúc đánh thường; `windup` là số giây lấy đà của đòn đang dùng."""
    if foe.state == "windup":
        k = 1 - max(0.0, foe.timer) / windup
        return name(foe, 4, min(1, int(k * 2))) if foe.move == "stomp" else name(foe, 2, 0)
    if foe.done_move == "stomp" and foe.after < 0.6:
        return name(foe, 4, 2 if foe.after < 0.34 else 3)
    if foe.done_move and foe.done_move != "stomp" and foe.after < 0.5:
        return name(foe, 2, 1 if foe.after < 0.12 else 2 if foe.after < 0.34 else 3)
    if foe.moving:
        return name(foe, 1, int(foe.walked / 13) % 4)
    return name(foe, 0, int(time * 6) % 4)


def ending(final) -> dict | None:
    """Boss lúc hết máu, như Finish.boss(): quỵ gối chờ kết liễu, lãnh chiêu cuối thì gục hẳn rồi tan."""
    t, foe = final.t, final.foe
    calm = {"frame": name(foe, 3, 1 if t < 0.35 and final.stage == "daze" else 2), "dx": 0, "lift": 0, "alpha": 255, "light": 0}
    if final.stage == "daze":
        return calm
    if final.stage == "rift":
        return final.skin()
    if final.stage == "fall":
        return {**calm, "frame": name(foe, 3, 2 if t < 0.4 else 3), "alpha": 255 * (1 - ease(t, 0.9, 1.35))}
    burst = t - (2.1 if final.stage == "blade" else 1.77)
    if burst < 0:
        cutting = final.stage == "blade" and t > 0.85
        lit = final.stage == "blade" and any(0 <= t - 0.91 - i * 0.09 < 0.05 for i in range(6))
        return {**calm, "frame": name(foe, 3, 0 if cutting else 2), "dx": random.choice((-1, 1)) if cutting else 0, "light": 70 if lit else 0}
    fade = 255 * (1 - ease(burst, 0.9, 1.6))
    if fade <= 0:
        return None
    return {**calm, "frame": name(foe, 3, 0 if burst < 0.16 else 1 if burst < 0.34 else 3), "dx": final.way * 14 * out(burst / 0.4), "alpha": fade,
            "light": 255 if burst < 0.08 else 120 * ease(burst, 0.9, 1.5)}


# ------------------------------------------------------------ hiệu ứng riêng
def aura(view, foe, time: float, ox: int, oy: int) -> None:
    """Khí tỏa dưới chân và quanh người boss."""
    x, y, beat = (foe.x - ox) * sharp.K, (foe.y - oy) * sharp.K, round(4 + 2 * math.sin(time * (7 if mad(foe) else 3)))
    color = sharp.AURA[mad(foe)]
    big = sharp.scaled
    sharp.shine(view, x, y - big(10), (big(860), big(240)), color, 0.06 * beat + 0.12)
    sharp.shine(view, x, y - big(230), (big(640), big(680)), color, 0.26)


def bolt(brush, x: float, y: float, t: float, seed: int) -> None:
    """Một tia sét từ trên cao giáng xuống (x, y)."""
    if not 0 <= t < 0.26:
        return
    rng, fade = random.Random(seed * 31 + int(t * 24)), 1 - t / 0.26
    points, px = [], x + rng.uniform(-26, 26)
    for i in range(15):
        k = i / 14
        points.append((px + (x - px) * k + (0 if i in (0, 14) else rng.uniform(-7, 7)), y - 190 * (1 - k)))
    (fx, fy), way = points[rng.randrange(4, 10)], rng.choice((-1, 1))
    fork = [(fx, fy), (fx + way * 11, fy + 9), (fx + way * 14, fy + 20), (fx + way * 25, fy + 31)]
    for part, tones, wides in ((points[:5], BOLT[0], (7, 3.4, 1.4)), (points[4:10], BOLT[0], (7, 3.4, 1.4)), (points[9:], BOLT[0], (7, 3.4, 1.4)), (fork, BOLT[0][1:], (2.4, 1))):
        brush.shapes([((a, b), color, wide) for color, wide in zip(tones, wides) for a, b in zip(part, part[1:])], 255 * fade)      # chia khúc để lớp nháp nhỏ, vẽ nhanh
    brush.glow(x, y - 4, 46 * fade + 8, (150, 130, 255), 1.1 * fade)
    brush.ring(x, y, 6 + 120 * t, (214, 206, 255), 1.6 * fade + 0.4)
    brush.sparks(x, y - 4, t / 0.26, seed, 9, 34, ((255, 255, 255), (170, 150, 255)))


def shard(brush, x: float, y: float, t: float, seed: int) -> None:
    """Chùm băng hồng đâm lên tại (x, y) rồi vỡ."""
    if not 0 <= t < 0.6:
        return
    rng, up, fade = random.Random(seed), out(t / 0.09), 1 - ease(t, 0.36, 0.6)
    items = []
    for i in sorted(range(5), key=lambda i: -abs(i - 2)):
        lean, tall, half = (i - 2) * 8 + rng.uniform(-3, 3), (44 - abs(i - 2) * 11 + rng.uniform(-4, 4)) * up, 6 - abs(i - 2) * 0.8
        foot, tip = (x + (i - 2) * 9, y + 3 - abs(i - 2)), (x + (i - 2) * 9 + lean, y - tall)
        left, right = (foot[0] - half, foot[1]), (foot[0] + half, foot[1])
        items += [((left, tip, right), (150, 16, 104, 255)), (((left[0] + 1.4, left[1] - 1), (tip[0], tip[1] + 3), (foot[0] + 1, foot[1])), (255, 120, 200, 255)),
                  (((left[0] + 2.4, left[1] - 2), (tip[0], tip[1] + 6), (foot[0] - 1, foot[1] - 1)), (255, 226, 244, 255))]
    brush.shapes(items, 255 * fade)
    brush.glow(x, y - 12, 40 * fade + 6, (255, 70, 170), 0.9 * fade)
    if t < 0.3:
        brush.ring(x, y, 8 + 90 * t, (255, 170, 220), 1.8 * (1 - t / 0.3) + 0.4)
    brush.sparks(x, y - 14, (t - 0.3) / 0.3, seed, 12, 38, ((255, 226, 244), (255, 90, 180)))


def cut_in(canvas, ui, picture: pygame.Surface, left: float, words: str) -> None:
    """Tranh cuồng nộ quét ngang màn hình; `left` là còn bao nhiêu giây."""
    t = CUT - left
    fade, open_ = min(1.0, t / 0.1, left / 0.14), out(min(t / 0.16, left / 0.14))
    sharp.veil(canvas, 0.58 * fade, (26, 0, 30))
    high = max(2, round(picture.get_height() * open_))
    band = picture if high == picture.get_height() else pygame.transform.scale(picture, (picture.get_width(), high))
    canvas.blit(band, (round((0.5 - t / CUT) * sharp.scaled(70)), canvas.get_height() // 2 - high // 2 + sharp.scaled(30)))
    if open_ > 0.9:
        ui.text(words, (480, 402), round(44 + 30 * max(0, 1 - (t - 0.12) / 0.12)), SMALL[1], INK, "center")
