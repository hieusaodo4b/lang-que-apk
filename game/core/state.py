"""Trạng thái người chơi: chỉ chứa dữ liệu thuần, chuyển qua lại JSON được."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import barn, data
from .poems import POEMS


def _int(value, default=0, low=0, high=10 ** 12) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError, OverflowError):
        return default


def _float(value, default=0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if 0 <= number < 1e12 else default


def _text(value, default="", limit=40) -> str:
    return value[:limit] if isinstance(value, str) and value.isprintable() else default


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []


@dataclass
class Plot:
    crop: str = ""            # "" = đất trống
    planted_at: float = 0.0   # thời điểm gieo hạt (epoch giây)
    watered_at: float = 0.0   # 0 = chưa tưới, cây chưa lớn
    ready_at: float = 0.0     # thời điểm chín

    def clear(self) -> None:
        self.crop, self.planted_at, self.watered_at, self.ready_at = "", 0.0, 0.0, 0.0

    def status(self, now: float) -> str:
        """empty | dry | growing | ready"""
        if not self.crop:
            return "empty"
        if not self.watered_at:
            return "dry"
        return "ready" if now >= self.ready_at else "growing"

    def remaining(self, now: float) -> float:
        return max(0.0, self.ready_at - now) if self.watered_at else 0.0

    def progress(self, now: float) -> float:
        if not self.crop or not self.watered_at:
            return 0.0
        total = self.ready_at - self.watered_at
        if total <= 0:
            return 1.0
        return max(0.0, min(1.0, (now - self.watered_at) / total))

    def to_dict(self) -> dict:
        return {"crop": self.crop, "planted_at": self.planted_at,
                "watered_at": self.watered_at, "ready_at": self.ready_at}

    @classmethod
    def from_dict(cls, raw) -> "Plot":
        raw = _dict(raw)
        crop = raw.get("crop", "")
        if not isinstance(crop, str) or crop not in data.CROPS:
            return cls()
        return cls(crop, _float(raw.get("planted_at")), _float(raw.get("watered_at")),
                   _float(raw.get("ready_at")))


def _animal(raw, pen: str) -> dict | None:
    """Một con vật trong file lưu, None nếu không phải giống của chuồng này."""
    raw = _dict(raw)
    kind = data.LIVESTOCK.get(raw["kind"]) if isinstance(raw.get("kind"), str) else None
    if kind is None or kind.pen != pen:
        return None
    ready = _int(raw.get("ready"), 0, 0, 10 ** 6) if kind.gives else 0
    return {"kind": kind.id, "age": min(float(kind.grow), _float(raw.get("age"))), "fed": min(float(kind.meal * kind.meals), _float(raw.get("fed"))),
            "work": min(float(kind.every), _float(raw.get("work"))), "ready": ready, "fine": _int(raw.get("fine"), 0, 0, ready),
            "at": _float(raw.get("at"))}


@dataclass
class Listing:
    item: str
    qty: int
    price: int                # giá Thóc cho một đơn vị

    def to_dict(self) -> dict:
        return {"item": self.item, "qty": self.qty, "price": self.price}


@dataclass
class Kiosk:
    rented_until: float = 0.0
    last_tick: float = 0.0
    till: int = 0             # tiền bán được, chờ chủ sạp thu
    sold: int = 0
    listings: list = field(default_factory=list)

    @property
    def rented(self) -> bool:
        return self.rented_until > 0

    def to_dict(self) -> dict:
        return {"rented_until": self.rented_until, "last_tick": self.last_tick,
                "till": self.till, "sold": self.sold,
                "listings": [entry.to_dict() for entry in self.listings]}

    @classmethod
    def from_dict(cls, raw) -> "Kiosk":
        raw = _dict(raw)
        listings = []
        for entry in _list(raw.get("listings"))[:max(data.KIOSK_SLOTS)]:
            entry = _dict(entry)
            item = entry.get("item")
            qty = _int(entry.get("qty"))
            if isinstance(item, str) and item in data.ITEMS and qty > 0:
                listings.append(Listing(item, qty, _int(entry.get("price"), 1, 1)))
        return cls(_float(raw.get("rented_until")), _float(raw.get("last_tick")),
                   _int(raw.get("till")), _int(raw.get("sold")), listings)


def fresh_runs() -> dict:
    """Tiến độ đầu ngày của một phó bản, mỗi mức một phần."""
    return {mode: {"deep": 1, "cleared": []} for mode in data.MODES}


@dataclass
class PlayerState:
    name: str = ""
    level: int = 1
    exp: int = 0
    thoc: int = data.START_THOC
    gold: int = data.START_GOLD
    inventory: dict = field(default_factory=lambda: dict(data.START_ITEMS))
    wardrobe: list = field(default_factory=lambda: list(data.DEFAULT_WARDROBE))
    equipped: dict = field(default_factory=lambda: dict(data.DEFAULT_EQUIPPED))
    plots: list = field(default_factory=lambda: [Plot() for _ in range(data.START_PLOTS)])
    kiosks: list = field(default_factory=lambda: [Kiosk() for _ in range(data.KIOSK_COUNT)])
    quest_day: str = ""
    quests: dict = field(default_factory=dict)      # id -> {"progress": int, "claimed": bool}
    quest_bonus: bool = False
    signs: list = field(default_factory=list)       # linh phù con giáp đang có, mã trong data.SIGNS
    active_day: str = ""                            # Bảng năng động: ngày của ba dòng dưới
    active: dict = field(default_factory=dict)      # việc trong data.TASKS -> hôm nay đã tính mấy lần
    active_spent: int = 0                           # hôm nay đã đổi hết mấy điểm
    active_taken: list = field(default_factory=list)      # các phần quà đã đổi, số thứ tự trong data.ACTIVE_GIFTS
    quiz_ready_at: float = 0.0
    iq_ready_at: float = 0.0                        # giờ Thầy tư móm hỏi lại
    fish_log: dict = field(default_factory=dict)    # loài cá -> số con đã câu được
    fish_best: dict = field(default_factory=dict)   # loài cá -> con nặng nhất, tính bằng gram
    crop_log: dict = field(default_factory=dict)    # nông sản biến dị -> số lần đã hái
    sky_shift: float = 0.0                          # lệnh thử /troi vặn đồng hồ trời đi bao nhiêu giây
    boat: str = next(iter(data.BOATS))              # chiếc xuồng đang đi ở Bến Thuyền
    traps: list = field(default_factory=list)       # lợp đang thả: {"x", "y", "bait", "ready_at"}
    pens: dict = field(default_factory=dict)        # chuồng đã dựng -> các con vật trong đó, xem barn.py
    forged: dict = field(default_factory=dict)      # vũ khí -> bậc rèn
    arts: dict = field(default_factory=dict)        # võ công -> bậc đã luyện (chưa ghi là bậc 1)
    art_slots: list = field(default_factory=lambda: [""] * data.ART_SLOTS)      # chiêu đặt ở phím 2, 3, 4
    pets: dict = field(default_factory=dict)        # thú cưng -> {"lv", "exp", "fed": độ no, "form": đã tiến hóa mấy lần}, chưa ghi là cấp 1 và đang no
    built: list = field(default_factory=list)       # công trình đã dựng lại, mã trong data.PROJECTS
    given: dict = field(default_factory=dict)       # đã góp gì cho công trình đang làm
    real_built: list | None = None                  # đang xem thử làng (/langmoi) thì đây mới là danh sách thật, chỉ nó được lưu
    orchard: list = field(default_factory=lambda: [0.0] * data.ORCHARD_TREES)      # giờ ra trái lại của từng cây quýt
    cooked: dict = field(default_factory=dict)      # món đã nấu -> số phần
    beaten: dict = field(default_factory=dict)      # quái, boss đã hạ -> số lần
    book: dict = field(default_factory=dict)        # trang Sổ làng -> số mốc đã nhận quà
    boss_ready_at: float = 0.0                      # lúc Trộm Gà quay lại
    boss_lines: dict = field(default_factory=dict)  # Bãi Tre kênh 2 trở đi: kênh -> lúc Trộm Gà ở đó quay lại
    boar_day: str = ""                              # ngày gần nhất đã nộp thịt heo cho Bá hộ Tèo
    boss_day: str = ""                              # ngày gần nhất đã nhận Gold của boss
    lair_ready_at: float = 0.0                      # như trên, cho Chằn Tinh
    lair_day: str = ""
    # ---- hồ sơ và chỉ số gốc, luật nằm trong stats.py
    marital_status: str = "Độc thân"
    created_at: str = ""                            # "2026-12-25 22:40:00"
    title: str = ""                                 # danh hiệu đang đeo
    wealth: str = ""                                # danh hiệu cao nhất theo số Thóc
    titles: list = field(default_factory=list)      # danh hiệu được trao riêng: Các Chủ, Sổ làng
    alchemy_rank: str = ""
    crafted: int = 0                                # số lần chế tạo trang bị và rèn vũ khí
    topup_points: int = 0
    stamina: int = data.STAMINA_MAX                 # Thể lực tại thời điểm stamina_at, đọc qua PlayerStats.stamina
    stamina_max: int = data.STAMINA_MAX
    stamina_at: float = 0.0
    training_points: int = 0
    aggression: int = 0
    skills: dict = field(default_factory=lambda: {key: {"lv": 1, "pct": 0.0} for key in data.SKILLS})
    # ---- Tàng Kinh Các: tầng đã mở và boss đã cho quà tính theo ngày
    tower_day: str = ""
    tower_bosses: list = field(default_factory=list)    # các tầng mà boss đã cho trang phục hôm nay
    tower_prize: bool = False                       # còn rương quà phó bản chưa mở
    tower_picks: list = field(default_factory=list)     # các món để chọn trong rương
    tower_passed: list = field(default_factory=list)    # các mức đã hạ được Các Chủ: từ đó vào thẳng được tầng kế trên, sang ngày mới vẫn còn
    # ---- Mê Cung: mọi thứ tính theo ngày, trừ rương Kho báu chưa mở
    maze_day: str = ""
    maze_tried: list = field(default_factory=lambda: [0] * len(data.MAZE))      # cổng đã thử của từng tầng: 1 cổng trái, 2 cổng phải, 3 cả hai
    maze_gifts: list = field(default_factory=list)      # các tầng đã cho thưởng hôm nay, tầng cuối là Kho báu
    maze_prize: bool = False                        # còn rương Kho báu chưa mở
    maze_picks: list = field(default_factory=list)
    maze_secrets: list = field(default_factory=list)    # các tầng mà rương trong lối ẩn hôm nay đã mở
    # ---- Gò Ma Đêm Trăng
    goma_best: dict = field(default_factory=dict)       # mức -> trụ được lâu nhất mấy giây
    goma_day: str = ""                              # ngày gần nhất đã được rương
    goma_prize: bool = False                        # còn rương chưa mở
    goma_picks: list = field(default_factory=list)
    # ---- Phu Tử Trận
    phutu_best: dict = field(default_factory=dict)      # mức -> xong cả lượt nhanh nhất mấy giây
    phutu_solved: dict = field(default_factory=dict)    # mức -> đã giải được mấy câu thơ
    phutu_seen: list = field(default_factory=list)      # các câu thơ đã gặp, để không gặp lại sớm
    phutu_day: str = ""                             # ngày của hai dòng dưới
    phutu_rank: int = 0                             # hôm nay đã nhận quà tới hạng mấy
    phutu_clean: bool = False                       # hôm nay đã được cộng IQ vì không sai chữ nào
    phutu_prize: bool = False                       # còn rương chưa mở
    phutu_picks: list = field(default_factory=list)
    phutu_chest: dict = field(default_factory=dict)     # trong rương đó có gì: {thoc, gold, items}
    # ---- ba mức độ khó: mỗi mức đi riêng từ tầng 1, còn quà mỗi ngày thì dùng chung
    modes: dict = field(default_factory=lambda: dict.fromkeys(data.MODE_PLACES, data.MODE))      # phó bản -> mức chọn lần gần nhất
    prize_modes: dict = field(default_factory=lambda: dict.fromkeys(data.MODE_PLACES, data.MODE))      # rương chưa mở được trao ở mức nào
    runs: dict = field(default_factory=lambda: {place: fresh_runs() for place in data.MODE_PLACES})      # phó bản -> mức -> tiến độ hôm nay
    map_id: str = "market"
    channel: int = 1
    settings: dict = field(default_factory=lambda: {
        "volume": 5, "music": 4, "fullscreen": False, "show_names": True, "shortcuts": True})

    # -------------------------------------------------- tiện ích đọc
    def run(self, place: str, mode: str = "") -> dict:
        """Tiến độ hôm nay của một phó bản: `deep` tầng sâu nhất vào được, `cleared` các tầng đã hết quái. Bỏ trống `mode` là mức đang chọn."""
        return self.runs[place][mode or self.modes[place]]

    @property
    def tower_floor(self) -> int:
        """Tầng cao nhất của Tàng Kinh Các vào thẳng được hôm nay, ở mức đang chọn."""
        return self.run("tower")["deep"]

    @tower_floor.setter
    def tower_floor(self, value: int) -> None:
        self.run("tower")["deep"] = value

    def tower_opens(self, floor: int, mode: str = "") -> bool:
        """Hôm nay vào thẳng được tầng này không."""
        return floor <= self.run("tower", mode)["deep"] or floor == data.TOWER_KEEP + 1 and (mode or self.modes["tower"]) in self.tower_passed

    @property
    def maze_deep(self) -> int:
        """Tầng Mê Cung sâu nhất đã tới hôm nay, ở mức đang chọn."""
        return self.run("maze")["deep"]

    @maze_deep.setter
    def maze_deep(self, value: int) -> None:
        self.run("maze")["deep"] = value

    @property
    def maze_cleared(self) -> list:
        """Các tầng Mê Cung đã hết quái hôm nay, ở mức đang chọn."""
        return self.run("maze")["cleared"]

    @maze_cleared.setter
    def maze_cleared(self, value: list) -> None:
        self.run("maze")["cleared"] = value

    def count(self, item: str) -> int:
        return self.inventory.get(item, 0)

    def pet_level(self, pet_id: str) -> int:
        return self.pets.get(pet_id, {}).get("lv", 1)

    def pet_form(self, pet_id: str) -> int:
        """Đã tiến hóa mấy lần."""
        return self.pets.get(pet_id, {}).get("form", 0)

    def pet_name(self, pet_id: str) -> str:
        form = self.pet_form(pet_id)
        return data.PET_FORMS[pet_id][form - 1] if form else data.ITEMS[pet_id].name

    def pet_skin(self, pet_id: str) -> str:
        """Mã hình của dạng hiện tại."""
        form = self.pet_form(pet_id)
        return f"{pet_id}_{form + 1}" if form else pet_id

    def pet_fed(self, pet_id: str) -> float:
        """Độ no, 0 là đói lả: chỉ đi theo chứ không đánh."""
        return self.pets.get(pet_id, {}).get("fed", data.PET_FULL)

    def boss_back(self, map_id: str) -> float:
        """Lúc boss của khu này (ở kênh đang chơi) quay lại."""
        line = data.line_of(map_id, self.channel)
        return self.boss_lines.get(line, 0.0) if line > 1 else getattr(self, data.GROUNDS[map_id].ready)

    def boss_wait(self, map_id: str, now: float) -> float:
        """Boss của khu này còn bao lâu nữa mới quay lại, 0 là đang ở đó. Đồng hồ máy chỉnh lùi thì coi như đã về."""
        ground = data.GROUNDS[map_id]
        left = self.boss_back(map_id) - now
        return left if 0 < left <= data.FOES[ground.foes[-1]].respawn else 0.0

    @property
    def active_points(self) -> int:
        """Điểm năng động hôm nay còn đổi được."""
        return sum(data.TASKS[key].points * count for key, count in self.active.items()) - self.active_spent

    @property
    def project(self) -> data.Project | None:
        """Công trình đang góp sức, None nếu đã dựng xong hết."""
        return next((project for project in data.PROJECTS.values() if project.id not in self.built), None)

    def exp_percent(self) -> float:
        if self.level >= data.MAX_LEVEL:
            return 100.0
        return 100.0 * self.exp / data.exp_to_next(self.level)

    # -------------------------------------------------- JSON
    def to_dict(self) -> dict:
        return {
            "version": data.SAVE_VERSION,
            "name": self.name, "level": self.level, "exp": self.exp,
            "thoc": self.thoc, "gold": self.gold,
            "inventory": dict(self.inventory),
            "wardrobe": list(self.wardrobe),
            "equipped": dict(self.equipped),
            "plots": [plot.to_dict() for plot in self.plots],
            "kiosks": [kiosk.to_dict() for kiosk in self.kiosks],
            "quest_day": self.quest_day,
            "quests": {key: dict(value) for key, value in self.quests.items()},
            "quest_bonus": self.quest_bonus,
            "signs": list(self.signs), "active_day": self.active_day, "active": dict(self.active), "active_spent": self.active_spent, "active_taken": list(self.active_taken),
            "quiz_ready_at": self.quiz_ready_at, "iq_ready_at": self.iq_ready_at,
            "fish_log": dict(self.fish_log), "fish_best": dict(self.fish_best),
            "crop_log": dict(self.crop_log), "sky_shift": self.sky_shift,
            "boat": self.boat, "traps": [dict(trap) for trap in self.traps],
            "pens": {key: [dict(animal) for animal in animals] for key, animals in self.pens.items()},
            "forged": dict(self.forged), "arts": dict(self.arts), "art_slots": list(self.art_slots),
            "pets": {key: dict(value) for key, value in self.pets.items()},
            "built": list(self.built if self.real_built is None else self.real_built), "given": dict(self.given), "orchard": list(self.orchard),
            "cooked": dict(self.cooked), "beaten": dict(self.beaten), "book": dict(self.book),
            "boss_ready_at": self.boss_ready_at, "boss_day": self.boss_day, "boar_day": self.boar_day,
            "boss_lines": {str(line): when for line, when in self.boss_lines.items()},
            "lair_ready_at": self.lair_ready_at, "lair_day": self.lair_day,
            "marital_status": self.marital_status, "created_at": self.created_at, "title": self.title,
            "wealth": self.wealth, "titles": list(self.titles),
            "alchemy_rank": self.alchemy_rank, "crafted": self.crafted, "topup_points": self.topup_points,
            "stamina": self.stamina, "stamina_max": self.stamina_max, "stamina_at": self.stamina_at,
            "training_points": self.training_points, "aggression": self.aggression,
            "skills": {key: dict(value) for key, value in self.skills.items()},
            "tower_day": self.tower_day, "tower_bosses": list(self.tower_bosses),
            "tower_prize": self.tower_prize, "tower_picks": list(self.tower_picks), "tower_passed": list(self.tower_passed),
            "maze_day": self.maze_day, "maze_tried": list(self.maze_tried),
            "maze_gifts": list(self.maze_gifts), "maze_prize": self.maze_prize, "maze_picks": list(self.maze_picks), "maze_secrets": list(self.maze_secrets),
            "goma_best": dict(self.goma_best), "goma_day": self.goma_day, "goma_prize": self.goma_prize, "goma_picks": list(self.goma_picks),
            "phutu_fast": dict(self.phutu_best), "phutu_solved": dict(self.phutu_solved), "phutu_seen": list(self.phutu_seen), "phutu_day": self.phutu_day, "phutu_rank": self.phutu_rank, "phutu_clean": self.phutu_clean,
            "phutu_prize": self.phutu_prize, "phutu_picks": list(self.phutu_picks), "phutu_chest": dict(self.phutu_chest),
            "modes": dict(self.modes), "prize_modes": dict(self.prize_modes),
            "runs": {place: {mode: {"deep": run["deep"], "cleared": list(run["cleared"])} for mode, run in runs.items()} for place, runs in self.runs.items()},
            "map_id": self.map_id, "channel": self.channel,
            "settings": dict(self.settings),
        }

    @classmethod
    def from_dict(cls, raw) -> "PlayerState":
        """Đọc dữ liệu cũ một cách khoan dung: trường hỏng thì dùng mặc định."""
        raw = _dict(raw)
        state = cls()
        name = raw.get("name", "")
        state.name = name[:data.NAME_MAX] if isinstance(name, str) else ""
        state.level = _int(raw.get("level"), 1, 1, data.MAX_LEVEL)
        state.exp = _int(raw.get("exp"))
        if state.level < data.MAX_LEVEL:
            state.exp = min(state.exp, data.exp_to_next(state.level) - 1)
        state.thoc = _int(raw.get("thoc"), data.START_THOC)
        state.gold = _int(raw.get("gold"), data.START_GOLD)

        if isinstance(raw.get("inventory"), dict):
            state.inventory = {
                key: _int(value) for key, value in raw["inventory"].items()
                if key in data.ITEMS and data.ITEMS[key].kind != "cosmetic" and _int(value) > 0}

        for item in _list(raw.get("wardrobe")):
            if (isinstance(item, str) and item in data.ITEMS
                    and data.ITEMS[item].kind == "cosmetic" and item not in state.wardrobe):
                state.wardrobe.append(item)
        for slot, item in _dict(raw.get("equipped")).items():
            if slot not in data.SLOTS or not isinstance(item, str):
                continue
            if item == "":
                state.equipped[slot] = ""
            elif item in state.wardrobe and data.ITEMS[item].slot == slot:
                state.equipped[slot] = item

        plots = [Plot.from_dict(entry) for entry in _list(raw.get("plots"))][:data.MAX_PLOTS]
        while len(plots) < data.START_PLOTS:
            plots.append(Plot())
        state.plots = plots
        kiosks = [Kiosk.from_dict(entry) for entry in _list(raw.get("kiosks"))][:data.KIOSK_COUNT]
        while len(kiosks) < data.KIOSK_COUNT:
            kiosks.append(Kiosk())
        state.kiosks = kiosks

        day = raw.get("quest_day", "")
        state.quest_day = day if isinstance(day, str) else ""
        for key, value in _dict(raw.get("quests")).items():
            if key in data.QUESTS:
                value = _dict(value)
                state.quests[key] = {"progress": _int(value.get("progress")),
                                     "claimed": value.get("claimed") is True}
        state.quest_bonus = raw.get("quest_bonus") is True
        state.signs = [key for key in data.SIGNS if key in _list(raw.get("signs"))]
        state.active_day = _text(raw.get("active_day"))
        state.active = {key: count for key, value in _dict(raw.get("active")).items() if key in data.TASKS and (count := _int(value, 0, 0, data.TASKS[key].times)) > 0}
        state.active_taken = [index for index in range(len(data.ACTIVE_GIFTS)) if index in _list(raw.get("active_taken"))]
        state.active_spent = sum(data.ACTIVE_GIFTS[index][0] for index in state.active_taken)
        state.quiz_ready_at = _float(raw.get("quiz_ready_at"))
        state.iq_ready_at = _float(raw.get("iq_ready_at"))
        state.fish_log = {key: _int(count) for key, count in _dict(raw.get("fish_log")).items()
                          if key in data.FISH_LOG and _int(count) > 0}
        state.fish_best = {key: _int(grams) for key, grams in _dict(raw.get("fish_best")).items()
                           if key in state.fish_log and _int(grams) > 0}
        state.crop_log = {key: _int(count) for key, count in _dict(raw.get("crop_log")).items() if key in data.MUTANT_CROPS and _int(count) > 0}
        state.sky_shift = _float(raw.get("sky_shift"))
        if isinstance(raw.get("boat"), str) and raw["boat"] in data.BOATS:
            state.boat = raw["boat"]
        left, top, width, height = data.RIVER
        for trap in _list(raw.get("traps"))[:data.BOATS[state.boat].traps]:
            trap = _dict(trap)
            x, y, bait = _int(trap.get("x")), _int(trap.get("y")), trap.get("bait")
            if isinstance(bait, str) and bait in data.BAITS and left <= x <= left + width and top <= y <= top + height:
                state.traps.append({"x": x, "y": y, "bait": bait, "ready_at": _float(trap.get("ready_at"))})
        for key, animals in _dict(raw.get("pens")).items():
            if key in data.PENS:
                state.pens[key] = [animal for animal in (_animal(entry, key) for entry in _list(animals)) if animal][:data.PENS[key].room]
        state.forged = {key: min(_int(rank), len(data.FORGE)) for key, rank in _dict(raw.get("forged")).items()
                        if key and key in data.WEAPONS and _int(rank) > 0}
        state.arts = {key: min(_int(rank), data.ART_MAX) for key, rank in _dict(raw.get("arts")).items()
                      if key in data.ARTS and _int(rank) > 1}
        for index, key in enumerate(_list(raw.get("art_slots"))[:data.ART_SLOTS]):
            if isinstance(key, str) and key in data.ARTS and key not in state.art_slots:
                state.art_slots[index] = key
        for key, value in _dict(raw.get("pets")).items():
            if key in data.PETS:
                value = _dict(value)
                level = _int(value.get("lv"), 1, 1, state.level)
                state.pets[key] = {"lv": level, "exp": _int(value.get("exp"), 0, 0, data.pet_exp_to_next(level)),
                                   "fed": min(data.PET_FULL, _float(value["fed"], data.PET_FULL)) if "fed" in value else data.PET_FULL}      # file cũ chưa có độ no
                form = _int(value.get("form"), 0, 0, len(data.PET_FORMS[key]))
                if form:
                    state.pets[key]["form"] = form
        state.built = [key for key in data.PROJECTS if key in _list(raw.get("built"))]
        if state.project:                                 # góp thừa (bản mới cần ít hơn) thì chỉ giữ vừa đủ
            given, wants = _dict(raw.get("given")), state.project.wants
            state.given = {key: min(_int(given.get(key)), need) for key, need in wants.items() if _int(given.get(key)) > 0}
            if state.given == wants:                      # đã đủ hết mà chưa dựng: chừa lại 1 Thóc để người chơi bấm góp nốt
                state.given["thoc"] -= 1
        for index, ready in enumerate(_list(raw.get("orchard"))[:data.ORCHARD_TREES]):
            state.orchard[index] = _float(ready)
        dishes = data.book_entries("mon")
        state.cooked = {key: _int(count) for key, count in _dict(raw.get("cooked")).items() if key in dishes and _int(count) > 0}
        state.beaten = {key: _int(count) for key, count in _dict(raw.get("beaten")).items() if key in data.FOES and _int(count) > 0}
        state.book = {key: min(_int(count), len(data.BOOK[key].marks)) for key, count in _dict(raw.get("book")).items()
                      if key in data.BOOK and _int(count) > 0}
        state.boss_ready_at = _float(raw.get("boss_ready_at"))
        waits = _dict(raw.get("boss_lines"))
        state.boss_lines = {line: _float(waits.get(str(line))) for line in data.LINES if line > 1 and _float(waits.get(str(line)))}
        state.boar_day = raw["boar_day"] if isinstance(raw.get("boar_day"), str) else ""
        state.boss_day = raw["boss_day"] if isinstance(raw.get("boss_day"), str) else ""
        state.lair_ready_at, state.lair_day = _float(raw.get("lair_ready_at")), _text(raw.get("lair_day"))
        state.marital_status = _text(raw.get("marital_status")) or state.marital_status
        state.titles = [title for title in dict.fromkeys(_text(entry) for entry in _list(raw.get("titles"))) if title]
        for key in ("created_at", "title", "wealth", "alchemy_rank"):
            setattr(state, key, _text(raw.get(key)))
        for key in ("crafted", "topup_points", "training_points", "aggression"):
            setattr(state, key, _int(raw.get(key)))
        usual = data.STAMINA_MAX + data.STAMINA_PER_LEVEL * (state.level - 1)       # file lưu cũ chưa có Thể lực
        state.stamina_max = _int(raw.get("stamina_max"), usual, 1, 10 ** 6)
        state.stamina = _int(raw.get("stamina"), state.stamina_max, 0, state.stamina_max)
        state.stamina_at = _float(raw.get("stamina_at"))
        for key, value in _dict(raw.get("skills")).items():
            if key in data.SKILLS:
                value = _dict(value)
                pct = min(_float(value.get("pct")), 1e6 if key == "strength" else 99.9999)
                state.skills[key] = {"lv": _int(value.get("lv"), 1, 1, data.SKILL_MAX), "pct": pct}
        state.tower_day = _text(raw.get("tower_day"))
        old = {"tower": {"deep": raw.get("tower_floor")}, "maze": {"deep": raw.get("maze_deep"), "cleared": raw.get("maze_cleared")}}      # file cũ chưa chia mức
        for place, last in data.MODE_PLACES.items():
            for key in ("modes", "prize_modes"):
                mode = _dict(raw.get(key)).get(place)
                getattr(state, key)[place] = mode if isinstance(mode, str) and mode in data.MODES else data.MODE
            saved = _dict(_dict(raw.get("runs")).get(place)) or {data.MODE: old.get(place)}
            for mode in data.MODES:
                run = _dict(saved.get(mode))
                state.runs[place][mode] = {"deep": _int(run.get("deep"), 1, 1, last), "cleared": [floor for floor in range(1, last + 1) if floor in _list(run.get("cleared"))]}
        state.tower_bosses = [floor for floor in range(1, len(data.TOWER) + 1) if floor in _list(raw.get("tower_bosses"))]
        state.tower_prize = raw.get("tower_prize") is True
        state.tower_picks = [key for key in _list(raw.get("tower_picks")) if key in data.TOWER_GEAR][:3]
        old = [data.MODE] if data.TOWER_TITLE in state.titles else []      # file lưu trước khi có tầng 6: danh hiệu cho biết đã từng hạ Các Chủ
        state.tower_passed = [mode for mode in data.MODES if mode in _list(raw.get("tower_passed", old))]
        floors = range(1, len(data.MAZE) + 1)
        state.maze_day = _text(raw.get("maze_day"))
        state.maze_gifts = [floor for floor in floors if floor in _list(raw.get("maze_gifts"))]
        for index, tried in enumerate(_list(raw.get("maze_tried"))[:len(data.MAZE)]):
            state.maze_tried[index] = _int(tried, 0, 0, 3)
        state.maze_secrets = [floor for floor in floors if floor in _list(raw.get("maze_secrets"))]
        state.maze_prize = raw.get("maze_prize") is True
        state.maze_picks = [key for key in _list(raw.get("maze_picks")) if key in data.TOWER_GEAR][:3]
        state.goma_best = {mode: _int(seconds) for mode, seconds in _dict(raw.get("goma_best")).items() if mode in data.MODES and _int(seconds) > 0}
        state.goma_day, state.goma_prize = _text(raw.get("goma_day")), raw.get("goma_prize") is True
        state.goma_picks = [key for key in _list(raw.get("goma_picks")) if key in data.TOWER_GEAR][:3]
        state.phutu_best = {mode: _int(seconds) for mode, seconds in _dict(raw.get("phutu_fast")).items() if mode in data.MODES and _int(seconds) > 0}
        solved, old = _dict(raw.get("phutu_solved")), _dict(raw.get("phutu_best"))      # phutu_best là kỷ lục thời mỗi lượt một câu, không so được nữa, chỉ cho biết đã từng giải ít nhất một câu
        state.phutu_solved = {mode: count for mode in data.MODES if (count := max(_int(solved.get(mode)), int(mode in state.phutu_best or _int(old.get(mode)) > 0))) > 0}
        state.phutu_seen = [line for line in dict.fromkeys(_text(entry, limit=200) for entry in _list(raw.get("phutu_seen"))) if any(line in lines for lines in POEMS.values())]
        state.phutu_day, state.phutu_clean = _text(raw.get("phutu_day")), raw.get("phutu_clean") is True
        state.phutu_rank = _int(raw.get("phutu_rank"), 0, 0, len(data.VERSE_RANKS))
        state.phutu_picks = [key for key in _list(raw.get("phutu_picks")) if key in data.TOWER_GEAR][:3]
        chest, most = _dict(raw.get("phutu_chest")), data.verse_prize("kho", 0, len(data.VERSE_RANKS))
        state.phutu_chest = {"thoc": _int(chest.get("thoc"), 0, 0, 9 * most["thoc"]), "gold": _int(chest.get("gold"), 0, 0, 9 * most["gold"]),
                             "items": {key: _int(amount, 0, 0, 99) for key, amount in _dict(chest.get("items")).items() if key in most["items"] and _int(amount) > 0}}
        state.phutu_prize = raw.get("phutu_prize") is True and state.phutu_chest["thoc"] > 0
        if not state.phutu_prize:
            state.phutu_chest = {}
        # Lưu ở khu đánh quái thì lần sau bắt đầu từ Chợ Làng.
        state.map_id = raw.get("map_id") if raw.get("map_id") in data.MAPS and raw["map_id"] not in (*data.HUNT_MAPS, data.MAZE_ROOM, data.ARENA_MAP) else "market"
        state.channel = _int(raw.get("channel"), 1, 1, data.CHANNEL_COUNT)

        settings = _dict(raw.get("settings"))
        state.settings["volume"] = _int(settings.get("volume"), 5, 0, 10)
        state.settings["music"] = _int(settings.get("music"), 4, 0, 10)
        for key in ("fullscreen", "show_names", "shortcuts"):
            if isinstance(settings.get(key), bool):
                state.settings[key] = settings[key]
        return state
