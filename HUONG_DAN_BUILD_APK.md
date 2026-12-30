# Hướng dẫn Build file APK & Chơi Làng Quê Online trên Android

Dự án đã được chuyển đổi sẵn để chạy trực tiếp trên điện thoại Android ở **chế độ Online**:
- Tự động mở thẳng màn hình đăng nhập máy chủ (`online.py`) khi chạy trên Android.
- Đóng gói sẵn font tiếng Việt (`assets/fonts/BeVietnamPro-Bold.ttf`) để hiển thị đủ dấu trên mọi máy Android.
- Hỗ trợ màn hình ngang toàn màn hình (`fullscreen`), tự lưu khi ẩn ứng dụng, và phím Back của Android.
- **Điều khiển cảm ứng tối ưu:**
  - Chạm trực tiếp vào bản đồ/NPC/ô đất/nút HUD như PC.
  - **D-pad / Joystick ảo** ở góc trái dưới + nút **Đánh / Dùng** (giữ để đánh liên tục) và nút **Né** ở góc phải dưới — hỗ trợ đa điểm (vừa di chuyển vừa đánh/né/ra chiêu).
  - Nút **`Pad`** nhỏ cạnh nút Trò chuyện để bật/tắt nhanh bộ nút ảo bất cứ lúc nào.
  - **Vuốt lên/xuống** trong cửa hàng, túi đồ, bảng tin để cuộn trang thay cho con lăn chuột.
  - **Tự bật bàn phím ảo Android** khi chạm vào ô nhập (đăng nhập, đặt tên, trò chuyện), chạm ra ngoài để ẩn bàn phím.

---

## Cách 1: Build APK miễn phí bằng GitHub Actions (Khuyên dùng)

1. Tạo một repository mới trên [GitHub](https://github.com/new) (để **Private** hay **Public** đều được).
2. Giải nén toàn bộ thư mục dự án (hoặc file `LANG-QUE-android-build.zip`) và đẩy lên nhánh `main` của repository đó (kèm thư mục `.github/workflows/build-apk.yml`).
3. Vào tab **Actions** trên GitHub -> chọn workflow **Build Android APK (Lang Que Online)** -> bấm **Run workflow** (có thể điền sẵn địa chỉ máy chủ nếu muốn, hoặc để trống để tự nhập trong game).
4. Chờ khoảng **12–18 phút** cho lần build đầu tiên (các lần sau nhanh hơn nhờ cache).
5. Khi có dấu tích xanh, bấm vào lượt chạy đó -> kéo xuống mục **Artifacts** -> tải **`LangQueOnline-APK`** về và giải nén lấy file `.apk`.

---

## Cách 2: Build APK 1-click trên Google Colab (Không cần GitHub)

1. Mở [Google Colab](https://colab.research.google.com/) -> chọn **File -> Upload notebook** -> chọn file **`BUILD_APK_COLAB.ipynb`**.
2. Bấm **Runtime -> Run all** (hoặc chạy từng ô từ 1 đến 5).
3. Ở ô 1, chọn tải file **`LANG-QUE-android-build.zip`**.
4. Chờ khoảng **12–18 phút**, ô 5 sẽ tự động tải file **`.apk`** về máy của bạn.

---

## Cách cài đặt & Kết nối máy chủ trên điện thoại

1. Chép file `.apk` sang điện thoại Android và bấm mở để cài (bật cho phép cài đặt từ nguồn không xác định nếu máy hỏi).
2. Trên máy tính làm máy chủ, chạy **`MO_MAY_CHU.bat`** như bình thường:
   - **Chơi cùng Wi-Fi trong nhà:** xem địa chỉ IP LAN của máy tính (ví dụ `192.168.1.15`) rồi nhập vào ô **Địa chỉ máy chủ** trên điện thoại.
   - **Chơi từ xa qua mạng di động (4G/5G) hoặc Wi-Fi khác:** chạy thêm **`MO_DUONG_HAM.bat`** trên máy tính và nhập địa chỉ đường hầm (ví dụ `ten-may.ten-mang.ts.net`) vào điện thoại. APK đã tích hợp sẵn `openssl` + `certifi` nên hỗ trợ kết nối mã hóa TLS bình thường.
3. Nhập tên tài khoản & mật khẩu (hoặc bấm **Tạo tài khoản**) rồi bấm **Vào làng** để chơi chung với PC!

---

## Mẹo kiểm thử giao diện cảm ứng ngay trên PC (tuỳ chọn)

Bạn có thể thử giao diện D-pad ảo ngay trên Windows trước khi build APK bằng lệnh PowerShell:
```powershell
$env:LANGQUE_MOBILE = "1"
python online.py
```
