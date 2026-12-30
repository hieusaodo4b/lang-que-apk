"""Vũ khí để đánh: kiếm, đao, cung vẽ thẳng đứng để xoay được theo tay, tên bay, đầu rồng và biểu tượng võ công.

Góc tính bằng độ như toán học: 0 là bên phải, 90 là lên trời, 180 là bên trái.
"""
from __future__ import annotations

import math

import pygame

from .pen import INK, WHITE, curve, ellipse, line, mix, new, outline, poly, rect, volume

HAND = (23, 66)                         # bàn tay trước trong khung nhân vật 64x84
HOLD = 112                              # lúc đứng yên lưỡi kiếm chếch về sau bấy nhiêu độ
GRIP = (12, 54)                         # chỗ nắm trong ảnh kiếm, đao
# Vũ khí có hình lớn gấp 4 để xoay khi chém mà không vỡ nét: (hình chưa có viền, chỗ nắm tính theo cỡ thường, góc vẽ sẵn)
DAO_GRIP = (15, 60)                     # như trên, trong hình của dao_master
DRAWN = {"weapon_dao_thanh_long": ("arms/dao_thanh_long", DAO_GRIP, 90)}
# Vũ khí dùng hình có sẵn assets/arms/<mã>.png, nhìn sang trái, vẽ chếch sẵn: (chỗ nắm trong hình, góc vẽ sẵn, dài từ tay tới mũi)
FOUND = {
    "weapon_ma_tau": ((28, 43), 120, 46), "weapon_kiem_bach_ngan": ((36, 42), 132, 52), "weapon_kiem_hong_ngoc": ((29, 30), 134, 39),
    "weapon_riu": ((32, 32), 135, 38), "weapon_kiem_hoang_hon": ((42, 43), 134, 57), "weapon_kiem_bang_tinh": ((39, 40), 134, 53),
    "weapon_dao_hac_long": ((29, 41), 122, 47), "weapon_thuong_lac_hong": ((14, 58), 103, 59),
}
STRUNG = {                              # cung có sẵn hình, chưa có dây: (chỗ nắm, hai đầu buộc dây, màu dây)
    "weapon_cung_go_mun": ((8, 24), ((17, 6), (17, 42)), (232, 172, 96)),
    "weapon_cung_hoang_kim": ((15, 26), ((23, 4), (23, 48)), (255, 255, 255)),
}
FIRE = ((206, 60, 20), (255, 170, 40), (255, 246, 190))
JADE = ((24, 92, 190), (84, 206, 255), (232, 252, 255))


def rot(picture, pivot, angle, detail: int = 2):
    """Xoay quanh `pivot` mà pixel vẫn sắc (phóng to bằng scale2x rồi mới xoay). `pivot` nằm giữa ảnh trả về."""
    half = int(max(math.hypot(x - pivot[0], y - pivot[1]) for x in (0, picture.get_width()) for y in (0, picture.get_height()))) + 2
    big = new(half * 2, half * 2)
    big.blit(picture, (half - pivot[0], half - pivot[1]))
    for _ in range(detail):
        big = pygame.transform.scale2x(big)
    turned = pygame.transform.rotate(big, angle)
    middle = pygame.Rect((0, 0), big.get_size())
    middle.center = turned.get_rect().center
    out = new(*big.get_size())
    out.blit(turned, (0, 0), middle)
    return pygame.transform.scale(out, (half * 2, half * 2))


# ------------------------------------------------------------ kiếm, đao (lưỡi chỉ lên trời)
SWORDS = {                              # (dài, 3 sắc độ của lưỡi, màu chắn tay)
    "weapon_kiem_tre": (32, ((120, 134, 52), (178, 192, 84), (228, 236, 150)), (112, 74, 38)),
    "weapon_kiem_thep": (36, ((112, 128, 156), (188, 202, 222), (250, 252, 255)), (206, 150, 50)),
    "weapon_thuan_thien": (41, ((206, 140, 30), (252, 208, 84), (255, 250, 206)), (214, 52, 52)),
}


def sword(key: str):
    long, colors, guard = SWORDS[key]
    frame, base, x = new(26, 66), GRIP[1] - 2, GRIP[0]
    volume(frame, lambda s, c: poly(s, c, (x - 3, base - 4), (x - 3, base - long + 5), (x, base - long), (x + 2, base - long + 5), (x + 2, base - 4)),
           colors, ((-1, 0), (-3, 0)))
    line(frame, colors[0], x, base - 5, x, base - long + 9)
    if key == "weapon_kiem_tre":
        for y in range(base - 10, base - long + 6, -8):
            line(frame, (104, 118, 44), x - 3, y, x + 2, y)
    if key == "weapon_thuan_thien":                    # chữ khắc trên lưỡi gươm báu
        for y in range(base - 12, base - long + 9, -7):
            rect(frame, (214, 52, 52), x - 1, y, 2, 3)
    rect(frame, guard, x - 6, base - 4, 12, 3)
    rect(frame, mix(guard, WHITE, 0.5), x - 5, base - 4, 6, 1)
    rect(frame, (96, 58, 36), x - 2, base - 1, 4, 7)
    rect(frame, guard, x - 2, base + 6, 4, 2)
    return outline(frame)


def dao_master(size: float = 4):
    """Đao Thanh Long dựng đứng, vẽ lớn gấp 4 và chưa có viền: chi tiết nào cũng dày từ 2 pixel nên xoay, phóng theo camera vẫn rõ.

    Tọa độ tính từ chỗ nắm, y âm là phía trên; lưỡi sắc quay sang trái.
    """
    gx, gy = DAO_GRIP
    frame = new(round(34 * size), round(80 * size))

    def at(*points):
        return [(round((gx + x) * size), round((gy + y) * size)) for x, y in points]

    def shape(color, *points):
        pygame.draw.polygon(frame, color, at(*points))

    def ball(color, x, y, r):
        pygame.draw.circle(frame, color, at((x, y))[0], round(r * size))

    def bend(*points):
        """Nối ba điểm một thành đường cong mềm."""
        return [spot for a, b, c in zip(points[::2], points[1::2], points[2::2]) for _t, *spot in curve(a, b, c, 12)]

    gold, amber, steel, dark, white = (255, 206, 48), (232, 118, 24), (166, 180, 206), (50, 52, 68), (252, 253, 255)
    # cán
    shape((38, 62, 122), (-1.6, -12), (1.6, -12), (1.6, 13), (-1.6, 13))
    shape((98, 142, 214), (-1.6, -12), (-0.4, -12), (-0.4, 13), (-1.6, 13))
    for y in (-9, 7):
        shape(gold, (-1.8, y), (1.8, y), (1.8, y + 3), (-1.8, y + 3))
    ball(gold, 0, 13, 2.9)
    ball((226, 34, 40), 0, 13, 1.9)
    # lưỡi: gai ở sống, thân tối, dải trắng ở phía sắc
    shape(steel, (2, -46), (8.5, -50.5), (6, -42), (3, -40))
    shape(steel, (3, -38), (9.5, -42), (7, -33), (3, -31))
    edge = bend((-3, -23), (-5, -28), (-6.6, -33), (-9.4, -43), (-3, -50), (0, -53), (5, -55))
    back = bend((5, -55), (2.5, -51), (3.6, -46), (5.4, -38), (4, -23))
    shape(white, *edge, *back)
    shape(steel, *[(x + 3.2, y + 0.6) for x, y in edge[:-6]], (3, -49.5), *back[12:])
    shape(dark, *[(x + 4.4, y + 0.9) for x, y in edge[:-9]], (2.4, -47.5), *back[14:])
    # rồng vàng uốn trên thân đao
    body = bend((1.6, -26), (4.2, -29.5), (0.6, -33), (-2.6, -36.5), (0.8, -39.5), (3, -42), (0, -45))
    for x, y in body:
        ball(gold, x, y, 1.25)
    ball(gold, 0, -45, 1.7)
    # đầu rồng ngậm lưỡi, bên dưới là quả cầu vàng
    ball(gold, 0, -13.5, 3.9)
    ball((255, 240, 170), -1.2, -14.8, 1.5)
    shape(amber, (-3.4, -16), (-5.4, -20), (-4.6, -26.5), (-1.6, -23.6), (2, -23.6), (6, -28), (6.2, -20), (3.6, -16))
    shape(gold, (-2.6, -17.4), (-4.2, -20.2), (-3.8, -24.4), (-1.2, -22), (2, -22), (4.8, -25.2), (4.8, -20.4), (2.6, -17.4))
    ball((60, 20, 30), 0.3, -19.8, 1.9)
    ball((240, 40, 44), 0.3, -19.8, 1.25)
    return frame


def dao(angle: float, size: float = 4):
    """Đao đã xoay và kẻ viền, chỗ nắm nằm giữa ảnh. Mỗi điểm lấy màu chiếm nhiều nhất chứ không pha trộn nên mép luôn sắc."""
    half = 64
    box = new(half * 8, half * 8)
    box.blit(dao_master(size), [round(half * 4 - spot * size) for spot in DAO_GRIP])
    turned = pygame.transform.rotate(box, angle - 90)
    room, out = new(half * 8, half * 8), new(half * 2, half * 2)
    room.blit(turned, turned.get_rect(center=(half * 4, half * 4)))
    for x in range(half * 2):
        for y in range(half * 2):
            spots = [color for i in range(4) for j in range(4) if (color := tuple(room.get_at((x * 4 + i, y * 4 + j))))[3]]
            if len(spots) >= 8:
                out.set_at((x, y), max(spots, key=spots.count))
    return outline(out)


def _dao_icon():
    picture = dao(48, 3.3)
    return picture.subsurface(picture.get_bounding_rect()).copy()


def _held(key: str):
    """Kiếm cầm lúc đứng, đi, trong khung nhân vật 64x84."""
    frame = new(64, 84)
    turned = dao(HOLD) if key == "weapon_dao_thanh_long" else rot(sword(key), GRIP, HOLD - 90, 3)
    frame.blit(turned, turned.get_rect(center=HAND))
    return frame


# ------------------------------------------------------------ cung (bụng cung quay về bên trái, tâm là tay nắm)
BOWS = {"weapon_cung": ((124, 86, 40), (206, 160, 84), (196, 60, 52)), "weapon_cung_hoa_long": ((146, 30, 26), (240, 88, 44), (255, 214, 92))}
BOW_HOLD = (33, 32)


def bow(key: str, pull: float = 0.0, arrow: bool = True):
    """(ảnh, khoảng cách từ tay nắm tới chỗ kéo dây). `pull`: 0 là dây thẳng, 1 là giương hết cỡ."""
    dark, light, wrap = BOWS.get(key, BOWS["weapon_cung"])
    fiery = key == "weapon_cung_hoa_long"
    frame, cx, cy, bend, reach = new(80, 64), 36, 32, pull * 5, 22 if fiery else 19
    tips = ((cx + 6 + bend, cy - reach + bend * 0.5), (cx + 6 + bend, cy + reach - bend * 0.5))
    points = [(x, y) for _t, x, y in curve(tips[0], (cx - 13, cy), tips[1], 24)]
    for a, b in zip(points, points[1:]):
        pygame.draw.line(frame, dark, a, b, 4 if fiery else 3)
    for a, b in list(zip(points, points[1:]))[3:-3]:
        pygame.draw.line(frame, light, (a[0] - 1, a[1]), (b[0] - 1, b[1]))
    if fiery:                                          # hai đầu cung là đầu rồng vàng, mắt trắng
        for (x, y), side in zip(tips, (-1, 1)):
            poly(frame, wrap, (x - 4, y), (x + 1, y + side * 5), (x + 7, y + side * 3), (x + 4, y - side * 1), (x + 1, y - side * 2))
            rect(frame, WHITE, round(x), round(y + side * 1), 1, 1)
        for x, y in points[6:-5:4]:
            rect(frame, wrap, round(x) - 1, round(y), 2, 1)
    rect(frame, wrap, cx - 5, cy - 4, 4, 8)
    out = outline(frame)
    nock = (cx + 7 + pull * 15, cy)
    for tip in tips:
        pygame.draw.line(out, (255, 236, 170) if fiery else (250, 246, 230), tip, nock)
    if arrow:
        out.blit(arrow_sprite(fiery), (nock[0] - 26, cy - 4))
    return out, nock[0] - BOW_HOLD[0]


def strung(picture, key: str, pull: float = 0.0, arrow: bool = True):
    """Cung có sẵn hình: giữ nguyên thân cung, chỉ căng dây theo tay kéo. Chỗ nắm nằm ở BOW_HOLD như `bow`."""
    grip, tips, color = STRUNG[key]
    frame, dx, dy = new(80, 64), BOW_HOLD[0] - grip[0], BOW_HOLD[1] - grip[1]
    frame.blit(picture, (dx, dy))
    nock = (tips[0][0] + dx + (2 + pull * 15 if pull > 0.05 else 0), BOW_HOLD[1])
    for x, y in tips:
        pygame.draw.line(frame, color, (x + dx, y + dy), nock)
    if arrow:
        frame.blit(arrow_sprite(), (nock[0] - 26, BOW_HOLD[1] - 4))
    return frame


def arrow_sprite(fiery: bool = False):
    """Mũi tên bay sang trái, đầu nhọn ở (1, 4)."""
    frame = new(28, 9)
    line(frame, (255, 150, 60) if fiery else (226, 196, 120), 5, 4, 26, 4)
    poly(frame, (255, 246, 190) if fiery else (236, 242, 250), (1, 4), (7, 2), (7, 6))
    for x in (22, 24, 26):
        for y in (1, 7):
            line(frame, (255, 196, 60) if fiery else (226, 70, 60), x, 4, x + 1, y)
    return outline(frame, (110, 26, 20) if fiery else INK)


def _held_bow():
    frame = new(64, 84)
    turned = rot(bow("weapon_cung_hoa_long", 0, False)[0], BOW_HOLD, -8, 3)
    frame.blit(turned, turned.get_rect(center=(HAND[0] - 2, HAND[1] - 4)))
    return frame


# ------------------------------------------------------------ rồng
def dragon_head(tone=FIRE):
    """Đầu rồng nhìn sang phải, tâm cổ ở (17, 13)."""
    head = new(34, 26)
    poly(head, tone[0], (4, 6), (16, 2), (31, 9), (33, 13), (22, 15), (31, 19), (18, 24), (4, 20))
    poly(head, tone[1], (6, 8), (16, 5), (29, 10), (20, 13), (28, 18), (17, 21), (6, 18))
    for spots in (((12, 6), (2, 0), (9, 9)), ((12, 20), (2, 25), (9, 17))):
        poly(head, tone[2], *spots)
    rect(head, INK, 17, 7, 4, 3)
    rect(head, WHITE, 19, 7, 1, 1)
    return outline(head, mix(tone[0], INK, 0.6))


# ------------------------------------------------------------ biểu tượng 24x24
def _icon_bow():
    frame = rot(bow("weapon_cung_hoa_long", 0.25)[0], BOW_HOLD, 40, 3)
    return frame.subsurface(frame.get_bounding_rect()).copy()


def _icon_blade(key: str):
    if key == "weapon_dao_thanh_long":
        return _dao_icon()
    frame = rot(sword(key), GRIP, -45, 3)
    return frame.subsurface(frame.get_bounding_rect()).copy()


def _badge(top, bottom):
    frame = new(28, 28)
    pygame.draw.rect(frame, bottom, (1, 1, 26, 26), border_radius=5)
    pygame.draw.rect(frame, top, (1, 1, 26, 15), border_radius=5)
    for y in range(12, 20):
        line(frame, mix(top, bottom, (y - 11) / 8), 1, y, 26, y)
    return frame


def art_icon(key: str):
    """Hình của một chiêu trên nút bấm và trong bảng Võ công."""
    blue, red, green, gold = ((58, 122, 196), (24, 52, 108)), ((206, 78, 44), (96, 24, 30)), ((86, 160, 92), (26, 78, 62)), ((222, 156, 58), (120, 58, 30))
    frame = _badge(*{"ban_nguyet": blue, "bao_la_tre": green, "thanh_long": blue, "xuyen_van": blue, "mua_ten": blue, "hoa_long": red, "khinh_cong": green}.get(key, gold))
    if key == "ban_nguyet":
        for color, grow in (((130, 206, 255), 0), (WHITE, 2)):
            outer = [(9 + 13 * math.cos(a / 10), 14 + 11 * math.sin(a / 10)) for a in range(-13, 14)]
            inner = [(6 + (11 + grow) * math.cos(a / 10), 14 + 11 * math.sin(a / 10)) for a in range(13, -14, -1)]
            poly(frame, color, *outer, *inner)
    elif key == "bao_la_tre":
        for size in (11, 7, 3):
            pygame.draw.arc(frame, (232, 255, 226), (14 - size, 14 - size * 0.8, size * 2, size * 1.6), size, size + 4.6, 2)
        for x, y in ((4, 7), (21, 9), (6, 20), (20, 21)):
            poly(frame, (190, 236, 110), (x - 2, y), (x + 1, y - 2), (x + 4, y), (x + 1, y + 2))
    elif key in ("thanh_long", "hoa_long"):
        head = dragon_head(JADE if key == "thanh_long" else FIRE)
        frame.blit(pygame.transform.scale(head, (28, 22)), (0, 3))
    elif key == "xuyen_van":
        for x in (7, 13):
            ellipse_ring(frame, (150, 226, 255), x, 14, 3, 8)
        line(frame, WHITE, 3, 14, 20, 14, 2)
        poly(frame, WHITE, (25, 14), (18, 10), (18, 18))
    elif key == "mua_ten":
        for x, y in ((6, 4), (14, 8), (22, 3)):
            line(frame, (232, 214, 160), x, y, x - 2, y + 11, 2)
            poly(frame, WHITE, (x - 3, y + 16), (x - 5, y + 10), (x + 1, y + 11))
            line(frame, (240, 96, 80), x - 1, y, x + 2, y + 2)
    elif key == "khinh_cong":
        for y, long in ((8, 9), (13, 12), (18, 8)):
            line(frame, (214, 250, 232), 3, y, 3 + long, y, 2)
        poly(frame, (238, 252, 214), (13, 6), (19, 6), (20, 13), (26, 17), (24, 21), (14, 19))
        poly(frame, (170, 220, 96), (10, 24), (17, 21), (25, 24), (17, 26))
    else:
        for angle in range(0, 360, 45):
            a = math.radians(angle)
            line(frame, (255, 236, 150), 14 + 9 * math.cos(a), 14 + 9 * math.sin(a), 14 + 13 * math.cos(a), 14 + 13 * math.sin(a), 2)
        volume(frame, lambda s, c: pygame.draw.rect(s, c, (7, 8, 14, 13), border_radius=4), ((214, 140, 86), (255, 214, 164), (255, 242, 214)), ((-1, -1), (-4, -5)))
        for x in (10, 14, 18):
            line(frame, (190, 116, 72), x, 9, x, 14)
    pygame.draw.rect(frame, INK, (0, 0, 28, 28), 2, border_radius=6)
    return frame


def ellipse_ring(frame, color, x, y, wide, tall):
    pygame.draw.ellipse(frame, color, (x - wide, y - tall, wide * 2, tall * 2), 2)


def bi_kip():
    """Trang bí kíp: tờ giấy cũ vẽ thế võ, đóng triện đỏ."""
    frame = new(24, 24)
    volume(frame, lambda s, c: poly(s, c, (5, 2), (19, 3), (18, 21), (4, 20)), ((190, 146, 84), (244, 224, 168), (255, 248, 214)), ((-1, -1), (-4, -6)))
    ellipse(frame, (70, 44, 36), 10, 5, 4, 4)
    for spots in ((11, 9, 11, 14), (11, 10, 7, 12), (11, 10, 16, 8), (11, 14, 8, 18), (11, 14, 15, 17)):
        line(frame, (70, 44, 36), *spots)
    rect(frame, (206, 46, 44), 14, 17, 3, 3)
    return outline(frame)


ARTS = ("ban_nguyet", "bao_la_tre", "thanh_long", "xuyen_van", "mua_ten", "hoa_long", "khinh_cong", "tuy_quyen")


def build() -> dict:
    """Đường dẫn trong assets/ -> hàm vẽ. `arms/` là hình thẳng đứng dùng để xoay khi chém."""
    out = {"characters/weapon/weapon_cung_hoa_long": _held_bow, "items/weapon_cung_hoa_long": _icon_bow, "items/bi_kip": bi_kip}
    out["arms/dao_thanh_long"] = dao_master
    for key in SWORDS:
        out[f"arms/{key}"] = lambda a=key: sword(a)
    for key in (*SWORDS, "weapon_dao_thanh_long"):
        out[f"characters/weapon/{key}"] = lambda a=key: _held(a)
        out[f"items/{key}"] = lambda a=key: _icon_blade(a)
    for key in ARTS:
        out[f"ui/art_{key}"] = lambda a=key: art_icon(a)
    return out
