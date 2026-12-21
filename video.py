"""Agent bước 2: dựng video 9:16 có giọng đọc và phụ đề từ nội dung của agent.py.

Đầu vào:
  - output/<ngày>.json (do agent.py tạo)
  - assets/clips/*.mp4|mov  (clip chuyển động thật, ưu tiên dùng trước)
  - assets/photos/*.jpg|png (ảnh sản phẩm, dùng hiệu ứng zoom nhẹ)
  - assets/music/*.mp3      (tùy chọn, nhạc nền nhỏ tiếng)
Đầu ra: output/<ngày>/video_1.mp4 ... và video_N.md (caption + hashtag).
"""
import asyncio
import datetime
import json
import os
import pathlib
import subprocess
import sys

W, H, FPS = 1080, 1920, 30
VOICE = os.environ.get("TTS_VOICE", "vi-VN-HoaiMyNeural")
HOOK_SECONDS = 3.0
PHOTO_SECONDS = 2.6
FONT = "DejaVu Sans"  # có sẵn trên máy chạy GitHub Actions, hỗ trợ tiếng Việt

ASSETS = pathlib.Path("assets")


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("Lệnh lỗi: " + " ".join(map(str, cmd[:6])) + "\n" + r.stderr[-1500:])
    return r.stdout


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "csv=p=0", str(path)])
    return float(out.strip())


def synth(text, out_path):
    """Tạo giọng đọc tiếng Việt miễn phí bằng edge-tts."""
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, VOICE, rate="+5%").save(str(out_path)))


def list_assets():
    clips = sorted(p for ext in ("mp4", "mov", "m4v") for p in (ASSETS / "clips").glob(f"*.{ext}"))
    photos = sorted(p for ext in ("jpg", "jpeg", "png") for p in (ASSETS / "photos").glob(f"*.{ext}"))
    music = sorted((ASSETS / "music").glob("*.mp3"))
    if not clips and not photos:
        raise SystemExit("Chưa có ảnh/clip. Thêm file vào assets/photos hoặc assets/clips rồi chạy lại.")
    return clips, photos, music


def plan_segments(clips, photos, total, offset):
    """Chọn thứ tự clip/ảnh phủ đủ thời lượng; xoay vòng theo offset để các video khác nhau."""
    pool = [("clip", c, None) for c in clips[offset % len(clips):] + clips[:offset % len(clips)]] if clips else []
    pool += [("photo", p, PHOTO_SECONDS) for p in
             (photos[offset % len(photos):] + photos[:offset % len(photos)] if photos else [])]
    segs, t, i = [], 0.0, 0
    while t < total - 0.05:
        kind, path, d = pool[i % len(pool)]
        i += 1
        if kind == "clip":
            d = min(duration(path), total - t)
        else:
            d = min(d, total - t)
        if d < 0.3:
            break
        segs.append((kind, path, d))
        t += d
    return segs


def render_segment(kind, path, d, out, idx):
    if kind == "clip":
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"fps={FPS},setsar=1,format=yuv420p")
        cmd = ["ffmpeg", "-y", "-i", str(path), "-t", f"{d:.3f}", "-vf", vf, "-an"]
    else:
        frames = max(int(d * FPS), 1)
        sx = "iw/2-(iw/zoom/2)" if idx % 2 == 0 else "(iw-iw/zoom)*on/%d" % frames
        zp = (f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
              f"zoompan=z='min(1+0.0012*on,1.2)':d={frames}:x='{sx}':y='ih/2-(ih/zoom/2)':"
              f"s={W}x{H}:fps={FPS},setsar=1,format=yuv420p")
        cmd = ["ffmpeg", "-y", "-loop", "1", "-i", str(path), "-t", f"{d:.3f}", "-vf", zp, "-an"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", str(out)]
    run(cmd)


def ass_time(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def build_ass(hook, lines, audio_dur, path):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Hook,{FONT},84,&H0000E6FF,&H000000FF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,6,2,8,70,70,230,1
Style: Sub,{FONT},64,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,5,2,2,80,80,300,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    ev = []
    if hook:
        ev.append(f"Dialogue: 1,{ass_time(0)},{ass_time(min(HOOK_SECONDS, audio_dur))},Hook,,0,0,0,,{hook}")
    lines = [x.strip() for x in lines if x and x.strip()]
    weights = [max(len(x), 1) for x in lines]
    total_w, t = sum(weights) or 1, 0.0
    for text, w in zip(lines, weights):
        d = audio_dur * w / total_w
        # Câu hook đã hiện ở trên cùng nên không lặp lại ở phụ đề dưới.
        if not (hook and text == hook.strip() and t < HOOK_SECONDS):
            ev.append(f"Dialogue: 0,{ass_time(t)},{ass_time(t + d)},Sub,,0,0,0,,{text}")
        t += d
    pathlib.Path(path).write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


def build_video(v, idx, outdir, clips, photos, music):
    work = outdir / f"tmp_{idx}"
    work.mkdir(parents=True, exist_ok=True)
    voice = work / "voice.mp3"
    synth(v["loi_thoai"], voice)
    adur = duration(voice)
    total = adur + 0.5

    segs = plan_segments(clips, photos, total, idx - 1)
    parts = []
    for n, (kind, path, d) in enumerate(segs):
        p = work / f"seg_{n:02d}.mp4"
        render_segment(kind, path, d, p, n)
        parts.append(p)
    (work / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "silent.mp4"], cwd=work)

    build_ass(v.get("hook", ""), v.get("phu_de") or [v["loi_thoai"]], adur, work / "sub.ass")

    final = outdir / f"video_{idx}.mp4"
    cmd = ["ffmpeg", "-y", "-i", "silent.mp4", "-i", "voice.mp3"]
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(pathlib.Path.cwd() / music[(idx - 1) % len(music)])]
        af = "[1:a]volume=1.0[v];[2:a]volume=0.12[m];[v][m]amix=inputs=2:duration=first:normalize=0[a]"
    else:
        af = "[1:a]anull[a]"
    cmd += ["-filter_complex", f"[0:v]subtitles=sub.ass[vv];{af}", "-map", "[vv]", "-map", "[a]",
            "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            str((pathlib.Path.cwd() / final))]
    run(cmd, cwd=work)

    caption = f"{v.get('caption', '')}\n\n{' '.join(v.get('hashtag', []))}\n"
    (outdir / f"video_{idx}.md").write_text(caption, encoding="utf-8")
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    return final


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
    data = json.loads(pathlib.Path(f"output/{day}.json").read_text(encoding="utf-8"))
    clips, photos, music = list_assets()
    outdir = pathlib.Path("output") / day
    outdir.mkdir(parents=True, exist_ok=True)
    for i, v in enumerate(data["videos"], 1):
        print("Dựng video", i, "-", v.get("phong_cach", ""))
        build_video(v, i, outdir, clips, photos, music)
    print("Xong:", outdir)


if __name__ == "__main__":
    main()
