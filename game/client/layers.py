"""Cách vẽ riêng của từng món trong `game/core/wardrobe.py`, ghép vào các bảng ở đầu `assets.py`."""
from ..core import wardrobe

# thứ tự lớp từ trong ra ngoài, chỉ ghi món khác mặc định của ô
LAYERS = {
    "outfit_m1042077": -1, "outfit_m1050617": -1, "outfit_m1053354": -1, "outfit_m1053820": 0,
    "bottom_m1060041": 0, "bottom_m1060062": 0, "bottom_m1060168": 0, "bottom_m1060116": 2,
    "bottom_m1060136": 0, "bottom_m1061000": 6, "bottom_m1061024": 2, "bottom_m1061185": 0,
    "bottom_m1061102": 2, "bottom_m1061124": 0, "bottom_m1061144": 0, "bottom_m1062006": 0,
    "bottom_m1062172": 0, "bottom_m1062203": 2, "bottom_m1062249": 2, "shoes_m1070089": 5,
    "shoes_m1070129": 5, "shoes_m1071031": 5, "shoes_m1071157": 5, "shoes_m1072055": 3,
    "shoes_m1072191": 3, "shoes_m1072291": 3, "shoes_m1072469": 3, "shoes_m1072498": 3,
    "shoes_m1072693": 3, "shoes_m1072843": 5, "shoes_m1073056": 5, "shoes_m1073368": 5,
    "shoes_m1073484": 5, "shoes_m1073627": 3, "shoes_m1073637": 5,
}
# quần vẽ liền cả chân và giày: giấu chân trần của thân và bỏ món ở ô giày
WHOLE_LEGS: set[str] = set(wardrobe.fresh("bottom"))
# tóc ba cột mà cột "khi đội mũ" chưa cắt phần trên: mũ nào cũng phải tự che theo hàng của nó
RAW_LOCKS: set[str] = set(wardrobe.fresh("hair"))
# nón của đợt 106 món: tóc phía trên hàng này bị che
BRIMS = {
    "hat_x1": 23, "hat_x1_002": 29, "hat_x10": 24, "hat_x100": 19, "hat_x13": 26, "hat_x14": 29,
    "hat_x2": 26, "hat_x2_002": 24, "hat_x5": 21, "hat_x5_002": 22, "hat_x6": 20, "hat_x7": 30,
    "hat_x8": 20, "hat_x9": 24,
}
# mũ ôm đầu: phần tóc một cột phía trên hàng này bị che; tóc ba cột tự đổi sang cột dưới mũ
CAPS = {
    "hat_m1000044": 32, "hat_m1001004": 26, "hat_m1002220": 27, "hat_m1002352": 32,
    "hat_m1002501": 29, "hat_m1003013": 22, "hat_m1003353": 28, "hat_m1003672": 30,
    "hat_m1004448": 27, "hat_m1004560": 29, "hat_m1004747": 32, "hat_m1005672": 24,
    "hat_m1006642": 24, "hat_m1006740": 21,
}
# mũ trùm kín đầu, không thấy tóc
HOODS = {
    "hat_m1001143", "hat_m1003030", "hat_m1004142", "hat_m1005045",
    "hat_m1005130", "hat_m1005314", "hat_m1005884", "hat_m1006348",
}
# áo choàng che phần tóc sau gáy
CLOAKS = {
    "cape_m1102050", "cape_m1102593", "cape_m1103105", "cape_m1103333",
    "cape_m1103472", "cape_m1103998",
}
