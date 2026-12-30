"""Tập võ ở Bờ Sông Luyện Võ: nhân vật nâng tạ vàng, đấm bao, và chuyện trò của Thầy tư móm với Học trò.

Hình thân người nằm ở assets/characters/tap (chủ dự án đưa), đầu, tóc, nón là của chính người chơi. Hai hình nâng tạ nhìn
thẳng, hai hình đấm nhìn sang phải; đứng bên phải bao thì cả hình lật lại.
"""
from __future__ import annotations

import random

import pygame

from ..art import avatar
from ..core import data

SIZE = (200, 128)                             # khung chung của cả bốn hình, chân ở giữa và cách đáy FOOT pixel
FOOT = 4
REACH = 36                                    # đứng cách tim bao chừng này thì găng vừa chạm bao
# hình -> (cột nằm giữa thân, hàng ở cổ áo); hàng tính từ đỉnh ảnh
BODIES = {"ta_ha": (35, 1), "ta_nang": (35, 15), "dam_thu": (15, 21), "dam_ra": (18, 6)}
STRAIN = pygame.Rect(22, 0, 30, 13)           # mặt gồng trong hình nâng tạ
GLARE = pygame.Rect(2, 0, 29, 12)             # mắt trong hình thủ, dùng cho cả hình đấm
SECONDS = data.TRAIN_REST + 0.05              # một lượt tập, dài hơn giờ nghỉ của bộ luật một chút để lượt sau không bị từ chối
LIFT = ((0.0, "ta_ha"), (0.45, "ta_nang"), (1.55, "ta_ha"))
PUNCH = tuple((beat * 0.5 + shift, pose) for beat in range(4) for shift, pose in ((0.0, "dam_thu"), (0.2, "dam_ra"), (0.38, "dam_thu")))
SHOUTS = {"rack": "Hự!", "dummy": "Cốp!", "bag": "Bịch!"}
WORDS = {"rack": "Nâng tạ", "dummy": "Đánh mộc nhân", "bag": "Đấm bao"}      # chữ giữa đáy màn hình
_made: dict = {}                              # (đầu tóc, tư thế, hướng) -> hình đã ghép


def kind(action: str) -> str:
    """train:bag2 hoặc bag2 -> bag"""
    return action.rpartition(":")[2].rstrip("0123456789")


def _heart(prop, assets) -> int:
    """Cột nằm giữa thân bao; hình bao cát có cái giá nên không nằm giữa ảnh."""
    picture = prop.picture(assets)
    return prop.x - picture.get_width() // 2 + picture.get_bounding_rect().centerx


def side(prop, x: float, assets) -> int:
    """Đứng ở cột `x` thì món đồ nằm bên phải (1) hay bên trái (-1)."""
    return 1 if kind(prop.action) == "rack" or _heart(prop, assets) >= x else -1


def place(prop, game_map, assets) -> tuple[int, int]:
    """Chỗ đứng để tập với món này: găng vừa chạm bao. Vướng thứ khác thì đứng chỗ đứng thường của nó."""
    if kind(prop.action) == "rack":
        return prop.stand
    spot = (_heart(prop, assets) - side(prop, prop.stand[0], assets) * REACH, prop.stand[1])
    return prop.stand if game_map.blocked(*spot) else spot


def forget() -> None:
    """Xưởng hình vừa đổi hình: ghép lại từ đầu."""
    _made.clear()


def turned(assets, look: dict, pose: str, side: int) -> pygame.Surface:
    """Như figure nhưng nhớ lại, và lật ngang khi món đồ nằm bên trái."""
    key = (id(assets), *(look.get(slot) for slot in ("face", "hair", "hat")), pose, side)
    if key not in _made:
        if len(_made) > 60:
            _made.clear()
        picture = figure(assets, look, pose)
        _made[key] = pygame.transform.flip(picture, True, False) if side < 0 else picture
    return _made[key]


def _head(assets, look: dict, face: bool) -> tuple[pygame.Surface, int]:
    """Đầu của người chơi nhìn sang phải, đã bỏ thân, và hàng pixel của cổ. Tóc dài quá vai vẫn còn."""
    worn = {slot: look[slot] for slot in ("face", "hair", "hat") if look.get(slot) and (face or slot != "face")}
    full, bare = assets.avatar(worn, "right").copy(), assets.avatar({}, "right")
    foot = full.get_height() - avatar.foot(full)
    neck = foot - (avatar.H - 3) + avatar.OY + avatar.HEAD_ROWS
    dx, dy = (full.get_width() - bare.get_width()) // 2, foot - (bare.get_height() - avatar.foot(bare))
    for y in range(neck, full.get_height()):
        for x in range(full.get_width()):
            spot = (x - dx, y - dy)
            if 0 <= spot[0] < bare.get_width() and 0 <= spot[1] < bare.get_height() and bare.get_at(spot) == full.get_at((x, y)):
                full.set_at((x, y), (0, 0, 0, 0))
    return full, neck


def figure(assets, look: dict, pose: str) -> pygame.Surface:
    """Người chơi đang tập, ghép từ thân có sẵn với đầu của họ."""
    body, (middle, collar) = assets.image(f"characters/tap/{pose}"), BODIES[pose]
    head, neck = _head(assets, look, face=pose == "ta_ha")
    frame, left = pygame.Surface(SIZE, pygame.SRCALPHA), SIZE[0] // 2 - middle
    top = SIZE[1] - FOOT - body.get_bounding_rect().bottom
    place = (SIZE[0] // 2 - head.get_width() // 2 + 1, top + collar - neck + 1)
    if pose.startswith("ta"):                             # đầu che cổ áo, mặt gồng nằm trên đầu
        shape = body.copy()
        if pose == "ta_nang":
            shape.fill((0, 0, 0, 0), STRAIN)
        frame.blit(shape, (left, top))
        frame.blit(head, place)
        if pose == "ta_nang":
            frame.blit(body, (left + STRAIN.x + 1, top + collar - 17), STRAIN)
    else:                                                 # găng tay che cằm
        frame.blit(head, place)
        if pose == "dam_ra":
            thu = assets.image("characters/tap/dam_thu")
            frame.blit(thu, (SIZE[0] // 2 - BODIES["dam_thu"][0] + GLARE.x, top + collar - BODIES["dam_thu"][1]), GLARE)
        frame.blit(body, (left, top))
    return frame


class Workout:
    """Một lượt tập đang diễn ra trên máy người chơi. Điểm và Thể lực do bộ luật tính, đây chỉ là hình."""

    def __init__(self, prop, side: int = 1):
        self.prop, self.action, self.kind = prop, prop.action, kind(prop.action)
        self.side = side                                  # 1: bao ở bên phải người chơi
        self.t, self.again = 0.0, False                   # again: đã bấm thêm, hết lượt này thì tập tiếp
        self.gains: dict = {}                             # chỉ số vừa tăng, chờ tới cú đầu tiên thì hiện
        self.steps = LIFT if self.kind == "rack" else PUNCH

    def pose_at(self, t: float) -> str:
        return next(pose for start, pose in reversed(self.steps) if t >= start)

    @property
    def pose(self) -> str:
        return self.pose_at(self.t)

    def update(self, dt: float) -> bool:
        """Trôi thêm `dt` giây. True là vừa đấm trúng hoặc vừa nhấc tạ lên."""
        before = self.pose
        self.t += dt
        return self.pose != before and self.pose in ("ta_nang", "dam_ra")

    @property
    def over(self) -> bool:
        return self.t >= SECONDS


# ------------------------------------------------------------ Thầy tư móm và Học trò
# Mỗi chuyện là các lượt nói nối nhau: t là thầy, h là học trò.
CHATS = (
    (("t", "Tấn cho vững! Chân run là hỏng."), ("h", "Dạ thầy, con đứng từ sáng tới giờ rồi..."), ("t", "Vậy đứng tới chiều luôn!")),
    (("h", "Thầy ơi, chừng nào con mới được học chiêu lớn?"), ("t", "Đấm hết ngàn cái bao này đi rồi tính.")),
    (("h", "Chín trăm chín mươi tám, chín trăm chín mươi chín..."), ("t", "Nãy giờ thầy đếm mới có ba chục à nghen!"), ("h", "Ủa, thầy đếm thiệt hả?")),
    (("t", "Hồi trẻ thầy vác tạ này chạy quanh làng ba vòng."), ("h", "Bữa trước thầy nói hai vòng mà thầy?"), ("t", "Thì... bữa nay thầy nhớ kỹ hơn.")),
    (("h", "Con đói quá thầy ơi."), ("t", "Tập xong thầy dắt ra chợ ăn cơm tấm."), ("h", "Con đấm thêm trăm cái nữa liền!")),
    (("t", "Trộm Gà mà bén mảng tới đây thì biết tay ta."), ("h", "Bữa trước nó lấy cái nón của thầy đó."), ("t", "Suỵt! Nói nhỏ thôi.")),
    (("h", "Thầy ơi, Bảng Vàng có tên con chưa?"), ("t", "Có tên thầy là được rồi, con lo tập đi.")),
)
# Người chơi vừa tập xong một lượt; {name} là tên người chơi.
PRAISE = {
    "rack": ((("t", "Khá lắm {name}! Lưng thẳng, hít sâu vô!"),), (("h", "Trời, {name} nâng nhẹ như gánh rau!"), ("t", "Con coi mà học theo kìa.")),
             (("t", "{name} ráng thêm cái nữa! Sắp ra dáng lực sĩ rồi."),), (("h", "Tạ vàng đó nặng lắm, con nhấc hoài hổng nổi!"),)),
    "bag": ((("t", "Đấm phải xoay hông, đúng rồi đó {name}!"),), (("h", "{name} đấm bay bụi luôn thầy ơi!"), ("t", "Vậy mới gọi là đấm chớ.")),
            (("t", "Thủ cao tay lên {name}, coi chừng hở mặt!"),), (("h", "Bao này mới vá hôm qua đó nghen {name}!"),)),
    "dummy": ((("t", "Mộc nhân không biết đau, cứ đánh mạnh vô {name}!"),), (("h", "{name} đánh mộc nhân nghe cốp cốp đã tai ghê!"),)),
}
TIRED = ((("t", "{name} thở hết hơi rồi, nghỉ tay ăn miếng đi."),), (("h", "Mệt thì ra chợ mua ly trà đá nghen {name}!"),))
TALK = {"t": "tu_mom", "h": "hoc_tro"}
REST = (7, 14)                                # im bao nhiêu giây giữa hai câu chuyện
LINE = 3.2                                    # một câu hiện bao lâu


class Banter:
    """Hai thầy trò nói chuyện qua lại, thấy người chơi tập thì bình phẩm."""

    def __init__(self):
        self.queue: list[tuple[str, str]] = []            # các câu còn lại của câu chuyện đang kể
        self.said: tuple[str, str] | None = None          # (mã NPC, câu đang nói)
        self.left, self.quiet, self.calm, self.last = 0.0, 3.0, 0.0, None

    def tell(self, story, name: str = "") -> None:
        self.queue = [(TALK[who], line.format(name=name)) for who, line in story]
        self._next()

    def _next(self) -> None:
        self.said = self.queue.pop(0) if self.queue else None
        self.left = LINE if self.said else 0.0
        if not self.said:
            self.quiet = random.uniform(*REST)

    def react(self, topic: str, name: str) -> None:
        """Người chơi vừa tập (rack, bag, dummy) hoặc vừa kiệt sức (tired). Khen vừa vừa thôi, không phải lượt nào cũng nói."""
        if self.calm <= 0:
            self.calm = 5.0 if topic == "tired" else 7.0
            self.tell(self._fresh(TIRED if topic == "tired" else PRAISE[topic]), name)

    def _fresh(self, stories):
        self.last = random.choice([story for story in stories if story is not self.last])
        return self.last

    def update(self, dt: float) -> None:
        self.calm = max(0.0, self.calm - dt)
        if self.said:
            self.left -= dt
            if self.left <= 0:
                self._next()
        else:
            self.quiet -= dt
            if self.quiet <= 0:
                self.tell(self._fresh(CHATS))
