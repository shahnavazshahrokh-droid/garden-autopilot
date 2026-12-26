"""اجرای زمان‌بندی‌شده: پست جدید ← اسلایدها ← تلگرام. انتشار را خودت انجام می‌دهی."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pipeline
from telegram_bot import send_package

cfg = pipeline.load_cfg()
st = pipeline.load_state()
print("history size:", len(st["history"]))
pipeline.new_post(cfg, st)
files = pipeline.render_last(cfg, st)
send_package(st["last"]["post"], files)
pipeline.save_state(st)
print("done; state saved")
