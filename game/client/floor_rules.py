"""Vẽ luật riêng của từng phòng trên Đỉnh Các: đào rơi, bóng trong gương, vòng sáng và sóng chuông. Luật nằm ở core/rules.py, ở đây chỉ vẽ lại những gì trận chung báo về.

Mỗi lớp có: read (bản chụp mới), on (tin vừa xảy ra), under (vẽ dưới chân mọi người), rows (hình xếp lớp trước sau cùng nhân vật), over (vẽ trên cùng).
"""
from __future__ import annotations

import math

from ..core import data
from ..core.rules import LIGHT, PEACH_FALL, PEACH_LIE, WAVE
from . import maps
from .fx import out

GOLDEN, PALE = (255, 206, 90), (255, 246, 206)


class RuleWalk:
    shadow = 80                               # bóng đổ dưới chân quái đậm nhạt ra sao

    def __init__(self, hunt):
        self.hunt = hunt

    def read(self, view: dict) -> None:
        pass

    def on(self, news: dict) -> None:
        pass

    def under(self, brush) -> None:
        pass

    def rows(self) -> list:
        return []

    def over(self, brush) -> None:
        pass


class PeachWalk(RuleWalk):
    peaches: tuple = ()

    def read(self, view) -> None:
        self.peaches = view["peaches"]

    def on(self, news) -> None:
        hunt = self.hunt
        if news["what"] == "steal":
            thief = hunt.foes[news["foe"]]
            hunt._float("Khẹc khẹc!", thief.x, thief.y - thief.tall - 16, (255, 226, 120))
            hunt.sound("bite")
            return
        x, y = news["x"], news["y"]
        hunt.sound("harvest")
        if news["who"] == hunt.seat:
            hunt.scene.burst("hoi_mau", hunt.player.x, hunt.player.y, follow=hunt.player)
            hunt._float(f"+{news['gain']} máu" if news["gain"] else "Giành được đào!", hunt.player.x, hunt.player.y - 70, (140, 240, 130))
        elif news["who"]:
            hunt.effects.append({"kind": "puff", "x": x, "y": y - 6, "age": 0.0, "life": 0.35})
        else:
            foe = hunt.foes[news["foe"]]
            hunt.scene.burst("hoi_mau", foe.x, foe.y, follow=foe)
            hunt._float(f"{foe.kind.name} ăn mất đào!", foe.x, foe.y - foe.tall - 14, (255, 150, 130))

    def under(self, brush) -> None:
        for peach in self.peaches:
            if peach["thief"] >= 0:
                continue
            k = min(1.0, peach["age"] / PEACH_FALL)
            if k == 1:
                pulse = 0.5 + 0.5 * math.sin(self.hunt.scene.time * 5 + peach["id"])
                brush.glow(peach["x"], peach["y"] - 6, 22, (255, 190, 150), 0.35 + 0.25 * pulse)
                brush.ring(peach["x"], peach["y"], 13 + 3 * pulse, PALE, 1)
            brush.oval(peach["x"], peach["y"], 4 + 6 * k, 2 + 2.5 * k, (20, 30, 20, 110))

    def rows(self) -> list:
        hunt, found = self.hunt, []
        zoom = hunt.map.zoom(100)
        picture = maps.resize(hunt.scene.assets.image("props/qua_dao"), 100, zoom)
        for peach in self.peaches:
            x, y, lift = peach["x"], peach["y"], 110 * (1 - min(1.0, peach["age"] / PEACH_FALL)) ** 2
            if peach["thief"] >= 0:                       # khỉ đội trên đầu
                foe = hunt.foes[peach["thief"]]
                x, y, lift = foe.x, foe.y + 1, foe.tall - 4
            elif peach["age"] > PEACH_FALL + PEACH_LIE - 2.5 and int(hunt.scene.time * 8) % 2:
                continue                                  # sắp hỏng thì nhấp nháy
            found.append((y, 390, picture, (x - 10, y - 20 - lift), zoom))
        return found


class MirrorWalk(RuleWalk):
    shadow = 190                              # nền caro tối, bóng phải đậm thì mới nhận ra con thật

    def __init__(self, hunt):
        super().__init__(hunt)
        self.mask = ""

    def read(self, view) -> None:
        hunt, self.mask = self.hunt, view["mask"]
        boss = hunt.foes[-1]
        bless = boss.bless if boss.kind.id == self.mask else ""
        for foe in hunt.foes[len(data.TOWER[hunt.floor - 1].mobs):-1]:
            foe.ghost = True                              # bóng giả: bộ luật báo đang giả con nào
            if self.mask and (foe.kind.id, foe.bless) != (self.mask, bless):
                foe.bless, foe.kind = bless, hunt.breed(self.mask, bless)
        for foe in hunt.foes:
            foe.look = (view["look"] or data.NPCS[foe.kind.npc].look) if foe.kind.npc else None      # boss mặc đồ của người đánh đau nhất

    def on(self, news) -> None:
        hunt = self.hunt
        if news["what"] == "split":
            hunt.target = hunt.prey = None
            hunt.sound("art")
            hunt.jolt(3, 0.2)
            hunt._shout("Đâu mới là ta?")
            for index in news["foes"]:
                hunt.scene.burst("khoi_tan", hunt.foes[index].x, hunt.foes[index].y)
            hunt._float("Con thật có bóng đổ dưới chân", hunt.player.x, hunt.player.y - 92, PALE)
            return
        for index in news["foes"] if news["what"] == "merge" else (news["foe"],):
            foe = hunt.foes[index]
            foe.hp = 0
            hunt.effects += [{"kind": "spark", "x": foe.x + dx, "y": foe.y - 26 + dy, "age": -0.05 * i, "life": 0.45, "seed": i + 2, "cold": True, "size": 34}
                             for i, (dx, dy) in enumerate(((0, 0), (-12, -12), (12, 8)))]
        if news["what"] == "glass":
            hunt.sound("hit")
            hunt.target = None if hunt.target is hunt.foes[news["foe"]] else hunt.target
            if news["who"] == hunt.seat:
                hunt.jolt(4, 0.2)
                hunt._float("Nhầm rồi, gương vỡ!", hunt.player.x, hunt.player.y - 92, (255, 170, 150))


class BellWalk(RuleWalk):
    spot, t, beat = None, -1.0, 1.0

    def read(self, view) -> None:
        self.spot, self.t, self.beat = view["spot"], view["t"], view["beat"]

    def on(self, news) -> None:
        hunt, ring = self.hunt, news["ring"]
        hunt.sound("boom" if ring == 3 else "bell")
        hunt.jolt(5 if ring == 3 else 2, 0.35 if ring == 3 else 0.15)
        hunt._float(("Boong!", "Boong! Boong!", "BOONG!!!")[ring - 1], *BELL, GOLDEN)

    def under(self, brush) -> None:
        if self.spot:
            shelter(brush, self.spot, self.t / (self.beat * 2), self.hunt.scene.time)

    def over(self, brush) -> None:
        if self.spot:
            boom(brush, self.t - self.beat * 2, self.spot)


BELL = 380, 96                                # giữa quả chuông lớn, chỗ sóng âm phát ra


def shelter(brush, spot, k: float, time: float) -> None:
    """Vòng sáng an toàn; `k` từ 0 tới 1 là sắp tới tiếng chuông cuối, vòng ngoài thu dần lại cho người chơi canh giờ."""
    (x, y), (wide, tall) = spot, LIGHT
    brush.oval(x, y, wide, tall, (*GOLDEN, 90 + int(40 * math.sin(time * 9))))
    brush.oval(x, y, wide, tall, PALE, 3)
    if k < 1:
        grow = 1 + 1.4 * (1 - k)
        brush.oval(x, y, wide * grow, tall * grow, (*GOLDEN, 230), 2)
    brush.glow(x, y, 60, GOLDEN, 0.5)
    for i in range(6):                                    # đốm sáng bay lên trong vòng
        v, a = (time * 0.7 + i / 6) % 1, i * math.tau / 6
        brush.box(x + math.cos(a) * wide * 0.7, y + math.sin(a) * tall * 0.7 - 40 * v, 2, 2, PALE)


def boom(brush, t: float, spot) -> None:
    """Sóng âm từ quả chuông lan ra khắp phòng."""
    if not 0 <= t < WAVE:
        return
    for i in range(5):
        size = 40 + 760 * out((t - i * 0.05) / WAVE)
        if t > i * 0.05:
            brush.oval(*BELL, size, size * 0.62, (*(PALE if i % 2 else GOLDEN), int(230 * (1 - t / WAVE))), 7 - i)
    brush.ring(*spot, LIGHT[0] + 3, WHITE_GLOW, 3, LIGHT[1] / LIGHT[0])


WHITE_GLOW = (255, 255, 240)
WALKS = {6: PeachWalk, 7: MirrorWalk, 8: BellWalk}