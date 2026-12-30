"""Dựng lại làng và Sổ làng: bảng góp sức, cảnh công trình dựng xong, sổ sưu tầm, bảng chọn danh hiệu."""
from __future__ import annotations

import math
import random

import pygame

from ..core import data
from . import beasts, skins
from .maps import overview
from .ui import BLUE, BROWN, GREEN, INK, MUTED, RED
from .windows import Window, pager, shrink

PAPER, EDGE = (250, 234, 198), (186, 144, 96)


def thing(key: str) -> str:
    return "Thóc" if key == "thoc" else data.ITEMS[key].name


def picture(assets, key: str) -> pygame.Surface:
    return assets.scaled("ui/thoc") if key == "thoc" else assets.icon(key)


def person(assets, npc: str, size) -> pygame.Surface:
    """Nửa người trên của một NPC, thu cho vừa ô."""
    body = assets.avatar(data.NPCS[npc].look, "left", 0)
    box = body.get_bounding_rect()
    return shrink(body.subsurface((box.x, box.y, box.w, min(box.h, 46))), size)


# ================================================================ bảng góp sức
class WorksWindow(Window):
    """Những thứ một công trình còn thiếu. `here`: đang gặp người nhờ hoặc đứng cạnh công trình thì mới góp được."""

    def __init__(self, app, project: str = "", here: bool = True):
        super().__init__(app)
        current = self.state.project
        self.project = data.PROJECTS[project] if project else current or list(data.PROJECTS.values())[-1]
        self.here = here
        self.key = next((key for key, _left in self._left()), "thoc")
        self.amount = 0                               # 0: góp nhiều nhất có thể

    def _left(self) -> list:
        """(món, còn thiếu bao nhiêu), xếp theo bảng."""
        given = self.state.given if self.state.project is self.project else {}
        return [(key, need - given.get(key, 0)) for key, need in self.project.wants.items() if need > given.get(key, 0)]

    def _have(self, key: str) -> int:
        return self.state.thoc if key == "thoc" else self.state.count(key)

    def draw(self, ui) -> None:
        project, state = self.project, self.state
        area = self.frame(ui, 820, 462, f"Dựng lại làng: {project.name}")
        done, current = project.id in state.built, state.project is project
        left = dict(self._left()) if not done else {}
        total = sum(1 - left.get(key, 0) / need for key, need in project.wants.items()) / len(project.wants)
        ui.bar((area.x + 4, area.y + 8, 424, 12), total, (120, 200, 84))
        for index, (key, need) in enumerate(project.wants.items()):
            self._row(ui, pygame.Rect(area.x, area.y + 30 + index * 60, 432, 55), key, need, need - left.get(key, 0))
        side = pygame.Rect(area.x + 452, area.y + 4, area.w - 452, area.h - 4)
        face = person(ui.assets, project.npc, (64, 72))
        box = pygame.Rect(side.x, side.y, 74, 78)
        pygame.draw.rect(ui.canvas, EDGE, box, border_radius=8)
        pygame.draw.rect(ui.canvas, (176, 216, 122), box.inflate(-4, -4), border_radius=6)
        ui.canvas.blit(face, face.get_rect(midbottom=(box.centerx, box.bottom - 3)))
        ui.text(data.NPCS[project.npc].name, (box.right + 12, side.y + 2), 18, BROWN)
        words = project.thanks if done else project.ask
        bottom = ui.paragraph(words, (box.right + 12, side.y + 28, side.right - box.right - 12, 0), 14)
        y = max(bottom, box.bottom) + 10
        ui.text("Dựng xong được:", (side.x, y), 16, BROWN)
        y = ui.paragraph(project.perk, (side.x, y + 23, side.w, 0), 15, GREEN) + 4
        ui.text(f"+{self.session.stats.get_exp(project.exp)} EXP", (side.x, y), 16, BLUE)
        ui.money(side.x + 110, y, gold=project.gold, size=16)
        if done:
            ui.text("Đã dựng xong!", (side.centerx, side.bottom - 24), 20, GREEN, align="center")
        elif not current:
            ui.paragraph(f"Dựng xong {state.project.name} trước đã nhé.", (side.x, side.bottom - 50, side.w, 0), 17, RED)
        elif state.level < project.level:
            ui.text(f"Cần đạt cấp {project.level} mới góp sức được.", (side.x, side.bottom - 34), 17, RED)
        elif not self.here:
            ui.paragraph(f"Gặp {data.NPCS[project.npc].name} ở {project.place} để góp sức.", (side.x, side.bottom - 50, side.w, 0), 17, BLUE)
        else:
            self._controls(ui, side, left)

    def _row(self, ui, rect, key: str, need: int, given: int) -> None:
        full = given >= need
        if ui.card(rect, key == self.key and not full, dim=full, pick=True):
            self.key, self.amount = key, 0
        icon = picture(ui.assets, key)
        ui.canvas.blit(icon, icon.get_rect(center=(rect.x + 30, rect.centery)))
        ui.text(thing(key), (rect.x + 62, rect.y + 5), 17)
        ui.text("Đã góp đủ" if full else data.where_from(key), (rect.x + 62, rect.y + 29), 13, GREEN if full else MUTED)
        ui.text(f"{data.fmt_money(given)}/{data.fmt_money(need)}", (rect.right - 12, rect.y + 4), 17, GREEN if full else BROWN, align="right")
        if not full:
            have = self._have(key)
            ui.text(f"đang có {data.fmt_money(have)}", (rect.right - 12, rect.y + 29), 13, GREEN if have >= need - given else RED, align="right")

    def _controls(self, ui, side, left: dict) -> None:
        if self.key not in left:                      # món vừa góp đủ thì sang món kế tiếp
            self.key, self.amount = next(iter(left)), 0
        most = min(left[self.key], self._have(self.key))
        y = side.bottom - 132
        if most:
            shown = self.amount or most
            value = ui.stepper(side.x + (side.w - 256) // 2, y, min(shown, most), 1, most, 100 if self.key == "thoc" else 5)
            self.amount = 0 if value == most else value
        else:
            value = 0
            ui.text(f"Trong túi chưa có {thing(self.key)}.", (side.centerx, y + 16), 15, RED, align="center")
        if ui.button((side.x, y + 42, side.w, 42), f"Góp {data.fmt_money(value)} {thing(self.key)}" if value else "Góp sức", "green", 18, value > 0):
            self._give({"item": self.key, "qty": value})
        ready = any(key != "thoc" and self._have(key) for key in left)
        if ui.button((side.x, y + 90, side.w, 40), "Góp hết nguyên liệu đang có", "orange", 16, ready):
            self._give({})

    def _give(self, what: dict) -> None:
        before = shot(self.app.scene, self.project)       # chụp trước, góp xong là hình trên bản đồ đổi

        def done(result):
            self.amount = 0
            if not result.payload.get("built"):
                self.app.audio.play("coin" if result.ok else "error")
                self.app.toast(result.message, bad=not result.ok)
                return
            self.close()
            self.app.scene.renew()
            self.app.open(BuiltWindow(self.app, self.project, before, result.payload))
        self.session.request({"type": "contribute", "project": self.project.id, **what}, done)


# ================================================================ cảnh dựng xong
class BuiltWindow(Window):
    """Cảnh ngắn: chỗ cũ rung lên trong bụi, rồi công trình mới hiện ra kèm lời cảm ơn."""
    WORK, SHOW = 1.6, 2.1                           # giây: hết cảnh thợ làm, bụi tan
    SIZE = (330, 128)                               # phần bản đồ được quay, tính theo pixel thế giới

    def __init__(self, app, project, before: pygame.Surface, payload: dict):
        super().__init__(app)
        self.project, self.before, self.after = project, before, shot(app.scene, project)
        self.payload, self.born, self.knocks = payload, pygame.time.get_ticks(), 0
        rng = random.Random(7)
        self.dust = [(rng.uniform(-60, 60), rng.uniform(-34, 34), rng.uniform(9, 20), rng.uniform(0, 1)) for _ in range(34)]

    @property
    def age(self) -> float:
        return (pygame.time.get_ticks() - self.born) / 1000

    def back(self) -> None:
        if self.age < self.SHOW:                    # ESC lần đầu: bỏ qua cảnh
            self.born -= round(self.SHOW * 1000)
        else:
            self.close()

    def draw(self, ui) -> None:
        project, age = self.project, self.age
        area = self.frame(ui, 724, 486, f"{project.name} đã dựng xong!" if age > self.WORK else f"Bà con đang dựng {project.name}...")
        view = pygame.Rect(0, 0, self.SIZE[0] * 2, self.SIZE[1] * 2)
        view.midtop = area.centerx, area.y + 6
        pygame.draw.rect(ui.canvas, INK, view.inflate(6, 6), border_radius=6)
        shake = round(3 * math.sin(age * 46)) if age < self.WORK else 0
        ui.canvas.set_clip(view)
        ui.canvas.blit(self.before if age < self.WORK else self.after, view.move(shake, 0))
        if age < self.SHOW:
            thick = min(1.0, age / 0.5) if age < self.WORK else (self.SHOW - age) / (self.SHOW - self.WORK)
            cloud = pygame.Surface(view.size, pygame.SRCALPHA)
            for x, y, radius, phase in self.dust:
                grow = radius * 2 * (0.7 + 0.3 * math.sin(age * 5 + phase * 6))
                spot = (view.w / 2 + x * 2, view.h / 2 + y * 2 + 26)
                pygame.draw.circle(cloud, (238, 222, 184, round(215 * thick)), spot, grow)
            ui.canvas.blit(cloud, view)
            if self.knocks < int(age / 0.32) and age < self.WORK:
                self.knocks = int(age / 0.32)
                self.app.audio.play("hit")
        ui.canvas.set_clip(None)
        if age < self.SHOW:
            return
        if self.knocks >= 0:
            self.knocks = -1
            self.app.audio.play("level")
        y = view.bottom + 14
        ui.text(f"{data.NPCS[project.npc].name}:", (area.x + 6, y), 16, BROWN)
        y = ui.paragraph(project.thanks, (area.x + 90, y, area.w - 96, 0), 16) + 6
        ui.text("Từ nay:", (area.x + 6, y), 16, BROWN)
        ui.paragraph(project.perk, (area.x + 90, y, area.w - 96, 0), 16, GREEN)
        ui.text(f"+{self.payload['exp']} EXP", (area.x + 6, area.bottom - 34), 19, BLUE)
        ui.money(area.x + 120, area.bottom - 34, gold=self.payload["gold"], size=19)
        if ui.button((area.centerx - 95, area.bottom - 46, 190, 44), "Tuyệt quá!", "green", 19):
            self.close()

    def close(self) -> None:
        super().close()
        after = self.state.project
        if after:
            self.app.toast(f"Còn {after.name} nữa. Gặp {data.NPCS[after.npc].name} ở {after.place}"
                           + (f" khi đạt cấp {after.level}." if self.state.level < after.level else " nhé!"), seconds=7)
        else:
            self.app.toast("Cả ba công trình đã dựng xong. Làng quê mình đẹp hẳn ra!", seconds=7)


# ================================================================ Sổ làng
class BookWindow(Window):
    """Bảy trang sưu tầm, mỗi trang ba mốc có quà, mốc cuối cho một danh hiệu."""
    COLUMNS, ROWS, CELL = 13, 4, 58

    def __init__(self, app, page: str = ""):
        super().__init__(app)
        ready = next((key for key in data.BOOK if self.session.stats.book_ready(key)), next(iter(data.BOOK)))
        self.tab, self.sheet = list(data.BOOK).index(page or ready), 0
        self._pictures: dict[str, pygame.Surface] = {}

    def draw(self, ui) -> None:
        area, stats, pages = self.frame(ui, 836, 482, "Sổ làng"), self.session.stats, list(data.BOOK.values())
        before = self.tab
        self.tab = ui.tabs(area.x, area.y + 2, [page.name for page in pages], self.tab, width=self._tab(area))
        for index, page in enumerate(pages):          # chấm đỏ: trang này có quà chưa nhận
            if stats.book_ready(page.id):
                pygame.draw.circle(ui.canvas, (220, 52, 44), (area.x + (index + 1) * (self._tab(area) + 6) - 14, area.y + 8), 6)
        if self.tab != before:
            self.sheet = 0
        page = pages[self.tab]
        entries, found = data.book_entries(page.id), set(stats.book_found(page.id))
        ui.text(f"Đã có {len(found)}/{len(entries)} {page.unit}", (area.x + 2, area.y + 46), 18, BROWN)
        ui.text(page.note, (area.right - 2, area.y + 48), 14, MUTED, align="right")
        self._marks(ui, area, page, len(found))
        shown = sorted(entries, key=lambda key: key not in found) if page.id == "do" else entries      # trang phục nhiều quá: món đã có đứng trước
        size, top = self.COLUMNS * self.ROWS, area.y + 140
        for index, key in enumerate(shown[self.sheet * size:(self.sheet + 1) * size]):
            rect = pygame.Rect(area.x + index % self.COLUMNS * self.CELL, top + index // self.COLUMNS * self.CELL, self.CELL - 4, self.CELL - 4)
            self._cell(ui, rect, page.id, key, key in found)
        self.sheet = pager(ui, (area.centerx, area.bottom - 18), self.sheet, -(-len(shown) // size))
        if ui.button((area.right - 150, area.bottom - 36, 150, 36), "Chọn danh hiệu", "wood", 15):
            self.app.open(TitleWindow(self.app))

    @staticmethod
    def _tab(area) -> int:
        """Bề rộng một thẻ, các thẻ cách nhau 6."""
        return (area.w + 6) // len(data.BOOK) - 6

    def _marks(self, ui, area, page, count: int) -> None:
        """Ba mốc của trang: đã nhận, nhận được ngay, hay còn thiếu."""
        done, width = self.state.book.get(page.id, 0), (area.w - 16) // 3
        for index, (need, (thoc, gold)) in enumerate(zip(page.marks, page.gifts)):
            rect = pygame.Rect(area.x + index * (width + 8), area.y + 74, width, 58)
            pygame.draw.rect(ui.canvas, EDGE, rect, border_radius=7)
            pygame.draw.rect(ui.canvas, (226, 240, 200) if index < done else PAPER, rect.inflate(-4, -4), border_radius=5)
            last = index == len(page.marks) - 1
            ui.text(f"{need} {page.unit}" + (f": {page.title}" if last else ""), (rect.x + 10, rect.y + 6), 14 if last else 15, BLUE if last else INK)
            ui.money(rect.x + 10, rect.y + 31, thoc, gold, 14)
            if index < done:
                ui.text("Đã nhận", (rect.right - 10, rect.y + 32), 14, GREEN, align="right")
            elif index == done and count >= need:
                if ui.button((rect.right - 72, rect.y + 25, 66, 28), "Nhận", "green", 14):
                    self.send({"type": "book_claim", "page": page.id}, "level")
            else:
                ui.text(f"{min(count, need)}/{need}", (rect.right - 10, rect.y + 32), 14, MUTED, align="right")

    def _cell(self, ui, rect, page: str, key: str, owned: bool) -> None:
        pygame.draw.rect(ui.canvas, EDGE if owned else (206, 184, 150), rect, border_radius=6)
        pygame.draw.rect(ui.canvas, (255, 250, 232) if owned else (226, 212, 188), rect.inflate(-4, -4), border_radius=5)
        icon = self._picture(ui.assets, page, key)
        if not owned:                                 # chưa có: chỉ thấy bóng
            icon = pygame.mask.from_surface(icon, 60).to_surface(setcolor=(150, 130, 108, 150), unsetcolor=(0, 0, 0, 0))
        ui.canvas.blit(icon, icon.get_rect(center=rect.center))
        if ui.hover(rect):
            name, times = self._words(page, key)
            ui.tooltip = f"{name}{times}" if owned else f"{name} (chưa có)"

    def _words(self, page: str, key: str) -> tuple[str, str]:
        state = self.state
        name = data.FOES[key].name if page == "quai" else data.ARTS[key].name if page == "vo" else data.ITEMS[key].name
        count = {"ca": state.fish_log, "cay": state.crop_log, "mon": state.cooked, "quai": state.beaten}.get(page, {}).get(key, 0)
        return name, f", {data.fmt_money(count)} lần" if count else ""

    def _picture(self, assets, page: str, key: str) -> pygame.Surface:
        if key not in self._pictures:
            if page == "vo":
                icon = assets.scaled(f"ui/art_{key}")
            elif page != "quai":
                icon = assets.icon(key)
            elif skins.skin(assets, key):
                icon = skins.skin(assets, key).portrait()
            elif data.FOES[key].npc:
                icon = person(assets, data.FOES[key].npc, (46, 46))
            elif data.FOES[key].sheet:
                pages = beasts.SHEETS[key]
                icon = assets.cell(f"bosses/{key}", *pages.idle[0], pages.columns, pages.rows)
                icon = icon.subsurface(icon.get_bounding_rect())
            else:
                icon = assets.cell(f"foes/{key}", 0, 0, data.FOES[key].poses, data.FOES[key].coats)
                icon = icon.subsurface(icon.get_bounding_rect())
            self._pictures[key] = shrink(icon, (46, 46)) if max(icon.get_size()) > 48 or page == "quai" else icon
        return self._pictures[key]


class TitleWindow(Window):
    """Chọn danh hiệu để đeo: một cái theo số Thóc, còn lại do các phó bản và Sổ làng trao."""
    MOST, sheet = 9, 0

    def draw(self, ui) -> None:
        state = self.state
        rows = [(state.wealth, "Theo số Thóc nhiều nhất từng có, tự lên theo.")]
        rows += [(data.TOWER_TITLE, f"Hạ {data.NPCS['cac_chu'].name} ở {data.TOWER[data.TOWER_KEEP - 1].name}, mức Thường hoặc Khó.")]
        rows += [(data.MAZE_TITLE, f"Vượt đủ {len(data.MAZE)} tầng Mê Cung, mức Thường hoặc Khó.")]
        rows += [(data.MOUND_TITLE, f"Trụ đủ {data.MOUND_GOAL // 60} phút ở Gò Ma, mức Thường hoặc Khó.")]
        rows += [(data.VERSE_TITLE, f"Xong {data.VERSE_NAME}, mức Thường hoặc Khó.")]
        rows += [(ground.title, f"Hạ {data.FOES[ground.foes[-1]].name} ở {ground.name}.") for ground in data.GROUNDS.values() if ground.title]
        rows += [(page.title, f"Sổ làng, trang {page.name}: đủ {page.marks[-1]} {page.unit}.") for page in data.BOOK.values()]
        rows += [(title, "Được trao riêng.") for title in state.titles if title not in [name for name, _note in rows]]
        area = self.frame(ui, 640, 122 + 42 * min(len(rows), self.MOST), "Danh hiệu")
        self.sheet = pager(ui, (area.centerx, area.bottom - 18), self.sheet, -(-len(rows) // self.MOST))
        for index, (title, note) in enumerate(rows[self.sheet * self.MOST:(self.sheet + 1) * self.MOST]):
            rect = pygame.Rect(area.x, area.y + 2 + index * 42, area.w, 39)
            owned, worn = title == state.wealth or title in state.titles, title == state.title
            pygame.draw.rect(ui.canvas, EDGE, rect, border_radius=7)
            pygame.draw.rect(ui.canvas, (226, 240, 200) if worn else PAPER if owned else (226, 212, 188), rect.inflate(-4, -4), border_radius=5)
            ui.text(title, (rect.x + 14, rect.y + 7), 17, BLUE if owned else MUTED)
            ui.text(note, (rect.x + 196, rect.y + 9), 14, MUTED)
            if worn:
                ui.text("Đang đeo", (rect.right - 14, rect.y + 8), 15, GREEN, align="right")
            elif owned and ui.button((rect.right - 76, rect.y + 5, 66, 29), "Đeo", "green", 15):
                self.send({"type": "title", "title": title})


def shot(scene, project) -> pygame.Surface:
    """Ảnh khúc bản đồ quanh công trình, phóng 2x, để quay cảnh trước và sau khi dựng."""
    game_map, (width, height) = scene.maps[project.map], BuiltWindow.SIZE
    whole = overview(game_map, scene.assets, scene.backdrops[project.map])
    x = max(0, min(game_map.size[0] - width, project.spot[0] - width // 2))
    y = max(0, min(game_map.size[1] - height, project.spot[1] - height // 2))
    return pygame.transform.scale_by(whole.subsurface((x, y, width, height)), 2)
