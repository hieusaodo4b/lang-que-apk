"""Âm thanh 8-bit tự sinh và nhạc nền. Máy không có loa thì game vẫn chạy bình thường."""
from __future__ import annotations

import io
from array import array
from pathlib import Path

import pygame

from . import music

RATE = 22050
MUSIC_TYPES = (".ogg", ".mp3", ".wav")            # nhạc của người dùng (.ogg, .mp3) được ưu tiên hơn bản .wav có sẵn
# tên -> danh sách (tần số Hz, độ dài giây)
TUNES = {
    "click": [(660, 0.03)],
    "ok": [(660, 0.05), (880, 0.07)],
    "coin": [(988, 0.05), (1319, 0.10)],
    "water": [(520, 0.03), (430, 0.03), (560, 0.03), (390, 0.05)],
    "plant": [(330, 0.04), (440, 0.06)],
    "harvest": [(523, 0.05), (659, 0.05), (784, 0.09)],
    "error": [(220, 0.08), (165, 0.12)],
    "level": [(523, 0.09), (659, 0.09), (784, 0.09), (1047, 0.22)],
    "cast": [(880, 0.03), (700, 0.03), (540, 0.04), (300, 0.06)],
    "bite": [(1175, 0.05), (880, 0.04), (1175, 0.05), (1480, 0.08)],
    "swing": [(420, 0.02), (300, 0.03)],
    "hit": [(240, 0.03), (150, 0.05)],
    "hurt": [(330, 0.04), (200, 0.05), (130, 0.08)],
    "slash": [(900, 0.02), (620, 0.03), (380, 0.04)],
    "shoot": [(240, 0.02), (980, 0.03), (1240, 0.05)],
    "art": [(392, 0.06), (587, 0.06), (784, 0.07), (1175, 0.14)],
    "boom": [(180, 0.06), (120, 0.09), (82, 0.18)],
    "bell": [(196, 0.10), (392, 0.12), (294, 0.26)],
    "reel": [(440, 0.03), (550, 0.03), (660, 0.05)],
}


class Audio:
    def __init__(self, volume: int, music_volume: int = 0, folders: list[Path] = ()):
        self.sounds: dict[str, pygame.mixer.Sound] = {}
        self.folders, self.song, self.ready = folders, "", False
        try:
            pygame.mixer.init(RATE, -16, 1, 512)
            channels = pygame.mixer.get_init()[2]
            for name, tune in TUNES.items():
                self.sounds[name] = pygame.mixer.Sound(buffer=self._render(tune, channels))
            self.ready = True
        except (pygame.error, TypeError) as error:
            self.sounds = {}
            print(f"[audio] Tắt âm thanh: {error}")
        self.set_volume(volume)
        self.set_music_volume(music_volume)

    @staticmethod
    def _render(tune, channels: int) -> bytes:
        samples = array("h")
        for frequency, seconds in tune:
            total = int(RATE * seconds)
            for i in range(total):
                phase = (i * frequency / RATE) % 1.0
                wave = 4 * abs(phase - 0.5) - 1               # sóng tam giác
                fade = min(1.0, i / 60) * (1 - i / total)
                samples.extend([int(wave * fade * 11000)] * channels)
        return samples.tobytes()

    def set_volume(self, volume: int) -> None:
        for sound in self.sounds.values():
            sound.set_volume(volume / 10)

    def play(self, name: str) -> None:
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    # -------------------------------------------------- nhạc nền
    def set_music_volume(self, volume: int) -> None:
        if self.ready:
            pygame.mixer.music.set_volume(volume / 10)

    def play_music(self, name: str) -> None:
        """Phát lặp bài của bản đồ: file trong assets/audio/, thiếu hoặc hỏng thì dùng bài tự soạn."""
        if not self.ready or name == self.song:
            return
        self.song = name
        files = [path for folder in self.folders for kind in MUSIC_TYPES
                 if (path := folder / "audio" / f"{name}{kind}").is_file()]
        for path in files:
            try:
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.play(-1, fade_ms=900)
                return
            except (pygame.error, OSError) as error:
                print(f"[audio] Bỏ qua nhạc lỗi {path}: {error}")
        try:
            pygame.mixer.music.load(io.BytesIO(music.render(name)), "wav")
            pygame.mixer.music.play(-1, fade_ms=900)
        except pygame.error as error:
            print(f"[audio] Không phát được nhạc nền: {error}")


def export_music(folder: Path) -> int:
    """Ghi các bài tự soạn còn thiếu ra assets/audio/."""
    written = 0
    for name in music.SONGS:
        path = folder / "audio" / f"{name}.wav"
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(music.render(name))
        written += 1
    return written
