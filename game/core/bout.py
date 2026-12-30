"""Đấu Trường: ghi danh, lên sàn, loại dần, người trụ lại cuối cùng thắng. Ai không ở trên sàn thì là khán giả.

Một lượt đấu đi qua các nhịp:
    idle    chờ đủ hai người ghi danh
    call    đếm ngược, ai muốn thì ghi danh thêm
    ready   đã lên sàn, thủ thế, chưa ai đánh được ai
    fight   đánh nhau, ai cũng đánh được mọi người còn lại; hết máu thì xuống khán đài
    end     xướng tên người thắng rồi dọn sàn

Ghi danh lúc đang có trận thì chờ lượt sau. Mọi việc tính theo đồng hồ của trận chung (arena.Room.time).
"""
from __future__ import annotations

import math

from . import data
from .errors import RuleError


class Bout:
    def __init__(self, room):
        self.room = room
        self.phase, self.until = "idle", 0.0
        self.queue: list = []                 # đã ghi danh, chờ lượt sau
        self.fighters: list = []              # còn đang đứng trên sàn
        self.lost: list[tuple] = []           # (số, tên) những người đã bị loại ở lượt này, loại trước đứng trước
        self.winner = ""                      # người thắng lượt vừa xong, rỗng là hòa
        self.champ, self.streak = 0, 0        # số của người đang giữ đài, đã thắng liền mấy lượt
        self.champ_name = ""

    # -------------------------------------------------- hỏi
    @property
    def busy(self) -> bool:
        """Đang có việc diễn ra nên đồng hồ không được dừng, dù ai cũng mở cửa sổ."""
        return self.phase != "idle" or len(self.queue) > 1

    def fights(self, player) -> bool:
        """Đang ở trên sàn và chưa phân thắng bại."""
        return self.phase in ("ready", "fight") and player in self.fighters

    def refuse(self, player, rival) -> str:
        """Vì sao `player` không được đánh `rival`; rỗng là được. Trên sàn thì mạnh ai nấy đánh, không kể nhóm hay cấp."""
        if rival is player or self.phase != "fight" or player not in self.fighters:
            return "Chưa tới lúc đánh."
        return "" if rival in self.fighters else "Khán giả thì không đánh được."

    # -------------------------------------------------- ghi danh, bỏ cuộc
    def sign(self, player) -> None:
        if self.fights(player):
            raise RuleError("Bạn đang ở trên sàn rồi.")
        if player not in self.queue:
            self.queue.append(player)

    def quit(self, player) -> None:
        """Rút tên khi còn chờ, chịu thua khi đang đánh."""
        if player in self.queue:
            self.queue.remove(player)
        elif self.fights(player):
            self.room.tell({"kind": "down", "who": player.id, "name": player.engine.state.name, "by": 0, "x": player.x, "y": player.y})
            self.out(player)

    def gone(self, player) -> None:
        """Người này vừa rời Đấu Trường (đi khu khác, tắt game): coi như bỏ cuộc."""
        if player in self.queue:
            self.queue.remove(player)
        if player in self.fighters:
            self._drop(player)
        if player.id == self.champ:                       # người giữ đài đi mất thì đài lại trống
            self.champ, self.streak = 0, 0

    def out(self, player) -> None:
        """Vừa bị loại: xuống khán đài, khỏe lại để xem tiếp."""
        if player in self.fighters:
            self._drop(player)
            self.rest(player)

    def _drop(self, player) -> None:
        self.fighters.remove(player)
        if self.phase in ("ready", "fight"):
            self.lost.append((player.id, player.engine.state.name))
            if len(self.fighters) <= 1:
                self._finish(self.fighters[0] if self.fighters else None)

    # -------------------------------------------------- các nhịp
    def update(self) -> None:
        now = self.room.time
        if self.phase in ("idle", "call"):
            if len(self.queue) < 2:
                self.phase = "idle"
            elif self.phase == "idle":
                self.phase, self.until = "call", now + data.BOUT_CALL
            if self.phase == "call":
                if all(who in self.queue for who in self.room.players.values()):      # không còn ai để chờ
                    self.until = min(self.until, now + data.BOUT_RUSH)
                if now >= self.until:
                    self._begin()
        elif now < self.until:
            return
        elif self.phase == "ready":
            self.phase, self.until = "fight", now + data.BOUT_SECONDS
            self.room.tell({"kind": "bell"})
        elif self.phase == "fight":                       # hết giờ: ai còn nhiều phần máu nhất thì thắng, bằng nhau là hòa
            parts = sorted(((who.hunt["hp"] / data.max_hp(who.engine.state.level), -who.id) for who in self.fighters), reverse=True)
            best = next(who for who in self.fighters if -who.id == parts[0][1])
            self._finish(best if parts[0][0] > parts[1][0] else None)
        else:
            self._clear()

    def _begin(self) -> None:
        picked = sorted(self.queue, key=lambda who: who.bot)[:data.BOUT_MAX]      # thiếu chỗ thì nhường người thật
        self.queue = [who for who in self.queue if who not in picked]
        self.room.rng.shuffle(picked)
        self.phase, self.until = "ready", self.room.time + data.BOUT_READY
        self.fighters, self.lost, self.winner = picked, [], ""
        left, top, wide, high = data.BOUT_RING
        for index, who in enumerate(picked):              # đứng đều quanh sàn
            turn = math.tau * index / len(picked) + math.pi
            x, y = left + wide / 2 + math.cos(turn) * wide * 0.36, top + high / 2 + math.sin(turn) * high * 0.34
            self._place(who, x, y)
            who.way = "right" if x < left + wide / 2 else "left"

    def _finish(self, winner) -> None:
        self.phase, self.until = "end", self.room.time + data.BOUT_END
        self.winner = winner.engine.state.name if winner else ""
        if winner:
            self.streak = self.streak + 1 if self.champ == winner.id else 1
            self.champ, self.champ_name = winner.id, self.winner
        for who in self.fighters:                         # hết đánh: đi đâu thì đi, vết cháy cũng tắt
            who.calm()
        self.room.tell({"kind": "won", "who": winner.id if winner else 0, "name": self.winner, "streak": self.streak if winner else 0})

    def _clear(self) -> None:
        for who in self.fighters:
            self.rest(who)
        self.phase, self.fighters, self.lost = "idle", [], []
        for bot in list(self.room.bots):                  # đối thủ máy đánh xong một lượt thì về
            bot.quit()

    # -------------------------------------------------- đặt chỗ
    def rest(self, player) -> None:
        """Đưa ra ngoài sàn."""
        self._place(player, *self.seat())

    def seat(self) -> tuple:
        """Một chỗ trên hai cây cầu đá, càng xa người khác càng tốt cho khỏi đứng chồng lên nhau."""
        rng, field = self.room.rng, self.room.field
        spots = [(rng.uniform(x, x + wide), rng.uniform(y, y + high)) for x, y, wide, high in data.BOUT_SEATS * 20]
        crowd = [who for who in self.room.players.values() if who not in self.fighters]
        return max((spot for spot in spots if not field.blocked(*spot)), default=field.spawn,
                   key=lambda spot: min((math.dist((who.x, who.y), spot) for who in crowd), default=0))

    def _place(self, player, x: float, y: float) -> None:
        player.engine.refresh()
        player.calm()
        player.put(x, y)
        player.pet.settle()

    # -------------------------------------------------- gửi về máy người chơi
    def view(self, player) -> dict:
        def names(people) -> list:
            return [{"id": who.id, "name": who.engine.state.name, "part": round(who.hunt["hp"] / data.max_hp(who.engine.state.level), 3)} for who in people]
        return {"phase": self.phase, "left": round(max(0.0, self.until - self.room.time), 2) if self.phase != "idle" else 0.0,
                "role": "fight" if self.fights(player) else "queue" if player in self.queue else "watch",
                "queue": len(self.queue), "fighters": names(self.fighters), "lost": [name for _number, name in self.lost],
                "winner": self.winner, "champ": self.champ_name if self.champ else "", "streak": self.streak}
