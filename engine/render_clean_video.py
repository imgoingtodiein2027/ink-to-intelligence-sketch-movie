#!/usr/bin/env python3
"""Render clean NO-burned-subtitle 1280x720 video-only track across 4 CPU cores
for the true Netflix-style 10-language MKV/MP4 (zero double-stacked subtitles!)."""

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sketch_draw as sd

BASE = Path("/home/antigravity/sketch_movie")
BUILD = BASE / "build"
CLEAN_DIR = BUILD / "clean_video"
FPS = 15
TRANSITION_SEC = 0.55


def render_clean_chapter(ch_num: int, total_movie_dur: float, ch_offset: float) -> dict:
    t0 = time.time()
    out_mp4 = CLEAN_DIR / f"ch{ch_num:02d}_clean.mp4"
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    ch_data = json.loads((BASE / "chapters" / f"ch{ch_num:02d}.json").read_text(encoding="utf-8"))
    tl = json.loads((BUILD / "audio" / f"ch{ch_num:02d}_timeline.json").read_text(encoding="utf-8"))
    scenes = ch_data["scenes"]
    sc_metas = tl["scenes"]
    ch_dur = tl["duration"]
    ch_title = ch_data["title"]
    total_frames = int(round(ch_dur * FPS))

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{sd.W}x{sd.H}", "-r", str(FPS),
        "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    curr_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sd.W, sd.H)
    prev_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sd.W, sd.H)
    out_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sd.W, sd.H)
    out_ctx = cairo.Context(out_surf)

    sc_idx = 0
    has_prev = False
    n_scenes = len(scenes)
    try:
        for fi in range(total_frames):
            t_ch = fi / FPS
            while sc_idx < n_scenes - 1 and t_ch >= sc_metas[sc_idx]["end"]:
                pctx = cairo.Context(prev_surf)
                pctx.set_source_surface(curr_surf, 0, 0)
                pctx.paint()
                has_prev = True
                sc_idx += 1
            sm = sc_metas[sc_idx]
            sc = scenes[sc_idx]
            t_local = max(0.0, t_ch - sm["start"])
            movie_prog = (ch_offset + t_ch) / max(1.0, total_movie_dur)
            # Empty subtitle string -> crisp clean canvas ready for ANY selectable subtitle language!
            sd.render_scene_frame(curr_surf, sc, t_local, sm["duration"], ch_num, ch_title, movie_prog, "")
            if has_prev and t_local < TRANSITION_SEC:
                sd.apply_transition(out_ctx, prev_surf, curr_surf, sc.get("transition_in", "page_turn"), t_local / TRANSITION_SEC)
                out_surf.flush()
                proc.stdin.write(out_surf.get_data())
            else:
                curr_surf.flush()
                proc.stdin.write(curr_surf.get_data())
    finally:
        if proc.stdin:
            proc.stdin.close()
        ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg clean video failed for ch{ch_num:02d}")
    return {
        "chapter": ch_num,
        "mp4": str(out_mp4),
        "frames": total_frames,
        "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "sec": round(time.time() - t0, 1),
    }


def main() -> None:
    tls = [json.loads((BUILD / "audio" / f"ch{n:02d}_timeline.json").read_text(encoding="utf-8")) for n in range(1, 11)]
    total_dur = sum(t["duration"] for t in tls)
    offsets = {}
    acc = 0.0
    for t in tls:
        offsets[t["chapter"]] = acc
        acc += t["duration"]
    t0 = time.time()
    print(f"Rendering clean NO-subtitle video track for all 10 chapters ({total_dur:.2f}s) with 4 cores...", flush=True)
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(render_clean_chapter, n, total_dur, offsets[n]) for n in range(1, 11)]
        for f in as_completed(futs):
            r = f.result()
            print(f"  [CLEAN DONE] Ch {r['chapter']:02d}: {r['size_mb']} MB in {r['sec']}s", flush=True)
    concat_file = CLEAN_DIR / "concat.txt"
    concat_file.write_text("\n".join(f"file '{CLEAN_DIR / f'ch{n:02d}_clean.mp4'}'" for n in range(1, 11)) + "\n", encoding="utf-8")
    out_video = CLEAN_DIR / "ink_to_intelligence_clean_video.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c:v", "copy", "-movflags", "+faststart",
        str(out_video),
    ], check=True)
    mb = out_video.stat().st_size / (1024 * 1024)
    print(f"CLEAN MASTER VIDEO COMPLETE: {out_video} ({mb:.2f} MB) in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
