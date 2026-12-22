"""مرحله ۱: ترند → پست → اسلاید → pending/ (ارسال به تلگرام در مرحله بعد)."""
import json, os, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from trends import collect, pick_focus
from generate import generate
from render import render_post

ROOT = Path(__file__).resolve().parent.parent
cfg = json.load(open(ROOT / "config.json", encoding="utf-8"))
pending = ROOT / "pending"
if (pending / "post.json").exists():
    if os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch":
        import shutil
        shutil.rmtree(pending)  # اجرای دستی = همیشه پست تازه
    else:
        print("یک پست تاییدنشده هنوز در صف است؛ پست جدید ساخته نمی‌شود.")
        sys.exit(0)

hist_f = ROOT / "data" / "history.json"
history = json.load(open(hist_f, encoding="utf-8")) if hist_f.exists() else []
focus = pick_focus(cfg, len(history))
print("focus:", focus["area"]["fa"], "/", focus["kind"]["fa"])
groups = collect(cfg, focus)
print({k: len(v) for k, v in groups.items()})
if sum(len(v) for v in groups.values()) < 3:
    sys.exit("ترند کافی پیدا نشد (اینترنت یا کلیدها را بررسی کن)")

post = generate(groups, history[-15:], cfg, focus)
post["id"] = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S")
render_post(post, cfg, pending, os.getenv("PEXELS_API_KEY"))
json.dump(post, open(pending / "post.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("pending post ready:", post["topic"])
