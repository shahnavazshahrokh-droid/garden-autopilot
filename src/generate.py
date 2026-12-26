"""تنها بخش LLM: یک فراخوانی کوتاه به Haiku برای ساخت یک پست کاروسل."""
import json, os, re, time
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
محدودیت: tag حداکثر ۳ کلمه، title حداکثر ۴۵ حرف، body بین ۱۷۰ تا ۲۴۰ حرف، short یک جمله خیلی کوتاه و جذاب (حداکثر ۷۰ حرف) برای ریلز که خلاصه همان body است.
دقیقاً ۵ اسلاید. فقط JSON خالص برگردان، بدون توضیح و بدون ```، با این ساختار:
{"topic":"موضوع کوتاه","image_query":"2-4 English words for stock photo","slides":[{"tag":"","title":"","body":"","short":""}],"caption":"کپشن","hashtags":["#..."]}
هشتگ‌ها ۷ تا ۱۰ تا، ترکیب فارسی و پرجستجو."""


GEM = "https://generativelanguage.googleapis.com/v1beta"


def _flash_models(key):
    """فهرست مدل‌های flash قابل استفاده؛ lite و غیر preview اول."""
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
    names.sort(key=lambda n: ("lite" not in n, "preview" in n or "exp" in n, n))
    return names


def _candidates(cfg):
    key = os.environ["GEMINI_API_KEY"]
    first = cfg.get("gemini_model")
    out = [first] if first and first != "auto" else []
    try:
        for n in _flash_models(key):
            if n not in out:
                out.append(n)
    except Exception as e:
        print("list models failed:", e)
    if not out:
        raise RuntimeError("هیچ مدل Gemini پیدا نشد؛ gemini_model را در config.json بنویس")
    return out[:4]


def _call_gemini(system, user, model):
    key = os.environ["GEMINI_API_KEY"]
    print("gemini model:", model)
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"maxOutputTokens": 4000, "temperature": 0.95, "responseMimeType": "application/json"},
    }
    r = requests.post(f"{GEM}/models/{model}:generateContent", headers={"x-goog-api-key": key}, json=body, timeout=120)
    if not r.ok:
        raise RuntimeError(f"Gemini error {r.status_code}: {r.text[:300]}")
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
    start, end = text.find("{"), text.rfind("}")
    raw = text[start:end + 1]
    raw = re.sub(r",\s*([}\]])", r"\1", raw)  # حذف ویرگول اضافی قبل از } یا ]
    post = json.loads(raw)
    assert len(post["slides"]) == 5, "expected 5 slides"
    for k in ("topic", "image_query", "caption", "hashtags"):
        assert post.get(k), f"missing {k}"
    for sl in post["slides"]:
        assert sl.get("title") and sl.get("body") and sl.get("tag"), "bad slide"
    return post


def _build_user(groups, history, focus):
    area, kind = focus["area"], focus["kind"]
    sub = focus.get("subject")
    u = (f"موضوع این پست: {area['fa']} — {kind['fa']}\n"
         f"منظور: {kind['brief']}\n"
         + (f"موضوع دقیق (حتماً پست درباره همین باشد): {sub['fa']}\n" if sub else "")
         + (f"زاویه روایت: {focus['angle']}\n" if focus.get("angle") else "") +
         "محتوا باید دقیقاً روی همین حوزه باشد. اگر حوزه «محوطه سازی» نیست، محوطه‌سازی را مرکز پست قرار نده. "
         "مثال‌های کاربردی و آموزشی بده.\n\n"
         "ایده‌ها را از منابع زیر بگیر ولی عین عنوان‌ها را کپی نکن. اولویت با منابع ایرانی، بعد خارجی، بعد یوتوب؛ "
         "اگر منبع ایرانی مرتبط نبود از خارجی ایده بگیر و با شرایط ایران تطبیق بده.\n")
    for title, key in (("منابع ایرانی (اولویت اول)", "iran"), ("منابع خارجی (اولویت دوم)", "foreign"),
                       ("یوتوب (اولویت سوم)", "youtube"), ("یادداشت‌های خود صاحب پیج", "manual")):
        if groups.get(key):
            u += f"\n{title}:\n- " + "\n- ".join(groups[key]) + "\n"
    if history:
        u += "\nموضوعات اخیر (تکرار نکن):\n- " + "\n- ".join(history)
    return u


def _ask(system, user, cfg, parse):
    gemini = cfg.get("provider", "gemini") == "gemini"
    models = _candidates(cfg) if gemini else [None]
    last = None
    for attempt in range(6):  # چند تلاش؛ بعد از هر دو خطا مدل بعدی
        model = models[min(attempt // 2, len(models) - 1)]
        try:
            text = _call_gemini(system, user, model) if gemini else _call_claude(system, user, cfg)
            return parse(text)
        except Exception as e:
            last = e
            print(f"attempt {attempt + 1} failed:", str(e)[:300])
            busy = any(c in str(e) for c in ("503", "429", "UNAVAILABLE"))
            time.sleep(8 * (attempt + 1) if busy else 2)
    raise last


def generate(groups, history, cfg, focus):
    return _ask(SYSTEM, _build_user(groups, history, focus), cfg, _parse)


EDIT_SYSTEM = """تو ویرایشگر پست‌های اینستاگرام پیج «دکوباغ» (محوطه‌سازی و روف گاردن) هستی.
پست فعلی و درخواست ویرایش صاحب پیج را می‌گیری. فقط همان تغییر خواسته‌شده را اعمال کن و بقیه را عیناً نگه دار.
لحن همان استادکار صمیمی و محاوره‌ای بماند. قوانین قبلی: دقیقاً ۵ اسلاید، tag حداکثر ۳ کلمه، title حداکثر ۴۵ حرف،
body بین ۱۷۰ تا ۲۴۰ حرف (مگر خودش خواسته کوتاه‌تر/بلندتر شود)، short حداکثر ۷۰ حرف. عدد و ادعای ساختگی اضافه نکن.
فقط JSON خالص با همان ساختار قبلی (topic, image_query, slides[{tag,title,body,short}], caption, hashtags) برگردان."""


def edit_post(post, instruction, cfg):
    core = {k: post[k] for k in ("topic", "image_query", "slides", "caption", "hashtags") if k in post}
    user = "پست فعلی (JSON):\n" + json.dumps(core, ensure_ascii=False) + "\n\nدرخواست ویرایش:\n" + instruction
    new = _ask(EDIT_SYSTEM, user, cfg, _parse)
    return {**post, **new}
