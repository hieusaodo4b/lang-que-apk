"""Lỗi luật chơi, để riêng một file cho engine.py và arena.py dùng chung."""


class RuleError(Exception):
    """Hành động không hợp lệ; nội dung lỗi hiển thị thẳng cho người chơi."""
