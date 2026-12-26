import os, json
import requests


def _api(m):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{m}"


def _chat():
    return os.environ["TELEGRAM_CHAT_ID"]


def notify(text):
    requests.post(_api("sendMessage"), json={"chat_id": _chat(), "text": text}, timeout=30)


def send_package(post, slide_files, reel_path=None):
    """آلبوم اسلایدها، ریلز و کپشن را برای انتشار دستی می‌فرستد."""
    media, fh = [], {}
    for i, f in enumerate(slide_files):
        media.append({"type": "photo", "media": f"attach://p{i}"})
        fh[f"p{i}"] = open(f, "rb")
    requests.post(_api("sendMediaGroup"), data={"chat_id": _chat(), "media": json.dumps(media)},
                  files=fh, timeout=180).raise_for_status()
    if reel_path:
        with open(reel_path, "rb") as v:
            requests.post(_api("sendVideo"), data={"chat_id": _chat(), "supports_streaming": "true",
                                                   "width": 1080, "height": 1920, "caption": "🎬 ریلز"},
                          files={"video": v}, timeout=300).raise_for_status()
    cap = post["caption"] + "\n\n" + " ".join(post["hashtags"])
    notify("📝 کپشن (کپی کن):\n\n" + cap)
