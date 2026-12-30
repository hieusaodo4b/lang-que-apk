"""Tàng Kinh Các. Năm tầng dưới chung một khung phòng, khác màu, đồ đạc và ánh sáng; từ tầng 6 xem heaven_maps.py. Cách khai báo giống maps.py."""
from __future__ import annotations

import random
from dataclasses import dataclass

import pygame

from ..core import data
from . import heaven_maps, maps
from .maps import GameMap, Prop

SIZE = (640, 288)
WALL = 100                                    # chân tường, từ đây trở xuống là sàn
GATE, CHEST = 584, 526                        # tâm cổng lên tầng, rương quà của Các Chủ
GOLD = (236, 178, 62)
# chỗ đứng của 4 con loại một, 3 con loại hai, rồi tới boss
HOMES = ((212, 150), (262, 232), (346, 142), (404, 236), (300, 190), (452, 160), (496, 226), (524, 176))


@dataclass(frozen=True)
class Theme:
    wall: tuple
    floor: tuple
    rug: tuple | None                         # màu thảm giữa phòng
    shade: tuple                              # nhân lên cả nền, trắng là không tối
    lights: tuple = ()                        # tâm các quầng sáng
    stone: bool = False                       # sàn lát đá thay cho ván gỗ


THEMES = {
    "tower1": Theme((232, 214, 172), (206, 196, 174), None, (255, 250, 236), stone=True),
    "tower2": Theme((120, 76, 56), (150, 98, 62), (150, 62, 40), (120, 104, 128),
                    ((96, 120), (232, 116), (368, 116), (500, 120), (300, 250), (120, 250), (470, 252))),
    "tower3": Theme((104, 118, 104), (166, 126, 82), (62, 96, 92), (196, 202, 206), ((160, 180), (330, 170), (500, 180))),
    "tower4": Theme((128, 122, 132), (156, 152, 158), (120, 44, 44), (220, 214, 224), ((320, 180),), stone=True),
    "tower5": Theme((150, 40, 42), (124, 60, 54), (196, 140, 52), (214, 196, 216), ((180, 180), (420, 180), (584, 130))),
}


def _tone(color, amount: float) -> tuple:
    return tuple(max(0, min(255, round(value * amount))) for value in color)


def _planks(picture, color, rng) -> None:
    for row, y in enumerate(range(WALL, SIZE[1], 12)):
        for x in range(-(row * 37 % 90), SIZE[0], 90):
            board = _tone(color, rng.uniform(0.93, 1.06))
            pygame.draw.rect(picture, board, (x, y, 90, 12))
            pygame.draw.line(picture, _tone(color, 0.7), (x, y), (x, y + 11))
            for dx in (4, 84):
                picture.set_at((max(0, min(SIZE[0] - 1, x + dx)), min(SIZE[1] - 1, y + 6)), _tone(color, 0.6))
        pygame.draw.line(picture, _tone(color, 0.72), (0, y + 11), (SIZE[0], y + 11))
        pygame.draw.line(picture, _tone(color, 1.12), (0, y), (SIZE[0], y))


def _slabs(picture, color, rng) -> None:
    for row, y in enumerate(range(WALL, SIZE[1], 24)):
        for x in range(-(row % 2 * 24), SIZE[0], 48):
            pygame.draw.rect(picture, _tone(color, rng.uniform(0.94, 1.05)), (x, y, 48, 24))
            pygame.draw.rect(picture, _tone(color, 0.76), (x, y, 49, 25), 1)
            pygame.draw.line(picture, _tone(color, 1.12), (x + 1, y + 1), (x + 46, y + 1))
            if rng.random() < 0.16:                      # vết nứt
                spot = (x + rng.randrange(8, 36), y + 6)
                pygame.draw.lines(picture, _tone(color, 0.76), False, (spot, (spot[0] + 4, y + 11), (spot[0] + 2, y + 17)))


def _rug(picture, color) -> None:
    area = pygame.Rect(36, 160, SIZE[0] - 72, 52)
    pygame.draw.rect(picture, _tone(color, 0.6), area.move(0, 2))
    pygame.draw.rect(picture, color, area)
    pygame.draw.rect(picture, GOLD, area.inflate(-6, -6), 1)
    for x in range(area.x + 26, area.right - 20, 44):       # hoa văn thoi
        pygame.draw.polygon(picture, _tone(color, 1.25), ((x - 9, area.centery), (x, area.centery - 9), (x + 9, area.centery), (x, area.centery + 9)))
        pygame.draw.polygon(picture, GOLD, ((x - 9, area.centery), (x, area.centery - 9), (x + 9, area.centery), (x, area.centery + 9)), 1)


def _room(picture, theme: Theme, night: bool) -> None:
    """Tường ván, xà ngang, cột son và cửa sổ con tiện."""
    picture.fill(theme.wall, (0, 0, SIZE[0], WALL))
    for x in range(0, SIZE[0], 20):
        pygame.draw.line(picture, _tone(theme.wall, 0.86), (x, 0), (x, WALL))
        pygame.draw.line(picture, _tone(theme.wall, 1.08), (x + 1, 0), (x + 1, WALL))
    for x in range(64, SIZE[0] - 90, 128):
        window = pygame.Rect(x - 20, 30, 40, 38)
        pygame.draw.rect(picture, (70, 38, 34), window.inflate(6, 6))
        pygame.draw.rect(picture, (38, 46, 96) if night else (250, 226, 164), window)
        if night:
            for dx, dy in ((8, 8), (26, 20), (32, 6), (14, 28)):
                picture.set_at((window.x + dx, window.y + dy), (255, 250, 220))
            if x == 320:
                pygame.draw.circle(picture, (255, 244, 200), window.center, 10)
        for dx in range(8, 40, 8):
            pygame.draw.line(picture, (92, 50, 40), (window.x + dx, window.y), (window.x + dx, window.bottom - 1))
        pygame.draw.line(picture, (92, 50, 40), (window.x, window.centery), (window.right - 1, window.centery))
    pygame.draw.rect(picture, (92, 34, 32), (0, 0, SIZE[0], 12))
    pygame.draw.rect(picture, GOLD, (0, 12, SIZE[0], 2))
    pygame.draw.rect(picture, _tone(theme.wall, 0.62), (0, WALL - 8, SIZE[0], 8))
    for x in range(0, SIZE[0] + 1, 128):
        pygame.draw.rect(picture, (116, 30, 32), (x - 8, 0, 16, WALL))
        pygame.draw.rect(picture, (172, 50, 46), (x - 6, 0, 9, WALL))
        pygame.draw.rect(picture, (214, 92, 74), (x - 5, 0, 2, WALL))
        pygame.draw.rect(picture, GOLD, (x - 8, 16, 16, 3))
        pygame.draw.rect(picture, (150, 146, 152), (x - 11, WALL - 8, 22, 10))
        pygame.draw.rect(picture, (206, 204, 206), (x - 11, WALL - 8, 22, 2))


def _court(picture, assets, rng) -> None:
    """Sân chùa ngoài trời: tường vàng mái ngói, hàng cây phía sau."""
    maps._tile(picture, assets.image("tiles/hedge"), (0, 0, SIZE[0], 40))
    wall = THEMES["tower1"].wall
    picture.fill(wall, (0, 40, SIZE[0], WALL - 40))
    for x in range(0, SIZE[0], 9):                        # ngói úp
        pygame.draw.rect(picture, (150, 56, 40), (x, 30, 8, 14))
        pygame.draw.rect(picture, (206, 92, 62), (x + 1, 30, 4, 12))
        pygame.draw.circle(picture, (118, 40, 34), (x + 4, 44), 4)
    pygame.draw.rect(picture, (112, 104, 108), (0, 26, SIZE[0], 5))
    pygame.draw.rect(picture, _tone(wall, 0.8), (0, 48, SIZE[0], 3))
    pygame.draw.rect(picture, (150, 90, 66), (0, WALL - 10, SIZE[0], 10))
    for x in range(64, SIZE[0] - 90, 128):                # ô cửa tròn
        pygame.draw.circle(picture, (126, 60, 44), (x, 70), 16)
        pygame.draw.circle(picture, (112, 160, 84), (x, 70), 13)
        for dx in (-7, 0, 7):
            pygame.draw.line(picture, (126, 60, 44), (x + dx, 58), (x + dx, 82), 2)


def _leaves(picture, rng) -> None:
    for _ in range(90):
        x, y = rng.randrange(8, SIZE[0] - 8), rng.randrange(WALL + 4, SIZE[1] - 6)
        color = rng.choice(((214, 92, 36), (240, 150, 50), (190, 56, 40), (250, 196, 84)))
        pygame.draw.polygon(picture, color, ((x, y), (x + 3, y - 2), (x + 5, y + 1), (x + 2, y + 2)))


def _light(picture, theme: Theme) -> None:
    """Phòng tối dần, sáng ở quanh các quầng đèn."""
    layer = pygame.Surface(SIZE)
    layer.fill(theme.shade)
    for step in range(14, 0, -1):                         # từ ngoài vào trong
        glow = pygame.Surface(SIZE)
        warm = tuple(round(value + (top - value) * (1 - step / 15)) for value, top in zip(theme.shade, (255, 244, 214)))
        for x, y in theme.lights:
            pygame.draw.ellipse(glow, warm, (x - step * 8, y - step * 5, step * 16, step * 10))
        layer.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_MAX)
    picture.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def ground(game_map: GameMap, assets) -> pygame.Surface:
    theme, rng = THEMES[game_map.id], random.Random(game_map.id)
    picture = pygame.Surface(SIZE).convert()
    (_slabs if theme.stone else _planks)(picture, theme.floor, rng)
    if game_map.id == "tower1":
        _court(picture, assets, rng)
        _leaves(picture, rng)
    else:
        _room(picture, theme, game_map.id == "tower5")
    if theme.rug:
        _rug(picture, theme.rug)
    if theme.lights:
        _light(picture, theme)
    pygame.draw.rect(picture, _tone(theme.floor, 0.55), (0, WALL, SIZE[0], 2))
    return picture


# đồ đạc từng tầng: (ảnh, x, y chân, có chắn đường không)
FURNITURE = {
    "tower1": (("props/bamboo", 20, 128, True), ("props/coconut", 128, 104, False), ("props/coconut", 392, 102, False),
               ("props/lu_huong", 256, 118, True), ("props/lu_huong", 500, 118, True), ("props/chum_la", 160, 218, False),
               ("props/chum_la", 440, 200, False), ("props/chum_la", 334, 262, False), ("props/grass_tuft", 610, 270, False)),
    "tower2": (("props/den_tru", 96, 118, True), ("props/den_tru", 232, 114, True), ("props/den_tru", 368, 114, True),
               ("props/den_tru", 500, 118, True), ("props/den_tru", 300, 256, True), ("props/den_tru", 120, 256, True),
               ("props/den_tru", 470, 258, True), ("props/chong_sach", 160, 118, True), ("props/lu_huong", 430, 118, True)),
    "tower3": (("props/ke_sach", 96, 116, True), ("props/ke_sach", 160, 116, True), ("props/ke_sach", 288, 116, True),
               ("props/ke_sach", 352, 116, True), ("props/ke_sach", 480, 116, True), ("props/chong_sach", 226, 120, True),
               ("props/chong_sach", 420, 122, True), ("props/chong_sach", 170, 262, True), ("props/chong_sach", 340, 258, True),
               ("props/den_tru", 536, 120, True)),
    "tower4": (("props/rack", 112, 120, True), ("props/rack", 384, 120, True), ("props/tuong_dong", 224, 122, True),
               ("props/tuong_dong", 300, 122, True), ("props/tuong_dong", 496, 122, True), ("props/dummy", 156, 254, True),
               ("props/barbell_down", 332, 262, False), ("props/barbell_up", 556, 258, False)),
    "tower5": (("props/cot", 150, 140, True), ("props/cot", 390, 140, True), ("props/ke_sach", 64, 116, True),
               ("props/ke_sach", 270, 116, True), ("props/lu_huong", 200, 118, True), ("props/lu_huong", 470, 118, True),
               ("props/tuong_dong", 330, 122, True), ("props/den_tru", 622, 128, True),
               ("props/chong_sach", 130, 262, True)),
}


def floor_map(number: int) -> GameMap:
    """Bản đồ của tầng `number` (1 tới 5)."""
    spot = data.TOWER[number - 1]
    props = [Prop("props/sign", 34, 250, "gate", (54, 256)), Prop("props/cong_dong", GATE, 106, "climb", (GATE, 118))]
    props[0].block = pygame.Rect(26, 241, 16, 9)
    if number == data.TOWER_KEEP:
        props.append(Prop("props/ruong_dong", CHEST, 136, "chest", (CHEST, 148), "Rương quà"))
        props[-1].block = pygame.Rect(CHEST - 24, 116, 48, 20)
    for image, x, y, solid in FURNITURE[spot.map]:
        props.append(Prop(image, x, y, layer=0 if solid or y < 130 else -1))
        if solid:
            half = {"props/ke_sach": 28, "props/rack": 26, "props/tuong_dong": 18, "props/lu_huong": 15}.get(image, 11)
            props[-1].block = pygame.Rect(x - half, y - 9, half * 2, 10)
    return GameMap(spot.map, f"Tầng {number}: {spot.name}", SIZE, (72, 190), pygame.Rect(10, 106, SIZE[0] - 20, 164),
                   [prop.block for prop in props if prop.block], props,
                   water_top=SIZE[1] + 40, homes=HOMES, paint=ground, music="tower", scale=maps.NEAR, fine=number == data.TOWER_KEEP)


def floors() -> dict:
    return {spot.map: (floor_map if spot.map in FURNITURE else heaven_maps.floor_map)(number) for number, spot in enumerate(data.TOWER, 1)}
