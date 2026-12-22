"""تنها بخش LLM: یک فراخوانی کوتاه به Haiku برای ساخت یک پست کاروسل."""
import json, os, re
import requests

SYSTEM = """تو صدای پیج «دکوباغ» هستی؛ پیج یک مجری باتجربه محوطه‌سازی، روف گاردن و تراس گاردن در ایران.
لحن: مثل یک استادکار باتجربه و خوش‌صحبت که کنار مشتری ایستاده و ساده و رک توضیح می‌دهد؛ نه مثل ربات و نه مثل کتاب درسی.
- فارسی محاوره‌ای روان و گرم (مثل «بذارید»، «می‌دونید چی می‌شه؟»)، جمله‌های کوتاه، گاهی یک سؤال یا مثال از تجربه کار.
- گاهی با «ما» یا «من» حرف بزن، ولی ماجرای مشخص، اسم یا آمار ساختگی نساز.
- عبارت‌های کلیشه‌ای ممنوع: «در دنیای امروز»، «بدون شک»، «در این پست»، «همانطور که می‌دانید»، «نکته مهم اینجاست». شروع اسلایدها را شبیه هم نکن.
- هر اسلاید یک ایده کامل: عنوان کوتاه و جذاب + توضیح ۲ تا ۳ جمله‌ای که واقعاً به درد بخورد و دلیل «چرا» را هم بگوید.
- ایده‌ها را با شرایط ایران (آب‌وهوا، گیاه‌های در دسترس، سازه ساختمان) تطبیق بده. عدد و آمار فقط اگر کاملاً مطمئنی.
- اسلاید اول قلاب (سؤال یا ادعای جالب)، اسلاید آخر دعوت دوستانه به پیام دادن بدون فشار.
- در title شماره نگذار (شماره خودکار اضافه می‌شود).
- کپشن: ۴ تا ۶ خط، با یک جمله قلاب شروع شود، لحن شخصی، و با یک سؤال تمام شود تا مردم کامنت بگذارند.
محدودیت: tag حداکثر ۳ کلمه، title حداکثر ۴۵ حرف، body بین ۱۷۰ تا ۲۴۰ حرف.
دقیقاً ۵ اسلاید. فقط JSON خالص برگردان، بدون توضیح و بدون ```، با این ساختار:
{"topic":"موضوع کوتاه","image_query":"2-4 English words for stock photo","slides":[{"tag":"","title":"","body":""}],"caption":"کپشن","hashtags":["#..."]}
هشتگ‌ها ۷ تا ۱۰ تا، ترکیب فارسی و پرجستجو."""


GEM = "https://generativelanguage.googleapis.com/v1beta"


def _pick_gemini_model(key, wanted):
    """اگر اسم مدل در config مشخص نباشد، یک مدل flash رایگان را خودکار پیدا می‌کند."""
    if wanted and wanted != "auto":
        return wanted
    r = requests.get(f"{GEM}/models", params={"key": key, "pageSize": 200}, timeout=30)
    r.raise_for_status()
    names = []
    for m in r.json().get("models", []):
        n = m["name"].split("/")[-1]
        if "generateContent" not in m.get("supportedGenerationMethods", []):
            continue
        if "flash" not in n or any(x in n for x in ("image", "tts", "live", "audio", "embed", "thinking", "robotics")):
            continue
        names.append(n)
    if not names:
        raise RuntimeError("هیچ مدل flash پیدا نشد؛ gemini_model را در config.json دستی بنویس")
    # ترجیح: lite (سهمیه رایگان بیشتر)، غیر preview/exp، جدیدترین
    names.sort(key=lambda n: ("lite" not in n, "preview" in n or "exp" in n, n), reverse=False)
    return names[0]


def _call_gemini(system, user, cfg):
    key = os.environ["GEMINI_API_KEY"]
    model = _pick_gemini_model(key, cfg.get("gemini_model", "auto"))
    print("gemini model:", model)
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"maxOutputTokens": 4000, "temperature": 0.8, "responseMimeType": "application/json"},
    }
    r = requests.post(f"{GEM}/models/{model}:generateContent", headers={"x-goog-api-key": key}, json=body, timeout=120)
    if not r.ok:
        raise RuntimeError(f"Gemini error: {r.text[:500]}")
    j = r.json()
    return "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])


def _call_claude(system, user, cfg):
    import anthropic
    msg = anthropic.Anthropic().messages.create(
        model=cfg["model"], max_tokens=1200, system=system,
        messages=[{"role": "user", "content": user}])
    print("tokens in/out:", msg.usage.input_tokens, msg.usage.output_tokens)
    return msg.content[0].text


def _parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    post = json.loads(m.group(0))
    assert len(post["slides"]) == 5, "expected 5 slides"
    for k in ("topic", "image_query", "caption", "hashtags"):
        assert post.get(k), f"missing {k}"
    for sl in post["slides"]:
        assert sl.get("title") and sl.get("body") and sl.get("tag"), "bad slide"
    return post


def generate(trends, history, cfg):
    user = "ترندهای این هفته:\n- " + "\n- ".join(trends)
    if history:
        user += "\n\nموضوعات اخیر (تکرار نکن):\n- " + "\n- ".join(history)
    call = _call_gemini if cfg.get("provider", "gemini") == "gemini" else _call_claude
    last = None
    for attempt in range(2):  # یک بار تلاش مجدد اگر خروجی معتبر نبود
        try:
            return _parse(call(SYSTEM, user, cfg))
        except Exception as e:
            last = e
            print("generate attempt failed:", e)
    raise last
