"""Kiểu vẽ nét 1920x1080 kèm ánh sáng 2,5D, dùng cho bản đồ có `fine=True` (hiện là Đỉnh Các).

Bình thường cảnh vẽ ở 480x270 rồi phóng to nên mỗi điểm ảnh thành ô vuông 4x4. Ở đây hình được dựng lại đường nét
(cạnh chéo và cong trơn, không nhòe), vẽ thẳng lên tấm 1920x1080, thêm viền sáng, bóng đổ và quầng đèn.
Giao diện vẫn vẽ ở 960x540 trên một tấm trong suốt rồi dán đè lên, xem App.present.
"""
from __future__ import annotations

from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

import pygame

K = 4                                       # mấy điểm ảnh cho mỗi đơn vị thế giới: cửa sổ rộng từ 1440 thì 4, nhỏ hơn thì 3 cho nhẹ máy (tune)
SIZE = (1920, 1080)                         # cỡ tấm vẽ ứng với K
FULL = (1920, 1080)
SQUASH, LEAN, DARK = 0.34, 0.5, 105         # bóng đổ: bẹp còn mấy phần, ngả sang phải bao nhiêu, đậm bao nhiêu
RIM = (60, 54, 82)                          # viền sáng phía ngọn đèn
AURA = ((104, 88, 255), (255, 40, 158))     # quầng dưới chân boss: thường, cuồng nộ


def grain(view: pygame.Surface) -> int:
    """Lớp vẽ này có mấy điểm ảnh cho mỗi đơn vị: tấm của kiểu vẽ nét là K, các lớp khác là 1."""
    return K if view.get_width() == SIZE[0] else 1


def tune(width: int) -> None:
    """Chọn K theo bề rộng cửa sổ. Đổi thì bỏ hết hình đã dựng ở cỡ cũ."""
    global K, SIZE
    k = 4 if width >= 1440 else 3
    if k != K:
        K, SIZE = k, (480 * k, 270 * k)
        for memory in (pictures, _stamps, _shades):
            memory.rows.clear()
            memory.used = 0


def scaled(value: float) -> int:
    """Đổi số đo ghi theo tấm 1920x1080 sang tấm đang dùng."""
    return max(1, round(value * K / 4))


class Memory:
    """Nhớ hình đã dựng, đầy thì bỏ hình lâu không dùng. Giữ cả ảnh gốc để id không bị dùng lại."""

    def __init__(self, room: int):
        self.room, self.used, self.rows = room, 0, OrderedDict()      # room: tổng số điểm ảnh được nhớ

    def get(self, picture, extra, make):
        key = (id(picture), extra)
        if key in self.rows:
            self.rows.move_to_end(key)
            return self.rows[key][1]
        made = make()
        self.rows[key] = picture, made
        self.used += made.get_width() * made.get_height()
        while self.used > self.room and len(self.rows) > 1:
            _key, (_old, gone) = self.rows.popitem(last=False)
            self.used -= gone.get_width() * gone.get_height()
        return made


pictures, _stamps, _shades = Memory(24_000_000), Memory(16_000_000), Memory(8_000_000)


# ------------------------------------------------------------ làm nét
def smooth(picture: pygame.Surface, size, room: int = 24_000) -> pygame.Surface:
    """Dựng lại đường nét ở cỡ lớn rồi thu về đúng cỡ, nên cạnh trơn mà màu không nhòe. Hình nhỏ hơn `room` điểm thì dựng kỹ hơn."""
    big = pygame.transform.scale2x(pygame.transform.scale2x(picture))
    if picture.get_width() * picture.get_height() < room:
        big = pygame.transform.scale2x(big)
    return pygame.transform.smoothscale(big, size)


def solid(picture: pygame.Surface) -> pygame.Surface:
    """Dựng khối: trên sáng dưới tối dần, một viền sáng chạy dọc phía có đèn."""
    width, height = picture.get_size()
    slope = pygame.Surface((1, 8))
    for y in range(8):
        slope.set_at((0, y), (round(255 - 5.4 * y),) * 3)
    picture.blit(pygame.transform.smoothscale(slope, (width, height)) if height >= 8 else pygame.transform.scale(slope, (width, height)),
                 (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    body = pygame.mask.from_surface(picture, 140)
    for step, part in ((scaled(3), 1.0), (scaled(7), 0.5)):
        edge = body.copy()
        edge.erase(body, (-step, step // 2))
        picture.blit(edge.to_surface(setcolor=(*(round(value * part) for value in RIM), 0), unsetcolor=(0, 0, 0, 0)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return picture


def grown(picture: pygame.Surface, percent: int) -> pygame.Surface:
    """Hình nhân vật, đồ vật đã làm nét và dựng khối, to gấp K lần."""
    return solid(smooth(picture, [max(1, round(value * percent / 100)) * K for value in picture.get_size()]))


def stamp(picture: pygame.Surface) -> pygame.Surface:
    """Hình nhỏ của hiệu ứng (mũi tên, đầu rồng): chỉ làm nét. Chỉ đưa vào ảnh đã nhớ sẵn."""
    return _stamps.get(picture, "", lambda: smooth(picture, [value * K for value in picture.get_size()], 6_000))


# ------------------------------------------------------------ ánh sáng
def depth(y: float) -> float:
    """Chân vật ở độ cao `y` của bản đồ thì sáng bao nhiêu: phía tường lùi vào tối, phía trước sáng rõ."""
    k = min(1.0, max(0.0, (y - 90) / 120))
    return 0.66 + 0.3 * k * k * (3 - 2 * k)


def dim(picture: pygame.Surface, y: float) -> pygame.Surface:
    """Đồ đạc đứng ở `y` tối theo chiều sâu của phòng."""
    def make():
        result, tone = picture.copy(), round(255 * depth(y))
        result.fill((tone, tone, min(255, tone + 6)), special_flags=pygame.BLEND_RGB_MULT)
        return result
    return pictures.get(picture, int(y), make)


_lamps: dict = {}


def lamp(size, color, power: float) -> pygame.Surface:
    """Quầng sáng tròn mờ dần ra mép, để cộng vào cảnh bằng BLEND_RGB_ADD."""
    key = (*size, *color, round(power, 2))
    if key not in _lamps:
        if None not in _lamps:                             # quầng trắng gốc chỉ tính một lần, các màu khác nhân từ đó ra
            white = _lamps[None] = pygame.Surface((64, 64))
            for x in range(64):
                for y in range(64):
                    white.set_at((x, y), (round(255 * max(0.0, 1 - ((x - 31.5) ** 2 + (y - 31.5) ** 2) ** 0.5 / 32) ** 1.8),) * 3)
        small = _lamps[None].copy()
        small.fill([min(255, round(value * power)) for value in color], special_flags=pygame.BLEND_RGB_MULT)
        _lamps[key] = pygame.transform.smoothscale(small, size)
    return _lamps[key]


def shine(target, x: float, y: float, size, color, power: float) -> None:
    glow = lamp(size, color, power)
    target.blit(glow, glow.get_rect(center=(round(x), round(y))), special_flags=pygame.BLEND_RGB_ADD)


def ground(picture: pygame.Surface, wall: int, lights) -> pygame.Surface:
    """Nền phòng: làm nét, tường lùi ra sau, đèn hắt sáng. `lights`: chỗ những ngọn lửa trên bản đồ."""
    width, height = (value * K for value in picture.get_size())
    result = pygame.transform.smoothscale(pygame.transform.scale2x(pygame.transform.scale2x(picture)), (width, height)).convert()
    back = pygame.Rect(0, 0, width, wall * K)              # tường ở xa nên mềm nét hơn sàn một chút
    soft = pygame.transform.smoothscale(result.subsurface(back), (width // 2, back.h // 2))
    result.blit(pygame.transform.smoothscale(soft, back.size), back)
    slope = pygame.Surface((1, height))
    for y in range(height):
        tone = round(255 * depth(y / K))
        slope.set_at((0, y), (tone, tone, min(255, tone + 6)))
    result.blit(pygame.transform.scale(slope, (width, height)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    for x, y in lights:
        shine(result, x * K, y * K, (scaled(1040), scaled(840)), (255, 143, 51), 0.3)
        shine(result, x * K, y * K, (scaled(300), scaled(260)), (255, 190, 110), 0.28)
    return result


def shadow(picture: pygame.Surface, high: float) -> tuple[pygame.Surface, int]:
    """Bóng đổ nằm trên sàn của một hình; `high` là từ mép trên hình tới mặt đất (điểm ảnh). Trả về (bóng, cách mặt đất)."""
    def make():
        width, tall = picture.get_width(), min(picture.get_height(), max(8, round(high)))
        small = max(1, width // 8), max(1, round(tall * SQUASH / 8))
        flat = pygame.transform.smoothscale(picture.subsurface((0, 0, width, tall)), small)
        flat.fill((0, 0, 0, DARK), special_flags=pygame.BLEND_RGBA_MULT)
        reach = round(small[1] / SQUASH * LEAN)
        layer = pygame.Surface((small[0] + reach + 4, small[1] + 2), pygame.SRCALPHA)      # một điểm ở đây là 8 điểm trên màn hình
        for y in range(small[1]):                          # đầu ngả xa, chân đứng yên
            layer.blit(flat, (2 + round(reach * (1 - y / small[1])), y + 1), (0, y, small[0], 1))
        half = pygame.transform.box_blur(pygame.transform.smoothscale(layer, (layer.get_width() * 2, layer.get_height() * 2)), 2)
        return pygame.transform.smoothscale(half, (layer.get_width() * 8, layer.get_height() * 8))
    return _shades.get(picture, round(high / 8), make), round(high * SQUASH)


_drafts: dict = {}


def draft(size, clean: bool = True) -> pygame.Surface:
    """Tấm nháp trong suốt dùng đi dùng lại, vẽ xong phải dán ngay. `clean=False`: người dùng tự xóa phần đã vẽ.

    Mỗi khung mà xin một tấm to mới thì mất cả mili giây.
    """
    if clean not in _drafts:
        _drafts[clean] = pygame.Surface(FULL, pygame.SRCALPHA).convert_alpha()
    part = _drafts[clean].subsurface((0, 0, *size))
    if clean:
        part.fill((0, 0, 0, 0))
    return part


# ------------------------------------------------------------ đưa ra cửa sổ
_hands = ThreadPoolExecutor(4, "thu-nho")      # smoothscale nhả khóa của Python nên bốn luồng chạy cùng lúc được thật


def fit(picture: pygame.Surface, target: pygame.Surface) -> None:
    """Đưa tấm vẽ nét vào cửa sổ khác cỡ, chia bốn dải ngang làm cùng lúc cho nhanh."""
    (width, tall), (wide, high) = picture.get_size(), target.get_size()
    parts = next(n for n in (4, 3, 2, 1) if high % n == tall % n == 0)      # chia không đều thì lộ mối nối
    tall, high = tall // parts, high // parts
    strips = [(picture.subsurface((0, i * tall, width, tall)), target.subsurface((0, i * high, wide, high))) for i in range(parts)]
    for job in [_hands.submit(pygame.transform.smoothscale, source, (wide, high), place) for source, place in strips]:
        job.result()


# ------------------------------------------------------------ dán giao diện lên cảnh
def lay(sheet: pygame.Surface, target: pygame.Surface) -> None:
    """Dán tấm giao diện trong suốt lên cảnh, chỉ những chỗ có hình, phóng cho vừa cửa sổ."""
    grow = target.get_width() / sheet.get_width()
    wide, high = sheet.get_width() // 120, sheet.get_height() // 60
    small = pygame.mask.from_surface(pygame.transform.smoothscale(sheet, (120, 60)), 0)      # mỗi điểm là một ô 8x9 của tấm giao diện
    areas = [area.inflate(2, 2) for area in small.get_bounding_rects()]
    while areas:
        area = areas.pop()
        while (index := area.collidelist(areas)) >= 0:       # khung chồng nhau thì gộp lại, khỏi dán hai lần
            area = area.union(areas.pop(index))
        area = pygame.Rect(area.x * wide, area.y * high, area.w * wide, area.h * high).clip(sheet.get_rect())
        part = sheet.subsurface(area)
        if grow != 1:
            whole = grow == int(grow)
            part = pygame.transform.scale_by(part, int(grow) if whole else 2)
            if not whole:                                  # tỷ lệ lẻ: phóng 2x rồi chỉnh lại cho chữ đều nét
                part = pygame.transform.smoothscale(part, (round(area.right * grow) - round(area.x * grow), round(area.bottom * grow) - round(area.y * grow)))
        target.blit(part, (round(area.x * grow), round(area.y * grow)))


def veil(view: pygame.Surface, amount: float, color=(18, 12, 40)) -> None:
    """Phủ màu lên cả tấm vẽ nét, nhanh hơn dán một lớp trong suốt cỡ 1920x1080."""
    view.fill([min(255, round(255 * (1 - amount) + value * amount * 2.5)) for value in color], special_flags=pygame.BLEND_RGB_MULT)


class Pen:
    """Các hàm của pygame.draw nhưng nhận tọa độ thế giới rồi nhân lên K, để mã vẽ cũ dùng được cho tấm vẽ nét."""

    @staticmethod
    def _spot(point):
        return point[0] * K, point[1] * K

    @staticmethod
    def _area(rect):
        x, y, wide, tall = rect
        return pygame.Rect(round(x * K), round(y * K), max(1, round(wide * K)), max(1, round(tall * K)))

    def ellipse(self, view, color, rect, width=0):
        return pygame.draw.ellipse(view, color, self._area(rect), round(width * K))

    def rect(self, view, color, rect, width=0):
        return pygame.draw.rect(view, color, self._area(rect), round(width * K))

    def circle(self, view, color, center, radius, width=0):
        return pygame.draw.circle(view, color, self._spot(center), radius * K, round(width * K))

    def polygon(self, view, color, points, width=0):
        return pygame.draw.polygon(view, color, [self._spot(point) for point in points], round(width * K))

    def line(self, view, color, start, end, width=1):
        return pygame.draw.line(view, color, self._spot(start), self._spot(end), round(width * K))

    def lines(self, view, color, closed, points, width=1):
        return pygame.draw.lines(view, color, closed, [self._spot(point) for point in points], round(width * K))

    def arc(self, view, color, rect, start, stop, width=1):
        return pygame.draw.arc(view, color, self._area(rect), start, stop, round(width * K))


PEN = Pen()


def pen(view: pygame.Surface):
    """Bút vẽ hợp với lớp này."""
    return PEN if grain(view) == K else pygame.draw
