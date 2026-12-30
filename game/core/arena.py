"""Trận chung: một khu đánh quái chứa được nhiều người, bộ luật giữ vị trí của mọi người, mọi quái và mọi viên đạn.

Khác với kiểu cũ (mỗi người một bầy quái, máy người chơi tự khai trúng đòn hay không), ở đây máy người chơi chỉ gửi ý định:
    step     tôi vừa đi tới đây (đi nhanh quá hay xuyên vật cản thì bị giữ lại)
    attack   tôi ra đòn, rồi strike: đòn trúng những con này (xa quá, sớm quá thì không tính)
    dodge, cast, pet_skill, finish
còn quái đi đâu, đánh ai, ai né được, thú cưng cắn con nào đều tính ở đây. Máy người chơi nhận về một bản chụp (`Player.read`)
gồm toàn số và chữ, gửi qua mạng được, rồi chỉ việc vẽ.

Mỗi người vẫn có GameEngine riêng giữ máu, Nội lực, túi đồ, phần thưởng; Room gọi vào đó khi có ai trúng đòn hay hạ được quái.
Mọi khu đánh quái đều dùng cách này. Bãi Tre, Vườn Quýt có một trận cho cả làng; phó bản (data.PRIVATE_MAPS) thì mỗi tổ một trận
riêng. Võ công boss nằm ở boss_moves.py, luật riêng của từng phó bản ở rules.py (Tàng Kinh Các) và dungeons.py (những phó bản khác).
"""
from __future__ import annotations

import copy
import math
import random
import weakref

from . import beast, data, duel
from .boss_moves import ARTS
from .bout import Bout
from .dungeons import DUNGEONS
from .errors import RuleError
from .field import FIELDS, Field, secret
from .rules import RULES

STEP = 0.05                                   # mỗi nhịp tính tối đa bấy nhiêu giây
# ---- người chơi
SPEED = 105                                   # đi bộ, pixel mỗi giây
ROLL_SECONDS, ROLL_SPEED, ROLL_REST = 0.24, 300, 1.0
GRACE = 1.15                                  # cho đi nhanh hơn chừng này để bù mạng giật
BANK = 0.45                                   # quãng đường chưa dùng tới được dồn tối đa bấy nhiêu giây
LEAPS = {"khinh_cong": 165, "tuy_quyen": 90}  # võ công có lướt đi: xa bao nhiêu
ART_LOCKS = {"ban_nguyet": 0.66, "bao_la_tre": 1.3, "xuyen_van": 0.85, "mua_ten": 0.62, "hoa_long": 0.95, "thanh_long": 0.95,
             "tuy_quyen": 1.2, "khinh_cong": 0.46}      # đang tung chiêu thì không trúng đòn trong bấy nhiêu giây, khớp với client/arts.py
FINISH_SECONDS, RIFT_SECONDS, FINISH_WAIT, FINISH_NEAR = 4.8, 7.0, 7.0, 175     # diễn kết liễu boss bao lâu, cầm kiếm đao thì bao lâu, chờ bấm tối đa bao lâu, đứng cách boss tối đa bao xa
# ---- đòn của người chơi
SLACK = 28                                    # tầm đánh nới thêm bấy nhiêu, bù cho chỗ đứng hai bên lệch nhau
EARLY = 0.06                                  # và đòn được tới sớm hơn bấy nhiêu giây
HITS = {"arrow": 0.32, "fist": 0.06, "blade": (0.14, 0.08, 0.24)}      # đòn thường chạm mục tiêu sớm nhất lúc nào, thứ khác là 0,12 giây
ART_HITS = {"ban_nguyet": 0.38, "bao_la_tre": 0.30, "xuyen_van": 0.66, "mua_ten": 0.78, "hoa_long": 0.68, "thanh_long": 0.68, "tuy_quyen": 0.20}
ART_REACH = {"ban_nguyet": 245, "bao_la_tre": 66, "xuyen_van": 270, "mua_ten": 285, "hoa_long": 320, "thanh_long": 320, "tuy_quyen": 48}
PIERCE, SPLASH = 48, 32                       # tên xuyên sang con đứng sau, lửa cháy lan: trúng xa hơn tầm bấy nhiêu
NEWS = 200                                    # máy người chơi lâu quá không tới lấy tin thì chỉ giữ lại bấy nhiêu tin mới nhất
SHARE = 0.1                                   # góp từ bấy nhiêu phần máu của con quái thì có phần thưởng riêng
# ---- quái
WINDUP = {"bite": 0.42, "dash": 0.7, "egg": 0.55, "leaf": 0.6, "fire": 0.7, "ink": 0.6, "stomp": 0.8, "spit": 0.6, "club": 0.62, "spike": 0.85}
REST = {"bite": 0.9, "dash": 1.2, "egg": 1.0, "leaf": 1.1, "fire": 1.0, "ink": 1.0, "stomp": 1.2, "spit": 1.1, "club": 0.95, "spike": 1.1}
SPEEDS = {"egg": 135, "leaf": 88, "ink": 150, "spit": 120}
SKILLS = {"leaf": (0, 210), "fire": (24, 230), "ink": (24, 200), "stomp": (0, 86), "spit": (44, 150), "spike": (0, 270)}      # đòn riêng: khoảng cách ra đòn
MASKED_REST = 2.2                             # đang phân thân làm ba thì mỗi bóng đánh thưa đi bấy nhiêu lần, để người chơi còn nhìn xuống chân
RAGE = 0.5                                    # boss nổi khùng khi còn nửa máu
ART_FIRST, ART_REST, ART_ANGRY_REST = 1.0, 9.0, 6.5      # võ công boss: chờ bao lâu mới tung lần đầu, nghỉ giữa hai lần, lúc nổi khùng
VOLLEY = {"leaf": (3, 4, 0.55), "ink": (4, 6, 0.24), "egg": (3, 5, 0.3), "spit": (1, 1, 0.16)}      # đòn phun: mấy viên, lúc nổi khùng mấy viên, xòe rộng bao nhiêu
REPATH = 0.35                                 # bao lâu tìm lại đường vòng qua tường một lần
FLIGHT = 0.55                                 # quả lửa bay bao lâu thì rơi
FLAME_SECONDS, FLAME_SIZE = 3.0, 20           # vệt lửa cháy trên sàn
RING_SPEED, RING_REACH = 150, 118             # vòng chấn động khi giậm đất
SLOW_SECONDS, SLOW_SPEED = 2.2, 58            # dính mực thì đi chậm
WELCOME = 1.6                                 # boss vừa ra thì đứng nói một câu bấy nhiêu giây rồi mới đánh
MAD, CUT = 0.3, 1.15                          # boss có tên trong data.MAD_ARTS: còn bấy nhiêu phần máu thì cuồng nộ, cả trận đứng lại chờ tranh lướt qua mấy giây
# ---- thú cưng
HELP_REACH = 190                              # quái cách chủ xa hơn chừng này thì thôi không đuổi nữa
RECALL = 260                                  # bị bỏ lại xa hơn chừng này thì hiện ngay cạnh chủ
GUARD_REACH = 110                             # chủ chưa đánh con nào mà có quái đuổi tới gần chừng này thì xông ra
RAM_WIDE, RAM_REACH = 34, 80                  # cú húc thường, chiêu Húc Tung trúng thêm những con cách con đầu tiên bấy nhiêu
FRONT = 3                                     # đứng thấp hơn chân quái mấy pixel để được vẽ phía trước
STUN, THROWN = 1.3, 0.5                       # bị Húc Tung thì quái nhỏ choáng bao lâu, bay trên không bao lâu
# dáng ra đòn: (lấy đà cách mép thân quái bao xa, giây trúng đòn, cả động tác bao lâu, nhảy cao, lao quá con quái bao xa)
MOVES = {"peck": (12, 0.08, 0.2, 3, -8), "bite": (18, 0.14, 0.32, 7, -8), "pounce": (34, 0.2, 0.4, 20, -4), "ram": (44, 0.24, 0.5, 0, 30)}


def _number(value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(value)
    return float(value)


class Foe:
    """Một con quái trong trận chung. Máu và lúc hồi sinh nằm ở `body`, tấm mà engine của mọi người trong trận cùng nhìn vào."""

    def __init__(self, room: "Room", index: int, body: dict):
        """`body` có 0 máu là chưa ra sân, chờ Room.summon gọi."""
        self.room, self.index, self.kind, self.body = room, index, room.breed(body), body
        self.credit: dict[int, int] = {}      # người chơi -> đã đánh bao nhiêu máu
        self.place()

    def arm(self) -> None:
        """Boss phó bản sắp ra sân: bốc một lá bùa, chỉ số đổi theo."""
        self.body["bless"] = data.draw_bless(self.room.rng)
        self.kind = self.room.breed(self.body)

    def enter(self) -> None:
        """Vừa ra sân: quái nhỏ xông vào luôn, boss đứng nói một câu rồi mới đánh."""
        self.state = "rest" if self.kind.boss else "chase"
        self.timer = WELCOME if self.kind.boss else self.timer

    def place(self) -> None:
        """Về tổ, quên hết mọi chuyện."""
        rng = self.room.rng
        self.home = self.goal = self.mark = self.room.home(self.index)
        self.x, self.y = map(float, self.home)
        self.size = self.kind.size * self.percent / 100
        self.route, self.look = [], 0.0       # đang vòng qua những chỗ nào, bao lâu nữa tìm lại đường
        self.state, self.timer, self.way, self.moving = "roam", rng.uniform(0.5, 2), "left", False
        self.move, self.aim, self.push = "", (0.0, 0.0), [0.0, 0.0]
        self.dash_rest, self.skill_rest, self.art_rest = 0.0, rng.uniform(1, 2), ART_FIRST
        self.after, self.done_move = 9.0, ""  # vừa ra đòn xong được bao lâu, đòn gì
        self.lure, self.lurer, self.thrown, self.chill = 0.0, None, 0.0, 0.0
        self.hate: dict[object, float] = {}   # người chơi hoặc thú cưng -> bị ghét bao nhiêu
        self.quarry = None                    # đang nhắm vào ai
        self.landed: set = set()              # cú húc này đã trúng những ai
        self.burns: list[tuple] = []          # (lúc cháy, mã đòn, người đốt)
        self.art = None                       # võ công đang tung (boss_moves.BossMove)
        self.mad = False                      # đã cuồng nộ chưa

    @property
    def percent(self) -> int:
        """Cỡ hình so với hình gốc."""
        return self.room.percent(self.index)

    @property
    def alive(self) -> bool:
        return self.body["hp"] > 0

    @property
    def angry(self) -> bool:
        return self.kind.boss and self.body["hp"] <= self.kind.hp * RAGE

    @property
    def guarded(self) -> bool:
        """Đang có chuông vàng che, tên bắn vào bị bật ra."""
        return bool(self.art and self.art.guarding)

    @property
    def masked(self) -> bool:
        return self.room.rule is not None and self.room.rule.masked(self)

    @property
    def awake(self) -> bool:
        return self.state not in ("roam", "home")

    def gap(self, x: float, y: float) -> float:
        return math.hypot(self.x - x, self.y - y)

    # -------------------------------------------------- đi lại
    def walk(self, dx: float, dy: float) -> bool:
        """Đi một đoạn, trượt dọc vật cản. Trả về False nếu bị chặn hẳn."""
        moved, blocked = False, self.room.blocked
        if dx and not blocked(self.x + dx, self.y):
            self.x, moved = self.x + dx, True
        if dy and not blocked(self.x, self.y + dy):
            self.y, moved = self.y + dy, True
        return moved

    def step(self, goal, speed: float, dt: float) -> float:
        """Tiến về phía `goal`, trả về khoảng cách còn lại."""
        dx, dy = goal[0] - self.x, goal[1] - self.y
        gap = math.hypot(dx, dy)
        if gap > 2:
            pace = min(gap, speed * dt)
            self.moving = self.walk(dx / gap * pace, dy / gap * pace)
            if abs(dx) > 1:
                self.way = "right" if dx > 0 else "left"
        return gap

    def sees(self, who) -> bool:
        return self.room.field.sees((self.x, self.y), (who.x, who.y))

    def travel(self, goal, speed: float, dt: float) -> None:
        """Tới `goal`; ở phó bản thì biết vòng qua tường và đồ vật."""
        room, here = self.room, (self.x, self.y)
        if not room.winding or room.field.clear(here, goal, -1):
            self.route = []
            self.step(goal, speed, dt)
            return
        self.look -= dt
        if self.look <= 0:
            self.route, self.look = room.field.path(here, goal), REPATH
        while self.route and self.gap(*self.route[0]) < 5:
            self.route.pop(0)
        self.step(self.route[0] if self.route else goal, speed, dt)

    def stance(self, who) -> tuple[float, float]:
        """Chỗ nên đứng để đánh `who`: sát bên, boss có tấm hình riêng thì cách một thân, bên này vướng thì sang bên kia."""
        if self.kind.sheet:
            x, y = beast.stand(self, who.x, who.y)
            for spot in ((x, y), (2 * who.x - x, y)):
                if not self.room.blocked(*spot):
                    return spot
        return who.x, who.y

    # -------------------------------------------------- suy nghĩ
    def choose_quarry(self):
        """Đuổi thú cưng vừa sủa mình; không thì ai (hoặc thú cưng nào) đánh đau nhất; chưa ai đánh thì người ở gần nhất."""
        people = [who for who in self.room.players.values() if who.hunted]
        if self.lure > 0 and self.lurer and self.lurer.standing and self.lurer.owner in people:
            return self.lurer
        if not people:
            return None
        crowd = people + [who.pet for who in people if who.pet.standing]
        worst = max(crowd, key=lambda who: self.hate.get(who, 0.0))
        if self.hate.get(worst, 0.0) > 0:
            return worst
        if self.awake and self.quarry in people:
            return self.quarry
        if self.room.field.walls:                         # có tường thì ai đang thấy được mới đáng để ý
            people = [who for who in people if self.sees(who)] or people
        return min(people, key=lambda who: self.gap(who.x, who.y))

    def live(self, dt: float) -> None:
        kind, room, rng = self.kind, self.room, self.room.rng
        self.moving = False
        self.after += dt
        self.timer -= dt
        for name in ("lure", "thrown", "chill", "dash_rest", "skill_rest"):
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        if self.art:
            self.art.update(dt)
            if self.art and self.art.t >= self.art.long:
                self.art, self.art_rest = None, ART_ANGRY_REST if self.angry else ART_REST
                self.state, self.timer = "rest", 0.7
            return
        if kind.boss:
            self.art_rest = max(0.0, self.art_rest - dt)
        if any(self.push):
            self.walk(self.push[0] * dt, self.push[1] * dt)
            fade = max(0.0, 1 - dt * 9)
            self.push = [value * fade if abs(value) > 4 else 0.0 for value in self.push]
        who = self.quarry = self.choose_quarry()
        gap = self.gap(who.x, who.y) if who else math.inf
        speed = kind.speed * (1.35 if self.angry else 1)
        if self.chill > 0:
            speed *= (1 + data.CHILL[1]) / 2 if kind.boss else data.CHILL[1]
        if room.rule and (room.rule.guide(self, dt) or self.state in ("roam", "chase") and room.rule.steer(self, speed, dt)):
            return
        sees = who is not None and self.sees(who)
        if self.state == "roam":
            if gap < kind.sight and sees or room.loose and who:
                self.state = "chase"
                if kind.boss:
                    room.tell({"kind": "say", "foe": self.index})
            elif self.timer <= 0 and self.step(self.goal, speed * 0.5, dt) <= 2 or self.timer < -4:
                self.timer = rng.uniform(1, 3.5)
                self.goal = (self.home[0] + rng.uniform(-32, 32), self.home[1] + rng.uniform(-18, 18))
        elif self.state == "home":
            self.travel(self.home, speed * 1.3, dt)
            if self.gap(*self.home) <= 6 or self.timer <= 0:
                self.state, self.timer = "roam", 1.0
        elif self.state == "chase":
            if who is None or self.gap(*self.home) > room.field.leash or kind.tame and gap > data.PIG_FAR:
                self.state, self.timer, self.hate = "home", 7, {}
            elif kind.art in ARTS and self.body["hp"] <= kind.hp * data.BOSS_ART_HP and self.art_rest <= 0 and gap < 190 and sees and not self.masked:
                self.art = ARTS[kind.art](self, who)
            elif move := self.choose_move(gap) if sees else "":
                self.wind_up(move, who)
            else:
                self.travel(self.stance(who), speed, dt)
        elif self.state == "windup":
            if self.timer <= 0:
                self.unleash(who, gap)
        elif self.state == "dash":
            pace = 250 * dt
            self.moving = True
            clear = self.walk(self.aim[0] * pace, self.aim[1] * pace)
            for victim in room.victims():
                if victim not in self.landed and self.gap(victim.x, victim.y) < self.size + 12:
                    self.landed.add(victim)
                    victim.hit(self, "dash")
            if self.timer <= 0 or not clear:
                self.rest("dash")
        elif self.timer <= 0:                             # rest
            self.state = "chase"

    def choose_move(self, gap: float) -> str:
        """Chọn đòn theo khoảng cách; trả về rỗng nếu còn phải lại gần."""
        moves, sheet = self.kind.moves, self.kind.sheet
        skills = [] if self.masked else [move for move in moves if move in SKILLS and SKILLS[move][0] <= gap <= SKILLS[move][1] + (20 if sheet else 0)]
        if skills and self.skill_rest <= 0:
            return self.room.rng.choice(skills)
        if sheet:                                         # không cắn sát thân mà bổ chùy, vồ vào vùng trước mặt
            return "club" if "club" in moves and beast.in_reach(self, self.quarry.x, self.quarry.y) else ""
        if gap <= self.size + 14:
            return "bite"
        if "dash" in moves and self.dash_rest <= 0 and 46 < gap < 130:
            return "dash"
        return "egg" if "egg" in moves and 55 < gap < 170 and self.timer < -0.25 else ""

    def wind_up(self, move: str, who) -> None:
        dx, dy = who.x - self.x, who.y - self.y
        length = max(1.0, math.hypot(dx, dy))
        self.state, self.move, self.aim, self.landed = "windup", move, (dx / length, dy / length), set()
        self.timer, self.mark = WINDUP[move] * (0.75 if self.angry else 1), (who.x, who.y)
        self.way = "right" if dx > 0 else "left"
        if self.kind.boss and move != "bite" and self.room.rng.random() < 0.4:
            self.room.tell({"kind": "say", "foe": self.index})

    def unleash(self, who, gap: float) -> None:
        room, move = self.room, self.move
        self.after, self.done_move = 0.0, move
        room.tell({"kind": "move", "foe": self.index, "move": move})
        if move == "dash":
            self.state, self.timer, self.dash_rest = "dash", 0.55, 4.0 if not self.angry else 2.6
            return
        if self.kind.sheet:                               # đòn nào cũng bổ xuống trước mặt
            self.smash(beast.front(self), move)
        if move == "bite":
            if who and gap <= self.size + 20:
                who.hit(self, "bite")
        elif move == "stomp":
            room.rings.append({"x": self.x, "y": self.y, "size": 10.0, "foe": self, "hit": set()})
        elif move == "spike":
            for spot in beast.spikes(self):
                self.smash((*spot, *beast.SPIKE_SIZE), move, False)
        elif move == "fire":                              # ném tới chỗ người bị nhắm đứng lúc lấy đà, nổi khùng thì thêm hai quả hai bên
            for dx, dy in ((0, 0), (-46, 20), (46, -20))[:3 if self.angry else 1]:
                room.shots.append({"kind": "flame", "foe": self, "pet": None, "x": self.x, "y": self.y, "vx": 0.0, "vy": 0.0, "age": 0.0,
                                   "from": (self.x, self.y), "goal": (self.mark[0] + dx, self.mark[1] + dy)})
        elif who and move in VOLLEY:
            few, many, spread = VOLLEY[move]
            count = 3 if self.kind.id in ("oc", "oc_bd") else many if self.angry else few      # ốc phun ba giọt
            speed, angle = SPEEDS[move], math.atan2(who.y - self.y, who.x - self.x)
            for i in range(count):
                turn = angle + (i - (count - 1) / 2) * spread
                room.shots.append({"kind": move, "foe": self, "pet": who if isinstance(who, Companion) else None, "x": self.x, "y": self.y, "left": 240.0 if move == "leaf" else 210.0,
                                   "vx": math.cos(turn) * speed, "vy": math.sin(turn) * speed})
        if move in SKILLS:
            self.skill_rest = (1.9 if self.angry else 2.8) if self.kind.boss else 2.6
        self.rest(move)

    def smash(self, area: tuple, move: str, walls: bool = True) -> None:
        """Đòn diện rộng: ai đứng trong vùng `area` thì trúng. `walls`: tường che được."""
        for victim in self.room.victims():
            if beast.inside(area, victim.x, victim.y) and (not walls or self.sees(victim)):
                victim.hit(self, move)

    def rest(self, move: str) -> None:
        if move == "dash":                                # húc xong thì hất nanh
            self.after, self.done_move = 0.0, move
        self.state, self.timer = "rest", REST[move] * (MASKED_REST if self.masked else 0.65 if self.angry else 1)

    # -------------------------------------------------- bị đánh
    def struck(self, who, hit: dict, x: float, y: float, knock: float, base: float = 0) -> None:
        """Vừa trúng đòn của `who` đứng ở (x, y): tỉnh giấc, bị đẩy lùi. `base`: sức đẩy gốc của vũ khí, mạnh thì lỡ đòn đang lấy đà."""
        self.hate[who] = self.hate.get(who, 0.0) + hit["damage"] * (data.PET_THREAT if isinstance(who, Companion) else 1)
        length = max(1.0, self.gap(x, y))
        force = knock * (0.08 if self.kind.sheet else 0.25 if self.kind.npc else 1) * 9
        self.push = [(self.x - x) / length * force, (self.y - y) / length * force]
        if self.kind.tame and not self.awake and self.room.rng.random() >= self.kind.tame:      # thú hiền: phần nhiều chỉ giật mình chạy ra xa
            self.state, self.timer, self.hate = "roam", 0.0, {}
            self.goal = self.x + (self.x - x) / length * 40, self.y + (self.y - y) / length * 24
        elif not self.awake:
            self.state = "chase"
        elif self.state == "windup" and abs(base) >= 18 and not self.kind.boss:
            self.state, self.timer = "rest", 0.3
        self.chill = max(self.chill, hit.get("chill", 0.0))
        if self.room.rule:
            self.room.rule.struck(self)

    def taunt(self, pet: "Companion", seconds: float) -> None:
        """Nghe chó sủa: bỏ đòn đang lấy đà, quay sang đuổi nó."""
        self.lure, self.lurer = seconds, pet
        if self.state == "windup":
            self.state = "chase"

    def throw(self) -> None:
        """Bị nghé hất tung: lỡ đòn, rơi xuống rồi còn choáng một lúc."""
        self.thrown, self.state, self.timer = THROWN, "rest", STUN

    def view(self) -> dict:
        return {"x": round(self.x, 2), "y": round(self.y, 2), "hp": self.body["hp"], "state": self.state, "timer": round(self.timer, 3), "way": self.way,
                "moving": self.moving, "move": self.move, "aim": list(self.aim), "mark": list(self.mark), "after": round(self.after, 3), "done": self.done_move,
                "mad": self.mad, "chill": round(self.chill, 3), "thrown": round(self.thrown, 3), "lure": round(self.lure, 3), "burning": bool(self.burns),
                "art": self.art.view() if self.art else None, **({"kind": self.body["kind"], "rank": self.body["rank"], "bless": self.body.get("bless", "")} if self.room.loose else {})}


class Companion:
    """Thú cưng của một người chơi: tự chọn quái chủ đang đánh, chạy tới cắn rồi chạy về. Máu, độ no, sát thương nằm ở engine của chủ."""

    def __init__(self, owner: "Player"):
        self.owner = owner
        self.kind = owner.engine.stats.pet
        self.x, self.y, self.way, self.hop, self.moving = owner.x + 18, owner.y + 1, "left", 0.0, False
        self.free, self.shy, self.fallen = False, False, False      # đang tự đi đánh, đang lùi về vì yếu máu, đang gục
        self.foe: Foe | None = None
        self.t: float | None = None           # đang diễn một động tác được bao lâu
        self.plan, self.blow, self.done = (0.0, 0.0, 0.0, "back"), self.bite, False
        self.start = self.goal = (0.0, 0.0)

    @property
    def room(self) -> "Room":
        return self.owner.room

    @property
    def body(self) -> dict:
        return self.owner.hunt["body"]

    @property
    def standing(self) -> bool:
        return self.kind is not None and not self.owner.gone and not self.body["down"]

    @property
    def hungry(self) -> bool:
        return self.owner.engine.state.pet_fed(self.kind.id) <= 0

    # -------------------------------------------------- trúng đòn
    def hit(self, foe: Foe, move: str) -> bool:
        if not self.standing or self.owner.shield > 0 or self.body["safe"] > self.room.time:
            return False
        result = self.room.act(self.owner, "pet_hurt", foe=foe.index, move=move)
        if not result.ok:
            return False
        self.room.tell({"kind": "pet_hurt", "who": self.owner.id, **result.payload})
        if result.payload["down"]:
            self.drop()
        return True

    def drop(self) -> None:
        """Vừa bị đánh gục: nằm lại tại chỗ, quái thôi để ý tới nó."""
        self.foe, self.t, self.free, self.hop, self.moving, self.fallen = None, None, True, 0.0, False, True
        for other in self.room.foes:
            other.hate.pop(self, None)
            if other.lurer is self:
                other.lure = 0.0

    # -------------------------------------------------- cập nhật
    def update(self, dt: float) -> None:
        kind = self.owner.engine.stats.pet
        if kind is not self.kind:                         # vừa đổi hoặc cất thú cưng giữa trận
            self.kind, self.foe, self.t = kind, None, None
            self.release()
        if self.body["down"]:
            self.free, self.fallen = True, True
            return
        if self.fallen:
            self.fallen = False
            self.beside()
        if kind is None:
            return
        self.shy = self.owner.engine._pet_part() < data.PET_FLEE[1 if self.shy else 0]
        if self.t is not None:
            self.leap(dt)
            return
        self.foe = None if self.hungry or self.shy else self.pick()
        owner = self.owner
        if self.foe:
            self.chase(dt)
        elif math.hypot(self.x - owner.x, self.y - owner.y) > RECALL:
            self.beside()
        elif self.free and self.run((owner.x, owner.y), dt) < 40:
            self.release()
        if not self.free:
            self.follow(dt)

    def follow(self, dt: float) -> None:
        """Chạy theo sau lưng chủ."""
        owner = self.owner
        dx, dy = owner.x + (24 if owner.way == "left" else -24) - self.x, owner.y + 1 - self.y
        gap = math.hypot(dx, dy)
        if gap > 160:
            self.x, self.y = self.x + dx, self.y + dy
        self.moving = 3 < gap <= 160 and (owner.moving or gap > 8)
        if self.moving:
            pace = min(gap, max(40, gap * 4) * dt)
            self.x, self.y = self.x + dx / gap * pace, self.y + dy / gap * pace
            if abs(dx) > 1:
                self.way = "right" if dx > 0 else "left"

    def beside(self) -> None:
        owner = self.owner
        self.x, self.y = owner.x + (24 if owner.way == "left" else -24), owner.y + 1
        self.release()
        self.room.tell({"kind": "puff", "x": self.x, "y": self.y - 3})

    def release(self) -> None:
        self.free, self.hop = False, 0.0

    def settle(self) -> None:
        """Chủ vừa được đưa sang chỗ khác: bỏ dở mọi việc, về đứng cạnh chủ."""
        self.foe, self.t, self.fallen = None, None, False
        self.release()

    def pick(self) -> Foe | None:
        """Con chủ vừa đánh hoặc đang nhắm; chưa có thì con đang đuổi tới gần chủ nhất."""
        owner = self.owner
        if owner.shield > 0:
            return None
        for foe in (owner.target, owner.prey):
            if isinstance(foe, Player) and self.room.refuse(owner, foe) or isinstance(foe, Foe) and not self.fits(foe):
                continue                                  # người vừa đánh nhau xong, nay không được đánh nữa; quái khuất sau tường
            if foe and foe.alive and not foe.masked and (foe is owner.prey or foe.awake) and foe.gap(owner.x, owner.y) <= HELP_REACH:
                return foe
        return next((foe for foe in self.room.near(owner.x, owner.y, GUARD_REACH) if foe.awake and not foe.masked and self.fits(foe)), None)      # đang phân thân thì nó không chỉ hộ con thật

    def fits(self, foe: Foe) -> bool:
        """Con này thú cưng thấy được và luật của phó bản cho nó đánh."""
        return self.room.field.sees((self.owner.x, self.owner.y), (foe.x, foe.y)) and not (self.room.rule and not self.room.rule.fair(foe))

    def run(self, goal, dt: float) -> float:
        """Chạy về phía `goal`, trả về khoảng cách còn lại trước khi chạy."""
        dx, dy = goal[0] - self.x, goal[1] - self.y
        gap = math.hypot(dx, dy)
        self.moving = gap > 2
        if self.moving:
            pace = min(gap, self.kind.speed * dt)
            self.x, self.y = self.x + dx / gap * pace, self.y + dy / gap * pace
            if abs(dx) > 1:
                self.way = "right" if dx > 0 else "left"
        return gap

    def chase(self, dt: float) -> None:
        foe = self.foe
        self.free = True
        room, hit, long, high, past = MOVES[self.kind.style]
        side = 1 if self.x > foe.x else -1                # luôn đánh từ bên hông và đứng trước con quái, khỏi bị nó che mất
        if self.run((foe.x + side * (foe.size + room), foe.y + FRONT), dt) > 6:
            return
        self.moving, self.way = False, "left" if side > 0 else "right"
        if self.owner.hunt["pet_ready"] - self.room.time <= hit:      # nhảy sớm một chút để đòn chạm đúng lúc hồi xong
            self.play((hit, long, high, "through" if past > 0 else "back"), self.bite, (foe.x + side * (-foe.size - past if past > 0 else foe.size + past), foe.y + FRONT))
            if self.kind.style == "ram":
                self.room.tell({"kind": "puff", "x": self.x, "y": self.y - 3})

    def play(self, plan: tuple, blow, goal) -> None:
        self.t, self.done, self.start, self.plan, self.blow, self.goal, self.free = 0.0, False, (self.x, self.y), plan, blow, goal, True

    def leap(self, dt: float) -> None:
        """Lao vào, chạm thì trúng. back: bật lùi về chỗ lấy đà, through: chạy xuyên qua, stay: đứng lại ở đó."""
        hit, long, high, way = self.plan
        self.t += dt
        if self.t >= hit and not self.done:
            self.done = True
            self.blow()
        k = min(1.0, self.t / (long if way == "through" else hit))
        if way == "back" and self.t >= hit:
            k = max(0.0, 1 - (self.t - hit) / (long - hit))
        self.x = self.start[0] + (self.goal[0] - self.start[0]) * k
        self.y = self.start[1] + (self.goal[1] - self.start[1]) * k
        self.hop, self.moving = high * math.sin(math.pi * min(1.0, self.t / long)), True
        if self.t >= long:
            self.t, self.hop, self.moving = None, 0.0, False

    def bite(self) -> None:
        room, owner, first, kind = self.room, self.owner, self.foe, self.kind
        if first is None or not first.alive or owner.gone or owner.shield > 0:
            return
        if isinstance(first, Player):
            room.nip(owner, first)
            return
        foes = [first]
        if kind.targets > 1:
            foes += [foe for foe in room.near(first.x, first.y, RAM_WIDE) if foe is not first and not foe.masked][:kind.targets - 1]
        result = room.act(owner, "pet_strike", targets=[foe.index for foe in foes])
        if result.ok:
            x, y = self.start
            for hit in result.payload["hits"]:
                room.foes[hit["foe"]].struck(self, hit, x, y, kind.knock)
            room.show(owner, result.payload["hits"], x, y, kind.knock, pet=True)

    # -------------------------------------------------- chiêu riêng
    def call(self) -> float:
        """Chủ bấm R. Trả về giây hồi chiêu."""
        room, owner, kind = self.room, self.owner, self.kind
        if room.bout:
            owner.ready()
        owner.engine._ready_pet()                         # đang gục, đói lả hay không dắt theo con nào thì báo lỗi ngay
        skill = data.PET_SKILLS[kind.id]
        if owner.hunt["pet_rest"] - room.time > 0.05 or self.t is not None and self.blow != self.bite and not self.done:
            raise RuleError(f"{skill.name} chưa hồi chiêu.")
        foes = self.marks(skill)
        if skill.targets and not foes:
            raise RuleError("Không có quái nào ở gần.")
        blow = lambda: self.send(skill, foes)             # noqa: E731
        if kind.style in ("peck", "bite"):                # đứng tại chỗ gáy hoặc sủa
            self.play((0.3, 0.6, 9, "stay"), blow, (self.x, self.y))
            return skill.rest
        first = foes[0]
        dx, dy = first.x - self.x, first.y + FRONT - self.y
        self.way = "right" if dx >= 0 else "left"
        if kind.style == "pounce":
            self.play((0.32, 0.5, 44, "stay"), blow, (first.x - (1 if dx >= 0 else -1) * first.size, first.y + FRONT))
            return skill.rest
        gap = max(1.0, math.hypot(dx, dy))                # húc xuyên qua con chính thêm một đoạn
        long = min(0.6, 0.2 + gap / 420)
        self.play((long * gap / (gap + 60), long, 0, "through"), blow, (self.x + dx * (1 + 60 / gap), self.y + dy * (1 + 60 / gap)))
        return skill.rest

    def marks(self, skill) -> list[Foe]:
        """Những con sẽ trúng chiêu, con chính đứng đầu."""
        room, owner = self.room, self.owner
        near = [foe for foe in room.near(owner.x, owner.y, skill.reach) if not foe.masked]
        if self.kind.style == "peck" or not near:
            return []
        if self.kind.style == "bite":
            return [foe for foe in near if not foe.kind.boss and foe.awake][:skill.targets]
        picked = self.pick()
        if picked is None and not self.fits(near[0]):     # đàn chuột chữ: chưa ai đánh trúng con đúng thì thú cưng không mách
            return []
        first = picked if picked in near else near[0]
        return [first, *(foe for foe in room.near(first.x, first.y, RAM_REACH) if foe is not first and not foe.masked)][:skill.targets]

    def send(self, skill, foes: list[Foe]) -> None:
        """Tới lúc chiêu có hiệu lực."""
        room, owner, foes, (x, y) = self.room, self.owner, [foe for foe in foes if foe.alive], self.start
        if owner.gone or owner.shield > 0 or skill.targets and not foes:      # quái chết trước khi chiêu tới thì không tính hồi chiêu
            return
        result = room.act(owner, "pet_skill", targets=[foe.index for foe in foes])
        if not result.ok:
            owner.news.append({"kind": "note", "text": result.message})
            return
        loot = result.payload
        for index in loot["lure"]:
            room.foes[index].taunt(self, loot["hold"])
        for hit in loot["hits"]:
            foe = room.foes[hit["foe"]]
            foe.struck(self, hit, x, y, self.kind.knock * 2)
            if self.kind.style == "ram" and foe.alive and not foe.kind.boss:
                foe.throw()
        room.tell({"kind": "pet_skill", "who": owner.id, "style": self.kind.style, "gain": loot.get("gain", 0)})
        room.show(owner, loot["hits"], x, y, self.kind.knock * 2, pet=True, skill=True)

    def view(self) -> dict:
        hunt, time = self.owner.hunt, self.room.time
        return {"x": round(self.x, 2), "y": round(self.y, 2), "way": self.way, "hop": round(self.hop, 2), "moving": self.moving, "free": self.free, "shy": self.shy,
                "part": self.owner.engine._pet_part(), "asleep": max(0.0, hunt["body"]["down"] - time) if hunt["body"]["down"] else 0.0,
                "cool": max(0.0, hunt["pet_ready"] - time), "rest": max(0.0, hunt["pet_rest"] - time)}


class Player:
    """Một người chơi đang ở trong trận chung."""

    def __init__(self, room: "Room", number: int, engine):
        self.room, self.id, self.engine, self.hunt = room, number, engine, engine._hunt
        self.x, self.y = map(float, room.field.spawn)
        self.way, self.moving, self.gone = "left", False, False
        self.paused, self.bot = False, False  # đang mở cửa sổ; do máy điều khiển
        self.bank, self.leap, self.leap_until = 0.0, 0.0, 0.0       # còn được đi bao xa; quãng lướt vừa được cho và nó hết hạn lúc nào
        self.roll, self.roll_ready, self.art, self.art_until = 0.0, 0.0, "", 0.0      # lăn, tung chiêu tới lúc nào
        self.slow = 0.0                       # dính mực tới lúc nào
        self.shield, self.stage = 0.0, (0.0, 0.0)      # còn diễn kết liễu bao lâu, quanh chỗ nào
        self.fell: tuple | None = None        # boss vừa hạ, chờ kết liễu: (x, y, hết hạn lúc nào)
        self.target: Foe | None = None        # con đang được nhắm
        self.prey: Foe | None = None          # con vừa đánh trúng
        # ---- đánh nhau với người
        self.grudge: dict[int, float] = {}    # ai vừa đánh mình -> được trả đòn tới lúc nào
        self.heat = self.clash_at = -1e9      # còn tính là đang đánh nhau tới lúc nào, lần cuối đánh hoặc bị đánh
        self.cover, self.blows = 0.0, []      # được che tới lúc nào, những lúc vừa trúng đòn thường
        self.cold = self.warm = 0.0           # đi chậm vì hàn khí tới lúc nào, tới lúc nào mới bị lạnh lại được
        self.sores: list[tuple] = []          # vết cháy: (lúc cháy, phần máu, người đốt)
        self.moves = 0                        # bộ luật đã tự đặt mình sang chỗ khác mấy lần, xem put
        self.news: list[dict] = []            # những chuyện vừa xảy ra, chờ máy người chơi tới lấy
        self.last: dict = {}                  # bản chụp cuối cùng trước khi rời trận
        self.pet = Companion(self)

    @property
    def hunted(self) -> bool:
        """Quái có nhắm tới người này không: đứng sát cổng, đang kết liễu boss thì không."""
        return not self.gone and self.shield <= 0 and self.x > self.room.field.safe_x

    # ---- những thứ quái cũng có, để đòn đánh và thú cưng nhắm vào người y như nhắm vào quái
    size, masked, guarded, awake = 12, False, False, False

    @property
    def index(self) -> int:
        return data.RIVAL + self.id

    @property
    def alive(self) -> bool:
        return not self.gone

    def gap(self, x: float, y: float) -> float:
        return math.hypot(self.x - x, self.y - y)

    @property
    def heated(self) -> bool:
        return self.heat > self.room.time or self.on_stage

    @property
    def pace(self) -> float:
        """Đang đi bộ được nhanh cỡ nào. Bùa Ngựa không tính khi bật PK, đang đánh người và ở Đấu Trường."""
        time = self.room.time
        if self.slow > time:
            return SLOW_SPEED
        if self.cold > time:
            return SPEED * data.PK_COLD[1]
        if night := self.hunt["night"]:                    # bùa Thần Hành
            return SPEED * (1 + self.engine.stats.boon("ngua")) * (1 + night.worth("than_hanh") / 100)
        return SPEED if self.engine.pk or self.heated or self.room.bout else SPEED * (1 + self.engine.stats.boon("ngua"))

    @property
    def on_stage(self) -> bool:
        """Đang ở trên sàn Đấu Trường, chưa phân thắng bại."""
        return self.room.bout is not None and self.room.bout.fights(self)

    def calm(self) -> None:
        """Quên hết chuyện đánh nhau: hết bị thương, hết thù, đi đâu cũng được."""
        self.heat = self.clash_at = -1e9
        self.cover = self.cold = self.warm = self.roll = self.roll_ready = self.art_until = self.slow = 0.0
        self.grudge, self.blows, self.sores, self.target, self.prey = {}, [], [], None, None

    # -------------------------------------------------- ý định của người chơi
    def step(self, cmd) -> dict:
        """Máy người chơi báo đang ở đâu. Đi quá nhanh thì chỉ được tới chừng nào kịp, xuyên vật cản thì đứng yên chỗ cũ."""
        x, y, room = _number(cmd["x"]), _number(cmd["y"]), self.room
        mark = cmd.get("mark")
        whole = isinstance(mark, int) and not isinstance(mark, bool)
        self.target = room.foes[mark] if whole and 0 <= mark < len(room.foes) else room.players.get(mark - data.RIVAL) if whole and mark >= data.RIVAL else None
        if cmd.get("way") in ("left", "right"):
            self.way = cmd["way"]
        if cmd.get("moves", self.moves) != self.moves:    # tin gửi đi trước khi biết mình vừa bị đặt sang chỗ khác: chỗ đứng cũ, bỏ qua
            return {"x": self.x, "y": self.y}
        far = math.hypot(x - self.x, y - self.y)
        self.moving = far > 0.2
        if self.shield > 0 and math.hypot(x - self.stage[0], y - self.stage[1]) <= FINISH_NEAR and not room.field.blocked(x, y):
            self.x, self.y = x, y                         # đang diễn kết liễu thì được lướt quanh boss
        elif far > 0:
            leap = self.leap if self.leap_until > room.time else 0.0
            pace = min(far, self.bank + leap)
            goal = (self.x + (x - self.x) * pace / far, self.y + (y - self.y) * pace / far) if pace < far else (x, y)
            if not room.field.blocked(*goal) and room.field.clear((self.x, self.y), goal):
                self.x, self.y = goal
                self.leap = max(0.0, leap - max(0.0, pace - self.bank))
                self.bank = max(0.0, self.bank - pace)
        return {"x": self.x, "y": self.y}

    def put(self, x: float, y: float) -> None:
        """Bộ luật tự đặt mình sang chỗ khác: lên sàn, xuống khán đài, tỉnh dậy ở cổng vườn."""
        self.bank = self.leap = 0.0
        self.moves += 1
        self.room.stand(self, x, y)
        self.news.append({"kind": "moved", "x": self.x, "y": self.y})

    def jump(self, far: float, seconds: float) -> None:
        self.leap, self.leap_until = far * GRACE + 16, self.room.time + seconds + 0.3

    def ready(self) -> None:
        """Chưa ra đòn được thì báo lỗi."""
        if self.room.bout and not (self.on_stage and self.room.bout.phase == "fight"):
            raise RuleError("Chờ hiệu lệnh đã." if self.on_stage else "Khán giả thì chỉ xem thôi.")
        if self.shield > 0 or self.art_until - self.room.time > 0.05:
            raise RuleError("Chưa kịp lấy đà.")

    def dodge(self) -> None:
        """Lăn một đoạn ngắn, trong lúc lăn không trúng đòn."""
        time = self.room.time
        if self.roll_ready - time > 0.05 or self.shield > 0 or self.art_until > time:
            raise RuleError("Chưa kịp né tiếp.")
        self.roll, self.roll_ready = time + ROLL_SECONDS, time + (data.PK_ROLL_REST if self.heated else ROLL_REST)
        self.jump(ROLL_SPEED * ROLL_SECONDS, ROLL_SECONDS)

    def cast(self, art: str, foe=None) -> None:
        """Võ công vừa được engine cho phép. `foe`: số của mục tiêu máy người chơi đang ngắm, chỉ để người khác vẽ cho đúng hướng."""
        self.art, self.art_until = art, self.room.time + ART_LOCKS[art]
        self.room.tell({"kind": "cast", "who": self.id, "art": art, "weapon": self.engine.stats.art_arm(art), "foe": foe if isinstance(foe, int) and not isinstance(foe, bool) else -1}, but=self)
        if art in LEAPS:
            self.jump(LEAPS[art], ART_LOCKS[art])

    def finish(self, weapon: str = "") -> None:
        """Bấm kết liễu boss vừa hết máu: được đứng quanh boss và không ai đánh được trong lúc diễn."""
        if not self.fell or self.fell[2] < self.room.time or self.shield > 0:
            raise RuleError("Không có boss nào để kết liễu.")
        self.shield, self.stage, self.fell = RIFT_SECONDS if weapon in data.BLADES else FINISH_SECONDS, self.fell[:2], None      # mỗi boss chỉ được một lần

    def check(self, shot: dict, targets: list) -> list:
        """Trong những con máy người chơi bảo là trúng, giữ lại những con đòn này với tới được."""
        time = self.room.time
        if self.shield > 0 or time < shot["begun"] + shot["soon"] - EARLY:
            raise RuleError("Đòn chưa tới nơi.")
        reached, fooled = [], False
        for index in targets:
            foe = self.room.mark(index)
            if isinstance(foe, Player):
                reach = min(shot["reach"], data.PK_REACH) if shot["kind"] == "hit" else shot["reach"]
                if not self.room.refuse(self, foe) and min(foe.gap(*shot["spot"]), foe.gap(self.x, self.y)) <= reach + foe.size + SLACK:
                    reached.append(index)
                continue
            if foe.guarded and shot["kind"] == "hit" and data.WEAPONS[shot["weapon"]].style == "arrow":
                continue                                  # Kim Chung Tráo đỡ hết tên
            if any(foe.gap(*spot) <= shot["reach"] + foe.size + SLACK and self.room.field.sees(spot, (foe.x, foe.y)) for spot in (shot["spot"], (self.x, self.y))):
                if self.room.rule and self.room.rule.fake(foe):
                    fooled = True                         # đánh nhầm bóng trong gương: đòn mất, gương vỡ vào người
                    if foe.alive:
                        self.room.rule.shatter(self, foe)
                else:
                    reached.append(index)
        if not reached and not fooled:
            raise RuleError("Đòn đánh không tới.")
        return reached

    def around(self, shot: dict) -> list[int]:
        """Những con một đòn diện rộng với tới được, kể cả con máy người chơi không báo là trúng."""
        return [foe.index for foe in self.room.near(self.x, self.y, shot["reach"] + SLACK)] if "reach" in shot and shot.get("targets", 1) > 1 else []

    def shot(self, weapon: str, art: str = "", combo: int = 0, foe=None) -> dict:
        """Những điều bộ luật cần nhớ về đòn vừa ra để lát nữa xét trúng hay hụt."""
        kind = data.WEAPONS[weapon]
        if art:
            soon, reach, knock = ART_HITS[art], ART_REACH[art], data.ARTS[art].knock
        else:
            soon = HITS["blade"][combo] if kind.style == "blade" else HITS.get(kind.style, 0.12)
            reach = kind.reach + {"arrow": PIERCE if kind.targets > 1 else 0, "fire": SPLASH}.get(kind.style, 6)
            knock = round(kind.knock * (1.8 if combo == 2 else 0.6)) if kind.style == "blade" else kind.knock
            self.room.tell({"kind": "swing", "who": self.id, "weapon": weapon, "way": self.way, "foe": foe.index if foe else -1}, but=self)
        return {"begun": self.room.time, "soon": soon, "reach": reach, "knock": knock, "spot": (self.x, self.y)}

    # -------------------------------------------------- trúng đòn
    def hit(self, foe: Foe, move: str) -> bool:
        time, hunt = self.room.time, self.hunt
        if self.gone or self.shield > 0 or hunt["safe"] > time:
            return False
        if self.art_until > time or self.roll > time:
            hunt["safe"] = time + (0.3 if self.art_until > time else 0.25)
            if self.art_until <= time or self.art == "khinh_cong":
                self.news.append({"kind": "dodged"})
            return False
        result = self.room.act(self, "hurt", foe=foe.index, move=move)
        if result.ok:
            if move == "ink":
                self.slow = time + SLOW_SECONDS
            self.news.append({"kind": "hurt", "move": move, "message": result.message, **result.payload})
            if result.payload["fallen"]:
                self.room.leave(self)
            elif result.payload["home"]:
                self._wake_home()
        return result.ok

    def _wake_home(self) -> None:
        """Vườn Quýt: heo húc choáng thì tỉnh dậy ở cổng vườn, đàn heo thôi đuổi."""
        self.put(*self.room.field.spawn)
        for foe in self.room.foes:
            foe.hate.pop(self, None)
            foe.hate.pop(self.pet, None)
            if foe.quarry in (self, self.pet):
                foe.quarry = None
                if foe.alive and foe.awake:
                    foe.state, foe.timer = "home", 7

    # -------------------------------------------------- gửi về máy người chơi
    def read(self) -> dict:
        """Bản chụp trận đánh lúc này kèm những chuyện mới xảy ra; toàn số, chữ và danh sách nên gửi qua mạng được."""
        if not self.gone:
            room, hunt, time = self.room, self.hunt, self.room.time
            self.last = {
                "time": round(time, 3),
                "me": {"x": self.x, "y": self.y, "moves": self.moves, "hp": hunt["hp"], "qi": hunt["qi"], "safe": max(0.0, hunt["safe"] - time, self.cover - time), "slow": max(0.0, self.slow - time),
                       "pk": self.engine.pk, "heat": max(0.0, self.heat - time, float(self.on_stage)), "cold": max(0.0, self.cold - time)},
                "pet": self.pet.view(),
                "foes": [foe.view() for foe in room.foes],
                "shots": [{"kind": shot["kind"], "foe": shot["foe"].index, "x": round(shot["x"], 1), "y": round(shot["y"], 1), "vx": round(shot["vx"], 1), "vy": round(shot["vy"], 1),
                           "age": round(shot.get("age", 0.0), 3)} for shot in room.shots],
                "flames": [{"x": round(flame["x"], 1), "y": round(flame["y"], 1), "foe": flame["foe"].index, "left": round(flame["left"], 2)} for flame in room.flames],
                "rings": [{"x": round(ring["x"], 1), "y": round(ring["y"], 1), "foe": ring["foe"].index, "size": round(ring["size"], 1)} for ring in room.rings],
                "rule": room.rule.view(self) if room.rule else None,
                "bout": room.bout.view(self) if room.bout else None,
                "mates": [who.mate(self) for who in room.players.values() if who is not self]}
        news, self.news = self.news, []
        return {**self.last, "news": copy.deepcopy(news)}

    def mate(self, viewer: "Player") -> dict:
        """Những gì người khác được biết về mình. `open`: người đang xem có được đánh mình không."""
        state, pet = self.engine.state, self.pet
        return {"id": self.id, "tag": self.engine.tag, "name": state.name, "level": state.level, "look": {**state.equipped, "pet": state.pet_skin(pet.kind.id) if pet.kind else ""}, "x": round(self.x, 2), "y": round(self.y, 2), "way": self.way,
                "moving": self.moving, "part": self.hunt["hp"] / data.max_hp(state.level), "roll": self.roll > self.room.time,
                "hp": self.hunt["hp"], "pk": self.engine.pk or self.heated, "fight": self.on_stage, "open": not self.room.refuse(viewer, self), "cold": self.cold > self.room.time, "burning": bool(self.sores), "safe": self.cover > self.room.time,
                "pet": {"x": round(pet.x, 2), "y": round(pet.y, 2), "way": pet.way, "hop": round(pet.hop, 2), "moving": pet.moving, "down": pet.fallen}}


class Room:
    """Một trận chung. Thời gian ở đây (`time`) chỉ chạy khi có ai gọi `step`.

    `floor`: tầng Tàng Kinh Các. Ở tháp thì quái không hồi sinh: hết quái nhỏ boss mới ra, boss gục thì cổng mở cho cả nhóm.
    `maze`: tầng Mê Cung, `hole`: mê cung bí ẩn (loại, hạt giống, tầng có lối ẩn), `party`: tổ có riêng trận này.
    """

    def __init__(self, field: Field, rng: random.Random | None = None, floor: int = 0, mode: str = data.MODE, line: int = 0, maze: int = 0, hole: tuple | None = None, party=None):
        self.field, self.rng = field, rng or random.Random(random.random())
        self.floor, self.mode, self.line = floor, mode, line      # line: kênh của Bãi Tre, 0 là khu không chia kênh
        self.maze, self.hole, self.party = maze, hole, party
        self.guide = party.members[0] if party else None      # tổ trưởng: cổng đúng, lối ẩn, câu thơ của cả tổ lấy theo người này
        self.private = field.id in data.PRIVATE_MAPS
        self.regrow = field.id in data.GROUNDS      # quái chết rồi có hồi sinh không
        self.loose = field.id == data.MOUND_MAP      # ma lướt qua bia mộ, người thì phải đi vòng
        self.winding = self.private and not floor and not self.loose      # quái biết tìm đường vòng
        self.spots: dict[int, tuple] = {}     # quái thứ mấy -> chỗ đứng do luật của phó bản chọn, không có thì theo sân
        self.grow: dict[int, int] = {}        # quái thứ mấy -> cỡ hình theo phần trăm, cũng vậy
        self.tale = None                      # đêm (mound.Night) hoặc câu thơ (verse.Verse) của cả trận
        self.open, self.helped = False, False      # boss của tầng đã gục, đã gọi thêm quái chưa
        self.hold = 0.0                       # tranh cuồng nộ của boss đang lướt qua: cả trận đứng lại thêm bấy nhiêu giây
        self.time, self.count = 1000.0, 0
        self.players: dict[int, Player] = {}
        self.bots: list = []                  # người chơi do máy điều khiển, xem buddy.py
        self.shots: list[dict] = []
        self.flames: list[dict] = []          # vệt lửa trên sàn
        self.rings: list[dict] = []           # vòng chấn động đang lan
        self.rule = None                      # luật riêng của căn phòng, xem rules.py
        self.bout = Bout(self) if field.id == data.ARENA_MAP else None      # lượt đấu ở Đấu Trường
        rule = RULES.get(floor) or DUNGEONS.get(field.id)
        self.bodies = rule.cast(self) if field.id in DUNGEONS else self._cast()      # engine của mọi người trong trận cùng nhìn vào danh sách này
        self.foes = [Foe(self, index, body) for index, body in enumerate(self.bodies)]
        if self.private and self.regrow:                  # Hang Chằn Tinh: boss ngồi sẵn trong hang
            for foe in self.foes:
                foe.arm()
                foe.body["hp"] = foe.kind.hp
        if rule:
            self.rule = rule(self)

    def _cast(self) -> list[dict]:
        spot = data.TOWER[self.floor - 1] if self.floor else None      # boss luôn đứng cuối, ngay trước nó là chỗ dành cho bóng giả (data.Floor.extras)
        kinds = (*spot.mobs, *[spot.boss] * (spot.extras + 1)) if spot else data.LINES[self.line].herd if self.line else data.GROUNDS[self.field.id].foes if self.regrow else ()
        return [{"kind": kind, "hp": 0 if spot and index >= len(spot.mobs) else data.foe(kind, 0, self.mode, self.line).hp, "back": 0.0, "bless": ""} for index, kind in enumerate(kinds)]

    def breed(self, body: dict) -> data.Foe:
        """Chỉ số của một con quái ở trận này, kể cả lá bùa nó đang đeo."""
        kind = data.mound_foe(body["kind"], body["rank"], self.mode) if self.loose else data.foe(body["kind"], self.maze, self.mode, self.line)
        return data.blessed(kind, body.get("bless", ""))

    def home(self, index: int) -> tuple:
        """Tổ của con quái thứ `index`; bóng giả dùng chung tổ với boss."""
        homes = self.field.homes or (self.field.spawn,)
        return tuple(self.spots.get(index) or homes[min(index, len(homes) - 1)])

    def percent(self, index: int) -> int:
        return self.grow.get(index) or self.field.sizes.get(min(index, len(self.field.homes) - 1), 100)

    def blocked(self, x: float, y: float) -> bool:
        """Quái có bị chặn ở đây không."""
        if self.loose:
            left, top, wide, high = self.field.walk
            return not (left <= x < left + wide and top <= y < top + high)
        return self.field.blocked(x, y)

    @property
    def empty(self) -> bool:
        return not self.players

    # -------------------------------------------------- vào, ra
    def join(self, engine) -> Player:
        if self.empty and not self.private:               # người đầu tiên vào thì quái ở nguyên trong tổ; phó bản thì mỗi tổ một trận mới tinh
            self.shots, self.flames, self.rings = [], [], []
            for foe in self.foes:
                foe.credit = {}
                foe.place()
        self.count += 1
        player = self.players[self.count] = Player(self, self.count, engine)
        if self.rule:
            self.rule.join(player)
        return player

    def leave(self, player: Player) -> None:
        if player.gone:
            return
        player.gone = True
        self.players.pop(player.id, None)
        if self.bout:
            self.bout.gone(player)
        self.shots = [shot for shot in self.shots if shot["pet"] is not player.pet]
        for foe in self.foes:
            foe.hate.pop(player, None)
            foe.hate.pop(player.pet, None)
            foe.credit.pop(player.id, None)
            foe.burns = [burn for burn in foe.burns if burn[2] is not player]
            if foe.quarry in (player, player.pet):
                foe.quarry = None
        if all(who.bot for who in self.players.values()):      # hết người thật thì bạn máy cũng về
            for bot in list(self.bots):
                bot.quit()
        if self.bout and self.empty:
            self.bout = Bout(self)

    def redraw(self, field: Field) -> None:
        """Chơi một mình, vừa chỉnh vị trí bằng F3."""
        self.field = field
        for foe in self.foes:
            foe.size = foe.kind.size * self.percent(foe.index) / 100
            if foe.home != self.home(foe.index):
                foe.place()

    def stand(self, player: Player, x: float, y: float) -> None:
        """Đặt người chơi vào chỗ này, không xét quãng đường. Chỉ bộ luật và kiểm thử gọi, không có lệnh nào tới được đây."""
        player.x, player.y = x, y
        player.pet.x, player.pet.y = x + 18, y + 1

    # -------------------------------------------------- tiện ích
    def act(self, player: Player, what: str, **cmd):
        """Bộ luật tự ra lệnh cho engine của một người: trúng đòn, thú cưng cắn, vết cháy."""
        return player.engine.by_room(what, cmd)

    def tell(self, news: dict, but: Player | None = None) -> None:
        for player in self.players.values():
            if player is not but:
                player.news = [*player.news[-NEWS:], news]

    def show(self, player: Player, hits: list, x: float, y: float, knock: float, but: Player | None = None, **more) -> None:
        """Báo cho mọi người biết `player` vừa đánh trúng những con này; phần thưởng thì chỉ người đó thấy."""
        for other in self.players.values():
            if other is not but and hits:
                seen = hits if other is player else [{key: value for key, value in hit.items() if key != "loot"} for hit in hits]
                other.news.append({"kind": "hits", "who": player.id, "hits": seen, "x": round(x, 1), "y": round(y, 1), "knock": knock, "weapon": "", **more})

    def near(self, x: float, y: float, reach: float) -> list[Foe]:
        """Quái còn sống trong tầm, gần trước xa sau; bị tường che thì không tính."""
        return sorted((foe for foe in self.foes if foe.alive and foe.gap(x, y) <= reach + foe.size and self.field.sees((x, y), (foe.x, foe.y))), key=lambda foe: foe.gap(x, y))

    # -------------------------------------------------- người đánh người
    def mark(self, index: int):
        """Con quái hoặc người chơi mang số này."""
        if index < data.RIVAL:
            return self.foes[index]
        if index - data.RIVAL not in self.players:
            raise RuleError("Người này đã rời đi.")
        return self.players[index - data.RIVAL]

    def refuse(self, player: Player, rival: Player) -> str:
        """Vì sao `player` không được đánh `rival`; rỗng là được."""
        if self.bout:
            return self.bout.refuse(player, rival)
        one, two = player.engine, rival.engine
        if self.field.id not in data.PK_MAPS or rival is player or rival.gone or player.gone:
            return "Ở đây không được PK."
        if one.party is two.party:
            return "Người cùng nhóm không đánh nhau."
        if player.grudge.get(rival.id, 0.0) > self.time:      # người này vừa đánh mình thì được trả đòn, không cần bật PK
            return ""
        if not one.pk:
            return "Bấm G để bật PK trước đã."
        if self.field.id == data.PK_WILLING and not two.pk:
            return f"{two.state.name} chưa bật PK, ở đây không đánh được."
        if min(one.state.level, two.state.level) < data.PK_LEVEL:
            return f"Người dưới cấp {data.PK_LEVEL} chưa PK được."
        if two.state.level < one.state.level - data.PK_GAP:
            return f"Không được đánh người thấp hơn mình quá {data.PK_GAP} cấp."
        if rival.x <= self.field.safe_x and not rival.heated:
            return "Người ta đang đứng sát cổng, chỗ đó an toàn."
        if two.sheltered:
            return f"{two.state.name} vừa thua xong, để người ta nghỉ đã."
        return ""

    def clash(self, player: Player, rival: Player, shot: dict, count: int) -> dict:
        """Nhát thứ `count` của đòn này chạm vào một người chơi khác. Trả về những gì máy người đánh cần để diễn."""
        time, art = self.time, shot["kind"] == "art"
        if rival.roll > time or rival.cover > time or rival.shield > 0 or rival.art_until > time and rival.art == "khinh_cong":
            self._stir(player, rival)
            if rival.roll > time or rival.art_until > time:
                rival.news.append({"kind": "dodged"})
            return {"foe": rival.index, "damage": 0, "crit": False, "hp": rival.hunt["hp"], "miss": True}
        one, two, weapon = player.engine.stats, rival.engine.stats, data.WEAPONS[shot["weapon"]]
        strong, crit = duel.edge(one, two), not art and self.rng.random() < data.HUNT_CRIT[0]
        part = duel.hit_part(one, shot, count) * strong
        if art:                                           # cả chiêu cộng lại không quá PK_ART, mạnh tới đâu cũng vậy
            blows = data.ARTS[shot["art"]].blows
            part = min(part, data.PK_ART * blows[count] / sum(blows))
        part *= (data.HUNT_CRIT[1] if crit else 1) * (data.PK_CASTING if rival.art_until > time else 1)
        top = data.max_hp(rival.engine.state.level)
        damage = max(1, round(part * top * (1 if art else self.rng.uniform(0.9, 1.1))))
        self._maul(player, rival, shot, part)
        hit = {"foe": rival.index, "damage": damage, "crit": crit, "hp": self._bruise(player, rival, damage)}
        if rival.gone or not hit["hp"]:                   # vừa gục (ở Đấu Trường thì đã xuống khán đài)
            return hit
        player.prey = rival
        if not art:
            times, within = data.PK_COMBO
            rival.blows = [when for when in rival.blows if when > time - within] + [time]
            if len(rival.blows) >= times:
                rival.blows, rival.cover = [], time + data.PK_COVER
        if weapon.effect == "burn" and not rival.sores:
            count, every, share = data.BURN
            rival.sores = [(time + (i + 1) * every, share * strong * one.get_attack_cooldown(weapon.id) / data.PK_SECONDS, player) for i in range(count)]
        elif weapon.effect == "chill" and rival.warm <= time:
            rival.cold, rival.warm = time + data.PK_COLD[0], time + data.PK_COLD[0] + data.PK_COLD[2]
            hit["chill"] = data.PK_COLD[0]
        return hit

    def nip(self, player: Player, rival: Player) -> None:
        """Thú cưng cắn một người: nhẹ hơn cắn quái và không bao giờ kết liễu."""
        pet, engine = player.pet.kind, player.engine
        if self.refuse(player, rival) or min(player.hunt["pet_ready"] - self.time, pet.cooldown) > 0.05:
            return
        player.hunt["pet_ready"] = self.time + pet.cooldown
        engine.tire_pet()
        if rival.roll > self.time or rival.cover > self.time or rival.shield > 0:
            return
        top = data.max_hp(rival.engine.state.level)
        damage = min(rival.hunt["hp"] - 1, round(top * data.PK_PET * pet.cooldown / data.PK_SECONDS * duel.edge(engine.stats, rival.engine.stats)))
        if damage > 0:
            hit = {"foe": rival.index, "damage": damage, "crit": False, "hp": self._bruise(player, rival, damage)}
            self.show(player, [hit], *player.pet.start, 0, pet=True)

    def _stir(self, player: Player, rival: Player) -> None:
        """Hai người vừa đụng nhau: chưa tắt PK, chưa rời khu được, và người bị đánh được trả đòn."""
        rival.grudge[player.id] = player.heat = rival.heat = self.time + data.PK_HEAT
        player.clash_at = rival.clash_at = self.time

    def _bruise(self, player: Player, rival: Player, damage: int) -> int:
        """Trừ máu một người, hết máu thì người đó về làng. Trả về số máu còn lại."""
        self._stir(player, rival)
        news = rival.engine.wounded(damage, player.engine.state.name, bool(self.bout))
        rival.news.append({"kind": "hurt", "move": "pk", "by": player.id, **news})
        if news["fallen"]:
            self.tell({"kind": "down", "who": rival.id, "name": rival.engine.state.name, "by": player.id, "x": rival.x, "y": rival.y})
            if self.bout:
                self.bout.out(rival)
            else:
                self.leave(rival)
        return news["hp"]

    def _maul(self, player: Player, rival: Player, shot: dict, part: float) -> None:
        """Đòn diện rộng trúng luôn thú cưng đang đứng gần đó của đối thủ."""
        pet = rival.pet
        if shot["targets"] < 2 or not pet.standing or pet.body["safe"] > self.time or math.hypot(pet.x - player.x, pet.y - player.y) > min(shot["reach"], data.PK_REACH) + 12:
            return
        news = rival.engine.pet_wounded(part)
        self.tell({"kind": "pet_hurt", "who": rival.id, **news})
        if news["down"]:
            pet.drop()

    def _sting(self, rival: Player) -> None:
        """Từng nhịp cháy trên người một người chơi."""
        due, rival.sores = [sore for sore in rival.sores if sore[0] <= self.time], [sore for sore in rival.sores if sore[0] > self.time]
        for _when, part, player in due:
            if not rival.gone and not player.gone and not (self.bout and self.bout.refuse(player, rival)):
                damage = max(1, round(part * data.max_hp(rival.engine.state.level)))
                hit = {"foe": rival.index, "damage": damage, "crit": False, "hp": self._bruise(player, rival, damage)}
                self.show(player, [hit], rival.x, rival.y, 0, burn=True)

    def victims(self) -> list:
        """Những ai có thể trúng đòn diện rộng."""
        people = list(self.players.values())
        return people + [who.pet for who in people if who.pet.standing]

    # -------------------------------------------------- đánh trúng quái
    def landed(self, player: Player, shot: dict, hits: list) -> None:
        """Đòn của người chơi vừa trúng: quái bị đẩy, ghét người đánh, bắt lửa. Người đánh tự nhận kết quả qua câu trả lời của lệnh strike."""
        burn = shot["kind"] == "burn"
        for hit in hits:
            foe, marks = self.foes[hit["foe"]], hit.pop("burn", ())
            if burn:
                foe.hate[player] = foe.hate.get(player, 0.0) + hit["damage"]
                continue
            foe.struck(player, hit, player.x, player.y, shot["knock"], data.WEAPONS[shot["weapon"]].knock)
            if shot.get("art") == "tuy_quyen" and shot["used"].get(foe.index) == len(data.ARTS["tuy_quyen"].blows):      # chưởng cuối đánh văng
                foe.push = [(1 if foe.x >= player.x else -1) * (190 if foe.kind.npc else 520), 0.0]
            count, every, _part = data.BURN
            foe.burns += [(self.time + (i + 1) * every, mark, player) for i, mark in enumerate(marks[:count])]
        if hits and not burn:
            player.prey = self.foes[hits[0]["foe"]]
        self.show(player, hits, player.x, player.y, shot.get("knock", 0), None if burn else player, weapon=shot["weapon"], burn=burn)

    def owe(self, player: Player, index: int, damage: int) -> None:
        """Ghi công: người này vừa đánh con quái mất bấy nhiêu máu."""
        foe = self.foes[index]
        foe.credit[player.id] = foe.credit.get(player.id, 0) + damage
        if foe.kind.art in data.MAD_ARTS and foe.alive and not foe.mad and foe.body["hp"] <= foe.kind.hp * MAD:
            foe.mad, self.hold = True, CUT
            self.tell({"kind": "mad", "foe": index})

    def fell(self, player: Player, index: int, luck: float) -> dict | None:
        """Con quái vừa hết máu: ai góp đủ sức đều có phần riêng. Trả về phần của người ra đòn cuối, None nếu chưa góp đủ."""
        foe, mine = self.foes[index], None
        due = [who for who in self.players.values() if foe.credit.get(who.id, 0) >= foe.kind.hp * SHARE]
        for who in due:
            loot = who.engine.reward(foe.body, luck if who is player else 1)
            if foe.kind.boss:
                who.fell = (foe.x, foe.y, self.time + FINISH_WAIT)
            if who is player:
                mine = loot
            else:
                who.news.append({"kind": "loot", "foe": index, "loot": loot})
        if not due:                                       # không ai góp đủ thì vẫn phải hẹn giờ hồi sinh
            foe.body["back"] = player.engine.clock() + foe.kind.respawn
        foe.credit, foe.burns, foe.art, foe.hate = {}, [], None, {}
        self.shots, self.flames, self.rings = ([thing for thing in things if thing["foe"] is not foe] for things in (self.shots, self.flames, self.rings))
        if self.rule:
            self.rule.fell(foe)
        if self.floor and foe.kind.boss:
            self._open_gate([who.id for who in due])
        elif self.floor and not self.open and not any(other.alive for other in self.foes):
            self.summon([len(self.foes) - 1])
        return mine

    # -------------------------------------------------- phó bản
    def summon(self, indexes) -> None:
        """Cho những con đang chờ ra sân. Boss đứng nói một câu rồi mới đánh."""
        for foe in (self.foes[index] for index in indexes):
            if not foe.alive:
                if self.private and foe.kind.boss:
                    foe.arm()
                foe.body["hp"], foe.credit = foe.kind.hp, {}
                foe.place()
                foe.enter()
                self.tell({"kind": "back", "foe": foe.index, "bless": foe.body.get("bless", "")})

    def call_helpers(self) -> None:
        """Boss còn nửa máu thì gọi lại vài con quái nhỏ, chỉ một lần."""
        if not self.helped:
            self.helped = True
            self.summon(range(data.TOWER[self.floor - 1].helpers))

    def _open_gate(self, due: list[int]) -> None:
        """Boss của tầng đã gục: quái còn lại tan hết, cổng mở cho mọi người trong nhóm. `due`: những ai có phần thưởng."""
        self.open, self.shots, self.flames, self.rings = True, [], [], []
        for foe in self.foes:
            foe.body["hp"], foe.burns, foe.art = 0, [], None
        for who in self.players.values():
            who.engine.open_floor()
        self.tell({"kind": "open", "due": due})

    def light(self, x: float, y: float, foe: Foe, seconds: float) -> None:
        """Đốt một vệt lửa trên sàn."""
        self.flames.append({"x": x, "y": y, "foe": foe, "left": seconds})

    # -------------------------------------------------- thời gian trôi
    def step(self, dt: float) -> None:
        while dt > 1e-9 and self.players and (self.bout and self.bout.busy or any(not who.paused or who.heated for who in self.players.values())):      # ai cũng đang mở cửa sổ (hoặc không còn ai) thì trận đứng lại, trừ khi đang đánh nhau với người
            part = min(dt, STEP)
            self._step(part)
            dt -= part

    def _step(self, dt: float) -> None:
        if self.hold > 0:
            self.hold = max(0.0, self.hold - dt)
            return
        self.time += dt
        people = list(self.players.values())
        now = people[0].engine.clock()
        for player in people:
            pace = player.pace * GRACE
            player.bank = min(pace * BANK, player.bank + pace * dt)
            player.shield = max(0.0, player.shield - dt)
            player.engine._wake_pet(self.time)
            if player.sores:
                self._sting(player)
        for foe in self.foes:
            if foe.alive:
                self._burn(foe)
            elif self.regrow and not 0 < foe.body["back"] - now <= foe.kind.respawn:      # đồng hồ chỉnh lùi cũng không kẹt
                if self.private:                          # Chằn Tinh về hang với một lá bùa khác
                    self.summon([foe.index])
                else:
                    foe.body["hp"] = foe.kind.hp
                    foe.place()
            if foe.alive:
                foe.live(dt)
        if self.rule:
            self.rule.update(dt)
        if self.bout:
            self.bout.update()
        self._spread(dt)
        for player in people:
            if not player.gone:
                player.pet.update(dt)
        for shot in list(self.shots):
            self._fly(shot, dt)
        self._scorch(dt)
        for bot in list(self.bots):
            bot.think(dt)

    def _burn(self, foe: Foe) -> None:
        """Từng nhịp cháy của tên lửa, kiếm lửa."""
        due, foe.burns = [burn for burn in foe.burns if burn[0] <= self.time], [burn for burn in foe.burns if burn[0] > self.time]
        for _when, mark, player in due:
            if foe.alive and not player.gone:
                self.act(player, "strike", shot=mark, targets=[foe.index])

    def _spread(self, dt: float) -> None:
        """Quái không đứng chồng khít lên nhau."""
        living = sorted((foe for foe in self.foes if foe.alive), key=lambda foe: foe.x)      # xếp theo bề ngang để khỏi so những con ở xa nhau
        wide = max((foe.size for foe in living), default=0)
        for i, one in enumerate(living):
            for two in living[i + 1:]:
                if two.x - one.x > (one.size + wide) * 0.8 + 4:
                    break
                gap, room = one.gap(two.x, two.y), (one.size + two.size) * 0.8
                if gap < room:
                    dx, dy = ((one.x - two.x) / gap, (one.y - two.y) / gap) if gap > 0.1 else (1.0, 0.0)
                    pace = min(30 * dt, (room - gap) / 2)
                    one.walk(dx * pace, dy * pace)
                    two.walk(-dx * pace, -dy * pace)

    def _scorch(self, dt: float) -> None:
        """Vệt lửa trên sàn và vòng chấn động: chạm vào là trúng đòn, lăn thì qua được lửa."""
        for flame in list(self.flames):
            flame["left"] -= dt
            for who in self.victims():
                if math.hypot(flame["x"] - who.x, (flame["y"] - who.y) * 1.4) < FLAME_SIZE and not (isinstance(who, Player) and who.roll > self.time):
                    who.hit(flame["foe"], "fire")
        self.flames = [flame for flame in self.flames if flame["left"] > 0]
        for ring in list(self.rings):
            ring["size"] += RING_SPEED * dt
            for who in self.victims():
                if who not in ring["hit"] and abs(math.hypot(ring["x"] - who.x, (ring["y"] - who.y) * 1.5) - ring["size"]) < 8 and self.field.sees((ring["x"], ring["y"]), (who.x, who.y)):
                    ring["hit"].add(who)
                    who.hit(ring["foe"], "stomp")
        self.rings = [ring for ring in self.rings if ring["size"] < RING_REACH]

    def _lob(self, shot: dict, dt: float) -> None:
        """Quả lửa bay vòng cung tới đúng chỗ đã báo trước rồi cháy trên sàn."""
        shot["age"] = min(1.0, shot["age"] + dt / FLIGHT)
        shot["x"], shot["y"] = (a + (b - a) * shot["age"] for a, b in zip(shot["from"], shot["goal"]))
        if shot["age"] >= 1:
            self.shots.remove(shot)
            self.light(shot["x"], shot["y"], shot["foe"], FLAME_SECONDS)
            self.tell({"kind": "splash", "what": "flame", "x": round(shot["x"], 1), "y": round(shot["y"], 1)})

    def _fly(self, shot: dict, dt: float) -> None:
        if shot["kind"] == "flame":
            self._lob(shot, dt)
            return
        before = shot["x"], shot["y"]
        shot["x"] += shot["vx"] * dt
        shot["y"] += shot["vy"] * dt
        shot["left"] -= math.hypot(shot["vx"], shot["vy"]) * dt
        x, y, done = shot["x"], shot["y"], shot["left"] <= 0 or not self.field.sees(before, (shot["x"], shot["y"]))
        for who in list(self.players.values()):
            if done or math.hypot(who.x - x, who.y - y) >= 12:
                continue
            done = who.roll <= self.time and who.hit(shot["foe"], shot["kind"])      # lăn qua được trứng và nước ốc
        pet = shot["pet"]
        if not done and pet and math.hypot(pet.x - x, pet.y - y) < 12 and pet.hit(shot["foe"], shot["kind"]):
            done = True                                   # chỉ đòn nhắm vào thú cưng mới trúng nó, nó không làm khiên cho chủ
        if done and shot in self.shots:
            self.shots.remove(shot)
            self.tell({"kind": "splash", "what": shot["kind"], "x": round(x, 1), "y": round(y, 1)})


class World:
    """Mọi trận chung đang mở. Chơi một mình thì nằm ngay trong máy, lên online thì nằm ở máy chủ và mọi engine cùng dùng."""

    def __init__(self):
        self.fields = dict(FIELDS)
        self.rooms: dict = {}                 # khu chung của cả làng -> trận ở đó; phó bản thì (khu, mức, tổ) -> trận; Bãi Tre từ kênh 2 thì (khu, kênh) -> trận

        self.people = weakref.WeakSet()       # engine của những người đang ở trong làng
        self.tags = 0                         # đã phát tới số mấy, xem enter
        self._signs: tuple = (None, {})       # (giây đã xem, linh phù con giáp -> tên một người có nó)

    def enter(self, engine) -> None:
        """Vào làng: mỗi người một số để người khác gọi tới, vì tên có thể trùng nhau."""
        if engine not in self.people:
            self.tags += 1
            engine.tag = self.tags
            self.people.add(engine)

    def find(self, tag: int):
        return next((engine for engine in list(self.people) if engine.tag == tag), None)

    def leave(self, engine) -> None:
        """Người này thoát game: rời tổ đội, linh phù của họ thôi che chở cho làng."""
        engine.social.part()
        self.people.discard(engine)
        self._signs = (None, {})

    def signs(self, now: float, fresh: bool = False) -> dict:
        """Những linh phù con giáp đang có người giữ. Mỗi giây chỉ xem lại cả làng một lần, trừ khi `fresh`."""
        if fresh or self._signs[0] != int(now):
            self._signs = int(now), {key: engine.state.name for engine in list(self.people) for key in engine.state.signs}
        return self._signs[1]

    def shared(self, map_id: str) -> bool:
        return map_id in self.fields or map_id == data.SECRET_MAP

    def room(self, map_id: str, mode: str = data.MODE, party=None, line: int = 0, hole: tuple | None = None) -> Room:
        """Trận ở khu này. Mỗi phó bản là trận riêng của một tổ (`party`) ở một mức, tổ bỏ đi hết thì lần sau quái lại đủ mặt."""
        private = map_id in data.PRIVATE_MAPS
        key = (map_id, mode, party, hole) if private else (map_id, line) if line > 1 else map_id
        room = self.rooms.get(key)
        if room is None or private and room.empty:
            floor, maze = (maps.index(map_id) + 1 if map_id in maps else 0 for maps in (data.TOWER_MAPS, data.MAZE_MAPS))
            room = self.rooms[key] = Room(secret(*hole) if hole else self.fields[map_id], floor=floor, mode=mode if private else data.MODE, line=line or data.line_of(map_id, 1),
                                          maze=hole[2] if hole else maze, hole=hole, party=party if private else None)
        return room

    def step(self, dt: float) -> None:
        for key, room in list(self.rooms.items()):
            room.step(dt)
            if room.private and room.empty:
                self.rooms.pop(key, None)

    def chart(self, field: Field) -> None:
        """Dùng sân này thay cho sân mặc định."""
        self.fields[field.id] = field
        for room in self.rooms.values():
            if room.field.id == field.id:
                room.redraw(field)
