"""Võ công của boss, tung khi còn dưới 70% máu: luôn khoanh đỏ báo trước, chạy khỏi vùng đỏ, lăn hoặc dùng Khinh Công là né được.

Tên và sát thương nằm trong data.BOSS_ARTS. Mỗi lớp là một đoạn diễn giống arts.Act nhưng người trúng đòn là người chơi
và thú cưng: `who` là người đang được xét, xem `each`.
"""
from __future__ import annotations

import math
import random

import pygame

from ..core import boss_moves
from ..core.rules import LIGHT
from . import beasts, pixelfx, skins
from .floor_rules import boom, shelter
from .fx import WARN, ease, out
from .pose import NATIVE, tween


class BossArt:
    art, long, warn = "", 2.2, 0.8             # warn: vùng đỏ hiện tới giây nào
    dark = 0.0
    keys: tuple = ((0, {}),)
    locks = 0.0                                # vùng đỏ còn bám theo người chơi tới giây nào

    def __init__(self, hunt, foe):
        self.hunt, self.foe, self.t, self.hit = hunt, foe, 0.0, False
        self.who, self.bit = hunt.player, False                 # bit: thú cưng đã trúng chiêu này chưa
        self.x, self.y, self.way = foe.x, foe.y, 1 if hunt.player.x > foe.x else -1
        foe.way = "right" if self.way > 0 else "left"
        dx, dy = hunt.player.x - foe.x, hunt.player.y - foe.y
        length = math.hypot(dx, dy) or 1.0
        self.aim = (dx / length, dy / length)
        self.mark = (hunt.player.x, hunt.player.y)
        weapon = foe.look.get("weapon", "") if foe.look else ""
        self.guard = {"front": (22, 66), "angle": NATIVE.get(weapon, 100), "lean": 0, "drop": 0, "legs": "stand"}
        self.cues = []
        self.begin()

    def begin(self) -> None:
        pass

    def update(self, dt: float) -> None:
        before, self.t = self.t, self.t + dt
        if self.t < self.locks:
            self.mark = (self.hunt.player.x, self.hunt.player.y)
        for when, call in self.cues:
            if before <= when < self.t:
                call()
        self.each(self.reach)

    def each(self, check) -> None:
        """Xét lần lượt người chơi rồi thú cưng."""
        for self.who in self.hunt.victims():
            check()
        self.who = self.hunt.player

    def reach(self) -> None:
        """Lớp con kiểm tra `who` có đang trong vùng trúng đòn không."""

    def strike(self) -> None:
        """Mỗi chiêu chỉ trúng mỗi người một lần."""
        if self.who is not self.hunt.player:
            self.bit = self.bit or self.hunt.hurt_pet(self.foe, self.art)
        elif not self.hit:
            self.hit = self.hunt._hurt(self.foe, self.art)

    def stance(self) -> dict:
        return tween([(when, {**self.guard, **more}, *how) for when, more, *how in self.keys], self.t)

    def facing(self) -> int:
        return self.way

    def lift(self) -> float:
        return 0.0

    def under(self, brush) -> None:
        pass

    def over(self, brush) -> None:
        pass

    def red(self) -> tuple:
        return (*WARN, 60 + int(95 * min(1.0, self.t / self.warn)))

    def lane(self, brush, far: float, half: float) -> None:
        """Dải đỏ theo hướng đánh."""
        (ux, uy), x, y = self.aim, self.x, self.y
        ends = ((14, -1), (far, -1), (far, 1), (14, 1))
        brush.polygon([(x + ux * d - uy * half * s, y + uy * d + ux * half * s) for d, s in ends], self.red())

    def place(self) -> tuple[float, float]:
        """`who` đang ở đâu so với boss: (đi theo hướng đánh bao xa, lệch bao nhiêu)."""
        dx, dy = self.who.x - self.x, self.who.y - self.y
        return dx * self.aim[0] + dy * self.aim[1], abs(dx * self.aim[1] - dy * self.aim[0])


class Flock(BossArt):
    """Vạn Kê Xuất Chuồng: cả bầy gà chạy tràn qua một dải."""
    art, warn, long, SPEED, FAR, HALF = "flock", 0.8, 2.3, 300, 300, 24
    keys = ((0, {}), (0.3, {"front": (34, 46), "lean": 6, "angle": 130}), (0.7, {"front": (34, 46), "lean": 6, "angle": 130}),
            (0.82, {"front": (10, 58), "lean": -8, "drop": 2, "legs": "lunge", "angle": 190}, "in"),
            (1.7, {"front": (10, 58), "lean": -8, "drop": 2, "legs": "lunge", "angle": 190}), (2.0, {}))

    def begin(self) -> None:
        rng = random.Random(1)
        self.birds = sorted((rng.uniform(-self.HALF, self.HALF), i) for i in range(16))
        self.cues = [(0.8, lambda: self.hunt.sound("bite")), (1.1, lambda: self.hunt.sound("bite"))]

    def reach(self) -> None:
        far, off = self.place()
        front = (self.t - 0.8) * self.SPEED + 18
        if self.t > 0.8 and off < self.HALF + 5 and front - 170 < far < min(front, self.FAR):
            self.strike()

    def under(self, brush) -> None:
        if self.t < self.warn:
            self.lane(brush, self.FAR, self.HALF)

    def over(self, brush) -> None:
        for off, i in self.birds:
            v = self.t - 0.8 - (i * 37 % 16) * 0.03
            far = 18 + v * (self.SPEED + i * 5)
            if v > 0 and far < self.FAR + 40:
                x, y = self.x + self.aim[0] * far - self.aim[1] * off, self.y + self.aim[1] * far + self.aim[0] * off
                bird = self.hunt.scene.assets.pet("pet_ga", "right" if self.aim[0] >= 0 else "left", int(self.t * 14 + i) % 2)
                fade = 255 * min(1, (self.FAR + 40 - far) / 40)
                brush.stamp(bird, x, y - abs(math.sin(v * 13 + i)) * 12, fade)
                brush.puff(x - self.aim[0] * 14, y + 2, (v * 4) % 1, 5, i)


class Twister(BossArt):
    """Quét Lá Cuồng Phong: những vòng chấn động nổ dồn thẳng tới, trúng thì bị hất lên trời."""
    art, warn, long, FAR = "twister", 0.8, 2.3, 280
    keys = ((0, {}), (0.28, {"front": (32, 50), "angle": 60, "lean": 5}), (0.78, {"front": (10, 58), "angle": 185, "lean": -7, "legs": "lunge"}),
            (1.7, {"front": (10, 58), "angle": 185, "lean": -7, "legs": "lunge"}), (2.0, {}))

    def begin(self) -> None:
        self.cues = [(0.75, lambda: self.hunt.sound("cast"))]

    def eye(self) -> float:
        return 18 + self.FAR * (self.t - 0.75) / 1.1

    def reach(self) -> None:
        far, off = self.place()
        if self.t > 0.75 and self.eye() < self.FAR + 18 and math.hypot(far - self.eye(), off * 1.2) < 24:
            self.strike()
            if self.hit and self.who is self.hunt.player:
                self.hunt.toss(0.8, 40)

    def facing(self) -> int:
        return self.way * (-1 if 0.3 < self.t < 0.75 and int(self.t * 9) % 2 else 1)

    def under(self, brush) -> None:
        if self.t < self.warn:
            self.lane(brush, self.FAR, 22)

    def over(self, brush) -> None:
        for far in range(18, self.FAR + 18, 24):         # lốc đi tới đâu thì đất nổ một vòng ở đó
            pixelfx.draw(brush, self.hunt.scene.assets, "tkc_dam", self.x + self.aim[0] * far, self.y + self.aim[1] * far, (self.eye() - far) / self.FAR * 1.1)


class FireDragon(BossArt):
    """Hỏa Long Đăng: tia lửa vàng uốn lượn phóng ra từ lồng đèn, để lại vệt lửa trên sàn."""
    art, warn, long, dark, FAR, SPEED = "fire_dragon", 0.85, 2.3, 0.4, 300, 400
    keys = ((0, {}), (0.4, {"front": (17, 44), "angle": 96, "lean": 2}), (0.75, {"front": (17, 44), "angle": 96, "lean": 2}),
            (0.86, {"front": (10, 56), "angle": 160, "lean": -6}, "in"), (1.8, {"front": (10, 56), "angle": 160, "lean": -6}), (2.1, {}))

    def begin(self) -> None:
        self.cues = [(0.1, lambda: self.hunt.sound("cast")), (0.85, lambda: (self.hunt.sound("boom"), self.hunt.jolt(3, 0.2)))]
        self.cues += [(0.95 + i * 0.11, lambda far=60 + i * 46: self.leave(far)) for i in range(5)]

    def path(self, far: float) -> tuple[float, float]:
        wave = 18 * math.sin(far * 0.036) * min(1, far / 60)
        return self.x + self.aim[0] * far - self.aim[1] * wave, self.y + self.aim[1] * far + self.aim[0] * wave

    def leave(self, far: float) -> None:
        x, y = self.path(far)
        self.hunt.flames.append({"x": x, "y": y, "foe": self.foe, "left": 1.6})

    def reach(self) -> None:
        far = (self.t - 0.86) * self.SPEED
        if self.t > 0.86:
            x, y = self.path(min(far, self.FAR))
            if far < self.FAR + 30 and math.hypot(self.who.x - x, (self.who.y - y) * 1.2) < 25:
                self.strike()

    def under(self, brush) -> None:
        if self.t < self.warn:
            points = [self.path(far) for far in range(16, self.FAR, 14)]
            brush.polygon([(x, y - 14) for x, y in points] + [(x, y + 14) for x, y in reversed(points)], self.red())

    def over(self, brush) -> None:
        lx, ly = self.x + self.way * 16, self.y - 60 * self.foe.percent / 100
        if self.t < 0.86:
            brush.glow(lx, ly, 10 + 34 * ease(self.t, 0.2, 0.8) + 2 * math.sin(self.t * 50), (255, 130, 40), 1.2)
            return
        far = (self.t - 0.86) * self.SPEED
        body = []
        for i in range(31):
            q = far - (30 - i) * 7
            if 0 < q < self.FAR:
                x, y = self.path(q)
                k = min(1, q / 60)
                body.append((lx + (x - lx) * k if q < 60 else x, ly + (y - 26 - ly) * k))
        if body:
            brush.glow(*body[-1], 42, (255, 150, 40), 1)
            line = [(a[0] + (b[0] - a[0]) * i / 3, a[1] + (b[1] - a[1]) * i / 3) for a, b in zip(body, body[1:]) for i in range(3)]
            pixelfx.beam(brush, line, ((234, 130, 30), (250, 200, 78), (254, 254, 209)), 11)
            pixelfx.draw(brush, self.hunt.scene.assets, "tkc_loe", *body[-1], self.t % 0.3)


class Word(BossArt):
    """Nhất Tự Thiên Kim: viết một chữ khổng lồ giữa trời rồi thả xuống đầu."""
    art, warn, long, locks, WIDE, TALL = "word", 1.0, 2.2, 0.7, 54, 23
    keys = ((0, {}), (0.2, {"front": (12, 44), "angle": 140}), (0.35, {"front": (20, 62), "angle": 200}), (0.5, {"front": (8, 52), "angle": 150}),
            (0.65, {"front": (18, 66), "angle": 215}), (0.95, {"front": (18, 38), "angle": 95, "lean": 4}),
            (1.12, {"front": (12, 64), "angle": 210, "lean": -7, "legs": "lunge"}, "in"), (1.8, {"front": (12, 64), "angle": 210, "lean": -7, "legs": "lunge"}), (2.1, {}))
    DROP, TEXT = 1.2, "DỐT"

    def begin(self) -> None:
        self.cues = [(when, lambda: self.hunt.sound("plant")) for when in (0.2, 0.42, 0.64)] + [(self.DROP, self.crash)]

    def crash(self) -> None:
        self.hunt.sound("boom")
        self.hunt.jolt(4, 0.25)
        self.each(self.under_it)

    def under_it(self) -> None:
        dx, dy = self.who.x - self.mark[0], self.who.y - self.mark[1]
        if (dx / (self.WIDE + 4)) ** 2 + (dy / (self.TALL + 4)) ** 2 <= 1:
            self.strike()

    def under(self, brush) -> None:
        x, y = self.mark
        if self.t < self.DROP:
            brush.oval(x, y, self.WIDE, self.TALL, self.red())
        else:
            fade = int(255 * (1 - ease(self.t, 1.8, 2.15)))
            for i in range(9):
                r = 5 + i * 7 % 6
                brush.oval(x - 52 + i * 13, y + i * 5 % 13 - 4, r, r * 0.45, (30, 26, 50, min(254, fade)))

    def over(self, brush) -> None:
        count = min(len(self.TEXT), int(self.t / 0.24))
        if not count or self.t > 2.0:
            return
        k = ease(self.t, self.DROP - 0.14, self.DROP)
        (x, y), fonts = self.mark, self.hunt.scene.app.ui.fonts
        text, whole = (fonts.render(part, 60, (24, 20, 40), (214, 206, 240)) for part in (self.TEXT[:count], self.TEXT))
        text = text.copy()
        text.set_alpha(int(255 * (1 - ease(self.t, 1.7, 2.0))))
        top = y - 128 + 92 * k * k - whole.get_height() / 2
        brush.view.blit(text, (round(x - whole.get_width() / 2) - brush.ox, round(top) - brush.oy))      # chỉ dùng ở tầng 3, không vẽ nét
        for i in range(3):                                # chữ chạm đất: mực văng thành từng vệt cong ra hai bên
            for way in (-1, 1):
                pixelfx.draw(brush, self.hunt.scene.assets, "tkc_cung_muc", x + way * (6 + i * 15), y - 14, self.t - self.DROP - i * 0.09, way)
        brush.sparks(x, y - 6, (self.t - self.DROP) / 0.5, 3, 26, 70, ((24, 20, 40), (70, 62, 110)), 4)


class Bell(BossArt):
    """Kim Chung Tráo: chuông vàng đỡ hết tên, sau đó nổ sóng chấn động lan rộng."""
    art, warn, long, BURST, SPEED, FAR = "bell", 1.5, 2.5, 1.5, 230, 165
    keys = ((0, {}), (0.25, {"front": (20, 58), "angle": 92}), (1.25, {"front": (19, 44), "angle": 92, "lean": 3}),
            (1.5, {"front": (20, 70), "angle": 100, "drop": 6}, "in"), (2.2, {"front": (20, 70), "angle": 100, "drop": 3}))

    def begin(self) -> None:
        self.cues = [(0.1, lambda: self.hunt.sound("art")), (self.BURST, lambda: (self.hunt.sound("bell"), self.hunt.jolt(4, 0.25)))]

    @property
    def guarding(self) -> bool:
        return 0.2 < self.t < self.BURST

    def reach(self) -> None:
        size = 20 + (self.t - self.BURST) * self.SPEED
        gap = math.hypot(self.who.x - self.x, (self.who.y - self.y) * 1.6)
        if self.t > self.BURST and size < self.FAR and size - 26 < gap < size + 4:
            self.strike()

    def under(self, brush) -> None:
        if 0.5 < self.t < self.BURST:
            k = min(1.0, (self.t - 0.5) / 0.9)
            brush.oval(self.x, self.y, self.FAR, self.FAR / 1.6, (*WARN, 30 + int(46 * k)))
            brush.oval(self.x, self.y, self.FAR, self.FAR / 1.6, (*WARN, 200), 3)
        pixelfx.draw(brush, self.hunt.scene.assets, "tkc_chuong", self.x, self.y, self.t - self.BURST)      # vòng lan khớp với SPEED và FAR

    def over(self, brush) -> None:
        on, x, top = ease(self.t, 0.12, 0.35) * (1 - ease(self.t, self.BURST - 0.1, self.BURST)), self.x, self.y - 84
        if on > 0:
            rows = ((5, 0), (17, 6), (26, 22), (29, 52), (37, 88))
            points = [(x - w, top + h) for w, h in rows] + [(x + w, top + h) for w, h in reversed(rows)]
            hot = self.foe.flash > 0
            items = [(points, (255, 206, 70, 190 if hot else 88), 0), (points, (255, 244, 180, 255), 2)]
            items += [(((x - 25 - h // 9, top + h), (x + 25 + h // 9, top + h)), (255, 236, 150, 220), 1) for h in (24, 50, 74)]
            brush.glow(x, self.y - 40, 52, (255, 200, 80), 0.6 * on)
            brush.shapes(items, 255 * on)


class Pages(BossArt):
    """Lôi Đình Giáng Thế: gọi sét đánh dồn vào một chỗ; lúc cuồng nộ là Huyết Băng Địa Ngục, băng hồng đâm lên từ mặt đất.

    Mã trong data vẫn là "pages" (tên cũ Vạn Kinh Quy Tông); chỗ trúng, lúc trúng và sát thương giữ như cũ.
    """
    art, warn, long, locks, dark, WIDE, TALL, HIT = "pages", 1.1, 2.4, 0.75, 0.45, 48, 20, 1.3
    SPOTS = ((0, 0), (-27, 5), (25, -5), (6, 9), (-14, -8), (34, 6), (-36, -2), (12, -11))      # tám chỗ sét đánh, băng trồi trong vùng đỏ

    def begin(self) -> None:
        self.cues = [(0.1, lambda: self.hunt.sound("art"))] + [(self.HIT + i * 0.16, self.burst) for i in range(4)]

    def burst(self) -> None:
        self.hunt.sound("hit")
        self.hunt.jolt(2, 0.1)
        self.each(self.under_it)

    def under_it(self) -> None:
        dx, dy = self.who.x - self.mark[0], self.who.y - self.mark[1]
        if (dx / (self.WIDE + 4)) ** 2 + (dy / (self.TALL + 4)) ** 2 <= 1:
            self.strike()

    def frame(self) -> str:
        """Khung của skins.py: gồng, giơ tay, giáng xuống, thu thế."""
        row, t = 6 if skins.mad(self.foe) else 5, self.t
        return skins.name(self.foe, row, 0 if t < 0.55 else 1 if t < self.HIT - 0.06 else 2 if t < 1.95 else 3)

    def under(self, brush) -> None:
        if self.t < self.HIT + 0.3:
            brush.oval(*self.mark, self.WIDE, self.TALL, self.red())

    def over(self, brush) -> None:
        t, (gx, gy), mad = self.t, self.mark, skins.mad(self.foe)
        color, pale = ((255, 60, 170), (255, 190, 226)) if mad else ((130, 110, 255), (214, 206, 255))
        gather = ease(t, 0.15, 0.7) * (1 - ease(t, self.HIT - 0.05, self.HIT + 0.15))
        if gather > 0:                                   # nội lực tụ về hai bàn tay, chỗ sắp trúng lóe lên
            brush.glow(self.x, self.y - 62, 60, color, 0.55 * gather)
            brush.gather(self.x, self.y - 66, t, pale, 20, 70, 5)
            brush.gather(gx, gy - 6, t, pale, 10, 40, 9)
        for i, (dx, dy) in enumerate(self.SPOTS):        # mỗi nhịp hai tia sét hoặc hai chùm băng
            (skins.shard if mad else skins.bolt)(brush, gx + dx, gy + dy, t - self.HIT - i // 2 * 0.16 - i % 2 * 0.05, i + 1)
        if not mad:
            for i in (0, 2):
                pixelfx.draw(brush, self.hunt.scene.assets, "tkc_vong_kim", gx, gy - 14, t - self.HIT - i * 0.16)
        v = (t - self.HIT - 0.5) / 0.4 if mad else -1
        if 0 <= v < 1:
            brush.ring(gx, gy, 10 + 70 * out(v), pale, 3 * (1 - v) + 1)


class IceQuake(BossArt):
    """Băng Sơn Địa Chấn: bổ chùy xuống đất, ba hàng băng nhọn trồi dần ra xa. Đứng giữa hai hàng hoặc chạy ra sau lưng boss là né được."""
    art, warn, long, dark = "ice_quake", 1.0, 2.5, 0.35
    HIT, STEP, GAP, START, COUNT, SIZE = 1.0, 0.1, 43, 44, 6, 25      # nổ lúc nào, cách nhau mấy giây, mấy pixel, từ đâu, mấy cụm

    def begin(self) -> None:
        self.cues = [(0.1, lambda: self.hunt.sound("art")), (self.HIT, self.smash)]
        self.cues += [(self.HIT + i * self.STEP, lambda: self.hunt.sound("hit")) for i in range(1, self.COUNT)]

    def smash(self) -> None:
        self.hunt.sound("boom")
        self.hunt.jolt(5, 0.7)

    rows = property(boss_moves.IceQuake.rows.fget)
    clumps = boss_moves.IceQuake.spots

    def frame(self) -> tuple:
        after = self.t - self.HIT
        if after < 0:
            return beasts.pick(beasts.sheet(self.foe).ready, self.t / self.HIT)
        return beasts.pick(beasts.sheet(self.foe).smash, after / beasts.SMASH_SECONDS) if after < 0.8 else beasts.rest(self.foe, self.t)

    def under(self, brush) -> None:
        if self.t < self.warn:
            for ux, uy in self.rows:
                far, half = self.START + (self.COUNT - 0.5) * self.GAP, self.SIZE * 0.8
                brush.polygon([(self.x + ux * d - uy * half * s, self.y + uy * d + ux * half * s) for d, s in ((34, -1), (far, -1), (far, 1), (34, 1))], self.red())
            brush.oval(*beasts.front(self.foe), self.red())

    def over(self, brush) -> None:
        if self.t < self.HIT:                                # khí lạnh tụ về đầu chùy
            brush.gather(self.x - self.way * 54, self.y - 104, self.t, (206, 242, 255), 20, 60, 3)
        for x, y, t in self.clumps():
            beasts.burst(brush, self.hunt.scene.assets, self.foe.kind.id, x, y, t)


class StarFall(BossArt):
    """Thiên Tinh Loạn Vũ: ba đợt sao rơi, mỗi đợt một ngôi ngay chỗ người chơi và sáu ngôi vây quanh. Bước vào khe giữa các vòng đỏ là né được."""
    art, warn, long, dark = "star_fall", 0.8, 3.4, 0.4
    HITS, LOOK, REACH, WIDE, TALL = (1.0, 1.8, 2.6), 0.8, 74, 25, 15      # rơi lúc nào, khoanh đỏ trước mấy giây, vây cách bao xa, nửa bề ngang và sâu

    def begin(self) -> None:
        self.spots: tuple = ()                 # (lúc rơi, những chỗ rơi), bộ luật chọn
        self.cues = [(0.05, lambda: self.hunt.sound("art"))]
        for hit in self.HITS:
            self.cues.append((hit, lambda: (self.hunt.sound("boom"), self.hunt.jolt(4, 0.2))))

    def frame(self) -> tuple:
        after = min((self.t - hit for hit in self.HITS if self.t >= hit), default=9.0)
        return beasts.pick(beasts.sheet(self.foe).smash, after / 0.3) if after < 0.3 else beasts.sheet(self.foe).ready[-1] if self.t < self.HITS[-1] else beasts.rest(self.foe, self.t)

    def under(self, brush) -> None:
        for hit, spots in self.spots:
            if self.t < hit:
                k = 1 - (hit - self.t) / self.LOOK
                for x, y in spots:
                    brush.oval(x, y, self.WIDE, self.TALL, (*WARN, 60 + int(95 * k)))
                    brush.oval(x, y, self.WIDE * k, self.TALL * k, (*WARN, 200), 2)

    def over(self, brush) -> None:
        if self.t < self.HITS[-1]:
            brush.glow(self.x, self.y - 104, 30 + 8 * math.sin(self.t * 9), (176, 110, 255), 0.8 * ease(self.t, 0.05, 0.4))
            brush.gather(self.x, self.y - 104, self.t, (255, 232, 120), 18, 66)
        for hit, spots in self.spots:
            for x, y in spots:
                beasts.falling(brush, x, y, self.t - hit, 14)


class Judged(BossArt):
    """Chiêu chỉ có trong trận chung: vùng đỏ và lúc trúng lấy thẳng từ core/boss_moves.py, ở đây chỉ vẽ."""
    move = boss_moves.BossMove
    spots: tuple = ()


class Petals(Judged):
    """Mưa Hoa Đào: ba dải cánh hoa quét ngang cả sân, đứng giữa hai dải là né được."""
    move = boss_moves.Petals
    art, long, locks, warn = "petals", move.long, move.locks, move.WAIT
    WAIT, SPEED, HALF, GAP = move.WAIT, move.SPEED, move.HALF, move.GAP
    keys = ((0, {}), (0.4, {"front": (12, 84), "angle": 80, "lean": 4}), (1.0, {"front": (12, 86), "angle": 76, "lean": 5}),
            (1.2, {"front": (30, 48), "angle": 176, "lean": -6, "legs": "lunge"}, "in"), (2.2, {"front": (30, 48), "angle": 176, "lean": -6, "legs": "lunge"}), (2.7, {}))

    def begin(self) -> None:
        self.cues = [(0.1, lambda: self.hunt.sound("art")), (self.WAIT, lambda: (self.hunt.sound("cast"), self.hunt.jolt(2, 0.4)))]

    def ends(self) -> tuple[float, float, int]:
        walk, side = self.hunt.map.walk, 1 if self.aim[0] >= 0 else -1
        return (walk.left, walk.right, side) if side > 0 else (walk.right, walk.left, side)

    def under(self, brush) -> None:
        start, stop, side = self.ends()
        front = start + side * max(0.0, self.t - self.WAIT) * self.SPEED
        if (stop - front) * side <= 0:
            return
        for i in (-1, 0, 1):
            y = self.mark[1] + i * self.GAP
            brush.polygon(((front, y - self.HALF), (stop, y - self.HALF), (stop, y + self.HALF), (front, y + self.HALF)), self.red())

    def over(self, brush) -> None:
        start, stop, side = self.ends()
        if self.t < self.WAIT:
            brush.gather(self.x, self.y - 50, self.t, (255, 206, 222), 20, 66)
        rng = random.Random(6)
        for i in (-1, 0, 1):
            for _ in range(34):
                far, off, turn = rng.uniform(0, 130), rng.uniform(-self.HALF - 4, self.HALF + 4), rng.uniform(0, 6)
                x = start + side * ((self.t - self.WAIT) * self.SPEED + 40 - far)
                if self.t > self.WAIT and min(start, stop) - 60 < x < max(start, stop) + 60:
                    y = self.mark[1] + i * self.GAP + off - 10 - 9 * abs(math.sin(self.t * 9 + turn))
                    brush.shapes([(((x - 5, y), (x, y - 3), (x + 5, y + 1), (x, y + 3)), rng.choice(((255, 170, 200), (255, 226, 234), (226, 96, 140))))])


class Shades(Judged):
    """Vạn Ảnh Phân Thân: ba bóng lần lượt lao xuyên qua một chỗ từ ba phía."""
    move = boss_moves.Shades
    art, long, locks, warn, dark = "shades", move.long, move.locks, move.WAIT, 0.35
    WAIT, STEP, SPEED, HALF = move.WAIT, move.STEP, move.SPEED, move.HALF
    lanes, far, FAR, PAST = move.lanes, move.far, move.FAR, move.PAST
    keys = ((0, {}), (0.3, {"front": (14, 74), "angle": 96, "lean": 3}), (2.6, {"front": (14, 74), "angle": 96, "lean": 3}), (3.0, {}))

    def begin(self) -> None:
        self.cues = [(0.1, lambda: self.hunt.sound("art"))] + [(self.WAIT + i * self.STEP, lambda: self.hunt.sound("cast")) for i in range(3)]

    def under(self, brush) -> None:
        x, y = self.mark
        for i, (ux, uy) in enumerate(self.lanes()):
            if self.far(i) < self.PAST:
                brush.polygon([(x + ux * d - uy * self.HALF * s, y + uy * d + ux * self.HALF * s) for d, s in ((-self.FAR, -1), (self.PAST, -1), (self.PAST, 1), (-self.FAR, 1))], self.red())

    def over(self, brush) -> None:
        for i, (ux, uy) in enumerate(self.lanes()):
            far, ready = self.far(i), ease(self.t, 0.3, 0.9)
            for back in (3, 2, 1, 0):                     # bóng mờ kéo theo sau
                spot = max(-self.FAR, far - back * 16)
                alpha = 210 * ready * (1 - back * 0.24) * (1 - ease(far, self.PAST - 30, self.PAST + 60))
                if alpha > 4 and (not back or far > -self.FAR):
                    picture = self.hunt.scene.assets.avatar(self.foe.look, "right" if ux > 0 else "left", 1 + int(self.t * 14) % 4).copy()
                    picture.fill((96, 70, 170), special_flags=pygame.BLEND_RGB_MULT)
                    picture.fill((30, 10, 70), special_flags=pygame.BLEND_RGB_ADD)
                    brush.stamp(picture, self.mark[0] + ux * spot, self.mark[1] + uy * spot + self.foe.foot(self.hunt.scene.assets), alpha)


class Toll(Judged):
    """Chuông Vọng Tam Thanh: ba hồi chuông, mỗi hồi một vòng sáng ở chỗ khác."""
    move = boss_moves.Toll
    art, long, warn, dark = "toll", move.long, move.long, 0.25
    WAVES, LOOK, HOLD = move.WAVES, move.LOOK, move.HOLD
    WIDE, TALL = LIGHT
    keys = ((0, {}), (0.4, {"front": (16, 82), "angle": 84, "lean": 5}), (1.6, {"front": (16, 82), "angle": 84, "lean": 5}), (1.8, {"front": (32, 44), "angle": 182, "lean": -7, "legs": "lunge"}, "in"),
            (2.3, {"front": (16, 82), "angle": 84, "lean": 5}), (2.9, {"front": (16, 82), "angle": 84, "lean": 5}), (3.0, {"front": (32, 44), "angle": 182, "lean": -7, "legs": "lunge"}, "in"),
            (3.5, {"front": (16, 82), "angle": 84, "lean": 5}), (4.1, {"front": (16, 82), "angle": 84, "lean": 5}), (4.2, {"front": (32, 44), "angle": 182, "lean": -7, "legs": "lunge"}, "in"), (4.7, {}))

    def begin(self) -> None:
        self.cues = [(when, lambda: (self.hunt.sound("boom"), self.hunt.jolt(5, 0.35))) for when in self.WAVES] + [(when - self.LOOK, lambda: self.hunt.sound("bell")) for when in self.WAVES]

    def under(self, brush) -> None:
        for when, spot in zip(self.WAVES, self.spots):
            if when - self.LOOK <= self.t < when + self.HOLD:
                shelter(brush, spot, 1 - (when - self.t) / self.LOOK, self.t)

    def over(self, brush) -> None:
        for when, spot in zip(self.WAVES, self.spots):
            boom(brush, self.t - when, spot)


ARTS = {art.art: art for art in (Flock, Twister, FireDragon, Word, Bell, Pages, IceQuake, StarFall, Petals, Shades, Toll)}
FIRST, REST, ANGRY_REST = 1.0, 9.0, 6.5         # chờ bao lâu mới tung lần đầu, nghỉ giữa hai lần, lúc nổi khùng
