"""Luật riêng của từng phòng trên Đỉnh Các (từ tầng 6), do trận chung chạy: đào chín rơi, gương phân thân, chuông ngân.

Quái nhỏ của tầng cho người chơi làm quen với luật trước, boss mới dùng thật. Mỗi luật gắn với một `arena.Room`:
    update    mỗi nhịp của trận
    guide     lái hẳn một con quái, thay cho cách nghĩ thường (đàn chuột chữ)
    steer     lái một con quái đi việc riêng (khỉ nhặt đào); trả về True thì nhịp này nó không đánh ai
    join      có người vừa vào trận
    fair      bạn máy và thú cưng có được tự đánh con này không
    struck    con quái vừa trúng đòn; `fell`: vừa gục
    shelter   chỗ nên chạy tới lúc này, để bạn máy chơi được như người nhìn thấy cảnh trên màn hình
    view      gửi về máy của người chơi `who`; hình vẽ nằm ở client/floor_rules.py
"""
from __future__ import annotations

import math

from . import data
from .boss_moves import oval

# ---- tầng 6
TREES = ((150, 176), (372, 152), (590, 296))      # gốc ba cây đào
PEACH_EVERY, PEACH_FALL, PEACH_LIE, PEACH_MOST = 8.0, 0.8, 12.0, 3      # mấy giây rụng một quả, rơi bao lâu, nằm bao lâu thì hỏng, trên sân nhiều nhất mấy quả
PEACH_NEAR, PEACH_MEND, PEACH_BOSS = 18, 0.12, 0.04      # chạm cách bao xa, người hồi mấy phần máu, boss hồi mấy phần
MONKEY, MONKEY_SEES, MONKEY_RUNS = "khi", 240, 4.0       # khỉ thấy đào cách bao xa, tha chạy bao lâu thì ăn mất
BOSS_WANTS, BOSS_SEES = 0.6, 260          # boss thèm quả này với xác suất bao nhiêu, thấy cách bao xa
# ---- tầng 7
GHOST = "hon_guong"                       # quái nhỏ cũng biết phân thân, một lần khi còn nửa máu
SPLITS, SPLIT_SECONDS, SPLIT_REST, SPLIT_REACH = (0.75, 0.5, 0.25), 12.0, 0.8, 78      # boss còn mấy phần máu thì tách, bóng giả ở lại bao lâu, đứng yên lúc đầu, cách nhau bao xa
# ---- tầng 8
BEAT = {"de": 1.5, "thuong": 1.3, "kho": 1.15}      # hai tiếng chuông cách nhau mấy giây
BELL_FIRST, BELL_REST, BELL_FAST = 6.0, (10.0, 6.5), 0.8      # tiếng đầu tiên, nghỉ giữa hai hồi (quái nhỏ, boss), boss còn nửa máu thì nhịp còn mấy phần
WAVE = 0.6                                # sóng âm quét qua phòng bao lâu; lăn một cái không đủ để né
LIGHT = (46, 24)                          # vòng sáng: nửa bề ngang, nửa bề sâu
SAFE = (LIGHT[0] + 4, LIGHT[1] + 4)       # đứng lấn mép một chút vẫn tính


class Rule:
    def __init__(self, room):
        self.room = room

    @property
    def boss(self):
        return self.room.foes[-1]

    @property
    def fighting(self) -> bool:
        return not self.room.open and any(foe.alive and foe.awake for foe in self.room.foes)

    def update(self, dt: float) -> None:
        pass

    def join(self, player) -> None:
        pass

    def guide(self, foe, dt: float) -> bool:
        return False

    def fair(self, foe) -> bool:
        return True

    def steer(self, foe, speed: float, dt: float) -> bool:
        return False

    def struck(self, foe) -> None:
        pass

    def fell(self, foe) -> None:
        pass

    def fake(self, foe) -> bool:
        """Bóng giả trong gương."""
        return False

    def masked(self, foe) -> bool:
        """Con này đang trà trộn giữa các bóng giả: chỉ đánh những đòn bóng giả cũng đánh được."""
        return False

    def shatter(self, player, foe) -> None:
        """Người chơi đánh nhầm bóng giả."""

    def shelter(self, who) -> tuple | None:
        return None

    def tell(self, what: str, **more) -> None:
        self.room.tell({"kind": "rule", "what": what, **more})

    def view(self, who=None) -> dict:
        return {}

    def spot(self, x: float, y: float, reach: float, low: float = 0.0) -> tuple:
        """Một chỗ trống ngẫu nhiên cách (x, y) từ `low` tới `reach`."""
        rng, field = self.room.rng, self.room.field
        for _ in range(60):
            turn, far = rng.uniform(0, math.tau), rng.uniform(low, reach)
            goal = x + math.cos(turn) * far, y + math.sin(turn) * far * 0.7
            if not field.blocked(*goal) and not field.blocked(goal[0] - 14, goal[1]) and not field.blocked(goal[0] + 14, goal[1]):
                return goal
        return tuple(field.homes[-1])


class Peaches(Rule):
    """Vườn Đào Tiên: đào chín rụng xuống sân. Người chạm trước thì hồi máu, khỉ thì tha chạy (đánh trúng nó là rơi lại), boss ăn được cũng hồi máu."""

    def __init__(self, room):
        super().__init__(room)
        self.wait, self.count, self.peaches = 3.0, 0, []

    def update(self, dt: float) -> None:
        room = self.room
        if room.open:
            self.peaches = []
            return
        for peach in list(self.peaches):
            thief = peach["thief"]
            if thief is not None:
                foe = room.foes[thief]
                peach["held"] += dt
                if not foe.alive:
                    self._drop(peach, foe)
                elif peach["held"] > MONKEY_RUNS:
                    foe.body["hp"] = foe.kind.hp
                    self._gone(peach, foe=thief)
                continue
            peach["age"] += dt
            peach["rest"] = max(0.0, peach["rest"] - dt)
            if peach["age"] >= PEACH_FALL:
                self._touch(peach)
        self.peaches = [peach for peach in self.peaches if peach["age"] < PEACH_FALL + PEACH_LIE]
        if self.fighting:
            self.wait -= dt
            if self.wait <= 0 and len(self.peaches) < PEACH_MOST:
                self.wait = PEACH_EVERY
                self.count += 1
                x, y = self.spot(*room.rng.choice(TREES), 74, 30)
                self.peaches.append({"id": self.count, "x": x, "y": y, "age": 0.0, "thief": None, "held": 0.0, "rest": 0.0, "wanted": room.rng.random() < BOSS_WANTS})

    def _touch(self, peach: dict) -> None:
        room, x, y = self.room, peach["x"], peach["y"]
        for who in room.players.values():
            if who.shield <= 0 and math.hypot(who.x - x, who.y - y) < PEACH_NEAR:
                self._gone(peach, who=who.id, gain=who.engine.mend(PEACH_MEND))
                return
        boss = self.boss
        if boss.alive and not boss.art and boss.gap(x, y) < boss.size + 8:
            gain = min(boss.kind.hp - boss.body["hp"], round(boss.kind.hp * PEACH_BOSS))
            boss.body["hp"] += gain
            self._gone(peach, foe=boss.index, gain=gain)
            return
        for foe in room.foes:
            if foe.alive and foe.kind.id == MONKEY and not peach["rest"] and foe.state in ("roam", "chase") and foe.gap(x, y) < foe.size + 6 and not self._held(foe):
                peach["thief"], peach["held"] = foe.index, 0.0
                foe.goal = max(room.field.homes[:-1], key=lambda home: min(math.dist(home, (who.x, who.y)) for who in room.players.values()))      # chạy tới chỗ xa mọi người nhất
                self.tell("steal", foe=foe.index)
                return

    def _gone(self, peach: dict, who: int = 0, foe: int = -1, gain: int = 0) -> None:
        self.peaches.remove(peach)
        self.tell("eat", who=who, foe=foe, gain=gain, x=round(peach["x"], 1), y=round(peach["y"], 1))

    def _held(self, foe) -> dict | None:
        return next((peach for peach in self.peaches if peach["thief"] == foe.index), None)

    def _drop(self, peach: dict, foe) -> None:
        peach.update(x=foe.x, y=foe.y, thief=None, age=PEACH_FALL, rest=1.5)

    def struck(self, foe) -> None:
        if peach := self._held(foe):
            self._drop(peach, foe)

    def steer(self, foe, speed: float, dt: float) -> bool:
        if foe.kind.id == MONKEY and self._held(foe):
            foe.step(foe.goal, speed * 1.5, dt)
            return True
        lying = [peach for peach in self.peaches if peach["thief"] is None and peach["age"] >= PEACH_FALL and not peach["rest"]]
        if foe.kind.id == MONKEY:
            near = [peach for peach in lying if foe.gap(peach["x"], peach["y"]) < MONKEY_SEES and self._first(peach) is foe]
        elif foe.kind.boss:
            near = [peach for peach in lying if peach["wanted"] and foe.gap(peach["x"], peach["y"]) < BOSS_SEES]
        else:
            return False
        if not near:
            return False
        peach = min(near, key=lambda entry: foe.gap(entry["x"], entry["y"]))
        foe.step((peach["x"], peach["y"]), speed * 1.2, dt)
        return True

    def _first(self, peach: dict):
        """Con khỉ ở gần quả này nhất; mỗi quả chỉ một con chạy tới."""
        monkeys = [foe for foe in self.room.foes if foe.alive and foe.kind.id == MONKEY and not self._held(foe)]
        return min(monkeys, key=lambda foe: foe.gap(peach["x"], peach["y"]), default=None)

    def shelter(self, who):
        if who.hunt["hp"] > data.max_hp(who.engine.state.level) * 0.7:
            return None
        lying = [(peach["x"], peach["y"]) for peach in self.peaches if peach["thief"] is None and peach["age"] > PEACH_FALL * 0.5]
        return min(lying, key=lambda spot: math.dist(spot, (who.x, who.y)), default=None)

    def view(self, who=None) -> dict:
        return {"peaches": [{"id": peach["id"], "x": round(peach["x"], 1), "y": round(peach["y"], 1), "age": round(peach["age"], 2), "thief": -1 if peach["thief"] is None else peach["thief"]}
                            for peach in self.peaches]}


class Mirrors(Rule):
    """Phòng Gương: boss mặc đồ của người đánh đau nhất, xuống tới mỗi mốc máu thì tách làm ba. Chỉ con thật có bóng đổ; đánh nhầm bóng giả thì gương vỡ vào người."""

    def __init__(self, room):
        super().__init__(room)
        self.left, self.real, self.done, self.shards, self.look = 0.0, None, set(), [], {}

    @property
    def fakes(self) -> list:
        return self.room.foes[len(data.TOWER[self.room.floor - 1].mobs):-1]

    def fake(self, foe) -> bool:
        return foe in self.fakes

    def masked(self, foe) -> bool:
        return self.real is not None and (foe is self.real or self.fake(foe))

    def update(self, dt: float) -> None:
        room = self.room
        for shard in [shard for shard in self.shards if shard[0] <= room.time]:      # tung võ công trúng gương thì mảnh gương văng tới khi chiêu vừa dứt
            self.shards.remove(shard)
            if not shard[1].gone and self.last.alive:
                shard[1].hit(self.last, "glass")
        if self.boss.alive and not self.look:
            self._dress()
        if self.real is None:
            self._look_for_one()
            return
        self.left -= dt
        for foe in self.fakes:
            if foe.alive:
                foe.body["hp"] = self.real.body["hp"]
        if self.left <= 0 or not self.real.alive or not any(foe.alive for foe in self.fakes):
            self._merge()

    def _dress(self) -> None:
        """Boss soi gương người đã đánh nhiều nhất từ đầu tầng tới giờ."""
        people = list(self.room.players.values())
        if people:
            who = max(people, key=lambda one: sum(foe.credit.get(one.id, 0) for foe in self.room.foes))
            self.look = {slot: item for slot, item in who.engine.state.equipped.items() if slot != "pet"}

    def _look_for_one(self) -> None:
        for foe in self.room.foes:
            if not foe.alive or foe.art or foe.state not in ("chase", "rest"):
                continue
            part = foe.body["hp"] / foe.kind.hp
            marks = {(foe.index, mark) for mark in (SPLITS if foe is self.boss else (0.5,) if foe.kind.id == GHOST else ()) if part <= mark} - self.done
            if marks:
                self.done |= marks
                self._split(foe)
                return

    def _split(self, foe) -> None:
        room, rng = self.room, self.room.rng
        self.real, self.last, self.left = foe, foe, SPLIT_SECONDS
        if foe is self.boss:
            self._dress()
        trio, turn, x, y = [foe, *self.fakes], rng.uniform(0, math.tau), foe.x, foe.y
        rng.shuffle(trio)
        for i, one in enumerate(trio):
            if one is not foe:
                one.kind, one.credit = foe.kind, {}
                one.body.update(kind=foe.body["kind"], hp=foe.body["hp"], bless=foe.body["bless"])
                one.place()
            goal = x + math.cos(turn + i * math.tau / 3) * SPLIT_REACH, y + math.sin(turn + i * math.tau / 3) * SPLIT_REACH * 0.6
            one.x, one.y = goal if not room.field.blocked(*goal) else self.spot(x, y, 100, 30)
            one.state, one.timer, one.hate, one.burns, one.chill, one.push, one.lure = "rest", SPLIT_REST, {}, [], 0.0, [0.0, 0.0], 0.0
            one.way, one.skill_rest = "left", 2.0
        for who in room.players.values():                 # quên con đang ngắm, phải tự nhìn lại từ đầu
            who.target = who.prey = None
        self.tell("split", foes=[one.index for one in trio])

    def _merge(self) -> None:
        gone = [foe for foe in self.fakes if foe.alive]
        for foe in self.fakes:
            foe.body["hp"] = 0
        self.real = None
        if gone:
            self.tell("merge", foes=[foe.index for foe in gone])

    def fell(self, foe) -> None:
        if foe is self.real:
            self._merge()

    def shatter(self, player, foe) -> None:
        foe.body["hp"], foe.burns = 0, []
        self.shards.append((max(self.room.time, player.art_until) + 0.05, player))
        self.tell("glass", foe=foe.index, who=player.id)

    def view(self, who=None) -> dict:
        return {"fakes": [foe.index for foe in self.fakes if foe.alive], "mask": self.real.kind.id if self.real else "", "look": self.look}


class Chimes(Rule):
    """Lầu Chuông: chuông ngân ba tiếng. Tiếng một hiện vòng sáng, tiếng ba nổ sóng âm khắp phòng, chỉ trong vòng sáng là yên."""

    def __init__(self, room):
        super().__init__(room)
        self.rest, self.t, self.beat, self.spot_at, self.hit = BELL_FIRST, -1.0, BEAT[room.mode], None, set()

    def update(self, dt: float) -> None:
        room = self.room
        if room.open or any(foe.alive and foe.art for foe in room.foes):      # boss đang tung võ công chuông thì hồi chuông thường nhường chỗ
            self.t, self.spot_at, self.rest = -1.0, None, max(self.rest, 2.5)
            return
        if self.t < 0:
            if self.fighting:
                self.rest -= dt
                if self.rest <= 0:
                    self._begin()
            return
        before, self.t = self.t, self.t + dt
        for ring in (1, 2):
            if before < ring * self.beat <= self.t:
                self.tell("ring", ring=ring + 1)
        since = self.t - self.beat * 2
        if since >= WAVE:
            self.t, self.spot_at, self.rest = -1.0, None, BELL_REST[self.boss.alive]
        elif since >= 0 and (source := next((foe for foe in reversed(room.foes) if foe.alive), None)):
            for who in list(room.players.values()):
                if who not in self.hit and not oval(self.spot_at, *SAFE, who.x, who.y) and who.hit(source, "sound"):
                    self.hit.add(who)

    def _begin(self) -> None:
        room = self.room
        people = list(room.players.values())
        self.t, self.hit = 0.0, set()
        self.beat = BEAT[room.mode] * (BELL_FAST if self.boss.alive and self.boss.angry else 1)
        x, y = (sum(getattr(who, name) for who in people) / len(people) for name in ("x", "y"))
        self.spot_at = self.spot(x, y, 85 * self.beat, 60)      # ai ở giữa đám đông cũng chạy kịp
        self.tell("ring", ring=1)

    def shelter(self, who):
        return self.spot_at if self.t > 0.5 else None

    def view(self, who=None) -> dict:
        return {"spot": [round(value, 1) for value in self.spot_at] if self.spot_at else None, "t": round(self.t, 3), "beat": round(self.beat, 3)}


RULES = {6: Peaches, 7: Mirrors, 8: Chimes}