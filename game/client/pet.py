"""Thú cưng đánh phụ: chọn con quái chủ đang đánh, chạy tới, ra đòn rồi chạy về sau lưng chủ.

Ở đây chỉ lo đường chạy, dáng ra đòn và chọn mục tiêu; sát thương, nhịp hồi, độ no và EXP do GameEngine quyết định
qua lệnh pet_strike, pet_skill (chiêu riêng, phím R), pet_hurt (nó trúng đòn). Đói thì chỉ đi theo; yếu máu thì lùi về sau lưng chủ;
hết máu thì gục một lúc rồi đứng dậy cạnh chủ (sự kiện pet_back). Ở trận chung thì core/arena.py lo cả đường chạy, xem PetShadow trong shared.py.
"""
from __future__ import annotations

import math

from ..core import data
from ..core.arena import FRONT, GUARD_REACH, HELP_REACH, MOVES, RAM_REACH, RAM_WIDE, RECALL, STUN, THROWN

CROW, BARK = (255, 226, 110), (255, 170, 90)  # màu sóng tiếng gáy, tiếng sủa
CLAW = ((226, 170, 60, 210), (255, 232, 150, 240), (255, 255, 255, 255))      # vệt cào vàng nhạt, khác vệt đỏ của quái


class Fighter:
    """Thú cưng của người chơi trong một trận đánh. Vị trí ghi thẳng vào pet_x, pet_y của Actor."""

    def __init__(self, hunt, start: dict):
        self.hunt = hunt
        now = hunt.session.now()
        self.part, self.hurt_at = start["part"], now      # phần máu lúc trúng đòn gần nhất, để tính máu đang hồi
        self.wake_at = now + start["down"] if start["down"] else 0.0      # đang gục thì tới lúc nào đứng dậy
        self.safe, self.shy = 0.0, False      # vừa trúng đòn còn bao lâu, đang lùi về vì yếu máu
        if self.wake_at:
            hunt.player.pet_down = 9.0
        self.kind: data.Pet | None = None
        self.foe = None                       # con đang nhắm tới
        self.cool = 0.0                       # còn bao lâu mới ra đòn tiếp được
        self.t: float | None = None           # đang ra đòn được bao lâu
        self.start = self.goal = (0.0, 0.0)
        self.struck = False
        self.rest = 0.0                       # còn bao lâu mới tung chiêu tiếp được
        self.plan, self.blow = (0.0, 0.0, 0.0, "back"), self._strike      # động tác đang diễn: (giây trúng, cả động tác, nhảy cao, kiểu), việc làm lúc trúng

    @property
    def owner(self):
        return self.hunt.player

    @property
    def name(self) -> str:
        return self.hunt.session.state.pet_name(self.kind.id)

    @property
    def hungry(self) -> bool:
        return self.kind is not None and self.hunt.session.state.pet_fed(self.kind.id) <= 0

    @property
    def x(self) -> float:
        return self.owner.pet_x

    @property
    def y(self) -> float:
        return self.owner.pet_y

    @property
    def standing(self) -> bool:
        """Đang ở trong trận, đánh được và bị đánh được."""
        return self.kind is not None and not self.wake_at

    @property
    def health(self) -> float:
        """Phần máu còn lại, 0 là đang gục."""
        return 0.0 if self.wake_at else data.pet_mend(self.part, self.hurt_at, self.hunt.session.now())

    @property
    def asleep(self) -> float:
        """Còn bao nhiêu giây nữa mới đứng dậy."""
        return max(0.0, self.wake_at - self.hunt.session.now()) if self.wake_at else 0.0

    # -------------------------------------------------- trúng đòn của quái
    def wince(self, damage: int) -> None:
        hunt = self.hunt
        hunt._float(f"-{damage}", self.x, self.y - 34, (255, 150, 110))
        hunt.effects.append({"kind": "spark", "x": self.x, "y": self.y - 10, "age": 0.0, "life": 0.25, "seed": 3, "cold": False, "size": 18})
        hunt.sound("hurt")

    def struck_by(self, blow: dict) -> None:
        hunt, owner = self.hunt, self.owner
        self.part, self.hurt_at = blow["part"], hunt.session.now()
        self.wince(blow["damage"])
        if blow["down"]:
            self.wake_at, owner.pet_down, owner.pet_moving = self.hurt_at + blow["down"], 0.0, False
            self.foe = self.t = None
            owner.pet_free, owner.pet_hop = True, 0.0
            for foe in hunt.foes:                         # quái đang đuổi nó quay lại đuổi chủ
                foe.hate, foe.lure = max(0.0, foe.hate), 0.0
            if self.kind:
                hunt.scene.app.toast(f"{self.name} bị đánh gục! {blow['down']} giây nữa nó mới tỉnh.", bad=True)

    def back(self, part: float) -> None:
        """Đứng dậy, hiện ngay cạnh chủ."""
        self.part, self.hurt_at, self.wake_at, self.shy = part, self.hunt.session.now(), 0.0, False
        self.owner.pet_down = None
        self._beside()

    def _beside(self) -> None:
        owner = self.owner
        owner.pet_x, owner.pet_y = owner.x + (24 if owner.way == "left" else -24), owner.y + 1
        self._release()
        self._dust()

    # -------------------------------------------------- cập nhật
    def update(self, dt: float) -> None:
        kind = data.PETS.get(self.owner.look.get("pet", ""))
        self.cool, self.rest, self.safe = max(0.0, self.cool - dt), max(0.0, self.rest - dt), max(0.0, self.safe - dt)
        if kind is not self.kind:             # vừa đổi hoặc cất thú cưng giữa trận
            self.kind, self.foe, self.t = kind, None, None
            self._release()
        if self.wake_at:
            self.owner.pet_free = True
            self.owner.pet_down = (self.owner.pet_down or 0.0) + dt
            return
        if kind is None:
            return
        self.shy = self.health < data.PET_FLEE[1 if self.shy else 0]
        if self.t is not None:
            self._leap(dt)
            return
        self.foe = None if self.hungry or self.shy else self._pick()
        if self.foe:
            self._hunt_down(dt)
        elif math.hypot(self.x - self.owner.x, self.y - self.owner.y) > RECALL:
            self._beside()
        elif self.owner.pet_free and self._run((self.owner.x, self.owner.y), dt) < 40:
            self._release()

    def _release(self) -> None:
        """Trả thú cưng về chế độ chạy theo sau."""
        self.owner.pet_free, self.owner.pet_hop = False, 0.0

    def _pick(self):
        """Con chủ vừa đánh hoặc đang nhắm; chưa có thì con đang đuổi tới gần chủ nhất."""
        hunt, owner = self.hunt, self.owner
        if hunt.over or hunt.cinema:
            return None
        if hunt.verse and not hunt.boss.alive:            # đàn chuột chữ: chỉ giúp hạ con chủ vừa đánh trúng, không mách con nào đúng
            foe = hunt.prey
            return foe if foe and foe.alive and foe.gap(owner.x, owner.y) <= HELP_REACH else None
        for foe in (hunt.target, hunt.prey):
            if foe and foe.alive and (foe is hunt.prey or foe.state not in ("roam", "home")) and foe.gap(owner.x, owner.y) <= HELP_REACH and hunt.sees(foe):
                return foe
        return next((foe for foe in hunt.near(owner.x, owner.y, GUARD_REACH) if foe.state not in ("roam", "home")), None)

    def _run(self, goal, dt: float) -> float:
        """Chạy về phía `goal`, trả về khoảng cách còn lại trước khi chạy."""
        owner = self.owner
        dx, dy = goal[0] - owner.pet_x, goal[1] - owner.pet_y
        gap = math.hypot(dx, dy)
        owner.pet_moving = gap > 2
        if owner.pet_moving:
            pace = min(gap, self.kind.speed * dt)
            owner.pet_x += dx / gap * pace
            owner.pet_y += dy / gap * pace
            owner.pet_step += dt * 1.6
            if abs(dx) > 1:
                owner.pet_way = "right" if dx > 0 else "left"
        return gap

    def _hunt_down(self, dt: float) -> None:
        owner, foe = self.owner, self.foe
        owner.pet_free = True
        room, hit, long, high, past = MOVES[self.kind.style]
        side = 1 if owner.pet_x > foe.x else -1       # luôn đánh từ bên hông và đứng trước con quái, khỏi bị nó che mất
        if self._run((foe.x + side * (foe.size + room), foe.y + FRONT), dt) > 6:
            return
        owner.pet_moving = False
        owner.pet_way = "left" if side > 0 else "right"
        if self.cool <= hit:                  # nhảy sớm một chút để đòn chạm đúng lúc hồi xong
            self._play((hit, long, high, "through" if past > 0 else "back"), self._strike,
                       (foe.x + side * (-foe.size - past if past > 0 else foe.size + past), foe.y + FRONT))
            if self.kind.style == "ram":
                self._dust()

    def _play(self, plan: tuple, blow, goal) -> None:
        """Bắt đầu một động tác từ chỗ đang đứng."""
        self.t, self.struck, self.start = 0.0, False, (self.owner.pet_x, self.owner.pet_y)
        self.plan, self.blow, self.goal, self.owner.pet_free = plan, blow, goal, True

    def _leap(self, dt: float) -> None:
        """Động tác ra đòn: lao vào, chạm thì báo trúng. back: bật lùi về chỗ lấy đà, through: chạy xuyên qua, stay: đứng lại ở đó."""
        owner, (hit, long, high, way) = self.owner, self.plan
        self.t += dt
        if self.t >= hit and not self.struck:
            self.struck = True
            self.blow()
        k = min(1.0, self.t / (long if way == "through" else hit))
        if way == "back" and self.t >= hit:
            k = max(0.0, 1 - (self.t - hit) / (long - hit))
        owner.pet_x = self.start[0] + (self.goal[0] - self.start[0]) * k
        owner.pet_y = self.start[1] + (self.goal[1] - self.start[1]) * k
        owner.pet_hop = high * math.sin(math.pi * min(1.0, self.t / long))
        owner.pet_moving = True
        owner.pet_step += dt * 2
        if self.t >= long:
            self.t, owner.pet_hop, owner.pet_moving = None, 0.0, False

    # -------------------------------------------------- trúng đòn
    def claw(self, foe, x: float, hard: bool) -> None:
        """Ba vệt cào khi thú cưng nhảy từ `x` tới cắn. `hard`: đang tung chiêu."""
        if self.kind and self.kind.style in (("pounce",) if hard else ("bite", "pounce")):
            side = 1 if foe.x >= x else -1
            self.hunt.effects.append({"kind": "bite", "x": foe.x - side * (6 if hard else 12), "y": foe.y, "side": side, "age": 0.0, "life": 0.34 if hard else 0.22,
                                      "size": 1.5 if hard else 0.6 if self.kind.style == "bite" else 0.8, "tones": CLAW})

    def _strike(self) -> None:
        hunt, owner, first, kind = self.hunt, self.owner, self.foe, self.kind
        if not first.alive or hunt.over or hunt.cinema:
            return
        foes = [first]
        if kind.targets > 1:
            foes += [foe for foe in hunt.near(first.x, first.y, RAM_WIDE) if foe is not first][:kind.targets - 1]
        x, y = self.start
        self.cool = kind.cooldown
        self.claw(first, x, False)

        def done(result):
            if result.ok:
                hunt.qi = result.payload["qi"]
                if hunt.verse:
                    hunt.verse.struck(result.payload, None)
                for entry in result.payload["hits"]:
                    hunt.pet_hit(hunt.foes[entry["foe"]], entry, x, y, kind.knock)
        hunt.session.request({"type": "pet_strike", "targets": [foe.index for foe in foes]}, done)

    # -------------------------------------------------- chiêu riêng
    def call(self) -> None:
        """Phím R: thú cưng tung chiêu."""
        hunt, app = self.hunt, self.hunt.scene.app
        if hunt.over or hunt.cinema:
            return
        if self.kind is None:
            app.toast("Bạn chưa dắt theo thú cưng. Bấm P để chọn nhé!", bad=True)
        elif self.wake_at:
            app.toast(f"{self.name} đang gục, {math.ceil(self.asleep)} giây nữa mới tỉnh.", bad=True)
        elif self.hungry:
            app.toast(f"{self.name} đói lả rồi. Bấm P để cho ăn nhé!", bad=True)
        elif self.rest <= 0:
            self._call()

    def _call(self) -> None:
        foes = self._marks()
        if data.PET_SKILLS[self.kind.id].targets and not foes:
            self.hunt.sound("error")
            self.hunt._float("Không có quái nhỏ nào đang đánh bạn" if self.kind.style == "bite" else "Quái ở xa quá",
                             self.owner.x, self.owner.y - 88, (255, 226, 170))
            self.rest = 0.3                           # khỏi hiện chữ liên tục
        else:
            self._cast(foes)

    def announce(self, skill) -> None:
        """Tên chiêu và hiệu ứng lúc bắt đầu."""
        hunt, owner, kind = self.hunt, self.owner, self.kind
        hunt._float(skill.name + "!", owner.pet_x, owner.pet_y - 38, (255, 236, 130))
        if kind.style in ("peck", "bite"):
            hunt.sound("bell" if kind.style == "peck" else "bite")
            color = CROW if kind.style == "peck" else BARK
            hunt.effects += [{"kind": "wave", "x": owner.pet_x, "y": owner.pet_y - 8, "age": -0.14 * i, "life": 0.6, "color": color,
                              "size": 46 if kind.style == "peck" else skill.reach * 0.6} for i in range(3)]
        else:
            hunt.sound("cast")
            self._dust()

    def boom(self, gain, landed: bool) -> None:
        """Chiêu vừa có hiệu lực: được thêm bao nhiêu Nội lực (None là chiêu khác), có con nào trúng không."""
        hunt, ram = self.hunt, self.kind is not None and self.kind.style == "ram"
        if gain is not None:
            hunt._float(f"+{gain} Nội lực", self.owner.x, self.owner.y - 78, (150, 210, 255))
        if landed:
            hunt.sound("boom" if ram else "slash")
            hunt.jolt(3 if ram else 2, 0.18)

    def _marks(self) -> list:
        """Những con sẽ trúng chiêu, con chính đứng đầu."""
        hunt, owner, skill = self.hunt, self.owner, data.PET_SKILLS[self.kind.id]
        near = hunt.near(owner.x, owner.y, skill.reach)
        if self.kind.style == "peck" or not near:
            return []
        if self.kind.style == "bite":
            return [foe for foe in near if not foe.kind.boss and foe.state not in ("roam", "home")][:skill.targets]
        picked = self._pick()
        if picked is None and hunt.verse and not hunt.boss.alive:
            return []
        first = picked if picked in near else near[0]
        around = [foe for foe in hunt.near(first.x, first.y, RAM_REACH) if foe is not first]
        return [first, *around][:skill.targets]

    def _cast(self, foes: list) -> None:
        owner, kind = self.owner, self.kind
        skill = data.PET_SKILLS[kind.id]
        self.rest = skill.rest
        self.announce(skill)
        if kind.style in ("peck", "bite"):                # đứng tại chỗ gáy hoặc sủa
            self._play((0.3, 0.6, 9, "stay"), lambda: self._send(foes), (owner.pet_x, owner.pet_y))
            return
        first = foes[0]
        dx, dy = first.x - owner.pet_x, first.y + FRONT - owner.pet_y
        owner.pet_way = "right" if dx >= 0 else "left"
        if kind.style == "pounce":
            side = 1 if dx >= 0 else -1
            self._play((0.32, 0.5, 44, "stay"), lambda: self._send(foes), (first.x - side * first.size, first.y + FRONT))
            return
        gap = max(1.0, math.hypot(dx, dy))                # húc xuyên qua con chính thêm một đoạn
        long = min(0.6, 0.2 + gap / 420)
        self._play((long * gap / (gap + 60), long, 0, "through"), lambda: self._send(foes), (owner.pet_x + dx * (1 + 60 / gap), owner.pet_y + dy * (1 + 60 / gap)))

    def _send(self, foes: list) -> None:
        """Tới lúc chiêu có hiệu lực: báo engine rồi diễn kết quả."""
        hunt, kind = self.hunt, self.kind
        skill, foes = data.PET_SKILLS[kind.id], [foe for foe in foes if foe.alive]
        if hunt.over or hunt.cinema or skill.targets and not foes:      # quái chết trước khi chiêu tới thì không tính hồi chiêu
            self.rest = 0.0
            return
        x, y = self.start

        def done(result):
            if not result.ok:
                self.rest = 0.5
                hunt.scene.app.toast(result.message, bad=True)
                return
            loot = result.payload
            self.rest, hunt.qi = loot["wait"], loot["qi"]
            if hunt.verse:
                hunt.verse.struck(loot, None)
            self.boom(loot.get("gain"), bool(loot["hits"]))
            for index in loot["lure"]:
                hunt.foes[index].taunt(loot["hold"])
            for entry in loot["hits"]:
                foe = hunt.foes[entry["foe"]]
                self.claw(foe, x, True)
                hunt.pet_hit(foe, entry, x, y, kind.knock * 2)
                if kind.style == "ram" and foe.alive and not foe.kind.boss:
                    foe.throw(THROWN, STUN)
        hunt.session.request({"type": "pet_skill", "targets": [foe.index for foe in foes]}, done)

    def _dust(self) -> None:
        self.hunt.effects.append({"kind": "puff", "x": self.owner.pet_x, "y": self.owner.pet_y - 3, "age": 0.0, "life": 0.35})

    # -------------------------------------------------- nhãn
    def draw_label(self, ui) -> None:
        """Cấp và vạch máu trên đầu thú cưng, thêm chữ nhắc khi nó đói hoặc đang rút lui."""
        if not self.standing:
            return
        state, scene = self.hunt.session.state, self.hunt.scene
        level = state.pet_level(self.kind.id)
        tall = scene.assets.pet(state.pet_skin(self.kind.id), "left", 0).get_height()
        x, y = scene.to_canvas(self.owner.pet_x, self.owner.pet_y - 5 - tall - self.owner.pet_hop)
        ui.text(f"Lv.{level}", (x, y - 5), 12, (226, 255, 170), (52, 33, 42), "center")
        health = self.health
        ui.bar((x - 16, y + 2, 32, 5), health, (232, 84, 70) if self.shy else (110, 200, 90))
        if self.shy:
            ui.text("Rút lui!", (x, y - 19), 13, (255, 160, 130), (52, 33, 42), "center")
        elif state.pet_fed(self.kind.id) <= data.PET_PECKISH:
            ui.text("Đói lả!" if self.hungry else "Đói...", (x, y - 19), 13, (255, 140, 120) if self.hungry else (255, 206, 120), (52, 33, 42), "center")
