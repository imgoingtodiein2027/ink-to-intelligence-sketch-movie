#!/usr/bin/env python3
"""Mux the clean 58m 39s master video + 10 free-voice audio tracks + 10 UTF-8 subtitle tracks
+ 10 chapter markers into Netflix-style MKV & MP4 containers plus a subtitle ZIP pack."""

import json
import os
import subprocess
import zipfile
from pathlib import Path

BASE = Path("/home/antigravity/sketch_movie")
BUILD = BASE / "build"
OUTPUT = BASE / "output"
TRACKS = OUTPUT / "tracks"
SUBS = OUTPUT / "subtitles"

LANG_ORDER = [
    ("en", "eng", "English (Andrew Neural - Smooth Male)"),
    ("hi", "hin", "Hindi - हिन्दी (Madhur Neural - Male)"),
    ("ta", "tam", "Tamil - தமிழ் (Valluvar Neural - Male)"),
    ("te", "tel", "Telugu - తెలుగు (Mohan Neural - Male)"),
    ("bn", "ben", "Bengali - বাংলা (Bashkar Neural - Male)"),
    ("mr", "mar", "Marathi - मराठी (Manohar Neural - Male)"),
    ("es", "spa", "Spanish - Español (Jorge Neural - Male)"),
    ("fr", "fra", "French - Français (Yves Neural - Male)"),
    ("de", "deu", "German - Deutsch (Christoph Neural - Male)"),
    ("zh", "zho", "Mandarin - 中文 (Yunxi Neural - Male)"),
]


def ensure_english_track() -> None:
    TRACKS.mkdir(parents=True, exist_ok=True)
    SUBS.mkdir(parents=True, exist_ok=True)
    en_m4a = TRACKS / "ink_to_intelligence_en.m4a"
    if not en_m4a.exists() or en_m4a.stat().st_size < 1_000_000:
        concat_wav = BUILD / "audio" / "en_wavs.txt"
        concat_wav.write_text(
            "\n".join(f"file '{BUILD / 'audio' / f'ch{n:02d}_master.wav'}'" for n in range(1, 11)) + "\n",
            encoding="utf-8",
        )
        print("Encoding English master audio track -> compact 96k AAC...", flush=True)
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_wav),
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", str(en_m4a),
        ], check=True)
    en_srt_dst = SUBS / "ink_to_intelligence_en.srt"
    en_vtt_dst = SUBS / "ink_to_intelligence_en.vtt"
    if not en_srt_dst.exists():
        en_srt_dst.write_bytes((OUTPUT / "ink_to_intelligence.srt").read_bytes())
    if not en_vtt_dst.exists():
        en_vtt_dst.write_bytes((OUTPUT / "ink_to_intelligence.vtt").read_bytes())


def mux_all() -> dict:
    ensure_english_track()
    clean_vid = BUILD / "clean_video" / "ink_to_intelligence_clean_video.mp4"
    ffmeta = BUILD / "ffmetadata.txt"

    present = []
    for code, iso3, title in LANG_ORDER:
        m4a = TRACKS / f"ink_to_intelligence_{code}.m4a"
        srt = SUBS / f"ink_to_intelligence_{code}.srt"
        if m4a.exists() and srt.exists() and m4a.stat().st_size > 1_000_000:
            present.append((code, iso3, title, m4a, srt))
        else:
            print(f"  [WARN] Missing track for {code}: {m4a.exists()=}, {srt.exists()=}", flush=True)

    if not present:
        raise RuntimeError("No tracks found to mux!")

    # Build MKV (gold standard for multi-audio + multi-Indic/CJK UTF-8 SRT subtitles!)
    out_mkv = OUTPUT / "ink_to_intelligence_10lang.mkv"
    cmd_mkv = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clean_vid), "-i", str(ffmeta)]
    for _, _, _, m4a, _ in present:
        cmd_mkv += ["-i", str(m4a)]
    for _, _, _, _, srt in present:
        cmd_mkv += ["-i", str(srt)]

    cmd_mkv += ["-map", "0:v:0"]
    n_langs = len(present)
    for i in range(n_langs):
        cmd_mkv += ["-map", f"{2 + i}:a:0"]
    for i in range(n_langs):
        cmd_mkv += ["-map", f"{2 + n_langs + i}:s:0"]

    cmd_mkv += ["-map_metadata", "1", "-map_chapters", "1", "-c:v", "copy", "-c:a", "copy", "-c:s", "srt"]
    for i, (code, iso3, title, _, _) in enumerate(present):
        cmd_mkv += [f"-metadata:s:a:{i}", f"language={iso3}", f"-metadata:s:a:{i}", f"title={title}"]
        cmd_mkv += [f"-disposition:a:{i}", "default" if i == 0 else "0"]
        cmd_mkv += [f"-metadata:s:s:{i}", f"language={iso3}", f"-metadata:s:s:{i}", f"title={title}"]
        cmd_mkv += [f"-disposition:s:{i}", "default" if i == 0 else "0"]
    cmd_mkv.append(str(out_mkv))
    print(f"Muxing {n_langs} audio + {n_langs} subtitle tracks -> {out_mkv.name}...", flush=True)
    subprocess.run(cmd_mkv, check=True)

    # Build MP4 (mov_text subtitles for phone/QuickTime players)
    out_mp4 = OUTPUT / "ink_to_intelligence_10lang.mp4"
    cmd_mp4 = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clean_vid), "-i", str(ffmeta)]
    for _, _, _, m4a, _ in present:
        cmd_mp4 += ["-i", str(m4a)]
    for _, _, _, _, srt in present:
        cmd_mp4 += ["-i", str(srt)]
    cmd_mp4 += ["-map", "0:v:0"]
    for i in range(n_langs):
        cmd_mp4 += ["-map", f"{2 + i}:a:0"]
    for i in range(n_langs):
        cmd_mp4 += ["-map", f"{2 + n_langs + i}:s:0"]
    cmd_mp4 += ["-map_metadata", "1", "-map_chapters", "1", "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text"]
    for i, (code, iso3, title, _, _) in enumerate(present):
        cmd_mp4 += [f"-metadata:s:a:{i}", f"language={iso3}", f"-metadata:s:a:{i}", f"title={title}"]
        cmd_mp4 += [f"-disposition:a:{i}", "default" if i == 0 else "0"]
        cmd_mp4 += [f"-metadata:s:s:{i}", f"language={iso3}", f"-metadata:s:s:{i}", f"title={title}"]
        cmd_mp4 += [f"-disposition:s:{i}", "default" if i == 0 else "0"]
    cmd_mp4 += ["-movflags", "+faststart", str(out_mp4)]
    print(f"Muxing {n_langs} audio + {n_langs} subtitle tracks -> {out_mp4.name}...", flush=True)
    subprocess.run(cmd_mp4, check=True)

    # Zip all SRT + VTT subtitle packs cleanly
    zip_path = OUTPUT / "ink_to_intelligence_subtitles_10lang.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(SUBS.glob("*")):
            zf.write(p, arcname=p.name)

    res = {
        "languages_included": [c for c, _, _, _, _ in present],
        "mkv": str(out_mkv),
        "mkv_mb": round(out_mkv.stat().st_size / (1024 * 1024), 2),
        "mp4": str(out_mp4),
        "mp4_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "subtitles_zip": str(zip_path),
        "zip_kb": round(zip_path.stat().st_size / 1024, 1),
    }
    (OUTPUT / "multilang_manifest.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2), flush=True)
    return res


if __name__ == "__main__":
    mux_all()
