[app]

# Tên hiển thị trên màn hình điện thoại
title = Làng Quê Online

# Mã gói ứng dụng (chữ thường, không dấu, không khoảng trắng)
package.name = langqueonline
package.domain = com.langque

# Thư mục mã nguồn
source.dir = .

# Các định dạng file cần đóng gói vào APK
source.include_exts = py,png,jpg,jpeg,webp,gif,wav,ogg,mp3,ttf,otf,json,txt

# Loại bỏ thư mục không cần thiết ở runtime để file APK gọn nhẹ
source.exclude_dirs = tests,bin,.buildozer,.git,.github,p4a-recipes,cho_duyet,TRANGPHUC,__pycache__,build,dist,ĐỒ MỚI LÀM

# Loại bỏ file chỉ dùng trên PC / tài liệu
source.exclude_patterns = *.bat,*.md,*.ipynb,*.sh,*.spec,*.zip,*.ico,server.py,Gemini_Generated_Image_*.png,character-data*.json,loi_game.txt,save_data.json,vao_lang.json

# Phiên bản ứng dụng
version = 1.0.0

# Thư viện Python cần biên dịch vào APK
# - pygame_ce: custom recipe trong ./p4a-recipes/pygame_ce (pygame-ce 2.5.6)
# - openssl, certifi: hỗ trợ kết nối HTTPS/TLS qua đường hầm (Tailscale / Cloudflare...)
requirements = python3,pygame_ce,openssl,certifi

# Icon ứng dụng
icon.filename = %(source.dir)s/assets/ui/android_icon.png

# Chơi màn hình ngang, toàn màn hình
orientation = landscape
fullscreen = 1

# Quyền mạng Android (bắt buộc để chơi Online)
android.permissions = INTERNET, ACCESS_NETWORK_STATE

# Cấu hình Android SDK / NDK theo chuẩn p4a hiện tại
android.api = 35
android.minapi = 24
android.ndk = 28c
android.ndk_api = 24

# Kiến trúc CPU: arm64-v8a chạy hầu hết điện thoại Android hiện đại và build nhanh gấp đôi.
# Nếu cần hỗ trợ máy 32-bit rất cũ, đổi thành: arm64-v8a, armeabi-v7a
android.archs = arm64-v8a

android.allow_backup = True
android.accept_sdk_license = True

# Dùng SDL2 bootstrap + custom recipe cho pygame-ce
p4a.bootstrap = sdl2
p4a.branch = master
p4a.local_recipes = ./p4a-recipes

[buildozer]

# Mức chi tiết log (2 = đầy đủ để dễ kiểm tra nếu có lỗi)
log_level = 2

# Cho phép chạy trong Docker / Colab / GitHub Actions với quyền root
warn_on_root = 0
