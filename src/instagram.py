import os, time
import requests

G = "https://graph.facebook.com/v21.0"


def _check(r):
    if not r.ok:
        raise RuntimeError(f"Instagram API error: {r.text}")
    return r.json()


def publish_carousel(urls, caption):
    uid, tok = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    ids = []
    for u in urls:
        j = _check(requests.post(f"{G}/{uid}/media", data={"image_url": u, "is_carousel_item": "true",
                                                            "access_token": tok}, timeout=60))
        ids.append(j["id"])
    j = _check(requests.post(f"{G}/{uid}/media", data={"media_type": "CAROUSEL", "children": ",".join(ids),
                                                        "caption": caption, "access_token": tok}, timeout=60))
    cid = j["id"]
    for _ in range(20):
        st = _check(requests.get(f"{G}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=30))
        if st.get("status_code") == "FINISHED":
            break
        time.sleep(3)
    j = _check(requests.post(f"{G}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60))
    mid = j["id"]
    try:
        link = requests.get(f"{G}/{mid}", params={"fields": "permalink", "access_token": tok}, timeout=30).json().get("permalink")
    except Exception:
        link = None
    return mid, link
