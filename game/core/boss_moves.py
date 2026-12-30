"""Võ công của boss trong trận chung: ở đâu là vùng đỏ, lúc nào thì trúng. Hình vẽ nằm ở client/boss_arts.py và client/heights.py, số liệu phải khớp.

Mỗi chiêu tự chạy bằng `update`, trúng ai thì gọi `strike`. `red` cho biết một chỗ có sắp trúng đòn không, để bạn máy tránh như người thật nhìn vùng đỏ.
"""
from __future__ import annotations

import math

from . import beast

SEEN = 0.35                                   # bao lâu thì người chơi nhận ra vùng đỏ và bắt đầu chạy


class BossMove:
    art, long = "", 2.2
    locks = 0.0                                # vùng đỏ còn bám theo người bị nhắm tới giây nào
    guarding = False                           # đang đỡ hết tên

    def __init__(self, foe, who):
        self.foe, self.room, self.who = foe, foe.room, who
        self.t, self.x, self.y = 0.0, foe.x, foe.y
        self.mark, self.hit = (who.x, who.y), set()
        dx, dy = who.x - foe.x, who.y - foe.y
        length = math.hypot(dx, dy) or 1.0
        self.aim = (dx / length, dy / length)
        foe.way = "right" if dx > 0 else "left"
        self.begin()

    def begin(self) -> None:
        pass

    def update(self, dt: float) -> None:
        before, self.t = self.t, self.t + dt
        victims = self.room.victims()
        if self.t < self.locks and self.who in victims:
            self.mark = (self.who.x, self.who.y)
        self.run(before, victims)

    def run(self, before: float, victims: list) -> None:
        """Lớp con xét ai trúng đòn trong nhịp vừa rồi, từ giây `before` tới giây `self.t`."""

    def passed(self, when: float, before: float) -> bool:
        return before <= when < self.t

    def strike(self, who) -> None:
        """Mỗi chiêu chỉ trúng mỗi người một lần."""
        if who not in self.hit and who.hit(self.foe, self.art):
            self.hit.add(who)

    def place(self, x: float, y: float) -> tuple[float, float]:
        """(đi theo hướng đánh bao xa, lệch bao nhiêu)."""
        dx, dy = x - self.x, y - self.y
        return dx * self.aim[0] + dy * self.aim[1], abs(dx * self.aim[1] - dy * self.aim[0])

    def red(self, x: float, y: float) -> bool:
        return False

    def shelter(self, x: float, y: float) -> tuple | None:
        """Đang đứng trong vùng đỏ thì chỗ gần nhất thoát ra được; người thật cũng mất một lúc mới kịp nhìn thấy."""
        if self.t < SEEN or not self.red(x, y):
            return None
        spots = ((x + math.cos(turn * math.tau / 16) * far, y + math.sin(turn * math.tau / 16) * far) for far in (24, 42, 64, 90, 120) for turn in range(16))
        return next((spot for spot in spots if not self.red(*spot) and not self.room.field.blocked(*spot)), None)

    def view(self) -> dict:
        return {"t": round(self.t, 3), "x": self.x, "y": self.y, "aim": list(self.aim), "mark": list(self.mark)}


def oval(center, wide: float, tall: float, x: float, y: float) -> bool:
    return ((x - center[0]) / wide) ** 2 + ((y - center[1]) / tall) ** 2 <= 1


class Flock(BossMove):
    """Vạn Kê Xuất Chuồng của Trộm Gà: cả bầy gà chạy tràn qua một dải."""
    art, long, SPEED, FAR, HALF, WAIT = "flock", 2.3, 300, 300, 24, 0.8

    def run(self, before, victims) -> None:
        front = (self.t - self.WAIT) * self.SPEED + 18
        for who in victims if self.t > self.WAIT else ():
            far, off = self.place(who.x, who.y)
            if off < self.HALF + 5 and front - 170 < far < min(front, self.FAR):
                self.strike(who)

    def red(self, x, y) -> bool:
        far, off = self.place(x, y)
        return -10 < far < self.FAR and off < self.HALF + 5


class Twister(BossMove):
    """Quét Lá Cuồng Phong của Chú Tiểu: một lốc lá chạy thẳng tới."""
    art, long, FAR = "twister", 2.3, 280

    def run(self, before, victims) -> None:
        eye = 18 + self.FAR * (self.t - 0.75) / 1.1
        for who in victims if self.t > 0.75 and eye < self.FAR + 18 else ():
            far, off = self.place(who.x, who.y)
            if math.hypot(far - eye, off * 1.2) < 24:
                self.strike(who)

    def red(self, x, y) -> bool:
        far, off = self.place(x, y)
        return -10 < far < self.FAR + 18 and off < 24


class FireDragon(BossMove):
    """Hỏa Long Đăng của Bà Lão Thắp Đèn: rồng lửa uốn lượn, để lại năm vệt lửa trên sàn."""
    art, long, FAR, SPEED = "fire_dragon", 2.3, 300, 400

    def path(self, far: float) -> tuple[float, float]:
        wave = 18 * math.sin(far * 0.036) * min(1, far / 60)
        return self.x + self.aim[0] * far - self.aim[1] * wave, self.y + self.aim[1] * far + self.aim[0] * wave

    def run(self, before, victims) -> None:
        for i in range(5):
            if self.passed(0.95 + i * 0.11, before):
                self.room.light(*self.path(60 + i * 46), self.foe, 1.6)
        far = (self.t - 0.86) * self.SPEED
        if 0 < far < self.FAR + 30:
            x, y = self.path(min(far, self.FAR))
            for who in victims:
                if math.hypot(who.x - x, (who.y - y) * 1.2) < 25:
                    self.strike(who)

    def red(self, x, y) -> bool:
        far = max(0.0, min(self.FAR, self.place(x, y)[0]))
        spot = self.path(far)
        return math.hypot(x - spot[0], (y - spot[1]) * 1.2) < 27


class Word(BossMove):
    """Nhất Tự Thiên Kim của Đồ Nho: thả một chữ khổng lồ xuống đầu."""
    art, long, locks, DROP, WIDE, TALL = "word", 2.2, 0.7, 1.2, 58, 27

    def run(self, before, victims) -> None:
        for who in victims if self.passed(self.DROP, before) else ():
            if oval(self.mark, self.WIDE, self.TALL, who.x, who.y):
                self.strike(who)

    def red(self, x, y) -> bool:
        return self.t < self.DROP and oval(self.mark, self.WIDE, self.TALL, x, y)


class Bell(BossMove):
    """Kim Chung Tráo của Đồng Nhân: chuông vàng đỡ hết tên rồi nổ sóng chấn động lan rộng."""
    art, long, BURST, SPEED, FAR = "bell", 2.5, 1.5, 230, 165

    @property
    def guarding(self) -> bool:
        return 0.2 < self.t < self.BURST

    def run(self, before, victims) -> None:
        size = 20 + (self.t - self.BURST) * self.SPEED
        for who in victims if self.t > self.BURST and size < self.FAR else ():
            if size - 26 < math.hypot(who.x - self.x, (who.y - self.y) * 1.6) < size + 4:
                self.strike(who)

    def red(self, x, y) -> bool:
        return self.t < self.BURST + 0.6 and math.hypot(x - self.x, (y - self.y) * 1.6) < self.FAR + 4


class Pages(BossMove):
    """Lôi Đình Giáng Thế của Các Chủ, lúc cuồng nộ là Huyết Băng Địa Ngục: bốn nhịp dồn vào một chỗ."""
    art, long, locks, HIT, WIDE, TALL = "pages", 2.4, 0.75, 1.3, 52, 24

    def run(self, before, victims) -> None:
        if any(self.passed(self.HIT + i * 0.16, before) for i in range(4)):
            for who in victims:
                if oval(self.mark, self.WIDE, self.TALL, who.x, who.y):
                    self.strike(who)

    def red(self, x, y) -> bool:
        return self.t < self.HIT + 0.5 and oval(self.mark, self.WIDE, self.TALL, x, y)


class Petals(BossMove):
    """Mưa Hoa Đào của Bà Chúa Đào: ba dải cánh hoa quét ngang cả sân, đứng giữa hai dải là né được."""
    art, long, locks, WAIT, SPEED, HALF, GAP, THICK = "petals", 2.9, 0.5, 1.15, 520, 15, 56, 45

    @property
    def side(self) -> int:
        return 1 if self.aim[0] >= 0 else -1

    def front(self) -> float:
        """Đầu dải hoa đã quét tới đâu."""
        left, _top, wide, _high = self.room.field.walk
        return (left if self.side > 0 else left + wide) + self.side * (self.t - self.WAIT) * self.SPEED

    def lane(self, y: float) -> bool:
        return any(abs(y - self.mark[1] - i * self.GAP) < self.HALF + 5 for i in (-1, 0, 1))

    def run(self, before, victims) -> None:
        for who in victims if self.t > self.WAIT else ():
            if self.lane(who.y) and abs(who.x - self.front()) < self.THICK:
                self.strike(who)

    def red(self, x, y) -> bool:
        return self.lane(y) and (self.t < self.WAIT or (self.front() - x) * self.side < self.THICK)


class Shades(BossMove):
    """Vạn Ảnh Phân Thân của Bóng Trong Gương: ba bóng lần lượt lao xuyên qua một chỗ từ ba phía."""
    art, long, locks, WAIT, STEP, SPEED, FAR, PAST, HALF = "shades", 3.2, 0.7, 1.15, 0.4, 620, 190, 70, 15

    def lanes(self) -> list[tuple]:
        """Ba hướng lao: hướng của boss và hai hướng lệch một phần ba vòng."""
        turn = math.atan2(self.aim[1], self.aim[0])
        return [(math.cos(turn + i * math.tau / 3), math.sin(turn + i * math.tau / 3)) for i in range(3)]

    def far(self, i: int) -> float:
        """Bóng thứ `i` đang ở đâu trên đường lao, 0 là đúng chỗ bị nhắm."""
        return (self.t - self.WAIT - i * self.STEP) * self.SPEED - self.FAR

    def run(self, before, victims) -> None:
        for i, (ux, uy) in enumerate(self.lanes()):
            far = self.far(i)
            if -self.FAR < far < self.PAST:
                for who in victims:
                    dx, dy = who.x - self.mark[0], who.y - self.mark[1]
                    if abs(dx * uy - dy * ux) < self.HALF + 5 and abs(dx * ux + dy * uy - far) < 20:
                        self.strike(who)

    def red(self, x, y) -> bool:
        dx, dy = x - self.mark[0], y - self.mark[1]
        return any(self.far(i) < self.PAST and -self.FAR - 8 < dx * ux + dy * uy < self.PAST + 8 and abs(dx * uy - dy * ux) < self.HALF + 5 for i, (ux, uy) in enumerate(self.lanes()))


class IceQuake(BossMove):
    """Băng Sơn Địa Chấn của Chằn Tinh: bổ chùy xuống đất, ba hàng băng nhọn trồi dần ra xa. Đứng giữa hai hàng hoặc ra sau lưng boss là yên."""
    art, long, HIT, STEP, GAP, START, COUNT, SIZE = "ice_quake", 2.5, 1.0, 0.1, 43, 44, 6, 25      # nổ lúc nào, cách nhau mấy giây, mấy pixel, từ đâu, mấy cụm

    @property
    def rows(self) -> list[tuple]:
        """Hướng của ba hàng băng."""
        turns = [(math.cos(turn), math.sin(turn)) for turn in (0.0, -0.55, 0.55)]
        return [(self.aim[0] * c - self.aim[1] * s, self.aim[0] * s + self.aim[1] * c) for c, s in turns]

    def spots(self) -> list[tuple]:
        """(x, y, đã nổ được mấy giây) của từng cụm băng."""
        return [(self.x + ux * (self.START + i * self.GAP), self.y + uy * (self.START + i * self.GAP), self.t - self.HIT - i * self.STEP) for ux, uy in self.rows for i in range(self.COUNT)]

    def run(self, before, victims) -> None:
        if self.passed(self.HIT, before):
            area = beast.front(self.foe)
            for who in victims:
                if beast.inside(area, who.x, who.y):
                    self.strike(who)
        for x, y, t in self.spots() if self.t >= self.HIT else ():
            for who in victims if 0 <= t < 0.14 else ():
                if math.hypot(who.x - x, (who.y - y) * 1.4) < self.SIZE:
                    self.strike(who)

    def red(self, x, y) -> bool:
        return self.t < self.HIT and beast.inside(beast.front(self.foe), x, y) or any(
            t < 0.14 and math.hypot(x - sx, (y - sy) * 1.4) < self.SIZE + 5 for sx, sy, t in self.spots())


class StarFall(BossMove):
    """Thiên Tinh Loạn Vũ của Miêu Tinh: ba đợt sao rơi, mỗi đợt một ngôi ngay chỗ người bị nhắm và sáu ngôi vây quanh. Bước vào khe giữa các vòng là yên."""
    art, long, HITS, LOOK, REACH, OVAL = "star_fall", 3.4, (1.0, 1.8, 2.6), 0.8, 74, (25, 15)      # rơi lúc nào, khoanh đỏ trước mấy giây, vây cách bao xa, nửa bề ngang và sâu

    def begin(self) -> None:
        self.waves: list[tuple] = []          # (lúc rơi, những chỗ rơi)

    def run(self, before, victims) -> None:
        for hit in self.HITS[len(self.waves):]:
            if self.t >= hit - self.LOOK and victims:
                who = self.who if self.who in victims else self.room.rng.choice(victims)
                turn = self.room.rng.uniform(0, math.tau)
                ring = [(who.x + math.cos(turn + i * math.tau / 6) * self.REACH, who.y + math.sin(turn + i * math.tau / 6) * self.REACH * 0.66) for i in range(6)]
                self.waves.append((hit, [spot for spot in ((who.x, who.y), *ring) if not self.room.field.blocked(*spot)]))
        for hit, spots in self.waves:
            for who in victims if 0 <= self.t - hit < 0.1 else ():
                if any(oval(spot, *self.OVAL, who.x, who.y) for spot in spots):
                    self.strike(who)

    def red(self, x, y) -> bool:
        return any(self.t < hit + 0.1 and any(oval(spot, self.OVAL[0] + 4, self.OVAL[1] + 4, x, y) for spot in spots) for hit, spots in self.waves)

    def view(self) -> dict:
        return {**super().view(), "spots": [[hit, [[round(x, 1), round(y, 1)] for x, y in spots]] for hit, spots in self.waves]}


class Toll(BossMove):
    """Chuông Vọng Tam Thanh của Ông Từ: ba hồi chuông, mỗi hồi một vòng sáng ở chỗ khác. Sóng âm quét khắp phòng, chỉ trong vòng là yên."""
    art, long, WAVES, LOOK, HOLD, WIDE, TALL, GAP = "toll", 4.8, (1.8, 3.0, 4.2), 1.8, 0.4, 50, 28, 95

    def begin(self) -> None:
        self.spots, (x, y) = [], self.mark
        for _ in self.WAVES:
            x, y = self.room.rule.spot(x, y, self.GAP, 60)
            self.spots.append((x, y))

    def run(self, before, victims) -> None:
        for when, spot in zip(self.WAVES, self.spots):
            if before < when <= self.t:
                self.hit = set()
            if when <= self.t < when + self.HOLD:
                for who in list(self.room.players.values()):      # chuông chỉ nhằm vào người
                    if not oval(spot, self.WIDE, self.TALL, who.x, who.y):
                        self.strike(who)

    def shelter(self, x, y):
        return next((spot for when, spot in zip(self.WAVES, self.spots) if when - self.LOOK + SEEN < self.t < when + self.HOLD), None)

    def view(self) -> dict:
        return {**super().view(), "spots": [[round(x, 1), round(y, 1)] for x, y in self.spots]}


ARTS = {art.art: art for art in (Flock, Twister, FireDragon, Word, Bell, Pages, Petals, Shades, IceQuake, StarFall, Toll)}