import os, json
import requests


def _api(m):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{m}"


def _chat():
    return os.environ["TELEGRAM_CHAT_ID"]


def send_preview(post, files):
    media, fh = [], {}
    for i, f in enumerate(files):
        media.append({"type": "photo", "media": f"attach://p{i}"})
        fh[f"p{i}"] = open(f, "rb")
    requests.post(_api("sendMediaGroup"), data={"chat_id": _chat(), "media": json.dumps(media)},
                  files=fh, timeout=120).raise_for_status()
    cap = post["caption"] + "\n\n" + " ".join(post["hashtags"])
    kb = {"inline_keyboard": [[
        {"text": "✅ تایید و انتشار", "callback_data": f"approve:{post['id']}"},
        {"text": "❌ رد", "callback_data": f"reject:{post['id']}"},
    ]]}
    requests.post(_api("sendMessage"), json={"chat_id": _chat(), "text": "پیشنهاد پست جدید:\n\n" + cap,
                                             "reply_markup": kb}, timeout=30).raise_for_status()


def poll_decision(post_id):
    r = requests.get(_api("getUpdates"), params={"timeout": 0, "allowed_updates": json.dumps(["callback_query"])},
                     timeout=30).json()
    decision, last = None, None
    for u in r.get("result", []):
        last = u["update_id"]
        cq = u.get("callback_query")
        if not cq or str(cq["message"]["chat"]["id"]) != str(_chat()):
            continue
        if cq["data"] == f"approve:{post_id}":
            decision = "approve"
        elif cq["data"] == f"reject:{post_id}":
            decision = "reject"
        try:
            requests.post(_api("answerCallbackQuery"), json={"callback_query_id": cq["id"], "text": "ثبت شد"}, timeout=15)
        except Exception:
            pass
    if last:
        requests.get(_api("getUpdates"), params={"offset": last + 1, "timeout": 0}, timeout=15)
    return decision


def notify(text):
    requests.post(_api("sendMessage"), json={"chat_id": _chat(), "text": text}, timeout=30)
