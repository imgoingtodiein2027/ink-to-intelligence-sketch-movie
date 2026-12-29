# Chapter JSON Schema (`ch01.json` .. `ch10.json`)

Every chapter file is saved at `/home/antigravity/sketch_movie/chapters/chXX.json` (two digits, e.g., `ch01.json` .. `ch10.json`).

## Top-Level Structure
```json
{
  "chapter": 1,
  "title": "The Blank Page",
  "subtitle": "Why Invent a Coding Language?",
  "act": 1,
  "mood": "curious",
  "scenes": [ ... ]
}
```
- `act`: integer `1`, `2`, `3`, or `4`
- `mood`: `"curious"` | `"focused"` | `"futuristic"` | `"inspiring"`

## Scene Structure (7 to 8 scenes per chapter!)
```json
{
  "id": "ch01_s01",
  "title": "Short Scene Header",
  "theme": "paper",
  "transition_in": "page_turn",
  "camera": "zoom_in",
  "narration": "Pure spoken English...",
  "sfx": [
    {"type": "page_turn", "at_frac": 0.0},
    {"type": "pencil", "at_frac": 0.12},
    {"type": "aha", "at_frac": 0.72}
  ],
  "elements": [ ... ]
}
```
- `theme`: `"paper"` | `"blueprint"` | `"chalkboard"` | `"sunset_paper"`
- `transition_in`: `"page_turn"` | `"whoosh"` | `"iris"` | `"eraser"` | `"fade"`
- `camera`: `"zoom_in"` | `"zoom_out"` | `"pan_right"` | `"pan_left"` | `"static"`
- `sfx` types: `"page_turn"`, `"pencil"`, `"type"`, `"pop"`, `"whoosh"`, `"chime"`, `"aha"`, `"zap"`, `"error"`, `"rise"`, `"tick"`
  - Place 2–5 well-timed SFX cues per scene (`at_frac` between `0.0` and `0.95`).
- **Word count budget**:
  - Total spoken words across ALL scenes in a chapter: **880–960 words** (target ~920 words → ~6.0 min per chapter at smooth narrator pace!).
  - Scene 1 (`title_card` opener): ~45–65 words.
  - Scenes 2..8: ~115–140 words each.
  - Zero markdown, zero brackets, zero `(pause)`, pure smooth spoken English!

## Visual Element Types (Coordinate system: `x, y, w, h` in `0.0..1.0`!)
**IMPORTANT SAFE ZONE:** Keep ALL visual content strictly inside `x: 0.04..0.96`, `y: 0.06..0.79`! Bottom `y >= 0.80` is reserved for subtitles!

Every element has:
- `"type"`: one of the 14 types below
- `"at_frac"`: float `0.0..0.90` (when this element starts animating onto screen relative to the scene audio duration)
- `"effect"`: optional `"draw"` | `"pop"` | `"slide_left"` | `"slide_right"` | `"fade"` | `"typewriter"` | `"pulse"` | `"shake"`

### 1. `title_card` (Use as the main element of Scene 1 in every chapter!)
`{"type": "title_card", "kicker": "CHAPTER 01  •  ACT I", "title": "The Blank Page", "subtitle": "Why Invent a Coding Language?", "color": "amber", "at_frac": 0.02}`

### 2. `banner` (Top scene header strip)
`{"type": "banner", "text": "Three Jobs of a Lexer", "sub": "Characters -> Meaning", "x": 0.5, "y": 0.11, "color": "blue", "at_frac": 0.02}`

### 3. `box` (Hand-drawn rounded card with optional icon & subtitle)
`{"type": "box", "label": "Lexer", "sub": "Groups chars", "x": 0.10, "y": 0.34, "w": 0.18, "h": 0.16, "fill": "blue_soft", "color": "blue", "icon": "search", "at_frac": 0.12}`
*(Note: `x, y` is TOP-LEFT corner of the box! Available icons: `gear`, `brain`, `code`, `doc`, `lock`, `bolt`, `db`, `bot`, `user`, `eye`, `wrench`, `shield`, `rocket`, `tree`, `stack`, `clock`, `check`, `warn`, `search`, `terminal`, `chip`, `loop`, `layers`, `spark`, `chat`, `book`)*

### 4. `arrow` (Hand-drawn ink arrow with optional animated data pulse!)
`{"type": "arrow", "x1": 0.28, "y1": 0.42, "x2": 0.38, "y2": 0.42, "label": "tokens", "color": "teal", "style": "solid", "pulse": true, "at_frac": 0.20}`
- `style`: `"solid"` | `"dashed"` | `"curved"`

### 5. `code` (Sketchbook code window with syntax highlighting & typing reveal!)
`{"type": "code", "title": "spark.spark", "lines": ["let x = 10", "let y = x + 5", "print(y)"], "x": 0.48, "y": 0.24, "w": 0.46, "h": 0.46, "highlight_lines": [2], "at_frac": 0.15, "effect": "typewriter"}`
*(Keep max 10–11 lines, max ~44 chars per line!)*

### 6. `note` (Taped tilted sticky note for witty asides / rules of thumb!)
`{"type": "note", "text": "Tip: Track line & column from day one!", "x": 0.72, "y": 0.58, "w": 0.22, "color": "yellow", "angle": -3, "at_frac": 0.55}`
- `color`: `"yellow"` | `"pink"` | `"blue"` | `"green"`

### 7. `bullets` (Hand-drawn bullet list card)
`{"type": "bullets", "title": "Common Traps", "items": ["Greedy == vs =", "Unterminated strings", "Line counter bugs"], "x": 0.06, "y": 0.25, "w": 0.38, "color": "coral", "at_frac": 0.14}`
*(Max 5–6 concise items, ~6–8 words each!)*

### 8. `mascot` (Expressive hand-drawn `sketch` coder or `nova` AI bot!)
`{"type": "mascot", "who": "sketch", "pose": "explain", "x": 0.11, "y": 0.61, "scale": 0.95, "speech": "One token at a time!", "at_frac": 0.08}`
- `(x, y)` is the **center** of the mascot. Keep `y` between `0.50` and `0.66` so feet stay above `y = 0.78`!
- `pose`: `"explain"` | `"think"` | `"celebrate"` | `"wave"` | `"point"` | `"warn"`

### 9. `tree` (Hand-drawn AST / hierarchy diagram!)
`{"type": "tree", "nodes": [{"id": "root", "label": "+", "x": 0.52, "y": 0.28, "color": "coral"}, {"id": "l", "label": "2", "x": 0.40, "y": 0.46, "color": "blue"}, {"id": "r", "label": "*", "x": 0.64, "y": 0.46, "color": "amber"}], "edges": [["root", "l"], ["root", "r"]], "at_frac": 0.22}`

### 10. `timeline` (Horizontal pipeline / step sequence!)
`{"type": "timeline", "steps": [{"label": "Source", "sub": "Text", "color": "gray"}, {"label": "Lexer", "sub": "Tokens", "color": "blue"}, {"label": "Parser", "sub": "AST", "color": "teal"}], "x": 0.06, "y": 0.36, "w": 0.88, "at_frac": 0.14}`

### 11. `badge` (Punchy highlighter stamp!)
`{"type": "badge", "text": "KEY IDEA: PRECEDENCE = BINDING POWER", "x": 0.50, "y": 0.73, "color": "amber", "at_frac": 0.68}`
- `(x, y)` is center!

### 12. `tokens` (Row of colorful hand-drawn token pills!)
`{"type": "tokens", "items": [{"kind": "LET", "val": "let", "color": "violet"}, {"kind": "ID", "val": "x", "color": "blue"}, {"kind": "EQ", "val": "=", "color": "gray"}, {"kind": "NUM", "val": "42", "color": "teal"}], "x": 0.08, "y": 0.42, "w": 0.84, "at_frac": 0.25}`

### 13. `stack` (Animated vertical VM stack!)
`{"type": "stack", "title": "Value Stack", "items": ["42", "10", "OP_ADD -> 52"], "x": 0.68, "y": 0.24, "w": 0.24, "h": 0.48, "color": "teal", "at_frac": 0.25}`

### 14. `bars` (Hand-drawn bar chart comparison!)
`{"type": "bars", "title": "Relative Execution Speed", "items": [{"label": "Tree-Walk", "value": 0.22, "val_text": "1x", "color": "coral"}, {"label": "Bytecode VM", "value": 0.82, "val_text": "12x", "color": "teal"}], "x": 0.14, "y": 0.26, "w": 0.72, "h": 0.44, "at_frac": 0.22}`

## Color Palette Names
- `color`: `"ink"`, `"blue"`, `"amber"`, `"teal"`, `"coral"`, `"violet"`, `"green"`, `"gray"`
- `fill`: `"amber_soft"`, `"blue_soft"`, `"teal_soft"`, `"coral_soft"`, `"violet_soft"`, `"green_soft"`, `"cream"`, `"slate_soft"`, `"none"`

## Quality Bar
- Every scene should have **4 to 9 distinct visual elements** so the screen feels alive, layered, and continuously evolving alongside the voiceover!
- Spread `"at_frac"` across `0.02` → `0.78` so something new draws in every 4–7 seconds!
- Check visually for overlaps: banners at `y=0.11`, main elements at `y=0.22..0.72`, badges at `y=0.73..0.76`, mascots around corners (`x=0.10..0.15` or `0.85..0.90`, `y=0.58..0.64`) where they don't cover code or boxes!
- All code must be clean, accurate, consistent with **SparkScript** in `MOVIE_BIBLE.md` (and clean Python/pseudocode when explicitly showing how to implement the lexer/parser/VM/agent runtime!).
