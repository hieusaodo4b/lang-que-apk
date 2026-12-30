"""Luật chuồng trại: lớn lên, no đói, đẻ trứng, cho sữa theo thời gian thực. Bảng số nằm ở data.LIVESTOCK.

Mỗi con vật là một dict thuần, lưu thẳng vào file: kind, age (đã lớn mấy giây), fed (còn no mấy giây),
work (đã làm được mấy giây của lứa đang chờ), ready (mấy quả trứng, bình sữa chờ thu), fine (bao nhiêu trong số
đó có thể là trứng nâu), at (tính tới lúc nào).
"""
from __future__ import annotations

import math

from . import data

EDGE = 0.01                           # bù sai số cộng dồn của số thực


def newborn(kind: str, now: float) -> dict:
    return {"kind": kind, "age": 0.0, "fed": 0.0, "work": 0.0, "ready": 0, "fine": 0, "at": now}


def grown(animal: dict) -> bool:
    return animal["age"] >= data.LIVESTOCK[animal["kind"]].grow


def for_sale(animal: dict) -> bool:
    """Nuôi để bán và đã lớn: khỏi ăn nữa."""
    return data.LIVESTOCK[animal["kind"]].sell > 0 and grown(animal)


def hungry(animal: dict) -> bool:
    return animal["fed"] <= 0 and not for_sale(animal)


def spare_meals(animal: dict) -> int:
    """Còn ăn thêm được mấy phần."""
    kind = data.LIVESTOCK[animal["kind"]]
    room = max(0, int((kind.meal * kind.meals - animal["fed"] + EDGE) // kind.meal))
    if kind.sell:                         # nuôi để bán thì ăn vừa đủ lớn, không phí thức ăn
        room = min(room, max(0, math.ceil((kind.grow - animal["age"] - animal["fed"] - EDGE) / kind.meal)))
    return room


def price(animal: dict) -> int:
    kind = data.LIVESTOCK[animal["kind"]]
    return kind.sell if for_sale(animal) else int(kind.thoc * data.REHOME_RATE)


def settle(animals: list, now: float, boost: float = 0.0) -> None:
    """Đưa cả chuồng tới lúc `now`. Đồng hồ máy bị chỉnh lùi thì chỉ tính lại từ đó, không mất gì. `boost`: đẻ trứng, cho sữa nhanh thêm mấy phần."""
    crowing, laying = [], []
    for animal in animals:
        kind, start = data.LIVESTOCK[animal["kind"]], min(animal["at"], now)
        animal["at"] = now
        full = min(now - start, animal["fed"])
        if full <= 0 or for_sale(animal):
            continue
        young = min(full, max(0.0, kind.grow - animal["age"]))
        animal["age"] += young
        if kind.grow - animal["age"] < EDGE:
            animal["age"] = float(kind.grow)
        adult = 0.0 if kind.sell else full - young        # con để bán, lớn rồi thì thôi ăn
        animal["fed"] -= young + adult
        if animal["fed"] < EDGE:
            animal["fed"] = 0.0
        if adult <= 0:
            continue
        since = start + young
        if kind.id == data.ROOSTER:
            crowing.append((since, since + adult))
        elif kind.gives:
            laying.append((animal, kind, since, adult))
    for animal, kind, since, adult in laying:
        before = animal["work"]
        done = before + adult * (1 + boost)
        batches = int((done + EDGE) // kind.every)
        animal["work"] = max(0.0, done - batches * kind.every)
        animal["ready"] += batches * kind.amount
        if kind.gives == data.EGG and crowing:
            times = (since + (kind.every * (index + 1) - before) / (1 + boost) for index in range(batches))
            animal["fine"] += kind.amount * sum(any(low - EDGE <= time <= high + EDGE for low, high in crowing) for time in times)


def wait(animal: dict) -> float:
    """Còn mấy giây ăn no nữa thì lớn, hoặc được lứa kế tiếp; 0 nếu không chờ gì."""
    kind = data.LIVESTOCK[animal["kind"]]
    if not grown(animal):
        return kind.grow - animal["age"]
    return kind.every - animal["work"] if kind.gives else 0.0
