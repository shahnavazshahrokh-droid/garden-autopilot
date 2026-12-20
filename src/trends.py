"""جمع‌آوری ترند بدون هیچ مصرف توکن: یوتوب + اخبار گوگل + یادداشت‌های دستی."""
import os, datetime as dt
import requests, feedparser


def youtube(queries, days, per_query, key):
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for q in queries:
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params=dict(part="snippet", q=q, type="video", order="viewCount",
                        publishedAfter=after, maxResults=per_query, key=key),
            timeout=30,
        )
        r.raise_for_status()
        out += [it["snippet"]["title"] for it in r.json().get("items", [])]
    return out


def news(queries, per_query):
    out = []
    for q in queries:
        url = "https://news.google.com/rss/search?q=" + requests.utils.quote(q) + "&hl=en&gl=US&ceid=US:en"
        feed = feedparser.parse(url)
        out += [e.title for e in feed.entries[:per_query]]
    return out


def collect(cfg):
    items = []
    key = os.getenv("YOUTUBE_API_KEY")
    if key:
        try:
            items += youtube(cfg["youtube_queries"], cfg["youtube_days"], cfg["youtube_per_query"], key)
        except Exception as e:
            print("youtube failed:", e)
    try:
        items += news(cfg["news_queries"], cfg["news_per_query"])
    except Exception as e:
        print("news failed:", e)
    items += cfg.get("manual_notes", [])
    seen, res = set(), []
    for t in items:
        k = t.lower()[:50]
        if k not in seen:
            seen.add(k)
            res.append(t[:110])
    return res[: cfg["max_trend_items"]]
