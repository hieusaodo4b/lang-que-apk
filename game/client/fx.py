"""Cọ vẽ hiệu ứng đánh nhau: vệt chém, quầng sáng, tia lửa, khói, rồng...

Mọi tọa độ đều là tọa độ thế giới, Brush tự trừ camera. Màu có 4 số thì số cuối là độ đậm (0 tới 255).
`t` luôn chạy từ 0 tới 1; ngoài khoảng đó thì không vẽ gì.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

from ..art import arms
from ..art.pen import INK, WHITE
from . import sharp

SLASH = ((255, 236, 170, 190), (255, 250, 226, 235), (255, 255, 255, 255))
BLUE = ((70, 170, 255, 170), (170, 226, 255, 225), (255, 255, 255, 255))
GOLDEN = ((255, 170, 40, 180), (255, 226, 120, 230), (255, 255, 240, 255))
LEAF = ((120, 190, 80, 180), (206, 240, 150, 230), (255, 255, 240, 255))
RUBY = ((255, 92, 92, 170), (255, 190, 170, 225), (255, 255, 255, 255))
DUSK = ((255, 128, 40, 180), (255, 206, 130, 230), (255, 252, 236, 255))
NIGHT = ((120, 8, 20, 200), (232, 40, 48, 230), (255, 214, 206, 255))
BLADE_TONES = {"weapon_kiem_hong_ngoc": RUBY, "weapon_kiem_hoang_hon": DUSK, "weapon_kiem_bang_tinh": BLUE, "weapon_dao_hac_long": NIGHT, "weapon_kiem_tre": LEAF, "weapon_thuan_thien": GOLDEN, "weapon_dao_thanh_long": BLUE, "weapon_thuong_lac_hong": DUSK}
SPARK, FROST, EMBER = ((255, 246, 200), (255, 196, 70)), ((232, 250, 255), (120, 200, 255)), ((255, 246, 200), (255, 150, 50))
WARN = (230, 50, 40)


def ease(t: float, a: float, b: float) -> float:
    """0 trước giây a, 1 sau giây b, ở giữa thì chuyển êm."""
    k = min(1.0, max(0.0, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)


def out(k: float) -> float:
    """Chạy nhanh lúc đầu, chậm dần về cuối."""
    return 1 - (1 - min(1.0, max(0.0, k))) ** 2


@lru_cache(maxsize=160)
def _lamp(size: int, color: tuple, level: int) -> pygame.Surface:
    lamp = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
    for i in range(8, 0, -1):
        pygame.draw.circle(lamp, (*color, int(level * 255 / 20 * (1 - i / 9) ** 1.4)), (size, size), size * i // 8)
    return lamp


@lru_cache(maxsize=60)
def _soft_lamp(size: int, color: tuple, level: int) -> pygame.Surface:
    """Như _lamp nhưng mờ dần thật êm, cho tấm vẽ nét 1920x1080."""
    small = pygame.transform.smoothscale(_lamp(16, color, level), (12, 12))
    return pygame.transform.smoothscale(small, (size * 2, size * 2))


@lru_cache(maxsize=2)
def _head(jade: bool) -> pygame.Surface:
    return arms.dragon_head(arms.JADE if jade else arms.FIRE)


@lru_cache(maxsize=200)
def _turned(kind: str, angle: int) -> pygame.Surface:
    """Hình nhỏ đã xoay sẵn: arrow, fire (mũi tên), dragon, jade (đầu rồng), page (trang kinh)."""
    if kind == "back":                                    # đầu rồng bay sang trái
        return pygame.transform.flip(_turned("dragon", angle), True, False)
    if kind == "jade_back":
        return pygame.transform.flip(_turned("jade", angle), True, False)
    if kind in ("arrow", "fire"):
        return arms.rot(arms.arrow_sprite(kind == "fire"), (5, 4), angle)
    if kind == "page":
        page = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.rect(page, INK, (3, 1, 11, 14))
        pygame.draw.rect(page, (255, 246, 214), (4, 2, 9, 12))
        pygame.draw.rect(page, (206, 60, 50), (4, 2, 9, 2))
        for y in (6, 8, 10):
            pygame.draw.line(page, (110, 80, 60), (6, y), (10, y))
        return arms.rot(page, (8, 8), angle)
    return arms.rot(_head(kind == "jade"), (17, 13), angle)


class Brush:
    def __init__(self, view: pygame.Surface, ox: int, oy: int):
        self.view, self.ox, self.oy = view, ox, oy
        self.k, self.pen = sharp.grain(view), sharp.pen(view)      # tấm vẽ nét: 4 điểm ảnh cho mỗi đơn vị

    # -------------------------------------------------- hình cơ bản
    def shapes(self, items, alpha: float = 255) -> None:
        """Vẽ nhiều đa giác [(điểm, màu, bề dày)] lên một lớp nhỏ rồi mới dán, để màu trong suốt đúng độ đậm."""
        k = self.k
        items = [([((x - self.ox) * k, (y - self.oy) * k) for x, y in points], *rest) for points, *rest in items]
        if alpha <= 0 or not items:
            return
        xs, ys = [x for points, *_ in items for x, _y in points], [y for points, *_ in items for _x, y in points]
        box = pygame.Rect(min(xs) - 4 * k, min(ys) - 4 * k, max(xs) - min(xs) + 9 * k, max(ys) - min(ys) + 9 * k).clip(self.view.get_rect())
        if box.w <= 0 or box.h <= 0:
            return
        layer = pygame.Surface(box.size, pygame.SRCALPHA) if k == 1 else sharp.draft(box.size)
        for points, color, *width in items:
            spots = [(x - box.x, y - box.y) for x, y in points]
            if len(spots) == 2:
                pygame.draw.line(layer, color, *spots, max(1, round(width[0] * k) if width else k))
            else:
                pygame.draw.polygon(layer, color, spots, round(width[0] * k) if width else 0)
        if alpha < 255:
            layer.set_alpha(int(alpha))
        self.view.blit(layer, box)

    def polygon(self, points, color, width: int = 0, alpha: float = 255) -> None:
        self.shapes([(points, color, width)], alpha)

    def line(self, a, b, color, width: float = 1) -> None:
        if len(color) == 4 and color[3] < 255:
            self.shapes([((a, b), color, width)])
        else:
            self.pen.line(self.view, color[:3], (a[0] - self.ox, a[1] - self.oy), (b[0] - self.ox, b[1] - self.oy), max(1, round(width)) if self.k == 1 else width)

    def oval(self, x, y, wide, tall, color, width: float = 0) -> None:
        if wide < 1 or tall < 1:
            return
        k = self.k
        box = pygame.Rect(round((x - wide - self.ox) * k), round((y - tall - self.oy) * k), max(1, round(wide * 2 * k)), max(1, round(tall * 2 * k)))
        if not box.colliderect(self.view.get_rect()):
            return
        if len(color) == 4 and color[3] < 255:
            layer = pygame.Surface(box.size, pygame.SRCALPHA)
            pygame.draw.ellipse(layer, color, layer.get_rect(), round(width * k))
            self.view.blit(layer, box)
        else:
            pygame.draw.ellipse(self.view, color[:3], box, round(width * k))

    def dot(self, x, y, size, color) -> None:
        if self.k > 1:
            self.pen.circle(self.view, color, (x - self.ox, y - self.oy), max(0.5, size))
            return
        pygame.draw.circle(self.view, color, (round(x) - self.ox, round(y) - self.oy), max(1, round(size)))

    def box(self, x, y, wide, tall, color) -> None:
        if self.k > 1:                                     # đốm sáng vuông thành đốm tròn
            self.pen.ellipse(self.view, color, (x - self.ox, y - self.oy, wide, tall))
            return
        pygame.draw.rect(self.view, color, (round(x) - self.ox, round(y) - self.oy, wide, tall))

    def veil(self, amount: float, color=(18, 12, 40)) -> None:
        if amount > 0 and self.k > 1:
            sharp.veil(self.view, min(1.0, amount), color)
        elif amount > 0:
            layer = pygame.Surface(self.view.get_size(), pygame.SRCALPHA)
            layer.fill((*color, int(255 * min(1.0, amount))))
            self.view.blit(layer, (0, 0))

    def stamp(self, picture, x, y, alpha: float = 255, center: bool = False) -> None:
        """Dán hình, (x, y) là giữa cạnh đáy hoặc chính giữa."""
        if alpha <= 0:
            return
        self._dab(picture if self.k == 1 else sharp.stamp(picture), x, y, alpha, center)

    def _dab(self, picture, x, y, alpha: float, center: bool) -> None:
        if alpha < 255:
            picture = picture.copy()
            picture.set_alpha(int(alpha))
        spot = (round(x) - self.ox, round(y) - self.oy) if self.k == 1 else (round((x - self.ox) * self.k), round((y - self.oy) * self.k))
        self.view.blit(picture, picture.get_rect(center=spot) if center else picture.get_rect(midbottom=spot))

    # -------------------------------------------------- ánh sáng, vệt chém
    def glow(self, x, y, radius: float, color, power: float = 1.0) -> None:
        size, level = max(2, round(radius / 2) * 2), max(0, min(20, round(power * 14)))
        if level and self.k == 1:
            self.stamp(_lamp(size, tuple(color[:3]), level), x, y, center=True)
        elif level:
            self._dab(_soft_lamp(size * self.k, tuple(color[:3]), level), x, y, 255, True)

    def crescent(self, x, y, radius, middle, sweep, thick, colors, alpha: float = 255) -> None:
        """Vệt chém hình trăng khuyết: dày ở giữa, nhọn hai đầu. Góc tính bằng độ, 0 là bên phải, 90 là lên trời."""
        items = []
        for color, k in zip(colors, (1.0, 0.62, 0.28)):
            outer, inner = [], []
            for i in range(21):
                part = i / 20
                a, t = math.radians(middle - sweep / 2 + sweep * part), thick * k * math.sin(math.pi * part) ** 0.8
                outer.append((x + math.cos(a) * radius, y - math.sin(a) * radius))
                inner.append((x + math.cos(a) * (radius - t), y - math.sin(a) * (radius - t)))
            items.append((outer + inner[::-1], color))
        self.shapes(items, alpha)

    def slash(self, x, y, angle, length, width, colors, alpha: float = 255) -> None:
        """Vệt chém thẳng, nhọn hai đầu."""
        a = math.radians(angle)
        dx, dy = math.cos(a), -math.sin(a)
        self.shapes([(((x - dx * length / 2, y - dy * length / 2), (x - dy * width * k / 2, y + dx * width * k / 2),
                       (x + dx * length / 2, y + dy * length / 2), (x + dy * width * k / 2, y - dx * width * k / 2)), color)
                     for color, k in zip(colors, (1.0, 0.45))], alpha)

    def ring(self, x, y, size, color, width: float = 2, flat: float = 0.45) -> None:
        if size > 2:
            self.oval(x, y, size, size * flat, color, max(1 if self.k == 1 else 0.4, width))

    # -------------------------------------------------- hạt
    def sparks(self, x, y, t, seed=1, count=9, reach=30, colors=SPARK, size=2, fall=20) -> None:
        if not 0 <= t < 1:
            return
        rng, k = random.Random(seed), 1 - (1 - t) ** 2
        for _ in range(count):
            a, far, color = rng.uniform(0, math.tau), reach * rng.uniform(0.4, 1), rng.choice(colors)
            px, py = x + math.cos(a) * far * k, y + math.sin(a) * far * k * 0.8 + fall * t * t
            if size * (1 - t) > 0.6:
                self.line((px, py), (px - math.cos(a) * 5 * (1 - t), py - math.sin(a) * 5 * (1 - t)), color, size * (1 - t))

    def puff(self, x, y, t, spread=14, seed=3, color=(246, 240, 224)) -> None:
        if not 0 <= t < 1:
            return
        rng, k = random.Random(seed), 1 - (1 - t) ** 2
        for _ in range(7):
            a = rng.uniform(0, math.tau)
            self.dot(x + math.cos(a) * spread * k, y - 8 + math.sin(a) * spread * 0.6 * k - 6 * t, 6 * (1 - t), color)

    def gather(self, x, y, t, color, count=18, reach=52, seed=8) -> None:
        """Đốm khí bay từ xung quanh tụ về một chỗ."""
        rng = random.Random(seed)
        for _ in range(count):
            v, a = (t * 1.7 + rng.random()) % 1, rng.uniform(0, math.tau)
            self.box(x + math.cos(a) * reach * (1 - v), y + math.sin(a) * reach * (1 - v) * 0.8, 2, 2, color)

    def dizzy(self, x, y, t) -> None:
        """Ba ngôi sao quay trên đầu người bị choáng."""
        for i in range(3):
            a = t * 6 + i * 2.1
            for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (0, 0)):
                self.box(x + math.cos(a) * 14 + dx, y + math.sin(a) * 4 + dy, 2, 2, (255, 226, 90))

    def leaf(self, x, y, color) -> None:
        self.shapes([(((x - 4, y), (x, y - 2), (x + 4, y + 1)), color)])

    def flame(self, x, y, time, size: float = 1.0) -> None:
        """Ngọn lửa ba lưỡi nhấp nhô."""
        for j, color in enumerate(((232, 96, 36), (255, 196, 70), (255, 244, 180))):
            tall = (11 + 4 * math.sin(time * 15 + x + j)) * size * (1 - j * 0.22)
            self.shapes([(((x - 5 * size + j * 3 * size, y), (x - 1 + j * 2 * size, y - tall), (x + 3 * size + j * 2 * size, y)), color)])

    # -------------------------------------------------- tên, trang giấy, rồng
    def arrow(self, x, y, angle, streak: float = 0, fiery: bool = False, alpha: float = 255) -> None:
        """Mũi tên, (x, y) là đầu nhọn, `angle` là hướng bay."""
        a = math.radians(angle)
        dx, dy = math.cos(a), -math.sin(a)
        if streak:
            color = (255, 170, 70) if fiery else (190, 230, 255)
            self.shapes([(((x, y), (x - dx * streak, y - dy * streak)), (*color, 110), 3),
                         (((x, y), (x - dx * streak * 0.6, y - dy * streak * 0.6)), (*color, 230), 1)])
        self.stamp(_turned("fire" if fiery else "arrow", round((angle - 180) / 4) * 4 % 360), x, y, alpha, center=True)

    def page(self, x, y, turn) -> None:
        self.stamp(_turned("page", round(turn / 15) * 15 % 360), x, y, center=True)

    def dragon(self, points, size: float = 1.0, jade: bool = False, tone=None) -> None:
        """Rồng bay: thân theo chuỗi điểm (đầu ở cuối), nhỏ dần về đuôi."""
        for color, k in zip(tone or (arms.JADE if jade else arms.FIRE), (1.0, 0.68, 0.34)):
            for i, (x, y) in enumerate(points):
                self.dot(x, y, (2 + 7 * i / max(1, len(points) - 1)) * k * size, color)
        if len(points) > 1:
            (x0, y0), (x, y) = points[-2], points[-1]
            angle = math.degrees(math.atan2(y0 - y, x - x0))
            name = ("jade" if jade else "dragon") if abs(angle) <= 90 else "jade_back" if jade else "back"
            self.stamp(_turned(name, round((angle if abs(angle) <= 90 else 180 - angle) / 6) * 6 % 360), x, y, center=True)

    def speedlines(self, time, color, alpha=90, way=1) -> None:
        rng, (width, height), items = random.Random(int(time * 25)), (value // self.k for value in self.view.get_size()), []
        for _ in range(18):
            y, x, long = rng.randrange(height) + self.oy, rng.randrange(-40, width) + self.ox, rng.randrange(60, 190)
            items.append((((x, y), (x + long * way, y)), (*color, rng.randrange(alpha // 3, alpha)), 1))
        self.shapes(items)
