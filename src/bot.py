"""ربات تلگرام: دکمه «پست جدید» و ویرایش متنی. هر ۳۰ دقیقه توسط GitHub Actions اجرا می‌شود."""
import sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pipeline
from generate import edit_post
from telegram_bot import (get_updates, confirm_upto, answer_callback, notify, send_package, _chat)

MAX_ACTIONS = 3
HELP = ("سلام! 👋\n"
        "• دکمه «🔄 پست جدید» یا نوشتن «پست جدید»: موضوع تازه\n"
        "• هر متن دیگه‌ای = دستور ویرایش، مثلاً «اسلاید ۲ کوتاه‌تر بشه»\n"
        "(ربات هر ۳۰ دقیقه پیام‌ها رو چک می‌کنه، پس جواب کمی دیر می‌رسه.)")


def classify(text):
    t = text.strip()
    if t.startswith(("/start", "/help")):
        return "help"
    if t.startswith("/new") or t in ("پست جدید", "جدید", "یکی دیگه", "یه پست دیگه"):
        return "new"
    return "edit"


def collect_actions(updates):
    acts = []
    for u in updates:
        cq, msg = u.get("callback_query"), u.get("message")
        if cq:
            if str(cq["message"]["chat"]["id"]) != _chat():
                continue
            answer_callback(cq["id"])
            acts.append((u["update_id"], cq["data"], None))
        elif msg and msg.get("text"):
            if str(msg["chat"]["id"]) != _chat():
                continue
            acts.append((u["update_id"], classify(msg["text"]), msg["text"]))
    return acts


def run(act, text, cfg, st):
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
    notify("✏️ در حال ویرایش: " + text[:80])
    st["last"]["post"] = edit_post(st["last"]["post"], text, cfg)
    send_package(st["last"]["post"], pipeline.render_last(cfg, st))


def main():
    updates = get_updates()
    if not updates:
        print("no updates")
        return
    acts = collect_actions(updates)
    # چند «پست جدید» پشت‌سرهم = یکی
    todo, seen_new = [], False
    for a in acts:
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
        for _, act, text in todo:
            try:
                run(act, text, cfg, st)
            except Exception as e:
                traceback.print_exc()
                notify(f"❌ این کار انجام نشد: {str(e)[:200]}")
    finally:
        pipeline.save_state(st)
        confirm_upto(consumed)
    print("handled", len(todo), "action(s)")


if __name__ == "__main__":
    main()
