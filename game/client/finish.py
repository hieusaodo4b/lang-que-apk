"""Kết liễu boss: hết máu thì boss choáng váng vài giây, bấm Enter là diễn chiêu cuối; không bấm thì boss tự gục.

Phần thưởng đã được GameEngine ghi ngay lúc boss hết máu, ở đây chỉ hoãn việc báo thưởng tới khi diễn xong.
"""
from __future__ import annotations

import math
import random

from . import beasts, skins
from .fx import EMBER, GOLDEN, ease
from .pose import BACK3, CUT3, IDLE, KNEEL, NATIVE, bow_stance, tween

DAZE = 4.5                                      # boss choáng bao lâu
LOWERED = {**IDLE, "front": (20, 70), "angle": 250}


class Finish:
    """`stage`: daze (choáng, chờ Enter), blade, bow (đang diễn), fall (tự gục). Cầm kiếm, đao thì bấm Enter xong đổi sang rift.Rift (stage là rift)."""
    LONG = {"daze": DAZE, "blade": 4.6, "bow": 4.3, "fall": 1.4}

    def __init__(self, hunt, foe, loot: dict):
        self.hunt, self.foe, self.loot = hunt, foe, loot
        self.stage, self.t, self.done = "daze", 0.0, False
        self.x, self.y = foe.x, foe.y
        self.way = 1 if foe.x > hunt.player.x else -1        # người chơi nhìn về phía boss
        self.damage = round(hunt.session.stats.get_total_attack(hunt.session.stats.arm) * random.uniform(24, 30))
        self.weapon, self.start, self.far, self.cues = "", 0.0, 0.0, []
        self.drawn = foe.kind.sheet or foe.kind.id in skins.BOSSES      # boss có hình riêng, to hơn dáng người
        self.mid = foe.tall * 0.42 if self.drawn else 30        # giữa thân boss cao bao nhiêu, để nhắm chiêu
        self.struck: float | None = None                     # nhát cuối trúng lúc nào, để hiện con số

    # -------------------------------------------------- điều khiển
    @property
    def cinema(self) -> bool:
        """Đang diễn chiêu cuối: khóa điều khiển, ẩn tên và thanh máu."""
        return self.stage in ("blade", "bow", "rift")

    def begin(self) -> None:
        """Người chơi vừa bấm Enter."""
        if self.stage != "daze":
            return
        held, player = self.hunt.weapon, self.hunt.player
        self.stage = "bow" if held.style == "arrow" else "blade"
        self.weapon, self.t = "" if held.style == "fire" else held.id, 0.0
        self.way = 1 if self.x > player.x else -1
        wide = 150 if self.stage == "bow" else 96
        self.start = self.stand(-self.way * wide)
        if abs(self.start - self.x) < 40:                    # phía này chật quá thì đứng phía bên kia
            self.way, self.start = -self.way, self.stand(self.way * wide)
        self.far = self.stand(self.way * 62) if self.stage == "blade" else self.start
        player.x, player.y, player.path = self.start, self.y, []
        player.way = "right" if self.way > 0 else "left"
        sound, jolt = self.hunt.sound, self.hunt.jolt
        if self.stage == "blade":
            self.cues = [(0.0, lambda: sound("art")), (0.67, lambda: (sound("slash"), jolt(4, 0.1)))]
            self.cues += [(0.91 + i * 0.09, lambda: sound("slash")) for i in range(6)]
            self.cues += [(2.1, lambda: (sound("boom"), jolt(5, 0.35), self.number())), (3.1, lambda: sound("level"))]
        else:
            self.cues = [(0.05, lambda: sound("art")), (1.25, lambda: (sound("shoot"), sound("boom"), jolt(3, 0.2))),
                         (1.77, lambda: (sound("boom"), jolt(5, 0.35), self.number())), (2.6, lambda: sound("level"))]

    def stand(self, dx: float) -> float:
        """Chỗ đứng cách boss `dx` pixel theo chiều ngang, vướng tường thì đứng gần hơn."""
        step, best = 6 if dx > 0 else -6, self.x
        for _ in range(int(abs(dx) // 6)):
            if self.hunt.map.blocked(best + step, self.y):
                break
            best += step
        return best

    def number(self) -> None:
        self.struck = self.t

    def update(self, dt: float) -> None:
        before, self.t = self.t, self.t + dt
        for when, call in self.cues:
            if before <= when < self.t:
                call()
        if self.stage == "blade":
            self.hunt.player.x, self.hunt.player.y = self.start + (self.far - self.start) * min(1, max(0, (self.t - 0.67) / 0.12)), self.y
        if self.stage == "blade" and self.t > 2.8:
            self.hunt.player.way = "left" if self.way > 0 else "right"
        if self.t >= self.LONG[self.stage]:
            if self.stage == "daze":
                self.stage, self.t, self.cues = "fall", 0.0, [(0.45, lambda: self.hunt.sound("hit"))]
            else:
                self.done = True

    # -------------------------------------------------- người chơi
    def stance(self) -> dict | None:
        t = self.t
        if self.stage == "blade":
            if t < 0.67:
                return tween(((0, IDLE), (0.25, BACK3), (0.67, {**BACK3, "lean": 8, "drop": 4})), t)
            return tween(((0, CUT3), (0.6, CUT3), (1.0, LOWERED), (1.95, LOWERED), (2.25, {**IDLE, "front": (17, 47), "angle": 96}, "out")), t - 0.67)
        if self.stage == "bow":
            if t < 1.25:
                return bow_stance(ease(t, 0.35, 1.05), -14 * ease(t, 0.05, 0.45), 3)
            return bow_stance(0, -14 * (1 - ease(t, 1.9, 2.2)), 6 * (1 - ease(t, 1.25, 1.75)), arrow=False)
        return None

    def lift(self) -> float:
        return 46 * ease(self.t, 0.05, 0.4) * (1 - ease(self.t, 2.0, 2.3)) if self.stage == "bow" else 0.0

    def ghosts(self) -> list:
        if self.stage == "blade" and 0.67 < self.t < 0.9:
            k = min(1, (self.t - 0.67) / 0.12)
            return [((self.far - self.start) * (max(0, k - i * 0.13) - k), 0, 0, 210 - i * 45) for i in range(1, 5)]
        return []

    # -------------------------------------------------- boss
    def boss(self) -> dict | None:
        """Boss đang ra sao: tư thế, dx, cao, độ đậm, sáng lên bao nhiêu. None là đã tan biến."""
        if self.foe.kind.sheet:
            return self._beast()
        t, guard, side = self.t, NATIVE.get(self.foe.look.get("weapon", ""), 100), self.way
        low = {**KNEEL, "angle": guard + 20, "legs": "stand", "drop": 4}
        if self.stage == "daze":
            return {"stance": {**low, "lean": -3 + 3 * math.sin(t * 5)}, "dx": 0, "lift": 0, "alpha": 255, "light": 0}
        if self.stage == "fall":
            k = ease(t, 0, 0.45)
            return {"stance": {**KNEEL, "angle": guard + 40, "lean": -4 - 4 * k, "drop": 4 + 5 * k}, "dx": 0, "lift": 0,
                    "alpha": 255 * (1 - ease(t, 0.75, 1.35)), "light": 0}
        burst = t - (2.1 if self.stage == "blade" else 1.77)
        if burst < 0:
            shiver = random.choice((-1, 1)) if self.stage == "blade" and t > 0.85 else 0
            lit = self.stage == "blade" and any(0 <= t - 0.91 - i * 0.09 < 0.05 for i in range(6))
            return {"stance": {**low, "lean": -3 + (3 * math.sin(t * 5) if t < 0.7 else 0)}, "dx": shiver, "lift": 0, "alpha": 255, "light": 70 if lit else 0}
        fade = 255 * (1 - ease(burst, 0.9, 1.6))
        if fade <= 0:
            return None
        k = min(1, burst / 0.55)
        return {"stance": {**KNEEL, "angle": guard + 40, "lean": 8 * (1 - k) - 6 * k}, "dx": side * (30 if self.stage == "bow" else -18) * k,
                "lift": 38 * math.sin(k * math.pi), "alpha": fade, "light": 255 if burst < 0.08 else 140 * ease(burst, 0.9, 1.5)}

    def _beast(self) -> dict | None:
        """Như boss() nhưng cho boss có tấm hình riêng: `frame` thay cho `stance`."""
        t, calm = self.t, {"frame": beasts.sheet(self.foe).dizzy[int(self.t * 3) % len(beasts.sheet(self.foe).dizzy)], "dx": 0, "lift": 0, "alpha": 255, "light": 0}
        if self.stage == "daze":
            return calm
        if self.stage == "fall":
            return {**calm, "frame": beasts.pick(beasts.sheet(self.foe).fall, t / 1.25), "alpha": 255 * (1 - ease(t, 0.9, 1.35))}
        burst = t - (2.1 if self.stage == "blade" else 1.77)
        if burst < 0:
            lit = self.stage == "blade" and any(0 <= t - 0.91 - i * 0.09 < 0.05 for i in range(6))
            shiver = random.choice((-1, 1)) if self.stage == "blade" and t > 0.85 else 0
            return {**calm, "frame": beasts.sheet(self.foe).hurt if shiver else calm["frame"], "dx": shiver, "light": 70 if lit else 0}
        fade = 255 * (1 - ease(burst, 0.9, 1.6))
        return {**calm, "frame": beasts.pick(beasts.sheet(self.foe).fall, burst / 1.5), "alpha": fade, "light": 255 if burst < 0.08 else 120 * ease(burst, 0.9, 1.5)} if fade > 0 else None

    # -------------------------------------------------- khung cảnh
    @property
    def dark(self) -> float:
        if not self.cinema:
            return 0.0
        end = 2.2 if self.stage == "blade" else 2.0
        return 0.72 * ease(self.t, 0, 0.3) * (1 - ease(self.t, end, end + 0.35))

    def lens(self) -> tuple[float, float, float]:
        """(x, y, phóng to mấy lần) của ống kính lúc này."""
        t, x, y = self.t, self.x, self.y
        if self.stage == "blade":
            if t < 0.67:
                k = ease(t, 0, 0.35)
                return self.start + self.way * 34, y - 34, 1 + 0.45 * k
            return x, y - 34, 1 + 0.4 * ease(t, 0.75, 1.0) * (1 - ease(t, 2.1, 2.5))
        if self.stage == "bow":
            k = ease(t, 0.2, 1.1) * (1 - ease(t, 1.25, 1.45))
            return self.start + self.way * 50, y - 60, 1 + 0.35 * k
        return x, y, 1.0

    def flash(self) -> float:
        if self.stage == "blade":
            return max(0.9 * (1 - (self.t - 0.67) / 0.1) if self.t >= 0.67 else 0, 0.95 * (1 - (self.t - 2.1) / 0.16) if self.t >= 2.1 else 0, 0)
        return max(0.0, 0.9 * (1 - (self.t - 1.77) / 0.14)) if self.stage == "bow" and self.t >= 1.77 else 0.0

    def banner(self) -> tuple | None:
        """(tên chiêu, dòng nhỏ, giây kể từ lúc hiện, màu)."""
        if self.stage == "blade":
            return "NHẤT CHIÊU ĐỊNH ĐOẠT", f"Kết liễu {self.foe.kind.name}", self.t - 0.8, (255, 226, 120)
        if self.stage == "bow":
            return "HỎA LONG TIỄN", f"Kết liễu {self.foe.kind.name}", self.t - 0.3, (255, 180, 90)
        return None

    def cheer(self) -> float:
        """Chữ HẠ GỤC! hiện được mấy giây rồi, âm là chưa."""
        return self.t - {"blade": 3.1, "bow": 2.6}.get(self.stage, 99)

    def over(self, brush) -> None:
        t, x, y, w = self.t, self.x, self.y, self.way
        tall = self.foe.tall * (0.72 if self.foe.kind.id in skins.BOSSES else 1)      # đang quỵ gối nên đầu thấp hơn
        if self.stage == "daze" or self.stage == "fall" and t < 0.8 or self.cinema and t < 0.7:
            brush.dizzy(x, y - tall - 12, t)
        if self.stage == "blade":
            self._blade(brush, t, x, y, w)
        elif self.stage == "bow":
            self._bow(brush, t, x, y, w)
        elif self.stage == "fall":
            brush.puff(x, y, (t - 0.4) / 0.4, 18)

    def _blade(self, brush, t, x, y, w) -> None:
        if t < 0.67:                                         # tụ khí
            k = ease(t, 0, 0.25)
            brush.glow(self.start, y - 26, 34 + 26 * k + 3 * math.sin(t * 40), (255, 170, 50), 0.8 * k)
            brush.ring(self.start, y, 14 + (t * 70) % 34, (255, 226, 130), 1)
            brush.gather(self.start, y - 28, t, (255, 236, 160))
        elif t < 0.8:
            brush.speedlines(t, (255, 236, 170), 160, w)
        if 0.7 <= t < 1.05:
            brush.slash((self.start + self.far) / 2, y - 24, 0, 60 + abs(self.far - self.start), 14 * (1 - (t - 0.7) / 0.35), GOLDEN[::2])
        for i, angle in enumerate((25, -32, 72, -8, 48, -62)):
            v = (t - 0.91 - i * 0.09) / 0.75
            if 0 <= v < 1:
                brush.slash(x + math.sin(angle) * 5, y - self.mid, angle, 60 + 90 * min(1, v * 6), 9 * (1 - v) ** 1.5 + (4 if v < 0.1 else 0), GOLDEN[::2])
                brush.sparks(x, y - self.mid, v * 2, i + 3, 5, 34)
        burst = t - 2.1
        if 0 <= burst < 0.7:
            for i in range(2):
                brush.ring(x, y - 4, 12 + 170 * (burst - i * 0.08), (255, 230, 140), 4 * (1 - burst / 0.7) + 1)
            brush.glow(x, y - self.mid, 90 * (1 - burst / 0.7), (255, 190, 80), 1.3)
            brush.sparks(x, y - self.mid, burst / 0.7, 77, 30, 95, size=3)
        self._rise(brush, burst - 0.8, x - w * 18, y)
        if t > 2.9:                                          # lưỡi kiếm lóe sáng
            brush.glow(self.far - w * 15, y - 72, 5 + 9 * max(0, 1 - abs(t - 3.15) / 0.15), (255, 240, 180), 1.3)

    def _rise(self, brush, t, x, y) -> None:
        """Boss tan thành những đốm sáng bay lên."""
        rng = random.Random(4)
        for i in range(34):
            v, px, py = (t - rng.random() * 0.5) / 0.8, x + rng.uniform(-16, 16) * self.mid / 30, y - rng.uniform(0, 60) * self.mid / 30
            if 0 < v < 1:
                size = 2 if v < 0.6 else 1
                brush.box(px + 6 * math.sin(v * 6 + i), py - 40 * v, size, size, (255, 236, 150) if i % 3 else (255, 255, 255))

    def _bow(self, brush, t, x, y, w) -> None:
        hx, high = self.start, self.lift()
        px, py = hx + w * 26, y - 21 - high
        if t < 1.25:                                         # nhảy lên không, khí tụ về mũi tên
            k = ease(t, 0.2, 1.15)
            brush.glow(hx, y - 30 - high, 30 + 34 * k, (255, 140, 40), 0.7 * k)
            brush.gather(px, py, t, (255, 226, 130), 22, 60, 3)
            brush.glow(px + w * 4, py, 6 + 14 * ease(t, 0.35, 1.15), (255, 200, 90), 1.3)
        elif t < 2.0:                                        # mũi tên hóa rồng lửa
            k, body = (t - 1.25) / 0.52, []
            brush.speedlines(t, (255, 190, 90), 120, w)
            for i in range(26):
                q = k - (25 - i) * 0.026
                if q > 0:
                    body.append((px + (x - px + w * 60 * max(0, q - 1)) * q, py + (y - self.mid - py) * min(1, q) + 13 * math.sin(q * 11) * min(1, q * 3) * (1 - 0.5 * q)))
            if body and t < 1.89:
                brush.glow(*body[-1], 40, (255, 120, 30), 1)
                brush.dragon(body)
        burst = t - 1.77
        if 0 <= burst < 0.8:
            k = burst / 0.8
            for color, size in (((216, 60, 30), 62), ((255, 178, 52), 44), ((255, 244, 180), 24)):
                r = size * (0.35 + 0.65 * (1 - (1 - k) ** 3))
                brush.oval(x, y - self.mid + 2, r, r, (*color, int(230 * (1 - k))))
            brush.ring(x, y, 20 + 150 * k, (255, 214, 120), 5 * (1 - k) + 1)
            brush.sparks(x, y - self.mid + 2, k, 9, 34, 100, EMBER, 3)
        if self.foe.kind.id == "trom_ga" and burst > 0:      # gà trong bao xổng ra chạy mất
            for i in range(3):
                v = burst - 0.25 - i * 0.12
                if 0 < v < 2:
                    bird = self.hunt.scene.assets.pet("pet_ga", "left" if w > 0 else "right", int(t * 10 + i) % 2)
                    brush.stamp(bird, x - w * (10 + v * (62 + i * 24)), y + 6 + i * 5 - abs(math.sin(v * 8 + i)) * 9, 255 * min(1, (2 - v) * 2))
        self._rise(brush, burst - 0.8, x + w * 30, y)
