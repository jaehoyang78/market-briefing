"""한 회차 생성: 수집 → 대본 → 음성 → 게시 파일.

사용법: python run.py --out public [--session morning|evening] [--no-llm]
환경변수: GEMINI_API_KEY, GEMINI_MODEL(선택), BASE_URL(팟캐스트 절대주소)
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime
from pathlib import Path

from mutagen.mp3 import MP3

import collect
import publish
import tts
import write_script


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="public")
    ap.add_argument("--session", choices=["morning", "evening"])
    ap.add_argument("--no-llm", action="store_true")
    args = ap.parse_args()

    out = Path(args.out)
    (out / "episodes").mkdir(parents=True, exist_ok=True)
    now = datetime.now(collect.KST)
    session = args.session or ("morning" if now.hour < 14 else "evening")
    ep_id = f"{now:%Y%m%d}-{session}"

    print(f"[1/4] 데이터 수집 ({ep_id})")
    data = collect.collect_all()

    print("[2/4] 대본 작성")
    eps = publish.load_episodes(out)
    used = set(publish.recent_topics(eps))
    topics = json.loads(Path(__file__).with_name("topics.json").read_text(encoding="utf-8"))
    candidates = [t for t in topics if t not in used] or topics
    script = write_script.make_script(data, session, candidates, use_llm=not args.no_llm)

    print(f"[3/4] 음성 합성 ({len(script['script'])}자)")
    mp3 = tts.synthesize(script["script"], out / "episodes" / f"{ep_id}.mp3")

    print("[4/4] 게시 파일 작성")
    (out / "episodes" / f"{ep_id}.json").write_text(
        json.dumps({"script": script, "data": data}, ensure_ascii=False, indent=1), encoding="utf-8")
    ep = {
        "id": ep_id,
        "session": session,
        "label": write_script.SESSIONS[session]["label"],
        "title": f"{now:%m/%d} {script['title']}",
        "summary": script.get("summary", []),
        "checkpoints": script.get("checkpoints", []),
        "edu_topic": script.get("edu_topic"),
        "fallback": script.get("fallback", False),
        "audio": mp3.name,
        "audio_bytes": mp3.stat().st_size,
        "duration_sec": int(MP3(mp3).info.length),
        "published_iso": now.isoformat(),
        "generated_at": data["generated_at"],
    }
    eps = publish.add_episode(out, ep)
    publish.write_feed(out, eps, os.environ.get("BASE_URL", "http://localhost:8000/"))
    publish.copy_site(out)
    print(f"완료: {ep['title']} — {ep['duration_sec']}초, 대체대본={ep['fallback']}")


if __name__ == "__main__":
    main()
