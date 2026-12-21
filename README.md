# Agent làm video ngắn (tự động từ nội dung đến video chờ đăng)

Mỗi ngày lúc 08:00 (giờ Việt Nam), GitHub Actions chạy:

1. `agent.py`: viết 5 gói nội dung (hook, lời thoại, phụ đề, caption, hashtag) bằng model miễn phí.
2. `video.py`: dựng 5 video dọc 9:16 có giọng đọc tiếng Việt (edge-tts, miễn phí) và phụ đề, từ ảnh/clip của bạn.
3. Đưa video lên mục **Releases** của repo (đánh dấu "chờ duyệt") để xem và tải trên điện thoại.
4. Bạn duyệt, rồi nhắn Claude "đăng video số ..." để đăng lên TikTok Món quà nhỏ và YouTube Shorts.

## Thiết lập một lần (làm được trên điện thoại)

1. **Key model miễn phí.** Lấy tại https://console.groq.com/keys (hoặc Google AI Studio, Cerebras, OpenRouter).
   Vào repo → Settings → Secrets and variables → Actions → New repository secret:
   tên `GROQ_API_KEYS`, giá trị là key. Nhiều key thì cách nhau bằng dấu phẩy.
   Nhà khác dùng `GEMINI_API_KEYS`, `CEREBRAS_API_KEYS`, `OPENROUTER_API_KEYS`.
2. **Ảnh và clip của shop.** Vào repo → Add file → Upload files:
   - `assets/clips/`: clip chuyển động thật (ví dụ clip vidIQ bạn đã tạo). Được dùng trước.
   - `assets/photos/`: ảnh sản phẩm. Được dùng khi cần thêm cảnh, có hiệu ứng zoom nhẹ.
   - `assets/music/`: nhạc nền mp3 (tùy chọn, bạn tự chọn nhạc được phép dùng).
3. Tab Actions → "Tạo video mỗi ngày" → Run workflow để chạy thử.

Không dán key vào file hay vào chat. Nếu báo lỗi model không tồn tại, thêm secret `GROQ_MODEL`
(hoặc `GEMINI_MODEL`...) và dòng `env` tương ứng trong workflow.

## Giới hạn cần biết

- Video lấy hình từ ảnh/clip bạn tải lên, agent không tự tạo hình AI mới (tạo clip AI cần credit trả theo lượt).
  Muốn video chuyển động thật thì bổ sung nhiều clip vào `assets/clips/`.
- Đăng bài làm qua Claude (đã kết nối PostĐaKênh), chưa tự đăng hoàn toàn để có bước duyệt của bạn.
- Phụ đề được chia thời gian theo độ dài câu nên có thể lệch nhẹ so với giọng đọc.
