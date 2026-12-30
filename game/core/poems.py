"""Kho thơ của Phu Tử Trận: ca dao, tục ngữ quen miệng và những câu dễ nhất của Truyện Kiều.

Dễ là câu 6 chữ ai cũng thuộc, Thường là câu 8 chữ, Khó là trọn cặp lục bát 14 chữ, hai câu cách nhau bằng dấu "/".
Muốn thêm câu mới thì thêm một dòng đúng số chữ của mức đó; tests/test_verse.py đếm giúp. Mã của một câu là chính câu đó.
"""
from __future__ import annotations

LENGTHS = {"de": 6, "thuong": 8, "kho": 14}   # mức độ -> mỗi câu mấy chữ
CADAO, TUCNGU, KIEU = "Ca dao", "Tục ngữ", "Truyện Kiều"

POEMS = {
    "de": {
        "Bầu ơi thương lấy bí cùng": CADAO,
        "Công cha như núi Thái Sơn": CADAO,
        "Một cây làm chẳng nên non": CADAO,
        "Ai ơi bưng bát cơm đầy": CADAO,
        "Trong đầm gì đẹp bằng sen": CADAO,
        "Cày đồng đang buổi ban trưa": CADAO,
        "Con cò mà đi ăn đêm": CADAO,
        "Trâu ơi ta bảo trâu này": CADAO,
        "Anh đi anh nhớ quê nhà": CADAO,
        "Khôn ngoan đối đáp người ngoài": CADAO,
        "Gió đưa cành trúc la đà": CADAO,
        "Nhiễu điều phủ lấy giá gương": CADAO,
        "Dù ai đi ngược về xuôi": CADAO,
        "Thằng Bờm có cái quạt mo": CADAO,
        "Con mèo mà trèo cây cau": CADAO,
        "Đường vô xứ Nghệ quanh quanh": CADAO,
        "Râu tôm nấu với ruột bầu": CADAO,
        "Tháng giêng là tháng ăn chơi": CADAO,
        "Thân em như tấm lụa đào": CADAO,
        "Rủ nhau xuống bể mò cua": CADAO,
        "Đói cho sạch, rách cho thơm": TUCNGU,
        "Ăn quả nhớ kẻ trồng cây": TUCNGU,
        "Trăm năm trong cõi người ta": KIEU,
        "Cỏ non xanh tận chân trời": KIEU,
        "Ngày xuân con én đưa thoi": KIEU,
    },
    "thuong": {
        "Tuy rằng khác giống nhưng chung một giàn": CADAO,
        "Nghĩa mẹ như nước trong nguồn chảy ra": CADAO,
        "Ba cây chụm lại nên hòn núi cao": CADAO,
        "Dẻo thơm một hạt, đắng cay muôn phần": CADAO,
        "Lá xanh, bông trắng, lại chen nhị vàng": CADAO,
        "Gần bùn mà chẳng hôi tanh mùi bùn": CADAO,
        "Mồ hôi thánh thót như mưa ruộng cày": CADAO,
        "Đậu phải cành mềm, lộn cổ xuống ao": CADAO,
        "Trâu ra ngoài ruộng, trâu cày với ta": CADAO,
        "Nhớ canh rau muống, nhớ cà dầm tương": CADAO,
        "Gà cùng một mẹ chớ hoài đá nhau": CADAO,
        "Tiếng chuông Trấn Vũ, canh gà Thọ Xương": CADAO,
        "Người trong một nước phải thương nhau cùng": CADAO,
        "Nhớ ngày giỗ Tổ mùng mười tháng ba": CADAO,
        "Phú ông xin đổi ba bò chín trâu": CADAO,
        "Hỏi thăm chú chuột đi đâu vắng nhà": CADAO,
        "Non xanh nước biếc như tranh họa đồ": CADAO,
        "Chồng chan vợ húp gật đầu khen ngon": CADAO,
        "Cho tròn chữ hiếu mới là đạo con": CADAO,
        "Phất phơ giữa chợ biết vào tay ai": CADAO,
        "Một con ngựa đau, cả tàu bỏ cỏ": TUCNGU,
        "Có công mài sắt, có ngày nên kim": TUCNGU,
        "Gần mực thì đen, gần đèn thì sáng": TUCNGU,
        "Chữ tài chữ mệnh khéo là ghét nhau": KIEU,
        "Cành lê trắng điểm một vài bông hoa": KIEU,
        "Chữ tâm kia mới bằng ba chữ tài": KIEU,
    },
    "kho": {
        "Bầu ơi thương lấy bí cùng / Tuy rằng khác giống nhưng chung một giàn": CADAO,
        "Công cha như núi Thái Sơn / Nghĩa mẹ như nước trong nguồn chảy ra": CADAO,
        "Một cây làm chẳng nên non / Ba cây chụm lại nên hòn núi cao": CADAO,
        "Ai ơi bưng bát cơm đầy / Dẻo thơm một hạt, đắng cay muôn phần": CADAO,
        "Trong đầm gì đẹp bằng sen / Lá xanh, bông trắng, lại chen nhị vàng": CADAO,
        "Cày đồng đang buổi ban trưa / Mồ hôi thánh thót như mưa ruộng cày": CADAO,
        "Con cò mà đi ăn đêm / Đậu phải cành mềm, lộn cổ xuống ao": CADAO,
        "Trâu ơi ta bảo trâu này / Trâu ra ngoài ruộng, trâu cày với ta": CADAO,
        "Anh đi anh nhớ quê nhà / Nhớ canh rau muống, nhớ cà dầm tương": CADAO,
        "Khôn ngoan đối đáp người ngoài / Gà cùng một mẹ chớ hoài đá nhau": CADAO,
        "Gió đưa cành trúc la đà / Tiếng chuông Trấn Vũ, canh gà Thọ Xương": CADAO,
        "Nhiễu điều phủ lấy giá gương / Người trong một nước phải thương nhau cùng": CADAO,
        "Dù ai đi ngược về xuôi / Nhớ ngày giỗ Tổ mùng mười tháng ba": CADAO,
        "Thằng Bờm có cái quạt mo / Phú ông xin đổi ba bò chín trâu": CADAO,
        "Con mèo mà trèo cây cau / Hỏi thăm chú chuột đi đâu vắng nhà": CADAO,
        "Đường vô xứ Nghệ quanh quanh / Non xanh nước biếc như tranh họa đồ": CADAO,
        "Râu tôm nấu với ruột bầu / Chồng chan vợ húp gật đầu khen ngon": CADAO,
        "Thân em như tấm lụa đào / Phất phơ giữa chợ biết vào tay ai": CADAO,
        "Rủ nhau xuống bể mò cua / Đem về nấu quả mơ chua trên rừng": CADAO,
        "Đêm qua ra đứng bờ ao / Trông cá, cá lặn, trông sao, sao mờ": CADAO,
        "Con cò lặn lội bờ sông / Gánh gạo nuôi chồng tiếng khóc nỉ non": CADAO,
        "Chiều chiều ra đứng ngõ sau / Trông về quê mẹ ruột đau chín chiều": CADAO,
        "Trăm năm trong cõi người ta / Chữ tài chữ mệnh khéo là ghét nhau": KIEU,
        "Cỏ non xanh tận chân trời / Cành lê trắng điểm một vài bông hoa": KIEU,
        "Thiện căn ở tại lòng ta / Chữ tâm kia mới bằng ba chữ tài": KIEU,
    },
}


def words(line: str) -> list[str]:
    """Các chữ của câu thơ theo đúng thứ tự, giữ nguyên hoa thường và dấu phẩy."""
    return [word for word in line.split() if word != "/"]


def bare(word: str) -> str:
    """Chữ ghi trên lưng chuột: viết thường, bỏ dấu câu, để chữ hoa đầu câu không làm lộ đáp án."""
    return word.strip(",.!?").lower()
