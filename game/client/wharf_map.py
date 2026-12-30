"""Bản đồ Bến Thuyền: ai cũng chèo một chiếc xuồng trên sông, ghé ghe hàng mua đồ câu. Khai báo giống maps.py."""
from __future__ import annotations

import pygame

from .maps import GameMap, Prop, footprints
from .village_maps import _yard


def wharf_ground(game_map: GameMap, assets) -> pygame.Surface:
    return _yard(game_map, assets, 43)


def wharf() -> GameMap:
    props = [
        Prop("props/coconut", 26, 92), Prop("props/coconut", 176, 84), Prop("props/coconut", 372, 90), Prop("props/coconut", 520, 84),
        Prop("props/coconut", 748, 92), Prop("props/grove", 330, 94), Prop("props/grove", 556, 92),
        Prop("props/grass_tuft", 60, 96), Prop("props/grass_tuft", 420, 92), Prop("props/grass_tuft", 700, 94),
        Prop("props/jars", 146, 118), Prop("props/crate", 128, 112), Prop("props/basket", 460, 118),
        Prop("buildings/nha_san", 250, 160), Prop("buildings/nha_san", 640, 158),
        Prop("props/pier", 92, 178, layer=-1), Prop("props/sign_wharf", 90, 160, "gate", (104, 194)),
        Prop("props/boat", 400, 160, sway=True, layer=-1), Prop("props/sampan", 538, 154, sway=True, layer=-1),
        Prop("buildings/ghe_hang", 440, 262, "shop:fishing", (440, 284), "Ghe đồ câu", sway=True),
        Prop("props/coc_luoi", 640, 318), Prop("props/coc_luoi", 226, 346),
        Prop("props/luc_binh", 170, 262, sway=True, layer=-1), Prop("props/luc_binh", 560, 230, sway=True, layer=-1),
        Prop("props/luc_binh", 330, 386, sway=True, layer=-1), Prop("props/luc_binh", 724, 236, sway=True, layer=-1),
        Prop("props/lotus", 76, 330, sway=True, layer=-1), Prop("props/lotus", 104, 346, sway=True, layer=-1),
        Prop("props/lotus", 520, 380, sway=True, layer=-1), Prop("props/lotus", 742, 368, sway=True, layer=-1),
        Prop("props/reeds", 14, 180), Prop("props/reeds", 786, 176), Prop("props/reeds", 14, 416), Prop("props/reeds", 784, 416),
    ]
    return GameMap("wharf", "Bến Thuyền", (800, 420), (150, 222), pygame.Rect(56, 182, 688, 220), footprints(props), props,
                   water_top=132, horizon=72, paint=wharf_ground, music="farm", boats=True)
