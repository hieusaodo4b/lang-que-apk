"""Tầm đòn của những boss có tấm hình riêng (Foe.sheet): chúng đánh vào một vùng bầu dục trước mặt chứ không cắn sát thân.

Bộ luật dùng để tính trúng đòn, máy người chơi (client/beasts.py) dùng để vẽ vùng đỏ và băng nổ, nên chỉ ghi ở đây một lần.
`foe` là con quái của bên nào cũng được, miễn có kind, x, y, way và percent (cỡ hình theo phần trăm).
"""
from __future__ import annotations

# boss -> (vùng trúng đòn cách thân bao xa, (rộng, sâu) mỗi phía bao nhiêu)
SPANS = {"chan_tinh": (62, (74, 36)), "mieu_tinh": (58, (66, 34)), "vua_xuong": (62, (66, 34)), "trang_chuot": (76, (58, 32))}
SPIKE_SIZE = (28, 16)                         # một cụm băng, xương, mực trồi lên: rộng và sâu mỗi phía


def front(foe) -> tuple[float, float, float, float]:
    """Vùng trúng đòn trước mặt khi bổ chùy hoặc vồ: (x, y, nửa bề ngang, nửa bề sâu)."""
    grow, (far, (wide, deep)) = foe.percent / 100, SPANS[foe.kind.id]
    return foe.x + far * grow * (1 if foe.way == "right" else -1), foe.y, wide * grow, deep * grow


def inside(area: tuple, x: float, y: float) -> bool:
    return ((x - area[0]) / area[2]) ** 2 + ((y - area[1]) / area[3]) ** 2 <= 1


def stand(foe, x: float, y: float) -> tuple[float, float]:
    """Chỗ boss muốn đứng để bổ chùy trúng (x, y): ngang hàng, cách một thân."""
    return x - (1 if x > foe.x else -1) * 52 * foe.percent / 100, y


def in_reach(foe, x: float, y: float) -> bool:
    """Quay mặt về phía (x, y) rồi bổ chùy thì có trúng giữa vùng nổ không."""
    grow, (far, (wide, deep)) = foe.percent / 100, SPANS[foe.kind.id]
    side = 1 if x > foe.x else -1
    return inside((foe.x + far * grow * side, foe.y, wide * grow * 0.9, deep * grow * 0.6), x, y)


def spikes(foe) -> list[tuple[float, float]]:
    """Những chỗ gai trồi lên: dưới chân người bị nhắm, nổi khùng thì thêm hai cụm hai bên."""
    x, y = foe.mark
    return [(x, y), (x - 52, y + 18), (x + 52, y - 18)][:3 if foe.angry else 1]
