#!/usr/bin/env python3
"""Ensure all 10 languages have clean synced SRT/VTT subtitles (keeping exact word-boundary
subtitles where dubbing finished, and scene-aligned proportional cues for languages still dubbing),
then mux all ready audio tracks + all 10 subtitle tracks into MKV/MP4 + subtitle ZIP."""

import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audio_engine as ae
import mux_multilang as mm

BASE = Path("/home/antigravity/sketch_movie")
BUILD = BASE / "build"
I18N = BASE / "i18n"
OUTPUT = BASE / "output"
TRACKS = OUTPUT / "tracks"
SUBS = OUTPUT / "subtitles"


def build_proportional_subs(lang: str) -> None:
    srt_p = SUBS / f"ink_to_intelligence_{lang}.srt"
    vtt_p = SUBS / f"ink_to_intelligence_{lang}.vtt"
    if srt_p.exists() and srt_p.stat().st_size > 10_000:
        return  # Keep word-synced subtitles if already generated!
    trans = {x["id"]: x["text"].strip() for x in json.loads((I18N / lang / "scenes.json").read_text(encoding="utf-8"))}
    ch_tls = [json.loads((BUILD / "audio" / f"ch{n:02d}_timeline.json").read_text(encoding="utf-8")) for n in range(1, 11)]
    cues = []
    cursor = 0.0
    is_cjk = lang in ("zh", "ja")
    for tl in ch_tls:
        for sm in tl["scenes"]:
            txt = trans[sm["id"]]
            sc_start = cursor + sm["start"] + sm["lead_s"]
            sc_dur = max(2.0, sm["speech_dur"])
            if is_cjk:
                chunks = [p.strip() for p in re.split(r"(?<=[。！？；，])", txt) if p.strip()]
            else:
                words = txt.split()
                chunks = []
                buf = []
                bl = 0
                for w in words:
                    if buf and (len(buf) >= 11 or bl + len(w) > 64):
                        chunks.append(" ".join(buf))
                        buf, bl = [], 0
                    buf.append(w)
                    bl += len(w) + 1
                if buf:
                    chunks.append(" ".join(buf))
            total_c = max(1, sum(len(c) for c in chunks))
            acc = 0.0
            for c in chunks:
                d = sc_dur * (len(c) / total_c)
                cues.append({
                    "start": round(sc_start + acc, 3),
                    "end": round(sc_start + acc + max(0.5, d - 0.04), 3),
                    "text": c,
                })
                acc += d
        cursor += tl["duration"]
    ae.write_srt(cues, str(srt_p))
    vtt_lines = ["WEBVTT", ""]
    for c in cues:
        vtt_lines.append(f"{ae.format_srt_ts(c['start']).replace(',', '.')} --> {ae.format_srt_ts(c['end']).replace(',', '.')}")
        vtt_lines.append(c["text"])
        vtt_lines.append("")
    vtt_p.write_text("\n".join(vtt_lines), encoding="utf-8")
    print(f"  [SUBS READY] {lang}: {len(cues)} synced cues (scene-aligned draft)", flush=True)


def main() -> None:
    mm.ensure_english_track()
    for code, _, _ in mm.LANG_ORDER:
        if code != "en":
            build_proportional_subs(code)

    clean_vid = BUILD / "clean_video" / "ink_to_intelligence_clean_video.mp4"
    ffmeta = BUILD / "ffmetadata.txt"

    audio_present = []
    sub_present = []
    for code, iso3, title in mm.LANG_ORDER:
        m4a = TRACKS / f"ink_to_intelligence_{code}.m4a"
        srt = SUBS / f"ink_to_intelligence_{code}.srt"
        if m4a.exists() and m4a.stat().st_size > 1_000_000:
            audio_present.append((code, iso3, title, m4a))
        if srt.exists() and srt.stat().st_size > 10_000:
            sub_present.append((code, iso3, title, srt))

    n_a, n_s = len(audio_present), len(sub_present)
    out_mkv = OUTPUT / "ink_to_intelligence_10subs_multilang.mkv"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clean_vid), "-i", str(ffmeta)]
    for _, _, _, m4a in audio_present:
        cmd += ["-i", str(m4a)]
    for _, _, _, srt in sub_present:
        cmd += ["-i", str(srt)]
    cmd += ["-map", "0:v:0"]
    for i in range(n_a):
        cmd += ["-map", f"{2 + i}:a:0"]
    for i in range(n_s):
        cmd += ["-map", f"{2 + n_a + i}:s:0"]
    cmd += ["-map_metadata", "1", "-map_chapters", "1", "-c:v", "copy", "-c:a", "copy", "-c:s", "srt"]
    for i, (code, iso3, title, _) in enumerate(audio_present):
        cmd += [f"-metadata:s:a:{i}", f"language={iso3}", f"-metadata:s:a:{i}", f"title={title}"]
        cmd += [f"-disposition:a:{i}", "default" if i == 0 else "0"]
    for i, (code, iso3, title, _) in enumerate(sub_present):
        cmd += [f"-metadata:s:s:{i}", f"language={iso3}", f"-metadata:s:s:{i}", f"title={title}"]
        cmd += [f"-disposition:s:{i}", "default" if i == 0 else "0"]
    cmd.append(str(out_mkv))
    print(f"Muxing {n_a} audio tracks + {n_s} subtitle tracks -> {out_mkv.name}...", flush=True)
    subprocess.run(cmd, check=True)

    # Zip all 10 SRT + 10 VTT files
    zip_path = OUTPUT / "ink_to_intelligence_subtitles_10lang.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(SUBS.glob("*")):
            zf.write(p, arcname=p.name)

    info = {
        "audio_tracks": [x[0] for x in audio_present],
        "subtitle_tracks": [x[0] for x in sub_present],
        "mkv": str(out_mkv),
        "mkv_mb": round(out_mkv.stat().st_size / (1024 * 1024), 2),
        "subtitles_zip": str(zip_path),
        "zip_kb": round(zip_path.stat().st_size / 1024, 1),
    }
    print(json.dumps(info, indent=2), flush=True)


if __name__ == "__main__":
    main()
