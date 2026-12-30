"""Cảnh chơi: di chuyển, camera, Y-sorting, dân làng, hiệu ứng và tương tác."""
from __future__ import annotations

import math
import random

import pygame

from ..art import avatar, wharf
from ..core import data
from ..core.field import FIELDS
from . import arena_map, backdrop, barn, farm_map, lair_map, layout, maps, maze_maps, mound_map, people, pixelfx, school_map, sharp, tower_maps, village_maps, weather, wharf_map, windows, workout
from .fx import Brush
from .hunt import Hunt
from .shared import RIVAL_RED, SharedHunt, survey
from .ui import BLUE, CORNER, INK, WHITE

SPEED = 105
STRIDE = 9                                    # số pixel đi được trong một nhịp bước
CHORE_SECONDS = 0.75                          # một thao tác trên ô đất diễn bao lâu
# việc -> các nhịp (tới giây thứ mấy, các hình chồng lên nhau); mỗi hình: (ô trong ui/viec_<việc>.png, lệch ngang, lệch dọc)
CHORES = {
    "gieo": ((0.2, ((0, 4, -14),)), (0.4, ((1, 4, -14), (2, 0, 0))), (0.55, ((0, 4, -14), (2, 0, 2))), (9, ((1, 4, -14), (2, 0, 3)))),
    "tuoi": ((0.2, ((0, 4, -14),)), (9, ((1, 4, -14),))),
    "bon": ((0.15, ((0, 4, -12),)), (0.35, ((1, 4, -12),)), (0.45, ((0, 4, -12),)), (9, ((1, 4, -12),))),
    "hai": ((0.2, ((0, 6, -14),)), (0.4, ((1, 6, -9),)), (9, ((1, 6, -17),))),
    "dao": ((0.2, ((0, 0, -8),)), (0.4, ((1, 0, 0),)), (0.55, ((0, 0, -8),)), (9, ((1, 0, 0),))),
}
SHAKE = 0.45                                  # đồ vật rung bao lâu sau khi bị chạm
BOBBER = (-48, 12)                            # nơi phao rơi xuống so với chỗ người chơi ngồi
TRAP_NEAR = 64                                # xuồng cách cái lợp chừng này thì kéo lên được
REACH = 84                                    # tầm với tới ô đất
TALK, HAIL = 56, 130                          # đứng cách người ta chừng này thì nói chuyện được; ngồi xuồng thì gọi với từ xa hơn
WORDS = {"shop": "Mua hàng", "wharf": "Lên thuyền", "fish": "Câu cá", "trap": "Kéo lợp", "pen": "Chăm sóc", "maze": "Qua cổng", "hoard": "Mở rương", "ranks": "Xem bảng", "poets": "Xem bia",
         "person": "Trò chuyện", "nook": "Chui vào", "secret": "Mở rương", "leave": "Quay về"}      # chữ giữa đáy màn hình khi đứng cạnh, thứ khác là "Chọn"

FOLK_LINES = ("Chợ hôm nay đông ghê!", "Ai mua rau muống hông?", "Lúa nhà bạn chín chưa?",
              "Ghé HTX xay gạo cái đã.", "Tổ sư đố câu nào cũng khó!", "Nhớ tưới cây nha!",
              "Dưa hấu bán được giá lắm.", "Thuê sạp đi, khách ghé hoài.", "Lên thuyền đi câu không?", "Chào bạn mới!",
              "Trời đẹp quá ta.")
RIVER_LINES = ("Nước lên rồi, cá cắn câu lắm!", "Hò ơi... sông sâu nước chảy!", "Hôm qua tui câu được cá hô đó!",
               "Ghé ghe hàng mua mồi thơm đi.", "Coi chừng cá rỉa mất mồi nha!", "Cá biến dị tím lịm, bán giá gấp năm!",
               "Chèo nhẹ thôi kẻo cá sợ.", "Lục bình trôi đẹp quá.", "Chỗ nào sủi bọt là có đàn cá đó!",
               "Thả lợp xong đi chợ, về là có cua.")
WORKS = {"well": "gieng", "pick": "vuon_quyt", "forge": "lo_ren"}        # đồ vật trên bản đồ -> công trình của nó
BUILT_MAPS = {"farm": farm_map.farm, "orchard": village_maps.orchard, "dojo": village_maps.dojo}      # ba khu có công trình để dựng lại
SAGE_LINES = ("Hỏi ngươi một câu nhé?", "Đố vui có thưởng đây!", "Ta biết hết... gần hết.",
              "Trả lời đúng, ta cho Thóc!")


class Grounds(dict):
    """Nền từng khu, tới khu nào mới vẽ khu đó để game mở nhanh."""

    def __init__(self, draw):
        super().__init__()
        self.draw = draw

    def __missing__(self, map_id: str) -> pygame.Surface:
        self[map_id] = self.draw(map_id)
        return self[map_id]


class Actor:
    """Một nhân vật ghép lớp đang đứng trên bản đồ."""

    def __init__(self, name: str, look: dict, pos):
        self.name, self.look = name, look
        self.x, self.y = float(pos[0]), float(pos[1])
        self.way = "left"
        self.path: list[tuple[float, float]] = []
        self.walked = 0.0
        self.moving = False
        self.blink_at = random.uniform(1, 4)
        self.bubble, self.bubble_time = "", 0.0
        self.workout = None                       # đang nâng tạ, đấm bao (workout.Workout)
        self.tag = 0                              # số của người chơi này trong làng, 0 là dân làng (gọi bằng tên)
        self.mood, self.mood_time = "", 0.0       # mặt cảm xúc trên đầu, tên trong menu_icons.EMOTES
        self.pet_x, self.pet_y, self.pet_way, self.pet_step = self.x + 18, self.y + 2, "left", 0.0
        self.pet_moving = False
        self.pet_down: float | None = None       # thú cưng bị gục được mấy giây (nằm lăn ra rồi mờ đi)
        self.pk, self.safe = False, False         # đang bật PK; vừa trúng nhiều đòn nên đang được che (trận chung)
        self.pet_led, self.swing = False, 0.0     # thú cưng chạy theo lời bộ luật (trận chung); người khác đang vung tay bao lâu nữa
        self.pet_free, self.pet_hop = False, 0.0  # đang tự đi đánh quái (xem pet.py) thì không chạy theo sau; đang nhảy cao bao nhiêu

    def say(self, text: str, seconds=3.5) -> None:
        self.bubble, self.bubble_time = text, seconds

    def feel(self, mood: str, seconds=3.0) -> None:
        self.mood, self.mood_time = mood, seconds

    def face(self, dx: float, dy: float) -> None:
        """Chỉ quay trái hoặc phải; đi thẳng lên xuống thì giữ hướng đang nhìn."""
        if abs(dx) > abs(dy) * 0.15:
            self.way = "right" if dx > 0 else "left"

    def update(self, dt: float, game_map, direction=(0, 0), speed=SPEED) -> bool:
        """Trả về True ở khung hình vừa đi hết đường."""
        arrived = False
        self.moving = False
        travel = speed * dt
        if direction != (0, 0):
            self.path = []
            length = math.hypot(*direction)
            dx, dy = direction[0] / length * travel, direction[1] / length * travel
            self.face(dx, dy)
            # Thử từng trục để trượt dọc theo vật cản.
            if not game_map.blocked(self.x + dx, self.y):
                self.x += dx
                self.moving = self.moving or dx != 0
            if not game_map.blocked(self.x, self.y + dy):
                self.y += dy
                self.moving = self.moving or dy != 0
        elif self.path:
            self.moving = True
            while self.path and travel > 0:
                goal = self.path[0]
                dx, dy = goal[0] - self.x, goal[1] - self.y
                gap = math.hypot(dx, dy)
                if gap > 0.5:
                    self.face(dx, dy)
                if gap <= travel:
                    self.x, self.y = goal
                    self.path.pop(0)
                    travel -= gap
                else:
                    self.x += dx / gap * travel
                    self.y += dy / gap * travel
                    travel = 0
            arrived = not self.path
        self.walked = self.walked + speed * dt if self.moving else 0.0
        self.blink_at -= dt
        if self.blink_at < -0.13:
            self.blink_at = random.uniform(2, 5)
        self.bubble_time = max(0.0, self.bubble_time - dt)
        self.mood_time = max(0.0, self.mood_time - dt)
        self._update_pet(dt)
        return arrived

    def _update_pet(self, dt: float) -> None:
        if self.pet_free or self.pet_led:
            return
        behind = (24 if self.way == "left" else -24, 1)
        dx, dy = self.x + behind[0] - self.pet_x, self.y + behind[1] - self.pet_y
        gap = math.hypot(dx, dy)
        if gap > 160:
            self.pet_x += dx
            self.pet_y += dy
        self.pet_moving = 3 < gap <= 160 and (self.moving or gap > 8)
        if self.pet_moving:
            pace = min(gap, max(40, gap * 4) * dt)
            self.pet_x += dx / gap * pace
            self.pet_y += dy / gap * pace
            self.pet_step += dt
            if abs(dx) > 1:
                self.pet_way = "right" if dx > 0 else "left"

    def step(self) -> int:
        """0 đứng yên, 1 đến 4 là chu kỳ bước; nhịp tính theo quãng đường nên chân không bị trượt."""
        return 1 + int(self.walked / STRIDE) % 4 if self.moving else 0


class Villager(Actor):
    """Dân làng do máy điều khiển, tạo không khí chợ khi chơi offline."""

    def __init__(self, rng: random.Random, name: str, game_map, area=None):
        """`area`: chỉ đi lại trong vùng này, để các xuồng trên sông không đè lên nhau."""
        # Không dừng chân sát NPC, để tên không đè lên nhau.
        npcs = [(prop.x, prop.y) for prop in game_map.props if prop.npc]
        walk = area or game_map.walk
        spots = [(x, y) for x in range(walk.left + 16, walk.right - 12, 12) for y in range(walk.top + 36, walk.bottom - 9, 8)
                 if not game_map.blocked(x, y) and all(abs(x - nx) > 56 or abs(y - ny) > 44 for nx, ny in npcs)]
        super().__init__(name, data.FOLK[name], rng.choice(spots))
        self.rng, self.spots = rng, spots
        self.wait = rng.uniform(0.5, 6)
        self.talk = rng.uniform(4, 25)

    def live(self, dt: float, game_map, lines) -> None:
        self.update(dt, game_map, speed=48)
        self.talk -= dt
        if self.talk <= 0:
            self.talk = self.rng.uniform(16, 45)
            self.say(self.rng.choice(lines))
        if not self.path:
            self.wait -= dt
            if self.wait <= 0:
                self.wait = self.rng.uniform(2, 9)
                self.path = game_map.path((self.x, self.y), self.rng.choice(self.spots))

    def give_way(self, player, game_map) -> None:
        """Xuồng sắp đè lên người chơi thì chèo ra chỗ khác."""
        x, y = self.path[-1] if self.path else (self.x, self.y)
        if math.hypot(self.x - player.x, self.y - player.y) < 80 and math.hypot(x - player.x, y - player.y) < 100:
            goal = max(self.rng.sample(self.spots, 12), key=lambda spot: math.hypot(spot[0] - player.x, spot[1] - player.y))
            self.path = game_map.path((self.x, self.y), goal)


class Guest(Actor):
    """Người chơi khác ở khu yên bình khi chơi online. Máy chủ báo chỗ đứng mười lần một giây, ở giữa thì tự đi cho mượt."""

    def __init__(self, row: dict):
        super().__init__(row["name"], row["look"], (row["x"], row["y"]))
        self.tag = row["tag"]
        self.told = row

    def follow(self, row: dict, dt: float) -> None:
        self.told, self.name, self.look, self.level = row, row["name"], row["look"], row["level"]
        gap, before = math.hypot(row["x"] - self.x, row["y"] - self.y), self.walked
        if gap > 220:                              # vừa sang chỗ khác hẳn, hoặc mạng khựng lâu
            self.x, self.y, gap = row["x"], row["y"], 0.0
        pace = max(SPEED, gap * 7)
        self.path = [(row["x"], row["y"])] if gap > 0.5 else []
        self.update(dt, None, speed=pace)
        self.path, self.moving = [], row["moving"] or gap > 3
        self.walked = before + min(pace, SPEED * 1.6) * dt if self.moving else 0.0
        if not self.moving:
            self.way = row["way"]


def every_map(built) -> dict:
    """Mọi bản đồ của game; `built`: các công trình đã dựng lại. Máy chủ (server.py) cũng dùng để biết sân nào ra sao."""
    return {"market": maps.market(), "farm": farm_map.farm(built), "bamboo": maps.bamboo(),
            "orchard": village_maps.orchard(built), "dojo": village_maps.dojo(built), "wharf": wharf_map.wharf(), data.ARENA_MAP: arena_map.arena(),
            data.LAIR_MAP: lair_map.lair(), data.MOUND_MAP: mound_map.mound(), data.VERSE_MAP: school_map.school(), **tower_maps.floors(), **maze_maps.floors()}


class Scene:
    def __init__(self, app):
        self.app, self.assets, self.session = app, app.assets, app.session
        self.maps = every_map(self.session.state.built)
        self.layouts = layout.load(self.maps, self.assets.folders)      # vị trí NPC, quái tự chỉnh bằng F3
        self.layout_folder = self.assets.folders[0]
        for key in FIELDS:                     # trận chung chơi một mình thì theo đúng sân đã chỉnh
            self.session.chart(survey(self.maps[key]))
        self.grounds = Grounds(lambda key: maps.ground(self.maps[key], self.assets))
        self.banks = Grounds(lambda key: maps.bank(self.maps[key], self.assets))
        self.backdrops = {key: backdrop.load(self.assets.folders, value) for key, value in self.maps.items()}
        self._layers: dict[tuple, tuple] = {}  # cỡ khung nhìn -> (lớp nền, lớp trong suốt)
        self._plain: dict[tuple, backdrop.Backdrop] = {}      # (khu, tầm camera) -> nền mặc định của những khu camera xa
        self._floors: dict[tuple, pygame.Surface] = {}        # nền vẽ nét 1920x1080 của những khu có `sharp`, xem sharp.py
        self.cutout_big = pygame.Surface(maps.SCREEN, pygame.SRCALPHA).convert_alpha()
        self._thumbs: dict[str, pygame.Surface] = {}
        self._halos: dict[int, pygame.Surface] = {}      # bán kính -> quầng sáng trong mê cung bóng tối
        self._hulls: dict[tuple, tuple] = {}   # (xuồng, hướng) -> (nửa sau xuồng, nửa trước, bốn nhịp mái chèo)
        self.time = 0.0
        self.camera = [0.0, 0.0]
        self.pending = None                    # hành động sẽ chạy khi đi tới nơi
        self.seed = ""                         # hạt giống đang chọn
        self.floats: list[list] = []           # [chữ, x, y, tuổi, màu]
        self.puffs: list[list] = []            # khói bếp HTX [x, y, tuổi]
        self.bursts: list[list] = []           # hiệu ứng PixelFX đang chạy [tên, x, y, tuổi, hướng, đi theo ai]
        self.dust: list[list] = []             # bụi dưới chân [x, y, tuổi, hướng bay]
        self.fade = 0.0
        self.sage_line, self.sage_time = SAGE_LINES[0], 5.0
        self.marker = None                     # dấu chân nơi vừa click [x, y, tuổi]
        self.last_arm, self.told_swap = "", False      # món vừa cất khi bấm X; đã nhắc đổi sang cung chưa
        self.hunt: Hunt | None = None          # trận đánh ở Bãi Tre, Hang Chằn Tinh, Tàng Kinh Các, Mê Cung, Gò Ma hoặc Phu Tử Trận
        self.wide = True                       # khán giả ở Đấu Trường nhìn toàn cảnh; phím Z để lại gần
        self.partner, self.repath = None, 0.0  # người mình đang đi tới để nói chuyện, bao lâu nữa tìm đường lại
        self.angler = None                     # cửa sổ câu cá đang mở, cho biết cần vẽ phao ra sao
        self.shakes: dict[str, float] = {}     # đồ vật đang rung vì bị chạm: mã hành động -> tuổi
        self.pose = 0.0                        # còn vung tay bao lâu khi hái quýt
        self.banter = workout.Banter()         # Thầy tư móm và Học trò nói chuyện ở Bờ Sông
        self.chores: dict[int, list] = {}      # ô đất đang có tay làm: số ô -> [việc trong CHORES, tuổi, cây vừa hái]
        self.weather = weather.Weather(self)   # mưa, chớp, sương, trăng ở Nông Trại
        self.barn = barn.Barnyard(self)        # ba chuồng ở Nông Trại
        self.player = Actor("", self.session.state.equipped, (0, 0))
        self.folk: list[Villager] = []
        self.guests: dict[int, Guest] = {}     # số của người chơi khác đang đứng cùng khu yên bình -> nhân vật đang vẽ
        self.enter(self.session.state.map_id)

    @property
    def map(self) -> maps.GameMap:
        return self.maps[self.session.state.map_id if self.session.state.map_id in self.maps else "market"]

    def thumbnails(self, map_id: str) -> pygame.Surface:
        """Ảnh toàn cảnh bản đồ, dùng cho cửa sổ Khu vực."""
        picture = self._thumbs.get(map_id)
        if picture is None:
            picture = maps.overview(self.maps[map_id], self.assets, self.backdrops[map_id])
            self._thumbs[map_id] = picture
        return picture

    # -------------------------------------------------- chuyển khu
    def enter(self, map_id: str, hunt: dict | None = None) -> None:
        game_map = self.maps[map_id]
        for key in data.MAZE_MAPS:                         # lối ẩn chỉ hiện khi tìm ra, rời tầng thì cất đi
            self.maps[key].props[:] = [prop for prop in self.maps[key].props if prop.action != "nook"]
        self.floats, self.bursts = [], []
        self.player.x, self.player.y = map(float, game_map.spawn)
        self.player.pet_x, self.player.pet_y = self.player.x + 18, self.player.y + 1
        self.player.pet_free, self.player.pet_led, self.player.pet_hop, self.player.pet_down = False, False, 0.0, None
        self.player.pk = False
        self.hunt = (SharedHunt if "seat" in hunt else Hunt)(self, hunt) if hunt else None
        self.player.path, self.player.way, self.pending = [], "left", None
        self.floats, self.puffs, self.marker, self.fade = [], [], None, 1.0
        self.dust, self.shakes, self.chores, self.pose, self.bursts = [], {}, {}, 0.0, []
        self.player.workout, self.banter = None, workout.Banter()
        self.fill_channel()
        self.app.audio.play_music(game_map.music or map_id)
        self._fit_view()
        self._move_camera(1.0, snap=True)
        if not self.hunt and map_id != data.MAZE_ROOM:
            self.app.offer_prize()                 # rời Tàng Kinh Các, Kho báu mà chưa mở rương thì nhận ở đây

    def rejoin(self, back: dict) -> None:
        """Chơi online, vừa nối lại sau khi rớt mạng. `same`: vẫn đúng trận cũ, chơi tiếp luôn; không thì dựng lại cảnh theo máy chủ."""
        map_id = self.session.state.map_id
        if not back["same"]:
            self.app.stack.clear()
            if map_id == data.MAZE_ROOM or map_id in data.HUNT_MAPS and not back["hunt"]:      # không đủ thứ để dựng lại
                self.travel("market")
                return
            self.enter(map_id, back["hunt"])
            if back["hunt"]:
                self.player.x, self.player.y = back["at"]
        self.app.toast("Đã nối lại, chơi tiếp thôi!")
        if self.hunt:                                      # lời báo mở, đóng cửa sổ lúc rớt mạng có thể đã thất lạc
            self.hunt.resting = bool(self.app.stack)
            self.session.request({"type": "pause", "on": self.hunt.resting})

    def toggle_pk(self) -> None:
        """Phím G: bật hoặc tắt PK. Ở khu không có quái thì bật mới vào thế đánh nhau, tắt là trở lại như thường."""
        on, player = not (self.hunt and self.hunt.pk), self.player

        def done(result):
            self.app.audio.play("bell" if result.ok else "error")
            self.app.toast(result.message, bad=not result.ok or on, seconds=4)
            if not result.ok:
                return
            if "hunt" in result.payload:
                self.hunt, self.pending, player.path = SharedHunt(self, result.payload["hunt"]), None, []
            elif self.map.id in data.PK_CALM:
                self.hunt, player.pk = None, False
                player.pet_free, player.pet_led, player.pet_hop, player.pet_down = False, False, 0.0, None
        self.session.request({"type": "pk", "on": on, "x": player.x, "y": player.y}, done)

    def toggle_bout(self) -> None:
        """Phím G ở Đấu Trường: ghi danh, rút tên, hoặc bỏ cuộc khi đang đánh."""
        def send(on: bool) -> None:
            def done(result):
                self.app.audio.play("bell" if result.ok else "error")
                self.app.toast(result.message, bad=not result.ok, seconds=4)
            self.session.request({"type": "bout", "on": on}, done)
        role = self.hunt.bout["role"]
        if role == "fight":
            self.app.open(windows.ConfirmWindow(self.app, "Bỏ cuộc bây giờ là thua lượt này. Vẫn bỏ chứ?", lambda: send(False), "Bỏ cuộc", "Đánh tiếp"))
        else:
            send(role != "queue")

    def burst(self, name: str, x: float, y: float, way: int = 1, follow=None, wait: float = 0.0) -> None:
        """Chạy một hiệu ứng của pixelfx.py tại (x, y), hoặc theo chân ollow; wait: chờ mấy giây mới hiện."""
        self.bursts = [*self.bursts[-23:], [name, x, y, -wait, way, follow]]

    def level_up(self, level: int) -> None:
        self.burst("len_cap", self.player.x, self.player.y, follow=self.player)
        self.floats.append([f"LÊN CẤP {level}!", self.player.x, self.player.y - 96, 0.0, (255, 226, 110)])

    def moved(self, changed: set) -> None:
        """Vừa rời chế độ chỉnh vị trí hoặc vừa lưu: khu nào đổi thì cảnh đang chơi theo luôn."""
        self._floors.clear()
        for map_id in changed:
            self._thumbs.pop(map_id, None)
            if map_id in FIELDS:
                self.session.chart(survey(self.maps[map_id]))
        game_map, player = self.map, self.player
        if game_map.blocked(player.x, player.y):           # NPC vừa được đặt lên đúng chỗ người chơi
            cell = game_map.nearest_free((int(player.x) // maps.CELL, int(player.y) // maps.CELL))
            player.x, player.y = (value * maps.CELL + maps.CELL / 2 for value in cell)
        if game_map.id not in changed:
            return
        self.fill_channel()
        for foe in self.hunt.foes if self.hunt and game_map.homes else ():
            home = game_map.homes[min(foe.index, len(game_map.homes) - 1)]
            foe.percent = game_map.percent(foe.index)
            if foe.home != home:
                foe.home = foe.goal = home
                foe.x, foe.y, foe.state = float(home[0]), float(home[1]), "roam"

    def renew(self) -> None:
        """Vừa dựng xong một công trình (hoặc xem thử bằng /langmoi): vẽ lại các khu có công trình."""
        fresh = {key: make(self.session.state.built) for key, make in BUILT_MAPS.items()}
        self.maps.update(fresh)
        self.layouts.update(layout.load(fresh, self.assets.folders))
        self.puffs, self.pending, self.player.path = [], None, []
        self.moved(set(fresh))

    def chatter(self) -> tuple:
        """Những câu dân làng hay nói, có nhắc tới các công trình đã dựng lại."""
        if self.map.boats:
            return RIVER_LINES
        state = self.session.state
        return FOLK_LINES + tuple(line.format(name=state.name) for key in state.built for line in data.PROJECTS[key].gossip)

    def redress(self) -> None:
        """Xưởng hình vừa đổi đồ, đổi tên hoặc đổi hình: mọi người đang đứng trên bản đồ theo luôn."""
        for key, game_map in self.maps.items():
            for prop in game_map.props:
                if prop.npc:
                    prop.label = data.NPCS[prop.npc].name if prop.label else ""
                    for name, pieces in self.layouts[key].pieces.items():
                        if pieces[0][0] is prop:
                            self.layouts[key].names[name] = data.NPCS[prop.npc].name
        self._thumbs.clear()
        workout.forget()
        self.barn.reset()
        self.fill_channel()
        if self.hunt:
            self.hunt.redress()

    def fill_channel(self) -> None:
        """Mỗi kênh có nhóm dân làng riêng."""
        self.folk = []
        if self.session.state.map_id in ("market", data.FISH_MAP):
            channel = self.session.state.channel
            rng, names = random.Random(channel * 101), data.folk_here(self.session.state.map_id, channel)
            areas = [None] * len(names)
            if self.map.boats:                             # chia mặt sông thành 6 khoảnh, mỗi xuồng một khoảnh
                walk = self.map.walk
                areas = [pygame.Rect(walk.x + column * walk.w // 3, walk.y + row * (walk.h // 2 - 20), walk.w // 3, walk.h // 2 + 20)
                         for row in range(2) for column in range(3)]
                rng.shuffle(areas)
            self.folk = [Villager(rng, name, self.map, area) for name, area in zip(names, areas)]

    @property
    def place(self) -> str:
        """Tên khu đang đứng, ở phó bản thì kèm mức độ khó."""
        hunt = self.hunt
        return f"{self.map.name} ({data.MODES[hunt.mode].name})" if hunt and (hunt.maze or hunt.floor or hunt.night or hunt.verse) else self.map.name

    def travel(self, map_id: str, mode: str = "") -> None:
        """`mode`: mức độ khó của phó bản, bỏ trống là mức chọn lần trước."""
        def done(result):
            if result.ok:
                self.enter(map_id, result.payload.get("hunt"))
                self.app.toast(self.place + (". Chèo tới đâu câu tới đó, chỗ sủi bọt có đàn cá." if self.map.boats else
                                                ". Hạ hết quái thì hai cổng mở, chỉ một cổng đi tiếp." if self.hunt and self.hunt.maze else
                                                f". Trụ {data.MOUND_GOAL // 60} phút, nhặt đốm sáng để chọn bùa!" if self.hunt and self.hunt.night else
                                                ". Đánh chuột theo đúng thứ tự câu thơ!" if self.hunt and self.hunt.verse else
                                                ". Heo hiền, có đánh nó mới cắn. Lấy thịt đem cho Bá hộ Tèo!" if map_id == "orchard" else
                                                ". Bấm G để ghi danh lên sàn, H để cổ vũ!" if map_id == data.ARENA_MAP else ""))
                self.herald()
                self.explain()
                self.whisper()
            else:
                self.app.toast(result.message, bad=True)
        self.session.request({"type": "travel", "map": map_id, "mode": mode}, done)

    def herald(self) -> None:
        """Bãi Tre: kênh này hợp với cấp nào, thấp cấp quá thì nhắc."""
        channel, level = self.session.state.channel, self.session.state.level
        if self.map.id == "bamboo":
            need = data.LINES[channel].level
            low = level < need
            self.app.toast(f"Kênh {channel} hợp với cấp {need} trở lên." + (f" Bạn mới cấp {level}, coi chừng! Đổi kênh ở nút Kênh." if low else ""), bad=low, seconds=7 if low else 4)

    def explain(self) -> None:
        """Vừa vào một phòng có luật riêng: nhắc một câu."""
        if self.hunt and self.hunt.floor and (note := data.TOWER[self.hunt.floor - 1].note):
            self.app.toast(note, seconds=8)

    def whisper(self) -> None:
        """Vừa tới một tầng Mê Cung có lối ẩn: nhắc khéo, không nói ở đâu."""
        if self.hunt and self.hunt.nook:
            self.app.toast("Đâu đây có tiếng gió lùa qua khe tường...", seconds=6)

    def climb(self) -> None:
        """Bước qua cổng lên tầng kế tiếp của Tàng Kinh Các."""
        def done(result):
            if result.ok:
                self.app.audio.play("ok")
                self.enter(result.payload["map"], result.payload["hunt"])
                self.app.toast(self.map.name)
                self.explain()
            else:
                self.app.toast(result.message, bad=True)
        self.session.request({"type": "climb"}, done)

    def pass_gate(self, gate: int) -> None:
        """Bước vào một trong hai cổng Mê Cung."""
        def done(result):
            if not result.ok:
                self.app.toast(result.message, bad=True)
                return
            loot, name = result.payload, self.maps[result.payload["map"]].name
            self.enter(loot["map"], loot.get("hunt"))
            self.app.audio.play("level" if loot["title"] else "ok" if loot["right"] else "error")
            if loot["title"]:
                self.app.toast(f"Dân làng gọi bạn là {loot['title']}! Đổi danh hiệu trong Sổ làng (phím L).", seconds=9)
            gift = f" Thưởng {data.fmt_money(loot['thoc'])} Thóc!" if loot["thoc"] else ""
            if not loot["floor"]:
                self.app.toast("Bạn đã tới Kho báu! Rương ở bên phải." if self.session.state.maze_prize else "Bạn đã tới Kho báu, nhưng rương hôm nay đã mở rồi.", seconds=6)
            elif loot["right"]:
                self.app.toast(f"Đúng cổng rồi!{gift} {name}", seconds=5)
            else:
                self.app.toast(f"Sai cổng! Bạn bị đưa về {name}", bad=True, seconds=5)
            self.whisper()

        def go():
            self.session.request({"type": "maze_gate", "gate": gate}, done)
        hunt = self.hunt
        if not hunt.cleared:
            left = hunt.mobs_left()
            self.app.toast(f"Cổng còn đóng, hạ nốt {left} quái đã nhé." if left else f"Cổng còn đóng, hạ {hunt.boss.kind.name} đã nhé.", bad=True)
        elif hunt.tried[gate] is False:
            self.app.open(windows.ConfirmWindow(self.app, "Cổng này là cổng sai, bước vào sẽ bị đưa về tầng cũ. Vẫn đi chứ?", go, "Vẫn đi", "Thôi"))
        else:
            go()

    # ---- mê cung bí ẩn
    def show_nook(self, spot) -> None:
        """Đặt lối ẩn vừa tìm ra lên bản đồ."""
        x, y = spot
        self.map.props.append(maps.Prop("props/cong_bian", x, y - 2, "nook", (x, y + 2), percent=42))

    def enter_nook(self) -> None:
        def done(result):
            if result.ok:
                self.app.audio.play("bell")
                self.dive(result.payload)
            else:
                self.app.toast(result.message, bad=True)
        self.session.request({"type": "secret_enter"}, done)

    def dive(self, loot: dict) -> None:
        """Dựng bản đồ ngẫu nhiên rồi bước vào."""
        self.maps[loot["map"]] = maze_maps.secret_map(loot["kind"], loot["seed"], loot["floor"])
        self.backdrops[loot["map"]] = None
        self.grounds.pop(loot["map"], None)
        self.enter(loot["map"], loot["hunt"])
        kind = data.SECRETS[loot["kind"]]
        self.app.toast(f"{kind.name}! {kind.note}", seconds=7)

    def leave_secret(self, words: str = "") -> None:
        """Quay về đúng chỗ có lối ẩn."""
        def done(result):
            if not result.ok:
                self.app.toast(result.message, bad=True)
                return
            loot = result.payload
            self.enter(loot["map"], loot["hunt"])
            if loot["nook"] is not None:
                spot, player = maze_maps.nook(self.map, loot["nook"]), self.player
                player.x, player.y = map(float, spot)
                player.pet_x, player.pet_y = player.x + 18, player.y + 1
                self._move_camera(1.0, snap=True)
                if self.hunt.nook:
                    self.hunt.found = True
                    self.show_nook(spot)
            self.app.toast(words or f"Bạn đã quay về {self.map.name}", bad=bool(words), seconds=5)
        self.session.request({"type": "secret_leave"}, done)

    def open_secret(self, chest: int) -> None:
        """Mở một rương trong mê cung bí ẩn."""
        def done(result):
            if not result.ok:
                self.app.toast(result.message, bad=True)
                return
            loot, hunt = result.payload, self.hunt
            if loot["trap"]:
                self.app.toast(result.message, bad=True, seconds=5)
                return
            hunt.done, hunt.opened = True, chest
            self.app.audio.play("level")
            prop = next(entry for entry in self.map.props if entry.action == f"secret:{chest}")
            rows = [(f"+{data.fmt_money(loot['thoc'])} Thóc", (255, 236, 130)), *([(f"+{loot['gold']} Gold", (255, 214, 82))] if loot["gold"] else []),
                    *((f"+{amount} {data.ITEMS[key].name}", (170, 240, 150)) for key, amount in loot["items"].items())]
            for row, (text, color) in enumerate(rows):
                self.floats.append([text, prop.x, prop.y - 40.0 - row * 13, -1.2, color])
            words = {"lon": "Trúng rương lớn!", "thuong": "Mở được rương!", "bay": "Dưới đáy rương bẫy còn sót một ít."}[loot["rank"]]
            self.app.toast(f"{words} Nhận {', '.join(text[1:] for text, _color in rows)}.", seconds=7)

        def go():
            self.session.request({"type": "secret_open", "chest": chest}, done)
        hunt = self.hunt
        if hunt.done and hunt.opened == chest:
            self.leave_secret()
        else:
            go()

    def open_hoard(self) -> None:
        if self.session.state.maze_prize:
            self.app.offer_prize("maze")
        else:
            self.app.toast("Rương hôm nay đã mở rồi, mai quay lại nhé.")

    def open_chest(self) -> None:
        if self.session.state.tower_prize:
            self.app.offer_prize()
        elif self.hunt and self.hunt.cleared:
            self.app.toast("Hôm nay bạn đã nhận quà rồi, mai quay lại nhé.")
        else:
            self.app.toast(f"Rương khóa chặt. Hạ {data.NPCS['cac_chu'].name} để mở!", bad=True)

    # -------------------------------------------------- cập nhật
    def update(self, dt: float, direction) -> None:
        self.time += dt
        self.fade = max(0.0, self.fade - dt * 3)
        self.player.name = self.session.state.name
        self.player.look = self.session.state.equipped
        if direction != (0, 0):
            self.pending = self.marker = None
        before = self.player.step()
        speed = SPEED * data.BOATS[self.session.state.boat].speed if self.map.boats else None
        if self.hunt:
            if self.app.stack:                 # mở cửa sổ thì trận đánh tạm dừng, trừ khi còn người khác trong trận
                direction = (0, 0)
                self.hunt.watch(dt)
            else:
                direction, speed = self.hunt.steer(direction)
                self.hunt.update(dt)
        arrived = self.player.update(dt, self.map, direction, speed or SPEED * (self.hunt.haste if self.hunt else 1 + self.session.stats.boon("ngua")))
        if self.player.step() != before and self.player.step() in (1, 3):   # nhịp chân chạm đất
            back = 1 if self.player.way == "left" else -1
            self.dust += [[self.player.x + back * 8, self.player.y - 1.0, 0.0, back * speed] for speed in (10, 22)]
        for puff in self.dust:
            puff[0] += puff[3] * dt
            puff[1] -= 7 * dt
            puff[2] += dt
        self.dust = [puff for puff in self.dust if puff[2] < 0.45]
        if arrived and self.pending:
            action, self.pending = self.pending, None
            self.act(action)
        self._meet(dt)
        self._walk_up(dt)
        for villager in self.folk:
            if villager is self.partner:                  # đang có người tới nói chuyện thì đứng lại chờ
                villager.path, villager.wait = [], max(villager.wait, 1.5)
            villager.live(dt, self.map, self.chatter())
            if self.map.boats and villager is not self.partner:
                villager.give_way(self.player, self.map)
        self.barn.update(dt)
        self.weather.update()
        self.pose = max(0.0, self.pose - dt)
        self._exercise(dt)
        if self.map.id == "dojo":
            self.banter.update(dt)
        self.shakes = {key: age + dt for key, age in self.shakes.items() if age + dt < SHAKE}
        for job in self.chores.values():
            job[1] += dt
        self.chores = {index: job for index, job in self.chores.items() if job[1] < CHORE_SECONDS}
        for prop in self.map.props:
            if prop.drill and self._punching(prop):
                self.shakes.setdefault(prop.drill, 0.0)
        for entry in self.floats:
            entry[2] -= 22 * dt
            entry[3] += dt
        self.floats = [entry for entry in self.floats if entry[3] < 1.5]
        for burst in self.bursts:
            burst[3] += dt
        self.bursts = [burst for burst in self.bursts if burst[3] < 2.5]
        if self.marker:
            self.marker[2] += dt
            if self.marker[2] > 0.5:
                self.marker = None
        self.sage_time -= dt
        if self.sage_time < -5:
            self.sage_line, self.sage_time = random.choice(SAGE_LINES), 5.0
        chimney = {"market": ("htx", 0.33, 1.02), "dojo": ("forge", 0.25, 0.95)}.get(self.map.id)       # nhà có khói, ống khói nằm ở đâu
        if chimney and (self.map.id == "market" or "lo_ren" in self.session.state.built):
            if not self.puffs or self.puffs[-1][2] > 0.55:
                house = next(prop for prop in self.map.props if prop.action == chimney[0])
                self.puffs.append([house.x + chimney[1] * house.percent + random.uniform(-2, 2), house.y - chimney[2] * house.percent, 0.0])
            for puff in self.puffs:
                puff[0] += 5 * dt
                puff[1] -= 12 * dt
                puff[2] += dt
            self.puffs = [puff for puff in self.puffs if puff[2] < 2.4]
        self._fit_view()
        self._move_camera(dt)

    def _meet(self, dt: float) -> None:
        """Chơi online: báo chỗ mình đứng, đưa người chơi khác tới chỗ máy chủ báo. Ở trận chung thì SharedHunt lo việc này."""
        if self.hunt:
            self.guests = {}
            return
        self.session.stand(self.player.x, self.player.y, self.player.way, self.player.moving)
        rows = {row["tag"]: row for row in self.session.folk()}
        self.guests = {tag: self.guests.get(tag) or Guest(row) for tag, row in rows.items()}
        for tag, guest in self.guests.items():
            guest.follow(rows[tag], dt)

    def heard(self, tag: int, text: str) -> None:
        """Người chơi khác vừa nói: hiện bong bóng nếu họ đang ở trong tầm mắt."""
        actor = self.guests.get(tag) or next((mate for mate in self.hunt.mates if mate.tag == tag), None) if self.hunt else self.guests.get(tag)
        if actor:
            actor.say(text, 5)

    def _fit_view(self) -> None:
        """Đấu Trường: đứng xem thì thấy trọn cả khu, lên sàn thì camera lại gần như thường."""
        game_map = self.map
        if not game_map.stage:
            return
        far = self.wide and not (self.hunt and self.hunt.playing)
        scale = max(maps.SCREEN[axis] / game_map.size[axis] for axis in (0, 1)) if far else maps.FAR
        if scale != game_map.scale:
            game_map.scale, self.fade = scale, max(self.fade, 0.6)
            self._move_camera(1.0, snap=True)

    def _move_camera(self, dt: float, snap=False) -> None:
        for axis, focus in enumerate(self._focus()):
            limit = self.map.size[axis] - self.map.view[axis]
            goal = max(0.0, min(limit, focus - self.map.view[axis] / 2))
            self.camera[axis] = goal if snap else self.camera[axis] + (goal - self.camera[axis]) * min(1, dt * 6)

    def _focus(self) -> tuple[float, float]:
        """Camera nhắm vào đâu: người chơi, hoặc khoảng giữa người chơi và sàn đấu nếu đang đứng xem người ta đánh."""
        x, y, stage = self.player.x, self.player.y - self.map.lift, self.map.stage
        if stage and self.hunt and self.hunt.watching and math.dist(stage.center, (x, y)) < 420:
            (wide, high), (cx, cy) = self.map.view, stage.center
            return max(x - wide / 2 + 70, min(x + wide / 2 - 70, cx)), max(y - high / 2 + 80, min(y + high / 2 - 90, cy))
        return x, y

    def settled_x(self) -> int:
        """Người chơi sẽ nằm ở cột nào của canvas khi camera đã đứng yên."""
        limit = self.map.size[0] - self.map.view[0]
        return round((self.player.x - max(0.0, min(limit, self.player.x - self.map.view[0] / 2))) * self.map.scale)

    def _offset(self) -> tuple[int, int]:
        return round(self.camera[0]), round(self.camera[1])

    def to_canvas(self, x, y) -> tuple[int, int]:
        (ox, oy), scale = self._offset(), self.map.scale
        return round(x * scale) - round(ox * scale), round(y * scale) - round(oy * scale)

    def to_world(self, pos) -> tuple[float, float]:
        (ox, oy), scale = self._offset(), self.map.scale
        return pos[0] / scale + ox, pos[1] / scale + oy

    # -------------------------------------------------- tương tác
    def _prop_at(self, point):
        for prop in sorted(self.map.props, key=lambda p: -p.y):
            if not prop.action:
                continue
            rect = prop.rect(self.assets)
            if rect.collidepoint(point):
                if self._painted(prop):
                    return prop
                picture = prop.picture(self.assets, self._npc_way(prop))
                spot = (int(point[0] - rect.x), int(point[1] - rect.y))
                if spot[0] < picture.get_width() and spot[1] < picture.get_height() \
                        and picture.get_at(spot).a > 40:
                    return prop
        return None

    def _npc_way(self, prop) -> str:
        """NPC quay mặt về phía người chơi khi người chơi lại gần."""
        if prop.drill:
            return "left"
        near = math.hypot(self.player.x - prop.x, self.player.y - prop.y) < 90
        return "right" if near and self.player.x > prop.x else "left"

    def _punching(self, prop) -> bool:
        """NPC đang tập có đang ở nhịp ra đòn không."""
        return self.time % 1.2 < 0.22

    def _plot_at(self, point) -> int | None:
        for index, rect in enumerate(self.map.plots):
            if rect.inflate(4, 6).collidepoint(point):
                return index
        return None

    def click(self, pos) -> None:
        point = self.to_world(pos)
        if self.hunt:
            self.hunt.target = self.hunt.foe_at(point)
            if self.hunt.target:
                self.pending, self.player.path, self.hunt.repath = None, [], 0.0
                return
        # NPC và cửa hàng nhận click trước, dân làng đi ngang không được che mất.
        prop = self._prop_at(point)
        if prop:
            self._approach(prop.stand, prop.action)
            return
        actor = self.person_at(point)
        if actor:
            self.greet(actor)
            return
        for index, trap in enumerate(self.traps()):
            if pygame.Rect(trap["x"] - 24, trap["y"] - 24, 48, 34).collidepoint(point):
                self._approach((trap["x"], trap["y"]), f"trap:{index}")
                return
        pen = self.barn.at(point)
        if pen:
            self._approach(self.barn.front(pen), f"pen:{pen}")
            return
        plot = self._plot_at(point)
        if plot is not None:
            self._go_plot(plot, f"plot:{plot}")
            return
        self.pending = None
        self.player.path = self.map.path((self.player.x, self.player.y), point)
        if self.player.path:
            self.marker = [*self.player.path[-1], 0.0]

    # -------------------------------------------------- người chơi khác và dân làng
    @property
    def people(self) -> list:
        """Những người nói chuyện được lúc này. Đang đánh nhau thì không, kẻo bấm chuột lại mở nhầm hội thoại."""
        hunt = self.hunt
        if not hunt:
            return [*self.folk, *self.guests.values()]
        if hunt.cinema or hunt.crowded or hunt.bout and hunt.playing:
            return []
        mine = {row["tag"] for row in self.session.party()["rows"]} if hunt.wary else ()
        return [mate for mate in hunt.mates if mate.tag not in mine]      # ở khu quái thì người trong tổ theo sát chân, bấm vào họ ở cột tổ đội

    def person_at(self, point):
        return next((actor for actor in sorted(self.people, key=lambda actor: -actor.y)
                     if pygame.Rect(actor.x - 18, actor.y - 66, 36, 68).collidepoint(point)), None)

    @staticmethod
    def _key(actor) -> str:
        return f"person:{actor.tag or actor.name}"

    def _gap(self, actor) -> float:
        return math.hypot(actor.x - self.player.x, actor.y - self.player.y)

    def greet(self, actor) -> None:
        """Đi tới cạnh người này rồi mở hội thoại, y như với NPC."""
        player = self.player
        if self._gap(actor) > (HAIL if self.map.boats else TALK):
            player.path = self.map.path((player.x, player.y), (actor.x + (28 if player.x > actor.x else -28), actor.y + 2))
            if player.path:
                self.partner, self.pending, self.repath = actor, self._key(actor), 0.5
                return
        self.act(self._key(actor))                        # đứng cạnh rồi, hoặc không có đường tới thì gọi với sang

    def _walk_up(self, dt: float) -> None:
        """Đang đi tới chỗ một người: tới gần thì nói chuyện, người ta đi chỗ khác thì đổi đường theo."""
        actor = self.partner
        if actor is None:
            return
        if self.pending != self._key(actor):
            if not any(getattr(window, "actor", None) is actor for window in self.app.stack):
                self.partner = None                       # đổi ý, hoặc nói chuyện xong rồi
            return
        if actor not in self.people:
            self.partner, self.pending, self.player.path = None, None, []
            return
        self.repath -= dt
        if self._gap(actor) <= (HAIL if self.map.boats else TALK):
            self.player.path, self.pending = [], None
            self.act(self._key(actor))
        elif self.repath <= 0:
            self.greet(actor)

    def _talk(self, key: str) -> None:
        actor = next((actor for actor in self.people if self._key(actor) == f"person:{key}"), None)
        if actor is None:
            self.app.toast("Người này vừa đi mất rồi.", bad=True)
            return
        self.partner = actor
        self.player.face(actor.x - self.player.x, 0.01)
        if actor in self.folk:
            actor.face(self.player.x - actor.x, 0.01)
        words = random.choice(self.chatter()) if actor in self.folk else f"Chào {self.session.state.name}! Mình là {actor.name}, cấp {actor.level}."
        self.app.audio.play("click")
        self.app.open(people.PersonWindow(self.app, actor.tag or actor.name, actor.name, actor.look, words, actor))

    def _go_plot(self, index: int, action: str) -> None:
        """Ô đất trong tầm với thì làm luôn, xa thì đi tới."""
        rect = self.map.plots[index]
        if math.hypot(rect.centerx - self.player.x, rect.centery - self.player.y) <= REACH:
            self.act(action)
        else:
            self._approach((rect.centerx, rect.bottom + 3), action)

    # -------------------------------------------------- lợp và đàn cá ở Bến Thuyền
    def traps(self) -> list[dict]:
        return self.session.state.traps if self.map.boats else []

    def school(self) -> int | None:
        """Đàn cá nổi mà xuồng của người chơi đang ở trong."""
        return data.school_at(self.session.now(), self.player.x, self.player.y) if self.map.boats else None

    def trap_spot(self) -> tuple[int, int]:
        """Chỗ cái lợp rơi xuống: cạnh mũi xuồng, không lọt ra ngoài vùng xuồng tới được."""
        left, top, width, height = data.RIVER
        x = self.player.x + (52 if self.player.way == "right" else -52)
        return round(max(left, min(left + width, x))), round(max(top, min(top + height, self.player.y + 8)))

    def drop_trap(self, bait: str) -> None:
        def done(result):
            self.app.toast(result.message, bad=not result.ok, seconds=4)
            self.app.audio.play("cast" if result.ok else "error")
        x, y = self.trap_spot()
        self.session.request({"type": "trap_set", "bait": bait, "x": x, "y": y}, done)

    def _lift_trap(self, index: int) -> None:
        def done(result):
            self.app.toast(result.message, bad=not result.ok, seconds=5)
            self.app.audio.play("harvest" if result.payload.get("items") else "reel" if result.ok else "error")
            for row, (item, amount) in enumerate(result.payload.get("items", {}).items()):
                self.floats.append([f"+{amount} {data.ITEMS[item].name}", spot["x"], spot["y"] - 24.0 - row * 14, 0.0, (170, 240, 150)])

        def lift():
            self.session.request({"type": "trap_lift", "trap": index}, done)
        spot = self.session.state.traps[index]
        left = spot["ready_at"] - self.session.now()
        if left <= 0:
            lift()
        else:
            self.app.open(windows.ConfirmWindow(self.app, f"Lợp này còn {data.fmt_time(left)} nữa mới đầy. Kéo lên bây giờ thì chỉ lấy lại được "
                                                "cái lợp, mất mồi.", lift, "Kéo luôn", "Để đó"))

    def use_tool(self, kind: str) -> None:
        """Một nút của thanh công cụ. Ở Nông Trại thì tìm ô đất đang cần việc đó rồi tới làm."""
        state, now = self.session.state, self.session.now()
        if kind in ("fish", "traps", "boat"):
            self.player.path, self.pending = [], None
            self.act(kind)
        elif kind == "seed":
            self.app.open_action("seeds", "-1")
        elif kind == "dig":
            if len(state.plots) < len(self.map.plots):
                self.app.open_action("buy_plot", "")
            else:
                self.app.toast("Bạn đã mua hết đất rồi.")
        elif kind == "feed" and not state.count("phan_bon"):
            self.app.toast("Chưa có phân bón. Làm thêm ở Nhà HTX nhé!", bad=True)
        else:
            wanted, empty = {"water": ("dry", "Không có cây nào cần tưới."), "feed": ("growing", "Không có cây nào đang lớn để bón."),
                             "harvest": ("ready", "Chưa có cây nào chín.")}[kind]
            spots = [index for index, plot in enumerate(state.plots) if plot.status(now) == wanted]
            if not spots:
                self.app.toast(empty)
                return

            def rank(index):                              # bón cho cây còn lâu chín nhất, việc khác thì ô gần nhất
                rect = self.map.plots[index]
                gap = math.hypot(rect.centerx - self.player.x, rect.centery - self.player.y)
                return (-state.plots[index].remaining(now), gap) if kind == "feed" else (0, gap)
            index = min(spots, key=rank)
            self._go_plot(index, f"{'feed' if kind == 'feed' else 'plot'}:{index}")

    def _approach(self, stand, action: str) -> None:
        if math.hypot(stand[0] - self.player.x, stand[1] - self.player.y) < 26:
            self.player.path, self.pending = [], None
            self.act(action)
            return
        self.pending = action
        self.player.path = self.map.path((self.player.x, self.player.y), stand)

    def nearest(self) -> str:
        """Mã hành động của thứ gần nhất trong tầm với, rỗng nếu không có. Trên sông thì chỗ nào cũng câu cá được."""
        options = [(math.hypot(p.stand[0] - self.player.x, p.stand[1] - self.player.y), p.action)
                   for p in self.map.props if p.action]
        options += [(math.hypot(r.centerx - self.player.x, r.centery - self.player.y), f"plot:{i}")
                    for i, r in enumerate(self.map.plots) if i <= len(self.session.state.plots)]
        options += self.barn.near()
        now = self.session.now()                          # lợp chưa đầy thì đứng cạnh vẫn câu cá được
        options += [(math.hypot(trap["x"] - self.player.x, trap["y"] - self.player.y) * 40 / TRAP_NEAR, f"trap:{i}")
                    for i, trap in enumerate(self.traps()) if trap["ready_at"] <= now]
        distance, action = min(options, default=(math.inf, ""))
        if distance <= 40 or self.map.boats:
            return action if distance <= 40 else "fish"
        if self.hunt and self.hunt.wary:                  # khu còn quái: Enter chỉ để đánh, nói chuyện thì bấm chuột
            return ""
        actor = min(self.people, key=self._gap, default=None)
        return self._key(actor) if actor and self._gap(actor) <= 40 else ""

    def word(self) -> str:
        """Chữ ở giữa đáy màn hình, tùy thứ đang đứng cạnh."""
        if self.hunt and (self.hunt.cinema or self.hunt.word()):
            return self.hunt.word()
        kind, _, value = self.nearest().partition(":")
        if kind == "kiosk":
            kiosks = self.session.state.kiosks
            return "Quản lý" if kiosks[int(value)].rented else "Chuyển sạp" if any(kiosk.rented for kiosk in kiosks) else "Thuê sạp"
        if kind == "pen" and value not in self.session.state.pens:
            return "Dựng chuồng"
        if kind == "fish" and self.school() is not None:
            return "Câu đàn cá"
        if kind in WORKS:
            state = self.session.state
            if WORKS[kind] in state.built:
                return "Rèn vũ khí" if kind == "forge" else "Hái quýt" if kind == "pick" else "Xem giếng"
            if state.project and state.project.id == WORKS[kind]:
                return "Góp sức"
        if kind == "secret" and self.hunt and self.hunt.done and self.hunt.opened == int(value):
            return "Quay về"                              # rương đã mở thì bấm lần nữa để ra khỏi mê cung
        if kind == "train":
            return workout.WORDS[workout.kind(value)]
        return WORDS.get(kind, "Chọn") if kind else "Menu"

    def interact_nearest(self) -> None:
        """Phím E / Space hoặc chữ "Chọn" ở đáy: tương tác với thứ gần nhất."""
        action = self.nearest()
        if action:
            self.player.path, self.pending = [], None
            self.act(action)

    def act(self, action: str) -> None:
        kind, _, value = action.partition(":")
        if kind == "plot":
            self._act_plot(int(value))
        elif kind == "person":
            self._talk(value)
        elif kind == "feed":
            self._command({"type": "fertilize", "plot": int(value)}, self.map.plots[int(value)], "plant", (200, 240, 150), ("bon", int(value)))
        elif kind in WORKS and WORKS[kind] not in self.session.state.built:
            self.app.open_action("works", WORKS[kind])
        elif action == "well":
            self.app.toast(f"Nước giếng trong veo. Mỗi lần tưới, nước chảy tới {data.WELL_PLOTS} ô đất khô gần nhất.")
        elif action == "scarecrow":
            self.app.toast("Bù nhìn đang canh ruộng cho bạn.")
        elif kind == "trap":
            if int(value) < len(self.session.state.traps):
                self._lift_trap(int(value))
        elif action == "climb":
            self.climb()
        elif action == "chest":
            self.open_chest()
        elif kind == "maze":
            self.pass_gate(int(value))
        elif action == "hoard":
            self.open_hoard()
        elif action == "nook":
            self.enter_nook()
        elif action == "leave":
            self.leave_secret()
        elif kind == "secret":
            self.open_secret(int(value))
        elif kind in ("pick", "train"):
            self._touch(kind, action)
        elif kind == "lined":                            # vừa bước vào đúng chỗ tập
            self._train(f"train:{value}")
        elif action == "fish":
            self.player.path, self.player.way = [], "left"
            self.app.open_action(kind, value)
        else:
            for prop in self.map.props:
                if prop.action == action and prop.npc:
                    self.player.face(prop.x - self.player.x, 0.01)
            self.app.open_action(kind, value)

    def _touch(self, kind: str, action: str) -> None:
        """Hái cây quýt hoặc bước tới đồ tập võ."""
        prop = next(entry for entry in self.map.props if entry.action == action)
        if kind == "pick":
            self.player.face(prop.x - self.player.x, 0.01)
            self.shakes[action], self.pose = 0.0, 0.2
            self._command({"type": "pick", "tree": int(action[5:])}, prop.rect(self.assets).move(0, 26), "harvest", (255, 196, 92))
            return
        player = self.player
        if player.workout:                                # đang tập mà bấm nữa thì hết lượt này tập tiếp
            player.workout.again = player.workout.action == action
            return
        spot = workout.place(prop, self.map, self.assets)
        if math.dist(spot, (player.x, player.y)) > 4:
            player.path = self.map.path((player.x, player.y), spot)
            if player.path:
                self.pending = f"lined:{action[6:]}"
                return
        self._train(action)

    def _train(self, action: str) -> None:
        """Tập một lượt (tốn Thể lực, tăng chỉ số). Đang đứng đúng chỗ rồi."""
        prop, player = next(entry for entry in self.map.props if entry.action == action), self.player
        job = player.workout = workout.Workout(prop, workout.side(prop, player.x, self.assets))
        player.way, player.moving = "right" if job.side > 0 else "left", False

        def done(result):
            job.gains = result.payload.get("gains", {})
            if not result.ok:                             # hết Thể lực
                player.workout = None if player.workout is job else player.workout
                if result.message:
                    self.app.toast(result.message, bad=True)
                    self.banter.react("tired", player.name)
        self.session.request({"type": "train", "tool": action[6:]}, done)

    def _exercise(self, dt: float) -> None:
        """Những người đang tập võ: bao rung, chữ bay lên; đi chỗ khác hoặc ra đòn thì thôi tập."""
        for actor in (self.player, *(self.hunt.mates if self.hunt else ())):
            job, mine = actor.workout, actor is self.player
            if not job:
                continue
            if actor.moving or mine and self.hunt and self.hunt.act:
                actor.workout = None
                continue
            if job.update(dt):
                if job.kind != "rack":
                    self.shakes[job.action] = 0.0
                self.app.audio.play("hit")
                self.floats.append([workout.SHOUTS[job.kind], actor.x + job.side * (0 if job.kind == "rack" else workout.REACH), actor.y - 84.0, 0.0, (255, 236, 130)])
                if mine:
                    for row, (key, pct) in enumerate(job.gains.items()):
                        self.floats.append([f"{data.SKILLS[key]} +{pct:.1f}%", actor.x, actor.y - 98 - row * 12, 0.0, (170, 240, 150)])
                    job.gains = {}
            if job.over:
                actor.workout = None
                if mine:
                    self.banter.react(job.kind, actor.name)
                    if job.again:
                        self._train(job.action)

    def _act_plot(self, index: int) -> None:
        state, rect = self.session.state, self.map.plots[index]
        if index >= len(state.plots):
            self.app.open_action("buy_plot", "")
            return
        self.player.face(rect.centerx - self.player.x, rect.centery - self.player.y)
        status = state.plots[index].status(self.session.now())
        if status == "empty":
            if self.seed and state.count(self.seed):
                self.plant(index, self.seed)
            else:
                self.app.open_action("seeds", str(index))
        elif status == "dry":
            self._water(index)
        elif status == "ready":
            self._command({"type": "harvest", "plot": index}, rect, "harvest", (255, 236, 130), ("hai", index, state.plots[index].crop))
        else:
            self.app.open_action("plot", str(index))

    def _water(self, index: int) -> None:
        """Tưới ô này; có Giếng làng thì tưới luôn những ô khô gần nó nhất."""
        state, now, rects, more = self.session.state, self.session.now(), self.map.plots, []
        if "gieng" in state.built:
            here = rects[index].center
            dry = [other for other, plot in enumerate(state.plots) if other != index and plot.status(now) == "dry"]
            more = sorted(dry, key=lambda other: math.dist(here, rects[other].center))[:data.WELL_PLOTS - 1]

        def done(result):
            if not result.ok:
                self.app.toast(result.message, bad=True)
                return
            self.app.audio.play("water")
            for other in result.payload["plots"]:
                self.chore("tuoi", other)
            self.floats.append([result.message, rects[index].centerx, float(rects[index].y - 6), 0.0, (150, 220, 255)])
        self.session.request({"type": "water", "plot": index, "more": more}, done)

    def plant(self, index: int, seed: str) -> None:
        self.seed = seed
        self._command({"type": "plant", "plot": index, "seed": seed}, self.map.plots[index],
                      "plant", (200, 240, 150), ("gieo", index))

    def chore(self, kind: str, index: int, crop: str = "") -> None:
        """Cho dụng cụ cử động trên ô đất này. Chỉ là hình: việc đã xong ở engine rồi."""
        self.chores[index] = [kind, 0.0, crop]

    def _command(self, command, rect, sound, color, chore=()) -> None:
        """`chore`: (việc, ô đất, cây vừa hái) để diễn trên ô; để trống thì chỉ có tiếng và chữ."""
        def done(result):
            if result.ok:
                if chore:
                    self.chore(*chore)
                self.app.audio.play(sound)
                self.floats.append([result.message, rect.centerx, float(rect.y - 6), 0.0, color])
                if result.payload.get("new"):              # cây biến dị hái được lần đầu
                    self.app.toast(f"Cây lạ mới: {data.ITEMS[result.payload['item']].name}! Đã ghi vào Sổ làng (phím L).", seconds=6)
            else:
                self.app.toast(result.message, bad=True)
        self.session.request(command, done)

    def rained(self, plots: list) -> None:
        """Mưa vừa tưới giúp mấy ô khô."""
        if self.map.plots:
            for index in plots:
                rect = self.map.plots[index]
                self.floats.append(["Mưa tưới rồi", rect.centerx, float(rect.y - 6), 0.0, (150, 220, 255)])
        else:
            self.app.toast(f"Trời mưa, {len(plots)} ô đất ở Nông Trại đã được tưới.", seconds=5)

    # -------------------------------------------------- vẽ thế giới (camera gần: vẽ 480x270 rồi phóng 2x; camera xa: vẽ thẳng lên canvas)
    def _layer(self, game_map, clear: bool = False) -> pygame.Surface:
        """Lớp nền, hoặc lớp trong suốt đã xóa sạch, cỡ bằng khung nhìn của khu."""
        if game_map.sharp:                                # vẽ nét thì chỉ có một tấm 1920x1080, vẽ thẳng lên đó
            return self.app.stage
        size = game_map.view
        if size not in self._layers:
            self._layers[size] = pygame.Surface(size).convert(), pygame.Surface(size, pygame.SRCALPHA).convert_alpha()
        layer = self._layers[size][clear]
        if clear:
            layer.fill((0, 0, 0, 0))
        return layer

    def draw_base(self, canvas: pygame.Surface, game_map, ox: int, oy: int) -> pygame.Surface:
        """Vẽ nền và nước. Trả về lớp để vẽ nhân vật, đồ vật lên; vẽ xong thì gọi finish."""
        art, scale, top = self._backdrop(game_map), game_map.scale, game_map.water_top % 32 - 32
        if game_map.sharp:
            canvas.blit(self._floor(game_map, art), (-ox * sharp.K, -oy * sharp.K))
            return canvas
        if art is None and scale == maps.NEAR:
            view = self._layer(game_map)
            view.blit(self.grounds[game_map.id], (-ox, -oy))
            self._draw_water(view, ox, oy, game_map.water_top)
            view.blit(self.banks[game_map.id], (-ox, game_map.water_top - 20 - oy))
            return view
        if art is None:
            key = game_map.id, scale
            if key not in self._plain:
                self._plain[key] = backdrop.fit(backdrop.plain(game_map, self.assets), game_map)
            art, top = self._plain[key], game_map.water_top - 32      # nước chỉ lộ ra từ bờ sông trở xuống
        if art.holes:
            self._draw_water(canvas, ox, oy, top, scale)
        canvas.blit(art.picture, (-round(ox * scale), -round(oy * scale)))
        return self._layer(game_map, clear=True)

    def _backdrop(self, game_map):
        """Tranh nền của khu, đúng cỡ camera lúc này: tranh nạp ở tầm nhìn thường, khán giả nhìn xa hơn thì thu lại."""
        art = self.backdrops[game_map.id]
        if art is None or not game_map.stage or game_map.scale == maps.FAR:
            return art
        key = game_map.id, "art"
        if key not in self._plain:
            self._plain[key] = backdrop.fit(art.picture, game_map, art.full)
        return self._plain[key]

    def _floor(self, game_map, art) -> pygame.Surface:
        """Nền vẽ nét, dựng một lần: tường lùi vào tối, những ngọn đèn hắt sáng."""
        key = game_map.id, sharp.K
        if key not in self._floors:
            picture = pygame.transform.smoothscale(art.picture, game_map.size) if art else self.grounds[game_map.id]
            flames = [(prop.x, prop.y - 46) for prop in game_map.props if prop.image == "props/den_tru"]
            floor = self._floors[key] = sharp.ground(picture, game_map.walk.top - 6, flames)
            still = [(prop.y, 0, prop.picture(self.assets, zoom=sharp.K, image=self._prop_image(prop)), prop.rect(self.assets).topleft, sharp.K)
                     for prop in game_map.props if self._still(prop)]
            self._cast(floor, still, game_map, 0, 0)       # đồ đạc đứng yên thì in luôn bóng vào nền
        return self._floors[key]

    def _still(self, prop) -> bool:
        return prop.layer >= 0 and not prop.npc and not self._painted(prop)

    def finish(self, canvas: pygame.Surface, view: pygame.Surface) -> None:
        """Phóng lớp đã vẽ lên canvas."""
        if view is canvas:
            return
        if view.get_flags() & pygame.SRCALPHA:
            pygame.transform.scale(view, canvas.get_size(), self.cutout_big)
            canvas.blit(self.cutout_big, (0, 0))
        else:
            pygame.transform.scale(view, canvas.get_size(), canvas)

    def paint(self, canvas: pygame.Surface, view: pygame.Surface, rows, game_map, ox: int, oy: int, blank: bool = False) -> pygame.Surface:
        """Vẽ các hình (ảnh, góc trên trái, zoom) từ xa tới gần. Trả về lớp để vẽ tiếp phần phía trên; vẽ xong thì gọi finish.

        Gặp hình có zoom khác 1 thì phóng phần đã vẽ lên canvas (blank: chưa vẽ gì nên khỏi phóng), từ đó vẽ thẳng lên canvas
        để hình giữ đủ nét.
        """
        if game_map.sharp:
            for picture, (x, y), zoom in rows:
                view.blit(picture if zoom == sharp.K else sharp.stamp(picture), (round(x * sharp.K) - ox * sharp.K, round(y * sharp.K) - oy * sharp.K))
            return view
        layer, screen, scale = view, canvas.get_rect(), game_map.scale
        left, top = round(ox * scale), round(oy * scale)          # tính từ gốc bản đồ để đồ vật không rung khi camera trôi
        for picture, (x, y), zoom in rows:
            if zoom != 1 and layer is view:
                if not blank:
                    self.finish(canvas, view)
                layer = canvas
            if layer is view:
                view.blit(picture, (round(x) - ox, round(y) - oy))
                continue
            grow = scale / zoom
            place = pygame.Rect(round(round(x) * scale) - left, round(round(y) * scale) - top,
                                round(picture.get_width() * grow), round(picture.get_height() * grow))
            if place.colliderect(screen):
                canvas.blit(picture if grow == 1 else pygame.transform.scale(picture, place.size), place)
        return view if layer is view else self._layer(game_map, clear=True)

    def _cast(self, view, queue, game_map, ox: int, oy: int) -> None:
        """Bóng đổ trên sàn của mọi thứ đang đứng, chỉ khi vẽ nét."""
        view.set_clip((0, (game_map.walk.top - 6 - oy) * sharp.K, *view.get_size()))      # bóng không leo lên tường
        for y, _order, picture, (x, top), zoom in queue:
            if zoom == sharp.K and picture.get_alpha() in (None, 255) and y > top + 4:
                shade, up = sharp.shadow(picture, (y - top) * sharp.K)
                view.blit(shade, (round((x - ox) * sharp.K) - 16, round((y - oy) * sharp.K) - up - 2))
        view.set_clip(None)

    def _pet_skin(self, actor) -> str:
        """Hình thú cưng của người này; chỉ người chơi mới có con đã tiến hóa."""
        pet = actor.look.get("pet", "")
        return self.session.state.pet_skin(pet) if pet and actor is self.player else pet

    def _queue_fallen_pet(self, view, queue: list, actor, pet: str, ox: int, oy: int, zoom: float) -> None:
        """Thú cưng vừa bị gục: lăn ngửa ra rồi mờ dần."""
        fade = min(1.0, (1.8 - actor.pet_down) / 0.6)
        if fade <= 0:
            return
        self.draw_shadow(view, actor.pet_x - ox, actor.pet_y - oy, 16)
        picture = maps.resize(self.assets.pet(pet, actor.pet_way, 0), 100, zoom)
        picture = pygame.transform.rotate(picture, 180 * min(1.0, actor.pet_down / 0.25))
        picture.set_alpha(int(255 * fade))
        queue.append((actor.pet_y, 499, picture, (actor.pet_x - picture.get_width() / zoom / 2, actor.pet_y + 3 - picture.get_height() / zoom), zoom))

    def draw(self, canvas: pygame.Surface, ui) -> None:
        game_map, assets = self.map, self.assets
        ox, oy = self._offset()
        art = self.backdrops[game_map.id]
        if game_map.sharp:
            canvas = self.app.stage
        pen = sharp.pen(canvas)
        view = self.draw_base(canvas, game_map, ox, oy)

        near = "" if self.app.stack else self.nearest()
        queue = []                              # (y chân, thứ tự, ảnh, góc trên trái, zoom)
        flat = [self._flat(prop) for prop in game_map.props if prop.layer < 0 and not self._painted(prop)]
        view = self.paint(canvas, view, flat + self._plots(queue) + self.barn.rows(view, queue, ox, oy), game_map, ox, oy, blank=game_map.scale != maps.NEAR)
        if game_map.boats:
            self._draw_schools(view, ox, oy)
            now, zoom = self.session.now(), game_map.zoom(100)
            picture = maps.resize(assets.image("props/lop_tha"), 100, zoom)
            for trap in self.traps():
                hop = math.sin(self.time * (5 if trap["ready_at"] <= now else 1.6) + trap["x"])
                queue.append((trap["y"], 450, picture, (trap["x"] - 20, trap["y"] - 22 + round(hop)), zoom))
        screen = pygame.Rect(ox - 8, oy - 8, game_map.view[0] + 16, game_map.view[1] + 16)
        for order, prop in enumerate(game_map.props):
            if prop.layer < 0 or self._painted(prop) or not prop.npc and not screen.colliderect(prop.rect(assets)):
                continue
            zoom = game_map.zoom(prop.percent)
            if prop.npc:
                blink = (self.time + prop.x * 0.37) % 3.6 < 0.13
                picture, (x, y) = prop.picture(assets, self._npc_way(prop), blink, int(self.time * 8), zoom=zoom), prop.rect(assets).topleft
            else:
                picture = prop.picture(assets, zoom=zoom, image=self._prop_image(prop))
                if game_map.sharp:
                    picture = sharp.dim(picture, prop.y)
                x, y = prop.rect(assets).topleft
                if self.hunt.hidden_by(prop) if self.hunt else self._covers(prop):
                    picture = picture.copy()              # nhà, cây mờ đi khi có người hoặc quái phía sau
                    picture.set_alpha(110)
            if prop.drill and self._punching(prop):
                picture = prop.picture(assets, "left", blink, step=1, zoom=zoom)
            if prop.action in self.shakes:
                age = self.shakes[prop.action]
                x += round(2.4 * math.sin(age * 40) * (1 - age / SHAKE))
            if prop.action and prop.action == near and (prop.npc or prop.action.startswith(("kiosk:", "shop"))):
                self.draw_diamond(view, prop.x - ox, prop.y - oy, 24 if prop.npc else prop.rect(assets).w // 2 + 4)
            if prop.sway:
                y += round(math.sin(self.time * 1.4 + prop.x))
            if prop.npc:
                y += round(0.5 + 0.5 * math.sin(self.time * 2.2 + prop.x))
                self.draw_shadow(view, prop.x - ox, prop.y - oy, round(26 * prop.percent / 100))
            queue.append((prop.y, order, picture, (x, y), zoom))
        gloom = self.hunt.gloom if self.hunt else 0.0
        if self.hunt:
            if not gloom:
                self.hunt.draw_ground(view, ox, oy)
            self.hunt.queue(view, queue, ox, oy)
        self.barn.draw(view, queue, ox, oy)
        zoom = game_map.zoom(100)
        mates = self.hunt.mates if self.hunt else ()
        for actor in (*self.folk, *self.guests.values(), *mates, self.player):
            tool = "" if actor is not self.player else self.session.stats.rod.id if self.angler else ""
            look = {**actor.look, "weapon": tool} if tool else actor.look
            if game_map.boats:
                queue += self._afloat(actor, look, zoom)
                continue
            if near and actor is not self.player and near == self._key(actor):
                self.draw_diamond(view, actor.x - ox, actor.y - oy, 24)
            self.draw_shadow(view, actor.x - ox, actor.y - oy)
            swing = (self.pose if actor is self.player else actor.swing) > 0
            step = 1 if swing and not actor.moving else actor.step()     # vung tay khi đánh
            figures = self.hunt.figures(zoom) if self.hunt and actor is self.player else self.hunt.pose(actor, zoom) if actor in mates else None
            hurt = bool(self.hunt) and self.hunt.safe > 0 and not self.hunt.act if actor is self.player else actor.safe
            if hurt and int(self.time * 16) % 2:
                pass                                      # nhấp nháy khi vừa trúng đòn
            elif figures:                                   # đang ra đòn: vẽ theo tư thế
                queue += figures
            elif actor.workout:
                picture = workout.turned(assets, look, actor.workout.pose, actor.workout.side)
                queue.append((actor.y, 500, maps.resize(picture, 100, zoom), (actor.x - workout.SIZE[0] // 2, actor.y + workout.FOOT - workout.SIZE[1]), zoom))
            else:
                picture = assets.avatar(look, actor.way, step, actor.blink_at < 0, int(self.time * 8))
                queue.append((actor.y, 500, maps.resize(picture, 100, zoom),
                              (actor.x - picture.get_width() // 2, actor.y + avatar.foot(picture) - picture.get_height()), zoom))
            pet = self._pet_skin(actor)
            if pet and actor.pet_down is not None:
                self._queue_fallen_pet(view, queue, actor, pet, ox, oy, zoom)
            elif pet:
                frame = int(actor.pet_step * 7) % 2 if actor.pet_moving else 0
                self.draw_shadow(view, actor.pet_x - ox, actor.pet_y - oy, 16)
                picture = assets.pet(pet, actor.pet_way, frame)
                queue.append((actor.pet_y, 499, maps.resize(picture, 100, zoom),
                              (actor.pet_x - picture.get_width() / 2, actor.pet_y + 1 - picture.get_height() - actor.pet_hop), zoom))
        for x, y, age, _drift in self.dust:
            if game_map.boats:                            # gợn nước loang sau xuồng
                size = 6 + age * 40
                pygame.draw.ellipse(view, (206, 238, 252), (x - ox - size, y - oy + 6 - size / 4, size * 2, size / 2), 1)
                continue
            radius = 2.6 - age * 4
            pen.circle(view, (246, 232, 190), (round(x - ox), round(y - oy)), max(1, round(radius)))
        if self.marker:
            size = 5 + self.marker[2] * 14
            pen.ellipse(view, WHITE, (self.marker[0] - ox - size, self.marker[1] - oy - size / 2,
                                              size * 2, size), 1)
        self._draw_bursts(view, ox, oy, under=True)
        queue.sort(key=lambda entry: entry[:2])
        backs, fronts = (), ()
        if game_map.sharp:
            still = {order for order, prop in enumerate(game_map.props) if self._still(prop)}      # bóng đã in vào nền
            backs, fronts = [entry for entry in queue if entry[1] < 390 and entry[1] not in still], [entry for entry in queue if entry[1] >= 390]
        self._cast(view, backs, game_map, ox, oy)
        if not gloom:
            self._cast(view, fronts, game_map, ox, oy)
        if gloom:                                         # có người tung tuyệt kỹ: cảnh vật tối đi, chỉ còn nhân vật và quái sáng rõ
            view = self.paint(canvas, view, [entry[2:] for entry in queue if entry[1] < 390], game_map, ox, oy)
            self.finish(canvas, view)
            if game_map.sharp:
                sharp.veil(canvas, gloom)
            else:
                veil = pygame.Surface(canvas.get_size())
                veil.fill((18, 12, 40))
                veil.set_alpha(int(255 * gloom))
                canvas.blit(veil, (0, 0))
            view, queue = self._layer(game_map, clear=True), [entry for entry in queue if entry[1] >= 390]
            self.hunt.draw_ground(view, ox, oy)
            self._cast(view, fronts, game_map, ox, oy)
        view = self.paint(canvas, view, [entry[2:] for entry in queue], game_map, ox, oy)
        if self.angler:
            self._draw_fishing(view, ox, oy)
        if self.hunt:
            self.hunt.draw_air(view, ox, oy)
        self._draw_bursts(view, ox, oy)
        for x, y, age in () if art and art.full else self.puffs:
            radius = 3 + age * 2.4
            tone = (236, 236, 242) if age < 1.6 else (214, 224, 226)
            pen.circle(view, tone, (round(x - ox), round(y - oy)), round(radius))
        self.finish(canvas, view)
        self.weather.draw(canvas)
        if self.hunt and self.hunt.secret and data.SECRETS[self.hunt.secret["kind"]].dark:
            self._draw_dark(canvas)
        if self.hunt:
            self.hunt.draw_top(canvas, ui)
        if not (self.hunt and self.hunt.frozen):
            self._draw_labels(ui)
        if self.fade > 0 and game_map.sharp:
            sharp.veil(canvas, min(1.0, self.fade), (0, 0, 0))
        elif self.fade > 0:
            veil = pygame.Surface(canvas.get_size())
            veil.set_alpha(int(255 * self.fade))
            canvas.blit(veil, (0, 0))

    def _draw_bursts(self, view, ox: int, oy: int, under: bool = False) -> None:
        """Các hiệu ứng PixelFX đang chạy; under: chỉ những cái nằm dưới chân nhân vật."""
        brush = Brush(view, ox, oy) if self.bursts else None
        for name, x, y, age, way, follow in self.bursts:
            if (name in pixelfx.UNDER) == under:
                pixelfx.draw(brush, self.assets, name, follow.x if follow else x, follow.y if follow else y, age, way)

    def _draw_dark(self, canvas) -> None:
        """Màn đêm che cả màn hình, khoét những quầng sáng của Hunt.lights."""
        veil = pygame.Surface(canvas.get_size(), pygame.SRCALPHA)
        veil.fill((8, 6, 20, 246))
        for x, y, size in self.hunt.lights():
            size = round(size * self.map.scale)
            hole = self._halos.get(size)
            if hole is None:                              # quầng sáng: giữa trong veo, mờ dần ra mép
                hole = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
                for ring in range(size, 0, -2):
                    pygame.draw.circle(hole, (0, 0, 0, round(246 * min(1, 1.7 * (1 - ring / size)))), (size, size), ring)
                self._halos[size] = hole
            cx, cy = self.to_canvas(x, y)
            veil.blit(hole, (cx - size, cy - size), special_flags=pygame.BLEND_RGBA_SUB)
        canvas.blit(veil, (0, 0))

    def _afloat(self, actor, look: dict, zoom: float) -> list:
        """Người ngồi xuồng: nửa sau xuồng, thú cưng, người, nửa trước xuồng rồi mái chèo, tất cả cùng dập dềnh."""
        assets, right = self.assets, actor.way == "right"
        boat = self.session.state.boat if actor is self.player else next(iter(data.BOATS))
        name, foot = wharf.HULLS[boat]
        if (boat, actor.way) not in self._hulls:
            pictures = [assets.image(f"{name}_sau"), assets.image(f"{name}_truoc"),
                        *(assets.cell("props/mai_cheo", step, 0, 4, 1).copy() for step in range(4))]
            self._hulls[boat, actor.way] = tuple(pygame.transform.flip(picture, True, False) if right else picture for picture in pictures)
        back, front, *oars = self._hulls[boat, actor.way]
        busy = actor is self.player and self.angler
        top = actor.y + (0 if busy else round(math.sin(self.time * 1.8 + len(actor.name) + actor.x / 90)))
        width, side = back.get_width(), 1 if right else -1
        hull = (actor.x + side * (width / 2 - foot[0]) - width / 2, top - foot[1])
        person = assets.avatar(look, actor.way, 0, actor.blink_at < 0, int(self.time * 8))
        rows = [(495, back, hull), (500, person, (actor.x - person.get_width() // 2, top + avatar.foot(person) - person.get_height())),
                (501, front, hull)]
        pet = self._pet_skin(actor)
        if pet:                                           # thú cưng ngồi ở đuôi xuồng
            picture = assets.pet(pet, actor.way, 0)
            rows.append((499, picture, (actor.x - side * 24 - picture.get_width() / 2, top - 1 - picture.get_height())))
        if not busy and boat != "vo_lai":                 # vỏ lãi chạy máy, khỏi chèo
            oar = oars[int(actor.walked / 14) % 4 if actor.moving else 0]
            rows.append((502, oar, (actor.x - (oar.get_width() - wharf.GRIP[0] if right else wharf.GRIP[0]), top - wharf.GRIP[1])))
        return [(actor.y, order, maps.resize(picture, 100, zoom), spot, zoom) for order, picture, spot in rows]

    def _draw_schools(self, view, ox, oy) -> None:
        """Đàn cá nổi: bóng cá bơi vòng, bọt sủi và vòng nước loang; mờ dần khi sắp bơi đi."""
        for index, (x, y, age, left) in enumerate(data.schools(self.session.now())):
            strength = min(1.0, age / 3, left / 6)
            x, y = x - ox, y - oy
            if strength <= 0 or not -90 < x < view.get_width() + 90:
                continue
            layer = pygame.Surface((132, 104), pygame.SRCALPHA)
            for shift in (0.0, 0.5):
                grow = (self.time * 0.35 + shift + index * 0.3) % 1
                size = pygame.Rect(0, 0, 40 + 84 * grow, 28 + 62 * grow)
                size.center = (66, 52)
                pygame.draw.ellipse(layer, (224, 246, 255, round(150 * (1 - grow))), size, 2)
            for fish in range(6):                         # sáu cái bóng cá đuổi nhau
                turn = self.time * (0.7 + fish % 3 * 0.12) + fish * 1.05
                fx, fy = 66 + math.cos(turn) * (24 + fish * 4), 54 + math.sin(turn) * (13 + fish * 2)
                way = 1 if math.sin(turn) < 0 else -1
                pygame.draw.ellipse(layer, (18, 62, 96, 150), (fx - 7, fy - 3, 14, 6))
                pygame.draw.polygon(layer, (18, 62, 96, 150), ((fx - way * 6, fy), (fx - way * 11, fy - 4), (fx - way * 11, fy + 4)))
            for bubble in range(9):
                rise = (self.time * 0.9 + bubble * 0.37) % 1
                bx, by = 66 + math.sin(bubble * 2.4) * 36, 60 + math.cos(bubble * 1.7) * 18 - rise * 18
                pygame.draw.circle(layer, (240, 252, 255, round(230 * (1 - rise))), (round(bx), round(by)), 2 + bubble % 3, 1 + (bubble % 3 == 0))
            layer.set_alpha(round(255 * strength))
            view.blit(layer, (round(x) - 66, round(y) - 52))

    def _covers(self, prop) -> bool:
        """Nhà, cây lớn đang che khuất người chơi."""
        rect = prop.rect(self.assets)
        return rect.h >= 90 and prop.y > self.player.y and rect.inflate(-16, 0).collidepoint(self.player.x, self.player.y - 30)

    def _flat(self, prop) -> tuple:
        """Vật nằm dưới mọi thứ khác (cầu, thuyền, sen, tạ): (ảnh, góc trên trái, zoom)."""
        zoom, (x, y) = self.map.zoom(prop.percent), prop.rect(self.assets).topleft
        return prop.picture(self.assets, zoom=zoom), (x, y + (round(math.sin(self.time * 1.4 + prop.x)) if prop.sway else 0)), zoom

    def _draw_fishing(self, view, ox, oy) -> None:
        """Dây câu, phao, gợn sóng và con cá vừa kéo lên."""
        phase, age = self.angler.phase, self.angler.age()
        tip = (self.player.x - avatar.W / 2 + avatar.ROD_TIP[0] - ox,
               self.player.y + avatar.ROD_TIP[1] + 3 - avatar.H - oy)
        goal = (self.player.x + BOBBER[0] - ox, self.player.y + BOBBER[1] - oy)
        if phase == "idle":
            pygame.draw.line(view, WHITE, tip, (tip[0], tip[1] + 14))
            if self.angler.caught and age < 2.2:
                fish = self.assets.small(self.angler.caught)
                view.blit(fish, (round(self.player.x) - fish.get_width() // 2 - ox, round(self.player.y - 98 - 6 * min(1, age * 4)) - oy))
            return
        fly = min(1.0, age / 0.35) if phase == "wait" else 1.0
        x, y = tip[0] + (goal[0] - tip[0]) * fly, tip[1] + (goal[1] - tip[1]) * fly - 26 * math.sin(math.pi * fly)
        if phase == "fight":
            x += 3 * math.sin(self.time * 17)
            y += 2 + 2 * math.sin(self.time * 23)
        elif fly == 1:
            y += round(math.sin(self.time * 2.6))
        if fly == 1:
            for shift in (0.0, 0.5):
                grow = (self.time * (1.8 if phase == "fight" else 0.6) + shift) % 1
                size = 4 + grow * (13 if phase == "fight" else 8)
                pygame.draw.ellipse(view, (214, 240, 255), (goal[0] - size, goal[1] + 2 - size / 3, size * 2, size * 2 / 3), 1)
        slack = 0 if phase == "fight" else 5            # cá kéo thì dây căng
        middle = ((tip[0] + x) / 2 - slack, (tip[1] + y) / 2 + slack)
        pygame.draw.lines(view, WHITE, False, (tip, middle, (x, y - 3)))
        pygame.draw.circle(view, INK, (round(x), round(y)), 4)
        pygame.draw.circle(view, WHITE, (round(x), round(y)), 3)
        pygame.draw.rect(view, (226, 52, 46), (round(x) - 2, round(y) - 3, 5, 3))
        if phase == "fight" and age < 1.0:
            mark = self.assets.image("ui/quest_mark")
            view.blit(mark, (round(self.player.x) - 6 - ox, round(self.player.y) - 96 - oy))

    def _draw_water(self, target, ox, oy, top, zoom: float = 1) -> None:
        water = maps.resize(self.assets.cell("tiles/water", int(self.time * 1.6) % 2, 0, 2, 1), 100, zoom)
        (width, height), step = target.get_size(), water.get_width()
        for x in range(-round(ox * zoom) % step - step, width, step):
            for y in range(round(top * zoom) - round(oy * zoom), height, step):
                target.blit(water, (x, y))

    def _painted(self, prop) -> bool:
        """Vật thể đã có sẵn trong tranh trọn vẹn nên không vẽ lại, nhưng vẫn bấm được."""
        art = self.backdrops[self.map.id]
        return bool(art and art.full and not prop.npc)

    @staticmethod
    def draw_diamond(view, x, y, half: int) -> None:
        """Ô thoi dưới chân thứ đang chọn được."""
        x, y, rise = round(x), round(y), round(half * 0.45)
        spots = ((x - half, y), (x, y - rise), (x + half, y), (x, y + rise))
        pen = sharp.pen(view)
        pen.polygon(view, (246, 228, 160), spots)
        pen.polygon(view, (94, 74, 44), spots, 1)

    _SHADOWS: dict[tuple[int, int, int], pygame.Surface] = {}

    @staticmethod
    def draw_shadow(view, x, y, width=26, dark=80) -> None:
        k = sharp.grain(view)
        key = (width, k, dark)
        layer = Scene._SHADOWS.get(key)
        if layer is None:
            layer = pygame.Surface((width * k, 8 * k), pygame.SRCALPHA)
            pygame.draw.ellipse(layer, (60, 40, 20, dark) if dark == 80 else (12, 8, 30, dark), layer.get_rect())
            Scene._SHADOWS[key] = layer
        view.blit(layer, ((round(x) - width // 2, round(y) - 4) if k == 1 else (round((x - width / 2) * k), round((y - 4) * k))))

    def _prop_image(self, prop) -> str:
        if prop.action.startswith("kiosk:") and self.session.state.kiosks[int(prop.action[6:])].rented:
            return "buildings/stall_open"
        if prop.action == "climb" and self.hunt and self.hunt.cleared:
            return "props/cong_mo"
        if prop.action == "chest" and self.hunt and self.hunt.cleared and not self.session.state.tower_prize:
            return "props/ruong_mo"
        if prop.action.startswith("maze:") and not (self.hunt and self.hunt.cleared):
            return "props/cong_xanh_tat"
        if prop.action.startswith("secret:") and self.hunt and self.hunt.opened == int(prop.action[7:]):
            return "props/ruong_kho_mo"
        if prop.action == "hoard" and not self.session.state.maze_prize:
            return "props/ruong_kho_mo"
        if prop.image == "props/tangerine" and self.session.stats.tree_wait(int(prop.action[5:])):
            return "props/tangerine_picked"
        return prop.image

    def _plots(self, queue) -> list:
        """Các ô đất, nằm dưới mọi thứ khác; cây trồng thì xếp vào queue."""
        now, state, zoom, rows = self.session.now(), self.session.state, self.map.zoom(100), []
        for index, rect in enumerate(self.map.plots):
            if index >= len(state.plots):
                rows.append((maps.resize(self.assets.image("tiles/plot_locked"), 100, zoom), rect.topleft, zoom))
                if index == len(state.plots):             # bảng "Mua" cắm trên ô kế tiếp
                    board = self.assets.image("props/bang_mua")
                    queue.append((rect.bottom - 4, 100 + index, maps.resize(board, 100, zoom),
                                  board.get_rect(midbottom=(rect.centerx, rect.bottom - 3)).topleft, zoom))
                continue
            plot, (kind, age, picked) = state.plots[index], self.chores.get(index, ("", 0.0, ""))
            early = age < CHORE_SECONDS / 2                # nửa đầu: đất chưa kịp thấm, cây chưa rời khỏi ô
            wet = kind == "hai" if early and kind in ("tuoi", "hai") else bool(plot.watered_at)
            soil = "tiles/plot_wet" if wet else "tiles/plot_dry"
            rows.append((maps.resize(self.assets.image(soil), 100, zoom), rect.topleft, zoom))
            crop = plot.crop or (picked if early else "")
            if crop:
                progress = plot.progress(now)
                stage = 3 if not plot.crop or plot.status(now) == "ready" else (0 if progress < 0.2 else 1 if progress < 0.55 else 2)
                sky = self.session.stats.mutation(plot) if stage == 3 and plot.crop else ""
                picture = self.assets.cell(f"crops/{crop}_{sky}" if sky else f"crops/{crop}", stage, 0, 4, 1)
                queue.append((rect.bottom - 5, 100 + index, maps.resize(picture, 100, zoom), (rect.centerx - 20, rect.bottom - 46), zoom))
            if kind:
                cells = next(cells for until, cells in CHORES[kind] if age < until)
                for layer, (cell, dx, dy) in enumerate(cells):
                    picture = self.assets.cell(f"ui/viec_{kind}", cell, 0, 3 if kind == "gieo" else 2, 1)
                    queue.append((rect.bottom + 24, 200 + index * 2 + layer, maps.resize(picture, 100, zoom), (rect.x + dx, rect.y + dy), zoom))
        return rows

    # -------------------------------------------------- nhãn và chữ (vẽ ở độ phân giải canvas)
    def _draw_labels(self, ui) -> None:
        state = self.session.state
        for prop in self.map.props:
            label = prop.label
            if prop.action == "wharf" and math.hypot(self.player.x - prop.stand[0], self.player.y - prop.stand[1]) > 34:
                x, y = self.to_canvas(prop.x, prop.y - 40 * prop.percent / 100)
                icon = self.assets.icon("ca_chep")
                ui.canvas.blit(icon, (x - 24, y - 44 + round(3 * math.sin(self.time * 3))))
                ui.text("Bến Thuyền", (x, y + 14), 16, WHITE, INK, "center")
            if prop.action.startswith("kiosk:"):
                rented = state.kiosks[int(prop.action[6:])].rented
                label = state.name if rented else "Cho thuê"
            if prop.image == "props/tangerine" and math.hypot(self.player.x - prop.stand[0], self.player.y - prop.stand[1]) < 40:
                wait = self.session.stats.tree_wait(int(prop.action[5:]))
                if wait:
                    ui.text(f"Còn {data.fmt_time(wait)}", (self.to_canvas(prop.x, 0)[0], max(20, self.to_canvas(0, prop.top(self.assets) - 6)[1])), 15, WHITE, INK, "center")
            if not label:
                continue
            x, y = self.to_canvas(prop.x, prop.top(self.assets))
            if prop.npc:
                ui.text(label, (x, y - 8), 18, WHITE, INK, "center")
                if prop.action == "npc:nam_no" and self._quest_waiting() or prop.npc == "ba_ho" and self.session.stats.boar_ready or self._works_waiting(prop.npc):
                    mark = self.assets.scaled("ui/quest_mark")
                    ui.canvas.blit(mark, (x - 12, y - 62 + round(3 * math.sin(self.time * 5))))
                if prop.action == "npc:to_su" and self.sage_time > 0:
                    self._bubble(ui, self.sage_line, x, y - 22)
            else:                                         # mái nhà khuất mép trên thì biển tên vẫn nằm trong màn hình
                foot = self.to_canvas(prop.x, prop.y)[1]
                self._signboard(ui, label, x, min(max(y + 6, 20), foot))
        if self.banter.said and self.map.id == "dojo":
            who, words = self.banter.said
            npc = next(prop for prop in self.map.props if prop.npc == who)
            x, y = self.to_canvas(npc.x, npc.top(self.assets))
            self._bubble(ui, words, x, y - (22 if npc.label else 6))
        if self.map.plots:
            self._draw_plot_labels(ui)
        self.barn.draw_labels(ui)
        if self.map.boats:
            self._draw_river_labels(ui)
        actors = (*self.folk, *self.guests.values(), *(self.hunt.mates if self.hunt else ()), self.player)
        rows = self.session.party()["rows"]
        ours = {row["tag"] or row["name"] for row in rows if not row["me"]}
        for actor in actors:
            x, y = self._above(actor)
            if state.settings["show_names"] or actor is self.player:
                color = RIVAL_RED if actor.pk else (255, 240, 150) if actor is self.player else people.MATE_GREEN if (actor.tag or actor.name) in ours else WHITE
                ui.text(actor.name, (x, y - 4), 17, color, INK, "center")
        for actor in actors:
            if actor.bubble_time > 0:
                x, y = self._above(actor)
                self._bubble(ui, actor.bubble, x, y - 18)
            if actor.mood_time > 0:
                x, y = self._above(actor)
                picture = self.assets.scaled(f"ui/emote_{actor.mood}")
                hop = round(5 * abs(math.sin(self.time * 5)))
                ui.canvas.blit(picture, picture.get_rect(midbottom=(x, y - 16 - hop)))
        if self.hunt:
            self.hunt.draw_labels(ui)
        for text, x, y, age, color in self.floats:
            cx, cy = self.to_canvas(x, y)
            ui.text(text, (cx, cy), 17, color, INK, "center")

    def _above(self, actor) -> tuple:
        """Chỗ đặt tên trên đầu; mũ vẽ trên khung lớn thì tên nhích lên cho khỏi đè."""
        return self.to_canvas(actor.x, actor.y - 71 - self.assets.rise(actor.look))

    def _quest_waiting(self) -> bool:
        return any(not entry["claimed"] and entry["progress"] >= data.QUESTS[key].count
                   for key, entry in self.session.state.quests.items())

    def _works_waiting(self, npc: str) -> bool:
        """Người này đang nhờ dựng lại công trình: chưa góp gì, hoặc trong túi đã có đủ những thứ còn thiếu."""
        state = self.session.state
        project = state.project
        if not npc or project is None or project.npc != npc or state.level < project.level:
            return False
        return not state.given or all((state.thoc if key == "thoc" else state.count(key)) >= need - state.given.get(key, 0)
                                      for key, need in project.wants.items())

    def _draw_river_labels(self, ui) -> None:
        """Chữ trên đàn cá nổi, giờ còn lại của lợp và con cua nhún nhảy khi lợp đã đầy."""
        now, point = self.session.now(), self.to_world(ui.mouse) if ui.enabled else (-99, -99)
        here = self.school()
        for index, (x, y, age, left) in enumerate(data.schools(now)):
            if age > 1.5 and left > 3:
                cx, cy = self.to_canvas(x, y + 34)
                words = f"Đàn cá, còn {data.fmt_time(left)}" if index == here else "Đàn cá nổi"
                ui.text(words, (cx, cy), 15, (255, 240, 150) if index == here else WHITE, INK, "center")
        for trap in self.traps():
            x, y = self.to_canvas(trap["x"], trap["y"])
            left = trap["ready_at"] - now
            if left <= 0:
                ui.canvas.blit(self.assets.icon("cua_dong"), (x - 24, y - 84 + round(4 * math.sin(self.time * 4 + trap["x"]))))
            elif math.hypot(point[0] - trap["x"], point[1] - trap["y"]) < 26 or \
                    math.hypot(self.player.x - trap["x"], self.player.y - trap["y"]) < TRAP_NEAR:
                ui.text(f"Lợp: {data.fmt_time(left)}", (x, y + 10), 14, WHITE, INK, "center")

    def _draw_plot_labels(self, ui) -> None:
        state, now = self.session.state, self.session.now()
        point = self.to_world(ui.mouse) if ui.enabled else (-1, -1)
        hovered = self._plot_at(point)
        for index, rect in enumerate(self.map.plots):
            x, y = self.to_canvas(rect.centerx, rect.centery)
            if index >= len(state.plots):
                if index == len(state.plots):
                    ui.text("Mua", (x, y - 13), 14, WHITE, INK, "center")
                    ui.text(data.fmt_money(data.plot_price(index)), (x, y + 15), 14, (255, 226, 110), INK, "center")
                continue
            if index in self.chores:                      # đang làm dở thì cất giọt nước, vạch lớn
                continue
            plot = state.plots[index]
            status = plot.status(now)
            bounce = round(3 * math.sin(self.time * 4 + index))
            if status == "dry":
                icon = self.assets.scaled("ui/droplet")
                ui.canvas.blit(icon, (x - 16, y - 44 + bounce))
            elif status == "ready":
                for spark in range(3 * bool(self.session.stats.mutation(plot))):      # cây biến dị lấp lánh; cây chín thì chính cây trên ô đã khác hình
                    turn = self.time * 2.4 + spark * 2.1 + index
                    size, sx, sy = 2 + 3 * abs(math.sin(turn * 1.3)), x + 26 * math.cos(turn), y - 26 + 22 * math.sin(turn)
                    pygame.draw.polygon(ui.canvas, (255, 252, 214), ((sx, sy - size * 1.6), (sx + size * 0.5, sy), (sx, sy + size * 1.6), (sx - size * 0.5, sy)))
                    pygame.draw.polygon(ui.canvas, (255, 252, 214), ((sx - size * 1.6, sy), (sx, sy + size * 0.5), (sx + size * 1.6, sy), (sx, sy - size * 0.5)))
            elif status == "growing":
                ui.bar((x - 22, y + 15, 44, 5), plot.progress(now), (120, 214, 84))
                if index == hovered:
                    ui.text(f"{data.CROPS[plot.crop].name}: {data.fmt_time(plot.remaining(now))}",
                            (x, y + 6), 15, WHITE, INK, "center")
                    sky = self.session.stats.sky_at(plot.ready_at)
                    if sky:                                # chín trong tầm dự báo thì nói luôn lúc đó trời gì
                        ui.text(f"chín lúc {sky.name.lower()}", (x, y - 12), 14, (255, 236, 130) if sky.word else WHITE, INK, "center")

    @staticmethod
    def _signboard(ui, text: str, x: int, y: int) -> None:
        """Bảng tên trắng chữ xanh như ảnh mẫu."""
        lines = ui.fonts.wrap(text, 18, 116)
        height = 22 * len(lines) + 8
        width = max(ui.fonts.font(18).size(row)[0] for row in lines) + 22
        rect = pygame.Rect(0, 0, width, height)
        rect.midbottom = (x, y + 14)
        for corner in (CORNER, (826, 0, 134, 62)):   # nhường hai góc trên cho tên, thanh máu và tiền
            if rect.colliderect(corner):
                rect.top = corner[3] + 2
        pygame.draw.rect(ui.canvas, INK, rect, border_radius=7)
        pygame.draw.rect(ui.canvas, WHITE, rect.inflate(-4, -4), border_radius=5)
        for row, line in enumerate(lines):
            ui.text(line, (x, rect.y + 15 + row * 22), 18, BLUE, align="center")

    @staticmethod
    def _bubble(ui, text: str, x: int, y: int) -> None:
        lines = ui.fonts.wrap(text, 15, 190)
        width = max(ui.fonts.font(15).size(row)[0] for row in lines) + 20
        rect = pygame.Rect(0, 0, width, 19 * len(lines) + 10)
        rect.midbottom = (x, y)
        rect.clamp_ip((4, 4, 952, 500))
        tail = max(rect.x + 14, min(rect.right - 14, x))
        pygame.draw.polygon(ui.canvas, INK, ((tail - 9, rect.bottom - 3), (tail + 9, rect.bottom - 3), (tail, rect.bottom + 9)))
        pygame.draw.rect(ui.canvas, INK, rect, border_radius=8)
        pygame.draw.rect(ui.canvas, WHITE, rect.inflate(-4, -4), border_radius=6)
        pygame.draw.polygon(ui.canvas, WHITE, ((tail - 6, rect.bottom - 4), (tail + 6, rect.bottom - 4), (tail, rect.bottom + 5)))
        for row, line in enumerate(lines):
            ui.text(line, (rect.centerx, rect.y + 14 + row * 19), 15, align="center")
