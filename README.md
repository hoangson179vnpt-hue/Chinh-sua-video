# Agent làm video ngắn (bước 1: nội dung)

Mỗi ngày lúc 08:00 (giờ Việt Nam), GitHub Actions chạy `agent.py` để tạo 5 gói nội dung video
cho shop (hook, lời thoại, phụ đề, caption, hashtag) bằng model miễn phí. Kết quả nằm trong thư mục `output/`.

## Thiết lập (làm được hoàn toàn trên điện thoại)

1. Lấy key miễn phí, ví dụ Groq tại https://console.groq.com/keys (hoặc Google AI Studio, Cerebras, OpenRouter).
2. Vào repo → Settings → Secrets and variables → Actions → New repository secret.
   Tên: `GROQ_API_KEYS`, giá trị: key vừa lấy. Nhiều key thì cách nhau bằng dấu phẩy.
   Nhà khác dùng tên `GEMINI_API_KEYS`, `CEREBRAS_API_KEYS`, `OPENROUTER_API_KEYS`.
3. Vào tab Actions → "Tạo nội dung video mỗi ngày" → Run workflow để chạy thử.
4. Mở `output/<ngày>.md` để đọc kết quả.

Không dán key vào file hay vào chat. Nếu báo lỗi model không tồn tại, thêm secret `GROQ_MODEL` (hoặc `GEMINI_MODEL`...) với tên model mới, rồi bổ sung dòng `env` tương ứng trong workflow.

## Có gì, chưa có gì

Có: `llm_providers.py` (tự chuyển key/nhà cung cấp khi hết hạn mức), `agent.py`, lịch chạy hằng ngày.
Chưa có: dựng video, giọng đọc, đăng TikTok/YouTube Shorts và bước duyệt 1 chạm. Đây là các bước tiếp theo.
