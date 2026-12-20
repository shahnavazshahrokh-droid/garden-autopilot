"""بررسی تایید در تلگرام؛ در صورت تایید، انتشار در اینستاگرام."""
import json, os, shutil, sys, time
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).parent))
from telegram_bot import poll_decision, notify
from instagram import publish_carousel

ROOT = Path(__file__).resolve().parent.parent
pending = ROOT / "pending"
pf = pending / "post.json"
if not pf.exists():
    print("چیزی در صف نیست.")
    sys.exit(0)
post = json.load(open(pf, encoding="utf-8"))
decision = poll_decision(post["id"])
print("decision:", decision)
if not decision:
    sys.exit(0)

hist_f = ROOT / "data" / "history.json"
hist_f.parent.mkdir(exist_ok=True)
history = json.load(open(hist_f, encoding="utf-8")) if hist_f.exists() else []
history.append(post["topic"])

if decision == "approve":
    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.environ.get("GITHUB_REF_NAME", "main")
    urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/pending/slide_{i}.jpg"
            for i in range(1, len(post["slides"]) + 1)]
    for u in urls:  # صبر تا فایل‌ها روی GitHub در دسترس شوند
        for _ in range(10):
            if requests.head(u, timeout=20).status_code == 200:
                break
            time.sleep(6)
    caption = post["caption"] + "\n\n" + " ".join(post["hashtags"])
    try:
        mid, link = publish_carousel(urls, caption)
        notify("✅ منتشر شد\n" + (link or mid))
    except Exception as e:
        notify(f"❌ انتشار ناموفق بود:\n{e}")
        sys.exit(1)
else:
    notify("❌ پست رد شد. در نوبت بعدی پست جدید ساخته می‌شود.")

json.dump(history[-60:], open(hist_f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
shutil.rmtree(pending)
