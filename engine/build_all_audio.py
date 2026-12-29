#!/usr/bin/env python3
"""Build master audio, word-synced SRT, and scene timelines for specified chapters (skips cached)."""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audio_engine as ae

BASE = Path("/home/antigravity/sketch_movie")
BUILD = BASE / "build"


async def main() -> None:
    args = sys.argv[1:]
    rate = ae.DEFAULT_RATE
    ch_nums = []
    for a in args:
        if a.endswith("%"):
            rate = a
        else:
            ch_nums.append(int(a))
    if not ch_nums:
        ch_nums = list(range(1, 11))

    t0 = time.time()
    print(f"Building audio for chapters {ch_nums} using {ae.DEFAULT_VOICE} at rate={rate}...", flush=True)
    for n in ch_nums:
        tl_file = BUILD / "audio" / f"ch{n:02d}_timeline.json"
        wav_file = BUILD / "audio" / f"ch{n:02d}_master.wav"
        if tl_file.exists() and wav_file.exists() and wav_file.stat().st_size > 1_000_000:
            info = json.loads(tl_file.read_text(encoding="utf-8"))
            print(f"  [CACHED] Ch {n:02d}: {info['duration']:.1f}s ({info['duration']/60:.2f} min), {info['word_count']} words", flush=True)
            continue
        ch_file = str(BASE / "chapters" / f"ch{n:02d}.json")
        info = await ae.build_chapter_audio_async(ch_file, str(BUILD), voice=ae.DEFAULT_VOICE, rate=rate)
        print(f"  [AUDIO DONE] Ch {n:02d}: {info['duration']:.1f}s ({info['duration']/60:.2f} min), {info['word_count']} words, {len(info['cues'])} cues", flush=True)
    print(f"Batch complete in {time.time()-t0:.1f}s.", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
