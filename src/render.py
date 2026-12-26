"""ساخت اسلاید به سبک اسکرین‌شات توییتر (X): لوگو، اسم، آدرس سایت، متن و آیکون‌ها."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features

W, H = 1080, 1350
GREEN = (70, 128, 41)
THEMES = {
    "light": dict(bg=(255, 255, 255), text=(15, 20, 25), sub=(83, 100, 113), faint=(139, 152, 165),
                  line=(207, 217, 222), avatar_bg=(255, 255, 255), avatar_border=(185, 195, 202)),
    "dark": dict(bg=(0, 0, 0), text=(231, 233, 234), sub=(113, 118, 123), faint=(90, 95, 100),
                 line=(47, 51, 54), avatar_bg=(255, 255, 255), avatar_border=(90, 95, 100)),
}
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
    """آیکون‌های توییتر؛ ۴ برابر رسم و کوچک می‌شوند تا لبه‌ها نرم باشند."""
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w, c = 4 * S, color + (255,)
    if kind == "reply":
        d.rounded_rectangle([5 * S, 7 * S, 41 * S, 31 * S], radius=10 * S, outline=c, width=w)
        d.polygon([(14 * S, 29 * S), (14 * S, 40 * S), (25 * S, 30 * S)], fill=c)
    elif kind == "retweet":
        d.line([(10 * S, 24 * S), (10 * S, 15 * S), (34 * S, 15 * S)], fill=c, width=w, joint="curve")
        d.polygon([(28 * S, 7 * S), (40 * S, 15 * S), (28 * S, 23 * S)], fill=c)
        d.line([(36 * S, 22 * S), (36 * S, 31 * S), (12 * S, 31 * S)], fill=c, width=w, joint="curve")
        d.polygon([(18 * S, 23 * S), (6 * S, 31 * S), (18 * S, 39 * S)], fill=c)
    elif kind == "like":
        pts = []
        for i in range(0, 361, 4):
            t = math.radians(i)
            x = 16 * math.sin(t) ** 3
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((23 * S + x * 1.2 * S, 22 * S - y * 1.15 * S))
        d.line(pts + [pts[0]], fill=c, width=w, joint="curve")
    elif kind == "views":
        for k, hgt in enumerate((14, 24, 34)):
            x = (9 + k * 13) * S
            d.rounded_rectangle([x, (40 - hgt) * S, x + 7 * S, 40 * S], radius=2 * S, fill=c)
    elif kind == "bookmark":
        d.line([(12 * S, 6 * S), (34 * S, 6 * S), (34 * S, 40 * S), (23 * S, 31 * S), (12 * S, 40 * S), (12 * S, 6 * S)],
               fill=c, width=w, joint="curve")
    elif kind == "share":
        d.line([(23 * S, 28 * S), (23 * S, 6 * S)], fill=c, width=w)
        d.polygon([(23 * S, 3 * S), (13 * S, 14 * S), (33 * S, 14 * S)], fill=c)
        d.line([(10 * S, 22 * S), (10 * S, 40 * S), (36 * S, 40 * S), (36 * S, 22 * S)], fill=c, width=w, joint="curve")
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


def build_slide(s, cfg, fonts, root):
    th = THEMES.get(cfg.get("theme", "light"), THEMES["light"])
    fname, fsite, ftitle, fbody, fft1, fft2 = fonts
    img = Image.new("RGBA", (W, H), th["bg"] + (255,))
    d = ImageDraw.Draw(img)
    R, maxw = W - 72, W - 144
    t_lines = wrap(d, s["title"], ftitle, maxw)
    b_lines = wrap(d, s["body"], fbody, maxw)
    t_lh, b_lh = int(ftitle.size * 1.5), int(fbody.size * 1.78)
    head_h, icon_h = 116, 46
    block = head_h + 44 + len(t_lines) * t_lh + 14 + len(b_lines) * b_lh + 52 + 2 + 30 + icon_h
    top = max(100, min(200, H - 230 - block))  # سربرگ همیشه در یک جا؛ فقط متن خیلی بلند بالاتر می‌رود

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
    y = rtl_lines(d, b_lines, fbody, R, y, th["text"], b_lh) + 52
    d.line([(72, y), (W - 72, y)], fill=th["line"], width=2)
    y += 30
    for k, kind in enumerate(("reply", "retweet", "like", "views", "bookmark", "share")):
        img.alpha_composite(icon(kind, th["sub"]), (int(72 + k * ((W - 144 - 46) / 5)), int(y)))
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
    for i, s in enumerate(post["slides"], 1):
        p = outdir / f"slide_{i}.png"
        build_slide(s, cfg, fonts, root).save(p, "PNG")
        files.append(p)
    return files
