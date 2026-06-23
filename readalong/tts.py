from __future__ import annotations

import asyncio
import time
from pathlib import Path

import edge_tts

_MAX_RETRIES = 6
_RETRY_BASE = 2.0
_MIN_INTERVAL = 1.0
_last_call = 0.0


async def _synthesize_once(text: str, output: Path, voice: str, rate: str) -> None:
    await edge_tts.Communicate(text, voice, rate=rate).save(str(output))


async def _synthesize_with_retry(text: str, output: Path, voice: str, rate: str) -> None:
    global _last_call
    last_error: Exception | None = None

    for attempt in range(_MAX_RETRIES):
        gap = time.monotonic() - _last_call
        if gap < _MIN_INTERVAL:
            await asyncio.sleep(_MIN_INTERVAL - gap)

        try:
            await _synthesize_once(text, output, voice, rate)
            _last_call = time.monotonic()
            return
        except Exception as exc:
            last_error = exc
            if attempt == _MAX_RETRIES - 1:
                break
            wait = _RETRY_BASE * (2**attempt)
            preview = text if len(text) <= 30 else text[:30] + "..."
            print(f"  TTS 重试 ({attempt + 1}/{_MAX_RETRIES})，{wait:.0f}s 后: {preview}")
            await asyncio.sleep(wait)

    assert last_error is not None
    raise last_error


def synthesize(text: str, output: Path, voice: str, rate: str = "+0%") -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.is_file() and output.stat().st_size > 0:
        return output
    asyncio.run(_synthesize_with_retry(text, output, voice, rate))
    return output
