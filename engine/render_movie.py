#!/usr/bin/env python3
"""Parallel PyCairo -> FFmpeg movie renderer and master 1-hour assembler."""

import bisect
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sketch_draw as sd
from audio_engine import format_srt_ts, write_srt

BASE = Path("/home/antigravity/sketch_movie")
BUILD = BASE / "build"
OUTPUT = BASE / "output"
FPS = 15
TRANSITION_SEC = 0.55


def _find_subtitle(cues: List[Dict[str, Any]], starts: List[float], t: float) -> str:
    idx = bisect.bisect_right(starts, t) - 1
    if 0 <= idx < len(cues):
        c = cues[idx]
        if c["start"] <= t <= c["end"]:
            return c["text"]
    return ""


def render_chapter(ch_num: int, total_movie_dur: float, ch_offset: float, fps: int = FPS) -> Dict[str, Any]:
    t0 = time.time()
    ch_path = BASE / "chapters" / f"ch{ch_num:02d}.json"
    tl_path = BUILD / "audio" / f"ch{ch_num:02d}_timeline.json"
    out_mp4 = BUILD / "video" / f"ch{ch_num:02d}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    chapter = json.loads(ch_path.read_text(encoding="utf-8"))
    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    scenes = chapter["scenes"]
    sc_metas = tl["scenes"]
    cues = tl["cues"]
    cue_starts = [c["start"] for c in cues]
    ch_dur = tl["duration"]
    ch_title = chapter["title"]

    total_frames = int(round(ch_dur * fps))
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo",
        "-pix_fmt", "bgra",
        "-s", f"{sd.W}x{sd.H}",
        "-r", str(fps),
        "-i", "-",
        "-i", tl["audio_wav"],
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "160k",
        "-movflags", "+faststart",
        "-shortest",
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
            t_ch = fi / fps
            while sc_idx < n_scenes - 1 and t_ch >= sc_metas[sc_idx]["end"]:
                # Save last frame of previous scene for smooth transition
                pctx = cairo.Context(prev_surf)
                pctx.set_source_surface(curr_surf, 0, 0)
                pctx.paint()
                has_prev = True
                sc_idx += 1

            sm = sc_metas[sc_idx]
            sc = scenes[sc_idx]
            t_local = max(0.0, t_ch - sm["start"])
            sc_dur = sm["duration"]
            sub_txt = _find_subtitle(cues, cue_starts, t_ch)
            movie_prog = (ch_offset + t_ch) / max(1.0, total_movie_dur)

            sd.render_scene_frame(
                curr_surf, sc, t_local, sc_dur, ch_num, ch_title, movie_prog, sub_txt
            )

            if has_prev and t_local < TRANSITION_SEC:
                sd.apply_transition(
                    out_ctx, prev_surf, curr_surf,
                    sc.get("transition_in", "page_turn"),
                    t_local / TRANSITION_SEC,
                )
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
        raise RuntimeError(f"FFmpeg failed for chapter {ch_num} with code {ret}")
    elapsed = time.time() - t0
    sz_mb = out_mp4.stat().st_size / (1024 * 1024)
    return {
        "chapter": ch_num,
        "mp4": str(out_mp4),
        "frames": total_frames,
        "duration": round(ch_dur, 2),
        "size_mb": round(sz_mb, 2),
        "render_sec": round(elapsed, 1),
    }


def build_global_subtitles_and_metadata(timelines: List[Dict[str, Any]]) -> Dict[str, Any]:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    all_cues: List[Dict[str, Any]] = []
    meta_lines = [";FFMETADATA1", "title=Ink to Intelligence: Building Your Own Coding Language & AI Agents", "artist=Sketch Cinema", ""]
    screenplay_lines = [
        "# Ink to Intelligence: Building Your Own Coding Language & AI Agents",
        "",
        "*Complete 1-Hour Hand-Drawn Sketch Feature Film Screenplay & Timestamp Guide*",
        "",
    ]
    offset = 0.0
    chapters_summary = []

    for tl in timelines:
        ch_num = tl["chapter"]
        ch_dur = tl["duration"]
        ch_path = BASE / "chapters" / f"ch{ch_num:02d}.json"
        ch_data = json.loads(ch_path.read_text(encoding="utf-8"))

        start_ms = int(round(offset * 1000))
        end_ms = int(round((offset + ch_dur) * 1000))
        meta_lines.extend([
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={start_ms}",
            f"END={end_ms}",
            f"title=Ch {ch_num:02d}: {tl['title']} — {tl['subtitle']}",
            "",
        ])

        m_mm = int(offset // 60)
        m_ss = int(offset % 60)
        screenplay_lines.append(f"## Chapter {ch_num:02d}: {tl['title']} — {tl['subtitle']} (`{m_mm:02d}:{m_ss:02d}`)")
        screenplay_lines.append("")
        for sc, sm in zip(ch_data["scenes"], tl["scenes"]):
            st_tot = offset + sm["start"]
            mm, ss = int(st_tot // 60), int(st_tot % 60)
            screenplay_lines.append(f"### [{mm:02d}:{ss:02d}] {sc.get('title', sc['id'])} *(theme: {sc.get('theme','paper')})*")
            screenplay_lines.append(sc["narration"])
            screenplay_lines.append("")

        for c in tl["cues"]:
            all_cues.append({
                "start": round(offset + c["start"], 3),
                "end": round(offset + c["end"], 3),
                "text": c["text"],
            })

        chapters_summary.append({
            "chapter": ch_num,
            "title": tl["title"],
            "subtitle": tl["subtitle"],
            "start": round(offset, 2),
            "duration": round(ch_dur, 2),
            "words": tl["word_count"],
        })
        offset += ch_dur

    srt_path = OUTPUT / "ink_to_intelligence.srt"
    vtt_path = OUTPUT / "ink_to_intelligence.vtt"
    meta_path = BUILD / "ffmetadata.txt"
    sp_path = OUTPUT / "SCREENPLAY.md"

    write_srt(all_cues, str(srt_path))
    vtt_lines = ["WEBVTT", ""]
    for c in all_cues:
        vtt_lines.append(f"{format_srt_ts(c['start']).replace(',', '.')} --> {format_srt_ts(c['end']).replace(',', '.')}")
        vtt_lines.append(c["text"])
        vtt_lines.append("")
    vtt_path.write_text("\n".join(vtt_lines), encoding="utf-8")
    meta_path.write_text("\n".join(meta_lines), encoding="utf-8")
    sp_path.write_text("\n".join(screenplay_lines), encoding="utf-8")

    return {
        "total_dur": offset,
        "total_cues": len(all_cues),
        "srt": str(srt_path),
        "vtt": str(vtt_path),
        "ffmetadata": str(meta_path),
        "screenplay": str(sp_path),
        "chapters": chapters_summary,
    }


def assemble_movie(timelines: List[Dict[str, Any]], meta: Dict[str, Any]) -> str:
    concat_file = BUILD / "concat.txt"
    lines = [f"file '{BUILD / 'video' / f'ch{tl['chapter']:02d}.mp4'}'" for tl in timelines]
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    final_mp4 = OUTPUT / "ink_to_intelligence_1hr_sketch_movie.mp4"
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-i", meta["ffmetadata"],
        "-i", meta["srt"],
        "-map", "0:v", "-map", "0:a", "-map", "2:s",
        "-map_metadata", "1",
        "-map_chapters", "1",
        "-c:v", "copy",
        "-c:a", "copy",
        "-c:s", "mov_text",
        "-metadata:s:s:0", "language=eng",
        "-metadata:s:s:0", "title=English Subtitles",
        "-disposition:s:0", "0",  # Keep soft track optional (subtitles are already burned-in cleanly!)
        "-movflags", "+faststart",
        str(final_mp4),
    ]
    subprocess.run(cmd, check=True)
    return str(final_mp4)


def render_preview_png(ch_num: int, scene_idx: int, frac: float, out_png: str) -> None:
    ch_data = json.loads((BASE / "chapters" / f"ch{ch_num:02d}.json").read_text(encoding="utf-8"))
    sc = ch_data["scenes"][scene_idx]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sd.W, sd.H)
    sample_sub = " ".join(sc["narration"].split()[:11])
    sd.render_scene_frame(surf, sc, frac * 40.0, 40.0, ch_num, ch_data["title"], (ch_num - 1 + 0.4) / 10.0, sample_sub)
    surf.write_to_png(out_png)
    print(f"PREVIEW SAVED: {out_png}")


def main() -> None:
    if len(sys.argv) >= 2 and sys.argv[1] == "--preview":
        ch = int(sys.argv[2])
        si = int(sys.argv[3])
        fr = float(sys.argv[4]) if len(sys.argv) > 4 else 0.90
        out = sys.argv[5] if len(sys.argv) > 5 else str(BUILD / f"preview_ch{ch:02d}_s{si+1:02d}.png")
        render_preview_png(ch, si, fr, out)
        return

    ch_nums = list(range(1, 11))
    timelines = [json.loads((BUILD / "audio" / f"ch{n:02d}_timeline.json").read_text(encoding="utf-8")) for n in ch_nums]
    total_dur = sum(t["duration"] for t in timelines)
    offsets = {}
    acc = 0.0
    for t in timelines:
        offsets[t["chapter"]] = acc
        acc += t["duration"]

    print(f"Total movie runtime: {total_dur:.1f}s ({total_dur/60:.2f} min). Rendering 10 chapters at {FPS} fps with 4 workers...")
    t_start = time.time()
    results = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(render_chapter, n, total_dur, offsets[n], FPS): n for n in ch_nums}
        for f in as_completed(futs):
            r = f.result()
            results.append(r)
            print(f"  [DONE] Ch {r['chapter']:02d}: {r['duration']:.1f}s ({r['frames']} frames, {r['size_mb']} MB) in {r['render_sec']}s", flush=True)

    meta = build_global_subtitles_and_metadata(timelines)
    print(f"Assembling final movie with {meta['total_cues']} subtitles & 10 chapters...", flush=True)
    final_mp4 = assemble_movie(timelines, meta)
    final_mb = os.path.getsize(final_mp4) / (1024 * 1024)
    summary = {
        "final_mp4": final_mp4,
        "size_mb": round(final_mb, 2),
        "duration_s": round(meta["total_dur"], 2),
        "duration_min": round(meta["total_dur"] / 60.0, 2),
        "total_cues": meta["total_cues"],
        "srt": meta["srt"],
        "vtt": meta["vtt"],
        "screenplay": meta["screenplay"],
        "render_wall_sec": round(time.time() - t_start, 1),
        "chapters": meta["chapters"],
    }
    (OUTPUT / "movie_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
