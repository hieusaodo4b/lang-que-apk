"""Hình học của 12 tầng Mê Cung và mê cung bí ẩn: tường ở đâu, quái ở đâu, rương ở đâu. Không có hình ảnh, không cần pygame.

Bộ luật (core/field.py) lấy tường và chỗ đứng từ đây, máy người chơi (client/maze_maps.py) dựng cảnh từ đúng những số này.
Mỗi tầng vẽ bằng chữ trong PLANS, muốn đổi đường đi thì sửa thẳng ở đó. Mỗi ô rộng bốn chữ, cao hai dòng:
S chỗ bước vào, a quái nhỏ (4 con), B quái lớn (2 con), C boss, 1 và 2 là hai cổng. Cổng nào đúng do GameEngine giữ.
Hình chữ nhật ở đây đều là (x, y, rộng, cao).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from functools import lru_cache

from . import data

WIDE, DEEP, THICK, TOP = 88, 72, 24, 34       # lòng một ô (ngang, dọc), bề dày tường, bề cao tường trên cùng
PLANS = (
    """
+---+---+---+---+---+---+
| a     | 1           B |
+---+   +   +   +   +   +
|       | a         | 2 |
+   +   +---+---+   +---+
| S       a     |       |
+   +---+---+   +---+   +
|     a               B |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S     |     B | a   2 |
+---+   +   +   +   +   +
| a | a |       |   |   |
+   +   +   +   +   +   +
|           |           |
+   +   +   +---+---+   +
|         a | 1   B     |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S       a     | 2   a |
+---+---+---+   +   +   +
| B   1 | a     |       |
+   +   +   +   +---+   +
|       |           |   |
+   +---+---+   +   +   +
|     B           a     |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S |                 B |
+   +   +   +   +---+   +
|   | B |         a |   |
+   +   +   +   +   +   +
| a | 1 | a             |
+   +---+   +---+---+   +
|           | 2   a     |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S | 1               B |
+   +   +   +   +---+   +
|   | a             | 2 |
+   +---+   +   +   +---+
| a     |             B |
+---+   +---+---+---+   +
| a           a         |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S |           | 1   B |
+   +---+   +   +---+   +
|   |     a | B         |
+   +   +---+   +   +   +
| a |     a |           |
+   +---+   +   +   +   +
|           |     a   2 |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S | B               a |
+   +   +---+   +   +   +
|   | 1 | a     |       |
+   +---+   +   +   +   +
| a |           |   | 2 |
+   +   +   +   +   +   +
|       |         a | B |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S     |     1   B     |
+---+   +   +---+---+   +
|     a |         B     |
+   +---+---+   +   +   +
|   |               | 2 |
+   +   +---+   +   +   +
|     a | a           a |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
|   |                 B |
+   +   +---+   +   +   +
| S | B |               |
+   +   +   +---+   +   +
|   | 1 | a     |     a |
+   +---+---+   +   +   +
| a             | a   2 |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| a     |     B | 2   a |
+---+   +   +   +---+   +
| a |       |           |
+   +   +   +---+   +   +
|           | 1 |       |
+   +---+   +   +   +   +
| S       a | B         |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| 1   B         | a   2 |
+---+---+---+   +   +   +
|     a     |           |
+   +---+   +   +   +   +
| S     |   |           |
+---+   +   +   +   +   +
| a     |     a     | B |
+---+---+---+---+---+---+
""",
    """
+---+---+---+---+---+---+
| S |         a     | a |
+   +   +---+---+   +   +
|     a |     C         |
+---+---+   +   +   +   +
| 1           B         |
+   +   +   +---+---+   +
| B           2   a     |
+---+---+---+---+---+---+
""",
)
# đồ trang trí đứng sát tường của mỗi khu ba tầng: (ảnh, có chắn đường không)
DECOR = ((("tre_ma", True), ("goc_cay", True), ("nam_tim", False), ("khuc_go", True), ("tre_ma", True), ("cay_rung", True)),
         (("pha_le", True), ("da_than_bi", True), ("nam_tim", False), ("da_than_bi", True)),
         (("den_tru", True), ("thap_da", True), ("den_tru", True), ("ruong_kho", True)),
         (("pha_le", True), ("pha_le", True), ("ruong_kho", True)))
FEET = {"tre_ma": (15, 9), "goc_cay": (15, 9), "khuc_go": (36, 9), "cay_rung": (14, 9), "pha_le": (18, 10), "da_than_bi": (12, 9), "thap_da": (32, 12),
        "den_tru": (11, 9), "ruong_kho": (14, 9)}      # nửa bề ngang, bề sâu của ô chắn đường dưới chân


@dataclass(frozen=True)
class Plan:
    """Một mê cung đã dựng xong. Chỗ nào có người bước tới thì ghi (x, y, chỗ đứng)."""
    size: tuple
    spawn: tuple
    walk: tuple
    walls: tuple                              # chắn cả tầm nhìn lẫn tên bay
    blocks: tuple                             # tường nới ra một chút và chân đồ vật: chỉ chắn đường đi
    homes: tuple
    door: tuple                               # tấm bảng ở chỗ vào, ở mê cung bí ẩn là lối ra
    gates: tuple = ()
    chests: tuple = ()
    decor: tuple = ()                         # (ảnh, x, y, có chắn đường không)

    @property
    def busy(self) -> list:
        """Những chỗ đã có đồ vật hoặc quái, lối ẩn không giấu ở đó."""
        return [spot[2] for spot in (self.door, *self.gates, *self.chests)] + [(x, y) for _name, x, y, _solid in self.decor] + list(self.homes)


def foot(name: str, x: int, y: int) -> tuple | None:
    """Ô chắn đường dưới chân một món đồ."""
    half, deep = FEET.get(name, (0, 0))
    return (x - half, y - deep, half * 2, deep + 1) if half else None


def cell(column: int, row: int) -> tuple:
    """Lòng của một ô, chưa tính tường."""
    return THICK + column * (WIDE + THICK), TOP + row * (DEEP + THICK), WIDE, DEEP


def middle(spot, down: int) -> tuple:
    """Điểm giữa bề ngang của ô, cách mép trên `down`."""
    x, y, wide, _deep = cell(*spot)
    return x + wide // 2, y + down


def inside(rect, x: float, y: float) -> bool:
    return rect[0] <= x < rect[0] + rect[2] and rect[1] <= y < rect[1] + rect[3]


def read(plan: str) -> tuple[tuple, list, dict]:
    """(cỡ bản đồ, các khúc tường, chữ -> những ô có chữ đó)."""
    lines = plan.strip("\n").split("\n")
    columns, rows = len(lines[0]) // 4, len(lines) // 2
    size = (THICK + columns * (WIDE + THICK), TOP + rows * (DEEP + THICK))
    walls, marks = [], {}
    for row in range(rows + 1):
        high, y = (TOP, 0) if row == 0 else (THICK, TOP + row * (DEEP + THICK) - THICK)
        start = None
        for column in range(columns + 1):             # nối các khúc ngang liền nhau thành một
            solid = column < columns and lines[row * 2][column * 4 + 2] == "-"
            if solid and start is None:
                start = column
            elif not solid and start is not None:
                walls.append((start * (WIDE + THICK), y, (column - start) * (WIDE + THICK) + THICK, high))
                start = None
    for column in range(columns + 1):
        for row in range(rows):
            if lines[row * 2 + 1][column * 4] == "|":
                top = 0 if row == 0 else TOP + row * (DEEP + THICK) - THICK
                walls.append((column * (WIDE + THICK), top, THICK, cell(0, row)[1] + DEEP + THICK - top))
            if column < columns and lines[row * 2 + 1][column * 4 + 2] != " ":
                marks.setdefault(lines[row * 2 + 1][column * 4 + 2], []).append((column, row))
    return size, walls, marks


def _decor(zone: int, size, walls, taken, rng) -> tuple:
    """Đồ trang trí dựng sát tường phía trên của những ô trống, xen kẽ cho khỏi rối."""
    columns, rows, kinds = size[0] // (WIDE + THICK), (size[1] - TOP) // (DEEP + THICK), DECOR[zone]
    spots = [(column, row) for row in range(rows) for column in range(columns) if (column, row) not in taken
             and any(inside(wall, *middle((column, row), -4)) for wall in walls)]
    rng.shuffle(spots)
    found = []
    for index, spot in enumerate(spots[:7]):
        name, solid = kinds[index % len(kinds)]
        (left, top, wide, _deep), half = cell(*spot), FEET.get(name, (14, 0))[0]
        x = left + wide // 2 if half > 28 else rng.choice((left + half + 6, left + wide - half - 6))
        found.append((name, x, top + rng.randrange(12, 17), solid))
    return tuple(found)


def _finish(size, walls, own: list, decor, **more) -> Plan:
    """`own`: những ô chắn đường của tấm bảng, rương; chân đồ trang trí thì tự tính."""
    wide = [(x - 6, y, w + 12, h + 4) for x, y, w, h in walls]      # người không áp sát tường quá
    feet = [block for name, x, y, _solid in decor if (block := foot(name, x, y))]
    return Plan(size=size, walk=(THICK, TOP, size[0] - THICK * 2, size[1] - TOP - THICK), walls=tuple(walls), blocks=(*wide, *own, *feet), decor=decor, **more)


@lru_cache(None)
def floor(number: int) -> Plan:
    """Tầng `number` (1 tới 12) của Mê Cung."""
    size, walls, marks = read(PLANS[number - 1])
    x, y, _wide, _deep = cell(*marks["S"][0])
    decor = _decor((number - 1) // 3, size, walls, [spot for spots in marks.values() for spot in spots], random.Random(number))
    return _finish(size, walls, [(x + 6, y + 27, 16, 9)], decor, spawn=(x + 58, y + 48), door=(x + 14, y + 36, (x + 36, y + 42)),
                   gates=tuple((*middle(marks[gate][0], 58), middle(marks[gate][0], 62)) for gate in "12"),
                   homes=tuple(middle(place, 46) for kind in "aBC" for place in marks.get(kind, ())))


# ------------------------------------------------------------ mê cung bí ẩn
def carve(columns: int, rows: int, more: float, rng) -> dict:
    """Đục một mê cung: ô -> những ô đi thẳng sang được. `more`: phá thêm bao nhiêu phần tường còn lại cho có đường vòng."""
    ways = {(column, row): set() for column in range(columns) for row in range(rows)}

    def around(spot):
        return [other for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (other := (spot[0] + dx, spot[1] + dy)) in ways]

    def join(one, two):
        ways[one].add(two)
        ways[two].add(one)
    trail, seen = [(0, 0)], {(0, 0)}
    while trail:
        fresh = [other for other in around(trail[-1]) if other not in seen]
        if not fresh:
            trail.pop()
            continue
        spot = rng.choice(fresh)
        join(trail[-1], spot)
        seen.add(spot)
        trail.append(spot)
    shut = [(one, two) for one in ways for two in around(one) if one < two and two not in ways[one]]
    for one, two in rng.sample(shut, round(len(shut) * more)):
        join(one, two)
    return ways


def steps(ways: dict, start) -> dict:
    """Từ `start` tới từng ô phải đi qua mấy ô."""
    far, queue = {start: 0}, [start]
    for spot in queue:
        for other in sorted(ways[spot]):
            if other not in far:
                far[other] = far[spot] + 1
                queue.append(other)
    return far


def sketch(columns: int, rows: int, ways: dict) -> str:
    """Viết mê cung ra chữ, cùng kiểu với PLANS."""
    lines = []
    for row in range(rows + 1):
        lines.append("+" + "".join(("   " if 0 < row < rows and (column, row) in ways[column, row - 1] else "---") + "+" for column in range(columns)))
        if row < rows:
            lines.append("|" + "".join("   " + (" " if (column + 1, row) in ways[column, row] else "|") for column in range(columns)))
    return "\n".join(lines)


@lru_cache(16)
def secret(kind_id: str, seed: int, number: int) -> Plan:
    """Mê cung bí ẩn: cùng loại, cùng hạt giống, cùng tầng thì luôn ra một bản đồ."""
    kind, rng = data.SECRETS[kind_id], random.Random(f"{kind_id}|{seed}")
    ways = carve(*kind.size, kind.open, rng)
    size, walls, _marks = read(sketch(*kind.size, ways))
    start = rng.choice([(column, row) for column in (0, kind.size[0] - 1) for row in (0, kind.size[1] - 1)])
    far = steps(ways, start)
    order, chests = sorted(far, key=lambda spot: (-far[spot], spot)), []
    for spot in order:                                    # rương ở chỗ xa nhất, các rương không đứng cạnh nhau
        if len(chests) < kind.chests and all(math.dist(spot, other) > 1.5 for other in chests):
            chests.append(spot)
    rng.shuffle(chests)
    x, y = middle(start, 60)
    rest = [spot for spot in order if spot not in chests and far[spot] > 1 and math.dist(middle(spot, 46), (x + 26, y)) > 100]
    lairs = rng.sample(rest, min(len(rest), sum(kind.mobs)))
    ambush = sorted((spot for spot in rest if spot not in lairs), key=lambda spot: min(math.dist(spot, chest) for chest in chests))[:kind.ambush]
    decor = _decor((number - 1) // 3, size, walls, [start, *chests, *lairs, *ambush], rng)
    own = [(middle(spot, 0)[0] - 16, middle(spot, 30)[1], 32, 11) for spot in chests]
    return _finish(size, walls, own, decor, spawn=(x + 26, y), door=(x - 20, y - 2, (x - 20, y)),
                   chests=tuple((*middle(spot, 40), middle(spot, 52)) for spot in chests), homes=tuple(middle(spot, 46) for spot in (*lairs, *ambush)))


# ------------------------------------------------------------ lối ẩn
def cell_of(spot) -> tuple:
    """Ô có chứa điểm này."""
    return cell((int(spot[0]) - THICK) // (WIDE + THICK), max(0, (int(spot[1]) - TOP) // (DEEP + THICK)))


def nook(size, spawn, blocked, busy, roll: float) -> tuple[int, int]:
    """Chỗ giấu lối ẩn của một tầng: một ô trống xa chỗ vào. `blocked`: hàm hỏi một điểm có vướng không, `roll` từ 0 tới 1 do GameEngine rút."""
    columns, rows = size[0] // (WIDE + THICK), (size[1] - TOP) // (DEEP + THICK)
    spots = [middle((column, row), 52) for row in range(rows) for column in range(columns)]
    spots = [spot for spot in spots if not blocked(*spot)]
    good = [spot for spot in spots if math.dist(spot, spawn) > 200 and all(not inside(cell_of(spot), *other) for other in busy)]
    good = good or [spot for spot in spots if math.dist(spot, spawn) > 100] or [spawn]
    return good[min(len(good) - 1, int(roll * len(good)))]


def nook_of(number: int, roll: float, blocked) -> tuple[int, int]:
    """Chỗ giấu lối ẩn của tầng thứ `number`."""
    plan = floor(number)
    return nook(plan.size, plan.spawn, blocked, plan.busy, roll)
