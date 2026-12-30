"""Nhạc nền làng quê tự soạn, dựng thành file WAV lặp liền mạch.

Mỗi bài gồm giai điệu, bè trầm và tiếng gõ song loan, viết trên thang ngũ cung (Đô Rê Mi Sol La).
Nốt viết dạng "G4:2": tên nốt, quãng tám, độ dài tính bằng móc đơn. "-" là dấu lặng.
"""
from __future__ import annotations

import io
import wave
from array import array
from dataclasses import dataclass
from math import exp, pi, sin

RATE = 16000
BAR = 8                                 # số móc đơn trong một ô nhịp
SEMITONE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


@dataclass(frozen=True)
class Song:
    tempo: int                          # số nốt đen mỗi phút
    voice: str                          # pluck: đàn tranh, flute: sáo trúc
    melody: str
    bass: str                           # một nốt cho mỗi ô nhịp
    knock: tuple                        # các móc đơn có tiếng song loan


SONGS = {
    "market": Song(108, "pluck", """
        G4:1 A4:1 C5:2 D5:1 E5:1 D5:2   C5:1 A4:1 G4:2 A4:4   C5:1 D5:1 E5:2 G5:1 E5:1 D5:2   E5:1 D5:1 C5:2 D5:4
        G4:1 A4:1 C5:2 D5:1 E5:1 D5:2   C5:1 A4:1 G4:2 A4:4   C5:1 D5:1 E5:2 G5:1 E5:1 D5:2   C5:1 A4:1 G4:2 C5:4
        G5:2 A5:1 G5:1 E5:2 D5:2   E5:1 G5:1 E5:1 D5:1 C5:4   A4:2 C5:1 D5:1 E5:2 D5:2   C5:1 A4:1 G4:2 A4:4
        G5:2 A5:1 G5:1 E5:2 G5:2   A5:1 G5:1 E5:1 D5:1 E5:4   D5:2 E5:1 D5:1 C5:2 A4:2   G4:1 A4:1 D5:2 C5:4
        """, "C3 A2 C3 G2 C3 A2 C3 C3 C3 A2 A2 A2 C3 A2 D3 C3", (2, 6)),
    "farm": Song(76, "flute", """
        A4:3 C5:1 D5:4   E5:3 D5:1 C5:2 A4:2   G4:3 A4:1 C5:2 D5:2   A4:6 -:2
        E5:3 G5:1 E5:4   D5:3 C5:1 A4:2 C5:2   D5:3 E5:1 D5:2 C5:2   A4:6 -:2
        C5:2 A4:2 G4:4   A4:3 C5:1 D5:2 E5:2   G5:3 E5:1 D5:2 C5:2   A4:6 -:2
        """, "A2 A2 C3 A2 C3 D3 G2 A2 C3 D3 C3 A2", (4,)),
    "bamboo": Song(126, "pluck", """
        A4:1 A4:1 C5:1 A4:1 D5:2 C5:2   A4:1 G4:1 A4:2 E4:4   A4:1 A4:1 C5:1 D5:1 E5:2 D5:2   C5:1 D5:1 C5:2 A4:4
        A4:1 A4:1 C5:1 A4:1 D5:2 C5:2   A4:1 G4:1 A4:2 E4:4   G4:1 G4:1 A4:1 C5:1 D5:2 E5:2   D5:1 C5:1 G4:2 A4:4
        E5:2 E5:1 G5:1 A5:2 G5:2   E5:1 D5:1 E5:2 C5:4   D5:2 D5:1 E5:1 G5:2 E5:2   D5:1 C5:1 D5:2 A4:4
        E5:2 E5:1 G5:1 A5:2 G5:2   E5:1 G5:1 E5:1 D5:1 C5:4   D5:1 E5:1 D5:1 C5:1 A4:2 G4:2   E4:1 G4:1 A4:6
        """, "A2 A2 A2 A2 A2 A2 G2 A2 A2 C3 G2 D3 A2 C3 D3 A2", (0, 3, 6)),
    "tower": Song(112, "pluck", """
        A4:2 E4:1 A4:1 C5:2 A4:2   G4:1 A4:1 G4:1 E4:1 D4:4   E4:2 G4:1 A4:1 C5:2 D5:2   E5:1 D5:1 C5:1 G4:1 A4:4
        A4:2 E4:1 A4:1 C5:2 A4:2   G4:1 A4:1 G4:1 E4:1 D4:4   E4:1 E4:1 G4:1 A4:1 D5:2 C5:2   A4:1 G4:1 E4:2 A4:4
        E5:3 D5:1 E5:2 G5:2   A5:2 G5:1 E5:1 D5:4   E5:1 D5:1 C5:1 D5:1 E5:2 A4:2   G4:1 A4:1 C5:2 D5:4
        E5:3 D5:1 E5:2 G5:2   A5:1 G5:1 E5:1 G5:1 A5:4   G5:1 E5:1 D5:2 C5:1 D5:1 E5:2   D5:1 C5:1 G4:2 A4:4
        """, "A2 G2 A2 A2 A2 G2 D3 A2 C3 D3 A2 G2 C3 D3 C3 A2", (0, 2, 4, 7)),
    "maze": Song(96, "pluck", """
        E4:1 -:1 G4:1 A4:1 B4:3 -:1   A4:1 G4:1 E4:2 D4:4   E4:1 -:1 G4:1 A4:1 B4:2 D5:2   B4:1 A4:1 G4:2 E4:4
        E4:1 -:1 G4:1 A4:1 B4:3 -:1   D5:1 B4:1 A4:2 G4:4   A4:1 G4:1 E4:1 G4:1 A4:2 B4:2   G4:1 E4:1 D4:2 E4:4
        E5:3 D5:1 B4:4   D5:2 B4:1 A4:1 G4:4   A4:1 B4:1 D5:2 E5:2 D5:2   B4:1 D5:1 A4:2 B4:4
        E5:3 D5:1 B4:2 G4:2   A4:2 B4:1 A4:1 G4:2 E4:2   D4:1 E4:1 G4:2 A4:2 G4:2   E4:1 D4:1 E4:6
        """, "E3 D3 E3 E3 E3 G2 A2 E3 E3 G2 D3 E3 E3 A2 D3 E3", (0, 5)),
}


def notes(text: str) -> list[tuple[int, int]]:
    """[(cao độ MIDI, số móc đơn)]; cao độ 0 là dấu lặng."""
    out = []
    for token in text.split():
        name, _, length = token.partition(":")
        pitch = 0 if name == "-" else 12 * (int(name[1]) + 1) + SEMITONE[name[0]]
        out.append((pitch, int(length or BAR)))
    return out


def _tone(voice: str, pitch: int, seconds: float) -> array:
    """Một nốt đã có độ vang; pluck và bass tắt dần, flute ngân đều có rung."""
    step = 440 * 2 ** ((pitch - 69) / 12) / RATE
    table, size = _WAVES[voice], 512
    total = int(RATE * (seconds * 1.05 if voice == "flute" else min(1.6, seconds + 0.7)))
    decay = 1.0 if voice == "flute" else exp(-(4.2 if voice == "pluck" else 3.0) / RATE)
    attack, release = (RATE // 14, RATE // 8) if voice == "flute" else (40, RATE // 20)
    out, phase, level = array("f", bytes(4 * total)), 0.0, _LEVEL[voice]
    for i in range(total):
        out[i] = table[int(phase * size) % size] * level * min(1.0, i / attack, (total - i) / release)
        bend = 1 + 0.006 * sin(i * 2 * pi * 5.2 / RATE) if voice == "flute" and i > RATE // 4 else 1
        phase += step * bend
        level *= decay
    return out


def _wave(*parts) -> list[float]:
    return [sum(weight * sin(2 * pi * k * i / 512) for k, weight in enumerate(parts, 1)) for i in range(512)]


_WAVES = {"pluck": _wave(0.62, 0.30, 0.16, 0.08, 0.05), "flute": _wave(0.85, 0.12, 0.06), "bass": _wave(0.8, 0.22)}
_LEVEL = {"pluck": 0.34, "flute": 0.24, "bass": 0.26}


def _knock() -> array:
    total = RATE // 16
    return array("f", [0.13 * sin(2 * pi * 1150 * i / RATE) * exp(-i * 70 / RATE) for i in range(total)])


def render(name: str) -> bytes:
    """Dựng cả bài thành WAV. Đuôi nốt cuối vòng về đầu bài nên lặp lại không bị hụt."""
    song = SONGS[name]
    beat = 60 / song.tempo / 2
    melody, bass = notes(song.melody), notes(song.bass)
    size = int(RATE * beat * BAR * len(bass))
    mix, cache = array("f", bytes(4 * size)), {}

    def put(voice, pitch, at, length):
        key = (voice, pitch, length)
        if key not in cache:
            cache[key] = _tone(voice, pitch, length * beat)
        _add(mix, cache[key], int(RATE * beat * at))

    at = 0
    for pitch, length in melody:
        if pitch:
            put(song.voice, pitch, at, length)
        at += length
    tap = _knock()
    for bar, (pitch, _length) in enumerate(bass):
        put("bass", pitch, bar * BAR, 3)
        put("bass", pitch + 7 if pitch != 50 else pitch + 5, bar * BAR + 4, 3)      # quãng năm, riêng Rê lên Sol
        for spot in song.knock:
            _add(mix, tap, int(RATE * beat * (bar * BAR + spot)))
    samples = array("h", [int(max(-1.0, min(1.0, value)) * 30000) for value in mix])
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(samples.tobytes())
    return out.getvalue()


def _add(mix: array, sound: array, start: int) -> None:
    size = len(mix)
    for i, value in enumerate(sound, start):
        mix[i % size] += value
