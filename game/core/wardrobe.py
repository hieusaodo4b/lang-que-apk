"""Hai đợt hàng thời trang, 284 và 106 món: tên, giá, chỉ số. Tầng core, không import pygame.

HÌNH CỦA MAPLESTORY (NEXON), chỉ dùng nội bộ. Số ở đầu dòng là mã gốc của món, cũng là tên file:
`assets/characters/<ô>/<ô>_m<số>.png` và icon `assets/items/<ô>_m<số>.png`.
Gỡ một món: xóa dòng của nó. Gỡ cả đợt: để `ROWS` rỗng. Cách vẽ từng món nằm ở `game/client/layers.py`.

Mỗi dòng: mã số, giá Thóc, tên. Chỉ số tính theo giá trong `gear()`.
"""

ROWS = {
    "hair": """
30310 1200 Tóc úp nồi đen
30561 5000 Tóc bờm sư tử đỏ
30772 2500 Tóc xoăn ngắn cam
31443 5000 Tóc mái chéo vàng
31744 6000 Tóc uốn lọn xanh ngọc
32315 9000 Tóc đuôi ngựa xanh lam
33176 4000 Tóc vuốt dựng tím
33607 4500 Tóc tỉa màu khói
34010 7000 Tóc cuốn lô
34251 8000 Tóc dài mái bằng đỏ
34632 9000 Tóc phủ một bên cam
35013 6000 Tóc bồng vàng nhạt
35604 3000 Tóc nấm xanh lá
36215 6000 Tóc so le xanh trời
36566 5000 Tóc ôm mặt tím
36787 3500 Tóc cạo hai bên
37060 30000 Tóc nàng thơ
37701 22000 Tóc sóng tết vòng
38142 12000 Tóc hai chùm cài hoa
38453 5000 Tóc bob dập xù vàng
38784 7000 Tóc bay gió xanh lá
40285 8000 Tóc pháp sư bạc
40466 9000 Tóc quỷ kiếm tím
40777 4000 Tóc xù bông nâu
41220 2500 Tóc bob tròn đen
41971 4500 Tóc ngắn hồng đào
42222 5000 Tóc phiêu lưu nâu
43003 7000 Tóc chỉ huy vàng
43694 5000 Tóc nấm vàng chanh
44025 14000 Tóc băng đô thổ cẩm
44436 35000 Tóc mây tím cài nơ
45167 4500 Tóc rẽ ngôi nâu khói
45500 32000 Tóc hai dải bạc
45841 5000 Tóc hồng bánh kem
46312 2000 Tóc bob đen tuyền
46833 5000 Tóc rối vàng nắng
47024 18000 Tóc sóng dài rêu
47435 20000 Tóc mây bồng
47866 24000 Tóc tai cáo
48187 16000 Tóc buộc nửa trắng
48820 17000 Tóc dài bạc băng đô
60001 6000 Tóc hoa hồng đỏ
60552 5000 Tóc rối cam đất
60823 9000 Tóc búi nửa ô liu
61364 12000 Tóc dài màu nước
61755 8000 Tóc tết lọn búi cao
63006 7000 Tóc oải hương
63677 4000 Tóc xoăn rối xám
63720 4500 Tóc rẽ ngôi tro
64431 11000 Tóc kẹo dẻo hồng
64952 10000 Tóc búi lệch cam
65273 5000 Tóc anh hùng vàng
65624 7000 Tóc xoăn bạc hà
65905 9000 Tóc xù băng giá
66466 6000 Tóc nấm tím than
67267 4500 Tóc hiệp sĩ nâu
67450 14000 Tóc suông bạc xám
67741 18000 Tóc sóng hồng ruốc
68372 20000 Tóc hai bím quý tộc
68743 12000 Tóc xoăn lơi kem
""",
    "face": """
20409 800 Mắt láu cá
21404 1000 Mắt trong veo
21255 1500 Mắt tiên nhỏ
22211 1500 Mắt mèo đỏ
23743 1200 Mắt quyết tâm
23589 2000 Mắt ngự long
24136 1500 Mắt hoạt hình xanh
25147 1500 Mắt biển lặng
26301 2500 Mắt đeo kính
26025 1200 Mắt u sầu
27544 2000 Mắt ánh trăng xanh
27892 2500 Mắt bạch ngân
28388 1500 Mắt lá non
50741 2500 Mắt nho tím
51508 1200 Mắt mèo ngơ
51547 4000 Mắt nữ hoàng băng
51384 1500 Mắt ngọc lục
53854 1200 Mắt tròn xoe
54346 1500 Mắt rừng thẳm
56493 1000 Mắt cười tít
58411 2000 Mắt hổ phách
58055 1200 Mắt hiền khô
""",
    "hat": """
1000044 6000 Mũ nhạc trưởng
1001004 5000 Mũ y tá
1001143 45000 Tóc giả đuôi ngựa đêm
1002220 3000 Mũ lưỡi trai lệch đen
1002352 4000 Mũ len đỏ
1002501 7000 Mũ len sọc màu
1002679 9000 Mắt ếch lồi
1002831 8000 Kẹp sư tử con
1003013 4000 Mũ len trùm đỏ
1003030 25000 Tóc giả tiểu anh hùng
1003353 3500 Mũ che nắng cam
1003672 9000 Mũ nồi đen sao vàng
1003807 6000 Kính trái tim
1004014 7000 Mũ cuộn giấy quả quýt
1004142 60000 Mặt nạ tóc mộng mị
1004448 4500 Mũ lưỡi trai vui vẻ
1004560 3500 Mũ phụ bếp
1004747 40000 Mũ trụ chiến binh
1004871 7000 Mũ lưỡi trai tím
1004945 8000 Kẹp ngọc mắt thần
1005045 20000 Mũ trùm mèo xám
1005130 25000 Mũ phi công gấu nâu
1005185 30000 Mũ tai thỏ hiệp sĩ
1005314 25000 Mũ trùm thỏ trắng
1005400 12000 Mũ thủy thủ tai hổ
1005575 6000 Mũ con luyện công
1005672 15000 Mũ bò sữa hồng
1005884 12000 Mũ vành mặt ngầu
1006005 10000 Mũ gà con
1006102 5000 Kẹp nơ thỏ
1006204 12000 Tai mèo hồng
1006241 12000 Tai sói đen
1006348 22000 Mũ trùm rồng vàng
1006392 9000 Mũ len xứ tuyết
1006464 15000 Cột tóc bông xanh
1006642 18000 Mũ sushi cá ngừ
1006740 45000 Mũ phù thủy nhỏ
1006840 28000 Sao vàng sau đầu
1006975 30000 Nơ đen đầu lâu
1007015 10000 Bịt tai người tuyết
1007210 38000 Vương miện tinh tú
""",
    "top": """
1040051 3000 Áo khoác thể thao xanh
1042192 7000 Áo vest cà vạt xanh
1041144 5000 Áo học sinh đen
1040200 2500 Áo cộc tay đen
1041137 4000 Áo hai dây chấm bi
1042000 6000 Áo gi-lê cam có mũ
1042023 4000 Áo ngủ chấm bi xanh
1042033 8000 Áo khoác hai hàng khuy
1042052 6000 Áo phao xanh dương
1042068 7000 Áo khoác khăn choàng
1042077 3000 Áo sọc cầu vồng
1042092 6000 Áo nỉ trái tim
1042126 6500 Áo khoác đỏ đen
1042143 5000 Áo lưới vũ trường
1042153 7000 Áo dạ kẻ đỏ
1042171 7000 Áo gi-lê thần tượng
1042185 6000 Áo dạo phố vàng nâu
1042202 4000 Áo chim cánh cụt
1042235 12000 Áo nơ thỏ đỏ
1042245 6000 Áo nỉ vàng mùa xuân
1042287 8000 Áo da kẻ đỏ
1042342 6000 Áo hổ con
1042361 5000 Áo mây đỏ
1042364 4500 Áo cổ tim cúc vàng
1042439 6000 Áo giữ nhiệt người tuyết
""",
    "full": """
1050122 12000 Bộ vest chú rể nâu
1050188 20000 Hanbok hoa tím
1050676 18000 Bộ kỵ sĩ đỏ
1050500 10000 Bộ đi biển xanh
1050607 16000 Bộ cậu bé phép thuật
1050617 16000 Bộ thỏ đánh trống
1050703 18000 Bộ tiên cỏ
1050784 22000 Bộ lục bảo
1050868 14000 Bộ áo len xanh ấm
1051173 15000 Váy tím cô bé
1051373 28000 Bộ đuôi tôm huyết sắc
1051503 60000 Váy đêm lấp lánh
1051650 20000 Váy dâu tây bông
1051703 45000 Váy dạ hội tuyết
1051884 16000 Váy cam dịu dàng
1052061 10000 Bộ đồ bóng đá vàng xanh
1052206 18000 Bộ vest nơ đỏ
1052531 50000 Giáp chim ưng
1052671 14000 Sơ mi trắng rộng
1052841 15000 Bộ quả hồng
1053058 14000 Quần yếm xanh trời
1053158 16000 Bộ đỏ trắng phương Đông
1053215 18000 Bộ khủng long con
1053354 38000 Bộ cầu nguyện
1053472 9000 Áo phông tình đầu
1053518 25000 Áo khoác thùng thình đen
1053602 55000 Chiến bào tướng quân
1053670 75000 Áo choàng quyền năng
1053820 20000 Áo sóc trắng
1053853 24000 Bộ thám hiểm không gian
1054011 12000 Bộ cún nghịch ngợm
1054013 65000 Áo bào hiền triết
1054144 22000 Bộ dạo phố loang màu
1054197 18000 Váy gấu mèo
1054277 30000 Áo choàng Giáng Sinh xanh
1054371 60000 Áo bào lửa
1054516 32000 Áo choàng mực tàu
1054589 28000 Váy tuyết xoay
1054762 20000 Bộ hoàng tử thỏ
""",
    "bottom": """
1060159 5000 Váy kẻ hồng tím
1060041 2500 Quần thể thao xanh lá
1060062 4000 Quần giáp xanh
1060168 4500 Quần giáp nâu
1060103 5000 Váy lá đảo xa
1060116 3500 Quần lửng rằn ri
1060136 5000 Quần Pepe đen
1061000 16000 Váy chuông xanh
1061024 4000 Váy giáp xanh
1061185 4500 Quần thợ săn xanh
1061065 5000 Váy xòe xanh trời
1061102 6000 Quần đỏ huyền bí
1061124 3500 Quần bó sọc đỏ
1061144 3000 Quần bò xanh
1062006 5000 Quần đeo xích
1062028 4000 Quần soóc bò dã ngoại
1062050 3000 Quần bóng đá trắng
1062082 4000 Quần gió đỏ đen
1062097 6000 Quần bò loang
1062123 8000 Quần cạp cao tím
1062172 5000 Quần bó ca rô
1062203 9000 Quần thiên hà
1062249 5000 Quần len dày
1062286 18000 Quần pháp sư vĩnh hằng
""",
    "shoes": """
1070089 4000 Giày lông vũ
1070129 5000 Giày xanh leng keng
1071031 6000 Giày cánh thiên thần
1071157 6000 Giày thanh lịch
1072055 5000 Ủng hồng đế trắng
1072136 5000 Giày chạy hồng
1072191 5000 Giày bóng rổ cam
1072291 2500 Guốc gỗ nâu
1072469 6000 Ủng tất sọc hồng
1072498 6000 Ủng cao bồi đỏ
1072693 9000 Giày giáp hiệp sĩ
1072843 3000 Dép xỏ ngón bong bóng
1073056 12000 Giày hoa mùa xuân
1073368 4000 Dép nhún nhảy
1073484 2000 Tất đi trong nhà
1073627 7000 Ủng thám hiểm
1073637 5000 Giày họa sĩ
1073758 14000 Giày ánh sao
1073877 6000 Giày cổ cao trắng
1073964 5000 Dép quai kiếm sĩ
1074055 10000 Giày cún trắng
1074190 7000 Giày nhảy xanh lá
1074391 12000 Bốt thỏ ngọc
""",
    "glove": """
1080010 4000 Găng thợ săn
1082231 8000 Đồng hồ sang trọng
1082312 5000 Vòng tay cầu vồng
1082520 9000 Găng lông cừu hồng
1082591 15000 Găng bóng tối
1082692 9000 Đồng hồ gấu kẹo
1082758 6000 Găng tuyết
1082778 7000 Găng bánh sô-cô-la
1082827 10000 Xiềng xích cổ tay
1082835 18000 Cánh vịt con
""",
    "weapon": """
1212043 45000 Trượng hoàng gia tím
1302020 6000 Kiếm lá phong
1302157 3000 Chong chóng
1302220 40000 Cáo trắng nhỏ
1312003 5000 Rìu bạc
1322010 2500 Xẻng vuông
1322024 6000 Phao tím
1322213 18000 Búa chiến xanh
1332119 28000 Dao băng xanh
1332172 9000 Dao găm giang hồ
1362019 24000 Gậy sừng quạ
1372037 16000 Đũa mắt thần
1372246 10000 Đũa quỷ nhỏ
1382109 22000 Trượng quạ đen
1382125 26000 Trượng bánh răng
""",
    "cape": """
1102050 10000 Cánh nàng tiên xanh
1102095 60000 Cánh quạ đen
1102267 35000 Đuôi cáo chín đuôi
1102326 45000 Lông vũ thiên thần
1102487 95000 Cánh sáng tối
1102593 12000 Bóng chày bay
1102673 20000 Bóng bay ma
1102939 30000 Mây đỏ vờn quanh
1103013 40000 Gió hoa đào
1103019 80000 Cánh bướm pha lê
1103105 22000 Ba bé đá xanh
1103153 38000 Ngàn sao tím
1103179 35000 Ô cửa phiêu lưu
1103262 45000 Nắng rọi
1103333 15000 Áo choàng đỏ
1103361 60000 Vầng dương hồng
1103443 70000 Trăng máu
1103472 9000 Ba lô ăn vặt
1103579 30000 Mây sao dẫn lối
1103655 75000 Lâu đài cổ tích
1103712 18000 Cờ hải tặc
1103747 40000 Đèn nê-ông ếch
1103807 20000 Đuôi cún bông
1103889 90000 Cánh kiếm nữ thần
1103998 8000 Khăn choàng ca rô
""",
}

# Đợt 106 món từ gói `asset_m_i.zip` của chủ dự án (hình của game Thị Trấn Xì Teen, cũng chỉ dùng nội bộ), đã duyệt 27/12/2026.
# Mã món là `<ô>_x<mã>`, mã là số của hình trong gói: tóc 2_003 lấy từ toc-2_003.png. Quần của đợt này vẽ liền cả giày.
PACK = {
    "hair": """
0 5000 Tóc bob cài hồng
0_002 1500 Tóc ngắn đen
1 5000 Tóc rối xanh lá
10 8000 Tóc băng tuyết
1_002 8000 Tóc xoắn hồng
2 7000 Tóc phớt hồng
2_003 20000 Hai chùm tím nơ
3 14000 Búi vàng nơ nâu
3_002 2500 Tóc nâu vuốt
4 24000 Hai chùm hồng dài
4_002 4500 Tóc vàng ánh hồng
5 7000 Tóc vàng cột nơ
5_002 9000 Tóc lửa xanh
6 10000 Búi tim tím
6_002 4500 Tóc vàng xù
7 5000 Tóc bạc uốn
7_002 6000 Tóc đuôi sói
8 28000 Tóc lá dựng
""",
    "face": """
0 600 Mắt nâu hiền
0_002 600 Mắt tròn đen
1 900 Mắt xanh quyết đoán
1_002 700 Mắt mơ màng
2_002 800 Mắt xanh khói
2_004 1500 Mắt biếc má hồng
3_002 1200 Mắt kiếm khách
4 900 Mắt ngọc bích
5 1200 Mắt tím
""",
    "hat": """
1 22000 Nón vành hoa
1_002 9000 Mũ phớt đen
10 16000 Mũ gấu cam
100 30000 Mũ phù thủy hoa
101 10000 Băng đô cánh dơi
11 8000 Kính phi công
12 12000 Sừng xanh
13 14000 Nón vườn rau
14 6000 Nón vải hoa
2 5000 Nón kết mặt cười
2_002 14000 Bê rê lông vũ
3 10000 Nơ xanh lớn
4 12000 Sừng hồng
5 5500 Nón ngược xanh
5_002 20000 Bê rê ngọc
6 7000 Nón nơ vàng
6_003 15000 Băng đô tai thỏ
7 26000 Mũ thuyền trưởng
8 6500 Khăn trùm bạc
9 16000 Mũ gấu trắng
""",
    "top": """
0_002 1800 Áo ba lỗ trắng
1 4500 Áo nơ xanh
1_004 2500 Áo bóng rổ xanh lá
10_002 3500 Gi-lê ca rô
10_004 9000 Đầm xòe hồng
11 8500 Áo choàng vai vàng
12_002 9000 Áo tím cài ngọc
13 5000 Áo sọc vàng xanh
13_004 4000 Áo khăn quàng đỏ
2_002 3000 Áo bèo trắng
2_004 4500 Sơ mi yếm sọc
3_002 2500 Áo hai dây hồng
3_004 5500 Gi-lê đen hồng
4_003 6500 Áo mũ xanh
4_004 8000 Váy bèo hồng
5 6000 Yếm xanh sơ mi
5_002 7000 Áo trái tim
6 4000 Sơ mi xanh
6_002 4000 Sơ mi tím hồng
7 4500 Áo hoa tím
7_002 8500 Áo len khăn đỏ
8_002 7500 Áo khoác thể thao
8_003 9500 Áo ấm khăn len
9_002 7000 Áo len hồng
9_003 12000 Khoác da áo sọc
""",
    "bottom": """
0 1800 Quần xanh nhạt
0_004 3000 Váy hồng
1 3500 Quần trắng sọc hồng
1_004 2000 Quần đùi xanh nhạt
10_002 1800 Quần đùi hồng phấn
10_004 3500 Quần ca rô
11_002 2500 Quần vàng
11_006 4500 Váy vàng
12_004 3500 Quần cam
12_006 5500 Váy cam
13 3500 Quần thể thao xanh
13_003 5500 Váy đỏ cúc vàng
2_003 2500 Quần sọc xanh
2_006 3000 Quần bồng trắng
3_003 6000 Quần túi hộp
3_002 1500 Quần đùi trắng
4 2000 Quần đùi giày hồng
4_002 3500 Quần bò lửng
5 2500 Quần bò
5_003 5000 Quần thụng xanh
6_004 4000 Quần tất hồng
6_005 4000 Quần tất tím
7_004 4500 Quần xám bốt nâu
7_005 5000 Váy bi xanh
8_003 4000 Quần xanh ngọc
8_004 6500 Váy xanh bốt
9_005 5000 Quần xanh bốt nâu
9_003 2000 Quần đùi giày nâu
""",
    "cape": """
1 25000 Cánh lửa nhỏ
2 80000 Cánh pha lê
3 60000 Hào quang sấm
4 45000 Cánh dơi
5 95000 Cánh thần lá
6 75000 Cánh băng
""",
}
SLOT = {"top": "outfit", "full": "outfit"}        # hai loại áo dùng chung một ô
DESC = {
    "hair": "Kiểu tóc mới về tiệm.", "face": "Đôi mắt có hồn.", "hat": "Đội lên là khác hẳn.", "top": "Áo rời, mặc kèm quần.",
    "full": "Áo liền quần trọn bộ.", "bottom": "Mặc kèm áo rời.", "shoes": "Đi êm chân.", "glove": "Đeo ở tay.",
    "weapon": "Chỉ để làm đẹp.", "cape": "Đeo sau lưng.",
}


def gear(kind: str, price: int, code: int) -> tuple:
    """(Tấn công, Phòng thủ, Sang trọng, May mắn, Tốc độ): càng đắt càng sang, cùng mức với đồ có sẵn trong tiệm."""
    luxury = max(2, round(0.16 * price ** 0.5 * (0.6 if kind == "face" else 1)))
    if kind == "face":
        return 0, 0, luxury, code % 2, 1 - code % 2
    luck = min(6, price // (15000 if kind == "cape" else 8000))
    speed = {"top": 3, "full": 2, "bottom": 3, "shoes": 4, "glove": 2, "hair": 1, "hat": 1}.get(kind, 0)
    return 0, 0, luxury, luck, speed


def rows() -> list[tuple]:
    """Mỗi món: (mã trong game, tên, ô, giá, mô tả, áo liền quần hay không, chỉ số)."""
    found = []
    for mark, table in (("m", ROWS), ("x", PACK)):
        for kind, text in table.items():
            for line in text.strip().splitlines():
                code, price, name = line.split(" ", 2)
                slot = SLOT.get(kind, kind)
                desc = "Liền cả giày, mặc vào thì giày khác ẩn đi." if mark == "x" and kind == "bottom" else DESC[kind]
                found.append((f"{slot}_{mark}{code}", name, slot, int(price), desc, kind == "full",
                              gear(kind, int(price), int(code.replace("_", "")))))
    return found


def fresh(slot: str = "") -> list[str]:
    """Mã các món của đợt mới nhất, có thể chỉ lấy một ô."""
    return [row[0] for row in rows() if "_x" in row[0] and slot in ("", row[2])]
