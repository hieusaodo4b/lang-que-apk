"""Phu Tử Trận: một lượt xếp data.VERSE_LINES câu thơ bằng cách đánh chuột đúng thứ tự.

Lớp Verse giữ câu thơ đang xếp, chữ của từng con chuột, đã xếp tới đâu, đàn chuột còn cuồng nộ bao lâu và số lần Thầy Đồ còn gợi ý.
Máu, sát thương và quà do GameEngine lo. Client không bao giờ được gửi câu thơ đúng, chỉ biết những chữ đã xếp xong.
"""
from __future__ import annotations

import math
import random

from . import data, poems

LATE = 0.5                                    # vết cắn báo về trễ bấy nhiêu giây sau khi hết cuồng nộ thì vẫn tính
# ---- chỗ đứng trên sân trường, client/school_map.py vẽ quanh những chỗ này
BOSS_SPOT = (600, 430)
BOSS_SIZE = 135                               # Trạng Chuột to hơn hình gốc bấy nhiêu phần trăm: chủ dự án muốn "boss to"
DOORS = tuple((x, y) for x in range(240, 961, 60) for y in range(340, 661, 40))      # Trạng Chuột có thể hiện ra ở đây, chọn chỗ ngay bên người chơi
RINGS = ((250, 118, 9), (330, 168, 5))        # đàn chuột đứng thành hai vòng quanh giữa sân: (nửa bề ngang, nửa bề sâu, mấy con)


def spots(count: int, rng=random) -> list[tuple[float, float]]:
    """Chỗ đứng lúc đầu của `count` con chuột, xếp vòng quanh sân, rồi tới chỗ của boss."""
    found = []
    for wide, deep, most in RINGS:
        here = min(most, count - len(found))
        turn = rng.uniform(0, math.tau)
        for i in range(here):
            a = turn + i * math.tau / here
            found.append((600 + wide * math.cos(a) + rng.uniform(-12, 12), 460 + deep * math.sin(a) + rng.uniform(-8, 8)))
    return [*found, BOSS_SPOT]


class Verse:
    def __init__(self, mode: str, line: str, now: float, rng: random.Random):
        self.mode, self.begun, self.rng = mode, now, rng
        self.mistakes = 0
        self.past: list[str] = []             # các câu đã xếp xong trong lượt này
        self.foes = [{"kind": data.VERSE_MOB, "hp": 0, "back": 0.0, "word": ""} for _ in poems.words(line)]
        self.foes.append({"kind": data.VERSE_BOSS, "hp": 0, "back": 0.0, "word": ""})
        self.deal(line)

    def deal(self, line: str) -> None:
        """Bày câu thơ này ra: đàn chuột đủ mặt, mỗi con cõng một chữ. Câu nào của cùng một mức cũng dài bằng nhau nên số chuột không đổi."""
        self.line, self.words = line, poems.words(line)
        self.order = [poems.bare(word) for word in self.words]
        self.names = list(self.order)         # chữ của từng con chuột, cùng thứ tự với foes
        while self.names == self.order:
            self.rng.shuffle(self.names)
        self.done, self.fury = 0, 0.0         # fury: đàn chuột cuồng nộ tới lúc nào
        self.hints, self.hint = data.VERSE_HINTS, ""      # còn mấy lần gợi ý, chữ vừa được gợi ý mà chưa hạ
        for foe, name in zip(self.foes, self.names):
            foe.update(hp=data.foe(data.VERSE_MOB, 0, self.mode).hp, word=name)

    @property
    def solved(self) -> bool:
        """Đã xếp xong mọi câu thơ, từ đây chỉ còn boss."""
        return len(self.past) == data.VERSE_LINES

    def right(self, index: int) -> bool:
        """Con này có mang chữ kế tiếp không. Hai con cùng một chữ thì đánh con nào trước cũng được."""
        foe = self.foes[index]
        return not self.solved and foe["hp"] > 0 and foe["word"] == self.order[self.done]

    def furious(self, now: float, slack: float = 0.0) -> bool:
        return not self.solved and now < self.fury + slack

    def aim(self, targets: list, around=()) -> tuple[list, bool]:
        """(những con thật sự trúng đòn, có phải đánh sai không).

        Trong số trúng đòn có con đúng thì chỉ con đó bị thương. Đòn diện rộng không trúng con đúng nhưng nó đang ở trong tầm
        (`around`) thì coi như hụt, không tính là sai.
        """
        if self.solved:
            return targets, False
        right = [index for index in targets if self.right(index)]
        if right:
            return right[:1], False
        return [], bool(targets) and not any(self.right(index) for index in around)

    def slip(self, now: float) -> None:
        """Đánh sai chữ. Đang cuồng nộ mà sai nữa thì chỉ cuồng nộ thêm, không tính thành lỗi mới."""
        self.mistakes += not self.furious(now)
        self.fury = now + data.VERSE_FURY

    def fell(self) -> bool:
        """Vừa hạ con mang chữ kế tiếp: cả đàn nguôi ngay. Trả về True nếu câu thơ vừa liền mạch."""
        self.done += 1
        self.fury, self.hint = 0.0, ""
        if self.done < len(self.order):
            return False
        self.past.append(self.line)
        return True

    def reveal(self) -> str:
        """Gợi ý chữ kế tiếp, rỗng nếu đã hết lượt. Chữ đang được gợi ý mà hỏi lại thì không mất thêm lượt."""
        if not self.hint and self.hints and not self.solved:
            self.hints, self.hint = self.hints - 1, self.order[self.done]
        return self.hint

    def status(self, now: float) -> dict:
        """Những gì client được biết."""
        return {"done": self.words[:self.done], "total": len(self.words), "fury": max(0.0, self.fury - now) if not self.solved else 0.0,
                "mistakes": self.mistakes, "hints": self.hints, "hint": self.hint, "names": list(self.names), "past": list(self.past), "lines": data.VERSE_LINES}


def draw_line(mode: str, seen: list, rng: random.Random) -> str:
    """Chọn một câu chưa gặp gần đây. Hết kho thì quay vòng, chỉ tránh câu vừa gặp. `seen` được ghi thêm luôn."""
    lines = list(poems.POEMS[mode])
    fresh = [line for line in lines if line not in seen]
    if not fresh:
        last = [line for line in seen if line in lines][-1:]
        seen[:] = [line for line in seen if line not in lines] + last
        fresh = [line for line in lines if line not in last]
    line = rng.choice(fresh)
    seen.append(line)
    return line
