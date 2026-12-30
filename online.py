"""Điểm khởi chạy khi chơi online: hỏi địa chỉ máy chủ rồi mở game. Chơi một mình thì dùng main.py như trước."""
import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from main import report_crash  # noqa: E402


def main() -> int:
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    from game.client.join import JoinScreen               # nạp net.py trước khi App nạp Xưởng hình, xem net.VERSION
    from game.client.app import App
    words = ""
    while True:
        session = JoinScreen(words).run()
        if session is None:
            return 0
        try:
            App(session=session).run()
        finally:
            session.close()
        if not session.lost:                              # tự thoát
            return 0
        words = session.lost


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        report_crash()
        sys.exit(1)
