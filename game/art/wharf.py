"""Hình của Bến Thuyền và ba cửa hàng mới: xuồng chèo, ghe hàng, nhà sàn, lục bình, sạp hạt giống, sạp quần áo."""
from __future__ import annotations

from . import village
from .pen import INK, WHITE, ellipse, line, mix, new, outline, poly, ramp, rect, sheet, volume
from .world import BAMBOO, LEAF, STRAW, WOOD, _stall, _straw_roof

HULL = ((92, 54, 28), (156, 100, 52), (208, 152, 90))
SKIN = ((206, 140, 92), (248, 200, 150), (255, 228, 192))
FOOT = (40, 24)                         # chân người trong khung xuồng 80x36
HULLS = {"xuong_ba_la": ("props/xuong", FOOT), "ghe_tam_ban": ("props/tam_ban", (48, 25)),       # xuồng -> (tên ảnh, chân người trong ảnh)
         "vo_lai": ("props/vo_lai", (48, 25))}
GRIP = (36, 36)                         # chân người trong khung mái chèo 48x52


# ------------------------------------------------------------ xuồng chèo: nửa sau, nửa trước và mái chèo vẽ riêng để người ngồi lọt giữa
def rowboat_back():
    frame = new(80, 36)
    poly(frame, (84, 50, 32), (5, 10), (18, 6), (60, 7), (75, 11), (62, 19), (15, 18))
    line(frame, HULL[2], 3, 10, 18, 5, 2)
    line(frame, HULL[2], 18, 5, 60, 6, 2)
    line(frame, HULL[2], 60, 6, 76, 11, 2)
    for x in (22, 54):
        line(frame, HULL[1], x, 6, x + 2, 18, 4)
        line(frame, HULL[2], x - 1, 6, x + 1, 18)
    return outline(frame)


def rowboat_front():
    frame = new(80, 36)
    volume(frame, lambda s, c: poly(s, c, (2, 9), (15, 18), (62, 19), (77, 10), (66, 32), (17, 32)), HULL, ((0, -2), (0, -10)))
    line(frame, HULL[2], 3, 10, 15, 18, 2)
    line(frame, HULL[2], 15, 18, 62, 19, 2)
    line(frame, HULL[2], 62, 19, 76, 11, 2)
    line(frame, HULL[0], 14, 26, 67, 26)
    return outline(frame)


def tam_ban_back():
    """Ghe tam bản: dài hơn xuồng ba lá, mũi cong, có sạp gỗ và mắt ghe."""
    frame = new(104, 40)
    poly(frame, (92, 48, 34), (4, 9), (18, 6), (84, 6), (100, 9), (84, 20), (18, 19))
    for x in (30, 40, 50, 60, 70):                               # sạp gỗ lót giữa ghe
        line(frame, HULL[1], x, 9, x + 1, 18, 3)
    for points in ((2, 8, 18, 5), (18, 5, 84, 5), (84, 5, 101, 8)):
        line(frame, (240, 186, 84), *points, 2)
    return outline(frame)


def tam_ban_front():
    frame, red = new(104, 40), ((116, 34, 30), (186, 62, 48), (236, 122, 88))
    volume(frame, lambda s, c: poly(s, c, (1, 7), (17, 19), (85, 20), (102, 8), (90, 35), (17, 35)), HULL, ((0, -2), (0, -11)))
    volume(frame, lambda s, c: poly(s, c, (1, 7), (17, 19), (16, 32), (8, 22)), red, ((0, -1), (-3, -5)))       # mũi và đuôi sơn đỏ
    volume(frame, lambda s, c: poly(s, c, (102, 8), (86, 20), (90, 32), (97, 22)), red, ((0, -1), (-3, -5)))
    for points in ((2, 8, 17, 19), (17, 19, 85, 20), (85, 20, 101, 9)):
        line(frame, (240, 186, 84), *points, 2)
    line(frame, HULL[0], 18, 28, 88, 28)
    ellipse(frame, WHITE, 19, 21, 9, 6)
    ellipse(frame, INK, 21, 22, 4, 4)
    return outline(frame)


def vo_lai_back():
    """Vỏ lãi: thân composite xanh trắng, máy đuôi tôm gắn phía sau."""
    frame, steel = new(104, 40), ((74, 84, 100), (136, 150, 168), (214, 224, 234))
    poly(frame, (52, 74, 96), (2, 6), (20, 7), (84, 8), (92, 11), (84, 20), (18, 19))
    for x in (34, 62):
        line(frame, (206, 220, 230), x, 9, x + 1, 18, 4)
    for points in ((1, 5, 20, 6), (20, 6, 84, 7), (84, 7, 93, 10)):
        line(frame, WHITE, *points, 2)
    line(frame, steel[1], 90, 14, 101, 26, 2)                    # trục chân vịt
    volume(frame, lambda s, c: rect(s, c, 78, 2, 13, 11), ((132, 30, 28), (214, 56, 46), (255, 130, 104)), ((-1, -1), (-4, -4)))
    rect(frame, steel[2], 80, 5, 6, 2)
    volume(frame, lambda s, c: rect(s, c, 81, 0, 6, 3), steel, ((0, -1), (-2, -1)))
    line(frame, steel[1], 78, 8, 68, 5, 2)                       # cần lái
    return outline(frame)


def vo_lai_front():
    frame, blue = new(104, 40), ((26, 76, 138), (48, 126, 204), (130, 196, 246))
    volume(frame, lambda s, c: poly(s, c, (0, 4), (18, 19), (86, 20), (94, 11), (92, 33), (20, 34)), ((150, 170, 188), (222, 232, 240), WHITE), ((0, -2), (0, -11)))
    volume(frame, lambda s, c: poly(s, c, (6, 13), (18, 24), (93, 25), (92, 33), (20, 34)), blue, ((0, -1), (0, -5)))
    for points in ((1, 5, 18, 19), (18, 19, 86, 20), (86, 20, 93, 12)):
        line(frame, WHITE, *points, 2)
    line(frame, (252, 206, 70), 16, 23, 92, 24)
    return outline(frame)


def trap_float():
    """Lợp tre thả dưới nước: chỉ thấy lưng lợp và cái phao đỏ buộc dây."""
    frame = new(40, 30)
    volume(frame, lambda s, c: ellipse(s, c, 3, 10, 27, 14), BAMBOO, ((-1, -1), (-3, -5)))
    for x in range(8, 28, 4):
        line(frame, BAMBOO[0], x, 11, x + 1, 22)
    line(frame, STRAW[2], 4, 16, 29, 16)
    ellipse(frame, (60, 40, 30), 3, 13, 6, 8)
    rect(frame, (0, 0, 0, 0), 0, 21, 40, 9)                      # phần chìm dưới nước
    line(frame, WHITE, 28, 15, 34, 8)
    volume(frame, lambda s, c: ellipse(s, c, 30, 11, 8, 8), ((150, 24, 28), (232, 56, 48), (255, 150, 120)), ((-1, -1), (-3, -3)))
    line(frame, WOOD[1], 34, 11, 34, 2)
    poly(frame, (255, 206, 62), (34, 1), (39, 4), (34, 7))
    return outline(frame)


def _oar(step: int):
    """Một nhịp chèo: mái chèo đưa từ trước ra sau."""
    frame, reach = new(48, 52), (18, 12, 6, 13)[step]
    line(frame, WOOD[1], 30, 10, reach + 4, 40, 2)
    line(frame, WOOD[2], 29, 10, reach + 3, 40)
    volume(frame, lambda s, c: poly(s, c, (reach + 2, 37), (reach + 7, 39), (reach + 3, 50), (reach - 2, 48)), WOOD, ((-1, 0), (-2, -1)))
    return outline(frame)


# ------------------------------------------------------------ ghe hàng bán đồ câu
def shop_boat():
    frame = new(140, 104)
    for x, top in ((112, 12), (118, 18), (124, 10)):             # cần câu dựng ở mũi ghe
        line(frame, (206, 166, 92), x, 74, x + 6, top)
        line(frame, (112, 74, 38), x, 74, x + 1, 60, 2)
        line(frame, WHITE, x + 6, top, x + 10, top + 16)
    rect(frame, (62, 40, 34), 30, 44, 72, 34)                    # khoang trong
    for x in (28, 64, 98):
        volume(frame, lambda s, c: rect(s, c, x, 40, 5, 40), (WOOD[0], (206, 164, 82), (242, 210, 132)), ((-1, 0), (-3, 0)))
    for y in (50, 53, 56):                                       # tấm lưới treo bên phải
        line(frame, (150, 196, 206), 72, y, 96, y)
    for x in range(72, 98, 4):
        line(frame, (150, 196, 206), x, 48, x, 62)
    volume(frame, lambda s, c: ellipse(s, c, 41, 50, 15, 14), SKIN, ((-1, -1), (-4, -4)))         # cô bán hàng đội nón lá
    volume(frame, lambda s, c: poly(s, c, (40, 63), (57, 63), (60, 76), (37, 76)), ramp((196, 74, 110)), ((-1, 0), (-6, 0)))
    volume(frame, lambda s, c: poly(s, c, (48, 41), (61, 54), (36, 54)), STRAW, ((-1, -1), (-6, -1)))
    rect(frame, INK, 44, 57, 2, 2)
    rect(frame, INK, 50, 57, 2, 2)
    line(frame, (188, 84, 78), 46, 61, 50, 61)
    volume(frame, lambda s, c: rect(s, c, 24, 72, 82, 8), (WOOD[0], (206, 164, 82), (242, 210, 132)), ((0, -2), (0, -5)))
    for x, bait in ((66, (226, 112, 128)), (78, (120, 190, 90)), (90, (250, 176, 62))):           # ba thùng mồi trên quầy
        volume(frame, lambda s, c: rect(s, c, x, 65, 10, 8), ((104, 116, 132), (166, 180, 196), (224, 234, 242)), ((-1, 0), (-5, 0)))
        ellipse(frame, bait, x + 1, 62, 8, 5)
    hull = new(140, 104)
    volume(hull, lambda s, c: poly(s, c, (2, 66), (20, 79), (118, 80), (138, 64), (124, 98), (18, 98)), HULL, ((0, -3), (0, -14)))
    line(hull, HULL[2], 3, 67, 20, 79, 2)
    line(hull, HULL[2], 20, 79, 118, 80, 2)
    line(hull, HULL[2], 118, 80, 137, 65, 2)
    for y in (86, 92):
        line(hull, HULL[0], 16, y, 126, y)
    for x in (13, 128):                                          # mắt ghe
        ellipse(hull, WHITE, x - 4, 80, 9, 7)
        ellipse(hull, (200, 48, 44), x - 2, 81, 5, 5)
        rect(hull, INK, x, 83, 2, 2)
    frame.blit(outline(hull), (0, 0))
    _straw_roof(frame, 16, 40, 18, 112, 16, 73)
    for x in (22, 100):                                          # đèn lồng hai bên
        volume(frame, lambda s, c: ellipse(s, c, x, 47, 9, 10), ((160, 24, 30), (232, 54, 48), (255, 150, 96)))
        rect(frame, (255, 214, 82), x + 3, 57, 2, 4)
    return outline(frame)


def stilt_house():
    """Nhà sàn mái lá đứng ở mép nước."""
    frame = new(108, 100)
    for x in (14, 38, 64, 88):
        volume(frame, lambda s, c: rect(s, c, x, 66, 5, 32), WOOD, ((-1, 0), (-3, 0)))
    line(frame, WOOD[0], 16, 90, 40, 74, 2)
    line(frame, WOOD[0], 90, 90, 66, 74, 2)
    wall = ((138, 98, 52), (196, 150, 88), (232, 194, 130))
    volume(frame, lambda s, c: rect(s, c, 14, 36, 80, 30), wall, ((-1, 0), (-76, 0)))
    for x in range(18, 94, 6):
        line(frame, wall[0], x, 38, x, 65)
    rect(frame, (54, 34, 32), 46, 42, 18, 24)                    # cửa ra vào, cửa sổ
    for x in (22, 74):
        rect(frame, WOOD[0], x, 44, 14, 12)
        rect(frame, (252, 214, 120), x + 2, 46, 10, 8)
        line(frame, WOOD[0], x + 6, 46, x + 6, 53, 2)
    volume(frame, lambda s, c: rect(s, c, 6, 64, 96, 6), WOOD, ((0, -1), (0, -4)))
    for x in range(8, 102, 12):                                  # lan can
        if not 42 < x < 66:
            line(frame, WOOD[2], x, 57, x, 64, 2)
    line(frame, WOOD[1], 6, 57, 42, 57, 2)
    line(frame, WOOD[1], 68, 57, 101, 57, 2)
    for y in (74, 81, 88, 95):                                   # thang xuống nước
        line(frame, WOOD[2], 50, y, 60, y, 2)
    line(frame, WOOD[1], 49, 68, 49, 98, 2)
    line(frame, WOOD[1], 60, 68, 60, 98, 2)
    _straw_roof(frame, 6, 34, 2, 106, 16, 91)
    return outline(frame)


def hyacinth():
    """Đám lục bình trôi, bông tím."""
    frame = new(46, 24)
    for x, y in ((2, 12), (12, 14), (22, 12), (31, 14), (8, 8), (18, 7), (28, 8)):
        volume(frame, lambda s, c: ellipse(s, c, x, y, 12, 8), LEAF, ((-1, -1), (-4, -3)))
    for x, y in ((14, 2), (27, 3), (36, 9)):
        volume(frame, lambda s, c: ellipse(s, c, x, y, 6, 8), ((110, 74, 170), (168, 128, 224), (222, 200, 255)), ((-1, -1), (-3, -3)))
        rect(frame, (255, 226, 96), x + 2, y + 3, 2, 1)
    return outline(frame, (20, 74, 60))


def stakes():
    """Cọc tre giăng lưới."""
    frame = new(56, 48)
    for y in range(12, 36, 4):
        line(frame, (206, 226, 226), 6, y, 48, y + 2)
    for x in range(8, 50, 5):
        line(frame, (206, 226, 226), x, 11, x - 1, 36)
    for x in range(8, 50, 10):                                   # phao lưới
        rect(frame, (236, 120, 60), x, 10, 3, 3)
    for x in (3, 48):
        volume(frame, lambda s, c: rect(s, c, x, 2, 5, 44), BAMBOO, ((-1, 0), (-3, 0)))
        for y in (14, 28):
            line(frame, BAMBOO[0], x, y, x + 4, y)
    return outline(frame)


# ------------------------------------------------------------ sạp mới ở Nông Trại và Bờ Sông
def seed_stall():
    base = _stall(True, edge=False)
    rect(base, (66, 42, 34), 13, 35, 50, 20)
    for x, color in ((14, (250, 214, 92)), (25, (236, 62, 46)), (43, (112, 180, 70)), (54, (240, 140, 40))):      # gói hạt treo trên vách
        rect(base, (234, 200, 140), x, 37, 9, 11)
        rect(base, (200, 74, 58), x, 37, 9, 2)
        ellipse(base, color, x + 2, 41, 5, 5)
    for x, color in ((12, (226, 168, 48)), (28, (152, 96, 60)), (46, (90, 160, 70))):                             # bao hạt mở miệng trên quầy
        volume(base, lambda s, c: ellipse(s, c, x, 48, 16, 12), ((176, 150, 104), (226, 206, 160), (250, 238, 206)))
        ellipse(base, color, x + 3, 47, 10, 5)
    for x in (4, 66):                                                                                             # chậu cây con hai bên
        volume(base, lambda s, c: poly(s, c, (x, 64), (x + 8, 64), (x + 7, 72), (x + 1, 72)), ramp((184, 98, 56)), ((-1, 0), (-4, 0)))
        line(base, LEAF[1], x + 4, 63, x + 4, 57)
        poly(base, LEAF[2], (x + 4, 58), (x - 1, 53), (x + 3, 54))
        poly(base, LEAF[1], (x + 4, 58), (x + 9, 53), (x + 5, 54))
    return outline(base)


def clothes_stall():
    base = _stall(True, edge=False)
    rect(base, (92, 58, 62), 13, 35, 50, 21)
    line(base, (236, 222, 180), 12, 37, 64, 37)
    for x, color in ((15, (214, 44, 52)), (31, (38, 166, 150)), (47, (134, 84, 176))):                            # ba chiếc áo dài treo sào
        cloth = ramp(color)
        volume(base, lambda s, c: (poly(s, c, (x + 3, 38), (x + 10, 38), (x + 11, 56), (x + 2, 56)),
                                   poly(s, c, (x, 40), (x + 4, 38), (x + 3, 46), (x - 1, 45)),
                                   poly(s, c, (x + 13, 40), (x + 9, 38), (x + 10, 46), (x + 14, 45))), cloth, ((-1, 0), (-5, 0)))
        rect(base, (252, 214, 104), x + 6, 41, 1, 9)
    volume(base, lambda s, c: rect(s, c, 12, 52, 18, 6), ramp((240, 138, 172)), ((0, -1), (0, -4)))              # vải gấp trên quầy
    volume(base, lambda s, c: rect(s, c, 14, 48, 15, 5), ramp((92, 150, 226)), ((0, -1), (0, -3)))
    volume(base, lambda s, c: poly(s, c, (55, 46), (66, 57), (44, 57)), STRAW, ((-1, -1), (-5, -1)))             # nón lá
    for x in (4, 66):
        volume(base, lambda s, c: ellipse(s, c, x, 38, 8, 9), ((166, 40, 100), (240, 100, 160), (255, 190, 214)))
        rect(base, (255, 214, 82), x + 3, 47, 2, 3)
    return outline(base)


def build() -> dict:
    """Đường dẫn trong assets/ -> hàm vẽ."""
    return {
        "props/xuong_sau": rowboat_back, "props/xuong_truoc": rowboat_front,
        "props/tam_ban_sau": tam_ban_back, "props/tam_ban_truoc": tam_ban_front,
        "props/vo_lai_sau": vo_lai_back, "props/vo_lai_truoc": vo_lai_front, "props/lop_tha": trap_float,
        "props/mai_cheo": lambda: sheet([_oar(step) for step in range(4)], 4),
        "buildings/ghe_hang": shop_boat, "buildings/nha_san": stilt_house,
        "buildings/shop_seed": seed_stall, "buildings/shop_clothes": clothes_stall,
        "props/luc_binh": hyacinth, "props/coc_luoi": stakes,
        "props/sign_wharf": lambda: village.sign("BẾN THUYỀN", "LÀNG QUÊ"),
    }
