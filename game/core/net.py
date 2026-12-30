"""Đường dây giữa máy chủ và máy người chơi: gói tin JSON có ghi độ dài đứng trước, chạy trên TCP, không cần thư viện ngoài.

Máy chơi phải nhận lại đúng thứ mà bộ luật trả về khi chơi một mình, nên bộ giá trị (tuple), tập hợp và khóa là số được đánh dấu
để bên kia dựng lại y nguyên. Tuyệt đối không dùng pickle: gói tin từ máy lạ mà mở bằng pickle là chạy luôn mã của người ta.
"""
from __future__ import annotations

import json
import socket
import ssl
import struct
import zlib

from . import data

PORT = 8765
LATER = BlockingIOError, InterruptedError, ssl.SSLWantReadError, ssl.SSLWantWriteError      # chưa gửi, nhận được ngay, để lần sau
HEAD = struct.Struct(">I")
SQUEEZE = 600                                 # gói dài hơn chừng này byte thì nén
FROM_PLAYER = 64 * 1024                       # một gói của người chơi dài nhất bấy nhiêu byte
FROM_SERVER = 8 * 1024 * 1024
BACKLOG = 8 * 1024 * 1024                     # bên kia không chịu nhận, hàng chờ gửi dài tới đây thì cắt
# Hai bên phải cùng một bản game. Tính lúc nạp file này, trước khi Xưởng hình thêm đồ tự làm.
VERSION = f"3-{data.SAVE_VERSION}-{zlib.crc32(json.dumps([sorted(data.ITEMS), sorted(data.MAPS), sorted(data.FOES)]).encode()):08x}"


def pack(thing):
    """Đổi sang thứ JSON chở được."""
    if thing is None or isinstance(thing, (str, int, float, bool)):
        return thing
    if isinstance(thing, list):
        return [pack(value) for value in thing]
    if isinstance(thing, tuple):
        return {"~t": [pack(value) for value in thing]}
    if isinstance(thing, (set, frozenset)):
        return {"~s": [pack(value) for value in thing]}
    if isinstance(thing, dict):
        if all(isinstance(key, str) and not key.startswith("~") for key in thing):
            return {key: pack(value) for key, value in thing.items()}
        return {"~d": [[pack(key), pack(value)] for key, value in thing.items()]}
    raise TypeError(f"Không gửi qua mạng được: {type(thing).__name__}")


def unpack(thing):
    if isinstance(thing, list):
        return [unpack(value) for value in thing]
    if isinstance(thing, dict):
        if len(thing) == 1:
            (mark, rows), = thing.items()
            if mark == "~t":
                return tuple(unpack(value) for value in rows)
            if mark == "~s":
                return {unpack(value) for value in rows}
            if mark == "~d":
                return {unpack(key): unpack(value) for key, value in rows}
        return {key: unpack(value) for key, value in thing.items()}
    return thing


class Wire:
    """Một đầu dây. Không bao giờ chờ: gửi được bao nhiêu gửi bấy nhiêu, phần còn lại để lần sau."""

    def __init__(self, sock: socket.socket, limit: int, zipped: bool):
        """`limit`: gói nhận vào dài nhất bao nhiêu; `zipped`: có nhận gói nén không (chỉ máy chơi nhận, từ máy chủ)."""
        sock.setblocking(False)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock, self.limit, self.zipped = sock, limit, zipped
        self.inbox, self.outbox, self.open = bytearray(), bytearray(), True

    def send(self, message: dict) -> None:
        if not self.open:
            return
        body = json.dumps(pack(message), ensure_ascii=False, separators=(",", ":")).encode()
        if not self.zipped and len(body) > SQUEEZE:       # đầu không nhận gói nén chính là máy chủ, nơi gửi gói nén
            body = b"z" + zlib.compress(body, 1)
        self.outbox += HEAD.pack(len(body)) + body
        self.flush()
        if len(self.outbox) > BACKLOG:
            self.close()

    def flush(self) -> None:
        try:
            while self.open and self.outbox:
                sent = self.sock.send(self.outbox)
                del self.outbox[:sent]
        except LATER:
            pass
        except OSError:
            self.close()

    def receive(self) -> list[dict]:
        """Những gói đã tới đủ. Gói hỏng thì cắt dây."""
        try:
            while self.open and len(self.inbox) <= self.limit + HEAD.size:
                part = self.sock.recv(65536)
                if not part:
                    self.close()
                    break
                self.inbox += part
        except LATER:
            pass
        except OSError:
            self.close()
        found = []
        while len(self.inbox) >= HEAD.size:
            size = HEAD.unpack_from(self.inbox)[0]
            if size > self.limit:
                self.close()
                break
            if len(self.inbox) < HEAD.size + size:
                break
            body = bytes(self.inbox[HEAD.size:HEAD.size + size])
            del self.inbox[:HEAD.size + size]
            try:
                if self.zipped and body[:1] == b"z":
                    body = zlib.decompress(body[1:])
                message = unpack(json.loads(body))
                if not isinstance(message, dict):
                    raise ValueError("gói tin phải là bảng")
            except (ValueError, TypeError, RecursionError, zlib.error):
                self.close()
                break
            found.append(message)
        return found

    def close(self) -> None:
        if self.open:
            self.open = False
            self.sock.close()
