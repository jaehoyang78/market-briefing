"""대본 → MP3 (Microsoft Edge 신경망 음성, 무료)."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path

import edge_tts

import config


def _clean(text: str) -> str:
    text = re.sub(r"[*#_`>|\[\]]", " ", text)   # 마크다운 기호 제거
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


async def _speak(text: str, out: Path):
    com = edge_tts.Communicate(_clean(text), config.TTS_VOICE, rate=config.TTS_RATE)
    await com.save(str(out))


def synthesize(text: str, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            asyncio.run(_speak(text, out))
            if out.exists() and out.stat().st_size > 10_000:
                return out
        except Exception as e:  # noqa: BLE001
            print(f"[warn] TTS 실패({attempt + 1}/3): {e}")
    raise RuntimeError("TTS 생성 실패")
