"""Máy chủ: một làng chung (arena.World), mỗi người chơi một GameEngine. Chạy bằng `server.py`.

Chỉ có một luồng: nhận lệnh, cho thời gian trôi, gửi tin, rồi lại từ đầu. Máy người chơi chỉ gửi ý định, mọi kết quả do engine ở đây tính.
Người chơi vào bằng tên và mật khẩu (accounts.py). Máy chủ không tự mã hóa: nó chỉ nghe trong máy này, đường hầm ở ngoài lo phần mã hóa.
"""
from __future__ import annotations

import hmac
import re
import secrets
import selectors
import socket
import time
import traceback
import unicodedata
from pathlib import Path

from . import data
from .accounts import LONG, SHORT, Accounts, secret
from .arena import World
from .engine import GameEngine
from .net import FROM_PLAYER, VERSION, Wire
from .storage import SaveStore

BEAT = 1 / 60                                 # mỗi nhịp của máy chủ
VIEW = 1 / 30                                 # bao lâu gửi bản chụp trận đánh một lần
NEAR = 1 / 10                                 # bao lâu báo chỗ đứng của người khác ở khu yên bình một lần
PULSE = 2.0                                   # không có tin gì thì vẫn gửi một gói, để máy chơi biết đường dây còn sống
SAVE = 10.0
SILENT, SHY = 20.0, 10.0                      # im bấy lâu thì coi như rớt mạng; nối vào mà không xưng tên
HOLD = 60.0                                   # rớt mạng thì giữ nhân vật đứng nguyên đó bao lâu, quái và người vẫn đánh được
REPLAY = 30                                   # vắng mặt mà lỡ quá chừng này chuyện thì dựng lại trận chứ không diễn bù
CROWD = 8                                     # nhiều nhất mấy người
RUSH = 240                                    # một người gửi nhiều nhất mấy lệnh trong một nhịp
SAY_LIMIT, SAY_REST = 60, 0.6
NAME = re.compile(r"[^\W_]+(?: [^\W_]+)*")    # tên vào làng: chữ, số, cách nhau một dấu cách, nên làm tên thư mục được
RESERVED = {"con", "prn", "aux", "nul", *(f"{word}{i}" for word in ("com", "lpt") for i in range(10))}      # tên Windows không cho đặt


def account(name) -> str:
    """Tên thư mục lưu của người này, rỗng nếu tên không dùng được."""
    name = unicodedata.normalize("NFC", " ".join(name.split()).casefold()) if isinstance(name, str) else ""
    return name if data.NAME_MIN <= len(name) <= data.NAME_MAX and NAME.fullmatch(name) and name not in RESERVED else ""


class Guest:
    """Một người đang nối vào."""

    def __init__(self, wire: Wire, where: str, now: float):
        self.wire, self.where, self.heard = wire, where, now
        self.name, self.engine, self.store = "", None, None      # chưa xưng tên thì chưa có engine
        self.replies: list = []
        self.sent: dict = {}                  # phần nào của file lưu đã gửi, chỉ gửi phần đổi
        self.party = self.luck = self.folk = None      # những gì đã gửi lần trước
        self.seat, self.stage = None, 0       # đang ngồi trận nào, trận thứ mấy của người này
        self.spot: dict | None = None         # chỗ đứng ở khu yên bình, do máy người chơi báo
        self.told = self.saved = self.said = now
        self.ticked = now
        self.token = secrets.token_hex(16)    # rớt mạng thì đưa mã này ra để lấy lại chỗ, khỏi gõ mật khẩu
        self.away = 0.0                       # rớt mạng từ lúc nào, 0 là đang nối
        self.quit = self.broken = False       # tự thoát game; máy chủ gặp lỗi vì người này


class Host:
    def __init__(self, folder: Path, port: int, address: str = "", fields=(), log=print):
        """`folder`: nơi lưu nhân vật. `fields`: sân của các khu, kể cả chỗ đã chỉnh bằng F3."""
        self.folder, self.log = Path(folder), log
        self.world, self.accounts = World(), Accounts(folder)
        for field in fields:
            self.world.chart(field)
        self.guests: list[Guest] = []
        self.door = socket.socket()
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):        # Windows: không cho mở hai máy chủ cùng một cổng
            self.door.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        self.door.bind((address, port))
        self.door.listen(CROWD * 4)
        self.door.setblocking(False)
        self.port = self.door.getsockname()[1]
        self.ears = selectors.DefaultSelector()
        self.ears.register(self.door, selectors.EVENT_READ)
        self.last = self.viewed = self.neared = time.monotonic()

    # -------------------------------------------------- vòng lặp
    def run(self) -> None:
        while True:
            self.beat(BEAT)

    def beat(self, wait: float = 0.0) -> None:
        """Một nhịp: có lệnh tới thì dậy ngay, không thì chờ tối đa `wait` giây."""
        self.ears.select(wait)
        now = time.monotonic()
        self._welcome(now)
        for guest in list(self.guests):
            if not guest.away:
                self._guard(guest, self._listen, now)
        dt, self.last = min(0.25, now - self.last), now
        try:
            self.world.step(dt)
        except Exception:                                 # một trận hỏng không được kéo sập cả làng
            self.log(traceback.format_exc())
        view = now - self.viewed >= VIEW
        near = view and now - self.neared >= NEAR         # đi chung chuyến với bản chụp, nhịp không gửi gì thì chưa tính
        self.viewed, self.neared = now if view else self.viewed, now if near else self.neared
        for guest in list(self.guests):
            if guest.engine:
                self._guard(guest, self._care, now)
            if guest.away:
                if guest.broken or now - guest.away > HOLD:
                    self._part(guest, "rớt mạng quá lâu")
                continue
            if guest.engine and (view or guest.replies):
                self._guard(guest, self._tell, now, near)
            guest.wire.flush()
            if guest.wire.open and now - guest.heard <= (SILENT if guest.engine else SHY) and not guest.quit:
                continue
            if guest.engine and guest.engine.state.name and not guest.broken and (not guest.quit or self._fighting(guest)):
                self._hang(guest, now)
            else:
                self._part(guest, "thoát game" if guest.quit else "mất kết nối")

    @staticmethod
    def _fighting(guest: Guest) -> bool:
        """Vừa đánh nhau với người, hoặc đang trên sàn Đấu Trường: tắt game cũng không thoát được."""
        return bool(guest.engine.fight and guest.engine.fight.heated)

    def _guard(self, guest: Guest, job, *more) -> None:
        """Lỗi của một người thì chỉ người đó phải ra."""
        try:
            job(guest, *more)
        except Exception:
            self.log(traceback.format_exc())
            guest.broken = True
            guest.wire.close()

    def close(self) -> None:
        for guest in list(self.guests):
            self._part(guest, "máy chủ tắt", "Chủ làng vừa tắt máy chủ. Nhân vật của bạn đã được lưu.")
        self.ears.close()
        self.door.close()

    # -------------------------------------------------- vào, ra
    def _welcome(self, now: float) -> None:
        while True:
            try:
                sock, where = self.door.accept()
            except OSError:                               # hết người chờ
                return
            strangers = [guest for guest in self.guests if not guest.engine]
            if len(strangers) >= CROWD:                   # người lạ nối vào rồi đứng đó không được bít cửa: mời người đứng lâu nhất ra
                self._part(strangers[0], "đông người chờ")
            guest = Guest(Wire(sock, FROM_PLAYER, False), where[0], now)
            self.guests.append(guest)
            self.ears.register(sock, selectors.EVENT_READ)

    def _part(self, guest: Guest, why: str, bye: str = "") -> None:
        """`bye`: lời nhắn cho người đó đọc trước khi cắt dây."""
        if guest not in self.guests:
            return
        if bye:
            guest.wire.receive()                          # còn tin chưa đọc mà đóng thì Windows hủy luôn lời nhắn đang gửi
            guest.wire.send({"bye": bye})
        self.guests.remove(guest)
        self._hang_up(guest)
        if guest.engine:
            try:
                guest.engine.leave_fight()
                self.world.leave(guest.engine)
            except Exception:
                self.log(traceback.format_exc())
            self._save(guest)
            self.log(f"[-] {guest.name} rời làng ({why}). Còn {sum(other.engine is not None for other in self.guests)} người.")

    def _hang_up(self, guest: Guest) -> None:
        for key in [key for key in self.ears.get_map().values() if key.fileobj is guest.wire.sock]:
            self.ears.unregister(key.fileobj)
        guest.wire.close()

    def _hang(self, guest: Guest, now: float) -> None:
        """Rớt mạng: nhân vật đứng nguyên trong trận, chờ người chơi nối lại."""
        self._hang_up(guest)
        guest.away = now
        if guest.spot:
            guest.spot["moving"] = False
        self._save(guest)
        self.log(f"[~] {guest.name} " + ("tắt game giữa lúc đánh nhau" if guest.quit else "rớt mạng") + f", giữ chỗ {HOLD:.0f} giây.")

    def _resume(self, guest: Guest, hello: dict, now: float) -> None:
        """`guest` chỉ là đường dây mới của một người vừa rớt mạng: trao nó cho người cũ."""
        token = hello["resume"]
        old = next((other for other in self.guests if other.engine and isinstance(token, str) and token.isascii() and hmac.compare_digest(other.token, token)), None)
        if old is None:
            return self._refuse(guest, "Rớt mạng lâu quá nên bạn đã rời làng. Nhân vật đã được lưu, đăng nhập lại là chơi tiếp.")
        self.guests.remove(guest)
        self._hang_up(old)
        old.wire, old.where, old.heard, old.away, old.quit = guest.wire, guest.where, now, 0.0, False
        old.sent, old.party, old.luck, old.folk, old.replies = {}, None, None, None, []      # gửi lại từ đầu
        engine, seat = old.engine, old.engine.seat
        gone = seat is not None and seat.gone
        if gone and len(seat.news) > REPLAY:              # đã gục trong lúc vắng: chỉ cần diễn nhát cuối
            seat.news = [news for news in seat.news if news["kind"] == "hurt"][-1:]
        same = seat is old.seat and hello.get("stage") == old.stage and (gone or hello.get("map") == engine.state.map_id and (seat is None or len(seat.news) <= REPLAY))
        back = {"same": same, "hunt": None}
        if not same and engine.fight:                     # máy kia lỡ mất nhiều chuyện, hoặc lỡ lúc sang khu khác: dựng lại cảnh
            seat.news = []
            back |= {"hunt": engine._hunt_start() | {"seat": seat.id}, "at": (seat.x, seat.y)}
        news = self._news(old, now, True)
        if old.seat is None:
            news |= {"fight": None, "stage": old.stage}
        elif "fight" not in news:
            news |= {"fight": old.seat.read(), "stage": old.stage}
        old.wire.send({"welcome": True, "back": back, **news})
        self.log(f"[+] {old.name} đã nối lại.")

    def _refuse(self, guest: Guest, words: str) -> None:
        guest.wire.send({"refuse": words})
        guest.wire.flush()
        self._part(guest, words)

    def _enter(self, guest: Guest, hello: dict, now: float) -> None:
        name = account(hello.get("name"))
        if hello.get("hello") != VERSION:
            return self._refuse(guest, "Bản game của bạn khác với máy chủ. Hãy xin chủ làng file game mới nhất.")
        if "resume" in hello:
            return self._resume(guest, hello, now)
        if not name:
            return self._refuse(guest, f"Tên vào làng dài {data.NAME_MIN}-{data.NAME_MAX} ký tự, chỉ gồm chữ và số.")
        password = secret(hello.get("password"))
        if not password:
            return self._refuse(guest, f"Mật khẩu dài {SHORT}-{LONG} ký tự.")
        if sum(other.engine is not None and other.name != name for other in self.guests) >= CROWD:
            return self._refuse(guest, "Làng đang đông quá, lát nữa hãy vào.")
        if words := (self.accounts.register if hello.get("new") is True else self.accounts.check)(name, password, now):
            return self._refuse(guest, words)
        for other in [other for other in self.guests if other.engine and other.name == name]:      # đúng mật khẩu thì lần vào sau thay lần trước
            if self._fighting(other):
                return self._refuse(guest, "Nhân vật này đang đánh nhau với người khác, chờ chừng nửa phút rồi vào lại.")
            self._part(other, "vào lại từ chỗ khác", "Tài khoản này vừa đăng nhập ở máy khác.")
        guest.store = SaveStore(self.folder / name / "save_data.json")
        guest.name, guest.engine = name, GameEngine(guest.store.load(), world=self.world)
        guest.wire.send({"welcome": True, "token": guest.token, "notice": guest.store.notice, **self._news(guest, now, False)})
        self.log(f"[+] {name} vào làng từ {guest.where}. Đang có {sum(other.engine is not None for other in self.guests)} người.")

    def _save(self, guest: Guest) -> None:
        if not guest.engine.state.name:                   # chưa tạo nhân vật
            return
        if guest.store.save(guest.engine.state):
            guest.engine.dirty = False
        else:
            self.log(f"[!] Không lưu được nhân vật {guest.name}, hãy kiểm tra ổ đĩa.")

    # -------------------------------------------------- nghe
    def _listen(self, guest: Guest, now: float) -> None:
        for count, message in enumerate(guest.wire.receive()):
            if count >= RUSH:
                raise ValueError(f"{guest.name or guest.where} gửi lệnh dồn dập quá")
            guest.heard = now
            if guest.engine is None:
                self._enter(guest, message, now)
                if guest.engine is None:
                    return
            elif "ask" in message:
                command = message["ask"]
                fine = isinstance(command, dict) and isinstance(command.get("type"), str)
                result = guest.engine.execute(command) if fine else None
                guest.replies.append((message.get("id"), result.to_dict() if result else {"ok": False, "message": "Dữ liệu lệnh không hợp lệ.", "payload": {}}))
            elif "spot" in message:
                guest.spot = self._spot(message["spot"])
            elif "say" in message:
                self._say(guest, message["say"], now)
            elif "leave" in message:
                guest.quit = True

    @staticmethod
    def _spot(raw) -> dict | None:
        """Chỗ đứng chỉ để người khác vẽ, không dính tới luật."""
        if not isinstance(raw, dict):
            return None
        x, y = raw.get("x"), raw.get("y")
        if not all(isinstance(value, (int, float)) and not isinstance(value, bool) and -5000 < value < 20000 for value in (x, y)):
            return None
        return {"x": round(x, 1), "y": round(y, 1), "way": "right" if raw.get("way") == "right" else "left", "moving": raw.get("moving") is True, "map": raw.get("map")}

    def _say(self, guest: Guest, text, now: float) -> None:
        text = " ".join(text.split())[:SAY_LIMIT] if isinstance(text, str) else ""
        if not text or not text.isprintable() or now - guest.said < SAY_REST:
            return
        guest.said, me = now, guest.engine
        for other in self.guests:
            if other is not guest and other.engine and (other.engine.party is me.party or me.social._near(other.engine)):
                other.engine._emit("say", who=me.tag, name=me.state.name, text=text)

    # -------------------------------------------------- nói
    def _care(self, guest: Guest, now: float) -> None:
        if now - guest.ticked >= 1.0:
            guest.ticked = now
            guest.engine.tick()
        if now - guest.saved >= SAVE and guest.engine.dirty:
            guest.saved = now
            self._save(guest)

    def _tell(self, guest: Guest, now: float, near: bool) -> None:
        news = self._news(guest, now, near)
        if news or now - guest.told >= PULSE:
            guest.told = now
            guest.wire.send({"now": guest.engine.clock(), **news})

    def _news(self, guest: Guest, now: float, near: bool) -> dict:
        """Những gì đã đổi từ lần gửi trước. Câu trả lời luôn đi cùng trạng thái mới, vì giao diện đọc trạng thái ngay trong callback."""
        engine, news = guest.engine, {}
        state = engine.state.to_dict()
        fresh = {key: value for key, value in state.items() if key not in guest.sent or guest.sent[key] != value}
        if fresh:
            guest.sent, news["state"] = state, fresh
        party = engine.social.view()
        if party != guest.party:
            guest.party = news["party"] = party
        if engine.stats.neighbours != guest.luck:
            guest.luck = news["luck"] = dict(engine.stats.neighbours)
        if engine.seat is not guest.seat:
            guest.seat, guest.stage = engine.seat, guest.stage + 1
            news["fight"], news["stage"] = None, guest.stage
        if guest.seat and (not guest.seat.gone or guest.seat.news or "fight" in news):
            news["fight"], news["stage"] = guest.seat.read(), guest.stage      # máy chơi giữ số này để lúc nối lại biết còn đúng trận không
        folk = self._folk(guest) if near or guest.folk is None else guest.folk
        if folk != guest.folk:
            guest.folk = news["folk"] = folk
        if engine.events:
            news["events"] = engine.drain_events()
        if guest.replies:
            news["replies"], guest.replies = guest.replies, []
        if news:
            news["now"] = engine.clock()
        return news

    def _folk(self, guest: Guest) -> list[dict]:
        """Những người đang đứng cùng khu yên bình, cùng kênh với mình. Ở khu có trận chung thì trận tự báo."""
        me, rows = guest.engine, []
        if me.fight:
            return rows
        for other in self.guests:
            engine = other.engine
            if engine is None or engine is me or not engine.state.name or engine.fight or not other.spot or other.spot["map"] != engine.state.map_id:
                continue
            state = engine.state
            if (state.map_id, state.channel) == (me.state.map_id, me.state.channel):
                pet = state.equipped.get("pet", "")
                rows.append({"tag": engine.tag, "name": state.name, "level": state.level, "look": {**state.equipped, "pet": state.pet_skin(pet) if pet else ""},
                             **{key: other.spot[key] for key in ("x", "y", "way", "moving")}})
        return rows
