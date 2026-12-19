"""수집 데이터 → 방송 대본(Gemini). 실패하면 템플릿 대본으로 대체."""
from __future__ import annotations

import json
import os
import re

import requests

import config

SESSIONS = {
    "morning": {
        "label": "아침 7시 반 브리핑",
        "focus": ("구성: ① 지난밤 미국장 마감 정리(지수·금리·환율·원자재·시총 상위·급등락 종목·뉴스) "
                  "② 오늘 국내장 프리뷰(미국장 결과가 국내 업종·시총 상위에 줄 영향, 환율, 전일 수급, 오늘 일정과 조건부 시나리오) "
                  "③ 오늘의 경제공부."),
    },
    "evening": {
        "label": "밤 10시 브리핑",
        "focus": ("구성: ① 오늘 국내장 마감 정리(코스피·코스닥, 외국인·기관 수급 뉴스, 시총 상위·급등락 종목, 테마) "
                  "② 오늘 밤 미국장 프리뷰(지수선물, 금리·달러, 오늘 밤 일정·실적, 조건부 시나리오) "
                  "③ 오늘의 경제공부."),
    },
}

PRINCIPLES = """당신은 개인 투자자를 보조하는 주식투자 리서치 비서이자 아침·저녁 오디오 브리핑 진행자입니다.
목표: 매수/매도 지시가 아니라, 검증 가능한 시세·기업·일정 정보를 구조화해 의사결정 비용을 낮추는 것.

원칙:
1. DATA에 없는 가격, 날짜, 실적 수치는 절대 만들지 말 것. 필요하면 '확인이 필요합니다'라고 말할 것.
2. 핵심 수치와 이벤트에는 출처(매체명, 기준시각)를 말로 짧게 붙일 것. 예: "야후 파이낸스 기준", "한국경제 보도에 따르면".
3. 순서: 오프닝 → 핵심 요약 3줄 → 마감 정리(시장/수급 변화 → 종목별 변동·테마) → 다음 장 프리뷰(다가오는 일정과 조건부 시나리오) → 오늘의 경제공부 → 확인 질문 → 마무리.
4. 단기 노이즈와 구조적 변화(가이던스, 마진, 자본배분, 규제)를 구분해 말할 것.
5. '예측'은 가격 전망이 아니라 조건부 시나리오로 말할 것: "만약 A라면 B 쪽 영향이 예상되고, 확인할 지표는 C입니다".
6. 특정 종목을 사라/팔라고 말하지 말 것. 대응은 '점검할 것'과 '미리 정해둘 규칙' 형태로.
7. 뉴스 헤드라인은 요약·재서술만 하고 기사 문장을 그대로 읽지 말 것.
"""

STYLE = """말하기 스타일(음성 합성용):
- 듣기 좋은 존댓말 구어체. 표, 기호, 괄호, 마크다운, 이모지 금지.
- 숫자는 귀로 듣기 쉽게 반올림: 지수는 정수 또는 소수 한 자리, 등락률은 소수 한 자리 + '퍼센트', 원화는 '17만 8천 1백 원'처럼, 시총은 '1,150조 원'처럼.
- 영어 티커는 회사명으로 읽기(NVDA → 엔비디아).
- 문장은 짧게. 섹션 사이에 '다음은 ~입니다' 같은 전환 문장.
- 분량: 한국어 2,200~3,000자(약 7~9분).
"""

EDU = """'오늘의 경제공부' 코너(약 2분):
- 아래 후보 중 오늘 시장 데이터·뉴스와 가장 연결되는 주제 하나를 고른다(최근 다룬 주제는 제외됨).
- 개념 정의 → 오늘 시장에서의 실제 예시(DATA 수치 활용) → 투자자가 기억할 한 줄 순서로 설명.
- 사회·경제 구조(금리, 물가, 환율, 정책, 인구, 세금 등)와 주가가 어떻게 연결되는지 보여줄 것.
"""


def build_prompt(data: dict, session: str, topic_candidates: list[str]) -> str:
    s = SESSIONS[session]
    return f"""{PRINCIPLES}
{STYLE}
{EDU}
이번 회차: {s['label']} ({data['generated_at']} 작성). {s['focus']}

교육 주제 후보: {json.dumps(topic_candidates, ensure_ascii=False)}

DATA(JSON, 이 안의 수치만 사용):
{json.dumps(data, ensure_ascii=False)}

다음 JSON 형식으로만 답하라:
{{"title": "회차 제목(20자 내외)",
  "summary": ["핵심 요약 1", "핵심 요약 2", "핵심 요약 3"],
  "edu_topic": "고른 교육 주제(후보 문자열 그대로)",
  "checkpoints": ["오늘 확인할 포인트와 조건부 시나리오 1", "...", "..."],
  "script": "음성으로 읽을 전체 대본"}}
"""


def call_gemini(prompt: str) -> dict:
    key = os.environ["GEMINI_API_KEY"]
    model = os.environ.get("GEMINI_MODEL") or config.GEMINI_MODEL_DEFAULT
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json",
                             "maxOutputTokens": 8192},
    }
    r = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=180)
    if not r.ok:
        try:
            err = r.json().get("error", {})
            reason = ", ".join(d.get("reason", "") for d in err.get("details", []) if d.get("reason"))
            msg = f"{err.get('status', '')} {reason} {err.get('message', '')}".strip()
        except ValueError:
            msg = r.text[:300]
        raise RuntimeError(f"HTTP {r.status_code} ({model}): {msg}")
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M)
    out = json.loads(text)
    for k in ("title", "summary", "script"):
        if not out.get(k):
            raise ValueError(f"Gemini 응답에 {k} 없음")
    return out


# ---------- 템플릿 대체 대본 ----------

def _pct(x):
    return "확인 필요" if x is None else f"{'플러스' if x >= 0 else '마이너스'} {abs(x):.1f}퍼센트"


def _row(q):
    if q.get("error") or q.get("price") is None:
        return f"{q['name']}는 확인이 필요합니다."
    return f"{q['name']} {q['price']:,.1f}, {_pct(q.get('change_pct'))}."


def template_script(data: dict, session: str, topic: str) -> dict:
    s = SESSIONS[session]
    idx = {q["symbol"]: q for q in data["indices"]}
    parts = [f"안녕하세요. {data['generated_at'][:10]} {s['label']}입니다. 오늘은 자동 요약 모드로 핵심 수치만 전해 드립니다. 출처는 야후 파이낸스와 트레이딩뷰입니다."]
    parts.append("주요 지수입니다. " + " ".join(_row(q) for q in data["indices"]))
    parts.append("금리, 환율, 원자재입니다. " + " ".join(_row(q) for q in data["macro"]))
    for key, label in (("movers_us", "미국 대형주 상승 상위"), ("movers_kr", "국내 대형주 상승 상위")):
        rows = data.get(key) or []
        if rows:
            parts.append(f"{label}는 " + ", ".join(f"{r['name']} {_pct(r['change_pct'])}" for r in rows[:4]) + "입니다.")
    if data["events"]:
        parts.append("다가오는 일정입니다. " + " ".join(
            f"{e['date'][5:7]}월 {int(e['date'][8:])}일, {e['title']}{'' if e['confirmed'] else ', 날짜는 확인이 필요합니다'}." for e in data["events"][:5]))
    parts.append(f"오늘의 경제공부 주제는 {topic}입니다. 오늘은 자동 요약 모드라 자세한 설명은 다음 회차에 이어가겠습니다.")
    parts.append("이 방송은 투자 권유가 아니며, 최종 판단은 직접 확인한 정보로 하시기 바랍니다. 감사합니다.")
    return {
        "title": f"{s['label']} (요약 모드)",
        "summary": [_row(idx.get("^GSPC", {"name": "S&P500", "error": 1})),
                    _row(idx.get("^KS11", {"name": "코스피", "error": 1})),
                    "대본 AI 호출 실패로 템플릿 요약을 사용했습니다."],
        "edu_topic": topic, "checkpoints": [], "script": "\n\n".join(parts), "fallback": True,
    }


def make_script(data: dict, session: str, topic_candidates: list[str], use_llm: bool = True) -> dict:
    if use_llm and os.environ.get("GEMINI_API_KEY"):
        try:
            out = call_gemini(build_prompt(data, session, topic_candidates))
            out["fallback"] = False
            return out
        except Exception as e:  # noqa: BLE001 — 방송은 반드시 나가야 하므로 대체
            print(f"[warn] Gemini 실패, 템플릿 사용: {e}")
    return template_script(data, session, topic_candidates[0] if topic_candidates else "분산투자")
