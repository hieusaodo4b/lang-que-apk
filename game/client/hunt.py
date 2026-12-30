"""Chiến đấu ở Bãi Tre, Hang Chằn Tinh, Tàng Kinh Các, Mê Cung, Gò Ma và Phu Tử Trận: quái di chuyển, ra đòn, né đòn, trúng đòn và hiệu ứng.

Mọi khu có quái đều là trận chung: bộ luật lo hết (core/arena.py), máy người chơi chỉ vẽ lại qua lớp con SharedHunt ở shared.py.
Phần quái tự nghĩ, tự ra đòn trong file này là kiểu đánh cũ, game không còn chạy tới.
Bầy quái, đốm sáng và bùa của Gò Ma ở charms.py, đàn chuột chữ của Phu Tử Trận ở rats.py. Đòn và võ công của người chơi nằm ở arts.py, võ công boss ở boss_arts.py, kết liễu boss ở finish.py và rift.py, tư thế ở pose.py.
"""
from __future__ import annotations

import math
import random

import pygame

from ..art import avatar
from ..core import data
from ..core.arena import (CUT, FLAME_SECONDS, FLAME_SIZE, FLIGHT, RAGE, REST, RING_REACH, RING_SPEED, ROLL_REST, ROLL_SECONDS, ROLL_SPEED, SKILLS, SLOW_SECONDS, SLOW_SPEED,
                          SPEEDS, SPLASH, WELCOME, WINDUP)
from . import arts, beasts, boss_arts, charms, floor_rules, maps, maze_maps, pixelfx, rats, school_map, sharp, skins
from .finish import Finish
from .fx import FROST, Brush, ease
from .pet import Fighter
from .pose import IDLE, NATIVE, Poser
from .rift import Rift, begins
from .ui import INK, WHITE

DUE = 1.5                                     # võ công bấm lúc đang bận tay được giữ lại tối đa bấy nhiêu giây
SOON, BLINK = 0.8, 0.35                       # chiêu sắp hồi xong chừng này thì cũng giữ lại; ô nháy đỏ bao lâu khi chưa tung được
WANT = 0.28                                   # bấm Enter, Space hơi sớm thì đòn được giữ lại bấy nhiêu giây
CLOSE = 130                                   # quái cách chừng này là đang ở gần: Enter là chém, không bấm vào biển, cổng, rương bên cạnh
CALM = 2.0                                    # hết quái bấy lâu rồi Enter mới mở lại Menu
WAVE = 0.3                                    # vung hụt cách nhau bấy nhiêu giây
COVERS = {**{f"props/{name}": (44, 100) for name in ("grove", "coop", "cot", "ke_sach", "tuong_dong", "tre_ma", "cay_rung", "thap_da", "bia_rua")},
          "props/cay_dao_tien": (64, 134), "props/dai_chuong": (60, 126), "props/trong_dai": (42, 88), "props/guong_dung": (32, 88), "props/guong_vo": (32, 88)}
# ^ vật che khuất người: mờ đi khi có ai đứng sau, trong nửa bề ngang và bề cao này
BOSS_LINES = ("Gà này của tao!", "Bắt được tao mới tài!", "Tránh ra, trứng bay đó!", "Hé hé hé...")
# ---- Tàng Kinh Các
NOOK_SEEN, NOOK_HINT = 62, 190             # tới gần bao nhiêu thì lối ẩn hiện ra, bắt đầu thấy đốm tím
DARK_SIGHT = 88                           # nhìn được bao xa trong mê cung bóng tối
HOT_SECONDS = 5.0                             # vừa trúng đòn thì bấy lâu sau mới mở được Bản đồ khu vực
SPIKE_SIZE = (28, 16)                         # băng trồi: nửa bề ngang, nửa bề sâu
TALL = {"heo_bd": 72, "tuong_dat": 64, "chan_tinh": 112, "ran_luc": 34, "nhim_gai": 40, "nhot_hang": 48, "rong_con": 51, "ran_ho_mang": 38, "hon_ao": 64,
        "khi": 44, "ho_con": 38, "bup_be": 44, "linh_co_quan": 66, "moc_nhan_dong": 56, "canh_cut": 66, "nguoi_tuyet": 64, "mieu_tinh": 146, "cac_chu": 112, "vua_xuong": 146, "chuot_chu": 32, "trang_chuot": 116}           # hình cao hơn hẳn thân: tên và thanh máu phải nhích lên
TINT = {"dong_nhan": (255, 206, 120)}         # nhuộm cả người thành màu đồng
LINES = {"chu_tieu": ("Khò... ai làm ồn đó?", "Sân này để bần tăng quét!", "Lá ơi, bay!"),
         "ba_lao_den": ("Đừng làm tắt đèn của bà!", "Lửa đây cho ấm!", "Cháu ngoan, đứng yên nào."),
         "do_nho": ("Chữ nghĩa đâu mà vào đây?", "Mực của ta, chạy đâu cho thoát!", "Dốt! Chép phạt trăm lần!"),
         "dong_nhan": ("Kẻ nào qua được ta?", "Giậm!", "Thân ta bằng đồng!"),
         "cac_chu": ("Ta... luyện công quá đà... nhập ma rồi!", "Nội lực trào ra, ta kìm không nổi!", "Đệ tử, ra đây!", "Tránh xa ta ra, mau!"),
         "ba_chua_dao": ("Đào của ta, ai cho hái?", "Hoa rụng rồi, đẹp không nào?", "Ăn một quả sống trăm năm đấy!", "Đi chỗ khác chơi nào!"),
         "bong_guong": ("Nhìn xem, ta chính là ngươi!", "Ngươi đánh ta hay tự đánh mình?", "Ta có ở đây đâu!", "Gương kia ngự ở trên tường..."),
         "ong_tu": ("Chuông chưa thỉnh, ai cho lên lầu?", "Nghe cho kỹ này!", "Boong! Tỉnh ra chưa?", "Đứng cho đúng chỗ!"),
         "chan_tinh": ("Kẻ nào dám vào hang của ta?", "Đóng băng hết cho ta!", "Nhỏ xíu thế này sao?", "Thạch Sanh đâu, ra đây!"),
         "mieu_tinh": ("Meo! Ai cho ngươi vào cung điện của ta?", "Kho báu là của ta, meo!", "Sao ơi, rơi xuống!", "Lại đây cho ta cào cái coi!"),
         "vua_xuong": ("Ai dám giẫm lên mộ của ta?", "Xương cốt đâu, trồi lên!", "Ở lại đây với ta luôn đi!", "Trăng lên rồi, dậy hết cho ta!"),
         "trang_chuot": ("Đứa nào dám xếp lại thơ của ta?", "Nét này là nét phạt!", "Mực đây, uống đi!", "Chữ nghĩa cả làng là của ta!")}
LEAVES, PETALS = ((214, 92, 36), (250, 196, 84), (190, 56, 40)), ((255, 170, 200), (255, 226, 234), (226, 96, 140))      # màu lốc lá, lốc cánh đào
REPATH = 0.35                                 # Mê Cung: bị tường che thì mấy giây quái tìm đường lại một lần
SPIT = {"ma_den": ((226, 90, 32), (255, 226, 120)), "oc_bd": ((96, 40, 150), (170, 255, 140)), "yeu_muc": ((20, 18, 34), (110, 104, 160)),
        "nhot_hang": ((44, 150, 120), (190, 255, 220)), "rong_con": ((36, 60, 190), (150, 200, 255)), "ran_ho_mang": ((150, 84, 10), (255, 214, 70)),
        "hon_ao": ((44, 20, 70), (188, 120, 255)), "nguoi_tuyet": ((120, 160, 200), (250, 254, 255)),
        "hon_guong": ((96, 70, 160), (236, 222, 255)), "bong_guong": ((96, 70, 160), (236, 222, 255)),
        "hon_kinh": ((60, 110, 90), (206, 255, 214))}      # màu viên phun của từng loại
MOTES = {"tower1": (232, 130, 48), "tower2": (255, 170, 70), "tower3": (246, 236, 200), "tower5": (255, 214, 110),
         "tower6": (255, 206, 222), "tower7": (206, 206, 255), "tower8": (255, 220, 150)}   # lá, tàn lửa, bụi


class FoeActor:
    """Một con quái trên bản đồ."""

    def __init__(self, index: int, kind: data.Foe, home, hp: int, percent: int = 100, bless: str = ""):
        self.index, self.kind, self.home, self.percent = index, kind, home, percent
        self.bless = bless                    # lá bùa boss phó bản đang mang, mã trong data.BLESS
        self.look = data.NPCS[kind.npc].look if kind.npc else None
        self.word, self.cell = "", None       # Phu Tử Trận: chữ trên lưng, cột hình đang diễn (rats.py)
        self.ghost = False                    # bóng giả ở Phòng Gương: không có bóng đổ dưới chân
        self.reset(hp)

    def reset(self, hp: int) -> None:
        self.x, self.y = map(float, self.home)
        self.hp, self.state, self.timer = hp, "roam", random.uniform(0.5, 2)
        self.way, self.walked, self.moving = "left", 0.0, False
        self.goal, self.move, self.aim = self.home, "", (0.0, 0.0)
        self.flash, self.push, self.dash_rest, self.age, self.landed = 0.0, [0.0, 0.0], 0.0, 0.0, False
        self.skill_rest, self.mark = random.uniform(1, 2), self.home      # chờ dùng đòn riêng, chỗ đòn sẽ rơi xuống
        self.art, self.art_rest = None, boss_arts.FIRST                   # võ công đang tung (boss_arts.BossArt), chờ lần sau
        self.after, self.done_move = 9.0, ""                              # vừa ra đòn xong được bao lâu, đòn gì
        self.lure, self.thrown = 0.0, 0.0                                 # còn mải đuổi thú cưng bao lâu (Sủa Dọa), còn bay trên không bao lâu (Húc Tung)
        self.hate = 0.0                                                   # chủ đánh thì tăng, thú cưng đánh thì giảm; âm là nó quay sang đánh thú cưng
        self.route, self.route_rest = [], 0.0                             # đường vòng qua tường Mê Cung, còn bao lâu thì tìm lại
        self.mad = False                                                  # boss có hình riêng đã hiện dạng cuồng nộ chưa
        self.chill, self.burns, self.stuck = 0.0, [], []                  # còn lạnh bao lâu, các nhịp cháy [giây, mã đòn, vũ khí], tên cắm trên mình

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def angry(self) -> bool:
        return self.kind.boss and self.hp <= self.kind.hp * RAGE

    @property
    def guarded(self) -> bool:
        """Đang có chuông vàng che, tên bắn vào bị bật ra."""
        return bool(self.art and getattr(self.art, "guarding", False))

    def taunt(self, seconds: float) -> None:
        """Nghe chó sủa: bỏ đòn đang lấy đà, quay sang đuổi thú cưng."""
        self.lure = seconds
        if self.state == "windup":
            self.state = "chase"

    def throw(self, seconds: float, stun: float) -> None:
        """Bị nghé hất tung: lỡ đòn, rơi xuống rồi còn choáng một lúc."""
        self.thrown, self.state, self.timer = seconds, "rest", stun

    def stick(self, tip, slope: float, fiery: bool) -> None:
        """Mũi tên cắm lại trên mình."""
        self.stuck = [*self.stuck[-2:], [tip[0] - self.x, tip[1] - self.y, slope, fiery, 0.0]]

    @property
    def size(self) -> float:
        """Bán kính thân; phóng to thì dễ trúng đòn hơn nhưng cũng với xa hơn."""
        return self.kind.size * self.percent / 100

    @property
    def tall(self) -> int:
        return round(TALL.get(self.kind.id, 62 if self.look else self.kind.size * 2 + 6) * self.percent / 100) + self.kind.fly

    def gap(self, x: float, y: float) -> float:
        return math.hypot(self.x - x, self.y - y)

    def picture(self, assets, time: float, zoom: float = 1) -> pygame.Surface:
        skin = skins.skin(assets, self.kind.id)
        if skin:
            picture = maps.grown(skin.portrait(), self.percent, zoom)
        elif self.kind.sheet:
            picture = beasts.picture(assets, self, beasts.pose(self, time, WINDUP.get(self.move, 1)), 1 if self.way == "right" else -1, zoom)
        elif self.look:
            step = 1 + int(self.walked / 9) % 4 if self.moving else 0
            picture = maps.resize(assets.avatar(self.look, self.way, step), self.percent, zoom)
        else:
            picture = maps.resize(assets.cell(f"foes/{self.kind.id}", self.frame(), self.index % self.kind.coats, self.kind.poses, self.kind.coats), self.percent * self.kind.grow // 100, zoom)
            if self.way == "right":
                picture = pygame.transform.flip(picture, True, False)
        if self.kind.id in TINT:
            picture = picture.copy()
            picture.fill(TINT[self.kind.id], special_flags=pygame.BLEND_RGB_MULT)
        return self.lit(picture, time)

    def frame(self) -> int:
        """Cột hình của quái nhỏ: đứng, bước; loại đủ dáng thì thêm lấy đà, ra đòn, gục."""
        if self.cell is not None:
            return self.cell if self.alive else 14
        if self.kind.poses > 2:
            if not self.alive:
                return 4
            if self.state == "windup":
                return 2
            if self.state == "dash" or self.after < 0.35 and self.done_move:
                return 3
        return int(self.walked / 7) % 2 if self.moving and self.kind.poses > 1 else 0

    def lit(self, picture: pygame.Surface, time: float) -> pygame.Surface:
        """Trúng đòn thì lóe trắng, dính hàn khí thì ngả xanh, boss nổi khùng thì nháy đỏ."""
        color = (120, 120, 120) if self.flash > 0 else (0, 44, 92) if self.chill > 0 else (70, 0, 0) if self.angry and not self.mad and int(time * 6) % 2 else None
        if color:
            picture = picture.copy()
            picture.fill(color, special_flags=pygame.BLEND_RGB_ADD)
        return picture

    def boss_stance(self) -> dict | None:
        """Boss lấy đà và ra đòn bằng món đang cầm; lúc khác thì đi đứng như thường."""
        guard = {"front": (22, 66), "angle": NATIVE.get(self.look.get("weapon", ""), 100), "lean": 0}
        if self.state == "windup":
            k = 1 - max(0.0, self.timer) / WINDUP[self.move]
            return {**guard, "front": (22 + 12 * k, 66 - 20 * k), "angle": guard["angle"] - 36 * k, "lean": 6 * k}
        if self.after < 0.28 and self.done_move:
            return {**guard, "front": (9, 58), "angle": 186, "lean": -7, "drop": 2, "legs": "lunge"}
        return None

    def motion(self, time: float) -> tuple:
        """Dáng của quái nhỏ khi ra đòn: (bẹp ngang, bẹp dọc, nghiêng, dx, dy, nhấc cao)."""
        side = 1 if self.way == "right" else -1
        if self.thrown > 0:
            k = 1 - self.thrown / 0.5
            return 1, 1, side * 28 * math.sin(k * math.pi * 2), 0, 0, 30 * math.sin(k * math.pi)
        if self.cell is not None:                      # chuột chữ đã có đủ dáng
            return 1, 1, 0, 0, 0, 0
        if self.flash > 0:
            return 0.9, 1.08, 0, 0, 0, 0
        if self.kind.poses > 2:                        # đã có dáng ra đòn riêng, chỉ rướn tới khi đánh
            reach = 12 * math.sin(self.after / 0.3 * math.pi) if self.after < 0.3 and self.done_move == "bite" else 0
            return 1, 1, 0, self.aim[0] * reach, self.aim[1] * reach * 0.6, 0
        if self.state == "windup":
            k = 1 - max(0.0, self.timer) / WINDUP[self.move]
            if self.move == "spit":                    # phồng mình
                return 1 + 0.16 * k, 1 + 0.12 * k, 0, 0, 0, 0
            if self.move == "dash":                    # cào đất
                return 1, 1, 0, math.sin(time * 60) * 1.5, 0, 0
            return 1 + 0.18 * k, 1 - 0.22 * k, 0, -self.aim[0] * 5 * k, 0, 0        # thu mình
        k = self.after / 0.3
        if self.state == "dash":
            return 1.06, 0.96, -side * 5, 0, 0, 0
        if k < 1 and self.done_move == "bite":         # nhảy vồ tới rồi lùi về
            hop = math.sin(k * math.pi)
            return 1.08, 0.95, side * 18 * math.cos(k * math.pi), self.aim[0] * 17 * hop, self.aim[1] * 9 * hop, 13 * hop
        if k < 1 and self.done_move == "dash":         # hất nanh
            return 1, 1, side * 20 * math.sin(k * math.pi), 0, 0, 0
        if k < 0.6 and self.done_move == "spit":
            return 0.92, 1.04, 0, -self.aim[0] * 4, 0, 0
        if self.kind.poses == 1:                       # chỉ có một dáng: trườn tới khi đi, phập phồng thở khi đứng
            wave = math.sin(self.walked / 5) * 0.07 if self.moving else math.sin(time * 3 + self.index * 1.7) * 0.03
            return 1 + wave, 1 - wave, 0, 0, 0, 0
        return 1, 1, 0, 0, 0, 0

    def foot(self, assets) -> int:
        """Từ mặt đất tới đáy ảnh."""
        if self.kind.sheet:
            return round(beasts.sheet(self).foot * self.percent / 100)
        if self.kind.id in skins.BOSSES:
            return 2
        return round(avatar.foot(assets.avatar(self.look)) * self.percent / 100) if self.look else 1


class Hunt:
    wild = False                              # khu rộng ngoài trời, xem SharedHunt
    mates = ()                                # người chơi khác đang ở cùng trận
    watching = False                      # đang đứng xem người ta đấu
    bout, playing = None, True                # lượt đấu ở Đấu Trường, mình có đang được đánh không, xem SharedHunt

    def breed(self, kind: str, bless: str = "") -> data.Foe:
        """Chỉ số của con quái này ở khu đang đứng, tính cả bùa."""
        return data.blessed(data.foe(kind, self.maze, self.mode, self.herd_line), bless)

    def redress(self) -> None:
        """Xưởng hình vừa đổi đồ hoặc tên của boss."""
        self.poser = Poser(self.scene.assets)
        for foe in self.foes:
            if not self.night:                            # quái Gò Ma mạnh dần theo phút, không đổi giữa chừng
                foe.kind = self.breed(foe.kind.id, foe.bless)
            foe.look = data.NPCS[foe.kind.npc].look if foe.kind.npc else None

    def __init__(self, scene, start: dict):
        self.scene, self.session, self.map = scene, scene.session, scene.map
        self.hp, self.qi = start["hp"], start["qi"]
        self.poser = Poser(scene.assets)
        self.meal = start.get("meal", 0.0)        # còn bao lâu mới ăn tiếp được
        self.act: arts.Act | None = None          # đoạn diễn quyết định tư thế người chơi
        self.acts: list = []                      # mọi đoạn đang diễn, kể cả kiếm khí còn đang bay
        self.art_cool: dict[str, float] = {}      # võ công -> còn bao lâu mới dùng lại được
        self.want, self.wish = 0.0, self.slash    # đòn bấm sớm đang chờ: còn bao lâu, là đòn nào
        self.due: list | None = None              # võ công bấm sớm đang chờ: [ô nào, còn chờ bao lâu]
        self.blink: dict[int, float] = {}         # ô võ công vừa bấm mà chưa tung được -> còn nháy bao lâu
        self.tense, self.wave, self.waves = 0.0, 0.0, 0      # vừa hết quái, còn bao lâu Enter mới mở Menu; bao lâu nữa mới vung hụt tiếp, đã vung mấy lần
        self.fresh, self.purse = 0.0, None        # vừa chém xong còn bao lâu, dòng chữ thưởng đang cộng dồn
        self.final: Finish | None = None          # boss vừa hết máu, chờ hoặc đang diễn kết liễu
        self.corpses: list[dict] = []             # quái vừa bị hạ đang ngã hoặc tách đôi
        self.cut = 0.0                            # tranh cuồng nộ của boss còn hiện bao lâu, trong lúc đó trận đánh đứng lại
        self.shake, self.tossed = [0.0, 0.0], [0.0, 0.0, 0.0]      # rung máy [mạnh, còn lại], bị hất [đã bao lâu, bao lâu, cao]
        self.maze = start.get("maze", 0)          # tầng Mê Cung, 0 là ở chỗ khác
        self.mode = start.get("mode", data.MODE)  # mức độ khó, khu không chia mức thì là mức Thường
        self.herd_line = start.get("line", 0)     # kênh của Bãi Tre, 0 là khu không chia kênh
        homes = self.map.homes or [self.map.spawn]            # Gò Ma, Phu Tử Trận: chỗ thật do bộ luật báo
        homes = [homes[min(index, len(homes) - 1)] for index in range(len(start["kinds"]))]      # bóng giả của boss đứng chung chỗ với boss
        blessed = start.get("bless") or [""] * len(homes)
        self.foes = [FoeActor(index, self.breed(kind, bless), home, hp, self.map.percent(index), bless) for index, (kind, home, hp, bless)
                     in enumerate(zip(start["kinds"], homes, start["foes"], blessed))]
        if start.get("verse"):
            self.foes[-1].percent = school_map.BOSS_SIZE
        self.night = charms.NightWalk(self, start["night"]) if start.get("night") else None      # đêm ở Gò Ma
        self.heading = (0, 0)                     # hướng phím đang giữ
        self.verse = rats.VerseWalk(self, start["verse"]) if start.get("verse") else None      # câu thơ ở Phu Tử Trận
        self.floor, self.cleared = start["floor"], start.get("open", False)      # tầng Tàng Kinh Các (0 là ngoài các), cổng đã mở chưa
        self.rule = floor_rules.WALKS[self.floor](self) if self.floor in floor_rules.WALKS else None      # luật riêng của căn phòng
        self.hint, self.tried = start.get("hint", -1), start.get("tried", [None, None])      # Mê Cung: cổng có đom đóm, dấu đúng sai trên hai cổng
        self.slow = 0.0                           # còn dính mực bao lâu
        self.flames: list[dict] = []              # vệt lửa đang cháy
        self.rings: list[dict] = []               # vòng chấn động đang lan
        self.target: FoeActor | None = None       # quái vừa được click, tự đuổi theo đánh
        self.prey, self.hand = None, ""           # con người chơi vừa đánh trúng và món vừa dùng, để thú cưng theo giúp
        self.pet = Fighter(self, start["pet"])
        self.cool = self.roll = self.roll_rest = self.safe = self.repath = 0.0
        self.roll_full = ROLL_REST                       # lần né vừa rồi phải nghỉ bao lâu
        self.hot = 0.0                            # vừa trúng đòn: còn bao lâu mới mở được Bản đồ khu vực
        self.roll_way = (0.0, 0.0)
        self.shots: list[dict] = []               # lửa, trứng, lá, mực đang bay
        self.effects: list[dict] = []             # vệt đánh, khói, vòng lửa
        self.line, self.line_time = "", 0.0       # câu nói của boss
        self.over = False
        self.skin = skins.skin(scene.assets, self.foes[-1].kind.id) if self.foes else None      # hình riêng của boss tầng này
        self.secret = start.get("secret")         # đang ở mê cung bí ẩn: loại, lúc hết giờ, rương còn khóa không
        self.done = self.leaving = False          # đã lấy quà trong rương, đang bị đẩy ra vì hết giờ
        self.opened = -1                          # rương nào đã mở ra
        self.nook = maze_maps.nook(self.map, start["nook"]) if "nook" in start else None      # tầng này có lối ẩn ở đây
        self.found = False                        # người chơi đã nhìn thấy lối ẩn chưa

    # -------------------------------------------------- tiện ích
    @property
    def player(self):
        return self.scene.player

    @property
    def weapon(self) -> data.Weapon:
        """Món đang cầm: Space và Enter đều đánh bằng món này."""
        return data.WEAPONS[self.session.stats.arm]

    @property
    def spare(self) -> str:
        """Món sẽ cầm khi bấm X: món cầm trước đó, không thì món mạnh nhất của nhóm kia. Rỗng nếu không có gì để đổi."""
        last = self.scene.last_arm
        return last if last in self.session.state.wardrobe and (last in data.BOWS) != (self.weapon.id in data.BOWS) else self.session.stats.other_arm

    @property
    def sweep(self) -> float:
        """Phím Enter với tới đâu. Cầm cung mà đang đứng cạnh thứ bấm được thì chỉ tính quái ở gần, để còn mở được cổng, rương."""
        reach = self.weapon.reach + 6
        return min(reach, CLOSE) if self.weapon.reach > CLOSE and self.scene.nearest() else reach

    @property
    def boss(self) -> FoeActor | None:
        return self.foes[-1] if self.foes else None       # khu yên bình đang bật PK thì không có quái

    @property
    def marks(self) -> list:
        """Mọi mục tiêu đánh được: quái, ở trận chung thì thêm người đang PK."""
        return self.foes

    def mark(self, index: int):
        """Mục tiêu mang số này."""
        return self.foes[index]

    def span(self, _foe) -> float:
        """Đòn đánh với xa bao nhiêu khi đánh mục tiêu này."""
        return self.weapon.reach

    @property
    def max_hp(self) -> int:
        return data.max_hp(self.session.state.level)

    @property
    def haste(self) -> float:
        """Người chơi chạy nhanh hơn thường mấy lần."""
        return (self.night.haste if self.night else 1.0) * (1 + self.session.stats.boon("ngua"))

    def _float(self, text, x, y, color) -> None:
        self.scene.floats.append([text, x, y, 0.0, color])

    def sound(self, name: str) -> None:
        self.scene.app.audio.play(name)

    def jolt(self, power: float, seconds: float) -> None:
        """Rung màn hình."""
        self.shake = [power, seconds]

    def toss(self, seconds: float, high: float) -> None:
        """Người chơi bị hất tung lên."""
        self.tossed = [0.0, seconds, high]

    def slide(self, dx: float, dy: float) -> None:
        """Đẩy người chơi đi một đoạn, gặp vật cản thì trượt dọc theo."""
        player = self.player
        player.path = []
        for _ in range(count := max(1, round(math.hypot(dx, dy) / 4))):
            if not self.map.blocked(player.x + dx / count, player.y):
                player.x += dx / count
            if not self.map.blocked(player.x, player.y + dy / count):
                player.y += dy / count

    def reached(self, reach: float, way: int, first=None) -> list[FoeActor]:
        """Quái trong tầm chém ở phía trước mặt; `first` là con đang ngắm, được tính trước."""
        near = [foe for foe in self.near(self.player.x, self.player.y, reach + 6) if (foe.x - self.player.x) * way > -foe.size - 6]
        return sorted(near, key=lambda foe: foe is not first)

    @property
    def cinema(self) -> bool:
        return bool(self.final and self.final.cinema)

    @property
    def frozen(self) -> bool:
        """Tranh cuồng nộ hoặc màn kết liễu đang diễn: người chơi đứng yên, ẩn tên và thanh máu."""
        return self.cut > 0 or self.cinema

    @property
    def busy(self) -> bool:
        """Không nhận đòn mới lúc này."""
        return self.over or self.roll > 0 or self.frozen or bool(self.act and self.act.t < self.act.lock)

    def near(self, x, y, reach) -> list[FoeActor]:
        found = [foe for foe in self.marks if foe.alive and foe.gap(x, y) <= reach + foe.size and self.map.sees((x, y), (foe.x, foe.y))]
        return sorted(found, key=lambda foe: foe.gap(x, y))

    def foe_at(self, point) -> FoeActor | None:
        for foe in sorted(self.marks, key=lambda entry: -entry.y):
            tall = foe.tall + (rats.CARD if foe.word else 2)
            if foe.alive and pygame.Rect(foe.x - foe.size - 6, foe.y - tall, foe.size * 2 + 12, tall + 6).collidepoint(point):
                return foe
        return None

    def hidden_by(self, prop) -> bool:
        """Có người chơi hoặc quái đứng khuất sau vật này không."""
        if prop.image not in COVERS:
            return False
        half, tall = COVERS[prop.image]
        return any(
            abs(who.x - prop.x) < half * prop.percent / 100 and 0 < prop.y - who.y < tall * prop.percent / 100
            for who in (self.player, *(foe for foe in self.foes if foe.alive or self.final and self.final.foe is foe)))

    def revive(self, index: int, hp: int, bless: str = "") -> None:
        foe = self.foes[index]
        if bless != foe.bless:
            foe.bless, foe.kind = bless, self.breed(foe.kind.id, bless)
        foe.reset(hp)
        if self.verse and not foe.kind.boss:              # câu thơ mới: cả đàn chuột quay lại, mỗi con một chữ khác
            return
        if self.final and self.final.foe is foe:
            self.final = None
        self.effects += [{"kind": "puff", "x": foe.x + dx, "y": foe.y - 8, "age": -0.06 * i, "life": 0.5} for i, dx in enumerate((-10, 8, 0))]
        if foe is self.boss and foe.kind.boss:
            self.welcome(foe)
        else:
            foe.state = "chase"

    def welcome(self, boss) -> None:
        """Boss vừa ra: đứng nói một câu rồi mới đánh."""
        boss.state, boss.timer = "rest", WELCOME
        self._shout(LINES[boss.kind.id][0])
        self.sound("bite")
        charm = data.BLESS.get(boss.bless)
        self.scene.app.toast(f"{boss.kind.name} xuất hiện" + (f", mang {charm.name}: {charm.note}!" if charm else "!"), seconds=5 if charm else 4)

    def mobs_left(self) -> int:
        return sum(foe.alive for foe in self.foes if not foe.kind.boss and not foe.ghost)

    def food(self) -> str:
        """Món ăn vừa đủ bù số máu đang thiếu; không có thì lấy món hồi nhiều nhất."""
        missing = self.max_hp - self.hp
        foods = sorted((data.ITEMS[key].heal * data.HUNT_HEAL, key) for key, count in self.session.state.inventory.items()
                       if count and data.ITEMS[key].heal)
        return next((key for heal, key in foods if heal >= missing), foods[-1][1] if foods else "")

    # -------------------------------------------------- hành động của người chơi
    def eat(self) -> None:
        food = self.food()
        if not food:
            self.scene.app.toast("Hết đồ ăn. Nấu thêm ở Nhà HTX nhé!", bad=True)
        elif self.hp >= self.max_hp:
            self.scene.app.toast("Máu đang đầy, để dành đồ ăn.")
        elif self.meal <= 0:                              # vừa ăn xong thì ô thức ăn đang đếm ngược
            self.session.request({"type": "use", "item": food}, self.eaten)

    def eaten(self, result) -> None:
        if result.ok and "hp" in result.payload:
            self.hp, self.meal = result.payload["hp"], result.payload["wait"]
            self.scene.app.audio.play("harvest")
            self.scene.burst("hoi_mau", self.player.x, self.player.y, follow=self.player)
            self._float(f"+{result.payload['heal']} máu", self.player.x, self.player.y - 70, (140, 240, 130))

    def dodge(self, direction=(0, 0)) -> None:
        """Lăn một đoạn ngắn, trong lúc lăn không trúng đòn."""
        if self.roll_rest > 0 or self.over or self.frozen or self.act and self.act.art and self.act.t < self.act.lock:
            return
        if self.act and self.act.t < self.act.lock:       # lăn thì bỏ dở đòn thường
            self.acts = [act for act in self.acts if act is not self.act]
            self.act = None
        if direction == (0, 0):
            direction = (1 if self.player.way == "right" else -1, 0)
        self.roll, self.roll_rest, self.roll_full, self.roll_way = ROLL_SECONDS, ROLL_REST, ROLL_REST, direction
        self.scene.app.audio.play("cast")
        self.effects.append({"kind": "puff", "x": self.player.x, "y": self.player.y - 4, "age": 0.0, "life": 0.35})

    def attack(self) -> None:
        """Space: đánh bằng món đang cầm, không có quái trong tầm cũng vung."""
        weapon = self.weapon
        if self.due or self.cool > 0 or self.busy:        # võ công đang chờ thì được ra trước
            self.want, self.wish = WANT, self.attack
            return
        foe = self._aimed(weapon.reach)
        if foe is None and weapon.style != "arrow" and not self.scene.told_swap and self.spare in data.BOWS and self.near(self.player.x, self.player.y, data.WEAPONS[self.spare].reach):
            self.scene.told_swap = True
            self.scene.app.toast(f"{data.ITEMS[weapon.id].name if weapon.id else 'Tay không'} chỉ đánh được gần. Bấm X để đổi sang cung.", seconds=5)
        self._begin(weapon, foe)

    def swap(self) -> None:
        """Phím X: đổi giữa cung và kiếm."""
        if self.over or self.cinema:
            return
        key, held = self.spare, self.weapon.id
        if not key:
            self.scene.app.toast("Chưa có món nào để đổi. Mua kiếm và cung ở Cửa hàng quần áo nhé!", bad=True)
            return

        def done(result):
            if result.ok:
                self.scene.last_arm = held
                self.sound("cast")
                self._float(data.ITEMS[key].name, self.player.x, self.player.y - 84, (255, 236, 170))
            else:
                self.scene.app.toast(result.message, bad=True)
        self.session.request({"type": "equip", "slot": "weapon", "item": key}, done)

    def slash(self) -> bool:
        """Enter: đánh con ở trong tầm món đang cầm. Trả về False nếu không có con nào."""
        foe = self._aimed(self.sweep)
        if foe is None:
            return False
        if self.due or self.cool > 0 or self.busy:
            self.want, self.wish = WANT, self.slash
        else:
            self._begin(self.weapon, foe)
        return True

    @property
    def wary(self) -> bool:
        """Còn phải đánh nhau ở đây: Enter chỉ để đánh, Menu mở bằng phím M."""
        return any(foe.alive and (not foe.kind.tame or foe.state not in ("roam", "home")) for foe in self.foes) or bool(self.night) or bool(self.floor or self.maze) and not self.secret and not self.cleared

    @property
    def crowded(self) -> bool:
        """Có quái ở ngay gần, không khuất sau tường."""
        return bool(self.near(self.player.x, self.player.y, CLOSE))

    def enter(self, click: bool = False) -> bool:
        """Phím Enter hoặc click nút giữa: kết liễu boss, chém quái. False là để cho việc khác: bấm vào vật bên cạnh, mở Menu."""
        if self.over:
            return True
        if self.final:
            if self.final.stage == "daze":
                if begins(self.weapon):
                    self.final = Rift(self, self.final.foe, self.final.loot)
                self.final.begin()
            return True
        if self.slash():
            return True
        beside = click or bool(self.scene.nearest())      # nút giữa đang ghi Menu hoặc tên việc của vật bên cạnh
        if self.wary and (self.crowded or not beside):
            self._miss()
            return True
        return self.fresh > 0 or self.tense > 0 and not beside      # quái vừa gục mà còn bấm dồn thì không bật Menu lên

    def hold(self) -> None:
        """Giữ Enter: chém liên tục."""
        if not self.over and not self.final and not self.slash() and self.wary and self.crowded:
            self._miss()

    def _miss(self) -> None:
        """Không có con nào trong tầm: vung tại chỗ cho thấy là đã bấm. Chỉ là hình, không tốn lượt đánh, nên quái vào tầm là chém được ngay."""
        self.want, self.wish = WANT, self.slash
        if self.wave > 0 or self.due or self.cool > 0 or self.busy:
            return
        self.wave, self.waves = WAVE, self.waves + 1
        weapon = self.weapon
        if weapon.style == "blade":
            act = arts.Slash(self, weapon.id, None, None, self.waves % 2)
        else:
            act = arts.Swing(self, "" if weapon.style in ("arrow", "fire") else weapon.id, None, None)
        act.lock = 0.0                                    # vừa chạy vừa vung được
        self._play(act)

    def word(self) -> str:
        """Chữ ở nút giữa, rỗng là để cảnh chơi tự chọn."""
        if self.final:
            return "Kết liễu!" if self.final.stage == "daze" else ""
        if self.over or self._aimed(self.sweep) is None and not (self.wary and self.crowded):
            return ""
        return {"blade": "Chém", "arrow": "Bắn", "fist": "Đấm"}.get(self.weapon.style, "Đánh")

    def _aimed(self, reach: float) -> FoeActor | None:
        near = self.near(self.player.x, self.player.y, reach)
        if self.verse and near and self.target not in near:
            return self.verse.aimed(near)
        return self.target if self.target in near else near[0] if near else None

    def _begin(self, weapon: data.Weapon, foe: FoeActor | None) -> None:
        if foe:
            self.player.face(foe.x - self.player.x, 0.01)
        self.cool, self.want, self.fresh = 0.15, 0.0, 1.0

        def done(result):
            if result.ok and not self.over and not self.cinema:
                self.cool = result.payload["wait"]
                kind, shot = {"arrow": arts.Shoot, "blade": arts.Slash}.get(weapon.style, arts.Swing), result.payload["shot"]
                more = (result.payload["combo"],) if kind is arts.Slash else ()
                self._play(kind(self, weapon.id, shot, foe if foe and foe.alive else None, *more))
        self.session.request({"type": "attack", "weapon": weapon.id, "foe": foe.index if foe else None,
                              "gap": foe.gap(self.player.x, self.player.y) if foe else weapon.reach / 2}, done)

    def _play(self, act) -> None:
        self.act = act
        self.acts.append(act)

    def cast(self, slot: int) -> None:
        """Phím 2, 3, 4: tung võ công đặt ở ô này. Đang vung dở đòn khác thì chiêu được giữ lại, vung xong là ra ngay."""
        if self.over or self.cinema:
            return
        key = self.session.state.art_slots[slot]
        if not key:
            self.scene.app.toast("Phím này chưa có chiêu. Rèn vũ khí ở Nhà HTX để mở võ công nhé!", bad=True)
            return
        art = data.ARTS[key]
        rest = self.art_cool.get(key, 0)
        if self.session.stats.art_arm(key) is None:
            best = self.session.stats.art_weapon(key)
            self._deny(slot, f"Cầm {data.ITEMS[best].name} mới dùng được" if best else "Chiêu này chưa mở")
        elif rest > SOON:                                 # số giây còn lại đã ghi sẵn trên ô
            self._deny(slot)
        elif self.qi < art.qi:
            self._deny(slot, f"Cần {art.qi} Nội lực")
        elif self.busy or rest > 0:
            self.due = [slot, DUE]
        else:
            self._cast(slot, key, art)

    def _deny(self, slot: int, words: str = "") -> None:
        """Chưa tung được: ô nháy đỏ, có `words` thì nói lý do. Bấm dồn thì không nói lại liên tục."""
        if words and slot not in self.blink:
            self.sound("error")
            self._float(words, self.player.x, self.player.y - 88, (150, 200, 255))
        self.blink[slot] = BLINK

    def _follow_up(self) -> None:
        """Vừa rảnh tay: chiêu bấm sớm ra trước, rồi mới tới đòn thường bấm sớm."""
        if self.busy:
            return
        if self.due:
            if self.art_cool.get(self.session.state.art_slots[self.due[0]], 0) <= 0:
                (slot, _left), self.due = self.due, None
                self.cast(slot)
        elif self.want > 0 and self.cool <= 0:
            self.wish()

    def _cast(self, slot: int, key: str, art) -> None:
        self.due = None
        foe = self._aimed(arts.RANGE[key])
        if foe:
            self.player.face(foe.x - self.player.x, 0.01)

        def done(result):
            if not result.ok:
                self.scene.app.toast(result.message, bad=True)
            elif not self.over and not self.cinema:
                self.qi, self.art_cool[key] = result.payload["qi"], result.payload["wait"]
                self.sound("art")
                self._float(art.name, self.player.x, self.player.y - 96, (170, 232, 255))
                self._applaud(self.player.name, key)
                self._play(arts.CASTS[key](self, result.payload["weapon"], result.payload["shot"], foe if foe and foe.alive else None))
        self.session.request({"type": "cast", "art": key, "foe": foe.index if foe else None}, done)

    def _applaud(self, name: str, art: str) -> None:
        """Vừa có người tung võ công; chỉ Đấu Trường mới có khán giả, xem shared.py."""

    def release(self, act) -> None:
        """Cuốc, quạt, cần câu, lồng đèn và nắm đấm ra đòn."""
        weapon, (x, y), side = data.WEAPONS[act.weapon], (self.player.x, self.player.y), act.way
        self.sound("cast" if weapon.style == "fire" else "swing")
        if weapon.style == "fire":
            near = self.near(x, y, weapon.reach)
            foe = act.foe if act.foe in near else near[0] if near else None
            goal = (foe.x, foe.y) if foe else (x + side * weapon.reach, y)
            length = max(1.0, math.hypot(goal[0] - x, goal[1] - y))
            self.shots.append({"kind": "fire", "shot": act.shot, "weapon": weapon, "x": x + side * 12, "y": y, "left": length, "far": length,
                               "vx": (goal[0] - x) / length * 210, "vy": (goal[1] - y) / length * 210})
            return
        near = self.near(x, y, weapon.reach + 6) if weapon.style == "gust" else self.reached(weapon.reach, side, act.foe)
        spot = (near[0].x, near[0].y) if near else (x + side * weapon.reach * 0.8, y)
        self.effects.append({"kind": weapon.style, "x": x, "y": y, "gx": spot[0], "gy": spot[1], "side": side,
                             "reach": weapon.reach, "age": 0.0, "life": 0.2})
        if near and act.shot is not None:
            self.strike(act.shot, near[:weapon.targets], weapon.id, x, y, weapon.knock)

    def strike(self, shot: int, foes: list[FoeActor], weapon: str, x: float, y: float, knock: float, burn: bool = False, art: str = "") -> None:
        if not burn:
            self.prey, self.hand = self.prey if self.verse else foes[0], weapon

        def done(result):
            if result.ok:
                self.qi = result.payload["qi"]
                if self.verse:
                    self.verse.struck(result.payload, None if burn else foes[0], bool(art))
                    if result.payload["hits"] and not burn:      # thú cưng chỉ theo con đã trúng đòn, khỏi làm lộ đáp án
                        self.prey = self.foes[result.payload["hits"][0]["foe"]]
                for hit in result.payload["hits"]:
                    self._land(self.mark(hit["foe"]), hit, data.WEAPONS[weapon], x, y, knock, burn)
        self.session.request({"type": "strike", "shot": shot, "targets": [foe.index for foe in foes]}, done)

    def pet_hit(self, foe: FoeActor, hit: dict, x: float, y: float, knock: float) -> None:
        """Thú cưng vừa cắn trúng một con."""
        self._land(foe, hit, data.WEAPONS[""], x, y, knock, False, pet=True)

    def bounce(self, foe: FoeActor, tip) -> None:
        """Tên bị chuông vàng đỡ."""
        foe.flash = 0.1
        self.sound("bell")
        self._float("Đỡ!", foe.x, foe.y - foe.tall, (255, 226, 120))
        self.effects.append({"kind": "clang", "x": tip[0], "y": tip[1], "age": 0.0, "life": 0.3})

    def _land(self, foe, hit: dict, weapon, x: float, y: float, knock: float, burn: bool, pet: bool = False, quiet: bool = False) -> None:
        if hit.get("miss"):                               # boss mang Bùa Né lách được
            if not burn and not quiet:
                self._float("Hụt!", foe.x + random.uniform(-6, 6), foe.y - foe.tall, (190, 214, 236))
            return
        foe.hp = hit["hp"]
        foe.hate += hit["damage"] * (-data.PET_THREAT if pet else 1)
        color = (255, 150, 60) if burn or hit["crit"] else (214, 255, 140) if pet else WHITE
        if not quiet:
            self._float(f"{hit['damage']}!" if hit["crit"] else str(hit["damage"]), foe.x + random.uniform(-6, 6), foe.y - foe.tall, color)
        if not burn:
            foe.flash = 0.1
            length = max(1.0, foe.gap(x, y))
            force = knock * (0.08 if foe.kind.sheet else 0.25 if foe.look else 1) * 9
            foe.push = [(foe.x - x) / length * force, (foe.y - y) / length * force]
            if foe.state in ("roam", "home"):
                foe.state = "chase"
            elif foe.state == "windup" and abs(weapon.knock) >= 18 and not foe.kind.boss:
                foe.state, foe.timer = "rest", 0.3        # quạt gió và cần câu làm quái lỡ đòn
            self.sound("hit")
            self.effects.append({"kind": "spark", "x": foe.x, "y": foe.y - foe.tall / 2, "age": 0.0, "life": 0.3, "seed": random.randrange(99),
                                 "cold": "chill" in hit, "size": 34 if hit["crit"] else 24})
            if hit["crit"]:
                self.scene.burst("chi_mang", foe.x, foe.y - foe.tall / 2, 1 if foe.x >= x else -1)
        if "burn" in hit:
            foe.burns = [[(i + 1) * data.BURN[1], shot, weapon.id] for i, shot in enumerate(hit["burn"])]
        foe.chill = max(foe.chill, hit.get("chill", 0.0))
        if foe is self.boss and self.skin and foe.alive and not foe.mad and skins.mad(foe):
            self._go_mad(foe)
        if "loot" in hit:
            if foe.kind.boss:
                self._daze(foe, hit["loot"], data.WEAPONS[self.hand] if pet else weapon)      # pet hạ boss thì vẫn kết liễu bằng món chủ đang dùng
            else:
                self._fall(foe, weapon, x)
                self._reward(foe, hit["loot"])

    def _go_mad(self, foe) -> None:
        """Boss có hình riêng xuống dưới 30% máu: hiện tranh cuồng nộ rồi đổi dạng. Chỉ đổi hình, chỉ số giữ nguyên."""
        foe.mad, self.cut = True, CUT
        self.sound("boom")
        self.jolt(4, 0.3)
        self._shout("Tránh xa ta ra, mau!")

    def _fall(self, foe, weapon, x: float) -> None:
        """Quái nhỏ bị hạ: trúng kiếm đao thì tách đôi rồi tan, còn lại thì ngã lăn ra."""
        zoom = self.map.zoom(foe.percent)
        foe.flash = foe.chill = 0.0
        self.corpses.append({"picture": foe.picture(self.scene.assets, 0.0, zoom), "zoom": zoom, "x": foe.x, "y": foe.y, "age": 0.0, "split": weapon.style == "blade",
                             "side": 1 if foe.x >= x else -1, "lift": foe.kind.fly, "lying": foe.kind.poses > 2, "stuck": foe.stuck, "big": foe.kind.grow / 100})
        foe.burns, foe.stuck = [], []

    def _daze(self, foe, loot: dict, weapon) -> None:
        """Boss hết máu: đứng choáng váng, chờ người chơi bấm Enter để kết liễu."""
        foe.art, foe.burns, foe.stuck, foe.chill, self.target = None, [], [], 0.0, None
        self.flames, self.rings, self.line_time = [], [], 0.0
        if self.verse:
            self.verse.seconds = loot["verse"]["seconds"]
        self.shots = [shot for shot in self.shots if shot.get("foe") is not foe and not ((self.floor or self.night) and "foe" in shot)]
        if self.floor or self.night:                      # quái còn lại trong tầng, cả bầy ở Gò Ma tan biến theo boss
            for other in self.foes:
                if other.alive:
                    other.hp = 0
                    self.scene.burst("khoi_tan", other.x, other.y)
        self.final = Finish(self, foe, loot)
        self.sound("bell")

    def _reward(self, foe, loot: dict) -> None:
        foe.age = 0.0
        if self.target is foe:
            self.target = None
        if not foe.kind.boss:
            self.scene.burst("khoi_tan", foe.x, foe.y, wait=0.4)
        if self.purse and self.purse[0][3] < 0.5:         # hạ nhiều con một lúc thì cộng dồn vào một dòng
            line, thoc, exp = self.purse
        else:
            self._float("", foe.x, foe.y - 14, (255, 236, 130))
            line, thoc, exp = self.scene.floats[-1], 0, 0
        self.purse = [line, thoc + loot["thoc"], exp + loot["exp"]]
        line[0] = f"+{data.fmt_money(self.purse[1])} Thóc, +{self.purse[2]} EXP"
        pages = loot.get("pages", 0)
        for row, (key, count) in enumerate([*((key, 1) for key in loot["items"]), *[("bi_kip", pages)] * bool(pages)]):
            self._float(f"+{count} {data.ITEMS[key].name}", foe.x, foe.y + 2 + row * 12, (170, 240, 150))
        if loot["strength"]:
            self._float(f"+{loot['strength']:g}% {data.SKILLS['strength']}", foe.x, foe.y - 30, (224, 176, 255))
        self.scene.app.audio.play("level" if foe.kind.boss or loot["strength"] else "coin")
        if loot.get("sign"):
            sign = data.SIGNS[loot["sign"]]
            self.scene.app.toast(f"{foe.kind.name} rơi ra linh phù {sign.animal}! Cứ tới canh {sign.hour} là cả làng được hưởng bùa (phím K).", seconds=10)
        if self.maze and not self.secret and foe.kind.boss:
            self._open_gates(foe)
        self.shots = [shot for shot in self.shots if shot.get("foe") is not foe]
        if foe.kind.boss and self.verse:
            self.scene.app.show_verse(loot)
        elif foe.kind.boss and self.floor:
            self._clear_floor(foe, loot)
        elif foe.kind.boss and not self.maze:
            self.shots = [shot for shot in self.shots if shot["kind"] != "egg"]
            bonus = f" Thưởng hạ lần đầu hôm nay: {loot['gold']} Gold!" if loot["gold"] else ""
            self.scene.app.toast(f"Đã {'tóm được' if foe.kind.id == 'trom_ga' else 'hạ'} {foe.kind.name}!{bonus}", seconds=6)
            if loot.get("title"):
                self.scene.app.toast(f"Dân làng gọi bạn là {loot['title']}! Đổi danh hiệu trong Sổ làng (phím L).", seconds=9)
            if loot.get("relic"):
                self.scene.app.show_gear(loot["relic"])

    def _open_gates(self, foe) -> None:
        """Mê Cung: tầng đã hết quái, hai cổng cùng mở."""
        self.cleared = True
        self.sound("bell")
        words = f"Đã hạ {foe.kind.name}!" if foe.kind.boss else "Hết quái rồi!"
        self.scene.app.toast(f"{words} Hai cổng đã mở, chỉ một cổng đi tiếp.", seconds=6)

    def _clear_floor(self, boss, loot: dict) -> None:
        """Boss của tầng đã gục: cổng hoặc rương mở ra."""
        self.cleared = True
        way = f"Cổng lên tầng {self.floor + 1} đã mở." if self.floor < len(data.TOWER) else "Thang lên tầng trên còn đang dựng."
        self.scene.app.toast(f"Đã hạ {boss.kind.name}! " + ("Rương quà phó bản đã mở khóa. " if self.floor == data.TOWER_KEEP else "") + way, seconds=6)
        if loot["gold"]:
            self.scene.app.toast(f"Bạn đã có đủ trang phục, nhận {loot['gold']} Gold thay thế.", seconds=6)
        if loot.get("relic"):
            self.scene.app.toast(f"{data.NPCS['cac_chu'].name} tỉnh lại, trao gươm báu: bạn nhận được {data.ITEMS[loot['relic']].name}!", seconds=9)
        if loot.get("gear"):
            self.scene.app.show_gear(loot["gear"])

    # -------------------------------------------------- trúng đòn
    def _hurt(self, foe: FoeActor, move: str) -> bool:
        if self.over or self.safe > 0 or self.cinema:
            return False
        if self.act and self.act.art and self.act.t < self.act.lock:      # đang tung võ công thì không trúng đòn
            if self.act.art == "khinh_cong":
                self._float("Né!", self.player.x, self.player.y - 70, (150, 220, 255))
            self.safe = 0.3
            return False
        if self.roll > 0:
            self._float("Né!", self.player.x, self.player.y - 70, (150, 220, 255))
            self.safe = 0.25
            return False
        self.safe = data.HUNT_SAFE

        def done(result):
            if not result.ok or self.over:
                return
            self.hp, self.qi, self.hot = result.payload["hp"], result.payload["qi"], 0.0 if self.night else HOT_SECONDS      # Gò Ma quái vây suốt, muốn về lúc nào cũng được
            self.toss(0.5, 26 if move == "dash" else 5)
            self._float(f"-{result.payload['damage']}", self.player.x, self.player.y - 70, (255, 110, 96))
            self.scene.app.audio.play("hurt")
            if move == "ink":
                self.slow = SLOW_SECONDS
            if result.payload["fallen"]:
                self.over = True
                self.scene.enter("market")
                self.scene.app.toast(result.message, seconds=6)
        self.session.request({"type": "hurt", "foe": foe.index, "move": move}, done)
        return True

    def victims(self) -> list:
        """Những ai có thể trúng đòn diện rộng: người chơi, và thú cưng nếu nó đang đứng."""
        return [self.player, self.pet] if self.pet.standing else [self.player]

    def _area(self, foe: FoeActor, spot: tuple, move: str, walls=True) -> None:
        """Đòn diện rộng của boss có tấm hình riêng: ai đứng trong vùng `spot` thì trúng. `walls`: tường Mê Cung che được."""
        for who in self.victims():
            if beasts.inside(spot, who.x, who.y) and (not walls or self.map.sees((foe.x, foe.y), (who.x, who.y))):
                (self._hurt if who is self.player else self.hurt_pet)(foe, move)

    def hurt_pet(self, foe: FoeActor, move: str) -> bool:
        pet = self.pet
        if self.over or self.cinema or pet.safe > 0 or not pet.standing:
            return False
        pet.safe = data.PET_SAFE
        self.session.request({"type": "pet_hurt", "foe": foe.index, "move": move}, lambda result: result.ok and pet.struck_by(result.payload))
        return True

    # -------------------------------------------------- cập nhật
    def pause(self, on: bool) -> None:
        """Đang mở cửa sổ hay không. Ở đây chỉ có một mình nên không cập nhật là trận đứng lại, khỏi phải báo ai."""

    def watch(self, dt: float) -> None:
        """Đang mở cửa sổ thì vẫn thấy gì; chỉ trận chung mới cần."""

    def _tick(self, dt: float) -> None:
        for name in ("cool", "roll", "roll_rest", "safe", "repath", "line_time", "slow", "want", "fresh", "hot", "meal", "wave", "tense"):
            setattr(self, name, max(0.0, getattr(self, name) - dt))
        if self.wary:
            self.tense = CALM
        self.art_cool = {key: left - dt for key, left in self.art_cool.items() if left > dt}
        self.blink = {slot: left - dt for slot, left in self.blink.items() if left > dt}
        self.due = [self.due[0], self.due[1] - dt] if self.due and self.due[1] > dt else None
        self.tossed[0] += dt
        self.shake[1] -= dt

    @staticmethod
    def _fade(foe, dt: float) -> None:
        """Những thứ trên mình quái tự nguội theo thời gian."""
        foe.age += dt
        foe.after += dt
        foe.flash, foe.chill = max(0.0, foe.flash - dt), max(0.0, foe.chill - dt)
        foe.lure, foe.thrown = max(0.0, foe.lure - dt), max(0.0, foe.thrown - dt)
        for arrow in foe.stuck:
            arrow[4] += dt
        foe.stuck = [arrow for arrow in foe.stuck if arrow[4] < 1.4]

    def steer(self, direction) -> tuple[tuple, float | None]:
        """Hướng và tốc độ của người chơi trong khung hình này (None: tốc độ thường)."""
        self.heading = direction
        if direction != (0, 0):
            self.target = None
        if self.frozen or self.act and self.act.t < self.act.lock and self.roll <= 0:
            self.player.path = []
            return (0, 0), None
        return (self.roll_way, ROLL_SPEED) if self.roll > 0 else (direction, SLOW_SPEED if self.slow > 0 else None)

    def update(self, dt: float) -> None:
        if self.cut > 0:                                  # tranh cuồng nộ đang lướt qua: cả hai bên đứng lại, không ai mất giây nào
            self.cut = max(0.0, self.cut - dt)
            self.shake[1] -= dt
            self.line_time = max(self.line_time, 2.0)
            return
        self._tick(dt)
        self._play_on(dt)
        if self.cinema:                                   # đang diễn kết liễu thì mọi thứ khác đứng lại
            self._age(dt)
            return
        self._follow_up()
        self._chase_target()
        self._explore()
        for foe in self.foes:
            self._fade(foe, dt)
            if foe.alive:
                self._smoulder(foe, dt)
                self._think(foe, dt)
        self._spread(dt)
        if self.night:
            self.night.update(dt)
        self.pet.update(dt)
        for shot in list(self.shots):
            self._fly(shot, dt)
        self._burn(dt)
        self._age(dt)

    @property
    def time_left(self) -> float | None:
        """Mê cung đồng hồ cát còn bao nhiêu giây, None là không tính giờ."""
        return self.secret["until"] - self.session.now() if self.secret and self.secret["until"] and not self.done else None

    def _explore(self) -> None:
        """Tới gần lối ẩn thì nó hiện ra; hết giờ thì bị đẩy khỏi mê cung bí ẩn."""
        here = self.player.x, self.player.y
        if self.nook and not self.found and math.dist(here, self.nook) < NOOK_SEEN and self.map.sees(here, self.nook):
            self.found = True
            self.scene.show_nook(self.nook)
            self.sound("level")
            self.scene.app.toast("Bạn tìm ra một lối ẩn! " + ("Chui vào thử xem." if self.cleared else "Hạ hết quái rồi hãy chui vào."), seconds=6)
        left = self.time_left
        if left is not None and left <= 0 and not self.leaving and not self.over:
            self.leaving = True
            self.scene.leave_secret("Hết giờ! Bạn bị đẩy ra ngoài, vẫn vào lại được.")

    def _age(self, dt: float) -> None:
        for effect in (*self.effects, *self.corpses):
            effect["age"] += dt
        self.effects = [effect for effect in self.effects if effect["age"] < effect["life"]]
        self.corpses = [body for body in self.corpses if body["age"] < 0.8]

    def _play_on(self, dt: float) -> None:
        """Chạy tiếp các đoạn diễn của người chơi và màn kết liễu."""
        for act in list(self.acts):
            act.update(dt)
        self.acts = [act for act in self.acts if act.t < act.long]
        if self.act and (self.act.t >= self.act.long or self.act.t >= self.act.lock and (self.player.moving or self.roll > 0)):
            self.act = None
        if self.final:
            final = self.final
            final.update(dt)
            if final.done:
                self.final = None
                self._reward(final.foe, final.loot)

    def _smoulder(self, foe, dt: float) -> None:
        """Từng nhịp cháy của tên lửa, kiếm lửa."""
        for entry in foe.burns:
            entry[0] -= dt
        due, foe.burns = [entry[1:] for entry in foe.burns if entry[0] <= 0], [entry for entry in foe.burns if entry[0] > 0]
        for shot, weapon in due:
            self.strike(shot, [foe], weapon, foe.x, foe.y, 0, burn=True)

    def _chase_target(self) -> None:
        foe = self.target
        if foe is None or self.over:
            return
        if not foe.alive:
            self.target = None
        elif foe.gap(self.player.x, self.player.y) <= self.span(foe) + foe.size - 3 and self.sees(foe):
            self.player.path = []
            self.attack()
        elif self.repath <= 0:
            self.repath = 0.3
            self.player.path = self.map.path((self.player.x, self.player.y), (foe.x, foe.y))

    def _walk(self, foe, dx: float, dy: float) -> bool:
        """Đi một đoạn, trượt dọc vật cản. Trả về False nếu bị chặn hẳn. Ma ở Gò Ma lướt xuyên bia mộ, chỉ không ra khỏi bãi."""
        moved, walk = False, self.map.walk
        blocked = (lambda x, y: not walk.collidepoint(x, y)) if self.night else self.map.blocked
        if dx and not blocked(foe.x + dx, foe.y):
            foe.x, moved = foe.x + dx, True
        if dy and not blocked(foe.x, foe.y + dy):
            foe.y, moved = foe.y + dy, True
        return moved

    def _step(self, foe, goal, speed: float, dt: float) -> float:
        """Tiến về phía `goal`, trả về khoảng cách còn lại."""
        dx, dy = goal[0] - foe.x, goal[1] - foe.y
        gap = math.hypot(dx, dy)
        if gap > 2:
            pace = min(gap, speed * dt)
            foe.moving = self._walk(foe, dx / gap * pace, dy / gap * pace)
            foe.walked += pace
            if abs(dx) > 1:
                foe.way = "right" if dx > 0 else "left"
        return gap

    def sees(self, foe) -> bool:
        """Giữa con quái và người chơi không có tường Mê Cung che."""
        return self.map.sees((foe.x, foe.y), (self.player.x, self.player.y))

    def _advance(self, foe, goal, speed: float, dt: float) -> None:
        """Đuổi theo: đường thẳng bị chặn thì vòng qua tường Mê Cung."""
        if self.night:
            self._step(foe, goal, speed, dt)
            return
        foe.route_rest -= dt
        if not self.map.walls or self.map.clear((foe.x, foe.y), goal):
            foe.route = []
            self._step(foe, goal, speed, dt)
            return
        if foe.route_rest <= 0:
            foe.route, foe.route_rest = self.map.path((foe.x, foe.y), goal), REPATH + foe.index * 0.03
        while len(foe.route) > 1 and foe.gap(*foe.route[0]) < 5:
            foe.route.pop(0)
        self._step(foe, foe.route[0] if foe.route else goal, speed, dt)

    def _quarry(self, foe) -> tuple[float, float]:
        """Chỗ con quái này đang nhắm tới."""
        who = self.pet if self._after_pet(foe) else self.player
        return who.x, who.y

    def _after_pet(self, foe) -> bool:
        """Quái đuổi thú cưng khi vừa bị nó sủa, hoặc khi nó cắn đau hơn chủ đánh."""
        return self.pet.standing and (foe.lure > 0 or foe.hate < 0)

    def _think(self, foe, dt: float) -> None:
        kind, player = foe.kind, self.player
        foe.moving = False
        foe.timer -= dt
        foe.dash_rest = max(0.0, foe.dash_rest - dt)
        foe.skill_rest = max(0.0, foe.skill_rest - dt)
        if foe.art:
            foe.art.update(dt)
            if foe.art and foe.art.t >= foe.art.long:
                foe.art, foe.art_rest = None, boss_arts.ANGRY_REST if foe.angry else boss_arts.REST
                foe.state, foe.timer = "rest", 0.7
            return
        if kind.boss:
            foe.art_rest = max(0.0, foe.art_rest - dt)
        if any(foe.push):
            self._walk(foe, foe.push[0] * dt, foe.push[1] * dt)
            fade = max(0.0, 1 - dt * 9)
            foe.push = [value * fade if abs(value) > 4 else 0.0 for value in foe.push]
        if foe.word:
            self.verse.guide(foe, dt)
            return
        goal = self._quarry(foe)
        gap = foe.gap(*goal)
        speed = kind.speed * (1.35 if foe.angry else 1)
        if foe.chill > 0:                                 # hàn khí của Đao Thanh Long
            speed *= (1 + data.CHILL[1]) / 2 if kind.boss else data.CHILL[1]
        if foe.state == "roam":
            if gap < kind.sight and not self.over and self.sees(foe):
                foe.state = "chase"
                if kind.boss:
                    self._shout(random.choice(LINES.get(kind.id, BOSS_LINES)))
            elif foe.timer <= 0 and self._step(foe, foe.goal, speed * 0.5, dt) <= 2 or foe.timer < -4:
                foe.timer = random.uniform(1, 3.5)
                foe.goal = (foe.home[0] + random.uniform(-32, 32), foe.home[1] + random.uniform(-18, 18))
        elif foe.state == "home":
            if self._step(foe, foe.home, speed * 1.3, dt) <= 6 or foe.timer <= 0:
                foe.state, foe.timer = "roam", 1.0
        elif foe.state == "chase":
            if self.over:
                foe.state, foe.timer, foe.hate = "home", 7, 0.0
                return
            if kind.art and foe.hp <= kind.hp * data.BOSS_ART_HP and foe.art_rest <= 0 and gap < 190 and self.sees(foe):
                foe.art = boss_arts.ARTS[kind.art](self, foe)
                self.effects.append({"kind": "title", "text": data.MAD_ARTS[kind.art] if foe.mad else data.BOSS_ARTS[kind.art][0], "x": foe.x, "y": foe.y, "age": 0.0, "life": 1.6})
                return
            move = self._choose(foe, gap) if self.map.sees((foe.x, foe.y), goal) else ""
            if move:
                self._wind_up(foe, move)
            else:
                self._advance(foe, self._stand(foe, goal) if kind.sheet else goal, speed, dt)
        elif foe.state == "windup":
            if foe.timer <= 0:
                self._unleash(foe, gap)
        elif foe.state == "dash":
            pace = 250 * dt
            foe.moving = True
            foe.walked += pace
            clear = self._walk(foe, foe.aim[0] * pace, foe.aim[1] * pace)
            if foe.gap(player.x, player.y) < foe.size + 12 and not foe.landed:
                foe.landed = True
                self._hurt(foe, "dash")
            if foe.gap(self.pet.x, self.pet.y) < foe.size + 12:
                self.hurt_pet(foe, "dash")
            if foe.timer <= 0 or not clear:
                self._rest(foe, "dash")
        elif foe.timer <= 0:                              # rest
            foe.state = "chase"

    def _stand(self, foe, goal) -> tuple[float, float]:
        """Chỗ boss có tấm hình riêng muốn đứng; vướng tường thì sang bên kia, vướng cả hai thì tới thẳng."""
        x, y = beasts.stand(foe, *goal)
        for spot in ((x, y), (2 * goal[0] - x, y)):
            if not self.map.blocked(*spot):
                return spot
        return goal

    def _choose(self, foe, gap: float) -> str:
        """Chọn đòn theo khoảng cách; trả về rỗng nếu còn phải lại gần."""
        wide = 20 if foe.kind.sheet else 0                # thân to nên giậm từ xa hơn, vẫn trong tầm vòng chấn động
        skills = [move for move in foe.kind.moves if move in SKILLS and SKILLS[move][0] <= gap <= SKILLS[move][1] + wide]
        if skills and foe.skill_rest <= 0:
            return random.choice(skills)
        if "club" in foe.kind.moves:                      # chỉ bổ chùy khi người chơi đứng ngang tầm trước mặt
            x, y = self._quarry(foe)
            return "club" if beasts.in_reach(foe, x, y) else ""
        if gap <= foe.size + 14:
            return "bite"
        if "dash" in foe.kind.moves and foe.dash_rest <= 0 and 46 < gap < 130:
            return "dash"
        if "egg" in foe.kind.moves and 55 < gap < 170 and foe.timer < -0.25:
            return "egg"
        return ""

    def _wind_up(self, foe, move: str) -> None:
        goal = self._quarry(foe)
        dx, dy = goal[0] - foe.x, goal[1] - foe.y
        length = max(1.0, math.hypot(dx, dy))
        foe.state, foe.move, foe.aim, foe.landed = "windup", move, (dx / length, dy / length), False
        foe.timer, foe.mark = WINDUP[move] * (0.75 if foe.angry else 1), goal
        foe.way = "right" if dx > 0 else "left"
        if foe.kind.boss and move not in ("bite", "club") and random.random() < 0.4:
            self._shout(random.choice(LINES.get(foe.kind.id, BOSS_LINES)))

    def _unleash(self, foe, gap: float) -> None:
        foe.after, foe.done_move = 0.0, foe.move
        if foe.move == "dash":
            foe.state, foe.timer, foe.dash_rest = "dash", 0.55, 4.0 if not foe.angry else 2.6
            self.scene.app.audio.play("cast")
            return
        if foe.kind.sheet:                                # đòn nào cũng bổ chùy xuống, trước mặt nổ băng
            self.sound("boom")
            self.jolt(3, 0.18)
            self._area(foe, beasts.front(foe), foe.move)
        if foe.move in ("bite", "spit") or foe.kind.npc:
            pixelfx.strike(self.scene, foe)
        if foe.move == "bite":
            if foe.kind.id not in pixelfx.STRIKES:
                self.effects.append(self._bite_mark(foe))
            if gap <= foe.size + 20 and self.map.sees((foe.x, foe.y), self._quarry(foe)):
                (self.hurt_pet if self._after_pet(foe) else self._hurt)(foe, "bite")
        elif foe.move == "stomp":
            self.rings.append({"x": foe.x, "y": foe.y, "size": 10.0, "foe": foe, "hit": False})
            self.scene.app.audio.play("hit")
            if foe.kind.sheet and beasts.sheet(foe).burst == "ice":
                self.scene.burst("vong_bang", foe.x, foe.y)
        elif foe.move == "spike":
            for x, y in self._spikes(foe):
                self.effects.append({"kind": beasts.sheet(foe).burst, "key": foe.kind.id, "x": x, "y": y, "age": 0.0, "life": beasts.BURST_SECONDS})
                self._area(foe, (x, y, *SPIKE_SIZE), "spike", False)
        elif foe.move == "club":
            if beasts.sheet(foe).burst in beasts.CLAWS:   # Miêu Tinh vồ, Vua Xương bổ chùy: ba vệt cào
                x, y, *_span = beasts.front(foe)
                self.effects.append({"kind": "bite", "x": x, "y": y, "side": 1 if foe.way == "right" else -1, "age": 0.0, "life": 0.3, "size": 1.8,
                                     "tones": beasts.CLAWS[beasts.sheet(foe).burst]})
        elif foe.move == "fire":
            spots = [foe.mark] + [(foe.mark[0] + dx, foe.mark[1] + dy) for dx, dy in ((-46, 20), (46, -20))[:2 if foe.angry else 0]]
            self.shots += [{"kind": "flame", "foe": foe, "x": foe.x, "y": foe.y, "sx": foe.x, "sy": foe.y, "gx": x, "gy": y, "age": 0.0}
                           for x, y in spots]
            self.scene.app.audio.play("cast")
        else:
            count = {"egg": 5 if foe.angry else 3, "leaf": 4 if foe.angry else 3, "ink": 6 if foe.angry else 4,
                     "spit": 3 if foe.kind.id in ("oc", "oc_bd") else 1}[foe.move]        # ốc phun ba giọt
            spread, speed = {"leaf": 0.55, "ink": 0.24, "spit": 0.16}.get(foe.move, 0.3), SPEEDS[foe.move]
            goal = self._quarry(foe)
            angle = math.atan2(goal[1] - foe.y, goal[0] - foe.x)
            for i in range(count):
                turn = angle + (i - (count - 1) / 2) * spread
                self.shots.append({"kind": foe.move, "foe": foe, "pet": self._after_pet(foe), "x": foe.x, "y": foe.y, "left": 240 if foe.move == "leaf" else 210,
                                   "vx": math.cos(turn) * speed, "vy": math.sin(turn) * speed})
            self.scene.app.audio.play("plant")
        if foe.move in SKILLS:
            foe.skill_rest = (1.9 if foe.angry else 2.8) if foe.kind.boss else 2.6
        self._rest(foe, foe.move)

    @staticmethod
    def _bite_mark(foe) -> dict:
        return {"kind": "bite", "x": foe.x + foe.aim[0] * (foe.size + 14), "side": 1 if foe.aim[0] >= 0 else -1,
                "y": foe.y + foe.aim[1] * 12, "age": 0.0, "life": 0.24, "size": foe.size / 9}

    @staticmethod
    def _spikes(foe) -> list[tuple[float, float]]:
        """Những chỗ băng sắp trồi: chỗ người chơi đứng lúc boss giơ chùy, nổi khùng thì thêm hai bên."""
        x, y = foe.mark
        return [(x, y), *(((x - 52, y + 18), (x + 52, y - 18)) if foe.angry else ())]

    @staticmethod
    def _rest(foe, move: str) -> None:
        if move == "dash":                                # húc xong thì hất nanh
            foe.after, foe.done_move = 0.0, move
        foe.state, foe.timer = "rest", REST[move] * (0.65 if foe.angry else 1)

    def _shout(self, text: str) -> None:
        self.line, self.line_time = text, 2.4

    def _spread(self, dt: float) -> None:
        """Quái không đứng chồng khít lên nhau."""
        living = sorted((foe for foe in self.foes if foe.alive), key=lambda foe: foe.x)      # xếp theo bề ngang để khỏi so những con ở xa nhau
        wide = max((foe.size for foe in living), default=0)
        for i, one in enumerate(living):
            for two in living[i + 1:]:
                if two.x - one.x > (one.size + wide) * 0.8 + 4:
                    break
                gap, room = one.gap(two.x, two.y), (one.size + two.size) * 0.8
                if gap < room:
                    dx, dy = ((one.x - two.x) / gap, (one.y - two.y) / gap) if gap > 0.1 else (1.0, 0.0)
                    pace = min(30 * dt, (room - gap) / 2)
                    self._walk(one, dx * pace, dy * pace)
                    self._walk(two, -dx * pace, -dy * pace)

    def _burn(self, dt: float) -> None:
        """Vệt lửa trên sàn và vòng chấn động: chạm vào là trúng đòn, lăn thì qua được."""
        x, y = self.player.x, self.player.y
        for flame in self.flames:
            flame["left"] -= dt
            if self.roll <= 0 and math.hypot(flame["x"] - x, (flame["y"] - y) * 1.4) < FLAME_SIZE:
                self._hurt(flame["foe"], "fire")
            if math.hypot(flame["x"] - self.pet.x, (flame["y"] - self.pet.y) * 1.4) < FLAME_SIZE:
                self.hurt_pet(flame["foe"], "fire")
        self.flames = [flame for flame in self.flames if flame["left"] > 0]
        for ring in self.rings:
            ring["size"] += RING_SPEED * dt
            if abs(math.hypot(ring["x"] - self.pet.x, (ring["y"] - self.pet.y) * 1.5) - ring["size"]) < 8 and self.map.sees((ring["x"], ring["y"]), (self.pet.x, self.pet.y)):
                self.hurt_pet(ring["foe"], "stomp")
            if not ring["hit"] and abs(math.hypot(ring["x"] - x, (ring["y"] - y) * 1.5) - ring["size"]) < 8 and self.map.sees((ring["x"], ring["y"]), (x, y)):
                ring["hit"] = True
                self._hurt(ring["foe"], "stomp")
        self.rings = [ring for ring in self.rings if ring["size"] < RING_REACH]

    def _lob(self, shot: dict, dt: float) -> None:
        """Quả lửa bay vòng cung tới đúng chỗ đã báo trước rồi cháy trên sàn."""
        shot["age"] += dt / FLIGHT
        t = min(1.0, shot["age"])
        shot["x"], shot["y"] = shot["sx"] + (shot["gx"] - shot["sx"]) * t, shot["sy"] + (shot["gy"] - shot["sy"]) * t
        if t >= 1:
            self.shots.remove(shot)
            self.flames.append({"x": shot["gx"], "y": shot["gy"], "foe": shot["foe"], "left": FLAME_SECONDS})
            self.effects.append({"kind": "burst", "x": shot["gx"], "y": shot["gy"], "age": 0.0, "life": 0.35})

    def _fly(self, shot: dict, dt: float) -> None:
        if shot["kind"] == "flame":
            self._lob(shot, dt)
            return
        shot["x"] += shot["vx"] * dt
        shot["y"] += shot["vy"] * dt
        shot["left"] -= math.hypot(shot["vx"], shot["vy"]) * dt
        x, y = shot["x"], shot["y"]
        done = shot["left"] <= 0 or any(wall.collidepoint(x, y) for wall in self.map.walls)      # đụng tường Mê Cung thì vỡ
        if "foe" in shot:
            if math.hypot(self.player.x - x, self.player.y - y) < 12 and (self.roll > 0 or self._hurt(shot["foe"], shot["kind"])):
                done = self.roll <= 0                     # lăn qua được trứng, lá và mực
            elif shot.get("pet") and math.hypot(self.pet.x - x, self.pet.y - y) < 12 and self.hurt_pet(shot["foe"], shot["kind"]):
                done = True                               # chỉ đòn nhắm vào thú cưng mới trúng nó, nó không làm khiên cho chủ
            if done:
                self.effects.append({"kind": {"egg": "yolk", "ink": "blot"}.get(shot["kind"], "puff"), "x": x, "y": y, "age": 0.0, "life": 0.6})
        elif done:                                        # lửa rơi xuống thì cháy lan
            self.effects.append({"kind": "burst", "x": x, "y": y, "age": 0.0, "life": 0.4})
            near, weapon = self.near(x, y, SPLASH - 8), shot["weapon"]
            if near:
                self.strike(shot["shot"], near[:weapon.targets], weapon.id, x, y, weapon.knock)
        if done and shot in self.shots:
            self.shots.remove(shot)

    # -------------------------------------------------- vẽ
    def draw_ground(self, view, ox: int, oy: int) -> None:
        """Dấu báo trước đòn đánh, vẽ dưới chân mọi thứ để người chơi kịp né."""
        brush, pen = Brush(view, ox, oy), sharp.pen(view)
        if self.night:
            self.night.under(brush)
        if self.rule:
            self.rule.under(brush)
        for act in self.acts:
            act.under(brush)
        for foe in self.foes:
            if foe.alive and foe.art:
                foe.art.under(brush)
        foe = None if self.final or self.over else self._aimed(self.sweep)
        if foe:                                           # trong tầm món đang cầm
            self.scene.draw_diamond(view, foe.x - ox, foe.y - oy, round(foe.size + 12))
        for flame in self.flames:
            x, y = flame["x"] - ox, flame["y"] - oy
            size = FLAME_SIZE * min(1.0, flame["left"] * 2)
            pen.ellipse(view, (120, 40, 26), (x - size, y - size * 0.6, size * 2, size * 1.2))
            pen.ellipse(view, (232, 96, 36), (x - size + 2, y - size * 0.6 + 1, size * 2 - 4, size * 1.2 - 2))
            for i in range(5):                            # lưỡi lửa nhấp nhô
                fx, tall = x + (i - 2) * size * 0.36, 9 + 5 * math.sin(self.scene.time * 13 + i * 2)
                pen.polygon(view, (255, 196, 70), ((fx - 4, y + 3), (fx, y - tall), (fx + 4, y + 3)))
        for ring in self.rings:
            x, y, size = ring["x"] - ox, ring["y"] - oy, ring["size"]
            tones = beasts.sheet(ring["foe"]).rings if ring["foe"].kind.sheet else ((92, 70, 60), (255, 232, 170))
            for color, width, shrink in ((tones[0], 6, 0), (tones[1], 3, 2)):
                pen.ellipse(view, color, (x - size + shrink, y - (size - shrink) / 1.5, (size - shrink) * 2, (size - shrink) / 0.75), width)
        for foe in self.foes:
            if foe.alive and foe.kind.strength:           # quầng tím dưới chân quái biến dị
                size = foe.size + 7 + 3 * math.sin(self.scene.time * 4 + foe.index)
                for color, shrink in (((92, 40, 140), 0), ((198, 128, 255), 2)):
                    pen.ellipse(view, color, (foe.x - ox - size + shrink, foe.y - oy - (size - shrink) * 0.45, (size - shrink) * 2, (size - shrink) * 0.9), 2)
        if not getattr(self.rule, "mask", ""):            # Phòng Gương đang tách làm ba thì phải nhìn bóng, không vẽ quầng che mất
            for foe in self.foes:
                if foe.alive and foe.bless:               # quầng bùa dưới chân boss
                    beat, color = self.scene.time * 0.5 % 1, data.BLESS[foe.bless].color
                    for grow, width in ((1.0, 2), (1.0 + 0.5 * beat, 1)):
                        size = (foe.size + 12) * grow
                        pen.ellipse(view, tuple(round(value * (1 if width == 2 else 1 - 0.5 * beat)) for value in color), (foe.x - ox - size, foe.y - oy - size * 0.45, size * 2, size * 0.9), width)
        layer, spots = None, []
        for foe in self.foes:
            if not foe.alive or foe.state != "windup":
                continue
            layer = layer or (sharp.draft(view.get_size(), clean=False) if sharp.grain(view) > 1 else pygame.Surface(view.get_size(), pygame.SRCALPHA))
            x, y = foe.x - ox, foe.y - oy
            ready = 1 - max(0.0, foe.timer) / WINDUP[foe.move]
            color = (230, 50, 40, 70 + int(100 * ready))
            if foe.kind.sheet:
                blows = [beasts.front(foe)] + [(*spot, *SPIKE_SIZE) for spot in (self._spikes(foe) if foe.move == "spike" else ())]
                for fx, fy, wide, deep in blows:
                    spots.append(pen.ellipse(layer, color, (fx - ox - wide, fy - oy - deep, wide * 2, deep * 2)))
            if foe.move == "dash":
                side = (-foe.aim[1] * 11, foe.aim[0] * 11)
                end = (x + foe.aim[0] * 138, y + foe.aim[1] * 138)
                spots.append(pen.polygon(layer, color, ((x + side[0], y + side[1]), (end[0] + side[0], end[1] + side[1]),
                                                   (end[0] - side[0], end[1] - side[1]), (x - side[0], y - side[1]))))
            elif foe.move == "bite":
                size = foe.size + 20
                spots.append(pen.ellipse(layer, color, (x - size, y - size * 0.6, size * 2, size * 1.2)))
            elif foe.move == "stomp":
                spots.append(pen.ellipse(layer, color, (x - 86, y - 57, 172, 114)))
            elif foe.move == "fire":
                x, y = foe.mark[0] - ox, foe.mark[1] - oy
                spots.append(pen.ellipse(layer, color, (x - FLAME_SIZE, y - FLAME_SIZE * 0.6, FLAME_SIZE * 2, FLAME_SIZE * 1.2)))
            elif not foe.kind.sheet:
                spots.append(pen.circle(layer, color, (x, y), 10 + 8 * ready, 3))
        if layer:
            area = spots[0].unionall(spots[1:]).clip(layer.get_rect()) if sharp.grain(view) > 1 else layer.get_rect()      # tấm 1920x1080 thì chỉ dán phần có vẽ
            view.blit(layer, area, area)
            layer.fill((0, 0, 0, 0), area)

    @property
    def gloom(self) -> float:
        """Cảnh phía sau tối đi bao nhiêu khi có người tung tuyệt kỹ."""
        dark = [act.dark * ease(act.t, 0.05, 0.3) * (1 - ease(act.t, act.lock, act.long)) for act in self.acts]
        dark += [foe.art.dark * ease(foe.art.t, 0.1, 0.4) * (1 - ease(foe.art.t, foe.art.long - 0.5, foe.art.long)) for foe in self.foes if foe.alive and foe.art]
        return max(dark, default=0.0) if not self.final else self.final.dark

    def figures(self, zoom: float) -> list | None:
        """Hình người chơi khi ra đòn, bị hất hoặc kết liễu, để xếp vào hàng vẽ; None là đứng, đi như thường."""
        player, look = self.player, {slot: item for slot, item in self.player.look.items() if slot != "pet"}
        source, way, tint = self.final if self.cinema else self.act, 1 if player.way == "right" else -1, None
        age, long, high = self.tossed
        if source:
            stance, weapon, lift = source.stance(), source.weapon, source.lift()
            way = source.facing() if source is self.act else way
        elif age < long and self.roll <= 0 and (high > 10 or not player.moving):
            swing = math.sin(math.pi * age / long)
            stance, weapon, lift = {**IDLE, "lean": 7 * swing}, look.get("weapon", ""), high * swing
            tint = (90, 10, 10) if age < 0.12 else None
        else:
            return None
        picture, dx, dy = self.poser.figure(look, stance, weapon, way, zoom)
        if tint:
            picture = picture.copy()
            picture.fill(tint, special_flags=pygame.BLEND_RGB_ADD)
        rows = [(player.y, 500, picture, (player.x + dx, player.y + dy - lift), zoom)]
        for i, (gx, gy, up, alpha) in enumerate(source.ghosts() if source else ()):
            shade = picture.copy()
            shade.fill((90, 60, 10) if self.cinema else (0, 60, 70), special_flags=pygame.BLEND_RGB_ADD)
            shade.set_alpha(int(alpha))
            rows.insert(0, (player.y, 498 - i, shade, (player.x + gx + dx, player.y + gy + dy - up), zoom))
        return rows

    def _boss_row(self, foe, stance: dict, way: int, dx: float = 0, lift: float = 0, alpha: float = 255, light: float = 0) -> tuple:
        """Boss vẽ theo tư thế: ra đòn, tung võ công hoặc đang choáng."""
        zoom = self.map.zoom(foe.percent)
        picture, left, top = self.poser.figure(foe.look, stance, foe.look.get("weapon", ""), way, zoom, foe.percent, TINT.get(foe.kind.id))
        picture = foe.lit(picture, self.scene.time) if foe.alive else picture
        if light or alpha < 255:
            picture = picture.copy()
            if light:
                picture.fill((min(255, int(light)),) * 3, special_flags=pygame.BLEND_RGB_ADD)
            picture.set_alpha(int(alpha))
        return foe.y, 400 + foe.index, picture, (foe.x + dx + left, foe.y + top - lift), zoom

    def _beast_row(self, foe, frame: tuple, way: int, dx: float = 0, lift: float = 0, alpha: float = 255, light: float = 0) -> tuple:
        """Như _boss_row nhưng cho boss có tấm hình riêng."""
        zoom, (x, y) = self.map.zoom(foe.percent), beasts.corner(foe)
        picture = beasts.picture(self.scene.assets, foe, frame, way, zoom)
        picture = foe.lit(picture, self.scene.time) if foe.alive else picture
        if light or alpha < 255:
            picture = picture.copy()
            if light:
                picture.fill((min(255, int(light)),) * 3, special_flags=pygame.BLEND_RGB_ADD)
            picture.set_alpha(int(alpha))
        return foe.y, 400 + foe.index, picture, (x + dx, y - round(lift)), zoom

    def _skin_row(self, foe, frame: str, way: int, dx: float = 0, lift: float = 0, alpha: float = 255, light: float = 0) -> tuple:
        """Như _boss_row nhưng cho boss có hình riêng đã vẽ nét sẵn (skins.py)."""
        picture, left, top = self.skin.cell(frame, way, foe.percent)
        picture = foe.lit(picture, self.scene.time) if foe.alive else picture
        if light or alpha < 255:
            picture = picture.copy()
            if light:
                picture.fill((min(255, int(light)),) * 3, special_flags=pygame.BLEND_RGB_ADD)
            picture.set_alpha(int(alpha))
        return foe.y, 400 + foe.index, picture, (foe.x + dx + left, foe.y + top - lift), sharp.K

    def queue(self, view, queue: list, ox: int, oy: int) -> None:
        self._queue_corpses(queue)
        if self.rule:
            queue += self.rule.rows()
        if self.skin:
            self.skin.warm()
        if self.final:
            foe = self.final.foe
            skinned = self.skin and foe is self.boss
            pose = skins.ending(self.final) if skinned else self.final.boss()
            if pose:
                if not skinned:
                    self.scene.draw_shadow(view, foe.x + pose["dx"] - ox, foe.y - oy, round(foe.size * 2 + 6))
                draw, shape = (self._skin_row, pose["frame"]) if skinned else (self._beast_row, pose["frame"]) if foe.kind.sheet else (self._boss_row, pose["stance"])
                row = draw(foe, shape, -self.final.way, pose["dx"], pose["lift"], pose["alpha"], pose["light"])
                queue.append(self.final.drag(row) if self.final.stage == "rift" else row)
        for foe in self.foes:
            if not foe.alive:
                continue
            if not foe.ghost and not (self.skin and foe is self.boss):      # boss có hình riêng đã có bóng đổ theo dáng
                self.scene.draw_shadow(view, foe.x - ox, foe.y - oy, round(foe.size * 2 + 6), self.rule.shadow if self.rule else 80)
            if self.skin and foe is self.boss:
                skins.aura(view, foe, self.scene.time, ox, oy)
                frame = foe.art.frame() if foe.art else skins.pose(foe, self.scene.time, WINDUP.get(foe.move, 1))
                queue.append(self._skin_row(foe, frame, foe.art.facing() if foe.art else 1 if foe.way == "right" else -1, 0, 0, 255 * min(1, foe.age / 0.4)))
                continue
            if foe.kind.sheet:
                time, way = self.scene.time, foe.art.facing() if foe.art else 1 if foe.way == "right" else -1
                frame = foe.art.frame() if foe.art else beasts.pose(foe, time, WINDUP.get(foe.move, 1))
                step = 4 * abs(math.sin(foe.walked / 11)) if foe.moving and not beasts.sheet(foe).walk else 0        # không có khung bước chân nên đi thì nhún
                queue.append(self._beast_row(foe, frame, way, 0, step, 255 * min(1, foe.age / 0.4)))
                continue
            stance = foe.art.stance() if foe.art else foe.boss_stance() if foe.look else None
            if stance:
                queue.append(self._boss_row(foe, stance, foe.art.facing() if foe.art else 1 if foe.way == "right" else -1, 0, foe.art.lift() if foe.art else 0))
                continue
            zoom = self.map.zoom(foe.percent)
            picture = foe.picture(self.scene.assets, self.scene.time, zoom)
            wide, tall, turn, dx, dy, lift = (1, 1, 0, 0, 0, 0) if foe.look else foe.motion(self.scene.time)
            if foe.age < 0.4:                             # vừa xuất hiện thì hiện dần
                picture = picture.copy()
                picture.set_alpha(int(255 * foe.age / 0.4))
            lift += foe.kind.fly + round(3 * math.sin(self.scene.time * 4 + foe.index)) if foe.kind.fly else 0
            foot = foe.foot(self.scene.assets)
            if (wide, tall, turn) == (1, 1, 0):
                width, height = round(picture.get_width() / zoom), round(picture.get_height() / zoom)
                queue.append((foe.y, 400 + foe.index, picture, (foe.x - width // 2 + dx, foe.y + dy + foot - height - lift), zoom))
            else:
                queue.append((foe.y, 400 + foe.index, *self._bent(picture, zoom, foe.x + dx, foe.y + dy + foot - lift, wide, tall, turn)))
            if foe.state == "dash":                       # bóng mờ phía sau khi húc
                for i in range(1, 4):
                    shade = picture.copy()
                    shade.set_alpha(100 - i * 26)
                    queue.append((foe.y, 399 - i, *self._bent(shade, zoom, foe.x - foe.aim[0] * 13 * i, foe.y - foe.aim[1] * 13 * i + foot - lift, 1, 1, 0)))

    @staticmethod
    def _bent(picture, zoom: float, x: float, foot: float, wide: float = 1, tall: float = 1, turn: float = 0) -> tuple:
        """(ảnh đã bóp và nghiêng, góc trên trái, zoom), chân đứng ở (x, foot)."""
        if (wide, tall) != (1, 1):
            picture = pygame.transform.scale(picture, (max(1, round(picture.get_width() * wide)), max(1, round(picture.get_height() * tall))))
        middle = foot - picture.get_height() / zoom / 2
        if turn:
            picture = pygame.transform.rotate(picture, turn)
        return picture, (x - picture.get_width() / zoom / 2, middle - picture.get_height() / zoom / 2), zoom

    def _queue_corpses(self, queue: list) -> None:
        for body in self.corpses:
            t, picture, zoom, side = body["age"], body["picture"], body["zoom"], body["side"]
            x, y = body["x"] + side * 9 * min(1, t / 0.18), body["y"] + 1 - body["lift"]
            if not body["split"]:                         # đứng khựng rồi ngã lăn ra
                fall = max(0.0, t - 0.22)
                fade = 255 * min(1.0, max(0.0, (0.62 - t) / 0.16))
                picture = picture.copy()
                picture.set_alpha(int(fade))
                if body["lying"]:                         # hình đã vẽ sẵn dáng gục
                    queue.append((body["y"], 398, *self._bent(picture, zoom, x, y)))
                    continue
                queue.append((body["y"], 398, *self._bent(picture, zoom, x, y - 10 * math.sin(min(1, fall / 0.3) * math.pi), 1, 1, -side * min(90, fall * 330))))
                continue
            k = max(0.0, (t - 0.16) / 0.5)
            width, height = picture.get_size()
            for part in (0, 1) if k < 1 else ():          # hai nửa trượt khỏi nhau theo vết chém
                half, line = picture.copy(), ((0, height * 0.72), (width, height * 0.28))
                pygame.draw.polygon(half, (0, 0, 0, 0), (*line, (width, height), (0, height)) if part == 0 else (*line, (width, 0), (0, 0)))
                if t < 0.28:
                    half.fill((90, 90, 90), special_flags=pygame.BLEND_RGB_ADD)
                half.set_alpha(int(255 * (1 - k)))
                queue.append((body["y"], 398, *self._bent(half, zoom, x + (10 if part == 0 else -4) * k, y - (6 if part == 0 else 0) * k)))

    def _draw_motes(self, view, color) -> None:
        """Lá rơi, tàn lửa hoặc bụi giấy bay chậm khắp phòng."""
        pen, k, time = sharp.pen(view), sharp.grain(view), self.scene.time
        width, height = (value // k for value in view.get_size())
        rising = color == MOTES["tower2"]
        for i in range(16):
            x = (i * 97 + 14 * math.sin(time * 0.9 + i) + time * (6 + i % 5)) % (width + 20) - 10
            y = (i * 53 + time * (12 + i % 4 * 5)) % height
            (pen.rect if k == 1 else pen.ellipse)(view, color, (x, height - y if rising else y, *((3 if i % 3 else 2, 2) if k == 1 else (1.5, 1.5) if i % 3 else (1, 1))))

    def gates(self) -> list:
        """Hai cổng của tầng Mê Cung."""
        return [prop for prop in self.map.props if prop.action.startswith("maze:")] if self.maze else []

    def _draw_gates(self, brush) -> None:
        """Cổng đã mở thì tỏa sáng; đom đóm bay quanh một cổng cho tới khi biết chắc cổng nào đúng."""
        time, known = self.scene.time, any(mark is not None for mark in self.tried)
        for index, prop in enumerate(self.gates()):
            x, y = prop.x, prop.y - 31 * prop.percent / 50
            if self.cleared:
                brush.glow(x, y, 34 + 4 * math.sin(time * 3 + index), (70, 170, 255), 0.55)
                pixelfx.draw(brush, self.scene.assets, "cong_xoay", x, y + 31, time + index)      # vòng xoáy tím giữa cổng
            if index == self.hint and not known:
                for i in range(7):
                    turn = time * (0.9 + i * 0.13) + i * 0.9
                    fx, fy = x + math.cos(turn) * (30 + i % 3 * 7), y + math.sin(turn * 1.3 + i) * (22 + i % 2 * 8)
                    light = 0.5 + 0.5 * math.sin(time * 5 + i * 2)
                    brush.glow(fx, fy, 5 + 4 * light, (190, 255, 90), 0.9)
                    brush.box(fx, fy, 2, 2, (250, 255, 190))

    def _draw_nook(self, brush) -> None:
        """Lối ẩn chưa tìm ra chỉ le lói vài đốm tím khi tới tương đối gần; tìm ra rồi thì tỏa sáng."""
        time, here = self.scene.time, (self.player.x, self.player.y)
        if not self.nook or not self.found and (math.dist(here, self.nook) > NOOK_HINT or not self.map.sees(here, self.nook)):
            return
        x, y = self.nook[0], self.nook[1] - 26
        if self.found:
            brush.glow(x, y, 30 + 4 * math.sin(time * 3), (190, 90, 255), 0.55)
        for i in range(7 if self.found else 3):
            k = (time * 0.5 + i / 7) % 1
            brush.box(x + math.sin(i * 2.4 + time) * 18, y + 22 - 46 * k, 2, 2, (232, 190, 255) if i % 2 else (196, 120, 255))

    def lights(self) -> list:
        """Mê cung bóng tối: những chỗ có ánh sáng (x, y, bán kính)."""
        flicker = 2 * math.sin(self.scene.time * 7) + math.sin(self.scene.time * 13)
        spots = [(self.player.x, self.player.y - 20, DARK_SIGHT + flicker)]
        spots += [(prop.x, prop.y - 26, 42) for prop in self.map.props if prop.action == "leave"]
        spots += [(prop.x, prop.y - 34, 34 + flicker) for prop in self.map.props if prop.image == "props/den_tru"]
        spots += [(shot["x"], shot["y"] - 20, 20) for shot in self.shots]
        return spots

    def draw_air(self, view, ox: int, oy: int) -> None:
        pen = sharp.pen(view)
        if self.maze:
            self._draw_gates(Brush(view, ox, oy))
            self._draw_nook(Brush(view, ox, oy))
        if self.map.id in MOTES:
            self._draw_motes(view, MOTES[self.map.id])
        for shot in self.shots:
            x, y = shot["x"] - ox, shot["y"] - oy - 22
            if shot["kind"] == "flame":
                y -= 44 * math.sin(math.pi * min(1.0, shot["age"])) - 12
                for color, size in (((216, 60, 30), 7), ((255, 178, 52), 5), ((255, 244, 180), 2)):
                    pen.circle(view, color, (x, y), size)
            elif shot["kind"] == "leaf":                  # lốc lá xoay tròn
                for i in range(7):
                    turn, size = self.scene.time * 11 + i * 1.5, 3 + i * 1.5
                    spot = (x + math.cos(turn) * size, y + 20 - i * 5 + math.sin(turn) * size * 0.3)
                    pen.rect(view, (PETALS if shot["foe"].kind.id == "ba_chua_dao" else LEAVES)[i % 3], (*spot, 5, 3))
                pen.arc(view, (250, 240, 214), (x - 11, y - 12, 22, 8), 0, 5)
                pen.arc(view, (250, 240, 214), (x - 7, y + 4, 14, 6), 2, 7)
            elif shot["kind"] == "ink":
                pen.circle(view, (20, 18, 34), (x, y + 6), 6)
                pen.circle(view, (84, 78, 130), (x - 1, y + 4), 3)
                pen.circle(view, (20, 18, 34), (x - shot["vx"] * 0.06, y + 6 - shot["vy"] * 0.06), 3)
            elif shot["kind"] == "spit":
                outer, inner = SPIT.get(shot["foe"].kind.id, ((54, 116, 150), (214, 250, 246)))
                pen.circle(view, outer, (x, y + 6), 6)
                pen.circle(view, inner, (x, y + 5), 3)
            elif shot["kind"] == "egg":
                pen.ellipse(view, (60, 40, 20), (x - 4, y + 19, 9, 4))
                pen.ellipse(view, INK, (x - 5, y - 6, 10, 12))
                pen.ellipse(view, (255, 250, 236), (x - 4, y - 5, 8, 10))
            else:
                y -= 16 * math.sin(math.pi * max(0.0, min(1.0, 1 - shot["left"] / shot["far"])))
                pen.circle(view, (216, 60, 30), (x, y), 6)
                pen.circle(view, (255, 178, 52), (x, y), 4)
                pen.circle(view, (255, 244, 180), (x, y - 1), 2)
        brush = Brush(view, ox, oy)
        for foe in self.foes:
            if not foe.alive:
                continue
            for dx, dy, slope, fiery, age in foe.stuck:   # tên cắm trên mình rung nhẹ rồi mất
                brush.arrow(foe.x + dx, foe.y + dy - 1.5 * math.sin(age * 60) * max(0, 1 - age * 5), slope, 0, fiery, 255 * min(1, (1.4 - age) / 0.3))
            if foe.burns:
                for dx, high in ((-foe.size * 0.6, 2), (foe.size * 0.5, 6), (0, foe.tall * 0.5)):
                    brush.flame(foe.x + dx, foe.y - high, self.scene.time)
            if foe.chill > 0:
                for i in range(3):
                    a = self.scene.time * 3 + i * 2.1
                    brush.box(foe.x + math.cos(a) * (foe.size + 4), foe.y - foe.tall * 0.5 + math.sin(a) * 8, 2, 2, FROST[i % 2])
            if foe.state == "windup" and foe.move == "dash":
                brush.puff(foe.x - foe.aim[0] * foe.size, foe.y + 4, self.scene.time * 3.6 % 1, 9, 4, (214, 190, 140))
            elif foe.state == "windup" and foe.move == "spike" and beasts.sheet(foe).burst == "star" and foe.timer < beasts.STAR_SECONDS:
                for x, y in self._spikes(foe):
                    beasts.falling(brush, x, y, -max(0.001, foe.timer))
            elif foe.state == "windup" and foe.move == "spit":
                brush.glow(foe.x + foe.aim[0] * foe.size, foe.y - foe.tall * 0.5, 5 + 9 * (1 - max(0, foe.timer) / WINDUP["spit"]), SPIT[foe.kind.id][1] if self.maze or self.night else (90, 220, 230), 1)
            if foe.art:
                foe.art.over(brush)
        for body in self.corpses:
            if body["age"] < 0.24:
                for dx, dy, slope, fiery, _age in body["stuck"]:
                    brush.arrow(body["x"] + dx, body["y"] + dy, slope, 0, fiery)
            if body["split"]:
                brush.slash(body["x"], body["y"] - 14 * body["big"], 24, 84 * body["big"], 6 * max(0, 1 - body["age"] / 0.34), ((255, 250, 226, 235), WHITE))
        for act in self.acts:
            act.over(brush)
        if self.rule:
            self.rule.over(brush)
        if self.night:
            self.night.over(brush)
        if self.final:
            self.final.over(brush)
        for effect in self.effects:
            if effect["age"] < 0:
                continue
            t, x, y = effect["age"] / effect["life"], effect["x"], effect["y"]
            if effect["kind"] == "spark":
                brush.sparks(x, y, t, effect["seed"], 9, effect["size"], *([FROST] if effect["cold"] else []))
            elif effect["kind"] == "clang":
                brush.ring(x, y, 4 + 18 * t, WHITE, 2, 1)
                brush.sparks(x, y, t, 5, 8, 26)
            elif effect["kind"] == "bite":                # ba vệt cào
                size, side = min(1.8, effect["size"]), effect["side"]
                for i in range(3):
                    brush.crescent(x + side * (i * 7 - 7) * size, y - (24 - i * 2) * size, 20 * size, (0 if side > 0 else 180) - side * 40 * t, 120, 6 * size * (1 - t),
                                   effect.get("tones", ((226, 60, 50, 220), (255, 170, 150, 240), (255, 255, 255, 255))), 255 * (1 - t))
            elif effect["kind"] == "ice":
                beasts.burst(brush, self.scene.assets, effect["key"], x, y, effect["age"])
            elif effect["kind"] == "star":
                beasts.falling(brush, x, y, effect["age"])
            elif effect["kind"] == "bone":
                beasts.spikes(brush, x, y, effect["age"])
            elif effect["kind"] == "ink":
                beasts.geyser(brush, x, y, effect["age"])
            elif effect["kind"] == "wave":                # tiếng gáy, tiếng sủa lan ra
                brush.ring(x, y, 8 + effect["size"] * (1 - (1 - t) ** 2), effect["color"], 1 + 3 * (1 - t), 0.6)
            elif effect["kind"] != "title":
                self._draw_effect(view, effect, x - ox, y - oy)

    @staticmethod
    def _draw_effect(view, effect: dict, x: float, y: float) -> None:
        t, kind, pen = effect["age"] / effect["life"], effect["kind"], sharp.pen(view)
        if kind == "puff":
            for dx, dy in ((-6, 0), (5, -3), (0, -8)):
                pen.circle(view, (246, 240, 224), (x + dx * (1 + t), y + dy * (1 + t)), max(1, 5 - 4 * t))
        elif kind == "yolk":
            pen.ellipse(view, (255, 252, 240), (x - 9, y - 4, 18, 9))
            pen.ellipse(view, (255, 196, 52), (x - 4, y - 3, 8, 5))
        elif kind == "blot":
            for dx, dy, size in ((0, 0, 9), (-9, 3, 4), (8, -3, 5), (5, 5, 3)):
                pen.ellipse(view, (30, 26, 50), (x + dx - size, y + dy - size / 2, size * 2, size))
        elif kind == "burst":
            for color, size in (((216, 60, 30), SPLASH), ((255, 178, 52), SPLASH * 0.7), ((255, 244, 180), SPLASH * 0.4)):
                width = size * (0.4 + 0.6 * t)
                pen.ellipse(view, color, (x - width, y - width * 0.6, width * 2, width * 1.2), max(1, round(5 * (1 - t))))
        elif kind == "whip":
            gx, gy = x + effect["gx"] - effect["x"], y + effect["gy"] - effect["y"]
            pen.lines(view, (240, 230, 200), False, ((x + effect["side"] * 14, y - 40),
                                                             ((x + gx) / 2, (y + gy) / 2 - 44 + 30 * t), (gx, gy - 12)), 2)
        elif kind == "gust":
            for ring in (0.5, 0.75, 1.0):
                size = effect["reach"] * ring * (0.5 + 0.6 * t)
                pen.ellipse(view, (226, 246, 255), (x - size, y - 14 - size * 0.55, size * 2, size * 1.1), 2)
        else:                                             # vệt cong của cuốc và nắm đấm
            size = effect["reach"] + 6 if kind == "slash" else 16
            middle = 0.0 if effect["side"] > 0 else math.pi
            sweep = 1.3 * (1 - t) if kind == "slash" else 0.7
            points = [(x + effect["side"] * 4 + size * math.cos(middle + a * sweep / 5),
                       y - 22 + size * 0.8 * math.sin(middle + a * sweep / 5)) for a in range(-5, 6)]
            pen.lines(view, WHITE, False, points, 3)
            pen.lines(view, (255, 226, 140), False, points)

    def draw_labels(self, ui) -> None:
        for foe in self.foes:
            if not foe.alive or foe.word:
                continue
            tall = foe.tall + (9 * foe.percent / 100 if foe.look else 4)
            x, y = self.scene.to_canvas(foe.x, foe.y - tall)
            if foe.kind.boss:
                ui.text(foe.kind.name, (x, y - 4), 18, (255, 150, 130), INK, "center")
                charm = data.BLESS.get(foe.bless)
                if charm:
                    ui.text(f"{charm.name}: {charm.note}", (x, y - 21), 13, charm.color, INK, "center")
                if self.line_time > 0:
                    self.scene._bubble(ui, self.line, x, y - (32 if charm else 18))
                continue
            if foe.kind.strength:
                ui.text(foe.kind.name, (x, y - 12), 14, (226, 184, 255), INK, "center")
            if foe.lure > 0:
                ui.text("?!", (x, y - (28 if foe.kind.strength else 12)), 18, (255, 190, 90), INK, "center")
            if foe.hp < foe.kind.hp:
                ui.bar((x - 22, y, 44, 5), foe.hp / foe.kind.hp, (232, 84, 70))
        if self.verse:
            self.verse.cards(ui)
        for prop, mark in zip(self.gates(), self.tried):
            if mark is not None:                          # cổng đã thử hôm nay
                self._stamp(ui, *self.scene.to_canvas(prop.x, prop.y - 68 * prop.percent / 50), mark)
        self.pet.draw_label(ui)
        if self.slow > 0:
            x, y = self.scene.to_canvas(self.player.x, self.player.y - 86)
            ui.text("Dính mực!", (x, y - 10), 14, (190, 180, 250), INK, "center")
        if self.target:
            x, y = self.scene.to_canvas(self.target.x, self.target.y)
            size = (self.target.size + 7) * self.map.scale
            pygame.draw.ellipse(ui.canvas, (255, 214, 82), (x - size, y - size * 0.45, size * 2, size * 0.9), 3)

    @staticmethod
    def _stamp(ui, x: int, y: int, right: bool) -> None:
        """Dấu tích xanh hoặc dấu chéo đỏ trên cổng Mê Cung."""
        pygame.draw.circle(ui.canvas, INK, (x, y), 17)
        pygame.draw.circle(ui.canvas, (74, 176, 84) if right else (214, 62, 52), (x, y), 14)
        for a, b in (((-7, 0), (-2, 6)), ((-2, 6), (8, -6))) if right else (((-6, -6), (6, 6)), ((-6, 6), (6, -6))):
            pygame.draw.line(ui.canvas, WHITE, (x + a[0], y + a[1]), (x + b[0], y + b[1]), 5)

    # -------------------------------------------------- vẽ lên màn hình
    def _lens(self) -> tuple[pygame.Rect, float]:
        """Vùng canvas mà ống kính đang nhìn và số lần phóng."""
        x, y, zoom = self.final.lens()
        area = pygame.Rect(0, 0, round(960 / zoom), round(540 / zoom))
        area.center = self.scene.to_canvas(x, y)
        area.clamp_ip((0, 0, 960, 540))
        return area, zoom

    def draw_top(self, canvas, ui) -> None:
        """Ống kính phóng gần, rung máy, chớp sáng và tên chiêu; gọi sau khi cảnh đã lên canvas."""
        area, zoom, k = pygame.Rect(0, 0, 960, 540), 1.0, canvas.get_width() / 960
        if self.cinema:
            area, zoom = self._lens()
            if zoom > 1.01:
                pygame.transform.scale(canvas.subsurface([round(value * k) for value in area]).copy(), canvas.get_size(), canvas)
        power, left = self.shake
        if left > 0 and k > 1:
            canvas.scroll(round(random.uniform(-power, power) * 2 * k), round(random.uniform(-power, power) * 1.5 * k))
        elif left > 0:
            canvas.blit(canvas.copy(), (random.uniform(-power, power) * 2, random.uniform(-power, power) * 1.5))
        if self.verse:
            self.verse.veil(canvas)
        final = self.final
        if final:
            light, words = final.flash(), final.banner()
            if light > 0:
                veil = pygame.Surface(canvas.get_size())
                veil.fill(WHITE)
                veil.set_alpha(int(255 * min(1.0, light)))
                canvas.blit(veil, (0, 0))
            if final.struck is not None and 0 <= final.t - final.struck < 0.9:
                t = final.t - final.struck
                x, y = self.scene.to_canvas(final.x, final.y - 84)
                ui.text(f"{data.fmt_money(final.damage)}!", ((x - area.x) * zoom, (y - area.y) * zoom - 40 * (1 - (1 - t) ** 2)),
                        round(34 + 22 * max(0, 1 - t / 0.12)), (255, 170, 60), INK, "center")
            if words:
                self._banner(ui, *words)
            if final.cheer() > 0:
                ui.text("HẠ GỤC!", (480, 118), round(56 + 40 * max(0, 1 - final.cheer() / 0.12)), (255, 214, 82), INK, "center")
            if final.stage == "daze":
                x, y = self.scene.to_canvas(final.x, final.y - final.foe.tall - 34)
                ui.text("Enter: Kết liễu!", (x, y - 4 * math.sin(self.scene.time * 9)), 24, (255, 226, 90), INK, "center")
        if self.cut > 0:
            skins.cut_in(canvas, ui, self.skin.banner(), self.cut, f"{self.boss.kind.name.upper()} CUỒNG NỘ!")
            return
        for effect in self.effects:
            if effect["kind"] == "title":
                self._banner(ui, effect["text"], "", effect["age"], (255, 150, 120))

    @staticmethod
    def _banner(ui, text: str, small: str, t: float, color) -> None:
        """Dải tên chiêu lướt ngang phía trên màn hình trong 1,6 giây."""
        if not 0 <= t < 1.6:
            return
        fade = min(1.0, t / 0.12, (1.6 - t) / 0.15)
        slide = round(-300 * max(0, 1 - t / 0.15) ** 2 + 300 * max(0, (t - 1.45) / 0.15) ** 2)
        strip = pygame.Surface((960, 58 if small else 46), pygame.SRCALPHA)
        strip.fill((16, 10, 26, 180))
        for y in (0, strip.get_height() - 2):
            pygame.draw.rect(strip, color, (0, y, 960, 2))
        strip.set_alpha(int(255 * fade))
        ui.canvas.blit(strip, (0, 60) if small else (0, 44))
        ui.text(text, (480 + slide, 81 if small else 66), 30 if small else 26, color, INK, "center")
        if small:
            ui.text(small, (480 - slide, 106), 15, WHITE, INK, "center")
