"""회차 목록(episodes.json), 팟캐스트 RSS(feed.xml), 웹앱 파일을 출력 폴더에 쓴다."""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

import config

SITE_SRC = Path(__file__).with_name("site")


def load_episodes(out: Path) -> list[dict]:
    p = out / "episodes.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def recent_topics(episodes: list[dict], n: int = 25) -> list[str]:
    return [e.get("edu_topic") for e in episodes[:n] if e.get("edu_topic")]


def add_episode(out: Path, ep: dict) -> list[dict]:
    eps = [e for e in load_episodes(out) if e["id"] != ep["id"]]
    eps.insert(0, ep)
    for old in eps[config.KEEP_EPISODES:]:          # 오래된 회차 정리
        for f in (out / "episodes").glob(f"{old['id']}.*"):
            f.unlink()
    eps = eps[: config.KEEP_EPISODES]
    (out / "episodes.json").write_text(json.dumps(eps, ensure_ascii=False, indent=1), encoding="utf-8")
    return eps


def write_feed(out: Path, eps: list[dict], base_url: str):
    base = base_url.rstrip("/") + "/"
    items = []
    for e in eps:
        pub = format_datetime(datetime.fromisoformat(e["published_iso"]))
        desc = "\n".join(f"• {s}" for s in e.get("summary", []))
        if e.get("edu_topic"):
            desc += f"\n\n오늘의 투자 교육: {e['edu_topic']}"
        desc += f"\n\n원고·출처: {base}#{e['id']}\n투자 권유가 아닙니다."
        items.append(f"""  <item>
    <title>{escape(e['title'])}</title>
    <description>{escape(desc)}</description>
    <guid isPermaLink="false">{escape(e['id'])}</guid>
    <pubDate>{pub}</pubDate>
    <link>{escape(base + '#' + e['id'])}</link>
    <enclosure url="{escape(base + 'episodes/' + e['audio'])}" length="{e['audio_bytes']}" type="audio/mpeg"/>
    <itunes:duration>{e.get('duration_sec', 0)}</itunes:duration>
  </item>""")
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel>
  <title>장전 마켓 브리핑</title>
  <link>{escape(base)}</link>
  <language>ko-kr</language>
  <description>국장·미장 개장 전 지난 장 마감 정리, 일정별 시나리오, 투자자 경제 교육. 자동 생성 개인용 방송이며 투자 권유가 아닙니다.</description>
  <itunes:author>market-briefing bot</itunes:author>
  <itunes:image href="{escape(base + 'icon-512.png')}"/>
  <itunes:explicit>false</itunes:explicit>
  <itunes:category text="Business"><itunes:category text="Investing"/></itunes:category>
{chr(10).join(items)}
</channel>
</rss>
"""
    (out / "feed.xml").write_text(feed, encoding="utf-8")


def copy_site(out: Path):
    for f in SITE_SRC.iterdir():
        if f.is_file():
            shutil.copy2(f, out / f.name)
    (out / ".nojekyll").write_text("", encoding="utf-8")
