"""ساخت اسلاید با Pillow. اگر Pexels کلید داشته باشد عکس واقعی، وگرنه پس‌زمینه ساده."""
import io, math, os, random
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps, features

W, H = 1080, 1350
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
    # جلوگیری از کلمه تنها در خط آخر
    if len(lines) > 1 and len(lines[-1].split()) == 1:
        prev = lines[-2].split()
        if len(prev) > 2:
            lines[-1] = prev[-1] + " " + lines[-1]
            lines[-2] = " ".join(prev[:-1])
    return lines


def block(d, text, f, y, color, maxw, gap, shadow=True):
    for ln in wrap(d, text, f, maxw):
        x = (W - _len(d, ln, f)) / 2
        if shadow:
            _text(d, (x + 2, y + 3), ln, f, (0, 0, 0, 110))
        _text(d, (x, y), ln, f, color)
        y += int(f.size * gap)
    return y


def gradient(c1, c2):
    img = Image.new("RGB", (W, H), c1)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    return img


def leaf(d, cx, cy, length, ang, color):
    pts = [(t * length, math.sin(t * math.pi) * length * 0.28) for t in [i / 20 for i in range(21)]]
    pts += [(t * length, -math.sin(t * math.pi) * length * 0.28) for t in [i / 20 for i in range(20, -1, -1)]]
    ca, sa = math.cos(ang), math.sin(ang)
    d.polygon([(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts], fill=color)


def fallback_bg(i):
    pairs = [((38, 70, 50), (18, 36, 28)), ((60, 88, 62), (24, 44, 32)), ((92, 84, 60), (34, 38, 26)),
             ((84, 104, 64), (26, 46, 30)), ((150, 98, 66), (52, 34, 26))]
    img = gradient(*pairs[(i - 1) % 5]).convert("RGBA")
    rnd = random.Random(i)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pal = [(58, 110, 72), (76, 132, 84), (96, 150, 96), (44, 90, 60), (120, 165, 105)]
    for _ in range(26):
        leaf(d, rnd.randint(-40, W + 40), H - 330 + rnd.randint(-10, 60), rnd.randint(220, 460),
             -math.pi / 2 + rnd.uniform(-0.9, 0.9), rnd.choice(pal) + (255,))
    d.rectangle([0, H - 250, W, H], fill=(70, 48, 36, 255))
    img.alpha_composite(layer)
    return img


def _download(url):
    return Image.open(io.BytesIO(requests.get(url, timeout=60).content)).convert("RGB")


def local_photos(n):
    """عکس‌های خود کاربر از پوشه photos/ (اولویت اول)."""
    folder = Path(__file__).resolve().parent.parent / "photos"
    files = [p for p in folder.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    random.shuffle(files)
    out = []
    for p in files:
        if len(out) >= n:
            break
        try:
            out.append(Image.open(p).convert("RGB"))
        except Exception as e:
            print("bad photo", p.name, e)
    return out


def photos(query, n):
    """اول عکس‌های خود کاربر، بعد Pixabay (کلید فوری و رایگان)، بعد Pexels؛ اگر هیچ‌کدام نبود لیست خالی."""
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


def render_post(post, cfg, outdir, pexels_key=None):
    root = Path(__file__).resolve().parent.parent
    fb = ImageFont.truetype(str(root / cfg["font_bold"]), 72)
    ft = ImageFont.truetype(str(root / cfg["font_bold"]), 38)
    fr = ImageFont.truetype(str(root / cfg["font_regular"]), 46)
    fs = ImageFont.truetype(str(root / cfg["font_regular"]), 32)
    n = len(post["slides"])
    bgs = photos(post.get("image_query") or cfg["pexels_fallback_query"], n)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    files = []
    for i, s in enumerate(post["slides"], 1):
        if i - 1 < len(bgs):
            img = ImageOps.fit(bgs[i - 1], (W, H), Image.LANCZOS).convert("RGBA")
            img.alpha_composite(Image.new("RGBA", (W, H), (14, 24, 14, 150)))
        else:
            img = fallback_bg(i)
            img.alpha_composite(Image.new("RGBA", (W, H), (20, 28, 18, 105)))
        d = ImageDraw.Draw(img, "RGBA")
        # برچسب بالا
        tw = _len(d, s["tag"], ft)
        x0 = (W - tw) / 2 - 36
        d.rounded_rectangle([x0, 140, x0 + tw + 72, 140 + ft.size * 1.9], radius=60, fill=(226, 196, 150, 255))
        _text(d, ((W - tw) / 2, 140 + ft.size * 0.35), s["tag"], ft, (50, 36, 24, 255))
        y = block(d, s["title"], fb, 330, (255, 255, 255, 255), 820, 1.45)
        block(d, s["body"], fr, y + 40, (240, 232, 214, 255), 860, 1.6, shadow=False)
        hw = d.textlength(cfg["handle"], font=fs)
        d.text(((W - hw) / 2, H - 70), cfg["handle"], font=fs, fill=(240, 232, 214, 230))
        for k in range(n):
            cx = W / 2 - (n - 1) * 14 + k * 28
            d.ellipse([cx - 7, H - 115, cx + 7, H - 101],
                      fill=(255, 255, 255, 255) if k == i - 1 else (150, 160, 145, 255))
        p = outdir / f"slide_{i}.jpg"  # اینستاگرام فقط JPEG می‌پذیرد
        img.convert("RGB").save(p, "JPEG", quality=92)
        files.append(p)
    return files
