"""키즈캐스트(kidscast.kr) 공고 파서 — 목록 카드와 상세 공고를 구조화한다."""
import re
import html as htmlmod

BASE = "https://kidscast.kr"


def clean(s):
    s = htmlmod.unescape(s)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def card_list(page_html):
    """홈 페이지에서 공고 카드 목록을 뽑는다."""
    out = []
    for m in re.finditer(r'<article class="casting-card">(.*?)</article>', page_html, re.S):
        block = m.group(1)
        href = re.search(r'class="casting-card-link" href="([^"]+)"', block)
        if not href:
            continue
        slug = href.group(1).rsplit("/castings/", 1)[-1]
        title = re.search(r"<h3>(.*?)</h3>", block, re.S)
        brand = re.search(r'class="casting-card-brand">(.*?)</p>', block, re.S)
        dl = re.search(r'class="casting-card-deadline" dateTime="([^"]+)"[^>]*>(.*?)</time>', block, re.S)
        img = re.search(r'src="(/_next/image\?url=[^"]+|/images/castings/[^"]+)"', block)
        out.append(
            {
                "slug": slug,
                "title": clean(title.group(1)) if title else "",
                "brand": clean(brand.group(1)) if brand else "",
                "deadline": dl.group(1) if dl else "",
                "dday_text": clean(dl.group(2)) if dl else "",
                "img": BASE + htmlmod.unescape(img.group(1)) if img else "",
                "url": BASE + href.group(1),
            }
        )
    # 같은 공고가 두 번 잡히는 경우 제거
    seen, uniq = set(), []
    for c in out:
        if c["slug"] in seen:
            continue
        seen.add(c["slug"])
        uniq.append(c)
    return uniq


def _lines(page_html):
    body = re.sub(r"<script.*?</script>", " ", page_html, flags=re.S)
    body = re.sub(r"<style.*?</style>", " ", body, flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", body)
    return [clean(l) for l in t.split("\n") if clean(l)]


def _after(lines, label, limit=1, stop_labels=()):
    for i, l in enumerate(lines):
        if l == label or l.startswith(label):
            vals = []
            for nxt in lines[i + 1 :]:
                if nxt in stop_labels:
                    break
                vals.append(nxt)
                if len(vals) >= limit:
                    break
            return vals
    return []


def detail(page_html, slug=""):
    lines = _lines(page_html)
    d = {"slug": slug}
    title = re.search(r"<title>(.*?)</title>", page_html, re.S)
    d["title"] = clean(title.group(1)).split("|")[0].strip() if title else ""

    # 머리 영역: D-day, 카테고리, 유형, 제공 형태, 브랜드
    try:
        i = next(
            k
            for k, l in enumerate(lines)
            if re.fullmatch(r"D-\d+|D-DAY|마감일!|오늘 마감|마감", l)
        )
        head = lines[i : i + 6]
        d["dday_text"] = head[0]
        d["category"] = head[1] if len(head) > 1 else ""
        d["kind"] = head[2] if len(head) > 2 else ""
        d["offer_type"] = head[3] if len(head) > 3 else ""
        d["brand"] = head[4] if len(head) > 4 else ""
    except StopIteration:
        d.update(dday_text="", category="", kind="", offer_type="", brand="")

    m = re.search(r"(\d+)\s*명 모집", page_html)
    if not m:
        m = re.search(r"(\d+)\s*명\s*모집", " ".join(lines))
    d["headcount"] = int(m.group(1)) if m else None

    # 요약문: "N명 모집." 뒤 문장
    summary = ""
    for l in lines:
        if "명 모집" in l or "명모집" in l:
            summary = l
            break
    d["summary"] = summary

    dates = dict(re.findall(r"(게시|마감|최종 확인)\s*(\d{4}-\d{2}-\d{2})", " ".join(lines)))
    d["posted"] = dates.get("게시", "")
    d["deadline"] = dates.get("마감", "")
    d["checked"] = dates.get("최종 확인", "")

    d["mission"] = " ".join(_after(lines, "촬영 일정", 2, {"촬영 지역", "출연료"}))[:400]
    d["reward"] = " ".join(_after(lines, "출연료", 2, {"확인 출처", "결과 발표"}))[:300]
    d["target"] = " ".join(_after(lines, "지원 대상", 3, {"초상권과 안전 조건", "사용 매체"}))[:300]
    d["result_at"] = " ".join(_after(lines, "결과 발표", 2, {"지원 대상", "초상권과 안전 조건"}))[:60]

    # 준비 자료 번호 목록
    prep = []
    if "준비 자료" in lines:
        i = lines.index("준비 자료")
        for l in lines[i + 1 :]:
            if l in ("보호자 체크", "지원 전에 같이 보면 좋아요", "안전 체크") or l.startswith("©"):
                break
            if re.fullmatch(r"\d{1,2}", l):
                prep.append("")
            elif prep:
                prep[-1] = (prep[-1] + " " + l).strip()[:200]
            elif len(prep) == 0 and l:
                prep.append(l[:200])
    d["prep"] = [p for p in prep if p][:8]

    ig = re.search(r'href="(https://www\.instagram\.com/[^"]+)"', page_html)
    d["instagram"] = ig.group(1) if ig else ""

    m = re.search(r'<img[^>]+class="casting-image[^"]*"[^>]+src="(/_next/image\?url=[^"]+)"', page_html)
    if not m:
        for cand in re.finditer(r'src="(/_next/image\?url=[^"]+)"', page_html):
            if 'avatar' not in cand.group(1):
                m = cand
                break
    d["img"] = BASE + htmlmod.unescape(m.group(1)) if m else ""
    return d


TAG_RULES = [
    ("릴스", ("릴스",)),
    ("피드", ("피드",)),
    ("블로그", ("블로그",)),
    ("유튜브", ("유튜브",)),
    ("공개계정", ("공개 계정", "공개계정", "비공개 계정은 지원이 불가", "비공개계정은 지원불가")),
    ("예비맘", ("예비맘", "출산 전", "출산전", "임신")),
    ("팔로워", ("팔로워",)),
    ("방문형", ("방문", "매장", "촬영")),
]


def tags(d):
    blob = " ".join(str(d.get(k, "")) for k in ("summary", "mission", "target", "reward", "prep"))
    out = []
    for name, keys in TAG_RULES:
        if any(k in blob for k in keys):
            out.append(name)
    months = re.findall(r"(\d{1,2})\s*[~\-]\s*(\d{1,2})\s*개월", blob)
    if months:
        a, b = months[0]
        out.append(f"{int(a)}~{int(b)}개월")
    else:
        m = re.search(r"만?\s*(\d{1,2})\s*개월", blob)
        if m:
            out.append(f"{int(m.group(1))}개월")
    return out[:6]
