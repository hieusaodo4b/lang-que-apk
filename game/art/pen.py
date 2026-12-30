"""Bộ cọ vẽ pixel-art: tô khối có bóng đổ, viền đen 1px, cắt theo hình."""
from __future__ import annotations

import pygame

INK = (38, 24, 28)
CLEAR = (0, 0, 0, 0)
WHITE = (255, 255, 255)


def new(width: int, height: int) -> pygame.Surface:
    return pygame.Surface((width, height), pygame.SRCALPHA, 32)


def mix(a, b, t: float):
    return tuple(int(x + (y - x) * t) for x, y in zip(a[:3], b[:3]))


def ramp(color):
    """(tối, gốc, sáng) từ một màu gốc."""
    return mix(color, (30, 10, 50), 0.32), tuple(color[:3]), mix(color, (255, 250, 210), 0.38)


def silhouette(surface, color) -> pygame.Surface:
    mask = pygame.mask.from_surface(surface, 60)
    return mask.to_surface(setcolor=(*color[:3], 255), unsetcolor=CLEAR)


def clip(layer, shape) -> pygame.Surface:
    """Chỉ giữ phần của `layer` nằm trong hình `shape`."""
    layer.blit(silhouette(shape, WHITE), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return layer


def outline(surface, color=INK) -> pygame.Surface:
    out = new(*surface.get_size())
    edge = silhouette(surface, color)
    for offset in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out.blit(edge, offset)
    out.blit(surface, (0, 0))
    return out


def volume(target, draw, colors, shifts=((-1, -2), (-3, -5))) -> pygame.Surface:
    """Tô một khối 3 sắc độ. `draw(surface, color)` vẽ hình phẳng của khối."""
    dark, base, light = colors
    shape = new(*target.get_size())
    draw(shape, WHITE)
    body = silhouette(shape, dark)
    for color, shift in ((base, shifts[0]), (light, shifts[1])):
        layer = new(*target.get_size())
        layer.blit(silhouette(shape, color), shift)
        body.blit(clip(layer, shape), (0, 0))
    target.blit(body, (0, 0))
    return shape


def bitmap(target, rows, palette, x: int, y: int) -> None:
    """Vẽ hình từ các dòng ký tự, mỗi ký tự là một pixel."""
    for dy, row in enumerate(rows):
        for dx, char in enumerate(row):
            color = palette.get(char)
            if color and 0 <= x + dx < target.get_width() and 0 <= y + dy < target.get_height():
                target.set_at((x + dx, y + dy), color)


def ellipse(surface, color, x, y, width, height):
    pygame.draw.ellipse(surface, color, (x, y, width, height))


def rect(surface, color, x, y, width, height):
    pygame.draw.rect(surface, color, (x, y, width, height))


def poly(surface, color, *points):
    pygame.draw.polygon(surface, color, points)


def line(surface, color, x1, y1, x2, y2, width=1):
    pygame.draw.line(surface, color, (x1, y1), (x2, y2), width)


def curve(p0, p1, p2, steps):
    """Các điểm trên đường cong Bezier bậc hai."""
    for i in range(steps + 1):
        t = i / steps
        a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
        yield t, a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]


def sheet(frames, columns: int) -> pygame.Surface:
    width, height = frames[0].get_size()
    rows = (len(frames) + columns - 1) // columns
    out = new(width * columns, height * rows)
    for index, frame in enumerate(frames):
        out.blit(frame, (index % columns * width, index // columns * height))
    return out


def flip(surface) -> pygame.Surface:
    return pygame.transform.flip(surface, True, False)


# ------------------------------------------------------------ chữ khắc trên bảng gỗ
GLYPHS = {
    "K": ("#..#", "#.#.", "##..", "##..", "#.#.", "#..#"),
    "H": ("#..#", "#..#", "####", "#..#", "#..#", "#..#"),
    "U": ("#..#", "#..#", "#..#", "#..#", "#..#", ".##."),
    "V": ("#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."),
    "Ự": ("#..##", "#..#.", "#..#.", "#..#.", "#..#.", ".##..", ".....", ".#..."),
    "C": (".##.", "#..#", "#...", "#...", "#..#", ".##."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "X": ("#...#", ".#.#.", "..#..", "..#..", ".#.#.", "#...#"),
}


def carve(target, text, x, y, color, shadow=None):
    for char in text:
        glyph = GLYPHS[char]
        if shadow:
            bitmap(target, glyph, {"#": shadow}, x + 1, y + 1)
        bitmap(target, glyph, {"#": color}, x, y)
        x += len(glyph[0]) + 1
