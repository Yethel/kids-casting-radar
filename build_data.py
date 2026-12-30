#!/usr/bin/env python3
"""육아인별체험 모음집 — 정적 웹앱용 data.json 빌더.

키즈캐스트(kidscast.kr) 홈의 공고 카드 + 상세 페이지 + 인스타 수집분(ig_data)을
합쳐 모든 상세 필드가 들어 있는 data.json을 만든다. GitHub Pages에는 백엔드가
없으므로, 목록과 상세를 한 파일로 미리 담아 둔다.

    python3 build_data.py            # 갱신 + 이미지 내려받기
    python3 build_data.py --no-img   # 이미지 건너뛰기

정기 크롤링(9시·10시·18시)에서는 이 파일을 실행한 뒤 git push만 하면 된다.
"""
import hashlib
import html as htmlmod
import json
import os
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kidscast as K  # noqa: E402

DATA_JSON = os.path.join(HERE, "data.json")
IMG_DIR = os.path.join(HERE, "imgs")
BASE = "https://kidscast.kr"
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
DETAIL_TTL = 6 * 3600      # 캐시된 상세를 다시 긁는 주기
KEEP_EXPIRED_DAYS = 2      # 마감 지난 공고를 data.json에 남겨 두는 기간

FIELDS = [
    "slug", "title", "brand", "deadline", "dday_text", "category", "kind",
    "offer_type", "headcount", "tags", "img", "local_img", "url", "summary",
    "instagram", "apply_url", "winners", "target", "mission", "reward", "prep",
    "result_at", "posted", "checked", "_cached_at",
]


def fetch(url, timeout=10):
    r = requests.get(url, headers=UA, timeout=timeout)
    r.raise_for_status()
    return r.content.decode("utf-8", "replace")


def today():
    return time.strftime("%Y-%m-%d")


def load_prev():
    """지난 빌드의 항목을 slug별 캐시로 쓴다(상세 유실 방지)."""
    try:
        with open(DATA_JSON, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return {}
    out = {}
    for it in d.get("items", []):
        if it.get("slug"):
            out[it["slug"]] = it
    return out


def img_key(url):
    """키즈캐스트 이미지 주소 → 로컬 파일 이름(주소의 dpl 파라미터가 바뀌어도 같은 키)."""
    m = re.search(r"images(?:/|%2F)castings(?:/|%2F)([0-9A-Za-z._-]+?\.webp)", url or "")
    key = m.group(1) if m else (url or "")
    return hashlib.sha1(key.encode()).hexdigest()[:24]


def download_image(url):
    """이미지를 imgs/에 내려받고 상대 경로를 돌려준다. 실패하면 빈 문자열."""
    if not url:
        return ""
    if url.startswith("https://yethel.github.io/kids-casting-radar/imgs/"):
        rel = "imgs/" + url.rsplit("/", 1)[-1]
        if os.path.exists(os.path.join(HERE, rel)):
            return rel
    name = img_key(url)
    for ext in ("webp", "jpg", "png"):
        rel = "imgs/%s.%s" % (name, ext)
        if os.path.exists(os.path.join(HERE, rel)):
            return rel
    small = re.sub(r"&w=\d+", "&w=384", url)
    try:
        r = requests.get(small, headers=UA, timeout=10)
        r.raise_for_status()
        if len(r.content) > 400000:
            return ""
        ext = "webp"
        if r.content[:2] == b"\xff\xd8":
            ext = "jpg"
        elif r.content[:4] == b"\x89PNG":
            ext = "png"
        os.makedirs(IMG_DIR, exist_ok=True)
        rel = "imgs/%s.%s" % (name, ext)
        with open(os.path.join(HERE, rel), "wb") as f:
            f.write(r.content)
        print("  img +", rel)
        return rel
    except Exception as e:
        print("  img !", url[:60], e)
        return ""


def merge(old, new):
    out = dict(old or {})
    for k, v in (new or {}).items():
        if v not in (None, "", [], {}) or k not in out:
            out[k] = v
    return out


def slim_item(d):
    out = {}
    for k in FIELDS:
        if k in d and d[k] not in (None, ""):
            out[k] = d[k]
    out["slug"] = d.get("slug", "")
    out["prep"] = d.get("prep") or []
    out["tags"] = d.get("tags") or []
    out["winners"] = d.get("winners") or []
    out["has_detail"] = bool(d.get("target") or d.get("mission") or d.get("winners"))
    return out


def kidscast_items(prev, want_images):
    """홈 카드 + 각 공고 상세를 긁어 합친다."""
    try:
        page = fetch(BASE + "/")
    except Exception as e:
        print("!! 홈을 못 불러옴:", e)
        return [], False
    cards = K.card_list(page)
    print("홈 카드:", len(cards))
    now = time.time()
    out = []
    for c in cards:
        slug = c["slug"]
        cached = prev.get(slug, {})
        merged = merge(cached, c)
        merged["slug"] = slug
        age = now - (cached.get("_cached_at") or 0)
        need = not cached.get("target") or age > DETAIL_TTL or \
            cached.get("deadline") != c.get("deadline")
        if need:
            try:
                d = K.detail(fetch(c.get("url") or BASE + "/castings/" + slug), slug)
                merged = merge(merged, d)
                merged["_cached_at"] = int(now)
                print("  detail", slug)
            except Exception as e:
                print("  detail !", slug, e)
                merged["_cached_at"] = cached.get("_cached_at") or 0
        merged["url"] = c.get("url") or merged.get("url") or ""
        merged["tags"] = K.tags(merged)
        if merged.get("img") and want_images:
            merged["local_img"] = download_image(merged["img"])
        out.append(merged)
        time.sleep(0.2)
    return out, True


def ig_items(want_images):
    """인스타그램에서 직접 수집한 공고(ig_data.py)."""
    try:
        from ig_data import IG_ITEMS, WINNERS
    except Exception:
        IG_ITEMS, WINNERS = [], []
    out = []
    for ig in list(IG_ITEMS) + list(WINNERS):
        it = dict(ig)
        it["tags"] = it.get("tags") or K.tags(it)
        if it.get("img") and want_images:
            it["local_img"] = download_image(it["img"])
        out.append(it)
    print("인스타 수집분:", len(out))
    return out


def main():
    want_images = "--no-img" not in sys.argv
    prev = load_prev()
    today_s = today()

    items, live = kidscast_items(prev, want_images)
    if not live:
        # 홈이 안 열리면 지난 data.json + seed로 버틴다.
        print("지난 data.json으로 대체")
        items = [dict(v, local_img=v.get("local_img") or "") for v in prev.values()
                 if not v.get("slug", "").startswith(("ig-", "win-"))]

    igs = ig_items(want_images)

    seen_ig = {(i.get("instagram") or "").rstrip("/") for i in items if i.get("instagram")}
    merged = {}
    for it in items + igs:
        slug = it.get("slug")
        if not slug:
            continue
        ig_url = (it.get("instagram") or "").rstrip("/")
        if it.get("slug", "").startswith("ig-") and ig_url and ig_url in seen_ig \
                and slug not in {x.get("slug") for x in items}:
            continue
        merged[slug] = merge(merged.get(slug, {}), it)
        if ig_url:
            seen_ig.add(ig_url)

    keep = []
    cutoff = time.mktime(time.strptime(today_s, "%Y-%m-%d")) - KEEP_EXPIRED_DAYS * 86400
    for it in merged.values():
        dl = it.get("deadline") or ""
        if dl and it.get("kind") != "당첨결과":
            try:
                if time.mktime(time.strptime(dl, "%Y-%m-%d")) < cutoff:
                    continue
            except Exception:
                pass
        keep.append(it)

    keep.sort(key=lambda x: (x.get("deadline") or "9999", x.get("title") or ""))
    items_out = [slim_item(x) for x in keep]

    payload = {
        "items": items_out,
        "fetched": int(time.time()),
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source": "kidscast.kr + instagram",
    }
    with open(DATA_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    alive = [x for x in items_out if x.get("kind") != "당첨결과"]
    with_img = [x for x in items_out if x.get("local_img")]
    print("\ndata.json: %d건 (이미지 %d건, %s)" % (len(items_out), len(with_img), payload["built_at"]))
    print("그중 마감 전:", sum(1 for x in alive if (x.get("deadline") or "9999") >= today_s))


if __name__ == "__main__":
    main()
