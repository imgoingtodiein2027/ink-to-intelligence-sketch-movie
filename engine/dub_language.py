#!/usr/bin/env python3
"""Universal 74-language free-voice dubbing engine for Ink to Intelligence.

Supports ALL 309 free edge-tts neural voices across 75 locales (74 non-English/English
spoken languages; Punjabi 'pa' is not provided by edge-tts). Aligns every translated
scene cleanly to the exact 3,519.33s master video timeline, mixes mood-matched ducked
ambient music + procedural SFX, and writes word-synced .srt + .vtt + compact AAC (.m4a).

Usage:
  python3 dub_language.py --list-languages
  python3 dub_language.py --lang hi
  python3 dub_language.py --lang ta --voice ta-IN-ValluvarNeural
  python3 dub_language.py --lang ja --gender female --scenes path/to/ja_scenes.json
"""

import argparse
import asyncio
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import edge_tts
import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audio_engine as ae

BASE = Path("/home/antigravity/sketch_movie")
BUILD = BASE / "build"
I18N = BASE / "i18n"
OUTPUT = BASE / "output"
SR = ae.SR

# Curated best smooth free male voices (with ISO-639-2 code & display name)
# For any language not listed here, --lang <code> auto-picks from live edge-tts catalog!
LANG_META: Dict[str, Dict[str, str]] = {
    "en": {"iso3": "eng", "name": "English", "voice_m": "en-US-AndrewNeural", "voice_f": "en-US-AvaNeural"},
    "en-in": {"iso3": "eng", "name": "English (India)", "voice_m": "en-IN-PrabhatNeural", "voice_f": "en-IN-NeerjaExpressiveNeural"},
    "hi": {"iso3": "hin", "name": "Hindi", "voice_m": "hi-IN-MadhurNeural", "voice_f": "hi-IN-SwaraNeural"},
    "ta": {"iso3": "tam", "name": "Tamil", "voice_m": "ta-IN-ValluvarNeural", "voice_f": "ta-IN-PallaviNeural"},
    "te": {"iso3": "tel", "name": "Telugu", "voice_m": "te-IN-MohanNeural", "voice_f": "te-IN-ShrutiNeural"},
    "bn": {"iso3": "ben", "name": "Bengali", "voice_m": "bn-IN-BashkarNeural", "voice_f": "bn-IN-TanishaaNeural"},
    "mr": {"iso3": "mar", "name": "Marathi", "voice_m": "mr-IN-ManoharNeural", "voice_f": "mr-IN-AarohiNeural"},
    "gu": {"iso3": "guj", "name": "Gujarati", "voice_m": "gu-IN-NiranjanNeural", "voice_f": "gu-IN-DhwaniNeural"},
    "kn": {"iso3": "kan", "name": "Kannada", "voice_m": "kn-IN-GaganNeural", "voice_f": "kn-IN-SapnaNeural"},
    "ml": {"iso3": "mal", "name": "Malayalam", "voice_m": "ml-IN-MidhunNeural", "voice_f": "ml-IN-SobhanaNeural"},
    "ur": {"iso3": "urd", "name": "Urdu", "voice_m": "ur-IN-SalmanNeural", "voice_f": "ur-IN-GulNeural"},
    "es": {"iso3": "spa", "name": "Spanish", "voice_m": "es-MX-JorgeNeural", "voice_f": "es-MX-DaliaNeural"},
    "fr": {"iso3": "fra", "name": "French", "voice_m": "fr-FR-YvesNeural", "voice_f": "fr-FR-YvetteNeural"},
    "de": {"iso3": "deu", "name": "German", "voice_m": "de-DE-ChristophNeural", "voice_f": "de-DE-TanjaNeural"},
    "zh": {"iso3": "zho", "name": "Mandarin Chinese", "voice_m": "zh-CN-YunxiNeural", "voice_f": "zh-CN-XiaoxiaoNeural"},
    "ja": {"iso3": "jpn", "name": "Japanese", "voice_m": "ja-JP-KeitaNeural", "voice_f": "ja-JP-NanamiNeural"},
    "ko": {"iso3": "kor", "name": "Korean", "voice_m": "ko-KR-HyunsuMultilingualNeural", "voice_f": "ko-KR-SunHiNeural"},
    "pt": {"iso3": "por", "name": "Portuguese", "voice_m": "pt-BR-AntonioNeural", "voice_f": "pt-BR-FranciscaNeural"},
    "ru": {"iso3": "rus", "name": "Russian", "voice_m": "ru-RU-DmitryNeural", "voice_f": "ru-RU-SvetlanaNeural"},
    "ar": {"iso3": "ara", "name": "Arabic", "voice_m": "ar-SA-HamedNeural", "voice_f": "ar-SA-ZariyahNeural"},
    "it": {"iso3": "ita", "name": "Italian", "voice_m": "it-IT-DiegoNeural", "voice_f": "it-IT-IsabellaNeural"},
    "tr": {"iso3": "tur", "name": "Turkish", "voice_m": "tr-TR-AhmetNeural", "voice_f": "tr-TR-EmelNeural"},
    "id": {"iso3": "ind", "name": "Indonesian", "voice_m": "id-ID-ArdiNeural", "voice_f": "id-ID-GadisNeural"},
    "vi": {"iso3": "vie", "name": "Vietnamese", "voice_m": "vi-VN-NamMinhNeural", "voice_f": "vi-VN-HoaiMyNeural"},
    "th": {"iso3": "tha", "name": "Thai", "voice_m": "th-TH-NiwatNeural", "voice_f": "th-TH-PremwadeeNeural"},
    "nl": {"iso3": "nld", "name": "Dutch", "voice_m": "nl-NL-MaartenNeural", "voice_f": "nl-NL-ColetteNeural"},
    "pl": {"iso3": "pol", "name": "Polish", "voice_m": "pl-PL-MarekNeural", "voice_f": "pl-PL-ZofiaNeural"},
    "uk": {"iso3": "ukr", "name": "Ukrainian", "voice_m": "uk-UA-OstapNeural", "voice_f": "uk-UA-PolinaNeural"},
}


async def list_all_languages() -> None:
    voices = await edge_tts.list_voices()
    by_lang: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for v in voices:
        by_lang[v["Locale"].split("-")[0]].append(v)
    print(f"Total free edge-tts voices: {len(voices)} across {len(by_lang)} base languages\n")
    for lang in sorted(by_lang.keys()):
        vs = by_lang[lang]
        males = [v["ShortName"] for v in vs if v["Gender"] == "Male"]
        females = [v["ShortName"] for v in vs if v["Gender"] == "Female"]
        print(f"  {lang:4s}  ({len(vs):2d} voices)  M: {males[0] if males else '-':34s}  F: {females[0] if females else '-'}")


async def resolve_voice(lang: str, explicit_voice: Optional[str], gender: str) -> str:
    if explicit_voice:
        return explicit_voice
    meta = LANG_META.get(lang.lower())
    if meta:
        return meta["voice_m"] if gender == "male" else meta["voice_f"]
    voices = await edge_tts.list_voices()
    want_gender = "Male" if gender == "male" else "Female"
    prefix = lang.lower()
    candidates = [v for v in voices if v["Locale"].lower().startswith(prefix) and v["Gender"] == want_gender]
    if not candidates:
        candidates = [v for v in voices if v["Locale"].lower().startswith(prefix)]
    if not candidates:
        raise ValueError(f"No free edge-tts voice found for language '{lang}'. Run --list-languages to see all 75 supported codes.")
    return candidates[0]["ShortName"]


def build_cjk_or_spaced_cues(
    text: str,
    words: List[Dict[str, Any]],
    scene_start: float,
    speech_offset: float,
    speech_dur: float,
    tempo: float,
    lang: str,
) -> List[Dict[str, Any]]:
    """Build readable subtitle cues for both Latin/Indic spaced scripts and CJK."""
    is_cjk = lang.lower().startswith("zh") or lang.lower().startswith("ja")
    if is_cjk:
        # Split cleanly on Chinese/Japanese punctuation or ~22 char chunks
        parts = [p.strip() for p in re.split(r"(?<=[。！？；，、,.!?])", text) if p.strip()]
        merged: List[str] = []
        buf = ""
        for p in parts:
            if buf and len(buf) + len(p) > 28:
                merged.append(buf)
                buf = p
            else:
                buf += p
        if buf:
            merged.append(buf)
        total_chars = max(1, sum(len(m) for m in merged))
        cues = []
        acc = 0.0
        for m in merged:
            dur = speech_dur * (len(m) / total_chars)
            cues.append({
                "start": round(scene_start + speech_offset + acc, 3),
                "end": round(scene_start + speech_offset + acc + max(0.5, dur - 0.03), 3),
                "text": m,
            })
            acc += dur
        return cues

    scaled_words = [
        {"text": w["text"], "start": w["start"] / tempo, "end": w["end"] / tempo}
        for w in words
    ]
    max_chars = 66 if lang in ("hi", "ta", "te", "bn", "mr", "gu", "kn", "ml", "ur") else 74
    return ae.build_subtitle_cues(
        scaled_words, text, scene_start, speech_offset, speech_dur, max_chars=max_chars, max_words=12
    )


def stretch_audio_ffmpeg(in_mp3: str, out_wav: str, tempo: float) -> np.ndarray:
    """Decode MP3 to 44.1 kHz mono float32 WAV with optional natural pitch-preserving atempo."""
    af_chain = []
    t = tempo
    while t > 2.0:
        af_chain.append("atempo=2.0")
        t /= 2.0
    while t < 0.5:
        af_chain.append("atempo=0.5")
        t /= 0.5
    if abs(t - 1.0) > 0.015:
        af_chain.append(f"atempo={t:.4f}")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", in_mp3]
    if af_chain:
        cmd += ["-af", ",".join(af_chain)]
    cmd += ["-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", out_wav]
    subprocess.run(cmd, check=True)
    data, _ = sf.read(out_wav, dtype="float32")
    os.remove(out_wav)
    return data


async def dub_language_async(
    lang: str,
    scenes_json: Path,
    explicit_voice: Optional[str] = None,
    gender: str = "male",
    rate: str = "+4%",
) -> Dict[str, Any]:
    t0 = time.time()
    voice = await resolve_voice(lang, explicit_voice, gender)
    translated_list = json.loads(scenes_json.read_text(encoding="utf-8"))
    trans_map = {item["id"]: item["text"].strip() for item in translated_list}

    # Load exact English master timelines so EVERY scene locks identically to the 3,519.33s video!
    ch_timelines = [
        json.loads((BUILD / "audio" / f"ch{n:02d}_timeline.json").read_text(encoding="utf-8"))
        for n in range(1, 11)
    ]
    total_dur = sum(t["duration"] for t in ch_timelines)
    total_n = int(round(total_dur * SR))

    lang_dir = BUILD / "i18n_audio" / lang
    lang_dir.mkdir(parents=True, exist_ok=True)
    sfx_bank = ae.build_sfx_bank()

    print(f"[{lang}] Starting dub with voice={voice}, rate={rate} (target video={total_dur:.2f}s)...", flush=True)

    # Synthesize all 80 scenes strictly sequentially (1 socket prevents Indic edge-tts 1006 drops!)
    sem = asyncio.Semaphore(1)
    all_scene_ids = [sm["id"] for tl in ch_timelines for sm in tl["scenes"]]

    async def synth_one(sid: str):
        mp3 = str(lang_dir / f"{sid}.mp3")
        wmeta = lang_dir / f"{sid}.words.json"
        if os.path.exists(mp3) and os.path.getsize(mp3) > 800 and wmeta.exists():
            return sid, mp3, json.loads(wmeta.read_text(encoding="utf-8"))
        text = trans_map.get(sid, "").strip()
        if not text:
            raise ValueError(f"Missing translation for scene {sid} in {scenes_json}")
        async with sem:
            await asyncio.sleep(0.22)
            words = await ae._tts_scene_async(text, mp3, voice=voice, rate=rate, retries=8)
            wmeta.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
            return sid, mp3, words

    # Process chapter by chapter so progress logs clearly!
    by_id = {}
    for ch_idx, tl in enumerate(ch_timelines, 1):
        sids = [sm["id"] for sm in tl["scenes"]]
        res = await asyncio.gather(*[synth_one(s) for s in sids])
        for sid, mp3, words in res:
            by_id[sid] = (mp3, words)
        print(f"  [{lang}] TTS Ch {ch_idx:02d}/10 ready", flush=True)

    # Assemble locked master stereo audio + word-synced SRT/VTT
    voice_track = np.zeros(total_n, dtype=np.float32)
    sfx_track = np.zeros(total_n, dtype=np.float32)
    music_track = np.zeros((total_n, 2), dtype=np.float32)
    all_cues: List[Dict[str, Any]] = []
    max_tempo = 1.0

    ch_cursor = 0.0
    for tl in ch_timelines:
        ch_num = tl["chapter"]
        ch_dur = tl["duration"]
        ch_start_n = int(round(ch_cursor * SR))
        ch_end_n = min(total_n, ch_start_n + int(round(ch_dur * SR)))
        ch_n = ch_end_n - ch_start_n

        # Chapter ambient bed
        mood = tl.get("mood", "curious")
        music_track[ch_start_n:ch_end_n] = ae.generate_ambient_bed(ch_n / SR, mood=mood, seed=ch_num)[:ch_n]

        # Chapter explicit SFX from original chapter JSON
        ch_data = json.loads((BASE / "chapters" / f"ch{ch_num:02d}.json").read_text(encoding="utf-8"))
        sc_data_map = {s["id"]: s for s in ch_data["scenes"]}

        for sm in tl["scenes"]:
            sid = sm["id"]
            abs_sc_start = ch_cursor + sm["start"]
            sc_dur = sm["duration"]
            lead_s = sm["lead_s"]
            # Allow using most of the scene window (keep tiny 0.20s breathing margin before cut)
            max_slot = max(2.0, sc_dur - lead_s - 0.20)
            mp3, words = by_id[sid]

            raw_audio = ae.decode_audio_mono(mp3)
            raw_dur = len(raw_audio) / SR
            tempo = 1.0
            if raw_dur > max_slot:
                tempo = min(1.38, raw_dur / max_slot)
                max_tempo = max(max_tempo, tempo)
                speech = stretch_audio_ffmpeg(mp3, str(lang_dir / f"{sid}.tmp.wav"), tempo)
            else:
                speech = raw_audio

            # Normalize speech to warm broadcast loudness
            speech = ae._butter_band(speech, 70, 10500, order=2)
            rms = float(np.sqrt(np.mean(speech ** 2)) + 1e-6)
            speech = np.clip(speech * min(3.2, 0.145 / rms), -0.92, 0.92).astype(np.float32)

            # Truncate safety guard (if >1.38x) with gentle fade-out
            max_n = int(round(max_slot * SR))
            if len(speech) > max_n:
                fade_n = min(int(0.15 * SR), max_n)
                speech = speech[:max_n].copy()
                speech[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)

            i0 = int(round((abs_sc_start + lead_s) * SR))
            i1 = min(total_n, i0 + len(speech))
            if i1 > i0:
                voice_track[i0:i1] += speech[: i1 - i0]

            # Original scene SFX
            sc_json = sc_data_map[sid]
            for ev in sc_json.get("sfx", []):
                st = ev.get("type", "pop")
                if st in sfx_bank:
                    at_n = int(round((abs_sc_start + max(0.0, min(0.95, float(ev.get("at_frac", 0.0)))) * sc_dur) * SR))
                    clip = sfx_bank[st] * 0.58
                    e_n = min(total_n, at_n + len(clip))
                    if e_n > at_n >= 0:
                        sfx_track[at_n:e_n] += clip[: e_n - at_n]

            # Synced subtitles
            cues = build_cjk_or_spaced_cues(
                trans_map[sid], words, abs_sc_start, lead_s, len(speech) / SR, tempo, lang
            )
            all_cues.extend(cues)

        ch_cursor += ch_dur

    # Smooth ducking under speech
    stride = 256
    ds = np.abs(voice_track)[::stride]
    win_ds = max(3, int(0.35 * SR) // stride)
    env_ds = np.convolve(ds, np.ones(win_ds) / win_ds, mode="same")
    duck_ds = np.where(env_ds > 0.015, 0.052, 0.155)
    s_win = max(5, int(0.5 * SR) // stride)
    duck_ds = np.convolve(duck_ds, np.ones(s_win) / s_win, mode="same")
    duck = np.interp(np.arange(total_n), np.arange(len(duck_ds)) * stride, duck_ds).astype(np.float32)

    stereo = np.stack([
        voice_track + sfx_track + music_track[:, 0] * duck,
        voice_track + sfx_track + music_track[:, 1] * duck,
    ], axis=1)
    peak = float(np.max(np.abs(stereo)))
    if peak > 0.87:
        stereo = np.tanh(stereo / peak * 1.15) / np.tanh(1.15) * 0.87

    # Save compact AAC (.m4a) + SRT + VTT
    out_audio_dir = OUTPUT / "tracks"
    out_sub_dir = OUTPUT / "subtitles"
    out_audio_dir.mkdir(parents=True, exist_ok=True)
    out_sub_dir.mkdir(parents=True, exist_ok=True)

    tmp_wav = str(lang_dir / f"{lang}_master.wav")
    out_m4a = str(out_audio_dir / f"ink_to_intelligence_{lang}.m4a")
    out_srt = str(out_sub_dir / f"ink_to_intelligence_{lang}.srt")
    out_vtt = str(out_sub_dir / f"ink_to_intelligence_{lang}.vtt")

    sf.write(tmp_wav, stereo, SR, subtype="PCM_16")
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-i", tmp_wav,
        "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart", out_m4a,
    ], check=True)
    os.remove(tmp_wav)

    # Fix any tiny cue overlap
    for i in range(len(all_cues) - 1):
        if all_cues[i]["end"] > all_cues[i + 1]["start"] - 0.02:
            all_cues[i]["end"] = round(max(all_cues[i]["start"] + 0.25, all_cues[i + 1]["start"] - 0.02), 3)

    ae.write_srt(all_cues, out_srt)
    vtt_lines = ["WEBVTT", ""]
    for c in all_cues:
        vtt_lines.append(f"{ae.format_srt_ts(c['start']).replace(',', '.')} --> {ae.format_srt_ts(c['end']).replace(',', '.')}")
        vtt_lines.append(c["text"])
        vtt_lines.append("")
    Path(out_vtt).write_text("\n".join(vtt_lines), encoding="utf-8")

    sz_mb = os.path.getsize(out_m4a) / (1024 * 1024)
    res = {
        "lang": lang,
        "voice": voice,
        "m4a": out_m4a,
        "srt": out_srt,
        "vtt": out_vtt,
        "cues": len(all_cues),
        "size_mb": round(sz_mb, 2),
        "max_tempo": round(max_tempo, 2),
        "elapsed_sec": round(time.time() - t0, 1),
    }
    print(f"  [DUB DONE] {lang} ({voice}): {res['size_mb']} MB, {res['cues']} cues, max_tempo={res['max_tempo']}x in {res['elapsed_sec']}s", flush=True)
    return res


def main() -> None:
    p = argparse.ArgumentParser(description="Dub Ink to Intelligence into any of 74+ free edge-tts languages.")
    p.add_argument("--list-languages", action="store_true", help="List all 75 edge-tts base languages and sample free voices.")
    p.add_argument("--lang", type=str, help="Language code (e.g. hi, ta, te, bn, mr, es, fr, de, zh, ja, ko, ar, ...)")
    p.add_argument("--voice", type=str, default=None, help="Override edge-tts ShortName (e.g. ta-IN-PallaviNeural)")
    p.add_argument("--gender", choices=["male", "female"], default="male", help="Auto-pick male or female voice")
    p.add_argument("--rate", type=str, default="+4%", help="edge-tts speaking rate (e.g. +0%%, +4%%, -2%%)")
    p.add_argument("--scenes", type=str, default=None, help="Path to translated scenes.json (defaults to i18n/<lang>/scenes.json)")
    p.add_argument("--auto-translate", action="store_true", help="Translate offline with local NLLB-200 if scenes.json is missing")
    args = p.parse_args()

    if args.list_languages:
        asyncio.run(list_all_languages())
        return
    if not args.lang:
        p.error("Pass --lang <code> or --list-languages")

    sc_path = Path(args.scenes) if args.scenes else (I18N / args.lang / "scenes.json")
    if not sc_path.exists():
        if args.auto_translate:
            import translate_nllb as tn
            base_lang = args.lang.lower().split("-")[0]
            sc_path = tn.translate_language(base_lang)
        else:
            raise FileNotFoundError(f"Translated scenes file not found: {sc_path}. Re-run with --auto-translate.")
    asyncio.run(dub_language_async(args.lang, sc_path, args.voice, args.gender, args.rate))


if __name__ == "__main__":
    main()
