"""Bạn máy và đối thủ máy: người chơi do máy điều khiển, đánh cùng hoặc đánh nhau với mình trong trận chung.

Bạn máy là dân làng được mời, hoặc bot người chơi tự tạo trong cửa sổ Tổ đội (Kit: tên, dáng, vũ khí, tay nghề).

Nó có GameEngine riêng và chỉ gửi đúng những lệnh mà người chơi thật được gửi (step, attack, strike, dodge), nên cũng bị
xét tầm đánh, tốc độ như ai. Gọi bằng lệnh thử /dongdoi để xem cảnh nhiều người cùng đánh, /doithu để tập PK. Tiến trình của nó không lưu lại.
"""
from __future__ import annotations

import math
from typing import NamedTuple

from . import data
from .arena import ART_HITS, ART_LOCKS, ART_REACH, REPATH, ROLL_SPEED, SPEED
from .state import PlayerState

FAR = 230                                     # lạc xa người dẫn quá thì hiện lại bên cạnh
SEEK = 170                                    # quái cách người dẫn hơn chừng này thì kệ nó
BESIDE = ((44, 4), (-44, 4), (6, 34), (34, -26), (-34, -26), (0, -32), (26, 6), (-26, 6), (0, 0))      # chỗ đứng quanh người dẫn, để không chồng lên nhau
DODGE = 0.5                                   # thấy đòn nhắm vào mình thì né kịp bấy nhiêu phần số lần


class Kit(NamedTuple):
    """Một bot tự tạo: ăn mặc như dân làng nào, cầm gì, tay nghề ra sao."""
    look: str                                 # mã trong data.FOLK
    weapon: str                               # mã trong data.BOT_ARMS
    skill: str                                # mã trong data.BOT_SKILLS


def folk_state(name: str, level: int, weapon: str | None = None, look: str = "") -> PlayerState:
    """Một dân làng khi ra trận: đồ như lúc đi dạo, `weapon` bỏ trống là cây kiếm ngắn nhất. `look`: mặc đồ của ai, bỏ trống là của chính `name`."""
    look = {slot: item for slot, item in data.FOLK[look or name].items() if slot not in ("pet", "weapon")}
    if weapon is None:
        weapon = min((item for item in data.WEAPONS.values() if item.style == "blade"), key=lambda item: item.reach).id
    state = PlayerState(name=name, level=level)
    state.wardrobe += [*([weapon] if weapon else []), *look.values()]
    state.equipped = {slot: "" for slot in state.equipped} | look | {"weapon": weapon}
    state.stamina = state.stamina_max
    return state


class Buddy:
    dodges, lag, sweep = DODGE, 0.0, False        # né kịp mấy phần đòn, mỗi đòn chậm thêm mấy giây, có đánh lan sang con bên cạnh không

    def __init__(self, leader, name: str = "", weapon: str | None = None, kit: Kit | None = None):
        """`leader`: arena.Player đang được theo. `name`: bỏ trống là gọi đại một người trong làng, `weapon`: bỏ trống là cây kiếm ngắn nhất."""
        from .engine import GameEngine                    # engine gọi lớp này, nhập ở đầu file thì thành vòng
        room, level = leader.room, leader.engine.state.level
        self.leader, self.room = leader, room
        here = {who.engine.state.name for who in room.players.values()}
        self.name = name or room.rng.choice([name for name in data.FOLK if name not in here])
        if kit:
            weapon, self.sweep, (_name, self.dodges, self.lag, _about) = kit.weapon, True, data.BOT_SKILLS[kit.skill]
        state = folk_state(self.name, level, weapon, kit.look if kit else "")
        state.channel, weapon = leader.engine.state.channel, state.equipped["weapon"]      # Bãi Tre: mỗi kênh một trận
        self.engine = GameEngine(state, clock=lambda: leader.engine.clock(), rng=room.rng, world=leader.engine.world)
        self.enlist(weapon)
        state.map_id = room.field.id
        self.engine.enter_room(room)                      # đi theo người dẫn nên không tốn Thể lực, không xét cấp
        self.weapon, self.player = data.WEAPONS[weapon], self.engine.seat
        self.player.bot = self.player.paused = True
        self.blow: tuple | None = None                    # đòn đang vung: (lúc chạm, mã đòn, con đang chém)
        self.rest, self.seen = 0.0, None                  # nghỉ tay, đòn của quái đã quyết định có né hay không
        self.route, self.look = [], 0.0                   # đang vòng qua những chỗ nào, bao lâu nữa tìm lại đường
        self.detour, self.coming = 0, False               # đang lách bên nào, đang đi lại chỗ đứng của mình
        self.turn_at = sum(bot.leader is leader for bot in room.bots)      # là người thứ mấy đi theo: mỗi người đứng một chỗ quanh người dẫn
        room.stand(self.player, *self.beside())
        room.bots.append(self)

    def enlist(self, weapon: str) -> None:
        """Ngay trước khi vào trận: cùng nhóm với người dẫn."""
        self.engine.party = self.leader.engine.party

    def quit(self) -> None:
        if self in self.room.bots:
            self.room.bots.remove(self)
        self.engine.leave_fight()

    def beside(self) -> tuple[float, float]:
        """Chỗ đứng cạnh người dẫn: bỏ những chỗ vướng rồi mỗi người một chỗ, theo thứ tự đi theo."""
        x, y, field = self.leader.x, self.leader.y, self.room.field
        spots = [(x + dx, y + dy) for dx, dy in BESIDE if not field.blocked(x + dx, y + dy) and field.sees((x, y), (x + dx, y + dy))]
        return spots[self.turn_at % len(spots)] if spots else (x, y)

    def think(self, dt: float) -> None:
        me, room, leader = self.player, self.room, self.leader
        if me.gone or leader.gone:                        # một trong hai đã về làng
            self.quit()
            return
        if math.hypot(me.x - leader.x, me.y - leader.y) > FAR:
            room.stand(me, *self.beside())
        self.rest -= dt
        if self.blow:
            when, shot, foe = self.blow
            if room.time >= when:
                self.blow = None
                self.engine.execute({"type": "strike", "shot": shot, "targets": [foe.index, *self.crowd(foe)]})
            return
        goal = self.refuge()
        if goal and math.dist(goal, (me.x, me.y)) > 8:
            self.walk(goal, dt)
            return
        foe = self.pick()
        if foe is None:
            spot, far = self.beside(), math.hypot(me.x - leader.x, me.y - leader.y)
            away = math.dist(spot, (me.x, me.y))
            self.coming = not goal and away > (6 if self.coming else 0 if far < 24 else 44)      # người dẫn nhích vài bước thì đứng yên
            if self.coming:
                self.walk(spot, dt)
            else:
                self.stay()
            return
        if self.threatened():
            self.engine.execute({"type": "dodge"})
        gap, bow = foe.gap(me.x, me.y), self.weapon.style == "arrow"
        if gap > self.weapon.reach + foe.size - (20 if bow else 6) or not self.room.field.sees((me.x, me.y), (foe.x, foe.y)):
            self.stay() if goal else self.walk((foe.x, foe.y), dt)      # đang đứng trong chỗ nấp thì không chạy ra
        elif self.rest <= 0:
            me.way = "right" if foe.x > me.x else "left"
            result = self.engine.execute({"type": "attack", "weapon": self.weapon.id, "foe": foe.index})
            if result.ok:
                shot = result.payload["shot"]
                soon = 0.32 + 0.68 * min(1.0, gap / self.weapon.reach) if bow else me.hunt["shots"][shot]["soon"]      # tên phải bay tới nơi
                self.blow, self.rest = (room.time + soon, shot, foe), result.payload["wait"] + self.lag
        elif bow and gap < KITE + foe.size - 12 and not goal:
            self.walk((2 * me.x - foe.x, 2 * me.y - foe.y), dt)
        elif (aside := self.aside()) and foe.gap(*aside) <= self.weapon.reach + foe.size - 8:
            self.walk(aside, dt)
        else:
            self.stay()

    def aside(self) -> tuple | None:
        """Đang đứng chồng lên người khác thì nhích lên hoặc xuống một chút; hai bot chồng nhau thì người đi sau nhường."""
        me, bots = self.player, [bot.player for bot in self.room.bots]
        ahead = [who for who in self.room.players.values() if who not in bots or bots.index(who) < bots.index(me)]
        close = next((who for who in ahead if who is not me and abs(who.x - me.x) < 22 and abs(who.y - me.y) < 14), None)
        return close and (me.x, me.y + (14 if me.y >= close.y else -14))

    def crowd(self, foe) -> list:
        """Những con đứng cạnh con đang chém cũng dính đòn, nếu vũ khí quét rộng."""
        me, rule = self.player, self.room.rule
        if not self.sweep or self.weapon.targets < 2:
            return []
        return [other.index for other in self.room.near(me.x, me.y, self.weapon.reach) if other is not foe and other.awake and (other.x > me.x) == (foe.x > me.x)
                and not (rule and not rule.fair(other))][:self.weapon.targets - 1]

    def pick(self):
        """Con quái người dẫn đang đánh, không thì con đang đuổi tới ở gần nhất."""
        leader, me = self.leader, self.player
        fair = self.room.rule.fair if self.room.rule else lambda _foe: True
        if leader.prey and leader.prey.alive and leader.prey.gap(leader.x, leader.y) < SEEK and fair(leader.prey):
            return leader.prey
        return next((foe for foe in self.room.near(me.x, me.y, SEEK) if foe.awake and foe.gap(leader.x, leader.y) < SEEK and fair(foe)), None)

    def refuge(self):
        """Chỗ nên chạy tới ngay: ra khỏi vùng đỏ của võ công boss, rồi tới luật của căn phòng (vòng sáng, quả đào)."""
        me = self.player
        for foe in self.room.foes:
            if foe.alive and foe.art and (spot := foe.art.shelter(me.x, me.y)):
                return spot
        return self.room.rule.shelter(me) if self.room.rule else None

    def threatened(self) -> bool:
        """Có con nào sắp ra đòn vào mình không; mỗi đòn chỉ gieo một lần xem có né kịp không."""
        for foe in self.room.foes:
            if foe.alive and foe.state == "windup" and foe.quarry is self.player and foe.timer < 0.12:
                blow = foe.index, round(self.room.time + foe.timer, 1)
                if blow != self.seen:
                    self.seen = blow
                    return self.room.rng.random() < self.dodges
        return False

    def walk(self, goal, dt: float) -> None:
        """Đi thẳng tới, vướng thì thử lách sang hai bên."""
        me, field = self.player, self.room.field
        self.look -= dt
        if self.room.winding and not field.clear((me.x, me.y), goal, -1):      # có tường, có bàn ghế thì tìm đường vòng
            if self.look <= 0:
                self.route, self.look = field.path((me.x, me.y), goal), REPATH
            while self.route and math.dist(self.route[0], (me.x, me.y)) < 5:
                self.route.pop(0)
            goal = self.route[0] if self.route else goal
        turn = math.atan2(goal[1] - me.y, goal[0] - me.x)
        pace = min(SPEED * dt, math.hypot(goal[0] - me.x, goal[1] - me.y))
        sides = (0, 0.7, -0.7, 1.4, -1.4, 2.1, -2.1) if self.detour >= 0 else (0, -0.7, 0.7, -1.4, 1.4, -2.1, 2.1)
        for side in sides:                                # đang lách bên nào thì ưu tiên bên đó, khỏi giật qua giật lại
            x, y = me.x + math.cos(turn + side) * pace, me.y + math.sin(turn + side) * pace
            if not field.blocked(x, y):
                self.detour = side or self.detour
                self.engine.execute({"type": "step", "x": x, "y": y, "way": "right" if goal[0] > me.x else "left"})
                return
        self.stay()

    def stay(self) -> None:
        self.engine.execute({"type": "step", "x": self.player.x, "y": self.player.y})


HAIL = 2.5                                    # đối thủ tới nơi thì chờ bấy nhiêu giây cho người chơi thủ thế
KITE = 62                                     # đối thủ cầm cung: bị áp sát hơn chừng này thì lùi ra


class Rival(Buddy):
    """Đối thủ máy để tập PK: cùng cấp, cùng bậc rèn với người thách đấu, khó dễ chỉ khác ở chỗ khéo tay (data.PK_BOTS)."""

    def __init__(self, leader, mode: str = data.MODE, name: str = "", weapon: str | None = None):
        self.mode, (self.dodges, self.lag, self.arts) = mode, data.PK_BOTS[mode]
        super().__init__(leader, name, leader.room.rng.choice(("weapon_kiem_tre", "weapon_kiem_thep", "weapon_cung")) if weapon is None else weapon)
        room, me = self.room, self.player
        self.begin, self.left, self.slip, self.urge = room.time + HAIL, 0, (0.0, 0.0), 0.0
        for dx, dy in ((110, 0), (-110, 0), (80, 50), (-80, 50), (80, -50), (-80, -50), (40, 0), (-40, 0)):
            if not room.field.blocked(leader.x + dx, leader.y + dy):
                room.stand(me, leader.x + dx, leader.y + dy)
                break

    def enlist(self, weapon: str) -> None:
        """Không cùng nhóm với ai, luôn bật PK, có đủ vũ khí đã rèn (nên đủ võ công) như người thách đấu."""
        mine, theirs = self.engine.state, self.leader.engine.state
        self.engine.pk = True
        mine.forged = {**theirs.forged, weapon: theirs.forged.get(theirs.equipped["weapon"], 0)}
        mine.forged = {key: rank for key, rank in mine.forged.items() if key and rank}
        mine.wardrobe += [key for key in mine.forged if key not in mine.wardrobe]

    def think(self, dt: float) -> None:
        me, room, foe, bow = self.player, self.room, self.leader, self.weapon.style == "arrow"
        if me.gone or foe.gone:
            self.quit()
            return
        self.rest -= dt
        if me.roll > room.time:                           # đang lăn
            self._slide(dt)
            return
        if self.blow and room.time >= self.blow[0]:
            self._strike()
        if self.blow or room.time < self.begin or me.art_until > room.time:
            self.stay()
            return
        if goal := self.refuge():                         # ở Bãi Tre thì vẫn phải tránh võ công của boss
            self.walk(goal, dt)
            return
        if self.threatened() and self._roll():
            return
        gap, reach = foe.gap(me.x, me.y), min(self.weapon.reach, data.PK_REACH)
        if self.rest <= 0 and self._cast(gap):
            return
        if self.rest <= 0 and gap <= reach + foe.size - 6:
            me.way = "right" if foe.x > me.x else "left"
            result = self.engine.execute({"type": "attack", "weapon": self.weapon.id, "foe": foe.index})
            if result.ok:
                shot, part = result.payload["shot"], min(1.0, gap / self.weapon.reach)
                soon = 0.32 + 0.68 * part if bow else me.hunt["shots"][shot]["soon"]      # giương cung và tên bay lâu như người chơi bắn
                self.blow, self.left, self.rest = (room.time + soon, shot, foe), 1, result.payload["wait"] + self.lag
        elif bow and gap < KITE:
            self.walk((2 * me.x - foe.x, 2 * me.y - foe.y), dt)
        elif gap > (reach - 20 if bow else reach + foe.size - 10):
            self.walk((foe.x, foe.y), dt)
        else:
            self.stay()

    def _strike(self) -> None:
        """Đòn chạm tới nơi; võ công nhiều nhát thì nhát sau cách nhát trước một chút."""
        _when, shot, foe = self.blow
        self.engine.execute({"type": "strike", "shot": shot, "targets": [foe.index]})
        self.left -= 1
        self.blow = (self.room.time + 0.16, shot, foe) if self.left > 0 else None

    def _cast(self, gap: float) -> bool:
        """Đủ Nội lực và đối thủ vừa tầm thì tung võ công; mỗi giây chỉ gieo một lần xem có tung không."""
        me, engine, now = self.player, self.engine, self.room.time
        if now < self.urge:
            return False
        for art in (data.ARTS[key] for key in engine.state.art_slots if key):
            if art.blows and me.hunt["qi"] >= art.qi and me.hunt["arts"].get(art.id, 0) <= now and gap <= ART_REACH[art.id] - 6:
                self.urge = now + 1.0
                if self.room.rng.random() >= self.arts:
                    return False
                me.way = "right" if self.leader.x > me.x else "left"
                result = engine.execute({"type": "cast", "art": art.id, "foe": self.leader.index})
                if result.ok:
                    self.blow, self.left, self.rest = (now + ART_HITS[art.id], result.payload["shot"], self.leader), len(art.blows), ART_LOCKS[art.id]
                return result.ok
        return False

    def threatened(self) -> bool:
        """Đối thủ vừa ra đòn mà mình còn trong tầm; mỗi đòn chỉ gieo một lần xem có né kịp không."""
        me, foe, now = self.player, self.leader, self.room.time
        if me.roll_ready > now:
            return False
        for key, shot in foe.hunt["shots"].items():
            age, near = now - shot["begun"], foe.gap(me.x, me.y) <= shot["reach"] + 20
            if (key, foe.id) != self.seen and near and min(0.1, shot["soon"] * 0.6) <= age <= shot["soon"] + 0.4:
                self.seen = key, foe.id
                return self.room.rng.random() < self.dodges
        return False

    def _roll(self) -> bool:
        """Lăn ngang qua mặt đối thủ, cầm cung thì lăn ra xa."""
        me, foe = self.player, self.leader
        if not self.engine.execute({"type": "dodge"}).ok:
            return False
        turn = math.atan2(me.y - foe.y, me.x - foe.x) + (0 if self.weapon.style == "arrow" else self.room.rng.choice((-1.3, 1.3)))
        self.slip = math.cos(turn), math.sin(turn)
        return True

    def _slide(self, dt: float) -> None:
        me = self.player
        x, y = me.x + self.slip[0] * ROLL_SPEED * dt, me.y + self.slip[1] * ROLL_SPEED * dt
        if not self.room.field.blocked(x, y):
            self.engine.execute({"type": "step", "x": x, "y": y})


class Gladiator(Rival):
    """Đối thủ máy ở Đấu Trường: ghi danh như người thật, trên sàn thì tự chọn người để đánh, xuống khán đài thì đứng xem."""

    def __init__(self, seat, mode: str = data.MODE):
        here = {who.engine.state.name for who in seat.room.players.values()}
        super().__init__(seat, mode, seat.room.rng.choice([name for name in data.FOLK if name not in here]))
        self.turn = 0.0                                   # lúc nào nhìn quanh chọn lại người để đánh
        self.room.bout.rest(self.player)

    def enlist(self, weapon: str) -> None:
        super().enlist(weapon)
        self.engine.pk = False                            # trên sàn không cần bật PK

    def think(self, dt: float) -> None:
        me, bout, now = self.player, self.room.bout, self.room.time
        if me.gone:
            self.quit()
            return
        if not bout.fights(me) or bout.phase != "fight":
            self.blow, self.begin, self.turn = None, now + self.room.rng.uniform(0.2, 0.7) + self.lag, 0.0      # phản xạ khi nghe hiệu lệnh
            self.stay()
            return
        if now >= self.turn or self.leader not in bout.fighters:
            self.choose(bout)
        super().think(dt)

    def choose(self, bout) -> None:
        """Nhắm người ở gần, nhưng bớt xúm vào người đã có kẻ khác lo."""
        me, room = self.player, self.room
        busy = [bot.leader for bot in room.bots if bot is not self and bot.player in bout.fighters]
        foe = min((who for who in bout.fighters if who is not me), key=lambda who: (who.gap(me.x, me.y) + 90 * busy.count(who)) * room.rng.uniform(0.8, 1.25))
        if foe is not self.leader:
            self.leader, self.blow = foe, None
        self.turn = room.time + room.rng.uniform(2.5, 5.0)
