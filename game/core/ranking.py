"""Bảng Vàng Ghi Danh ở Bờ Sông và Bia Thi Sĩ ở Phu Tử Trận.

Khi chơi một mình thì người chơi đứng chung bảng với dân làng, điểm của dân làng ghi sẵn ở dưới. Lên online thì thay hai bảng
VILLAGE và POETS bằng điểm của người chơi thật; phần xếp hạng và cửa sổ giữ nguyên.
"""
from __future__ import annotations

from . import data

# tên -> (cấp, Lực chiến, số danh hiệu, IQ, thú cưng, cấp thú cưng)
VILLAGE = {
    "Sáu Đò": (46, 18420, 4, 58, "", 0), "Hai Lúa": (41, 15860, 5, 95, "pet_cho", 24), "Lan Đột": (37, 13290, 5, 28, "pet_nghe", 19),
    "Năm Cua": (34, 11760, 6, 64, "", 0), "Bảy Tre": (30, 10350, 3, 47, "pet_cho", 9), "Thị Nở": (27, 9120, 3, 36, "pet_meo", 8),
    "Chín Dừa": (26, 8640, 3, 52, "pet_nghe", 5), "Cô Ba": (24, 7980, 9, 148, "pet_meo", 15), "Tư Ruộng": (22, 7450, 2, 41, "", 0),
    "Mai Mơ": (19, 6240, 5, 124, "pet_meo", 11), "Chị Đào": (17, 5560, 4, 103, "", 0), "Cu Tèo": (15, 4980, 2, 20, "pet_cho", 6),
    "Út Mận": (12, 3940, 2, 33, "pet_meo", 12), "Tí Sún": (8, 2870, 1, 9, "pet_ga", 17), "Bé Lúa": (6, 2310, 1, 85, "pet_ga", 4),
}
# mức -> tên -> (đã giải mấy câu, xong một lượt nhanh nhất mấy giây)
POETS = {
    "de": {"Bé Lúa": (38, 303), "Cô Ba": (30, 254), "Mai Mơ": (26, 238), "Tí Sún": (21, 476), "Út Mận": (14, 398), "Chị Đào": (12, 340),
           "Cu Tèo": (7, 701), "Thị Nở": (5, 841)},
    "thuong": {"Cô Ba": (46, 485), "Mai Mơ": (33, 422), "Chị Đào": (21, 595), "Bé Lúa": (12, 715), "Tư Ruộng": (9, 878), "Hai Lúa": (7, 778),
               "Chín Dừa": (6, 1109), "Cu Tèo": (5, 1190)},
    "kho": {"Cô Ba": (19, 718), "Mai Mơ": (15, 643), "Chị Đào": (8, 899), "Hai Lúa": (7, 1000), "Năm Cua": (6, 1222), "Lan Đột": (5, 1407)},
}
POWER = (20, 40)                      # Lực chiến: 1 sức đánh mỗi giây (của mình hoặc của thú cưng), 1 điểm phòng thủ đáng bao nhiêu; 1 máu là 1


def clock(seconds: int) -> str:
    return f"{seconds // 60}:{seconds % 60:02}"


def power(stats) -> int:
    """Lực chiến: sức đánh của món mạnh nhất, máu, phòng thủ và con thú cưng mạnh nhất."""
    state, (blow, guard) = stats.state, POWER
    pets = max((stats.get_pet_power(pet) / data.PETS[pet].cooldown for pet in _pets(state)), default=0)
    return round((stats.best_power + pets) * blow + stats.bonuses["bonus_defense"] * guard + data.max_hp(state.level))


def titles(state) -> int:
    """Có mấy danh hiệu, tính cả các bậc theo Thóc đã qua."""
    return [name for _need, name in data.TITLES].index(state.wealth) + 1 + len(state.titles)


def _pets(state) -> list[str]:
    return [pet for pet in data.PETS if pet in state.wardrobe]


def _pet_name(pet: str, level: int) -> str:
    form = sum(level >= need for need, _thoc, _items in data.PET_EVOLVE)
    return data.PET_FORMS[pet][form - 1] if form else data.ITEMS[pet].name


def _page(state, name: str, what: str, others: dict, mine, unit: str, none: str, less: bool = False) -> dict:
    """Một trang xếp hạng. `others`: tên -> (điểm, chữ hiện ra); `mine` cũng vậy, None là chưa có gì để xếp.

    `less`: điểm càng nhỏ càng cao. Bằng điểm thì người chơi đứng trên.
    """
    rows = [{"name": who, "value": value, "text": text, "look": data.FOLK[who], "me": False} for who, (value, text) in others.items()]
    if mine:
        rows.append({"name": state.name, "value": mine[0], "text": mine[1], "look": dict(state.equipped), "me": True})
    rows.sort(key=lambda row: (row["value"] if less else -row["value"], not row["me"]))
    for place, row in enumerate(rows, 1):
        row["place"] = place
    if not mine:
        return {"name": name, "what": what, "rows": rows, "place": 0, "hint": none}
    place = next(row["place"] for row in rows if row["me"])
    if place == 1:
        hint = "Bạn đang đứng đầu bảng!"
    else:
        above = rows[place - 2]
        gap = abs(above["value"] - mine[0])
        hint = f"{'Nhanh hơn' if less else 'Thêm'} {data.fmt_money(gap)} {unit} nữa là bằng {above['name']}."
    return {"name": name, "what": what, "rows": rows, "place": place, "hint": hint}


def village(stats) -> list[dict]:
    """Năm trang của Bảng Vàng Ghi Danh."""
    state = stats.state

    def column(index: int) -> dict:
        return {who: (row[index], data.fmt_money(row[index])) for who, row in VILLAGE.items()}

    def number(value: int) -> tuple:
        return value, data.fmt_money(value)
    best = max(_pets(state), key=lambda pet: (state.pet_level(pet), state.pet_form(pet)), default="")
    pets = {who: (row[5], f"{_pet_name(row[4], row[5])} cấp {row[5]}") for who, row in VILLAGE.items() if row[4]}
    return [
        _page(state, "Lực chiến", "Lực chiến", column(1), number(power(stats)), "Lực chiến", ""),
        _page(state, "Danh hiệu", "Số danh hiệu", column(2), number(titles(state)), "danh hiệu", ""),
        _page(state, "IQ", "Điểm IQ", column(3), number(state.skills["iq"]["lv"]), "điểm IQ", ""),
        _page(state, "Thú chiến", "Thú cưng giỏi nhất", pets, (state.pet_level(best), f"{state.pet_name(best)} cấp {state.pet_level(best)}") if best else None,
              "cấp thú cưng", "Bạn chưa có thú cưng nào, ghé Cửa hàng quần áo xem thử nhé."),
        _page(state, "Cấp", "Cấp", column(0), number(state.level), "cấp", ""),
    ]


def poets(stats) -> list[dict]:
    """Bia Thi Sĩ: mỗi mức một trang, mỗi trang hai cột."""
    state, pages = stats.state, []
    for mode in data.MODES.values():
        solved, best, folk = state.phutu_solved.get(mode.id, 0), state.phutu_best.get(mode.id, 0), POETS[mode.id]
        pages.append({"mode": mode.id, "name": mode.name, "columns": [
            _page(state, mode.name, "Giải nhiều thơ nhất", {who: (count, f"{count} câu") for who, (count, _time) in folk.items()},
                  (solved, f"{solved} câu") if solved else None, "câu", f"Bạn chưa giải câu nào ở mức {mode.name}."),
            _page(state, mode.name, "Giải nhanh nhất", {who: (seconds, clock(seconds)) for who, (_count, seconds) in folk.items()},
                  (best, clock(best)) if best else None, "giây", "Hạ Trạng Chuột thì tên bạn được khắc lên đây.", less=True)]})
    return pages


BOARDS = {"village": village, "poets": poets}
