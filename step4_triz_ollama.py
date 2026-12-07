"""
Step 4: TRIZ #24 매개체 원리 + ChatOllama 전략 리포트
석유 공급망 12개 기업 특화 버전
"""

import json
import os
import requests
from datetime import datetime

OUTPUT_DIR = "./data/analysis"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── 석유 공급망 특화 TRIZ #24 매개체 전략 ────────────
TRIZ_MEDIATORS = {
    "Geopolitical": {
        "contradiction": "중동/러시아 저비용 원유 조달 vs 지정학 리스크 직접 노출",
        "mediator_type": "중립국 에너지 허브 + 선물 계약",
        "alternatives": [
            "UAE·싱가포르 에너지 허브를 매개체로 중동 원유 간접 조달 (직접 노출 차단)",
            "WTI·Brent 선물 계약으로 가격 리스크 헤지하며 공급 안정성 확보",
            "미국 셰일오일(Permian Basin) 비중 확대로 중동 의존도 분산",
        ],
        "triz_principle": "TRIZ #24: 중립국 에너지 허브를 매개체로 지정학 직접 노출 없이 저비용 원유 조달 달성",
    },
    "Oil_Price_Risk": {
        "contradiction": "원유 가격 변동 대응 vs 헤지 비용 증가",
        "mediator_type": "파생상품 + 장기 고정가 계약",
        "alternatives": [
            "원유 선물·옵션 조합으로 가격 상한 보호하며 하락 이익 참여",
            "정유사와 장기 고정가 공급 계약으로 WTI 변동 차단",
            "SPR(전략비축유) 활용 협약으로 가격 급등 시 완충재 확보",
        ],
        "triz_principle": "TRIZ #24: 파생상품을 매개체로 원유 가격 변동과 헤지 비용 간 모순 해소",
    },
    "Supply_Disruption": {
        "contradiction": "단일 유전·공급원 집중 리스크 vs 다변화 투자 비용",
        "mediator_type": "컨소시엄 공동 비축 + 스왑 계약",
        "alternatives": [
            "업계 컨소시엄 공동 비축 설비로 개별 투자 없이 공급 안정성 확보",
            "타사와 원유 스왑 계약으로 지역 생산 차질 시 즉시 대체 조달",
            "복수 유전 포트폴리오 구성으로 단일 지역 재해 리스크 분산",
        ],
        "triz_principle": "TRIZ #24: 컨소시엄을 매개체로 단일 공급원 집중과 다변화 비용 간 모순 해소",
    },
    "Logistics_Risk": {
        "contradiction": "특정 항로·파이프라인 의존 vs 대체 루트 구축 비용",
        "mediator_type": "멀티모달 에너지 물류 플랫폼",
        "alternatives": [
            "해상·파이프라인·철도 복합 루트 사전 설계로 Hormuz 봉쇄 시 즉시 전환",
            "LNG 탱커 장기 용선 계약으로 파이프라인 중단 시 해상 대체 확보",
            "디지털 물류 플랫폼으로 실시간 루트 최적화 및 복수 운송사 관리",
        ],
        "triz_principle": "TRIZ #24: 멀티모달 플랫폼을 매개체로 단일 물류 의존과 구축 비용 간 모순 해소",
    },
    "Regulatory_Risk": {
        "contradiction": "탄소 규제 대응 비용 vs 기존 화석연료 자산 수익성",
        "mediator_type": "탄소 크레딧 + 에너지 전환 JV",
        "alternatives": [
            "탄소 크레딧 거래를 매개체로 기존 자산 운영하며 규제 비용 상쇄",
            "재생에너지 기업과 JV 설립으로 전환 비용 분담하며 규제 대응",
            "CCS(탄소포집저장) 기술 투자로 기존 생산 유지하며 탄소 중립 달성",
        ],
        "triz_principle": "TRIZ #24: 탄소 크레딧을 매개체로 규제 준수 비용과 기존 자산 수익성 간 모순 해소",
    },
    "Demand_Shock": {
        "contradiction": "석유 수요 변동 대응 vs 생산 설비 고정비 부담",
        "mediator_type": "AI 수요 예측 + 유연 생산 계약",
        "alternatives": [
            "AI 기반 원유 수요 예측으로 생산량 선제 조정, 재고 과잉 방지",
            "Take-or-Pay 계약 비중 조정으로 수요 감소 시 고정비 분산",
            "정제 포트폴리오 다변화(항공유·경유·석유화학)로 특정 수요 충격 분산",
        ],
        "triz_principle": "TRIZ #24: AI 예측 시스템을 매개체로 수요 변동과 고정 생산비 간 모순 해소",
    },
    "Refinery_Risk": {
        "contradiction": "정제 마진 보호 vs 원유 조달 비용 상승",
        "mediator_type": "크래킹 스프레드 헤지 + 피드스톡 다변화",
        "alternatives": [
            "Crack Spread 파생상품으로 정제 마진 하락 위험 선제 헤지",
            "경질유·중질유 혼합 비율 유연화로 원가 최적화",
            "석유화학 통합 정제소로 마진 변동성 분산",
        ],
        "triz_principle": "TRIZ #24: Crack Spread 헤지를 매개체로 정제 마진과 원유 비용 간 모순 해소",
    },
    "Pipeline_Risk": {
        "contradiction": "파이프라인 인프라 안정성 vs 유지보수·확장 비용",
        "mediator_type": "파이프라인 용량 임대 + 디지털 모니터링",
        "alternatives": [
            "제3자 파이프라인 용량 임대로 직접 투자 없이 수송 안정성 확보",
            "IoT 기반 실시간 파이프라인 모니터링으로 유지보수 비용 절감",
            "LNG 터미널 투자로 파이프라인 의존도 분산 및 유연성 확보",
        ],
        "triz_principle": "TRIZ #24: 용량 임대를 매개체로 파이프라인 안정성과 투자 비용 간 모순 해소",
    },
}

def apply_triz(company, top_risks, risk_score, tier):
    recommendations = []
    for risk_cat, count in top_risks:
        if risk_cat in TRIZ_MEDIATORS:
            triz = TRIZ_MEDIATORS[risk_cat]
            recommendations.append({
                "risk_category":  risk_cat,
                "risk_count":     count,
                "contradiction":  triz["contradiction"],
                "mediator_type":  triz["mediator_type"],
                "alternatives":   triz["alternatives"],
                "triz_principle": triz["triz_principle"],
            })
    return {
        "company":         company,
        "tier":            tier,
        "risk_score":      risk_score,
        "recommendations": recommendations,
    }

# ── Ollama 연동 ────────────────────────────────────────
OLLAMA_URL = "http://localhost:11434/api/generate"

def call_ollama(prompt, model="llama3"):
    try:
        resp = requests.post(
            OLLAMA_URL,
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=120,
        )
        if resp.status_code == 200:
            return resp.json().get("response", "").strip()
        return f"[Ollama 오류: {resp.status_code}]"
    except Exception as e:
        return f"[Ollama 연결 실패: {e}]"

def check_ollama():
    try:
        resp = requests.get("http://localhost:11434/api/tags", timeout=5)
        if resp.status_code == 200:
            models = [m["name"] for m in resp.json().get("models", [])]
            return True, models
    except:
        pass
    return False, []

def generate_prompt(company, tier, triz_result, risk_score, top_risks):
    top_risk_str = ", ".join(f"{r}({c})" for r, c in top_risks[:3])
    recs = triz_result.get("recommendations", [])
    rec_str = "\n".join(
        f"- {r['risk_category']}: {r['mediator_type']} — {r['alternatives'][0]}"
        for r in recs[:3]
    )

    # CO-STAR 프레임워크
    prompt = f"""## CO-STAR Framework: Oil Supply Chain Risk Strategy Report

**Context (맥락):**
You are an energy sector supply chain risk analyst.
Company: "{company}" | Tier: {tier} | Risk Score: {risk_score:.4f}/1.0
Top identified risks: {top_risk_str}

**Objective (목표):**
Generate a concise executive-level oil supply chain risk mitigation strategy in Korean.

**Style (스타일):**
Professional, data-driven, actionable. Use bullet points. Maximum 250 words.

**Tone (어조):**
Strategic and decisive — like an energy sector McKinsey consultant.

**Audience (대상):**
C-suite executives (CEO, COO, CPO) in the oil & energy industry.

**Response (응답 형식):**
## {company} ({tier}) 석유 공급망 리스크 전략 리포트

**리스크 요약:** [2줄 이내 — WTI, OPEC, 지정학 등 에너지 특화 언급]

**핵심 위험 요인:** [3개 bullet — 석유 공급망 관점]

**TRIZ #24 매개체 전략:**
{rec_str}

**즉시 실행 과제 (30일 이내):** [2개 — 에너지 산업 특화]

**중장기 과제 (6개월):** [2개 — 에너지 전환 고려]
"""
    return prompt

# ── 메인 실행 ──────────────────────────────────────────
print("=" * 65)
print("  Step 4: TRIZ + ChatOllama 전략 리포트 (석유 공급망)")
print("=" * 65)

with open("./data/analysis/risk_scores.json", "r", encoding="utf-8") as f:
    risk_data = json.load(f)

with open("./data/analysis/association_rules.json", "r", encoding="utf-8") as f:
    assoc_data = json.load(f)

ollama_ok, available_models = check_ollama()
if ollama_ok:
    print(f"Ollama 연결 성공! 모델: {available_models}")
    model_to_use = available_models[0] if available_models else "llama3"
else:
    print("Ollama 미연결 — 프롬프트만 생성합니다.")
    model_to_use = None

print("\n[1] TRIZ #24 매개체 원리 적용...")
triz_results = []
reports = []

# Tier 순서로 정렬
tier_order = {"Upstream": 0, "Midstream": 1, "Downstream": 2}
sorted_scores = sorted(
    risk_data["company_scores"],
    key=lambda x: (tier_order.get(x.get("tier", ""), 3), -x["risk_score"])
)

for company_score in sorted_scores:
    company    = company_score["company"]
    risk_score = company_score["risk_score"]
    tier       = company_score.get("tier", "")
    top_risks  = assoc_data["company_risk_details"].get(
        company, {}).get("top_risks", [])

    print(f"\n  [{tier}] {company} — 리스크: {risk_score:.4f}")
    triz_result = apply_triz(company, top_risks, risk_score, tier)
    triz_results.append(triz_result)

    for rec in triz_result["recommendations"][:2]:
        print(f"    ✦ {rec['risk_category']}: {rec['mediator_type']}")

    prompt = generate_prompt(company, tier, triz_result,
                             risk_score, top_risks)

    if ollama_ok and model_to_use:
        print(f"    ChatOllama 리포트 생성 중...")
        report_text = call_ollama(prompt, model_to_use)
    else:
        report_text = f"[Ollama 미연결]\n\n{prompt}"

    reports.append({
        "company":      company,
        "tier":         tier,
        "risk_score":   risk_score,
        "prompt":       prompt,
        "report":       report_text,
        "generated_at": datetime.now().isoformat(),
    })

# 저장
output = {
    "generated_at":  datetime.now().isoformat(),
    "ollama_used":   ollama_ok,
    "model":         model_to_use,
    "triz_results":  triz_results,
    "reports":       reports,
}

out_path = os.path.join(OUTPUT_DIR, "triz_reports.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"\n{'='*65}")
print(f"저장: {out_path}")
print(f"Ollama 사용: {ollama_ok}")

print(f"\n[TRIZ 전략 요약 — Tier별]")
for tier in ["Upstream", "Midstream", "Downstream"]:
    print(f"\n  ── {tier} ──")
    for tr in [t for t in triz_results if t["tier"] == tier]:
        print(f"  [{tr['company']}] 리스크: {tr['risk_score']:.4f}")
        for rec in tr["recommendations"][:2]:
            print(f"    ✦ {rec['risk_category']}: {rec['mediator_type']}")
            print(f"      → {rec['alternatives'][0]}")