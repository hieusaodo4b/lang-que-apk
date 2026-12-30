"""Tranh nền riêng cho từng bản đồ và ảnh mẫu để vẽ theo.

assets/maps/<mã>.png        tranh nền; nhà, cây, đồ vật vẫn do game vẽ đè lên
assets/maps/<mã>_full.png   tranh trọn vẹn đã có sẵn nhà cửa; game chỉ vẽ nhân vật, NPC và ô đất
Chỗ trong suốt của tranh sẽ thấy mặt nước chuyển động bên dưới.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pygame

from . import arena_map, farm_map, lair_map, layout, maps, maze_maps, mound_map, school_map, tower_maps, village_maps, wharf_map

SCALE = 2                               # tranh vẽ gấp đôi đơn vị thế giới, game tự thu về đúng tầm camera của khu
TYPES = (".png", ".webp", ".jpg", ".jpeg")


@dataclass
class Backdrop:
    picture: pygame.Surface
    full: bool                          # tranh đã có sẵn nhà cửa, cây cối
    holes: bool                         # có chỗ trong suốt để lộ mặt nước


def load(folders: list[Path], game_map) -> Backdrop | None:
    """Tranh của bản đồ, hoặc None để dùng nền ghép ô mặc định."""
    for folder in folders:
        for full in (True, False):
            for kind in TYPES:
                path = folder / "maps" / f"{game_map.id}{'_full' if full else ''}{kind}"
                if not path.is_file():
                    continue
                try:
                    picture = pygame.image.load(str(path)).convert_alpha()
                except (pygame.error, OSError) as error:
                    print(f"[assets] Bỏ qua tranh nền lỗi {path}: {error}")
                    continue
                return fit(picture, game_map, full)
    return None


def fit(picture: pygame.Surface, game_map, full: bool = False) -> Backdrop:
    """Co giãn tranh cho vừa bản đồ ở tầm camera của khu."""
    size = (round(game_map.size[0] * game_map.scale), round(game_map.size[1] * game_map.scale))
    if picture.get_size() != size:
        grow = picture.get_width() <= size[0] and picture.get_height() <= size[1]
        picture = (pygame.transform.scale if grow else pygame.transform.smoothscale)(picture, size)
    holes = maps.harden(picture) < size[0] * size[1]
    return Backdrop(picture if holes else picture.convert(), full, holes)


def plain(game_map, assets) -> pygame.Surface:
    """Nền mặc định (chưa có nhà, cây), phần sông để trong suốt."""
    width, height = game_map.size
    picture = pygame.Surface(game_map.size, pygame.SRCALPHA)
    picture.blit(maps.ground(game_map, assets), (0, 0))
    if game_map.shore:
        picture.fill((0, 0, 0, 0), (0, game_map.water_top, width, height))
        picture.blit(maps.bank(game_map, assets), (0, game_map.water_top - 20))
    return pygame.transform.scale_by(picture, SCALE)


def guide(game_map, overview: pygame.Surface, assets, fonts) -> pygame.Surface:
    """Ảnh mẫu: toàn cảnh có đánh dấu vùng đi được, vật cản, chỗ bấm và chỗ đứng."""
    picture = pygame.transform.scale_by(overview, SCALE).convert()
    layer = pygame.Surface(picture.get_size(), pygame.SRCALPHA)

    def big(rect) -> pygame.Rect:
        rect = pygame.Rect(rect)
        return pygame.Rect(rect.x * SCALE, rect.y * SCALE, rect.w * SCALE, rect.h * SCALE)

    layer.fill((20, 24, 60, 90))
    layer.fill((0, 0, 0, 0), big(game_map.walk))                    # ngoài vùng đi được thì tối đi
    for block in game_map.blocks:
        layer.fill((230, 40, 40, 130), big(block))
    pygame.draw.rect(layer, (60, 120, 255, 255), big(game_map.walk), 3)
    for plot in game_map.plots:
        pygame.draw.rect(layer, (60, 220, 90, 255), big(plot), 2)
    targets = [prop for prop in game_map.props if prop.action]
    for prop in targets:
        pygame.draw.rect(layer, (255, 225, 60, 255), big(prop.rect(assets)), 2)
        pygame.draw.circle(layer, (255, 120, 220, 255), (prop.stand[0] * SCALE, prop.stand[1] * SCALE), 6)
    pygame.draw.circle(layer, (255, 255, 255, 255), (game_map.spawn[0] * SCALE, game_map.spawn[1] * SCALE), 7)
    picture.blit(layer, (0, 0))
    ink, white = (30, 24, 40), (255, 255, 255)
    names = {"kiosk": "Sạp cho thuê", "gate": "Bảng KHU VỰC", "well": "Giếng", "scarecrow": "Bù nhìn", "forge": "Lò rèn", "wharf": "Cầu lên thuyền"}
    for prop in targets:
        rect = big(prop.rect(assets))
        text = fonts.render(prop.label or names.get(prop.action.partition(":")[0], prop.action), 15, white, ink)
        picture.blit(text, text.get_rect(center=(rect.centerx, max(12, rect.y + 12))))
    x, y = 10, picture.get_height() - 28
    for color, note in (((60, 120, 255), "vùng đi được"), ((230, 40, 40), "vật cản"), ((255, 225, 60), "chỗ bấm"),
                        ((255, 120, 220), "chỗ đứng"), ((255, 255, 255), "nơi xuất hiện"), ((60, 220, 90), "ô đất")):
        pygame.draw.rect(picture, ink, (x - 2, y, 20, 20))
        pygame.draw.rect(picture, color, (x, y + 2, 16, 16))
        text = fonts.render(note, 15, white, ink)
        picture.blit(text, (x + 24, y))
        x += text.get_width() + 44
    return picture


def export_guides(folder: Path, assets, fonts, overwrite: bool = False) -> int:
    """Ghi assets/maps/mau/<mã>_mau.png và <mã>_nen.png. Không bao giờ đụng tới tranh của người dùng."""
    written = 0
    worlds = {game_map.id: game_map for game_map in (maps.market(), farm_map.farm(), maps.bamboo(), village_maps.orchard(),
                                                     village_maps.dojo(), wharf_map.wharf(), arena_map.arena(), lair_map.lair(), mound_map.mound(), school_map.school(), *tower_maps.floors().values(), *maze_maps.floors().values())}
    layout.load(worlds, [folder])                         # ảnh mẫu theo đúng vị trí đã chỉnh bằng F3
    for game_map in worlds.values():
        for suffix, make in (("mau", lambda: guide(game_map, maps.overview(game_map, assets), assets, fonts)),
                             ("nen", lambda: plain(game_map, assets))):
            path = folder / "maps" / "mau" / f"{game_map.id}_{suffix}.png"
            if path.exists() and not overwrite:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(make(), str(path))
            written += 1
    return written