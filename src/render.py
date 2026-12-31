"""ساخت اسلاید به سبک اسکرین‌شات توییتر (X): لوگو، اسم، آدرس سایت، متن و آیکون‌ها."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, features

W, H = 1080, 1350
GREEN = (70, 128, 41)
THEMES = {
    "light": dict(bg=(255, 255, 255), text=(15, 20, 25), sub=(83, 100, 113), faint=(139, 152, 165),
                  line=(207, 217, 222), avatar_bg=(255, 255, 255), avatar_border=(185, 195, 202)),
    "dark": dict(bg=(0, 0, 0), text=(231, 233, 234), sub=(113, 118, 123), faint=(90, 95, 100),
                 line=(47, 51, 54), avatar_bg=(255, 255, 255), avatar_border=(90, 95, 100)),
}
LAST_DROPPED = []  # شماره اسلایدهایی که جای عکس نداشتند
RAQM = features.check("raqm")
if not RAQM:
    import arabic_reshaper
    from bidi.algorithm import get_display
KW = dict(direction="rtl", language="fa") if RAQM else {}


def _s(t):
    return t if RAQM else get_display(arabic_reshaper.reshape(t))


def _len(d, t, f):
    return d.textlength(_s(t), font=f, **KW)


def _text(d, xy, t, f, fill):
    d.text(xy, _s(t), font=f, fill=fill, **KW)


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if _len(d, test, f) <= maxw:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > 1 and len(lines[-1].split()) == 1 and len(lines[-2].split()) > 2:  # کلمه تنها
        p = lines[-2].split()
        lines[-1] = p[-1] + " " + lines[-1]
        lines[-2] = " ".join(p[:-1])
    return lines


def rtl_lines(d, lines, f, right, y, fill, lh):
    for ln in lines:
        _text(d, (right - _len(d, ln, f), y), ln, f, fill)
        y += lh
    return y


def icon(kind, color, size=46):
    """آیکون‌های نوار پایین؛ ۴ برابر رسم و کوچک می‌شوند تا لبه‌ها نرم باشند."""
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w, c, clear = int(3.4 * S), color + (255,), (0, 0, 0, 0)
    t = 3.4
    if kind == "reply":  # حباب گفتگو: فقط خط دور (توخالی) با دم پایین‌چپ
        d.rounded_rectangle([5 * S, 5 * S, 41 * S, 31 * S], radius=13 * S, fill=c)
        d.polygon([(12 * S, 28 * S), (10 * S, 42 * S), (25 * S, 30 * S)], fill=c)
        d.rounded_rectangle([(5 + t) * S, (5 + t) * S, (41 - t) * S, (31 - t) * S], radius=(13 - t) * S, fill=clear)
        d.polygon([(14.5 * S, 27 * S), (13.6 * S, 36 * S), (22.5 * S, 29 * S)], fill=clear)
    elif kind == "retweet":
        d.line([(9 * S, 25 * S), (9 * S, 17 * S), (14 * S, 12 * S), (33 * S, 12 * S)], fill=c, width=w, joint="curve")
        d.polygon([(28 * S, 5 * S), (41 * S, 12 * S), (28 * S, 19 * S)], fill=c)
        d.line([(37 * S, 21 * S), (37 * S, 29 * S), (32 * S, 34 * S), (13 * S, 34 * S)], fill=c, width=w, joint="curve")
        d.polygon([(18 * S, 27 * S), (5 * S, 34 * S), (18 * S, 41 * S)], fill=c)
    elif kind == "like":
        pts = []
        for i in range(0, 361, 3):
            th = math.radians(i)
            x = 16 * math.sin(th) ** 3
            y = 13 * math.cos(th) - 5 * math.cos(2 * th) - 2 * math.cos(3 * th) - math.cos(4 * th)
            pts.append((23 * S + x * 1.2 * S, 22 * S - y * 1.15 * S))
        d.line(pts + [pts[0]], fill=c, width=w, joint="curve")
    elif kind == "hidden":  # «آمار مخفی»: چشم خط‌خورده
        top = [(23 * S + 19 * math.cos(math.pi * k / 40) * S, 23 * S - 12 * math.sin(math.pi * k / 40) * S) for k in range(41)]
        bot = [(23 * S + 19 * math.cos(math.pi * k / 40) * S, 23 * S + 12 * math.sin(math.pi * k / 40) * S) for k in range(41)]
        d.line(top, fill=c, width=w, joint="curve")
        d.line(bot, fill=c, width=w, joint="curve")
        d.ellipse([(23 - 5.5) * S, (23 - 5.5) * S, (23 + 5.5) * S, (23 + 5.5) * S], outline=c, width=w)
        d.line([(10 * S, 41 * S), (37 * S, 6 * S)], fill=clear, width=w + 5 * S)
        d.line([(10 * S, 41 * S), (37 * S, 6 * S)], fill=c, width=w)
    elif kind == "bookmark":
        d.line([(12 * S, 8 * S), (12 * S, 39 * S), (23 * S, 30 * S), (34 * S, 39 * S), (34 * S, 8 * S), (12 * S, 8 * S)],
               fill=c, width=w, joint="curve")
    elif kind == "share":
        d.line([(23 * S, 28 * S), (23 * S, 7 * S)], fill=c, width=w)
        d.line([(14 * S, 14 * S), (23 * S, 5 * S), (32 * S, 14 * S)], fill=c, width=w, joint="curve")
        d.line([(10 * S, 24 * S), (10 * S, 40 * S), (36 * S, 40 * S), (36 * S, 24 * S)], fill=c, width=w, joint="curve")
    return im.resize((size, size), Image.LANCZOS)


def avatar(logo_path, th, size=116):
    """لوگو داخل دایره سفید با حاشیه طوسی باریک."""
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, n - 1, n - 1], fill=th["avatar_border"] + (255,))
    b = 2 * S  # ضخامت حاشیه
    d.ellipse([b, b, n - 1 - b, n - 1 - b], fill=th["avatar_bg"] + (255,))
    logo = Image.open(logo_path).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").getbbox())
    box = int(n * 0.54)
    logo.thumbnail((box, box), Image.LANCZOS)
    # وسط‌چین نوری: مرکز جرم لوگو (نه کادر دورش) روی مرکز دایره؛ چون D سمت راست سنگین‌تر است
    a = logo.getchannel("A")
    w, h = a.size
    data = list(a.getdata())
    tot = sum(data) or 1
    cx = sum((i % w) * v for i, v in enumerate(data)) / tot
    cy = sum((i // w) * v for i, v in enumerate(data)) / tot
    im.alpha_composite(logo, (round(n / 2 - cx), round(n / 2 - cy)))
    return im.resize((size, size), Image.LANCZOS)


def build_slide(s, cfg, fonts, root, image=None, top_base=200, slide_no=0):
    th = THEMES.get(cfg.get("theme", "light"), THEMES["light"])
    fname, fsite, ftitle, fbody, fft1, fft2 = fonts
    img = Image.new("RGBA", (W, H), th["bg"] + (255,))
    d = ImageDraw.Draw(img)
    R, maxw = W - 72, W - 144
    t_lines = wrap(d, s["title"], ftitle, maxw)
    b_lines = wrap(d, s["body"], fbody, maxw)
    t_lh, b_lh = int(ftitle.size * 1.5), int(fbody.size * 1.78)
    head_h, icon_h = 116, 46
    text_h = head_h + 44 + len(t_lines) * t_lh + 14 + len(b_lines) * b_lh
    block = text_h + 52 + 2 + 30 + icon_h
    top = max(100, min(top_base, H - 230 - block))  # سربرگ همیشه در یک جا؛ فقط متن خیلی بلند بالاتر می‌رود
    img_h = 0
    if image is not None:  # عکس زیر متن، بالای نوار آیکون‌ها
        room = (H - 250) - (top + text_h + 28) - (28 + 2 + 30 + icon_h)
        img_h = min(520, room)
        if img_h < 200:
            image, img_h = None, 0
            LAST_DROPPED.append(slide_no)

    # سربرگ: لوگو (راست) ← اسم ← آدرس سایت کمرنگ (مثل آیدی) ... سه‌نقطه (چپ)
    img.alpha_composite(avatar(root / cfg["logo"], th), (R - 116, top))
    d = ImageDraw.Draw(img)
    name = cfg["account_name"]
    name_right = R - 116 - 24
    name_w = _len(d, name, fname)
    _text(d, (name_right - name_w, top + 58 - fname.size * 0.78), name, fname, th["text"])
    site = cfg["account_site"]
    d.text((name_right - name_w - 20 - d.textlength(site, font=fsite), top + 58 - fsite.size * 0.72),
           site, font=fsite, fill=th["faint"])
    for k in range(3):
        cx = 72 + 14 + k * 20
        d.ellipse([cx - 4.5, top + 58 - 4.5, cx + 4.5, top + 58 + 4.5], fill=th["sub"])

    y = top + head_h + 44
    y = rtl_lines(d, t_lines, ftitle, R, y, th["text"], t_lh) + 14
    y = rtl_lines(d, b_lines, fbody, R, y, th["text"], b_lh)
    if image is not None:
        y += 28
        pic = ImageOps.fit(image.convert("RGB"), (maxw, img_h), Image.LANCZOS)
        mask = Image.new("L", (maxw * 2, img_h * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, maxw * 2 - 1, img_h * 2 - 1], radius=64, fill=255)
        mask = mask.resize((maxw, img_h), Image.LANCZOS)
        img.paste(pic, (72, y), mask)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([72, y, 72 + maxw - 1, y + img_h - 1], radius=32, outline=th["line"], width=2)
        y += img_h + 28
    else:
        y += 52
    d.line([(72, y), (W - 72, y)], fill=th["line"], width=2)
    y += 30
    # چیدمان مثل توییتر: سه آیکون اول با فاصله، سه‌تای آخر کنار هم در راست
    xs = [72, 330, 585, W - 72 - 46 - 2 * 66, W - 72 - 46 - 66, W - 72 - 46]
    for x, kind in zip(xs, ("reply", "retweet", "like", "hidden", "bookmark", "share")):
        img.alpha_composite(icon(kind, th["sub"]), (int(x), int(y)))
    d = ImageDraw.Draw(img)

    # پایین: برند
    n1, n2 = cfg["footer_name"], cfg["footer_text"]
    d.rounded_rectangle([W / 2 - 50, H - 205, W / 2 + 50, H - 199], radius=3, fill=GREEN + (255,))
    _text(d, ((W - _len(d, n1, fft1)) / 2, H - 178), n1, fft1, GREEN + (255,))
    _text(d, ((W - _len(d, n2, fft2)) / 2, H - 120), n2, fft2, th["sub"])
    return img.convert("RGB")


def render_post(post, cfg, outdir):
    root = Path(__file__).resolve().parent.parent
    fb, fr = str(root / cfg["font_bold"]), str(root / cfg["font_regular"])
    fonts = (ImageFont.truetype(fb, 50), ImageFont.truetype(fr, 36), ImageFont.truetype(fb, 46),
             ImageFont.truetype(fr, 38), ImageFont.truetype(fb, 40), ImageFont.truetype(fr, 33))
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    files = []
    pics = {int(k): v for k, v in (post.get("images") or {}).items() if Path(v).exists()}
    top_base = 120 if pics else 200
    LAST_DROPPED.clear()
    for i, s in enumerate(post["slides"], 1):
        p = outdir / f"slide_{i}.png"
        pic = Image.open(pics[i]) if i in pics else None
        build_slide(s, cfg, fonts, root, pic, top_base, i).save(p, "PNG")
        files.append(p)
    return files
