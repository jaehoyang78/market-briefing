"""브리핑에 쓰는 종목·지표·뉴스 소스 설정."""

# Yahoo Finance 심볼 → 표시 이름
INDICES = {
    "^GSPC": "S&P500",
    "^IXIC": "나스닥 종합",
    "^NDX": "나스닥100",
    "^DJI": "다우",
    "^SOX": "필라델피아 반도체",
    "^VIX": "VIX(변동성)",
    "^KS11": "코스피",
    "^KQ11": "코스닥",
}

MACRO = {
    "^TNX": "미 10년물 금리(%)",
    "KRW=X": "원/달러 환율",
    "DX-Y.NYB": "달러 인덱스",
    "CL=F": "WTI 유가",
    "GC=F": "금 선물",
    "BTC-USD": "비트코인",
    "ES=F": "S&P500 선물",
    "NQ=F": "나스닥100 선물",
}

ETFS_US = {
    "SPY": "SPDR S&P500", "QQQ": "Invesco QQQ", "VOO": "Vanguard S&P500",
    "VTI": "Vanguard 미국 전체", "SMH": "VanEck 반도체", "XLE": "에너지 섹터",
    "XLF": "금융 섹터", "TLT": "미 장기국채", "GLD": "금",
}
ETFS_KR = {
    "069500.KS": "KODEX 200", "122630.KS": "KODEX 레버리지",
    "360750.KS": "TIGER 미국S&P500", "133690.KS": "TIGER 미국나스닥100",
    "381170.KS": "TIGER 미국테크TOP10",
}

# 시총 상위는 TradingView 스캐너로 매번 새로 뽑는다(아래 값은 실패 시 대체용)
FALLBACK_TOP_US = ["AAPL", "GOOGL", "MSFT", "NVDA", "AMZN", "META", "AVGO", "TSLA", "LLY", "JPM"]
FALLBACK_TOP_KR = ["005930.KS", "000660.KS", "373220.KS", "207940.KS", "005380.KS",
                   "068270.KS", "105560.KS", "028260.KS", "032830.KS", "055550.KS"]

# 뉴스: 제목·매체·시각만 사용(본문 미수집). Google News RSS 검색
NEWS_QUERIES = {
    "ko": ["코스피 마감", "뉴욕증시 마감", "외국인 순매수 코스피", "증시 일정 이번주"],
    "en": ["stock market today", "Fed inflation markets", "earnings this week"],
}
NEWS_PER_QUERY = 6

KEEP_EPISODES = 40          # 사이트에 남길 회차 수
TTS_VOICE = "ko-KR-SunHiNeural"
TTS_RATE = "+8%"
GEMINI_MODEL_DEFAULT = "gemini-flash-latest"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL_DEFAULT = "openai/gpt-oss-120b"   # Groq 무료: 분당 8K 토큰 → compact_data로 입력을 줄여 맞춤
LLM_MAX_OUTPUT_TOKENS = 3600
