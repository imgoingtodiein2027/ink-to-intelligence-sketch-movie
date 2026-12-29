#!/usr/bin/env python3
"""Background finisher: waits for running Hindi dub (if alive), finishes remaining
languages (hi, fr, mr, ta, te, bn), and auto-muxes the final 10-audio/10-sub MKV & MP4."""

import os
import subprocess
import sys
import time
from pathlib import Path

BASE = Path("/home/antigravity/sketch_movie")
ENGINE = BASE / "engine"
TRACKS = BASE / "output" / "tracks"


def wait_for_existing_dub() -> None:
    while True:
        out = subprocess.run(["pgrep", "-f", "dub_language.py --lang hi"], capture_output=True, text=True)
        pids = [p.strip() for p in out.stdout.splitlines() if p.strip() and p.strip() != str(os.getpid())]
        if not pids:
            return
        print(f"Waiting for active Hindi dub PID(s) {pids}...", flush=True)
        time.sleep(20)


def run_lang(lang: str, rate: str) -> None:
    m4a = TRACKS / f"ink_to_intelligence_{lang}.m4a"
    if m4a.exists() and m4a.stat().st_size > 1_000_000:
        print(f"[SKIP] {lang} already complete ({m4a.stat().st_size/1e6:.1f} MB)", flush=True)
        return
    print(f"[START] Dubbing {lang} at rate={rate}...", flush=True)
    subprocess.run([sys.executable, str(ENGINE / "dub_language.py"), "--lang", lang, "--rate", rate], check=False)


def main() -> None:
    wait_for_existing_dub()
    jobs = [
        ("hi", "+18%"),
        ("fr", "+6%"),
        ("mr", "+20%"),
        ("ta", "+20%"),
        ("te", "+20%"),
        ("bn", "+20%"),
    ]
    for lang, rate in jobs:
        run_lang(lang, rate)
    print("[MUX] Running final 10-language MKV & MP4 muxer...", flush=True)
    subprocess.run([sys.executable, str(ENGINE / "mux_multilang.py")], check=False)
    print("[ALL DONE] Multi-language pipeline finished!", flush=True)


if __name__ == "__main__":
    main()
