"""Luật của bốn phó bản ngoài Tàng Kinh Các khi cả tổ cùng đánh: Mê Cung, mê cung bí ẩn, Gò Ma Đêm Trăng, Phu Tử Trận.

Mỗi lớp là một rules.Rule gắn với một `arena.Room`. `cast` bày bầy quái lúc trận vừa mở, `join` dặn riêng từng người vừa vào.
Điều gì của chung (giờ của đêm, câu thơ, rương khóa hay mở) nằm ở đây, điều gì của riêng từng người (bùa, quà, dấu đã qua ải)
nằm ở engine của họ. Chơi một mình cũng đi đúng đường này, chỉ là tổ có một người.
"""
from __future__ import annotations

import math

from . import data
from .mound import Night
from .rules import Rule
from .verse import BOSS_SIZE, DOORS, Verse, draw_line, spots

# ---- Gò Ma
SPAWN = (352, 214)                            # quái hiện ra trên vòng elip này quanh một người chơi, vừa ngoài khung nhìn
LOST = 372                                    # bị bỏ xa mọi người hơn thế thì vòng lại đón đầu
AHEAD = 0.75                                  # người chơi đang chạy thì mấy phần quái hiện ra ở phía trước mặt
BOSS_GAP = 170                                # boss hiện ra cách người chơi bao xa
PULL, GRAB, FLY = 46, 13, 330                 # đốm sáng bay tới từ bao xa, bao xa thì nhặt được, bay nhanh cỡ nào
LAMP_SECONDS, ARROW_SPEED, ARROW_REACH = 0.42, 420, 250      # Hồn Đăng bay bao lâu, tên bùa bay nhanh và xa bao nhiêu
CHOOSE = 8.0                                  # đánh cùng người khác thì có bấy nhiêu giây để chọn bùa, trong lúc đó không trúng đòn; quá giờ thì rút đại một lá
# ---- Phu Tử Trận
SCARE = 118                                   # người chơi tới gần chừng này thì chuột bỏ chạy
WIND, PANT = 2.0, 1.5                         # chạy được mấy giây thì mệt, đứng thở mấy giây
FLEE, STROLL = 0.86, 0.3                      # chạy trốn, đi dạo nhanh bằng mấy phần tốc độ lúc cuồng nộ
LOOK = 46                                     # chọn đường chạy: ngó trước bao xa
LEAP_FROM, LEAP_SPEED, LEAP_SECONDS = 46, 240, 0.2      # vồ cắn từ xa chừng nào, bay nhanh và lâu bao nhiêu
CROUCH, BITE_REST = 0.26, (0.45, 0.9)         # thu mình trước khi vồ, nghỉ giữa hai lần cắn
BOSS_FAR = 190                                # Trạng Chuột hiện ra bên trái hoặc bên phải người chơi, cách chừng này


def _body(kind: str, hp: int) -> dict:
    return {"kind": kind, "hp": hp, "back": 0.0, "bless": ""}


class Dungeon(Rule):
    @staticmethod
    def cast(room) -> list[dict]:
        """Bầy quái lúc trận vừa mở. Con nào 0 máu là còn đợi ở ngoài."""
        return []

    @property
    def people(self) -> list:
        """Những người thật đang ở trong trận; chỉ còn bạn máy thì lấy bạn máy."""
        everyone = list(self.room.players.values())
        return [who for who in everyone if not who.bot] or everyone


class Warren(Dungeon):
    """Một tầng Mê Cung: hết quái nhỏ thì boss ra (tầng cuối) hoặc hai cổng mở. Cổng đúng, lối ẩn theo tổ trưởng."""

    @staticmethod
    def cast(room) -> list[dict]:
        spot, inside = data.MAZE[room.maze - 1], (*data.MAZE_MAPS, data.SECRET_MAP)
        room.open = room.party is not None and all(room.maze in who.state.maze_cleared for who in room.party.members if who.state.map_id in inside)      # ai cũng dọn rồi thì hôm nay vắng quái
        return [_body(kind, 0 if room.open or kind == spot.boss else data.foe(kind, room.maze, room.mode).hp) for kind in (*spot.mobs, *([spot.boss] if spot.boss else []))]

    def __init__(self, room):
        super().__init__(room)
        self.back = room.rng.randrange(1, room.maze) if room.maze > 1 else 1      # bước nhầm cổng thì cả tổ cùng bị đưa về một tầng

    def join(self, player) -> None:
        state = player.engine.state
        state.maze_deep = max(state.maze_deep, self.room.maze)

    def fell(self, foe) -> None:
        room = self.room
        if room.open or any(other.alive for other in room.foes):
            return
        if data.MAZE[room.maze - 1].boss and not foe.kind.boss:
            room.summon([len(room.foes) - 1])
            return
        room.open = True
        for who in room.players.values():
            who.engine.clear_maze(foe.kind.boss)
        room.tell({"kind": "open", "due": [who.id for who in room.players.values() if foe.kind.boss and who.fell and who.fell[2] > room.time]})


class Hoard(Dungeon):
    """Mê cung bí ẩn: quái và rương chung cho cả tổ, mỗi người tự chọn mở một rương."""

    @staticmethod
    def cast(room) -> list[dict]:
        kind, spot = data.SECRETS[room.hole[0]], data.MAZE[room.maze - 1]
        small, large = kind.mobs
        kinds = [(spot.mobs[0], True)] * small + [(spot.mobs[-1], True)] * large + [(spot.mobs[0], False)] * kind.ambush
        return [_body(key, data.foe(key, room.maze, room.mode).hp if ready else 0) for key, ready in kinds]

    def __init__(self, room):
        super().__init__(room)
        self.kind = data.SECRETS[room.hole[0]]
        now = room.guide.clock() if room.guide else 0.0
        self.pool = {"until": now + self.kind.seconds if self.kind.seconds else 0.0, "locked": self.kind.guarded, "sprung": False,
                     "ranks": room.rng.sample(list(data.SECRET_RANKS), self.kind.chests) if self.kind.chests > 1 else ["thuong"]}

    def join(self, player) -> None:
        engine = player.engine
        player.hunt["secret"] = {"kind": self.kind.id, "day": engine.state.maze_day, "chest": None, "done": False, "pool": self.pool}

    def fell(self, foe) -> None:
        if not any(other.alive for other in self.room.foes):
            self.pool["locked"] = False

    def spring(self, who) -> bool:
        """Có người vừa mở trúng rương bẫy: quái nhảy ra, chỉ một lần cho cả trận. Trả về False nếu bẫy đã sập từ trước."""
        if self.pool["sprung"]:
            return False
        self.pool["sprung"] = self.pool["locked"] = True
        self.room.tell({"kind": "trap", "who": who.id, "name": who.engine.state.name})
        self.room.summon(range(sum(self.kind.mobs), len(self.room.foes)))
        return True

    def view(self, who=None) -> dict:
        return {"locked": self.pool["locked"]}


class Haunt(Dungeon):
    """Gò Ma Đêm Trăng: đêm và bầy quái là của chung, đốm sáng ai nhặt cả tổ cùng được điểm, bùa thì mỗi người một bộ.

    Giờ để qua ải tính riêng từng người kể từ lúc họ vào, nên không ai vào ké phút cuối mà được quà.
    """

    @staticmethod
    def cast(room) -> list[dict]:
        room.tale = Night(room.mode, 0.0, room.rng)
        return room.tale.foes

    def __init__(self, room):
        super().__init__(room)
        self.orbs: dict[int, dict] = {}       # đốm sáng dưới đất -> chỗ nằm và người đang hút nó
        self.beats: dict[int, dict] = {}      # người chơi -> bùa tự đánh -> còn bao lâu tới nhịp
        self.lamps: list[tuple] = []          # Hồn Đăng đang bay: (lúc tới nơi, ai thả, những con bị nhắm)
        self.arrows: list[tuple] = []         # tên bùa Song Tiễn: (lúc tới nơi, ai bắn, mã đòn, con bị nhắm)
        self.asked: dict[int, float] = {}     # người đang chọn bùa -> đã nghĩ bao lâu
        self.trail: dict[int, tuple] = {}     # người chơi -> (chỗ vừa đứng, đang chạy hướng nào)

    def join(self, player) -> None:
        kit = player.hunt["night"] = Night(self.room.mode, 0.0, self.room.rng)
        kit.foes, kit.kills = self.room.tale.foes, self.room.tale.kills

    def kit(self, who) -> Night:
        return who.hunt["night"]

    # -------------------------------------------------- mỗi nhịp
    def update(self, dt: float) -> None:
        room, night = self.room, self.room.tale
        if not room.players:                              # người cuối cùng vừa gục ngay trong nhịp này
            return
        self._watch(dt)
        self._gather(dt)
        self._land()
        if any(who.shield > 0 or who.fell and who.fell[2] > room.time for who in self.people):      # chờ kết liễu boss thì đêm chưa trôi tiếp
            return
        for index, *_more in night.pass_by(dt):
            self._come(room.foes[index])
        for who in list(room.players.values()):
            self._live(who, dt)
        self._round_up()

    def _live(self, who, dt: float) -> None:
        """Một nhịp của riêng một người: giờ, bùa, thanh đốm sáng."""
        kit, engine = self.kit(who), who.engine
        kit.pass_time(dt)
        kit.kills = self.room.tale.kills
        news = engine.mound_pass(dt)
        if news["goal"]:
            who.news.append({"kind": "goal", "title": news["title"], "prize": engine.state.goma_prize})
        if kit.offer:
            self.asked[who.id] = self.asked.get(who.id, 0.0) + dt
            who.hunt["safe"] = max(who.hunt["safe"], self.room.time + 0.2)
            if who.bot or self.asked[who.id] >= CHOOSE:
                key = self.room.rng.choice(kit.offer)
                self.choose(who, key)
                who.news.append({"kind": "lot", "charm": key})
        else:
            self._beat(who, kit, dt)

    def choose(self, who, key) -> bool:
        """Chọn một trong ba lá đang bày; bùa đánh ngay nhịp đầu cho thấy."""
        if not self.kit(who).choose(key):
            return False
        self.asked.pop(who.id, None)
        self.beats.setdefault(who.id, {})[key] = 0.0
        return True

    def _watch(self, dt: float) -> None:
        """Nhớ mỗi người đang chạy hướng nào."""
        for who in self.room.players.values():
            (x, y), way = self.trail.get(who.id, ((who.x, who.y), (0.0, 0.0)))
            dx, dy = who.x - x, who.y - y
            self.trail[who.id] = (who.x, who.y), (dx, dy) if abs(dx) + abs(dy) > 0.2 else (0.0, 0.0) if not who.moving else way

    # -------------------------------------------------- quái
    def _spot(self, reach: tuple) -> tuple[float, float]:
        """Một chỗ trên vòng elip quanh một người chơi, còn nằm trong bãi; người đó đang chạy thì hay ở phía trước, nên chạy vòng mãi không thoát được."""
        rng, (left, top, wide, high) = self.room.rng, self.room.field.walk
        who, best, far = rng.choice(self.people), (left + wide / 2, top + high / 2), -1.0
        hx, hy = self.trail.get(who.id, ((0, 0), (0.0, 0.0)))[1]
        front = math.atan2(hy, hx) if (hx, hy) != (0.0, 0.0) and rng.random() < AHEAD else None
        for turned in range(10):
            turn = rng.uniform(0, math.tau) if front is None or turned > 5 else front + rng.uniform(-0.9, 0.9)
            x = max(left + 4, min(left + wide - 5, who.x + math.cos(turn) * reach[0]))
            y = max(top + 4, min(top + high - 5, who.y + math.sin(turn) * reach[1]))
            gap = math.hypot((x - who.x) / reach[0], (y - who.y) / reach[1])
            if gap > far:
                best, far = (x, y), gap
            if gap > 0.95:
                break
        return best

    def _come(self, foe) -> None:
        room = self.room
        foe.kind, foe.credit = room.breed(foe.body), {}
        room.spots[foe.index] = self._spot((BOSS_GAP, BOSS_GAP * 0.6) if foe.kind.boss else SPAWN)
        foe.place()
        foe.enter()
        if foe.kind.boss:
            room.tell({"kind": "back", "foe": foe.index, "bless": foe.body["bless"], "rank": foe.body["rank"], "breed": foe.body["kind"]})

    def _round_up(self) -> None:
        """Quái bị bỏ lại quá xa thì vòng tới đón đầu, để chạy mãi một hướng không thoát được cả bầy."""
        for foe in self.room.foes:
            if foe.alive and foe.state != "windup" and not foe.art and min(foe.gap(who.x, who.y) for who in self.people) > LOST:
                foe.x, foe.y = foe.home = self._spot(SPAWN)

    def fell(self, foe) -> None:
        room, night = self.room, self.room.tale
        if not foe.kind.boss:
            if orb := night.drop(foe.body):
                self.orbs[orb] = {"x": foe.x, "y": foe.y, "to": None}
            return
        night.fell_boss()                                 # cả bầy tan theo, ai cũng được một vốc điểm, mọi đốm sáng bay tới người ở gần
        for other in room.foes:
            other.burns, other.art = [], None
        room.shots, room.flames, room.rings = [], [], []
        for who in room.players.values():
            self.kit(who).points += data.MOUND_BOSS_POINTS
        for orb in self.orbs.values():
            orb["to"] = min(self.people, key=lambda who: who.gap(orb["x"], orb["y"])).id

    # -------------------------------------------------- đốm sáng
    def _gather(self, dt: float) -> None:
        night, people = self.room.tale, list(self.room.players.values())
        for key, orb in list(self.orbs.items()):
            taker = self.room.players.get(orb["to"]) if orb["to"] else None
            for who in (taker,) if taker else people:
                gap = who.gap(orb["x"], orb["y"] + 6)
                if gap <= GRAB:
                    worth = night.orbs.pop(key, 0)
                    del self.orbs[key]
                    for other in people:
                        self.kit(other).points += worth
                    break
                if taker or gap < PULL * (1 + self.kit(who).worth("nam_cham") / 100):
                    orb["to"], pace = who.id, min(gap, FLY * dt)
                    orb["x"] += (who.x - orb["x"]) / gap * pace
                    orb["y"] += (who.y - 6 - orb["y"]) / gap * pace
                    break

    # -------------------------------------------------- bùa tự đánh
    def _near(self, who, reach: float, count: int, spread: bool = False) -> list:
        """Quái còn sống trong tầm; `spread`: lấy bừa chứ không lấy con gần nhất."""
        found = self.room.near(who.x, who.y, reach)
        if spread:
            self.room.rng.shuffle(found)
        return found[:count]

    def _beat(self, who, kit: Night, dt: float) -> None:
        room, beats = self.room, self.beats.setdefault(who.id, {})
        for key, rank in kit.charms.items():
            charm = data.CHARMS[key]
            if not charm.rest:
                continue
            beats[key] = beats.get(key, 0.4) - dt
            if beats[key] > 0:
                continue
            reach = kit.worth(key) if key in ("vong_lua", "chuong") else charm.reach
            foes = self._near(who, reach, charm.targets[rank - 1], key in ("sam", "hon_dang"))
            if not foes:                                  # chưa có ai trong tầm thì giữ nhịp, có là đánh ngay
                beats[key] = 0.0
                continue
            beats[key] = charm.rest
            if key != "vong_lua":
                room.tell({"kind": "charm", "who": who.id, "charm": key, "foes": [foe.index for foe in foes], "x": round(who.x, 1), "y": round(who.y, 1),
                           "reach": reach, "count": charm.targets[rank - 1]})
            if key == "hon_dang":
                self.lamps.append((room.time + LAMP_SECONDS, who, foes))
            else:
                self._hit(who, key, foes)

    def _hit(self, who, key: str, foes: list) -> None:
        room, foes = self.room, [foe for foe in foes if foe.alive]
        if who.gone or not foes:
            return
        x, y = who.x, who.y
        result = room.act(who, "mound_hit", charm=key, targets=[foe.index for foe in foes])
        if not result.ok:
            return
        for hit in result.payload["hits"] if key == "chuong" else ():
            foe = room.foes[hit["foe"]]
            if foe.alive:                                 # văng ra xa và lỡ đòn
                length, force = max(1.0, foe.gap(x, y)), 90 if foe.kind.boss else 420
                foe.push = [(foe.x - x) / length * force, (foe.y - y) / length * force]
                if not foe.kind.boss:
                    foe.state, foe.timer = "rest", 0.5
        room.show(who, result.payload["hits"], x, y, 0, charm=key)

    def volley(self, who, marks: list, weapon: str, first) -> None:
        """Song Tiễn: mỗi mã đòn là một mũi tên bùa bay tới một con quái khác."""
        room = self.room
        others = [foe for foe in self._near(who, ARROW_REACH, len(marks) + 1) if foe is not first] or [foe for foe in (first,) if foe and foe.alive]
        goals = [others[i % len(others)] for i in range(len(marks))] if others else []
        self.arrows += [(room.time + i * 0.05 + foe.gap(who.x, who.y) / ARROW_SPEED, who, mark, foe) for i, (mark, foe) in enumerate(zip(marks, goals))]
        if goals:
            room.tell({"kind": "volley", "who": who.id, "weapon": weapon, "foes": [foe.index for foe in goals]})

    def _land(self) -> None:
        """Đèn và tên bùa đã bay tới nơi."""
        time = self.room.time
        lamps, self.lamps = [lamp for lamp in self.lamps if lamp[0] <= time], [lamp for lamp in self.lamps if lamp[0] > time]
        for _when, who, foes in lamps:
            self._hit(who, "hon_dang", foes)
        arrows, self.arrows = [arrow for arrow in self.arrows if arrow[0] <= time], [arrow for arrow in self.arrows if arrow[0] > time]
        for _when, who, mark, foe in arrows:
            if foe.alive and not who.gone:
                self.room.act(who, "strike", shot=mark, targets=[foe.index])

    def view(self, who=None) -> dict:
        kit = self.kit(who)
        return {**kit.status(), "fires": [[other.id, reach] for other in self.room.players.values() if other is not who and (reach := self.kit(other).worth("vong_lua"))],
                "orbs": [[key, round(orb["x"], 1), round(orb["y"], 1)] for key, orb in self.orbs.items()],
                "left": round(CHOOSE - self.asked.get(who.id, 0.0), 1) if kit.offer else 0.0}


class Lesson(Dungeon):
    """Phu Tử Trận: cả tổ cùng xếp một câu thơ. Chuột bình thường không cắn, có ai đánh sai chữ thì cả đàn cuồng nộ."""

    @staticmethod
    def cast(room) -> list[dict]:
        seen, now = (room.guide.state.phutu_seen, room.guide.clock()) if room.guide else ([], 0.0)
        room.tale = Verse(room.mode, draw_line(room.mode, seen, room.rng), now, room.rng)
        room.grow[len(room.tale.foes) - 1] = BOSS_SIZE
        return room.tale.foes

    def __init__(self, room):
        super().__init__(room)
        self.fresh = False                    # vừa xong một câu, nhịp sau bày câu khác
        self._scatter()

    @property
    def raging(self) -> bool:
        return self.room.tale.furious(self.room.time)

    def join(self, player) -> None:
        player.hunt["verse"] = self.room.tale
        self._remember(player.engine)

    def _remember(self, engine) -> None:
        """Câu này người đó đã gặp, lần sau tránh ra lại."""
        if self.room.tale.line not in engine.state.phutu_seen[-1:]:
            engine.state.phutu_seen.append(self.room.tale.line)

    def _scatter(self) -> None:
        room = self.room
        for foe, spot in zip(room.foes, spots(len(room.tale.names), room.rng)):
            room.spots[foe.index], foe.credit = spot, {}
            foe.place()
            foe.wind, foe.pant, foe.turn, foe.way_out = room.rng.uniform(1, WIND), 0.0, 0.0, (0.0, 0.0)

    def fair(self, foe) -> bool:
        """Bạn máy và thú cưng không biết chữ: chỉ phụ đánh con đúng mà người chơi đã đánh trúng trước."""
        return self.room.tale.solved or bool(foe.credit) and self.room.tale.right(foe.index)

    def fell(self, foe) -> None:
        room, verse = self.room, self.room.tale
        if foe.kind.boss or not verse.fell():
            return
        for who in room.players.values():
            solved = who.engine.state.phutu_solved
            solved[verse.mode] = solved.get(verse.mode, 0) + 1
        if not verse.solved:
            self.fresh = True
            return
        room.spots[len(room.foes) - 1] = self.door(room.rng.choice(self.people))
        room.summon([len(room.foes) - 1])

    def door(self, who) -> tuple[int, int]:
        """Chỗ Trạng Chuột hiện ra: không sát người chơi, cũng không ra ngoài màn hình."""
        return min((spot for spot in DOORS if not self.room.field.blocked(*spot)), key=lambda spot: abs(abs(spot[0] - who.x) - BOSS_FAR) + 2 * abs(spot[1] - who.y - 30))

    def update(self, dt: float) -> None:
        room = self.room
        if not self.fresh:
            return
        self.fresh = False
        verse, guide = room.tale, room.guide if room.guide in [who.engine for who in room.players.values()] else self.people[0].engine
        verse.deal(draw_line(verse.mode, guide.state.phutu_seen, room.rng))
        for who in room.players.values():
            self._remember(who.engine)
        self._scatter()
        for foe in room.foes[:-1]:
            room.tell({"kind": "back", "foe": foe.index, "bless": ""})

    # -------------------------------------------------- cách chạy
    def guide(self, foe, dt: float) -> bool:
        if foe.kind.boss:
            return False
        rage = self.raging
        if foe.state not in ("windup", "leap", "rest") or not rage:
            foe.state = "chase" if rage else "roam"
        speed = foe.kind.speed * (data.CHILL[1] if foe.chill > 0 else 1)
        (self._rage if rage else self._calm)(foe, speed, dt)
        return True

    def struck(self, foe) -> None:
        if not foe.kind.boss:
            foe.pant = min(foe.pant, 0.3)                 # mệt mà trúng đòn thì hoảng lên chạy sớm hơn

    def _calm(self, foe, speed: float, dt: float) -> None:
        rng, people = self.room.rng, self.people
        gap = min((foe.gap(who.x, who.y) for who in people), default=math.inf)
        if foe.pant > 0:                                  # mệt: đứng thở
            foe.pant -= dt
            if foe.pant <= 0:
                foe.wind = WIND
            return
        foe.turn -= dt
        if gap < SCARE:
            foe.wind -= dt
            if foe.wind <= 0:
                foe.pant = PANT * rng.uniform(0.85, 1.15)
                return
            if foe.turn <= 0:
                foe.turn, foe.way_out = rng.uniform(0.16, 0.3), self._escape(foe, people)
            self._run(foe, foe.way_out, speed * FLEE, dt)
            return
        foe.wind = min(WIND, foe.wind + dt * 0.7)
        if foe.turn <= 0:                                 # không ai đuổi thì đi loanh quanh, lúc đi lúc đứng
            a = rng.uniform(0, math.tau)
            foe.turn, foe.way_out = rng.uniform(0.7, 2.2), (math.cos(a), math.sin(a)) if rng.random() < 0.5 else (0.0, 0.0)
        if foe.way_out != (0.0, 0.0):
            self._run(foe, foe.way_out, speed * STROLL, dt)

    def _escape(self, foe, people: list) -> tuple[float, float]:
        """Hướng chạy xa mọi người nhất mà không đâm vào tường hay vào con khác."""
        field, best, chosen = self.room.field, -1e9, (1.0, 0.0)
        left, top, wide, high = field.walk
        for i in range(12):
            a = i * math.tau / 12
            dx, dy = math.cos(a), math.sin(a)
            x, y = foe.x + dx * LOOK, foe.y + dy * LOOK
            if field.blocked(foe.x + dx * 14, foe.y + dy * 14):
                continue
            edge = min(x - left, left + wide - x, (y - top) * 1.3, (top + high - y) * 1.3)
            crowd = sum(max(0.0, 40 - other.gap(x, y)) for other in self.room.foes if other.alive and other is not foe)
            score = min(who.gap(x, y) for who in people) + min(0.0, edge - 50) * 0.9 - crowd * 0.6 + (8 if dx * foe.way_out[0] + dy * foe.way_out[1] > 0.7 else 0)
            if score > best:
                best, chosen = score, (dx, dy)
        return chosen

    @staticmethod
    def _run(foe, way: tuple, speed: float, dt: float) -> None:
        foe.moving = foe.walk(way[0] * speed * dt, way[1] * speed * dt)
        if abs(way[0]) > 0.2:
            foe.way = "right" if way[0] > 0 else "left"
        if not foe.moving:
            foe.turn = 0.0

    def _rage(self, foe, speed: float, dt: float) -> None:
        """Cuồng nộ: lao tới, thu mình rồi vồ cắn."""
        room, who = self.room, foe.quarry
        if who is None:
            return
        gap = foe.gap(who.x, who.y)
        if foe.state == "chase":
            if gap <= LEAP_FROM:
                foe.state, foe.move, foe.timer, foe.landed = "windup", "bite", CROUCH, set()
                foe.way = "right" if who.x > foe.x else "left"
            else:
                foe.travel((who.x, who.y), speed, dt)
        elif foe.state == "windup" and foe.timer <= 0:
            foe.aim = ((who.x - foe.x) / max(1.0, gap), (who.y - foe.y) / max(1.0, gap))
            foe.state, foe.timer = "leap", LEAP_SECONDS
        elif foe.state == "leap":
            self._run(foe, foe.aim, LEAP_SPEED, dt)
            for victim in room.victims() if not foe.landed else ():
                if foe.gap(victim.x, victim.y) < foe.size + 10 and victim.hit(foe, "bite"):
                    foe.landed.add(victim)
                    room.tell({"kind": "nip", "x": round(victim.x, 1), "y": round(victim.y, 1), "side": 1 if foe.aim[0] >= 0 else -1})
                    break
            if foe.timer <= 0:
                foe.state, foe.timer = "rest", room.rng.uniform(*BITE_REST)
        elif foe.state == "rest" and foe.timer <= 0:
            foe.state = "chase"

    def view(self, who=None) -> dict:
        return {**self.room.tale.status(self.room.time), "pants": [round(foe.pant, 2) for foe in self.room.foes[:-1]]}


DUNGEONS = {**{map_id: Warren for map_id in data.MAZE_MAPS}, data.SECRET_MAP: Hoard, data.MOUND_MAP: Haunt, data.VERSE_MAP: Lesson}
