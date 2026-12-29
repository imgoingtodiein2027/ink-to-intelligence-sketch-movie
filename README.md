# Ink to Intelligence: Building Your Own Coding Language & AI Agents

A **58-minute, 39-second** (`3,519.33 s`, `52,790` frames) hand-drawn animated sketch feature film explaining how to design your own programming language (**SparkScript** `.spark`) and build autonomous AI agents from scratch — complete with smooth neural voiceovers, procedural SFX, mood-matched ducked ambient score, **10 language subtitles**, **5 completed free neural audio tracks**, and an **offline 74-language dubbing engine**.

## Watch & Download Full Movies (GitHub Releases)

Full-length videos exceed Git's 100 MB commit limit, so they are attached directly under [**Releases → `v1.0.0`**](https://github.com/imgoingtodiein2027/ink-to-intelligence-sketch-movie/releases/tag/v1.0.0):

| File | Description |
|---|---|
| **`ink_to_intelligence_1hr_sketch_movie.mp4`** (`216 MB`) | Full `58:39` `1280×720` movie with smooth young male English narration (`en-US-AndrewNeural`), burned-in sketchbook subtitles, SFX, ambient score, and 10 chapter markers |
| **`ink_to_intelligence_10subs_multilang.mkv`** (`~350 MB`) | Spotless **no-burned-subtitle** `1280×720` movie with **5 selectable neural audio tracks** (English, Hindi, Spanish, German, Mandarin) + **10 selectable UTF-8 subtitle tracks** (`en`, `hi`, `ta`, `te`, `bn`, `mr`, `es`, `fr`, `de`, `zh`) + 10 chapters *(open in VLC / mpv / Plex to switch audio & subtitles seamlessly!)* |
| **`ink_to_intelligence_subtitles_10lang.zip`** (`~767 KB`) | All 20 standalone subtitle files (`.srt` + `.vtt`) in 10 languages |
| **`ink_to_intelligence_preview_reel.mp4`** (`2.3 MB`) | 99-second highlight preview clip (also committed under `output/`) |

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

## Chapters (`58:39`, 9,182 English Words)

| Ch | Start | Duration | Title |
|---|---|---|---|
| 01 | `00:00` | `06:11` | **The Blank Page** — Why Invent a Coding Language? |
| 02 | `06:11` | `05:42` | **The Lexer** — Turning Raw Text into Tokens |
| 03 | `11:53` | `05:53` | **The Parser & AST** — Finding Structure in Chaos |
| 04 | `17:46` | `05:47` | **Bringing Code to Life** — The Tree-Walking Interpreter |
| 05 | `23:33` | `05:46` | **Speed & Bytecode** — Building a Virtual Machine |
| 06 | `29:20` | `05:45` | **Meet the AI Agent** — Beyond a Single Prompt |
| 07 | `35:04` | `05:56` | **Hands and Eyes** — Tool Calling, APIs & MCP |
| 08 | `41:00` | `05:56` | **Remembering Everything** — Working, Episodic & Semantic Memory |
| 09 | `46:57` | `06:00` | **Teams of Agents** — Orchestration & Native SparkScript |
| 10 | `52:56` | `05:43` | **Trust & Launch** — Guardrails, Evals & Grand Finale |

## Languages Included

- **Voiceover + word-synced subtitles ready now (5):**
  - English (`en-US-AndrewNeural`)
  - Hindi — हिन्दी (`hi-IN-MadhurNeural`)
  - Spanish — Español (`es-MX-JorgeNeural`)
  - German — Deutsch (`de-DE-ChristophNeural`)
  - Mandarin Chinese — 中文 (`zh-CN-YunxiNeural`)
- **Translated scripts & selectable UTF-8 subtitles ready now (+5 = 10 total):**
  - Tamil — தமிழ் (`ta`), Telugu — తెలుగు (`te`), Bengali — বাংলা (`bn`), Marathi — मराठी (`mr`), French — Français (`fr`)

## Dub into All 74+ Free Languages

This repo includes `engine/dub_language.py` and `engine/translate_nllb.py`, supporting **309 free neural voices across 75 locales** via `edge-tts` plus offline local translation via **NLLB-200-distilled-600M**. *(Note: `edge-tts` currently provides 0 Punjabi `pa` voices; NLLB-200 still covers Punjabi text/subtitles.)*

See [`output/USAGE_74_LANGUAGES.md`](output/USAGE_74_LANGUAGES.md) for copy-paste commands:

```bash
python3 engine/dub_language.py --list-languages
python3 engine/dub_language.py --lang fr --rate +6%
python3 engine/dub_language.py --lang ja --auto-translate --gender male
python3 engine/mux_multilang.py
```

## Repository Layout

- `MOVIE_BIBLE.md` / `CHAPTER_SCHEMA.md` — SparkScript syntax & visual storyboard schema
- `chapters/ch01.json` .. `ch10.json` — All 10 structured sketch chapters (80 scenes)
- `i18n/` — Source English + 9 translated 80-scene scripts (`hi`, `ta`, `te`, `bn`, `mr`, `es`, `fr`, `de`, `zh`)
- `engine/` — PyCairo sketch animation engine, procedural SFX & ambient music synthesizer, TTS dubber, offline NLLB-200 translator, and FFmpeg MKV/MP4 muxer
- `output/` — `SCREENPLAY.md`, `USAGE_74_LANGUAGES.md`, standalone `.srt`/`.vtt` subtitles, ZIP pack, manifest, and `2.3 MB` preview reel
- `gallery/` — Decoded preview frames from the final master MP4
