"""مرحله ۲: ارسال پیش‌نمایش به تلگرام (بعد از commit شدن فایل‌ها)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from telegram_bot import send_preview

ROOT = Path(__file__).resolve().parent.parent
pf = ROOT / "pending" / "post.json"
if not pf.exists():
    sys.exit(0)
post = json.load(open(pf, encoding="utf-8"))
files = sorted((ROOT / "pending").glob("slide_*.jpg"))
send_preview(post, files)
print("preview sent")
