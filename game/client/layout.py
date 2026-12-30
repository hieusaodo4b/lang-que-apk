"""Chỗ đứng và cỡ tự chỉnh của NPC, quái, boss, nhà cửa, cây cối: đọc, kiểm tra, đổi và ghi assets/maps/vi_tri.json.

Vị trí gốc nằm trong maps.py, village_maps.py, tower_maps.py, maze_maps.py; file chỉ ghi những chỗ khác với gốc.
Mỗi chỗ là (x, y) hoặc (x, y, cỡ theo phần trăm); thiếu cỡ là cỡ gốc.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pygame

from ..core import data
from ..core.field import SAFE_ZONE
from .maps import CELL, GameMap

FILE = "vi_tri.json"
SMALL, BIG, HUGE = 50, 200, 300               # cỡ nhỏ nhất, lớn nhất của người và quái, lớn nhất của đồ vật (%)
NAMES = {"stall_closed": "Sạp cho thuê", "shop": "Tiệm tạp hóa", "shop_seed": "Tiệm hạt giống", "shop_clothes": "Cửa hàng quần áo", "ghe_hang": "Ghe đồ câu", "nha_san": "Nhà sàn", "htx": "Nhà HTX", "farmhouse": "Nhà của bạn", "manor": "Nhà Bá hộ",
         "hut": "Lò võ", "coconut": "Cây dừa", "bamboo": "Bụi tre", "grove": "Bụi tre", "grass_tuft": "Bụi cỏ", "tangerine": "Cây quýt",
         "peach": "Cây đào", "noel_tree": "Cây thông", "sign": "Bảng KHU VỰC", "sign_orchard": "Bảng tên khu", "sign_dojo": "Bảng tên khu", "sign_farm": "Bảng Trồng trọt", "sign_wharf": "Bảng tên khu", "luc_binh": "Lục bình", "coc_luoi": "Cọc lưới",
         "dock": "Cầu gỗ", "pier": "Cầu gỗ", "gieng_sap": "Giếng làng", "gieng_moi": "Giếng làng", "mang_nuoc": "Máng tre", "vung_nuoc": "Vũng nước", "quyt_can": "Cây quýt", "rao_gay": "Rào gãy",
         "lo_ren_hu": "Lò rèn", "lo_ren": "Lò rèn", "boat": "Thuyền", "sampan": "Xuồng", "lotus": "Hoa sen", "reeds": "Bụi lau", "well": "Giếng",
         "scarecrow": "Bù nhìn", "fence": "Hàng rào", "jars": "Chum", "basket": "Giỏ quýt", "crate": "Thùng gỗ", "rock": "Tảng đá",
         "coop": "Chuồng gà", "sandbag": "Bao tập", "sandbag_nau": "Bao tập", "sandbag_trang": "Bao tập", "sandbag_xanh": "Bao tập", "bao_dung": "Bao đấm", "dummy": "Mộc nhân", "rack": "Kệ tạ", "bang_vang": "Bảng Vàng", "bia_thi_si": "Bia Thi Sĩ", "barbell_down": "Tạ đòn", "barbell_up": "Tạ đòn",
         "cong_dong": "Cổng lên tầng", "ruong_dong": "Rương quà", "ke_sach": "Kệ sách", "chong_sach": "Chồng sách", "lu_huong": "Lư hương",
         "chum_la": "Đống lá", "den_tru": "Đèn trụ", "cot": "Cột", "tuong_dong": "Tượng đồng",
         "duoc": "Đuốc", "bang_to": "Khối băng lớn", "bang_nho": "Khối băng nhỏ", "mang_da": "Măng đá", "nam_sang": "Nấm sáng",
         "cong_xanh": "Cổng Mê Cung", "ruong_kho": "Rương Kho báu", "tre_ma": "Bụi tre", "goc_cay": "Gốc cây", "khuc_go": "Khúc gỗ", "nam_tim": "Cụm nấm", "pha_le": "Pha lê",
         "da_than_bi": "Đá thần bí", "thap_da": "Tháp đá", "cay_rung": "Cây rừng",
         "bia_mo": "Bia mộ", "bia_nga": "Bia mộ", "mo_dat": "Nấm mồ", "cay_kho": "Cây khô", "dong_xuong": "Đống xương",
         "gac_khue": "Gác Khuê", "cau_doi": "Câu đối", "bia_rua": "Bia rùa", "ban_do": "Bàn Thầy Đồ", "ghe_hoc": "Bàn học", "nghien": "Nghiên mực", "hang_chuot": "Hang chuột",
         "cay_dao_tien": "Cây đào tiên", "ban_da": "Bàn đá", "guong_dung": "Gương đứng", "guong_vo": "Gương vỡ", "den_nguyet": "Đèn nguyệt", "dai_chuong": "Chuông lớn", "trong_dai": "Trống lớn", "cot_rong": "Cột rồng", "tuong_ho_phap": "Tượng hộ pháp", "den_da": "Đèn đá", "cay_tung": "Cây tùng"}


class Layout:
    """Những thứ dời được trên một bản đồ.

    Mã: tên NPC, quai_1, quai_2..., boss; đồ vật thì dùng mã hành động (htx, kiosk:0) hoặc
    tên ảnh kèm số thứ tự (coconut_1).
    """

    def __init__(self, game_map: GameMap):
        self.map = game_map
        self.base: dict[str, tuple[int, int]] = {}      # vị trí gốc
        self.usual: dict[str, int] = {}                 # cỡ gốc
        self.names: dict[str, str] = {}
        self.pieces: dict[str, list] = {}               # NPC, đồ vật -> [(vật thể, ô chắn đường ở chân)], học trò và bao tập đang đấm kéo theo nhau
        count: dict[str, int] = {}                      # ảnh -> đã gặp mấy cái
        self.spare: dict[str, list] = {}                # chỗ đã chỉnh của những món chỉ có trước hoặc sau khi dựng lại công trình
        self._origin: dict[int, tuple] = {}             # id(vật thể) -> chỗ đứng, chỗ người chơi đứng, ô chắn, cỡ lúc đầu
        for prop in game_map.props:
            image, key = prop.image.rpartition("/")[2], prop.npc or prop.action or prop.key
            if not key:
                count[image] = count.get(image, 0) + 1
                key = f"{image}_{count[image]}"
            pals = [other for other in game_map.props if other.action and other.action == prop.drill or prop.action and other.drill == prop.action]
            self.pieces[key] = [(piece, piece.block) for piece in (prop, *pals)]
            self._origin[id(prop)] = (prop.x, prop.y, prop.stand, prop.block.copy() if prop.block else None, prop.percent)
            self.base[key], self.usual[key] = (prop.x, prop.y), prop.percent
            self.names[key] = data.NPCS[prop.npc].name if prop.npc else NAMES.get(image, image)
        spot = next((entry for entry in (*data.TOWER, *data.MAZE) if entry.map == game_map.id), None)
        self.maze = data.MAZE_MAPS.index(game_map.id) + 1 if game_map.id in data.MAZE_MAPS else 0
        self.kinds = (*spot.mobs, *([spot.boss] if spot.boss else [])) if spot else data.GROUNDS[game_map.id].foes if game_map.homes else ()
        self.foes = [f"quai_{i + 1}" for i in range(len(self.kinds))]
        if self.kinds and data.FOES[self.kinds[-1]].boss:
            self.foes[-1] = "boss"
        for key, kind, home in zip(self.foes, self.kinds, game_map.homes):
            self.base[key], self.usual[key], self.names[key] = tuple(home), 100, data.FOES[kind].name
        self._reach = self._flood()

    def scenery(self, key: str) -> bool:
        """Đồ vật (nhà, cây, bảng...), không phải người hay quái."""
        return key in self.pieces and not self.pieces[key][0][0].npc

    def biggest(self, key: str) -> int:
        return HUGE if self.scenery(key) else BIG

    # -------------------------------------------------- đọc và đổi chỗ
    def where(self, key: str) -> tuple[int, int]:
        if key in self.pieces:
            prop = self.pieces[key][0][0]
            return prop.x, prop.y
        return tuple(self.map.homes[self.foes.index(key)])

    def size(self, key: str) -> int:
        if key in self.pieces:
            return self.pieces[key][0][0].percent
        return self.map.sizes.get(self.foes.index(key), 100)

    def current(self) -> dict:
        """Chỗ đứng và cỡ của mọi thứ: mã -> (x, y, cỡ)."""
        return {key: (*self.where(key), self.size(key)) for key in self.base}

    def changes(self) -> dict:
        """Những thứ khác với vị trí và cỡ gốc."""
        return {key: spot for key, spot in self.current().items() if spot != (*self.base[key], self.usual[key])}

    def put(self, spots: dict) -> None:
        """Dời nhiều thứ một lượt, không kiểm tra; sau đó tìm lại chỗ đứng nói chuyện."""
        for key, spot in spots.items():
            x, y, percent = (*spot, self.usual[key])[:3]
            if key in self.pieces:
                self.pieces[key][0][0].percent = percent
                dx, dy = x - self.base[key][0], y - self.base[key][1]
                for piece, block in self.pieces[key]:
                    px, py, stand, area, usual = self._origin[id(piece)]
                    piece.x, piece.y, piece.stand = px + dx, py + dy, (stand[0] + dx, stand[1] + dy)
                    if block:                             # ô chắn đường to nhỏ theo hình
                        grow = piece.percent / usual
                        block.size = round(area.w * grow), round(area.h * grow)
                        block.topleft = piece.x + round((area.x - px) * grow), piece.y + round((area.y - py) * grow)
            else:
                homes = list(self.map.homes)
                homes[self.foes.index(key)] = (x, y)
                self.map.sizes[self.foes.index(key)] = percent
                self.map.homes = tuple(homes)
        if any(key in self.pieces for key in spots):
            self.map.rebuild()
            self._reach = self._flood()
            self._settle()

    def _settle(self) -> None:
        """Chỗ người chơi đứng nói chuyện: bên cũ của NPC, bị vướng thì sang bên kia hoặc phía trước."""
        for group in self.pieces.values():
            for piece, _block in group:
                if not piece.action:
                    continue
                px, py, stand, _area, usual = self._origin[id(piece)]
                dx, dy = round((stand[0] - px) * max(1.0, piece.percent / usual)), stand[1] - py      # hình to ra thì đứng xa ra
                options = [(piece.x + ax, piece.y + ay) for ax, ay in ((dx, dy), (-dx, dy), (0, 12), (dx, -2), (-dx, -2))]
                piece.stand = next((spot for spot in options if self.reachable(spot)), options[0])

    # -------------------------------------------------- kiểm tra
    def _flood(self) -> set:
        """Mọi ô mà người chơi đi bộ tới được từ nơi xuất hiện."""
        spawn = self.map.spawn
        start = self.map.nearest_free((int(spawn[0]) // CELL, int(spawn[1]) // CELL))
        found, queue = {start}, [start]
        for cx, cy in queue:
            for step in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if step not in found and self.map.free(step):
                    found.add(step)
                    queue.append(step)
        return found

    def reachable(self, spot) -> bool:
        return not self.map.blocked(*spot) and self.map.nearest_free((int(spot[0]) // CELL, int(spot[1]) // CELL)) in self._reach

    def forbidden(self, key: str) -> list[pygame.Rect]:
        """Các vùng không đặt được thứ này (chưa kể ngoài vùng đi lại)."""
        own = [block for _piece, block in self.pieces.get(key, ())]
        if self.scenery(key):
            return []                                     # đồ vật chỉ cần không bít đường, xem _bad_thing
        areas = [block for block in self.map.blocks if not any(block is entry for entry in own)]
        if key in self.foes:
            areas.append(self._porch())
        return areas

    def _porch(self) -> pygame.Rect:
        """Vùng quanh chỗ người chơi bước vào, quái không được đứng ở đó."""
        if self.maze:
            return pygame.Rect(self.map.spawn[0] - 70, self.map.spawn[1] - 60, 140, 120)
        return pygame.Rect(0, 0, SAFE_ZONE + 1, self.map.size[1])

    def _bad_spot(self, key: str) -> str:
        areas = self.forbidden(key)
        spots = [(piece.x, piece.y) for piece, _block in self.pieces.get(key, ())] or [self.where(key)]
        if key in self.foes and self._porch().collidepoint(spots[0]):
            return "Sát cổng vào quá, quái phải đứng xa hơn."
        for spot in spots:
            if not self.map.walk.collidepoint(spot) or any(area.collidepoint(spot) for area in areas):
                return "Chỗ này vướng vật cản hoặc nằm ngoài vùng đi được."
        if key not in self.pieces and not self.reachable(self.where(key)):
            return "Người chơi không đi tới chỗ này được."
        return ""

    def _bad_thing(self, key: str) -> str:
        """Đồ vật đặt được gần như khắp nơi, trừ chỗ đè lên người, quái, ô đất hoặc sai chỗ nước, đất."""
        prop, block = self.pieces[key][0]
        if not pygame.Rect(0, 0, self.map.size[0] + 1, self.map.size[1] + 60).collidepoint(prop.x, prop.y):
            return "Chỗ này nằm ngoài bản đồ."
        if (prop.sway or prop.action == "wharf") and prop.y <= self.map.water_top:
            return "Thứ này phải nằm dưới nước."
        if block and any(block.colliderect(plot) for plot in self.map.plots):
            return "Chỗ này đè lên ô đất trồng cây."
        for name in self.base:
            if block and not self.scenery(name) and block.collidepoint(self.where(name)):
                return f"Chỗ này đè lên {self.names[name]}."
        return ""

    def _bad_ways(self) -> str:
        if self.map.blocked(*self.map.spawn):
            return "Đây là chỗ người chơi bước vào khu này."
        homes = [self.where(key) for key in self.foes]
        if not all(self.reachable(spot) for spot in (*homes, *(prop.stand for prop in self.map.props if prop.action))):
            return "Đặt ở đây thì người chơi hết đường tới nói chuyện hoặc tới chỗ khác."
        return ""

    def check(self, key: str) -> str:
        """Lý do không đặt được ở chỗ hiện tại, rỗng nếu ổn."""
        return self._bad(key) or (self._bad_ways() if key in self.pieces else "")

    def _bad(self, key: str) -> str:
        return self._bad_thing(key) if self.scenery(key) else self._bad_spot(key)

    def restore(self, saved) -> None:
        """Dùng vị trí đã lưu. Chỗ nào không còn hợp lệ thì trở về gốc để game luôn chơi được."""
        spots = {}
        self.spare = {key: spot for key, spot in saved.items() if key in self.map.absent and isinstance(spot, list)} if isinstance(saved, dict) else {}
        for key, spot in (saved.items() if isinstance(saved, dict) else ()):
            fine = isinstance(spot, (list, tuple)) and len(spot) in (2, 3) and all(
                isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) for value in spot)
            if key in self.base and fine:
                x, y, percent = (*map(round, spot), self.usual[key])[:3]
                spots[key] = (x, y, max(SMALL, min(self.biggest(key), percent)))
        self.put(spots)
        wrong = [key for key in spots if self._bad(key)]
        self.put({key: self.base[key] for key in wrong})
        if self._bad_ways():
            wrong = [key for key in spots if key in self.pieces]
            self.put({key: self.base[key] for key in wrong})
        for key in wrong:
            print(f"[vi_tri] {self.map.id}/{key}: chỗ đã lưu không dùng được, trở về vị trí gốc")


def load(maps: dict, folders: list[Path]) -> dict[str, Layout]:
    """Tạo Layout cho mọi bản đồ và áp dụng file đã lưu, nếu có."""
    layouts, saved = {key: Layout(game_map) for key, game_map in maps.items()}, {}
    path = next((folder / "maps" / FILE for folder in folders if (folder / "maps" / FILE).is_file()), None)
    if path:
        try:
            saved = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as error:
            print(f"[vi_tri] Bỏ qua {path}: {error}")
    for key, layout in layouts.items():
        layout.restore(saved.get(key) if isinstance(saved, dict) else None)
    return layouts


def save(folder: Path, layouts: dict[str, Layout]) -> None:
    """Ghi file tạm rồi mới thay file cũ, để mất điện giữa chừng cũng không hỏng."""
    path = folder / "maps" / FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    maps = []
    for key, layout in layouts.items():
        rows = [f"    {json.dumps(name)}: {json.dumps(spot[:2] if spot[2] == layout.usual[name] else spot)}" for name, spot in layout.changes().items()]
        rows += [f"    {json.dumps(name)}: {json.dumps(spot)}" for name, spot in layout.spare.items()]
        if rows:
            maps.append(f"  {json.dumps(key)}: {{\n" + ",\n".join(rows) + "\n  }")
    draft = path.with_suffix(".tmp")
    draft.write_text("{\n" + ",\n".join(maps) + "\n}\n", encoding="utf-8")
    os.replace(draft, path)
