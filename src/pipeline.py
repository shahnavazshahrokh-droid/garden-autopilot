"""منطق مشترک: ساخت پست جدید، رندر مجدد، ذخیره حالت (data/history.json)."""
import base64, difflib, io, json, shutil, datetime as dt
from pathlib import Path
from PIL import Image, ImageOps
from trends import collect, pick_focus
from generate import generate
from render import render_post

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "history.json"


def load_cfg():
    return json.load(open(ROOT / "config.json", encoding="utf-8"))


def load_state():
    if not STATE.exists():
        return {"history": [], "last": None}
    d = json.load(open(STATE, encoding="utf-8"))
    if isinstance(d, list):  # فرمت قدیمی
        d = {"history": d, "last": None}
    d.setdefault("history", [])
    d.setdefault("last", None)
    return d


def save_state(st):
    STATE.parent.mkdir(exist_ok=True)
    st["history"] = st["history"][-80:]
    json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _topics(h):
    return [x["topic"] if isinstance(x, dict) else str(x) for x in h]


def new_post(cfg, st):
    """موضوع جدید انتخاب و پست را می‌سازد؛ در st['last'] می‌گذارد و به history اضافه می‌کند."""
    hist = st["history"]
    focus = pick_focus(cfg, hist)
    sub = focus["subject"]["fa"] if focus["subject"] else "-"
    print("focus:", focus["area"]["fa"], "/", focus["kind"]["fa"], "/", sub, "/", focus["angle"])
    groups = collect(cfg, focus)
    print({k: len(v) for k, v in groups.items()})
    if sum(len(v) for v in groups.values()) < 3:
        raise RuntimeError("ترند کافی پیدا نشد (اینترنت یا کلیدها را بررسی کن)")
    avoid = _topics(hist[-30:])
    for _ in range(3):
        post = generate(groups, avoid, cfg, focus)
        if not any(difflib.SequenceMatcher(None, post["topic"], t).ratio() > 0.7 for t in _topics(hist[-30:])):
            break
        print("topic too similar, regenerating:", post["topic"])
        avoid.append(post["topic"])
    post["id"] = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")
    st["last"] = {"post": post}
    hist.append({"topic": post["topic"], "area": focus["area"]["id"], "kind": focus["kind"]["id"],
                 "subject": sub, "angle": focus["angle"], "date": dt.date.today().isoformat()})
    return post


def add_pics(st, blobs):
    """عکس‌های ارسالی را به‌ترتیب روی اسلایدهای خالی می‌گذارد (۱ تا ۵)؛ اگر همه پر بود از اول جایگزین می‌شود."""
    pics = st["last"].setdefault("pics", {})
    placed = []
    for data in blobs:
        free = [k for k in range(1, 6) if str(k) not in pics]
        slot = free[0] if free else (len(placed) % 5) + 1  # همه پر بود: از اسلاید ۱ جایگزین کن
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
        im.thumbnail((1000, 1000))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=78)
        pics[str(slot)] = base64.b64encode(buf.getvalue()).decode()
        placed.append(slot)
    return placed


def render_last(cfg, st):
    """اسلایدهای آخرین پست را می‌سازد (عکس‌ها در صورت وجود)."""
    import render as R
    out = ROOT / "out"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    post = dict(st["last"]["post"])
    images = {}
    for k, b64 in (st["last"].get("pics") or {}).items():
        f = out / f"pic{k}.jpg"
        f.write_bytes(base64.b64decode(b64))
        images[int(k)] = str(f)
    if images:
        post["images"] = images
    return render_post(post, cfg, out / "slides")
