"""Đàn chuột chữ của Phu Tử Trận nhìn từ máy người chơi: dáng chạy, dáng thở, tấm giấy ghi chữ trên lưng, và thanh câu thơ.

Con nào đúng, con nào sai, chạy đi đâu, cuồng nộ bao lâu đều do bộ luật quyết định (core/verse.py, core/dungeons.py); ở đây chỉ biết
chữ của từng con và những chữ đã xếp xong.
"""
from __future__ import annotations

import math
from functools import lru_cache

import pygame

from ..art import school
from ..core import data, poems
from .ui import INK, WHITE

SHOW = 2.2                                    # xếp xong một câu thì thanh thơ khoe trọn câu đó mấy giây
DUST = 150                                    # chuột chạy trốn ở gần chừng này thì tung bụi
CARD = 26                                     # tấm giấy cao thêm bao nhiêu phía trên con chuột, bấm vào giấy cũng được
RED, GOLD = (150, 14, 24), (255, 226, 90)


@lru_cache(maxsize=128)
def paper(width: int, dull: bool = False) -> pygame.Surface:
    """Tấm giấy rộng `width` pixel màn hình; `dull`: chữ chưa đoán ra."""
    picture = pygame.transform.scale2x(school.the_chu(width // 2))
    if dull:
        picture.fill((168, 158, 156, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return picture


@lru_cache(maxsize=2)
def _veil(size: tuple) -> pygame.Surface:
    """Viền đỏ quanh màn hình lúc cuồng nộ."""
    veil = pygame.Surface(size, pygame.SRCALPHA)
    deep = size[1] // 8
    for i in range(deep):
        pygame.draw.rect(veil, (210, 16, 20, int(150 * (1 - i / deep) ** 2.2)), (i, i, size[0] - 2 * i, size[1] - 2 * i), 1)
    return veil


class VerseWalk:
    def __init__(self, hunt, start: dict):
        self.hunt, self.begun, self.seconds = hunt, start["begun"], None      # seconds: đã xong thì mất bao lâu
        self.status, self.shown = start, ("", -9.0)       # câu vừa xếp xong và lúc xong, để thanh thơ khoe trọn câu một lúc
        self.pants = [0.0] * len(start["names"])          # từng con còn đứng thở bao lâu

    # -------------------------------------------------- tin từ bộ luật
    def read(self, view: dict) -> None:
        self.pants = view["pants"]
        self.hear(view)
        for foe, word in zip(self.hunt.foes, view["names"]):
            foe.word = word

    def hear(self, status: dict) -> None:
        """Tình hình mới: cả tổ vừa thêm được chữ nào, đàn chuột vừa nổi điên hay đã nguôi."""
        hunt, before, raging = self.hunt, self.status, self.fury > 0
        self.status, lines = status, len(status["past"])
        if (lines, len(status["done"])) > (len(before["past"]), len(before["done"])):
            hunt.sound("ok")
        if lines > len(before["past"]):
            self.shown = status["past"][-1], hunt.scene.time
            hunt.sound("bell")
            hunt.scene.app.toast(f"Xong cả {lines} câu thơ! Trạng Chuột nổi giận chạy ra." if self.solved else f"Xong câu {lines}/{status['lines']}! Đàn chuột cõng câu khác chạy ra.", seconds=4)
        if status["fury"] and not raging:
            hunt.jolt(3, 0.35)
            hunt.sound("error")
            hunt.scene.app.toast("Sai chữ rồi! Cả đàn chuột nổi điên. Hạ đúng con là chúng nguôi ngay.", bad=True, seconds=4)

    @property
    def solved(self) -> bool:
        return len(self.status["past"]) == self.status["lines"]

    @property
    def fury(self) -> float:
        """Đàn chuột còn cuồng nộ mấy giây."""
        return self.status["fury"]

    @property
    def clock(self) -> float:
        """Đã bao nhiêu giây kể từ lúc trận mở ra."""
        return self.seconds if self.seconds is not None else self.hunt.session.now() - self.begun

    def struck(self, payload: dict, foe, art: bool = False) -> None:
        """Mình vừa đánh xong một đòn vào đàn chuột."""
        if payload.get("slip"):
            self.hunt._float("Sai chữ!", foe.x, foe.y - 58, (255, 110, 90))
        elif foe and not art and "slip" in payload and not payload["hits"]:
            self.hunt._float("Hụt!", foe.x, foe.y - 58, (226, 226, 240))
        self.hear(payload["verse"])

    def aimed(self, near: list):
        """Trong những con ở gần, chọn con nằm đúng hướng đang bấm hoặc hướng mặt, để khỏi chém nhầm con đứng sau lưng."""
        player, (dx, dy) = self.hunt.player, self.hunt.heading
        if (dx, dy) == (0, 0):
            dx = 1 if player.way == "right" else -1
        size = math.hypot(dx, dy)

        def rank(foe) -> float:
            gap = max(1.0, foe.gap(player.x, player.y))
            return gap - 30 * ((foe.x - player.x) * dx + (foe.y - player.y) * dy) / gap / size
        return min(near, key=rank)

    # -------------------------------------------------- dáng
    def trot(self, foe, before: float) -> None:
        """Dáng của con chuột trong khung hình này; `before`: trước đó nó đã chạy được bao xa."""
        rage = self.fury > 0
        foe.pant = self.pants[foe.index]
        foe.cell = self._cell(foe, rage)
        if foe.moving and (rage or foe.gap(self.hunt.player.x, self.hunt.player.y) < DUST) and int(foe.walked / 34) != int(before / 34):
            self.hunt.effects.append({"kind": "puff", "x": foe.x, "y": foe.y - 1, "age": 0.1, "life": 0.35})

    @staticmethod
    def _cell(foe, rage: bool) -> int:
        """Cột hình, xem thứ tự trong art/school.mouse_frames."""
        stride = int(foe.walked / 9) % 4
        if foe.flash > 0:
            return 13
        if rage:
            return 12 if foe.state == "leap" else 8 + stride if foe.moving else 11
        if foe.pant > 0:
            return 2 + int(foe.pant * 5) % 2
        return 4 + stride if foe.moving else int(foe.age * 2.5 + foe.index) % 2

    # -------------------------------------------------- vẽ
    def cards(self, ui) -> None:
        """Tấm giấy ghi chữ trên lưng từng con, thanh máu dưới chân."""
        hunt, rage, hint = self.hunt, self.fury > 0, self.status["hint"]
        for foe in sorted((foe for foe in hunt.foes if foe.alive and foe.word), key=lambda foe: foe.y):
            x, y = hunt.scene.to_canvas(foe.x, foe.y)
            self._card(ui, foe.word, x, y - 50 - (4 if foe.state == "leap" else 0), 19, RED if rage else (60, 28, 24), foe.word == hint)
            if foe.hp < foe.kind.hp:
                ui.bar((x - 22, y + 5, 44, 5), foe.hp / foe.kind.hp, (232, 84, 70))

    @staticmethod
    def _card(ui, word: str, x: int, foot: int, size: int, color, glow: bool = False, dull: bool = False) -> int:
        """Vẽ một tấm giấy, mép dưới ở `foot`; trả về bề rộng."""
        wide = VerseWalk._width(ui, word, size)
        card = paper(wide, dull)
        rect = card.get_rect(midbottom=(x, foot))
        if glow:
            pygame.draw.rect(ui.canvas, INK, rect.inflate(10, 6), border_radius=10)
            pygame.draw.rect(ui.canvas, GOLD, rect.inflate(6, 2), border_radius=8)
        ui.canvas.blit(card, rect)
        ui.text(word, (rect.centerx, rect.centery - 3), size, color, align="center")
        return wide

    @staticmethod
    def _width(ui, word: str, size: int) -> int:
        return max(46, ui.fonts.font(size).size(word)[0] + 26) // 2 * 2

    @property
    def foot(self) -> int:
        """Mép dưới của thanh thơ."""
        return 82 if self.status["total"] > 8 else 44

    def bar(self, ui) -> None:
        """Thanh câu thơ trên cùng, câu lục bát thì chia hai dòng."""
        done, total = self.status["done"], self.status["total"]
        if self.shown[1] <= self.hunt.scene.time < self.shown[1] + SHOW and not self.solved:
            done = poems.words(self.shown[0])
        words = [*done, *["?"] * (total - len(done))]
        rows = (words[:6], words[6:]) if total > 8 else (words,)
        for row, line in enumerate(rows):
            wide = [self._width(ui, word, 18) for word in line]
            x, foot = max(264, 490 - (sum(wide) + 5 * len(line)) // 2), 44 + row * 38      # chừa chỗ cho khung máu bên trái
            for i, word in enumerate(line):
                spot = row * 6 + i
                self._card(ui, word, x + wide[i] // 2, foot, 18, (40, 110, 50) if spot < len(done) else (90, 74, 70), spot == len(done), spot >= len(done))
                x += wide[i] + 5

    def hud(self, ui, boss) -> None:
        """Thanh thơ, đồng hồ kèm mốc quà sắp hết, và dòng nhắc cuồng nộ."""
        self.bar(ui)
        if self.hunt.final:                               # nhường chỗ cho dòng nhắc kết liễu, giờ đã chốt xem ở bảng kết quả
            return
        foot, clock, fury = self.foot, self.clock, self.fury
        mode, limits = self.hunt.mode, data.VERSE_TIMES[self.hunt.mode]
        rank = data.verse_rank(mode, clock)
        ui.text(f"{int(clock) // 60}:{int(clock) % 60:02d}", (490, foot + 14), 20, WHITE, INK, "center")
        words = data.VERSE_RANKS[rank - 1] + (f", còn {math.ceil(limits[rank - 2] - clock)} giây" if rank > 1 and self.seconds is None else "")
        ui.text(words, (518, foot + 7), 14, GOLD if rank > 1 else (226, 220, 210), INK)
        ui.text(f"Đủ {self.status['lines']} câu" if self.solved else f"Câu {len(self.status['past']) + 1}/{self.status['lines']}", (462, foot + 7), 14, (190, 236, 255), INK, "right")
        if fury > 0:
            ui.text(f"Cả đàn cuồng nộ: {math.ceil(fury)} giây", (490, foot + 38), 19, (255, 120, 100), INK, "center")
        elif boss.alive:
            ui.text(boss.kind.name + (" nổi khùng!" if boss.angry else ""), (490, foot + 36), 18, (255, 170, 150), INK, "center")
            ui.bar((320, foot + 50, 340, 12), boss.hp / boss.kind.hp, (232, 84, 70))
            if charm := data.BLESS.get(boss.bless):
                ui.text(f"{charm.name}: {charm.note}", (490, foot + 72), 13, charm.color, INK, "center")

    def veil(self, canvas) -> None:
        if self.fury > 0:
            veil = _veil(canvas.get_size())
            veil.set_alpha(int(200 + 55 * math.sin(self.hunt.scene.time * 9)))
            canvas.blit(veil, (0, 0))
