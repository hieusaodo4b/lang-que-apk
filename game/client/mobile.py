"""Hỗ trợ điều khiển cảm ứng và bàn phím ảo trên Android (không ảnh hưởng khi chơi trên PC)."""
from __future__ import annotations

import math
import os

import pygame

from .. import paths

BACK_KEY = getattr(pygame, "K_AC_BACK", None)
MOBILE_UI = paths.ANDROID or os.environ.get("LANGQUE_MOBILE") == "1"

# Vị trí trên canvas 960x540 (không đè lên HUD, thanh kỹ năng hay 3 phím mềm ở đáy)
TOGGLE_RECT = pygame.Rect(68, 274, 52, 28)
JOY_CENTER = (92, 412)
JOY_RADIUS = 56
JOY_HIT = 72
JOY_KNOB = 22
JOY_DEAD = 12

ACT_CENTER = (868, 418)
ACT_RADIUS = 34
DODGE_CENTER = (804, 444)
DODGE_RADIUS = 24


def is_back_key(key: int) -> bool:
    return BACK_KEY is not None and key == BACK_KEY


def screen_pos_from_finger(event, screen: pygame.Surface) -> tuple[int, int]:
    width, height = screen.get_size()
    return int(event.x * width), int(event.y * height)


class SoftKeyboard:
    """Bật bàn phím ảo Android khi chạm ô nhập chữ, tự tắt khi đóng khung hoặc chạm ra ngoài."""

    def __init__(self, enabled: bool = paths.ANDROID):
        self.enabled = enabled
        self.active = False

    def open(self, canvas_rect: pygame.Rect | None = None, view: pygame.Rect | None = None,
             canvas_size: tuple[int, int] = (960, 540)) -> None:
        if not self.enabled:
            return
        if canvas_rect is not None and view is not None and canvas_size[0] and canvas_size[1]:
            sx = view.w / canvas_size[0]
            sy = view.h / canvas_size[1]
            rect = pygame.Rect(
                int(view.x + canvas_rect.x * sx),
                int(view.y + canvas_rect.y * sy),
                max(1, int(canvas_rect.w * sx)),
                max(1, int(canvas_rect.h * sy)),
            )
            try:
                pygame.key.set_text_input_rect(rect)
            except (AttributeError, pygame.error):
                pass
        if not self.active:
            try:
                pygame.key.start_text_input()
                self.active = True
            except (AttributeError, pygame.error):
                pass

    def close(self) -> None:
        if not self.enabled or not self.active:
            return
        try:
            pygame.key.stop_text_input()
        except (AttributeError, pygame.error):
            pass
        self.active = False

    def sync(self, field_rects: list[pygame.Rect], tap_pos: tuple[int, int] | None,
             view: pygame.Rect, canvas_size: tuple[int, int], auto_open: bool = False) -> None:
        if not self.enabled:
            return
        if not field_rects:
            self.close()
            return
        if tap_pos is not None:
            hit = next((rect for rect in field_rects if rect.collidepoint(tap_pos)), None)
            if hit is not None:
                self.open(hit, view, canvas_size)
                return
            self.close()
            return
        if auto_open and not self.active:
            self.open(field_rects[0], view, canvas_size)


class TouchPad:
    """D-pad ảo (bật/tắt được) + nút Đánh/Dùng và Né hỗ trợ đa điểm trên Android."""

    def __init__(self, active: bool = MOBILE_UI):
        self.available = active
        self.visible = active
        self.joy_finger: int | None = None
        self.act_finger: int | None = None
        self.dodge_finger: int | None = None
        self.knob = JOY_CENTER
        self.vector: tuple[int, int] = (0, 0)
        self.act_held = False
        self.act_pressed = False
        self.dodge_pressed = False
        self._mouse_joy = False
        self._mouse_act = False
        self._mouse_dodge = False
        self._claimed_mouse = False
        self._joy_cache: dict[tuple, pygame.Surface] = {}
        self._btn_cache: dict[tuple, pygame.Surface] = {}

    def begin(self) -> None:
        self.act_pressed = False
        self.dodge_pressed = False

    def reset(self) -> None:
        self.joy_finger = self.act_finger = self.dodge_finger = None
        self._mouse_joy = self._mouse_act = self._mouse_dodge = False
        self._claimed_mouse = False
        self.knob = JOY_CENTER
        self.vector = (0, 0)
        self.act_held = False
        self.act_pressed = False
        self.dodge_pressed = False

    def _in_joy(self, pos: tuple[int, int]) -> bool:
        return math.hypot(pos[0] - JOY_CENTER[0], pos[1] - JOY_CENTER[1]) <= JOY_HIT

    def _in_act(self, pos: tuple[int, int]) -> bool:
        return math.hypot(pos[0] - ACT_CENTER[0], pos[1] - ACT_CENTER[1]) <= ACT_RADIUS + 8

    def _in_dodge(self, pos: tuple[int, int], in_hunt: bool) -> bool:
        return in_hunt and math.hypot(pos[0] - DODGE_CENTER[0], pos[1] - DODGE_CENTER[1]) <= DODGE_RADIUS + 8

    def _update_joy(self, pos: tuple[int, int]) -> None:
        dx = pos[0] - JOY_CENTER[0]
        dy = pos[1] - JOY_CENTER[1]
        dist = math.hypot(dx, dy)
        if dist > JOY_RADIUS - 8 and dist > 0:
            scale = (JOY_RADIUS - 8) / dist
            self.knob = (int(JOY_CENTER[0] + dx * scale), int(JOY_CENTER[1] + dy * scale))
        else:
            self.knob = (int(pos[0]), int(pos[1]))
        if dist < JOY_DEAD:
            self.vector = (0, 0)
            return
        # 8 hướng mượt: ngưỡng góc 22.5 độ
        angle = math.atan2(dy, dx)
        vx = 1 if math.cos(angle) > 0.38 else (-1 if math.cos(angle) < -0.38 else 0)
        vy = 1 if math.sin(angle) > 0.38 else (-1 if math.sin(angle) < -0.38 else 0)
        self.vector = (vx, vy)

    def _release_joy(self) -> None:
        self.joy_finger = None
        self._mouse_joy = False
        self.knob = JOY_CENTER
        self.vector = (0, 0)

    def _hit_zone(self, pos: tuple[int, int], in_hunt: bool) -> bool:
        if not self.visible:
            return False
        return self._in_joy(pos) or self._in_act(pos) or self._in_dodge(pos, in_hunt)

    def handle(self, event, screen: pygame.Surface, to_canvas, blocked: bool, in_hunt: bool) -> bool:
        """Trả về True nếu sự kiện đã được TouchPad xử lý (không truyền xuống UI/map)."""
        if not self.available:
            return False
        if blocked:
            if self.joy_finger is not None or self.act_held or self._mouse_joy or self._mouse_act:
                self.reset()
            return False

        # Đa điểm thực sự trên Android (FINGERDOWN / FINGERMOTION / FINGERUP)
        if event.type == pygame.FINGERDOWN:
            pos = to_canvas(screen_pos_from_finger(event, screen))
            if TOGGLE_RECT.collidepoint(pos):
                return False                          # để nút bật/tắt nhận click bình thường
            if not self.visible:
                return False
            if self.joy_finger is None and self._in_joy(pos):
                self.joy_finger = event.finger_id
                self._update_joy(pos)
                return True
            if self.act_finger is None and self._in_act(pos):
                self.act_finger = event.finger_id
                self.act_held = True
                self.act_pressed = True
                return True
            if self.dodge_finger is None and self._in_dodge(pos, in_hunt):
                self.dodge_finger = event.finger_id
                self.dodge_pressed = True
                return True
            return False

        if event.type == pygame.FINGERMOTION:
            if event.finger_id == self.joy_finger:
                self._update_joy(to_canvas(screen_pos_from_finger(event, screen)))
                return True
            if event.finger_id in (self.act_finger, self.dodge_finger):
                return True
            return False

        if event.type == pygame.FINGERUP:
            if event.finger_id == self.joy_finger:
                self._release_joy()
                return True
            if event.finger_id == self.act_finger:
                self.act_finger = None
                self.act_held = False
                return True
            if event.finger_id == self.dodge_finger:
                self.dodge_finger = None
                return True
            return False

        # Chặn sự kiện chuột giả lập từ cảm ứng khi chạm vào vùng TouchPad
        is_touch_mouse = bool(getattr(event, "touch", False))
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = to_canvas(event.pos)
            if is_touch_mouse:
                if self._hit_zone(pos, in_hunt):
                    self._claimed_mouse = True
                    return True
                return False
            # Chuột thật (khi test LANGQUE_MOBILE=1 trên PC)
            if self.visible and self._in_joy(pos):
                self._mouse_joy = True
                self._update_joy(pos)
                return True
            if self.visible and self._in_act(pos):
                self._mouse_act = True
                self.act_held = True
                self.act_pressed = True
                return True
            if self.visible and self._in_dodge(pos, in_hunt):
                self._mouse_dodge = True
                self.dodge_pressed = True
                return True
            return False

        if event.type == pygame.MOUSEMOTION:
            if is_touch_mouse and self._claimed_mouse:
                return True
            if self._mouse_joy:
                self._update_joy(to_canvas(event.pos))
                return True
            if self._mouse_act or self._mouse_dodge:
                return True
            return False

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if is_touch_mouse and self._claimed_mouse:
                self._claimed_mouse = False
                return True
            if self._mouse_joy:
                self._release_joy()
                return True
            if self._mouse_act:
                self._mouse_act = False
                self.act_held = False
                return True
            if self._mouse_dodge:
                self._mouse_dodge = False
                return True
            return False

        return False

    def draw(self, ui, in_hunt: bool) -> None:
        if not self.available:
            return
        # Nút bật/tắt nhỏ gọn cạnh nút Trò chuyện
        label = "Pad ✓" if self.visible else "Pad"
        if ui.button(TOGGLE_RECT, label, "green" if self.visible else "wood", 12, spot=False):
            self.visible = not self.visible
            if not self.visible:
                self.reset()
        if not self.visible:
            return

        # 1) D-pad / Joystick ảo bên trái dưới (cache theo hướng + vị trí núm để không cấp phát lại mỗi khung hình)
        cx = cy = JOY_RADIUS + 4
        kx = cx + (self.knob[0] - JOY_CENTER[0])
        ky = cy + (self.knob[1] - JOY_CENTER[1])
        joy_key = (self.vector, kx, ky)
        pad = self._joy_cache.get(joy_key)
        if pad is None:
            if len(self._joy_cache) > 64:
                self._joy_cache.clear()
            pad = pygame.Surface((JOY_RADIUS * 2 + 8, JOY_RADIUS * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(pad, (24, 18, 22, 115), (cx, cy), JOY_RADIUS)
            pygame.draw.circle(pad, (246, 226, 184, 175), (cx, cy), JOY_RADIUS, 3)
            for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                tip = (cx + dx * (JOY_RADIUS - 11), cy + dy * (JOY_RADIUS - 11))
                base1 = (cx + dx * (JOY_RADIUS - 21) - dy * 6, cy + dy * (JOY_RADIUS - 21) + dx * 6)
                base2 = (cx + dx * (JOY_RADIUS - 21) + dy * 6, cy + dy * (JOY_RADIUS - 21) - dx * 6)
                active_dir = (dx and self.vector[0] == dx) or (dy and self.vector[1] == dy)
                color = (255, 226, 110, 235) if active_dir else (245, 236, 214, 150)
                pygame.draw.polygon(pad, color, (tip, base1, base2))
            pygame.draw.circle(pad, (38, 24, 28, 190), (kx, ky), JOY_KNOB + 2)
            pygame.draw.circle(pad, (238, 178, 78, 215) if self.vector != (0, 0) else (228, 212, 180, 185),
                               (kx, ky), JOY_KNOB)
            self._joy_cache[joy_key] = pad
        ui.canvas.blit(pad, (JOY_CENTER[0] - cx, JOY_CENTER[1] - cy))

        # 2) Nút hành động chính (Đánh khi đi săn, Dùng/Menu ở làng)
        self._draw_circle_button(
            ui, ACT_CENTER, ACT_RADIUS,
            "Đánh" if in_hunt else "Dùng",
            (226, 76, 60) if in_hunt else (86, 176, 74),
            pressed=self.act_held,
        )

        # 3) Nút Né khi đi săn
        if in_hunt:
            self._draw_circle_button(
                ui, DODGE_CENTER, DODGE_RADIUS,
                "Né", (68, 140, 220),
                pressed=self.dodge_finger is not None or self._mouse_dodge,
                font_size=13,
            )

    def _draw_circle_button(self, ui, center: tuple[int, int], radius: int, label: str,
                            color: tuple[int, int, int], pressed: bool = False, font_size: int = 15) -> None:
        c = radius + 4
        key = (radius, color, pressed)
        surf = self._btn_cache.get(key)
        if surf is None:
            size = radius * 2 + 8
            surf = pygame.Surface((size, size), pygame.SRCALPHA)
            alpha = 230 if pressed else 175
            fill = tuple(min(255, ch + 30) for ch in color) if pressed else color
            pygame.draw.circle(surf, (38, 24, 28, 210), (c, c), radius + 2)
            pygame.draw.circle(surf, (*fill, alpha), (c, c), radius)
            pygame.draw.circle(surf, (255, 244, 216, 190), (c, c), radius - 2, 2)
            self._btn_cache[key] = surf
        ui.canvas.blit(surf, (center[0] - c, center[1] - c))
        ui.text(label, center, font_size, (255, 255, 255), (38, 24, 28), "center")
