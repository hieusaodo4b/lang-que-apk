"""Điểm khởi chạy của Làng Quê Farm.

    python main.py                 chơi game
    python main.py --gen-assets    chỉ ghi các sprite còn thiếu ra thư mục assets/
    python main.py --gen-maps      vẽ lại ảnh mẫu bản đồ trong assets/maps/mau/
"""
import os
import sys
import traceback

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")


def main() -> int:
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):   # chữ có dấu không được làm game dừng trên console cũ
        sys.stdout.reconfigure(errors="replace")
    if "--gen-assets" in sys.argv or "--gen-maps" in sys.argv:
        generate(redraw_maps="--gen-maps" in sys.argv)
        return 0
    from game import paths
    if paths.ANDROID or "--online" in sys.argv:
        import online
        return online.main()
    from game.client.app import App
    App().run()
    return 0


def generate(redraw_maps: bool) -> None:
    os.environ["SDL_VIDEODRIVER"] = "dummy"             # không cần mở cửa sổ
    import pygame

    from game import paths
    from game.client import backdrop
    from game.client.assets import Assets, export
    from game.client.audio import export_music
    from game.client.ui import Fonts
    pygame.init()
    pygame.display.set_mode((1, 1))
    folder = paths.BASE / "assets"
    count = export(folder) + export_music(folder)
    count += backdrop.export_guides(folder, Assets([folder]), Fonts([folder]), redraw_maps)
    print(f"Da ghi {count} file moi vao thu muc assets.")


def report_crash() -> None:
    """Ghi lỗi ra file và hiện hộp thoại, vì bản .exe không có cửa sổ dòng lệnh."""
    from game import paths
    details = traceback.format_exc()
    if sys.stderr:
        print(details, file=sys.stderr)
    log = paths.save_path().with_name("loi_game.txt")
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(details, encoding="utf-8")
    except OSError:
        log = None
    if sys.platform == "win32":
        import ctypes
        where = f"\n\nChi tiết: {log}" if log else ""
        ctypes.windll.user32.MessageBoxW(None, f"Game gặp lỗi và phải dừng.{where}", "Làng Quê Farm", 0x10)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        report_crash()
        sys.exit(1)
