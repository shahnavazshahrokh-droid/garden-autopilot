"""ترند ← پست ← اسلایدها + ریلز ← ارسال به تلگرام. انتشار را خودت انجام می‌دهی."""
import difflib, json, os, shutil, sys, traceback, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from trends import collect, pick_focus
from generate import generate
from render import render_post
from reel import make_reel
from telegram_bot import send_package, notify

ROOT = Path(__file__).resolve().parent.parent
cfg = json.load(open(ROOT / "config.json", encoding="utf-8"))
hist_f = ROOT / "data" / "history.json"
history = json.load(open(hist_f, encoding="utf-8")) if hist_f.exists() else []
print("history size:", len(history))


def topics(h):
    return [x["topic"] if isinstance(x, dict) else str(x) for x in h]


def too_similar(post, h):
    for t in topics(h[-30:]):
        if difflib.SequenceMatcher(None, post["topic"], t).ratio() > 0.7:
            return True
    return False


focus = pick_focus(cfg, history)
sub = focus["subject"]["fa"] if focus["subject"] else "-"
print("focus:", focus["area"]["fa"], "/", focus["kind"]["fa"], "/", sub, "/", focus["angle"])
groups = collect(cfg, focus)
print({k: len(v) for k, v in groups.items()})
if sum(len(v) for v in groups.values()) < 3:
    sys.exit("ترند کافی پیدا نشد (اینترنت یا کلیدها را بررسی کن)")

avoid = topics(history[-30:])
for attempt in range(3):
    post = generate(groups, avoid, cfg, focus)
    if not too_similar(post, history):
        break
    print("topic too similar, regenerating:", post["topic"])
    avoid = avoid + [post["topic"]]

out = ROOT / "out"
shutil.rmtree(out, ignore_errors=True)
slides = render_post(post, cfg, out / "slides")
reel = None
try:
    reel = make_reel(post, cfg, out)
except Exception:
    traceback.print_exc()
    notify("⚠️ ریلز این بار ساخته نشد؛ اسلایدها و کپشن در ادامه می‌آید.")
notify(f"موضوع: {focus['area']['fa']} — {focus['kind']['fa']} — {sub}\n{post['topic']}")
send_package(post, slides, reel)

history.append({"topic": post["topic"], "area": focus["area"]["id"], "kind": focus["kind"]["id"],
                "subject": sub, "angle": focus["angle"], "date": dt.date.today().isoformat()})
hist_f.parent.mkdir(exist_ok=True)
json.dump(history[-80:], open(hist_f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done; history saved")
