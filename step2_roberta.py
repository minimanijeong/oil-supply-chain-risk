"""
Step 2: RoBERTa 기반 감성분석 → 기업별 공급망 리스크 스코어 산출
석유 공급망 12개 기업 특화 버전
"""

import json
import os
import re
import numpy as np
from datetime import datetime

OUTPUT_DIR = "./data/analysis"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── 모델 로드 ──────────────────────────────────────────
print("RoBERTa 모델 로딩 중...")
try:
    from transformers import pipeline
    sentiment_pipeline = pipeline(
        "sentiment-analysis",
        model="cardiffnlp/twitter-roberta-base-sentiment-latest",
        truncation=True,
        max_length=512,
    )
    print("모델 로드 완료!")
    USE_MODEL = True
except Exception as e:
    print(f"모델 로드 실패: {e}")
    print("규칙 기반 감성분석으로 대체합니다.")
    USE_MODEL = False

# ── 석유 공급망 특화 위험 키워드 ──────────────────────
RISK_KEYWORDS = {
    "high": [
        # 지정학
        "geopolitical", "sanction", "war", "conflict", "embargo",
        "tariff", "trade restriction", "ban", "force majeure",
        # 석유 특화 고위험
        "WTI", "OPEC+", "oil spill", "rig shutdown", "upstream disruption",
        "crude oil price", "oil price volatility", "opec", "supply disruption",
        "pipeline shutdown", "refinery outage", "well blowout",
        "upstream risk", "stranded asset", "carbon tax",
        # 물류
        "port closure", "shipping lane", "strait of hormuz",
        "suez canal", "panama canal",
    ],
    "medium": [
        "uncertainty", "volatile", "price fluctuation", "cost pressure",
        "supply shortage", "demand weakness", "inventory build",
        "feedstock cost", "natural gas price", "crude oil supply",
        "refining margin", "pipeline capacity", "throughput decline",
        "fuel surcharge", "energy cost", "carbon emission",
        "regulatory", "environmental", "climate change",
        "single source", "supplier concentration",
        # 석유 특화 중위험
        "breakeven price", "hedging", "crack spread",
        "jet fuel", "diesel price", "petrochemical",
    ],
    "low": [
        "hedge", "mitigate", "diversif", "alternative supply",
        "long-term contract", "stable", "recovery", "resilient",
        "strategic reserve", "inventory buffer", "multi-source",
        # 석유 특화 저위험
        "fixed price contract", "strategic petroleum reserve",
    ],
}

def rule_based_risk_score(text):
    text_lower = text.lower()
    high   = sum(1 for kw in RISK_KEYWORDS["high"]   if kw in text_lower)
    medium = sum(1 for kw in RISK_KEYWORDS["medium"] if kw in text_lower)
    low    = sum(1 for kw in RISK_KEYWORDS["low"]    if kw in text_lower)

    total        = high * 3 + medium * 1.5 + low * 0.5
    max_possible = (len(RISK_KEYWORDS["high"]) * 3
                    + len(RISK_KEYWORDS["medium"]) * 1.5
                    + len(RISK_KEYWORDS["low"]) * 0.5)
    score = min(total / max_possible, 1.0) if max_possible > 0 else 0.0
    score = 0.2 + score * 0.7
    return {
        "risk_score":    round(score, 4),
        "high_keywords": high,
        "med_keywords":  medium,
        "low_keywords":  low,
    }

def roberta_sentiment_score(text):
    sentences = re.split(r'(?<=[.!?])\s+', text)
    chunks, current = [], ""
    for sent in sentences:
        if len(current) + len(sent) < 1800:
            current += " " + sent
        else:
            if current: chunks.append(current.strip())
            current = sent
    if current: chunks.append(current.strip())
    chunks = [c for c in chunks if len(c) > 20][:15]

    neg_scores = []
    for chunk in chunks:
        try:
            results = sentiment_pipeline(chunk[:512])
            for r in results:
                label = r["label"].lower()
                score = r["score"]
                if "neg" in label or label == "negative":
                    neg_scores.append(score)
                elif "pos" in label or label == "positive":
                    neg_scores.append(1 - score)
                else:
                    neg_scores.append(0.4)
        except Exception:
            continue

    if neg_scores:
        avg_neg = np.mean(neg_scores)
        risk = 0.3 + avg_neg * 0.65
    else:
        risk = 0.5

    return {
        "risk_score":       round(risk, 4),
        "neg_avg":          round(float(np.mean(neg_scores)) if neg_scores else 0.5, 4),
        "chunks_analyzed":  len(neg_scores),
    }

def analyze_text(text, use_model):
    if use_model:
        return roberta_sentiment_score(text)
    else:
        return rule_based_risk_score(text)

# ── MD&A 분석 ──────────────────────────────────────────
print("\n[1] SEC MD&A 리스크 분석 (12개 기업)...")
with open("./data/sec/mda_texts.json", "r", encoding="utf-8") as f:
    mda_data = json.load(f)

company_scores = []
for item in mda_data:
    company = item["company"]
    tier    = item.get("tier", "")
    text    = item["mda_text"]
    print(f"  [{tier}] {company} ({len(text):,}자) 분석 중...")

    score_info = analyze_text(text, USE_MODEL)
    result = {
        "company":  company,
        "tier":     tier,
        "ticker":   item.get("ticker", ""),
        "date":     item["date"],
        "source":   "SEC 10-K MD&A",
        "text_len": len(text),
        **score_info,
    }
    company_scores.append(result)
    print(f"    → 리스크 스코어: {score_info['risk_score']:.4f}")

# ── 뉴스 분석 ──────────────────────────────────────────
print("\n[2] 뉴스 리스크 분석...")
with open("./data/news/logistics_news.json", "r", encoding="utf-8") as f:
    news_data = json.load(f)

news_scores = []
for item in news_data[:40]:
    text = item["title"] + " " + item.get("summary", "")
    if len(text) < 20:
        continue
    score_info = analyze_text(text, USE_MODEL)
    news_scores.append({
        "source":   item["source"],
        "title":    item["title"][:80],
        "date":     item.get("date", ""),
        **score_info,
    })
print(f"  뉴스 {len(news_scores)}개 분석 완료")

# ── 티어별 평균 ────────────────────────────────────────
tier_avg = {}
for tier in ["Upstream", "Midstream", "Downstream"]:
    tier_scores = [s["risk_score"] for s in company_scores if s["tier"] == tier]
    if tier_scores:
        tier_avg[tier] = round(np.mean(tier_scores), 4)

# ── 저장 ───────────────────────────────────────────────
output = {
    "generated_at":   datetime.now().isoformat(),
    "method":         "RoBERTa" if USE_MODEL else "Rule-based",
    "company_scores": company_scores,
    "news_scores":    news_scores,
    "tier_avg":       tier_avg,
    "summary": {
        "avg_risk":          round(np.mean([s["risk_score"] for s in company_scores]), 4),
        "max_risk_company":  max(company_scores, key=lambda x: x["risk_score"])["company"],
        "min_risk_company":  min(company_scores, key=lambda x: x["risk_score"])["company"],
        "news_avg_risk":     round(np.mean([s["risk_score"] for s in news_scores]), 4) if news_scores else 0,
    }
}

out_path = os.path.join(OUTPUT_DIR, "risk_scores.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

# ── 결과 출력 ──────────────────────────────────────────
print(f"\n{'='*65}")
print(f"분석 방법: {output['method']}")
print(f"저장: {out_path}")

print(f"\n[기업별 리스크 스코어 (Tier 순)]")
for tier in ["Upstream", "Midstream", "Downstream"]:
    tier_list = sorted(
        [s for s in company_scores if s["tier"] == tier],
        key=lambda x: x["risk_score"], reverse=True
    )
    print(f"\n  ── {tier} (평균: {tier_avg.get(tier, 0):.4f}) ──")
    for s in tier_list:
        bar = "█" * int(s["risk_score"] * 25)
        print(f"    {s['company']:<15} {s['risk_score']:.4f}  {bar}")

print(f"\n  전체 평균: {output['summary']['avg_risk']}")
print(f"  최고 위험: {output['summary']['max_risk_company']}")
print(f"  최저 위험: {output['summary']['min_risk_company']}")

print(f"\n[Tier별 평균 리스크]")
for tier, avg in tier_avg.items():
    bar = "█" * int(avg * 25)
    print(f"  {tier:<12} {avg:.4f}  {bar}")