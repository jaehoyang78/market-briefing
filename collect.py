"""시세·뉴스·일정 수집. 모든 값에 출처와 기준시각을 붙인다."""
from __future__ import annotations

import json
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

import config

UA = {"User-Agent": "Mozilla/5.0 (market-briefing personal bot)"}
KST = timezone(timedelta(hours=9))


def _get(url, **kw):
    for i in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=20, **kw)
            if r.status_code == 200:
                return r
        except requests.RequestException:
            pass
        time.sleep(1.5 * (i + 1))
    return None


def yahoo_quote(symbol: str) -> dict | None:
    """최근 정규장 종가와 직전 종가. 출처: Yahoo Finance chart API."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
    r = _get(url, params={"range": "10d", "interval": "1d"})
    if not r:
        return None
    try:
        res = r.json()["chart"]["result"][0]
        meta = res["meta"]
        closes = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
        ts = [t for t, c in zip(res["timestamp"], res["indicators"]["quote"][0]["close"]) if c is not None]
        if len(closes) < 2:
            return None
        price = meta.get("regularMarketPrice") or closes[-1]
        mtime = meta.get("regularMarketTime") or ts[-1]
        off = meta.get("gmtoffset") or 0
        day = lambda t: datetime.fromtimestamp(t + off, timezone.utc).date()  # noqa: E731
        # 마지막 유효 봉이 현재가 거래일보다 이전이면(당일 봉 종가가 비어 있음) 그 봉이 직전 종가
        prev = closes[-1] if day(ts[-1]) < day(mtime) else closes[-2]
        chg = (price - prev) / prev * 100 if prev else None
        return {
            "symbol": symbol,
            "price": round(price, 4),
            "prev_close": round(prev, 4),
            "change_pct": round(chg, 2) if chg is not None else None,
            "currency": meta.get("currency"),
            "as_of": datetime.fromtimestamp(mtime, KST).strftime("%Y-%m-%d %H:%M KST"),
            "source": "Yahoo Finance",
        }
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def quotes(mapping: dict) -> list[dict]:
    out = []
    for sym, name in mapping.items():
        q = yahoo_quote(sym)
        if q:
            q["name"] = name
            out.append(q)
        else:
            out.append({"symbol": sym, "name": name, "error": "조회 실패 [확인 필요]"})
    return out


def tv_scan(market: str, sort_by: str = "market_cap_basic", n: int = 10,
            min_cap: float | None = None, order: str = "desc") -> list[dict]:
    """TradingView 공개 스캐너. market: america | korea."""
    exch = ["NASDAQ", "NYSE"] if market == "america" else ["KRX"]
    filt = [
        {"left": "type", "operation": "equal", "right": "stock"},
        {"left": "subtype", "operation": "in_range", "right": ["common"]},
        {"left": "exchange", "operation": "in_range", "right": exch},
    ]
    if min_cap:
        filt.append({"left": "market_cap_basic", "operation": "greater", "right": min_cap})
    body = {
        "filter": filt,
        "columns": ["name", "description", "close", "change", "market_cap_basic", "sector", "volume"],
        "sort": {"sortBy": sort_by, "sortOrder": order},
        "range": [0, n + 4],
        "options": {"lang": "en"},
    }
    try:
        r = requests.post(f"https://scanner.tradingview.com/{market}/scan",
                          json=body, headers=UA, timeout=20)
        rows = r.json().get("data", [])
    except (requests.RequestException, ValueError):
        return []
    out, seen = [], set()
    for row in rows:
        name, desc, close, chg, cap, sector, vol = row["d"]
        if desc in seen:  # GOOG/GOOGL 같은 중복 제거
            continue
        seen.add(desc)
        out.append({
            "ticker": row["s"], "symbol": name, "name": desc, "price": close,
            "change_pct": round(chg, 2) if chg is not None else None,
            "market_cap": cap, "sector": sector, "source": "TradingView 스캐너",
        })
        if len(out) >= n:
            break
    return out


def news() -> list[dict]:
    """Google News RSS에서 최근 30시간 헤드라인(제목·매체·시각)만."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=30)
    items, seen = [], set()
    for lang, queries in config.NEWS_QUERIES.items():
        loc = "hl=ko&gl=KR&ceid=KR:ko" if lang == "ko" else "hl=en-US&gl=US&ceid=US:en"
        for q in queries:
            url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q + ' when:1d')}&{loc}"
            r = _get(url)
            if not r:
                continue
            try:
                root = ET.fromstring(r.content)
            except ET.ParseError:
                continue
            for it in list(root.iter("item"))[: config.NEWS_PER_QUERY]:
                title = (it.findtext("title") or "").strip()
                src = (it.findtext("source") or "").strip()
                try:
                    pub = parsedate_to_datetime(it.findtext("pubDate"))
                except (TypeError, ValueError):
                    continue
                if pub < cutoff or title in seen:
                    continue
                seen.add(title)
                items.append({
                    "title": title, "source": src or "Google News",
                    "published": pub.astimezone(KST).strftime("%m-%d %H:%M KST"),
                    "query": q, "link": it.findtext("link"),
                })
    return items


def upcoming_events(days: int = 10) -> list[dict]:
    """events.json(직접 관리)에서 앞으로 N일 일정."""
    p = Path(__file__).with_name("events.json")
    if not p.exists():
        return []
    today = datetime.now(KST).date()
    out = []
    for e in json.loads(p.read_text(encoding="utf-8")):
        d = datetime.strptime(e["date"], "%Y-%m-%d").date()
        if today <= d <= today + timedelta(days=days):
            out.append(e)
    return sorted(out, key=lambda e: e["date"])


def collect_all() -> dict:
    now = datetime.now(KST)
    data = {
        "generated_at": now.strftime("%Y-%m-%d %H:%M KST"),
        "indices": quotes(config.INDICES),
        "macro": quotes(config.MACRO),
        "top_us": tv_scan("america"),
        "top_kr": tv_scan("korea"),
        "movers_us": tv_scan("america", sort_by="change", n=8, min_cap=2e10),
        "losers_us": tv_scan("america", sort_by="change", n=5, min_cap=2e10, order="asc"),
        "movers_kr": tv_scan("korea", sort_by="change", n=8, min_cap=3e12),
        "losers_kr": tv_scan("korea", sort_by="change", n=5, min_cap=3e12, order="asc"),
        "etf_us": quotes(config.ETFS_US),
        "etf_kr": quotes(config.ETFS_KR),
        "news": news(),
        "events": upcoming_events(),
    }
    return data


if __name__ == "__main__":
    print(json.dumps(collect_all(), ensure_ascii=False, indent=1)[:6000])
