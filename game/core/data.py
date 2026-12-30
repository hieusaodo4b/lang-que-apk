"""Dữ liệu tĩnh của game: vật phẩm, cây trồng, công thức, nhiệm vụ, câu đố.

Tầng core KHÔNG import pygame, nên có thể chạy nguyên vẹn trên máy chủ.
Muốn cân bằng lại kinh tế, chỉ cần sửa các con số trong file này.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace
from functools import lru_cache

from . import wardrobe
from .quiz import QUIZ

# ---------------------------------------------------------------- hằng số
SAVE_VERSION = 1
CHEAT_MONEY = 999_999_999              # lệnh thử /tien, /gold không vượt quá số này
MAX_LEVEL = 60
NAME_MIN, NAME_MAX = 2, 14

START_THOC = 1500
START_GOLD = 5
START_ITEMS = {"seed_lua": 8, "seed_rau": 3, "moi_cau": 5}

MAX_PLOTS = 18
START_PLOTS = 6

KIOSK_COUNT = 3
KIOSK_SLOTS = (4, 6, 8)               # mỗi sạp bày được mấy món; mỗi người chỉ thuê được một sạp
KIOSK_RENT = (300, 500, 800)          # giá thuê từng sạp ở cấp 1, tăng dần theo cấp (xem kiosk_rent)
KIOSK_RENT_SECONDS = 24 * 3600        # một lần thuê kéo dài 24 giờ
KIOSK_TICK_SECONDS = 20               # chu kỳ NPC ghé mua
KIOSK_PRICE_TOP = 999_999_999         # giá đặt tự do tới mức này
KIOSK_FOLK_LIMIT = 3                  # khách trong làng không mua món đắt hơn mấy lần giá gốc
KIOSK_TAX = 10                        # thuế phần trăm, người mua trả thêm; người bán nhận đủ giá mình đặt
SHOP_SELL_RATE = 0.5                  # tiệm tạp hóa thu mua bằng 50% giá gốc

QUIZ_QUESTIONS = 3
QUIZ_SECONDS = 15
QUIZ_REVEAL = 1.4                     # thời gian hiện đáp án trước câu kế tiếp
QUIZ_COOLDOWN = 300
# người ra câu đố -> nơi ghi giờ hỏi lại. Tổ sư ba xạo thưởng Thóc và EXP, Thầy tư móm thưởng IQ
QUIZ_NPCS = {"to_su": "quiz_ready_at", "tu_mom": "iq_ready_at"}
QUIZ_REWARD_IQ = 1
IQ_EXP = (200, 100)                   # mỗi điểm IQ thêm 1/200 (0,5%) EXP, tính tối đa 100 điểm (+50%)
QUIZ_REWARD_THOC = 60
QUIZ_REWARD_EXP = 6

BAIT = "moi_cau"                      # mồi thường, mỗi lần quăng cần tốn 1 mồi (các loại khác ở BAITS)
FISH_MAP = "wharf"                    # chỉ câu được ở Bến Thuyền
FISH_BITE = (8.0, 16.0)               # chờ bao nhiêu giây thì cá cắn câu khi câu ở chỗ thường
FISH_SECONDS = 6                      # thời gian cho mỗi lượt giật cần
FISH_PAUSE = 0.6                      # nghỉ giữa hai lượt giật
FISH_MISSES = 1                       # số lần giật trượt được bỏ qua, trượt thêm là sổng cá
FISH_SLACK = 0.015                    # nới mép vùng xanh một chút để bù độ trễ khung hình
FISH_RARE = 5                         # cá mở từ cấp này trở lên là cá hiếm, mồi thơm làm chúng cắn câu nhiều hơn
MUTANT_FISH = (5, 1, 0.85, 0.9)       # cá biến dị: giá, EXP, Thóc gấp mấy; thêm mấy lượt giật; vùng xanh và nhịp vạch còn mấy phần

RECORD_THOC = 2                       # phá kỷ lục cân nặng của một loài: thưởng thêm mấy lần Thóc thưởng của con cá đó
RIVER = (56, 182, 688, 220)           # vùng xuồng đi lại được ở Bến Thuyền: x, y, rộng, cao

# Đàn cá nổi: mỗi nhóm chỗ dưới đây luôn có đúng một đàn, hết giờ thì đàn sang chỗ khác trong nhóm (xem schools)
SCHOOL_SPOTS = (((120, 300), (240, 270), (150, 374), (220, 222)), ((372, 336), (500, 372), (436, 352), (372, 222)),
                ((694, 258), (626, 226), (700, 372), (690, 316)))
SCHOOL_SECONDS = 90                   # một đàn ở lại một chỗ bao lâu
SCHOOL_REACH = 62                     # xuồng cách giữa đàn chừng này thì vẫn tính là câu trong đàn
SCHOOL_BITE, SCHOOL_RARE, SCHOOL_MUTANT = 0.6, 1.3, 1.5         # trong đàn: thời gian chờ còn mấy phần, cá hiếm và cá biến dị gấp mấy

TRAP = "lop"                          # lợp tre, đan ở Nhà HTX, kéo lên thì dùng lại được
TRAP_SECONDS = 20 * 60                # thả bao lâu thì đầy, tắt game vẫn tính
TRAP_GAP = 40                         # hai cái lợp phải cách nhau chừng này

TOWER_MAPS = tuple(f"tower{number}" for number in range(1, 9))        # các tầng Tàng Kinh Các, xem TOWER
LAIR_MAP = "lair"                        # Hang Chằn Tinh
MAZE_MAPS = tuple(f"maze{number}" for number in range(1, 13))        # 12 tầng Mê Cung, xem MAZE
MAZE_ROOM = "maze_kho"                   # Kho báu cuối Mê Cung, chỉ vào được bằng cổng đúng của tầng 12
SECRET_MAP = "maze_bian"                 # mê cung bí ẩn: bản đồ sinh ngẫu nhiên lúc bước vào nên không nằm trong MAPS, xem SECRETS
MOUND_MAP = "goma"                       # Gò Ma Đêm Trăng, xem MOUND_WAVES
VERSE_MAP = "phutu"                      # Phu Tử Trận, xem VERSE_LAYERS
ARENA_MAP = "dautruong"                  # Đấu Trường, xem BOUT_ và bout.py
MAPS = ("market", "farm", "bamboo", "orchard", "dojo", "wharf", ARENA_MAP, LAIR_MAP, *TOWER_MAPS, *MAZE_MAPS, MAZE_ROOM, MOUND_MAP, VERSE_MAP)
HUNT_MAPS = ("bamboo", "orchard", LAIR_MAP, *TOWER_MAPS, *MAZE_MAPS, MOUND_MAP, VERSE_MAP)      # khu có đánh quái: lưu ở đây thì lần sau bắt đầu từ Chợ Làng

HUNT_LEVEL = 3                        # cấp mở Bãi Tre
LAIR_LEVEL = 12                       # cấp mở Hang Chằn Tinh, nên có cấp 14 trở lên
HUNT_HP = (1000, 100)                 # máu ở cấp 1 và máu thêm mỗi cấp
HUNT_HEAL = 10                        # đồ ăn: 1 điểm `heal` là 1 Thể lực, hoặc 10 máu ở Bãi Tre
MEAL_SECONDS = 10                     # đang đánh thì ăn xong phải chờ bao lâu mới ăn tiếp được
HUNT_SAFE = 0.8                       # sau khi trúng đòn, bao lâu mới trúng đòn tiếp
HUNT_SHOT = 3                         # một cú đánh có hiệu lực trong mấy giây (đủ cho tên bay tới nơi)
HUNT_CRIT = (0.1, 1.6)                # tỉ lệ và hệ số chí mạng
BOSS_SECONDS = 600                    # Trộm Gà quay lại sau 10 phút
MUTANT_SECONDS = 180                  # quái biến dị quay lại sau 3 phút
BOSS_GOLD = 3                         # chỉ cho lần hạ đầu tiên trong ngày
LAIR_SECONDS, LAIR_GOLD = 1200, 5     # Chằn Tinh quay lại sau 20 phút, Gold cho lần hạ đầu tiên trong ngày
FORGE_BONUS = 0.2                     # mỗi bậc rèn thêm 20% sức đánh
COMBO = ((1.0, 0.75), (1.0, 0.75), (1.7, 1.5))       # ba nhát chém liên tiếp: (hệ số sức đánh, hệ số thời gian nghỉ)
COMBO_SECONDS = 1.3                   # chém tiếp trong bấy nhiêu giây thì mới tính là liên hoàn
DRAW = ((0.7, 0.9), (1.25, 1.2))      # bắn cung lúc sát bên và lúc xa hết tầm: (hệ số thời gian nghỉ, hệ số sức đánh)
BURN = (3, 0.6, 0.2)                  # tên lửa: cháy mấy nhịp, mỗi nhịp cách mấy giây, bằng bao nhiêu phần sức đánh
CHILL = (1.8, 0.5)                    # hàn khí: chậm trong mấy giây, tốc độ còn bao nhiêu phần (boss chậm bằng một nửa mức này)
QI_MAX, QI_START = 100, 40            # Nội lực: thanh riêng của mỗi trận đánh, không tốn Thể lực
QI_GAIN = {"hit": 7, "kill": 6, "hurt": 4, "pk_hit": 2, "pk_hurt": 1}            # Nội lực nhận thêm khi đánh trúng, hạ quái, trúng đòn
ART_MAX, ART_SLOTS = 5, 3             # bậc võ công cao nhất, số chiêu mang theo (phím 2, 3, 4)
ART_BONUS = 0.15                      # mỗi bậc võ công thêm 15% sức đánh của chiêu
ART_PACE = 0.6                        # kiếm, đao, rìu chậm hơn mức này thì chiêu yếu đi theo tỉ lệ
ART_PAGES = (1, 2, 3, 4)              # số trang bí kíp để luyện lên bậc 2, 3, 4, 5
BOSS_ART_HP = 0.7                     # boss còn dưới 70% máu thì tung võ công
RELIC_ODDS = 0.3                      # Các Chủ cho Thuận Thiên Kiếm

# ---- PK: người đánh người ngay trong bản đồ (duel.py, arena.py). Chợ Làng luôn là vùng an toàn; phó bản và Bến Thuyền chưa có trận chung nên chưa PK được
PK_CALM = ("farm", "dojo")                     # khu không có quái: bật PK thì mới vào thế đánh nhau
PK_MAPS = ("bamboo", "orchard", *PK_CALM)
PK_WILLING = "orchard"                         # khu có quái nhưng vẫn yên bình: chỉ đánh được người cũng đang bật PK
RIVAL = 1000                          # mục tiêu là người chơi thì mang số này cộng số của họ trong trận, nhỏ hơn là quái
PK_LEVEL, PK_GAP = 10, 10             # dưới cấp này không đánh ai và không bị ai đánh; không được đánh người thấp hơn mình quá mấy cấp
PK_SECONDS = 25                       # hai người ngang sức, đánh trúng liên tục bao lâu thì gục
PK_EDGE = (0.9, 1.11)                 # mạnh hơn hay yếu hơn thì sát thương cũng chỉ lệch trong khoảng này
PK_ART = 0.16                         # chiêu tốn Nội lực nhiều nhất lấy bao nhiêu phần máu; cũng là mức nhiều nhất của một chiêu
PK_STYLE = {"fist": 1.2, "slash": 1.02, "gust": 0.91, "arrow": 1.02, "fire": 0.86, "whip": 0.88}      # cân lại từng lối đánh (thiếu là 1), đo bằng cách cho máy đấu với máy
PK_REACH = 130                        # cung bắn người chỉ xa chừng này
PK_COMBO, PK_COVER = (3, 1.4), 0.6    # trúng mấy đòn thường trong bao lâu thì được che bấy nhiêu giây, nhiều người vây cũng không đánh dồn được
PK_BLOW = 0.07                        # hai nhát của cùng một chiêu trúng một người phải cách nhau chừng này giây
PK_CASTING = 0.5                      # đang tung võ công thì chỉ chịu bấy nhiêu phần sát thương (Khinh Công thì né hết)
PK_ROLL_REST = 2.0                    # đang đánh nhau thì lăn thưa hơn
PK_COLD = (1.8, 0.75, 4.0)            # hàn khí: chậm mấy giây, tốc độ còn bao nhiêu phần, rồi mấy giây sau mới bị lạnh lại
PK_PET, PK_PET_DOWN = 0.15, 60        # thú cưng góp bao nhiêu phần sức đánh của chủ (không kết liễu người), bị gục bao lâu
PK_HEAT, PK_STAY = 30.0, 10.0         # đánh nhau xong bao lâu mới tắt được PK (người bị đánh được trả đòn trong lúc đó), bao lâu mới rời khu được
PK_BOTS = {"de": (0.1, 0.55, 0.0), "thuong": (0.4, 0.2, 0.4), "kho": (0.75, 0.0, 1.0)}      # đối thủ máy: né kịp bao nhiêu phần, chậm tay mấy giây, có Nội lực thì tung chiêu bao nhiêu phần
PK_SHELTER = 60.0                     # vừa thua thì được che bấy nhiêu giây, tự bật PK là hết che

# ---- tổ đội (party.py)
PARTY_MAX, PARTY_ASK, PARTY_REST = 4, 30.0, 4.0      # nhiều nhất mấy người kể cả dân làng, lời mời chờ mấy giây, mời hai lần cách nhau mấy giây
BOT_ARMS = {"weapon_kiem_thep": ("Kiếm", "Áp sát mà chém, trúng 2 con."), "weapon_quat": ("Quạt", "Quạt gió đẩy lùi cả đám quái."),
            "weapon_cung": ("Cung", "Đứng xa mà bắn, bị áp sát thì lùi.")}      # bot tự tạo cầm được những món này
BOT_SKILLS = {"de": ("Tập sự", 0.2, 0.5, "Hay trúng đòn, đánh chậm tay."), "thuong": ("Thạo việc", 0.5, 0.0, "Ngang với dân làng."),
              "kho": ("Lão luyện", 0.85, 0.0, "Né gần hết đòn của boss.")}      # tên, né kịp mấy phần đòn, mỗi đòn chậm thêm mấy giây, lời tả
PRIVATE_MAPS = (LAIR_MAP, *TOWER_MAPS, *MAZE_MAPS, SECRET_MAP, MOUND_MAP, VERSE_MAP)      # phó bản: mỗi tổ một trận riêng, tổ đi hết thì lần sau quái lại đủ mặt
PARTY_MAPS = ("bamboo", "orchard", *PRIVATE_MAPS)      # khu mà dân làng trong tổ đi theo đánh cùng
# ---- Đấu Trường (bout.py): sàn đấu ở giữa, khán giả đứng quanh. Sát thương theo các số PK_ ở trên
BOUT_RING = (408, 200, 384, 240)      # khung bao quanh mặt sàn đấu (x, y, rộng, cao); sàn bo tròn bốn góc, xem field.ring_half
BOUT_SEATS = ((566, 484, 68, 92), (836, 308, 148, 56))      # hai cây cầu đá, người vừa rời sàn được đưa ra đây để xem tiếp
BOUT_MAX = 8                          # mỗi lượt nhiều nhất mấy người
BOUT_CALL, BOUT_RUSH = 12.0, 4.0      # đủ hai người thì đếm ngược bao lâu, ai cũng ghi danh rồi thì chỉ chờ thêm bấy nhiêu
BOUT_READY, BOUT_SECONDS, BOUT_END = 3.0, 180.0, 6.0      # thủ thế, một trận dài nhất, xướng tên người thắng
CHEERS, CHEER_REST = ("cuoi", "yeu", "ngac_nhien", "khoc", "gian", "buon_ngu", "xau_ho"), 1.5      # mặt cảm xúc khán giả gửi lên được, mấy giây một lần

SKILLS = {"iq": "IQ", "fame": "Danh vọng", "strength": "Sức mạnh", "archery": "Xạ tiễn", "drunken_fist": "Túy quyền"}
SKILL_MAX = 999
STRENGTH_PCT = (0.6, 2000)            # % Sức mạnh cộng dồn thêm tối đa 60% sát thương, tới 2000% thì được một nửa mức đó
STAMINA_MAX = 100                     # Thể lực tối đa ở cấp 1
STAMINA_PER_LEVEL = 10
STAMINA_SECONDS = 5                   # mỗi mấy giây hồi 1 điểm, tắt game vẫn hồi
STAMINA_COST = {"plant": 1, "craft": 1, "hunt": 5, "lair": 10, "tower": 10, "maze": 10, "goma": 10, "phutu": 10, "train": 10, "orchard": 0, "fish": 1}      # craft: mỗi món, fish: mỗi lần quăng cần
TRAIN_REST = 1.95                     # mỗi lượt tập (nâng tạ một cái, đấm bốn cú) dài chừng này giây
TRAIN_POINTS = 5                      # mỗi lượt được mấy điểm rèn luyện
TRAIN_STEP = 10                       # mấy điểm rèn luyện thì Thể lực tối đa tăng 1
# đồ tập ở Bờ Sông Luyện Võ -> % cộng cho từng chỉ số (Túy quyền còn chia cho cấp hiện có)
TRAIN = {"bag": {"drunken_fist": 15, "strength": 5}, "rack": {"strength": 15}, "dummy": {"drunken_fist": 10, "strength": 10}}
PRACTICE = {"quest": 50, "hit": 5}    # % Danh vọng khi nhận thưởng, % Xạ tiễn hoặc Túy quyền khi bắn, đấm trúng

PIG_FAR = 210                         # Vườn Quýt: người chạy xa con heo đang nổi khùng chừng này thì nó thôi đuổi

FERTILIZERS = {"phan_bon": 0.5, "phan_than": 1.0}      # bớt bao nhiêu phần thời gian còn lại
CHANNEL_COUNT = 5

SLOTS = ("face", "hair", "hat", "outfit", "bottom", "glove", "shoes", "cape", "weapon", "pet")   # món nào cũng tháo ra được
SLOT_NAMES = {"face": "Mặt", "hair": "Tóc", "outfit": "Áo", "bottom": "Quần", "glove": "Găng tay",
              "shoes": "Giày", "cape": "Cánh", "hat": "Mũ nón",
              "weapon": "Cầm tay", "pet": "Thú cưng"}


@dataclass(frozen=True)
class Item:
    id: str
    name: str
    kind: str                 # seed | crop | fish | material | consumable | cosmetic
    desc: str = ""
    buy_thoc: int = 0         # 0 = không bán ở tiệm bằng Thóc
    buy_gold: int = 0         # 0 = không bán ở tiệm bằng Gold
    value: int = 0            # giá gốc, dùng để bán lại
    level: int = 1            # cấp yêu cầu để mua
    slot: str = ""            # chỉ dùng cho cosmetic
    exp: int = 0              # EXP nhận được khi dùng (consumable)
    heal: int = 0             # Thể lực hồi được khi ăn; ở Bãi Tre hồi thêm máu gấp HUNT_HEAL lần
    full: bool = False        # áo liền quần, không mặc chung với món ở ô "bottom"

    @property
    def tradable(self) -> bool:
        return self.kind != "cosmetic" and self.value > 0


@dataclass(frozen=True)
class Crop:
    id: str
    seed: str
    produce: str
    name: str
    grow_seconds: int
    yield_min: int
    yield_max: int
    exp: int
    level: int


@dataclass(frozen=True)
class Sky:
    """Một kiểu trời ở Nông Trại. Có `word` thì cây chín đúng lúc đó có thể biến dị."""
    id: str
    name: str
    note: str
    word: str = ""            # gắn vào tên nông sản: Lúa Sấm, Lúa Vàng
    rate: int = 1             # nông sản biến dị bán giá gấp mấy
    odds: float = 0.0         # tỉ lệ biến dị
    rain: bool = False        # đang mưa: ô khô nào cũng được tưới


@dataclass(frozen=True)
class Pen:
    """Một chuồng ở Nông Trại. Chỗ đặt nằm trong client/farm_map.py."""
    id: str
    name: str
    thoc: int                 # tiền dựng chuồng
    room: int                 # nuôi được mấy con


@dataclass(frozen=True)
class Beast:
    """Một giống vật nuôi. Con nào cho trứng, sữa thì có `gives`; con nào nuôi bán thì có `sell`."""
    id: str
    name: str
    baby: str                 # tên lúc còn nhỏ
    pen: str
    level: int
    thoc: int                 # giá con giống
    grow: int                 # số giây ăn no để lớn
    food: str                 # mã trong ITEMS
    bite: int                 # một phần ăn là mấy món
    meal: int                 # một phần ăn no bao nhiêu giây
    meals: int                # ăn trước được nhiều nhất mấy phần
    exp: int                  # EXP mỗi lứa trứng, sữa, hoặc khi bán con đã lớn
    note: str
    gives: str = ""           # mã trong ITEMS
    every: int = 0            # mấy giây ăn no thì được một lứa
    amount: int = 0           # mỗi lứa được mấy món
    sell: int = 0             # giá bán khi đã lớn


@dataclass(frozen=True)
class Fish:
    """Thứ câu được ở Bến Thuyền. Cá càng hiếm thì vùng xanh càng hẹp, vạch chạy càng nhanh, phải giật nhiều lượt."""
    id: str                   # mã vật phẩm trong ITEMS
    weight: float             # độ thường gặp so với các loài khác
    exp: int
    level: int                # cấp bắt đầu câu được
    pulls: int                # số lượt giật trúng để kéo lên bờ
    zone: float               # bề rộng vùng xanh, tính theo phần của thanh lực
    period: float             # số giây vạch chạy hết một chiều
    miss: float = 0           # tỉ lệ hụt: cá rỉa mất mồi, không kịp giật
    thoc: int = 0             # tiền Thóc thưởng ngay khi kéo lên thuyền, con cá vẫn vào túi
    grams: tuple = ()         # con nhẹ nhất và nặng nhất, để trống là không cân


@dataclass(frozen=True)
class Rod:
    """Cần câu làm ở Nhà HTX. Có trong Tủ đồ là dùng được, game tự lấy cây tốt nhất."""
    id: str                   # mã trong ITEMS
    miss: float               # nhân vào tỉ lệ hụt
    mutant: float             # tỉ lệ gặp cá biến dị


@dataclass(frozen=True)
class Bait:
    id: str                   # mã trong ITEMS
    rare: float               # nhân vào độ thường gặp của cá hiếm (từ cấp FISH_RARE)
    miss: float               # nhân vào tỉ lệ hụt
    catch: int = 2            # bỏ vào lợp thì được mấy mẻ
    wait: float = 1.0         # bỏ vào lợp thì thời gian chờ còn mấy phần


@dataclass(frozen=True)
class Boat:
    """Xuồng của người chơi ở Bến Thuyền, mua rồi thì đi luôn chiếc đó."""
    id: str
    name: str
    thoc: int
    speed: float              # nhân vào tốc độ chèo
    traps: int                # thả được mấy cái lợp cùng lúc
    note: str = ""


@dataclass(frozen=True)
class Recipe:
    id: str
    result: str
    amount: int
    needs: dict = field(default_factory=dict)
    thoc: int = 0
    exp: int = 0
    level: int = 1


@dataclass(frozen=True)
class QuestDef:
    id: str
    text: str
    event: str                # tên sự kiện trong engine
    target: str               # "" = đối tượng bất kỳ
    count: int
    thoc: int
    exp: int
    gold: int = 0


@dataclass(frozen=True)
class Weapon:
    """Cách đánh của một món đồ cầm tay. Khoảng cách tính bằng pixel thế giới."""
    id: str                   # mã trong ITEMS, "" = tay không
    style: str                # fist | slash | gust | arrow | fire | whip | blade, quyết định hiệu ứng ở client
    power: int
    reach: int
    cooldown: float
    targets: int              # số quái trúng đòn tối đa
    knock: int                # đẩy lùi, số âm là kéo lại gần
    note: str
    effect: str = ""          # burn: đốt cháy, chill: làm chậm


@dataclass(frozen=True)
class Pet:
    """Cách đánh của một thú cưng. Hình ảnh và đường chạy nằm ở client/pet.py."""
    id: str                   # mã trong ITEMS
    style: str                # peck | bite | pounce | ram, quyết định dáng ra đòn ở client
    cooldown: float
    part: float               # hệ số sát thương so với mức chung của PlayerStats.get_pet_power
    crit: float               # tỉ lệ chí mạng
    targets: int              # số quái trúng đòn tối đa
    knock: int
    speed: int                # chạy nhanh bao nhiêu khi lao vào quái
    belly: int                # ăn no thì đánh liên tục được mấy phút mới đói
    body: float               # máu so với máu của một người chơi cùng cấp với nó
    foods: tuple              # món ăn được, "fish" là mọi thứ câu và bắt được dưới sông
    note: str


@dataclass(frozen=True)
class PetSkill:
    """Chiêu riêng của một thú cưng (phím R). Chọn mục tiêu và hình ảnh nằm ở client/pet.py."""
    id: str                   # mã thú cưng
    name: str
    rest: float               # số giây hồi chiêu
    reach: int                # với tới quái cách chủ bao xa
    targets: int              # số quái trúng chiêu tối đa, 0 là không cần mục tiêu
    power: float              # gấp mấy lần một đòn thường của nó, 0 là không gây sát thương
    crit: float
    luck: float               # hạ được quái bằng chiêu này thì tỉ lệ rơi đồ nhân lên bấy nhiêu
    note: str


@dataclass(frozen=True)
class Art:
    """Một chiêu võ công của người chơi, mở bằng cách rèn vũ khí. Hình ảnh nằm ở client/arts.py."""
    id: str
    name: str
    family: str               # blade: kiếm đao, bow: cung, fist: tay không, any: vũ khí nào cũng được
    forged: int               # vũ khí phải rèn tới bậc mấy (fist: cấp Túy quyền)
    qi: int                   # tốn bao nhiêu Nội lực
    rest: float               # số giây hồi chiêu
    blows: tuple              # hệ số sức đánh của từng nhát trên cùng một con
    targets: int              # số quái trúng đòn tối đa
    knock: int
    note: str
    weapon: str = ""          # chỉ món này mới mở được (tuyệt kỹ riêng)


@dataclass(frozen=True)
class Foe:
    id: str
    name: str
    hp: int
    moves: dict               # đòn đánh -> sát thương
    exp: int
    thoc: tuple               # (ít nhất, nhiều nhất)
    drops: dict               # vật phẩm -> tỉ lệ rơi
    respawn: int
    speed: int
    sight: int                # lại gần bao nhiêu thì bị đuổi
    size: int                 # bán kính thân, để tính tầm đánh
    npc: str = ""             # boss dùng chung form nhân vật, mã trong NPCS
    sheet: bool = False       # boss có tấm hình riêng assets/bosses/<mã>.png, cách xếp khung nằm trong client/beasts.py
    fly: int = 0              # bay cách mặt đất bao nhiêu pixel (chỉ để vẽ)
    grow: int = 100           # phóng hình lên bao nhiêu phần trăm (quái biến dị)
    strength: float = 0       # hạ được thì Sức mạnh cộng bấy nhiêu %
    art: str = ""             # võ công của boss, mã trong BOSS_ARTS
    poses: int = 2            # foes/<mã>.png có mấy khung: đứng, bước, rồi tới lấy đà, ra đòn, gục (nếu có 5 khung)
    coats: int = 1            # mấy màu lông, mỗi màu một hàng trong tấm hình
    tame: float = 0           # thú hiền, không tự đánh ai: mỗi lần trúng đòn mà chưa gục thì bấy nhiêu phần số lần nó quay lại đuổi cắn
    archery: float = 0        # hạ bằng cung thì Xạ tiễn cộng bấy nhiêu %

    @property
    def boss(self) -> bool:
        return bool(self.npc) or self.sheet


@dataclass(frozen=True)
class Bless:
    """Lá bùa boss phó bản mang theo, mỗi lần xuất hiện bốc một lá."""
    id: str
    name: str
    note: str
    color: tuple              # màu chữ và quầng sáng dưới chân
    hp: int = 1               # máu gấp mấy
    damage: int = 1           # sát thương gấp mấy
    dodge: float = 0          # né được mấy phần số đòn


@dataclass(frozen=True)
class Task:
    """Một việc trên Bảng năng động."""
    id: str
    text: str
    points: int               # điểm mỗi lần
    times: int                # mỗi ngày tính mấy lần


@dataclass(frozen=True)
class Ground:
    """Một khu đánh quái ngoài Tàng Kinh Các: ai cũng hồi sinh, con đứng cuối là boss."""
    map: str
    name: str
    level: int
    cost: str                 # vào khu tốn bao nhiêu Thể lực, mã trong STAMINA_COST
    foes: tuple               # chỗ đứng nằm trong bản đồ của client, cùng thứ tự
    ready: str = ""           # PlayerState ghi lúc boss quay lại ở trường nào, rỗng là khu không có boss
    day: str = ""             # và ngày gần nhất boss đã cho Gold
    gold: int = 0             # cho lần hạ đầu tiên trong ngày
    title: str = ""           # danh hiệu trao cho người hạ được boss
    relic: str = ""           # vũ khí hiếm chỉ boss này cho
    odds: float = 0.0         # tỉ lệ cho mỗi lần hạ
    alone: bool = False       # chỉ có boss: boss đi vắng thì không vào được


@dataclass(frozen=True)
class Line:
    """Một kênh của Bãi Tre: hợp với cấp nào và có bầy quái nào, con đứng cuối là boss."""
    level: int
    foes: dict                # mã quái -> số liệu ở kênh này
    herd: tuple               # chỗ đứng nằm trong bản đồ của client, cùng thứ tự


@dataclass(frozen=True)
class Floor:
    """Một tầng Tàng Kinh Các: hạ hết quái nhỏ thì boss ra, hạ boss thì cổng lên tầng sau mở."""
    map: str
    name: str
    level: int                # cấp nên có, chỉ để khuyên người chơi
    mobs: tuple               # chỗ đứng nằm trong client/tower_maps.py, cùng thứ tự
    boss: str
    helpers: int = 0          # boss còn nửa máu thì gọi lại bấy nhiêu quái nhỏ
    gift: str = "gear"        # boss cho thêm một lần mỗi ngày: gear một món trang phục, page một Trang bí kíp
    extras: int = 0           # chừa bấy nhiêu chỗ cho bóng giả của boss
    note: str = ""            # luật riêng của phòng, nhắc lúc vừa bước vào


@dataclass(frozen=True)
class MazeFloor:
    """Một tầng Mê Cung: hạ hết quái thì hai cổng cùng mở, chỉ một cổng đi tiếp."""
    map: str
    name: str
    level: int                # cấp nên có, chỉ để khuyên người chơi
    mobs: tuple               # chỗ đứng nằm trong client/maze_maps.py, cùng thứ tự
    boss: str = ""            # ra khi hết quái nhỏ
    foes: dict = field(default_factory=dict)      # mã quái -> Foe đã tính máu, sát thương của tầng này


@dataclass(frozen=True)
class Charm:
    """Một lá bùa ở Gò Ma, chỉ dùng trong đêm đó. Hình bùa tự đánh nằm ở client/charms.py."""
    id: str
    name: str
    note: str                 # {} là sức ở bậc sắp lên
    worth: tuple              # sức ở từng bậc, dài bao nhiêu là lên được bấy nhiêu bậc
    rest: float = 0.0         # bùa tự đánh: mấy giây một nhịp
    power: tuple = ()         # sát thương từng bậc, so với sức đánh mỗi giây của món mạnh nhất đang có
    targets: tuple = ()       # mỗi nhịp trúng mấy con
    reach: int = 0            # trong tầm bao xa


@dataclass(frozen=True)
class Mode:
    """Một mức độ khó của phó bản: các số nhân lên số gốc, mức Thường là 1."""
    id: str
    name: str
    hp: float                 # máu quái và boss
    damage: float             # sát thương quái và boss, kể cả võ công
    reward: float             # Thóc, Gold, EXP, nguyên liệu, tỉ lệ rơi đồ
    level: int                # cấp nên có cộng thêm bấy nhiêu
    title: bool = True        # vượt ải có được trao danh hiệu không


@dataclass(frozen=True)
class Secret:
    """Một loại mê cung bí ẩn, vào bằng lối ẩn giấu trong 12 tầng Mê Cung. Quái mạnh bằng quái của tầng có lối ẩn."""
    id: str
    name: str
    note: str                 # hiện lúc vừa bước vào
    size: tuple               # mấy ô ngang, mấy ô dọc
    open: float               # phá thêm bao nhiêu phần tường, càng cao càng trống trải
    mobs: tuple               # (quái nhỏ, quái lớn)
    ambush: int = 0           # quái nhỏ chỉ nhảy ra khi mở nhầm rương bẫy
    chests: int = 1
    seconds: int = 0          # quá chừng này giây thì bị đẩy ra, 0 là không giới hạn
    guarded: bool = False     # hạ hết quái rương mới mở
    dark: bool = False        # chỉ nhìn thấy quanh mình


@dataclass(frozen=True)
class Project:
    """Một công trình của làng: góp đủ thì dựng xong, hình trên bản đồ đổi và có một quyền lợi mãi mãi."""
    id: str
    name: str
    npc: str                  # người nhờ, mã trong NPCS
    place: str                # nơi gặp người nhờ
    map: str                  # bản đồ có công trình
    spot: tuple               # giữa công trình trên bản đồ đó, để quay cảnh dựng xong
    level: int
    needs: dict               # vật phẩm -> số lượng
    thoc: int
    exp: int
    gold: int
    ask: str                  # lời nhờ
    thanks: str
    perk: str                 # quyền lợi, ghi trong bảng góp sức
    gossip: tuple             # dân làng nhắc tới sau khi dựng xong, {name} là tên người chơi

    @property
    def wants(self) -> dict:
        """Mọi thứ phải góp, tính cả tiền (mã "thoc")."""
        return {**self.needs, "thoc": self.thoc}


@dataclass(frozen=True)
class Page:
    """Một trang của Sổ làng."""
    id: str
    name: str
    unit: str
    marks: tuple              # các mốc cần đạt
    gifts: tuple              # (Thóc, Gold) của từng mốc
    title: str                # danh hiệu khi đạt mốc cuối
    note: str                 # tính thế nào


def _index(rows):
    return {row.id: row for row in rows}


# ---------------------------------------------------------------- bùa của boss phó bản
BLESS = _index([
    Bless("mau", "Bùa Máu", "máu x2", (255, 120, 110), hp=2),
    Bless("ne", "Bùa Né", "né đòn x2", (130, 226, 255), dodge=0.3),
    Bless("luc", "Bùa Lực", "tấn công x2", (255, 190, 80), damage=2),
])
BLESS_ON = True                       # kiểm thử tắt đi để máu và sát thương của boss luôn như trong bảng


def draw_bless(rng) -> str:
    """Boss vừa xuất hiện: bốc một lá bùa."""
    return rng.choice(tuple(BLESS)) if BLESS_ON else ""


def blessed(kind: Foe, bless: str) -> Foe:
    """Con boss này sau khi mang bùa; `bless` rỗng thì giữ nguyên."""
    if not bless:
        return kind
    charm = BLESS[bless]
    return replace(kind, hp=kind.hp * charm.hp, moves={move: value * charm.damage for move, value in kind.moves.items()})


# ---------------------------------------------------------------- vật phẩm
ITEMS = _index([
    # hạt giống
    Item("seed_lua", "Hạt lúa", "seed", "Lớn trong 30 giây.", buy_thoc=10, value=5),
    Item("seed_rau", "Hạt rau muống", "seed", "Lớn trong 1 phút.", buy_thoc=18, value=9),
    Item("seed_ngo", "Hạt ngô", "seed", "Lớn trong 3 phút.", buy_thoc=35, value=17, level=2),
    Item("seed_cachua", "Hạt cà chua", "seed", "Lớn trong 8 phút.", buy_thoc=60, value=30, level=3),
    Item("seed_cucai", "Hạt củ cải", "seed", "Lớn trong 12 phút.", buy_thoc=75, value=37, level=4),
    Item("seed_ot", "Hạt ớt", "seed", "Lớn trong 20 phút.", buy_thoc=100, value=50, level=5),
    Item("seed_duahau", "Hạt dưa hấu", "seed", "Lớn trong 1 giờ.", buy_thoc=160, value=80, level=7),
    Item("seed_khoai", "Dây khoai lang", "seed", "Lớn trong 5 phút.", buy_thoc=38, value=19, level=8),
    Item("seed_khoaitay", "Mầm khoai tây", "seed", "Lớn trong 15 phút.", buy_thoc=70, value=35, level=9),
    Item("seed_lac", "Hạt đậu phộng", "seed", "Lớn trong 30 phút.", buy_thoc=80, value=40, level=10),
    Item("seed_huongduong", "Hạt hướng dương", "seed", "Lớn trong 45 phút.", buy_thoc=130, value=65, level=11),
    Item("seed_bido", "Hạt bí đỏ", "seed", "Lớn trong 2 giờ.", buy_thoc=160, value=80, level=12),
    Item("seed_mia", "Hom mía", "seed", "Lớn trong 10 phút.", buy_thoc=60, value=30, level=14),
    Item("seed_thanhlong", "Hom thanh long", "seed", "Lớn trong 4 giờ.", buy_thoc=280, value=140, level=17),
    Item("seed_sen", "Củ sen giống", "seed", "Lớn trong 8 giờ, hợp để qua đêm.", buy_thoc=400, value=200, level=20),
    # nông sản
    Item("lua", "Lúa", "crop", "Bông lúa chín vàng.", value=16),
    Item("rau", "Rau muống", "crop", "Rau xanh mướt.", value=26),
    Item("ngo", "Ngô", "crop", "Bắp ngô ngọt.", value=50),
    Item("cachua", "Cà chua", "crop", "Cà chua đỏ mọng.", value=90),
    Item("ot", "Ớt", "crop", "Cay xé lưỡi.", value=165),
    Item("duahau", "Dưa hấu", "crop", "Dưa hấu mát lạnh.", value=390),
    Item("khoai", "Khoai lang", "crop", "Khoai mật ruột vàng.", value=68),
    Item("lac", "Đậu phộng", "crop", "Củ lạc chắc hạt.", value=190),
    Item("bido", "Bí đỏ", "crop", "Trái bí tròn nặng tay.", value=540),
    Item("mia", "Mía", "crop", "Mía tím ngọt lịm.", value=132),
    Item("thanhlong", "Thanh long", "crop", "Ruột trắng hạt đen.", value=620),
    Item("sen", "Hoa sen", "crop", "Sen hồng thơm ngát.", value=800),
    Item("cucai", "Củ cải trắng", "crop", "Giòn ngọt, còn thơm mùi đất.", value=118),
    Item("khoaitay", "Khoai tây", "crop", "Vỏ mỏng, ruột vàng bở.", value=150),
    Item("huongduong", "Hướng dương", "crop", "Bông nào cũng ngóng mặt trời.", value=345),
    Item("quyt", "Quýt", "crop", "Quýt đường nhà Bá hộ, hái ở Vườn Quýt.", value=30),
    # chuồng trại, xem LIVESTOCK
    Item("trung", "Trứng gà", "crop", "Còn ấm, mới nhặt trong ổ.", value=100),
    Item("trung_nau", "Trứng nâu", "crop", "Đàn có gà trống thì mới có, bán được gấp đôi.", value=200),
    Item("sua_bo", "Sữa bò", "crop", "Bình sữa tươi vắt buổi sớm.", value=500),
    Item("sua_de", "Sữa dê", "crop", "Thơm béo, khó kiếm hơn sữa bò.", value=680),
    # cá tôm, câu ở Bến Thuyền; cá biến dị được thêm ở phần câu cá bên dưới
    Item("tep", "Tép đồng", "fish", "Nhỏ mà ngọt nước.", value=22),
    Item("ca_ro", "Cá rô đồng", "fish", "Vảy cứng, thịt thơm.", value=40),
    Item("ca_sac", "Cá sặc", "fish", "Phơi khô ăn với xoài thì hết ý.", value=60),
    Item("ca_me", "Cá mè", "fish", "Hiền lành, hay đi theo đàn.", value=90),
    Item("ca_loc", "Cá lóc", "fish", "Khỏe, quẫy rất hăng.", value=120),
    Item("ca_tre", "Cá trê", "fish", "Râu dài, da trơn tuột.", value=170),
    Item("ca_chep", "Cá chép", "fish", "Cá chép vượt vũ môn.", value=320),
    Item("ca_tai_tuong", "Cá tai tượng", "fish", "Mình dẹp như tai voi, chiên xù là nhất.", value=420),
    Item("ca_lang", "Cá lăng", "fish", "Đặc sản sông lớn.", value=620),
    Item("ca_ho", "Cá hô", "fish", "Vua cá nước ngọt, khỏe như trâu.", value=1400),
    Item("ca_chep_vang", "Cá chép vàng", "fish", "Cá của ông Táo, rất hiếm.", value=2500),
    # thứ chui vào lợp
    Item("oc_dong", "Ốc đồng", "fish", "Béo nhất vào mùa nước nổi.", value=26),
    Item("cua_dong", "Cua đồng", "fish", "Giã ra nấu bún riêu là hết sẩy.", value=44),
    Item("ca_chach", "Cá chạch", "fish", "Nhỏ dài, chui rúc dưới bùn.", value=70),
    Item("luon", "Lươn đồng", "fish", "Trơn tuột, phải cho vào giỏ ngay.", value=130),
    # nguyên liệu
    Item("lop", "Lợp tre", "material", "Thả xuống sông ở Bến Thuyền để bắt cua, ốc, lươn. Dùng lại được.", value=150),
    Item("moi_cau", "Mồi câu", "material", "Mồi trùn thường. Mỗi lần quăng cần tốn 1 mồi.", buy_thoc=10, value=4),
    Item("moi_deo", "Mồi dẻo", "material", "Dính chặt lưỡi câu: tỉ lệ hụt chỉ còn một phần ba.", buy_thoc=12, value=5),
    Item("moi_thom", "Mồi thơm", "material", "Mùi tôm rang: cá hiếm cắn câu nhiều gấp đôi.", buy_thoc=18, value=7),
    Item("dep_to_ong", "Dép tổ ong", "material", "Ai đánh rơi dưới sông thế này?", value=6),
    Item("tre", "Thân tre", "material", "Dùng để đan lát ở HTX.", buy_thoc=40, value=20),
    Item("vai", "Vải thô", "material", "Dùng để may áo ở HTX.", buy_thoc=80, value=40),
    Item("la_dong", "Lá dong", "material", "Dùng để gói bánh.", buy_thoc=25, value=12),
    Item("gao", "Gạo trắng", "material", "Xay từ lúa ở HTX.", value=60),
    Item("duong", "Đường mía", "material", "Nấu từ mía ở HTX, để làm món ngọt.", value=520),
    # nhặt được ở Bãi Tre
    Item("mang_tre", "Măng tre", "material", "Chuột đồng tha về tổ. Xào ở HTX rất ngon.", value=20),
    Item("vo_oc", "Vỏ ốc bươu", "material", "Mài ra để rèn vũ khí ở HTX.", value=24),
    Item("thit_heo_rung", "Thịt heo rừng", "material", "Heo phá vườn nào cũng có. Đem 10 phần cho Bá hộ Tèo ở Vườn Quýt đổi quà.", value=30),
    Item("nanh_heo", "Nanh heo rừng", "material", "Cứng như thép, để rèn vũ khí ở HTX.", value=60),
    Item("long_ga", "Lông gà vàng", "material", "Tang vật của Trộm Gà. Rèn vũ khí bậc cao mới cần.", buy_gold=6, value=500, level=6),
    Item("bi_kip", "Trang bí kíp", "material", "Hạ boss thì nhặt được. Đem tới Bờ Sông Luyện Võ để luyện võ công lên bậc.", buy_gold=4, level=5),
    # đồ dùng
    Item("phan_bon", "Phân bón", "consumable", "Bón cho cây: giảm nửa thời gian còn lại.",
         buy_thoc=120, value=50),
    Item("phan_than", "Phân bón thần", "consumable", "Bón một lần là cây chín ngay.", buy_gold=3, level=8),
    Item("tra_da", "Trà đá", "consumable", "Uống một ngụm tỉnh cả người.", buy_thoc=80, value=30, exp=2, heal=12),
    Item("banh_mi", "Bánh mì", "consumable", "Bánh mì thịt nóng giòn.", buy_thoc=200, value=75, exp=5, heal=30),
    Item("com_tam", "Cơm tấm", "consumable", "Cơm tấm sườn bì chả, no tới chiều.", buy_thoc=420, value=160, exp=10, heal=60),
    Item("banh_chung", "Bánh chưng", "consumable", "Ăn vào nhận 60 EXP.", value=260, exp=60, heal=60),
    Item("canh_rau", "Canh rau", "consumable", "Ăn vào nhận 20 EXP.", value=110, exp=20, heal=25),
    Item("nuoc_dua", "Nước dưa hấu", "consumable", "Uống vào nhận 150 EXP.", value=900, exp=150, heal=90),
    Item("mang_xao", "Măng xào", "consumable", "Ăn vào nhận 25 EXP.", value=180, exp=25, heal=40),
    Item("canh_chua", "Canh chua cá lóc", "consumable", "Ăn vào nhận 65 EXP.", value=470, exp=65, heal=70),
    Item("ca_nuong", "Cá lóc nướng trui", "consumable", "Ăn vào nhận 45 EXP.", value=345, exp=45, heal=45),
    Item("ca_kho", "Cá kho tộ", "consumable", "Ăn vào nhận 55 EXP.", value=390, exp=55, heal=55),
    Item("oc_xao", "Ốc xào sả ớt", "consumable", "Ăn vào nhận 45 EXP.", value=370, exp=45, heal=45),
    Item("bun_rieu", "Bún riêu cua", "consumable", "Ăn vào nhận 55 EXP.", value=400, exp=55, heal=60),
    Item("chao_luon", "Cháo lươn", "consumable", "Ăn vào nhận 65 EXP.", value=470, exp=65, heal=75),
    Item("nuoc_quyt", "Nước quýt", "consumable", "Uống vào nhận 40 EXP.", value=210, exp=40, heal=50),
    Item("khoai_nuong", "Khoai nướng", "consumable", "Ăn vào nhận 40 EXP.", value=270, exp=40, heal=35),
    Item("keo_lac", "Kẹo lạc", "consumable", "Ăn vào nhận 110 EXP.", value=840, exp=110, heal=60),
    Item("che_bido", "Chè bí đỏ", "consumable", "Ăn vào nhận 190 EXP.", value=1600, exp=190, heal=110),
    Item("nuoc_thanh_long", "Nước thanh long", "consumable", "Uống vào nhận 260 EXP.", value=2350, exp=260, heal=140),
    Item("trung_chien", "Trứng chiên", "consumable", "Ăn vào nhận 45 EXP.", value=400, exp=45, heal=45),
    Item("banh_flan", "Bánh flan", "consumable", "Ăn vào nhận 190 EXP.", value=1550, exp=190, heal=110),
    Item("cucai_kho", "Củ cải kho", "consumable", "Ăn vào nhận 60 EXP.", value=470, exp=60, heal=60),
    Item("khoaitay_chien", "Khoai tây chiên", "consumable", "Ăn vào nhận 80 EXP.", value=590, exp=80, heal=60),
    Item("huongduong_rang", "Hướng dương rang", "consumable", "Ăn vào nhận 125 EXP.", value=910, exp=125, heal=75),
    Item("che_sen", "Chè sen", "consumable", "Ăn vào nhận 350 EXP.", value=3600, exp=350, heal=200),
    # khuôn mặt, có sẵn trong tủ đồ
    Item("face_01", "Mắt xanh", "cosmetic", "Đôi mắt xanh biếc.", slot="face"),
    Item("face_02", "Mắt nâu", "cosmetic", "Đôi mắt nâu hiền.", slot="face"),
    # tóc
    Item("hair_bob_den", "Tóc bob đen", "cosmetic", "Mái tóc ngắn cúp má.", buy_thoc=600, slot="hair"),
    Item("hair_dinh_nau", "Tóc rối nâu", "cosmetic", "Bụi bặm phong trần.", buy_thoc=600, slot="hair"),
    Item("hair_dai_do", "Tóc dài đỏ", "cosmetic", "Rực rỡ giữa chợ làng.", buy_gold=6, slot="hair"),
    Item("hair_bui_den", "Tóc búi", "cosmetic", "Búi tó gọn gàng.", buy_thoc=1200, slot="hair"),
    Item("hair_hai_bim", "Tóc hai bím", "cosmetic", "Hai bím tóc hồng.", buy_gold=8, slot="hair", level=3),
    Item("hair_dai_bach_kim", "Tóc dài bạch kim", "cosmetic", "Óng ánh như sương sớm.", buy_thoc=15000, slot="hair",
         level=9),
    # trang phục
    Item("outfit_vai_nau", "Áo vải nâu", "cosmetic", "Áo quần nhà nông.", buy_thoc=500, slot="outfit", full=True),
    Item("outfit_ba_ba", "Áo bà ba đen", "cosmetic", "Kèm khăn rằn đỏ.", buy_thoc=2000, slot="outfit", full=True, level=2),
    Item("outfit_yem", "Yếm trắng", "cosmetic", "Yếm trắng dây đỏ.", buy_thoc=3500, slot="outfit", full=True, level=3),
    Item("outfit_ao_dai", "Áo dài đỏ", "cosmetic", "Áo dài ngày Tết.", buy_gold=12, slot="outfit", full=True, level=3),
    Item("outfit_tu_than", "Áo tứ thân", "cosmetic", "Chỉ may được ở HTX.", slot="outfit", full=True),
    Item("outfit_ba_ba_hong", "Áo bà ba hồng", "cosmetic", "Hồng cánh sen miền Tây.", buy_thoc=10000, slot="outfit",
         full=True, level=8),
    Item("outfit_tu_than_tim", "Áo tứ thân tím", "cosmetic", "Tím Huế mộng mơ.", buy_thoc=30000, slot="outfit",
         full=True, level=13),
    Item("outfit_ao_dai_trang", "Áo dài trắng", "cosmetic", "Tinh khôi ngày hội.", buy_thoc=80000, slot="outfit",
         full=True, level=18),
    Item("outfit_ao_dai_ngoc", "Áo dài xanh ngọc", "cosmetic", "Quà khi đạt cấp 15.", slot="outfit", full=True),
    Item("outfit_ao_dai_vang", "Áo dài hoàng kim", "cosmetic", "Quà khi đạt cấp 20.", slot="outfit", full=True),
    # mũ nón
    Item("hat_non_la", "Nón lá", "cosmetic", "Chỉ đan được ở HTX.", slot="hat"),
    Item("hat_hoa_sen", "Hoa cài tóc", "cosmetic", "Đóa hoa hồng phấn.", buy_thoc=1500, slot="hat"),
    Item("hat_noel", "Mũ Giáng Sinh", "cosmetic", "Ấm áp mùa Noel.", buy_gold=5, slot="hat"),
    Item("hat_khan_dong", "Khăn đóng", "cosmetic", "Khăn đóng truyền thống.", buy_thoc=4000, slot="hat", level=4),
    Item("hat_khan_dong_do", "Khăn đóng đỏ", "cosmetic", "Quà khi đạt cấp 10.", slot="hat"),
    Item("hat_khan_dong_tim", "Khăn đóng tím", "cosmetic", "Lụa tím viền vàng.", buy_thoc=50000, slot="hat", level=16),
    # cầm tay
    Item("weapon_cuoc", "Cuốc sắt", "cosmetic", "Bạn đồng hành nhà nông.", buy_thoc=800, slot="weapon"),
    Item("weapon_can_cau", "Cần câu tre", "cosmetic", "Làm ở HTX, có nó mới câu được cá ở Bến Thuyền.", slot="weapon"),
    Item("weapon_can_truc", "Cần trúc vàng", "cosmetic", "Trúc già dẻo dai: ít hụt cá hơn cần tre.", slot="weapon"),
    Item("weapon_can_long", "Cần Long Vương", "cosmetic", "Cần thép nạm sừng rồng, cá biến dị cũng phải cắn câu.", slot="weapon"),
    Item("weapon_cung", "Cung tre", "cosmetic", "Chỉ làm được ở HTX.", slot="weapon"),
    Item("weapon_quat", "Quạt giấy", "cosmetic", "Quạt giấy đỏ.", buy_thoc=1800, slot="weapon", level=2),
    Item("weapon_long_den", "Lồng đèn", "cosmetic", "Lồng đèn ông sao.", buy_gold=7, slot="weapon"),
    Item("weapon_kiem_tre", "Kiếm tre", "cosmetic", "Thanh kiếm đầu tiên của mọi kiếm khách.", buy_thoc=2000, slot="weapon", level=2),
    Item("weapon_cung_hoa_long", "Cung Hỏa Long", "cosmetic", "Cánh cung đầu rồng, tên bắn ra là bén lửa.", buy_thoc=9000, slot="weapon", level=4),
    Item("weapon_dao_thanh_long", "Đao Thanh Long", "cosmetic", "Lưỡi đao rồng xanh, chém tới đâu lạnh tới đó.", buy_thoc=9500, slot="weapon", level=4),
    Item("weapon_kiem_thep", "Kiếm thép", "cosmetic", "Chỉ rèn được ở HTX.", slot="weapon"),
    Item("weapon_thuan_thien", "Thuận Thiên Kiếm", "cosmetic", "Gươm báu trong Tàng Kinh Các, Các Chủ canh giữ.", slot="weapon"),
    # chín món dưới đây dùng hình của gói Thị Trấn Xì Teen, chỉ dùng cho bản demo
    Item("weapon_ma_tau", "Mã Tấu", "cosmetic", "Lưỡi cong nặng đầu, chém đâu dứt đó.", buy_thoc=14000, slot="weapon", level=6),
    Item("weapon_kiem_bach_ngan", "Kiếm Bạch Ngân", "cosmetic", "Bản kiếm dài và rộng, sáng như gương.", buy_thoc=22000, slot="weapon", level=8),
    Item("weapon_kiem_hong_ngoc", "Đoản Kiếm Hồng Ngọc", "cosmetic", "Ngắn, nhẹ, chém như mưa.", buy_thoc=32000, slot="weapon", level=10),
    Item("weapon_riu", "Rìu Chiến", "cosmetic", "Chỉ rèn được ở HTX. Rìu của Thạch Sanh chắc cũng cỡ này.", slot="weapon"),
    Item("weapon_kiem_hoang_hon", "Kiếm Hoàng Hôn", "cosmetic", "Lưỡi kiếm đỏ rực như trời chiều.", buy_thoc=60000, slot="weapon", level=14),
    Item("weapon_kiem_bang_tinh", "Kiếm Băng Tinh", "cosmetic", "Chằn Tinh giấu trong hang băng, hạ nó mới có.", slot="weapon"),
    Item("weapon_dao_hac_long", "Hắc Long Đao", "cosmetic", "Thân đen lưỡi đỏ, rút ra là gió nổi.", buy_thoc=150000, slot="weapon", level=18),
    Item("weapon_cung_go_mun", "Cung Gỗ Mun", "cosmetic", "Gỗ mun già, cứng cáp và chắc tay.", buy_thoc=24000, slot="weapon", level=8),
    Item("weapon_cung_hoang_kim", "Cung Hoàng Kim", "cosmetic", "Cánh cung vàng, bắn xa nhất làng.", buy_thoc=80000, slot="weapon", level=15),
    # bộ thử nghiệm: hình của MapleStory (Nexon), chỉ dùng cho bản demo, phải thay trước khi phát hành
    Item("face_nguyen", "Mắt nguyền", "cosmetic", "Một mắt vàng, một mắt đỏ.", slot="face"),
    Item("hair_tia_lop", "Tóc tỉa lớp", "cosmetic", "Tóc đỏ sẫm tỉa nhiều lớp.", slot="hair"),
    Item("hat_rang_ca_map", "Mũ răng cá mập", "cosmetic", "Mũ lông của thuyền trưởng.", slot="hat"),
    Item("outfit_pepe_den", "Áo Pepe đen", "cosmetic", "Áo đen viền vàng.", slot="outfit"),
    Item("bottom_hoa_nguc", "Quần hỏa ngục", "cosmetic", "Ống quần rực lửa.", slot="bottom"),
    Item("glove_freud", "Găng Freud", "cosmetic", "Găng tay đỏ nạm vàng.", slot="glove"),
    Item("shoes_huyen_bi", "Giày huyền bí", "cosmetic", "Đôi giày đỏ.", slot="shoes"),
    Item("cape_phuong_hoang", "Cánh phượng hoàng", "cosmetic", "Đôi cánh lửa rơi tàn đỏ.", slot="cape"),
    # hai bộ bán trong tiệm: cũng là hình của MapleStory (Nexon), xem BORROWED bên dưới
    Item("face_vo_tuong", "Mắt võ tướng", "cosmetic", "Ánh nhìn lạnh như thép.", buy_thoc=1000, slot="face"),
    Item("hair_chai_muot", "Tóc chải mượt", "cosmetic", "Vuốt ngược, đỏ sẫm.", buy_thoc=8000, slot="hair"),
    Item("hat_xich_bac", "Mũ xích bạc", "cosmetic", "Mũ phớt đen quấn xích.", buy_thoc=12000, slot="hat"),
    Item("outfit_ghi_le_vang", "Áo ghi-lê vàng", "cosmetic", "Thợ may viền chỉ vàng.", buy_thoc=10000, slot="outfit"),
    Item("bottom_ong_loe", "Quần ống loe xanh", "cosmetic", "Chấm bi, đi là nhún nhảy.", buy_thoc=8000, slot="bottom"),
    Item("shoes_ung_do", "Ủng lụa đỏ", "cosmetic", "Đôi ủng mềm và êm chân.", buy_thoc=8000, slot="shoes"),
    Item("cape_choang_den", "Áo choàng đen", "cosmetic", "Gấu áo rực lửa.", buy_thoc=25000, slot="cape"),
    Item("face_vo_tuong_do", "Mắt võ tướng đỏ", "cosmetic", "Đôi mắt đỏ rực.", buy_thoc=1000, slot="face"),
    Item("hair_kinesis", "Tóc Kinesis", "cosmetic", "Tóc đỏ cam bồng bềnh.", buy_thoc=15000, slot="hair"),
    Item("hat_hao_quang", "Hào quang thiên thần", "cosmetic", "Vòng sáng trên đỉnh đầu.", buy_thoc=40000, slot="hat"),
    Item("outfit_ao_chung", "Áo chùng phù thủy", "cosmetic", "Áo đen dài chấm gót.", buy_thoc=30000, slot="outfit",
         full=True),
    Item("cape_dinh_menh", "Cánh định mệnh", "cosmetic", "Đôi cánh đen vỗ trong lửa.", buy_thoc=100000, slot="cape"),
    # hai đợt hàng 284 và 106 món, xem wardrobe.py
    *(Item(key, name, "cosmetic", desc, buy_thoc=price, slot=slot, full=full)
      for key, name, slot, price, desc, full, _gear in wardrobe.rows()),
    # đồ mới làm, hình riêng của dự án
    Item("hair_vo_si", "Tóc đuôi ngựa võ sĩ", "cosmetic", "Buộc dây đỏ, gọn gàng khi ra đòn.", buy_thoc=9000, slot="hair"),
    Item("hair_bac_bom", "Tóc bờm bạc", "cosmetic", "Bồng bềnh như bờm sư tử bạc.", buy_thoc=12000, slot="hair"),
    Item("hair_lua_vang", "Tóc lửa vàng", "cosmetic", "Dựng đứng, vàng rực, dài tới gót.", buy_thoc=40000, slot="hair"),
    Item("face_khoc_nhe", "Mắt khóc nhè", "cosmetic", "Mắt tròn xoe, rưng rưng.", buy_thoc=800, slot="face"),
    Item("hat_dau_soi", "Mũ đầu sói", "cosmetic", "Trùm kín đầu, nhe nanh dọa người.", buy_thoc=25000, slot="hat"),
    Item("hat_trum_ngoc", "Khăn trùm ngọc đỏ", "cosmetic", "Khăn xanh cài vương miện nạm ngọc.", buy_thoc=15000, slot="hat"),
    Item("hat_tuong_quan", "Mão tướng quân", "cosmetic", "Mão đỏ chạm vàng, ngù lông bay phất phới.", buy_thoc=35000, slot="hat"),
    Item("hat_sung_rong", "Mão sừng rồng", "cosmetic", "Sừng rồng, dải lụa đỏ dài chấm đất.", buy_thoc=50000, slot="hat"),
    # ba bộ trang phục Việt Nam, hình riêng của dự án
    Item("hat_lac_hong", "Mũ trụ Đông Sơn", "cosmetic", "Mũ đồng hoa văn trống đồng, ngù lông đỏ rực.", buy_thoc=40000, slot="hat"),
    Item("hair_lac_hong", "Tóc mái đen", "cosmetic", "Cắt ngắn gọn gàng để đội mũ trụ.", buy_thoc=6000, slot="hair"),
    Item("outfit_lac_hong", "Chiến giáp Lạc Hồng", "cosmetic", "Giáp vảy đỏ viền đồng, thắt đai ngọc.", buy_thoc=35000, slot="outfit", full=True),
    Item("cape_lac_hong", "Áo choàng Lạc Hồng", "cosmetic", "Áo choàng đỏ viền vàng, bay phần phật.", buy_thoc=30000, slot="cape"),
    Item("weapon_thuong_lac_hong", "Thương Lạc Hồng", "cosmetic", "Mũi bạc tua đỏ, giữ bờ cõi từ thuở dựng nước.", buy_thoc=40000, slot="weapon", level=12),
    Item("hat_ngoc_sen", "Khăn đóng Ngọc Sen", "cosmetic", "Gấm đỏ thêu vàng, đội đi hội làng.", buy_thoc=18000, slot="hat"),
    Item("hair_ngoc_sen", "Tóc trâm ngọc", "cosmetic", "Tóc đen cài trâm ngọc bích.", buy_thoc=12000, slot="hair"),
    Item("outfit_ngoc_sen", "Áo dài gấm Ngọc Sen", "cosmetic", "Áo dài ngọc lam thêu sen vàng.", buy_thoc=32000, slot="outfit", full=True),
    Item("weapon_quat_ngoc_sen", "Quạt Ngọc Sen", "cosmetic", "Quạt xếp giấy trắng vẽ hoa sen.", buy_thoc=16000, slot="weapon", level=6),
    Item("hat_lan_su", "Mũ Đầu Lân", "cosmetic", "Đầu lân viền lông trắng, hai chuông vàng.", buy_thoc=45000, slot="hat"),
    Item("hair_lan_su", "Tóc nâu ngắn", "cosmetic", "Gọn nhẹ, hợp người hay chạy nhảy.", buy_thoc=5000, slot="hair"),
    Item("outfit_lan_su", "Áo gấm Khai Xuân", "cosmetic", "Áo gấm Tết đỏ vàng, thắt đai ngọc bích.", buy_thoc=30000, slot="outfit", full=True),
    Item("weapon_den_lan_su", "Đèn lồng Khai Xuân", "cosmetic", "Đèn lồng đỏ treo ngày Tết.", buy_thoc=20000, slot="weapon", level=8),
    # thú cưng
    Item("pet_ga", "Gà con", "cosmetic", "Chíp chíp theo sau.", buy_thoc=2500, slot="pet", level=2),
    Item("pet_cho", "Chó vàng", "cosmetic", "Trung thành giữ nhà.", buy_gold=10, slot="pet"),
    Item("pet_meo", "Mèo mướp", "cosmetic", "Hay ngủ nướng.", buy_gold=10, slot="pet"),
    Item("pet_nghe", "Nghé con", "cosmetic", "Con trâu là đầu cơ nghiệp.", buy_gold=20, slot="pet", level=5),
])

# Xóa bộ thử nghiệm: bỏ 8 dòng ở trên, bỏ bảng này và xóa các PNG cùng tên trong assets/.
TRIAL_LOOK = {"face": "face_nguyen", "hair": "hair_tia_lop", "hat": "hat_rang_ca_map", "outfit": "outfit_pepe_den",
              "bottom": "bottom_hoa_nguc", "glove": "glove_freud", "shoes": "shoes_huyen_bi",
              "cape": "cape_phuong_hoang"}
# Mọi món lấy hình của game khác (MapleStory của Nexon, đợt 106 món là Thị Trấn Xì Teen): phải thay PNG hoặc gỡ dòng tương ứng trước khi phát hành.
BORROWED = (*TRIAL_LOOK.values(),
            "face_vo_tuong", "hair_chai_muot", "hat_xich_bac", "outfit_ghi_le_vang", "bottom_ong_loe", "shoes_ung_do",
            "cape_choang_den", "face_vo_tuong_do", "hair_kinesis", "hat_hao_quang", "outfit_ao_chung", "cape_dinh_menh",
            *(row[0] for row in wardrobe.rows()))
# Vũ khí trong ARMORY cũng là hình mượn (Thị Trấn Xì Teen), trừ Thương Lạc Hồng.
DEFAULT_WARDROBE = ("face_01", "face_02", "hair_bob_den", "hair_dinh_nau", "outfit_vai_nau",
                    *TRIAL_LOOK.values())
DEFAULT_EQUIPPED = {slot: "" for slot in SLOTS}     # nhân vật nguyên bản, chưa mặc gì

RELIC = "weapon_thuan_thien"          # chỉ Các Chủ mới có, không nằm trong quà ngẫu nhiên của boss khác

ARMORY = ("weapon_ma_tau", "weapon_kiem_bach_ngan", "weapon_kiem_hong_ngoc", "weapon_riu", "weapon_kiem_hoang_hon", "weapon_kiem_bang_tinh",
          "weapon_dao_hac_long", "weapon_cung_go_mun", "weapon_cung_hoang_kim", "weapon_thuong_lac_hong")      # phải tự mua, rèn hoặc săn: boss Tàng Kinh Các không cho
# Mỗi nhóm hàng bán ở một nơi: goods ở Chợ Làng, seed ở Nông Trại, fashion ở Bờ Sông Luyện Võ, fishing ở Bến Thuyền.
def shelves() -> dict[str, list[str]]:
    """Xếp hàng lên bốn tiệm. Món nào có giá mua thì mới bán; Bảng giá trong Xưởng hình đổi giá xong sẽ xếp lại."""
    sold = [i for i in ITEMS.values() if i.buy_thoc or i.buy_gold]
    return {"seed": [i.id for i in sold if i.kind == "seed"],
            "goods": [i.id for i in sold if i.kind in ("material", "consumable") and not i.id.startswith("moi_")],
            "fishing": [i.id for i in sold if i.id.startswith("moi_")],
            "fashion": [i.id for i in sold if i.kind == "cosmetic"]}


SHOP_TABS = shelves()
VIET = tuple(key for key in ITEMS if key.endswith(("_lac_hong", "_ngoc_sen", "_lan_su")))      # ba bộ trang phục Việt Nam
NEW_ARRIVALS = (*VIET, *(key for key in ARMORY if ITEMS[key].buy_thoc and key not in VIET), *wardrobe.fresh())        # nhóm "Mới về" trong Cửa hàng quần áo, xếp đúng thứ tự này

# ---------------------------------------------------------------- chỉ số từ trang bị
GEAR_STATS = ("bonus_attack", "bonus_defense", "luxury", "luck", "work_speed")
GEAR_NAMES = ("Tấn công", "P.thủ", "Sang trọng", "May mắn", "Tốc độ")
FORGE_GEAR = (1, 2)                   # mỗi bậc rèn thêm bao nhiêu Tấn công, Phòng thủ
GEAR = {                              # (Tấn công, Phòng thủ, Sang trọng, May mắn, Tốc độ); chỉ vũ khí có hai số đầu
    "face_01": (0, 0, 1, 1, 0), "face_02": (0, 0, 1, 0, 1),
    "hair_bob_den": (0, 0, 2, 0, 0), "hair_dinh_nau": (0, 0, 2, 0, 0), "hair_dai_do": (0, 0, 12, 1, 0),
    "hair_bui_den": (0, 0, 4, 0, 1), "hair_hai_bim": (0, 0, 14, 2, 0), "hair_dai_bach_kim": (0, 0, 20, 3, 0),
    "outfit_vai_nau": (0, 0, 1, 0, 2), "outfit_ba_ba": (0, 0, 6, 0, 4), "outfit_yem": (0, 0, 10, 3, 0),
    "outfit_ao_dai": (0, 0, 20, 3, 0), "outfit_tu_than": (0, 0, 16, 2, 3), "outfit_ba_ba_hong": (0, 0, 14, 0, 6),
    "outfit_tu_than_tim": (0, 0, 28, 4, 4), "outfit_ao_dai_ngoc": (0, 0, 32, 5, 3),
    "outfit_ao_dai_trang": (0, 0, 45, 6, 3), "outfit_ao_dai_vang": (0, 0, 60, 8, 5),
    "hat_non_la": (0, 0, 4, 0, 5), "hat_hoa_sen": (0, 0, 8, 3, 0), "hat_noel": (0, 0, 10, 4, 0),
    "hat_khan_dong": (0, 0, 10, 0, 1), "hat_khan_dong_do": (0, 0, 16, 2, 1), "hat_khan_dong_tim": (0, 0, 30, 3, 0),
    "weapon_cuoc": (3, 3, 1, 0, 6), "weapon_can_cau": (1, 2, 2, 4, 0), "weapon_can_truc": (2, 3, 8, 6, 0), "weapon_can_long": (4, 5, 24, 9, 0), "weapon_cung": (3, 2, 4, 0, 5),
    "weapon_quat": (1, 6, 8, 1, 0), "weapon_long_den": (4, 4, 12, 3, 0),
    "weapon_kiem_tre": (3, 3, 3, 0, 0), "weapon_kiem_thep": (6, 5, 10, 0, 0), "weapon_thuan_thien": (12, 8, 40, 5, 0),
    "weapon_cung_hoa_long": (6, 3, 18, 2, 8), "weapon_dao_thanh_long": (7, 6, 18, 2, 0),
    "weapon_ma_tau": (6, 5, 14, 0, 0), "weapon_kiem_bach_ngan": (7, 6, 20, 1, 0), "weapon_kiem_hong_ngoc": (6, 4, 24, 3, 3), "weapon_riu": (8, 7, 18, 0, 0),
    "weapon_kiem_hoang_hon": (5, 7, 32, 3, 0), "weapon_kiem_bang_tinh": (9, 8, 34, 4, 0), "weapon_dao_hac_long": (9, 7, 38, 3, 0),
    "weapon_cung_go_mun": (7, 3, 20, 0, 6), "weapon_cung_hoang_kim": (9, 4, 34, 4, 9),
    "face_nguyen": (0, 0, 6, 1, 0), "hair_tia_lop": (0, 0, 6, 0, 0), "hat_rang_ca_map": (0, 0, 8, 0, 0),
    "outfit_pepe_den": (0, 0, 8, 0, 0), "bottom_hoa_nguc": (0, 0, 6, 0, 0), "glove_freud": (0, 0, 6, 0, 0),
    "shoes_huyen_bi": (0, 0, 6, 0, 1), "cape_phuong_hoang": (0, 0, 15, 1, 0),
    "face_vo_tuong": (0, 0, 3, 0, 1), "hair_chai_muot": (0, 0, 12, 0, 1), "hat_xich_bac": (0, 0, 16, 0, 2),
    "outfit_ghi_le_vang": (0, 0, 10, 0, 4), "bottom_ong_loe": (0, 0, 8, 0, 3), "shoes_ung_do": (0, 0, 8, 0, 4),
    "cape_choang_den": (0, 0, 24, 2, 2),
    "face_vo_tuong_do": (0, 0, 3, 1, 0), "hair_kinesis": (0, 0, 20, 2, 1), "hat_hao_quang": (0, 0, 28, 5, 0),
    "outfit_ao_chung": (0, 0, 28, 6, 2), "cape_dinh_menh": (0, 0, 50, 6, 0),
    "hair_vo_si": (0, 0, 15, 1, 1), "hair_bac_bom": (0, 0, 18, 1, 1), "hair_lua_vang": (0, 0, 32, 5, 1), "face_khoc_nhe": (0, 0, 3, 1, 0),
    "hat_dau_soi": (0, 0, 25, 3, 1), "hat_trum_ngoc": (0, 0, 20, 1, 1), "hat_tuong_quan": (0, 0, 30, 4, 1), "hat_sung_rong": (0, 0, 36, 6, 1),
    "hat_lac_hong": (0, 0, 32, 4, 1), "hair_lac_hong": (0, 0, 11, 0, 1), "outfit_lac_hong": (0, 0, 30, 5, 3), "cape_lac_hong": (0, 0, 26, 2, 2),
    "weapon_thuong_lac_hong": (8, 7, 26, 1, 0),
    "hat_ngoc_sen": (0, 0, 22, 2, 1), "hair_ngoc_sen": (0, 0, 18, 1, 1), "outfit_ngoc_sen": (0, 0, 29, 6, 2), "weapon_quat_ngoc_sen": (2, 6, 16, 2, 0),
    "hat_lan_su": (0, 0, 34, 5, 1), "hair_lan_su": (0, 0, 10, 0, 1), "outfit_lan_su": (0, 0, 28, 6, 2), "weapon_den_lan_su": (4, 5, 18, 3, 0),
    "pet_ga": (0, 0, 3, 4, 2), "pet_cho": (0, 0, 8, 3, 2), "pet_meo": (0, 0, 6, 8, 0), "pet_nghe": (0, 0, 8, 0, 10),
    **{row[0]: row[-1] for row in wardrobe.rows()},
}

# (cần đạt, tên) xếp từ thấp tới cao
TITLES = ((0, "Dân làng mới"), (10_000, "Nông dân chăm chỉ"), (100_000, "Phú nông"), (1_000_000, "Bá hộ"),
          (10_000_000, "Đại gia thứ thiệt"))
ALCHEMY_RANKS = ((0, "Luyện kim tập sự"), (3, "Luyện kim sơ cấp"), (8, "Luyện kim trung cấp"),
                 (15, "Luyện kim cao cấp"), (25, "Luyện kim đại sư"))      # số lần chế tạo trang bị và rèn vũ khí
ALCHEMY_CUT = 0.05                    # mỗi bậc nghề bớt bấy nhiêu công thợ khi chế tạo trang bị, rèn vũ khí

# ---------------------------------------------------------------- NPC
@dataclass(frozen=True)
class Npc:
    """NPC và boss dùng chung form nhân vật với người chơi, chỉ khác bộ đồ đang mặc.

    `look` có cùng các ô với PlayerState.equipped, ghép được cả đồ riêng của NPC lẫn đồ trong tiệm.
    """
    id: str
    name: str
    look: dict


# Đồ có đuôi _m<số> và đồ của Tiên Nữ là hình của MapleStory (Nexon), phải thay trước khi phát hành.
NPCS = _index([
    Npc("to_su", "Tổ sư ba xạo", {"face": "face_to_su", "hair": "hair_to_su", "hat": "hat_to_su",
                                  "outfit": "outfit_m1054013", "shoes": "shoes_m1072291", "weapon": "weapon_m1382109"}),
    Npc("nam_no", "Năm nổ", {"face": "face_nam_no", "hat": "hat_m1003807", "outfit": "outfit_m1042192",
                             "bottom": "bottom_m1061144", "glove": "glove_m1082231", "shoes": "shoes_m1072498"}),
    Npc("trom_ga", "Trộm Gà", {"face": "face_trom_ga", "hat": "hat_trom_ga", "outfit": "outfit_m1042126",
                               "bottom": "bottom_m1062082", "glove": "glove_m1082591", "shoes": "shoes_m1073627",
                               "cape": "cape_m1103333", "weapon": "weapon_bao_ga"}),
    Npc("ba_ho", "Bá hộ Tèo", {"face": "face_ba_ho", "hat": "hat_ba_ho", "outfit": "outfit_m1054371",
                               "glove": "glove_m1082231", "shoes": "shoes_m1072693", "weapon": "weapon_ba_ho"}),
    Npc("tu_mom", "Thầy tư móm", {"face": "face_tu_mom", "hair": "hair_tu_mom", "hat": "hat_tu_mom",
                                  "outfit": "outfit_m1053602", "shoes": "shoes_m1073964"}),
    Npc("hoc_tro", "Học trò", {"face": "face_02", "hair": "hair_hoc_tro", "outfit": "outfit_m1040051",
                               "bottom": "bottom_m1062050", "shoes": "shoes_m1072191"}),
    Npc("trong_tai", "Trọng tài Tám Còi", {"face": "face_01", "hair": "hair_dinh_nau", "hat": "hat_khan_dong_do", "outfit": "outfit_ba_ba",
                                           "shoes": "shoes_m1072291"}),      # Đấu Trường
    Npc("chu_tieu", "Chú Tiểu Ngủ Gật", {"face": "face_chu_tieu", "outfit": "outfit_chu_tieu", "weapon": "weapon_choi"}),
    Npc("ba_lao_den", "Bà Lão Thắp Đèn", {"face": "face_ba_lao", "hair": "hair_ba_lao", "outfit": "outfit_ba_lao",
                                          "weapon": "weapon_long_den"}),
    Npc("do_nho", "Đồ Nho Mực Đen", {"face": "face_do_nho", "hair": "hair_bui_den", "hat": "hat_do_nho",
                                     "outfit": "outfit_do_nho", "weapon": "weapon_but"}),
    Npc("dong_nhan", "Đồng Nhân", {"face": "face_dong_nhan", "outfit": "outfit_dong_nhan", "weapon": "weapon_con"}),
    Npc("cac_chu", "Các Chủ", {"face": "face_cac_chu", "hair": "hair_to_su", "hat": "hat_cac_chu",
                               "outfit": "outfit_cac_chu", "weapon": "weapon_kinh"}),
    Npc("ba_chua_dao", "Bà Chúa Đào", {"face": "face_m51508", "hair": "hair_m38142", "outfit": "outfit_m1050703", "shoes": "shoes_m1073056",
                                       "cape": "cape_m1103013", "weapon": "weapon_m1302157"}),
    Npc("bong_guong", "Bóng Trong Gương", {"face": "face_m22211", "hair": "hair_dinh_nau", "hat": "hat_non_la", "outfit": "outfit_ba_ba",
                                           "weapon": "weapon_kiem_tre"}),      # vào trận thì mặc đồ của người đánh nó, xem rules.Mirrors
    Npc("ong_tu", "Ông Từ Giữ Chuông", {"face": "face_to_su", "hat": "hat_khan_dong_do", "outfit": "outfit_chu_tieu", "shoes": "shoes_m1072291",
                                        "weapon": "weapon_m1322213"}),
    Npc("thay_do", "Thầy Đồ", {"face": "face_thay_do", "hair": "hair_thay_do", "hat": "hat_thay_do",
                               "outfit": "outfit_thay_do", "shoes": "shoes_m1072291", "weapon": "weapon_quat_nan"}),
    Npc("tien_nu", "Tiên Nữ", {"face": "face_tien_nu", "hair": "hair_m37060", "hat": "hat_m1007210",
                               "outfit": "outfit_m1051703", "shoes": "shoes_m1070089", "cape": "cape_lua_tien",
                               "weapon": "weapon_truong_tien"}),
])

# Dân làng dạo chợ: mỗi người một bộ đồ riêng, gặp ở kênh nào cũng mặc như vậy.
FOLK = {
    "Tí Sún": {"face": "face_m56493", "hair": "hair_m30310", "outfit": "outfit_m1042202", "bottom": "bottom_m1062028",
               "shoes": "shoes_m1072843", "weapon": "weapon_m1302157", "pet": "pet_ga"},
    "Bé Lúa": {"face": "face_m27544", "hair": "hair_m38142", "outfit": "outfit_m1051650", "shoes": "shoes_m1074391"},
    "Tư Ruộng": {"face": "face_01", "hair": "hair_m46312", "hat": "hat_non_la", "outfit": "outfit_ba_ba",
                 "weapon": "weapon_m1322010", "shoes": "shoes_m1072291"},
    "Út Mận": {"face": "face_m28388", "hair": "hair_m64431", "outfit": "outfit_m1042153", "bottom": "bottom_m1061065",
               "shoes": "shoes_m1072136"},
    "Cô Ba": {"face": "face_m25147", "hair": "hair_bui_den", "hat": "hat_hoa_sen", "outfit": "outfit_ao_dai",
              "weapon": "weapon_quat", "shoes": "shoes_m1071157"},
    "Hai Lúa": {"face": "face_m58055", "hair": "hair_m40777", "hat": "hat_non_la", "outfit": "outfit_m1053058",
                "weapon": "weapon_cuoc", "shoes": "shoes_m1072498", "pet": "pet_cho"},
    "Sáu Đò": {"face": "face_m58411", "hair": "hair_m45167", "hat": "hat_m1003353", "outfit": "outfit_m1042077",
               "bottom": "bottom_m1060116", "shoes": "shoes_m1072843", "weapon": "weapon_can_cau"},
    "Bảy Tre": {"face": "face_m54346", "hair": "hair_m36787", "outfit": "outfit_m1042000", "bottom": "bottom_m1061144",
                "shoes": "shoes_m1073627"},
    "Mai Mơ": {"face": "face_m50741", "hair": "hair_m37701", "outfit": "outfit_m1051884", "shoes": "shoes_m1073056"},
    "Chị Đào": {"face": "face_m21255", "hair": "hair_m60823", "outfit": "outfit_ba_ba_hong", "shoes": "shoes_m1071031"},
    "Cu Tèo": {"face": "face_m53854", "hair": "hair_m60552", "hat": "hat_m1006005", "outfit": "outfit_m1052061",
               "shoes": "shoes_m1072191"},
    "Năm Cua": {"face": "face_m22211", "hair": "hair_m63677", "hat": "hat_m1002501", "outfit": "outfit_m1042092",
                "bottom": "bottom_m1062097", "shoes": "shoes_m1073637"},
    "Thị Nở": {"face": "face_m51508", "hair": "hair_m34010", "outfit": "outfit_yem", "shoes": "shoes_m1072469",
               "glove": "glove_m1082312"},
    "Lan Đột": {"face": "face_m24136", "hair": "hair_m32315", "hat": "hat_non_la", "outfit": "outfit_tu_than",
                "shoes": "shoes_m1070089"},
    "Chín Dừa": {"face": "face_m26025", "hair": "hair_m63720", "outfit": "outfit_m1040200", "bottom": "bottom_m1060103",
                 "shoes": "shoes_m1072843"},
}


def folk_here(map_id: str, channel: int) -> tuple:
    """Tên những dân làng đang dạo ở khu này, mỗi kênh một nhóm."""
    return tuple(random.Random(channel * 101).sample(tuple(FOLK), 4 + channel % 3)) if map_id in ("market", FISH_MAP) else ()

# ---------------------------------------------------------------- cây trồng
CROPS = _index([
    Crop("lua", "seed_lua", "lua", "Lúa", 30, 2, 3, 6, 1),
    Crop("rau", "seed_rau", "rau", "Rau muống", 60, 2, 4, 10, 1),
    Crop("ngo", "seed_ngo", "ngo", "Ngô", 180, 2, 4, 22, 2),
    Crop("cachua", "seed_cachua", "cachua", "Cà chua", 480, 3, 4, 45, 3),
    Crop("cucai", "seed_cucai", "cucai", "Củ cải trắng", 720, 3, 4, 60, 4),
    Crop("ot", "seed_ot", "ot", "Ớt", 1200, 3, 4, 90, 5),
    Crop("duahau", "seed_duahau", "duahau", "Dưa hấu", 3600, 2, 3, 200, 7),
    Crop("khoai", "seed_khoai", "khoai", "Khoai lang", 300, 3, 4, 34, 8),
    Crop("khoaitay", "seed_khoaitay", "khoaitay", "Khoai tây", 900, 3, 4, 78, 9),
    Crop("lac", "seed_lac", "lac", "Đậu phộng", 1800, 3, 5, 130, 10),
    Crop("huongduong", "seed_huongduong", "huongduong", "Hướng dương", 2700, 2, 4, 175, 11),
    Crop("bido", "seed_bido", "bido", "Bí đỏ", 7200, 2, 3, 280, 12),
    Crop("mia", "seed_mia", "mia", "Mía", 600, 3, 4, 60, 14),
    Crop("thanhlong", "seed_thanhlong", "thanhlong", "Thanh long", 14400, 3, 4, 420, 17),
    Crop("sen", "seed_sen", "sen", "Sen hồng", 28800, 3, 5, 650, 20),
])
SEED_TO_CROP = {c.seed: c.id for c in CROPS.values()}

# ---- Trời Làng: thời tiết ở Nông Trại, chỉ phụ thuộc giờ nên engine và client tự tính ra cùng một kết quả.
SKIES = _index([
    Sky("nang", "Nắng đẹp", "Trời quang, không có gì lạ."),
    Sky("mua", "Mưa", "Mưa tưới giúp mọi ô đất khô.", rain=True),
    Sky("giong", "Giông", "Mưa tưới giúp mọi ô đất khô. Cây chín lúc này có thể hóa cây Sấm, bán giá gấp 3.", "Sấm", 3, 0.3, True),
    Sky("suong", "Sương mù", "Cây chín lúc này có thể hóa cây Sương, bán giá gấp 2.", "Sương", 2, 0.35),
    Sky("trang", "Trăng rằm", "Cây chín lúc này có thể hóa cây Vàng, bán giá gấp 5.", "Vàng", 5, 0.25),
])
SKY_SECONDS = 600                     # bao lâu đổi trời một lần
SKY_SOON = 120                        # sắp tới trời gây biến dị thì nhắc trước bấy nhiêu giây
SKY_BAG = ("nang",) * 4 + ("mua",) * 3 + ("giong",) * 2 + ("suong",) * 2 + ("trang",)      # cứ 12 lượt (2 giờ) thì mỗi kiểu trời tới đúng bấy nhiêu lần
MUTANT_CROPS = {f"{crop.produce}_{sky.id}": (crop.produce, sky.id) for sky in SKIES.values() if sky.word for crop in CROPS.values()}      # mã nông sản biến dị -> (nông sản gốc, kiểu trời)
ITEMS.update({new: Item(new, f"{ITEMS[old].name} {SKIES[sky].word}", "crop", f"Chín đúng lúc {SKIES[sky].name.lower()}, bán giá gấp {SKIES[sky].rate}.", value=ITEMS[old].value * SKIES[sky].rate)
              for new, (old, sky) in MUTANT_CROPS.items()})


@lru_cache(maxsize=256)
def _sky_order(lap: int) -> tuple:
    return tuple(random.Random(lap).sample(SKY_BAG, len(SKY_BAG)))


def skies(now: float, count: int = 1) -> list[tuple]:
    """Trời lúc `now` và những lượt kế tiếp: (kiểu trời, bắt đầu lúc nào)."""
    first = int(now // SKY_SECONDS)
    return [(SKIES[_sky_order(turn // len(SKY_BAG))[turn % len(SKY_BAG)]], turn * SKY_SECONDS) for turn in range(first, first + count)]


# ---- 12 con giáp: mỗi canh một con, có người trong làng giữ linh phù của con đó thì cả làng được hưởng bùa.
@dataclass(frozen=True)
class Sign:
    id: str
    hour: str                 # tên canh
    animal: str
    words: str                # bùa làm gì; {part} là phần trăm, {times} là gấp mấy
    share: float              # cả làng được chừng này
    own: float                # người có linh phù được chừng này
    gold: int = 80

    def note(self, mine: bool = False) -> str:
        value = self.own if mine else self.share
        return self.words.format(part=f"{value:.0%}", times=f"{1 + value:g}".replace(".", ","))


SIGNS = _index([
    Sign("chuot", "Tý", "Chuột", "Thóc từ quái +{part}", 0.3, 0.45),
    Sign("trau", "Sửu", "Trâu", "Thu hoạch cây +{part}", 0.25, 0.37),
    Sign("ho", "Dần", "Hổ", "Đánh quái mạnh +{part}", 0.2, 0.3),
    Sign("meo", "Mão", "Mèo", "Cá cắn câu nhanh +{part}", 0.3, 0.45),
    Sign("rong", "Thìn", "Rồng", "EXP +{part}", 0.3, 0.45, 150),
    Sign("ran", "Tỵ", "Rắn", "Tỉ lệ rơi đồ x{times}", 0.5, 0.75),
    Sign("ngua", "Ngọ", "Ngựa", "Chạy nhanh +{part}", 0.15, 0.22),
    Sign("de", "Mùi", "Dê", "Thể lực hồi nhanh x{times}", 1.0, 1.5),
    Sign("khi", "Thân", "Khỉ", "Chí mạng +{part}", 0.1, 0.15),
    Sign("ga", "Dậu", "Gà", "Trứng, sữa ra nhanh +{part}", 0.3, 0.45),
    Sign("cho", "Tuất", "Chó", "Thú cưng đánh mạnh +{part}", 0.3, 0.45),
    Sign("heo", "Hợi", "Heo", "Trúng đòn nhẹ đi {part}", 0.2, 0.3),
])
SIGN_SECONDS = 600                    # một canh dài bao lâu
SIGN_ODDS = (0.002, 0.005)            # tỉ lệ rơi linh phù: boss thường, boss cuối phó bản
LAST_BOSSES = ("cac_chu", "mieu_tinh", "vua_xuong", "trang_chuot")      # boss cuối phó bản; boss tầng trên cùng của Tàng Kinh Các cũng tính


def sign_at(now: float) -> tuple:
    """Canh lúc `now`: (con giáp, canh còn mấy giây). Tính thẳng từ đồng hồ nên máy nào cũng ra như nhau."""
    turn, gone = divmod(now, SIGN_SECONDS)
    return list(SIGNS.values())[int(turn) % len(SIGNS)], SIGN_SECONDS - gone


def rain_since(start: float, now: float) -> float | None:
    """Từ `start` tới `now`, trời có mưa thì hạt đầu tiên rơi lúc nào."""
    if start > now:
        return None
    turns = min(int(now // SKY_SECONDS) - int(start // SKY_SECONDS) + 1, 2 * len(SKY_BAG))      # hai vòng thì chắc chắn có mưa
    return next((max(start, begin) for sky, begin in skies(start, turns) if sky.rain), None)


@lru_cache(maxsize=512)
def mutation(crop: str, planted_at: float, ready_at: float, shift: float = 0.0) -> str:
    """Cây này chín thì hóa giống gì: mã kiểu trời, rỗng là cây thường. Gieo xúc xắc theo giờ gieo và giờ chín nên thoát game vào lại cũng không đổi."""
    sky = skies(ready_at + shift)[0][0]
    return sky.id if sky.word and random.Random(f"{crop} {planted_at!r} {ready_at!r}").random() < sky.odds else ""


def root_item(key: str) -> tuple[str, int]:
    """(món gốc, giá gấp mấy) của cá và nông sản biến dị; món thường thì chính là nó."""
    if key in MUTANT_CROPS:
        root, sky = MUTANT_CROPS[key]
        return root, SKIES[sky].rate
    return (MUTANTS[key], MUTANT_FISH[0]) if key in MUTANTS else (key, 1)


# ---------------------------------------------------------------- câu cá
FISH = _index([
    Fish("tep", 24, 5, 1, 1, 0.30, 1.20, 0.05, 2),
    Fish("ca_ro", 34, 8, 1, 1, 0.28, 1.10, 0.05, 6, (100, 500)),
    Fish("ca_sac", 24, 11, 2, 1, 0.26, 1.05, 0.08, 9, (80, 300)),
    Fish("ca_me", 18, 15, 3, 2, 0.26, 1.05, 0.10, 14, (500, 2500)),
    Fish("ca_loc", 14, 18, 3, 2, 0.24, 1.00, 0.12, 18, (400, 3000)),
    Fish("ca_tre", 7, 26, 5, 2, 0.22, 0.95, 0.15, 26, (400, 3500)),
    Fish("ca_chep", 3, 45, 8, 3, 0.20, 0.90, 0.18, 48, (800, 6000)),
    Fish("ca_tai_tuong", 1.8, 58, 10, 3, 0.19, 0.85, 0.20, 64, (1000, 5000)),
    Fish("ca_lang", 1.2, 80, 12, 3, 0.18, 0.80, 0.22, 95, (2000, 15000)),
    Fish("ca_ho", 0.4, 150, 15, 4, 0.17, 0.78, 0.26, 210, (8000, 90000)),
    Fish("ca_chep_vang", 0.25, 200, 10, 4, 0.16, 0.75, 0.30, 380, (1000, 8000)),
    Fish("dep_to_ong", 8, 1, 1, 1, 0.34, 1.30),
])
FISH_BOOK = tuple(key for key in FISH if key.startswith("ca_"))         # mười loài ghi trong Sổ cá
MUTANT = "_bd"                                                          # đuôi mã của cá biến dị
MUTANTS = {f"{key}{MUTANT}": key for key in FISH_BOOK}                   # mã cá biến dị -> loài gốc
ITEMS.update({new: Item(new, f"{ITEMS[old].name} biến dị", "fish", "Vảy tím mắt đỏ, thương lái trả giá gấp năm.", value=ITEMS[old].value * MUTANT_FISH[0])
              for new, old in MUTANTS.items()})
FISH_LOG = ("tep", *FISH_BOOK, *MUTANTS)                                # những thứ đếm trong Sổ cá và nhiệm vụ câu cá
RODS = _index([                                                         # xếp từ kém tới tốt
    Rod("weapon_can_cau", 1.0, 0.03),
    Rod("weapon_can_truc", 0.75, 0.045),
    Rod("weapon_can_long", 0.5, 0.06),
])
BAITS = _index([
    Bait("moi_cau", 1.0, 1.0),
    Bait("moi_deo", 1.0, 0.3, wait=0.75),
    Bait("moi_thom", 2.0, 1.0, catch=3),
])
BOATS = _index([                                                        # xếp từ kém tới tốt
    Boat("xuong_ba_la", "Xuồng ba lá", 0, 1.0, 2, "Nhỏ gọn, chèo tay."),
    Boat("ghe_tam_ban", "Ghe tam bản", 15_000, 1.25, 3, "Dài hơn, lướt nhanh hơn, có mắt ghe."),
    Boat("vo_lai", "Vỏ lãi gắn máy", 80_000, 1.6, 5, "Máy đuôi tôm nổ giòn, chạy băng băng."),
])
TRAP_LOOT = (                                                           # mỗi mẻ trong lợp: (món, độ thường gặp, ít nhất, nhiều nhất, EXP)
    ("oc_dong", 34, 2, 4, 6), ("cua_dong", 30, 1, 3, 8), ("tep", 14, 2, 4, 5), ("ca_chach", 14, 1, 2, 10), ("luon", 8, 1, 1, 16))


def schools(now: float) -> list[tuple]:
    """Các đàn cá nổi lúc này: (x, y, đã nổi mấy giây, còn mấy giây).

    Chỉ phụ thuộc giờ, nên engine và client tự tính ra cùng một kết quả, khỏi gửi qua lại.
    """
    found = []
    for index, group in enumerate(SCHOOL_SPOTS):
        turn, age = divmod(now + index * SCHOOL_SECONDS / len(SCHOOL_SPOTS), SCHOOL_SECONDS)      # ba đàn đổi chỗ lệch nhau
        lap, step = divmod(int(turn), len(group))
        order = random.Random(lap * 10 + index).sample(group, len(group))
        found.append((*order[step], age, SCHOOL_SECONDS - age))
    return found


def school_at(now: float, x: float, y: float) -> int | None:
    """Đàn cá mà chiếc xuồng ở (x, y) đang nằm trong, None nếu không có."""
    return next((index for index, (sx, sy, _age, _left) in enumerate(schools(now)) if math.hypot(x - sx, (y - sy) * 1.3) <= SCHOOL_REACH), None)


def fmt_weight(grams: int) -> str:
    return f"{grams} g" if grams < 1000 else f"{grams / 1000:.1f} kg".replace(".", ",")

# ---------------------------------------------------------------- đánh quái ở Bãi Tre
WEAPONS = _index([
    Weapon("", "fist", 8, 24, 0.45, 1, 6, "Đấm nhanh, tầm ngắn."),
    Weapon("weapon_cuoc", "slash", 15, 34, 0.60, 2, 14, "Bổ mạnh, trúng 2 con đứng gần."),
    Weapon("weapon_quat", "gust", 10, 46, 0.70, 4, 34, "Quạt gió hất văng cả bầy."),
    Weapon("weapon_cung", "arrow", 13, 150, 0.70, 1, 8, "Bắn xa nhất."),
    Weapon("weapon_long_den", "fire", 12, 110, 0.90, 3, 6, "Ném lửa, cháy lan ra xung quanh."),
    Weapon("weapon_can_cau", "whip", 11, 62, 0.65, 1, -18, "Quất xa, giật quái lại gần."),
    Weapon("weapon_can_truc", "whip", 14, 66, 0.63, 1, -20, "Quất xa, giật quái lại gần."),
    Weapon("weapon_can_long", "whip", 19, 72, 0.60, 2, -22, "Quất rất xa, giật hai con lại gần."),
    Weapon("weapon_kiem_tre", "blade", 12, 38, 0.50, 2, 8, "Chém ba nhát liên hoàn, nhát cuối mạnh nhất."),
    Weapon("weapon_kiem_thep", "blade", 16, 40, 0.50, 2, 9, "Chém ba nhát liên hoàn, lưỡi thép sắc bén."),
    Weapon("weapon_thuan_thien", "blade", 25, 46, 0.48, 3, 11, "Gươm thần: tầm xa, trúng 3 con, chém ba nhát liên hoàn."),
    Weapon("weapon_dao_thanh_long", "blade", 18, 42, 0.56, 3, 12, "Hàn khí: trúng 3 con, quái dính đòn chậm lại.", "chill"),
    Weapon("weapon_cung_hoa_long", "arrow", 17, 170, 0.72, 1, 9, "Tên lửa: bắn xa, quái cháy thêm 3 nhịp.", "burn"),
    Weapon("weapon_ma_tau", "blade", 21, 42, 0.58, 3, 12, "Chém ba nhát liên hoàn, trúng 3 con."),
    Weapon("weapon_kiem_bach_ngan", "blade", 20, 48, 0.52, 2, 10, "Lưỡi dài, chém xa nhất trong các loại kiếm."),
    Weapon("weapon_kiem_hong_ngoc", "blade", 15, 36, 0.37, 2, 5, "Chém rất nhanh nhưng phải áp sát."),
    Weapon("weapon_riu", "blade", 32, 44, 0.80, 4, 24, "Chậm mà nặng: trúng 4 con, hất văng, quái nhỏ lỡ đòn."),
    Weapon("weapon_kiem_hoang_hon", "blade", 23, 45, 0.52, 3, 11, "Lửa chiều: trúng 3 con, quái cháy thêm 3 nhịp.", "burn"),
    Weapon("weapon_kiem_bang_tinh", "blade", 26, 45, 0.55, 3, 11, "Hàn khí: trúng 3 con, quái dính đòn chậm lại.", "chill"),
    Weapon("weapon_dao_hac_long", "blade", 29, 46, 0.58, 3, 13, "Chém ba nhát liên hoàn, trúng 3 con, đòn nào cũng nặng."),
    Weapon("weapon_cung_go_mun", "arrow", 20, 165, 0.72, 1, 9, "Bắn xa, tên nặng và chắc."),
    Weapon("weapon_thuong_lac_hong", "blade", 23, 52, 0.58, 2, 12, "Mũi thương dài: với xa nhất trong các món đánh gần, trúng 2 con."),
    Weapon("weapon_quat_ngoc_sen", "gust", 15, 50, 0.68, 4, 36, "Quạt gió hất văng cả bầy, mạnh hơn quạt giấy."),
    Weapon("weapon_den_lan_su", "fire", 17, 115, 0.88, 3, 7, "Ném lửa, cháy lan ra xung quanh, nóng hơn lồng đèn."),
    Weapon("weapon_cung_hoang_kim", "arrow", 26, 185, 0.72, 2, 10, "Bắn xa nhất, tên xuyên trúng 2 con."),
])
WEAPON_SKILL = {"weapon_cung": "archery", "weapon_cung_hoa_long": "archery", "weapon_cung_go_mun": "archery", "weapon_cung_hoang_kim": "archery", "": "drunken_fist"}        # vũ khí khác chỉ dựa vào Sức mạnh
BOWS = tuple(key for key, weapon in WEAPONS.items() if weapon.style == "arrow")
BLADES = tuple(key for key, weapon in WEAPONS.items() if weapon.style == "blade")

# Thú cưng đánh phụ: sức đánh theo sức đánh của chủ (PET_SHARE) nên lên cấp, rèn vũ khí thì pet cũng mạnh theo.
PETS = _index([
    Pet("pet_ga", "peck", 0.7, 1.0, 0.1, 1, 2, 190, 10, 0.5, ("lua", "ngo"), "Mổ nhanh, từng con một."),
    Pet("pet_cho", "bite", 1.2, 1.08, 0.1, 1, 4, 200, 16, 0.9, ("fish",), "Cắn đều, đòn nào cũng chắc."),
    Pet("pet_meo", "pounce", 1.3, 0.9, 0.4, 1, 4, 220, 10, 0.6, ("fish",), "Nhảy vồ, hay ra đòn chí mạng."),
    Pet("pet_nghe", "ram", 2.4, 0.75, 0.1, 3, 14, 170, 12, 1.2, ("rau", "mia"), "Húc chậm mà trúng 3 con."),
])
PET_SKILLS = _index([
    PetSkill("pet_ga", "Gáy Vang", 20, 0, 0, 0, 0, 1, "Gáy một tiếng vang trời, hồi Nội lực cho bạn."),
    PetSkill("pet_cho", "Sủa Dọa", 14, 170, 8, 0, 0, 1, "Quái nhỏ đang đánh bạn quay sang đuổi theo nó. Boss không mắc lừa."),
    PetSkill("pet_meo", "Vồ Mồi", 10, 170, 1, 3.5, 0.5, 2.5, "Vồ một cú thật mạnh. Hạ được quái bằng chiêu này thì dễ rơi nguyên liệu hơn."),
    PetSkill("pet_nghe", "Húc Tung", 14, 170, 6, 1.5, 0.1, 1, "Hất văng cả bầy, quái nhỏ lỡ đòn."),
])
# Tiến hóa: tên từng dạng (hình là characters/pet/<mã>_2, _3...), và cấp thú cưng, Thóc, nguyên liệu để lên dạng kế tiếp.
PET_FORMS = {"pet_ga": ("Gà trống", "Phượng Hoàng"), "pet_cho": ("Cáo sa mạc", "Rồng Đen"),
             "pet_meo": ("Hổ con", "Bạch Hổ"), "pet_nghe": ("Bò tót", "Kim Ngưu")}
PET_EVOLVE = ((10, 20_000, {"nanh_heo": 10, "long_ga": 2}), (20, 100_000, {"nanh_heo": 25, "long_ga": 6}))
PET_BOOST = 0.3                       # mỗi lần tiến hóa chiêu riêng mạnh thêm bấy nhiêu phần (sát thương, Nội lực hồi, giây giữ chân)
PET_SAFE = 1.2                        # thú cưng vừa trúng đòn thì bao lâu sau mới trúng tiếp
PET_MEND = (6, 0.04)                  # bấy nhiêu giây không trúng đòn thì mỗi giây hồi bấy nhiêu phần máu
PET_FLEE = (0.2, 0.5)                 # máu còn dưới phần này thì lùi về sau lưng chủ, hồi tới phần sau mới đánh tiếp
PET_REVIVE = (30, 0.5)                # bị gục thì mấy giây sau đứng dậy, với bao nhiêu phần máu
PET_THREAT = 0.5                      # sát thương của thú cưng làm quái ghét bằng mấy phần so với của chủ
PET_CROW = (20, 1)                    # Gáy Vang hồi bao nhiêu Nội lực: phần gốc và phần thêm mỗi cấp thú cưng
PET_LURE = 3.0                        # Sủa Dọa giữ chân quái nhỏ mấy giây
PET_FULL, PET_PECKISH = 100, 20       # độ no đầy, và mức bắt đầu nhắc cho ăn
PET_SKILL_MEAL = 2                    # mỗi lần tung chiêu tốn bao nhiêu độ no
PET_SHARE = (0.1, 0.3, 0.4)           # pet góp bao nhiêu phần sức đánh của chủ ở cấp 1, cấp 20 và cấp cao nhất

# Võ công của người chơi. Rèn vũ khí ở Nhà HTX tới đủ bậc thì chiêu tự mở.
ARTS = _index([
    Art("ban_nguyet", "Bán Nguyệt Trảm", "blade", 1, 30, 5, (2.4,), 6, 12, "Phóng kiếm khí hình trăng khuyết, xuyên qua cả hàng quái."),
    Art("bao_la_tre", "Bão Lá Tre", "blade", 3, 45, 9, (0.9,) * 4, 8, -8, "Xoay người chém bốn vòng, kéo cả bầy xung quanh lại gần."),
    Art("thanh_long", "Thanh Long Trảm", "blade", 5, 60, 14, (4.2,), 8, 16, "Rồng xanh lao thẳng tới, con nào trúng chiêu cũng bị lạnh cóng, đi chậm lại.",
        "weapon_dao_thanh_long"),
    Art("xuyen_van", "Xuyên Vân Tiễn", "bow", 1, 35, 6, (2.8,), 8, 14, "Tụ lực rồi bắn một mũi tên xuyên hết cả hàng."),
    Art("mua_ten", "Mưa Tên", "bow", 3, 50, 10, (0.75,) * 5, 8, 2, "Bắn lên trời, tên rơi năm đợt xuống cả một vùng."),
    Art("hoa_long", "Hỏa Long Tiễn", "bow", 5, 60, 14, (4.2,), 8, 16, "Mũi tên hóa rồng lửa, thiêu cháy mọi con trên đường bay.",
        "weapon_cung_hoa_long"),
    Art("khinh_cong", "Khinh Công Đạp Lá", "any", 2, 15, 4, (), 0, 0, "Lướt một quãng dài, đang bay thì không trúng đòn."),
    Art("tuy_quyen", "Túy Quyền Liên Hoàn", "fist", 3, 30, 6, (1.0,) * 5 + (3.5,), 2, 0, "Năm đấm liên tiếp rồi một chưởng đánh văng."),
])
ART_FAMILY = {"blade": "Kiếm, đao", "bow": "Cung", "fist": "Tay không", "any": "Mọi vũ khí"}
BOSS_ARTS = {                         # võ công của boss: (tên, sát thương)
    "flock": ("Vạn Kê Xuất Chuồng", 210), "twister": ("Quét Lá Cuồng Phong", 220), "fire_dragon": ("Hỏa Long Đăng", 275),
    "word": ("Nhất Tự Thiên Kim", 300), "bell": ("Kim Chung Tráo", 325), "pages": ("Lôi Đình Giáng Thế", 350),
    "petals": ("Mưa Hoa Đào", 395), "shades": ("Vạn Ảnh Phân Thân", 440), "toll": ("Chuông Vọng Tam Thanh", 480),
    "ice_quake": ("Băng Sơn Địa Chấn", 335), "star_fall": ("Thiên Tinh Loạn Vũ", 360),
}
MAD_ARTS = {"pages": "Huyết Băng Địa Ngục"}      # tên võ công lúc boss cuồng nộ (còn 30% máu), sát thương như cũ
FOES = _index([
    Foe("chuot", "Chuột đồng", 36, {"bite": 60}, 5, (3, 7), {"mang_tre": 0.35}, 30, 46, 62, 8),
    Foe("oc", "Ốc bươu vàng", 62, {"bite": 90, "spit": 70}, 7, (5, 11), {"vo_oc": 0.35}, 30, 20, 50, 10),
    Foe("heo", "Heo rừng", 130, {"bite": 100, "dash": 160}, 16, (12, 24), {"nanh_heo": 0.4}, 40, 38, 96, 14),
    Foe("heo_nha", "Heo phá vườn", 90, {"bite": 45}, 10, (10, 18), {"thit_heo_rung": 1.0, "nanh_heo": 0.2}, 40, 40, 0, 13, tame=0.35, archery=25),
    Foe("trom_ga", "Trộm Gà", 1650, {"bite": 160, "egg": 125, "dash": 230}, 120, (500, 700), {"long_ga": 1.0},
        BOSS_SECONDS, 52, 130, 14, npc="trom_ga", art="flock"),
    # biến dị: hình là foes/<mã>.png phóng 1,5 lần, chắc chắn rơi nguyên liệu và cộng Sức mạnh
    Foe("chuot_bd", "Chuột đồng biến dị", 220, {"bite": 90}, 30, (20, 35), {"mang_tre": 1.0}, MUTANT_SECONDS, 52, 80, 12, grow=150, strength=5),
    Foe("oc_bd", "Ốc bươu biến dị", 380, {"bite": 135, "spit": 110}, 50, (30, 50), {"vo_oc": 1.0}, MUTANT_SECONDS, 24, 90, 15, grow=150, strength=7),
    Foe("heo_bd", "Heo rừng biến dị", 700, {"bite": 150, "dash": 230}, 90, (60, 100), {"nanh_heo": 1.0}, MUTANT_SECONDS, 42, 110, 21, grow=150, strength=12),
    # Đòn riêng của Chằn Tinh: club bổ chùy trước mặt, spike băng trồi dưới chân người chơi, stomp giậm đất; bổ chùy lần nào trước mặt cũng nổ băng.
    Foe("chan_tinh", "Chằn Tinh", 5500, {"club": 250, "stomp": 215, "spike": 205}, 450, (900, 1200), {"long_ga": 1.0, "nanh_heo": 1.0},
        LAIR_SECONDS, 46, 210, 32, sheet=True, art="ice_quake"),
])
# Quái và boss của Tàng Kinh Các. Đòn riêng: leaf lốc lá, fire ném lửa, ink hắt mực làm chậm, stomp giậm đất, spit phun một viên.
FOES.update(_index([
    Foe("mot_sach", "Mọt sách", 48, {"bite": 85}, 9, (4, 8), {"mang_tre": 0.3}, 0, 34, 80, 10),
    Foe("chuot_kinh", "Chuột gặm kinh", 67, {"bite": 105}, 9, (4, 8), {"vo_oc": 0.3}, 0, 52, 90, 9),
    Foe("doi", "Dơi", 86, {"bite": 125}, 18, (6, 11), {"vo_oc": 0.35}, 0, 62, 100, 9, fly=20),
    Foe("ma_den", "Ma đèn dầu", 114, {"bite": 130, "spit": 150}, 18, (6, 11), {"nanh_heo": 0.2}, 0, 34, 130, 11, fly=8),
    Foe("sach_bay", "Sách bay", 155, {"bite": 170}, 32, (9, 16), {"nanh_heo": 0.25}, 0, 60, 105, 11, fly=16),
    Foe("yeu_muc", "Yêu mực", 205, {"bite": 175, "spit": 190}, 32, (9, 16), {"vo_oc": 0.45}, 0, 30, 130, 13, grow=130),
    Foe("moc_nhan", "Mộc nhân", 290, {"bite": 225}, 52, (13, 22), {"nanh_heo": 0.3}, 0, 44, 100, 13),
    Foe("tuong_dat", "Tượng đất", 360, {"bite": 210, "dash": 290}, 52, (13, 22), {"nanh_heo": 0.35}, 0, 32, 110, 14),
    Foe("bua_giay", "Bùa giấy", 325, {"bite": 250}, 80, (18, 30), {"nanh_heo": 0.4}, 0, 70, 110, 10, fly=12),
    Foe("hon_kinh", "Hồn kinh", 425, {"bite": 250, "spit": 275}, 80, (18, 30), {"nanh_heo": 0.45}, 0, 40, 140, 12, fly=12),
    Foe("chu_tieu", "Chú Tiểu Ngủ Gật", 1500, {"bite": 140, "leaf": 120}, 100, (180, 240), {"vo_oc": 1.0},
        0, 46, 900, 14, npc="chu_tieu", art="twister"),
    Foe("ba_lao_den", "Bà Lão Thắp Đèn", 2500, {"bite": 155, "fire": 145}, 180, (270, 340), {"nanh_heo": 1.0},
        0, 44, 900, 14, npc="ba_lao_den", art="fire_dragon"),
    Foe("do_nho", "Đồ Nho Mực Đen", 3900, {"bite": 180, "ink": 150}, 320, (400, 500), {"nanh_heo": 1.0},
        0, 52, 900, 14, npc="do_nho", art="word"),
    Foe("dong_nhan", "Đồng Nhân", 5700, {"bite": 200, "stomp": 210, "dash": 230}, 550, (580, 720), {"nanh_heo": 1.0},
        0, 46, 900, 15, npc="dong_nhan", art="bell"),
    Foe("cac_chu", "Các Chủ", 8000, {"bite": 210, "leaf": 170, "fire": 185, "ink": 170, "stomp": 230}, 900, (800, 1000),
        {"long_ga": 1.0}, 0, 54, 900, 14, npc="cac_chu", art="pages"),
    # từ tầng 6: đánh nhầm bóng giả thì trúng glass (mảnh gương), đứng ngoài vòng sáng thì trúng sound (sóng chuông)
    Foe("khi", "Khỉ trộm đào", 430, {"bite": 285}, 112, (24, 38), {"nanh_heo": 0.45}, 0, 74, 120, 11, poses=1, grow=130),
    Foe("ho_con", "Hổ con", 560, {"bite": 285, "dash": 330}, 112, (24, 38), {"nanh_heo": 0.5}, 0, 58, 120, 15),
    Foe("bup_be", "Búp bê rơm", 540, {"bite": 325}, 150, (30, 46), {"nanh_heo": 0.5}, 0, 54, 120, 12, poses=1, grow=130),
    Foe("hon_guong", "Hồn gương", 710, {"bite": 325, "spit": 350, "glass": 260}, 150, (30, 46), {"nanh_heo": 0.5}, 0, 44, 140, 12, fly=12),
    Foe("linh_co_quan", "Lính cơ quan", 670, {"bite": 380, "sound": 340}, 195, (38, 56), {"nanh_heo": 0.55}, 0, 48, 120, 18, poses=1),
    Foe("moc_nhan_dong", "Mộc nhân đồng", 880, {"bite": 380, "dash": 430, "sound": 340}, 195, (38, 56), {"nanh_heo": 0.55}, 0, 40, 120, 14),
    Foe("ba_chua_dao", "Bà Chúa Đào", 13000, {"bite": 310, "leaf": 275}, 1050, (1100, 1300), {"long_ga": 1.0}, 0, 56, 900, 14, npc="ba_chua_dao", art="petals"),
    Foe("bong_guong", "Bóng Trong Gương", 13000, {"bite": 235, "dash": 285, "spit": 220, "glass": 300}, 1250, (1300, 1500), {"long_ga": 1.0},
        0, 58, 900, 14, npc="bong_guong", art="shades"),
    Foe("ong_tu", "Ông Từ Giữ Chuông", 16000, {"bite": 270, "stomp": 275, "sound": 380}, 1500, (1500, 1800), {"long_ga": 1.0}, 0, 48, 900, 15, npc="ong_tu", art="toll"),
]))
TOWER = (
    Floor("tower1", "Sân Quét Lá", 5, ("mot_sach",) * 4 + ("chuot_kinh",) * 3, "chu_tieu"),
    Floor("tower2", "Phòng Đèn Dầu", 8, ("doi",) * 4 + ("ma_den",) * 3, "ba_lao_den"),
    Floor("tower3", "Kho Kinh Cổ", 12, ("sach_bay",) * 4 + ("yeu_muc",) * 3, "do_nho"),
    Floor("tower4", "Phòng Binh Khí", 16, ("moc_nhan",) * 4 + ("tuong_dat",) * 3, "dong_nhan"),
    Floor("tower5", "Đỉnh Các", 20, ("bua_giay",) * 4 + ("hon_kinh",) * 3, "cac_chu", helpers=3),
    Floor("tower6", "Vườn Đào Tiên", 24, ("khi",) * 4 + ("ho_con",) * 3, "ba_chua_dao", gift="page",
          note="Đào chín rụng xuống sân: chạm trước thì hồi máu, để boss ăn thì boss hồi máu."),
    Floor("tower7", "Phòng Gương", 28, ("bup_be",) * 4 + ("hon_guong",) * 3, "bong_guong", gift="page", extras=2,
          note="Tách làm ba thì nhìn dưới chân: chỉ con thật có bóng đổ. Đánh nhầm là gương vỡ."),
    Floor("tower8", "Lầu Chuông", 32, ("linh_co_quan",) * 4 + ("moc_nhan_dong",) * 3, "ong_tu",
          note="Chuông ngân ba tiếng: trước tiếng thứ ba phải đứng trong vòng sáng."),
)
TOWER_LEVEL = 5                       # cấp mở Tàng Kinh Các
TOWER_KEEP = 5                        # tầng của Các Chủ: có rương quà; hạ được một lần ở mức nào thì từ đó vào thẳng được tầng kế trên của mức đó
TOWER_HEAL = 0.3                      # qua cổng được hồi bấy nhiêu phần máu
TOWER_TITLE = "Các Chủ"               # danh hiệu khi hạ boss tầng TOWER_KEEP
TOWER_SPARE_GOLD = 3                  # boss cho Gold khi người chơi đã có đủ trang phục
TOWER_RARE = 40000                    # rương chọn trong các món có giá từ mức này
TOWER_PRIZE = {"thoc": 5000, "gold": 10, "items": {"nanh_heo": 5, "long_ga": 2}}      # kèm một món tự chọn

# ---- Mê Cung. Mỗi khu ba tầng dùng chung hai loại quái; số ghi ở đây là của tầng đầu khu, các tầng sau tính trong _maze.
FOES.update(_index([
    Foe("ran_luc", "Rắn lục", 120, {"bite": 160}, 25, (5, 9), {"mang_tre": 0.35}, 0, 56, 120, 10, poses=1),
    Foe("nhim_gai", "Nhím gai", 160, {"bite": 160, "dash": 185}, 25, (5, 9), {"vo_oc": 0.4}, 0, 34, 120, 13),
    Foe("nhot_hang", "Nhớt hang", 290, {"bite": 235, "spit": 215}, 52, (11, 18), {"vo_oc": 0.45}, 0, 34, 130, 12, poses=1),
    Foe("rong_con", "Rồng đen con", 360, {"bite": 235, "spit": 255}, 52, (11, 18), {"nanh_heo": 0.3}, 0, 40, 140, 14),
    Foe("ran_ho_mang", "Rắn hổ mang", 380, {"bite": 290, "spit": 265}, 95, (20, 33), {"nanh_heo": 0.35}, 0, 56, 130, 12, poses=1),
    Foe("hon_ao", "Hồn áo choàng", 490, {"bite": 290, "spit": 315}, 95, (20, 33), {"nanh_heo": 0.4}, 0, 42, 140, 14, fly=6, poses=1),
    Foe("canh_cut", "Lính cánh cụt", 540, {"bite": 350, "dash": 390}, 150, (31, 52), {"nanh_heo": 0.4}, 0, 50, 130, 13, poses=5),
    Foe("nguoi_tuyet", "Người tuyết", 710, {"bite": 350, "spit": 370}, 150, (31, 52), {"nanh_heo": 0.5}, 0, 32, 140, 17, poses=5),
    # Đòn của Miêu Tinh: club vồ trước mặt, stomp dậm đất, spike sao rơi xuống chỗ người chơi đứng.
    Foe("mieu_tinh", "Miêu Tinh", 14000, {"club": 255, "stomp": 230, "spike": 225}, 900, (1500, 1900), {"long_ga": 1.0, "nanh_heo": 1.0},
        0, 62, 900, 28, sheet=True, art="star_fall"),
]))
MAZE_LEVEL = 10                       # cấp mở Mê Cung
MAZE_DOORS = (1, 5, 9)                # từ bảng KHU VỰC vào thẳng được các tầng này, nếu hôm nay đã tới đó
MAZE_HEAL = 0.3                       # qua cổng đúng được hồi bấy nhiêu phần máu
MAZE_HINT = 0.75                      # đom đóm bay quanh đúng cổng bao nhiêu phần
MAZE_GIFTS = {4: 2000, 8: 4000}       # Thóc cho lần đầu qua cổng đúng của tầng này trong ngày
MAZE_PRIZE = {"thoc": 12000, "gold": 12, "items": {"long_ga": 3, "nanh_heo": 8}}      # Kho báu, mỗi ngày một lần, kèm một món tự chọn
MAZE_TITLE = "Vượt Mê Cung"


def _maze() -> tuple:
    zones = (("Rừng tre ma", "ran_luc", "nhim_gai"), ("Hang đá", "nhot_hang", "rong_con"),
             ("Lăng cổ", "ran_ho_mang", "hon_ao"), ("Cung điện băng", "canh_cut", "nguoi_tuyet"))
    # máu con nhỏ, máu con lớn, sát thương, EXP
    rows = ((120, 160, 160, 25), (160, 205, 180, 32), (215, 275, 205, 42), (290, 360, 235, 52), (310, 390, 250, 66), (330, 425, 270, 80),
            (380, 490, 290, 95), (430, 560, 310, 112), (480, 630, 330, 130), (540, 710, 350, 150), (600, 790, 370, 172), (670, 880, 390, 195))
    floors = []
    for index, (small, large, damage, exp) in enumerate(rows):
        name, *kinds = zones[index // 3]
        foes = {}
        for kind, hp in zip(kinds, (small, large)):
            base = FOES[kind]
            foes[kind] = replace(base, hp=hp, exp=exp, moves={move: round(value * damage / base.moves["bite"]) for move, value in base.moves.items()},
                                 thoc=tuple(round(value * exp / base.exp) for value in base.thoc))
        boss = "mieu_tinh" if index == len(rows) - 1 else ""
        if boss:
            foes[boss] = FOES[boss]
        floors.append(MazeFloor(MAZE_MAPS[index], name, 10 + index * 2, (kinds[0],) * 4 + (kinds[1],) * 2, boss, foes))
    return tuple(floors)


MAZE = _maze()


# ---- Mê cung bí ẩn. Mỗi ngày ba lối ẩn, mỗi SECRET_SPAN tầng có một lối, ba lối là ba loại khác nhau.
SECRETS = _index([
    Secret("toi", "Mê cung bóng tối", "Tối quá! Lần mò tìm rương.", (7, 5), 0.12, (3, 1), dark=True),
    Secret("gio", "Mê cung đồng hồ cát", "Tìm ra rương trước khi hết giờ!", (7, 5), 0.08, (3, 0), seconds=45),
    Secret("o", "Ổ quái", "Hạ hết quái thì rương mới mở.", (5, 3), 0.6, (6, 2), guarded=True),
    Secret("ruong", "Mê cung ba rương", "Ba rương chỉ mở được một: một rương lớn, một rương thường, một rương bẫy.", (6, 4), 0.2, (2, 0), ambush=4, chests=3),
])
SECRET_SPAN = 4
# rương ở tầng 1-4, 5-8, 9-12
SECRET_PRIZES = ({"thoc": 1500, "gold": 1, "items": {"long_ga": 1}},
                 {"thoc": 2500, "gold": 2, "items": {"long_ga": 1, "nanh_heo": 3}},
                 {"thoc": 4000, "gold": 3, "items": {"long_ga": 2, "nanh_heo": 4, "bi_kip": 1}})
SECRET_RANKS = {"lon": 2.0, "thuong": 1.0, "bay": 0.5}        # Thóc và Gold của mỗi loại rương nhân mấy lần; rương bẫy không có vật phẩm


# ---- Gò Ma Đêm Trăng: trụ giữa bầy quái, nhặt đốm sáng, chọn bùa. Luật của một đêm nằm trong mound.py.
MOUND_NAME = "Gò Ma Đêm Trăng"
MOUND_LEVEL = 15                      # cấp mở
MOUND_GOAL = 480                      # trụ được bấy nhiêu giây là qua ải, sau đó đánh tiếp bao lâu cũng được
MOUND_STEP = 0.25                     # client báo giờ chơi mấy giây một lần
MOUND_CROWD, MOUND_ORBS = 60, 90      # cùng lúc nhiều nhất mấy con quái, mấy đốm sáng
MOUND_ALIVE = (9, 5.5)                # đầu đêm có mấy con cùng lúc, mỗi phút thêm mấy con
MOUND_PACE = (1.1, 0.32, 4.6)         # mỗi giây ra mấy con: lúc đầu, thêm mỗi phút, nhiều nhất
MOUND_NEED = (7, 6)                   # điểm để đầy thanh: lần đầu, thêm mỗi lần
MOUND_BOSS, MOUND_BOSS_EVERY, MOUND_BOSS_POINTS = "vua_xuong", 240, 30
MOUND_STEAL = 0.02                    # hút máu mỗi giây không quá bấy nhiêu phần máu tối đa
MOUND_TITLE = "Trấn Gò Ma"
MOUND_PRIZE = {"thoc": 9000, "gold": 10, "items": {"long_ga": 2, "nanh_heo": 6}}      # lần đầu qua ải trong ngày, kèm một món tự chọn
# (từ phút thứ mấy, những loại quái thay nhau ra; loại ghi hai lần thì gặp nhiều gấp đôi)
MOUND_WAVES = ((0, ("doi",)), (1, ("doi", "doi", "ma_den")), (3, ("doi", "ma_den", "bua_giay")), (5, ("doi", "bua_giay", "bua_giay", "hon_kinh")),
               (7, ("bua_giay", "bua_giay", "hon_kinh", "hon_ao")))
# quái -> (máu, sát thương, EXP, Thóc) ở phút 0; đòn phun yếu hơn đòn cắn vì cả bầy cùng phun
MOUND_FOES = {"doi": (55, 100, 5, 3), "ma_den": (80, 110, 6, 3), "bua_giay": (95, 125, 7, 4), "hon_kinh": (115, 130, 8, 5), "hon_ao": (145, 145, 10, 6),
              MOUND_BOSS: (2600, 200, 230, 400)}
MOUND_GROW = ((0.4, 1.17), (0.07, 1.09), (0.1, 1.05))      # máu, sát thương, thưởng: mỗi phút thêm mấy phần, qua phút 8 thì mỗi phút nhân mấy lần
CHARMS = _index([
    Charm("song_tien", "Song Tiễn", "Mỗi đòn đánh bắn thêm {} mũi tên bùa vào quái khác.", (1, 2, 3, 4, 5)),
    Charm("vong_lua", "Vòng Lửa", "Vòng lửa quanh người đốt quái ở gần, tầm {}.", (52, 58, 64, 72, 80), 0.8, (0.28, 0.4, 0.52, 0.66, 0.8), (12, 16, 20, 25, 30), 80),
    Charm("hon_dang", "Hồn Đăng", "Cứ 1,6 giây thả {} đốm lửa tự tìm quái.", (1, 2, 3, 4, 5), 1.6, (0.9, 0.95, 1.0, 1.1, 1.2), (1, 2, 3, 4, 5), 230),
    Charm("sam", "Sấm Gọi", "Cứ 3,5 giây sét đánh {} con bất kỳ.", (2, 3, 4, 6, 8), 3.5, (1.5, 1.6, 1.8, 2.0, 2.2), (2, 3, 4, 6, 8), 260),
    Charm("chuong", "Chuông Chùa", "Cứ 7 giây chuông ngân, đẩy văng cả bầy trong tầm {}.", (90, 100, 110, 120, 130), 7, (0.6, 0.9, 1.2, 1.6, 2.0), (30,) * 5, 130),
    Charm("hut_mau", "Hút Máu", "Hồi máu bằng {}% sát thương gây ra.", (2, 3, 4, 5, 6)),
    Charm("luc", "Bùa Lực", "Mọi sát thương tăng {}%.", (15, 30, 45, 60, 75)),
    Charm("phong", "Bùa Phong", "Đánh và bắn nhanh hơn, bớt {}% thời gian nghỉ.", (10, 18, 25, 31, 36)),
    Charm("giap", "Bùa Giáp", "Trúng đòn nhẹ hơn {}%.", (10, 18, 25, 31, 36)),
    Charm("duong_sinh", "Dưỡng Sinh", "Mỗi giây hồi {}% máu.", (0.4, 0.7, 1.0, 1.3, 1.6)),
    Charm("nam_cham", "Nam Châm", "Hút đốm sáng từ xa hơn {}%.", (50, 100, 150, 200, 250)),
    Charm("than_hanh", "Thần Hành", "Chạy nhanh hơn {}%.", (8, 15, 22, 28, 34)),
])
SONG_TIEN = 0.55                      # mũi tên bùa của Song Tiễn mạnh bằng mấy phần đòn chính
FOES.update(_index([
    # Đòn của Vua Xương: club đấm trước mặt, stomp giậm đất, spike xương trồi dưới chân người chơi.
    Foe(MOUND_BOSS, "Vua Xương", 2600, {"club": 200, "stomp": 180, "spike": 170}, 330, (320, 480), {"long_ga": 0.5, "nanh_heo": 1.0, "bi_kip": 1.0},
        0, 50, 9999, 24, sheet=True),
]))


@lru_cache(maxsize=2048)
def mound_foe(kind: str, minute: int, mode: str = "thuong") -> Foe:
    """Quái Gò Ma ra ở phút này: phút càng muộn càng mạnh và càng cho nhiều thưởng."""
    base, rate = FOES[kind], MODES[mode]
    early, late = min(minute, MOUND_GOAL // 60), max(0, minute - MOUND_GOAL // 60)
    more, hard, gift = ((1 + step * early) * grow ** late for step, grow in MOUND_GROW)
    hp, damage, exp, thoc = MOUND_FOES[kind]
    first = next(iter(base.moves.values()))
    return replace(base, hp=round(hp * more * rate.hp), exp=max(1, round(exp * gift * rate.reward)),
                   moves={move: round(damage * (value / first if base.boss else 0.8 if move == "spit" else 1) * hard * rate.damage) for move, value in base.moves.items()},
                   thoc=tuple(max(1, round(thoc * part * gift * rate.reward)) for part in (0.8, 1.2)),
                   drops={key: min(1.0, odds * (1 if base.boss else 0.05) * rate.reward) for key, odds in base.drops.items()})


# ---- Phu Tử Trận: đánh chuột theo đúng thứ tự câu thơ. Luật của một lượt nằm trong verse.py, kho thơ trong poems.py.
VERSE_NAME = "Phu Tử Trận"
VERSE_LEVEL, VERSE_FIT = 8, 12        # cấp mở, cấp nên có ở mức Thường
VERSE_LINES = 5                       # mỗi lượt giải mấy câu thơ thì boss mới ra
VERSE_FURY = 8                        # đánh sai chữ thì cả đàn cuồng nộ mấy giây
VERSE_HINTS = 3                       # mỗi câu Thầy Đồ gợi ý mấy lần
VERSE_MOB, VERSE_BOSS = "chuot_chu", "trang_chuot"
VERSE_TITLE = "Trạng Thơ"
VERSE_IQ = 1                          # lần đầu trong ngày xong cả lượt mà không sai chữ nào
# Quà theo tốc độ: xong càng nhanh hạng càng cao, hạng cao gồm cả quà của các hạng dưới. Mỗi ngày mỗi phần chỉ nhận một lần,
# nên hôm nay đi lại nhanh hơn thì nhận thêm phần còn thiếu. Từ hạng VERSE_GEAR_RANK thì rương có thêm một món tự chọn.
VERSE_RANKS = ("Tú Tài", "Thám Hoa", "Bảng Nhãn", "Trạng Nguyên")
VERSE_TIMES = {"de": (720, 480, 300), "thuong": (1050, 720, 480), "kho": (1320, 900, 600)}      # xong trong mấy giây thì đỗ Thám Hoa, Bảng Nhãn, Trạng Nguyên
VERSE_LAYERS = ({"thoc": 1500, "gold": 1, "items": {"vo_oc": 3}}, {"thoc": 1500, "gold": 2, "items": {"nanh_heo": 2}},
                {"thoc": 1500, "gold": 2, "items": {"long_ga": 1}}, {"thoc": 2500, "gold": 3, "items": {"bi_kip": 1}})
VERSE_GEAR_RANK = 3
FOES.update(_index([
    Foe(VERSE_MOB, "Chuột Chữ", 130, {"bite": 130}, 50, (20, 32), {}, 0, 128, 9999, 10, poses=16, coats=3),
    # Đòn của Trạng Chuột: club bổ bút trước mặt, ink vẩy mực (dính thì đi chậm), spike mực phun lên dưới chân người chơi.
    Foe(VERSE_BOSS, "Trạng Chuột", 3000, {"club": 175, "ink": 130, "spike": 150}, 850, (700, 900), {"nanh_heo": 1.0}, 0, 56, 9999, 24, sheet=True),
]))


def verse_rank(mode: str, seconds: float) -> int:
    """Xong trong bấy nhiêu giây thì đỗ hạng mấy, từ 1 tới len(VERSE_RANKS)."""
    return 1 + sum(seconds <= limit for limit in VERSE_TIMES[mode])


def verse_prize(mode: str, low: int, high: int) -> dict:
    """Quà {thoc, gold, items} của các hạng trên `low` tới `high`, tính theo mức."""
    prize = {"thoc": 0, "gold": 0, "items": {}}
    for layer in VERSE_LAYERS[low:high]:
        more = mode_prize(layer, mode)
        prize["thoc"] += more["thoc"]
        prize["gold"] += more["gold"]
        for key, amount in more["items"].items():
            prize["items"][key] = prize["items"].get(key, 0) + amount
    return prize


# ---- Ba mức độ khó, dùng chung cho mọi phó bản. Thêm phó bản mới thì thêm mã vào MODE_PLACES (cùng số tầng), rồi chọn mức bằng windows.ModeWindow.
MODES = _index([
    Mode("de", "Dễ", 0.6, 0.65, 0.6, -4, title=False),
    Mode("thuong", "Thường", 1, 1, 1, 0),
    Mode("kho", "Khó", 1.7, 1.35, 1.6, 8),
])
MODE = "thuong"                       # mức mặc định, và là mức của những khu không chia mức
MODE_PLACES = {"tower": len(TOWER), "maze": len(MAZE), MOUND_MAP: 1, VERSE_MAP: 1}


def foe(kind: str, maze: int = 0, mode: str = MODE, line: int = 0) -> Foe:
    """Quái `kind` ở mức `mode`; ở tầng `maze` của Mê Cung hay kênh `line` của Bãi Tre thì theo máu và sát thương của chỗ đó."""
    base, rate = MAZE[maze - 1].foes[kind] if maze else LINES[line].foes[kind] if line else FOES[kind], MODES[mode]
    if mode == MODE:
        return base
    return replace(base, hp=round(base.hp * rate.hp), moves={move: round(value * rate.damage) for move, value in base.moves.items()},
                   exp=reward(base.exp, mode), thoc=tuple(reward(value, mode) for value in base.thoc),
                   drops={key: min(1.0, odds * rate.reward) for key, odds in base.drops.items()})


def reward(amount: int, mode: str) -> int:
    """Phần thưởng ở mức này, có thưởng thì ít nhất cũng được 1."""
    return max(1, round(amount * MODES[mode].reward)) if amount else 0


def mode_prize(prize: dict, mode: str) -> dict:
    """Rương quà {thoc, gold, items} tính theo mức."""
    return {"thoc": reward(prize["thoc"], mode), "gold": reward(prize["gold"], mode),
            "items": {key: reward(amount, mode) for key, amount in prize["items"].items()}}


def mode_level(place: str, level: int, mode: str) -> int:
    """Cấp nên có của một tầng ở mức này."""
    return min(MAX_LEVEL, max({"tower": TOWER_LEVEL, "maze": MAZE_LEVEL, MOUND_MAP: MOUND_LEVEL, VERSE_MAP: VERSE_LEVEL}[place], level + MODES[mode].level))

# Bá hộ Tèo: nộp thịt heo rừng, mỗi ngày một lần
BOAR_MEAT = 10
BOAR_THOC = (400, 40)                 # Thóc ở cấp 1, mỗi cấp thêm bấy nhiêu
BOAR_ITEMS = {"com_tam": 2, "vo_oc": 3, "nanh_heo": 2}
BOAR_FEATHER, BOAR_GEAR = 0.15, 0.03  # tỉ lệ thêm một Lông gà, một món trang phục chưa có

HUNT_FOES = ("chuot",) * 3 + ("oc",) * 2 + ("heo",) * 2 + ("chuot_bd", "oc_bd", "heo_bd", "trom_ga")      # chỗ đứng nằm trong client/maps.py
GROUNDS = {
    "bamboo": Ground("bamboo", "Bãi Tre", HUNT_LEVEL, "hunt", HUNT_FOES, "boss_ready_at", "boss_day", BOSS_GOLD),
    "orchard": Ground("orchard", "Vườn Quýt", 1, "orchard", ("heo_nha",) * 3),
    LAIR_MAP: Ground(LAIR_MAP, "Hang Chằn Tinh", LAIR_LEVEL, "lair", ("chan_tinh",), "lair_ready_at", "lair_day", LAIR_GOLD, "Thạch Sanh", "weapon_kiem_bang_tinh", 0.15, alone=True),
}


def _line(level: int, first: tuple, second: tuple, boss: tuple) -> Line:
    """Hai loại quái nhỏ (mã, máu, sát thương, EXP, Thóc) và Trộm Gà của kênh (máu, nhân sát thương, EXP, Thóc)."""
    foes = {key: replace(FOES[key], hp=hp, moves={move: round(damage * (1.12 if move == "dash" else 0.92 if move == "spit" else 1)) for move in FOES[key].moves},
                         exp=exp, thoc=thoc, respawn=40) for key, hp, damage, exp, thoc in (first, second)}
    hp, rate, exp, thoc = boss
    foes["trom_ga"] = replace(FOES["trom_ga"], hp=hp, moves={move: round(value * rate) for move, value in FOES["trom_ga"].moves.items()}, exp=exp, thoc=thoc)
    return Line(level, foes, (first[0],) * 3 + (second[0],) * 2 + (first[0], second[0]) * 2 + (first[0], "trom_ga"))


# Bãi Tre: mỗi kênh một bầy, cùng chỗ đứng với kênh 1
LINES = {1: Line(HUNT_LEVEL, {key: FOES[key] for key in HUNT_FOES}, HUNT_FOES),
         2: _line(10, ("ran_luc", 130, 95, 22, (14, 26)), ("nhim_gai", 170, 95, 26, (16, 28)), (3000, 1.15, 220, (700, 950))),
         3: _line(16, ("ran_ho_mang", 270, 112, 40, (18, 32)), ("nhim_gai", 340, 112, 46, (20, 36)), (4800, 1.25, 400, (900, 1250))),
         4: _line(22, ("khi", 430, 175, 70, (24, 40)), ("ran_ho_mang", 400, 175, 70, (24, 40)), (7500, 1.3, 650, (1150, 1550))),
         5: _line(28, ("ho_con", 640, 185, 105, (32, 54)), ("khi", 580, 185, 100, (30, 50)), (10500, 1.35, 950, (1400, 1900)))}
LINES[3].foes["nhim_gai"] = replace(LINES[3].foes["nhim_gai"], name="Nhím gai lớn", grow=130, size=16)


def line_of(map_id: str, channel: int) -> int:
    """Kênh này có bầy quái riêng ở khu đó thì trả về số kênh, 0 là khu nào cũng như nhau."""
    return channel if map_id == "bamboo" else 0


# (vật liệu, Thóc) để rèn lên bậc 1, 2, 3...
FORGE = (({"vo_oc": 3}, 500),
         ({"vo_oc": 6, "nanh_heo": 2}, 2000),
         ({"nanh_heo": 5, "long_ga": 1}, 6000),
         ({"nanh_heo": 8, "long_ga": 2}, 15000),
         ({"nanh_heo": 12, "long_ga": 4}, 40000),
         ({"nanh_heo": 16, "long_ga": 6}, 90000))
FORGE_FREE = 5                        # Nhà HTX rèn tới bậc này, cao hơn thì phải dựng lại Lò rèn (xem PROJECTS)

# ---------------------------------------------------------------- chế tạo
RECIPES = _index([
    Recipe("r_gao", "gao", 1, {"lua": 3}, 0, 4),
    Recipe("r_phan_bon", "phan_bon", 2, {"rau": 2, "lua": 1}, 10, 6),
    Recipe("r_canh_rau", "canh_rau", 1, {"rau": 3}, 10, 8),
    Recipe("r_banh_chung", "banh_chung", 1, {"gao": 3, "la_dong": 2}, 30, 20, 2),
    Recipe("r_canh_chua", "canh_chua", 1, {"ca_loc": 1, "cachua": 2, "rau": 2}, 20, 24, 3),
    Recipe("r_ca_nuong", "ca_nuong", 1, {"ca_loc": 2, "tre": 1}, 10, 20, 3),
    Recipe("r_mang_xao", "mang_xao", 1, {"mang_tre": 3, "rau": 2}, 10, 15, 3),
    Recipe("r_ca_kho", "ca_kho", 1, {"ca_ro": 3, "ot": 1}, 20, 24, 5),
    Recipe("r_nuoc_quyt", "nuoc_quyt", 1, {"quyt": 5}, 10, 16, 6),
    Recipe("r_nuoc_dua", "nuoc_dua", 1, {"duahau": 2}, 50, 40, 7),
    Recipe("r_non_la", "hat_non_la", 1, {"la_dong": 8, "tre": 4}, 200, 30),
    Recipe("r_can_cau", "weapon_can_cau", 1, {"tre": 3, "vai": 1}, 100, 15),
    Recipe("r_can_truc", "weapon_can_truc", 1, {"tre": 10, "vo_oc": 6}, 1800, 60, 6),
    Recipe("r_can_long", "weapon_can_long", 1, {"nanh_heo": 8, "vo_oc": 10, "long_ga": 1}, 9000, 160, 12),
    Recipe("r_lop", "lop", 1, {"tre": 3, "vai": 1}, 30, 12),
    Recipe("r_oc_xao", "oc_xao", 1, {"oc_dong": 5, "ot": 1}, 15, 20, 5),
    Recipe("r_bun_rieu", "bun_rieu", 1, {"cua_dong": 4, "gao": 1, "cachua": 1}, 20, 24, 3),
    Recipe("r_chao_luon", "chao_luon", 1, {"luon": 2, "gao": 1, "rau": 2}, 20, 28, 4),
    Recipe("r_cung", "weapon_cung", 1, {"tre": 12, "vai": 2}, 400, 45, 2),
    Recipe("r_kiem_thep", "weapon_kiem_thep", 1, {"nanh_heo": 4, "vo_oc": 8, "tre": 6}, 2500, 90, 6),
    Recipe("r_riu", "weapon_riu", 1, {"nanh_heo": 10, "vo_oc": 15, "long_ga": 1}, 12000, 170, 12),
    Recipe("r_tu_than", "outfit_tu_than", 1, {"vai": 12, "ot": 3}, 1500, 120, 5),
    Recipe("r_khoai_nuong", "khoai_nuong", 1, {"khoai": 3}, 10, 15, 8),
    Recipe("r_cucai_kho", "cucai_kho", 1, {"cucai": 3}, 20, 26, 4),
    Recipe("r_khoaitay_chien", "khoaitay_chien", 1, {"khoaitay": 3}, 20, 28, 9),
    Recipe("r_huongduong_rang", "huongduong_rang", 1, {"huongduong": 2}, 40, 38, 11),
    Recipe("r_keo_lac", "keo_lac", 1, {"lac": 3, "gao": 1}, 40, 35, 10),
    Recipe("r_che_bido", "che_bido", 1, {"bido": 2, "gao": 2}, 80, 60, 12),
    Recipe("r_duong", "duong", 1, {"mia": 3}, 20, 20, 14),
    Recipe("r_trung_chien", "trung_chien", 1, {"trung": 3}, 10, 20, 4),
    Recipe("r_banh_flan", "banh_flan", 1, {"trung": 2, "sua_bo": 1, "duong": 1}, 80, 60, 14),
    Recipe("r_nuoc_thanh_long", "nuoc_thanh_long", 1, {"thanhlong": 2, "duong": 1}, 100, 90, 17),
    Recipe("r_che_sen", "che_sen", 1, {"sen": 2, "duong": 2}, 150, 140, 20),
])

# ---------------------------------------------------------------- dựng lại làng
# Làm lần lượt từ trên xuống. Hình trước và sau nằm trong client/farm_map.py, village_maps.py.
PROJECTS = _index([
    Project("gieng", "Giếng làng", "nam_no", "Chợ Làng", "farm", (548, 176), 3,
            {"rau": 20, "gao": 5, "ca_ro": 5, "vo_oc": 6, "tre": 10}, 1000, 150, 2,
            "Hồi xưa cả làng uống chung cái giếng này đó! Giờ nó sập, ai cũng than mà hổng ai làm. Tui với bạn làm trước, coi ai dám ngồi không!",
            "Trời đất ơi, nước trong veo! Từ nay ai hỏi ai dựng lại cái giếng, tui kể tên bạn trước, tên tui sau!",
            "Mỗi lần tưới, nước chảy tới 5 ô đất khô gần nhất.",
            ("Nước giếng làng ngọt ghê, {name} dựng lại đó!", "Có giếng rồi, khỏi gánh nước xa nữa.")),
    Project("vuon_quyt", "Vườn Quýt", "ba_ho", "Vườn Quýt", "orchard", (440, 160), 6,
            {"cachua": 60, "canh_rau": 8, "ca_loc": 8, "nanh_heo": 20, "tre": 30}, 10000, 500, 3,
            "Vườn này hồi trước trĩu quả, nay heo phá rào, cây cằn hết trơn. Giúp ta dựng lại, quýt chín ta cho hái thoải mái!",
            "Hà hà, nhìn kìa, trái trĩu cả cành! Ta nói là giữ lời: quýt chín thì cứ vô hái, khỏi hỏi ta.",
            "Hái được 10 cây quýt, mỗi cây 4 trái, cứ 4 giờ lại ra trái mới. Nhà HTX ép được Nước quýt.",
            ("Vườn quýt trĩu quả lại rồi, nhờ {name} hết đó!", "Ghé Vườn Quýt hái vài trái ăn cho mát.")),
    Project("lo_ren", "Lò rèn", "tu_mom", "Bờ Sông Luyện Võ", "dojo", (552, 120), 10,
            {"lac": 50, "khoai_nuong": 10, "vo_oc": 40, "nanh_heo": 35, "long_ga": 2}, 25000, 1500, 5,
            "Lò này nguội lửa hai chục năm rồi. Võ giỏi mà gươm cùn thì cũng như không. Nhóm lửa lại đi con.",
            "Nghe tiếng búa chưa con? Hai chục năm rồi ta mới được nghe lại. Đem gươm tới đây, lò này rèn được tới bậc 6.",
            "Rèn vũ khí ở đâu cũng bớt 10% công thợ, và rèn được tới bậc 6.",
            ("Đêm nghe tiếng búa ngoài bờ sông, vui hẳn ra!", "{name} nhóm lại Lò rèn cho Thầy tư móm đó.")),
])
WELL_PLOTS = 5                        # có giếng thì mỗi lần tưới được mấy ô
ORCHARD_TREES, ORCHARD_FRUIT = 10, 4  # số cây quýt, mỗi cây mấy trái
ORCHARD_SECONDS = 4 * 3600            # hái xong bao lâu thì ra trái lại
FORGE_CUT = 0.1                       # có Lò rèn thì công rèn bớt bấy nhiêu

# ---------------------------------------------------------------- Sổ làng
BOOK = _index([
    Page("ca", "Cá", "loại", (5, 11, 21), ((800, 0), (0, 3), (8000, 5)), "Vua sông nước", "Câu được hoặc bắt bằng lợp ở Bến Thuyền."),
    Page("cay", "Cây lạ", "loại", (3, 12, 30), ((1000, 0), (0, 4), (15000, 8)), "Người xem trời", "Trồng cho chín đúng lúc giông, sương, trăng rằm."),
    Page("mon", "Món ăn", "món", (5, 10, 18), ((800, 0), (0, 3), (8000, 5)), "Bếp trưởng làng", "Tự tay nấu ở Nhà HTX."),
    Page("quai", "Quái, boss", "loại", (8, 16, 23), ((1000, 0), (0, 4), (10000, 5)), "Người giữ làng", "Hạ ở mọi khu có quái: Bãi Tre (mỗi kênh một bầy), Vườn Quýt, Hang Chằn Tinh, Tàng Kinh Các, Mê Cung, Gò Ma, Phu Tử Trận."),
    Page("vo", "Võ công", "chiêu", (3, 5, 8), ((2000, 0), (0, 5), (10000, 5)), "Võ sư", "Rèn vũ khí và luyện Túy quyền để mở."),
    Page("thu", "Thú cưng", "con", (1, 2, 4), ((500, 0), (0, 3), (8000, 5)), "Bạn của muông thú", "Mua ở Cửa hàng quần áo."),
    Page("do", "Trang phục", "món", (20, 60, 150), ((2000, 0), (0, 5), (15000, 8)), "Người mẫu làng", "Mọi món mặc được, không tính thú cưng."),
])

# ---------------------------------------------------------------- chuồng trại
# Con vật chỉ lớn và chỉ cho trứng, sữa trong lúc còn no; đói thì đứng yên chờ, không bệnh, không chết. Luật ở barn.py.
HOUR = 3600
PENS = _index([
    Pen("ga", "Chuồng gà", 1500, 6),
    Pen("heo", "Chuồng heo, dê", 5000, 3),
    Pen("bo", "Chuồng bò", 10000, 3),
])
LIVESTOCK = _index([
    Beast("ga_mai", "Gà mái", "Gà con", "ga", 4, 500, HOUR, "lua", 2, HOUR, 4, 12, "Mỗi giờ đẻ 2 trứng.", "trung", HOUR, 2),
    Beast("ga_trong", "Gà trống", "Gà con", "ga", 4, 800, HOUR, "lua", 2, HOUR, 4, 0, "Còn no thì cứ 100 trứng của đàn có 35 trứng nâu, bán gấp đôi."),
    Beast("heo", "Heo", "Heo con", "heo", 8, 1200, 6 * HOUR, "khoai", 3, 2 * HOUR, 4, 250, "Nuôi lớn rồi bán.", sell=2200),
    Beast("de", "Dê", "Dê con", "heo", 10, 1800, 5 * HOUR, "rau", 3, 3 * HOUR, 3, 90, "Mỗi 3 giờ cho 1 bình sữa dê.", "sua_de", 3 * HOUR, 1),
    Beast("bo_sua", "Bò sữa", "Bê con", "bo", 12, 2500, 8 * HOUR, "ngo", 4, 4 * HOUR, 2, 100, "Mỗi 4 giờ cho 2 bình sữa.", "sua_bo", 4 * HOUR, 2),
    Beast("bo_duc", "Bò đực", "Bê con", "bo", 16, 5000, 16 * HOUR, "ngo", 4, 4 * HOUR, 2, 700, "Nuôi lớn rồi bán.", sell=7200),
])
ROOSTER, EGG, FINE_EGG = "ga_trong", "trung", "trung_nau"
FINE_ODDS = 0.35                      # tỉ lệ trứng nâu khi đàn có gà trống đã lớn và còn no
REHOME_RATE = 0.5                     # bán lại con chưa lớn, hoặc con nuôi lấy trứng sữa: được mấy phần giá giống

# ---------------------------------------------------------------- nhiệm vụ ngày
QUESTS = _index([
    QuestDef("q_lua", "Thu hoạch 5 cây lúa", "harvest", "lua", 5, 200, 30),
    QuestDef("q_craft", "Chế tạo 1 món tại HTX", "craft", "", 1, 150, 25),
    QuestDef("q_quiz", "Trả lời đúng 3 câu đố", "quiz_correct", "", 3, 180, 25),
    QuestDef("q_water", "Tưới nước 8 ô đất", "water", "", 8, 160, 25),
    QuestDef("q_kiosk", "Đăng bán 5 nông sản ở sạp", "list", "", 5, 220, 30),
    QuestDef("q_rau", "Thu hoạch 4 cây rau muống", "harvest", "rau", 4, 220, 30),
    QuestDef("q_fish", "Câu 3 con cá ở Bến Thuyền", "fish", "", 3, 200, 30),
    QuestDef("q2_fish", "Câu 10 con cá ở Bến Thuyền", "fish", "", 10, 800, 110),
    QuestDef("q3_fish", "Câu 16 con cá ở Bến Thuyền", "fish", "", 16, 2700, 320),
    QuestDef("q2_hunt", "Đánh 15 con quái ở Bãi Tre", "hunt", "", 15, 850, 120),
    QuestDef("q3_hunt", "Hạ Trộm Gà 1 lần", "hunt", "trom_ga", 1, 2800, 350),
    QuestDef("q2_harvest", "Thu hoạch 20 cây bất kỳ", "harvest", "", 20, 900, 130),
    QuestDef("q2_craft", "Chế tạo 4 món tại HTX", "craft", "", 4, 800, 130),
    QuestDef("q2_water", "Tưới nước 25 ô đất", "water", "", 25, 700, 100),
    QuestDef("q2_kiosk", "Đăng bán 20 nông sản ở sạp", "list", "", 20, 900, 110),
    QuestDef("q2_quiz", "Trả lời đúng 6 câu đố", "quiz_correct", "", 6, 700, 100),
    QuestDef("q3_harvest", "Thu hoạch 35 cây bất kỳ", "harvest", "", 35, 3000, 380),
    QuestDef("q3_craft", "Chế tạo 8 món tại HTX", "craft", "", 8, 3000, 380),
    QuestDef("q3_water", "Tưới nước 40 ô đất", "water", "", 40, 2500, 300),
    QuestDef("q3_kiosk", "Đăng bán 40 nông sản ở sạp", "list", "", 40, 3000, 320),
    QuestDef("q3_quiz", "Trả lời đúng 6 câu đố", "quiz_correct", "", 6, 2500, 300),
])
# (từ cấp, 2 nhiệm vụ cố định, các nhiệm vụ luân phiên theo ngày)
QUEST_TIERS = (
    (1, ("q_lua", "q_craft"), ("q_quiz", "q_water", "q_fish", "q_kiosk", "q_rau")),
    (8, ("q2_harvest", "q2_craft"), ("q2_quiz", "q2_water", "q2_fish", "q2_hunt", "q2_kiosk")),
    (14, ("q3_harvest", "q3_craft"), ("q3_quiz", "q3_water", "q3_fish", "q3_hunt", "q3_kiosk")),
)
ALL_QUESTS_GOLD = 2                   # thưởng khi xong cả 3 nhiệm vụ trong ngày

# ---------------------------------------------------------------- Bảng năng động: điểm trong ngày đổi quà, sang ngày mới thì về 0. Mức khó nào cũng tính như nhau.
TASKS = _index([
    Task("tower_boss", "Hạ boss các tầng Tàng Kinh Các", 5, 8),
    Task("tower", f"Hạ {NPCS['cac_chu'].name}, mở rương Đỉnh Các", 15, 1),
    Task("maze_boss", "Hạ Miêu Tinh ở cuối Mê Cung", 10, 1),
    Task("maze", "Tới Kho báu Mê Cung", 20, 1),
    Task("goma_boss", "Hạ Vua Xương ở Gò Ma", 10, 2),
    Task("goma", "Trụ tới phút 8 ở Gò Ma", 20, 1),
    Task("phutu", "Qua Phu Tử Trận", 20, 2),
    Task("lair", "Hạ Chằn Tinh", 10, 2),
    Task("bamboo", "Hạ Trộm Gà ở Bãi Tre", 5, 2),
])
# (điểm, quà); mỗi phần mỗi ngày đổi một lần
ACTIVE_GIFTS = ((20, {"thoc": 1000, "gold": 0, "items": {"com_tam": 3}}), (40, {"thoc": 2000, "gold": 0, "items": {"nanh_heo": 3}}),
                (60, {"thoc": 0, "gold": 3, "items": {}}), (90, {"thoc": 0, "gold": 0, "items": {"bi_kip": 1, "long_ga": 1}}),
                (130, {"thoc": 4000, "gold": 8, "items": {}}))

# ---------------------------------------------------------------- câu đố
# nằm ở quiz.py: (câu hỏi, 4 đáp án, vị trí đáp án đúng)


# ---------------------------------------------------------------- quà lên cấp
# cấp -> {vật phẩm: số lượng}. Món thời trang vào thẳng Tủ đồ, thứ khác vào Túi đồ.
LEVEL_GIFTS = {
    8: {"seed_khoai": 6}, 9: {"phan_bon": 3},
    10: {"seed_lac": 6, "hat_khan_dong_do": 1}, 11: {"phan_bon": 4},
    12: {"seed_bido": 6}, 13: {"phan_bon": 5},
    14: {"seed_mia": 10}, 15: {"phan_bon": 5, "outfit_ao_dai_ngoc": 1}, 16: {"phan_bon": 6},
    17: {"seed_thanhlong": 6}, 18: {"phan_bon": 8}, 19: {"phan_bon": 8},
    20: {"seed_sen": 6, "outfit_ao_dai_vang": 1},
}


# ---------------------------------------------------------------- công thức chung
# Trang phục boss Tàng Kinh Các có thể cho: mọi món trừ thú cưng và quà lên cấp.
TOWER_GEAR = tuple(item.id for item in ITEMS.values() if item.kind == "cosmetic" and item.slot != "pet" and item.id != RELIC and item.id not in (*RODS, *ARMORY)
                   and not any(item.id in gifts for gifts in LEVEL_GIFTS.values()))


def book_entries(page: str) -> tuple:
    """Mọi thứ sưu tầm được của một trang Sổ làng, theo mã."""
    if page == "mon":
        return tuple(recipe.result for recipe in RECIPES.values() if ITEMS[recipe.result].exp)
    if page == "do":                                      # món tự làm trong Xưởng hình cũng tính
        return tuple(item.id for item in ITEMS.values() if item.kind == "cosmetic" and item.slot != "pet")
    return tuple({"ca": FISH_LOG, "cay": MUTANT_CROPS, "quai": FOES, "vo": ARTS, "thu": PETS}[page])


def where_from(item_id: str) -> str:
    """Kiếm món này ở đâu, để ghi trong bảng góp sức."""
    if item_id == "thoc":
        return "Bán nông sản, làm nhiệm vụ"
    item, ways = ITEMS[item_id], []
    crop = next((entry for entry in CROPS.values() if entry.produce == item_id), None)
    recipe = next((entry for entry in RECIPES.values() if entry.result == item_id), None)
    foe, place = next(((FOES[key], ground.name) for ground in GROUNDS.values() for key in ground.foes if item_id in FOES[key].drops), (None, ""))
    if crop:
        ways.append(f"Trồng bằng {ITEMS[crop.seed].name}")
    if item_id in FISH:
        ways.append("Câu ở Bến Thuyền")
    if recipe:
        ways.append("Làm ở Nhà HTX từ " + ", ".join(f"{count} {ITEMS[key].name}" for key, count in recipe.needs.items()))
    if foe:
        ways.append(f"Hạ {foe.name} ở {place}")
    if item.buy_thoc or item.buy_gold:
        price = fmt_money(item.buy_thoc) + " Thóc" if item.buy_thoc else f"{item.buy_gold} Gold"
        ways.append(f"{'mua' if ways else 'Mua'} ở Tiệm tạp hóa, {price}")
    return " hoặc ".join(ways)


def exp_to_next(level: int) -> int:
    """EXP cần để lên cấp tiếp theo; từ cấp 8 dốc hơn vì cây mới cho nhiều EXP."""
    return int(40 * level ** 1.6 + 60 * max(0, level - 7) ** 2.3) + 20


def pet_exp_to_next(level: int) -> int:
    """EXP thú cưng cần để lên cấp tiếp theo; nó chỉ có EXP từ quái nên thấp hơn của người chơi."""
    return int(40 * level ** 1.6) + 20


def pet_foods(pet_id: str) -> list[str]:
    """Các món thú cưng này ăn được, rẻ đứng trước."""
    foods = PETS[pet_id].foods
    return sorted((key for key, item in ITEMS.items() if key in foods or item.kind in foods), key=lambda key: ITEMS[key].value)


def pet_meal(item_id: str) -> int:
    """Ăn một món thì no thêm bao nhiêu; món đắt hơn thì chắc bụng hơn."""
    return min(PET_FULL, round(8 + ITEMS[item_id].value * 0.35))


def pet_hp(pet_id: str, level: int) -> int:
    return round(max_hp(level) * PETS[pet_id].body)


def pet_mend(part: float, hurt_at: float, now: float) -> float:
    """Phần máu còn lại lúc `now`, biết lúc trúng đòn gần nhất (`hurt_at`) còn `part`. Engine và client dùng chung."""
    calm, speed = PET_MEND
    return min(1.0, part + speed * max(0.0, now - hurt_at - calm))


def pet_share(level: int) -> float:
    """Pet cấp này góp bao nhiêu phần sức đánh của chủ, tăng đều giữa các mốc của PET_SHARE."""
    low, middle, high = PET_SHARE
    if level <= 20:
        return low + (middle - low) * (level - 1) / 19
    return middle + (high - middle) * (level - 20) / (MAX_LEVEL - 20)


def daily_quests(level: int, day: int) -> tuple:
    """3 nhiệm vụ của ngày thứ `day`, chọn theo cấp người chơi."""
    _, fixed, rotating = [tier for tier in QUEST_TIERS if level >= tier[0]][-1]
    return (*fixed, rotating[day % len(rotating)])


def max_hp(level: int) -> int:
    return HUNT_HP[0] + HUNT_HP[1] * (level - 1)


def gear_values(item_id: str, forged: int = 0) -> tuple[int, ...]:
    """Năm chỉ số của một món, đã tính bậc rèn nếu là vũ khí."""
    attack, defense, *rest = GEAR.get(item_id, (0,) * len(GEAR_STATS))
    if item_id in WEAPONS:
        attack, defense = attack + FORGE_GEAR[0] * forged, defense + FORGE_GEAR[1] * forged
    return attack, defense, *rest


def gear_note(item_id: str, forged: int = 0) -> str:
    """'Sang trọng +8, May mắn +3', bỏ các chỉ số bằng 0."""
    return ", ".join(f"{name} +{amount}" for name, amount in zip(GEAR_NAMES, gear_values(item_id, forged)) if amount)


def hit_power(weapon: str, level: int, forged: int = 0) -> int:
    """Sức đánh của vũ khí ở một cấp Sức mạnh, chưa tính trang bị và kỹ năng (xem PlayerStats.get_total_attack)."""
    return round(WEAPONS[weapon].power * (1 + 0.06 * (level - 1)) * (1 + FORGE_BONUS * forged))


def draw_factors(gap, reach: int) -> tuple[float, float]:
    """Bắn cung càng xa thì giương cung càng lâu và tên càng mạnh: (hệ số thời gian nghỉ, hệ số sức đánh)."""
    if isinstance(gap, bool) or not isinstance(gap, (int, float)) or not 0 <= gap < 1e6:
        return 1.0, 1.0
    part = min(1.0, gap / reach)
    return tuple(near + (far - near) * part for near, far in zip(*DRAW))


def art_need(art: Art) -> str:
    """Cách mở một chiêu, để ghi trong Lò rèn và bảng Võ công."""
    if art.family == "fist":
        return f"Túy quyền đạt cấp {art.forged}"
    what = ITEMS[art.weapon].name if art.weapon else {"blade": "một thanh kiếm hoặc đao", "bow": "một cây cung"}.get(art.family, "vũ khí bất kỳ")
    return f"Rèn {what} lên bậc {art.forged}"


def weapon_arts(weapon: str) -> list[Art]:
    """Những chiêu mà vũ khí này mở được khi rèn, xếp theo bậc."""
    family = {"arrow": "bow", "blade": "blade"}.get(WEAPONS[weapon].style, "") if weapon else "none"
    return sorted((art for art in ARTS.values() if art.weapon in ("", weapon) and art.family in ("any", family) and family != "none"),
                  key=lambda art: art.forged)


def fish_marker(elapsed: float, period: float) -> float:
    """Vị trí vạch trên thanh lực (0 đến 1), chạy qua chạy lại. Client và engine dùng chung công thức này."""
    phase = max(0.0, elapsed) / period % 2
    return phase if phase <= 1 else 2 - phase


def kiosk_rent(index: int, level: int) -> int:
    """Tiền thuê sạp, cứ 4 cấp lại tăng thêm một lần giá đầu."""
    return KIOSK_RENT[index] * (1 + (level - 1) // 4)


def kiosk_pay(price: int) -> int:
    """Người mua trả bao nhiêu cho món được đặt giá này: thêm thuế, lẻ thì làm tròn lên."""
    return price - -price * KIOSK_TAX // 100


def plot_price(owned: int) -> int:
    """Giá mua ô đất kế tiếp khi đang có `owned` ô."""
    extra = max(0, owned - START_PLOTS)
    return 600 + 400 * extra + 100 * extra * extra


def levelup_reward(level: int) -> tuple[int, int]:
    """(Thóc, Gold) nhận được khi đạt cấp `level`."""
    if level < 8:
        return 100 * level, 2 if level % 5 == 0 else 1
    return 100 * level + 150 * (level - 7), 5 if level % 5 == 0 else 2


def fmt_money(value: int) -> str:
    """4314087 -> '4.314.087'."""
    return f"{int(value):,}".replace(",", ".")


def price_words(item: Item) -> str:
    """Giá mua viết thành chữ."""
    return f"{fmt_money(item.buy_gold)} Gold" if item.buy_gold else f"{fmt_money(item.buy_thoc)} Thóc" if item.buy_thoc else "không bán"


def prize_words(prize: dict) -> str:
    """Phần quà {thoc, gold, items} viết thành chữ."""
    words = [f"{fmt_money(prize['thoc'])} Thóc"] * bool(prize["thoc"]) + [f"{prize['gold']} Gold"] * bool(prize["gold"])
    return ", ".join(words + [f"{amount} {ITEMS[key].name}" for key, amount in prize["items"].items()])


def fmt_time(seconds: float) -> str:
    total = max(0, int(seconds + 0.999))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}g {minutes:02d}p"
    if minutes:
        return f"{minutes}p {secs:02d}s"
    return f"{secs}s"
