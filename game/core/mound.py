"""Gò Ma Đêm Trăng: một đêm trụ giữa bầy quái. Lớp Night giữ giờ chơi, lượt quái ra, đốm sáng và bùa của đêm đó.

Giờ của đêm chỉ chạy khi client báo đã chơi thêm mấy giây (lệnh mound_step), nên mở cửa sổ là đêm dừng lại; engine không cho
báo nhanh hơn đồng hồ thật. Client chọn chỗ quái hiện ra và chỗ đốm sáng rơi, còn máu, sát thương, đốm nào đáng mấy điểm do đây giữ.

Ở trận chung (dungeons.Haunt) thì có một Night cho cả trận lo giờ, quái, đốm sáng; mỗi người thêm một Night nữa chỉ để giữ bùa,
điểm và giờ của riêng họ.
"""
from __future__ import annotations

import random

from . import data

SLACK = 0.6                                   # client được báo dư so với đồng hồ thật bao nhiêu giây


class Night:
    def __init__(self, mode: str, now: float, rng: random.Random):
        self.mode, self.rng = mode, rng
        self.time, self.asked = 0.0, now      # đã trụ mấy giây, lúc client báo gần nhất
        self.credit = 0.0                     # tích đủ 1 thì thả một con quái
        self.spare = SLACK                    # giờ thật chưa dùng tới, để chống báo nhanh hơn đồng hồ
        self.kills, self.bosses = 0, 0        # đã hạ mấy con, đã thả mấy boss
        self.level, self.points = 0, 0        # đã chọn mấy lá bùa, điểm đang có của thanh đốm sáng
        self.orbs: dict[int, int] = {}        # đốm sáng còn nằm dưới đất -> đáng mấy điểm
        self.count = 0
        self.charms: dict[str, int] = {}      # bùa -> bậc
        self.offer: list[str] = []            # ba lá đang chờ chọn
        self.rests: dict[str, float] = {}     # bùa tự đánh -> giờ của đêm lúc dùng lại được
        self.stolen = 0.0                     # máu đã hút trong giây này
        self.won = False
        self.foes = [{"kind": data.MOUND_WAVES[0][1][0], "hp": 0, "back": 0.0, "rank": 0} for _ in range(data.MOUND_CROWD)]
        self.foes.append({"kind": data.MOUND_BOSS, "hp": 0, "back": 0.0, "rank": 0})

    # -------------------------------------------------- bùa
    def worth(self, charm: str) -> float:
        """Sức của lá bùa ở bậc đang có, 0 là chưa có."""
        rank = self.charms.get(charm, 0)
        return data.CHARMS[charm].worth[rank - 1] if rank else 0

    @property
    def need(self) -> int:
        """Bao nhiêu điểm thì đầy thanh."""
        first, more = data.MOUND_NEED
        return first + more * self.level

    def collect(self, orbs) -> None:
        """Nhặt đốm sáng. Đốm nào không có thật thì bỏ qua."""
        self.points += sum(self.orbs.pop(orb, 0) for orb in orbs)

    def raise_level(self) -> bool:
        """Thanh đầy thì bày ba lá bùa. Trả về True nếu mọi lá đã tối đa, lúc đó engine hồi máu thay."""
        if self.offer or self.points < self.need:
            return False
        self.points -= self.need
        self.level += 1
        left = [key for key, charm in data.CHARMS.items() if self.charms.get(key, 0) < len(charm.worth)]
        self.offer = self.rng.sample(left, min(3, len(left)))
        return not left

    def choose(self, charm) -> bool:
        if charm not in self.offer:
            return False
        self.charms[charm] = self.charms.get(charm, 0) + 1
        self.offer = []
        return True

    def ready(self, charm: str) -> bool:
        """Lá bùa tự đánh này đã tới nhịp chưa; tới rồi thì tính nhịp mới luôn."""
        rest = data.CHARMS[charm].rest
        if not rest or not self.charms.get(charm) or self.rests.get(charm, 0.0) - self.time > data.MOUND_STEP + 0.1:
            return False
        self.rests[charm] = max(self.time, self.rests.get(charm, 0.0)) + rest
        return True

    # -------------------------------------------------- quái
    @property
    def minute(self) -> int:
        return int(self.time // 60)

    def drop(self, foe: dict) -> int:
        """Quái gục để lại một đốm sáng, trả về mã của nó; nằm đầy đất rồi thì dồn vào đốm cũ và trả về 0."""
        self.kills += 1
        if len(self.orbs) >= data.MOUND_ORBS:
            self.orbs[next(reversed(self.orbs))] += 1
            return 0
        self.count += 1
        self.orbs[self.count] = 1
        return self.count

    def fell_boss(self) -> None:
        """Boss gục: cả bầy tan theo, thưởng luôn một vốc điểm."""
        self.kills += 1
        self.points += data.MOUND_BOSS_POINTS
        for foe in self.foes:
            foe["hp"] = 0

    def advance(self, seconds: float, now: float) -> list[tuple]:
        """Đêm trôi thêm `seconds`. Trả về những con vừa ra: (ô, mã quái, bậc, máu, bùa của boss)."""
        self.spare = min(3.0, self.spare + max(0.0, now - self.asked))
        self.asked = now
        seconds = max(0.0, min(seconds, self.spare, 1.0))
        self.spare -= seconds
        return self.pass_by(seconds)

    def pass_time(self, seconds: float) -> None:
        if int(self.time) != int(self.time + seconds):
            self.stolen = 0.0
        self.time += seconds

    def pass_by(self, seconds: float) -> list[tuple]:
        """Như `advance` nhưng tin luôn số giây: trận chung tự giữ đồng hồ."""
        self.pass_time(seconds)
        came, boss = [], self.foes[-1]
        if boss["hp"] <= 0 and self.time >= (self.bosses + 1) * data.MOUND_BOSS_EVERY:
            self.bosses = int(self.time // data.MOUND_BOSS_EVERY)
            came.append(self._place(len(self.foes) - 1, data.MOUND_BOSS))
        start, more, top = data.MOUND_PACE
        self.credit = min(4.0, self.credit + seconds * min(top, start + more * self.time / 60) * (0.5 if boss["hp"] > 0 else 1))
        first, grow = data.MOUND_ALIVE
        room = min(data.MOUND_CROWD, int(first + grow * self.time / 60)) - sum(foe["hp"] > 0 for foe in self.foes[:-1])
        kinds = next(kinds for minute, kinds in reversed(data.MOUND_WAVES) if self.minute >= minute)
        for index, foe in enumerate(self.foes[:-1]):
            if self.credit < 1 or room <= 0:
                break
            if foe["hp"] <= 0:
                self.credit -= 1
                room -= 1
                came.append(self._place(index, self.rng.choice(kinds)))
        return came

    def _place(self, index: int, kind: str) -> tuple:
        foe = self.foes[index]
        bless = data.draw_bless(self.rng) if kind == data.MOUND_BOSS else ""
        foe.update(kind=kind, rank=self.minute, bless=bless, hp=data.blessed(data.mound_foe(kind, self.minute, self.mode), bless).hp)
        return index, kind, self.minute, foe["hp"], bless

    def status(self) -> dict:
        """Những gì client cần để vẽ thanh trên cùng."""
        return {"time": self.time, "kills": self.kills, "points": self.points, "need": self.need, "level": self.level, "offer": list(self.offer),
                "charms": dict(self.charms), "won": self.won}
