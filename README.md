# Oil Supply Chain Risk Detection

**AI 기반 석유 공급망 위험 감지 및 대응 전략 리포트 시스템**
대학원 수업 「인공지능과경영」 기말 프로젝트 (개인 수행, 2026.03 – 2026.06)

기업 공시(SEC 10-K)와 에너지·물류 뉴스에 흩어진 위험 정보를 모아, 기업별 리스크 점수와 리스크 간 연관 관계를 계산하고, 로컬 LLM이 대응 전략 리포트를 쓰도록 연결한 파이프라인입니다.

**대시보드 보기:** https://minimanijeong.github.io/oil-supply-chain-risk/ (`index.html`, 2026년 6월 분석 결과)

## 파이프라인

```
[1] 수집                [2] 리스크 점수          [3] 연관 관계            [4] 전략 리포트             [5] 대시보드
SEC EDGAR 10-K MD&A  →  RoBERTa 감성분석   →  리스크 카테고리 8종  →  TRIZ #24 대응 전략 매핑  →  Chart.js / D3.js
에너지·물류 RSS 뉴스     (기업별 0~1 점수)      지지도·신뢰도·리프트     + Ollama(llama3) 리포트
```

| 단계 | 파일 | 내용 |
|---|---|---|
| 1-A | `step1_sec_edgar.py` | 12개 기업 최신 10-K에서 MD&A 섹션 추출 |
| 1-B | `step1_joc_crawler.py` | OilPrice, Rigzone, FreightWaves 등 RSS에서 석유 공급망 관련 기사 필터링 |
| 2 | `step2_roberta.py` | `cardiffnlp/twitter-roberta-base-sentiment-latest`로 문단별 부정 확률을 구해 리스크 점수로 변환 (모델 로드 실패 시 키워드 규칙으로 대체) |
| 3 | `step3_association_rules.py` | 문서마다 등장한 리스크 카테고리를 트랜잭션으로 보고, 카테고리 쌍의 지지도·신뢰도·리프트 계산 |
| 4 | `step4_triz_ollama.py` | 상위 리스크 카테고리에 TRIZ #24(매개체) 대응 전략을 매핑하고, CO-STAR 형식 프롬프트로 Ollama가 기업별 리포트 작성 |

분석 대상: Upstream(ExxonMobil, Chevron, Occidental, Halliburton) · Midstream(Valero, Enterprise Products) · Downstream(Delta, FedEx, UPS, Dow, Caterpillar, GM)

## 실행 방법

```bash
pip install -r requirements.txt

# SEC 정책상 연락처가 포함된 User-Agent 필요 (본인 이름과 연락처 입력)
set SEC_USER_AGENT=Your Name contact-address      # Windows
# export SEC_USER_AGENT="Your Name contact-address"  # macOS/Linux

python step1_sec_edgar.py
python step1_joc_crawler.py
python step2_roberta.py
python step3_association_rules.py
python step4_triz_ollama.py   # Ollama 실행 중이면 리포트 생성, 아니면 프롬프트만 저장
```

결과는 `data/analysis/`에 JSON으로 저장됩니다. 수집 데이터(`data/`)는 저장소에 포함하지 않았습니다.

## 결과 (2026년 6월 수집 기준)

- 리스크 점수: Upstream 평균 0.554 > Midstream 0.553 > Downstream 0.526. 가장 높은 기업은 ExxonMobil(0.573), 가장 낮은 기업은 Delta(0.482)
- 연관규칙: 29개 도출. Logistics_Risk가 전체 문서의 68%에 등장해 가장 흔했고, Refinery_Risk가 나온 문서에는 Demand_Shock도 함께 나오는 경향이 강했음

다시 실행하면 최신 10-K와 뉴스를 수집하므로 수치는 달라질 수 있습니다.

## 한계

- 감성 모델이 트위터 문장으로 학습된 모델이라, 공시 문체에 그대로 맞지는 않습니다. 기업 간 점수 차이가 작아 순위 해석에는 주의가 필요합니다.
- 연관규칙은 문서 수가 적고(기업 12개 + 뉴스 수십 건) 키워드 기반이라, 인과관계가 아니라 함께 등장하는 경향으로 봐야 합니다.
- TRIZ 대응 전략은 카테고리별로 미리 정의한 문장을 사용하고, LLM은 이를 바탕으로 리포트를 작성합니다.

## 개발 방식

Cursor, Claude Code, Claude Artifacts를 활용해 코드 구조 분석과 대시보드 구현을 진행했습니다.

## Author

송민정 · [github.com/minimanijeong](https://github.com/minimanijeong)
