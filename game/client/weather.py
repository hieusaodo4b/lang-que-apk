"""Hình của Trời Làng: mưa, chớp, sương, trăng rằm ở Nông Trại, khung dự báo và màu của cây biến dị.

Trời nào vào lúc nào do data.skies tính theo giờ, ở đây chỉ vẽ.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

from ..art.pen import INK, WHITE
from ..core import data
from .ui import SIZE

# màu của cây và nông sản biến dị: (tối, giữa, sáng)
RAMPS = {"giong": ((44, 26, 104), (112, 92, 240), (250, 246, 130)), "suong": ((52, 104, 128), (138, 208, 226), (246, 255, 255)),
         "trang": ((140, 72, 10), (246, 182, 34), (255, 250, 184))}
TINTS = {"mua": (188, 198, 220), "giong": (136, 146, 186), "suong": (222, 230, 236), "trang": (120, 134, 206)}      # nhân lên cả cảnh
RAIN = {"mua": (26, 0.8), "giong": (46, 1.0)}      # mỗi tấm mưa có mấy vệt, rơi nhanh cỡ nào
FADE = 4.0                                    # giây để trời chuyển từ từ
FLASH = 7.0                                   # cứ chừng này giây có một tia chớp
TILE = (320, 270)
CHIP = pygame.Rect(786, 66, 168, 72)          # khung dự báo dưới số tiền


def tint(picture: pygame.Surface, sky: str) -> pygame.Surface:
    """Nhuộm một hình cây hoặc nông sản theo màu của trời, giữ viền đen."""
    dark, middle, light = RAMPS[sky]
    result = picture.convert_alpha()
    for x in range(result.get_width()):
        for y in range(result.get_height()):
            color = result.get_at((x, y))
            if not color.a or color[:3] == INK[:3]:
                continue
            glow = (color.r * 3 + color.g * 5 + color.b * 2) / 2550
            low, high, part = (dark, middle, glow * 2) if glow < 0.5 else (middle, light, glow * 2 - 1)
            result.set_at((x, y), (*(round(a + (b - a) * part) for a, b in zip(low, high)), color.a))
    return result


# ------------------------------------------------------------ biểu tượng
@lru_cache(maxsize=16)
def icon(sky: str) -> pygame.Surface:
    """Hình 28x28 của một kiểu trời."""
    small, draw = pygame.Surface((14, 14), pygame.SRCALPHA), pygame.draw

    def cloud(tone, shade):
        for grow, color in ((1, INK), (0, tone)):
            for x, y, r in ((4, 6, 2), (7, 4, 3), (10, 6, 2)):
                draw.circle(small, color, (x, y), r + grow)
            draw.rect(small, color, (3 - grow, 6, 8 + grow * 2, 2 + grow))
        draw.line(small, shade, (3, 7), (10, 7))
    if sky == "nang":
        for turn in range(8):
            a = turn * math.pi / 4
            draw.line(small, (255, 150, 40), (7, 7), (round(7 + math.cos(a) * 6), round(7 + math.sin(a) * 6)))
        draw.circle(small, INK, (7, 7), 5)
        draw.circle(small, (255, 214, 70), (7, 7), 4)
        draw.rect(small, (255, 246, 180), (5, 5, 2, 2))
    elif sky in ("mua", "giong"):
        cloud(*(((214, 228, 240), (160, 180, 204)) if sky == "mua" else ((122, 126, 156), (86, 88, 118))))
        if sky == "mua":
            for x in (4, 7, 10):
                draw.line(small, (60, 140, 230), (x, 10), (x - 1, 12))
        else:
            draw.lines(small, INK, False, ((8, 7), (6, 10), (9, 10), (6, 13)), 3)
            draw.lines(small, (255, 226, 70), False, ((8, 7), (6, 10), (9, 10), (6, 13)))
    elif sky == "suong":
        for y, x, wide in ((3, 3, 8), (6, 1, 11), (9, 3, 10), (12, 2, 7)):
            draw.line(small, (120, 160, 180), (x, y), (x + wide, y), 2)
            draw.line(small, (236, 248, 252), (x, y - 1), (x + wide, y - 1))
    else:
        draw.circle(small, INK, (7, 7), 6)
        draw.circle(small, (255, 236, 150), (7, 7), 5)
        for x, y, r in ((5, 5, 1), (9, 8, 1), (6, 9, 0)):
            draw.circle(small, (232, 196, 100), (x, y), r or 1)
    return pygame.transform.scale2x(small)


# ------------------------------------------------------------ tấm vẽ sẵn
@lru_cache(maxsize=4)
def _rain(sky: str, layer: int) -> pygame.Surface:
    """Tấm mưa lát kín được theo chiều dọc và ngang."""
    rng, sheet, (width, height) = random.Random(f"{sky}{layer}"), pygame.Surface(TILE, pygame.SRCALPHA), TILE
    for _ in range(RAIN[sky][0]):
        x, y, long = rng.randrange(width), rng.randrange(height), rng.randrange(14, 26) + layer * 8
        for dx in (0, width):
            for dy in (0, height):                        # vệt nào tràn mép thì ló ra ở mép bên kia
                pygame.draw.line(sheet, (206, 226, 255, 90 + layer * 60), (x - dx, y - dy), (x - dx - long * 0.22, y - dy + long), 1 + layer)
    return sheet.convert_alpha()


@lru_cache(maxsize=4)
def _fog(shape: int) -> pygame.Surface:
    """Một dải sương mềm."""
    rng, small = random.Random(shape), pygame.Surface((66, 22), pygame.SRCALPHA)
    for _ in range(16):
        x, y, r = rng.randrange(12, 54), rng.randrange(8, 15), rng.randrange(4, 8)
        puff = pygame.Surface((66, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(puff, (236, 244, 248, 34), (x - r * 1.6, y - r * 0.7, r * 3.2, r * 1.4))
        small.blit(puff, (0, 0))
    soft = pygame.transform.box_blur(small, 3)
    return pygame.transform.smoothscale(soft, (660, 220)).convert_alpha()


@lru_cache(maxsize=2)
def _spark(size: int) -> pygame.Surface:
    glow = pygame.Surface((size * 2, size * 2))
    for r in range(size, 0, -1):
        part = (1 - r / size) ** 2
        pygame.draw.circle(glow, (round(210 * part), round(255 * part), round(110 * part)), (size, size), r)
    return glow


def _bolt(canvas, turn: int) -> None:
    """Tia chớp ngoằn ngoèo từ mép trên màn hình."""
    rng = random.Random(turn)
    x, y, points = rng.randrange(120, 840), 0, []
    while y < 230:
        points.append((x, y))
        x, y = x + rng.randrange(-34, 35), y + rng.randrange(18, 38)
        if len(points) == 4:                              # nhánh rẽ
            pygame.draw.lines(canvas, (226, 222, 255), False, (points[-1], (x + 40, y + 10), (x + 66, y + 48)), 2)
    for color, wide in (((150, 130, 255), 7), ((255, 252, 210), 3)):
        pygame.draw.lines(canvas, color, False, points, wide)


class Weather:
    """Trời đang thấy ở Nông Trại. Đổi trời thì cảnh chuyển dần trong FADE giây."""

    def __init__(self, scene):
        self.scene, self.struck = scene, -1

    @property
    def shown(self) -> bool:
        return bool(self.scene.map.plots)

    def now(self) -> tuple:
        """(mã trời, đậm bao nhiêu từ 0 tới 1)."""
        sky, left = self.scene.session.stats.skies(1)[0]
        return sky.id, max(0.0, min(1.0, (data.SKY_SECONDS - left) / FADE, left / FADE))

    def update(self) -> None:
        """Tiếng sấm nổ đúng lúc tia chớp lóe lên."""
        turn = int(self.scene.time // FLASH)
        if self.shown and turn != self.struck:
            if self.struck >= 0 and self.now()[0] == "giong":
                self.scene.app.audio.play("boom")
            self.struck = turn

    def draw(self, canvas) -> None:
        if not self.shown:
            return
        (sky, power), time, scene = self.now(), self.scene.time, self.scene
        if sky == "nang" or power <= 0:
            return
        canvas.fill([round(255 - (255 - value) * power) for value in TINTS[sky]], special_flags=pygame.BLEND_RGB_MULT)
        ox, oy = scene.camera[0] * scene.map.scale, scene.camera[1] * scene.map.scale
        if sky in RAIN:
            self._pour(canvas, sky, power, ox, oy)
        elif sky == "suong":
            for index in range(9):
                drift = (index * 233 + time * (9 + index % 3 * 7)) % (SIZE[0] + 660) - 660
                fog = _fog(index % 4)
                fog.set_alpha(round(235 * power))
                canvas.blit(fog, ((drift - ox * 0.6) % (SIZE[0] + 660) - 660, index * 58 - 60 + 10 * math.sin(time * 0.4 + index)))
        else:
            self._moon(canvas, power, time)
        age = time % FLASH
        if sky == "giong" and age < 0.5 and power == 1:
            if age < 0.22:
                _bolt(canvas, int(time // FLASH))
            glow = max(0.0, 1 - age / 0.5) * (0.6 if age > 0.08 else 1)
            canvas.fill([round(value * glow) for value in (110, 110, 150)], special_flags=pygame.BLEND_RGB_ADD)

    def _pour(self, canvas, sky: str, power: float, ox: float, oy: float) -> None:
        time, pace, (width, height) = self.scene.time, RAIN[sky][1], TILE
        for layer, speed in ((0, 620), (1, 900)):
            sheet, down = _rain(sky, layer), time * speed * pace
            sheet.set_alpha(round(255 * power))
            left, top = (-ox - down * 0.22) % width - width, (down - oy) % height - height
            for x in range(round(left), SIZE[0], width):
                for y in range(round(top), SIZE[1], height):
                    canvas.blit(sheet, (x, y))
        rng = random.Random(4)
        for _ in range(RAIN[sky][0]):                     # giọt mưa vỡ trên mặt đất
            turn, x, y = (time * 2.2 + rng.random()) % 1, rng.randrange(SIZE[0]), rng.randrange(150, SIZE[1])
            x, y = (x - ox) % SIZE[0], 150 + (y - 150 - oy) % (SIZE[1] - 150)
            if turn < power * 0.5:
                pygame.draw.ellipse(canvas, (214, 230, 250), (x - 10 * turn, y - 4 * turn, 20 * turn + 2, 8 * turn + 2), 1)

    def _moon(self, canvas, power: float, time: float) -> None:
        """Bóng trăng dưới ao và đom đóm bay quanh ruộng."""
        scene = self.scene
        x, y = scene.to_canvas(550, 338)
        for i in range(7):                                # bóng trăng vỡ theo sóng
            wide = 44 * math.sqrt(1 - ((i - 3) / 3.6) ** 2) + 5 * math.sin(time * 1.7 + i * 1.3)
            pygame.draw.rect(canvas, (255, 244, 190), (x - wide / 2 + 3 * math.sin(time + i), y - 14 + i * 5, wide, 3))
        glow = _spark(12)
        for index in range(16):
            wx, wy = 60 + index * 74 + 26 * math.sin(time * 0.5 + index * 1.7), 130 + index * 61 % 230 + 16 * math.sin(time * 0.8 + index)
            blink = 0.5 + 0.5 * math.sin(time * 2 + index * 2.3)
            if blink * power > 0.25:
                canvas.blit(glow, glow.get_rect(center=scene.to_canvas(wx, wy)), special_flags=pygame.BLEND_RGB_ADD)

    # -------------------------------------------------- khung dự báo
    def draw_chip(self, ui) -> None:
        """Trời lúc này, còn bao lâu, và ba lượt kế tiếp. Rê chuột vào để xem trời đó làm gì."""
        if not self.shown:
            return
        (sky, left), *rest = self.scene.session.stats.skies(4)
        glass = pygame.Surface(CHIP.size, pygame.SRCALPHA)
        pygame.draw.rect(glass, (*INK, 215), glass.get_rect(), border_radius=9)
        pygame.draw.rect(glass, (58, 74, 112, 215), glass.get_rect().inflate(-4, -4), border_radius=7)
        ui.canvas.blit(glass, CHIP)
        ui.canvas.blit(icon(sky.id), (CHIP.x + 8, CHIP.y + 6))
        ui.text(sky.name, (CHIP.x + 42, CHIP.y + 4), 15, WHITE, INK)
        ui.text(f"còn {data.fmt_time(left)}", (CHIP.x + 42, CHIP.y + 21), 13, (196, 214, 240), INK)
        spots = [(pygame.Rect(CHIP.x, CHIP.y, CHIP.w, 38), sky, "Đang ")]
        for index, (after, wait) in enumerate(rest):
            x = CHIP.x + 8 + index * 53
            small = pygame.transform.scale(icon(after.id), (21, 21))
            ui.canvas.blit(small, (x, CHIP.y + 43))
            ui.text(f"{math.ceil(wait / 60)}p", (x + 24, CHIP.y + 46), 13, WHITE, INK)
            spots.append((pygame.Rect(x - 4, CHIP.y + 40, 52, 30), after, f"{math.ceil(wait / 60)} phút nữa: "))
        for rect, which, word in spots:
            if ui.hover(rect):
                ui.tooltip = f"{word}{which.name.lower()}. {which.note}"
