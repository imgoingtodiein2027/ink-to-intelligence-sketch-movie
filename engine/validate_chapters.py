#!/usr/bin/env python3
"""Validate all 10 chapter JSON files for schema integrity, word count, and safe layout bounds."""

import json
import sys
from pathlib import Path

BASE = Path("/home/antigravity/sketch_movie/chapters")
VALID_THEMES = {"paper", "blueprint", "chalkboard", "sunset_paper"}
VALID_TYPES = {
    "title_card", "banner", "box", "arrow", "code", "note",
    "bullets", "mascot", "tree", "timeline", "badge", "tokens", "stack", "bars"
}


def validate_all() -> int:
    total_words = 0
    total_scenes = 0
    issues = 0
    for ch in range(1, 11):
        p = BASE / f"ch{ch:02d}.json"
        if not p.exists():
            print(f"[MISSING] {p.name}")
            issues += 1
            continue
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[BAD JSON] {p.name}: {e}")
            issues += 1
            continue
        scenes = d.get("scenes", [])
        wc = 0
        sc_issues = []
        for s in scenes:
            nar = s.get("narration", "")
            w = len(nar.split())
            wc += w
            if "[" in nar or "]" in nar or "**" in nar or "`" in nar:
                sc_issues.append(f"{s.get('id')}: narration has markdown/brackets")
            if s.get("theme", "paper") not in VALID_THEMES:
                sc_issues.append(f"{s.get('id')}: bad theme {s.get('theme')}")
            els = s.get("elements", [])
            if not els:
                sc_issues.append(f"{s.get('id')}: zero elements")
            for el in els:
                et = el.get("type")
                if et not in VALID_TYPES:
                    sc_issues.append(f"{s.get('id')}: unknown element type {et}")
                if et in ("box", "code", "note", "bullets", "stack", "bars"):
                    y = float(el.get("y", 0))
                    h = float(el.get("h", 0.1))
                    if y + h > 0.84:
                        sc_issues.append(f"{s.get('id')}: {et} bottom y+h={y+h:.2f} near subtitle zone")
        total_words += wc
        total_scenes += len(scenes)
        status = "OK" if (800 <= wc <= 1100 and not sc_issues) else "WARN"
        if sc_issues:
            issues += len(sc_issues)
        print(f"[{status}] ch{ch:02d}: {len(scenes)} scenes, {wc:4d} words | {d.get('title','?')}")
        for m in sc_issues[:5]:
            print(f"    - {m}")
    est_min_fast = total_words / 160.0 + total_scenes * 1.9 / 60.0
    est_min_med = total_words / 148.0 + total_scenes * 1.9 / 60.0
    print(f"\nTOTAL: {total_scenes} scenes, {total_words} words | Est runtime: {est_min_fast:.1f} - {est_min_med:.1f} min")
    return issues


if __name__ == "__main__":
    sys.exit(1 if validate_all() > 20 else 0)
