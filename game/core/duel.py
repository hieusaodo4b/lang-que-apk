"""Người đánh người (PK): một đòn lấy bao nhiêu phần máu của đối thủ. Ai được đánh ai và lúc nào trúng thì xem Room trong arena.py.

Sát thương tính theo phần máu chứ không lấy số đánh quái: cùng sức thì đánh trúng liên tục chừng PK_SECONDS giây mới gục, cầm vũ khí nào cũng vậy.
Cấp, bậc rèn, giáp chỉ làm hơn kém nhau trong khoảng PK_EDGE, để người yếu hơn mà đánh khéo thì vẫn thắng được.
"""
from __future__ import annotations

from . import data


def might(stats) -> float:
    """Sức chung của một người: đánh mạnh cỡ nào và chịu đòn được bao lâu."""
    return stats.best_power * data.max_hp(stats.state.level) / stats.get_damage_taken(1)


def edge(stats, rival) -> float:
    """Nhân vào sát thương: mạnh hơn đối thủ thì trên 1, yếu hơn thì dưới 1."""
    low, high = data.PK_EDGE
    return max(low, min(high, (might(stats) / might(rival)) ** 0.25))


def hit_part(stats, shot: dict, count: int) -> float:
    """Nhát thứ `count` của đòn này lấy bao nhiêu phần máu, khi hai bên ngang sức."""
    if shot["kind"] == "art":                         # chiêu tốn nhiều Nội lực hơn thì đau hơn
        art = data.ARTS[shot["art"]]
        return data.PK_ART * art.qi / max(entry.qi for entry in data.ARTS.values()) * art.blows[count] / sum(art.blows)
    weapon, part = data.WEAPONS[shot["weapon"]], shot["blows"][0] / data.PK_SECONDS
    if weapon.style == "blade":                       # ba nhát mạnh nhẹ, nhanh chậm khác nhau: chia lại cho đúng nhịp chung
        part *= sum(rest for _power, rest in data.COMBO) / sum(power for power, _rest in data.COMBO)
    if weapon.style == "arrow":                       # giương cung càng lâu thì tên càng nặng, bắn xa hay sát bên cũng ngang nhau
        (fast, weak), (late, strong) = data.DRAW
        part *= (fast + (late - fast) * (shot["blows"][0] - weak) / (strong - weak)) / shot["blows"][0]
    return part * stats.get_attack_cooldown(weapon.id) * data.PK_STYLE.get(weapon.style, 1.0)
