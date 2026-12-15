#!/usr/bin/env python3
"""
로고스 데일리 / 이성결의 공간 평생 월별 분할 아카이브 자동 수집·번역 스크립트
(35개 글로벌·한국·중국·정치신학·세계교회 매체)
- 기사 발행월별로 data/YYYY-MM.json 파일에 영구 누적 저장하며, 과거 달 파일은 절대 삭제하지 않습니다.
- data/manifest.json을 자동 갱신해 웹사이트가 항상 '최신 달'만 먼저 빠르게 불러오도록 유지합니다.
- content:encoded 본문 요약까지 추출하며, 번역 실패 시 재시도 및 기존 미번역("원문 수집") 기사 자동 보완을 수행합니다.
- 외부 패키지 설치 없이 Python 3 표준 라이브러리만으로 GitHub Actions에서 바로 실행됩니다.
"""

import datetime
import email.utils
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MANIFEST_PATH = DATA_DIR / "manifest.json"
MAX_PER_FEED = 8
REQUEST_TIMEOUT = 15
MAX_REPAIR_PER_RUN = 40

# 35개 글로벌 신학 · 성서학 · 세계교회 · 정치신학 · 중국 교회 · 한국 교회 RSS 매체
FEEDS = [
    # [1] 조직신학 · 현대신학 · 개혁신학 (8)
    {"name": "First Things", "url": "https://www.firstthings.com/rss", "category": "조직신학", "track": "신학", "region": "글로벌", "lang": "en"},
    {"name": "The Gospel Coalition", "url": "https://www.thegospelcoalition.org/feed/", "category": "조직신학", "track": "신학", "region": "글로벌", "lang": "en"},
    {"name": "Mere Orthodoxy", "url": "https://mereorthodoxy.com/feed/", "category": "조직신학", "track": "신학", "region": "글로벌", "lang": "en"},
    {"name": "Desiring God", "url": "https://www.desiringgod.org/feed", "category": "조직신학", "track": "신학", "region": "글로벌", "lang": "en"},
    {"name": "Ligonier Ministries", "url": "https://www.ligonier.org/learn/articles/rss", "category": "조직신학", "track": "신학", "region": "글로벌", "lang": "en"},
    {"name": "9Marks", "url": "https://www.9marks.org/feed/", "category": "목회·선교", "track": "신학", "region": "글로벌", "lang": "en"},
    {"name": "Theology Matters", "url": "https://theologymatters.com/feed/", "category": "조직신학", "track": "신학", "region": "글로벌", "lang": "en"},
    {"name": "Mockingbird", "url": "https://mbird.com/feed/", "category": "조직신학", "track": "신학", "region": "글로벌", "lang": "en"},

    # [2] 성서학 · 성서신학 · 성서고고학 (6)
    {"name": "Themelios", "url": "https://www.thegospelcoalition.org/themelios/feed/", "category": "성서신학", "track": "성서학", "region": "글로벌", "lang": "en"},
    {"name": "BibleProject Blog", "url": "https://bibleproject.com/blog/rss/", "category": "성서신학", "track": "성서학", "region": "글로벌", "lang": "en"},
    {"name": "Biblical Archaeology Society", "url": "https://www.biblicalarchaeology.org/feed/", "category": "성서신학", "track": "성서학", "region": "글로벌", "lang": "en"},
    {"name": "Working Preacher", "url": "https://www.workingpreacher.org/feed", "category": "성서신학", "track": "성서학", "region": "글로벌", "lang": "en"},
    {"name": "Bible Gateway Blog", "url": "https://www.biblegateway.com/blog/feed/", "category": "성서신학", "track": "성서학", "region": "글로벌", "lang": "en"},
    {"name": "Ancient Jew Review", "url": "https://www.ancientjewreview.com/read?format=rss", "category": "성서신학", "track": "성서학", "region": "글로벌", "lang": "en"},

    # [3] 세계교회 뉴스 (WCC · WEA · 성공회 · 바티칸 · 박해받는 교회 등 10)
    {"name": "World Council of Churches", "url": "https://www.oikoumene.org/news/feed", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "Christianity Today", "url": "https://www.christianitytoday.com/feed/", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "Christian Daily International", "url": "https://www.christiandaily.com/rss", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "Religion News Service", "url": "https://religionnews.com/feed/", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "Vatican News", "url": "https://www.vaticannews.va/en.rss.xml", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "Anglican Communion News", "url": "https://www.anglicannews.org/rss.aspx", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "International Christian Concern", "url": "https://persecution.org/feed/", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "National Catholic Reporter", "url": "https://www.ncronline.org/rss.xml", "category": "교회론·가톨릭", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "America Magazine", "url": "https://www.americamagazine.org/rss.xml", "category": "교회론·가톨릭", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},
    {"name": "The Christian Century", "url": "https://www.christiancentury.org/rss.xml", "category": "세계교회 뉴스", "track": "신학", "region": "글로벌", "lang": "en", "worldChurch": True},

    # [4] 정치신학 · 공공신학 (4)
    {"name": "Political Theology Network", "url": "https://politicaltheology.com/feed/", "category": "정치신학", "track": "신학", "region": "글로벌", "lang": "en", "politicalTheology": True},
    {"name": "The Revealer (NYU)", "url": "https://therevealer.org/feed/", "category": "정치신학", "track": "신학", "region": "글로벌", "lang": "en", "politicalTheology": True},
    {"name": "Comment Magazine", "url": "https://comment.org/feed/", "category": "정치신학", "track": "신학", "region": "글로벌", "lang": "en", "politicalTheology": True},
    {"name": "Plough Quarterly", "url": "https://www.plough.com/en/rss", "category": "정치신학", "track": "신학", "region": "글로벌", "lang": "en", "politicalTheology": True},

    # [5] 중국 교회 · 화인신학 (4)
    {"name": "ChinaSource", "url": "https://www.chinasource.org/feed/", "category": "중국 교회 소식", "track": "신학", "region": "중국", "lang": "en", "chinaChurch": True, "worldChurch": True},
    {"name": "China Partnership", "url": "https://www.chinapartnership.org/blog?format=rss", "category": "중국 교회 소식", "track": "신학", "region": "중국", "lang": "en", "chinaChurch": True, "worldChurch": True},
    {"name": "Bitter Winter", "url": "https://bitterwinter.org/feed/", "category": "중국 교회 소식", "track": "신학", "region": "중국", "lang": "en", "chinaChurch": True, "politicalTheology": True, "worldChurch": True},
    {"name": "UCA News (Asia/China)", "url": "https://www.ucanews.com/rss", "category": "세계교회 뉴스", "track": "신학", "region": "중국", "lang": "en", "chinaChurch": True, "worldChurch": True},

    # [6] 한국 신학 · 한국교회 (3)
    {"name": "기독일보", "url": "https://www.christiandaily.co.kr/rss/allArticle.xml", "category": "공공신학·윤리", "track": "신학", "region": "한국", "lang": "ko"},
    {"name": "크리스천투데이", "url": "https://www.christiantoday.co.kr/rss/allArticle.xml", "category": "공공신학·윤리", "track": "신학", "region": "한국", "lang": "ko"},
    {"name": "뉴스앤조이", "url": "https://www.newsnjoy.or.kr/rss/allArticle.xml", "category": "공공신학·윤리", "track": "신학", "region": "한국", "lang": "ko"},
]

BIBLICAL_KEYWORDS = (
    "bible", "biblical", "scripture", "old testament", "new testament",
    "gospel", "paul", "pauline", "psalm", "isaiah", "genesis", "exodus",
    "exegesis", "hermeneutic", "성경", "성서", "구약", "신약", "복음서", "바울", "주석"
)
POLITICAL_KEYWORDS = (
    "political", "politics", "democracy", "nationalism", "state", "empire",
    "justice", "public theology", "election", "정치", "민주주의", "공공신학", "민족주의"
)
CHINA_KEYWORDS = (
    "china", "chinese", "beijing", "sinicization", "house church", "wenzhou", "중국", "화인"
)


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def parse_date(raw: str) -> str:
    if not raw:
        return datetime.datetime.utcnow().strftime("%Y-%m-%d")
    try:
        dt = email.utils.parsedate_to_datetime(raw)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    m = re.search(r"(\d{4}-\d{2}-\d{2})", raw)
    if m:
        return m.group(1)
    return datetime.datetime.utcnow().strftime("%Y-%m-%d")


def fetch_url(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "LogosDailyBot/2.1 (+https://github.com)",
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        return resp.read()


def parse_feed_items(xml_bytes: bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    content_ns = "{http://purl.org/rss/1.0/modules/content/}encoded"
    dc_date = "{http://purl.org/dc/elements/1.1/}date"
    dc_creator = "{http://purl.org/dc/elements/1.1/}creator"

    for item in root.findall(".//item"):
        title = strip_html(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        desc_raw = strip_html(item.findtext("description") or "")
        content_raw = strip_html(item.findtext(content_ns) or "")
        # description이 비어있거나 지나치게 짧으면 content:encoded에서 본문 요약을 보충
        desc = desc_raw if len(desc_raw) >= 80 else (content_raw or desc_raw)
        pub = item.findtext("pubDate") or item.findtext(dc_date) or ""
        author = strip_html(item.findtext(dc_creator) or item.findtext("author") or "")
        if title and link:
            items.append({"title": title, "link": link, "desc": desc[:800], "date": parse_date(pub), "author": author})

    if not items:
        ns = {"a": "http://www.w3.org/2005/Atom"}
        for entry in root.findall(".//a:entry", ns):
            title = strip_html(entry.findtext("a:title", default="", namespaces=ns))
            link_el = entry.find("a:link", ns)
            link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
            summary_raw = strip_html(entry.findtext("a:summary", default="", namespaces=ns))
            content_raw = strip_html(entry.findtext("a:content", default="", namespaces=ns))
            desc = summary_raw if len(summary_raw) >= 80 else (content_raw or summary_raw)
            pub = entry.findtext("a:updated", default="", namespaces=ns) or entry.findtext("a:published", default="", namespaces=ns)
            author = strip_html(entry.findtext("a:author/a:name", default="", namespaces=ns))
            if title and link:
                items.append({"title": title, "link": link, "desc": desc[:800], "date": parse_date(pub), "author": author})
    return items


def translate_with_gemini(title_en: str, desc_en: str, api_key: str):
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={urllib.parse.quote(api_key)}"
    prompt = (
        "다음 영문 신학/성서학/세계교회 기사 제목과 요약을 자연스럽고 학술적인 한국어로 번역하세요. "
        "반드시 JSON 객체로만 답하세요: {\"titleKo\": \"...\", \"summaryKo\": \"...\"}\n\n"
        f"Title: {title_en}\nSummary: {desc_en}"
    )
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(endpoint, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
    m = re.search(r"\{.*\}", raw_text, re.S)
    if m:
        parsed = json.loads(m.group(0))
        return parsed.get("titleKo", title_en), parsed.get("summaryKo", desc_en)
    return title_en, desc_en


def translate_free_google(text: str) -> str:
    clean = (text or "").strip()[:750]
    if not clean:
        return ""
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=ko&dt=t&q=" + urllib.parse.quote(clean)
    backoff = [1.5, 3.0, 5.0]
    for attempt in range(len(backoff) + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            translated = "".join(seg[0] for seg in data[0] if seg and seg[0]).strip()
            if translated:
                return translated
        except Exception:
            if attempt < len(backoff):
                time.sleep(backoff[attempt])
            else:
                raise
    return ""


def translate_en_to_ko(title_en: str, desc_en: str):
    source_desc = (desc_en or "").strip() or title_en
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        try:
            t_ko, d_ko = translate_with_gemini(title_en, source_desc, api_key)
            if t_ko and d_ko:
                return t_ko, d_ko, "AI 신학 전문 번역"
        except Exception:
            pass
    try:
        t_ko = translate_free_google(title_en)
        time.sleep(0.4)
        d_ko = translate_free_google(source_desc)
        if t_ko or d_ko:
            return t_ko or title_en, d_ko or t_ko or source_desc, "매일 자동 번역"
    except Exception:
        pass
    return title_en, source_desc, "원문 수집"


def classify_article(feed: dict, title: str, desc: str):
    blob = f"{title} {desc}".lower()
    track = feed.get("track", "신학")
    if any(k in blob for k in BIBLICAL_KEYWORDS):
        track = "성서학"
    political = bool(feed.get("politicalTheology")) or any(k in blob for k in POLITICAL_KEYWORDS)
    china = bool(feed.get("chinaChurch")) or any(k in blob for k in CHINA_KEYWORDS)
    world = bool(feed.get("worldChurch")) or china
    region = feed.get("region", "글로벌")
    if china and region == "글로벌":
        region = "중국"
    category = feed.get("category", "조직신학")
    if track == "성서학" and category not in ("정치신학", "중국 교회 소식", "세계교회 뉴스"):
        category = "성서신학"
    elif political and category == "공공신학·윤리":
        category = "정치신학"
    return track, region, category, political, china, world


def load_all_shards():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    shards = {}
    for p in sorted(DATA_DIR.glob("????-??.json")):
        try:
            shards[p.stem] = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            shards[p.stem] = []
    return shards


def has_korean(text: str) -> bool:
    return bool(re.search(r"[가-힣]", text or ""))


def repair_untranslated_articles(shards: dict, touched_months: set) -> int:
    repaired = 0
    for ym in sorted(shards.keys(), reverse=True):
        for entry in shards[ym]:
            if repaired >= MAX_REPAIR_PER_RUN:
                return repaired
            needs_repair = (
                entry.get("translationType") == "원문 수집"
                or (entry.get("titleEn") and not has_korean(entry.get("summaryKo", "")))
            )
            if not needs_repair:
                continue
            title_en = entry.get("titleEn") or entry.get("titleKo") or ""
            desc_en = entry.get("originalExcerpt") or entry.get("summaryKo") or title_en
            title_ko, summary_ko, trans_type = translate_en_to_ko(title_en, desc_en)
            if trans_type != "원문 수집" and has_korean(summary_ko):
                entry["titleKo"] = title_ko
                entry["summaryKo"] = summary_ko
                entry["bodyKo"] = [
                    summary_ko,
                    "이 아티클은 매일 자동 실행되는 월별 영구 아카이브에 보관되었으며, 하단 '원문 매체에서 보기' 링크에서 전체 원문을 확인하실 수 있습니다.",
                ]
                entry["translationType"] = trans_type
                touched_months.add(ym)
                repaired += 1
                time.sleep(0.8)
    return repaired


def main():
    shards = load_all_shards()
    seen_urls = set()
    seen_titles = set()
    for items in shards.values():
        for a in items:
            if a.get("url"):
                seen_urls.add(a["url"].strip().lower())
            if a.get("titleEn"):
                seen_titles.add(a["titleEn"].strip().lower())
            if a.get("titleKo"):
                seen_titles.add(a["titleKo"].strip().lower())

    total_added = 0
    touched_months = set()

    for feed in FEEDS:
        print(f"[FETCH] {feed['name']}")
        try:
            items = parse_feed_items(fetch_url(feed["url"]))
        except Exception as exc:
            print(f"  [SKIP] {feed['name']}: {exc}")
            continue

        added_here = 0
        for item in items:
            if added_here >= MAX_PER_FEED:
                break
            url_key = item["link"].lower()
            title_key = item["title"].lower()
            if url_key in seen_urls or title_key in seen_titles:
                continue

            track, region, category, political, china, world = classify_article(feed, item["title"], item["desc"])
            if feed.get("lang") == "ko":
                title_ko = item["title"]
                summary_ko = item["desc"] or item["title"]
                trans_type = "한국 원문 자동 수집"
            else:
                title_ko, summary_ko, trans_type = translate_en_to_ko(item["title"], item["desc"])
                time.sleep(0.8)

            ym = item["date"][:7] if re.match(r"^\d{4}-\d{2}", item["date"]) else datetime.datetime.utcnow().strftime("%Y-%m")
            entry = {
                "id": f"auto-{item['date']}-{abs(hash(url_key)) % 1000000}",
                "titleKo": title_ko,
                "titleEn": item["title"],
                "category": category,
                "track": track,
                "region": region,
                "chinaChurch": china,
                "politicalTheology": political,
                "worldChurch": world,
                "source": feed["name"],
                "author": item["author"] or feed["name"],
                "date": item["date"],
                "readTime": "4분",
                "hot": added_here == 0,
                "hotScore": 90 if added_here == 0 else 80,
                "isLive": True,
                "translationType": trans_type,
                "url": item["link"],
                "summaryKo": summary_ko,
                "bodyKo": [
                    summary_ko,
                    "이 아티클은 매일 자동 실행되는 월별 영구 아카이브에 보관되었으며, 하단 '원문 매체에서 보기' 링크에서 전체 원문을 확인하실 수 있습니다.",
                ],
                "originalExcerpt": item["desc"],
                "terms": [],
            }
            shards.setdefault(ym, []).insert(0, entry)
            touched_months.add(ym)
            seen_urls.add(url_key)
            seen_titles.add(title_key)
            seen_titles.add(title_ko.lower())
            added_here += 1
            total_added += 1

        print(f"  [OK] +{added_here}")

    repaired_count = repair_untranslated_articles(shards, touched_months)
    if repaired_count:
        print(f"[REPAIR] Re-translated {repaired_count} previously untranslated articles")

    # 변경된 월별 파일만 저장 (과거 월별 파일은 절대 삭제하지 않음)
    for ym in touched_months:
        shards[ym].sort(key=lambda a: a.get("date", ""), reverse=True)
        (DATA_DIR / f"{ym}.json").write_text(json.dumps(shards[ym], ensure_ascii=False, indent=2), encoding="utf-8")

    # manifest.json 재생성 (항상 최신 달이 0번 인덱스)
    month_entries = []
    total_count = 0
    for ym in sorted(shards.keys(), reverse=True):
        cnt = len(shards[ym])
        total_count += cnt
        month_entries.append({"month": ym, "file": f"data/{ym}.json", "count": cnt})

    manifest = {
        "updatedAt": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "totalCount": total_count,
        "months": month_entries,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Added {total_added} new articles, repaired {repaired_count}. Total lifetime archive: {total_count}")


if __name__ == "__main__":
    main()