"""Trận chung nhìn từ máy người chơi: vẽ lại bản chụp do bộ luật gửi về (core/arena.py) và gửi đi ý định của mình.

Ở đây không quyết định ai trúng đòn, quái đi đâu hay thú cưng cắn con nào. Hình vẽ, hiệu ứng, võ công, kết liễu boss dùng lại của Hunt.
"""
from __future__ import annotations

import math
import random
from types import SimpleNamespace

from ..core import beast, data
from ..core.arena import SPEED
from ..core.field import FIELDS, Field
from . import arena_map, arts, beasts, boss_arts, charms, pixelfx, sharp, workout
from .fx import Brush
from .hunt import BOSS_LINES, HOT_SECONDS, LINES, Hunt
from .pet import Fighter
from .ui import INK, WHITE

RIVAL_RED = (255, 150, 130)                   # tên, vòng dưới chân của người đánh được mình
MATE_BLOW = (196, 206, 222)                   # con số của người khác đánh ra, nhạt hơn của mình
RIVAL_NEAR = 260                              # người đánh được mình ở trong vòng này thì Enter chỉ để đánh
LATE = 0.3                                    # quái đã hết máu mà chưa thấy tin báo ai đánh trúng: chờ bấy nhiêu giây rồi cho tan
SWING = 0.22                                  # người khác vung tay bao lâu
BOLT = 0.3                                    # tên của người khác bay bao lâu


def survey(game_map) -> Field:
    """Sân của bản đồ này theo cách bộ luật hiểu, gồm cả những chỗ đã chỉnh bằng F3."""
    usual = FIELDS.get(game_map.id) or Field(game_map.id, (0, 0), (0, 0, 1, 1), (), ())
    return Field(game_map.id, tuple(game_map.spawn), tuple(game_map.walk), tuple(tuple(block) for block in game_map.blocks),
                 tuple(tuple(home) for home in game_map.homes), {index: size for index, size in game_map.sizes.items() if size != 100}, usual.safe_x, usual.leash,
                 tuple(tuple(wall) for wall in game_map.walls))


class PetShadow(Fighter):
    """Thú cưng của mình, chạy theo đúng những gì bộ luật báo."""

    def mirror(self, view: dict, dt: float) -> None:
        owner, now = self.owner, self.hunt.session.now()
        self.kind = data.PETS.get(owner.look.get("pet", ""))
        self.part, self.hurt_at, self.shy = view["part"], now, view["shy"]
        self.wake_at = now + view["asleep"] if view["asleep"] else 0.0
        self.cool, self.rest = view["cool"], max(self.rest - dt, view["rest"], 0.0)
        owner.pet_led, owner.pet_free = True, view["free"]
        lead(owner, view, dt)
        owner.pet_down = (0.0 if owner.pet_down is None else owner.pet_down + dt) if self.wake_at else None

    def back(self, part: float) -> None:
        """Bộ luật đã đặt nó đứng cạnh chủ."""

    def struck_by(self, blow: dict) -> None:
        self.wince(blow["damage"])
        if blow["down"] and self.kind:
            self.hunt.scene.app.toast(f"{self.name} bị đánh gục! {blow['down']} giây nữa nó mới tỉnh.", bad=True)

    def _call(self) -> None:
        self.rest = 0.3                                   # khỏi gửi liên tục

        def done(result):
            if result.ok:
                self.rest = result.payload["wait"]
                self.announce(data.PET_SKILLS[self.kind.id])
            else:
                self.hunt.sound("error")
                self.hunt._float(result.message, self.owner.x, self.owner.y - 88, (255, 226, 170))
        self.hunt.session.request({"type": "pet_skill"}, done)


def lead(actor, view: dict, dt: float) -> None:
    """Đặt thú cưng của một người vào chỗ bộ luật báo."""
    actor.pet_x, actor.pet_y, actor.pet_way, actor.pet_hop, actor.pet_moving = view["x"], view["y"], view["way"], view["hop"], view["moving"]
    if view["moving"]:
        actor.pet_step += dt * 1.6


class Duelist:
    """Một người chơi nhìn như mục tiêu để đánh: có đủ những thứ mà đòn đánh hỏi một con quái."""
    size, tall, word, guarded = 12, 62, "", False
    kind = SimpleNamespace(id="", sheet=False, boss=False, npc="", strength=0, fly=0)

    def __init__(self, number: int, actor):
        self.number, self.index, self.actor = number, data.RIVAL + number, actor
        self.hp, self.open, self.burning, self.cold, self.push = 1, False, False, False, [0.0, 0.0]
        self.fell = None                                  # Đấu Trường: gục ở đâu, vì lúc đó người đã được đưa xuống khán đài

    x = property(lambda self: self.actor.x)
    y = property(lambda self: self.actor.y)
    look = property(lambda self: self.actor.look)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def gap(self, x: float, y: float) -> float:
        return math.hypot(self.x - x, self.y - y)

    def stick(self, tip, slope: float, fiery: bool) -> None:
        """Tên không cắm lại trên người."""


class Mime:
    """Sân khấu nhỏ để diễn võ công của người khác: chỉ có hình và tiếng, trúng ai hay không là do bộ luật báo."""
    foes = marks = ()
    heading = (0, 0)

    def __init__(self, hunt, actor):
        self.player, self.map, self.scene, self.sound = actor, hunt.map, hunt.scene, hunt.sound

    def near(self, *_spot) -> list:
        return []

    reached = near

    def strike(self, *_blow, **_more) -> None:
        pass

    slide = jolt = strike


class SharedHunt(Hunt):
    def __init__(self, scene, start: dict):
        super().__init__(scene, start)
        self.wild = self.map.id not in data.PRIVATE_MAPS      # khu rộng ngoài trời: quái hồi sinh dần, không có cổng hay rương
        self.seat = start["seat"]                         # số của mình trong trận
        self.pet = PetShadow(self, start["pet"])
        self.crew: dict[int, object] = {}                 # số của người khác -> nhân vật đang vẽ
        self.me = Duelist(start["seat"], self.player)
        self.duels: dict[int, Duelist] = {}               # số của người khác -> người đó khi nhìn như mục tiêu
        self.past: dict[int, Duelist] = {}                # những người vừa rời trận, để còn diễn nốt đòn cuối
        self.mimes: dict[int, arts.Act] = {}              # số của người khác -> võ công người đó đang tung
        self.pk, self.heat, self.cold = False, 0.0, 0.0   # đang bật PK, còn tính là đang đánh nhau bao lâu, còn lạnh cóng bao lâu
        self.missing: dict[int, float] = {}               # quái đã hết máu mà chưa có tin báo -> đã chờ bao lâu
        self.bolts: list[dict] = []                       # tên của người khác đang bay
        self.resting = False                              # đã báo là đang mở cửa sổ chưa
        self.moves = 0                                    # bộ luật đã đặt mình sang chỗ khác mấy lần
        self.bout: dict | None = None                     # lượt đấu ở Đấu Trường, xem core/bout.py
        self.crowd = arena_map.Crowd(self.map) if self.map.id == data.ARENA_MAP else None
        self._read(0.0)

    @property
    def mates(self) -> list:
        return list(self.crew.values())

    # -------------------------------------------------- Đấu Trường
    @property
    def playing(self) -> bool:
        """Phím đánh, né, tung chiêu có tác dụng không: khán giả thì không."""
        return self.bout is None or self.bout["role"] == "fight"

    @property
    def watching(self) -> bool:
        """Đang có trận mà mình đứng ngoài xem: camera ngả về phía sàn."""
        return self.bout is not None and not self.playing and self.bout["phase"] != "idle"

    @property
    def armed(self) -> bool:
        """Ra đòn được chưa: ở Đấu Trường phải chờ hiệu lệnh."""
        return self.bout is None or self.playing and self.bout["phase"] == "fight"

    def attack(self) -> None:
        if self.armed:
            super().attack()

    @property
    def wary(self) -> bool:
        if not self.playing:
            return False
        return self.bout is not None or self.heat > 0 or super().wary or any(
            rival.open and rival.alive and rival.gap(self.player.x, self.player.y) < RIVAL_NEAR for rival in self.duels.values())

    def slash(self) -> bool:
        return super().slash() if self.armed else self.playing      # đang thủ thế mà bấm Enter thì không mở Menu

    def cast(self, slot: int) -> None:
        if self.armed:
            super().cast(slot)

    def cheer(self, mood: str = "") -> None:
        """Thả một mặt cảm xúc cho cả Đấu Trường cùng thấy; phím H thì gặp mặt nào vui thì thả mặt đó."""
        def done(result):
            if not result.ok:
                self.scene.app.toast(result.message, bad=True)
        self.session.request({"type": "cheer", "mood": mood or random.choice(data.CHEERS[:3])}, done)

    @property
    def standing(self) -> set:
        """Tên những người đang ở dưới sân, để trên khán đài không có người giống hệt."""
        return {self.session.state.name, *(mate.name for mate in self.crew.values())}

    def _on_moved(self, news: dict) -> None:
        """Bộ luật đưa mình lên sàn hoặc xuống khán đài."""
        player = self.player
        player.x, player.y, player.path, self.target, self.scene.pending = news["x"], news["y"], [], None, None
        self.act, self.acts, self.due, self.want, self.cool, self.roll, self.roll_rest, self.art_cool = None, [], None, 0.0, 0.0, 0.0, 0.0, {}
        self.effects.append({"kind": "puff", "x": player.x, "y": player.y - 4, "age": 0.0, "life": 0.35})

    def _on_bell(self, _news: dict) -> None:
        self.sound("bell")
        self.crowd.rouse(1.0, "fight", random.choice(self.crowd.names or [""]))
        self.crowd.announce("bell")
        if self.playing:
            self._float("ĐÁNH!", self.player.x, self.player.y - 92, (255, 226, 110))

    def _on_won(self, news: dict) -> None:
        self.sound("level")
        self.fresh = 2.0                                  # còn bấm dồn thì không bật Menu lên
        winner = self._actor(news["who"])
        self.crowd.rouse(1.0, "won" if winner else "end", winner.name if winner else "")
        self.crowd.announce("won" if news["name"] else "draw", news["name"])
        if winner:
            self.scene.burst("len_cap", winner.x, winner.y, follow=winner)
        if winner is self.player:
            self.scene.app.toast("Bạn thắng rồi!" if news["streak"] < 2 else f"Bạn thắng liền {news['streak']} lượt, giữ đài vững quá!", seconds=6)

    def _on_cheer(self, news: dict) -> None:
        actor = self._actor(news["who"])
        if actor:
            actor.feel(news["mood"])
            self.crowd.rouse(0.6)

    def queue(self, view, queue: list, ox: int, oy: int) -> None:
        super().queue(view, queue, ox, oy)
        if self.crowd:
            queue += self.crowd.rows(self.scene.assets, self.map.zoom(100), self.standing)

    # -------------------------------------------------- người đánh được
    @property
    def marks(self) -> list:
        return [*self.foes, *(rival for rival in self.duels.values() if rival.open)]

    def mark(self, index: int):
        """None là người này không còn ở đây."""
        number = index - data.RIVAL
        return self.foes[index] if number < 0 else self.me if number == self.seat else self.duels.get(number) or self.past.get(number)

    def span(self, foe) -> float:
        return min(self.weapon.reach, data.PK_REACH) if isinstance(foe, Duelist) else self.weapon.reach

    def _aimed(self, reach: float):
        """Cung bắn người không xa bằng bắn quái."""
        foe = super()._aimed(reach)
        if isinstance(foe, Duelist) and reach in (self.weapon.reach, self.weapon.reach + 6) and foe.gap(self.player.x, self.player.y) > min(reach, data.PK_REACH) + foe.size:
            near = self.near(self.player.x, self.player.y, reach)
            return next((other for other in near if not isinstance(other, Duelist)), None)
        return foe

    def eat(self) -> None:
        if self.heat > 0:
            self.scene.app.toast("Đang đánh nhau, không ăn được đâu.", bad=True)
        else:
            super().eat()

    @property
    def haste(self) -> float:
        """Bùa Ngựa không tính khi bật PK, đang đánh người và ở Đấu Trường, giống arena.Player.pace."""
        return 1.0 if self.pk or self.heat > 0 or self.bout else super().haste

    def steer(self, direction) -> tuple:
        direction, speed = super().steer(direction)
        return direction, SPEED * data.PK_COLD[1] if speed is None and self.cold > 0 else speed

    # -------------------------------------------------- gửi ý định
    def pause(self, on: bool) -> None:
        """Mở cửa sổ: đánh một mình thì trận đứng lại, còn người khác thì trận vẫn chạy."""
        if on != self.resting and not self.over:
            self.resting = on
            self.session.request({"type": "pause", "on": on})

    def dodge(self, direction=(0, 0)) -> None:
        before = self.roll_rest
        super().dodge(direction)
        if self.roll_rest > before:
            if self.heat > 0:
                self.roll_rest = self.roll_full = data.PK_ROLL_REST

            def done(result):
                if not result.ok:
                    self.roll = 0.0
            self.session.request({"type": "dodge"}, done)

    def enter(self, click: bool = False) -> bool:
        if self.final and self.final.stage == "daze" and not self.over:
            self.session.request({"type": "finish", "weapon": self.weapon.id})
        return super().enter(click)

    def _send(self) -> None:
        """Báo chỗ đang đứng. Bộ luật không cho tới đó (đi nhanh quá, xuyên vật cản) thì mình bị kéo về chỗ của bộ luật."""
        player = self.player
        x, y, moves = player.x, player.y, self.moves

        def done(result):
            if result.ok and not self.over and moves == self.moves:
                dx, dy = result.payload["x"] - x, result.payload["y"] - y
                if abs(dx) + abs(dy) > 1:
                    player.x, player.y = player.x + dx, player.y + dy
        self.session.request({"type": "step", "x": x, "y": y, "way": player.way, "moves": moves, "mark": self.target.index if self.target else None}, done)

    # -------------------------------------------------- cập nhật
    def update(self, dt: float) -> None:
        if self.cut > 0:                                  # tranh cuồng nộ đang lướt qua: bộ luật cũng cho cả trận đứng lại đúng bấy lâu
            self._pass_cut(dt)
            self._read(0.0)
            return
        self._tick(dt)
        self._play_on(dt)
        self._send()
        self._read(dt)
        if self.over:
            return
        if not self.cinema:
            self._follow_up()
            self._chase_target()
            self._explore()
        for shot in [shot for shot in self.shots if "foe" not in shot]:      # lồng đèn ném lửa: đòn của mình, tự bay
            self._fly(shot, dt)
        self._age(dt)

    def watch(self, dt: float) -> None:
        """Đang mở cửa sổ: không điều khiển được nhưng vẫn thấy trận đánh nếu còn người khác."""
        before = self.beat
        if self.mates:
            self._pass_cut(dt)
        self._read(dt)
        if self.beat != before and not self.over:
            self._age(dt)

    def _age(self, dt: float) -> None:
        super()._age(dt)
        if self.night:
            self.night.update(dt)
        for act in self.mimes.values():
            act.update(dt)
        self.mimes = {key: act for key, act in self.mimes.items() if act.t < act.long}

    def _pass_cut(self, dt: float) -> None:
        self.cut = max(0.0, self.cut - dt)
        self.shake[1] -= dt
        self.line_time = max(self.line_time, 2.0 if self.cut else 0.0)

    def _go_mad(self, foe) -> None:
        """Lúc nào boss cuồng nộ là do bộ luật báo, xem _on_mad."""

    def _hurt(self, foe, move: str) -> bool:
        """Trúng đòn hay không là do bộ luật xét."""
        return False

    hurt_pet = _hurt

    def _read(self, dt: float) -> None:
        view = self.session.fight()
        if view is None or self.over:
            return
        self.beat, me, self.bout = view["time"], view["me"], view["bout"]
        if self.crowd:
            self.crowd.follow(self.bout["fighters"] if self.bout["phase"] in ("ready", "fight") else [])
            self.crowd.update(dt, self.bout["phase"])
        if view["rule"] and self.secret:
            self._watch_chests(view["rule"]["locked"])
        elif view["rule"] and (guide := self.rule or self.night or self.verse):
            guide.read(view["rule"])
        self.hp, self.qi, self.safe, self.slow = me["hp"], me["qi"], me["safe"], me["slow"]
        self.pk, self.heat, self.cold, self.player.pk = me["pk"], me["heat"], me["cold"], me["pk"]
        for foe, state in zip(self.foes, view["foes"]):
            self._mirror(foe, state, dt)
        self.shots = [shot for shot in self.shots if "foe" not in shot] + [{**shot, "foe": self.foes[shot["foe"]]} for shot in view["shots"]]
        self.flames, self.rings = ([{**thing, "foe": self.foes[thing["foe"]]} for thing in view[name]] for name in ("flames", "rings"))
        self.pet.mirror(view["pet"], dt)
        self._meet(view["mates"], dt)
        for bolt in self.bolts:
            bolt["age"] += dt
        self.bolts = [bolt for bolt in self.bolts if bolt["age"] < BOLT]
        spoils = {news["foe"]: news["loot"] for news in view["news"] if news["kind"] == "loot"}
        for news in view["news"]:
            if news["kind"] == "hits":
                self._hits(news, spoils)
            elif news["kind"] != "loot":
                getattr(self, f"_on_{news['kind']}")(news)
            if self.over:
                return
        self.moves = me["moves"]                          # từ đây câu trả lời cho lần báo chỗ đứng cũ không còn đúng nữa

    def _watch_chests(self, locked: bool) -> None:
        """Mê cung bí ẩn: rương đang khóa hay mở."""
        if self.secret["locked"] and not locked:
            self.sound("bell")
            self.scene.app.toast("Hết quái rồi! Rương đã mở khóa.", seconds=5)
        self.secret["locked"] = locked

    def _mirror(self, foe, state: dict, dt: float) -> None:
        self._fade(foe, dt)
        if "rank" in state and not foe.alive and state["hp"]:      # Gò Ma: mỗi lần ra là một con khác, mạnh dần theo phút
            foe.kind, foe.bless = data.blessed(data.mound_foe(state["kind"], state["rank"], self.mode), state["bless"]), state["bless"]
        if not state["hp"]:
            if foe.alive:                                 # tin ai đánh trúng sẽ tới ngay sau, lúc đó mới diễn cảnh ngã xuống
                self.missing[foe.index] = self.missing.get(foe.index, 0.0) + dt
                if self.missing[foe.index] > LATE:
                    foe.hp = 0
            return
        self.missing.pop(foe.index, None)
        if not foe.alive:                                 # vừa hồi sinh
            foe.reset(state["hp"])
            foe.x, foe.y = state["x"], state["y"]
            if self.final and self.final.foe is foe:
                self.final = None
        before = foe.walked
        foe.walked += foe.gap(state["x"], state["y"])
        for name in ("x", "y", "hp", "state", "timer", "way", "moving", "move", "aim", "mark", "after", "chill", "thrown", "lure", "mad"):
            setattr(foe, name, state[name])
        foe.done_move, foe.burns = state["done"], [1] if state["burning"] else []
        if self.verse and not foe.kind.boss:
            self.verse.trot(foe, before)
        art = state["art"]
        if art and foe.art is None:
            foe.art = boss_arts.ARTS[foe.kind.art](self, foe)
            foe.art.x, foe.art.y, foe.art.aim, foe.art.way = art["x"], art["y"], tuple(art["aim"]), 1 if art["aim"][0] > 0 else -1
            name = data.MAD_ARTS.get(foe.kind.art) if foe.mad else ""
            self.effects.append({"kind": "title", "text": name or data.BOSS_ARTS[foe.kind.art][0], "x": foe.x, "y": foe.y, "age": 0.0, "life": 1.6})
        if art:
            before, foe.art.t, foe.art.mark, foe.art.spots = foe.art.t, art["t"], tuple(art["mark"]), art.get("spots", ())
            for when, call in foe.art.cues:
                if before <= when < art["t"]:
                    call()
        else:
            foe.art = None

    # -------------------------------------------------- người khác trong trận
    def _meet(self, mates: list[dict], dt: float) -> None:
        here = {mate["id"] for mate in mates}
        self.past |= {key: rival for key, rival in self.duels.items() if key not in here}
        self.crew, self.duels, self.mimes = ({key: thing for key, thing in things.items() if key in here} for things in (self.crew, self.duels, self.mimes))
        for mate in mates:
            actor = self.crew.get(mate["id"])
            if actor is None:
                actor = self.crew[mate["id"]] = type(self.player)(mate["name"], mate["look"], (mate["x"], mate["y"]))
                actor.pet_led, actor.rolled, actor.tag = True, False, mate["tag"]
                self.duels[mate["id"]] = Duelist(mate["id"], actor)
            rival = self.duels[mate["id"]]
            rival.hp, rival.open, rival.burning, rival.cold = mate["hp"], mate["open"], mate["burning"], mate["cold"]
            actor.pk, actor.safe, actor.level = mate["pk"], mate["safe"], mate["level"]
            gone = math.hypot(mate["x"] - actor.x, mate["y"] - actor.y)
            actor.look, actor.way, actor.moving, actor.part = mate["look"], mate["way"], mate["moving"], mate["part"]
            actor.walked = actor.walked + gone if mate["moving"] else 0.0
            actor.x, actor.y, actor.swing = mate["x"], mate["y"], max(0.0, actor.swing - dt)
            actor.blink_at -= dt
            actor.mood_time = max(0.0, actor.mood_time - dt)
            actor.bubble_time = max(0.0, actor.bubble_time - dt)
            if actor.blink_at < -0.13:
                actor.blink_at = random.uniform(2, 5)
            if mate["roll"] and not actor.rolled:
                self.effects.append({"kind": "puff", "x": actor.x, "y": actor.y - 4, "age": 0.0, "life": 0.35})
            actor.rolled = mate["roll"]
            lead(actor, mate["pet"], dt)
            actor.pet_down = (0.0 if actor.pet_down is None else actor.pet_down + dt) if mate["pet"]["down"] else None
        if isinstance(self.target, Duelist) and self.target not in self.marks:      # người đang nhắm đã đi hoặc không được đánh nữa
            self.target = None

    def pose(self, actor, zoom: float) -> list | None:
        """Hình người khác đang tung võ công, để xếp vào hàng vẽ; None là đứng, đi như thường."""
        act = next((act for key, act in self.mimes.items() if self.crew.get(key) is actor), None)
        if act is None or act.t >= act.lock and actor.moving:
            return None
        look = {slot: item for slot, item in actor.look.items() if slot != "pet"}
        picture, dx, dy = self.poser.figure(look, act.stance(), act.weapon, act.facing(), zoom)
        return [(actor.y, 500, picture, (actor.x + dx, actor.y + dy - act.lift()), zoom)]

    def _clash(self, rival, hit: dict, burn: bool, pet: bool, mine: bool) -> None:
        """Một đòn vừa chạm vào người chơi."""
        spot = rival.fell if rival.fell and not hit["hp"] else (rival.x, rival.y)
        x, y = spot[0] + random.uniform(-6, 6), spot[1] - rival.tall
        if hit.get("miss"):
            if rival is not self.me:
                self._float("Hụt!", x, y, (190, 214, 236))
            return
        self.effects.append({"kind": "spark", "x": spot[0], "y": spot[1] - 30, "age": 0.0, "life": 0.3, "seed": random.randrange(99), "cold": "chill" in hit, "size": 34 if hit["crit"] else 24})
        if rival is self.me:                              # số máu mất đã hiện theo tin "hurt"
            return
        rival.hp = hit["hp"]
        color = MATE_BLOW if not mine else (255, 150, 60) if burn or hit["crit"] else (214, 255, 140) if pet else WHITE
        self._float(f"{hit['damage']}!" if hit["crit"] else str(hit["damage"]), x, y, color)
        self.sound("hit")
        if hit["crit"]:
            self.scene.burst("chi_mang", spot[0], spot[1] - 30, 1 if spot[0] >= self.player.x else -1)
        if self.crowd:
            self.crowd.rouse(0.9 if hit["crit"] else 0.5)

    # -------------------------------------------------- tin tức
    def _hits(self, news: dict, spoils: dict) -> None:
        mine, pet, weapon = news["who"] == self.seat, news.get("pet", False), data.WEAPONS[news["weapon"]]
        charm = news.get("charm")                         # bùa Gò Ma tự đánh: chỉ hiện vài con số đầu của mình cho đỡ rối
        for row, hit in enumerate(news["hits"]):
            foe = self.mark(hit["foe"])
            if isinstance(foe, Duelist):
                self._clash(foe, hit, news.get("burn", False), pet, mine)
                continue
            if foe is None or not foe.alive:
                continue
            if pet and mine:
                self.pet.claw(foe, news["x"], news.get("skill", False))
            if foe.index in spoils:                       # con cả nhóm cùng đánh, mình cũng có phần
                hit["loot"] = spoils[foe.index]
            self._land(foe, hit, weapon, news["x"], news["y"], 0, news.get("burn", False) or bool(charm), pet=pet, quiet=not mine or charm and row >= charms.NUMBERS)
            if charm:
                foe.flash = 0.08
            elif not mine and not hit.get("miss"):
                self._float(str(hit["damage"]), foe.x + random.uniform(-10, 10), foe.y - foe.tall, MATE_BLOW)

    def _land(self, foe, hit: dict, weapon, x: float, y: float, knock: float, burn: bool, pet: bool = False, quiet: bool = False) -> None:
        if isinstance(foe, Duelist):
            self._clash(foe, hit, burn, pet, not quiet)
            return
        if foe is None or not foe.alive:                  # đã có tin khác báo con này gục rồi
            return
        super()._land(foe, hit, weapon, x, y, knock, burn, pet, quiet)
        if not foe.alive and "loot" not in hit:           # người khác hạ, mình không góp đủ sức nên không có phần
            self.target = None if self.target is foe else self.target
            self._fall(foe, weapon, x)
            self.scene.burst("khoi_tan", foe.x, foe.y, wait=0.4)
            if foe.kind.boss and not self.floor:          # ở tháp thì có tin "open" báo rồi
                self.scene.app.toast(f"Đã hạ {foe.kind.name}, nhưng bạn góp ít sức quá nên không có phần thưởng.", seconds=6)
                if self.verse:
                    self.verse.seconds = self.verse.clock

    def _on_hurt(self, news: dict) -> None:
        self.hot = 0.0 if self.night else HOT_SECONDS     # Gò Ma quái vây suốt, muốn về lúc nào cũng được
        self.toss(0.5, 26 if news["move"] == "dash" else 5)
        self._float(f"-{news['damage']}", self.player.x, self.player.y - 70, (255, 110, 96))
        self.sound("hurt")
        self.player.workout = None
        if news["fallen"] and news.get("out"):            # Đấu Trường: chỉ là bị loại, xuống khán đài xem tiếp
            self.fresh = 1.5
            self.scene.app.toast(news["message"], seconds=6)
        elif news.get("home"):                            # Vườn Quýt: về lại cổng vườn, tin "moved" tới ngay sau
            self.fresh = 1.0
            self.scene.fade = 1.0
            self.scene.app.toast(news["message"], seconds=6)
        elif news["fallen"]:
            self.over = True
            self.scene.enter("market")
            self.scene.app.toast(news["message"], seconds=6)

    def _on_down(self, news: dict) -> None:
        """Có người vừa bị người khác hạ; `by` là 0 thì người đó tự bỏ cuộc."""
        if self.crowd:
            self.crowd.rouse(1.0, "down", news["name"])
            if len(self.crowd.names) > 2:                 # còn hai người thì câu xướng tên người thắng tới ngay sau
                self.crowd.announce("down", news["name"])
            self.scene.burst("khoi_tan", news["x"], news["y"])
        if news["who"] == self.seat:
            return
        if rival := self.mark(data.RIVAL + news["who"]):
            rival.hp, rival.fell = 0, (news["x"], news["y"])
            if not self.crowd:
                self.scene.burst("khoi_tan", rival.x, rival.y)
        if not news["by"]:
            self.scene.app.toast(f"{news['name']} bỏ cuộc.")
        elif news["by"] == self.seat:
            self.fresh = 1.0                              # còn bấm dồn thì không bật Menu lên
            self.sound("bell")
            self.scene.app.toast(f"Bạn đã hạ {news['name']}!", seconds=5)
        else:
            self.scene.app.toast(f"{news['name']} vừa bị hạ.")

    def _on_dodged(self, _news: dict) -> None:
        self._float("Né!", self.player.x, self.player.y - 70, (150, 220, 255))

    def _on_pet_hurt(self, news: dict) -> None:
        if news["who"] == self.seat:
            self.pet.struck_by(news)
        elif mate := self.crew.get(news["who"]):
            self.effects.append({"kind": "spark", "x": mate.pet_x, "y": mate.pet_y - 10, "age": 0.0, "life": 0.25, "seed": 3, "cold": False, "size": 18})

    def _on_pet_skill(self, news: dict) -> None:
        if news["who"] == self.seat:
            self.pet.boom(news["gain"] if news["style"] == "peck" else None, news["style"] in ("ram", "pounce"))

    def _on_note(self, news: dict) -> None:
        self.scene.app.toast(news["text"], bad=True)

    def _on_puff(self, news: dict) -> None:
        self.effects.append({"kind": "puff", "x": news["x"], "y": news["y"], "age": 0.0, "life": 0.35})

    def _on_say(self, news: dict) -> None:
        self._shout(random.choice(LINES.get(self.foes[news["foe"]].kind.id, BOSS_LINES)))

    def _on_splash(self, news: dict) -> None:
        kind = {"egg": "yolk", "ink": "blot", "flame": "burst"}.get(news["what"], "puff")
        self.effects.append({"kind": kind, "x": news["x"], "y": news["y"], "age": 0.0, "life": 0.35 if kind == "burst" else 0.6})

    def _on_back(self, news: dict) -> None:
        """Phó bản: hết quái nhỏ thì boss ra, boss gọi thêm quái, đàn chuột cõng câu thơ mới."""
        foe = self.foes[news["foe"]]
        if not self.night:                                # ở Gò Ma thì `_mirror` đã đổi rồi
            foe.kind, foe.bless = self.breed(foe.kind.id, news["bless"]), news["bless"]
        foe.home = foe.x, foe.y                           # bộ luật đã chọn chỗ
        self.revive(foe.index, foe.kind.hp, foe.bless)

    def _on_rule(self, news: dict) -> None:
        self.rule.on(news)

    def _on_mad(self, news: dict) -> None:
        super()._go_mad(self.foes[news["foe"]])

    def _on_open(self, news: dict) -> None:
        """Tầng đã xong. Ai có phần thưởng của boss thì xem kết liễu xong cổng mới mở (_reward), ai góp ít quá thì chỉ được đi tiếp."""
        if self.seat in news["due"]:
            return
        if self.maze:
            self._open_gates(self.boss)
        else:
            self.cleared = True
            self.sound("bell")
            self.scene.app.toast(f"Đã hạ {self.boss.kind.name}! Đường lên tầng trên đã mở, nhưng bạn góp ít sức quá nên không có phần thưởng.", seconds=6)

    def _on_move(self, news: dict) -> None:
        """Quái vừa ra đòn."""
        foe = self.foes[news["foe"]]
        foe.move = news["move"]
        if foe.kind.sheet and foe.move != "dash":
            self._smash(foe)
        elif not pixelfx.strike(self.scene, foe) and news["move"] == "bite":
            self.effects.append(self._bite_mark(foe))
        elif news["move"] != "bite":
            self.sound({"dash": "cast", "fire": "cast", "stomp": "hit"}.get(news["move"], "plant"))

    def _smash(self, foe) -> None:
        """Boss có tấm hình riêng: đòn nào cũng bổ xuống trước mặt."""
        sheet = beasts.sheet(foe)
        self.sound("boom")
        self.jolt(3, 0.18)
        if foe.move == "stomp" and sheet.burst == "ice":
            self.scene.burst("vong_bang", foe.x, foe.y)
        elif foe.move == "spike":
            self.effects += [{"kind": sheet.burst, "key": foe.kind.id, "x": x, "y": y, "age": 0.0, "life": beasts.BURST_SECONDS} for x, y in beast.spikes(foe)]
        elif foe.move == "club" and sheet.burst in beasts.CLAWS:      # Miêu Tinh vồ, Vua Xương bổ chùy: ba vệt cào
            x, y, *_span = beast.front(foe)
            self.effects.append({"kind": "bite", "x": x, "y": y, "side": 1 if foe.way == "right" else -1, "age": 0.0, "life": 0.3, "size": 1.8, "tones": beasts.CLAWS[sheet.burst]})

    # ---- riêng từng phó bản
    def _on_goal(self, news: dict) -> None:
        self.night.goal(news)

    def _on_lot(self, news: dict) -> None:
        """Chần chừ lâu quá nên bộ luật rút bùa giúp."""
        self.night.chosen(news["charm"], self.night.status["charms"][news["charm"]])
        self.scene.app.toast(f"Hết giờ chọn, bạn rút được {data.CHARMS[news['charm']].name}.")

    def _on_charm(self, news: dict) -> None:
        self.night.play(news, self._actor(news["who"]))

    def _on_volley(self, news: dict) -> None:
        if actor := self._actor(news["who"]):
            self.night.volley(news, actor)

    def _on_nip(self, news: dict) -> None:
        self.effects.append({"kind": "bite", "x": news["x"], "y": news["y"], "side": news["side"], "age": 0.0, "life": 0.24, "size": 1.0})

    def _on_trap(self, news: dict) -> None:
        self.jolt(3, 0.4)
        self.sound("error")
        if news["who"] != self.seat:
            self.scene.app.toast(f"{news['name']} mở trúng rương bẫy, quái nhảy ra!", bad=True, seconds=5)

    def _actor(self, number: int):
        """Nhân vật mang số này, None nếu đã rời trận."""
        return self.player if number == self.seat else self.crew.get(number)

    def _on_swing(self, news: dict) -> None:
        mate = self.crew.get(news["who"])
        if mate is None:
            return
        weapon, side = data.WEAPONS[news["weapon"]], 1 if news["way"] == "right" else -1
        mate.swing = SWING
        if weapon.style == "arrow" and news["foe"] >= 0 and (foe := self.mark(news["foe"])):
            self.bolts.append({"x": mate.x, "y": mate.y - 24, "foe": foe, "fiery": weapon.effect == "burn", "age": 0.0})
        elif weapon.style in ("blade", "slash"):
            self.effects.append({"kind": "slash", "x": mate.x, "y": mate.y, "side": side, "reach": weapon.reach, "age": 0.0, "life": 0.2})

    def _on_cast(self, news: dict) -> None:
        if mate := self.crew.get(news["who"]):
            mate.swing = SWING
            foe = self.mark(news["foe"]) if 0 <= news["foe"] < len(self.foes) or news["foe"] >= data.RIVAL else None
            if foe:
                mate.face(foe.x - mate.x, 0.01)
            self.mimes[news["who"]] = arts.CASTS[news["art"]](Mime(self, mate), news["weapon"], 0, foe)
            self.sound("art")
            self._float(data.ARTS[news["art"]].name, mate.x, mate.y - 96, RIVAL_RED if mate.pk else MATE_BLOW)
            self._applaud(mate.name, news["art"])

    def _applaud(self, name: str, art: str) -> None:
        if self.crowd:
            self.crowd.rouse(0.8, "art", name, data.ARTS[art].name)

    def _on_train(self, news: dict) -> None:
        """Người khác đang tập võ ở Bờ Sông."""
        mate, prop = self.crew.get(news["who"]), next((prop for prop in self.map.props if prop.action == f"train:{news['tool']}"), None)
        if mate and prop:
            mate.workout = workout.Workout(prop, workout.side(prop, mate.x, self.scene.assets))

    # -------------------------------------------------- vẽ
    def draw_ground(self, view, ox: int, oy: int) -> None:
        pen, brush = sharp.pen(view), Brush(view, ox, oy)
        for rival in self.duels.values():
            if rival.open and rival.alive:                # vòng đỏ dưới chân người đánh được
                for color, wide in (((120, 24, 24), 18), ((236, 84, 70), 16)):
                    pen.ellipse(view, color, (rival.x - ox - wide, rival.y - oy - wide * 0.42, wide * 2, wide * 0.84), 2)
        for act in self.mimes.values():
            act.under(brush)
        super().draw_ground(view, ox, oy)

    def draw_air(self, view, ox: int, oy: int) -> None:
        super().draw_air(view, ox, oy)
        brush = Brush(view, ox, oy)
        for act in self.mimes.values():
            act.over(brush)
        for rival in self.duels.values():
            if rival.burning:
                for dx, high in ((-8, 4), (7, 10), (0, 30)):
                    brush.flame(rival.x + dx, rival.y - high, self.scene.time)
            if rival.cold:
                for i in range(3):
                    turn = self.scene.time * 3 + i * 2.1
                    brush.box(rival.x + math.cos(turn) * 16, rival.y - 30 + math.sin(turn) * 8, 2, 2, (170, 226, 255))
        for bolt in self.bolts:
            foe, k = bolt["foe"], bolt["age"] / BOLT
            goal = foe.x, foe.y - foe.tall / 2
            slope = math.degrees(math.atan2(bolt["y"] - goal[1], goal[0] - bolt["x"]))
            brush.arrow(bolt["x"] + (goal[0] - bolt["x"]) * k, bolt["y"] + (goal[1] - bolt["y"]) * k, slope, 0, bolt["fiery"])

    def draw_labels(self, ui) -> None:
        fighters = {who["id"] for who in self.bout["fighters"]} if self.bout else self.crew
        for key, mate in ((key, mate) for key, mate in self.crew.items() if key in fighters):      # máu của người khác, ngay dưới tên; người đánh được thì thanh đỏ
            x, y = self.scene._above(mate)
            ui.bar((x - 24, y + 6, 48, 5), mate.part, (110, 200, 90) if mate.part > 0.3 and not self.duels[key].open else (232, 84, 70))
        if self.cold > 0:
            x, y = self.scene.to_canvas(self.player.x, self.player.y - 86)
            ui.text("Lạnh cóng!", (x, y - 10), 14, (170, 226, 255), INK, "center")
        if self.crowd:
            self.crowd.draw_labels(self.scene, ui, self.standing)
        super().draw_labels(ui)
