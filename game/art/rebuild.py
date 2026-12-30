"""Hình ba công trình của làng, trước và sau khi dựng lại: Giếng làng, Vườn Quýt, Lò rèn."""
from __future__ import annotations

import pygame

from . import village, world
from .pen import INK, ellipse, line, new, outline, poly, rect, volume
from .village import BAMBOO_DRY, STEEL
from .world import BAMBOO, WOOD

TILE = ((140, 44, 34), (204, 78, 52), (244, 134, 92))
GREY = ((92, 90, 100), (140, 138, 148), (190, 188, 196))
PALE = ((104, 104, 118), (160, 160, 172), (212, 212, 220))
OLD = ((84, 66, 50), (128, 104, 78), (168, 142, 108))                # gỗ mục
DEAD = ((112, 92, 56), (156, 132, 84), (196, 172, 118))              # rơm mục
BRICK = ((120, 52, 38), (176, 86, 58), (218, 134, 96))
MOSS, SOOT, ROPE, WATER = (98, 140, 58), (40, 28, 28), (236, 222, 180), (110, 186, 232)
LEFT, TOP = ((-1, 0), (-2, 0)), ((0, -1), (0, -3))


def _post(frame, colors, *points) -> None:
    volume(frame, lambda s, c: poly(s, c, *points), colors, LEFT)


# ------------------------------------------------------------ Giếng làng
def well_ruined() -> pygame.Surface:
    frame = new(56, 58)
    _post(frame, OLD, (12, 40), (8, 12), (12, 11), (17, 40))                      # một cột nghiêng, cột kia gãy ngang
    _post(frame, OLD, (39, 40), (40, 30), (42, 33), (44, 29), (44, 40))
    volume(frame, lambda s, c: (poly(s, c, (12, 36), (22, 39), (30, 35), (37, 41), (44, 37), (44, 50), (12, 50)), ellipse(s, c, 12, 44, 32, 11)), GREY)
    ellipse(frame, (120, 118, 128), 12, 32, 32, 11)
    ellipse(frame, (42, 36, 40), 16, 34, 24, 7)
    for plank in (((9, 34), (43, 29), (44, 33), (10, 38)), ((16, 28), (42, 41), (40, 44), (14, 31))):      # ván gác ngang miệng giếng
        volume(frame, lambda s, c: poly(s, c, *plank), OLD, TOP)
    for x, y in ((15, 46), (24, 50), (34, 47)):
        line(frame, GREY[0], x, y, x + 6, y)
    line(frame, INK, 28, 43, 31, 52)
    for x, y, width in ((13, 40, 6), (36, 43, 7), (20, 52, 8)):
        ellipse(frame, MOSS, x, y, width, 3)
    for x, y in ((3, 52), (48, 51)):
        volume(frame, lambda s, c: ellipse(s, c, x, y, 7, 5), GREY)
    return outline(frame)


def well_rebuilt() -> pygame.Surface:
    frame = new(56, 62)
    for x in (12, 40):
        volume(frame, lambda s, c: rect(s, c, x, 16, 4, 28), WOOD, LEFT)
    volume(frame, lambda s, c: poly(s, c, (16, 4), (40, 4), (53, 19), (3, 19)), TILE, ((0, -1), (0, -9)))
    for x in range(8, 52, 6):
        line(frame, TILE[0], x, 18, 28 + (x - 28) // 2, 5)
    line(frame, TILE[2], 16, 4, 40, 4, 2)
    line(frame, WOOD[0], 14, 22, 42, 22, 3)
    line(frame, ROPE, 28, 22, 28, 33)
    volume(frame, lambda s, c: (rect(s, c, 10, 40, 36, 13), ellipse(s, c, 10, 47, 36, 12)), PALE)
    ellipse(frame, (196, 196, 206), 10, 34, 36, 13)
    ellipse(frame, (36, 104, 168), 14, 36, 28, 9)
    ellipse(frame, WATER, 18, 37, 10, 3)
    volume(frame, lambda s, c: rect(s, c, 24, 30, 9, 8), WOOD, ((-1, 0), (-5, 0)))
    line(frame, ROPE, 24, 32, 32, 32)
    for x, y in ((13, 50), (24, 54), (35, 50)):
        line(frame, PALE[0], x, y, x + 7, y)
    return outline(frame)


def gutter() -> pygame.Surface:
    """Máng tre dẫn nước từ giếng sang ruộng."""
    frame = new(66, 24)
    for x, height in ((8, 14), (34, 11), (58, 8)):
        line(frame, BAMBOO[0], x, 24 - height, x - 3, 23, 2)
        line(frame, BAMBOO[0], x, 24 - height, x + 3, 23, 2)
    volume(frame, lambda s, c: poly(s, c, (0, 12), (65, 4), (65, 10), (0, 18)), BAMBOO, ((0, -1), (0, -4)))
    line(frame, WATER, 1, 13, 64, 5, 2)
    return outline(frame)


def splash() -> pygame.Surface:
    frame = new(16, 12)
    ellipse(frame, WATER, 1, 3, 14, 7)
    ellipse(frame, (206, 240, 255), 4, 4, 5, 2)
    return frame


# ------------------------------------------------------------ Vườn Quýt
def tree_withered() -> pygame.Surface:
    """Cây quýt không trái, lá ngả nâu."""
    frame = village.tangerine(False).copy()
    frame.fill((228, 196, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
    frame.fill((26, 4, 0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    solid = pygame.mask.from_surface(frame, 60)                      # chỗ trong suốt không được nhuốm màu
    frame.blit(solid.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return frame


def fence_broken() -> pygame.Surface:
    frame, fence = new(44, 30), world.fence()
    frame.blit(pygame.transform.rotate(fence.subsurface((0, 0, 18, 24)), 14), (0, 2))
    frame.blit(pygame.transform.rotate(fence.subsurface((14, 0, 18, 24)), -58), (16, 12))
    return frame


# ------------------------------------------------------------ Lò rèn
def forge_ruined() -> pygame.Surface:
    frame = new(96, 88)
    volume(frame, lambda s, c: poly(s, c, (12, 40), (60, 46), (58, 60), (66, 82), (12, 82)), OLD, ((-1, 0), (-60, 0)))
    for x in range(16, 60, 6):
        line(frame, OLD[0], x, 44, x, 81)
    poly(frame, SOOT, (30, 52), (48, 50), (50, 82), (30, 82))
    volume(frame, lambda s, c: poly(s, c, (62, 82), (64, 56), (70, 60), (76, 52), (82, 62), (86, 60), (88, 82)), GREY)
    for y in (64, 70, 76):
        line(frame, GREY[0], 64, y, 86, y)
    for x, top in ((10, 34), (54, 42), (84, 58)):
        volume(frame, lambda s, c: rect(s, c, x, top, 5, 84 - top), OLD, ((-1, 0), (-3, 0)))
    volume(frame, lambda s, c: poly(s, c, (4, 40), (16, 14), (44, 18), (50, 30), (58, 26), (64, 50), (48, 46), (36, 50), (20, 44)),
           DEAD, ((0, -1), (-3, -8)))
    for x in range(14, 58, 5):
        line(frame, DEAD[0], x + 2, 22, x - 3, 40)
    ellipse(frame, SOOT, 28, 27, 12, 8)                              # mái thủng
    line(frame, OLD[1], 60, 34, 82, 78, 3)
    for x, y, width in ((8, 80, 12), (62, 82, 16), (80, 79, 10)):
        ellipse(frame, MOSS, x, y, width, 4)
    return outline(frame)


def forge_rebuilt() -> pygame.Surface:
    frame = new(100, 96)
    volume(frame, lambda s, c: rect(s, c, 66, 6, 18, 60), BRICK, ((-1, 0), (-14, 0)))             # ống khói
    for y in range(10, 62, 5):
        line(frame, BRICK[0], 66, y, 83, y)
    volume(frame, lambda s, c: rect(s, c, 63, 3, 24, 5), GREY)
    volume(frame, lambda s, c: rect(s, c, 10, 42, 80, 46), BAMBOO_DRY, ((-1, 0), (-76, 0)))
    for x in range(14, 90, 5):
        line(frame, BAMBOO_DRY[0], x, 42, x, 87)
    rect(frame, (54, 34, 32), 14, 48, 72, 40)
    volume(frame, lambda s, c: (rect(s, c, 54, 58, 32, 30), ellipse(s, c, 54, 50, 32, 18)), BRICK)
    for y in range(60, 88, 6):
        line(frame, BRICK[0], 55, y, 84, y)
    ellipse(frame, (70, 24, 20), 60, 62, 20, 22)
    rect(frame, (70, 24, 20), 60, 74, 20, 12)
    for color, *flame in (((240, 96, 30), 62, 68, 16, 17), ((255, 178, 54), 65, 73, 10, 12), ((255, 240, 170), 68, 78, 5, 7)):
        ellipse(frame, color, *flame)
    volume(frame, lambda s, c: rect(s, c, 26, 78, 12, 9), WOOD, ((-1, 0), (-8, 0)))                # đe
    volume(frame, lambda s, c: poly(s, c, (18, 70), (44, 70), (44, 74), (36, 78), (28, 78), (24, 75)), STEEL, ((0, -1), (0, -5)))
    line(frame, STEEL[2], 20, 52, 20, 64, 2)                                                       # gươm, búa treo trên vách
    line(frame, WOOD[1], 20, 64, 20, 68, 2)
    line(frame, STEEL[2], 30, 52, 34, 64, 2)
    line(frame, WOOD[0], 16, 51, 46, 51, 2)
    for x in (8, 47, 87):
        volume(frame, lambda s, c: rect(s, c, x, 40, 5, 50), BAMBOO_DRY, ((-1, 0), (-3, 0)))
    volume(frame, lambda s, c: poly(s, c, (14, 20), (86, 20), (99, 46), (1, 46)), TILE, ((0, -1), (0, -16)))
    for x in range(4, 100, 7):
        line(frame, TILE[0], x, 45, 50 + round((x - 50) * 0.74), 21)
    for y in (29, 37):
        line(frame, TILE[0], 14 - (y - 20) // 2, y, 86 + (y - 20) // 2, y)
    line(frame, TILE[2], 14, 20, 86, 20, 2)
    return outline(frame)


def build() -> dict:
    return {"props/gieng_sap": well_ruined, "props/gieng_moi": well_rebuilt, "props/mang_nuoc": gutter, "props/vung_nuoc": splash,
            "props/quyt_can": tree_withered, "props/rao_gay": fence_broken, "props/lo_ren_hu": forge_ruined, "props/lo_ren": forge_rebuilt}
