"""NetworkSession: cùng các thành phần với LocalSession (session.py), nhưng engine nằm ở máy chủ (host.py).

`state` là bản sao, chỉ máy chủ mới đổi được. Mỗi gói tin được áp dụng trọn vẹn theo thứ tự: trạng thái mới, trận đánh, rồi mới tới callback
của các lệnh, y như khi chơi một mình.
"""
from __future__ import annotations

import ipaddress
import socket
import ssl
import threading
import time
from typing import Callable

from .engine import GameEngine, Result
from .net import FROM_SERVER, PORT, VERSION, Wire
from .state import PlayerState
from .stats import PlayerStats

CONNECT = 10.0                                # chờ máy chủ bắt máy bao lâu
QUIET = 8.0                                   # máy chủ im bấy lâu thì coi như đứt dây (bình thường 2 giây nó lên tiếng một lần)
SPOT, REST = 0.1, 2.0                         # bao lâu báo chỗ đứng một lần; đứng yên thì bao lâu
PATIENCE, AGAIN = 60.0, 1.0                   # rớt mạng thì tự gọi lại trong bao lâu (bằng host.HOLD), cách nhau mấy giây
DROPPED = Result(False, "Mạng chập chờn, lệnh vừa rồi chưa chắc đã tới. Xem lại rồi làm tiếp nhé.")


class Lost(Exception):
    """Không vào được làng; lời nhắn là để cho người chơi đọc."""


class Refused(Lost):
    """Máy chủ có trả lời, nhưng không cho vào."""


HOME = [ipaddress.ip_network(net) for net in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "26.0.0.0/8")]      # máy này, mạng nhà, Radmin


def address(text: str) -> tuple[str, int, bool]:
    """(máy, cổng, có mã hóa không). Tên miền thì luôn mã hóa, như "may.lang.ts.net"; số IP thì chỉ nhận mạng riêng, như "192.168.1.7:9000"."""
    place, _, port = text.strip().removeprefix("https://").rstrip("/").partition(":")
    if not place or port and not (port.isdecimal() and 0 < int(port) < 65536):
        raise Lost("Địa chỉ chưa đúng. Ví dụ: ten-may.ten-mang.ts.net")
    try:
        spot = ipaddress.ip_address("127.0.0.1" if place == "localhost" else place)
    except ValueError:
        return place, int(port) if port else 443, True
    if not any(spot in net for net in HOME):
        raise Lost("Địa chỉ này nằm ngoài Internet mà không được mã hóa, mật khẩu có thể bị lộ. Hãy dùng địa chỉ đường hầm.")
    return str(spot), int(port) if port else PORT, False


def trust() -> ssl.SSLContext:
    """Chỉ tin máy chủ có chứng chỉ thật đúng tên miền. Máy Windows mới cài có thể thiếu chứng chỉ gốc nên mang theo bộ của certifi."""
    context = ssl.create_default_context()
    try:
        import certifi
        context.load_verify_locations(certifi.where())
    except (ImportError, OSError):
        pass
    return context


def connect(text: str) -> socket.socket:
    place, port, secure = address(text)
    try:
        sock = socket.create_connection((place, port), CONNECT)
        try:
            return trust().wrap_socket(sock, server_hostname=place) if secure else sock
        except BaseException:
            sock.close()
            raise
    except ssl.SSLCertVerificationError:
        raise Lost("Không xác nhận được máy chủ. Kiểm tra địa chỉ, và ngày giờ của máy bạn có đúng không.") from None
    except (OSError, UnicodeError):
        raise Lost("Không gọi được máy chủ. Kiểm tra mạng của bạn, và hỏi chủ làng đã mở máy chủ chưa.") from None


def shake_hands(wire: Wire, hello: dict) -> list[dict]:
    """Xưng tên rồi chờ máy chủ. Trả về các gói từ lời chào trở đi, bị từ chối thì ném Lost."""
    wire.send(hello)
    until = time.monotonic() + CONNECT
    while time.monotonic() < until:
        messages = wire.receive()
        for index, message in enumerate(messages):
            if "refuse" in message:
                wire.close()
                raise Refused(str(message["refuse"]))
            if "welcome" in message:
                return messages[index:]
        if not wire.open:
            break
        wire.flush()
        time.sleep(0.01)
    wire.close()
    raise Lost("Máy chủ không trả lời. Có thể chủ làng chưa mở máy chủ.")


class Redial(threading.Thread):
    """Gọi lại máy chủ ở luồng riêng để cửa sổ game không bị đứng."""

    def __init__(self, place: str, hello: dict):
        super().__init__(daemon=True)
        self.place, self.hello = place, hello
        self.wire, self.messages = None, []   # nối được thì có hai thứ này
        self.words = "Mất kết nối với máy chủ. Nhân vật đã được lưu ở máy chủ, đăng nhập lại là chơi tiếp."      # không được thì vì sao; luồng này có gặp lỗi lạ thì cũng còn câu này
        self.stop = threading.Event()
        self.start()

    def run(self) -> None:
        until = time.monotonic() + PATIENCE
        while not self.stop.is_set() and time.monotonic() < until:
            try:
                wire = Wire(connect(self.place), FROM_SERVER, True)
                self.messages = shake_hands(wire, self.hello)
                self.wire = wire
                return
            except Refused as error:
                self.words = str(error)
                return
            except Lost:
                self.stop.wait(AGAIN)


class RemoteEngine:
    """Phần nhỏ của engine mà giao diện hỏi thẳng."""

    def __init__(self, state: PlayerState):
        self.state = state

    @property
    def cheats(self) -> bool:
        return False

    @cheats.setter
    def cheats(self, _on: bool) -> None:
        """Chơi chung thì không có lệnh thử."""

    kiosk_move_fee = GameEngine.kiosk_move_fee


class RemoteStore:
    """Nhân vật được lưu ở máy chủ, máy này không có bản sao lưu nào để quay lại."""

    def __init__(self, notice: str):
        self.notice = notice

    def archives(self) -> list:
        return []

    def restore(self, _file) -> bool:
        return False


class NetworkSession:
    def __init__(self, place: str, name: str, password: str, new: bool = False):
        """Nối tới máy chủ và chờ được cho vào; `new`: tạo tài khoản mới. Không được thì ném Lost."""
        self.wire = Wire(connect(place), FROM_SERVER, True)
        self.place, self.name, self.token = place, name, ""
        self._redial: Redial | None = None    # đang rớt mạng và gọi lại
        self.back: dict | None = None         # vừa nối lại xong: giao diện cần làm gì, xem Scene.rejoin
        self._spoke = 0.0                     # lần cuối gửi gì cho máy chủ
        self.state = PlayerState()
        self._raw: dict = {}
        self._shift = 0.0                     # đồng hồ máy chủ nhanh hơn máy này bao nhiêu
        self.stats, self.engine = PlayerStats(self.state, self.now), RemoteEngine(self.state)
        self._waiting: dict[int, Callable] = {}
        self._asked = 0
        self._step: tuple | None = None       # lần báo chỗ đứng mới nhất, chờ lần trước được trả lời rồi mới gửi
        self._stepping = 0                    # số của lần báo chỗ đứng đang chờ trả lời
        self._party: dict = {"lead": True, "head": 0, "rows": []}
        self._view, self._stage, self._news = None, 0, []
        self._folk: list[dict] = []
        self._events: list[dict] = []
        self._spot, self._spot_at = None, 0.0
        self.lost = ""                        # vì sao đứt dây, rỗng là vẫn còn nối
        self._heard = time.monotonic()
        messages = shake_hands(self.wire, {"hello": VERSION, "name": name, "password": password, "new": new})
        self.token = messages[0]["token"]
        for message in messages:
            self._hear(message)
        self.store = RemoteStore(messages[0].get("notice", ""))

    # -------------------------------------------------- những gì giao diện dùng
    def now(self) -> float:
        return time.time() + self._shift

    def request(self, command: dict, on_result: Callable[[Result], None] | None = None) -> None:
        if command.get("type") == "step":                 # mỗi khung hình một lần: chỉ giữ lần mới nhất, và mỗi lúc chỉ một lần đang bay
            self._step = command, on_result
            self._send_step()
            return
        self._ask(command, on_result)

    @property
    def waiting(self) -> bool:
        """Đang rớt mạng và tự gọi lại: cảnh chơi đứng yên chờ."""
        return self._redial is not None

    def _tell(self, message: dict) -> None:
        self._spoke = time.monotonic()
        self.wire.send(message)

    def _ask(self, command: dict, on_result) -> int:
        self._asked += 1
        if on_result is not None:
            self._waiting[self._asked] = on_result
        self._tell({"ask": command, "id": self._asked})
        return self._asked

    def _send_step(self) -> None:
        if self._step and not self._stepping and not self.waiting:
            (command, on_result), self._step = self._step, None
            self._stepping = self._ask(command, on_result)

    def poll(self, _dt: float) -> list[dict]:
        """Gọi mỗi khung hình: nhận tin, chạy callback của các lệnh vừa được trả lời."""
        if self.waiting:
            self._reach_again()
        if not self.waiting:
            self.wire.flush()
            messages = self.wire.receive()
            if messages:
                self._heard = time.monotonic()
            for message in messages:
                self._hear(message)
            if not self.lost and (not self.wire.open or time.monotonic() - self._heard > QUIET):
                self._drop()
            elif time.monotonic() - self._spoke > REST:
                self._tell({"alive": True})
            self._send_step()
        events, self._events = self._events, []
        return events

    def _drop(self) -> None:
        """Vừa rớt mạng: bắt đầu gọi lại."""
        self.wire.close()
        self._redial = Redial(self.place, {"hello": VERSION, "name": self.name, "resume": self.token, "stage": self._stage, "map": self.state.map_id})
        self._give_up()

    def _give_up(self) -> None:
        """Những lệnh đang bay sẽ không bao giờ có trả lời: báo hỏng để không cửa sổ nào chờ mãi."""
        waiting, self._waiting = self._waiting, {}
        waiting.pop(self._stepping, None)                 # lần báo chỗ đứng thì bỏ luôn, khung hình sau báo lại
        self._step, self._stepping = None, 0
        for on_result in waiting.values():
            on_result(DROPPED)

    def _reach_again(self) -> None:
        call = self._redial
        self._give_up()                                   # lệnh vừa bấm trong lúc rớt mạng
        if call.is_alive():
            return
        self._redial = None
        if call.wire is None:
            self.lost = call.words
            return
        self.wire, self._heard, self._news, self._spot = call.wire, time.monotonic(), [], None
        self.back = call.messages[0]["back"]
        for message in call.messages:
            self._hear(message)

    def _hear(self, message: dict) -> None:
        if "bye" in message:
            self.lost = str(message["bye"])
        if "now" in message:
            shift = message["now"] - time.time()
            if abs(shift - self._shift) > 0.25 or not self._raw:      # lệch chút ít là do mạng, chỉnh hoài thì đồng hồ giật
                self._shift = shift
        if "state" in message:
            self._raw |= message["state"]
            fresh = PlayerState.from_dict(self._raw)
            fresh.map_id = self._raw["map_id"]            # from_dict đưa người đang ở khu quái về Chợ Làng, đó là chuyện của file lưu
            vars(self.state).update(vars(fresh))
        if "party" in message:
            self._party = message["party"]
        if "luck" in message:
            self.stats.neighbours = message["luck"]
        if "folk" in message:
            self._folk = message["folk"]
        if "fight" in message:
            view = message["fight"]
            if view is None or message["stage"] != self._stage:       # sang trận khác thì chuyện của trận cũ bỏ đi
                self._news = []
            self._stage = message["stage"]
            if view is not None:
                self._news += view.pop("news")
            self._view = view
        self._events += message.get("events", ())
        for number, result in message.get("replies", ()):
            if number == self._stepping:
                self._stepping = 0
            if on_result := self._waiting.pop(number, None):
                on_result(Result(**result))

    def fight(self) -> dict | None:
        if self._view is None:
            return None
        news, self._news = self._news, []
        return {**self._view, "news": news}

    def party(self) -> dict:
        return self._party

    def chart(self, _field) -> None:
        """Sân nào ra sao là do máy chủ quyết định."""

    def save(self) -> bool:
        """Máy chủ tự lưu."""
        return self.wire.open

    # -------------------------------------------------- người chơi khác ở khu yên bình
    def stand(self, x: float, y: float, way: str, moving: bool) -> None:
        """Báo mình đang đứng đâu để người khác thấy."""
        spot, now = {"x": round(x, 1), "y": round(y, 1), "way": way, "moving": moving, "map": self.state.map_id}, time.monotonic()
        if now - self._spot_at >= (SPOT if spot != self._spot else REST):
            self._spot, self._spot_at = spot, now
            self._tell({"spot": spot})

    def folk(self) -> list[dict]:
        return self._folk

    def say(self, text: str) -> None:
        self._tell({"say": text})

    def close(self) -> None:
        """Tự thoát: chào máy chủ để khỏi bị giữ chỗ như người rớt mạng."""
        if self._redial:
            self._redial.stop.set()
            self._redial.join(0.05)
            if self._redial.wire:
                self.wire = self._redial.wire
        self._tell({"leave": True})
        until = time.monotonic() + 0.5
        while self.wire.open and time.monotonic() < until:      # đóng ngay khi còn tin chưa đọc thì Windows hủy luôn lời chào
            self.wire.flush()
            self.wire.receive()
            time.sleep(0.005)
        self.wire.close()
