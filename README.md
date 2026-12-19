# 장전 마켓 브리핑 (개인용 자동 오디오 방송)

평일 하루 두 번, GitHub Actions가 시세·뉴스·일정을 모아 AI(Groq 무료 등급, 기본 `openai/gpt-oss-120b`)로 원고를 쓰고, 무료 한국어 음성(Edge TTS)으로 MP3를 만들어 GitHub Pages에 올립니다.

| 회차 | 시각(KST) | 내용 |
|---|---|---|
| 아침 | 07:30 | 미장 마감 정리 → 국장 프리뷰 → 경제공부 |
| 밤 | 22:00 | 국장 마감 정리 → 미장 프리뷰 → 경제공부 |

GitHub 예약 실행은 늦게 시작될 수 있어 25분 앞당겨 돌립니다(07:05, 21:35 시작).

## 듣는 법
- **팟캐스트 앱 (화면 꺼도 재생)**: AntennaPod·Pocket Casts 등에서 "RSS 주소로 추가" → `https://<계정>.github.io/market-briefing/feed.xml`
- **웹앱**: `https://<계정>.github.io/market-briefing/` → 브라우저 메뉴 "홈 화면에 추가". 원고 전문, 시세 표, 뉴스 출처를 볼 수 있습니다.

## 파일
| 파일 | 역할 |
|---|---|
| `collect.py` | Yahoo Finance 시세, TradingView 스캐너(시총 상위·급등락), Google News RSS 헤드라인 |
| `events.json` | 다가오는 일정. **직접 고쳐서 관리**(`confirmed: false`는 방송에서 "확인 필요"로 읽음) |
| `topics.json` | 경제공부 커리큘럼. 최근 25회에 다룬 주제는 다시 고르지 않음 |
| `write_script.py` | 원고 규칙(출처 병기, 추정 금지, 노이즈 vs 구조적 변화, 조건부 시나리오) + AI 호출(Groq → Gemini 순, 키가 있는 것만). 무료 한도(분당 8K 토큰)에 맞게 데이터를 압축해 보냄. 모두 실패 시 템플릿 원고 |
| `tts.py` | Edge TTS 음성(`config.py`의 `TTS_VOICE`, `TTS_RATE`) |
| `publish.py` | `episodes.json`, 팟캐스트 `feed.xml`, 웹앱 파일 작성. 최근 40회만 보관 |
| `site/` | 웹앱(PWA) 원본 |

## 설정
- 저장소 Secret `GROQ_API_KEY` (https://console.groq.com/keys 에서 무료 발급. 없으면 템플릿 요약 모드로 방송)
- 저장소 Variable `GROQ_MODEL` (선택, 기본 `openai/gpt-oss-120b`)
- 저장소 Secret `GEMINI_API_KEY` / Variable `GEMINI_MODEL` (선택, Groq 실패 시 예비. 프로젝트에 따라 무료 등급이 막혀 403이 날 수 있음)
- Pages: Settings → Pages → Branch `gh-pages` / root

## 로컬 시험
```powershell
pip install -r requirements.txt
python run.py --out public-local --session morning --no-llm
```
