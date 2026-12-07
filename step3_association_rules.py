"""
Step 3: 리스크 카테고리 추출 + 연관규칙 분석
- 키워드 기반으로 문서별 리스크 카테고리 집합(트랜잭션) 생성
- 카테고리 쌍(2-항목)의 지지도·신뢰도·리프트 계산
석유 공급망 12개 기업 특화 버전
- 석유 특화 리스크 카테고리 8개
- Upstream/Midstream/Downstream Tier별 분석
"""

import json
import os
import re
import numpy as np
from collections import defaultdict, Counter
from itertools import combinations
from datetime import datetime

OUTPUT_DIR = "./data/analysis"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── 석유 공급망 특화 리스크 카테고리 ─────────────────
RISK_CATEGORIES = {
    "Geopolitical": [
        "geopolit", "sanction", "war", "conflict", "embargo",
        "trade restriction", "ban", "strait of hormuz",
        "suez canal", "middle east", "russia", "iran", "opec",
    ],
    "Oil_Price_Risk": [
        "WTI", "crude oil price", "oil price", "price volatility",
        "price fluctuation", "barrel", "oil market", "brent",
        "oil demand", "oil supply", "price risk", "commodity price",
    ],
    "Supply_Disruption": [
        "supply disruption", "oil spill", "rig shutdown", "well blowout",
        "upstream disruption", "force majeure", "production halt",
        "field shutdown", "hurricane", "natural disaster",
        "refinery outage", "unplanned downtime",
    ],
    "Logistics_Risk": [
        "shipping", "tanker", "pipeline", "port", "freight",
        "transportation", "logistics", "delay", "congestion",
        "capacity constraint", "infrastructure", "throughput",
    ],
    "Regulatory_Risk": [
        "regulatory", "environmental", "carbon", "emission",
        "climate change", "esg", "compliance", "carbon tax",
        "clean energy", "renewable", "transition risk",
        "stranded asset", "net zero",
    ],
    "Demand_Shock": [
        "demand", "volatility", "uncertain", "forecast",
        "inventory", "excess", "overstock", "recession",
        "economic slowdown", "ev adoption", "energy transition",
        "fuel efficiency", "demand weakness",
    ],
    "Refinery_Risk": [
        "refinery", "refining", "crack spread", "refining margin",
        "feedstock", "petrochemical", "downstream processing",
        "distillation", "crude throughput", "refinery capacity",
    ],
    "Pipeline_Risk": [
        "pipeline", "midstream", "kinder morgan", "enterprise",
        "pipeline capacity", "natural gas pipeline", "lng",
        "gas transmission", "storage", "gathering system",
    ],
}

def extract_risk_categories(text):
    text_lower = text.lower()
    found = []
    for category, keywords in RISK_CATEGORIES.items():
        count = sum(1 for kw in keywords if kw.lower() in text_lower)
        if count > 0:
            found.append((category, count))
    return found

def get_risk_sentences(text, max_sentences=50):
    sentences = re.split(r'(?<=[.!?])\s+', text)
    all_kw = [kw for kws in RISK_CATEGORIES.values() for kw in kws]
    risk_sents = []
    for sent in sentences:
        sent_lower = sent.lower()
        if any(kw.lower() in sent_lower for kw in all_kw) and len(sent) > 30:
            risk_sents.append(sent)
    return risk_sents[:max_sentences]

# ── 데이터 로드 ────────────────────────────────────────
print("[1] 리스크 카테고리 추출 중...")
with open("./data/sec/mda_texts.json", "r", encoding="utf-8") as f:
    mda_data = json.load(f)

with open("./data/news/logistics_news.json", "r", encoding="utf-8") as f:
    news_data = json.load(f)

# ── 기업별 트랜잭션 생성 ───────────────────────────────
company_transactions = {}
company_risk_details = {}

for item in mda_data:
    company = item["company"]
    tier    = item.get("tier", "")
    text    = item["mda_text"]
    cats    = extract_risk_categories(text)
    sents   = get_risk_sentences(text)

    active_cats = [c for c, cnt in cats if cnt >= 1]
    company_transactions[company] = active_cats
    company_risk_details[company] = {
        "tier":           tier,
        "ticker":         item.get("ticker", ""),
        "categories":     dict(cats),
        "risk_sentences": sents[:10],
        "top_risks":      sorted(cats, key=lambda x: x[1], reverse=True)[:3],
    }
    print(f"  [{tier}] {company}: {active_cats}")

# ── 뉴스 트랜잭션 생성 ────────────────────────────────
news_transactions = []
for item in news_data:
    text = item["title"] + " " + item.get("summary", "")
    cats = extract_risk_categories(text)
    active = [c for c, cnt in cats if cnt >= 1]
    if active:
        news_transactions.append(active)

print(f"\n  뉴스 트랜잭션: {len(news_transactions)}개")

# ── 연관규칙 분석 ──────────────────────────────────────
print("\n[2] 연관규칙 분석 중...")

all_transactions = list(company_transactions.values()) + news_transactions
total = len(all_transactions)

item_support = Counter()
pair_support = Counter()

for trans in all_transactions:
    unique_cats = list(set(trans))
    for cat in unique_cats:
        item_support[cat] += 1
    for pair in combinations(sorted(unique_cats), 2):
        pair_support[pair] += 1

MIN_SUPPORT    = 0.08
MIN_CONFIDENCE = 0.25
MIN_LIFT       = 1.0

rules = []
for (A, B), ab_count in pair_support.items():
    support = ab_count / total
    if support < MIN_SUPPORT:
        continue

    conf_ab = ab_count / item_support[A] if item_support[A] > 0 else 0
    lift_ab = conf_ab / (item_support[B] / total) if item_support[B] > 0 else 0
    if conf_ab >= MIN_CONFIDENCE and lift_ab >= MIN_LIFT:
        rules.append({
            "antecedent": A, "consequent": B,
            "support":    round(support, 4),
            "confidence": round(conf_ab, 4),
            "lift":       round(lift_ab, 4),
        })

    conf_ba = ab_count / item_support[B] if item_support[B] > 0 else 0
    lift_ba = conf_ba / (item_support[A] / total) if item_support[A] > 0 else 0
    if conf_ba >= MIN_CONFIDENCE and lift_ba >= MIN_LIFT:
        rules.append({
            "antecedent": B, "consequent": A,
            "support":    round(support, 4),
            "confidence": round(conf_ba, 4),
            "lift":       round(lift_ba, 4),
        })

rules = sorted(rules, key=lambda x: x["lift"], reverse=True)
print(f"  연관규칙 {len(rules)}개 발견")

# ── Tier별 리스크 집계 ────────────────────────────────
print("\n[3] Tier별 리스크 패턴 분석...")
tier_risk_profile = {}
for tier in ["Upstream", "Midstream", "Downstream"]:
    tier_companies = [c for c, d in company_risk_details.items()
                      if d["tier"] == tier]
    tier_cats = Counter()
    for company in tier_companies:
        for cat, cnt in company_risk_details[company]["categories"].items():
            tier_cats[cat] += cnt
    tier_risk_profile[tier] = dict(tier_cats.most_common(5))
    print(f"  [{tier}] {dict(tier_cats.most_common(3))}")

# ── 네트워크 노드/엣지 ────────────────────────────────
nodes = []
for cat, count in item_support.most_common():
    nodes.append({
        "id":      cat,
        "label":   cat.replace("_", " "),
        "weight":  count,
        "support": round(count / total, 4),
    })

edges = []
for rule in rules[:25]:
    edges.append({
        "source":     rule["antecedent"],
        "target":     rule["consequent"],
        "confidence": rule["confidence"],
        "lift":       rule["lift"],
        "support":    rule["support"],
    })

# ── 저장 ───────────────────────────────────────────────
output = {
    "generated_at":         datetime.now().isoformat(),
    "total_transactions":   total,
    "company_risk_details": company_risk_details,
    "item_support": {
        k: {"count": v, "support": round(v/total, 4)}
        for k, v in item_support.most_common()
    },
    "association_rules":    rules[:30],
    "tier_risk_profile":    tier_risk_profile,
    "network": {
        "nodes": nodes,
        "edges": edges,
    },
}

out_path = os.path.join(OUTPUT_DIR, "association_rules.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

# ── 결과 출력 ──────────────────────────────────────────
print(f"\n{'='*65}")
print(f"저장: {out_path}")

print(f"\n[리스크 카테고리 빈도 순위]")
for cat, data in list(output["item_support"].items())[:8]:
    bar = "█" * int(data["support"] * 30)
    print(f"  {cat:<22} {data['support']:.3f} {bar}")

print(f"\n[상위 연관규칙 Top 10]")
print(f"  {'규칙':<50} {'신뢰도':>6} {'리프트':>6}")
print(f"  {'-'*65}")
for rule in rules[:10]:
    arrow = f"{rule['antecedent']} → {rule['consequent']}"
    print(f"  {arrow:<50} {rule['confidence']:>6.3f} {rule['lift']:>6.3f}")

print(f"\n[Tier별 Top 리스크]")
for tier, profile in tier_risk_profile.items():
    top = list(profile.items())[:3]
    top_str = ", ".join(f"{c}({n})" for c, n in top)
    print(f"  {tier:<12} {top_str}")

print(f"\n[기업별 Top 리스크]")
for company, detail in company_risk_details.items():
    tops    = detail["top_risks"]
    top_str = ", ".join(f"{c}({n})" for c, n in tops)
    print(f"  [{detail['tier']}] {company:<15} {top_str}")