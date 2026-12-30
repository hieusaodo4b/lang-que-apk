"""Tương tác với người chơi khác: hội thoại như với NPC, bảng thông tin, tổ đội và những lời mời đang chờ trả lời.

Luật nằm ở core/party.py. `who` là số của người đó trong làng, hoặc tên nếu là dân làng.
"""
from __future__ import annotations

from types import SimpleNamespace

import pygame

from ..core import data
from . import maps, windows
from .ui import BLUE, BROWN, GREEN, INK, MUTED, SIZE, WHITE

PANEL = pygame.Rect(8, 326, 116, 28)          # dòng đầu của cột tổ đội, ngay dưới nút Trò chuyện
MATE_GREEN = (170, 244, 150)                  # tên người cùng tổ
WHERE = "Bãi Tre, Vườn Quýt và mọi phó bản"      # những khu dân làng và bot trong tổ đi theo (data.PARTY_MAPS)


def ask(app, command: dict, then=None) -> None:
    """Gửi một lệnh tổ đội rồi báo kết quả."""
    def done(result):
        app.audio.play("bell" if result.ok else "error")
        if result.message:
            app.toast(result.message, bad=not result.ok, seconds=4)
        if result.ok and then:
            then(result)
    app.session.request(command, done)


def member(app, who) -> dict | None:
    """Người này trong tổ của mình, None là không cùng tổ."""
    return next((row for row in app.session.party()["rows"] if row["who"] == who and not row["me"]), None)


def invite(app, who, actor=None) -> None:
    def told(result):
        if result.payload["joined"]:
            if actor:
                actor.say("Đi liền! Chờ tui chút nghen.")
            if sum(row["folk"] for row in app.session.party()["rows"]) == 1:
                app.toast(f"Dân làng trong tổ sẽ theo bạn vào {WHERE}.", seconds=6)
    ask(app, {"type": "party_invite", "who": who}, told)


def choices(app, who, actor=None) -> list:
    """Nút tổ đội hợp với người này: mời vào, hoặc cho ra."""
    row = member(app, who)
    if row is None:
        return [("Mời tổ đội", lambda: invite(app, who, actor))]
    if app.session.party()["lead"] or row["mine"]:
        return [("Cho ra khỏi tổ", lambda: ask(app, {"type": "party_kick", "who": who}))]
    return []


class PersonWindow(windows.DialogWindow):
    """Nói chuyện với một người chơi hoặc dân làng, cùng khung với NPC."""

    def __init__(self, app, who, name: str, look: dict, words: str, actor=None):
        super().__init__(app, SimpleNamespace(name=name, look={slot: item for slot, item in look.items() if slot != "pet"}), "", [])
        self.who, self.actor, party = who, actor, app.session.party()["rows"]
        self.text = words + (f"\nTổ đội của bạn đang có {len(party)}/{data.PARTY_MAX} người." if len(party) > 1 else "")
        self.choices = [("Xem thông tin", lambda: app.open(CardWindow(app, who, actor))), *choices(app, who, actor), ("Chào nhé", None)]


class CardWindow(windows.Window):
    """Thông tin của một người khác. Máy chủ cho xem gì thì hiện nấy."""

    def __init__(self, app, who, actor=None):
        super().__init__(app)
        self.who, self.actor, self.card = who, actor, None

        def done(result):
            if result.ok:
                self.card = result.payload
            else:
                app.toast(result.message, bad=True)
                self.close()
        self.session.request({"type": "player_info", "who": who}, done)

    def draw(self, ui) -> None:
        area, card = self.frame(ui, 680, 420, "Thông tin người chơi"), self.card
        if card is None:
            ui.text("Đang xem...", area.center, 18, MUTED, align="center")
            return
        windows.preview(ui, pygame.Rect(area.x, area.y + 6, 190, area.h - 70), card["look"])
        left = area.x + 210
        name = ui.text(card["name"], (left, area.y + 6), 22, BLUE)
        ui.text(f"Cấp {card['level']}", (name.right + 12, area.y + 11), 17, BROWN)
        ui.text(card["title"], (left, area.y + 36), 15, GREEN)
        y = area.y + 64
        for text in card["rows"]:
            pygame.draw.circle(ui.canvas, (104, 206, 92), (left + 5, y + 11), 4)
            for line in ui.fonts.wrap(text, 16, area.right - left - 18):
                ui.text(line, (left + 16, y), 16, INK)
                y += 23
        buttons = [*choices(self.app, self.who, self.actor), ("Đóng", None)]
        for index, (label, action) in enumerate(buttons):
            if ui.button((area.right - 170 * (len(buttons) - index), area.bottom - 50, 160, 44), label, "wood" if action is None else "green", 17):
                self.close()
                if action:
                    action()


class PartyWindow(windows.Window):
    """Tổ đội: ai đang đi cùng, đang ở đâu; cho ra, rời tổ, hoặc đi phó bản luôn."""

    def draw(self, ui) -> None:
        area, party = self.frame(ui, 640, 440, "Tổ đội"), self.session.party()
        rows = party["rows"]
        for index in range(data.PARTY_MAX):
            rect = pygame.Rect(area.x, area.y + 4 + index * 66, area.w, 60)
            windows.panel(ui, rect)
            if index >= len(rows):
                ui.text("Còn trống. Bấm vào người chơi hay dân làng để mời.", (rect.x + 14, rect.centery - 10), 15, MUTED)
                if index == len(rows) and ui.button((rect.right - 114, rect.y + 11, 104, 38), "Tạo bot", "green", 15):
                    self.app.open(BotWindow(self.app))
                continue
            row = rows[index]
            face(ui, pygame.Rect(rect.x + 8, rect.y + 5, 50, 50), row["look"])
            name = ui.text(row["name"], (rect.x + 70, rect.y + 8), 18, BLUE if row["me"] else INK)
            ui.text(f"Cấp {row['level']}" + (", tổ trưởng" if row["who"] == party["head"] else f", bot {row['bot']}" if row["bot"] else ", dân làng" if row["folk"] else ""), (name.right + 10, rect.y + 11), 14, BROWN)
            place = self.app.scene.maps[row["map"]].name if row["map"] in self.app.scene.maps else f"Chờ bạn vào {WHERE}"
            ui.text(place, (rect.x + 70, rect.y + 33), 14, MUTED)
            if not row["me"] and (party["lead"] or row["mine"]) and ui.button((rect.right - 104, rect.y + 11, 94, 38), "Cho ra", "red", 15):
                ask(self.app, {"type": "party_kick", "who": row["who"]})
        if ui.button((area.x, area.bottom - 50, 200, 44), "Rời tổ đội", "wood", 17, len(rows) > 1):
            ask(self.app, {"type": "party_leave"})
        if ui.button((area.right - 260, area.bottom - 50, 260, 44), "Đi Tàng Kinh Các", "green", 17, self.state.level >= data.TOWER_LEVEL):
            self.close()
            self.app.open(windows.TowerWindow(self.app))


class BotWindow(windows.Window):
    """Tạo một bot đi cùng tổ: tên, dáng, vũ khí, tay nghề."""
    guided = False                                # phím chữ dành cho ô nhập tên

    def __init__(self, app):
        super().__init__(app)
        taken = {row["name"] for row in self.session.party()["rows"]}
        self.looks = tuple(data.FOLK)
        self.look = next(index for index, name in enumerate(self.looks) if name not in taken)
        self.name, self.weapon, self.skill = self.looks[self.look], next(iter(data.BOT_ARMS)), data.MODE

    def turn(self, way: int) -> None:
        """Đổi dáng; chưa tự đặt tên thì tên đổi theo."""
        plain = self.name == self.looks[self.look]
        self.look = (self.look + way) % len(self.looks)
        if plain:
            self.name = self.looks[self.look]

    def draw(self, ui) -> None:
        area = self.frame(ui, 640, 400, "Tạo bot đi cùng")
        look = {slot: item for slot, item in data.FOLK[self.looks[self.look]].items() if slot != "pet"} | {"weapon": self.weapon}
        windows.preview(ui, pygame.Rect(area.x, area.y + 6, 180, 212), look)
        for key in ui.keys if ui.enabled else ():
            if key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.turn(1 if key == pygame.K_RIGHT else -1)
        if ui.button((area.x, area.y + 226, 56, 36), "<", "wood", 17):
            self.turn(-1)
        ui.text("Đổi dáng", (area.x + 90, area.y + 244), 15, BROWN, align="center")
        if ui.button((area.x + 124, area.y + 226, 56, 36), ">", "wood", 17):
            self.turn(1)
        left, wide = area.x + 204, (area.right - area.x - 204 - 16) // 3
        ui.text("Tên", (left, area.y + 14), 17, BROWN)
        self.name = ui.field((left + 60, area.y + 4, area.right - left - 60, 42), self.name, data.NAME_MAX, "Nhập tên...")
        for title, y, table, field in (("Vũ khí", 58, data.BOT_ARMS, "weapon"), ("Tay nghề", 160, data.BOT_SKILLS, "skill")):
            ui.text(title, (left, area.y + y), 17, BROWN)
            for index, (key, row) in enumerate(table.items()):
                if ui.button((left + index * (wide + 8), area.y + y + 26, wide, 38), row[0], "orange" if key == getattr(self, field) else "wood", 16):
                    setattr(self, field, key)
            ui.text(table[getattr(self, field)][-1], (left, area.y + y + 70), 15, GREEN)
        ui.text(f"Bot cùng cấp {self.state.level} với bạn, theo bạn vào {WHERE}.", (area.x, area.bottom - 74), 14, MUTED)
        ready = len(self.name.strip()) >= data.NAME_MIN
        if ui.button((area.centerx - 110, area.bottom - 48, 220, 44), "Cho vào tổ (Enter)", "green", 17, ready) or ready and ui.enabled and ui.enter:
            ask(self.app, {"type": "party_bot", "name": self.name, "look": self.looks[self.look], "weapon": self.weapon, "skill": self.skill}, lambda _result: self.close())


def face(ui, box: pygame.Rect, look: dict) -> None:
    """Chân dung nhỏ: từ ngực trở lên."""
    pygame.draw.rect(ui.canvas, (176, 216, 122), box, border_radius=6)
    picture = maps.resize(ui.assets.avatar({slot: item for slot, item in look.items() if slot not in ("weapon", "cape", "pet")}, "left", 0), 100, 1.5)
    clip = ui.canvas.get_clip()
    ui.canvas.set_clip(box.clip(clip))
    ui.canvas.blit(picture, picture.get_rect(midbottom=(box.centerx, box.bottom + 46)))
    ui.canvas.set_clip(clip)


def draw_panel(app) -> None:
    """Cột tổ đội ở mép trái: tên và máu của những người đi cùng, bấm vào thì nói chuyện."""
    ui, rows = app.ui, [row for row in app.session.party()["rows"] if not row["me"]]
    for index, row in enumerate(rows):
        rect = PANEL.move(0, index * PANEL.h)
        ui.text(row["name"], (rect.x + 2, rect.y), 14, MATE_GREEN if row["map"] == app.session.state.map_id else WHITE, INK)
        ui.bar((rect.x + 2, rect.y + 20, 92, 6), row["part"], (110, 200, 90) if row["part"] > 0.3 else (232, 84, 70))
        if ui.hover(rect):
            ui.tooltip = f"{row['name']}, cấp {row['level']}, cùng tổ đội"
        if ui.clicked(rect):
            app.audio.play("click")
            app.open(PersonWindow(app, row["who"], row["name"], row["look"], "Mình đi cùng nhau nhé!"))


# ================================================================ lời mời
class Ask:
    """Một lời mời đang chờ trả lời. Không chiếm phím Enter hay che màn hình, vì có thể tới giữa lúc đang đánh."""

    def __init__(self, text: str, left: float, yes: str, go, no=None):
        self.text, self.left, self.yes, self.go, self.no = text, left, yes, go, no


def hear(app, event: dict) -> None:
    """Sự kiện `party_ask`: có người mời vào tổ. `party_go`: người trong tổ vừa vào phó bản."""
    app.audio.play("bell")
    if event["kind"] == "party_ask":
        def answer(yes: bool):
            return lambda: ask(app, {"type": "party_answer", "who": event["who"], "yes": yes})
        app.asks.append(Ask(f"{event['name']} (cấp {event['level']}) mời bạn vào tổ đội", event["left"], "Vào tổ (Y)", answer(True), answer(False)))
        return
    name = app.scene.maps[event["map"]].name if event["map"] in app.scene.maps else event["map"]
    app.asks.append(Ask(f"{event['name']} vừa vào {name} ({data.MODES[event['mode']].name}). Đi cùng chứ?", event["left"], "Đi cùng (Y)",
                        lambda: app.scene.travel(event["map"], event["mode"])))


def reply(app, yes: bool) -> None:
    """Trả lời lời mời đứng đầu."""
    if app.asks:
        first = app.asks.pop(0)
        run = first.go if yes else first.no
        if run:
            run()


def draw_ask(app) -> None:
    if not app.asks:
        return
    ui, first = app.ui, app.asks[0]
    wide = max(330, ui.fonts.font(16).size(first.text)[0] + 40)
    box = pygame.Rect(0, 78, wide, 84)
    box.centerx = SIZE[0] // 2
    windows.strip(ui, box)
    ui.text(first.text, (box.centerx, box.y + 22), 16, WHITE, align="center")
    if ui.button((box.centerx - 150, box.y + 40, 145, 34), first.yes, "green", 15, spot=False):
        reply(app, True)
    elif ui.button((box.centerx + 5, box.y + 40, 145, 34), f"Thôi ({round(first.left)})", "wood", 15, spot=False):
        reply(app, False)