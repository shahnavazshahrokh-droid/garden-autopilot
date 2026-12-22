"""جمع‌آوری ترند بدون مصرف توکن. اولویت: سایت‌های ایرانی ← سایت‌های خارجی ← یوتوب.
موضوع هر پست (حوزه + نوع محتوا) به‌صورت چرخشی انتخاب می‌شود و جستجوها بر اساس آن ساخته می‌شوند."""
import os, datetime as dt
import requests, feedparser


def pick_focus(cfg, n):
    """حوزه (روف گاردن > تراس > محوطه‌سازی با وزن config) و نوع محتوا را چرخشی انتخاب می‌کند."""
    areas = [a for a in cfg["areas"] for _ in range(a["weight"])]
    return {"area": areas[n % len(areas)], "kind": cfg["kinds"][n % len(cfg["kinds"])]}


def gnews(q, lang):
    hl, gl, ceid = ("fa", "IR", "IR:fa") if lang == "fa" else ("en", "US", "US:en")
    url = "https://news.google.com/rss/search?q=" + requests.utils.quote(q) + f"&hl={hl}&gl={gl}&ceid={ceid}"
    return [e.title for e in feedparser.parse(url).entries[:6]]


def feed_titles(urls, keywords=None, per_feed=10):
    out = []
    for u in urls:
        try:
            for e in feedparser.parse(u).entries[:per_feed]:
                t = e.title
                if not keywords or any(k in t for k in keywords):
                    out.append(t)
        except Exception as ex:
            print("feed failed:", u, ex)
    return out


def youtube(queries, days, per_query, key):
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for q in queries:
        r = requests.get("https://www.googleapis.com/youtube/v3/search", params=dict(
            part="snippet", q=q, type="video", order="viewCount", publishedAfter=after,
            maxResults=per_query, key=key), timeout=30)
        r.raise_for_status()
        out += [it["snippet"]["title"] for it in r.json().get("items", [])]
    return out


def _dedupe(items, cap):
    seen, res = set(), []
    for t in items:
        k = t.lower()[:50]
        if k not in seen:
            seen.add(k)
            res.append(t[:110])
    return res[:cap]


def _safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        print("source failed:", getattr(fn, "__name__", fn), e)
        return []


def collect(cfg, focus):
    area, kind = focus["area"], focus["kind"]
    # ۱) ایرانی
    iran = []
    for q in [f"{area['fa']} {kind['fa']}", area["fa"], f"{kind['fa']} فضای سبز"] + cfg.get("iran_queries", []):
        iran += _safe(gnews, q, "fa")
    for site in cfg.get("iran_sites", []):
        iran += _safe(gnews, f"{area['fa']} site:{site}", "fa")
    iran += feed_titles(cfg.get("iran_feeds", []), cfg.get("iran_keywords"))
    kw = cfg.get("iran_keywords")
    if kw:  # خبرهای نامرتبط حذف شوند
        iran = [x for x in iran if any(k in x for k in kw)]
    # ۲) خارجی
    foreign = []
    for q in [f"{area['en']} {kind['en']}", f"{area['en']} ideas"]:
        foreign += _safe(gnews, q, "en")
    foreign += feed_titles(cfg.get("foreign_feeds", []))
    # ۳) یوتوب
    yt = []
    key = os.getenv("YOUTUBE_API_KEY")
    if key:
        yt = _safe(youtube, [f"{area['en']} {kind['en']}", area["en"]], cfg.get("youtube_days", 30), 3, key)
    groups = {
        "iran": _dedupe(iran, cfg.get("max_iran", 8)),
        "foreign": _dedupe(foreign, cfg.get("max_foreign", 6)),
        "youtube": _dedupe(yt, cfg.get("max_youtube", 4)),
        "manual": cfg.get("manual_notes", []),
    }
    return groups
