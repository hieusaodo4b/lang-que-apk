"""Sân đấu nhìn từ phía bộ luật: đi được ở đâu, vướng gì, quái ở chỗ nào. Không có hình ảnh, không cần pygame.

Số liệu mặc định phải khớp với bản đồ gốc của client (client/maps.py), có bài kiểm thử so hai bên. Chơi một mình mà có
chỉnh vị trí bằng F3 thì client đưa sân đã chỉnh sang (Session.chart); máy chủ thì dùng sân của chính nó.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

from . import data, labyrinth

SAFE_ZONE = 150                               # quái không đuổi người chơi vào sát cổng
LEASH = 190                                   # đuổi quá xa tổ thì bỏ cuộc
CORNER = 3                                    # đi sượt qua góc vật cản chừng này pixel thì vẫn cho qua
CELL = 16                                     # tìm đường trên lưới ô vuông cỡ này


@dataclass
class Field:
    id: str
    spawn: tuple
    walk: tuple                               # vùng đi lại được (x, y, rộng, cao)
    blocks: tuple                             # những ô chắn đường (x, y, rộng, cao)
    homes: tuple                              # tổ của từng con quái, cùng thứ tự với data.Ground.foes
    sizes: dict = field(default_factory=dict)  # quái thứ mấy -> cỡ theo phần trăm, thiếu là 100
    safe_x: float = -1
    leash: float = 10 ** 6
    walls: tuple = ()                         # tường che cả tầm nhìn lẫn tên bay (x, y, rộng, cao), chỉ Mê Cung có
    near: dict = field(default_factory=dict, compare=False, repr=False)      # ô vuông 64 pixel -> những vật cản chạm tới nó, tính dần khi cần
    open: dict = field(default_factory=dict, compare=False, repr=False)      # ô CELL pixel -> có trống không, tính dần khi cần

    def blocked(self, x: float, y: float, slack: float = 0) -> bool:
        left, top, wide, high = self.walk
        if not (left <= x < left + wide and top <= y < top + high):
            return True
        cell = x // 64, y // 64
        if cell not in self.near:
            cx, cy = cell[0] * 64, cell[1] * 64
            self.near[cell] = [block for block in self.blocks if block[0] < cx + 64 and block[0] + block[2] > cx and block[1] < cy + 64 and block[1] + block[3] > cy]
        return any(bx + slack <= x < bx + bw - slack and by + slack <= y < by + bh - slack for bx, by, bw, bh in self.near[cell])

    def clear(self, a, b, slack: float = CORNER) -> bool:
        """Đi thẳng từ a tới b không xuyên qua vật cản nào. `slack`: cho cắt góc bao nhiêu; quái và bạn máy thì -1, để khỏi cạ góc tường rồi đứng khựng."""
        count = int(math.dist(a, b) // 6)
        return not any(self.blocked(a[0] + (b[0] - a[0]) * i / (count + 1), a[1] + (b[1] - a[1]) * i / (count + 1), slack) for i in range(1, count + 1))

    # -------------------------------------------------- tường và tìm đường
    def _enter(self, a, b) -> float | None:
        """Đi từ a tới b thì chạm bức tường đầu tiên ở quãng nào (0 tới 1), None là không chạm."""
        (x, y), best = a, None
        dx, dy = b[0] - x, b[1] - y
        for left, top, wide, high in self.walls:
            enter, out = 0.0, 1.0
            for start, way, low, far in ((x, dx, left, left + wide), (y, dy, top, top + high)):
                if way == 0:
                    if not low <= start < far:
                        break
                else:
                    one, two = (low - start) / way, (far - start) / way
                    enter, out = max(enter, min(one, two)), min(out, max(one, two))
                    if enter > out:
                        break
            else:
                if best is None or enter < best:
                    best = enter
        return best

    def sees(self, a, b) -> bool:
        """Từ a nhìn thẳng tới b có bị tường che không."""
        return not self.walls or self._enter(a, b) is None

    def until_wall(self, x: float, y: float, aim, far: float) -> float:
        """Bay từ (x, y) theo hướng `aim` thì được bao xa trước khi đụng tường, tối đa `far`."""
        part = self._enter((x, y), (x + aim[0] * far, y + aim[1] * far))
        return far if part is None else far * part

    def free(self, cell) -> bool:
        """Cả ô vuông này có đi lại được không."""
        if cell not in self.open:
            x, y, (left, top, wide, high) = cell[0] * CELL, cell[1] * CELL, self.walk
            self.open[cell] = left <= x and x + CELL <= left + wide and top <= y and y + CELL <= top + high and not any(
                bx < x + CELL and bx + bw > x and by < y + CELL and by + bh > y for bx, by, bw, bh in self.blocks)
        return self.open[cell]

    def _close(self, spot):
        """Ô trống gần điểm này nhất."""
        cell = int(spot[0] // CELL), int(spot[1] // CELL)
        for far in range(8):
            ring = [(cell[0] + dx, cell[1] + dy) for dx in range(-far, far + 1) for dy in range(-far, far + 1) if max(abs(dx), abs(dy)) == far]
            if found := [spot for spot in ring if self.free(spot)]:
                return min(found, key=lambda spot: math.dist(spot, cell))
        return None

    def path(self, start, goal) -> list[tuple[float, float]]:
        """Những điểm phải đi qua để tới `goal` mà không vướng gì; rỗng là không có đường."""
        first, last = self._close(start), self._close(goal)
        if first is None or last is None:
            return []
        queue, came, cost = [(0.0, first)], {first: None}, {first: 0.0}
        while queue:
            _guess, cell = heapq.heappop(queue)
            if cell == last:
                break
            for dx, dy, far in ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
                step = cell[0] + dx, cell[1] + dy
                total = cost[cell] + far
                if total < cost.get(step, 1e9) and self.free(step) and (far == 1.0 or self.free((cell[0] + dx, cell[1])) and self.free((cell[0], cell[1] + dy))):
                    cost[step], came[step] = total, cell
                    heapq.heappush(queue, (total + math.dist(step, last), step))
        if last not in came:
            return []
        points, cell = [goal], last
        while cell is not None:
            points.append(((cell[0] + 0.5) * CELL, (cell[1] + 0.5) * CELL))
            cell = came[cell]
        points.reverse()
        found, here = [], start                           # bỏ những điểm giữa đường mà đi thẳng qua được
        for index, point in enumerate(points):
            if index + 1 == len(points) or not self.clear(here, points[index + 1], -1):
                found.append(point)
                here = point
        return found


def _floor(map_id: str, *blocks) -> Field:
    """Một trong năm tầng đầu của Tàng Kinh Các, cùng một khung phòng (client/tower_maps.py). Ô chắn đầu tiên là tấm bảng."""
    return Field(map_id, (72, 190), (10, 106, 620, 164), ((26, 241, 16, 9), *blocks),
                 ((212, 150), (262, 232), (346, 142), (404, 236), (300, 190), (452, 160), (496, 226), (524, 176)))


def _hall(map_id: str, homes: tuple, *blocks) -> Field:
    """Từ tầng 6 trở lên phòng rộng hơn (client/heaven_maps.py)."""
    return Field(map_id, (72, 226), (10, 118, 740, 200), ((22, 259, 16, 9), *blocks), homes)


# ------------------------------------------------------------ Đấu Trường: đài đá giữa hồ, client/arena_map.py vẽ theo đúng những hình này
RIM = 22                                      # bờ đài (lan can) dày bao nhiêu
LAKE = ((-10, 250), (40, 262), (90, 246), (188, 248), (204, 266), (262, 274), (330, 258), (358, 214), (374, 186), (392, 150), (402, 112), (446, 92),
        (500, 84), (660, 84), (742, 86), (764, 98), (806, 112), (826, 150), (858, 206), (900, 240), (946, 262), (996, 292), (996, 392), (946, 446),
        (902, 464), (858, 500), (804, 526), (714, 540), (692, 572), (500, 580), (446, 550), (384, 536), (330, 474), (294, 428), (258, 394), (188, 376), (-10, 380))
BRIDGES = ((556, 72, 88, 120), (556, 448, 88, 154), (800, 296, 204, 80), (96, 232, 88, 156))      # cầu đá bắc, nam, đông và cầu gỗ phía tây
STANDS = (((154, 146), (274, 84), (370, 178), (250, 240)), ((1070, 146), (950, 84), (854, 178), (974, 240)))      # hai khán đài gỗ


def ring_half(y: float, grow: float = 0) -> float:
    """Ở hàng y, mặt sàn đấu (nới ra `grow`) rộng sang mỗi bên bao nhiêu tính từ giữa; 0 là ngoài sàn."""
    left, top, wide, high = data.BOUT_RING
    part = abs(y - top - high / 2) / (high / 2 + grow)
    return (wide / 2 + grow) * (1 - part ** 3) ** (1 / 3) if part < 1 else 0.0


def _within(shape, x: float, y: float) -> bool:
    """Điểm này có nằm trong đa giác không."""
    inside = False
    for (x1, y1), (x2, y2) in zip(shape, (*shape[1:], shape[0])):
        if (y1 > y) != (y2 > y) and x < x1 + (x2 - x1) * (y - y1) / (y2 - y1):
            inside = not inside
    return inside


def _lake() -> tuple:
    """Hồ nước, bờ đài và khán đài thành từng ô chắn đường; hàng dưới giống hàng trên thì gộp lại."""
    middle, rows = data.BOUT_RING[0] + data.BOUT_RING[2] / 2, {}
    for y in range(80, 584, 8):
        spans, begun = [], None
        for x in range(0, 1204, 4):
            cx, cy = x + 2, y + 4
            wet = _within(LAKE, cx, cy) and not any(bx <= cx < bx + bw and by <= cy < by + bh for bx, by, bw, bh in BRIDGES)
            shut = x < 1200 and abs(cx - middle) >= ring_half(cy) and (wet or abs(cx - middle) < ring_half(cy, RIM) or any(_within(stand, cx, cy) for stand in STANDS))
            if shut and begun is None:
                begun = x
            elif not shut and begun is not None:
                spans.append((begun, x - begun))
                begun = None
        rows[y] = spans
    blocks, open_ = [], {}
    for y in (*rows, 584):
        spans = rows.get(y, [])
        for span in [span for span in open_ if span not in spans]:
            top = open_.pop(span)
            blocks.append((span[0], top, span[1], y - top))
        for span in spans:
            open_.setdefault(span, y)
    return tuple(blocks)


LAKE_BLOCKS = _lake()


def _maze(map_id: str, plan: labyrinth.Plan) -> Field:
    return Field(map_id, plan.spawn, plan.walk, plan.blocks, plan.homes, walls=plan.walls)


def secret(kind: str, seed: int, floor: int) -> Field:
    """Sân của một mê cung bí ẩn, dựng từ hạt giống."""
    return _maze(data.SECRET_MAP, labyrinth.secret(kind, seed, floor))


FIELDS = {
    # ba khu yên bình, chỉ dùng khi có người bật PK; số liệu lấy lúc làng chưa dựng lại
    "farm": Field("farm", (150, 346), (8, 108, 1256, 284), (
        (34, 113, 20, 10), (666, 89, 20, 10), (502, 303, 20, 10), (184, 148, 84, 33), (596, 122, 72, 29), (553, 190, 38, 17), (440, 275, 20, 7), (252, 292, 20, 9),
        (66, 311, 16, 10), (742, 107, 20, 10), (760, 338, 32, 13), (1227, 332, 42, 19), (589, 187, 34, 10), (555, 296, 36, 8), (552, 304, 44, 8), (546, 312, 60, 8),
        (528, 320, 101, 8), (508, 328, 144, 8), (483, 336, 194, 8), (460, 344, 240, 8), (446, 352, 270, 8), (435, 360, 295, 8), (430, 368, 305, 8), (426, 376, 316, 8),
        (424, 384, 320, 8), (423, 392, 324, 8), (-12, 178, 58, 100), (686, 178, 56, 100), (768, 106, 488, 214)), ()),
    "orchard": Field("orchard", (230, 240), (8, 112, 704, 202), (
        (6, 79, 20, 10), (196, 71, 20, 10), (34, 100, 140, 27), (190, 122, 28, 13), (9, 124, 42, 19), (442, 200, 20, 9), (66, 285, 36, 12), (672, 288, 32, 19),
        (636, 284, 32, 19), (259, 111, 26, 10), (313, 79, 26, 10), (367, 113, 26, 10), (427, 77, 26, 10), (485, 115, 26, 10), (543, 79, 26, 10), (601, 111, 26, 10),
        (663, 79, 26, 10), (305, 187, 26, 10), (567, 197, 26, 10), (318, 252, 32, 11), (548, 252, 32, 11)),
        ((350, 272), (520, 268), (634, 256))),
    "dojo": Field("dojo", (400, 214), (8, 112, 704, 202), (
        (8, 75, 20, 10), (64, 67, 20, 10), (224, 73, 20, 10), (602, 71, 20, 10), (692, 79, 20, 10), (143, 76, 42, 15), (519, 74, 42, 15), (641, 76, 42, 15),
        (392, 102, 108, 21), (289, 93, 72, 29), (473, 157, 20, 9), (546, 290, 20, 9), (196, 154, 80, 13), (506, 118, 92, 23), (62, 288, 36, 11), (587, 141, 34, 10),
        (65, 198, 38, 9), (377, 132, 38, 9), (501, 282, 38, 9), (628, 201, 24, 10)), ()),
    # Đấu Trường: người trên sàn và khán giả không qua lại được vì bờ đài chắn cả ba cây cầu
    "dautruong": Field("dautruong", (600, 636), (8, 56, 1184, 608), (
        (432, 603, 16, 10), (488, 590, 20, 9), (1012, 277, 56, 12), (1012, 409, 56, 12), (155, 591, 30, 12), (1117, 195, 30, 12), (61, 211, 22, 12), (195, 227, 22, 12), (527, 613, 22, 12),
        (651, 613, 22, 12), (1161, 289, 22, 12), (1161, 409, 22, 12), (917, 595, 50, 12), (15, 119, 50, 12), (704, 601, 44, 12), (283, 549, 34, 12), (1053, 549, 34, 12), (326, 523, 52, 12),
        (820, 525, 52, 12), (946, 445, 52, 12), (812, 95, 52, 12),
        *LAKE_BLOCKS), ()),
    "bamboo": Field(
        "bamboo", (109, 260), (8, 110, 824, 246),
        ((49, 116, 42, 15), (175, 110, 42, 15), (319, 114, 42, 15), (449, 104, 42, 15), (579, 110, 42, 15), (785, 136, 42, 15),
         (169, 204, 42, 15), (365, 196, 42, 15), (479, 304, 42, 15), (241, 332, 42, 15), (659, 336, 42, 15),      # bụi tre
         (111, 321, 34, 10), (407, 147, 34, 10), (429, 291, 34, 10), (773, 329, 34, 10),                          # tảng đá
         (44, 231, 16, 10), (691, 138, 78, 35)),                                                                 # bảng, chuồng gà
        ((262, 176), (300, 280), (380, 256), (196, 348), (330, 348), (478, 172), (452, 250), (556, 252), (596, 346), (624, 172), (728, 238)),
        safe_x=SAFE_ZONE, leash=LEASH),
    "tower1": _floor("tower1", (9, 119, 22, 10), (241, 109, 30, 10), (485, 109, 30, 10)),
    "tower2": _floor("tower2", (85, 109, 22, 10), (221, 105, 22, 10), (357, 105, 22, 10), (489, 109, 22, 10), (289, 247, 22, 10), (109, 247, 22, 10), (459, 249, 22, 10),
                     (149, 109, 22, 10), (415, 109, 30, 10)),
    "tower3": _floor("tower3", (68, 107, 56, 10), (132, 107, 56, 10), (260, 107, 56, 10), (324, 107, 56, 10), (452, 107, 56, 10), (215, 111, 22, 10), (409, 113, 22, 10),
                     (159, 253, 22, 10), (329, 249, 22, 10), (525, 111, 22, 10)),
    "tower4": _floor("tower4", (86, 111, 52, 10), (358, 111, 52, 10), (206, 113, 36, 10), (282, 113, 36, 10), (478, 113, 36, 10), (145, 245, 22, 10)),
    "tower5": _floor("tower5", (502, 116, 48, 20), (139, 131, 22, 10), (379, 131, 22, 10), (36, 107, 56, 10), (242, 107, 56, 10), (185, 109, 30, 10), (455, 109, 30, 10),
                     (312, 113, 36, 10), (611, 119, 22, 10), (119, 253, 22, 10)),
    "tower6": _hall("tower6", ((240, 200), (320, 240), (440, 200), (480, 270), (370, 300), (540, 200), (670, 250), (650, 190)),
                    (136, 167, 28, 10), (358, 143, 28, 10), (576, 287, 28, 10), (226, 271, 48, 10), (43, 281, 34, 10), (621, 119, 30, 10)),
    "tower7": _hall("tower7", ((230, 180), (310, 240), (420, 190), (460, 290), (380, 230), (550, 240), (650, 170), (590, 200)),
                    (125, 181, 50, 10), (245, 303, 50, 10), (475, 171, 50, 10), (585, 297, 50, 10), (86, 293, 20, 10), (370, 133, 20, 10), (720, 201, 20, 10)),
    "tower8": _hall("tower8", ((230, 200), (290, 270), (440, 210), (480, 290), (380, 240), (550, 200), (640, 260), (600, 200)),
                    (324, 151, 112, 10), (136, 137, 68, 10), (556, 137, 68, 10), (255, 129, 30, 10), (475, 129, 30, 10), (59, 137, 22, 10), (679, 291, 22, 10)),
    **{map_id: _maze(map_id, labyrinth.floor(number)) for number, map_id in enumerate(data.MAZE_MAPS, 1)},
    "lair": Field("lair", (84, 190), (10, 112, 680, 196), (
        (26, 201, 16, 9), (187, 109, 18, 10), (395, 107, 18, 10), (617, 113, 18, 10), (280, 115, 40, 10), (540, 109, 40, 10), (657, 247, 22, 10), (201, 279, 22, 10),
        (113, 117, 34, 10), (645, 141, 34, 10), (355, 291, 34, 10), (17, 297, 34, 10)), ((500, 214),)),
    # Gò Ma và Phu Tử Trận: chỗ quái đứng do luật của phó bản chọn (dungeons.py)
    "goma": Field("goma", (640, 480), (24, 118, 1232, 718), (
        (682, 437, 16, 9), (194, 241, 52, 10), (394, 651, 52, 10), (874, 251, 52, 10), (1034, 641, 52, 10), (328, 311, 24, 10), (138, 611, 24, 10), (768, 691, 24, 10),
        (1118, 321, 24, 10), (488, 221, 24, 10), (988, 501, 24, 10), (248, 751, 24, 10), (818, 551, 24, 10), (101, 201, 18, 10), (731, 211, 18, 10), (1181, 551, 18, 10),
        (531, 791, 18, 10), (552, 411, 16, 10), (732, 511, 16, 10)), ()),
    "phutu": Field("phutu", (600, 540), (130, 224, 940, 466), (
        (412, 321, 16, 9), (576, 262, 48, 30), (136, 252, 48, 11), (226, 226, 48, 11), (310, 214, 60, 11), (836, 214, 48, 11), (926, 226, 48, 11), (1016, 252, 48, 11),
        (588, 240, 24, 11), (556, 290, 88, 11), (666, 282, 20, 11), (516, 286, 20, 11), (212, 390, 48, 11), (166, 460, 48, 11), (940, 390, 48, 11), (986, 460, 48, 11),
        (290, 594, 80, 11), (840, 594, 80, 11), (132, 630, 48, 11), (1020, 630, 48, 11)), ()),
}
