"""Tư thế đánh: ghép từ hình nhân vật có sẵn nên bộ đồ nào cũng dùng được, chỉ vẽ mới hai cánh tay và vũ khí xoay theo tay.

Tọa độ theo khung 64x84 nhìn trái, chân ở y = 80. Góc tính bằng độ: 180 là phía trước mặt, 90 là lên trời.
Một tư thế là dict: front, back (chỗ hai bàn tay, thiếu thì giữ nguyên tay cũ), angle (góc vũ khí), behind (vũ khí ở sau thân),
lean, drop (nghiêng, hạ người), legs (stand, lunge, step); với cung còn có pull (giương dây, 0 tới 1) và arrow (có tên trên dây).
"""
from __future__ import annotations

import math

import pygame

from ..art import arms, avatar
from ..art.pen import mix, new, outline
from . import maps

CW, CH = 240, 190                                  # tấm ghép, chân ở giữa và cách đáy FOOT
FOOT = 24
LX, LY = (CW - 64) // 2, CH - FOOT - 81            # góc khung 64x84 trong tấm ghép
SHOULDER = {"front": (27, 57), "back": (39, 57)}
NATIVE = {"weapon_choi": 98, "weapon_long_den": 114, "weapon_but": 102, "weapon_con": 108, "weapon_kinh": 170, "weapon_bao_ga": 170,
          "weapon_cuoc": 100, "weapon_quat": 100, "weapon_quat_ngoc_sen": 150, "weapon_den_lan_su": 150, "weapon_can_cau": 118, "weapon_can_truc": 118, "weapon_can_long": 118}      # góc vẽ sẵn của đồ cầm tay
SWING: dict[str, int] = {}                          # vũ khí đã thay hình trong Xưởng -> góc vẽ sẵn: lúc đánh xoay chính hình đó
LONG = {**{key: row[0] + 2 for key, row in arms.SWORDS.items()}, "weapon_dao_thanh_long": 53, "": 6, **{key: row[2] for key, row in arms.FOUND.items()}}     # từ tay tới mũi vũ khí

# ------------------------------------------------------------ các thế dùng chung
IDLE = {"front": (22, 66), "angle": 112, "lean": 0, "drop": 0, "legs": "stand"}
RAISE = {"front": (43, 40), "angle": 48, "behind": True, "lean": 5, "drop": 0, "legs": "stand"}
CUT1 = {"front": (12, 60), "angle": 200, "behind": False, "lean": -7, "drop": 2, "legs": "lunge"}
LOW1 = {"front": (17, 69), "angle": 242, "behind": False, "lean": -7, "drop": 3, "legs": "lunge"}
CUT2 = {"front": (13, 46), "angle": 120, "behind": False, "lean": 1, "drop": 0, "legs": "lunge"}
BACK3 = {"front": (38, 62), "angle": 176, "behind": False, "lean": 6, "drop": 2, "legs": "stand"}
CUT3 = {"front": (6, 59), "angle": 180, "behind": False, "lean": -9, "drop": 3, "legs": "lunge"}
KNEEL = {"front": (18, 72), "angle": 200, "lean": -8, "drop": 7, "legs": "lunge"}
RUN = {"front": (22, 64), "angle": 120, "lean": -4, "drop": 0, "legs": "lunge"}


def bow_stance(pull: float, tilt: float = 0, lean: float = 0, arrow: bool = True) -> dict:
    """Hai tay theo hướng bắn: tay trước cầm cung, tay sau kéo dây. `tilt`: ngẩng cung lên bao nhiêu độ."""
    a, far = math.radians(180 - tilt), 10 + pull * 15
    hold = (28 + math.cos(a) * 20, 58 - math.sin(a) * 20)
    return {"front": hold, "back": (hold[0] - math.cos(a) * far, hold[1] + math.sin(a) * far), "angle": 180 - tilt, "lean": lean,
            "legs": "stand", "pull": pull, "arrow": arrow}


def tween(keys, t: float) -> dict:
    """Nội suy giữa các mốc [(giây, tư thế, kiểu)]: số thì chạy đều dần, chữ thì đổi ở nửa quãng."""
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for (t0, a, *_), (t1, b, *how) in zip(keys, keys[1:]):
        if t < t1:
            k = (t - t0) / (t1 - t0)
            k = {"in": k * k * k, "out": 1 - (1 - k) ** 3}.get(how[0] if how else "", k * k * (3 - 2 * k))
            result = {}
            for name in {**a, **b}:
                x, y = a.get(name), b.get(name)
                if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool) and not isinstance(y, bool):
                    result[name] = x + (y - x) * k
                elif isinstance(x, tuple) and isinstance(y, tuple):
                    result[name] = tuple(p + (q - p) * k for p, q in zip(x, y))
                else:
                    result[name] = x if k < 0.5 else y
            return result
    return dict(keys[-1][1])


def blade_tip(stance: dict, weapon: str, x: float, y: float, way: int, part: float = 1.0) -> tuple[float, float]:
    """Điểm trên lưỡi vũ khí trong thế giới, người đứng ở (x, y), way = 1 là nhìn sang phải."""
    a, (hx, hy), long = math.radians(stance.get("angle", 90)), stance["front"], (LONG.get(weapon, 24) + 3) * part
    lx, ly = hx + math.cos(a) * long, hy - math.sin(a) * long
    return x - way * (lx - 32), y + ly - 80


# ------------------------------------------------------------ mặt nạ từng phần thân
def _mask(step, *names):
    layer, parts = new(CW, CH), avatar._parts(step)
    for name in names:
        if name in parts:
            layer.blit(parts[name], (LX, LY))
    return pygame.mask.from_surface(layer, 60)


def _grow(mask):
    result = mask.copy()
    for spot in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        result.draw(mask, spot)
    return result


def _erase(picture, mask) -> None:
    picture.blit(mask.to_surface(setcolor=(0, 0, 0, 0), unsetcolor=(255, 255, 255, 255)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)


def _tone(picture, mask, fallback):
    """Màu vải (hoặc da, găng) nằm trong vùng này, bỏ qua viền."""
    seen, dark = [], []
    for x in range(LX, LX + 64):
        for y in range(LY + 45, LY + 84):
            if mask.get_at((x, y)):
                color = picture.get_at((x, y))
                if color.a > 200:
                    (seen if sum(color[:3]) > 130 else dark).append(color[:3])
    if len(dark) > 3 * len(seen) and len(dark) > 20:
        return (52, 46, 60)                        # áo đen: phần lớn là pixel tối
    return tuple(sorted(seen, key=sum)[len(seen) * 2 // 3]) if seen else fallback


def _shift(point, lean, drop):
    part = min(1.0, max(0.0, (80 - point[1]) / 28))
    return point[0] + lean * part, point[1] + drop * part


def _lean(picture, lean: int, drop: int):
    """Nghiêng người: đầu dời nguyên khối, từ cổ xuống chân dời từng hàng pixel nên không bị nhòe."""
    if not lean and not drop:
        return picture
    result, neck, foot = new(CW, CH), LY + 52, LY + 80
    result.blit(picture, (lean, drop), (0, 0, CW, neck))
    for y in range(foot, neck - 1, -1):
        part = (foot - y) / (foot - neck)
        result.blit(picture, (round(lean * part), y + round(drop * part)), (0, y, CW, 1))
    result.blit(picture, (0, foot + 1), (0, foot + 1, CW, CH - foot - 1))
    if drop >= 0:
        result.blit(picture, (lean, drop), (0, 0, CW, neck))
    return result


def _arm(target, start, hand, tones) -> None:
    sleeve, skin = tones
    layer = new(CW, CH)
    a, b = (start[0] + LX, start[1] + LY), (hand[0] + LX, hand[1] + LY)
    mid = (a[0] + (b[0] - a[0]) * 0.72, a[1] + (b[1] - a[1]) * 0.72)
    for color, width, dy in ((mix(sleeve, (30, 10, 50), 0.3), 5, 1), (sleeve, 4, 0)):
        pygame.draw.line(layer, color, (a[0], a[1] + dy), (mid[0], mid[1] + dy), width)
        pygame.draw.circle(layer, color, (round(a[0]), round(a[1] + dy)), 2)
    pygame.draw.circle(layer, mix(skin, (200, 110, 40), 0.25), (round(b[0]), round(b[1])), 4)
    pygame.draw.circle(layer, skin, (round(b[0]) - 1, round(b[1]) - 1), 3)
    box = pygame.Rect(min(a[0], b[0]) - 8, min(a[1], b[1]) - 8, abs(a[0] - b[0]) + 17, abs(a[1] - b[1]) + 17).clip(layer.get_rect())
    target.blit(outline(layer.subsurface(box).copy(), (0, 0, 0)), box)


def _keep(cache: dict, key, value, limit: int):
    if len(cache) >= limit:
        cache.clear()
    cache[key] = value
    return value


class Poser:
    """Ghép và nhớ sẵn hình nhân vật theo tư thế."""

    def __init__(self, assets):
        self.assets = assets
        self._big: dict = {}                       # vũ khí đã phóng to 4 lần, chờ xoay
        self._turned: dict = {}
        self._bodies: dict = {}
        self._figures: dict = {}

    # -------------------------------------------------- vũ khí
    def _tool(self, weapon: str, stance: dict) -> tuple:
        """(khóa, hàm dựng ảnh, chỗ nắm, góc vẽ sẵn)."""
        if weapon in arms.BOWS:
            pull, arrow = round(stance.get("pull", 0), 1), bool(stance.get("arrow", True))
            return (weapon, pull, arrow), lambda: arms.bow(weapon, pull, arrow)[0], arms.BOW_HOLD, 180
        if weapon in arms.STRUNG:
            pull, arrow = round(stance.get("pull", 0), 1), bool(stance.get("arrow", True))
            return (weapon, pull, arrow), lambda: arms.strung(self.assets.image(f"arms/{weapon}"), weapon, pull, arrow), arms.BOW_HOLD, 180
        if weapon in SWING:
            sheet = self.assets.image(f"characters/weapon/{weapon}")
            wide = sheet.get_height() == avatar.WIDE[1]
            return (weapon,), lambda: sheet, (arms.HAND[0] + 68 * wide, arms.HAND[1] + 27 * wide), SWING[weapon]
        if weapon in arms.FOUND:
            return (weapon,), lambda: self.assets.image(f"arms/{weapon}"), *arms.FOUND[weapon][:2]
        if weapon in arms.DRAWN:
            image, grip, native = arms.DRAWN[weapon]
            return (weapon,), lambda: self.assets.image(image), grip, native
        if self.assets.has(f"arms/{weapon}"):
            return (weapon,), lambda: self.assets.image(f"arms/{weapon}"), arms.GRIP, 90
        return (weapon,), lambda: self.assets.image(f"characters/weapon/{weapon}"), arms.HAND, NATIVE.get(weapon, 100)

    def _turn(self, weapon: str, stance: dict) -> pygame.Surface:
        key, make, pivot, native = self._tool(weapon, stance)
        angle = round((stance.get("angle", 90) - native) / 6) * 6 % 360
        if (key, angle) in self._turned:
            return self._turned[key, angle]
        ready = weapon in arms.DRAWN and weapon not in SWING       # hình đã lớn sẵn gấp 4 và chưa có viền
        if key not in self._big:
            picture = make()
            wide, tall = (value // 4 if ready else value for value in picture.get_size())
            half = int(max(math.hypot(x - pivot[0], y - pivot[1]) for x in (0, wide) for y in (0, tall))) + 2
            box = new(half * 2, half * 2)
            box.blit(picture, (half - pivot[0], half - pivot[1]))
            big = pygame.transform.scale2x(pygame.transform.scale2x(box))
            if ready:
                big = new(half * 8, half * 8)
                big.blit(picture, ((half - pivot[0]) * 4, (half - pivot[1]) * 4))
            _keep(self._big, key, big, 60)
        big = self._big[key]
        turned = pygame.transform.rotate(big, angle)
        middle = big.get_rect(center=turned.get_rect().center)
        size = big.get_width() // 4
        picture = pygame.transform.scale(turned.subsurface(middle), (size, size))
        if ready:                                                  # xoay xong mới kẻ viền nên viền không đứt
            picture = outline(picture)
        return _keep(self._turned, (key, angle), picture, 400)

    # -------------------------------------------------- thân
    def _paste(self, picture) -> pygame.Surface:
        result = new(CW, CH)
        result.blit(picture, (CW // 2 - picture.get_width() // 2, LY + 81 + avatar.foot(picture) - picture.get_height()))
        return result

    def _body(self, look: dict, legs: str, free: tuple) -> tuple:
        """(thân không cầm gì và đã xóa những tay sẽ vẽ lại, màu tay áo và da của từng tay)."""
        look = {slot: value for slot, value in look.items() if slot != "pet" and value} | {"weapon": ""}
        key = (tuple(sorted(look.items())), legs, free)
        if key in self._bodies:
            return self._bodies[key]
        assets = self.assets
        whole = self._paste(assets.avatar(look, "left", 0))
        names = {"front": ("far", "far_hand"), "back": ("near", "near_hand")}
        keep, tones = _mask(0, "torso", "legs"), {}
        for side, (arm, hand) in names.items():
            skin = _tone(whole, _mask(0, hand), (255, 238, 204))
            tones[side] = (_tone(whole, _mask(0, arm), skin), skin)
        tones["front"] = (tones["back"][0], tones["front"][1])
        for side in free:
            area = _grow(_mask(0, *names[side]))
            area.erase(keep, (0, 0))
            _erase(whole, area)
        if legs != "stand":
            sheets = [assets._wear(slot, look.get(slot, "")) for slot in ("glove", "shoes", "bottom", "outfit")]
            own = any(sheet and sheet.get_width() == avatar.STEPS * 64 for sheet in sheets)       # đồ 5 cột bước theo dáng riêng
            step = (2 if legs == "lunge" else 1) if own else (1 if legs == "lunge" else 2)
            lower, real = self._paste(assets.avatar(look, "left", step)), step + 4 if own else step
            limbs = _grow(_mask(real, "far", "far_hand", "near", "near_hand"))
            limbs.erase(_mask(real, "legs"), (0, 0))
            _erase(lower, limbs)
            cut, merged = LY + 66, new(CW, CH)
            merged.blit(whole, (0, cut), (0, cut, CW, 5))
            merged.blit(whole, (0, 0), (0, 0, CW, cut))
            merged.blit(lower, (0, cut), (0, cut, CW, CH - cut))
            if "back" not in free:
                rest = _grow(_mask(0, "near_hand"))
                rest.invert()
                hand = whole.copy()
                _erase(hand, rest)
                merged.blit(hand, (0, 0))
            whole = merged
        return _keep(self._bodies, key, (whole, tones), 60)

    # -------------------------------------------------- cả người
    def _compose(self, look: dict, stance: dict, weapon: str) -> pygame.Surface:
        front, back, lean, drop = stance.get("front"), stance.get("back"), stance["lean"], stance["drop"]
        if look.get("image"):                      # hình riêng thay cả người: không có tay rời để vẽ, chỉ nghiêng theo đòn
            return _lean(self._paste(self.assets.avatar(look, "left", 0)), lean, max(0, drop))
        free = tuple(name for name, hand in (("front", front), ("back", back)) if hand)
        figure, tones = self._body(look, stance.get("legs", "stand"), free)
        result, figure = new(CW, CH), _lean(figure, lean, drop)

        def hold():
            if front and weapon:
                turned = self._turn(weapon, stance)
                result.blit(turned, turned.get_rect(center=(front[0] + LX, front[1] + LY)))
            if front:
                _arm(result, _shift(SHOULDER["front"], lean, drop), front, tones["front"])
        if stance.get("behind"):
            hold()
        result.blit(figure, (0, 0))
        if not stance.get("behind"):
            hold()
        if back:
            _arm(result, _shift(SHOULDER["back"], lean, drop), back, tones["back"])
        return result

    def figure(self, look: dict, stance: dict, weapon: str, way: int, zoom: float = 1, percent: int = 100, mult=None) -> tuple:
        """(ảnh, dx, dy): góc trên trái của ảnh cách chân bao nhiêu pixel thế giới. way = 1 là nhìn sang phải."""
        clean = {"lean": 0, "drop": 0, **{name: (round(value[0]), round(value[1])) if isinstance(value, tuple) else value for name, value in stance.items()
                                          if value is not None}}
        for name, step in (("lean", 1), ("drop", 1), ("angle", 6), ("pull", 0.1)):
            if name in clean:
                clean[name] = round(round(clean[name] / step) * step, 1)
        clean["lean"], clean["drop"] = int(clean["lean"]), int(clean["drop"])
        key = (tuple(sorted(clean.items(), key=lambda entry: entry[0])), tuple(sorted(look.items())), weapon, way, zoom, percent, mult)
        if key in self._figures:
            return self._figures[key]
        picture = self._compose(look, clean, weapon)
        if way > 0:
            picture = pygame.transform.flip(picture, True, False)
        box = picture.get_bounding_rect()
        left, top = box.x // 2 * 2, box.y // 2 * 2       # cắt theo số chẵn để phóng 1,5 lần không bị rung
        box = pygame.Rect(left, top, (box.right - left + 1) // 2 * 2, (box.bottom - top + 1) // 2 * 2).clip(picture.get_rect())
        picture = picture.subsurface(box).copy()
        if mult:
            picture.fill(mult, special_flags=pygame.BLEND_RGB_MULT)
        if zoom != 1 or percent != 100:
            picture = maps.grown(picture, percent, zoom)
        scale = percent / 100
        return _keep(self._figures, key, (picture, (box.x - CW // 2) * scale, (box.y - CH + FOOT) * scale), 420 if zoom < 3 else 130)
