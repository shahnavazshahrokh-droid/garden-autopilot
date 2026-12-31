"""ربات تلگرام: دکمه «پست جدید»، ویرایش متنی و عکس‌ها. هر ۳۰ دقیقه توسط GitHub Actions اجرا می‌شود."""
import sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pipeline
import render
from generate import edit_post
from telegram_bot import (get_updates, confirm_upto, answer_callback, notify, send_package, download_file, _chat)

MAX_ACTIONS = 3
MAX_PICS = 5
HELP = ("سلام! 👋\n"
        "• دکمه «🔄 پست جدید» یا نوشتن «پست جدید»: موضوع تازه\n"
        "• تا ۵ عکس بفرستی: به ترتیب روی اسلایدهای ۱ تا ۵ می‌ره («بدون عکس» = برداشتن عکس‌ها)\n"
        "• هر متن دیگه‌ای = دستور ویرایش، مثلاً «اسلاید ۲ کوتاه‌تر بشه»\n"
        "(ربات هر ۳۰ دقیقه پیام‌ها رو چک می‌کنه، پس جواب کمی دیر می‌رسه.)")


def classify(text):
    t = text.strip()
    if t.startswith(("/start", "/help")):
        return "help"
    if t in ("بدون عکس", "عکس‌ها رو بردار", "عکس ها رو بردار", "/nophoto"):
        return "nocover"
    if t.startswith("/new") or t in ("پست جدید", "جدید", "یکی دیگه", "یه پست دیگه"):
        return "new"
    return "edit"


def collect_actions(updates):
    """فهرست (آخرین update_id, عمل, داده). عکس‌های پشت‌سرهم یک عمل می‌شوند."""
    acts = []
    for u in updates:
        cq, msg = u.get("callback_query"), u.get("message")
        if cq:
            if str(cq["message"]["chat"]["id"]) != _chat():
                continue
            answer_callback(cq["id"])
            acts.append([u["update_id"], cq["data"], None])
        elif msg:
            if str(msg["chat"]["id"]) != _chat():
                continue
            doc = msg.get("document") or {}
            fid = None
            if msg.get("photo"):
                fid = msg["photo"][-1]["file_id"]
            elif str(doc.get("mime_type", "")).startswith("image/"):
                fid = doc["file_id"]
            if fid:
                if acts and acts[-1][1] == "pics" and len(acts[-1][2]) < MAX_PICS:
                    acts[-1][0] = u["update_id"]
                    acts[-1][2].append(fid)
                else:
                    acts.append([u["update_id"], "pics", [fid]])
            elif msg.get("text"):
                acts.append([u["update_id"], classify(msg["text"]), msg["text"]])
    return acts


def run(act, data, cfg, st):
    if act == "help":
        notify(HELP)
        return
    if act == "new":
        notify("⏳ دارم یه پست جدید می‌سازم...")
        pipeline.new_post(cfg, st)
        send_package(st["last"]["post"], pipeline.render_last(cfg, st))
        return
    if not st.get("last"):
        notify("هنوز پستی نساختم. اول «پست جدید» رو بزن.")
        return
    if act == "pics":
        notify(f"⏳ {len(data)} عکس رو روی اسلایدها می‌ذارم...")
        placed = pipeline.add_pics(st, [download_file(f) for f in data])
        files = pipeline.render_last(cfg, st)
        note = f"✅ عکس‌ها روی اسلایدهای {'، '.join(map(str, placed))} رفت."
        if render.LAST_DROPPED:
            note += f"\n⚠️ برای اسلاید {'، '.join(map(str, render.LAST_DROPPED))} متن بلنده و جای عکس نبود؛ بدون عکس موند."
        send_package(st["last"]["post"], files, note)
        return
    if act == "nocover":
        st["last"].pop("pics", None)
        send_package(st["last"]["post"], pipeline.render_last(cfg, st))
        return
    notify("✏️ در حال ویرایش: " + data[:80])
    st["last"]["post"] = edit_post(st["last"]["post"], data, cfg)
    send_package(st["last"]["post"], pipeline.render_last(cfg, st))


def main():
    updates = get_updates()
    if not updates:
        print("no updates")
        return
    acts = collect_actions(updates)
    todo, seen_new = [], False
    for a in acts:  # چند «پست جدید» پشت‌سرهم = یکی
        if a[1] == "new":
            if seen_new:
                continue
            seen_new = True
        todo.append(a)
    todo = todo[:MAX_ACTIONS]
    consumed = updates[-1]["update_id"] if len(todo) == len(acts) or not todo else todo[-1][0]
    cfg = pipeline.load_cfg()
    st = pipeline.load_state()
    try:
        for _, act, data in todo:
            try:
                run(act, data, cfg, st)
            except Exception as e:
                traceback.print_exc()
                notify(f"❌ این کار انجام نشد: {str(e)[:200]}")
    finally:
        pipeline.save_state(st)
        confirm_upto(consumed)
    print("handled", len(todo), "action(s)")


if __name__ == "__main__":
    main()
