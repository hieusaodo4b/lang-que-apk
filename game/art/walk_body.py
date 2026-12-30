"""Thân ở 4 nhịp bước đi gốc, dùng khi mặc đồ vẽ theo dáng đi đó.

Mỗi nhịp là một khung 64x84 (chưa có đầu), kèm bản đồ cho biết mỗi pixel thuộc bộ phận nào.
"""
import base64
import io

import pygame

COUNT = 4
DROP = (0, 1, 0, 1)                      # đầu hạ xuống bao nhiêu pixel ở từng nhịp
PARTS = ("torso", "legs", "near", "near_hand", "far_hand")

_BODY = (
    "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"
)
_LABELS = (
    "iVBORw0KGgoAAAANSUhEUgAAAQAAAABUCAYAAABtGukzAAAELElEQVR4nO3azXGjMBjG8YedlJAiXIRLyMEl+JAS9rAl5LAl5OASckgJLiJFpA"
    "f2sNFEowgQIKGv/2/Gk5214/B+8IIACQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAMA6j9L4KI25tyMX4u87/pyG3BvgFv6zgG06EvETv5Qv7mzJnpv4F+vfr403hC8PPewE1L+M4Xf4Hww51bt4/q+1RgjJQ4"
    "uDgPr/FzoApbSxH5rU0HWerwGM2hthzVr3ovrjtVH/7QPQiB3/r5hfltpJ0t+KLxat3fkl6bnieGMruf7v0mi/fJ+JcaHzWRpj5uCwaboleHsS"
    "npz3fld4JNhzBOzhyOeqpf5TO7wkPX1t55bh70qRg6IHgFkDP0ujG7xUVhMsWRv/kevAI7Rc/6kBcP36+SkNKeKX9uegiiXAqzSUUuxcel4KlF"
    "x/385/1ffOL+0/9Z+Lf+9yIMkAWFoLxVLqejCGt9wbsEPP9b8m/O4UQyD6AHCL/r7jKS/790os9hpbbumdrJdUx1kA9Y/niKcjow6AFBN/6apn"
    "DY0R41FXexCUqsf6PzmD/Zbwb6XIQ7QBcJbGl4n3bju+t/SmX/IujbeAz/2xXrJ+1oL6p2EOHKkGXfQlwFQT9CjkiHjRz519aucv9UKYrcf622"
    "cB14nPlPpUZxV3AT5yb8BGZme45tyIBtRQ/ydpcJcDRoyd/0Np8pBkAPiOAred31lDE/jMHRHnHvl01XD0N1LUvxaf0uC+Yn5/7EEQbQDcnUB9"
    "TeBLxsnzst+z1ToEepCq/qbmvdfefRDMHQRbDxDRjypnZ91r1rPm9Mh9f8ldGtzbX3aTlH5kNPH6GnjuUVdb6THaqP88926Qr+52r/iGppuPPU"
    "+JJkmeW2T76LClAaSfQZ9UV/HP0mgKa4p+0XexpwbAi8q9gDRlrv6+9+f46m9yVVP9ja39n0qWBIYmIXXwR/PFPbfkeVN7OZD6rb9RUvxV3AVo"
    "wdrJX/OjwEtCGrvVnV8qK/5sSd5yGlizqXjvC2vjFmKf0mPMxlz/T/VEirxUMQCkupsitNGXclJzDnx6HQBre98WOzfZlgBrA9mTtBJtKeRZGl"
    "vLg0/LMZYWW9ZrAK1P+rVC81FaE6XQy7AzctW+qB0wJLgah8baU92SrhKn1mrNfUL64Oh8FHUX4C4NS8H1cFQIyUNPeqi5cXTtixoARkvNP9e8"
    "vV30641ZxmxZzhw1CB5S/4G1Wpn2seK4S0MrObG1GJNtTXxnacw17Is6A2ilKVqJIxXyE84dDM3cBtyqpdPi0Fh8n2spD0tqjDXmNpvlQFMPAk"
    "0JeUKqBinW9+Y7a8rDlKmn3I54+i2HVvoaAAAAQNX+AThYWD9d41eCAAAAAElFTkSuQmCC"
)


def _open(text: str) -> pygame.Surface:
    return pygame.image.load(io.BytesIO(base64.b64decode(text)), "walk.png")


def frames() -> list[pygame.Surface]:
    strip = _open(_BODY)
    width = strip.get_width() // COUNT
    return [strip.subsurface((i * width, 0, width, strip.get_height())).copy() for i in range(COUNT)]


def part_names() -> list[dict]:
    """Mỗi nhịp một bảng {(x, y): tên bộ phận}."""
    strip = _open(_LABELS)
    width = strip.get_width() // COUNT
    return [{(x, y): PARTS[strip.get_at((i * width + x, y)).r // 40]
             for x in range(width) for y in range(strip.get_height()) if strip.get_at((i * width + x, y)).a}
            for i in range(COUNT)]
