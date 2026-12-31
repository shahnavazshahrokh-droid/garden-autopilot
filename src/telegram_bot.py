import os, json
import requests


def _api(m):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{m}"


def _chat():
    return str(os.environ["TELEGRAM_CHAT_ID"])


def notify(text, markup=None):
    body = {"chat_id": _chat(), "text": text}
    if markup:
        body["reply_markup"] = markup
    requests.post(_api("sendMessage"), json=body, timeout=30)


def get_updates(offset=None):
    p = {"timeout": 0, "allowed_updates": json.dumps(["message", "callback_query"])}
    if offset:
        p["offset"] = offset
    return requests.get(_api("getUpdates"), params=p, timeout=30).json().get("result", [])


def confirm_upto(update_id):
    get_updates(update_id + 1)


def answer_callback(cb_id):
    try:
        requests.post(_api("answerCallbackQuery"), json={"callback_query_id": cb_id}, timeout=10)
    except Exception:
        pass


KEYBOARD = {"inline_keyboard": [[{"text": "🔄 پست جدید", "callback_data": "new"}]]}


def download_file(file_id):
    """فایل ارسالی کاربر (عکس) را از تلگرام می‌گیرد."""
    info = requests.get(_api("getFile"), params={"file_id": file_id}, timeout=30).json()["result"]
    url = f"https://api.telegram.org/file/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{info['file_path']}"
    return requests.get(url, timeout=120).content


def send_package(post, slide_files, note=None):
    """آلبوم اسلایدها + کپشن با دکمه‌ها. انتشار را خودت انجام می‌دهی."""
    media, fh = [], {}
    for i, f in enumerate(slide_files):
        media.append({"type": "photo", "media": f"attach://p{i}"})
        fh[f"p{i}"] = open(f, "rb")
    requests.post(_api("sendMediaGroup"), data={"chat_id": _chat(), "media": json.dumps(media)},
                  files=fh, timeout=180).raise_for_status()
    cap = post["caption"] + "\n\n" + " ".join(post["hashtags"])
    notify("📝 کپشن (کپی کن):\n\n" + cap +
           "\n\n———\n✏️ برای ویرایش همین‌جا بنویس، مثلاً «اسلاید ۲ کوتاه‌تر بشه».\n📷 تا ۵ عکس بفرستی، به ترتیب روی اسلایدهای ۱ تا ۵ می‌ره («بدون عکس» = برداشتن عکس‌ها)." + (("\n\n" + note) if note else ""),
           KEYBOARD)
