"""Menu bung quanh nhân vật, cột đồ ở mép phải và Nhà kho.

Các cửa sổ ở đây không có khung gỗ: cảnh chơi vẫn hiện phía sau, thao tác nằm ở ba chữ dưới đáy
màn hình (`ui.softkey`). Phím: mũi tên để chọn, Enter để mở, ESC để lùi một bước.
"""
from __future__ import annotations

import math

import pygame

from ..core import data
from .people import PartyWindow
from .ui import BLUE, BROWN, GREEN, INK, MUTED, SIZE, WHITE
from .works import BookWindow, TitleWindow, WorksWindow
from .windows import ArtsWindow, ChatWindow, PetWindow, ProfileWindow, QuestWindow, Window, preview, slide_in, sorted_bag

PICK = (48, 104, 198)                         # nền của ô đang chọn
EDGE = (64, 84, 140)                          # viền ô
FADED = (150, 150, 158)                       # chữ của nhãn không được chọn
OK_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e)
ARROWS = {pygame.K_UP: "up", pygame.K_w: "up", pygame.K_DOWN: "down", pygame.K_s: "down",
          pygame.K_LEFT: "left", pygame.K_a: "left", pygame.K_RIGHT: "right", pygame.K_d: "right"}


def arrow(ui) -> str:
    """Hướng vừa bấm (tính cả khi giữ phím), rỗng nếu không bấm."""
    return next((ARROWS[key] for key in ui.keys if key in ARROWS), "") if ui.enabled else ""


# ================================================================ vòng chọn
class RingWindow(Window):
    """Bốn mục quanh nhân vật. Mỗi mục là (vị trí, tên, hình, việc cần làm hoặc danh sách mục con)."""
    dim = False
    ICON_SPOTS = {"up": (0, -86), "left": (-88, -4), "right": (88, -4), "down": (0, 74)}
    LABEL_SPOTS = {"up": (0, -74), "left": (-34, -14), "right": (34, -14), "down": (0, 46)}

    def __init__(self, app):
        super().__init__(app)
        app.scene.player.path, app.scene.pending = [], None      # đứng yên để vòng chọn không trôi theo
        self.trail = [[self._tree(), "down"]]                      # [các mục, vị trí đang chọn] của từng tầng
        self.born, self.mouse = pygame.time.get_ticks(), app.ui.mouse

    def _tree(self) -> list:
        app = self.app

        def go(make):
            def run():
                self.close()
                app.open(make(app))
            return run

        def feel(kind):
            def run():
                self.close()
                app.audio.play("plant")
                if app.scene.hunt and app.scene.hunt.bout:      # ở Đấu Trường thì ai cũng thấy
                    app.scene.hunt.cheer(kind)
                else:
                    app.scene.player.feel(kind)
            return run
        more = [("up", "Yêu", "", feel("yeu")), ("left", "Ngạc nhiên", "", feel("ngac_nhien")),
                ("right", "Buồn ngủ", "", feel("buon_ngu")), ("down", "Xấu hổ", "", feel("xau_ho"))]
        village = [("up", "Sổ làng", "", go(BookWindow)), ("left", "Dựng lại làng", "", go(lambda app: WorksWindow(app, here=False))),
                   ("right", "Danh hiệu", "", go(TitleWindow)), ("down", "Tổ đội", "", go(PartyWindow))]
        work = [("up", "Trò chuyện", "", go(ChatWindow)), ("left", "Nhiệm vụ", "", go(QuestWindow)), ("right", "Thông tin", "", go(ProfileWindow))]
        work.append(("down", "Võ công", "", go(ArtsWindow)))
        return [
            ("up", "Túi đồ", "ui/menu_tui", [("up", "Thời trang", "", go(fashion)), ("left", "Nhà kho", "", go(StoreWindow)),
                                             ("right", "Vật phẩm", "", go(bag)), ("down", "Thú cưng", "", go(PetWindow))]),
            ("left", "Cảm xúc", "ui/emote_cuoi", [("up", "Cười", "", feel("cuoi")), ("left", "Khóc", "", feel("khoc")),
                                                  ("right", "Giận", "", feel("gian")), ("down", "Khác...", "", more)]),
            ("right", "Giao lưu", "ui/menu_tim", village),
            ("down", "Chức năng", "ui/menu_chuc_nang", work),
        ]

    @property
    def entries(self) -> list:
        return self.trail[-1][0]

    def back(self) -> None:
        if len(self.trail) > 1:
            self.trail.pop()
            self.born = pygame.time.get_ticks()
        else:
            self.close()

    def _choose(self, entry) -> None:
        self.app.audio.play("click")
        if callable(entry[3]):
            entry[3]()
        else:
            self.trail.append([entry[3], entry[3][0][0]])
            self.born = pygame.time.get_ticks()

    def _center(self) -> tuple[int, int]:
        player = self.app.scene.player
        x, y = self.app.scene.to_canvas(player.x, player.y - 32)
        return max(180, min(SIZE[0] - 180, x)), max(150, min(384, y))

    def _items(self, ui) -> list:
        """(mục, vùng bấm, hình) đã xếp quanh nhân vật."""
        cx, cy = self._center()
        out = []
        for entry in self.entries:
            spot, label, icon, _action = entry
            if icon:
                picture = ui.assets.scaled(icon)
                rect = picture.get_rect(center=(cx + self.ICON_SPOTS[spot][0], cy + self.ICON_SPOTS[spot][1]))
            else:
                picture = None
                dx, dy = self.LABEL_SPOTS[spot]
                rect = pygame.Rect(0, 0, ui.fonts.font(18).size(label)[0] + 26, 32)
                setattr(rect, {"left": "midright", "right": "midleft"}.get(spot, "center"), (cx + dx, cy + dy))
            out.append((entry, rect, picture))
        return out

    def draw(self, ui) -> None:
        items, spots = self._items(ui), [entry[0] for entry in self.entries]
        moved, self.mouse = ui.mouse != self.mouse, ui.mouse
        way = arrow(ui)
        if way in spots:
            self.trail[-1][1] = way
        for entry, rect, _picture in items:
            if moved and ui.hover(rect):
                self.trail[-1][1] = entry[0]
        chosen = self.trail[-1][1]
        cx, cy = self._center()
        grow = 1 - (1 - min(1.0, (pygame.time.get_ticks() - self.born) / 130)) ** 2      # bung ra từ giữa người
        picked = None
        for entry, rect, picture in items:
            spot, label, _icon, _action = entry
            shown = rect.copy()
            shown.center = (round(cx + (rect.centerx - cx) * grow), round(cy + (rect.centery - cy) * grow))
            if picture:
                if spot == chosen:
                    shown.y += round(4 * math.sin(pygame.time.get_ticks() / 110))
                    pygame.draw.ellipse(ui.canvas, WHITE, shown.inflate(16, 16), 3)
                ui.canvas.blit(picture, shown)
            else:
                tag(ui, shown, label, spot == chosen)
            if ui.clicked(rect):
                picked = entry
        current = next(entry for entry in self.entries if entry[0] == chosen)
        if ui.softkey("middle", current[1]) or ui.tapped((0, 0, 0, 0), *OK_KEYS):
            picked = picked or current
        if picked:
            self._choose(picked)
        elif ui.softkey("right", "Thôi") or ui.tapped((0, 0, 0, 0), pygame.K_m):
            self.back()
        elif ui.enabled and ui.click:                              # bấm ra ngoài
            ui.click = None
            self.back()


def tag(ui, rect, label: str, chosen: bool) -> None:
    """Nhãn trắng bo góc: chữ xanh khi đang chọn, chữ xám khi không."""
    pygame.draw.rect(ui.canvas, INK if chosen else (96, 92, 100), rect, border_radius=8)
    pygame.draw.rect(ui.canvas, WHITE, rect.inflate(-4, -4), border_radius=6)
    ui.text(label, (rect.centerx, rect.centery - 1), 18, BLUE if chosen else FADED, align="center")


# ================================================================ cột đồ bên phải
class ColumnWindow(Window):
    """Cột ô đồ ở mép phải. `groups` là các nhóm (tên, hàm trả về danh sách mã), đổi nhóm bằng trái, phải."""
    dim = False
    SLOT, SEEN = 69, 6                                         # chiều cao một ô, số ô thấy cùng lúc
    VIEW = pygame.Rect(882, 66, 70, SLOT * SEEN)

    def __init__(self, app, groups, toggle=0):
        super().__init__(app)
        self.groups, self.toggle, self.group = groups, toggle, 0
        self.index, self.scroll, self.goal, self.born = 0, 0.0, 0.0, pygame.time.get_ticks()

    # -------------------------------------------------- việc làm được với một món
    def _action(self, key: str) -> str:
        """Chữ ở giữa đáy màn hình; rỗng nếu món này chỉ để xem."""
        item = data.ITEMS[key]
        if item.kind == "cosmetic":
            return "Tháo" if self._worn(key) else "Mặc"
        return "Dùng" if item.kind == "consumable" and item.exp else ""

    def _worn(self, key: str) -> bool:
        return self.state.equipped.get(data.ITEMS[key].slot) == key

    def _use(self, key: str) -> None:
        item = data.ITEMS[key]
        if item.kind == "cosmetic":
            self.send({"type": "equip", "slot": item.slot, "item": "" if self._worn(key) else key})
        elif self._action(key):
            hunt = self.app.scene.hunt
            self.send({"type": "use", "item": key}, "harvest", hunt.eaten if hunt else None)

    def _notes(self, key: str) -> list:
        """Các dòng mô tả: (chữ, cỡ, màu)."""
        item, stats = data.ITEMS[key], self.session.stats
        rows = [(item.name, 18, BLUE)]
        if item.kind == "cosmetic":
            rows.append((data.SLOT_NAMES[item.slot] + (" (đang mặc)" if self._worn(key) else ""), 14, MUTED))
            if key in data.WEAPONS:
                rows.append((f"Ở Bãi Tre: {data.WEAPONS[key].note}", 14, BROWN))
            if key in data.PETS:
                rows.append((f"Cấp {self.state.pet_level(key)}. {data.PETS[key].note}", 14, BROWN))
                rows.append((f"Chiêu {data.PET_SKILLS[key].name} (R). Độ no {int(self.state.pet_fed(key))}/{data.PET_FULL}, bấm P để cho ăn.", 14, BLUE))
            note = data.gear_note(key, self.state.forged.get(key, 0))
            return rows + ([(note, 14, GREEN)] if note else [])
        rows.append((f"Có {self.state.count(key)}, giá gốc {data.fmt_money(item.value)} Thóc", 14, MUTED))
        rows.append((item.desc, 15, INK))
        if item.heal:
            rows.append((f"Hồi {item.heal} Thể lực, {item.heal * data.HUNT_HEAL} máu ở Bãi Tre.", 14, GREEN))
        extra = stats.get_exp(item.exp) - item.exp
        if extra > 0:
            rows.append((f"IQ cho thêm {extra} EXP.", 14, BLUE))
        return rows

    # -------------------------------------------------- điều khiển
    def _pick(self, index: int, total: int) -> None:
        self.index = max(0, min(total - 1, index))
        top = self.index * self.SLOT
        self.goal = max(top - self.VIEW.h + self.SLOT, min(self.goal, top))      # cuộn vừa đủ để thấy ô đang chọn

    def _regroup(self, change: int) -> None:
        self.group = (self.group + change) % len(self.groups)
        self.index, self.scroll, self.goal = 0, 0.0, 0.0
        self.app.audio.play("click")

    def draw(self, ui) -> None:
        way, items = arrow(ui), self.groups[self.group][1]()
        if way in ("left", "right") and len(self.groups) > 1:
            self._regroup(-1 if way == "left" else 1)
            items = self.groups[self.group][1]()
        elif way:
            self._pick((self.index + (1 if way == "down" else -1)) % max(1, len(items)), len(items))      # hết danh sách thì vòng lại đầu kia
        self.index = max(0, min(self.index, len(items) - 1))       # vừa dùng hết một món thì lùi lại
        self.goal = max(0.0, min(self.goal - ui.wheel * self.SLOT, max(0, len(items) * self.SLOT - self.VIEW.h)))
        self.scroll += (self.goal - self.scroll) * 0.35
        if abs(self.goal - self.scroll) < 0.5:
            self.scroll = self.goal
        drift = slide_in(self.born, 90)
        for index, key in enumerate(items):
            rect = pygame.Rect(self.VIEW.x, self.VIEW.y + index * self.SLOT - round(self.scroll), self.VIEW.w, self.SLOT - 3)
            seen = rect.clip(self.VIEW)
            if seen.h <= 0:
                continue
            if ui.clicked(seen):
                again, self.index = index == self.index, index
                self.app.audio.play("click")
                if data.ITEMS[key].kind == "cosmetic":             # đồ mặc: bấm là thay ngay
                    self._use(key)
                elif not again:
                    self._pick(index, len(items))
            ui.canvas.set_clip(self.VIEW.move(drift, 0))
            self._cell(ui, rect.move(drift, 0), key, index == self.index)
        ui.canvas.set_clip(None)
        if len(items) > self.SEEN:
            track, whole = self.VIEW, len(items) * self.SLOT
            pygame.draw.rect(ui.canvas, (244, 150, 48), (track.right + 2, track.y + round(track.h * self.scroll / whole), 4,
                                                         round(track.h * track.h / whole)), border_radius=2)
        key = items[self.index] if items else ""
        bottom = self._panel(ui, key)
        if key and data.ITEMS[key].kind == "cosmetic" and self._hidden():
            preview(ui, pygame.Rect(self.VIEW.x - 158, bottom + 8, 150, 190), self.state.equipped, skin=self.state.pet_skin)
        label = self._action(key) if key else ""
        if label and (ui.softkey("middle", label) or ui.tapped((0, 0, 0, 0), *OK_KEYS)):
            self._use(key)
        elif ui.softkey("right", "Đóng") or (self.toggle and ui.tapped((0, 0, 0, 0), self.toggle)):
            self.back()

    def _hidden(self) -> bool:
        """Nhân vật có bị cột đồ hay Nhà kho che mất không; nếu có thì phải vẽ khung xem trước."""
        player = self.app.scene.player
        return len(self.app.stack) > 1 or self.app.scene.to_canvas(player.x, player.y)[0] > 540

    def _cell(self, ui, rect, key: str, chosen: bool) -> None:
        glass = pygame.Surface(rect.size, pygame.SRCALPHA)
        full = glass.get_rect()
        pygame.draw.rect(glass, (*EDGE, 255), full, border_radius=8)
        pygame.draw.rect(glass, (*PICK, 255) if chosen else (255, 255, 255, 214), full.inflate(-4, -4), border_radius=6)
        ui.canvas.blit(glass, rect)
        icon = ui.assets.icon(key)
        ui.canvas.blit(icon, icon.get_rect(center=rect.center))
        if data.ITEMS[key].kind != "cosmetic":
            ui.text(self.state.count(key), (rect.right - 5, rect.bottom - 23), 14, WHITE, INK, "right")
        elif self._worn(key):
            tick = [(rect.right - 20, rect.y + 11), (rect.right - 14, rect.y + 17), (rect.right - 6, rect.y + 6)]
            pygame.draw.lines(ui.canvas, INK, False, tick, 7)
            pygame.draw.lines(ui.canvas, (104, 214, 84), False, tick, 3)

    def _panel(self, ui, key: str) -> int:
        """Tên nhóm và mô tả món đang chọn, nằm sát bên trái cột. Trả về mép dưới."""
        box = pygame.Rect(self.VIEW.x - 268, self.VIEW.y, 260, 34)
        tag(ui, box, self.groups[self.group][0], True)
        if len(self.groups) > 1:
            for x, change in ((box.x, -1), (box.right - 40, 1)):
                side = pygame.Rect(x, box.y, 40, box.h)
                ui.text("<" if change < 0 else ">", (side.centerx, side.centery - 1), 20, BLUE if ui.hover(side) else FADED, align="center")
                if ui.clicked(side):
                    self._regroup(change)
        rows = self._notes(key) if key else [("Chưa có món nào ở nhóm này.", 15, MUTED)]
        lines = [(line, size, color) for text, size, color in rows for line in ui.fonts.wrap(text, size, box.w - 24)]
        note = pygame.Rect(box.x, box.bottom + 6, box.w, sum(size + 6 for _line, size, _color in lines) + 16)
        pygame.draw.rect(ui.canvas, INK, note, border_radius=8)
        pygame.draw.rect(ui.canvas, (252, 252, 254), note.inflate(-4, -4), border_radius=6)
        y = note.y + 6
        for line, size, color in lines:
            ui.text(line, (note.x + 12, y), size, color)
            y += size + 6
        return note.bottom


def _held(state, *kinds):
    """Hàm trả về các món trong túi thuộc những loại này, đồ dùng được đứng trước."""
    def items():
        order = {kind: index for index, kind in enumerate(kinds)}
        return sorted((key for key in sorted_bag(state) if data.ITEMS[key].kind in order),
                      key=lambda key: order[data.ITEMS[key].kind])
    return items


def _clothes(state, *slots):
    def items():
        return [key for slot in slots for key in state.wardrobe if key in data.ITEMS and data.ITEMS[key].slot == slot]
    return items


def _fashion_groups(state) -> list:
    return [("Tất cả", _clothes(state, *data.SLOTS)), *((data.SLOT_NAMES[slot], _clothes(state, slot)) for slot in data.SLOTS)]


def bag(app) -> ColumnWindow:
    state = app.session.state
    return ColumnWindow(app, [("Tất cả", _held(state, "consumable", "material", "crop", "fish", "seed")),
                              ("Đồ dùng", _held(state, "consumable")), ("Nguyên liệu", _held(state, "material")),
                              ("Nông sản", _held(state, "crop")), ("Cá", _held(state, "fish")),
                              ("Hạt giống", _held(state, "seed"))], pygame.K_b)


def fashion(app) -> ColumnWindow:
    return ColumnWindow(app, _fashion_groups(app.session.state))


# ================================================================ nhà kho
class StoreWindow(Window):
    """Toàn bộ đồ đang có, chia theo loại. Phủ kín màn hình, trượt vào từ bên phải."""
    dim = False
    ROW = 60

    def __init__(self, app):
        super().__init__(app)
        state = app.session.state
        self.rows = (("Trồng trọt", [("Trồng trọt", _held(state, "crop", "seed"))]),
                     ("Câu cá", [("Câu cá", _held(state, "fish"))]),
                     ("Thời trang", _fashion_groups(state)),
                     ("Vật phẩm", [("Vật phẩm", _held(state, "consumable", "material"))]))
        self.index, self.born = 0, pygame.time.get_ticks()

    def draw(self, ui) -> None:
        drift, chosen = slide_in(self.born, SIZE[0]), False
        way = arrow(ui)
        if way in ("up", "down"):
            self.index = (self.index + (1 if way == "down" else -1)) % len(self.rows)
        pygame.draw.rect(ui.canvas, (250, 251, 253), (drift, 0, *SIZE))
        pygame.draw.rect(ui.canvas, (66, 132, 232), (drift, 0, SIZE[0], 36))
        ui.text("Nhà kho", (drift + SIZE[0] // 2, 17), 20, WHITE, align="center")
        for index, (label, groups) in enumerate(self.rows):
            rect = pygame.Rect(0, 38 + index * self.ROW, SIZE[0], self.ROW)
            if ui.clicked(rect):
                self.index, chosen = index, True
            picked = index == self.index
            if picked or ui.hover(rect):
                pygame.draw.rect(ui.canvas, PICK if picked else (228, 236, 250), rect.move(drift, 0))
            pygame.draw.line(ui.canvas, (206, 208, 200), (drift, rect.bottom - 1), (drift + SIZE[0], rect.bottom - 1))
            ui.canvas.blit(ui.assets.scaled("ui/kho"), (drift + 10, rect.y + 5))
            ui.text(label, (drift + 72, rect.y + 6), 19, WHITE if picked else BLUE)
            count = len(groups[0][1]())
            ui.text(f"{count} loại" if count else "Chưa có gì", (drift + 72, rect.y + 32), 14, (214, 228, 255) if picked else MUTED)
        if not ui.enabled:                                         # đang mở cột đồ phía trên
            return
        if ui.softkey("middle", "Chọn") or chosen or ui.tapped((0, 0, 0, 0), *OK_KEYS):
            self.app.audio.play("click")
            self.app.open(ColumnWindow(self.app, self.rows[self.index][1]))
        elif ui.softkey("right", "Đóng"):
            self.back()
