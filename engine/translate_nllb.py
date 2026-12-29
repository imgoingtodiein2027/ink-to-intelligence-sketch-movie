#!/usr/bin/env python3
"""Offline local NLLB-200-distilled-600M (CTranslate2 int8) translator covering 74+ languages
with zero API keys, zero rate limits, and clean sentence-by-sentence fluency."""

import argparse
import json
import re
import time
from pathlib import Path
from typing import Dict, List

import ctranslate2
import sentencepiece as spm

BASE = Path("/home/antigravity/sketch_movie")
MODEL_DIR = BASE / "assets" / "nllb_600m_int8"
I18N_DIR = BASE / "i18n"

# Map edge-tts base language codes -> Flores-200 / NLLB-200 language tags
NLLB_MAP: Dict[str, str] = {
    "af": "afr_Latn", "am": "amh_Ethi", "ar": "arb_Arab", "az": "azj_Latn",
    "bg": "bul_Cyrl", "bn": "ben_Beng", "bs": "bos_Latn", "ca": "cat_Latn",
    "cs": "ces_Latn", "cy": "cym_Latn", "da": "dan_Latn", "de": "deu_Latn",
    "el": "ell_Grek", "en": "eng_Latn", "es": "spa_Latn", "et": "est_Latn",
    "fa": "pes_Arab", "fi": "fin_Latn", "fil": "tgl_Latn", "fr": "fra_Latn",
    "ga": "gle_Latn", "gl": "glg_Latn", "gu": "guj_Gujr", "he": "heb_Hebr",
    "hi": "hin_Deva", "hr": "hrv_Latn", "hu": "hun_Latn", "id": "ind_Latn",
    "is": "isl_Latn", "it": "ita_Latn", "ja": "jpn_Jpan", "jv": "jav_Latn",
    "ka": "kat_Geor", "kk": "kaz_Cyrl", "km": "khm_Khmr", "kn": "kan_Knda",
    "ko": "kor_Hang", "lo": "lao_Laoo", "lt": "lit_Latn", "lv": "lvs_Latn",
    "mk": "mkd_Cyrl", "ml": "mal_Mlym", "mn": "khk_Cyrl", "mr": "mar_Deva",
    "ms": "zsm_Latn", "mt": "mlt_Latn", "my": "mya_Mymr", "nb": "nob_Latn",
    "ne": "npi_Deva", "nl": "nld_Latn", "pa": "pan_Guru", "pl": "pol_Latn",
    "ps": "pbt_Arab", "pt": "por_Latn", "ro": "ron_Latn", "ru": "rus_Cyrl",
    "si": "sin_Sinh", "sk": "slk_Latn", "sl": "slv_Latn", "so": "som_Latn",
    "sq": "als_Latn", "sr": "srp_Cyrl", "su": "sun_Latn", "sv": "swe_Latn",
    "sw": "swh_Latn", "ta": "tam_Taml", "te": "tel_Telu", "th": "tha_Thai",
    "tr": "tur_Latn", "uk": "ukr_Cyrl", "ur": "urd_Arab", "uz": "uzn_Latn",
    "vi": "vie_Latn", "zh": "zho_Hans", "zu": "zul_Latn",
}


def find_spm_model() -> Path:
    for name in ("sentencepiece.bpe.model", "sentencepiece.model", "spiece.model"):
        p = MODEL_DIR / name
        if p.exists():
            return p
    found = list(MODEL_DIR.glob("*.model"))
    if found:
        return found[0]
    raise FileNotFoundError(f"No sentencepiece .model found in {MODEL_DIR}")


def translate_language(lang: str, threads: int = 4, batch_size: int = 32, beam: int = 1) -> Path:
    if lang not in NLLB_MAP:
        raise ValueError(f"Language '{lang}' not in NLLB_MAP. Available: {sorted(NLLB_MAP.keys())}")
    tgt_tag = NLLB_MAP[lang]
    src_path = I18N_DIR / "source_en_scenes.json"
    scenes = json.loads(src_path.read_text(encoding="utf-8"))

    t0 = time.time()
    print(f"[NLLB] Translating 80 scenes -> {lang} ({tgt_tag}) offline on CPU (threads={threads}, beam={beam})...", flush=True)
    sp = spm.SentencePieceProcessor()
    sp.Load(str(find_spm_model()))
    translator = ctranslate2.Translator(str(MODEL_DIR), device="cpu", intra_threads=threads, inter_threads=1)

    # Split all scenes into clean sentences while keeping scene index mapping
    all_sents: List[str] = []
    scene_slices: List[tuple] = []
    for sc in scenes:
        txt = sc["text"].strip()
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if s.strip()]
        scene_slices.append((sc["id"], len(all_sents), len(all_sents) + len(sents)))
        all_sents.extend(sents)

    # Tokenize with Flores source prefix
    tok_inputs = [["eng_Latn"] + sp.EncodeAsPieces(s) + ["</s>"] for s in all_sents]
    outputs: List[str] = []
    for i in range(0, len(tok_inputs), batch_size):
        chunk = tok_inputs[i : i + batch_size]
        res = translator.translate_batch(
            chunk,
            target_prefix=[[tgt_tag]] * len(chunk),
            beam_size=beam,
            max_decoding_length=220,
            repetition_penalty=1.08,
        )
        for r in res:
            hyp = r.hypotheses[0]
            if hyp and hyp[0] == tgt_tag:
                hyp = hyp[1:]
            outputs.append(sp.DecodePieces(hyp).strip())
        if (i // batch_size) % 5 == 0:
            print(f"  [{lang}] {min(i + batch_size, len(tok_inputs))}/{len(tok_inputs)} sentences", flush=True)

    joiner = "" if lang in ("zh", "ja") else " "
    out_scenes = []
    for sid, a, b in scene_slices:
        out_scenes.append({"id": sid, "text": joiner.join(outputs[a:b]).strip()})

    out_dir = I18N_DIR / lang
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "scenes.json"
    out_path.write_text(json.dumps(out_scenes, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[NLLB DONE] {lang}: {len(out_scenes)} scenes ({len(all_sents)} sents) -> {out_path} in {time.time()-t0:.1f}s", flush=True)
    return out_path


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("langs", nargs="+", help="Language codes (e.g. ta te bn fr)")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--beam", type=int, default=1)
    args = p.parse_args()
    for lang in args.langs:
        translate_language(lang, threads=args.threads, batch_size=args.batch_size, beam=args.beam)


if __name__ == "__main__":
    main()
