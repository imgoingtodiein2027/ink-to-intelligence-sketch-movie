#!/usr/bin/env python3
"""Studio audio engine: edge-tts smooth young male voiceover + word-synced SRT +
procedural SFX + mood-matched ambient background score with gentle ducking."""

import asyncio
import json
import math
import os
import re
import subprocess
from pathlib import Path
from typing import List, Dict, Tuple, Any

import edge_tts
import numpy as np
import soundfile as sf
from scipy import signal

SR = 44100
DEFAULT_VOICE = "en-US-AndrewNeural"  # Warm, smooth, youthful authentic male English voice
DEFAULT_RATE = "-2%"                  # Natural warm pacing (~158 WPM -> ~60 min across 9,182 words!)
DEFAULT_PITCH = "+0Hz"


# ---------------------------------------------------------------------------
# Procedural Sound Effects (44.1 kHz float32 mono)
# ---------------------------------------------------------------------------

def _norm(sig: np.ndarray, peak: float = 0.85) -> np.ndarray:
    m = np.max(np.abs(sig)) if sig.size else 0.0
    if m < 1e-6:
        return sig.astype(np.float32)
    return (sig * (peak / m)).astype(np.float32)


def _butter_band(sig: np.ndarray, low: float, high: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    lo = max(20.0 / nyq, min(0.95, low / nyq))
    hi = max(lo + 0.01, min(0.98, high / nyq))
    b, a = signal.butter(order, [lo, hi], btype="band")
    return signal.lfilter(b, a, sig)


def _butter_low(sig: np.ndarray, cutoff: float, order: int = 3) -> np.ndarray:
    nyq = 0.5 * SR
    b, a = signal.butter(order, max(20.0 / nyq, min(0.98, cutoff / nyq)), btype="low")
    return signal.lfilter(b, a, sig)


def build_sfx_bank() -> Dict[str, np.ndarray]:
    rng = np.random.default_rng(42)
    bank: Dict[str, np.ndarray] = {}

    # 1. page_turn: soft paper rustle swoosh
    dur = 0.52
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.normal(0, 1, n)
    rustle = _butter_band(noise, 700, 4200)
    env = np.sin(np.pi * t / dur) ** 1.6 * (0.65 + 0.35 * np.sin(2 * np.pi * 11 * t))
    bank["page_turn"] = _norm(rustle * env, 0.38)

    # 2. pencil: crisp rhythmic charcoal/pen sketching on paper
    dur = 0.72
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.normal(0, 1, n)
    scratch = _butter_band(noise, 1800, 6800)
    strokes = np.zeros(n)
    for start, length, amp in [(0.02, 0.16, 0.8), (0.21, 0.22, 1.0), (0.47, 0.18, 0.75)]:
        i0 = int(start * SR)
        i1 = min(n, int((start + length) * SR))
        w = np.hanning(max(2, i1 - i0))
        strokes[i0:i1] += w * amp
    bank["pencil"] = _norm(scratch * strokes, 0.22)

    # 3. type: soft mechanical keyboard burst (6 crisp clicks)
    dur = 0.90
    n = int(SR * dur)
    buf = np.zeros(n)
    for k, dt in enumerate([0.02, 0.14, 0.25, 0.41, 0.54, 0.67, 0.78]):
        i0 = int(dt * SR)
        cn = int(0.035 * SR)
        ct = np.linspace(0, 0.035, cn, endpoint=False)
        click_noise = _butter_band(rng.normal(0, 1, cn), 900, 4800) * np.exp(-ct * 140)
        thock = np.sin(2 * np.pi * (160 + (k % 3) * 18) * ct) * np.exp(-ct * 90) * 0.45
        i1 = min(n, i0 + cn)
        buf[i0:i1] += (click_noise + thock)[: i1 - i0]
    bank["type"] = _norm(buf, 0.24)

    # 4. pop: friendly warm bubble pop
    dur = 0.14
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    freq = 280 + 520 * np.exp(-t * 28)
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = np.sin(phase) * np.exp(-t * 32)
    bank["pop"] = _norm(sig, 0.25)

    # 5. whoosh: smooth airy transition sweep
    dur = 0.48
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.normal(0, 1, n)
    w1 = _butter_band(noise, 240, 1100)
    w2 = _butter_band(noise, 900, 3600)
    mix = t / dur
    env = np.sin(np.pi * mix) ** 1.8
    bank["whoosh"] = _norm(((1 - mix) * w1 + mix * w2) * env, 0.30)

    # 6. chime: gentle glass bell triad
    dur = 1.05
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    sig = (
        0.55 * np.sin(2 * np.pi * 587.33 * t) * np.exp(-t * 3.8)
        + 0.32 * np.sin(2 * np.pi * 880.00 * t) * np.exp(-t * 4.5)
        + 0.20 * np.sin(2 * np.pi * 1174.66 * t) * np.exp(-t * 5.2)
    )
    attack = np.minimum(1.0, t / 0.008)
    bank["chime"] = _norm(sig * attack, 0.22)

    # 7. aha: bright ascending major-9th discovery sparkle
    dur = 1.25
    n = int(SR * dur)
    buf = np.zeros(n)
    for note_i, (hz, delay) in enumerate([(523.25, 0.00), (659.25, 0.07), (783.99, 0.14), (1174.66, 0.22)]):
        i0 = int(delay * SR)
        nt = np.linspace(0, dur - delay, n - i0, endpoint=False)
        tone = (
            np.sin(2 * np.pi * hz * nt)
            + 0.25 * np.sin(2 * np.pi * hz * 2 * nt)
        ) * np.exp(-nt * (3.2 + note_i * 0.4)) * np.minimum(1.0, nt / 0.01)
        buf[i0:] += tone * (0.9 if note_i < 3 else 0.65)
    bank["aha"] = _norm(buf, 0.26)

    # 8. zap: crisp futuristic digital pulse
    dur = 0.22
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    freq = 920 * np.exp(-t * 14) + 210
    phase = 2 * np.pi * np.cumsum(freq) / SR
    sig = (0.7 * np.sin(phase) + 0.3 * np.sin(2 * phase)) * np.exp(-t * 16) * np.minimum(1.0, t / 0.005)
    bank["zap"] = _norm(sig, 0.20)

    # 9. error: muted low warning double-tap
    dur = 0.42
    n = int(SR * dur)
    buf = np.zeros(n)
    for delay, hz in [(0.0, 220.0), (0.16, 175.0)]:
        i0 = int(delay * SR)
        lt = np.linspace(0, 0.15, int(0.15 * SR), endpoint=False)
        tone = _butter_low(np.sign(np.sin(2 * np.pi * hz * lt)) * 0.4 + np.sin(2 * np.pi * hz * lt), 650)
        env = np.exp(-lt * 18) * np.minimum(1.0, lt / 0.006)
        buf[i0 : i0 + len(lt)] += tone * env
    bank["error"] = _norm(buf, 0.22)

    # 10. rise: soft cinematic swell into reveal
    dur = 1.4
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (t / dur) ** 2.2 * np.minimum(1.0, (dur - t) / 0.08)
    swell = (
        0.5 * np.sin(2 * np.pi * np.cumsum(130 + 195 * (t / dur) ** 1.4) / SR)
        + 0.4 * _butter_band(rng.normal(0, 1, n), 300, 1800)
    )
    bank["rise"] = _norm(swell * env, 0.24)

    # 11. tick: subtle woodblock metronome pulse
    dur = 0.08
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    sig = np.sin(2 * np.pi * 840 * t) * np.exp(-t * 85) + 0.3 * np.sin(2 * np.pi * 1680 * t) * np.exp(-t * 140)
    bank["tick"] = _norm(sig, 0.18)

    return bank


# ---------------------------------------------------------------------------
# Mood-Matched Warm Ambient Background Music (Stereo float32)
# ---------------------------------------------------------------------------

MOOD_PROGRESSIONS = {
    # Each chord = 4 frequencies (Hz), 4 seconds per chord -> 16s seamless loop
    "curious": [
        (261.63, 329.63, 392.00, 493.88),  # Cmaj7
        (220.00, 261.63, 329.63, 392.00),  # Am7
        (174.61, 220.00, 261.63, 329.63),  # Fmaj7
        (196.00, 246.94, 293.66, 329.63),  # G6
    ],
    "focused": [
        (164.81, 196.00, 246.94, 293.66),  # Em7
        (130.81, 164.81, 196.00, 246.94),  # Cmaj7
        (196.00, 246.94, 293.66, 369.99),  # Gmaj7
        (146.83, 220.00, 293.66, 329.63),  # Dsus2
    ],
    "futuristic": [
        (146.83, 185.00, 220.00, 277.18),  # Dmaj7
        (123.47, 146.83, 185.00, 220.00),  # Bm7
        (196.00, 246.94, 293.66, 369.99),  # Gmaj7
        (220.00, 277.18, 329.63, 369.99),  # A6
    ],
    "inspiring": [
        (174.61, 220.00, 261.63, 329.63),  # Fmaj7
        (146.83, 174.61, 220.00, 261.63),  # Dm7
        (233.08, 293.66, 349.23, 440.00),  # Bbmaj7
        (130.81, 196.00, 246.94, 261.63),  # Cmaj7
    ],
}


def generate_ambient_bed(duration: float, mood: str = "curious", seed: int = 1) -> np.ndarray:
    """Create a warm, non-intrusive stereo ambient pad + delicate felt pluck loop."""
    chords = MOOD_PROGRESSIONS.get(mood, MOOD_PROGRESSIONS["curious"])
    chord_sec = 4.0
    loop_sec = chord_sec * len(chords)  # 16s loop
    ln = int(SR * loop_sec)
    left = np.zeros(ln, dtype=np.float32)
    right = np.zeros(ln, dtype=np.float32)

    for ci, freqs in enumerate(chords):
        i0 = int(ci * chord_sec * SR)
        cn = int(chord_sec * SR)
        t = np.linspace(0, chord_sec, cn, endpoint=False)
        env = np.sin(np.pi * t / chord_sec) ** 0.55
        # Soft bass + warm detuned pad voices
        pad_l = np.zeros(cn)
        pad_r = np.zeros(cn)
        bass_hz = freqs[0] * (0.5 if freqs[0] > 180 else 1.0)
        bass = np.sin(2 * np.pi * bass_hz * t) * 0.35
        pad_l += bass
        pad_r += bass
        for vi, f in enumerate(freqs):
            detune = 0.997 + 0.006 * (vi / 3.0)
            lfo = 0.88 + 0.12 * np.sin(2 * np.pi * (0.18 + vi * 0.05) * t + ci)
            v_l = np.sin(2 * np.pi * f * t + vi) * lfo * 0.18
            v_r = np.sin(2 * np.pi * (f * detune) * t + vi + 0.4) * lfo * 0.18
            pad_l += v_l
            pad_r += v_r
        # Gentle plucked arpeggio (felt piano / kalimba feel)
        for step, hz in enumerate([freqs[0] * 2, freqs[2] * 2, freqs[1] * 2, freqs[3] * 2]):
            ps = int(step * 0.95 * SR)
            pn = min(cn - ps, int(1.6 * SR))
            if pn <= 10:
                continue
            pt = np.linspace(0, pn / SR, pn, endpoint=False)
            pluck = (
                np.sin(2 * np.pi * hz * pt)
                + 0.18 * np.sin(2 * np.pi * hz * 2 * pt)
            ) * np.exp(-pt * 3.1) * np.minimum(1.0, pt / 0.012) * 0.11
            if step % 2 == 0:
                pad_l[ps : ps + pn] += pluck * 0.85
                pad_r[ps : ps + pn] += pluck * 0.50
            else:
                pad_l[ps : ps + pn] += pluck * 0.50
                pad_r[ps : ps + pn] += pluck * 0.85

        left[i0 : i0 + cn] += pad_l * env
        right[i0 : i0 + cn] += pad_r * env

    left = _butter_low(left, 2200)
    right = _butter_low(right, 2200)
    loop = np.stack([left, right], axis=1).astype(np.float32)
    loop = _norm(loop, 0.50)

    total_n = int(math.ceil(duration * SR))
    reps = int(math.ceil(total_n / ln))
    tiled = np.tile(loop, (reps, 1))[:total_n]

    # Gentle fade in & fade out across chapter
    fi = min(total_n, int(2.0 * SR))
    fo = min(total_n, int(3.0 * SR))
    tiled[:fi] *= np.linspace(0, 1, fi)[:, None]
    tiled[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return tiled


# ---------------------------------------------------------------------------
# Edge-TTS Synthesis with Exact Word-Level Timestamps
# ---------------------------------------------------------------------------

async def _tts_scene_async(
    text: str,
    mp3_path: str,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
    retries: int = 4,
) -> List[Dict[str, Any]]:
    last_err = None
    for attempt in range(retries):
        try:
            words: List[Dict[str, Any]] = []
            comm = edge_tts.Communicate(
                text, voice, rate=rate, pitch=pitch, boundary="WordBoundary"
            )
            with open(mp3_path, "wb") as f:
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        f.write(chunk["data"])
                    elif ctype == "WordBoundary":
                        # offset and duration are in 100-nanosecond ticks
                        start_s = chunk["offset"] / 10_000_000.0
                        dur_s = chunk["duration"] / 10_000_000.0
                        words.append({
                            "text": chunk["text"],
                            "start": start_s,
                            "end": start_s + dur_s,
                        })
            if os.path.getsize(mp3_path) > 1000:
                return words
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"TTS failed after {retries} attempts for {mp3_path}: {last_err}")


def decode_audio_mono(mp3_path: str) -> np.ndarray:
    """Decode any audio file via ffmpeg into float32 mono at SR (44.1 kHz)."""
    wav_tmp = mp3_path + ".tmp.wav"
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", mp3_path,
        "-ac", "1", "-ar", str(SR),
        "-c:a", "pcm_s16le", wav_tmp,
    ]
    subprocess.run(cmd, check=True)
    data, _ = sf.read(wav_tmp, dtype="float32")
    os.remove(wav_tmp)
    return data


def build_subtitle_cues(
    words: List[Dict[str, Any]],
    fallback_text: str,
    scene_start: float,
    speech_offset: float,
    speech_dur: float,
    max_chars: int = 76,
    max_words: int = 13,
) -> List[Dict[str, Any]]:
    """Group word timestamps into readable, crisp 1-2 line subtitle cues."""
    if not words:
        # Proportional fallback if WordBoundary ever returns empty
        tokens = fallback_text.split()
        if not tokens:
            return []
        per_w = speech_dur / len(tokens)
        words = [
            {"text": w, "start": i * per_w, "end": (i + 1) * per_w}
            for i, w in enumerate(tokens)
        ]

    # Attach punctuation from original narration? edge-tts WordBoundary strips trailing punctuation.
    orig_words = fallback_text.split()
    oi = 0
    enriched: List[Dict[str, Any]] = []
    for w in words:
        wt = w["text"].strip()
        if not wt:
            continue
        display = wt
        # Match ahead slightly to preserve original punctuation/casing cleanly
        for look in range(oi, min(len(orig_words), oi + 4)):
            cleaned = re.sub(r"[^a-zA-Z0-9']", "", orig_words[look]).lower()
            wclean = re.sub(r"[^a-zA-Z0-9']", "", wt).lower()
            if cleaned == wclean and cleaned:
                display = orig_words[look]
                oi = look + 1
                break
        enriched.append({"text": display, "start": w["start"], "end": w["end"]})

    cues: List[Dict[str, Any]] = []
    buf: List[Dict[str, Any]] = []
    buf_len = 0
    for i, item in enumerate(enriched):
        t = item["text"]
        if buf and (
            len(buf) >= max_words
            or buf_len + len(t) + 1 > max_chars
            or (buf[-1]["text"][-1:] in ".!?" and len(buf) >= 4)
        ):
            cues.append({
                "start": round(scene_start + speech_offset + buf[0]["start"], 3),
                "end": round(scene_start + speech_offset + max(buf[-1]["end"], buf[0]["start"] + 0.55), 3),
                "text": " ".join(x["text"] for x in buf),
            })
            buf = []
            buf_len = 0
        buf.append(item)
        buf_len += len(t) + 1
        # Split cleanly on long sentence breaks with commas/semicolons
        if len(buf) >= 9 and t[-1:] in ",;:-":
            cues.append({
                "start": round(scene_start + speech_offset + buf[0]["start"], 3),
                "end": round(scene_start + speech_offset + buf[-1]["end"] + 0.08, 3),
                "text": " ".join(x["text"] for x in buf),
            })
            buf = []
            buf_len = 0
    if buf:
        cues.append({
            "start": round(scene_start + speech_offset + buf[0]["start"], 3),
            "end": round(scene_start + speech_offset + max(buf[-1]["end"], buf[0]["start"] + 0.6), 3),
            "text": " ".join(x["text"] for x in buf),
        })

    # Ensure no overlap between consecutive cues
    for i in range(len(cues) - 1):
        if cues[i]["end"] > cues[i + 1]["start"] - 0.02:
            cues[i]["end"] = round(max(cues[i]["start"] + 0.25, cues[i + 1]["start"] - 0.02), 3)
    return cues


def format_srt_ts(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hrs, ms = divmod(ms, 3_600_000)
    mins, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def write_srt(cues: List[Dict[str, Any]], srt_path: str) -> None:
    lines = []
    for idx, c in enumerate(cues, 1):
        lines.append(str(idx))
        lines.append(f"{format_srt_ts(c['start'])} --> {format_srt_ts(c['end'])}")
        lines.append(c["text"])
        lines.append("")
    Path(srt_path).write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Chapter Audio Builder
# ---------------------------------------------------------------------------

async def build_chapter_audio_async(
    chapter_path: str,
    build_dir: str,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
) -> Dict[str, Any]:
    chapter = json.loads(Path(chapter_path).read_text(encoding="utf-8"))
    ch_num = chapter["chapter"]
    mood = chapter.get("mood", "curious")
    scenes = chapter["scenes"]

    ch_audio_dir = Path(build_dir) / "audio" / f"ch{ch_num:02d}"
    ch_audio_dir.mkdir(parents=True, exist_ok=True)

    sfx_bank = build_sfx_bank()

    # Step 1: Synthesize all scene voiceovers with gentle concurrency (cap at 2)
    sem = asyncio.Semaphore(2)

    async def synth_one(sc):
        sid = sc["id"]
        mp3 = str(ch_audio_dir / f"{sid}.mp3")
        meta = ch_audio_dir / f"{sid}.words.json"
        if os.path.exists(mp3) and os.path.getsize(mp3) > 1000 and meta.exists():
            return sid, mp3, json.loads(meta.read_text(encoding="utf-8"))
        async with sem:
            await asyncio.sleep(0.35)
            words = await _tts_scene_async(sc["narration"].strip(), mp3, voice=voice, rate=rate, retries=6)
            meta.write_text(json.dumps(words), encoding="utf-8")
            return sid, mp3, words

    results = await asyncio.gather(*[synth_one(sc) for sc in scenes])
    by_id = {sid: (mp3, words) for sid, mp3, words in results}

    # Step 2: Assemble voice track, SFX track, timeline, subtitles
    scene_meta: List[Dict[str, Any]] = []
    all_cues: List[Dict[str, Any]] = []
    voice_chunks: List[np.ndarray] = []
    sfx_events: List[Tuple[int, np.ndarray]] = []
    cursor_s = 0.0

    for idx, sc in enumerate(scenes):
        sid = sc["id"]
        is_title = any(el.get("type") == "title_card" for el in sc.get("elements", []))
        is_last_scene = (ch_num == 10 and idx == len(scenes) - 1)
        lead_s = 1.9 if is_title else 0.75
        tail_s = 3.2 if is_last_scene else (1.5 if is_title else 0.95)

        mp3, words = by_id[sid]
        speech = decode_audio_mono(mp3)
        # Gentle high-pass + peak leveling for smooth broadcast warmth
        speech = _butter_band(speech, 70, 10500, order=2)
        rms = float(np.sqrt(np.mean(speech ** 2)) + 1e-6)
        target_rms = 0.145
        speech = np.clip(speech * min(3.2, target_rms / rms), -0.92, 0.92).astype(np.float32)

        speech_dur = len(speech) / SR
        scene_dur = lead_s + speech_dur + tail_s

        # Build padded voice block
        block_n = int(round(scene_dur * SR))
        block = np.zeros(block_n, dtype=np.float32)
        i_sp = int(round(lead_s * SR))
        end_sp = min(block_n, i_sp + len(speech))
        block[i_sp:end_sp] = speech[: end_sp - i_sp]
        voice_chunks.append(block)

        # Schedule explicit scene SFX
        explicit_sfx = sc.get("sfx", [])
        if not explicit_sfx:
            explicit_sfx = [{"type": sc.get("transition_in", "whoosh") if sc.get("transition_in") in sfx_bank else "whoosh", "at_frac": 0.0}]
        for ev in explicit_sfx:
            st = ev.get("type", "pop")
            if st in sfx_bank:
                at_s = cursor_s + max(0.0, min(0.95, float(ev.get("at_frac", 0.0)))) * scene_dur
                sfx_events.append((int(round(at_s * SR)), sfx_bank[st]))

        # Subtle automatic soft pencil/type/pop accents for key visual elements (sparse!)
        last_auto = -10.0
        for el in sc.get("elements", []):
            et = el.get("type")
            af = float(el.get("at_frac", 0.1))
            at_s = cursor_s + lead_s * 0.35 + af * max(1.0, scene_dur - lead_s * 0.6)
            if at_s - last_auto < 3.6:
                continue
            if et == "code":
                sfx_events.append((int(round(at_s * SR)), sfx_bank["type"] * 0.45))
                last_auto = at_s
            elif et == "badge":
                sfx_events.append((int(round(at_s * SR)), sfx_bank["chime"] * 0.40))
                last_auto = at_s
            elif et == "tree" or et == "timeline":
                sfx_events.append((int(round(at_s * SR)), sfx_bank["pencil"] * 0.45))
                last_auto = at_s

        # Word-synced subtitles
        cues = build_subtitle_cues(words, sc["narration"], cursor_s, lead_s, speech_dur)
        all_cues.extend(cues)

        scene_meta.append({
            "id": sid,
            "chapter": ch_num,
            "index": idx,
            "start": round(cursor_s, 4),
            "end": round(cursor_s + scene_dur, 4),
            "duration": round(scene_dur, 4),
            "lead_s": round(lead_s, 4),
            "speech_dur": round(speech_dur, 4),
            "tail_s": round(tail_s, 4),
            "word_count": len(sc["narration"].split()),
        })
        cursor_s += scene_dur

    # Concatenate full voice track
    voice_track = np.concatenate(voice_chunks)
    total_n = len(voice_track)
    total_dur = total_n / SR

    # Mix SFX track (mono -> stereo centered with gentle gain)
    sfx_track = np.zeros(total_n, dtype=np.float32)
    for pos, clip in sfx_events:
        if pos < 0 or pos >= total_n:
            continue
        end = min(total_n, pos + len(clip))
        sfx_track[pos:end] += clip[: end - pos] * 0.58

    # Generate warm stereo ambient score + smooth ducking under speech
    music = generate_ambient_bed(total_dur, mood=mood, seed=ch_num)
    # Compute smooth voice activity envelope
    env_win = int(0.35 * SR)
    voice_abs = np.abs(voice_track)
    # Fast moving average via uniform convolution (strided for speed)
    stride = 256
    ds = voice_abs[::stride]
    win_ds = max(3, env_win // stride)
    kernel = np.ones(win_ds) / win_ds
    env_ds = np.convolve(ds, kernel, mode="same")
    # Duck music to 0.055 during speech, swell gently to 0.16 in pauses/title cards
    duck_ds = np.where(env_ds > 0.015, 0.052, 0.155)
    # Smooth duck curve
    s_win = max(5, int(0.5 * SR) // stride)
    duck_ds = np.convolve(duck_ds, np.ones(s_win) / s_win, mode="same")
    duck = np.interp(np.arange(total_n), np.arange(len(duck_ds)) * stride, duck_ds).astype(np.float32)

    mix_l = voice_track + sfx_track + music[:total_n, 0] * duck
    mix_r = voice_track + sfx_track + music[:total_n, 1] * duck
    stereo = np.stack([mix_l, mix_r], axis=1)

    # Soft limiter & normalize peak cleanly to -1.2 dBFS
    peak = float(np.max(np.abs(stereo)))
    if peak > 0.87:
        stereo = np.tanh(stereo / peak * 1.15) / np.tanh(1.15) * 0.87

    master_wav = str(Path(build_dir) / "audio" / f"ch{ch_num:02d}_master.wav")
    master_srt = str(Path(build_dir) / "audio" / f"ch{ch_num:02d}.srt")
    meta_json = str(Path(build_dir) / "audio" / f"ch{ch_num:02d}_timeline.json")

    sf.write(master_wav, stereo, SR, subtype="PCM_16")
    write_srt(all_cues, master_srt)

    info = {
        "chapter": ch_num,
        "title": chapter["title"],
        "subtitle": chapter["subtitle"],
        "act": chapter["act"],
        "mood": mood,
        "voice": voice,
        "rate": rate,
        "duration": round(total_dur, 4),
        "word_count": sum(s["word_count"] for s in scene_meta),
        "audio_wav": master_wav,
        "srt": master_srt,
        "scenes": scene_meta,
        "cues": all_cues,
    }
    Path(meta_json).write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


if __name__ == "__main__":
    import sys
    ch_file = sys.argv[1]
    bdir = sys.argv[2] if len(sys.argv) > 2 else "/home/antigravity/sketch_movie/build"
    rate = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_RATE
    res = asyncio.run(build_chapter_audio_async(ch_file, bdir, rate=rate))
    print(f"CH {res['chapter']:02d}: {res['duration']:.1f}s ({res['duration']/60:.2f} min), {res['word_count']} words, {len(res['cues'])} subtitle cues -> {res['audio_wav']}")
