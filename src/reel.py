"""ساخت ریلز عمودی ۹:۱۶ از همان پست: عکس‌های متحرک + متن + موسیقی (پوشه music/)."""
import random, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import render as R

RW, RH, FPS, SCENE = 1080, 1920, 30, 4.6


def _first_sentence(t, limit=80):
    for sep in (".", "؟", "!", "،"):
        if sep in t:
            t = t.split(sep)[0]
            break
    return t[:limit]


def _bg(img):
    """پس‌زمینه با گرادیان تیره؛ بزرگ‌تر ذخیره می‌شود تا زوم کیفیت را خراب نکند."""
    big = ImageOps.fit(img, (int(RW * 1.5), int(RH * 1.5)), Image.LANCZOS).convert("RGBA")
    mask = Image.linear_gradient("L").resize(big.size).point(lambda v: 60 + int(v * 0.55))
    layer = Image.new("RGBA", big.size, R.DARK + (0,))
    layer.putalpha(mask)
    big.alpha_composite(layer)
    return big.convert("RGB")


def _overlay(i, n, s, cfg, fb_path, fr_path):
    img = Image.new("RGBA", (RW, RH), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cover, last = i == 1, i == n
    tsize = 90 if cover else 72
    f_title = ImageFont.truetype(fb_path, tsize)
    f_body = ImageFont.truetype(fr_path, 46)
    f_tag = ImageFont.truetype(fb_path, 36)
    f_brand = ImageFont.truetype(fb_path, 42)
    maxw = 800
    t_lines = R.wrap(d, s["title"], f_title, maxw)
    t_lh = int(tsize * 1.38)
    b_lines = R.wrap(d, s.get("short") or _first_sentence(s["body"]), f_body, maxw)
    b_lh = int(46 * 1.7)
    top = 40 if (cover or last) else 120
    h = top + 36 + len(t_lines) * t_lh + 30 + len(b_lines) * b_lh + ((60 + 112) if last else 0)
    card_h = h + 120
    y0 = 980 - card_h / 2
    d.rounded_rectangle([60, y0, RW - 60, y0 + card_h], radius=56, fill=R.DARK + (170,),
                        outline=R.GOLD + (150,), width=2)
    y = y0 + 60
    if cover or last:
        d.rounded_rectangle([RW / 2 - 60, y, RW / 2 + 60, y + 7], radius=4, fill=R.GOLD + (255,))
        y += 40
    else:
        cx, r = RW / 2, 60
        d.ellipse([cx - r, y, cx + r, y + 2 * r], fill=R.GOLD + (255,))
        fn = ImageFont.truetype(fb_path, 62)
        num = R.fa(i - 1)
        R._text(d, (cx - R._len(d, num, fn) / 2, y + r - 62 * 0.66), num, fn, R.DARK + (255,))
        y += 2 * r + 36
    y = R.center_lines(d, t_lines, f_title, y, (255, 255, 255, 255), t_lh, shadow=True)
    y += 30
    y = R.center_lines(d, b_lines, f_body, y, R.CREAM + (255,), b_lh)
    if last:
        y += 60
        bw, bh = 700, 112
        bx = (RW - bw) / 2
        d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=56, fill=R.GOLD + (255,))
        label = cfg.get("cta_button", "برای مشاوره پیام بدید")
        fbtn = ImageFont.truetype(fb_path, 44)
        R._text(d, ((RW - R._len(d, label, fbtn)) / 2, y + bh / 2 - 44 * 0.66), label, fbtn, R.DARK + (255,))
    # نوار پیشرفت (مثل استوری) و برچسب بالا؛ دور از ناحیه UI اینستاگرام
    gap, seg = 10, (960 - 10 * (n - 1)) / n
    for k in range(n):
        x = 60 + k * (seg + gap)
        d.rounded_rectangle([x, 150, x + seg, 158], radius=4,
                            fill=R.GOLD + (255,) if k < i else (255, 255, 255, 90))
    tw = R._len(d, s["tag"], f_tag)
    px1 = RW - 60
    d.rounded_rectangle([px1 - tw - 64, 200, px1, 266], radius=33, fill=R.GOLD + (255,))
    R._text(d, (px1 - tw - 32, 200 + 33 - 36 * 0.66), s["tag"], f_tag, R.DARK + (255,))
    R.draw_brand(d, cfg["handle"], f_brand, RH - 340)
    return img


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr[-800:])


def _scene(bg, ov, out, i):
    n = int(SCENE * FPS)
    z = f"1+0.10*on/{n}" if i % 2 else f"1.10-0.10*on/{n}"
    fc = (f"[0:v]zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={RW}x{RH}:fps={FPS},format=yuv420p[bg];"
          f"[1:v]format=rgba,fade=in:st=0.3:d=0.5:alpha=1[ov];"
          f"[bg][ov]overlay=0:0:shortest=1,fade=in:st=0:d=0.25,fade=out:st={SCENE - 0.25}:d=0.25,format=yuv420p[v]")
    _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(bg), "-loop", "1", "-framerate", str(FPS), "-t", str(SCENE),
          "-i", str(ov), "-filter_complex", fc, "-map", "[v]", "-t", str(SCENE), "-r", str(FPS),
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", str(out)])


def make_reel(post, cfg, outdir):
    root = Path(__file__).resolve().parent.parent
    fb, fr = str(root / cfg["font_bold"]), str(root / cfg["font_regular"])
    outdir = Path(outdir)
    tmp = outdir / "reel_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    n = len(post["slides"])
    bgs = R.photos(post.get("image_query") or cfg["pexels_fallback_query"], n)
    scenes = []
    for i, s in enumerate(post["slides"], 1):
        base = bgs[i - 1] if i - 1 < len(bgs) else R.fallback_bg(i).convert("RGB")
        _bg(base).save(tmp / f"bg{i}.jpg", "JPEG", quality=90)
        _overlay(i, n, s, cfg, fb, fr).save(tmp / f"ov{i}.png")
        _scene(tmp / f"bg{i}.jpg", tmp / f"ov{i}.png", tmp / f"s{i}.mp4", i)
        scenes.append(tmp / f"s{i}.mp4")
    (tmp / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in scenes))
    joined = tmp / "joined.mp4"
    _run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
          "-c", "copy", str(joined)])
    total = n * SCENE
    tracks = [p for p in (root / "music").glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")]
    final = outdir / "reel.mp4"
    if tracks:
        t = random.choice(tracks)
        print("music:", t.name)
        af = f"afade=t=in:st=0:d=1,afade=t=out:st={total - 1.5}:d=1.5,volume=0.9"
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-stream_loop", "-1", "-i", str(t),
              "-filter:a", af, "-map", "0:v", "-map", "1:a", "-t", str(total), "-c:v", "copy",
              "-c:a", "aac", "-b:a", "160k", str(final)])
    else:  # بدون موسیقی: یک ترک صوتی بی‌صدا برای سازگاری با اینستاگرام
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-f", "lavfi", "-i",
              "anullsrc=r=44100:cl=stereo", "-map", "0:v", "-map", "1:a", "-t", str(total), "-c:v", "copy",
              "-c:a", "aac", "-shortest", str(final)])
    shutil.rmtree(tmp, ignore_errors=True)
    return final
