"""Thú cưng (24x20). Người chơi, dân làng, NPC và boss đều dùng form nhân vật trong avatar.py."""
from __future__ import annotations

from .pen import INK, ellipse, flip, line, new, outline, poly, ramp, rect, sheet, volume


# ------------------------------------------------------------ thú cưng (24x20, 2 hàng trái/phải)
def pet(style: str):
    main, belly = {"cho": ((226, 164, 82), (255, 232, 190)),
                   "meo": ((168, 160, 158), (244, 240, 236)),
                   "ga": ((255, 216, 78), (255, 240, 160)),
                   "nghe": ((112, 104, 118), (170, 160, 170))}[style]
    colors = ramp(main)
    shifts = ((-1, -1), (-3, -4))

    def draw(step):
        frame = new(24, 20)
        if style == "ga":
            hop = -1 if step else 0
            for x in (9, 13):
                rect(frame, (236, 128, 48), x + (1 if step else 0), 16, 1, 3)
            volume(frame, lambda s, c: (ellipse(s, c, 5, 8 + hop, 14, 10),
                                        ellipse(s, c, 3, 3 + hop, 10, 10),
                                        poly(s, c, (17, 11 + hop), (21, 7 + hop), (19, 14 + hop))),
                   colors, shifts)
            rect(frame, INK, 5, 7 + hop, 2, 2)
            poly(frame, (240, 120, 40), (3, 8 + hop), (0, 10 + hop), (3, 11 + hop))
            return outline(frame)
        legs = ((5, 0), (8, 1), (15, 1), (18, 0)) if not step else ((4, 1), (9, 0), (14, 0), (19, 1))
        for x, short in legs:
            rect(frame, colors[0], x, 14, 2, 5 - short)
        volume(frame, lambda s, c: (ellipse(s, c, 6, 8, 16, 9), ellipse(s, c, 1, 2, 12, 11)),
               colors, shifts)
        ellipse(frame, belly, 1, 8, 7, 5)
        rect(frame, INK, 4, 6, 2, 3)
        rect(frame, (255, 255, 255), 4, 6, 1, 1)
        rect(frame, INK, 1, 9, 2, 1)
        if style == "cho":
            poly(frame, colors[0], (7, 2), (12, 3), (12, 9), (9, 7))
            line(frame, colors[1], 21, 10, 22, 5 + step, 2)
            rect(frame, (214, 50, 50), 8, 12, 5, 1)
        elif style == "meo":
            poly(frame, colors[1], (2, 5), (2, 1), (6, 3))
            poly(frame, colors[1], (8, 3), (11, 1), (12, 5))
            line(frame, colors[1], 21, 11, 22, 4 + step, 1)
            for x in (12, 15, 18):
                line(frame, colors[0], x, 8, x, 11)
        else:
            line(frame, (236, 226, 204), 9, 3, 13, 1, 2)
            rect(frame, (196, 140, 140), 1, 9, 4, 3)
            line(frame, colors[0], 21, 10, 22, 14 + step)
        return outline(frame)
    left = [draw(0), draw(1)]
    return sheet(left + [flip(frame) for frame in left], 2)


PET = {"pet_ga": "ga", "pet_cho": "cho", "pet_meo": "meo", "pet_nghe": "nghe"}


def build() -> dict:
    """Đường dẫn trong assets/ -> hàm vẽ."""
    out = {}
    for key, style in PET.items():
        out[f"characters/pet/{key}"] = lambda a=style: pet(a)
    return out
