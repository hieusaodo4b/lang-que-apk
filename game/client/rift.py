"""Liệt Không Trảm: màn kết liễu boss bằng kiếm, đao.

Chém ba vầng trăng lửa, nhảy lên xoay người chém thêm hai vầng, bổ xuống đất, trời tối sầm, một sợi sáng rơi xuống xé rách
không gian, vết nứt hút boss vào rồi nổ tung. Đao Thanh Long có màu và tên riêng.
"""
from __future__ import annotations

import math
import random

import pygame

from ..core import data
from . import beasts, skins
from .finish import LOWERED, Finish
from .fx import _lamp, ease, out
from .pose import BACK3, CUT1, CUT2, CUT3, IDLE, KNEEL, LOW1, NATIVE, RAISE, tween

FIRE = {"name": "LIỆT KHÔNG TRẢM", "red": (214, 34, 16), "orange": (255, 120, 22), "yellow": (255, 208, 84), "white": (255, 252, 232),
        "glow": (255, 104, 26), "core": (20, 5, 8)}
AZURE = {"name": "THANH LONG LIỆT KHÔNG", "red": (24, 58, 206), "orange": (44, 146, 255), "yellow": (136, 224, 255), "white": (240, 252, 255),
         "glow": (50, 126, 255), "core": (5, 7, 26)}
TONES = {"weapon_dao_thanh_long": AZURE}        # vũ khí không ghi ở đây thì dùng FIRE

# mốc thời gian, tính bằng giây từ lúc bấm Enter
CUTS, SPINS = (0.35, 0.72, 1.08), (1.62, 1.92)  # ba nhát dưới đất, hai vòng xoay trên không
JUMP, SLAM, DARK, THREAD, OPEN, PULL, SHUT, BANG, CHEER = 1.42, 2.36, 2.72, 3.0, 3.32, 3.85, 4.85, 5.05, 5.7
FLY = 0.17                                      # trăng lửa bay tới boss mất bao lâu
FAR, STEP, HIGH = 112, 26, 74                   # đứng cách boss bao xa, bổ xuống thì lướt tới bao nhiêu, nửa chiều cao vết nứt
HITS = (*CUTS, *SPINS, SLAM - 0.05)             # những đòn làm boss giật mình, mỗi đòn trúng sau FLY giây

THIN, FAT = ((1.0, 0.24), (0.8, 0.24), (0.58, 0.24)), ((1.0, 0.62), (0.86, 0.6), (0.72, 0.62))      # gai dài mảnh, gai ngắn dày

_lights: dict = {}                              # quầng sáng lớn đã dựng


def shine(brush, x: float, y: float, power: float, *spots) -> None:
    """Quầng sáng mép êm quanh (x, y). `spots`: (rộng, cao, lệch xuống, màu, độ đậm) của từng vệt, gộp thành một hình rồi mới dán cho nhẹ máy."""
    if power > 0.02:
        light, k = _light(brush.k, spots), brush.k
        light.set_alpha(int(255 * min(1.0, power)))
        brush.view.blit(light, (round((x - brush.ox) * k) - light.get_width() // 2, round((y - brush.oy) * k) - light.get_height() // 2))


def _light(k: int, spots: tuple) -> pygame.Surface:
    """Dựng một lần cho mỗi bộ vệt sáng: vẽ nhỏ, mỗi điểm ảnh bằng 5 đơn vị, rồi phóng to cho êm."""
    if (k, spots) not in _lights:
        if len(_lights) > 12:
            _lights.clear()
        wide, tall = max(spot[0] for spot in spots) // 5 * 2, max(spot[1] + spot[2] for spot in spots) // 5 * 2
        small = pygame.Surface((wide, tall), pygame.SRCALPHA)
        for reach, high, down, color, power in spots:
            lamp = pygame.transform.smoothscale(_lamp(32, color, 20), (reach // 5 * 2, high // 5 * 2))
            lamp.set_alpha(int(255 * power))
            small.blit(lamp, lamp.get_rect(center=(wide // 2, tall // 2 + down // 5)))
        _lights[k, spots] = pygame.transform.smoothscale(small, (wide * 5 * k, tall * 5 * k))
    return _lights[k, spots]


class Rift(Finish):
    """`stage` luôn là rift. Thay cho Finish từ lúc bấm Enter."""
    LONG = {"rift": 6.8}

    def begin(self) -> None:
        hunt, player = self.hunt, self.hunt.player
        self.stage, self.weapon, self.t = "rift", hunt.weapon.id, 0.0
        self.tone = TONES.get(self.weapon, FIRE)
        self.way = 1 if self.x > player.x else -1
        self.start = self.stand(-self.way * FAR)
        if abs(self.start - self.x) < 40:                    # phía này chật quá thì đứng phía bên kia
            self.way, self.start = -self.way, self.stand(self.way * FAR)
        self.far = self.start + self.way * min(STEP, max(0, abs(self.x - self.start) - 40))
        self.gate = min(max(self.x + self.way * max(30, self.foe.size + 14), 40), hunt.map.size[0] - 40), self.y - HIGH
        player.x, player.y, player.path = self.start, self.y, []
        sound, jolt = hunt.sound, hunt.jolt
        self.cues = [(0.0, lambda: sound("art")), *((when, lambda: sound("slash")) for when in (*CUTS, *SPINS))]
        self.cues += [(when + FLY, lambda: (sound("hit"), jolt(2.5, 0.12))) for when in (*CUTS, *SPINS)]
        self.cues += [(SLAM, lambda: (sound("boom"), jolt(5, 0.3))), (THREAD, lambda: sound("cast")), (OPEN, lambda: (sound("slash"), jolt(3, 0.25))),
                      (PULL, lambda: (sound("cast"), jolt(1.5, 0.9))), (BANG, lambda: (sound("boom"), jolt(7, 0.5), self.number())),
                      (CHEER, lambda: sound("level"))]
        self._turn()

    def update(self, dt: float) -> None:
        before, self.t = self.t, self.t + dt
        for when, call in self.cues:
            if before <= when < self.t:
                call()
        self._turn()
        self.done = self.t >= self.LONG["rift"]

    def _turn(self) -> None:
        """Người chơi đứng đâu, nhìn hướng nào; xoay trên không là lật trái phải thật nhanh."""
        player, spun = self.hunt.player, SPINS[0] < self.t < SLAM - 0.12 and int((self.t - SPINS[0]) / 0.075) % 2
        player.x, player.y = self.start + (self.far - self.start) * ease(self.t, JUMP, SLAM), self.y
        player.way = "right" if (self.way > 0) != bool(spun) else "left"

    # -------------------------------------------------- người chơi
    def stance(self) -> dict:
        low = {**LOW1, "drop": 6}
        return tween(((0, IDLE), (0.3, BACK3), (0.4, CUT1, "in"), (0.5, LOW1), (0.62, LOW1), (0.74, CUT2, "in"), (0.86, RAISE), (1.0, RAISE),
                      (1.12, CUT3, "in"), (1.3, CUT3), (1.5, RAISE), (SLAM - 0.1, RAISE), (SLAM, low, "in"), (4.2, low), (4.6, LOWERED),
                      (BANG + 0.5, LOWERED), (BANG + 0.85, {**IDLE, "front": (17, 47), "angle": 96}, "out")), self.t)

    def lift(self) -> float:
        return 78 * ease(self.t, JUMP, JUMP + 0.3) * (1 - ease(self.t, SLAM - 0.13, SLAM))

    def ghosts(self) -> list:
        return [(0, 0, -i * 9, 130 - i * 32) for i in range(1, 4)] if SLAM - 0.14 < self.t < SLAM + 0.05 else []

    # -------------------------------------------------- boss
    @property
    def shaken(self) -> float:
        """Boss vừa trúng một đòn: 1 là đúng lúc trúng, giảm dần về 0."""
        return next((1 - (self.t - when - FLY) / 0.16 for when in HITS if 0 <= self.t - when - FLY < 0.16), 0.0)

    @property
    def pulled(self) -> float:
        """Boss đã bị vết nứt hút vào bao nhiêu phần."""
        return ease(self.t, PULL, SHUT - 0.1)

    def _state(self) -> dict | None:
        if self.t >= SHUT - 0.08:
            return None
        lit = 60 * ease(self.t, OPEN, OPEN + 0.1) * (1 - ease(self.t, OPEN + 0.1, OPEN + 0.5))
        shiver = random.choice((-1, 1)) * (2 if self.shaken else 1) if self.shaken or self.t > OPEN else 0
        return {"dx": shiver, "lift": 0, "alpha": 255 * (1 - ease(self.pulled, 0.75, 1)), "light": 150 * self.shaken + lit}

    def boss(self) -> dict | None:
        state = self._state()
        if state and self.foe.kind.sheet:
            sheet = beasts.sheet(self.foe)
            return {**state, "frame": sheet.hurt if self.shaken or self.pulled else sheet.dizzy[int(self.t * 3) % len(sheet.dizzy)]}
        angle = NATIVE.get(self.foe.look.get("weapon", ""), 100) + 20 if state else 0
        return state and {**state, "stance": {**KNEEL, "angle": angle, "legs": "stand", "drop": 4, "lean": -3 + 9 * self.shaken + 6 * self.pulled}}

    def skin(self) -> dict | None:
        """Như boss() nhưng cho boss có hình vẽ riêng (skins.py)."""
        state = self._state()
        return state and {**state, "frame": skins.name(self.foe, 3, 0 if self.shaken or self.pulled else 2)}

    def drag(self, row: tuple) -> tuple:
        """Hình boss lúc bị hút: bay về phía vết nứt, vừa xoay vừa nhỏ dần."""
        k = self.pulled
        if k <= 0:
            return row
        depth, order, picture, (left, top), zoom = row
        wide, tall = picture.get_size()
        x, y, size, alpha = left + wide / zoom / 2, top + tall / zoom / 2, 1 - 0.86 * k, picture.get_alpha()
        x, y = x + (self.gate[0] - x) * k, y + (self.gate[1] - y) * k - 14 * math.sin(k * math.pi)
        picture = pygame.transform.smoothscale(picture, (max(1, int(wide * size)), max(1, int(tall * size))))
        picture = pygame.transform.rotate(picture, -self.way * 200 * k * k)
        picture.set_alpha(alpha)
        return depth, order, picture, (x - picture.get_width() / zoom / 2, y - picture.get_height() / zoom / 2), zoom

    # -------------------------------------------------- khung cảnh
    @property
    def dark(self) -> float:
        t = self.t
        return (0.42 * ease(t, 0, 0.25) + 0.5 * ease(t, DARK - 0.12, DARK + 0.08) - 0.1 * ease(t, OPEN, OPEN + 0.3)) * (1 - ease(t, BANG + 0.1, BANG + 0.7))

    def lens(self) -> tuple[float, float, float]:
        t, middle = self.t, (self.start + self.x) / 2
        near = ease(t, DARK, OPEN) * (1 - ease(t, BANG - 0.05, BANG + 0.15))
        return middle + (self.gate[0] - self.way * 34 - middle) * near, self.y - 52 - 12 * near, 1 + 0.12 * ease(t, 0, 0.3) * (1 - ease(t, 1.4, 1.7)) + 0.28 * near

    def flash(self) -> float:
        return max((power * (1 - (self.t - when) / long) for when, power, long in ((SLAM, 0.45, 0.1), (OPEN, 0.5, 0.08), (BANG, 1.0, 0.22)) if 0 <= self.t - when < long), default=0.0)

    def banner(self) -> tuple:
        return self.tone["name"], f"Kết liễu {self.foe.kind.name}", self.t - 0.1, self.tone["yellow"]

    def cheer(self) -> float:
        return self.t - CHEER

    # -------------------------------------------------- các mảnh hiệu ứng
    def _moon(self, brush, x, y, radius, middle, sweep, thick, fade=1.0, seed=1) -> None:
        """Trăng lửa: mép ngoài trắng nóng, vào trong đỏ dần, có thớ lửa."""
        if fade <= 0 or sweep < 6:
            return
        tone, a, rng = self.tone, math.radians(middle), random.Random(seed)
        brush.glow(x + math.cos(a) * radius * 0.7, y - math.sin(a) * radius * 0.7, radius * 0.95, tone["glow"], 0.55 * fade)
        brush.crescent(x, y, radius + 1.5, middle, sweep, thick * 1.25, ((*tone["red"], 190), (*tone["orange"], 235), (*tone["orange"], 255)), 255 * fade)
        for i in range(9):
            deep, turn = rng.uniform(0.25, 0.95), middle + rng.uniform(-0.22, 0.22) * sweep
            brush.crescent(x, y, radius - thick * deep, turn, sweep * rng.uniform(0.25, 0.5), 1.6, ((*tone["yellow" if i % 2 else "red"], 200),), 255 * fade * (1 - deep * 0.5))
        brush.crescent(x, y, radius + 1, middle, sweep * 0.97, thick * 0.34, ((*tone["yellow"], 255), (*tone["white"], 255), (*tone["white"], 255)), 255 * min(1, fade * 1.4))

    def _swing(self, brush, t, x, y, radius, first, last, thick, seed, quick=0.1, long=0.34) -> None:
        """Vệt vung quanh người từ góc `first` tới góc `last`, ghi cho lúc nhìn sang phải."""
        if not 0 <= t < long:
            return
        head, tail = first + (last - first) * out(t / quick), first + (last - first) * ease(t, 0.06, long) * 0.85
        if self.way < 0:
            head, tail = 180 - head, 180 - tail
        self._moon(brush, x, y, radius, (head + tail) / 2, abs(head - tail), thick, 1 - ease(t, long * 0.5, long), seed)

    def _bolt(self, brush, t, start, end, radius, turn, seed) -> None:
        """Trăng lửa bay từ `start` tới `end` rồi vỡ ra."""
        tone, k, v = self.tone, t / FLY, (t - FLY) / 0.42
        if 0 <= k < 1:
            x, y = start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k
            a = math.atan2(start[1] - end[1], end[0] - start[0])
            brush.glow(x, y + 16, 46, tone["glow"], 0.7)
            self._moon(brush, x - math.cos(a) * radius * 0.6, y + math.sin(a) * radius * 0.6, radius, math.degrees(a) + turn, 150, radius * 0.62, 1, seed)
        elif 0 <= v < 1:
            self._star(brush, *end, 46 * (1 - v * 0.4), 9, seed, 1 - v)
            brush.sparks(*end, v, seed, 16, 62, (tone["white"], tone["yellow"], tone["orange"]), 2.4)

    def _spikes(self, x, y, radius, count, seed, layers, spread) -> list:
        """Khối sáng tua tủa gai, ba lớp màu lồng nhau, để đưa cho Brush.shapes. `layers`: (cỡ, chỗ lõm giữa hai gai) của từng lớp."""
        rng, items = random.Random(seed), []
        spikes = [(math.tau * (i + rng.uniform(-0.32, 0.32)) / count, rng.uniform(*spread)) for i in range(count)]
        for (size, dip), color in zip(layers, ("orange", "yellow", "white")):
            points = []
            for a, long in spikes:
                b = a + math.pi / count
                points += [(x + math.cos(a) * radius * long * size, y + math.sin(a) * radius * long * size), (x + math.cos(b) * radius * dip * size, y + math.sin(b) * radius * dip * size)]
            items.append((points, (*self.tone[color], 240)))
        return items

    def _star(self, brush, x, y, radius, count, seed, fade) -> None:
        brush.glow(x, y, radius * 1.5, self.tone["glow"], 1.1 * fade)
        brush.shapes(self._spikes(x, y, radius, count, seed, THIN, (0.5, 1.0)), 255 * fade)

    def _flames(self, brush, t, x, y) -> None:
        """Lửa liếm dưới chân boss, cùng màu với chiêu."""
        for i in range(5):
            size, fx, fy, items = (0.9 + 0.3 * (i % 3)) * (1 - ease(t, DARK - 0.25, DARK)), x - 22 + i * 11, y + 3 + i % 2 * 3, []
            for j, color in enumerate(("red", "orange", "yellow")):
                tall, half = (15 + 5 * math.sin(t * 15 + i * 2 + j)) * size * (1 - j * 0.25), (6 - 2 * j) * size
                items.append((((fx - half, fy), (fx + 2 * math.sin(t * 12 + i), fy - tall), (fx + half, fy)), self.tone[color]))
            brush.shapes(items)

    def _outline(self) -> tuple[list, list]:
        """Hai mép lởm chởm của vết nứt: (cao từ -1 tới 1, lệch ngang)."""
        rng, left, right = random.Random(11), [], []
        for i in range(16):
            v = -1 + 2 * i / 15
            wide, jag = (1 - abs(v) ** 1.7) * (0.62 + 0.3 * math.sin(v * 5 + 1)), 1.25 if i % 2 else 0.72
            left.append((v, -wide * jag * rng.uniform(0.8, 1.2)))
            right.append((v, wide * (1.97 - jag) * rng.uniform(0.8, 1.2)))
        return left, right

    def _tear(self, brush, t) -> None:
        """Vết nứt không gian: lõi đen viền lửa, gai sáng tóe quanh mép."""
        grown = ease(t, OPEN, OPEN + 0.22) * 1.15 - 0.15 * ease(t, OPEN + 0.22, OPEN + 0.34)
        wide = 24 * grown * (1 - 0.93 * ease(t, SHUT - 0.05, BANG - 0.02)) * (1 + 0.05 * math.sin(t * 31))
        if not OPEN <= t <= BANG or wide <= 0.3:
            return
        tone, (gx, gy), k, slant = self.tone, self.gate, min(1.0, wide / 24), self.way * 0.1
        shine(brush, gx, gy, k, *self._lamps()[0])
        left, right = self._outline()

        def shape(grow, tall) -> list:
            return [(gx - slant * v * HIGH + side * wide + math.copysign(grow, side) * (side != 0), gy + v * (HIGH + tall)) for v, side in left + right[::-1]]
        brush.shapes([(shape(5, 7), (*tone["red"], 130)), (shape(3.4, 5), tone["orange"]), (shape(2.2, 3), tone["core"]), (shape(1.5, 2), tone["yellow"]), (shape(0.4, 0.5), tone["core"])])
        if k > 0.5:                                          # lửa xoáy bên trong
            for i in range(5):
                v = -0.62 + i * 0.3
                brush.crescent(gx - slant * v * HIGH, gy + v * HIGH, 11 * k * (1 - abs(v) ** 1.7) + 2, t * 260 + i * 95, 170, 4.5, ((*tone["red"], 230), (*tone["orange"], 235), (*tone["yellow"], 200)))
        brush.slash(gx, gy + 4, 90 - 7 * self.way, 44 + 6 * math.sin(t * 23), 3.2, ((*tone["yellow"], 230), (*tone["white"], 255)))
        rng = random.Random(int(t * 15))
        for _ in range(9):
            v, side, long = rng.uniform(-0.85, 0.85), rng.choice((-1, 1)), rng.uniform(12, 34) * k
            angle = rng.uniform(-35, 35) + (0 if side > 0 else 180)
            x, y = gx - slant * v * HIGH + side * wide * (1 - abs(v) ** 1.7) * 0.8, gy + v * HIGH
            brush.slash(x + math.cos(math.radians(angle)) * long / 2, y - math.sin(math.radians(angle)) * long / 2, angle, long, 1.8, ((*tone["orange"], 255), (*tone["white"], 255)))
        rng = random.Random(5)                               # tàn lửa: lúc đầu văng ra, khi hút thì bay ngược vào
        for i in range(34):
            v, a, reach, tail = (t * rng.uniform(1.0, 1.9) + rng.random()) % 1, rng.uniform(0, math.tau), rng.uniform(70, 150), 5 + 7 * rng.random()
            gap, dx, dy = reach * (1 - v if t > PULL else v) + 14, math.cos(a), math.sin(a) * 0.7
            brush.line((gx + dx * gap, gy + dy * gap), (gx + dx * (gap + tail), gy + dy * (gap + tail)), tone[("white", "yellow", "orange")[i % 3]], 1.3)

    def _bang(self, brush, t) -> None:
        """Vết nứt khép lại rồi nổ tung."""
        tone, (gx, gy), hot = self.tone, self.gate, (self.tone["white"], self.tone["yellow"], self.tone["orange"])
        if 0 <= t < 0.95:
            k, big, fade = t / 0.95, 0.55 + 0.45 * out(t / 0.12), 1 - ease(t, 0.18, 0.8)
            shine(brush, gx, gy, fade, *self._lamps()[1])
            brush.shapes(self._spikes(gx, gy, 172 * big * (0.75 + 0.25 * fade), 22, 61, THIN, (0.5, 1.0))
                         + self._spikes(gx, gy, 96 * big * (0.35 + 0.65 * fade), 34, int(t * 20), FAT, (0.62, 1.12)), 255 * fade)
            for i, color in enumerate(hot):
                brush.ring(gx, self.y, 20 + 230 * out(k - i * 0.09), color, 5 * (1 - k) + 0.6, 0.3)
            brush.sparks(gx, gy, k, 71, 46, 190, hot, 3)
        rng = random.Random(8)
        for i in range(38):                                  # tàn lửa rơi
            v, x, y = (t - 0.2 - rng.random() * 0.5) / 1.1, gx + rng.uniform(-150, 150), gy + rng.uniform(-70, 40)
            if 0 < v < 1:
                size = 2 if v < 0.6 else 1
                brush.box(x + 8 * math.sin(v * 5 + i), y + 52 * v, size, size, hot[i % 3])

    def _lamps(self) -> tuple:
        """Vệt sáng quanh vết nứt và lúc nổ."""
        tone = self.tone
        return (((95, 110, 0, tone["red"], 1.0), (130, 30, HIGH, tone["glow"], 0.9), (60, 15, HIGH, tone["yellow"], 0.6)),
                ((230, 180, 0, tone["glow"], 1.0), (130, 115, 0, tone["yellow"], 1.0), (210, 45, HIGH, tone["orange"], 0.8)))

    # -------------------------------------------------- ghép lại theo mốc thời gian
    def over(self, brush) -> None:
        t, x, y, way, tone, player = self.t, self.x, self.y, self.way, self.tone, self.hunt.player.x
        hx, hy = player + way * 4, y - 27 - self.lift()
        if t < 0.35:                                         # tụ khí
            brush.glow(player, y - 26, 26 + 60 * t, tone["glow"], 0.8)
            brush.gather(player, y - 28, t, tone["yellow"])
            brush.dizzy(x, y - self.foe.tall * (0.72 if self.drawn else 1) - 12, t)
        for lamps, when in zip(self._lamps(), (DARK, THREAD)):      # dựng sẵn lúc trời tối, để lúc nứt và lúc nổ không bị khựng
            if when <= t < BANG:
                _light(brush.k, lamps)
        for i, (radius, first, last, thick) in enumerate(((47, 150, -62, 21), (52, -95, 110, 23), (56, 205, -60, 26))):
            self._swing(brush, t - CUTS[i], hx, hy, radius, first, last, thick, 2 + i)
            self._bolt(brush, t - CUTS[i] - 0.03, (player + way * 34, y - 30), (x, y - self.mid), (25, 27, 32)[i], (-16, 18, 0)[i], 21 + i)
        for i, when in enumerate(SPINS):
            self._swing(brush, t - when, player, hy, 50, 120, -250, 20, 6 + i, 0.2, 0.36)
            self._bolt(brush, t - when - 0.05, (player + way * 30, hy + 8), (x, y - self.mid * 0.6), 24, 0, 31 + i)
        if SPINS[0] + 0.2 < t < DARK:
            self._flames(brush, t, x, y)
        self._swing(brush, t - SLAM + 0.07, player, y - 34, 66, 200, -58, 30, 9, 0.09, 0.42)
        slam = t - SLAM
        if 0 <= slam < 0.56:                                 # bổ xuống đất, tiếng nổ chạy tới chân boss
            k = min(0.99, slam / 0.55)
            self._star(brush, player + way * 40, y - 6, 62 * (1 - 0.3 * k), 13, 41, 1 - k)
            brush.ring(player + way * 40, y, 16 + 130 * out(k), tone["yellow"], 4 * (1 - k) + 0.6, 0.32)
            brush.puff(player - way * 10, y + 2, k, 30, 5, (214, 200, 190))
            for i in range(4):
                v = (slam - i * 0.045) / 0.4
                if 0 <= v < 1:
                    self._star(brush, player + way * (52 + i * 20), y - 10, 34, 8, 50 + i, 1 - v)
        if THREAD <= t < OPEN + 0.12:                        # sợi sáng rơi xuống
            k, top = ease(t, THREAD, THREAD + 0.2), (self.gate[0] + way * 9, self.gate[1] - 84)
            end = top[0] - way * 16 * k, top[1] + 158 * k
            brush.shapes([((top, end), (*tone["yellow"], 110), 3.4), ((top, end), (255, 255, 255, 255), 1.3)], 255 * (1 - ease(t, OPEN, OPEN + 0.12)))
            brush.glow(*end, 11, (255, 250, 230), 1.3)
            brush.dot(*end, 2.2, (255, 255, 255))
        self._tear(brush, t)
        if t >= BANG:
            self._bang(brush, t - BANG)
        if t > BANG + 0.75:                                  # lưỡi kiếm lóe sáng
            brush.glow(player - way * 15, y - 72, 5 + 9 * max(0, 1 - abs(t - 6.05) / 0.15), tone["white"], 1.3)


def begins(weapon: data.Weapon) -> bool:
    """Cầm món này thì kết liễu bằng Liệt Không Trảm."""
    return weapon.id in data.BLADES
