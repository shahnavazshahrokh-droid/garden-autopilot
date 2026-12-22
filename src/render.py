"""ساخت اسلاید: عکس خودت (پوشه photos/) + کارت شیشه‌ای + برند پایین."""
import io, math, os, random
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, features

W, H = 1080, 1350
GOLD = (226, 190, 120)
CREAM = (246, 240, 226)
DARK = (14, 26, 18)
RAQM = features.check("raqm")
if not RAQM:
    import arabic_reshaper
    from bidi.algorithm import get_display
KW = dict(direction="rtl", language="fa") if RAQM else {}
FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(n):
    return str(n).translate(FA)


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
    if len(lines) > 1 and len(lines[-1].split()) == 1:  # کلمه تنها در خط آخر
        prev = lines[-2].split()
        if len(prev) > 2:
            lines[-1] = prev[-1] + " " + lines[-1]
            lines[-2] = " ".join(prev[:-1])
    return lines


def center_lines(d, lines, f, y, fill, lh, shadow=False):
    for ln in lines:
        x = (W - _len(d, ln, f)) / 2
        if shadow:
            _text(d, (x + 2, y + 3), ln, f, (0, 0, 0, 90))
        _text(d, (x, y), ln, f, fill)
        y += lh
    return y


# ---------- پس‌زمینه ----------
def leaf(d, cx, cy, length, ang, color):
    pts = [(t * length, math.sin(t * math.pi) * length * 0.28) for t in [i / 20 for i in range(21)]]
    pts += [(t * length, -math.sin(t * math.pi) * length * 0.28) for t in [i / 20 for i in range(20, -1, -1)]]
    ca, sa = math.cos(ang), math.sin(ang)
    d.polygon([(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts], fill=color)


def fallback_bg(i):
    pairs = [((34, 78, 56), (10, 26, 20)), ((52, 90, 62), (12, 30, 22)), ((86, 96, 58), (22, 34, 22)),
             ((44, 96, 84), (10, 30, 30)), ((120, 82, 52), (30, 22, 18))]
    c1, c2 = pairs[(i - 1) % 5]
    img = Image.new("RGB", (W, H), c1)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[k] * (1 - t) + c2[k] * t) for k in range(3)))
    rnd = random.Random(i * 7)
    bokeh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(14):
        r = rnd.randint(50, 150)
        x, y = rnd.randint(0, W), rnd.randint(0, int(H * 0.7))
        col = rnd.choice([(240, 220, 150), (170, 220, 150), (255, 255, 230)]) + (rnd.randint(25, 55),)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=col)
    bokeh = bokeh.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img.convert("RGBA"), bokeh)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    pal = [(40, 92, 62), (58, 116, 74), (78, 138, 86), (30, 70, 48), (104, 156, 96)]
    for _ in range(30):
        leaf(ld, rnd.randint(-60, W + 60), H + rnd.randint(-40, 60), rnd.randint(260, 560),
             -math.pi / 2 + rnd.uniform(-1.0, 1.0), rnd.choice(pal) + (255,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1.2)))
    return img


def local_photos(n):
    folder = Path(__file__).resolve().parent.parent / "photos"
    files = [p for p in folder.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    random.shuffle(files)
    out = []
    for p in files:
        if len(out) >= n:
            break
        try:
            out.append(ImageOps.exif_transpose(Image.open(p)).convert("RGB"))
        except Exception as e:
            print("bad photo", p.name, e)
    return out


def _download(url):
    return Image.open(io.BytesIO(requests.get(url, timeout=60).content)).convert("RGB")


def photos(query, n):
    out = local_photos(n)
    pix = os.getenv("PIXABAY_API_KEY")
    if pix and len(out) < n:
        try:
            r = requests.get("https://pixabay.com/api/", params={
                "key": pix, "q": query[:100], "image_type": "photo", "orientation": "vertical",
                "safesearch": "true", "per_page": n + 5}, timeout=30)
            r.raise_for_status()
            for h in r.json().get("hits", []):
                if len(out) >= n:
                    break
                out.append(_download(h["largeImageURL"]))
        except Exception as e:
            print("pixabay failed:", e)
    pex = os.getenv("PEXELS_API_KEY")
    if len(out) < n and pex:
        try:
            r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": pex},
                             params={"query": query, "orientation": "portrait", "per_page": n + 4}, timeout=30)
            r.raise_for_status()
            for p in r.json().get("photos", []):
                if len(out) >= n:
                    break
                out.append(_download(p["src"]["large2x"]))
        except Exception as e:
            print("pexels failed:", e)
    return out


# ---------- اجزای طراحی ----------
def shade(img):
    """گرادیان تیره از بالا (ملایم) به پایین (قوی‌تر) برای خوانایی."""
    mask = Image.linear_gradient("L").resize((W, H)).point(lambda v: 70 + int(v * 0.5))
    layer = Image.new("RGBA", (W, H), DARK + (0,))
    layer.putalpha(mask)
    img.alpha_composite(layer)


def glass_card(img, box, radius=56):
    x0, y0, x1, y1 = [int(v) for v in box]
    region = img.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(24))
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius=radius, fill=255)
    img.paste(region, (x0, y0), mask)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=DARK + (150,), outline=GOLD + (140,), width=2)
    img.alpha_composite(ov)


def draw_brand(d, handle, f_brand, y):
    tw = d.textlength(handle, font=f_brand)
    x = (W - tw) / 2
    d.text((x, y), handle, font=f_brand, fill=GOLD + (255,))
    cy = y + f_brand.size * 0.8
    d.line([(x - 150, cy), (x - 34, cy)], fill=GOLD + (170,), width=2)
    d.line([(x + tw + 34, cy), (x + tw + 150, cy)], fill=GOLD + (170,), width=2)
    leaf(d, x - 22, cy + 8, 26, -math.pi / 2 - 0.6, GOLD + (255,))


def build_slide(i, n, s, cfg, fonts, bg):
    fb, fr, ftag, fbrand = fonts
    img = bg.convert("RGBA")
    shade(img)
    d = ImageDraw.Draw(img, "RGBA")
    cover, last = i == 1, i == n
    tsize = 80 if cover else 64
    f_title = ImageFont.truetype(fb.path, tsize)
    maxw = 790
    t_lines = wrap(d, s["title"], f_title, maxw)
    t_lh = int(tsize * 1.4)
    for bsize in (41, 37, 34):
        f_body = ImageFont.truetype(fr.path, bsize)
        b_lines = wrap(d, s["body"], f_body, maxw)
        b_lh = int(bsize * 1.75)
        top = 120 if (not cover and not last) else 40
        h = top + 36 + len(t_lines) * t_lh + 26 + len(b_lines) * b_lh
        if last:
            h += 60 + 112
        card_h = h + 120
        if card_h <= 980:
            break
    cy = 640
    y0 = max(190, cy - card_h / 2)
    y1 = min(1150, y0 + card_h)
    glass_card(img, (60, y0, W - 60, y1))
    d = ImageDraw.Draw(img, "RGBA")
    y = y0 + 60
    if cover or last:
        d.rounded_rectangle([W / 2 - 60, y, W / 2 + 60, y + 7], radius=4, fill=GOLD + (255,))
        y += 40
    else:
        cx, r = W / 2, 60
        d.ellipse([cx - r, y, cx + r, y + 2 * r], fill=GOLD + (255,))
        num = fa(i - 1)
        fn = ImageFont.truetype(fb.path, 62)
        _text(d, (cx - _len(d, num, fn) / 2, y + r - 62 * 0.66), num, fn, DARK + (255,))
        y += 2 * r + 36
    y = center_lines(d, t_lines, f_title, y, (255, 255, 255, 255), t_lh, shadow=True)
    y += 26
    y = center_lines(d, b_lines, f_body, y, CREAM + (255,), b_lh)
    if last:
        y += 60
        bw, bh = 700, 112
        bx = (W - bw) / 2
        d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=56, fill=GOLD + (255,))
        label = cfg.get("cta_button", "برای مشاوره پیام بدید")
        fbtn = ImageFont.truetype(fb.path, 44)
        _text(d, ((W - _len(d, label, fbtn)) / 2, y + bh / 2 - 44 * 0.66), label, fbtn, DARK + (255,))
    # بالا: برچسب موضوع (راست) و شماره اسلاید (چپ)
    tw = _len(d, s["tag"], ftag)
    px1 = W - 60
    d.rounded_rectangle([px1 - tw - 64, 78, px1, 78 + 66], radius=33, fill=GOLD + (255,))
    _text(d, (px1 - tw - 32, 78 + 66 / 2 - ftag.size * 0.66), s["tag"], ftag, DARK + (255,))
    cnt = f"{fa(i)} از {fa(n)}"
    _text(d, (60, 78 + 66 / 2 - ftag.size * 0.66), cnt, ftag, CREAM + (230,))
    # پایین: برند، نقطه‌ها، فلش ادامه
    draw_brand(d, cfg["handle"], fbrand, H - 170)
    for k in range(n):
        x = W / 2 - (n - 1) * 15 + k * 30
        on = k == i - 1
        d.ellipse([x - 7, H - 86, x + 7, H - 72], fill=(255, 255, 255, 255) if on else (255, 255, 255, 90))
    if not last:
        d.line([(86, H - 92), (66, H - 79), (86, H - 66)], fill=CREAM + (220,), width=5, joint="curve")
    return img.convert("RGB")


def render_post(post, cfg, outdir, pexels_key=None):
    root = Path(__file__).resolve().parent.parent
    fb = ImageFont.truetype(str(root / cfg["font_bold"]), 64)
    fr = ImageFont.truetype(str(root / cfg["font_regular"]), 41)
    ftag = ImageFont.truetype(str(root / cfg["font_bold"]), 34)
    fbrand = ImageFont.truetype(str(root / cfg["font_bold"]), 40)
    n = len(post["slides"])
    bgs = photos(post.get("image_query") or cfg["pexels_fallback_query"], n)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    files = []
    for i, s in enumerate(post["slides"], 1):
        if i - 1 < len(bgs):
            bg = ImageOps.fit(bgs[i - 1], (W, H), Image.LANCZOS)
        else:
            bg = fallback_bg(i)
        img = build_slide(i, n, s, cfg, (fb, fr, ftag, fbrand), bg)
        p = outdir / f"slide_{i}.jpg"
        img.save(p, "JPEG", quality=92)
        files.append(p)
    return files
