"""Chế độ chỉnh vị trí (F3): kéo thả, đổi cỡ NPC, quái, boss, nhà cửa, cây cối ngay trên bản đồ, xem trước rồi mới lưu.

Chỉ mở được khi engine.cheats bật (chạy từ mã nguồn, hoặc bản .exe có file thu_nghiem.txt).
"""
from __future__ import annotations

import math

import pygame

from ..core import data
from . import layout
from .hunt import FoeActor
from .ui import INK, SIZE, WHITE
from .windows import ConfirmWindow, Window

BAR, FOOT = pygame.Rect(0, 0, SIZE[0], 50), pygame.Rect(0, SIZE[1] - 38, SIZE[0], 38)
EDGE = 36                                     # kéo sát mép màn hình thì bản đồ tự trôi
ARROWS = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}
STEP = 10                                     # mỗi nấc đổi cỡ (%)
GROW = {pygame.K_PLUS: 1, pygame.K_EQUALS: 1, pygame.K_KP_PLUS: 1, pygame.K_MINUS: -1, pygame.K_KP_MINUS: -1}


class LayoutEditor(Window):
    dim = False
    whole = True                              # che hết màn hình, cảnh chơi và HUD phía sau khỏi vẽ

    def __init__(self, app):
        super().__init__(app)
        scene = self.scene = app.scene
        scene.player.path, scene.pending = [], None
        self.layouts = scene.layouts
        self.ids = [key for key, entry in self.layouts.items() if entry.base]
        self.map_id = scene.map.id if scene.map.id in self.ids else self.ids[0]
        self.saved = {key: self.layouts[key].current() for key in self.ids}
        self.foes = {key: [FoeActor(i, data.foe(kind, self.layouts[key].maze), (0, 0), data.foe(kind, self.layouts[key].maze).hp) for i, kind in enumerate(self.layouts[key].kinds)]
                     for key in self.ids}
        self.selected = ""
        self.drag = None                      # (mã, lệch chuột x, y, vị trí lúc nhấc lên, chỗ nhấn chuột)
        self.pan = None                       # (chỗ nhấn chuột, camera lúc đó)
        self.wrong = ""                       # vì sao chưa thả được ở chỗ đang kéo tới
        self.undo: list[tuple[str, dict]] = []
        self.camera = list(scene.camera) if self.map_id == scene.map.id else [0.0, 0.0]
        self._look(0, 0)

    # -------------------------------------------------- tiện ích
    @property
    def layout(self) -> layout.Layout:
        return self.layouts[self.map_id]

    @property
    def dirty(self) -> bool:
        return any(self.layouts[key].current() != spots for key, spots in self.saved.items())

    def _look(self, dx: float, dy: float) -> None:
        """Dời khung nhìn, không ra khỏi bản đồ."""
        for axis, change in enumerate((dx, dy)):
            limit = self.layout.map.size[axis] - self.layout.map.view[axis]
            self.camera[axis] = max(0.0, min(limit, self.camera[axis] + change))

    def _world(self, pos) -> tuple[float, float]:
        scale = self.layout.map.scale
        return pos[0] / scale + round(self.camera[0]), pos[1] / scale + round(self.camera[1])

    def _sprite(self, key: str, zoom: float = 1) -> tuple[pygame.Surface, pygame.Rect]:
        """Ảnh (theo zoom) và khung ảnh theo tọa độ bản đồ của một thứ dời được."""
        entry, assets = self.layout, self.scene.assets
        x, y = entry.where(key)
        if key in entry.pieces:
            prop = entry.pieces[key][0][0]
            return prop.picture(assets, "left", (self.scene.time + x * 0.37) % 3.6 < 0.13, int(self.scene.time * 8),
                                zoom=zoom), prop.rect(assets)
        foe = self.foes[self.map_id][entry.foes.index(key)]
        foe.percent = entry.size(key)
        rect = foe.picture(assets, 0.0).get_rect(midbottom=(x, y + foe.foot(assets) - foe.kind.fly))
        return foe.picture(assets, 0.0, zoom), rect

    def _body(self, key: str) -> pygame.Rect:
        picture, rect = self._sprite(key)
        return picture.get_bounding_rect().move(rect.topleft)

    def pick(self, point) -> str:
        """Thứ nằm dưới chuột: người, quái trước rồi tới đồ vật, cái đứng phía trước được ưu tiên."""
        entry, art = self.layout, self.scene.backdrops[self.map_id]
        things = []
        for key in sorted(entry.base, key=lambda name: -entry.where(name)[1]):
            if entry.scenery(key):
                things.append(key)
            elif self._body(key).inflate(6, 6).collidepoint(point):
                return key
        if art and art.full:                              # nhà cửa nằm sẵn trong tranh thì không dời được
            return ""
        near = [key for key in things if self._body(key).inflate(4, 4).collidepoint(point)]
        for key in near:                                  # trúng đúng nét vẽ thì chắc chắn hơn trúng khung
            picture, rect = self._sprite(key)
            spot = int(point[0] - rect.x), int(point[1] - rect.y)
            if picture.get_rect().collidepoint(spot) and picture.get_at(spot).a > 40:
                return key
        return near[0] if near else ""

    # -------------------------------------------------- thao tác
    def _show(self, map_id: str) -> None:
        self.map_id, self.selected, self.drag, self.pan, self.wrong = map_id, "", None, None, ""
        self.camera = [0.0, 0.0]
        self._look(0, 0)

    def _place(self, key: str, spot, old) -> None:
        """Chốt chỗ mới; không hợp lệ thì trả về chỗ cũ và nói lý do."""
        entry = self.layout
        entry.put({key: spot})
        reason = entry.check(key)
        if reason:
            entry.put({key: old})
            self.app.toast(reason, bad=True)
        elif spot != old:
            self.undo.append((self.map_id, {key: old}))

    def _grow(self, change: int) -> None:
        """Phóng to, thu nhỏ thứ đang chọn một nấc."""
        old = (*self.layout.where(self.selected), self.layout.size(self.selected))
        size = max(layout.SMALL, min(self.layout.biggest(self.selected), old[2] + change * STEP))
        if size != old[2]:
            self._place(self.selected, (*old[:2], size), old)

    def _mouse(self, ui) -> None:
        entry = self.layout
        if ui.wheel and self.selected and not self.drag:
            self._grow(1 if ui.wheel > 0 else -1)
        for tap in ui.taps:
            if isinstance(tap, tuple) and not BAR.collidepoint(tap) and not FOOT.collidepoint(tap):
                point = self._world(tap)
                self.selected, self.drag, self.pan = self.pick(point), None, None
                if self.selected:
                    x, y = entry.where(self.selected)
                    self.drag = (self.selected, x - point[0], y - point[1], (x, y), tap)
                else:
                    self.pan = (tap, tuple(self.camera))
        if self.drag:
            key, dx, dy, old, start = self.drag
            spot, size = entry.where(key), entry.size(key)
            if spot != old or math.hypot(ui.mouse[0] - start[0], ui.mouse[1] - start[1]) > 4:
                if not ui.click:
                    self._look(3 * ((ui.mouse[0] > SIZE[0] - EDGE) - (ui.mouse[0] < EDGE)),
                               3 * ((ui.mouse[1] > FOOT.y - EDGE) - (BAR.h < ui.mouse[1] < BAR.h + EDGE)))
                point, (width, height) = self._world(ui.mouse), entry.map.size
                goal = max(0, min(width, round(point[0] + dx))), max(0, min(height, round(point[1] + dy)))
                if goal != spot:
                    entry.put({key: (*goal, size)})
                    spot = goal
                self.wrong = entry.check(key)
            if ui.click:
                self._place(key, (*spot, size), (*old, size))
                self.drag, self.wrong, ui.click = None, "", None
        elif self.pan:
            start, camera = self.pan
            self.camera = list(camera)
            scale = entry.map.scale
            self._look((start[0] - ui.mouse[0]) / scale, (start[1] - ui.mouse[1]) / scale)
            if ui.click:
                self.pan = ui.click = None

    def _keyboard(self, ui) -> None:
        if self.drag:
            return
        for key in ui.keys:
            if key in ARROWS:
                dx, dy = ARROWS[key]
                if self.selected:
                    (x, y), size = self.layout.where(self.selected), self.layout.size(self.selected)
                    self._place(self.selected, (x + dx, y + dy, size), (x, y, size))
                else:
                    self._look(dx * 24, dy * 24)
            elif key in GROW and self.selected:
                self._grow(GROW[key])
            elif key == pygame.K_z and pygame.key.get_mods() & pygame.KMOD_CTRL:
                self._undo()

    def _undo(self) -> None:
        if self.undo:
            map_id, spots = self.undo.pop()
            if map_id != self.map_id:
                self._show(map_id)
            self.layout.put(spots)

    def _reset(self) -> None:
        """Trả con đang chọn, hoặc cả khu nếu chưa chọn con nào, về vị trí và cỡ gốc."""
        entry = self.layout
        old = {key: spot for key, spot in entry.changes().items() if self.selected in ("", key)}
        entry.put({key: entry.base[key] for key in old})
        reason = next(filter(None, map(entry.check, old)), "")
        if reason:                                        # chỗ gốc đang bị con khác chiếm
            entry.put(old)
            self.app.toast(reason, bad=True)
        elif old:
            self.undo.append((self.map_id, old))

    def save(self) -> None:
        try:
            layout.save(self.scene.layout_folder, self.layouts)
        except OSError as error:
            self.app.toast(f"Không lưu được vị trí: {error}", bad=True, seconds=6)
            return
        changed = {key for key, spots in self.saved.items() if self.layouts[key].current() != spots}
        self.saved = {key: self.layouts[key].current() for key in self.ids}
        self.scene.moved(changed)
        self.app.audio.play("ok")
        self.app.toast("Đã lưu vị trí mới.")

    def back(self) -> None:
        if self.dirty:
            self.app.open(ConfirmWindow(self.app, "Có thay đổi chưa lưu. Thoát thì mọi thứ trở về như lần lưu trước.", self._leave, "Thoát"))
        else:
            self._leave()

    def _leave(self) -> None:
        for key, spots in self.saved.items():
            self.layouts[key].put(spots)
        self.scene.moved(set())
        self.close()

    # -------------------------------------------------- vẽ
    def draw(self, ui) -> None:
        if ui.enabled:
            self._mouse(ui)
            self._keyboard(ui)
        self._draw_map(ui)
        self._draw_labels(ui)
        self._draw_bar(ui)

    def _draw_map(self, ui) -> None:
        scene, entry, game_map = self.scene, self.layout, self.layout.map
        ox, oy = round(self.camera[0]), round(self.camera[1])
        game_map.sharp = False                           # chỉnh vị trí thì vẽ kiểu thường, ra chơi lại App.draw bật lên
        view = scene.draw_base(ui.canvas, game_map, ox, oy)
        art = scene.backdrops[self.map_id]
        if self.drag and not entry.scenery(self.drag[0]):  # tô đỏ những chỗ không đặt được
            veil = pygame.Surface(game_map.view, pygame.SRCALPHA)
            veil.fill((220, 40, 40, 90))
            veil.fill((0, 0, 0, 0), game_map.walk.move(-ox, -oy))
            for area in entry.forbidden(self.drag[0]):
                veil.fill((220, 40, 40, 120), area.move(-ox, -oy))
            view.blit(veil, (0, 0))
        if self.selected:
            x, y = entry.where(self.selected)
            color = (255, 90, 80) if self.wrong else (255, 236, 130)
            wide = round(20 * entry.size(self.selected) / 100)
            pygame.draw.ellipse(view, color, (x - ox - wide, y - oy - wide * 0.35, wide * 2, wide * 0.7), 2)
        queue = []
        for order, key in enumerate(entry.base):
            thing = entry.scenery(key)
            if thing and art and art.full:
                continue
            zoom = game_map.zoom(entry.size(key))
            picture, rect = self._sprite(key, zoom)
            x, y = entry.where(key)
            if not thing:
                scene.draw_shadow(view, x - ox, y - oy, round(26 * entry.size(key) / 100))
            hidden = self.wrong and key == self.selected   # đang kéo qua chỗ cấm thì vẽ trên cùng, khỏi khuất sau nhà
            under = thing and entry.pieces[key][0][0].layer < 0
            queue.append((under, y + 9999 if hidden else y, order + 500 * (not thing), picture, rect.topleft, zoom))
        view = scene.paint(ui.canvas, view, [row[3:] for row in sorted(queue, key=lambda row: (not row[0], *row[1:3]))], game_map, ox, oy)
        if self.selected in entry.pieces and entry.pieces[self.selected][0][0].action:
            x, y = entry.pieces[self.selected][0][0].stand
            for color, grow in ((INK, 1), ((255, 120, 220), 0)):
                pygame.draw.ellipse(view, color, (x - ox - 6 - grow, y - oy - 3 - grow, 12 + grow * 2, 6 + grow * 2))
        scene.finish(ui.canvas, view)

    def _draw_labels(self, ui) -> None:
        entry, scale = self.layout, self.layout.map.scale
        pointed = self.pick(self._world(ui.mouse)) if not self.drag and not BAR.collidepoint(ui.mouse) and not FOOT.collidepoint(ui.mouse) else ""
        for key in entry.base:
            if entry.scenery(key) and key not in (self.selected, pointed):
                continue                                  # đồ vật chỉ hiện tên khi chọn hoặc rê chuột tới
            body = self._body(key)
            x, y = round((body.centerx - round(self.camera[0])) * scale), round((body.y - round(self.camera[1])) * scale) - 8
            color = (255, 236, 130) if key == self.selected else (255, 170, 150) if key == "boss" else WHITE
            ui.text(entry.names[key] + (" (boss)" if key == "boss" else ""), (x, y), 14, color, INK, "center")
        if self.wrong:
            words, color = self.wrong, (255, 150, 140)
        elif self.selected:
            x, y = entry.where(self.selected)
            words, color = f"{entry.names[self.selected]}: {x}, {y}. Phím mũi tên dời từng chút, lăn chuột đổi cỡ.", WHITE
            if self.selected in entry.pieces and entry.pieces[self.selected][0][0].action:
                words += " Chấm hồng: chỗ đứng nói chuyện."
        else:
            words, color = "Nhấn giữ nhân vật, nhà, cây... rồi kéo tới chỗ mới, bấm chọn để đổi cỡ.", WHITE
            if entry.map.size != entry.map.view:
                words += " Kéo chỗ trống để xem phần khác của bản đồ."
        pygame.draw.rect(ui.canvas, (58, 40, 44), FOOT)
        if not self.selected:
            ui.text(words, FOOT.center, 15, color, align="center")
            return
        ui.text(words, (10, FOOT.centery - 10), 14, color)
        size = entry.size(self.selected)
        if ui.button((764, FOOT.y + 4, 40, 31), "-", "wood", 18, size > layout.SMALL):
            self._grow(-1)
        ui.text(f"Cỡ {size}%", (857, FOOT.centery), 16, WHITE, align="center")
        if ui.button((910, FOOT.y + 4, 40, 31), "+", "wood", 18, size < entry.biggest(self.selected)):
            self._grow(1)

    def _draw_bar(self, ui) -> None:
        pygame.draw.rect(ui.canvas, (58, 40, 44), BAR)
        pygame.draw.rect(ui.canvas, INK, (0, BAR.bottom - 3, BAR.w, 3))
        index = self.ids.index(self.map_id)
        for x, label, step in ((8, "<", -1), (330, ">", 1)):
            if ui.button((x, 6, 38, 36), label, "wood", 18):
                self._show(self.ids[(index + step) % len(self.ids)])
        ui.text(self.layout.map.name, (188, 24), 17, WHITE, INK, "center")
        if ui.button((384, 6, 112, 36), "Hoàn tác", "blue", 15, bool(self.undo)):
            self._undo()
        if ui.button((504, 6, 172, 36), "Về chỗ gốc" if self.selected else "Cả khu về chỗ gốc", "wood", 15,
                     bool(self.layout.changes().keys() & ({self.selected} if self.selected else self.layout.base.keys()))):
            self._reset()
        if ui.button((700, 6, 120, 36), "Lưu", "green", 17, self.dirty):
            self.save()
        if ui.button((830, 6, 120, 36), "Thoát", "red", 17):
            self.back()
