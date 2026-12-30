"""Một đêm ở Gò Ma nhìn từ máy người chơi: đốm sáng, đèn, sét, chuông, tên bùa và ba lá bùa đang mời.

Quái ra ở đâu, ai nhặt đốm nào, bùa đánh trúng con nào đều do bộ luật lo (core/mound.py, core/dungeons.py); ở đây chỉ vẽ lại.
"""
from __future__ import annotations

import math
import random

import pygame

from ..core import data
from ..core.dungeons import ARROW_SPEED, LAMP_SECONDS
from . import maps
from .fx import ease
from .ui import BLUE, BROWN, GREEN, MUTED

NUMBERS = 4                                   # mỗi nhịp bùa hiện mấy con số sát thương


class NightWalk:
    def __init__(self, hunt, start: dict):
        self.hunt = hunt
        self.status, self.best = start, start["best"]      # tình hình bộ luật báo về, kỷ lục trước đêm nay
        self.orbs: dict[int, dict] = {}       # đốm sáng dưới đất
        self.lamps: list[dict] = []           # đốm lửa Hồn Đăng đang bay
        self.arrows: list[dict] = []          # mũi tên bùa của Song Tiễn đang bay
        self.shows: list[dict] = []           # sét, chuông đang diễn
        self.records = False                  # đã báo phá kỷ lục chưa

    # -------------------------------------------------- tiện ích
    @property
    def player(self):
        return self.hunt.player

    def worth(self, charm: str) -> float:
        rank = self.status["charms"].get(charm, 0)
        return data.CHARMS[charm].worth[rank - 1] if rank else 0

    @property
    def haste(self) -> float:
        """Thần Hành: chạy nhanh hơn mấy lần."""
        return 1 + self.worth("than_hanh") / 100

    # -------------------------------------------------- tin từ bộ luật
    def read(self, view: dict) -> None:
        hunt, app, asked = self.hunt, self.hunt.scene.app, bool(self.status["offer"])
        self.status, seen = view, {key: (x, y) for key, x, y in view["orbs"]}
        if len(self.orbs.keys() - seen.keys()):
            hunt.sound("plant")
        self.orbs = {key: {"age": 0.0, **self.orbs.get(key, {}), "x": x, "y": y} for key, (x, y) in seen.items()}
        if not self.records and self.best >= data.MOUND_GOAL and view["time"] > self.best:
            self.records = True
            hunt.sound("level")
            app.toast(f"Kỷ lục mới! Bạn đã qua mốc {data.fmt_time(self.best)}.", seconds=6)
        if view["offer"] and not hunt.over and not hunt.final:      # còn lá bùa chưa chọn
            if not asked:
                hunt.sound("level")
            app.open_charms()

    def goal(self, news: dict) -> None:
        """Vừa trụ đủ giờ để qua ải."""
        app = self.hunt.scene.app
        self.hunt.sound("level")
        app.toast(f"Trụ đủ {data.MOUND_GOAL // 60} phút, qua ải rồi! " + ("Rương quà chờ bạn lúc rời Gò Ma. " if news["prize"] else "") + "Đánh tiếp để phá kỷ lục nhé.", seconds=8)
        if news["title"]:
            app.toast(f"Dân làng gọi bạn là {news['title']}! Đổi danh hiệu trong Sổ làng (phím L).", seconds=9)

    def chosen(self, key: str, rank: int) -> None:
        """Vừa có thêm một lá bùa."""
        self.hunt.scene.floats.append([f"{data.CHARMS[key].name} bậc {rank}!", self.player.x, self.player.y - 96, 0.0, (190, 255, 170)])

    def play(self, news: dict, actor) -> None:
        """Bùa của `actor` vừa tới nhịp đánh."""
        key, x, y, foes = news["charm"], news["x"], news["y"], [self.hunt.foes[index] for index in news["foes"]]
        if key == "hon_dang":                                 # ít quái hơn đốm lửa thì nhiều đốm cùng tìm một con
            self.lamps += [{"foe": foes[i % len(foes)], "t": 0.0, "x": x, "y": y - 40, "bend": random.uniform(-60, 60)} for i in range(news["count"])]
        elif key == "sam":
            self.shows += [{"kind": "sam", "age": 0.0, "life": 0.36, "x": foe.x, "y": foe.y, "seed": random.randrange(999)} for foe in foes]
        elif key == "chuong":
            self.shows.append({"kind": "chuong", "age": 0.0, "life": 0.6, "x": x, "y": y, "reach": news["reach"]})
        if actor is self.player and key in ("sam", "chuong"):
            self.hunt.sound("boom" if key == "sam" else "bell")

    def volley(self, news: dict, actor) -> None:
        """Song Tiễn: mỗi mũi tên bùa bay tới một con quái khác."""
        self.arrows += [{"foe": self.hunt.foes[index], "x": actor.x, "y": actor.y - 24, "wait": i * 0.05, "angle": 0.0} for i, index in enumerate(news["foes"])]

    # -------------------------------------------------- mỗi khung hình
    def update(self, dt: float) -> None:
        for thing in (*self.shows, *self.orbs.values()):
            thing["age"] += dt
        self.shows = [show for show in self.shows if show["age"] < show["life"]]
        for lamp in self.lamps:
            lamp["t"] += dt / LAMP_SECONDS
        self.lamps = [lamp for lamp in self.lamps if lamp["t"] < 1]
        self.arrows = [arrow for arrow in self.arrows if self._fly(arrow, dt)]

    @staticmethod
    def _fly(arrow: dict, dt: float) -> bool:
        """Mũi tên bùa bay thêm một nhịp; tới nơi thì trả về False."""
        arrow["wait"] -= dt
        if arrow["wait"] > 0:
            return True
        foe = arrow["foe"]
        dx, dy = foe.x - arrow["x"], foe.y - foe.tall / 2 - arrow["y"]
        gap = math.hypot(dx, dy)
        arrow["angle"] = math.degrees(math.atan2(-dy, dx))
        if not foe.alive or gap < ARROW_SPEED * dt + 6:
            return False
        arrow["x"] += dx / gap * ARROW_SPEED * dt
        arrow["y"] += dy / gap * ARROW_SPEED * dt
        return True

    # -------------------------------------------------- vẽ
    def under(self, brush) -> None:
        """Vòng lửa và đốm sáng, nằm dưới chân mọi thứ."""
        time, screen = self.hunt.scene.time, brush.view.get_rect().inflate(40, 60)
        picture = maps.resize(self.hunt.scene.assets.image("props/dom_sang"), 60)
        fires = [(self.hunt.crew[key], reach) for key, reach in self.status.get("fires", ()) if key in self.hunt.crew]      # vòng lửa của người khác
        for who, reach in (*fires, *([(self.player, self.worth("vong_lua"))] if self.worth("vong_lua") else ())):
            x, y = who.x, who.y
            brush.oval(x, y, reach, reach * 0.62, (255, 120, 40, 34))
            brush.ring(x, y, reach, (232, 96, 36, 150), 2, 0.62)
            for i in range(10):
                turn = time * 1.7 + i * math.tau / 10
                brush.flame(x + math.cos(turn) * reach, y + math.sin(turn) * reach * 0.62, time + i, 0.9)
        for key, orb in self.orbs.items():
            if screen.collidepoint(orb["x"] - brush.ox, orb["y"] - brush.oy):
                hop = 2 * math.sin(time * 4 + key) + 14 * math.sin(math.pi * min(1.0, orb["age"] / 0.3))
                brush.glow(orb["x"], orb["y"] - 8, 12, (110, 220, 255), 0.7)
                brush.stamp(picture, orb["x"], orb["y"] - hop)

    def over(self, brush) -> None:
        for lamp in self.lamps:
            foe, k = lamp["foe"], ease(lamp["t"], 0, 1)
            side = lamp["bend"] * math.sin(k * math.pi)
            x, y = lamp["x"] + (foe.x - lamp["x"]) * k + side * 0.4, lamp["y"] + (foe.y - foe.tall / 2 - lamp["y"]) * k + side
            brush.glow(x, y, 13, (255, 150, 60), 1)
            brush.dot(x, y, 4, (255, 120, 50))
            brush.dot(x, y - 1, 2, (255, 246, 190))
        for arrow in self.arrows:
            if arrow["wait"] <= 0:
                brush.arrow(arrow["x"], arrow["y"], arrow["angle"], 22)
        for show in self.shows:
            t, x, y = show["age"] / show["life"], show.get("x"), show.get("y")
            if show["kind"] == "sam":
                rng, points = random.Random(show["seed"]), [(x, y - 6)]
                while points[-1][1] > y - 230:            # tia sét gấp khúc từ trên trời xuống
                    points.append((x + rng.uniform(-16, 16), points[-1][1] - rng.uniform(20, 38)))
                for color, width in (((120, 170, 255, round(150 * (1 - t))), 7), ((255, 246, 190, round(255 * (1 - t))), 2.4)):
                    brush.shapes([((a, b), color, width) for a, b in zip(points, points[1:])])
                brush.glow(x, y - 10, 34, (170, 200, 255), 1 - t)
                brush.sparks(x, y - 10, t, show["seed"], 8, 26)
            elif show["kind"] == "chuong":
                for late in (0.0, 0.18):
                    if t > late:
                        brush.ring(x, y, show["reach"] * ease(t, late, 1), (255, 226, 120, round(230 * (1 - t))), 4, 0.62)
                bell = self.hunt.scene.assets.image("ui/bua_chuong")
                brush.stamp(bell, x + 4 * math.sin(t * 24), y - 88 - 8 * ease(t, 0, 0.3), 255 * (1 - ease(t, 0.6, 1)))


def charm_card(ui, rect: pygame.Rect, key: str, rank: int, hot: bool) -> bool:
    """Một lá bùa đang mời: hình, tên, bậc sắp có và tác dụng ở bậc đó. Trả về True khi được chọn."""
    charm = data.CHARMS[key]
    hit = ui.card(rect, hot)
    scroll = pygame.transform.scale_by(ui.assets.image("ui/cuon_bua"), 3)
    ui.canvas.blit(scroll, scroll.get_rect(center=(rect.centerx, rect.y + 62)))
    icon = pygame.transform.scale_by(ui.assets.image(f"ui/bua_{key}"), 2)
    ui.canvas.blit(icon, icon.get_rect(center=(rect.centerx, rect.y + 62)))
    ui.text(charm.name, (rect.centerx, rect.y + 126), 20, BLUE, align="center")
    ui.text(f"Bậc {rank + 1}/{len(charm.worth)}" if rank else "Bùa mới", (rect.centerx, rect.y + 149), 14, BROWN if rank else GREEN, align="center")
    for row, line in enumerate(ui.fonts.wrap(charm.note.format(f"{charm.worth[rank]:g}".replace(".", ",")), 15, rect.w - 26)):
        ui.text(line, (rect.centerx, rect.y + 176 + row * 20), 15, align="center")
    if rank:
        ui.text(f"Đang có: {charm.worth[rank - 1]:g}".replace(".", ","), (rect.centerx, rect.bottom - 20), 13, MUTED, align="center")
    return hit