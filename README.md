# SparkScript: Code & AI Agents Movie

> **▶️ Watch Online (Free, No Download):** [**https://imgoingtodiein2027.github.io/spark-code-agents-movie/**](https://imgoingtodiein2027.github.io/spark-code-agents-movie/)
> Stream all **58m 39s** directly in your browser with **10 selectable free neural voiceovers** (`EN`, `HI`, `TA`, `TE`, `BN`, `MR`, `ES`, `FR`, `DE`, `ZH`), **10 selectable word-synced UTF-8 subtitles**, clean no-double-subtitle video, fast `~2.2–2.9 MB` per-chapter audio streaming, live screenplay, frame gallery, and keyboard shortcuts!

*(Originally created as Ink to Intelligence: Building Your Own Coding Language & AI Agents.)*

A **58-minute, 39-second** (`3,519.33 s`, `52,790` frames) hand-drawn animated sketch feature film explaining how to design your own programming language (**SparkScript** `.spark`) and build autonomous AI agents from scratch — complete with smooth neural voiceovers, procedural SFX, mood-matched ducked ambient score, **10 language voiceovers & word-synced subtitles**, and an **offline 74-language dubbing engine**.

## Watch & Download Directly from This Repo

Every chapter video (`21–23 MB`) and neural audio track (`42–43 MB`) is well below GitHub's 100 MB limit, so you can download or watch every single part right here with **no external links required**:

- **Quick 99-second Highlight Preview:** [`output/ink_to_intelligence_preview_reel.mp4`](output/ink_to_intelligence_preview_reel.mp4) (`2.3 MB`)
- **All 10 Chapters (full 58m 39s English movie, burned-in subtitles, `216 MB` total):**
  - [Ch 01 — The Blank Page (`06:11`, 23 MB)](movies/chapters/ch01.mp4)
  - [Ch 02 — The Lexer (`05:42`, 22 MB)](movies/chapters/ch02.mp4)
  - [Ch 03 — The Parser & AST (`05:53`, 22 MB)](movies/chapters/ch03.mp4)
  - [Ch 04 — Bringing Code to Life (`05:47`, 22 MB)](movies/chapters/ch04.mp4)
  - [Ch 05 — Speed & Bytecode (`05:46`, 22 MB)](movies/chapters/ch05.mp4)
  - [Ch 06 — Meet the AI Agent (`05:45`, 21 MB)](movies/chapters/ch06.mp4)
  - [Ch 07 — Hands and Eyes (`05:56`, 22 MB)](movies/chapters/ch07.mp4)
  - [Ch 08 — Remembering Everything (`05:56`, 22 MB)](movies/chapters/ch08.mp4)
  - [Ch 09 — Teams of Agents (`06:00`, 23 MB)](movies/chapters/ch09.mp4)
  - [Ch 10 — Trust & Launch (`05:43`, 22 MB)](movies/chapters/ch10.mp4)
  - *Merge into one single MP4 losslessly in 2 seconds:* `bash movies/assemble_from_repo.sh`
- **Full 58m 39s Free Neural Audio Tracks (`movies/audio_tracks/`, `42–43 MB` each):**
  - [English — `en-US-AndrewNeural`](movies/audio_tracks/ink_to_intelligence_en.m4a)
  - [Hindi (हिन्दी) — `hi-IN-MadhurNeural`](movies/audio_tracks/ink_to_intelligence_hi.m4a)
  - [Spanish (Español) — `es-MX-JorgeNeural`](movies/audio_tracks/ink_to_intelligence_es.m4a)
  - [German (Deutsch) — `de-DE-ChristophNeural`](movies/audio_tracks/ink_to_intelligence_de.m4a)
  - [Mandarin (中文) — `zh-CN-YunxiNeural`](movies/audio_tracks/ink_to_intelligence_zh.m4a)
- **All 10 Language Subtitles (`.srt` + `.vtt`):**
  - ZIP bundle: [`output/ink_to_intelligence_subtitles_10lang.zip`](output/ink_to_intelligence_subtitles_10lang.zip) (`763 KB`)
  - Individual files in [`output/subtitles/`](output/subtitles/): `en`, `hi`, `ta` (Tamil), `te` (Telugu), `bn` (Bengali), `mr` (Marathi), `es`, `fr` (French), `de`, `zh`.

## Preview Gallery

| SparkScript Intro (Ch 01) | Pratt Parsing (Ch 03) |
|---|---|
| ![SparkScript Intro](gallery/frame_ch01_sparkscript.png) | ![Pratt Parsing](gallery/frame_ch03_pratt.png) |

| Bytecode & Jump Patching (Ch 05) | ReAct Agent Loop (Ch 06) |
|---|---|
| ![Bytecode VM](gallery/frame_ch05_bytecode.png) | ![ReAct Loop](gallery/frame_ch06_react.png) |

| RAG Pipeline (Ch 08) | Native AI Keywords AST (Ch 09) |
|---|---|
| ![RAG Pipeline](gallery/frame_ch08_rag.png) | ![Grand Merge](gallery/frame_ch09_merge.png) |

![Finale Credits](gallery/frame_ch10_finale.png)

## Dub into All 74+ Free Languages

This repo includes `engine/dub_language.py` and `engine/translate_nllb.py`, supporting **309 free neural voices across 75 locales** via `edge-tts` plus offline local translation via **NLLB-200-distilled-600M**. *(Note: `edge-tts` currently provides 0 Punjabi `pa` voices; NLLB-200 still covers Punjabi text/subtitles.)*

French (`fr`), Marathi (`mr`), Tamil (`ta`), Telugu (`te`), and Bengali (`bn`) already have translated 80-scene scripts (`i18n/`) and synced subtitles (`output/subtitles/`). To generate their audio tracks or add any other language:

```bash
python3 engine/dub_language.py --list-languages
python3 engine/dub_language.py --lang fr --rate +6%
python3 engine/dub_language.py --lang ta --rate +20%
python3 engine/dub_language.py --lang ja --auto-translate --gender male
python3 engine/mux_multilang.py
```

See [`output/USAGE_74_LANGUAGES.md`](output/USAGE_74_LANGUAGES.md) for the full guide.

## Repository Layout

- `movies/` — All 10 full-length chapter MP4s, 5 neural audio tracks, and `assemble_from_repo.sh`
- `MOVIE_BIBLE.md` / `CHAPTER_SCHEMA.md` — SparkScript syntax & visual storyboard schema
- `chapters/ch01.json` .. `ch10.json` — Structured sketch chapters (80 scenes)
- `i18n/` — English source + 9 translated 80-scene scripts (`hi`, `ta`, `te`, `bn`, `mr`, `es`, `fr`, `de`, `zh`)
- `engine/` — PyCairo sketch animation engine, procedural SFX & ambient score synthesizer, TTS dubber, offline NLLB-200 translator, and FFmpeg MKV/MP4 muxer
- `output/` — `SCREENPLAY.md`, `USAGE_74_LANGUAGES.md`, standalone `.srt`/`.vtt` subtitles, ZIP pack, manifest, and `2.3 MB` preview reel
- `gallery/` — Decoded preview frames from the final master MP4
