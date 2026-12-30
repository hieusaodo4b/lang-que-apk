"""Hiệu ứng vẽ sẵn lấy từ PixelFX (giấy phép MIT, xem assets/fx/LICENSE-PixelFX.txt): chí mạng, nổ lửa, quái tan, hồi máu, lên cấp...

Những hiệu ứng tên tkc_* là chiêu của quái và boss trong gói hình Tàng Kinh Các của chủ dự án, đã tách khỏi thân nhân vật.
Mỗi hiệu ứng là một tấm hình nhiều khung trong assets/fx/, cách cắt ghi ở hieu_ung.json: o (cỡ một khung), cot (số cột),
so (số khung), nhip (khung mỗi giây), goc (điểm đặt vào chỗ xảy ra), lap (chạy lặp). Chỉ là hình, không đụng tới luật đánh.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

import pygame

from . import sharp

UNDER = ("vong_bang", "tkc_dat_trang", "tkc_dat_vang")      # vẽ dưới chân nhân vật, còn lại vẽ đè lên
# quái và boss Tàng Kinh Các ra đòn thì hiện chiêu nào
STRIKES = {"mot_sach": "tkc_cung_trang", "chuot_kinh": "tkc_cung_vang", "chu_tieu": "tkc_dat_trang",
           "doi": "tkc_cung_xanh", "ma_den": "tkc_vong_lua", "ba_lao_den": "tkc_tia_vang",
           "sach_bay": "tkc_vong_xanh", "yeu_muc": "tkc_cheo", "do_nho": "tkc_cung_muc",
           "moc_nhan": "tkc_tia_lua", "tuong_dat": "tkc_dat_vang", "dong_nhan": "tkc_vong_ngoc",
           "bua_giay": "tkc_tia_ngoc", "hon_kinh": "tkc_dat_vang", "cac_chu": "tkc_vong_kim"}


@dataclass
class Strip:
    """Một hiệu ứng: các khung hình (quay phải, quay trái)."""
    frames: tuple
    spot: tuple
    pace: float
    loop: bool

    @property
    def long(self) -> float:
        return len(self.frames[0]) / self.pace


_strips: dict[str, Strip | None] = {}


def strip(assets, name: str) -> Strip | None:
    """Nạp hiệu ứng ở lần dùng đầu; thiếu hình thì trả về None và game chạy như không có hiệu ứng."""
    if name not in _strips:
        _strips[name] = _load(assets, name)
    return _strips[name]


def _load(assets, name: str) -> Strip | None:
    for folder in assets.sources:
        try:
            row = json.loads((folder / "fx" / "hieu_ung.json").read_text("utf-8"))[name]
            sheet = pygame.image.load(str(folder / "fx" / f"{name}.png")).convert_alpha()
            wide, high = row["o"]
            right = [sheet.subsurface((i % row["cot"] * wide, i // row["cot"] * high, wide, high)).copy() for i in range(row["so"])]
            left = [pygame.transform.flip(picture, True, False) for picture in right] if not row["lap"] else right
            return Strip((right, left), tuple(row["goc"]), row["nhip"], row["lap"])
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, pygame.error) as error:
            print(f"[fx] Bỏ qua hiệu ứng lỗi {name}: {error}")
    return None


def draw(brush, assets, name: str, x: float, y: float, age: float, way: int = 1) -> None:
    """Vẽ khung ứng với tuổi `age` (giây), điểm gốc đặt ở (x, y) của thế giới; âm là chưa tới lúc."""
    found = strip(assets, name)
    if found is None or age < 0:
        return
    index = int(age * found.pace)
    if index >= len(found.frames[0]) and not found.loop:
        return
    picture = found.frames[way < 0][index % len(found.frames[0])]
    left = found.spot[0] if way > 0 else picture.get_width() - found.spot[0]
    k = brush.k
    brush.view.blit(picture if k == 1 else sharp.stamp(picture), (round((x - left - brush.ox) * k), round((y - found.spot[1] - brush.oy) * k)))


def strike(scene, foe) -> bool:
    """Quái vừa ra đòn: diễn chiêu riêng của nó. Trả về False nếu loài này không có, hoặc chiêu chỉ hợp với đòn đánh gần."""
    name = STRIKES.get(foe.kind.id)
    if name is None or foe.move == "dash":
        return False
    way, high = 1 if foe.way == "right" else -1, foe.kind.fly
    if name.startswith("tkc_dat"):
        scene.burst(name, foe.x, foe.y)
    elif name.startswith("tkc_vong"):
        scene.burst(name, foe.x, foe.y - 24 - high)
    elif foe.move != "bite":
        return False
    elif name.startswith("tkc_tia_") and name != "tkc_tia_lua":
        scene.burst(name, foe.x + way * foe.size, foe.y - 20 - high, way)
    else:
        scene.burst(name, foe.x + way * (foe.size + (2 if name.startswith("tkc_cung") else 14)), foe.y + foe.aim[1] * 12 - 18 - high * 0.6, way)
    return True


def beam(brush, points: list, tones: tuple, half: float) -> None:
    """Tia sáng ba lớp màu chạy theo một đường cong, đuôi thon lại; điểm cuối là đầu tia."""
    if len(points) < 2:
        return
    sides = []
    for i, (x, y) in enumerate(points):
        (x1, y1), (x2, y2) = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
        long = math.hypot(x2 - x1, y2 - y1) or 1.0
        wide = half * min(1.0, (i + 2) / len(points) * 2.2) / long
        sides.append((x, y, (y1 - y2) * wide, (x2 - x1) * wide))
    for color, part in zip(tones, (1.0, 0.7, 0.38)):
        brush.polygon([(x + dx * part, y + dy * part) for x, y, dx, dy in sides] + [(x - dx * part, y - dy * part) for x, y, dx, dy in reversed(sides)], color)


def rain(view, assets, name: str, ox: int, oy: int, time: float) -> None:
    """Hiệu ứng phủ cả khung nhìn (lá rơi): lát kín màn hình, trôi theo camera."""
    found = strip(assets, name)
    if found is None:
        return
    count, (wide, high) = len(found.frames[0]), found.frames[0][0].get_size()
    for column in range(ox // wide, (ox + view.get_width()) // wide + 1):
        for row in range(oy // high, (oy + view.get_height()) // high + 1):
            picture = found.frames[0][(int(time * found.pace) + column * 37) % count]      # hai ô cạnh nhau lệch nhịp, ô trên và ô dưới cùng nhịp cho lá rơi liền
            view.blit(picture, (column * wide - ox, row * high - oy))
