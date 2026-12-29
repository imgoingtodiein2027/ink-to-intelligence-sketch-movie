# Dubbing *Ink to Intelligence* into All 74+ Free Languages

The repository includes **309 free neural voices across 75 base languages** (`edge-tts`) paired with an offline local **NLLB-200-distilled-600M (int8)** translator (`assets/nllb_600m_int8/`).

*(Note: Punjabi `pa` is supported by the offline NLLB-200 translator for subtitles/text, though Microsoft `edge-tts` currently provides 0 Punjabi neural voices.)*

## Quick Commands

```bash
# 1. List all 75 languages & sample free Male/Female voices
python3 /home/antigravity/sketch_movie/engine/dub_language.py --list-languages

# 2. Dub & subtitle into ANY supported language offline in ONE command
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang ja --auto-translate --gender male
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang ko --auto-translate --gender female
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang ar --auto-translate --rate +8%
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang gu --auto-translate --rate +18%
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang kn --auto-translate --rate +18%
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang ml --auto-translate --rate +18%
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang ur --auto-translate --rate +15%
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang en-in --scenes /home/antigravity/sketch_movie/i18n/source_en_scenes.json

# 3. Override with any specific free voice ShortName
python3 /home/antigravity/sketch_movie/engine/dub_language.py --lang hi --voice hi-IN-SwaraNeural --rate +18%

# 4. Re-mux tracks & subtitles into Netflix-style MKV + MP4
python3 /home/antigravity/sketch_movie/engine/mux_multilang.py
```

## Outputs
- `output/tracks/ink_to_intelligence_<lang>.m4a` — 58m 39s stereo AAC track (dubbed voice + original SFX + ducked mood-matched ambient score)
- `output/subtitles/ink_to_intelligence_<lang>.srt` & `.vtt` — time-aligned UTF-8 subtitles
- `output/ink_to_intelligence_10lang.mkv` & `.mp4` — single movie with selectable audio tracks, subtitles & 10 chapter markers (built on the clean no-burned-subtitle video stream!)
