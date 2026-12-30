"""Vòng lặp chính: cửa sổ Windows, nhập liệu, HUD và chồng cửa sổ."""
from __future__ import annotations

import ctypes
import math
import os
import sys

import pygame

from .. import paths
from ..core import data
from ..core.session import LocalSession
from ..core.storage import SaveStore
from ..core.workshop import Workshop
from ..art import avatar
from . import barn, editor, fitting, maps, market, menu, mobile, news, people, ranks, sharp, shop, signs, studio, windows, works
from .assets import Assets, export
from .audio import Audio, export_music
from .scene import Scene
from .ui import BLUE, CORNER, INK, SIZE, UI, WHITE, Fonts

TITLE = "Làng Quê Farm"
GOLD = (255, 226, 130)                        # tên và cấp ở góc trái trên
RED_BAR, BLUE_BAR = (226, 52, 56), (62, 124, 206)
FPS = 60
GRIP = 0.25                                   # giữ Enter lâu hơn chừng này mới tính là giữ để chém liên tục
NOTICE_SECONDS = 6.0                          # bảng tin ở trên màn hình bao lâu, kể cả lúc trượt
MOVE_KEYS = {pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
             pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1)}


ART_KEYS = (pygame.K_2, pygame.K_3, pygame.K_4)       # ba ô võ công khi đi săn
BAR_Y, SLOT = 490, 48                         # thanh kỹ năng khi đánh quái: hai cụm ô nhỏ nằm lọt giữa ba chữ ở đáy màn hình
SKILL_X, ACT_X = 184, 572                     # mép trái cụm chiêu (2, 3, 4, R) và cụm ăn, né, đánh, đổi vũ khí
TOOLS = (("dig", "Mua ô đất mới"), ("seed", "Chọn hạt giống"), ("water", "Tưới nước"), ("feed", "Bón phân"), ("harvest", "Thu hoạch"))      # thanh công cụ ở Nông Trại, phím 1 đến 5
PURSE = pygame.Rect(790, 0, 170, 62)          # số Thóc và Gold
RIVER_TOOLS = (("fish", "Câu cá"), ("traps", "Thả lợp bắt cua, ốc, lươn"), ("boat", "Xuồng của bạn"))      # thanh công cụ ở Bến Thuyền, phím 1 đến 3


class App:
    def __init__(self, save_file=None, workshop: Workshop | None = None, session=None):
        """Kiểm thử đưa `save_file` riêng vào thì không đọc Xưởng hình thật của người chơi. `session`: phiên chơi online đã vào làng (core/online.py)."""
        if sys.platform == "win32":
            try:                                  # tránh bị Windows phóng mờ trên màn hình 125%, 150%
                ctypes.windll.user32.SetProcessDPIAware()
            except (AttributeError, OSError) as error:
                print(f"[app] Không đặt được DPI: {error}")
        pygame.init()
        pygame.key.set_repeat(380, 45)
        self.workshop = workshop or Workshop([] if save_file else paths.WORKSHOP_DIRS, None if save_file else paths.INBOX)
        self.workshop.load()                      # trước khi đọc file lưu, để đồ tự làm trong tủ không bị coi là mã lạ
        fitting.register(self.workshop)
        self.session = session or LocalSession(SaveStore(save_file or paths.save_path()))
        self.session.engine.cheats = paths.CHEATS          # lệnh thử trong khung Trò chuyện và phím T
        self.fullscreen = paths.ANDROID
        if paths.ANDROID:
            os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "1")
            try:
                self.screen = pygame.display.set_mode(SIZE, pygame.FULLSCREEN | pygame.SCALED)
            except pygame.error:
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(SIZE, pygame.RESIZABLE)
        pygame.display.set_caption(TITLE)
        if not paths.FROZEN and not paths.ANDROID:
            try:
                export(paths.BASE / "assets")     # ghi sprite mẫu còn thiếu ra PNG
                export_music(paths.BASE / "assets")
            except (OSError, pygame.error) as error:
                print(f"[assets] Không ghi được ảnh mẫu: {error}")
        self.canvas = pygame.Surface(SIZE).convert()
        self.double = pygame.Surface((SIZE[0] * 2, SIZE[1] * 2)).convert()
        self.sheet = pygame.Surface(SIZE, pygame.SRCALPHA).convert_alpha()      # giao diện, dán đè lên cảnh khi khu này vẽ nét (sharp.py)
        self.fine = False                         # khung hình vừa vẽ là cảnh vẽ nét
        self.stage = self.double                  # tấm mà cảnh vẽ nét vẽ lên: chính cửa sổ nếu vừa cỡ, khỏi chép thêm lần nữa
        self.assets = Assets(paths.ASSET_DIRS, self.workshop.folders)
        settings = self.session.state.settings
        self.audio = Audio(settings["volume"], settings["music"], paths.ASSET_DIRS)
        self.ui = UI(self.canvas, Fonts(paths.ASSET_DIRS), self.assets, self.audio)
        self.pad = mobile.TouchPad()
        self.keyboard = mobile.SoftKeyboard()
        if not paths.ANDROID:
            pygame.display.set_icon(pygame.transform.scale(self.assets.image("ui/thoc"), (32, 32)))
        self.stack: list[windows.Window] = []
        self.toasts: list[list] = []              # [chữ, còn lại (giây), lỗi?]
        self.flights: list[list] = []             # tiền bay lên [chữ, hình, tuổi]
        self.asks: list = []                      # những lời mời đang chờ trả lời, xem people.Ask
        self.notice: list | None = None           # bảng tin [tựa, các dòng, tuổi]
        self.running = True
        self.grip = 0.0                           # đã giữ Enter bao lâu
        self.veils: dict[str, float] = {}         # từng cụm trên màn hình đang mờ đi bao nhiêu, xem _veiled
        self.news: list[list] = []                # các tin đã báo [lúc nào, chữ, tin xấu?], xem ở bảng Thông báo
        self.unread, self.telling = 0, False      # mấy tin chưa xem; đang báo tin chứ không phải trả lời một cú bấm
        self.mute = 0                             # phím vừa mở khung chat: chưa nhả thì chữ của nó không lọt vào ô nhập
        self.scene, self.strip = Scene(self), news.Strip(self)
        self.apply_settings()
        if self.session.store.notice:
            self.toast(self.session.store.notice, bad=True, seconds=7)
        if not self.session.state.name:
            self.open(windows.CreateWindow(self))
        else:
            self.toast(f"Chào {self.session.state.name}, mừng bạn trở lại!")
        if not paths.ANDROID:
            pygame.key.start_text_input()

    # -------------------------------------------------- cửa sổ
    def open(self, window) -> None:
        self.notice = None                        # mở cửa sổ thì bảng tin nhường chỗ
        self.stack.append(window)

    def close(self, window) -> None:
        if window in self.stack:
            self.stack.remove(window)

    def toast(self, text: str, bad=False, seconds=3.0) -> None:
        if bad:
            self.audio.play("error")
        self.toasts = [entry for entry in self.toasts if entry[0] != text or not bad][-4:]      # báo lỗi thì không chồng nhiều dòng giống nhau
        self.toasts.append([text, seconds, bad])
        if self.telling:
            self.news = [*self.news, [self.session.now(), text, bad]][-news.KEEP:]
            self.unread += 1

    def fly_money(self, thoc: int, gold: int = 0) -> None:
        """Số tiền vừa thêm hoặc bớt bay lên giữa màn hình."""
        self.flights += [[f"{amount:+}", icon, 0.0] for amount, icon in ((thoc, "ui/thoc"), (gold, "ui/gold")) if amount]
        self.flights = self.flights[-8:]

    def show_notice(self, title: str, lines) -> None:
        """Tấm bảng trắng trượt ngang qua màn hình rồi tự đi mất."""
        self.notice = [title, tuple(lines), 0.0]

    def quit(self) -> None:
        self.running = False

    def restore(self, file) -> None:
        """Quay lại một bản sao lưu: đọc file rồi dựng lại cảnh chơi từ đầu."""
        self.session.request({"type": "stat_test", "undo": True})
        if not (self.session.save() and self.session.store.restore(file)):
            self.toast("Không khôi phục được bản này.", bad=True)
            return
        self.session = LocalSession(self.session.store)
        self.session.engine.cheats = paths.CHEATS
        self.stack, self.flights, self.notice, self.news, self.unread, self.asks = [], [], None, [], 0, []
        self.scene = Scene(self)
        self.apply_settings()
        self.toast(f"Đã khôi phục. Chào {self.session.state.name}, cấp {self.session.state.level}!", seconds=5)

    def apply_settings(self) -> None:
        settings = self.session.state.settings
        self.audio.set_volume(settings["volume"])
        self.audio.set_music_volume(settings["music"])
        if paths.ANDROID:
            return
        if settings["fullscreen"] != self.fullscreen:
            self.fullscreen = settings["fullscreen"]
            if self.fullscreen:
                self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            else:
                self.screen = pygame.display.set_mode(SIZE, pygame.RESIZABLE)

    def open_action(self, kind: str, value: str) -> None:
        """Mở cửa sổ ứng với vật thể trên bản đồ."""
        self.audio.play("click")
        if kind == "shop":
            self.open(shop.ShopWindow(self, value))
        elif kind == "kiosk":
            if self.session.state.kiosks[int(value)].rented:
                self.open(market.StallWindow(self, int(value)))
            else:
                market.rent_stall(self, int(value))
        elif kind == "works":
            self.open(works.WorksWindow(self, value))
        elif kind == "forge":
            self.open(windows.ForgeWindow(self))
        elif kind == "htx":
            self.open(windows.CraftWindow(self))
        elif kind in ("ranks", "poets"):
            ranks.show(self, "village" if kind == "ranks" else "poets")
        elif kind == "gate":
            self.open(windows.AreaWindow(self))
        elif kind == "fish":
            self._go_fishing()
        elif kind == "traps":
            self.open(windows.TrapWindow(self))
        elif kind == "boat":
            self.open(windows.BoatWindow(self))
        elif kind == "wharf":
            self.scene.travel(data.FISH_MAP)
        elif kind == "pen":
            barn.visit(self, value)
        elif kind == "house":
            self.open(menu.fashion(self))
        elif kind == "seeds":
            self.open(windows.SeedWindow(self, int(value)))
        elif kind == "plot":
            self.open(windows.PlotWindow(self, int(value)))
        elif kind == "buy_plot":
            self._offer_plot()
        elif kind == "npc" and value == "to_su":
            self.open(windows.DialogWindow(
                self, "to_su",
                f"Ta đố ngươi {data.QUIZ_QUESTIONS} câu, mỗi câu {data.QUIZ_SECONDS} giây. Mỗi câu đúng được "
                f"{data.QUIZ_REWARD_THOC} Thóc và {self.session.stats.get_exp(data.QUIZ_REWARD_EXP)} EXP. Dám thử không?",
                [("Đố vui!", lambda: self._start_quiz("to_su")), ("Để khi khác", None)]))
        elif kind == "npc" and value == "nam_no":
            self.open(windows.QuestWindow(self, at_npc=True))
        elif kind == "npc" and value == "ba_ho":
            state, stats, need = self.session.state, self.session.stats, data.BOAR_MEAT
            text = "Vườn trĩu quả lại rồi, cứ vô hái thoải mái! Mà lũ heo còn rình hoài. " if "vuon_quyt" in state.built else "Lũ heo cứ mò vô ủi gốc cây, vườn quýt của ta cằn hết trơn! "
            text += (f"Hôm nay con giúp ta vậy là đủ rồi, mai lại đem {need} phần thịt tới nghen!" if stats.boar_done else
                     f"Hạ heo phá vườn, đem ta {need} Thịt heo rừng thì có thưởng, mỗi ngày một lần. Con đang có {state.count('thit_heo_rung')}. Coi chừng, chọc giận là nó quay lại cắn đó!")
            self.open(windows.DialogWindow(self, "ba_ho", text, [*([(f"Nộp {need} thịt", self._give_boar)] if stats.boar_ready else []), *self._help("vuon_quyt"), ("Chào nhé", None)]))
        elif kind == "npc" and value == "tu_mom":
            self.open(windows.DialogWindow(
                self, "tu_mom",
                "Muốn giỏi võ thì phải siêng tập với bao cát, tạ, mộc nhân. Mà đầu óc cũng phải sáng! "
                f"Ta hỏi {data.QUIZ_QUESTIONS} câu, mỗi câu đúng con được {data.QUIZ_REWARD_IQ} điểm IQ. "
                "IQ cao thì làm gì cũng nhận thêm EXP.",
                [("Mời thầy hỏi!", lambda: self._start_quiz("tu_mom")), *self._help("lo_ren"), ("Để khi khác", None)]))
        elif kind == "npc" and value == "trong_tai":
            self.open(windows.ArenaWindow(self))
        elif kind == "npc" and value == "thay_do":
            self._ask_teacher()
        elif kind == "npc" and value == "tien_nu":
            self.open(windows.DialogWindow(
                self, "tien_nu",
                "Ta từ cung trăng xuống dạo chợ làng, thấy ai cũng chăm chỉ mà quên chải chuốt. "
                "Con có muốn ta giúp thay bộ áo mới không?",
                [("Thay đồ", lambda: self.open(menu.fashion(self))), ("Để khi khác", None)]))

    def _give_boar(self) -> None:
        """Nộp thịt heo rừng cho Bá hộ Tèo, báo quà nhận được."""
        def done(result):
            if not result.ok:
                self.toast(result.message, bad=True)
                return
            prize = result.payload
            self.audio.play("level")
            self.show_notice("Bá hộ Tèo thưởng lớn!", (f"{data.fmt_money(prize['thoc'])} Thóc", ", ".join(f"{count} {data.ITEMS[key].name}" for key, count in prize["items"].items()), "Mai lại ghé nghen!"))
            if prize["gear"]:
                self.show_gear(prize["gear"])
        self.session.request({"type": "boar"}, done)

    def _ask_teacher(self, hint: bool = False) -> None:
        """Thầy Đồ ở Phu Tử Trận: hỏi thì mới đọc câu thơ xáo chữ, xin thì gợi ý chữ kế tiếp."""
        verse = self.scene.hunt.verse if self.scene.hunt else None
        if verse is None:
            return
        if verse.solved:
            words = f"Giỏi lắm! Đủ {data.VERSE_LINES} câu liền mạch rồi. Đuổi nốt con Trạng Chuột kia giúp thầy!" if verse.seconds is None else "Chữ nghĩa về đúng chỗ rồi. Thầy cảm ơn con!"
            self.open(windows.DialogWindow(self, "thay_do", words, [("Dạ thầy", None)]))
            return

        def done(result):
            if not result.ok:
                self.toast(result.message, bad=True)
                return
            verse.hear(result.payload["verse"])
            word, left = verse.status["hint"], verse.status["hints"]
            words = (f"Chữ kế tiếp là \u201c{word}\u201d. Tìm con mang chữ đó mà đánh!" if hint else
                     f"\u201c{result.payload['line']}\u201d... Chữ nghĩa lộn xộn cả! Con đuổi chuột giúp thầy xếp lại cho đúng câu.")
            choices = [("Để con xếp", None)]
            if not hint and (left or word):
                choices.append((f"Gợi ý (còn {left})", lambda: self._ask_teacher(True)))
            self.open(windows.DialogWindow(self, "thay_do", words, choices))
        self.session.request({"type": "verse_ask", "hint": hint}, done)

    def show_verse(self, loot: dict) -> None:
        """Vừa hạ Trạng Chuột: báo kết quả rồi mở rương."""
        self.open(windows.VerseResultWindow(self, loot))

    def _help(self, project: str) -> list:
        """Nút góp sức trong hội thoại của người nhờ dựng lại công trình này, dựng xong rồi thì thôi."""
        return [] if project in self.session.state.built else [("Góp sức", lambda: self.open_action("works", project))]

    def show_gear(self, item: str) -> None:
        """Boss vừa cho một món trang phục."""
        self.open(windows.GearWindow(self, item))

    def offer_prize(self, only: str = "") -> None:
        """Mở rương quà phó bản nếu còn rương chưa mở; `only`: chỉ xét rương ở chỗ này (tower, maze, goma, phutu)."""
        for place in (only,) if only else windows.PrizeWindow.PLACES:
            if getattr(self.session.state, f"{place}_prize") and not any(isinstance(window, windows.PrizeWindow) for window in self.stack):
                self.open(windows.PrizeWindow(self, place))

    def open_charms(self) -> None:
        """Gò Ma: đầy thanh đốm sáng, bày ba lá bùa."""
        if not any(isinstance(window, windows.CharmWindow) for window in self.stack):
            self.open(windows.CharmWindow(self))

    def edit_layout(self) -> None:
        """Chỉnh vị trí NPC, quái, boss bằng cách kéo thả (chỉ khi bật lệnh thử)."""
        self.open(editor.LayoutEditor(self))

    def open_studio(self) -> None:
        """Xưởng hình: tự thêm trang phục, căn chỉnh, đổi đồ và hình cho NPC (chỉ khi bật lệnh thử)."""
        self.open(studio.Studio(self))

    def _go_fishing(self) -> None:
        """Mở khung câu cá; chưa có cần câu thì chỉ đường về Nhà HTX làm một cây."""
        if self.session.stats.rod:
            self.open(windows.FishingWindow(self))
            return
        recipe = next(entry for entry in data.RECIPES.values() if entry.result == next(iter(data.RODS)))
        needs = ", ".join(f"{amount} {data.ITEMS[key].name}" for key, amount in recipe.needs.items())
        self.open(windows.ConfirmWindow(
            self, f"Bạn chưa có cần câu! Làm {data.ITEMS[recipe.result].name} ở Nhà HTX cần {needs} và {recipe.thoc} Thóc. Về Chợ Làng luôn nhé?",
            lambda: self.scene.travel("market"), "Về Chợ", "Để sau"))

    def _offer_plot(self) -> None:
        owned = len(self.session.state.plots)
        price = data.fmt_money(data.plot_price(owned))

        def buy():
            def done(result):
                self.toast(result.message, bad=not result.ok)
                if result.ok:
                    self.audio.play("coin")
                    self.scene.chore("dao", owned)
            self.session.request({"type": "buy_plot"}, done)
        self.open(windows.ConfirmWindow(self, f"Mở ô đất thứ {owned + 1} với giá {price} Thóc?", buy, "Mua"))

    def _start_quiz(self, npc: str) -> None:
        def done(result):
            if result.ok:
                self.open(windows.QuizWindow(self, result.payload["question"], npc))
            else:
                self.toast(result.message, bad=True)
        self.session.request({"type": "quiz_start", "npc": npc}, done)

    # -------------------------------------------------- màn hình
    def _viewport(self) -> pygame.Rect:
        width, height = self.screen.get_size()
        scale = min(width / SIZE[0], height / SIZE[1])
        size = (max(1, int(SIZE[0] * scale)), max(1, int(SIZE[1] * scale)))
        return pygame.Rect((width - size[0]) // 2, (height - size[1]) // 2, *size)

    def to_canvas(self, pos) -> tuple[int, int]:
        view = self._viewport()
        return (int((pos[0] - view.x) * SIZE[0] / view.w), int((pos[1] - view.y) * SIZE[1] / view.h))

    def present(self) -> None:
        """Phóng canvas ra cửa sổ, ghi thẳng vào bộ đệm có sẵn để giữ 60 khung hình/giây."""
        view, transform = self._viewport(), pygame.transform
        if view.size != self.screen.get_size():
            self.screen.fill((16, 12, 18))
        target = self.screen.subsurface(view)
        if self.fine:                              # cảnh 1920x1080, giao diện dán đè lên
            if self.stage.get_abs_parent() is self.stage:      # chưa vẽ thẳng lên cửa sổ
                sharp.fit(self.stage, target)
            sharp.lay(self.sheet, target)
        elif view.size == SIZE:
            target.blit(self.canvas, (0, 0))
        elif paths.ANDROID:                        # trên Android tránh scale 2x + smoothscale CPU tốn nhiều thời gian
            transform.scale(self.canvas, view.size, target)
        elif view.w % SIZE[0] == 0 and view.h % SIZE[1] == 0:   # phóng số nguyên lần: nét tuyệt đối
            transform.scale(self.canvas, view.size, target)
        elif view.w < SIZE[0]:
            transform.smoothscale(self.canvas, view.size, target)
        else:                                      # tỷ lệ lẻ: phóng 2x rồi chỉnh lại để pixel đều nhau
            transform.scale(self.canvas, self.double.get_size(), self.double)
            transform.smoothscale(self.double, view.size, target)
        pygame.display.flip()
    # -------------------------------------------------- vòng lặp
    def events(self) -> None:
        self.ui.begin()
        self.pad.begin()
        in_hunt = bool(self.scene.hunt and self.scene.hunt.playing)
        blocked = bool(self.stack) or self.session.waiting or (self.scene.hunt and self.scene.hunt.cinema)
        bg_event = getattr(pygame, "APP_WILLENTERBACKGROUND", None)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
                continue
            if bg_event is not None and event.type == bg_event:
                self.pad.reset()
                self.keyboard.close()
                self.session.save()
                continue
            if event.type in (pygame.KEYDOWN, pygame.KEYUP) and (event.type == pygame.KEYUP) == (event.key == self.mute):
                self.mute = 0
            if event.type == pygame.TEXTINPUT and self.mute:
                continue
            if event.type == pygame.DROPFILE and self.stack and hasattr(self.stack[-1], "dropped"):
                self.stack[-1].dropped(event.file)
            if self.pad.handle(event, self.screen, self.to_canvas, blocked, in_hunt):
                continue
            self.ui.handle(event, self.to_canvas)
            if event.type == pygame.KEYDOWN:
                self._key(pygame.K_ESCAPE if mobile.is_back_key(event.key) else event.key)

    def _key(self, key) -> None:
        if key == pygame.K_F11:
            self.session.request({"type": "setting", "key": "fullscreen", "value": not self.fullscreen},
                                 lambda _result: self.apply_settings())
        elif key == pygame.K_ESCAPE:
            if not self.stack:
                self.open(windows.OptionsWindow(self))
            elif self.stack[-1].closable:
                self.stack[-1].back()
        elif not self.stack:
            if self.scene.hunt and self.scene.hunt.playing and key in (pygame.K_SPACE, pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_1, pygame.K_r, pygame.K_x, *ART_KEYS):
                hunt = self.scene.hunt
                if key == pygame.K_SPACE:
                    hunt.attack()
                elif key == pygame.K_1:
                    hunt.eat()
                elif key == pygame.K_r:
                    hunt.pet.call()
                elif key == pygame.K_x:
                    hunt.swap()
                elif key in ART_KEYS:
                    hunt.cast(ART_KEYS.index(key))
                else:
                    hunt.dodge(self._direction())
            elif key in (pygame.K_e, pygame.K_SPACE):
                self.scene.interact_nearest()
            elif key in news.SHORTCUTS:
                self.open(news.SHORTCUTS[key][-1](self))
            elif key == pygame.K_F1:
                self.open(windows.OptionsWindow(self))
            elif key == pygame.K_F2:
                self.open(windows.ChannelWindow(self))
            elif key == pygame.K_F3 and self.session.engine.cheats:
                self.edit_layout()
            elif key == pygame.K_F4 and self.session.engine.cheats:
                self.open_studio()
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if key in self.ui.taps:                  # giữ Enter từ cửa sổ vừa đóng thì không mở lại ngay
                    self.choose()
            elif key == pygame.K_g:
                self.scene.toggle_bout() if self._bout() else self.scene.toggle_pk()
            elif key == pygame.K_y and self.asks:
                people.reply(self, True)
            elif key == pygame.K_z and self._bout():
                self.scene.wide = not self.scene.wide
            elif key == pygame.K_h and self._bout():
                self.scene.hunt.cheer()
            elif key == pygame.K_t:
                self.open(windows.ChatWindow(self))
                self.mute = key
            elif pygame.K_1 <= key < pygame.K_1 + len(self._tools()):
                self.scene.use_tool(self._tools()[key - pygame.K_1][0])
            self.ui.typed, self.ui.taps, self.ui.keys, self.ui.enter = [], [], [], False      # phím mở cửa sổ không được tính thêm trong cửa sổ đó

    def choose(self, click: bool = False) -> None:
        """Phím Enter và nút giữa (`click`): chém quái ở gần, tương tác với thứ đang đứng cạnh, không có gì thì mở Menu.

        Ở khu còn quái thì Enter không mở Menu, chỉ phím M hoặc click vào chữ Menu mới mở.
        """
        if self.scene.hunt and self.scene.hunt.enter(click):
            return
        if self.scene.nearest():
            self.scene.interact_nearest()
        else:
            self.open(menu.RingWindow(self))

    def _direction(self) -> tuple[int, int]:
        if self.stack:
            return (0, 0)
        pressed = pygame.key.get_pressed()
        x, y = self.pad.vector
        for key, (dx, dy) in MOVE_KEYS.items():
            if pressed[key]:
                x, y = x + dx, y + dy
        return (max(-1, min(1, x)), max(-1, min(1, y)))

    def frame(self, dt: float) -> None:
        self.events()
        if self.scene.hunt and not self.session.waiting:
            self.scene.hunt.pause(bool(self.stack))
        self.telling = True
        for event in self.session.poll(dt):
            self._announce(event)
        self.telling = False
        if self.session.lost:                            # chơi online mà đứt dây: ra ngoài, online.py hiện lại màn hình vào làng
            self.quit()
            return
        if self.session.waiting:                         # rớt mạng, đang tự nối lại: cảnh đứng yên
            self.draw()
            return
        if self.session.back:
            back, self.session.back = self.session.back, None
            self.scene.rejoin(back)
        if not self.stack:
            in_hunt = bool(self.scene.hunt and self.scene.hunt.playing)
            if in_hunt and (pygame.key.get_pressed()[pygame.K_SPACE] or self.pad.act_held):
                self.scene.hunt.attack()                 # giữ Space hoặc nút Đánh ảo để đánh liên tục
            elif self.pad.act_pressed:
                self.choose(click=True)
            if in_hunt and self.pad.dodge_pressed:
                self.scene.hunt.dodge(self._direction())
        self._grip(dt)
        self.scene.update(dt, self._direction())
        for entry in self.toasts:
            entry[1] -= dt
        self.toasts = [entry for entry in self.toasts if entry[1] > 0]
        for entry in self.flights:
            entry[2] += dt
        self.flights = [entry for entry in self.flights if entry[2] < 1.8]
        for entry in self.asks:
            entry.left -= dt
        self.asks = [entry for entry in self.asks if entry.left > 0]
        if self.notice:
            self.notice[2] += dt
            if self.notice[2] > NOTICE_SECONDS:
                self.notice = None
        self.draw()

    def _grip(self, dt: float) -> None:
        """Giữ Enter để chém liên tục. Bấm một cái thì chỉ ra một nhát."""
        pressed = pygame.key.get_pressed()
        holding = self.scene.hunt and not self.stack and (pressed[pygame.K_RETURN] or pressed[pygame.K_KP_ENTER])
        self.grip = self.grip + dt if holding else 0.0
        if self.grip > GRIP:
            self.scene.hunt.hold()

    def _announce(self, event: dict) -> None:
        kind = event["kind"]
        if kind == "level_up":
            self.audio.play("level")
            self.scene.level_up(event["level"])
            self.toast(f"Lên cấp {event['level']}! Thưởng {data.fmt_money(event['thoc'])} Thóc, "
                       f"{event['gold']} Gold.", seconds=5)
            if event.get("gifts"):
                names = [data.ITEMS[key].name if data.ITEMS[key].kind == "cosmetic" else f"{count} {data.ITEMS[key].name}"
                         for key, count in event["gifts"].items()]
                self.toast(f"Quà cấp {event['level']}: {', '.join(names)}.", seconds=7)
            project = self.session.state.project
            if project and project.level == event["level"]:
                self.toast(f"{data.NPCS[project.npc].name} ở {project.place} đang nhờ dựng lại {project.name}!", seconds=8)
        elif kind == "pet_up":
            self.audio.play("level")
            self.toast(f"{self.session.state.pet_name(event['pet'])} lên cấp {event['level']}!", seconds=4)
        elif kind == "pet_back":
            if self.scene.hunt:
                self.scene.hunt.pet.back(event["part"])
        elif kind == "pet_hungry":
            name = self.session.state.pet_name(event["pet"])
            self.toast(f"{name} đói lả, chỉ đi theo thôi. Bấm P để cho ăn!" if event["empty"] else f"{name} sắp đói rồi, bấm P để cho ăn nhé.",
                       bad=event["empty"], seconds=5)
        elif kind == "quest_done":
            self.toast(f"Xong nhiệm vụ: {data.QUESTS[event['quest']].text}. Gặp {data.NPCS['nam_no'].name} nhận thưởng!", seconds=5)
        elif kind == "foe_back":
            if self.scene.hunt:
                self.scene.hunt.revive(event["foe"], event["hp"], event["bless"])
        elif kind == "sign":
            sign = data.SIGNS[event["sign"]]
            self.toast(f"Canh {sign.hour} tới rồi! {sign.note(sign.id in self.session.state.signs)}, nhờ linh phù {sign.animal} {signs.thanks(self.session.state, sign.id, event['giver'])}.", seconds=6)
        elif kind == "active":
            self.toast(f"+{event['points']} điểm năng động, hôm nay đang có {event['total']}. Bấm Q để đổi quà.", seconds=5)
        elif kind == "stats_changed":
            if event["gained"]:
                level = self.session.state.skills[event["stat"]]["lv"]
                self.toast(f"{data.SKILLS[event['stat']]} lên {level}!", seconds=4)
        elif kind == "say":
            self.scene.heard(event["who"], event["text"])
            self.news = [*self.news, [self.session.now(), f"{event['name']}: {event['text']}", False]][-news.KEEP:]
            self.unread += 1
        elif kind == "party":
            self.audio.play("bell")
            self.toast(event["text"], seconds=5)
        elif kind in ("party_ask", "party_go"):
            people.hear(self, event)
        elif kind == "rain":
            self.scene.rained(event["plots"])
        elif kind == "sky" and self.scene.weather.shown:
            sky = data.SKIES[event["sky"]]
            self.toast(f"{sky.name}. {sky.note}", seconds=5)
        elif kind == "sky_soon":
            sky = data.SKIES[event["sky"]]
            self.toast(f"Nông Trại sắp có {sky.name.lower()}, {math.ceil(event['left'] / 60)} phút nữa. Cây chín lúc đó có thể hóa cây {sky.word}!", seconds=7)
        elif kind == "traps_full":
            self.toast(f"{event['count']} cái lợp ở Bến Thuyền đã đầy, chèo ra kéo lên nhé!", seconds=5)
        elif kind == "pens":
            for word, text in (("ready", "có đồ để thu hoặc để bán"), ("hungry", "đang đói")):
                if event[word]:
                    names = ", ".join(data.PENS[key].name for key in event[word])
                    self.toast(f"{names} ở Nông Trại {text}.", seconds=5)
        elif kind == "kiosk_sold":
            self.audio.play("coin")
            self.toast(f"Sạp bán {event['qty']} món, thu {data.fmt_money(event['money'])} Thóc. Khách trả thêm {data.fmt_money(event['tax'])} Thóc thuế.")
        elif kind == "kiosk_closed":
            self.toast(f"Mỗi người chỉ thuê một sạp nên sạp {event['kiosk'] + 1} đã trả lại. Hàng về túi, hoàn {data.fmt_money(event['money'])} Thóc.", seconds=8)
        elif kind == "kiosk_expired":
            self.toast(f"Sạp hết hạn thuê. Hàng ế và {data.fmt_money(event['money'])} Thóc "
                       "đã trả về cho bạn.", seconds=7)

    # -------------------------------------------------- vẽ
    def draw(self) -> None:
        ui, whole = self.ui, any(window.whole for window in self.stack)
        ui.enabled = not self.stack
        self.fine = self.scene.map.sharp = (not paths.ANDROID) and self.scene.map.fine and not whole
        ui.canvas = self.sheet if self.fine else self.canvas
        if self.fine:
            self.sheet.fill((0, 0, 0, 0))
            view = self._viewport()
            sharp.tune(view.w)
            if view.size == sharp.SIZE:
                self.stage = self.screen.subsurface(view)
            elif self.stage.get_size() != sharp.SIZE or self.stage.get_abs_parent() is not self.stage:
                self.stage = pygame.Surface(sharp.SIZE).convert()
        if not whole:
            self.scene.draw(self.canvas, ui)
            self._draw_hud()
        if ui.enabled and ui.click and ui.press \
                and math.hypot(ui.click[0] - ui.press[0], ui.click[1] - ui.press[1]) < 12:
            click, ui.click = ui.click, None
            self.scene.click(click)
        shown = list(self.stack)
        if any(window.dim for window in shown):
            ui.shade()
        for window in shown:
            # Cửa sổ vừa mở trong lúc vẽ sẽ nhận click từ khung hình sau.
            ui.enabled = window is shown[-1] and window is (self.stack[-1] if self.stack else None)
            if ui.enabled:
                ui.guide(window if window.guided else None)
            window.draw(ui)
            if ui.enabled:
                ui.settle()
        if not shown:
            ui.guide(None)
        tap_pos = next((tap for tap in ui.taps if not isinstance(tap, int)), None)
        self.keyboard.sync(ui.field_rects, tap_pos, self._viewport(), SIZE)
        ui.enabled = True
        self._draw_toasts()
        self._draw_notice()
        ui.draw_tooltip()
        if self.session.waiting:
            ui.shade()
            ui.text("Rớt mạng, đang nối lại" + "." * (1 + pygame.time.get_ticks() // 500 % 3), (SIZE[0] // 2, SIZE[1] // 2 - 16), 24, WHITE, INK, "center")
            ui.text("Nhân vật vẫn đang đứng trong làng, chờ một chút nhé.", (SIZE[0] // 2, SIZE[1] // 2 + 18), 16, WHITE, INK, "center")

    def _draw_hud(self) -> None:
        ui, state = self.ui, self.session.state
        if not state.name:
            return
        bare = any(not window.dim for window in self.stack)      # cửa sổ không khung tự vẽ ba chữ ở đáy
        self._veiled("status", CORNER, self._draw_status)
        self._veiled("purse", PURSE, self._draw_purse)
        if state.settings["shortcuts"] and not bare and not (self._bout() and self._bout()["phase"] != "idle"):
            self._veiled("strip", self.strip.area(), self.strip.draw, 0.35 if self.scene.hunt and self.scene.hunt.wary else 0.0)
        if not bare:
            if ui.softkey("left", "Tùy chọn", "F1"):
                self.open(windows.OptionsWindow(self))
            word, hunt = self.scene.word(), self.scene.hunt
            if ui.softkey("middle", word, "M" if word == "Menu" and hunt and hunt.wary else "Enter"):
                self.choose(click=True)
            if ui.softkey("right", "Kênh", "F2"):
                self.open(windows.ChannelWindow(self))
        if not bare:
            self._veiled("sign", signs.CHIP, lambda: signs.draw_chip(self))
        chat = pygame.Rect(8, 262, 56, 52)
        ui.canvas.blit(self.assets.scaled("ui/chat"), chat)
        if ui.hover(chat):
            ui.tooltip = "Trò chuyện (T)"
        if ui.clicked(chat):
            self.open(windows.ChatWindow(self))
        if self.scene.map.id in data.PK_MAPS and not bare:
            self._veiled("pk", pygame.Rect(6, 96, 96, 30), self._draw_pk_chip)
        if self._bout() and not bare:
            self._draw_bout_chips(self._bout())
        if self.scene.hunt:
            self._draw_hunt_hud(self.scene.hunt, bare)
        if not bare:
            people.draw_panel(self)
            people.draw_ask(self)
        if not bare:
            self.scene.weather.draw_chip(ui)
        if self._tools() and not bare:
            self._draw_tools()
        if not bare and not self.stack and not (self.scene.hunt and self.scene.hunt.cinema):
            self.pad.draw(ui, bool(self.scene.hunt and self.scene.hunt.playing))

    def _draw_purse(self) -> None:
        """Góc phải trên: Thóc và Gold."""
        ui, state = self.ui, self.session.state
        for row, (key, amount) in enumerate((("ui/thoc", state.thoc), ("ui/gold", state.gold))):
            rect = ui.text(data.fmt_money(amount), (SIZE[0] - 8, 2 + row * 30), 22, WHITE, INK, "right")
            icon = self.assets.image(key)
            ui.canvas.blit(icon, (rect.x - 28, rect.centery - 12))

    def _veiled(self, name: str, area, draw, usual: float = 0.0) -> None:
        """Vẽ một cụm của giao diện; có quái hoặc người đứng khuất phía sau thì cụm mờ đi cho dễ thấy.

        `usual`: bình thường đã mờ sẵn bao nhiêu. Rê chuột vào thì rõ lại, trừ khi con trỏ đang nằm trên một con quái: lúc đó cú bấm là để đánh nó.
        """
        ui, hunt, area = self.ui, self.scene.hunt, pygame.Rect(area)
        prey = bool(hunt and ui.hover(area) and hunt.foe_at(self.scene.to_world(ui.mouse)))
        goal = 0.0 if ui.hover(area) and not prey else 0.62 if prey or self._behind(area) else usual
        veil = self.veils[name] = self.veils.get(name, 0.0) + (goal - self.veils.get(name, 0.0)) * 0.2
        under = ui.canvas.subsurface(area).copy() if (veil > 0.02 and not self.fine) else None
        enabled = ui.enabled
        ui.enabled = enabled and not prey
        draw()
        ui.enabled = enabled
        if veil <= 0.02:
            return
        if self.fine:                                     # giao diện là tấm trong suốt: bớt độ đậm của chính nó
            ui.canvas.fill((255, 255, 255, int(255 * (1 - veil))), area, pygame.BLEND_RGBA_MULT)
        else:
            under.set_alpha(int(255 * veil))
            ui.canvas.blit(under, area)

    def _bout(self) -> dict | None:
        """Lượt đấu ở Đấu Trường, None là đang ở khu khác."""
        return self.scene.hunt.bout if self.scene.hunt else None

    def _draw_bout_chips(self, bout: dict) -> None:
        """Đấu Trường: nút ghi danh, cổ vũ và đổi góc nhìn, xếp dọc ở mép trái để không che khán đài."""
        ui, role, rect = self.ui, bout["role"], pygame.Rect(8, 98, 92, 26)
        word, style, note = {"fight": ("Bỏ cuộc", "red", "Chịu thua, ra ngoài sàn (G)"), "queue": ("Rút tên", "orange", "Không lên sàn nữa (G)")}.get(
            role, ("Ghi danh", "green", f"Ghi tên lên sàn đấu (G). Cần cấp {data.PK_LEVEL}"))
        if ui.button(rect, word, style, 14, spot=False):
            self.scene.toggle_bout()
        if ui.hover(rect):
            ui.tooltip = note
        if role == "fight":
            return
        rect = rect.move(0, 30)
        if ui.button(rect, "Cổ vũ", "wood", 14, spot=False):
            self.scene.hunt.cheer()
        if ui.hover(rect):
            ui.tooltip = "Thả mặt cảm xúc cho cả Đấu Trường cùng thấy (H)"
        rect = rect.move(0, 30)
        if ui.button(rect, "Lại gần" if self.scene.wide else "Toàn cảnh", "wood", 14, spot=False):
            self.scene.wide = not self.scene.wide
        if ui.hover(rect):
            ui.tooltip = "Đổi góc nhìn khi đứng xem (Z)"

    def _draw_bout_hud(self, bout: dict) -> None:
        """Giữa trên màn hình: đang chờ ai, còn bao lâu, ai còn trên sàn."""
        ui, middle, phase, left = self.ui, SIZE[0] // 2 + 30, bout["phase"], math.ceil(bout["left"])
        champ = f"Giữ đài: {bout['champ']}" + (f", thắng liền {bout['streak']} lượt" if bout["streak"] > 1 else "") if bout["champ"] else ""
        if phase in ("idle", "call"):
            words = (f"Vào trận sau {left} giây, {bout['queue']} người ghi danh" if phase == "call" else
                     "Đã có 1 người ghi danh, chờ thêm người" if bout["queue"] else "Sàn đang trống")
            ui.text(words, (middle, 18), 18, (255, 226, 110) if phase == "call" else WHITE, INK, "center")
            if champ or phase == "idle":
                ui.text(champ or "Gặp trọng tài để đấu với máy", (middle, 40), 14, (190, 240, 160) if champ else (226, 230, 240), INK, "center")
            return
        if phase == "end":
            ui.text(f"{bout['winner']} thắng!" if bout["winner"] else "Hòa!", (middle, 22), 26, (255, 226, 110), INK, "center")
            if bout["winner"]:
                ui.text(champ, (middle, 48), 14, (190, 240, 160), INK, "center")
            return
        if phase == "ready":
            ui.text(f"Thủ thế! {left}", (middle, 20), 24, (255, 226, 110), INK, "center")
        else:
            ui.text(f"{left // 60}:{left % 60:02d}", (middle, 18), 22, (255, 120, 96) if left <= 10 else WHITE, INK, "center")
        for index, who in enumerate(bout["fighters"]):    # ai còn trên sàn: một cột ở mép phải
            y, mine = 76 + index * 27, who["id"] == self.scene.hunt.seat
            ui.text(who["name"], (SIZE[0] - 10, y), 13, GOLD if mine else WHITE, INK, "right")
            ui.bar((SIZE[0] - 104, y + 17, 96, 7), who["part"], (110, 200, 90) if mine else (232, 84, 70))

    def _draw_pk_chip(self) -> None:
        """Nút bật tắt PK, chỉ hiện ở khu đánh nhau được."""
        ui, hunt, rect = self.ui, self.scene.hunt, pygame.Rect(8, 98, 92, 26)
        on, heat = bool(hunt and hunt.pk), math.ceil(hunt.heat) if hunt and hunt.pk else 0
        if ui.button(rect, f"PK: {heat} giây" if heat else "PK: bật" if on else "PK: tắt", "red" if on else "wood", 14, spot=False):
            self.scene.toggle_pk()
        if ui.hover(rect):
            ui.tooltip = (f"Đang đánh nhau, {heat} giây nữa mới tắt được" if heat else "Tắt PK (G)" if on
                          else f"Bật PK để đánh người khác (G). Từ cấp {data.PK_LEVEL}, Chợ Làng luôn an toàn")

    def _draw_status(self) -> None:
        """Góc trái trên: chân dung, tên, cấp, thanh máu và thanh xanh (Nội lực khi đánh quái, ngoài ra là Thể lực)."""
        ui, state, hunt = self.ui, self.session.state, self.scene.hunt
        self._draw_face(pygame.Rect(6, 4, 76, 74))
        level = f"Lv.{state.level} • {state.exp_percent():.2f}%"
        big = next((size for size in (19, 17, 15) if ui.fonts.font(size).size(state.name)[0] <= 120), 14)
        name = ui.text(state.name, (88, 18), big, GOLD, INK, "midleft")
        ui.text(level, (name.right + 8, 19), 15, GOLD, INK, "midleft")
        stamina, top = self.session.stats.stamina, data.max_hp(state.level)
        health, second = (88, 33, 200, 18), (88, 54, 200, 18)
        watching = bool(self._bout()) and not hunt.playing      # khán giả ở Đấu Trường không cần hai thanh, để trống cho thấy khán đài
        if watching:
            pass
        elif hunt:
            ui.meter(health, hunt.hp / hunt.max_hp, RED_BAR, f"{hunt.hp}/{hunt.max_hp}")
            ui.meter(second, hunt.qi / data.QI_MAX, BLUE_BAR, f"Nội lực {hunt.qi}/{data.QI_MAX}")
        else:
            ui.meter(health, 1.0, RED_BAR)
            ui.meter(second, stamina / state.stamina_max, BLUE_BAR)
        ui.text(f"{self.scene.place} - Kênh {state.channel}", (88, 32 if watching else 74), 13, WHITE, INK)
        if ui.hover(CORNER):
            ui.tooltip = (f"Máu {hunt.hp}/{hunt.max_hp}, " if hunt else f"Máu {top}/{top}, ") + \
                f"Thể lực {stamina}/{state.stamina_max}. Bấm để xem Hồ sơ (C)"
        if ui.clicked(CORNER):
            self.audio.play("click")
            self.open(windows.ProfileWindow(self))

    def _draw_face(self, box: pygame.Rect) -> None:
        """Chân dung: từ ngực trở lên, mặc đúng bộ đồ đang mặc, bỏ đồ cầm tay và cánh cho khỏi rối."""
        look = {slot: item for slot, item in self.session.state.equipped.items() if slot not in ("weapon", "cape", "pet")}
        blink, beat = pygame.time.get_ticks() % 3600 < 130, pygame.time.get_ticks() // 125
        picture = self.assets.avatar(look, "left", 0, blink, beat)
        below = round(avatar.foot(picture) * 1.5)                      # phần ảnh nằm dưới bàn chân
        picture = maps.resize(picture, 100, 1.5)
        rise = min(6, self.assets.hat_rise(look.get("hat", "")))      # mũ cao thì hạ người xuống một chút, vẫn phải thấy mắt
        foot = box.bottom + 34 + round(rise * 1.5)
        self.canvas.set_clip(box)
        self.canvas.blit(picture, picture.get_rect(midbottom=(box.centerx, foot + below)))
        self.canvas.set_clip(None)

    def _tools(self) -> tuple:
        """Các nút của thanh công cụ ở khu đang đứng, rỗng nếu khu này không có hoặc đang bật PK (chỗ đó là thanh võ công)."""
        if self.scene.hunt:
            return ()
        if self.scene.map.pens and self.scene.player.x > min(box.x for box in self.scene.map.pens.values()):
            return ()                                       # đứng trước chuồng trại thì không có ô đất nào để làm
        return TOOLS if self.scene.map.plots else RIVER_TOOLS if self.scene.map.boats else ()

    def _draw_tools(self) -> None:
        """Thanh công cụ: ở Nông Trại mỗi nút tự tìm ô đất cần làm rồi đi tới đó, ở Bến Thuyền thì mở cửa sổ."""
        ui, state, now, tools = self.ui, self.session.state, self.session.now(), self._tools()
        status = [plot.status(now) for plot in state.plots]
        seed = self.scene.seed if state.count(self.scene.seed) else ""
        counts = {"seed": state.count(seed) if seed else 0, "water": status.count("dry"), "feed": state.count("phan_bon"),
                  "harvest": status.count("ready"), "traps": state.count(data.TRAP)}
        pictures = {"fish": self.assets.icon("ca_chep"), "traps": self.assets.icon(data.TRAP), "seed": self.assets.icon(seed) if seed else None}
        bar = pygame.Rect(0, 0, 52 * len(tools) + 8, 54)
        bar.midbottom = (SIZE[0] // 2, 490)
        glass = pygame.Surface(bar.size, pygame.SRCALPHA)
        pygame.draw.rect(glass, (*INK, 255), glass.get_rect(), border_radius=8)
        pygame.draw.rect(glass, (240, 246, 226, 235), glass.get_rect().inflate(-4, -4), border_radius=6)
        ui.canvas.blit(glass, bar)
        for index, (kind, label) in enumerate(tools):
            rect = pygame.Rect(bar.x + 6 + index * 52, bar.y + 3, 48, 48)
            hot = ui.hover(rect)
            if hot:
                pygame.draw.rect(ui.canvas, (255, 232, 140), rect, border_radius=6)
                ui.tooltip = f"{label} ({index + 1})"
            picture = pictures.get(kind)
            if picture is None and self.assets.has(f"ui/nut_{kind}"):      # hai ô: bình thường, có viền cam khi trỏ vào
                picture = self.assets.cell(f"ui/nut_{kind}", int(hot), 0, 2, 1)
            elif picture is None:
                picture = self.assets.scaled("ui/lam_xuong" if kind == "boat" else f"ui/lam_{kind}")
            ui.canvas.blit(picture, picture.get_rect(center=(rect.centerx, rect.centery - (2 if hot else 0))))
            if counts.get(kind):
                ui.text(counts[kind], (rect.right - 1, rect.bottom - 20), 13, WHITE, INK, "right")
            if ui.clicked(rect):
                self.scene.use_tool(kind)

    def _draw_hunt_hud(self, hunt, bare=False) -> None:
        """Máu boss và thanh kỹ năng. Máu và Nội lực của mình nằm trong _draw_status."""
        ui, state = self.ui, self.session.state
        boss, down = hunt.boss, 76 if hunt.night else hunt.verse.foot + 18 if hunt.verse else 0      # trên cùng là đồng hồ Gò Ma, thanh câu thơ
        if hunt.bout:
            self._draw_bout_hud(hunt.bout)
        if hunt.night and not hunt.cinema:
            self._draw_night_hud(hunt.night, bare)
        if hunt.verse:
            if not hunt.cinema:
                hunt.verse.hud(ui, boss)
        elif boss and boss.kind.boss and boss.alive and (boss.state not in ("roam", "home") or boss.hp < boss.kind.hp):
            ui.text(boss.kind.name + (" cuồng nộ!" if boss.mad else " nổi khùng!" if boss.angry else ""), (SIZE[0] // 2, 18 + down), 18, (255, 170, 150), INK, "center")
            ui.bar((SIZE[0] // 2 - 170, 34 + down, 340, 12), boss.hp / boss.kind.hp, (232, 84, 70))
            if charm := data.BLESS.get(boss.bless):
                ui.text(f"{charm.name}: {charm.note}", (SIZE[0] // 2, 56 + down), 13, charm.color, INK, "center")
        if hunt.final:
            if hunt.final.stage == "daze":
                ui.text(f"{boss.kind.name} choáng váng! Bấm Enter để kết liễu", (SIZE[0] // 2, 18 + down), 18, (255, 226, 90), INK, "center")
        elif hunt.night or hunt.verse:
            pass
        elif hunt.secret:
            self._draw_secret_hud(hunt)
        elif hunt.maze and not (boss.kind.boss and boss.alive):
            words = "Hai cổng đã mở, chọn một cổng" if hunt.cleared else f"Tầng {hunt.maze}: còn {hunt.mobs_left()} quái"
            ui.text(words, (SIZE[0] // 2, 18), 18, (190, 240, 160) if hunt.cleared else WHITE, INK, "center")
        elif hunt.floor and not boss.alive:
            words = ("Rương quà và cổng lên ở bên phải" if hunt.floor == data.TOWER_KEEP else "Cổng đã mở, đi về bên phải" if hunt.floor < len(data.TOWER) else
                     "Đã hạ boss, bấm bảng Khu vực để về") if hunt.cleared else f"Còn {hunt.mobs_left()} quái"
            ui.text(words, (SIZE[0] // 2, 18), 18, (190, 240, 160) if hunt.cleared else WHITE, INK, "center")
        elif not hunt.wild and not hunt.maze and not boss.alive:             # hang chỉ có một mình boss
            left = math.ceil(state.boss_wait(state.map_id, self.session.now()))
            ui.text(f"{boss.kind.name} quay lại sau {left // 60}:{left % 60:02d}", (SIZE[0] // 2, 18), 18, WHITE, INK, "center")
        if bare or hunt.cinema or not hunt.playing:        # nhường chỗ cho cột đồ, cho màn kết liễu
            return
        for name, x, draw in (("skills", SKILL_X, self._draw_skills), ("acts", ACT_X, self._draw_acts)):
            self._veiled(name, pygame.Rect(x - 4, BAR_Y - 4, 4 * (SLOT + 3) + 6, SLOT + 6), lambda draw=draw: draw(hunt))

    def _draw_night_hud(self, night, bare) -> None:
        """Gò Ma: đã trụ bao lâu, thanh đốm sáng, số quái đã hạ và dãy bùa đang có."""
        ui, status, middle = self.ui, night.status, SIZE[0] // 2
        seconds, won = int(status["time"]), status["won"]
        ui.text(f"{seconds // 60}:{seconds % 60:02d}", (middle, 17), 26, (255, 226, 110) if won else WHITE, INK, "center")
        ui.bar((middle - 130, 36, 260, 8), status["points"] / status["need"], (96, 214, 255))
        ui.text(f"Bùa {status['level']}", (middle - 138, 31), 13, (190, 236, 255), INK, "right")
        ui.text(f"Hạ {data.fmt_money(status['kills'])}", (middle + 138, 31), 13, WHITE, INK)
        goal = data.MOUND_GOAL if not won else max(night.best, data.MOUND_GOAL)
        words = f"Trụ tới phút {data.MOUND_GOAL // 60} là qua ải" if not won else f"Kỷ lục {goal // 60}:{goal % 60:02d}" if seconds <= night.best else "Kỷ lục mới!"
        ui.text(words, (middle, 55), 13, (214, 224, 250), INK, "center")
        for index, (key, rank) in enumerate(() if bare else status["charms"].items()):
            rect = pygame.Rect(8 + index % 6 * 34, 98 + index // 6 * 36, 30, 30)
            icon = self.assets.image(f"ui/bua_{key}")
            pygame.draw.rect(ui.canvas, INK, rect.inflate(2, 2), border_radius=6)
            pygame.draw.rect(ui.canvas, (222, 236, 206), rect, border_radius=5)
            ui.canvas.blit(icon, icon.get_rect(center=rect.center))
            ui.text(rank, (rect.right + 1, rect.bottom - 14), 13, WHITE, INK, "right")
            if ui.hover(rect):
                charm = data.CHARMS[key]
                ui.tooltip = f"{charm.name}: " + charm.note.format(f"{charm.worth[rank - 1]:g}".replace(".", ","))

    def _draw_secret_hud(self, hunt) -> None:
        """Mê cung bí ẩn: việc cần làm, và đồng hồ nếu có tính giờ."""
        kind, left = data.SECRETS[hunt.secret["kind"]], hunt.time_left
        words = ("Đã lấy quà, bấm vào rương để quay về" if hunt.done else f"{kind.name}: còn {hunt.mobs_left()} quái" if hunt.secret["locked"]
                 else "Ba rương, chỉ mở được một" if kind.chests > 1 else f"{kind.name}: tìm rương" if not kind.guarded else "Rương đã mở khóa")
        self.ui.text(words, (SIZE[0] // 2, 18), 18, (190, 240, 160) if hunt.done else (226, 200, 255), INK, "center")
        if left is not None:
            self.ui.text(f"{max(0, math.ceil(left))}", (SIZE[0] // 2, 46), 30, (255, 120, 96) if left < 10 else WHITE, INK, "center")

    def _behind(self, area) -> bool:
        """Có người chơi hoặc quái nào đang bị vùng này của màn hình che không."""
        scale, hunt = self.scene.map.scale, self.scene.hunt
        for who, wide, tall in ((self.scene.player, 14, 60), *((foe, foe.size, foe.tall) for foe in (hunt.marks if hunt else ()) if foe.alive)):
            x, y = self.scene.to_canvas(who.x, who.y)
            if area.colliderect((x - wide * scale, y - tall * scale, wide * 2 * scale, tall * scale)):
                return True
        return False

    def _wait(self, rect, part: float, left: float = 0) -> None:
        """Màn tối che ô đang hồi chiêu, `left` là số giây ghi ở giữa."""
        if part > 0:
            shade = pygame.Surface((rect.w - 4, max(1, int((rect.h - 4) * min(1.0, part)))), pygame.SRCALPHA)
            shade.fill((40, 26, 40, 150))
            self.ui.canvas.blit(shade, (rect.x + 2, rect.bottom - 2 - shade.get_height()))
        if left >= 1:
            self.ui.text(f"{left:.0f}", rect.center, 18, WHITE, INK, "center")

    def _draw_acts(self, hunt) -> None:
        """Bốn ô ăn, né, đánh, đổi vũ khí. Nhấn chuột xuống là làm ngay, khỏi chờ nhả."""
        ui, state, food, weapon, spare = self.ui, self.session.state, hunt.food(), hunt.weapon, hunt.spare
        for index, (key, word, item, count, wait, action) in enumerate((
                ("1", "Ăn để hồi máu", food, state.count(food) if food else None, hunt.meal / data.MEAL_SECONDS, hunt.eat),
                ("Shift", "Né đòn", "", None, hunt.roll_rest / hunt.roll_full, lambda: hunt.dodge(self._direction())),
                ("Space", "Bắn" if weapon.style == "arrow" else "Đánh", weapon.id, None,
                 hunt.cool / self.session.stats.get_attack_cooldown(weapon.id), hunt.attack),
                ("X", f"Đổi sang {data.ITEMS[spare].name}" if spare else "Chưa có món nào để đổi", spare, None, 0, hunt.swap))):
            rect = pygame.Rect(ACT_X + index * (SLOT + 3), BAR_Y, SLOT, SLOT)
            if ui.tapped(rect):
                action()
            ui.slot(rect, item, count, dim=key == "X")
            if key == "Shift":
                for dx in (-12, 2):                      # hai mũi tên chỉ động tác lướt
                    pygame.draw.lines(ui.canvas, (60, 120, 200), False, ((rect.centerx + dx, rect.centery - 9), (rect.centerx + dx + 10, rect.centery + 3),
                                                                        (rect.centerx + dx, rect.centery + 15)), 5)
            elif not item:
                ui.text({"1": "Hết", "X": "?"}.get(key, "Đấm"), rect.center, 13, INK, align="center")
            self._wait(rect, wait, hunt.meal if key == "1" else 0)
            ui.text(key, (rect.x + 4, rect.y - 3), 12, WHITE, INK)
            if ui.hover(rect):
                ui.tooltip = f"{word} ({key})"

    def _draw_skills(self, hunt) -> None:
        """Ba ô võ công ở phím 2, 3, 4 và ô chiêu thú cưng ở phím R."""
        self._draw_arts(hunt)
        self._draw_pet_slot(hunt.pet, pygame.Rect(SKILL_X + data.ART_SLOTS * (SLOT + 3), BAR_Y, SLOT, SLOT))

    def _draw_pet_slot(self, fighter, rect) -> None:
        ui, kind, state = self.ui, fighter.kind, self.session.state
        down = kind is not None and fighter.asleep
        if ui.card(rect, dim=kind is None or fighter.hungry or bool(down)):
            if kind and (down or not fighter.hungry):
                fighter.call()
            else:
                self.open(windows.PetWindow(self))
        if kind is None:
            ui.text("?", rect.center, 20, (150, 120, 90), align="center")
        else:
            picture = self.assets.pet_portrait(state.pet_skin(kind.id), "left", 40, 36)
            if fighter.hungry or down:
                picture.set_alpha(110)
            ui.canvas.set_clip(rect.inflate(-4, -4))
            ui.canvas.blit(picture, picture.get_rect(midbottom=(rect.centerx, rect.bottom - 6)))
            ui.canvas.set_clip(None)
            skill, fed = data.PET_SKILLS[kind.id], state.pet_fed(kind.id) / data.PET_FULL
            self._wait(rect, down / data.PET_REVIVE[0] if down else fighter.rest / skill.rest, down or fighter.rest)
            pygame.draw.rect(ui.canvas, INK, (rect.x + 4, rect.bottom - 7, rect.w - 8, 4))
            pygame.draw.rect(ui.canvas, (240, 170, 60) if fed > data.PET_PECKISH / data.PET_FULL else (226, 80, 70), (rect.x + 5, rect.bottom - 6, round((rect.w - 10) * fed), 2))
        ui.text("R", (rect.x + 4, rect.y - 3), 12, WHITE, INK)
        if ui.hover(rect):
            ui.tooltip = "Chưa dắt theo thú cưng (P)" if kind is None else f"Đang gục, {down:.0f} giây nữa mới tỉnh" if down else f"{data.PET_SKILLS[kind.id].name} (phím R), độ no {int(state.pet_fed(kind.id))}/{data.PET_FULL}"

    def _draw_arts(self, hunt) -> None:
        """Ba ô võ công: tối khi thiếu Nội lực, có màn che khi đang hồi chiêu."""
        ui, slots = self.ui, self.session.state.art_slots
        for index, key in enumerate(slots):
            rect = pygame.Rect(SKILL_X + index * (SLOT + 3), BAR_Y, SLOT, SLOT)
            art = data.ARTS.get(key)
            ready = bool(art) and hunt.qi >= art.qi and self.session.stats.art_arm(key) is not None
            if art and ui.tapped(rect):                    # nhấn chuột xuống là tung ngay, khỏi chờ nhả
                hunt.cast(index)
            if ui.card(rect, hunt.due is not None and hunt.due[0] == index, dim=not ready) and not art:
                self.open(windows.ArtsWindow(self))
            if not art:
                ui.text(str(index + 2), (rect.x + 4, rect.y - 3), 12, WHITE, INK)
                ui.text("?", rect.center, 20, (150, 120, 90), align="center")
                if ui.hover(rect):
                    ui.tooltip = "Rèn vũ khí ở Nhà HTX để mở võ công"
                continue
            icon = self.assets.scaled(f"ui/art_{key}").copy()
            icon = pygame.transform.scale(icon, (SLOT - 6, SLOT - 6))
            if not ready:
                icon.set_alpha(110)
            ui.canvas.blit(icon, icon.get_rect(center=rect.center))
            wait = hunt.art_cool.get(key, 0)
            self._wait(rect, wait / art.rest, wait)
            ui.text(str(index + 2), (rect.x + 4, rect.y - 3), 12, WHITE, INK)
            ui.text(str(art.qi), (rect.right - 3, rect.bottom - 17), 12, (150, 210, 255), INK, "right")
            if ui.hover(rect):
                best = "" if self.session.stats.art_arm(key) is not None else self.session.stats.art_weapon(key)
                ui.tooltip = f"{art.name} (phím {index + 2}, {art.qi} Nội lực)" + (f". Cầm {data.ITEMS[best].name} mới dùng được" if best else "")
            if index in hunt.blink:                       # vừa bấm mà chưa tung được
                pygame.draw.rect(ui.canvas, (236, 60, 48), rect, 3, border_radius=7)

    def _draw_toasts(self) -> None:
        """Tiền bay lên ở giữa và chồng thông báo ở góc phải dưới, dòng mới nằm dưới cùng."""
        ui = self.ui
        for text, icon, age in self.flights:
            picture, y = self.assets.image(icon), 250 - round(age * 34)
            rect = ui.text(text, (SIZE[0] // 2 - 12, y), 19, WHITE, INK, "center")
            ui.canvas.blit(picture, picture.get_rect(midleft=(rect.right + 2, y)))
        bottom = self.stack[-1].toast_y if self.stack else 484
        for text, left, bad in reversed(self.toasts):
            lines = ui.fonts.wrap(text, 16, 430)
            size = max(ui.fonts.font(16).size(line)[0] for line in lines) + 18, 21 * len(lines) + 7
            panel = pygame.Surface(size, pygame.SRCALPHA)
            panel.fill((40, 40, 46, 255))
            panel.fill((255, 218, 208, 246) if bad else (226, 226, 228, 246), panel.get_rect().inflate(-4, -4))
            for row, line in enumerate(lines):
                panel.blit(ui.fonts.render(line, 16, (150, 30, 30) if bad else INK), (9, 3 + row * 21))
            panel.set_alpha(int(255 * min(1.0, left * 2.5)))
            bottom -= size[1]
            self.canvas.blit(panel, (SIZE[0] - 4 - size[0], bottom))
            bottom -= 2

    def _draw_notice(self) -> None:
        if not self.notice:
            return
        ui, (title, lines, age) = self.ui, self.notice
        rows = [(row, first) for line in lines for first, row in enumerate(ui.fonts.wrap(line, 15, 570))]
        box = pygame.Rect(0, 178, 620, 66 + 22 * len(rows))
        box.centerx = SIZE[0] // 2
        come, leave = min(1.0, age / 0.3), max(0.0, (age - NOTICE_SECONDS + 0.3) / 0.3)
        box.x += round(-SIZE[0] * (1 - come) ** 2 + SIZE[0] * leave ** 2)
        pygame.draw.rect(ui.canvas, INK, box, border_radius=9)
        pygame.draw.rect(ui.canvas, (250, 251, 253), box.inflate(-3, -3), border_radius=8)
        mark = self.assets.image("ui/quest_mark")
        ui.canvas.blit(mark, mark.get_rect(midtop=(box.centerx, box.y + 5)))
        rect = ui.text(title, (box.centerx, box.y + 40), 17, BLUE, align="center")
        pygame.draw.line(ui.canvas, (70, 180, 200), (rect.x - 8, rect.bottom), (rect.right + 8, rect.bottom), 2)
        for row, (line, first) in enumerate(rows):
            y = box.y + 58 + row * 22
            if not first:
                pygame.draw.circle(ui.canvas, (60, 170, 80), (box.x + 18, y + 10), 3)
            ui.text(line, (box.x + 28, y), 15, BLUE)

    def run(self) -> None:
        clock = pygame.time.Clock()
        try:
            while self.running:
                self.frame(min(clock.tick(FPS) / 1000, 0.1))
                self.present()
        finally:
            self.session.request({"type": "stat_test", "undo": True})      # không lưu chỉ số đang bấm thử
            self.session.save()                   # lưu cả khi đóng cửa sổ hoặc gặp lỗi
            pygame.quit()
