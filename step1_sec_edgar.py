"""
Step 1-A: SEC EDGAR 10-K MD&A 텍스트 수집
- 석유 공급망 밸류체인 12개 기업 (Upstream / Midstream / Downstream)
- 티커로 CIK를 조회한 뒤 최신 10-K 본문에서 MD&A 섹션을 정규식으로 추출

실행 전: SEC 정책상 User-Agent에 연락처가 필요합니다.
  Windows:  set SEC_USER_AGENT=Your Name your@email.com
  macOS/Linux: export SEC_USER_AGENT="Your Name your@email.com"
"""

import requests
import json
import time
import os
import re

OUTPUT_DIR = "./data/sec"
os.makedirs(OUTPUT_DIR, exist_ok=True)

USER_AGENT = os.environ.get("SEC_USER_AGENT")
if not USER_AGENT:
    raise SystemExit("환경변수 SEC_USER_AGENT를 설정하세요 (예: 'Your Name your@email.com').")

HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Encoding": "gzip, deflate",
}

COMPANIES = {
    "ExxonMobil":  {"ticker": "xom", "tier": "Upstream"},
    "Chevron":     {"ticker": "cvx", "tier": "Upstream"},
    "Occidental":  {"ticker": "oxy", "tier": "Upstream"},
    "Halliburton": {"ticker": "hal", "tier": "Upstream"},
    "Valero":      {"ticker": "vlo", "tier": "Midstream"},
    "Enterprise":  {"ticker": "epd", "tier": "Midstream"},
    "Delta":       {"ticker": "dal", "tier": "Downstream"},
    "FedEx":       {"ticker": "fdx", "tier": "Downstream"},
    "UPS":         {"ticker": "ups", "tier": "Downstream"},
    "Dow":         {"ticker": "dow", "tier": "Downstream"},
    "Caterpillar": {"ticker": "cat", "tier": "Downstream"},
    "GM":          {"ticker": "gm",  "tier": "Downstream"},
}


def load_ticker_map():
    """SEC 공식 티커-CIK 매핑 (10자리 CIK 문자열 반환)"""
    resp = requests.get("https://www.sec.gov/files/company_tickers.json",
                        headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return {v["ticker"].lower(): str(v["cik_str"]).zfill(10) for v in resp.json().values()}


def get_latest_10k(cik):
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    filings = resp.json()["filings"]["recent"]
    for form, acc, date in zip(filings["form"], filings["accessionNumber"], filings["filingDate"]):
        if form == "10-K":
            return acc, date
    return None, None


def find_main_htm(cik_int, accession_nodash, ticker, company_name):
    # 디렉토리 파싱
    index_url = (f"https://www.sec.gov/Archives/edgar/data/"
                 f"{cik_int}/{accession_nodash}/")
    try:
        resp = requests.get(index_url, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            matches = re.findall(rf'{ticker}-\d{{8}}\.htm', resp.text, re.IGNORECASE)
            if matches:
                return matches[0]
            all_htm = re.findall(r'href="([^"]+\.htm)"', resp.text, re.IGNORECASE)
            candidates = [f for f in all_htm
                         if not re.match(r'^R\d+\.htm$', f)
                         and not f.startswith('http')
                         and '/' not in f]
            if candidates:
                return max(candidates, key=len)
    except Exception as e:
        print(f"    디렉토리 오류: {e}")

    # 직접 날짜 시도
    for date_str in []:  # 디렉토리 탐색 실패 시 대비용 (필요하면 날짜 추가)
        fname = f"{ticker}-{date_str}.htm"
        test_url = (f"https://www.sec.gov/Archives/edgar/data/"
                    f"{cik_int}/{accession_nodash}/{fname}")
        try:
            r = requests.head(test_url, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                print(f"    직접 탐색 성공: {fname}")
                return fname
        except:
            pass
        time.sleep(0.3)
    return None

def extract_mda(html):
    text = re.sub(r'<style[^>]*>[\s\S]*?</style>', ' ', html, flags=re.IGNORECASE)
    text = re.sub(r'<script[^>]*>[\s\S]*?</script>', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'&nbsp;|&#160;', ' ', text)
    text = re.sub(r'&amp;', '&', text)
    text = re.sub(r'&#\d+;', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()

    patterns = [
        r"(?i)ITEM\s*7[\.\s]*MANAGEMENT[\s\S]{0,100}DISCUSSION[\s\S]{0,100}ANALYSIS([\s\S]{1000,}?)ITEM\s*7A",
        r"(?i)ITEM\s*7[\.\s]*MANAGEMENT[\s\S]{0,100}DISCUSSION[\s\S]{0,100}ANALYSIS([\s\S]{1000,}?)ITEM\s*8",
        r"(?i)Management.s\s+Discussion\s+and\s+Analysis([\s\S]{1000,}?)(?:ITEM\s*8|Quantitative)",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.DOTALL)
        if m:
            mda = m.group(1).strip()
            if len(mda) > 500:
                return mda[:15000]

    oil_keywords = ["crude oil", "petroleum", "natural gas", "fuel", "energy",
                    "oil price", "supply chain", "geopolit", "tariff", "refin",
                    "pipeline", "upstream", "downstream", "midstream", "barrel"]
    paragraphs = text.split('. ')
    relevant = [p for p in paragraphs
                if any(kw in p.lower() for kw in oil_keywords) and len(p) > 40]
    if relevant:
        return ' '.join(relevant[:80])[:15000]
    return text[5000:20000]


if __name__ == "__main__":
    ticker_map = load_ticker_map()
    results = []

    for name, info in COMPANIES.items():
        cik = ticker_map.get(info["ticker"])
        if not cik:
            print(f"[{name}] CIK 조회 실패 — 스킵")
            continue
        print(f"\n[{name}] ({info['tier']}) CIK {cik} 수집 시작...")

        try:
            accession_dashed, date = get_latest_10k(cik)
        except Exception as e:
            print(f"  오류: {e}")
            continue
        if not accession_dashed:
            print("  10-K 없음")
            continue
        print(f"  10-K: {date} | {accession_dashed}")

        accession_nodash = accession_dashed.replace("-", "")
        time.sleep(0.8)
        fname = find_main_htm(int(cik), accession_nodash, info["ticker"], name)
        if not fname:
            print("  파일명 탐색 실패")
            continue

        doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_nodash}/{fname}"
        time.sleep(0.8)
        try:
            resp = requests.get(doc_url, headers=HEADERS, timeout=60)
            resp.raise_for_status()
            mda = extract_mda(resp.text)
            print(f"  MD&A: {len(mda):,}자")
            results.append({
                "company": name, "cik": cik, "tier": info["tier"], "ticker": info["ticker"],
                "date": date, "accession": accession_dashed, "filename": fname,
                "mda_text": mda, "source": "SEC EDGAR 10-K",
            })
        except Exception as e:
            print(f"  다운로드 오류: {e}")
        time.sleep(1.5)

    out_path = os.path.join(OUTPUT_DIR, "mda_texts.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n최종 수집: {len(results)}개 / {len(COMPANIES)}개 → {out_path}")
