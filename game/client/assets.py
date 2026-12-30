"""Nạp ảnh PNG từ assets/, thiếu hoặc hỏng thì dùng sprite tự sinh."""
from __future__ import annotations

import io
import struct
from pathlib import Path

import pygame

from ..art import arms, avatar, cave, characters, farm, foes, grave, heaven, icons, menu_icons, rebuild, school, stadium, tower, village, wharf, world
from ..core import data
from . import layers, weather

BUILDERS = {**avatar.build(), **characters.build(), **foes.build(), **world.build(), **village.build(), **farm.build(),
            **icons.build(), **menu_icons.build(), **tower.build(), **arms.build(), **wharf.build(), **rebuild.build(), **cave.build(), **grave.build(), **school.build(), **heaven.build(), **stadium.build()}
# Các nhóm này được phép có kích thước riêng; nhóm còn lại theo khung chuẩn.
FREE_SIZE = ("buildings/", "props/", "items/", "foes/", "arms/", "ui/emote_", "characters/pet/")
FRAME = (avatar.W, avatar.H)
HAT_COVERS_HAIR = {"hat_non_la": 24, "hat_noel": 24, "hat_khan_dong": 20, "hat_khan_dong_do": 20, "hat_khan_dong_tim": 20, "hat_to_su": 24, "hat_rang_ca_map": 26, "hat_trom_ga": 24,
                   "hat_xich_bac": 30, "hat_do_nho": 20, "hat_cac_chu": 20, "hat_trum_ngoc": 32, "hat_tuong_quan": 30, "hat_sung_rong": 27,
                   "hat_lac_hong": 30, "hat_ngoc_sen": 21, **layers.BRIMS, **layers.CAPS}
HOODS = {"hat_dau_soi", "hat_lan_su", *layers.HOODS}          # mũ trùm kín đầu, không thấy tóc
# Thứ tự lớp từ trong ra ngoài của giày, quần, áo; món không ghi ở đây dùng số trong LAYER.
LAYER = {"shoes": 1, "bottom": 4, "outfit": 4.5}
LAYERS = {"bottom_ong_loe": 0, **layers.LAYERS}   # quần này nhét trong ủng
CAPE_OVER_HAIR = {"cape_choang_den", *layers.CLOAKS}            # áo choàng này che phần tóc sau gáy


class Assets:
    FRAME = FRAME                       # khung nhân vật, dùng chung cho cả NPC

    def __init__(self, folders: list[Path], workshop: list[Path] = ()):
        """`workshop`: các thư mục của Xưởng hình, hình trong đó được dùng thay cho hình cùng tên."""
        self.folders, self.sources = folders, [*workshop, *folders]
        self._images: dict[str, pygame.Surface] = {}
        self._scaled: dict[tuple, pygame.Surface] = {}
        self._avatars: dict[tuple, pygame.Surface] = {}
        self._icons: dict[str, pygame.Surface] = {}
        self._cells: dict[tuple, tuple] = {}
        self._bust: tuple | None = None         # (thân gốc, thân đã giấu chân)
        self._known: dict[str, bool] = {}
        self._rises: dict[str, int] = {}

    # -------------------------------------------------- nạp ảnh
    def image(self, key: str) -> pygame.Surface:
        """Ảnh theo đường dẫn trong assets/, ví dụ 'buildings/shop'."""
        found = self._images.get(key)
        if found is None:
            found = self._images[key] = self._load(key)
        return found

    def _load(self, key: str) -> pygame.Surface:
        return self._read(key, self.sources)

    def original(self, key: str) -> pygame.Surface:
        """Hình gốc của game, bỏ qua hình của Xưởng."""
        return self._read(key, self.folders)

    def _read(self, key: str, folders) -> pygame.Surface:
        builder = BUILDERS.get(key)
        for folder in folders:
            path = folder / f"{key}.png"
            if not path.is_file():
                continue
            try:
                picture = pygame.image.load(str(path)).convert_alpha()
            except (pygame.error, OSError) as error:
                print(f"[assets] Bỏ qua ảnh lỗi {path}: {error}")
                continue
            return self._fit(key, picture, builder().get_size()) if builder else picture
        group, _, name = key.partition("/")
        if builder is None and group in ("items", "crops") and name in data.MUTANT_CROPS:      # cây biến dị: nhuộm từ hình cây thường
            root, sky = data.MUTANT_CROPS[name]
            return weather.tint(self._read(f"{group}/{root}", folders), sky)
        if builder is None:
            print(f"[assets] Không có ảnh '{key}', dùng ảnh thay thế.")
            return BUILDERS["ui/missing"]().convert_alpha()
        return builder().convert_alpha()

    @staticmethod
    def _fit(key: str, picture: pygame.Surface, standard: tuple[int, int]) -> pygame.Surface:
        """Đưa ảnh người dùng về kích thước chuẩn để không lệch khung hình."""
        if picture.get_size() == standard:
            return picture
        if not key.startswith(FREE_SIZE):
            return pygame.transform.scale(picture, standard)
        most = 3 if key.startswith("characters/pet/") else 2          # thú cưng được to tới 72x60 mỗi ô
        if picture.get_height() > standard[1] * most or picture.get_width() > standard[0] * most:
            ratio = min(standard[0] / picture.get_width(), standard[1] / picture.get_height())
            size = (max(1, round(picture.get_width() * ratio)), max(1, round(picture.get_height() * ratio)))
            return pygame.transform.scale(picture, size)
        return picture

    def scaled(self, key: str, factor: int = 2) -> pygame.Surface:
        cached = self._scaled.get((key, factor))
        if cached is None:
            cached = self._scaled[(key, factor)] = pygame.transform.scale_by(self.image(key), factor)
        return cached

    def small(self, item_id: str) -> pygame.Surface:
        """Hình vật phẩm cỡ 24x24 cho những ô nhỏ; hình gốc lớn hơn thì thu lại cho vừa."""
        return self._shrink(f"items/{item_id}", 24)

    def _shrink(self, key: str, side: int) -> pygame.Surface:
        """Hình có cạnh dài vừa đúng `side` pixel, phóng tối đa 2 lần. Phóng lẻ thì dùng scale2x rồi lấy điểm, không pha màu nên không nhòe.

        Hình đã gần đủ cỡ thì để nguyên: phóng 1,2 lần chỉ làm méo nét.
        """
        cached = self._scaled.get((key, -side))
        if cached is None:
            picture = self.image(key)
            ratio = min(2, side / max(picture.get_size()))
            if 1 < ratio < 1.25:
                ratio = 1
            size = [max(1, round(value * ratio)) for value in picture.get_size()]
            if ratio in (1, 2):
                cached = pygame.transform.scale(picture, size)
            elif ratio > 1:
                cached = pygame.transform.scale(pygame.transform.scale2x(pygame.transform.scale2x(picture)), size)
            else:
                cached = pygame.transform.smoothscale(pygame.transform.scale_by(picture, 4), size)
            self._scaled[(key, -side)] = cached
        return cached

    def sharp(self, item_id: str, room) -> pygame.Surface:
        """Hình vật phẩm đã cắt lề, phóng số lần chẵn lớn nhất mà vẫn lọt trong khung `room`, nên pixel nào cũng vuông và đều."""
        key = item_id, tuple(room)
        cached = self._scaled.get(key)
        if cached is None:
            picture = self.image(f"items/{item_id}")
            box = picture.get_bounding_rect()
            if not box.width:
                return picture
            times = min(room[0] // box.width, room[1] // box.height)
            cached = self._scaled[key] = pygame.transform.scale_by(picture.subsurface(box), times) if times else self._shrink(f"items/{item_id}", min(room))
        return cached

    def cell(self, key: str, column: int, row: int, columns: int, rows: int) -> pygame.Surface:
        """Một ô trong tấm hình nhiều nhịp. Nhớ lại để maps.resize khỏi phải thu phóng cùng một ô ở mỗi khung hình."""
        picture, spot = self.image(key), (key, column, row, columns, rows)
        known = self._cells.get(spot)
        if known is None or known[0] is not picture:
            width, height = picture.get_width() // columns, picture.get_height() // rows
            known = self._cells[spot] = picture, picture.subsurface((column * width, row * height, width, height))
        return known[1]

    # -------------------------------------------------- Paper-Doll
    def has(self, key: str) -> bool:
        """Có ảnh này không (file PNG hoặc sprite tự sinh)."""
        found = self._known.get(key)
        group, _, name = key.partition("/")
        if name in data.MUTANT_CROPS and group in ("items", "crops"):      # cây biến dị nhuộm từ hình cây thường, xem _read
            key = f"{group}/{data.MUTANT_CROPS[name][0]}"
            found = self._known.get(key)
        if found is None:
            found = self._known[key] = key in BUILDERS or any((f / f"{key}.png").is_file() for f in self.sources)
        return found

    def refresh(self) -> None:
        """Quên hết hình đã nạp, để đọc lại sau khi Xưởng vừa ghi hình mới."""
        for memory in (self._images, self._scaled, self._avatars, self._icons, self._cells, self._known, self._rises):
            memory.clear()

    def lend(self, key: str, picture: pygame.Surface) -> None:
        """Cho một mã mượn tạm hình này (chỉ trong bộ nhớ) và quên những người đang mặc hình cũ của mã đó."""
        name = key.rpartition("/")[2]
        self._images[key], self._known[key] = picture, True
        self._rises.pop(name, None)
        self._avatars = {look: person for look, person in self._avatars.items() if name not in look[0]}

    def _wear(self, slot: str, item_id: str) -> pygame.Surface | None:
        key = f"characters/{slot}/{item_id}"
        return self.image(key) if item_id and self.has(key) else None

    @staticmethod
    def _is_wide(picture) -> bool:
        return bool(picture) and picture.get_height() == avatar.WIDE[1]

    def _halves(self, hat) -> tuple:
        """Mũ có thể gồm 2 cột: phần trước và phần nằm sau gáy."""
        if not hat:
            return None, None
        size = avatar.WIDE if self._is_wide(hat) else FRAME
        rear = hat.subsurface((size[0], 0, *size)) if hat.get_width() >= 2 * size[0] else None
        return hat.subsurface((0, 0, *size)), rear

    def _part(self, sheet, step: int, plane: int = 0) -> pygame.Surface | None:
        """Một khung của tấm quần áo: cột là tư thế, hàng 0 dưới cánh tay, hàng 1 ở trên, hàng 2 sau lưng."""
        if sheet.get_height() < (plane + 1) * FRAME[1]:
            return None
        columns = max(1, sheet.get_width() // FRAME[0])
        column = step if step < columns else step - avatar.STEPS + 1 if columns == avatar.STEPS else 0
        return sheet.subsurface((column * FRAME[0], plane * FRAME[1], *FRAME))

    def _trunk(self) -> pygame.Surface:
        """Thân đã giấu hai chân (chừa hông), dành cho quần vẽ liền cả chân (layers.WHOLE_LEGS)."""
        body = self.image("characters/body_legs/body_01")
        if self._bust is None or self._bust[0] is not body:
            picture = body.copy()
            for step in range(avatar.COLUMNS):
                part = avatar._parts(step)["legs"].copy()
                part.fill((0, 0, 0, 0), (0, 0, FRAME[0], 65))        # chừa phần hông cho áo ngắn khỏi hở eo
                legs = pygame.mask.from_surface(part, 60)
                picture.blit(legs.to_surface(setcolor=(0, 0, 0, 0), unsetcolor=(255, 255, 255, 255)), (step * FRAME[0], 0), special_flags=pygame.BLEND_RGBA_MIN)
            self._bust = body, picture
        return self._bust[1]

    def avatar(self, equipped: dict, way: str = "left", step: int = 0, blink: bool = False, beat: int = 0):
        """Ghép nhân vật từ sau ra trước: cánh, tóc sau, thân, găng, giày, quần, áo, đầu, mặt, tóc, mũ, đồ cầm.

        Ô nào trống thì bỏ qua lớp đó; tất cả đều trống là nhân vật nguyên bản.
        `way` là left hoặc right (ảnh lật ngang). `step`: 0 đứng yên, 1 đến 4 là nhịp bước.
        `beat`: nhịp chuyển động của lụa bay (cánh vẽ trên khung lớn, mỗi cột một nhịp).
        Ảnh trả về có chân ở giữa, cách đáy avatar.foot(ảnh) pixel; rộng hơn FRAME khi đeo cánh
        hoặc khi có món vẽ trên khung lớn avatar.WIDE.
        """
        if equipped.get("image") and self.has(f"characters/npc/{equipped['image']}"):
            return self._portrait(equipped["image"], way, step, beat)
        look = tuple(equipped.get(slot, "") for slot in ("cape", "hair", "glove", "shoes", "bottom", "outfit",
                                                         "face", "hat", "weapon"))
        cape = self._wear("cape", look[0])
        ribbon = self._is_wide(cape)
        beat = beat % (cape.get_width() // avatar.WIDE[0]) if ribbon else 0
        key = (look, way, step, blink, beat)
        cached = self._avatars.get(key)
        if cached is not None:
            return cached
        _, hair_id, glove_id, shoes_id, bottom_id, outfit_id, face_id, hat_id, weapon_id = look
        hair, hat = self._wear("hair", hair_id), self._wear("hat", hat_id)
        glove, shoes = self._wear("glove", glove_id), self._wear("shoes", shoes_id)
        bottom, outfit = self._wear("bottom", bottom_id), self._wear("outfit", outfit_id)
        weapon = self._wear("weapon", weapon_id)
        # Đồ 5 cột vẽ theo dáng bước gốc, nên cả người phải bước theo dáng đó.
        if step and ((cape and not ribbon) or any(part and part.get_width() == avatar.STEPS * FRAME[0]
                                 for part in (glove, shoes, bottom, outfit))):
            step += avatar.STEPS - 1
        wide = ribbon or self._is_wide(hat) or self._is_wide(weapon) or self._is_wide(hair)
        size = avatar.WIDE if wide else avatar.CAPE if cape else FRAME
        frame, drop = pygame.Surface(size, pygame.SRCALPHA), avatar.DROP[step]
        left, ground = (size[0] - FRAME[0]) // 2, size[1] - avatar.foot(frame)
        top = ground + 3 - FRAME[1]

        def put(picture, dx=0, dy=0):
            if picture:
                frame.blit(picture, (dx, dy) if self._is_wide(picture) else (left + dx, top + dy))

        lock = avatar.WIDE if self._is_wide(hair) else FRAME     # tóc hai chùm vẽ trên khung lớn
        layered = hair and hair.get_width() == 3 * lock[0]       # tóc 3 cột: đầy đủ, khi đội mũ, phần sau lưng
        if hat_id in HOODS:
            hair, layered = None, False              # mũ trùm kín, không thấy tóc
        nape = hair.subsurface((2 * lock[0], 0, *lock)) if layered else None
        if look[0] in CAPE_OVER_HAIR:
            put(nape, 0, drop)
            nape = None
        if ribbon:
            put(cape.subsurface((beat * size[0], 0, *size)), 0, drop)
        elif cape:
            frame.blit(cape.subsurface((max(0, step - avatar.STEPS + 1) * avatar.CAPE[0], 0, *avatar.CAPE)),
                       (0, ground + 3 - avatar.CAPE[1]))
        put(nape, 0, drop)
        brim, rear = self._halves(hat)
        put(rear, 0, drop)
        if outfit:
            put(self._part(outfit, step, 2))         # vạt áo sau lưng
        whole = bottom_id in layers.WHOLE_LEGS and bottom is not None
        put(self._part(self._trunk() if whole else self.image("characters/body_legs/body_01"), step))
        shoes = None if whole else shoes             # quần này có sẵn giày
        worn = sorted(((LAYERS.get(name, LAYER[slot]), slot, part) for slot, name, part in (("shoes", shoes_id, shoes),
                      ("bottom", bottom_id, bottom), ("outfit", outfit_id, outfit)) if part), key=lambda entry: entry[:2])
        for plane in (0, 1):
            if plane and self._is_wide(weapon):       # trượng dài nằm trước thân, sau cánh tay
                put(weapon, *avatar.HAND[step])
            for part in (glove, *(part for *_, part in worn)) if plane == 0 else (glove, outfit):
                if part:
                    put(self._part(part, step, plane))
        put(self.image("characters/head/head_01"), 0, drop)
        face = self._wear("face", face_id)
        if face:
            put(face.subsurface((int(blink) * FRAME[0], 0, *FRAME)), 0, drop)
        if hair:
            hidden = HAT_COVERS_HAIR.get(hat_id, 0)
            picture = hair.subsurface((lock[0] if layered and hidden else 0, 0, *lock))
            if hidden and (hair_id in layers.RAW_LOCKS or not (layered and hat_id in layers.CAPS)):    # tóc không đâm xuyên qua mũ
                picture = picture.copy()
                picture.fill((0, 0, 0, 0), (0, 0, lock[0], hidden + (lock[1] - avatar.WIDE_FOOT + 3 - FRAME[1]) * (lock is not FRAME)))
            put(picture, 0, drop)
        if cape and not ribbon and cape.get_height() == 2 * avatar.CAPE[1]:       # khăn quàng, quai đeo nằm trước người
            frame.blit(cape.subsurface((max(0, step - avatar.STEPS + 1) * avatar.CAPE[0], avatar.CAPE[1], *avatar.CAPE)),
                       (0, ground + 3 - avatar.CAPE[1]))
        put(brim, 0, drop)
        if not self._is_wide(weapon):
            put(weapon, *avatar.HAND[step])       # đồ cầm vung theo tay
        if way == "right":
            frame = pygame.transform.flip(frame, True, False)
        if len(self._avatars) > 600:
            self._avatars.clear()
        self._avatars[key] = frame
        return frame

    def _portrait(self, image: str, way: str, step: int, beat: int) -> pygame.Surface:
        """Người vẽ bằng một hình riêng: mỗi cột khung lớn là một nhịp, đi lại thì nhún theo bước chân."""
        sheet = self.image(f"characters/npc/{image}")
        column, hop = beat // 3 % max(1, sheet.get_width() // avatar.WIDE[0]), step % 2
        key = (("image", image), way, column, hop)
        frame = self._avatars.get(key)
        if frame is None:
            frame = pygame.Surface(avatar.WIDE, pygame.SRCALPHA)
            frame.blit(sheet, (0, -hop), (column * avatar.WIDE[0], 0, *avatar.WIDE))
            frame = self._avatars[key] = pygame.transform.flip(frame, True, False) if way == "right" else frame
        return frame

    def rise(self, look: dict) -> int:
        """Như hat_rise nhưng tính cho cả người, kể cả người dùng hình riêng."""
        image = look.get("image")
        if not image or not self.has(f"characters/npc/{image}"):
            return self.hat_rise(look.get("hat", ""))
        if image not in self._rises:
            self._rises[image] = avatar.WIDE[1] - avatar.WIDE_FOOT - 69 - self._portrait(image, "left", 0, 0).get_bounding_rect(60).y
        return self._rises[image]

    def hat_rise(self, hat_id: str) -> int:
        """Mũ vẽ trên khung lớn nhô lên quá chỗ đặt tên bao nhiêu pixel (tên nằm từ hàng 12 của khung thường trở lên)."""
        rise = self._rises.get(hat_id)
        if rise is None:
            hat = self._wear("hat", hat_id)
            top = hat.get_bounding_rect(60).y - (avatar.WIDE[1] - avatar.WIDE_FOOT + 3 - FRAME[1]) if self._is_wide(hat) else 12
            rise = self._rises[hat_id] = max(0, 12 - top)
        return rise

    def pet(self, pet_id: str, way: str, step: int) -> pygame.Surface:
        return self.cell(f"characters/pet/{pet_id}", step, 1 if way == "right" else 0, 2, 2)

    def pet_portrait(self, pet_id: str, way: str, width: int, height: int) -> pygame.Surface:
        """Hình thú cưng cho giao diện: phóng 2 lần, con nào to quá ô thì thu lại cho vừa."""
        picture = self.pet(pet_id, way, 0)
        return pygame.transform.scale_by(picture, min(2, width / picture.get_width(), height / picture.get_height()))

    # -------------------------------------------------- icon 48x48 cho giao diện
    def icon(self, item_id: str) -> pygame.Surface:
        cached = self._icons.get(item_id)
        if cached is None:
            cached = self._icons[item_id] = self._make_icon(item_id)
        return cached

    def _make_icon(self, item_id: str) -> pygame.Surface:
        item = data.ITEMS[item_id]
        if item.kind != "cosmetic":
            source = self._shrink(f"items/{item_id}", 48)
            picture = pygame.Surface((48, 48), pygame.SRCALPHA)
            picture.blit(source, source.get_rect(center=(24, 24)))
            return picture
        return self.part_icon(item.slot, item_id)

    def part_icon(self, slot: str, item_id: str) -> pygame.Surface:
        """Icon của một món mặc trên người, kể cả đồ riêng của NPC không có trong data.ITEMS."""
        if slot == "pet":
            source = self.pet(item_id, "left", 0)
        else:
            sheet = self.image(f"items/{item_id}" if self.has(f"items/{item_id}") else f"characters/{slot}/{item_id}")
            source = sheet.subsurface(sheet.get_rect().clip((0, 0, *FRAME)))
        bounds = source.get_bounding_rect()
        picture = pygame.Surface((48, 48), pygame.SRCALPHA)
        if not bounds.width:
            return picture
        source = source.subsurface(bounds)
        if max(bounds.size) <= 24:
            source = pygame.transform.scale_by(source, 2)
        elif max(bounds.size) > 48 or slot == "weapon":
            source = pygame.transform.scale_by(source, 48 / max(bounds.size))
        picture.blit(source, source.get_rect(center=(24, 24)))
        return picture


def export(folder: Path, overwrite: bool = False) -> int:
    """Ghi sprite tự sinh ra PNG để người chơi mở lên sửa. Không đè ảnh đã có."""
    written = 0
    for key, builder in BUILDERS.items():
        path = folder / f"{key}.png"
        if path.exists() and not overwrite:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(builder(), str(path))
        written += 1
    icon = folder / "ui" / "thoc.ico"
    if overwrite or not icon.exists():
        icon.write_bytes(_ico(BUILDERS["ui/thoc"]()))
        written += 1
    return written


def _ico(picture: pygame.Surface) -> bytes:
    """File .ico (chứa PNG 48px và 256px) làm biểu tượng cho bản .exe."""
    images = []
    for size, factor in ((48, 2), (256, 10)):
        canvas = pygame.Surface((size, size), pygame.SRCALPHA)
        large = pygame.transform.scale_by(picture, factor)
        canvas.blit(large, large.get_rect(center=(size // 2, size // 2)))
        buffer = io.BytesIO()
        pygame.image.save(canvas, buffer, "icon.png")
        images.append((size, buffer.getvalue()))
    head = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    for size, blob in images:
        head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    return head + b"".join(blob for _size, blob in images)
