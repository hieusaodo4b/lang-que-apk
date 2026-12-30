"""Xưởng hình: những món đồ và NPC do chủ dự án tự thêm, tự căn chỉnh ngay trong game.

Tầng core, không import pygame. Phần ghép hình nằm ở client/fitting.py, màn hình nằm ở client/studio.py.
Mọi thứ của Xưởng nằm gọn trong thư mục assets/xuong, hình gốc của game không bao giờ bị ghi đè:
    xuong.json              món nào, căn ra sao, NPC mặc gì, giá nào đã đổi trong Bảng giá
    goc/<mã>.png            hình người chơi đưa vào, để lần sau căn lại từ đầu mà không bị nhòe
    characters/, items/     hình đã căn xong, được dùng thay cho hình cùng tên trong assets/
Xóa cả thư mục đó là game trở về nguyên bản.
"""
from __future__ import annotations

import dataclasses
import json
import os
import re
from pathlib import Path

from . import data, wardrobe

FILE = "xuong.json"
OWN = re.compile(r"[a-z]+_xh(\d+)")               # mã của món tự làm, ví dụ hat_xh3
CODE = re.compile(r"[a-z0-9_]{1,60}")              # mã dùng làm tên file, chặn đường dẫn lạ
SLOTS = tuple(slot for slot in data.SLOTS if slot != "pet")
NAME_LIMIT = 24
PRICE_LIMIT = 10_000_000
DESC = "Món tự làm trong Xưởng hình."
FIT = {"x": 0, "y": 0, "percent": 100, "angle": 0, "flip": False, "steps": {}}
PERCENT = (5, 400)

# Bản gốc, chụp lại trước khi Xưởng thay đổi gì
_NPCS, _FOLK, _FOES = dict(data.NPCS), dict(data.FOLK), dict(data.FOES)
_ITEMS, _PENS, _BEASTS, _RENT = dict(data.ITEMS), dict(data.PENS), dict(data.LIVESTOCK), data.KIOSK_RENT
# Mã trong Bảng giá: vật phẩm giữ nguyên mã, chuồng, con giống và sạp có thêm chữ đứng trước
YARD = (*(f"pen:{key}" for key in _PENS), *(f"beast:{key}" for key in _BEASTS), *(f"stall:{index}" for index in range(len(_RENT))))
FIELDS = {"thoc": "buy_thoc", "gold": "buy_gold", "value": "value"}       # tên trong Bảng giá -> tên trong data.Item


def _number(value, usual, low, high):
    fine = isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) < 1e9
    return max(low, min(high, round(value))) if fine else usual


def clean_fit(raw) -> dict:
    """Cách căn một hình: dời x, y (pixel), cỡ %, góc xoay, lật; `steps` là phần dời thêm của riêng từng nhịp bước."""
    raw = raw if isinstance(raw, dict) else {}
    steps = raw.get("steps") if isinstance(raw.get("steps"), dict) else {}
    return {"x": _number(raw.get("x"), 0, -200, 200), "y": _number(raw.get("y"), 0, -200, 200),
            "percent": _number(raw.get("percent"), 100, *PERCENT), "angle": _number(raw.get("angle"), 0, -360, 360) % 360,
            "flip": raw.get("flip") is True,
            "steps": {str(step): [_number(value, 0, -60, 60) for value in steps[str(step)]] for step in range(5)
                      if isinstance(steps.get(str(step)), list) and len(steps[str(step)]) == 2}}


def clean_name(value) -> str:
    return " ".join(value.split())[:NAME_LIMIT] if isinstance(value, str) and value.isprintable() else ""


class Workshop:
    """Đọc, ghi và đưa đồ của Xưởng vào các bảng của `data`."""

    def __init__(self, folders, inbox: Path | None = None):
        self.folders = [Path(folder) for folder in folders]       # thư mục đầu là nơi ghi
        self.inbox = Path(inbox) if inbox else None              # nơi người chơi bỏ PNG mới vào
        self.items: dict[str, dict] = {}
        self.npcs: dict[str, dict] = {}
        self.folk: dict[str, dict] = {}                          # tên gốc của dân làng -> thay đổi
        self.prices: dict[str, dict] = {}                        # mã trong Bảng giá -> những con số khác giá gốc

    @property
    def home(self) -> Path:
        if not self.folders:
            raise OSError("chưa có thư mục cho Xưởng hình")
        return self.folders[0]

    def find(self, name: str) -> Path | None:
        """File trong Xưởng, kể cả bản đóng gói kèm .exe."""
        return next((folder / name for folder in self.folders if (folder / name).is_file()), None)

    # -------------------------------------------------- file
    def load(self) -> None:
        self.items, self.npcs, self.folk, self.prices = {}, {}, {}, {}
        for name in (FILE, f"{FILE}.bak"):
            path = self.find(name)
            if not path:
                continue
            try:
                raw = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError) as error:
                print(f"[xuong] Bỏ qua {path}: {error}")
                continue
            if isinstance(raw, dict):
                self._read(raw)
                break
        self.apply()

    def _read(self, raw: dict) -> None:
        def table(name):
            found = raw.get(name)
            return {key: value for key, value in found.items() if isinstance(value, dict)} if isinstance(found, dict) else {}
        self.items, taken = {}, {item.name for key, item in data.ITEMS.items() if not OWN.fullmatch(key)}
        for key, entry in table("items").items():
            own = bool(OWN.fullmatch(key))
            slot = entry.get("slot") if own else getattr(data.ITEMS.get(key), "slot", "")
            if slot not in SLOTS or own and not key.startswith(f"{slot}_"):
                continue
            name = clean_name(entry.get("name")) or "Món tự làm"
            while own and name in taken:                          # tên món không được trùng nhau
                name = f"{name[:NAME_LIMIT - 2]} *"
                if name in taken:
                    name = key
            taken.add(name)
            swing = entry.get("swing")
            self.items[key] = {
                "slot": slot, "own": own, "source": own or entry.get("source") is True, "name": name,
                "price": _number(entry.get("price"), 1000, 0, PRICE_LIMIT), "full": entry.get("full") is True and slot == "outfit",
                "cover": _number(entry.get("cover"), 0, 0, 84), "hood": entry.get("hood") is True, "back": entry.get("back") is not False,
                "swing": [_number(value, 0, -360, 360) for value in swing] if isinstance(swing, list) and len(swing) == 2 else None,
                "fit": clean_fit(entry.get("fit"))}
        self.npcs = {key: self._person(value) for key, value in table("npcs").items() if key in _NPCS}
        self.folk = {key: self._person(value) for key, value in table("folk").items() if key in _FOLK}
        self.prices = {}
        for key, entry in table("prices").items():
            self.set_price(key, entry)

    @staticmethod
    def _person(raw: dict) -> dict:
        look, image = raw.get("look"), raw.get("image")
        look = {slot: item for slot, item in look.items() if slot in data.SLOTS and isinstance(item, str) and CODE.fullmatch(item)} \
            if isinstance(look, dict) else {}
        return {"name": clean_name(raw.get("name")), "look": look,
                "image": {"fit": clean_fit(image.get("fit")), "frames": _number(image.get("frames"), 1, 1, 4)} if isinstance(image, dict) else None}

    def save(self) -> None:
        """Ghi file tạm rồi mới thay, giữ lại bản trước: mất file này là người chơi mất luôn đồ tự làm trong tủ."""
        path = self.home / FILE
        self.prices = {key: entry for key, entry in self.prices.items() if self.usual(key)}      # món tự làm bị xóa thì giá của nó cũng bỏ
        path.parent.mkdir(parents=True, exist_ok=True)
        draft = path.with_suffix(".tmp")
        draft.write_text(json.dumps({"items": self.items, "npcs": self.npcs, "folk": self.folk, "prices": self.prices}, ensure_ascii=False, indent=1), encoding="utf-8")
        if path.is_file():
            os.replace(path, path.with_name(f"{FILE}.bak"))
        os.replace(draft, path)

    # -------------------------------------------------- đưa vào game
    def apply(self) -> None:
        """Đặt lại các bảng của data theo Xưởng. Gọi lại bao nhiêu lần cũng được."""
        for key in [key for key in data.ITEMS if OWN.fullmatch(key)]:
            del data.ITEMS[key]
            data.GEAR.pop(key, None)
        for key, entry in self.items.items():
            if entry["own"]:
                slot, price = entry["slot"], entry["price"]
                data.ITEMS[key] = data.Item(key, entry["name"], "cosmetic", DESC, buy_thoc=price, slot=slot, full=entry["full"])
                kind = ("full" if entry["full"] else "top") if slot == "outfit" else slot
                data.GEAR[key] = wardrobe.gear(kind, price, int(OWN.fullmatch(key)[1]))
        self._price_tags()
        for key, npc in _NPCS.items():
            data.NPCS[key] = data.Npc(key, self.name("npc", key), self.look("npc", key)) if key in self.npcs else npc
        people = {self.name("folk", key): self.look("folk", key) for key in _FOLK}
        data.FOLK.clear()
        data.FOLK.update(people)
        for key, foe in _FOES.items():
            data.FOES[key] = dataclasses.replace(foe, name=self.name("npc", foe.npc)) if foe.npc in self.npcs else foe

    # -------------------------------------------------- bảng giá
    def usual(self, key: str) -> dict:
        """Giá gốc của một mục trong Bảng giá; mục không có thì trả về rỗng. Chỉ những con số có mặt ở đây mới sửa được:
        thoc, gold là giá mua (đều 0 là không bán), value là giá gốc khi bán ra, sell là tiền bán con vật đã lớn."""
        group, _, name = key.partition(":")
        if group == "pen" and name in _PENS:
            return {"thoc": _PENS[name].thoc}
        if group == "beast" and name in _BEASTS:
            return {"thoc": _BEASTS[name].thoc, **({"sell": _BEASTS[name].sell} if _BEASTS[name].sell else {})}
        if key in YARD:
            return {"thoc": _RENT[int(name)]}
        if key in self.items and self.items[key]["own"]:
            return {"thoc": self.items[key]["price"], "gold": 0}
        item = _ITEMS.get(key)
        if not item:
            return {}
        return {**({"thoc": item.buy_thoc, "gold": item.buy_gold} if item.kind not in ("crop", "fish") else {}), **({"value": item.value} if item.value else {})}

    def price(self, key: str) -> dict:
        """Giá đang dùng."""
        return {**self.usual(key), **self.prices.get(key, {})}

    def set_price(self, key: str, values: dict) -> None:
        """Ghi nhận giá mới, chỉ giữ con số khác giá gốc. Giá mua là Thóc hoặc Gold chứ không cả hai; ngoài giá mua ra thì ít nhất là 1."""
        usual = self.usual(key)
        fresh = {name: _number(values.get(name), old, 0 if "gold" in usual and name in ("thoc", "gold") else 1, PRICE_LIMIT) for name, old in usual.items()}
        if fresh.get("gold") and fresh["thoc"]:
            fresh["gold" if fresh["gold"] == usual["gold"] else "thoc"] = 0
        fresh = {name: value for name, value in fresh.items() if value != usual[name]}
        self.prices.pop(key, None)
        if fresh:
            self.prices[key] = fresh

    def _price_tags(self) -> None:
        """Dán giá mới lên các bảng của data rồi xếp lại hàng lên tiệm. Chỉ số của món đồ không đổi theo giá."""
        def tagged(first, prefix=""):
            return {key: dataclasses.replace(entry, **self.prices[prefix + key]) if prefix + key in self.prices else entry for key, entry in first.items()}
        data.PENS.update(tagged(_PENS, "pen:"))
        data.LIVESTOCK.update(tagged(_BEASTS, "beast:"))
        data.KIOSK_RENT = tuple(self.price(f"stall:{index}")["thoc"] for index in range(len(_RENT)))
        for key in [*_ITEMS, *(key for key in data.ITEMS if OWN.fullmatch(key))]:
            item, changes = _ITEMS.get(key) or data.ITEMS[key], self.prices.get(key, {})
            root, times = data.root_item(key)
            origin = self.prices.get(root, {}) if root != key else {}
            if "value" in origin and not changes:                 # cá, nông sản biến dị ăn theo giá món gốc
                changes = {"value": min(PRICE_LIMIT, origin["value"] * times)}
            data.ITEMS[key] = dataclasses.replace(item, **{FIELDS[name]: value for name, value in changes.items()}) if changes else item
        for name, goods in data.shelves().items():
            data.SHOP_TABS[name][:] = goods

    # -------------------------------------------------- người
    def _entry(self, kind: str, key: str) -> dict | None:
        return (self.npcs if kind == "npc" else self.folk).get(key)

    @staticmethod
    def first(kind: str, key: str) -> tuple[str, dict]:
        """(tên, bộ đồ) nguyên bản."""
        return (_NPCS[key].name, dict(_NPCS[key].look)) if kind == "npc" else (key, dict(_FOLK[key]))

    @staticmethod
    def image_id(kind: str, key: str) -> str:
        """Mã hình riêng của một người; dân làng gọi theo số thứ tự vì tên có dấu."""
        return f"rieng_{key}" if kind == "npc" else f"rieng_dan_{tuple(_FOLK).index(key) + 1}"

    def name(self, kind: str, key: str) -> str:
        entry = self._entry(kind, key)
        return entry["name"] if entry and entry["name"] else self.first(kind, key)[0]

    def look(self, kind: str, key: str) -> dict:
        """Bộ đồ đang dùng; ô `image` là hình riêng thay cho cả người."""
        entry = self._entry(kind, key)
        if not entry:
            return self.first(kind, key)[1]
        return {**entry["look"], **({"image": self.image_id(kind, key)} if entry["image"] else {})}

    @staticmethod
    def people() -> list[tuple[str, str]]:
        return [("npc", key) for key in _NPCS] + [("folk", key) for key in _FOLK]

    @staticmethod
    def is_boss(key: str) -> bool:
        return any(foe.npc == key for foe in _FOES.values())

    def name_taken(self, name: str, kind: str, key: str) -> bool:
        return any(self.name(*other).casefold() == name.casefold() for other in self.people() if other != (kind, key))

    def set_person(self, kind: str, key: str, name: str, look: dict, image: dict | None) -> None:
        """Ghi nhận bộ đồ mới; giống hệt nguyên bản thì thôi không ghi gì."""
        table, look = self.npcs if kind == "npc" else self.folk, {slot: item for slot, item in look.items() if item and slot != "image"}
        if (name, look) == self.first(kind, key) and not image:
            table.pop(key, None)
        else:
            table[key] = {"name": name, "look": look, "image": image}

    # -------------------------------------------------- món đồ
    def new_id(self, slot: str) -> str:
        used = [int(OWN.fullmatch(key)[1]) for key in self.items if OWN.fullmatch(key)]
        return f"{slot}_xh{max(used, default=0) + 1}"

    def wearers(self, item: str) -> list[str]:
        """Những NPC, dân làng đang mặc món này."""
        return [self.name(*person) for person in self.people() if item in self.look(*person).values()]

    def item_name_taken(self, name: str, item: str = "") -> bool:
        return any(entry.name.casefold() == name.casefold() for key, entry in data.ITEMS.items() if key != item)
