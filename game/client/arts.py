"""Đòn đánh và võ công của người chơi: mỗi lớp là một đoạn diễn có mốc thời gian, tới mốc nào thì báo trúng đòn ở mốc đó.

Lớp Act giữ thời gian, tư thế và hiệu ứng; ai trúng đòn thì hỏi Hunt, sát thương do GameEngine tính.
Muốn thêm chiêu mới: thêm một dòng vào data.ARTS rồi viết một lớp ở đây và ghi vào CASTS.
"""
from __future__ import annotations

import math
import random

from ..core import data
from .fx import BLADE_TONES, BLUE, EMBER, FROST, SLASH, WHITE, ease
from .pose import BACK3, CUT1, CUT2, CUT3, IDLE, LOW1, RAISE, RUN, blade_tip, bow_stance, tween

UP = {**CUT2, "angle": 75}


class Act:
    """Một đoạn diễn. `lock`: đứng yên tới giây nào, `long`: diễn xong lúc nào."""
    lock, long = 0.3, 0.6
    art = ""                                   # mã võ công, rỗng là đòn thường
    dark = 0.0                                 # làm tối cảnh phía sau bao nhiêu
    keys: tuple = ()

    def __init__(self, hunt, weapon: str, shot: int, foe=None):
        self.hunt, self.weapon, self.shot, self.foe = hunt, weapon, shot, foe
        player = hunt.player
        self.t, self.x, self.y = 0.0, player.x, player.y
        self.way = 1 if player.way == "right" else -1
        dx, dy = (foe.x - self.x, foe.y - self.y) if foe else (self.way, 0)
        length = math.hypot(dx, dy) or 1.0
        self.aim = (dx / length, dy / length)
        self.struck: dict[int, int] = {}       # quái -> đã trúng mấy nhát, để không báo thừa
        self.tone = BLADE_TONES.get(weapon, SLASH)
        self.cues = []
        self.begin()

    def begin(self) -> None:
        """Lớp con ghi các mốc vào self.cues: [(giây, hàm)]."""

    def update(self, dt: float) -> None:
        before, self.t = self.t, self.t + dt
        if self.t < self.lock or self.shot is None:            # không có mã đòn: chỉ vung hụt, theo người mà bay
            self.x, self.y = self.hunt.player.x, self.hunt.player.y
        for when, call in self.cues:
            if before <= when < self.t:
                call()

    # -------------------------------------------------- hình
    def stance(self) -> dict:
        return tween(self.keys, self.t)

    def facing(self) -> int:
        return self.way

    def lift(self) -> float:
        return 0.0

    def ghosts(self) -> list:
        """Bóng mờ phía sau: [(dx, dy, cao, độ đậm)]."""
        return []

    def under(self, brush) -> None:
        pass

    def over(self, brush) -> None:
        pass

    # -------------------------------------------------- trúng đòn
    def land(self, foes) -> None:
        """Võ công: báo những con vừa trúng, mỗi con không quá số nhát của chiêu."""
        art = data.ARTS[self.art]
        foes = [foe for foe in foes if foe.alive and self.struck.get(foe.index, 0) < len(art.blows)]
        room = art.targets - len(self.struck)
        chosen = []
        for foe in foes:
            if foe.index not in self.struck:
                if room <= 0:
                    continue
                room -= 1
            self.struck[foe.index] = self.struck.get(foe.index, 0) + 1
            chosen.append(foe)
        if chosen:
            self.hunt.strike(self.shot, chosen, self.weapon, self.x, self.y, art.knock, art=self.art)

    def open(self, far: float) -> float:
        """Chiêu bay theo hướng đánh được bao xa; tường Mê Cung chặn lại."""
        return self.hunt.map.until_wall(self.x, self.y, self.aim, far)

    def spot(self, far: float, up: float = 24) -> tuple[float, float]:
        """Điểm cách chỗ đứng `far` pixel theo hướng đánh, nâng khỏi mặt đất `up` pixel."""
        return self.x + self.aim[0] * far, self.y + self.aim[1] * far - up

    def along(self, low: float, high: float, wide: float) -> list:
        """Quái nằm trên đường đánh, từ `low` tới `high` pixel, lệch không quá `wide`."""
        found = []
        for foe in self.hunt.marks:
            dx, dy = foe.x - self.x, foe.y - self.y
            far, off = dx * self.aim[0] + dy * self.aim[1], abs(dx * self.aim[1] - dy * self.aim[0])
            if foe.alive and low - foe.size <= far <= high + foe.size and off <= wide + foe.size and self.hunt.map.sees((self.x, self.y), (foe.x, foe.y)):
                found.append((far, foe))
        return [foe for _far, foe in sorted(found, key=lambda entry: entry[0])]

    def tilt(self) -> float:
        return max(-40.0, min(40.0, math.degrees(math.atan2(-self.aim[1], abs(self.aim[0]) or 0.01))))

    def trail(self, brush) -> None:
        """Vệt lưỡi kiếm quét qua trong 0,09 giây vừa rồi."""
        tips, mids = [], []
        count = 28                                         # đủ dày để đường quét cong mượt
        for i in range(count + 1):
            stance = tween(self.keys, self.t - 0.09 * i / count)
            tips.append(blade_tip(stance, self.weapon, self.x, self.y, self.way))
            mids.append(blade_tip(stance, self.weapon, self.x, self.y, self.way, 0.35))
        if math.dist(tips[0], tips[-1]) > 20:
            items = []
            for i in range(count):
                fade = 1 - i / count
                items.append(((tips[i], tips[i + 1], mids[i + 1], mids[i]), (*self.tone[1][:3], int(170 * fade))))
                items.append(((tips[i], tips[i + 1]), (255, 255, 255, int(255 * fade)), 2))
            brush.shapes(items)


# ================================================================ đòn thường
class Shoot(Act):
    """Bắn cung: quái càng xa thì giương càng lâu, tên bay càng lâu và càng vồng."""

    def begin(self) -> None:
        reach = data.WEAPONS[self.weapon].reach
        self.gap = self.foe.gap(self.x, self.y) if self.foe else reach * 0.6
        part = min(1.0, self.gap / reach)
        self.pull, self.fly = 0.18 + 0.36 * part, 0.10 + 0.34 * part
        self.high, self.up = 34 * part * part, 20 * part * part
        self.release, self.fiery = self.pull + 0.04, data.WEAPONS[self.weapon].effect == "burn"
        self.lock, self.long = self.release + 0.06, self.release + self.fly + 0.05
        self.goal = (self.foe.x, self.foe.y) if self.foe else (self.x + self.way * self.open(reach), self.y)
        self.tip = self.start = (self.x, self.y)
        self.slope, self.landed = 0.0, False
        self.cues = [(self.release, lambda: self.hunt.sound("shoot"))]

    def stance(self) -> dict:
        t, tilt = self.t, self.up + self.tilt() * 0.6
        if t < self.release:
            k = min(1.0, t / self.pull)
            return bow_stance(1 - (1 - k) ** 2, tilt * min(1, k * 1.5), 2 * k)
        return bow_stance(0, tilt, 5 * (1 - ease(t, self.release, self.release + 0.28)), arrow=False)

    def update(self, dt: float) -> None:
        super().update(dt)
        if self.t < self.release:
            self.start = (self.x + self.way * 26, self.y)
        elif not self.landed:
            if self.foe and self.foe.alive:
                self.goal = (self.foe.x - self.way * 4, self.foe.y)
            k = min(1.0, (self.t - self.release) / self.fly)
            (x0, y0), (x1, y1), rise = self.start, self.goal, 25 + self.up * 0.4
            x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
            up = rise + (14 - rise) * k + 4 * self.high * k * (1 - k)
            climb = (14 - rise) + 4 * self.high * (1 - 2 * k)
            self.slope = math.degrees(math.atan2(climb - (y1 - y0), x1 - x0))
            self.tip = (x, y - up)
            hit = self.foe if self.foe and self.foe.alive and k >= 1 else next(iter(self.hunt.near(x, y, 6)), None) if not (self.foe and self.foe.alive) else None
            if hit or k >= 1:
                self.landed, self.long = True, max(self.t + 0.02, self.release + 0.28)
                if hit and not self.hunt.map.sees((self.x, self.y), (hit.x, hit.y)):      # quái vừa nấp sau tường
                    hit = None
                if hit and hit.guarded:            # Kim Chung Tráo đỡ hết tên
                    self.hunt.bounce(hit, self.tip)
                elif hit:
                    hit.stick(self.tip, self.slope, self.fiery)
                    if self.fiery:                 # tên lửa của Cung Hỏa Long nổ tung
                        self.hunt.scene.burst("no_lua", hit.x, hit.y)
                    kind = data.WEAPONS[self.weapon]
                    behind = [foe for foe in self.hunt.near(hit.x + self.aim[0] * 22, hit.y + self.aim[1] * 22, 26) if foe is not hit and not foe.guarded]
                    self.hunt.strike(self.shot, [hit, *behind][:kind.targets], self.weapon, self.x, self.y, kind.knock)      # cung mạnh thì tên xuyên sang con đứng sau

    def over(self, brush) -> None:
        if self.t < self.release:
            x, y = self.x + self.way * 24, self.y - 26 - self.up * 0.4
            brush.glow(x, y, 4 + 10 * min(1, self.t / self.pull), (255, 150, 50) if self.fiery else (120, 200, 255), 0.7)
        elif not self.landed:
            if self.t < self.release + 0.12:
                brush.ring(self.x + self.way * 26, self.y - 24 - self.up * 0.4, 5 + (self.t - self.release) * 120, WHITE, 1, 1)
            if self.fiery:
                brush.glow(*self.tip, 12, (255, 130, 40), 0.8)
            brush.arrow(*self.tip, self.slope, 14 + self.high, self.fiery)


class Slash(Act):
    """Ba nhát chém liên hoàn, `step` là nhát thứ mấy (0, 1, 2)."""
    KEYS = (((0, IDLE), (0.06, RAISE), (0.10, RAISE), (0.16, CUT1, "in"), (0.22, LOW1, "out"), (0.42, LOW1), (0.60, IDLE)),
            ((0, LOW1), (0.03, LOW1), (0.10, CUT2, "in"), (0.17, UP, "out"), (0.40, UP), (0.58, IDLE)),
            ((0, UP), (0.13, BACK3), (0.19, BACK3), (0.26, CUT3, "in"), (0.50, CUT3), (0.70, IDLE)))
    HITS, LOCKS = (0.14, 0.08, 0.24), (0.27, 0.24, 0.42)

    def __init__(self, hunt, weapon, shot, foe, step: int):
        self.step = step
        super().__init__(hunt, weapon, shot, foe)

    def begin(self) -> None:
        self.keys, self.lock, self.long = self.KEYS[self.step], self.LOCKS[self.step], self.KEYS[self.step][-1][0]
        self.cues = [(self.HITS[self.step] - 0.06, lambda: self.hunt.sound("slash")), (self.HITS[self.step], self.cut)]

    def cut(self) -> None:
        if self.shot is None:
            return
        if self.step == 2:
            self.hunt.slide(self.way * 8, 0)
            self.hunt.jolt(2, 0.1)
            if self.weapon == "weapon_kiem_bang_tinh":     # nhát thứ ba của Kiếm Băng Tinh: gai băng trồi lên trước mặt
                self.hunt.scene.burst("gai_bang", self.x + self.way * 10, self.y + 3, self.way)
        kind = data.WEAPONS[self.weapon]
        foes = self.hunt.reached(kind.reach, self.way, self.foe)[:kind.targets]
        if foes:
            self.hunt.strike(self.shot, foes, self.weapon, self.x, self.y, round(kind.knock * (1.8 if self.step == 2 else 0.6)))

    def over(self, brush) -> None:
        self.trail(brush)
        k, w, reach = (self.t - self.HITS[self.step] + 0.02) / 0.16, self.way, data.WEAPONS[self.weapon].reach + 4
        front = 0 if w > 0 else 180
        if 0 <= k < 1 and self.step == 0:
            brush.crescent(self.x + w * 6, self.y - 30, reach + 6 * k, front - w * 20 * k, 150 - 40 * k, 15 * (1 - k * 0.6), self.tone, 255 * (1 - k * k))
        elif 0 <= k < 1 and self.step == 1:
            brush.crescent(self.x + w * 6, self.y - 28, reach + 8 * k, front + w * (20 + 20 * k), 150 - 40 * k, 15 * (1 - k * 0.6), self.tone, 255 * (1 - k * k))
        elif 0 <= k < 1.3 and self.step == 2:
            brush.slash(self.x + w * 44, self.y - 21, 0, 110 + 60 * k, 13 * (1 - k / 1.3), self.tone[::2], 255 * (1 - k / 1.3))
        cast = {"chill": FROST, "burn": EMBER}.get(data.WEAPONS[self.weapon].effect)
        if cast:                                       # hàn khí hoặc tàn lửa vương lại trên đường đao
            brush.sparks(self.x + w * 30, self.y - 26, k / 2.4, self.step + 4, 10, 34, cast, 2, 8)
        elif self.weapon == "weapon_thuan_thien":
            brush.sparks(self.x + w * 32, self.y - 28, k / 2.4, self.step + 9, 8, 30)


class Swing(Act):
    """Đồ cầm tay khác và tay không: vung một nhịp, hiệu ứng do Hunt.release vẽ."""
    WAVE = ((0, IDLE), (0.08, {"front": (34, 50), "angle": 60, "lean": 4}), (0.15, {"front": (8, 58), "angle": 170, "lean": -6, "legs": "lunge"}, "in"),
            (0.32, {"front": (8, 58), "angle": 170, "lean": -6, "legs": "lunge"}), (0.48, IDLE))
    CHOP = Slash.KEYS[0]
    count = 0

    def begin(self) -> None:
        style = data.WEAPONS[self.weapon].style
        hit = 0.12
        if style == "fist":                    # hai tay thay nhau đấm
            Swing.count += 1
            out = {"front": (3, 56), "back": (40, 60)} if Swing.count % 2 else {"front": (20, 60), "back": (5, 57)}
            guard = {"front": (16, 56), "back": (42, 60), "lean": 0}
            self.keys = ((0, guard), (0.07, {**out, "lean": -6, "legs": "lunge"}, "in"), (0.18, {**out, "lean": -6, "legs": "lunge"}), (0.30, guard))
            self.lock, hit = 0.16, 0.06
        else:
            self.keys = self.CHOP if style in ("slash", "whip") else self.WAVE
            self.lock = 0.26
        self.long = self.keys[-1][0]
        self.cues = [(hit, lambda: self.hunt.release(self))]


# ================================================================ võ công
class HalfMoon(Act):
    """Bán Nguyệt Trảm: kiếm khí hình trăng khuyết bay xuyên cả hàng."""
    art, lock, long = "ban_nguyet", 0.66, 1.1
    keys = ((0, IDLE), (0.14, RAISE), (0.30, RAISE), (0.38, CUT1, "in"), (0.46, LOW1, "out"), (0.80, LOW1), (1.0, IDLE))
    START, FAR = 0.38, 230

    def begin(self) -> None:
        self.tone, self.FAR = BLUE if self.tone is SLASH else self.tone, self.open(self.FAR)
        self.cues = [(self.START, lambda: (self.hunt.sound("slash"), self.hunt.jolt(2, 0.12)))]

    def update(self, dt: float) -> None:
        before = self.t
        super().update(dt)
        if self.t > self.START:
            low, high = ((when - self.START) * 340 for when in (max(before, self.START), self.t))
            if low < self.FAR:
                self.land([foe for foe in self.along(low, high + 14, 26) if foe.index not in self.struck])

    def over(self, brush) -> None:
        t, color = self.t, self.tone[0][:3]
        if t < self.START:
            brush.glow(self.x - self.way * 6, self.y - 60, 10 + 30 * ease(t, 0.05, self.START), color, 0.9)
        self.trail(brush)
        far = (t - self.START) * 340 + 22
        if t >= self.START and far < self.FAR + 60:
            fade, angle = 1 - ease(far, self.FAR - 40, self.FAR + 60), math.degrees(math.atan2(-self.aim[1], self.aim[0]))
            for i in range(3):
                brush.crescent(*self.spot(far - i * 11 - 26), 34 + 3 * i, angle, 150, 15 - i * 3, self.tone, (255, 120, 60)[i] * fade)
            brush.glow(*self.spot(far), 32, color, 0.7 * fade)
            for i in range(4):
                brush.puff(*self.spot(far - 14 - i * 13, -8), 0.25 + i * 0.2, 7, i, (224, 240, 210))


class LeafStorm(Act):
    """Bão Lá Tre: xoay bốn vòng, hút bầy quái lại gần."""
    art, lock, long = "bao_la_tre", 1.3, 1.55
    START, END, REACH = 0.24, 1.2, 66

    def begin(self) -> None:
        every = (self.END - self.START) / 4
        self.cues = [(self.START + 0.06 + i * every, self.spin) for i in range(4)]

    def spin(self) -> None:
        self.hunt.sound("slash")
        self.land(self.hunt.near(self.x, self.y, self.REACH))

    def stance(self) -> dict:
        if self.t < self.START:
            return tween(((0, IDLE), (self.START, BACK3)), self.t)
        return {**CUT3, "lean": -4} if self.t < self.END else tween(((0, CUT3), (0.12, CUT3), (0.3, IDLE)), self.t - self.END)

    def facing(self) -> int:
        return self.way * (1 if int(self.t * 12.5) % 2 else -1) if self.START <= self.t < self.END else self.way

    def lift(self) -> float:
        return 6 * math.sin(math.pi * ease(self.t, self.START, self.END))

    def over(self, brush) -> None:
        t, x, y = self.t, self.x, self.y
        if not self.START <= t < self.END:
            return
        q, items = (t - self.START) / (self.END - self.START), []
        for j in range(3):
            a, r = t * 22 + j * 2.1, 42 + 14 * math.sin(q * math.pi) - j * 3
            points = [(x + math.cos(a - i * 0.16) * r, y - 22 - j * 9 + math.sin(a - i * 0.16) * r * 0.42) for i in range(14)]
            items += [((points[i], points[i + 1]), (*self.tone[1][:3], 235 - i * 17), max(1, 6 - i // 2)) for i in range(13)]
        brush.shapes(items)
        rng = random.Random(2)
        for i in range(26):
            a, r, high = t * (9 + rng.random() * 6) + rng.uniform(0, 6.3), rng.uniform(18, 66), rng.uniform(-6, 64)
            brush.leaf(x + math.cos(a) * r, y - high + math.sin(a) * r * 0.35, ((96, 170, 60), (170, 220, 96))[i % 2])


class Pierce(Act):
    """Xuyên Vân Tiễn: tụ lực rồi bắn một mũi xuyên hết cả hàng."""
    art, lock, long, dark = "xuyen_van", 0.85, 1.2, 0.35
    SHOT, FAR = 0.66, 270

    def begin(self) -> None:
        self.fiery, self.FAR = self.weapon == "weapon_cung_hoa_long", self.open(self.FAR)
        self.cues = [(self.SHOT, self.fire)]

    def fire(self) -> None:
        self.hunt.sound("shoot")
        self.hunt.sound("boom")
        self.hunt.jolt(3, 0.12)
        self.land(self.along(0, self.FAR, 16))

    def stance(self) -> dict:
        k = ease(self.t, 0.08, 0.56)
        if self.t < self.SHOT:
            return bow_stance(k, self.tilt() * 0.8, 3 * k)
        return bow_stance(0, self.tilt() * 0.8, 7 * (1 - ease(self.t, self.SHOT, self.SHOT + 0.35)), arrow=False)

    def over(self, brush) -> None:
        t, bow = self.t, self.spot(26)
        tones = ((214, 80, 30), (255, 190, 90), WHITE) if self.fiery else ((40, 130, 220), (150, 226, 255), WHITE)
        if t < self.SHOT:
            k = ease(t, 0.08, 0.56)
            brush.glow(*bow, 6 + 22 * k, tones[1], 1.1)
            for i in range(3):
                brush.ring(*bow, (34 - (t * 60 + i * 12) % 34) * k, tones[1], 1, 1)
            return
        v = (t - self.SHOT) / 0.38
        if v >= 1:
            return
        (ux, uy), (x0, y0), (x1, y1) = self.aim, bow, self.spot(self.FAR + 26)
        items = []
        for color, width in zip(tones, (13, 7, 3)):
            w = width * (1 - v) ** 1.5
            if w >= 0.7:
                items.append((((x0 + uy * w / 2, y0 - ux * w / 2), (x1 + uy * w, y1 - ux * w), (x1 - uy * w, y1 + ux * w), (x0 - uy * w / 2, y0 + ux * w / 2)), color))
        if items:
            brush.shapes(items)
        for i in range(5):
            brush.ring(*self.spot(50 + i * 50), 5 + 16 * v, tones[1], 2, 1.6)


class Rain(Act):
    """Mưa Tên: bắn lên trời, tên rơi năm đợt xuống vùng đã khoanh."""
    art, lock, long = "mua_ten", 0.62, 1.95
    WIDE, TALL, FIRST, EVERY = 72, 32, 0.78, 0.17

    def begin(self) -> None:
        self.fiery = self.weapon == "weapon_cung_hoa_long"
        self.center = (self.foe.x, self.foe.y) if self.foe else (self.x + self.way * 110, self.y)
        rng = random.Random(5)
        self.drops = [(self.FIRST - 0.04 + i * 0.03, self.center[0] + rng.uniform(-60, 60), self.center[1] + rng.uniform(-22, 22)) for i in range(28)]
        self.cues = [(0.36, lambda: self.hunt.sound("shoot"))] + [(self.FIRST + i * self.EVERY, self.fall) for i in range(5)]

    def fall(self) -> None:
        self.hunt.sound("hit")
        cx, cy = self.center
        self.land([foe for foe in self.hunt.marks if ((foe.x - cx) / (self.WIDE + foe.size)) ** 2 + ((foe.y - cy) / (self.TALL + foe.size * 0.6)) ** 2 <= 1])

    def stance(self) -> dict:
        t = self.t
        if t < 0.36:
            return bow_stance(ease(t, 0.03, 0.3), 62 * ease(t, 0, 0.2), 4)
        k = 1 - ease(t, 0.6, 0.85)
        return bow_stance(0, 62 * k, 4 * k, arrow=False)

    def under(self, brush) -> None:
        a = ease(self.t, 0.2, 0.45) * (1 - ease(self.t, 1.6, 1.85))
        color = (255, 150, 60) if self.fiery else (90, 190, 255)
        brush.oval(*self.center, self.WIDE, self.TALL, (*color, int(80 * a)))
        brush.oval(*self.center, self.WIDE, self.TALL, (255, 250, 230, int(230 * a)), 2)

    def over(self, brush) -> None:
        for i in range(5):
            v = (self.t - 0.36 - i * 0.03) / 0.3
            if 0 <= v < 1:
                brush.arrow(self.x + self.way * (18 + v * 60 + i * 3), self.y - 50 - v * 150, 90 - self.way * (24 + i * 2), 26, self.fiery)
        for at, x, y in self.drops:
            v = self.t - at
            if -0.16 <= v < 0:
                brush.arrow(x + self.way * 68 * v, y - 4 + v * 900, -90 + self.way * 14, 26, self.fiery)
            elif 0 <= v < 0.5:
                brush.arrow(x, y - 3, -90 + self.way * 14, 0, self.fiery, 255 * min(1, (0.5 - v) / 0.2))
                brush.sparks(x, y, v / 0.18, int(x), 4, 11, EMBER if self.fiery else FROST, 1)


class Dragon(Act):
    """Hỏa Long Tiễn, Thanh Long Trảm: mũi tên hoặc đường đao hóa rồng lao thẳng qua bầy quái."""
    lock, long, dark = 0.95, 1.55, 0.45
    START, SPEED, FAR = 0.68, 430, 290
    jade = False

    def begin(self) -> None:
        self.cues = [(0.05, lambda: self.hunt.sound("cast")), (self.START, lambda: (self.hunt.sound("boom"), self.hunt.jolt(4, 0.2)))]
        self.bursts: list[tuple] = []
        self.FAR = self.open(self.FAR)

    def path(self, far: float) -> tuple[float, float]:
        x, y = self.spot(24 + far, 28)
        wave = 14 * math.sin(far * 0.036) * min(1, far / 80)
        return x - self.aim[1] * wave, y + self.aim[0] * wave

    def update(self, dt: float) -> None:
        before = self.t
        super().update(dt)
        if self.t > self.START and (before - self.START) * self.SPEED < self.FAR:
            low = max(0.0, before - self.START) * self.SPEED
            found = [foe for foe in self.along(low, (self.t - self.START) * self.SPEED + 30, 28) if foe.index not in self.struck]
            self.bursts += [(self.t, foe.x, foe.y) for foe in found]
            self.land(found)

    def stance(self) -> dict:
        if self.jade:
            return tween(((0, IDLE), (0.2, RAISE), (self.START - 0.1, {**RAISE, "lean": 8}), (self.START, CUT1, "in"), (self.START + 0.1, LOW1, "out"), (1.2, LOW1), (1.45, IDLE)), self.t)
        k, tilt = ease(self.t, 0.1, 0.55), self.tilt() * 0.8
        return bow_stance(k, tilt, 3) if self.t < self.START else bow_stance(0, tilt, 6 * (1 - ease(self.t, self.START, 1.1)), arrow=False)

    def lift(self) -> float:
        return 0.0 if self.jade else 14 * ease(self.t, 0.1, 0.4) * (1 - ease(self.t, 0.95, 1.2))

    def over(self, brush) -> None:
        t, jade = self.t, self.jade
        light, pale = ((60, 160, 255), (214, 246, 255)) if jade else ((255, 130, 40), (255, 226, 130))
        x, y = (self.x - self.way * 6, self.y - 58) if jade else (self.x + self.way * 26, self.y - 26 - self.lift())
        if t < self.START:
            k = ease(t, 0.05, self.START)
            brush.glow(x, y, 14 + 30 * k, light, 1.1 * k)
            brush.gather(x, y, t, pale, 18, 56)
            brush.ring(self.x, self.y, 14 + (t * 70) % 34, pale, 1)
        far = (t - self.START) * self.SPEED
        body = [self.path(q) for q in (far - (26 - i) * 7 for i in range(27)) if 0 < q < self.FAR]
        if body:
            head = body[-1]
            if far < self.FAR:
                brush.glow(*head, 38, light, 1)
            brush.dragon(body, 1.1, jade)
        for when, bx, by in self.bursts:
            k = (t - when) / 0.45
            if 0 <= k < 1:
                brush.glow(bx, by - 18, 44 * (1 - k), light, 1.2)
                brush.ring(bx, by - 4, 8 + 50 * k, pale, 3 * (1 - k) + 1)
                brush.sparks(bx, by - 20, k, int(bx), 12, 44, FROST if jade else EMBER, 3)


class FireDragon(Dragon):
    art = "hoa_long"


class JadeDragon(Dragon):
    art, jade = "thanh_long", True


class Drunk(Act):
    """Túy Quyền Liên Hoàn: năm đấm lảo đảo rồi một chưởng đánh văng."""
    art, lock, long = "tuy_quyen", 1.2, 1.5
    BLOWS, BIG = (0.20, 0.31, 0.42, 0.53, 0.64), 0.96

    def begin(self) -> None:
        self.cues = [(when, self.punch) for when in self.BLOWS] + [(self.BIG, self.palm)]
        if self.foe:                               # áp sát mục tiêu trước khi đấm
            gap = self.foe.gap(self.x, self.y) - self.foe.size - 22
            if gap > 0:
                self.cues.append((0.02, lambda: self.hunt.slide(self.aim[0] * gap, self.aim[1] * gap)))

    def punch(self) -> None:
        self.hunt.sound("hit")
        self.land(self.hunt.reached(34, self.way, self.foe)[:2])

    def palm(self) -> None:
        self.hunt.sound("boom")
        self.hunt.jolt(3, 0.16)
        foes = [foe for foe in self.hunt.reached(42, self.way, self.foe) if foe.index in self.struck]
        self.land(foes)
        for foe in foes:
            foe.push = [self.way * (40 if foe.kind.sheet else 190 if foe.look else 520), 0.0]

    def stance(self) -> dict:
        t, sway = self.t, 6 * math.sin(self.t * 9)
        if t < 0.17:
            return {"front": (14, 50), "back": (44, 62), "lean": sway, "drop": 2}
        if t < 0.72:
            n = int((t - 0.17) / 0.11)
            out = {"front": (3, 54 + n % 3 * 4), "back": (40, 60)} if n % 2 == 0 else {"front": (20, 60), "back": (6, 60 - n % 3 * 4)}
            return {**out, "lean": -6 + 4 * math.sin(n * 2), "drop": 2, "legs": "lunge" if n % 2 else "step"}
        if t < self.BIG:
            return {"front": (30, 62), "back": (46, 58), "lean": 9, "drop": 4}
        return {"front": (3, 56), "back": (6, 62), "lean": -10, "drop": 4, "legs": "lunge"}

    def ghosts(self) -> list:
        return [(-i * 8 * math.cos(self.t * 9), 0, 0, 70 / i) for i in (2, 1)] if self.t < self.BIG else []

    def over(self, brush) -> None:
        w, x, y, t = self.way, self.x, self.y, self.t
        for i, when in enumerate(self.BLOWS):
            v = t - when
            if 0 <= v < 0.12:
                brush.ring(x + w * 30, y - 24 + (i % 3 - 1) * 7, 5 + 90 * v, (255, 246, 210), 2, 1)
            brush.sparks(x + w * 32, y - 22, v / 0.2, i, 4, 18)
        if 0.72 <= t < self.BIG:
            brush.glow(x + w * 4, y - 22, 8 + 110 * (t - 0.72), (255, 160, 60), 1)
        k = (t - self.BIG) / 0.35
        if 0 <= k < 1:
            brush.glow(x + w * (40 + 30 * k), y - 24, 50 * (1 - k), (255, 150, 50), 1.2)
            for i in range(3):
                brush.ring(x + w * (34 + (24 + i * 16) * k * 1.6), y - 24, 10 + 16 * k + i * 4, (255, 226, 150), 2, 1.3)


class LeafStep(Act):
    """Khinh Công Đạp Lá: lướt một quãng dài theo hướng đang bấm, đang bay thì không trúng đòn."""
    art, lock, long = "khinh_cong", 0.46, 0.8
    START, END, FAR = 0.10, 0.42, 165

    def begin(self) -> None:
        way = self.hunt.heading                    # hướng phím đang giữ, không giữ thì theo mặt
        length = math.hypot(*way)
        self.aim = (way[0] / length, way[1] / length) if length else (self.way, 0.0)
        if self.aim[0]:
            self.way = 1 if self.aim[0] > 0 else -1
        self.home, self.gone, self.past = (self.x, self.y), 0.0, []
        self.cues = [(self.START, lambda: self.hunt.sound("cast"))]

    def update(self, dt: float) -> None:
        super().update(dt)
        far = self.FAR * ease(self.t, self.START, self.END)
        self.hunt.slide(self.aim[0] * (far - self.gone), self.aim[1] * (far - self.gone))
        self.gone = far
        self.past = [(self.x, self.y, self.lift()), *self.past[:11]]

    def stance(self) -> dict:
        if self.t < self.START:
            return {**IDLE, "drop": 5 * ease(self.t, 0, self.START)}
        return RUN if self.t < self.END else tween(((0, {**IDLE, "drop": 6}), (0.25, IDLE)), self.t - self.END)

    def lift(self) -> float:
        return 46 * math.sin(math.pi * ease(self.t, self.START, self.END))

    def ghosts(self) -> list:
        if self.t > self.END + 0.12:
            return []
        return [(x - self.x, y - self.y, lift, 130 - i * 20) for i, (x, y, lift) in enumerate(self.past[2::2])]

    def over(self, brush) -> None:
        (x0, y0), t = self.home, self.t
        if t < self.START + 0.1:
            brush.ring(x0, y0, 8 + 200 * t, (190, 246, 220), 1)
        for q in (0.05, 0.38, 0.7):                # đạp lên lá tre giữa không trung
            when = self.START + q * (self.END - self.START)
            v, k = t - when, ease(when, self.START, self.END)
            if 0 <= v < 0.35 and self.FAR * k <= self.gone + 1:
                px, py = x0 + (self.x - x0) * k / max(0.01, ease(t, self.START, self.END)), y0 + (self.y - y0) * k / max(0.01, ease(t, self.START, self.END)) - 46 * math.sin(k * math.pi)
                brush.ring(px, py + 2, 4 + 50 * v, (200, 255, 226), 2)
                for i in range(3):
                    brush.leaf(px - 6 + i * 6, py + 4 + 40 * v, (110, 180, 70))
        brush.puff(self.x, self.y + 4, (t - self.END) / 0.35, 14)


CASTS = {cast.art: cast for cast in (HalfMoon, LeafStorm, Pierce, Rain, FireDragon, JadeDragon, Drunk, LeafStep)}
RANGE = {"ban_nguyet": 240, "bao_la_tre": 80, "xuyen_van": 280, "mua_ten": 210, "hoa_long": 300, "thanh_long": 300, "tuy_quyen": 90, "khinh_cong": 0}      # tìm mục tiêu trong tầm này
