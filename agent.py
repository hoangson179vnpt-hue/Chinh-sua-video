"""Agent bước 1: mỗi ngày tạo 5 gói nội dung video (hook, lời thoại, phụ đề, caption).

Chạy: python agent.py
Kết quả: output/YYYY-MM-DD.json và output/YYYY-MM-DD.md (đọc trực tiếp trên GitHub bằng điện thoại).
"""
import datetime
import json
import pathlib

from llm_providers import LLM

SHOP = "Món quà nhỏ"
SAN_PHAM = "áo phông nam, giá 99K"
STYLES = [
    "cô chủ shop thân thiện",
    "kể chuyện / review",
    "vui nhộn theo trend",
    "chuyên nghiệp",
]
SO_VIDEO = 5

SYSTEM = (
    "Bạn là biên kịch video ngắn bán hàng cho TikTok Shop và YouTube Shorts, viết tiếng Việt tự nhiên. "
    "Không dùng cam kết tuyệt đối như 'chất lượng cao', 'cotton 100%', 'tốt nhất', 'số 1'. "
    "Chỉ nêu thông tin đã biết: tên shop, sản phẩm, giá. Không bịa chất liệu, ưu đãi hay số liệu."
)


def build_prompt():
    phong_cach = [STYLES[i % len(STYLES)] for i in range(SO_VIDEO)]
    return (
        f"Shop: {SHOP}. Sản phẩm: {SAN_PHAM}.\n"
        f"Viết {SO_VIDEO} video dọc 9:16, dài khoảng 12-15 giây, theo thứ tự phong cách: {phong_cach}.\n"
        "Mỗi video có hook 3 giây đầu khác nhau. 'loi_thoai' là TOÀN BỘ lời đọc của video, mở đầu bằng chính câu hook, "
        "đọc xong trong khoảng 12-15 giây (khoảng 30-40 từ). 'phu_de' là lời thoại đó cắt thành các dòng ngắn "
        "theo đúng thứ tự (mỗi dòng tối đa 8 từ). Thêm caption và 4-6 hashtag.\n"
        'Trả JSON dạng {"videos":[{"phong_cach":"","hook":"","loi_thoai":"","phu_de":["",""],'
        '"caption":"","hashtag":["#..."]}]}'
    )


def to_markdown(day, videos):
    lines = [f"# Nội dung video ngày {day}", ""]
    for i, v in enumerate(videos, 1):
        lines += [
            f"## Video {i} - {v.get('phong_cach', '')}",
            f"**Hook:** {v.get('hook', '')}",
            "",
            f"**Lời thoại:** {v.get('loi_thoai', '')}",
            "",
            "**Phụ đề:**",
            *[f"- {x}" for x in v.get("phu_de", [])],
            "",
            f"**Caption:** {v.get('caption', '')}",
            " ".join(v.get("hashtag", [])),
            "",
        ]
    return "\n".join(lines)


def main():
    day = datetime.date.today().isoformat()
    data = LLM().ask_json(build_prompt(), system=SYSTEM, temperature=0.8)
    videos = data["videos"]
    out = pathlib.Path("output")
    out.mkdir(exist_ok=True)
    (out / f"{day}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / f"{day}.md").write_text(to_markdown(day, videos), encoding="utf-8")
    print(f"Đã tạo {len(videos)} gói nội dung: output/{day}.md")


if __name__ == "__main__":
    main()
