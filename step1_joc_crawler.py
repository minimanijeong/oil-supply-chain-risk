"""
Step 1-B: 석유 공급망 뉴스 수집
- OilPrice.com RSS
- EIA (미국 에너지정보청) RSS
- Rigzone RSS
- FreightWaves RSS
- DC Velocity RSS
BeautifulSoup 파싱
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import os
from datetime import datetime

OUTPUT_DIR = "./data/news"
os.makedirs(OUTPUT_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}

# 석유 공급망 특화 키워드
SCM_KEYWORDS = [
    # 원유/가격
    "crude oil", "petroleum", "WTI", "oil price", "barrel",
    "OPEC", "OPEC+", "oil market",
    # 석유 밸류체인
    "refinery", "refining", "pipeline", "upstream", "downstream",
    "midstream", "natural gas", "LNG", "petrochemical",
    # 연료
    "fuel", "jet fuel", "diesel", "gasoline", "kerosene",
    "energy cost", "fuel surcharge",
    # 기업명
    "ExxonMobil", "Chevron", "Halliburton", "Occidental",
    "Valero", "Enterprise", "Delta Air", "FedEx", "UPS",
    "Dow", "Caterpillar", "General Motors",
    # 지정학/리스크
    "geopolit", "sanction", "embargo", "strait of hormuz",
    "suez canal", "oil spill", "rig", "tanker",
    # 시장
    "oil supply", "oil demand", "energy market", "oil inventory",
    "strategic petroleum reserve", "SPR", "energy",
]

RSS_SOURCES = [
    {
        "name": "OilPrice.com",
        "url":  "https://oilprice.com/rss/main",
    },
    {
        "name": "EIA News",
        "url":  "https://www.eia.gov/rss/news.xml",
    },
    {
        "name": "Rigzone",
        "url":  "https://www.rigzone.com/news/rss/rigzone_latest.aspx",
    },
    {
        "name": "FreightWaves",
        "url":  "https://www.freightwaves.com/news/feed",
    },
    {
        "name": "DC Velocity",
        "url":  "https://www.dcvelocity.com/rss/news",
    },
    {
        "name": "Supply Chain Dive",
        "url":  "https://www.supplychaindive.com/feeds/news/",
    },
]


def parse_rss(source_name, url, max_items=40):
    results = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code != 200:
            print(f"  [{source_name}] HTTP {resp.status_code}")
            return []

        soup = BeautifulSoup(resp.content, "xml")
        items = soup.find_all("item")
        if not items:
            items = soup.find_all("entry")

        for item in items[:max_items]:
            title_tag = item.find("title")
            title = title_tag.get_text(strip=True) if title_tag else ""

            desc_tag = (item.find("description") or
                       item.find("summary") or
                       item.find("content"))
            desc = desc_tag.get_text(strip=True) if desc_tag else ""
            desc = BeautifulSoup(desc, "html.parser").get_text(strip=True)

            link_tag = item.find("link")
            if link_tag:
                link = link_tag.get("href") or link_tag.get_text(strip=True)
            else:
                link = ""

            date_tag = (item.find("pubDate") or
                       item.find("published") or
                       item.find("updated"))
            date = date_tag.get_text(strip=True) if date_tag else ""

            combined = (title + " " + desc).lower()
            is_relevant = any(kw.lower() in combined for kw in SCM_KEYWORDS)

            if title and len(title) > 5 and is_relevant:
                results.append({
                    "source":     source_name,
                    "title":      title,
                    "summary":    desc[:600],
                    "url":        link,
                    "date":       date,
                    "scraped_at": datetime.now().isoformat(),
                })

        print(f"  [{source_name}] 전체 {len(items)}개 중 석유 관련 {len(results)}개")

    except Exception as e:
        print(f"  [{source_name}] 오류: {e}")

    return results


if __name__ == "__main__":
    print("=" * 60)
    print("  석유 공급망 뉴스 수집 시작")
    print("=" * 60)

    all_news = []

    for source in RSS_SOURCES:
        print(f"\n수집 중: {source['name']}")
        news = parse_rss(source["name"], source["url"], max_items=40)
        all_news.extend(news)
        time.sleep(1.5)

    # 중복 제거
    seen = set()
    unique = []
    for item in all_news:
        key = item["title"][:50]
        if key not in seen and item["title"]:
            seen.add(key)
            unique.append(item)

    # 저장
    out_path = os.path.join(OUTPUT_DIR, "logistics_news.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(unique, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"수집 완료: {len(unique)}개 기사")
    print(f"저장: {out_path}")

    from collections import Counter
    counts = Counter(item["source"] for item in unique)
    for src, cnt in counts.most_common():
        print(f"  {src}: {cnt}개")

    print(f"\n[샘플 5개]")
    for item in unique[:5]:
        print(f"  [{item['source']}] {item['title'][:70]}")