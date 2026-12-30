"""Tài khoản chơi online: mỗi người một file tai_khoan.json nằm cạnh file lưu của họ. Không bao giờ ghi mật khẩu gốc, chỉ ghi dấu vân tay scrypt."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import unicodedata
from pathlib import Path

FILE = "tai_khoan.json"
SHORT, LONG = 6, 64                           # mật khẩu dài từ đâu tới đâu
TRIES, LOCK = 5, 60.0                         # sai mấy lần liền thì khóa tên đó bao lâu
NEW, HOUR = 10, 3600.0                        # cả làng nhận nhiều nhất mấy tài khoản mới mỗi giờ


def secret(password) -> str:
    """Mật khẩu đã gọn về một kiểu dấu, rỗng nếu không dùng được."""
    password = unicodedata.normalize("NFC", password) if isinstance(password, str) else ""
    return password if SHORT <= len(password) <= LONG and password.isprintable() else ""


def _print(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1)


class Accounts:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.wrong: dict[str, tuple[int, float]] = {}      # tên -> (sai mấy lần liền, lần cuối lúc nào)
        self.born: list[float] = []                        # lúc tạo những tài khoản gần đây

    def set(self, name: str, password: str) -> None:
        """Đặt mật khẩu, kể cả cho tên đã có. Ghi file tạm rồi đổi tên, để tắt máy giữa chừng không hỏng file cũ."""
        salt = os.urandom(16)
        path = self.folder / name / FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        draft = path.with_suffix(".tmp")
        draft.write_text(json.dumps({"salt": salt.hex(), "print": _print(password, salt).hex()}), encoding="utf-8")
        os.replace(draft, path)

    def register(self, name: str, password: str, now: float) -> str:
        """Tạo tài khoản. Trả về lời từ chối, rỗng là được."""
        home = self.folder / name
        if (home / FILE).exists() or (home / "save_data.json").exists():
            return "Tên này đã có người dùng. Hãy chọn tên khác, hoặc bấm Đăng nhập nếu là của bạn."
        self.born = [then for then in self.born if now - then < HOUR]
        if len(self.born) >= NEW:
            return "Làng vừa nhận nhiều người mới quá, lát nữa hãy tạo tài khoản."
        self.set(name, password)
        self.born.append(now)
        return ""

    def check(self, name: str, password: str, now: float) -> str:
        """Kiểm mật khẩu. Trả về lời từ chối, rỗng là đúng."""
        try:
            raw = json.loads((self.folder / name / FILE).read_text(encoding="utf-8"))
            salt, known = bytes.fromhex(raw["salt"]), bytes.fromhex(raw["print"])
        except FileNotFoundError:
            return "Chưa có tài khoản tên này. Hãy bấm Tạo tài khoản."
        except (OSError, ValueError, KeyError, TypeError):
            return "Tài khoản này bị hỏng, hãy nhờ chủ làng đặt lại mật khẩu."
        count, last = self.wrong.get(name, (0, now))
        if count >= TRIES:
            if now - last < LOCK:
                return "Sai mật khẩu nhiều lần quá. Chờ một phút rồi thử lại."
            count = 0
        if not hmac.compare_digest(_print(password, salt), known):
            self.wrong[name] = count + 1, now
            return "Sai mật khẩu. Nếu quên thì nhờ chủ làng đặt lại."
        self.wrong.pop(name, None)
        return ""
