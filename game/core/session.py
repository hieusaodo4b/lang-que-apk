"""Cầu nối giữa client và bộ luật.

Client chỉ biết: `state` (để vẽ), `stats` (chỉ số, chỉ đọc), `now()`, `request()`, `poll()`, `party()` (tổ đội), hai thứ của trận chung
là `fight()` (bản chụp trận đang đánh) và `chart()` (sân vừa chỉnh bằng F3, chỉ có nghĩa khi chơi một mình), và ba thứ chỉ có nghĩa khi
chơi online là `stand()` (báo chỗ đứng ở khu yên bình), `folk()` (người chơi khác ở đó) và `say()` (trò chuyện).
Chơi online thì dùng NetworkSession (online.py), có cùng các thành phần này; engine khi đó nằm ở máy chủ (host.py).
Client không dùng giá trị trả về của `request()`: kết quả luôn tới qua callback, có thể trễ vài khung hình.
"""
from __future__ import annotations

from typing import Callable

from .arena import World
from .engine import GameEngine, Result
from .field import Field
from .state import PlayerState
from .stats import PlayerStats
from .storage import SaveStore

AUTOSAVE_SECONDS = 10


class LocalSession:
    """Chơi một mình: engine chạy ngay trong tiến trình của client."""
    lost, waiting, back = "", False, None     # NetworkSession: vì sao đứt dây, đang tự nối lại, vừa nối lại xong

    def __init__(self, store: SaveStore):
        self.store = store
        self.world = World()                              # các trận chung, chơi một mình thì chỉ có mình ở đó
        self.engine = GameEngine(store.load(), world=self.world)
        self._replies: list[tuple[Callable[[Result], None], Result]] = []
        self._since_save = 0.0
        self._since_tick = 0.0

    @property
    def state(self) -> PlayerState:
        return self.engine.state

    @property
    def stats(self) -> PlayerStats:
        return self.engine.stats

    def now(self) -> float:
        return self.engine.clock()

    def request(self, command: dict, on_result: Callable[[Result], None] | None = None) -> None:
        result = self.engine.execute(command)
        if on_result is not None:
            self._replies.append((on_result, result))

    def poll(self, dt: float) -> list[dict]:
        """Gọi mỗi khung hình: trả kết quả lệnh, chạy thời gian, tự động lưu."""
        replies, self._replies = self._replies, []
        for callback, result in replies:
            callback(result)
        self.world.step(dt)
        self._since_tick += dt
        if self._since_tick >= 1.0:
            self._since_tick = 0.0
            self.engine.tick()
        self._since_save += dt
        if self.engine.dirty and self._since_save >= AUTOSAVE_SECONDS:
            self.save()
        return self.engine.drain_events()

    def fight(self) -> dict | None:
        """Trận chung mình đang đánh lúc này: ai ở đâu, còn bao nhiêu máu, chuyện gì vừa xảy ra. None là không ở trận nào."""
        return self.engine.seat.read() if self.engine.seat else None

    def party(self) -> dict:
        """Tổ đội của mình lúc này, xem party.Social.view."""
        return self.engine.social.view()

    def chart(self, field: Field) -> None:
        self.world.chart(field)

    # ---- chỉ có nghĩa khi chơi online
    def stand(self, x: float, y: float, way: str, moving: bool) -> None:
        pass

    def folk(self) -> list[dict]:
        return []

    def say(self, text: str) -> None:
        pass

    def save(self) -> bool:
        self._since_save = 0.0
        if not self.state.name:           # chưa tạo nhân vật thì chưa có gì để lưu
            return True
        if self.store.save(self.state):
            self.engine.dirty = False
            return True
        return False
