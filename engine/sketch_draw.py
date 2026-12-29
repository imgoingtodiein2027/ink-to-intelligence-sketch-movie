#!/usr/bin/env python3
"""High-craft PyCairo hand-drawn sketchbook animation renderer.
1280x720 vector graphics with boiling ink lines, textured themes, mascots,
26 icons, syntax-highlighted typing code cards, AST trees, token pills,
VM stacks, bar charts, timelines, data pulses, transitions, and subtitles."""

import hashlib
import math
import random
import re
from typing import Any, Dict, List, Optional, Tuple

import cairo
import numpy as np

W, H = 1280, 720

FONT_TITLE = "Permanent Marker"
FONT_HAND = "Patrick Hand"
FONT_BRUSH = "Caveat Brush"
FONT_SKETCH = "Architects Daughter"
FONT_CODE = "Ubuntu Mono"


# ---------------------------------------------------------------------------
# Color Palettes & Themes
# ---------------------------------------------------------------------------

def _hex(h: str) -> Tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


THEMES = {
    "paper": {
        "bg": _hex("#FAF4E6"),
        "grid_minor": _hex("#E7DEC9"),
        "grid_major": _hex("#D8CCB1"),
        "margin": _hex("#E8B4AE"),
        "ink": _hex("#1E2430"),
        "muted": _hex("#5A6270"),
        "card_bg": _hex("#FFFDF8"),
        "code_bg": _hex("#1F2430"),
        "code_fg": _hex("#E6EDF5"),
        "sub_bg": (0.11, 0.13, 0.18, 0.86),
        "sub_fg": _hex("#FFFDF7"),
        "dark": False,
        "grain_amp": 5.5,
    },
    "sunset_paper": {
        "bg": _hex("#FDF0D8"),
        "grid_minor": _hex("#F1DEC0"),
        "grid_major": _hex("#E5CCA4"),
        "margin": _hex("#E8A87C"),
        "ink": _hex("#271F1D"),
        "muted": _hex("#6B5A52"),
        "card_bg": _hex("#FFFBF2"),
        "code_bg": _hex("#231D26"),
        "code_fg": _hex("#F6EDE2"),
        "sub_bg": (0.14, 0.10, 0.10, 0.86),
        "sub_fg": _hex("#FFF9EE"),
        "dark": False,
        "grain_amp": 5.0,
    },
    "blueprint": {
        "bg": _hex("#102647"),
        "grid_minor": _hex("#1B3B6B"),
        "grid_major": _hex("#2A528A"),
        "margin": _hex("#3E78B2"),
        "ink": _hex("#F0F6FC"),
        "muted": _hex("#9EC0E6"),
        "card_bg": _hex("#153159"),
        "code_bg": _hex("#0B1B33"),
        "code_fg": _hex("#E6F2FF"),
        "sub_bg": (0.04, 0.10, 0.20, 0.88),
        "sub_fg": _hex("#F4F8FF"),
        "dark": True,
        "grain_amp": 4.0,
    },
    "chalkboard": {
        "bg": _hex("#1B2427"),
        "grid_minor": _hex("#253135"),
        "grid_major": _hex("#314045"),
        "margin": _hex("#496066"),
        "ink": _hex("#F2F4EE"),
        "muted": _hex("#A8B8B4"),
        "card_bg": _hex("#222E32"),
        "code_bg": _hex("#12191C"),
        "code_fg": _hex("#EDF3F0"),
        "sub_bg": (0.05, 0.08, 0.09, 0.88),
        "sub_fg": _hex("#F8FAF5"),
        "dark": True,
        "grain_amp": 7.0,
    },
}

COLORS_LIGHT = {
    "ink": _hex("#1E2430"),
    "blue": _hex("#1D4ED8"),
    "amber": _hex("#C26A00"),
    "teal": _hex("#0F766E"),
    "coral": _hex("#BE123C"),
    "violet": _hex("#6D28D9"),
    "green": _hex("#15803D"),
    "gray": _hex("#4B5563"),
}

COLORS_DARK = {
    "ink": _hex("#F2F5FA"),
    "blue": _hex("#60A5FA"),
    "amber": _hex("#FBBF24"),
    "teal": _hex("#2DD4BF"),
    "coral": _hex("#FB7185"),
    "violet": _hex("#C084FC"),
    "green": _hex("#4ADE80"),
    "gray": _hex("#9CA3AF"),
}

FILLS_LIGHT = {
    "amber_soft": _hex("#FEF3C7"),
    "blue_soft": _hex("#DBEAFE"),
    "teal_soft": _hex("#CCFBF1"),
    "coral_soft": _hex("#FFE4E6"),
    "violet_soft": _hex("#EDE9FE"),
    "green_soft": _hex("#DCFCE7"),
    "cream": _hex("#FFFDF8"),
    "slate_soft": _hex("#E5E7EB"),
    "none": None,
}

FILLS_DARK = {
    "amber_soft": _hex("#3B2B10"),
    "blue_soft": _hex("#172C4F"),
    "teal_soft": _hex("#113537"),
    "coral_soft": _hex("#3F1A26"),
    "violet_soft": _hex("#2E1D4B"),
    "green_soft": _hex("#143524"),
    "cream": _hex("#233245"),
    "slate_soft": _hex("#26323A"),
    "none": None,
}

NOTE_COLORS = {
    "yellow": (_hex("#FEF08A"), _hex("#EAB308")),
    "pink": (_hex("#FECDD3"), _hex("#F43F5E")),
    "blue": (_hex("#BFDBFE"), _hex("#3B82F6")),
    "green": (_hex("#BBF7D0"), _hex("#22C55E")),
}


def get_color(name: str, theme: Dict[str, Any]) -> Tuple[float, float, float]:
    table = COLORS_DARK if theme["dark"] else COLORS_LIGHT
    return table.get(name, table["ink"])


def get_fill(name: str, theme: Dict[str, Any]) -> Optional[Tuple[float, float, float]]:
    if not name or name == "none":
        return None
    table = FILLS_DARK if theme["dark"] else FILLS_LIGHT
    return table.get(name, table["cream"])


# ---------------------------------------------------------------------------
# Easing & Deterministic Hashing
# ---------------------------------------------------------------------------

def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.45
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def _seed(*parts: Any) -> int:
    s = "|".join(str(p) for p in parts).encode("utf-8")
    return int(hashlib.md5(s).hexdigest()[:8], 16)


# ---------------------------------------------------------------------------
# Cached Textured Background Surfaces
# ---------------------------------------------------------------------------

_BG_CACHE: Dict[str, cairo.ImageSurface] = {}


def get_theme_bg(theme_name: str) -> cairo.ImageSurface:
    if theme_name in _BG_CACHE:
        return _BG_CACHE[theme_name]
    th = THEMES.get(theme_name, THEMES["paper"])
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)

    # Base fill
    ctx.set_source_rgb(*th["bg"])
    ctx.paint()

    # Radial warmth / glow
    if theme_name == "sunset_paper":
        pat = cairo.RadialGradient(W * 0.5, H * 0.40, 60, W * 0.5, H * 0.45, W * 0.68)
        pat.add_color_stop_rgba(0, 1.0, 0.98, 0.90, 0.55)
        pat.add_color_stop_rgba(1, 0.95, 0.80, 0.60, 0.25)
        ctx.set_source(pat)
        ctx.paint()
    elif theme_name == "blueprint":
        pat = cairo.RadialGradient(W * 0.5, H * 0.45, 80, W * 0.5, H * 0.5, W * 0.72)
        pat.add_color_stop_rgba(0, 0.22, 0.45, 0.75, 0.22)
        pat.add_color_stop_rgba(1, 0.03, 0.08, 0.16, 0.42)
        ctx.set_source(pat)
        ctx.paint()
    elif theme_name == "chalkboard":
        rng = random.Random(77)
        for _ in range(18):
            cx, cy = rng.uniform(0, W), rng.uniform(0, H)
            r = rng.uniform(90, 220)
            pat = cairo.RadialGradient(cx, cy, 5, cx, cy, r)
            pat.add_color_stop_rgba(0, 0.85, 0.90, 0.88, rng.uniform(0.015, 0.035))
            pat.add_color_stop_rgba(1, 0.85, 0.90, 0.88, 0.0)
            ctx.set_source(pat)
            ctx.paint()

    # Subtle drafting grid
    step = 32
    ctx.set_line_width(1.0)
    ctx.set_source_rgba(*th["grid_minor"], 0.60 if not th["dark"] else 0.48)
    for x in range(0, W, step):
        ctx.move_to(x + 0.5, 0)
        ctx.line_to(x + 0.5, H)
    for y in range(0, H, step):
        ctx.move_to(0, y + 0.5)
        ctx.line_to(W, y + 0.5)
    ctx.stroke()

    ctx.set_source_rgba(*th["grid_major"], 0.70 if not th["dark"] else 0.52)
    for x in range(0, W, step * 4):
        ctx.move_to(x + 0.5, 0)
        ctx.line_to(x + 0.5, H)
    for y in range(0, H, step * 4):
        ctx.move_to(0, y + 0.5)
        ctx.line_to(W, y + 0.5)
    ctx.stroke()

    # Notebook margin line on light paper themes
    if not th["dark"]:
        ctx.set_line_width(1.5)
        ctx.set_source_rgba(*th["margin"], 0.48)
        ctx.move_to(48, 0)
        ctx.line_to(48, H)
        ctx.stroke()
    else:
        # Blueprint registration border frame
        ctx.set_line_width(1.5)
        ctx.set_source_rgba(*th["grid_major"], 0.85)
        ctx.rectangle(20, 20, W - 40, H - 40)
        ctx.stroke()
        for cx, cy in [(20, 20), (W - 20, 20), (20, H - 20), (W - 20, H - 20)]:
            ctx.arc(cx, cy, 4, 0, math.tau)
            ctx.stroke()

    # Add subtle organic paper/chalk grain via NumPy
    surf.flush()
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4)).copy()
    nrng = np.random.default_rng(_seed("grain", theme_name))
    amp = th["grain_amp"]
    noise = nrng.normal(0, amp, (H // 2, W // 2, 1))
    noise_full = np.repeat(np.repeat(noise, 2, axis=0), 2, axis=1)
    for c in range(3):
        buf[:, :, c] = np.clip(buf[:, :, c].astype(np.float32) + noise_full[:, :, 0], 0, 255).astype(np.uint8)
    surf2 = cairo.ImageSurface.create_for_data(bytearray(buf.tobytes()), cairo.FORMAT_ARGB32, W, H)

    # Edge vignette
    vctx = cairo.Context(surf2)
    vig = cairo.RadialGradient(W / 2, H / 2, min(W, H) * 0.40, W / 2, H / 2, max(W, H) * 0.70)
    vig.add_color_stop_rgba(0, 0, 0, 0, 0.0)
    vig.add_color_stop_rgba(1, 0.08, 0.06, 0.04, 0.24 if not th["dark"] else 0.34)
    vctx.set_source(vig)
    vctx.paint()

    _BG_CACHE[theme_name] = surf2
    return surf2


# ---------------------------------------------------------------------------
# Hand-Drawn Sketch Primitives
# ---------------------------------------------------------------------------

def wobble_line(
    ctx: cairo.Context,
    x1: float, y1: float, x2: float, y2: float,
    seed: int = 1, amp: float = 1.6, frac: float = 1.0,
) -> None:
    if frac <= 0.0:
        return
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1.0:
        return
    steps = max(4, int(dist / 18))
    rng = random.Random(seed)
    nx, ny = -dy / dist, dx / dist
    pts = []
    max_i = max(1, int(math.ceil(steps * min(1.0, frac))))
    for i in range(steps + 1):
        u = i / steps
        jitter = 0.0 if (i == 0 or i == steps) else rng.uniform(-amp, amp)
        bow = math.sin(u * math.pi) * rng.uniform(-amp * 0.45, amp * 0.45)
        pts.append((x1 + dx * u + nx * (jitter + bow), y1 + dy * u + ny * (jitter + bow)))
    ctx.move_to(*pts[0])
    for i in range(1, min(len(pts), max_i + 1)):
        ctx.line_to(*pts[i])
    if frac < 1.0:
        # Interpolate final tip smoothly
        f_idx = frac * steps
        i0 = min(len(pts) - 2, int(f_idx))
        sub = f_idx - i0
        tx = pts[i0][0] + (pts[i0 + 1][0] - pts[i0][0]) * sub
        ty = pts[i0][1] + (pts[i0 + 1][1] - pts[i0][1]) * sub
        ctx.line_to(tx, ty)


def rounded_rect_path(ctx: cairo.Context, x: float, y: float, w: float, h: float, r: float = 12.0) -> None:
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def sketch_card(
    ctx: cairo.Context,
    x: float, y: float, w: float, h: float,
    stroke: Tuple[float, float, float],
    fill: Optional[Tuple[float, float, float]],
    seed: int = 1,
    lw: float = 2.6,
    r: float = 12.0,
    shadow: bool = True,
    alpha: float = 1.0,
) -> None:
    ctx.save()
    if shadow and fill is not None:
        rounded_rect_path(ctx, x + 4, y + 5, w, h, r)
        ctx.set_source_rgba(0.05, 0.05, 0.08, 0.16 * alpha)
        ctx.fill()
    if fill is not None:
        rounded_rect_path(ctx, x, y, w, h, r)
        ctx.set_source_rgba(*fill, 0.96 * alpha)
        ctx.fill()
    # Double-pass hand-drawn outline
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    rng = random.Random(seed)
    for pass_i in range(2):
        ox = rng.uniform(-1.1, 1.1) * pass_i
        oy = rng.uniform(-1.1, 1.1) * pass_i
        ctx.set_line_width(lw if pass_i == 0 else lw * 0.55)
        ctx.set_source_rgba(*stroke, (0.95 if pass_i == 0 else 0.42) * alpha)
        ctx.new_path()
        wobble_line(ctx, x + r + ox, y + oy, x + w - r + ox, y + oy, seed + pass_i * 11, 1.3)
        wobble_line(ctx, x + w + ox, y + r + oy, x + w + ox, y + h - r + oy, seed + 2 + pass_i * 11, 1.3)
        wobble_line(ctx, x + w - r + ox, y + h + oy, x + r + ox, y + h + oy, seed + 3 + pass_i * 11, 1.3)
        wobble_line(ctx, x + ox, y + h - r + oy, x + ox, y + r + oy, seed + 4 + pass_i * 11, 1.3)
        ctx.stroke()
        # Corners
        for cx, cy, a1, a2 in [
            (x + w - r + ox, y + r + oy, -math.pi / 2, 0),
            (x + w - r + ox, y + h - r + oy, 0, math.pi / 2),
            (x + r + ox, y + h - r + oy, math.pi / 2, math.pi),
            (x + r + ox, y + r + oy, math.pi, 3 * math.pi / 2),
        ]:
            ctx.new_path()
            ctx.arc(cx, cy, r, a1, a2)
            ctx.stroke()
    ctx.restore()


def draw_text_wrapped(
    ctx: cairo.Context,
    text: str,
    x: float, y: float, max_w: float,
    font_family: str = FONT_HAND,
    size: float = 22.0,
    color: Tuple[float, float, float] = (0.1, 0.1, 0.1),
    alpha: float = 1.0,
    align: str = "left",
    line_height: float = 1.24,
    bold: bool = False,
    max_lines: int = 8,
) -> float:
    ctx.save()
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    ctx.select_font_face(font_family, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    words = str(text).split()
    lines: List[str] = []
    cur = ""
    for w in words:
        cand = w if not cur else f"{cur} {w}"
        if ctx.text_extents(cand).width <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    # Shrink slightly if a single word overflows max_w
    ctx.set_source_rgba(*color, alpha)
    cy = y
    for line in lines:
        ext = ctx.text_extents(line)
        lx = x
        if align == "center":
            lx = x + (max_w - ext.width) / 2 - ext.x_bearing
        elif align == "right":
            lx = x + max_w - ext.width - ext.x_bearing
        ctx.move_to(lx, cy)
        ctx.show_text(line)
        cy += size * line_height
    ctx.restore()
    return cy


def fit_text_size(ctx: cairo.Context, text: str, max_w: float, font_family: str, start_size: float, min_size: float = 12.0, bold: bool = False) -> float:
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    ctx.select_font_face(font_family, cairo.FONT_SLANT_NORMAL, weight)
    sz = start_size
    while sz > min_size:
        ctx.set_font_size(sz)
        if ctx.text_extents(text).width <= max_w:
            return sz
        sz -= 1.0
    return min_size


# ---------------------------------------------------------------------------
# 26 Hand-Drawn Vector Icons
# ---------------------------------------------------------------------------

def draw_icon(ctx: cairo.Context, name: str, cx: float, cy: float, r: float, color: Tuple[float, float, float], alpha: float = 1.0) -> None:
    ctx.save()
    ctx.translate(cx, cy)
    ctx.set_source_rgba(*color, alpha)
    ctx.set_line_width(max(2.0, r * 0.14))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    if name == "gear":
        ctx.arc(0, 0, r * 0.42, 0, math.tau)
        ctx.stroke()
        for i in range(8):
            a = i * math.pi / 4
            ctx.move_to(math.cos(a) * r * 0.56, math.sin(a) * r * 0.56)
            ctx.line_to(math.cos(a) * r * 0.88, math.sin(a) * r * 0.88)
        ctx.stroke()
    elif name == "brain":
        ctx.arc(-r * 0.25, -r * 0.05, r * 0.42, math.pi * 0.4, math.pi * 1.65)
        ctx.stroke()
        ctx.arc(r * 0.25, -r * 0.05, r * 0.42, -math.pi * 0.65, math.pi * 0.6)
        ctx.stroke()
        ctx.move_to(0, -r * 0.46)
        ctx.line_to(0, r * 0.42)
        ctx.stroke()
    elif name == "code":
        ctx.move_to(-r * 0.35, -r * 0.35)
        ctx.line_to(-r * 0.72, 0)
        ctx.line_to(-r * 0.35, r * 0.35)
        ctx.move_to(r * 0.35, -r * 0.35)
        ctx.line_to(r * 0.72, 0)
        ctx.line_to(r * 0.35, r * 0.35)
        ctx.move_to(r * 0.15, -r * 0.45)
        ctx.line_to(-r * 0.15, r * 0.45)
        ctx.stroke()
    elif name == "doc" or name == "book":
        rounded_rect_path(ctx, -r * 0.52, -r * 0.65, r * 1.04, r * 1.3, 4)
        ctx.stroke()
        for yy in (-0.25, 0.05, 0.35):
            ctx.move_to(-r * 0.3, r * yy)
            ctx.line_to(r * 0.3, r * yy)
        ctx.stroke()
    elif name == "lock":
        rounded_rect_path(ctx, -r * 0.55, -r * 0.05, r * 1.1, r * 0.75, 5)
        ctx.stroke()
        ctx.arc(0, -r * 0.10, r * 0.34, math.pi, 0)
        ctx.stroke()
    elif name == "bolt" or name == "spark":
        ctx.move_to(r * 0.12, -r * 0.75)
        ctx.line_to(-r * 0.42, r * 0.08)
        ctx.line_to(r * 0.08, r * 0.08)
        ctx.line_to(-r * 0.14, r * 0.75)
        ctx.line_to(r * 0.44, -r * 0.08)
        ctx.line_to(-r * 0.06, -r * 0.08)
        ctx.close_path()
        ctx.stroke()
    elif name == "db":
        ctx.save()
        ctx.scale(1.0, 0.42)
        ctx.arc(0, -r * 1.05, r * 0.62, 0, math.tau)
        ctx.stroke()
        ctx.arc(0, r * 1.05, r * 0.62, 0, math.pi)
        ctx.stroke()
        ctx.restore()
        ctx.move_to(-r * 0.62, -r * 0.44)
        ctx.line_to(-r * 0.62, r * 0.44)
        ctx.move_to(r * 0.62, -r * 0.44)
        ctx.line_to(r * 0.62, r * 0.44)
        ctx.stroke()
    elif name == "bot":
        rounded_rect_path(ctx, -r * 0.58, -r * 0.36, r * 1.16, r * 0.90, 7)
        ctx.stroke()
        ctx.move_to(0, -r * 0.36)
        ctx.line_to(0, -r * 0.72)
        ctx.stroke()
        ctx.arc(0, -r * 0.78, r * 0.11, 0, math.tau)
        ctx.fill()
        ctx.arc(-r * 0.24, r * 0.04, r * 0.10, 0, math.tau)
        ctx.arc(r * 0.24, r * 0.04, r * 0.10, 0, math.tau)
        ctx.fill()
    elif name == "user":
        ctx.arc(0, -r * 0.28, r * 0.30, 0, math.tau)
        ctx.stroke()
        ctx.arc(0, r * 0.72, r * 0.58, math.pi * 1.12, math.pi * 1.88)
        ctx.stroke()
    elif name == "eye":
        ctx.move_to(-r * 0.78, 0)
        ctx.curve_to(-r * 0.35, -r * 0.62, r * 0.35, -r * 0.62, r * 0.78, 0)
        ctx.curve_to(r * 0.35, r * 0.62, -r * 0.35, r * 0.62, -r * 0.78, 0)
        ctx.stroke()
        ctx.arc(0, 0, r * 0.22, 0, math.tau)
        ctx.fill()
    elif name == "wrench":
        ctx.move_to(-r * 0.55, r * 0.55)
        ctx.line_to(r * 0.30, -r * 0.30)
        ctx.stroke()
        ctx.arc(r * 0.42, -r * 0.42, r * 0.28, math.pi * 0.25, math.pi * 1.75)
        ctx.stroke()
    elif name == "shield":
        ctx.move_to(0, -r * 0.72)
        ctx.line_to(r * 0.62, -r * 0.42)
        ctx.line_to(r * 0.50, r * 0.22)
        ctx.line_to(0, r * 0.72)
        ctx.line_to(-r * 0.50, r * 0.22)
        ctx.line_to(-r * 0.62, -r * 0.42)
        ctx.close_path()
        ctx.stroke()
        ctx.move_to(-r * 0.22, 0)
        ctx.line_to(-r * 0.04, r * 0.20)
        ctx.line_to(r * 0.28, -r * 0.18)
        ctx.stroke()
    elif name == "rocket":
        ctx.move_to(0, -r * 0.76)
        ctx.curve_to(r * 0.45, -r * 0.25, r * 0.42, r * 0.22, r * 0.26, r * 0.50)
        ctx.line_to(-r * 0.26, r * 0.50)
        ctx.curve_to(-r * 0.42, r * 0.22, -r * 0.45, -r * 0.25, 0, -r * 0.76)
        ctx.stroke()
        ctx.arc(0, -r * 0.05, r * 0.15, 0, math.tau)
        ctx.stroke()
        ctx.move_to(-r * 0.18, r * 0.55)
        ctx.line_to(0, r * 0.80)
        ctx.line_to(r * 0.18, r * 0.55)
        ctx.stroke()
    elif name == "tree":
        ctx.arc(0, -r * 0.46, r * 0.18, 0, math.tau)
        ctx.arc(-r * 0.45, r * 0.36, r * 0.18, 0, math.tau)
        ctx.arc(r * 0.45, r * 0.36, r * 0.18, 0, math.tau)
        ctx.stroke()
        ctx.move_to(0, -r * 0.28)
        ctx.line_to(-r * 0.35, r * 0.20)
        ctx.move_to(0, -r * 0.28)
        ctx.line_to(r * 0.35, r * 0.20)
        ctx.stroke()
    elif name == "stack" or name == "layers":
        for dy in (-0.42, 0.0, 0.42):
            ctx.move_to(-r * 0.62, r * dy)
            ctx.line_to(0, r * (dy - 0.18))
            ctx.line_to(r * 0.62, r * dy)
            ctx.line_to(0, r * (dy + 0.18))
            ctx.close_path()
            ctx.stroke()
    elif name == "clock":
        ctx.arc(0, 0, r * 0.64, 0, math.tau)
        ctx.stroke()
        ctx.move_to(0, 0)
        ctx.line_to(0, -r * 0.40)
        ctx.move_to(0, 0)
        ctx.line_to(r * 0.30, r * 0.14)
        ctx.stroke()
    elif name == "check":
        ctx.arc(0, 0, r * 0.64, 0, math.tau)
        ctx.stroke()
        ctx.move_to(-r * 0.28, r * 0.02)
        ctx.line_to(-r * 0.06, r * 0.26)
        ctx.line_to(r * 0.32, -r * 0.22)
        ctx.stroke()
    elif name == "warn":
        ctx.move_to(0, -r * 0.68)
        ctx.line_to(r * 0.70, r * 0.54)
        ctx.line_to(-r * 0.70, r * 0.54)
        ctx.close_path()
        ctx.stroke()
        ctx.move_to(0, -r * 0.20)
        ctx.line_to(0, r * 0.18)
        ctx.stroke()
        ctx.arc(0, r * 0.36, r * 0.06, 0, math.tau)
        ctx.fill()
    elif name == "search":
        ctx.arc(-r * 0.12, -r * 0.12, r * 0.45, 0, math.tau)
        ctx.stroke()
        ctx.move_to(r * 0.22, r * 0.22)
        ctx.line_to(r * 0.65, r * 0.65)
        ctx.stroke()
    elif name == "terminal":
        rounded_rect_path(ctx, -r * 0.70, -r * 0.52, r * 1.40, r * 1.04, 5)
        ctx.stroke()
        ctx.move_to(-r * 0.40, -r * 0.18)
        ctx.line_to(-r * 0.14, r * 0.02)
        ctx.line_to(-r * 0.40, r * 0.22)
        ctx.move_to(0, r * 0.22)
        ctx.line_to(r * 0.38, r * 0.22)
        ctx.stroke()
    elif name == "chip":
        rounded_rect_path(ctx, -r * 0.46, -r * 0.46, r * 0.92, r * 0.92, 5)
        ctx.stroke()
        for off in (-0.24, 0.0, 0.24):
            ctx.move_to(r * off, -r * 0.46)
            ctx.line_to(r * off, -r * 0.74)
            ctx.move_to(r * off, r * 0.46)
            ctx.line_to(r * off, r * 0.74)
            ctx.move_to(-r * 0.46, r * off)
            ctx.line_to(-r * 0.74, r * off)
            ctx.move_to(r * 0.46, r * off)
            ctx.line_to(r * 0.74, r * off)
        ctx.stroke()
    elif name == "loop":
        ctx.arc(0, 0, r * 0.55, 0.35, math.tau - 0.55)
        ctx.stroke()
        ax, ay = math.cos(math.tau - 0.55) * r * 0.55, math.sin(math.tau - 0.55) * r * 0.55
        ctx.move_to(ax - r * 0.20, ay - r * 0.06)
        ctx.line_to(ax, ay)
        ctx.line_to(ax - r * 0.02, ay - r * 0.24)
        ctx.stroke()
    elif name == "chat":
        rounded_rect_path(ctx, -r * 0.64, -r * 0.50, r * 1.28, r * 0.84, 9)
        ctx.stroke()
        ctx.move_to(-r * 0.24, r * 0.34)
        ctx.line_to(-r * 0.44, r * 0.64)
        ctx.line_to(r * 0.02, r * 0.34)
        ctx.stroke()
    else:
        ctx.arc(0, 0, r * 0.45, 0, math.tau)
        ctx.stroke()
    ctx.restore()


# ---------------------------------------------------------------------------
# Expressive Mascots: Sketch (coder buddy) & Nova (AI agent bot)
# ---------------------------------------------------------------------------

def draw_mascot(
    ctx: cairo.Context,
    el: Dict[str, Any],
    th: Dict[str, Any],
    t_local: float,
    prog: float,
    boil: int,
) -> None:
    cx = el.get("x", 0.12) * W
    cy = el.get("y", 0.62) * H
    scale = el.get("scale", 0.95) * (0.4 + 0.6 * ease_out_back(prog))
    who = el.get("who", "sketch")
    pose = el.get("pose", "explain")
    alpha = min(1.0, prog * 2.2)
    ink = th["ink"]
    blink = (int(t_local * 0.45 + cx * 0.01) % 7 == 0) and ((t_local % 1.0) < 0.14)
    bob = math.sin(t_local * 2.6 + cx * 0.01) * 3.5

    ctx.save()
    ctx.translate(cx, cy + bob)
    ctx.scale(scale, scale)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    # Subtle shadow oval beneath feet
    ctx.save()
    ctx.scale(1.0, 0.28)
    ctx.arc(0, 260, 44, 0, math.tau)
    ctx.set_source_rgba(0, 0, 0, 0.12 * alpha)
    ctx.fill()
    ctx.restore()

    if who == "nova":
        # Nova: cute rounded-square AI agent bot!
        teal = get_color("teal", th)
        amber = get_color("amber", th)
        body_fill = _hex("#1D3B49") if th["dark"] else _hex("#E6FFFA")
        # Antenna bob
        ctx.set_line_width(3.0)
        ctx.set_source_rgba(*ink, alpha)
        ctx.move_to(0, -48)
        ctx.line_to(math.sin(t_local * 3.2) * 5, -72)
        ctx.stroke()
        ctx.arc(math.sin(t_local * 3.2) * 5, -76, 7.5, 0, math.tau)
        ctx.set_source_rgba(*amber, alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(*ink, alpha)
        ctx.set_line_width(2.0)
        ctx.stroke()

        # Head / Screen
        sketch_card(ctx, -40, -48, 80, 62, ink, body_fill, seed=boil + 101, lw=3.0, r=18, shadow=False, alpha=alpha)
        rounded_rect_path(ctx, -31, -39, 62, 42, 11)
        ctx.set_source_rgba(*_hex("#0F172A"), 0.94 * alpha)
        ctx.fill()
        # Glowing eyes
        ctx.set_source_rgba(*_hex("#2DD4BF"), alpha)
        if blink:
            ctx.set_line_width(3.0)
            ctx.move_to(-20, -18); ctx.line_to(-8, -18)
            ctx.move_to(8, -18); ctx.line_to(20, -18)
            ctx.stroke()
        else:
            for ex in (-14, 14):
                ctx.arc(ex, -19, 6.2, 0, math.tau)
                ctx.fill()
        # Friendly mouth wave
        ctx.set_line_width(2.4)
        ctx.move_to(-10, -7)
        if pose == "warn":
            ctx.line_to(10, -7)
        else:
            ctx.curve_to(-4, -1, 4, -1, 10, -7)
        ctx.stroke()

        # Torso with tool belt badge
        sketch_card(ctx, -30, 18, 60, 44, ink, get_fill("teal_soft", th), seed=boil + 109, lw=2.8, r=12, shadow=False, alpha=alpha)
        ctx.set_source_rgba(*amber, alpha)
        ctx.rectangle(-30, 44, 60, 8)
        ctx.fill()
        ctx.set_source_rgba(*teal, alpha)
        ctx.arc(0, 32, 7, 0, math.tau)
        ctx.fill()

        # Floating Arms
        arm_wave = math.sin(t_local * 5.0) * 9 if pose in ("wave", "celebrate") else 0
        ctx.set_line_width(3.5)
        ctx.set_source_rgba(*ink, alpha)
        ctx.move_to(-32, 26)
        ctx.line_to(-52, 10 if pose == "celebrate" else 38)
        ctx.move_to(32, 26)
        if pose == "point":
            ctx.line_to(62, 12)
        elif pose == "wave":
            ctx.line_to(54, -8 + arm_wave)
        elif pose == "celebrate":
            ctx.line_to(52, 6 + arm_wave)
        elif pose == "think":
            ctx.line_to(44, -2)
        else:
            ctx.line_to(52, 34)
        ctx.stroke()
        # Hover thruster ring
        ctx.set_source_rgba(*teal, 0.55 * alpha)
        ctx.set_line_width(2.2)
        ctx.move_to(-18, 68); ctx.line_to(18, 68)
        ctx.stroke()
    else:
        # Sketch: friendly hand-drawn coder buddy with glasses & hoodie!
        blue = get_color("blue", th)
        amber = get_color("amber", th)
        skin = _hex("#FDE8D7")
        # Hair tuft
        face_ink = _hex("#1E2430")
        ctx.set_line_width(3.4)
        ctx.set_source_rgba(*ink, alpha)
        ctx.move_to(-16, -46); ctx.curve_to(-8, -64, 14, -62, 18, -44)
        ctx.stroke()
        # Head
        ctx.arc(0, -24, 28, 0, math.tau)
        ctx.set_source_rgba(*skin, alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(*(ink if not th["dark"] else _hex("#334155")), alpha)
        ctx.set_line_width(3.2)
        ctx.stroke()
        # Glasses (always crisp dark frames on warm skin!)
        ctx.set_source_rgba(*face_ink, alpha)
        ctx.set_line_width(2.5)
        ctx.arc(-10, -26, 8.5, 0, math.tau)
        ctx.arc(10, -26, 8.5, 0, math.tau)
        ctx.stroke()
        ctx.move_to(-1.5, -26); ctx.line_to(1.5, -26)
        ctx.stroke()
        # Eyes
        if blink:
            ctx.move_to(-14, -26); ctx.line_to(-6, -26)
            ctx.move_to(6, -26); ctx.line_to(14, -26)
            ctx.stroke()
        else:
            ctx.arc(-10, -26, 2.8, 0, math.tau)
            ctx.arc(10, -26, 2.8, 0, math.tau)
            ctx.fill()
        # Mouth
        ctx.new_path()
        ctx.set_source_rgba(*face_ink, alpha)
        if pose == "warn":
            ctx.arc(0, -9, 5, math.pi * 1.15, math.pi * 1.85)
        else:
            ctx.arc(0, -16, 8, 0.25, math.pi - 0.25)
        ctx.stroke()

        # Hoodie torso
        hoodie_fill = _hex("#2563EB") if not th["dark"] else _hex("#3B82F6")
        rounded_rect_path(ctx, -26, 6, 52, 46, 14)
        ctx.set_source_rgba(*hoodie_fill, 0.92 * alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(*ink, alpha)
        ctx.set_line_width(2.8)
        ctx.stroke()
        # Drawstrings
        ctx.set_source_rgba(1, 1, 1, 0.85 * alpha)
        ctx.set_line_width(2.0)
        ctx.move_to(-7, 10); ctx.line_to(-9, 26)
        ctx.move_to(7, 10); ctx.line_to(9, 26)
        ctx.stroke()

        # Legs
        ctx.set_source_rgba(*ink, alpha)
        ctx.set_line_width(3.6)
        ctx.move_to(-12, 52); ctx.line_to(-15, 72)
        ctx.move_to(12, 52); ctx.line_to(15, 72)
        ctx.stroke()

        # Arms + little amber pencil!
        arm_wave = math.sin(t_local * 5.0) * 8 if pose in ("wave", "celebrate") else 0
        ctx.move_to(-25, 18)
        ctx.line_to(-46, 0 if pose == "celebrate" else 34)
        ctx.move_to(25, 18)
        if pose in ("point", "explain"):
            px, py = 54, 4 + arm_wave * 0.3
            ctx.line_to(px, py)
            ctx.stroke()
            # Pencil
            ctx.set_source_rgba(*amber, alpha)
            ctx.set_line_width(4.5)
            ctx.move_to(px - 2, py + 4)
            ctx.line_to(px + 20, py - 18)
            ctx.stroke()
        elif pose == "wave":
            ctx.line_to(48, -14 + arm_wave)
            ctx.stroke()
        elif pose == "celebrate":
            ctx.line_to(46, -6 + arm_wave)
            ctx.stroke()
        elif pose == "think":
            ctx.line_to(30, -8)
            ctx.stroke()
        else:
            ctx.line_to(46, 32)
            ctx.stroke()

    # Optional Speech Bubble
    speech = el.get("speech", "")
    if speech and prog > 0.35:
        b_alpha = min(1.0, (prog - 0.35) / 0.4)
        on_right = cx < W * 0.72
        bw, bh = min(210, max(120, len(speech) * 8.5 + 26)), 54
        bx = 44 if on_right else -44 - bw
        by = -92
        sketch_card(ctx, bx, by, bw, bh, ink, th["card_bg"], seed=boil + 199, lw=2.2, r=14, shadow=True, alpha=b_alpha)
        ctx.select_font_face(FONT_HAND, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        draw_text_wrapped(
            ctx, speech, bx + 10, by + 23, bw - 20,
            FONT_HAND, 17.5, ink, alpha=b_alpha, align="center", line_height=1.15, max_lines=2,
        )
    ctx.restore()


# ---------------------------------------------------------------------------
# Code Syntax Highlighter (SparkScript + Python)
# ---------------------------------------------------------------------------

KW_SPARK = {
    "let", "fn", "return", "if", "else", "while", "for", "in",
    "true", "false", "null", "print", "and", "or", "not",
    "tool", "agent", "team", "run", "guard", "pipeline", "parallel",
    "def", "class", "import", "from", "match", "case", "try", "except", "self", "None", "True", "False",
}

TOKEN_RE = re.compile(r'(//.*|#.*|"[^"]*"|\'[^\']*\'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b)')


def draw_highlighted_line(ctx: cairo.Context, line: str, x: float, y: float, font_size: float, alpha: float) -> None:
    ctx.select_font_face(FONT_CODE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(font_size)
    pos = 0
    cx = x
    for m in TOKEN_RE.finditer(line):
        if m.start() > pos:
            plain = line[pos : m.start()]
            ctx.set_source_rgba(*_hex("#DCE6F2"), alpha)
            ctx.move_to(cx, y)
            ctx.show_text(plain)
            cx += ctx.text_extents(plain).x_advance
        tok = m.group(0)
        if tok.startswith("//") or tok.startswith("#"):
            col = _hex("#7E8DA3")
        elif tok[0] in "\"'":
            col = _hex("#7EE787")
        elif tok[0].isdigit():
            col = _hex("#F2CC60")
        elif tok in KW_SPARK:
            col = _hex("#D2A8FF")
        elif tok in ("OP_CONST", "OP_LOAD", "OP_STORE", "OP_ADD", "OP_SUB", "OP_MUL", "OP_DIV", "OP_EQ", "OP_LT", "OP_JUMP", "OP_JUMP_IF_FALSE", "OP_CALL", "OP_RETURN", "OP_PRINT", "OP_TOOL_CALL", "OP_AGENT_RUN", "OP_GUARD_CHECK", "OP_HALT"):
            col = _hex("#FF9B71")
        elif tok[:1].isupper():
            col = _hex("#79C0FF")
        else:
            col = _hex("#E6EDF5")
        ctx.set_source_rgba(*col, alpha)
        ctx.move_to(cx, y)
        ctx.show_text(tok)
        cx += ctx.text_extents(tok).x_advance
        pos = m.end()
    if pos < len(line):
        rest = line[pos:]
        ctx.set_source_rgba(*_hex("#DCE6F2"), alpha)
        ctx.move_to(cx, y)
        ctx.show_text(rest)


# ---------------------------------------------------------------------------
# Element Renderer Dispatch
# ---------------------------------------------------------------------------

def draw_element(
    ctx: cairo.Context,
    el: Dict[str, Any],
    th: Dict[str, Any],
    t_local: float,
    prog: float,
    boil: int,
    scene_seed: int,
) -> None:
    if prog <= 0.0:
        return
    et = el.get("type", "box")
    ep = ease_out_cubic(prog)
    alpha = min(1.0, prog * 1.9)
    col = get_color(el.get("color", "ink"), th)
    ink = th["ink"]
    eseed = _seed(scene_seed, et, el.get("text", el.get("label", el.get("title", ""))), el.get("x", 0), el.get("y", 0))

    # Optional entrance slide transform
    eff = el.get("effect", "draw")
    ctx.save()
    if eff == "slide_left":
        ctx.translate((1.0 - ep) * -60, 0)
    elif eff == "slide_right":
        ctx.translate((1.0 - ep) * 60, 0)
    elif eff == "shake" and prog < 0.7:
        ctx.translate(math.sin(t_local * 45) * (1 - prog) * 7, 0)

    if et == "title_card":
        kicker = el.get("kicker", "")
        title = el.get("title", "")
        subtitle = el.get("subtitle", "")
        accent = get_color(el.get("color", "amber"), th)
        # Decorative sketchbook frame
        sketch_card(ctx, 110, 125, W - 220, 415, accent, th["card_bg"], seed=eseed + boil, lw=3.8, r=20, shadow=True, alpha=alpha * 0.96)
        # Corner masking tape strips
        for tx, ty, ang in [(120, 118, -0.35), (W - 180, 122, 0.35)]:
            ctx.save()
            ctx.translate(tx + 30, ty + 10)
            ctx.rotate(ang)
            ctx.set_source_rgba(0.96, 0.85, 0.56, 0.72 * alpha)
            ctx.rectangle(-38, -11, 76, 22)
            ctx.fill()
            ctx.restore()
        # Kicker pill
        if kicker:
            ctx.select_font_face(FONT_HAND, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(24)
            kw = ctx.text_extents(kicker).width + 44
            sketch_card(ctx, (W - kw) / 2, 178, kw, 42, accent, get_fill("amber_soft", th) if not th["dark"] else _hex("#2E2616"), seed=eseed + 3, lw=2.2, r=20, shadow=False, alpha=alpha)
            draw_text_wrapped(ctx, kicker, (W - kw) / 2, 207, kw, FONT_HAND, 23, accent, alpha=alpha, align="center", bold=True, max_lines=1)
        # Main Title
        tsz = fit_text_size(ctx, title, W - 290, FONT_TITLE, 64, 34)
        draw_text_wrapped(ctx, title, 140, 315, W - 280, FONT_TITLE, tsz, ink, alpha=alpha, align="center", max_lines=2)
        # Animated underline swipe
        uw = (W - 480) * ep
        ctx.set_line_width(7.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*accent, 0.80 * alpha)
        ctx.new_path()
        wobble_line(ctx, (W - uw) / 2, 348, (W + uw) / 2, 348, eseed + boil, 2.2)
        ctx.stroke()
        # Subtitle
        if subtitle:
            ssz = fit_text_size(ctx, subtitle, W - 300, FONT_HAND, 34, 22)
            draw_text_wrapped(ctx, subtitle, 150, 412, W - 300, FONT_HAND, ssz, th["muted"], alpha=alpha, align="center", max_lines=2)

    elif et == "banner":
        text = el.get("text", "")
        sub = el.get("sub", "")
        bx = el.get("x", 0.5) * W
        by = el.get("y", 0.11) * H
        tsz = fit_text_size(ctx, text, 940, FONT_BRUSH, 46, 26)
        ctx.select_font_face(FONT_BRUSH, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(tsz)
        tw = ctx.text_extents(text).width
        # Highlighter streak behind banner
        hl_w = (tw + 38) * ep
        ctx.set_source_rgba(*col, 0.18 * alpha)
        rounded_rect_path(ctx, bx - (tw + 38) / 2, by - tsz * 0.65, hl_w, tsz * 0.85, 8)
        ctx.fill()
        draw_text_wrapped(ctx, text, bx - 480, by + 6, 960, FONT_BRUSH, tsz, ink, alpha=alpha, align="center", max_lines=1)
        if sub:
            draw_text_wrapped(ctx, sub, bx - 440, by + 35, 880, FONT_HAND, 21, col, alpha=alpha, align="center", max_lines=1)

    elif et == "box":
        x, y = el.get("x", 0.1) * W, el.get("y", 0.3) * H
        w, h = el.get("w", 0.18) * W, el.get("h", 0.15) * H
        fill = get_fill(el.get("fill", "cream"), th)
        sc = 0.86 + 0.14 * ease_out_back(prog)
        ctx.save()
        ctx.translate(x + w / 2, y + h / 2)
        ctx.scale(sc, sc)
        ctx.translate(-(x + w / 2), -(y + h / 2))
        sketch_card(ctx, x, y, w, h, col, fill, seed=eseed + boil, lw=2.8, r=14, shadow=True, alpha=alpha)
        icon = el.get("icon")
        label = el.get("label", "")
        sub = el.get("sub", "")
        if icon and (h < 95 or (w / max(1.0, h)) > 2.9):
            ir = min(18.0, h * 0.25)
            draw_icon(ctx, icon, x + 28, y + h / 2, ir, col, alpha)
            tx_x, tx_w = x + 50, w - 62
            ty = y + (h * 0.45 if sub else h * 0.58)
            lsz = fit_text_size(ctx, label, tx_w, FONT_HAND, 22, 14, bold=True)
            draw_text_wrapped(ctx, label, tx_x, ty, tx_w, FONT_HAND, lsz, ink, alpha=alpha, align="center", bold=True, max_lines=1)
            if sub:
                ssz = fit_text_size(ctx, sub, tx_w, FONT_HAND, 15.5, 11.5)
                sub_y = min(y + h - 10, ty + lsz * 0.96)
                draw_text_wrapped(ctx, sub, tx_x, sub_y, tx_w, FONT_HAND, ssz, th["muted"], alpha=alpha, align="center", max_lines=1)
        else:
            if icon:
                draw_icon(ctx, icon, x + w / 2, y + h * 0.27, min(w, h) * 0.17, col, alpha)
                ty = y + h * 0.58
            else:
                ty = y + (h * 0.45 if sub else h * 0.57)
            lsz = fit_text_size(ctx, label, w - 18, FONT_HAND, 23, 14, bold=True)
            draw_text_wrapped(ctx, label, x + 8, ty, w - 16, FONT_HAND, lsz, ink, alpha=alpha, align="center", bold=True, max_lines=2)
            if sub:
                ssz = fit_text_size(ctx, sub, w - 16, FONT_HAND, 16.0, 12.0)
                sub_y = min(y + h - 10, ty + lsz * 0.96)
                draw_text_wrapped(ctx, sub, x + 8, sub_y, w - 16, FONT_HAND, ssz, th["muted"], alpha=alpha, align="center", max_lines=1)
        ctx.restore()

    elif et == "arrow":
        x1, y1 = el.get("x1", 0.2) * W, el.get("y1", 0.4) * H
        x2, y2 = el.get("x2", 0.5) * W, el.get("y2", 0.4) * H
        style = el.get("style", "solid")
        ctx.set_source_rgba(*col, alpha)
        ctx.set_line_width(3.4)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if style == "dashed":
            ctx.set_dash([10, 7])
        if style == "curved":
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 48
            ctx.new_path()
            ctx.move_to(x1, y1)
            steps = 24
            pts = []
            for i in range(steps + 1):
                u = i / steps
                px = (1 - u) ** 2 * x1 + 2 * (1 - u) * u * mx + u ** 2 * x2
                py = (1 - u) ** 2 * y1 + 2 * (1 - u) * u * my + u ** 2 * y2
                pts.append((px, py))
            last = max(1, int(steps * ep))
            for i in range(1, last + 1):
                ctx.line_to(*pts[i])
            ctx.stroke()
            tx, ty = pts[last]
            ax, ay = pts[max(0, last - 1)]
        else:
            ctx.new_path()
            wobble_line(ctx, x1, y1, x2, y2, eseed + boil, 1.4, ep)
            ctx.stroke()
            tx, ty = x1 + (x2 - x1) * ep, y1 + (y2 - y1) * ep
            ax, ay = x1, y1
        ctx.set_dash([])
        # Arrowhead
        if ep > 0.2:
            ang = math.atan2(ty - ay, tx - ax)
            hl = 13.0
            ctx.new_path()
            ctx.move_to(tx - math.cos(ang - 0.45) * hl, ty - math.sin(ang - 0.45) * hl)
            ctx.line_to(tx, ty)
            ctx.line_to(tx - math.cos(ang + 0.45) * hl, ty - math.sin(ang + 0.45) * hl)
            ctx.stroke()
        # Traveling glowing data pulse
        if el.get("pulse", True) and prog >= 0.95:
            u = (t_local * 0.72 + (eseed % 10) * 0.1) % 1.0
            if style == "curved":
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 48
                px = (1 - u) ** 2 * x1 + 2 * (1 - u) * u * mx + u ** 2 * x2
                py = (1 - u) ** 2 * y1 + 2 * (1 - u) * u * my + u ** 2 * y2
            else:
                px = x1 + (x2 - x1) * u
                py = y1 + (y2 - y1) * u
            ctx.set_source_rgba(*col, 0.35)
            ctx.arc(px, py, 9.5, 0, math.tau)
            ctx.fill()
            ctx.set_source_rgba(1, 1, 1, 0.95)
            ctx.arc(px, py, 4.0, 0, math.tau)
            ctx.fill()
        lbl = el.get("label", "")
        if lbl and ep > 0.55:
            lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 - (36 if style == "curved" else 14)
            draw_text_wrapped(ctx, lbl, lx - 90, ly, 180, FONT_HAND, 17, col, alpha=min(1.0, (ep - 0.55) / 0.4), align="center", bold=True, max_lines=1)

    elif et == "code":
        x, y = el.get("x", 0.45) * W, el.get("y", 0.24) * H
        w, h = el.get("w", 0.48) * W, el.get("h", 0.46) * H
        title = el.get("title", "spark.spark")
        lines = el.get("lines", [])
        hl_lines = set(el.get("highlight_lines", []))
        sketch_card(ctx, x, y, w, h, ink if th["dark"] else _hex("#374151"), th["code_bg"], seed=eseed + boil, lw=2.8, r=12, shadow=True, alpha=alpha)
        # Window header bar
        rounded_rect_path(ctx, x + 2, y + 2, w - 4, 34, 10)
        ctx.set_source_rgba(1, 1, 1, 0.08 * alpha)
        ctx.fill()
        for i, dc in enumerate([_hex("#FF5F56"), _hex("#FFBD2E"), _hex("#27C93F")]):
            ctx.set_source_rgba(*dc, alpha)
            ctx.arc(x + 20 + i * 18, y + 19, 5.5, 0, math.tau)
            ctx.fill()
        draw_text_wrapped(ctx, title, x + 76, y + 25, w - 90, FONT_CODE, 15.5, _hex("#9CA3AF"), alpha=alpha, bold=True, max_lines=1)
        # Compute typing reveal
        n_lines = max(1, len(lines))
        max_len = max((len(l) for l in lines), default=20)
        fsz = min(20.0, max(12.5, min((w - 58) / (max_len * 0.56 + 1), (h - 52) / (n_lines * 1.38))))
        lh = fsz * 1.38
        total_chars = sum(len(l) + 1 for l in lines)
        shown_chars = int(total_chars * min(1.0, prog * 1.15)) if el.get("effect", "typewriter") == "typewriter" else total_chars
        cur_chars = 0
        cy = y + 48 + fsz
        for idx, line in enumerate(lines, 1):
            if cy > y + h - 8:
                break
            if idx in hl_lines:
                ctx.set_source_rgba(0.98, 0.80, 0.25, 0.16 * alpha)
                ctx.rectangle(x + 6, cy - fsz * 0.92, w - 12, lh)
                ctx.fill()
            # Line number
            ctx.select_font_face(FONT_CODE, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(fsz * 0.82)
            ctx.set_source_rgba(0.45, 0.52, 0.62, 0.78 * alpha)
            ctx.move_to(x + 12, cy)
            ctx.show_text(f"{idx:2d}")
            rem = shown_chars - cur_chars
            if rem <= 0:
                break
            part = line[:rem]
            draw_highlighted_line(ctx, part, x + 42, cy, fsz, alpha)
            if 0 < rem <= len(line) and (int(t_local * 4) % 2 == 0):
                ctx.set_font_size(fsz)
                cx_pos = x + 42 + ctx.text_extents(part).x_advance + 2
                ctx.set_source_rgba(*_hex("#38BDF8"), alpha)
                ctx.rectangle(cx_pos, cy - fsz * 0.8, 3, fsz * 0.95)
                ctx.fill()
            cur_chars += len(line) + 1
            cy += lh

    elif et == "note":
        x, y = el.get("x", 0.72) * W, el.get("y", 0.58) * H
        w = el.get("w", 0.22) * W
        text = el.get("text", "")
        h = max(86, min(155, (len(text) / max(10, w / 9.5) + 1.5) * 26 + 24))
        ang = math.radians(el.get("angle", -3))
        nfill, nedge = NOTE_COLORS.get(el.get("color", "yellow"), NOTE_COLORS["yellow"])
        sc = 0.7 + 0.3 * ease_out_back(prog)
        ctx.save()
        ctx.translate(x + w / 2, y + h / 2)
        ctx.rotate(ang)
        ctx.scale(sc, sc)
        # Shadow
        ctx.set_source_rgba(0, 0, 0, 0.18 * alpha)
        ctx.rectangle(-w / 2 + 5, -h / 2 + 6, w, h)
        ctx.fill()
        # Sticky paper
        ctx.set_source_rgba(*nfill, 0.98 * alpha)
        ctx.rectangle(-w / 2, -h / 2, w, h)
        ctx.fill()
        ctx.set_source_rgba(*nedge, 0.65 * alpha)
        ctx.set_line_width(2.0)
        ctx.rectangle(-w / 2, -h / 2, w, h)
        ctx.stroke()
        # Masking tape
        ctx.set_source_rgba(1, 1, 1, 0.58 * alpha)
        ctx.rectangle(-28, -h / 2 - 9, 56, 18)
        ctx.fill()
        draw_text_wrapped(ctx, text, -w / 2 + 12, -h / 2 + 30, w - 24, FONT_SKETCH, 17.5, _hex("#1F2937"), alpha=alpha, align="center", line_height=1.22, max_lines=5)
        ctx.restore()

    elif et == "bullets":
        x, y = el.get("x", 0.06) * W, el.get("y", 0.25) * H
        w = el.get("w", 0.40) * W
        title = el.get("title", "")
        items = el.get("items", [])
        row_step = 36
        h = 54 + len(items) * row_step
        sketch_card(ctx, x, y, w, h, col, th["card_bg"], seed=eseed + boil, lw=2.6, r=14, shadow=True, alpha=alpha)
        if title:
            draw_text_wrapped(ctx, title, x + 20, y + 34, w - 36, FONT_BRUSH, 26, col, alpha=alpha, max_lines=1)
            ctx.set_line_width(2.0)
            ctx.set_source_rgba(*col, 0.45 * alpha)
            ctx.new_path()
            wobble_line(ctx, x + 18, y + 43, x + w - 18, y + 43, eseed + 5, 1.0, ep)
            ctx.stroke()
        cy = y + 69
        for i, item in enumerate(items):
            ip = max(0.0, min(1.0, (prog * 1.4) - i * 0.14))
            if ip <= 0:
                continue
            ia = min(1.0, ip * 2.0)
            ctx.set_source_rgba(*col, ia)
            ctx.arc(x + 28, cy - 5, 5.0, 0, math.tau)
            ctx.fill()
            draw_text_wrapped(ctx, item, x + 44, cy, w - 58, FONT_HAND, 19.5, ink, alpha=ia, max_lines=2, line_height=1.08)
            cy += row_step

    elif et == "mascot":
        draw_mascot(ctx, el, th, t_local, prog, boil)

    elif et == "tree":
        nodes = el.get("nodes", [])
        edges = el.get("edges", [])
        nmap = {n["id"]: n for n in nodes}
        # Draw edges first
        ctx.set_line_width(3.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i, (a, b) in enumerate(edges):
            if a in nmap and b in nmap:
                ep_e = max(0.0, min(1.0, prog * 1.4 - i * 0.08))
                if ep_e <= 0:
                    continue
                na, nb = nmap[a], nmap[b]
                ctx.set_source_rgba(*th["muted"], min(1.0, ep_e * 2.0))
                ctx.new_path()
                wobble_line(ctx, na["x"] * W, na["y"] * H, nb["x"] * W, nb["y"] * H, eseed + i + boil, 1.3, ep_e)
                ctx.stroke()
        # Draw nodes
        for i, n in enumerate(nodes):
            np_ = max(0.0, min(1.0, prog * 1.4 - i * 0.09))
            if np_ <= 0:
                continue
            sc = 0.4 + 0.6 * ease_out_back(np_)
            nx, ny = n["x"] * W, n["y"] * H
            nc = get_color(n.get("color", "blue"), th)
            nfill = get_fill(n.get("color", "blue") + "_soft", th) or th["card_bg"]
            lbl = str(n.get("label", ""))
            rad = max(28, min(46, 18 + len(lbl) * 5.0))
            ctx.save()
            ctx.translate(nx, ny)
            ctx.scale(sc, sc)
            ctx.arc(3, 4, rad, 0, math.tau)
            ctx.set_source_rgba(0, 0, 0, 0.16)
            ctx.fill()
            ctx.arc(0, 0, rad, 0, math.tau)
            ctx.set_source_rgba(*nfill, 0.98)
            ctx.fill_preserve()
            ctx.set_source_rgba(*nc, 0.98)
            ctx.set_line_width(3.0)
            ctx.stroke()
            fsz = fit_text_size(ctx, lbl, rad * 1.75, FONT_CODE, 22, 13, bold=True)
            draw_text_wrapped(ctx, lbl, -rad, fsz * 0.34, rad * 2, FONT_CODE, fsz, ink, align="center", bold=True, max_lines=1)
            ctx.restore()

    elif et == "timeline":
        steps = el.get("steps", [])
        x, y = el.get("x", 0.06) * W, el.get("y", 0.38) * H
        w = el.get("w", 0.88) * W
        n = max(1, len(steps))
        gap = 26
        bw = (w - gap * (n - 1)) / n
        bh = 98
        for i, st in enumerate(steps):
            sp = max(0.0, min(1.0, prog * 1.4 - i * 0.12))
            if sp <= 0:
                continue
            sx = x + i * (bw + gap)
            sc = get_color(st.get("color", "blue"), th)
            sf = get_fill(st.get("color", "blue") + "_soft", th) or th["card_bg"]
            s_alpha = min(1.0, sp * 2.0)
            sketch_card(ctx, sx, y, bw, bh, sc, sf, seed=eseed + i + boil, lw=2.6, r=12, shadow=True, alpha=s_alpha)
            lsz = fit_text_size(ctx, st.get("label", ""), bw - 14, FONT_HAND, 22, 14, bold=True)
            draw_text_wrapped(ctx, st.get("label", ""), sx + 6, y + 42, bw - 12, FONT_HAND, lsz, ink, alpha=s_alpha, align="center", bold=True, max_lines=2)
            if st.get("sub"):
                ssz = fit_text_size(ctx, st["sub"], bw - 12, FONT_HAND, 16, 11.5)
                draw_text_wrapped(ctx, st["sub"], sx + 6, y + 72, bw - 12, FONT_HAND, ssz, sc, alpha=s_alpha, align="center", max_lines=1)
            if i < n - 1 and sp > 0.3:
                ax1, ax2 = sx + bw + 2, sx + bw + gap - 2
                ay = y + bh / 2
                ctx.set_source_rgba(*ink, s_alpha)
                ctx.set_line_width(2.8)
                ctx.new_path()
                ctx.move_to(ax1, ay); ctx.line_to(ax2, ay)
                ctx.move_to(ax2 - 7, ay - 6); ctx.line_to(ax2, ay); ctx.line_to(ax2 - 7, ay + 6)
                ctx.stroke()

    elif et == "tokens":
        items = el.get("items", [])
        x, y = el.get("x", 0.08) * W, el.get("y", 0.42) * H
        w = el.get("w", 0.84) * W
        n = max(1, len(items))
        gap = 12
        pw = min(132, (w - gap * (n - 1)) / n)
        total_w = n * pw + (n - 1) * gap
        sx0 = x + (w - total_w) / 2
        for i, tok in enumerate(items):
            tp = max(0.0, min(1.0, prog * 1.5 - i * 0.10))
            if tp <= 0:
                continue
            sc = 0.5 + 0.5 * ease_out_back(tp)
            tc = get_color(tok.get("color", "blue"), th)
            tf = get_fill(tok.get("color", "blue") + "_soft", th) or th["card_bg"]
            px = sx0 + i * (pw + gap)
            ctx.save()
            ctx.translate(px + pw / 2, y + 38)
            ctx.scale(sc, sc)
            sketch_card(ctx, -pw / 2, -38, pw, 76, tc, tf, seed=eseed + i + boil, lw=2.4, r=12, shadow=True, alpha=min(1.0, tp * 2.0))
            draw_text_wrapped(ctx, tok.get("kind", ""), -pw / 2 + 4, -14, pw - 8, FONT_CODE, 13.5, tc, align="center", bold=True, max_lines=1)
            vsz = fit_text_size(ctx, str(tok.get("val", "")), pw - 12, FONT_CODE, 23, 13, bold=True)
            draw_text_wrapped(ctx, str(tok.get("val", "")), -pw / 2 + 4, 20, pw - 8, FONT_CODE, vsz, ink, align="center", bold=True, max_lines=1)
            ctx.restore()

    elif et == "stack":
        x, y = el.get("x", 0.68) * W, el.get("y", 0.24) * H
        w, h = el.get("w", 0.24) * W, el.get("h", 0.46) * H
        title = el.get("title", "Stack")
        items = el.get("items", [])
        sketch_card(ctx, x, y, w, h, col, th["card_bg"], seed=eseed + boil, lw=2.6, r=12, shadow=True, alpha=alpha)
        draw_text_wrapped(ctx, title, x + 8, y + 32, w - 16, FONT_BRUSH, 24, col, alpha=alpha, align="center", max_lines=1)
        slot_area = h - 54
        n = max(1, len(items))
        sh = min(48, (slot_area - (n - 1) * 8) / n)
        for i, item in enumerate(items):
            ip = max(0.0, min(1.0, prog * 1.4 - i * 0.14))
            if ip <= 0:
                continue
            slide = (1 - ease_out_cubic(ip)) * 28
            sy = y + h - 14 - (i + 1) * sh - i * 8 - slide
            sketch_card(ctx, x + 14, sy, w - 28, sh, col, get_fill("teal_soft", th) if i == len(items) - 1 else get_fill("blue_soft", th), seed=eseed + i, lw=2.0, r=8, shadow=False, alpha=min(1.0, ip * 2.0))
            isz = fit_text_size(ctx, str(item), w - 40, FONT_CODE, 19, 12, bold=True)
            draw_text_wrapped(ctx, str(item), x + 18, sy + sh * 0.64, w - 36, FONT_CODE, isz, ink, alpha=min(1.0, ip * 2.0), align="center", bold=True, max_lines=1)

    elif et == "bars":
        x, y = el.get("x", 0.14) * W, el.get("y", 0.26) * H
        w, h = el.get("w", 0.72) * W, el.get("h", 0.44) * H
        title = el.get("title", "")
        items = el.get("items", [])
        sketch_card(ctx, x, y, w, h, col, th["card_bg"], seed=eseed + boil, lw=2.6, r=14, shadow=True, alpha=alpha)
        if title:
            draw_text_wrapped(ctx, title, x + 22, y + 36, w - 44, FONT_BRUSH, 27, ink, alpha=alpha, max_lines=1)
        n = max(1, len(items))
        top_y = y + 60
        row_h = (h - 78) / n
        lbl_w = min(210, w * 0.30)
        bar_max_w = w - lbl_w - 115
        for i, it in enumerate(items):
            bp = ease_out_cubic(max(0.0, min(1.0, prog * 1.3 - i * 0.12)))
            ry = top_y + i * row_h + row_h * 0.18
            bh = min(38, row_h * 0.62)
            bc = get_color(it.get("color", "teal"), th)
            val = max(0.05, min(1.0, float(it.get("value", 0.5))))
            lsz = fit_text_size(ctx, it.get("label", ""), lbl_w - 16, FONT_HAND, 21, 13, bold=True)
            draw_text_wrapped(ctx, it.get("label", ""), x + 18, ry + bh * 0.68, lbl_w - 16, FONT_HAND, lsz, ink, alpha=alpha, align="right", bold=True, max_lines=1)
            bw = bar_max_w * val * bp
            bx = x + lbl_w + 16
            rounded_rect_path(ctx, bx, ry, max(8, bw), bh, 8)
            ctx.set_source_rgba(*bc, 0.88 * alpha)
            ctx.fill_preserve()
            ctx.set_source_rgba(*ink, 0.85 * alpha)
            ctx.set_line_width(2.0)
            ctx.stroke()
            # Diagonal sketch hatching inside bar
            ctx.save()
            rounded_rect_path(ctx, bx, ry, max(8, bw), bh, 8)
            ctx.clip()
            ctx.set_source_rgba(1, 1, 1, 0.22 * alpha)
            ctx.set_line_width(1.6)
            for hx in range(int(bx - bh), int(bx + bw + bh), 14):
                ctx.move_to(hx, ry + bh)
                ctx.line_to(hx + bh * 0.7, ry)
            ctx.stroke()
            ctx.restore()
            vt = it.get("val_text", f"{int(val * 100)}%")
            draw_text_wrapped(ctx, vt, bx + bw + 12, ry + bh * 0.68, 86, FONT_CODE, 19, bc, alpha=bp * alpha, bold=True, max_lines=1)

    elif et == "badge":
        text = el.get("text", "")
        bx, by = el.get("x", 0.5) * W, el.get("y", 0.73) * H
        sc = 0.55 + 0.45 * ease_out_back(prog)
        ctx.select_font_face(FONT_HAND, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        fsz = fit_text_size(ctx, text, 940, FONT_HAND, 25, 16, bold=True)
        ctx.set_font_size(fsz)
        bw = ctx.text_extents(text).width + 46
        bh = 44
        ctx.save()
        ctx.translate(bx, by)
        ctx.scale(sc, sc)
        sketch_card(ctx, -bw / 2, -bh / 2, bw, bh, col, get_fill(el.get("color", "amber") + "_soft", th) or th["card_bg"], seed=eseed + boil, lw=2.8, r=22, shadow=True, alpha=alpha)
        draw_text_wrapped(ctx, text, -bw / 2 + 12, fsz * 0.34, bw - 24, FONT_HAND, fsz, col, alpha=alpha, align="center", bold=True, max_lines=1)
        ctx.restore()
        # Sparkle burst when badge pops in!
        if 0.08 < prog < 0.85:
            p = (prog - 0.08) / 0.77
            for k in range(8):
                a = k * math.tau / 8 + 0.25
                dist = bw * 0.45 + 14 + p * 36
                sx = bx + math.cos(a) * dist
                sy = by + math.sin(a) * (26 + p * 22)
                sr = (1 - p) * 6.5
                ctx.set_source_rgba(*col, (1 - p) * 0.9)
                ctx.arc(sx, sy, sr, 0, math.tau)
                ctx.fill()

    ctx.restore()


# ---------------------------------------------------------------------------
# Frame Chrome: Chapter Ribbon, Progress Bar, Subtitles, Ambient Motes
# ---------------------------------------------------------------------------

def draw_ambient_motes(ctx: cairo.Context, t: float, th: Dict[str, Any]) -> None:
    rng = random.Random(303)
    col = _hex("#FDE68A") if th["dark"] else _hex("#D97706")
    for i in range(14):
        bx = rng.uniform(40, W - 40)
        by = rng.uniform(40, H - 140)
        spd = rng.uniform(0.2, 0.55)
        r = rng.uniform(1.8, 3.6)
        px = (bx + math.sin(t * spd + i) * 26) % W
        py = (by - t * spd * 14) % (H - 120)
        al = (0.14 if th["dark"] else 0.09) * (0.6 + 0.4 * math.sin(t * 2 + i))
        ctx.set_source_rgba(*col, al)
        ctx.arc(px, py, r, 0, math.tau)
        ctx.fill()


def draw_chrome(
    ctx: cairo.Context,
    ch_num: int,
    ch_title: str,
    movie_progress: float,
    subtitle_text: str,
    th: Dict[str, Any],
) -> None:
    # Subtle top-right chapter pill
    label = f"CH {ch_num:02d}  •  {ch_title}"
    ctx.select_font_face(FONT_HAND, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(16.5)
    lw = min(310, ctx.text_extents(label).width + 28)
    rx = W - lw - 24
    ry = 18
    rounded_rect_path(ctx, rx, ry, lw, 30, 14)
    ctx.set_source_rgba(*(th["card_bg"]), 0.78)
    ctx.fill_preserve()
    ctx.set_source_rgba(*th["muted"], 0.45)
    ctx.set_line_width(1.6)
    ctx.stroke()
    draw_text_wrapped(ctx, label, rx + 8, ry + 20, lw - 16, FONT_HAND, 15.5, th["muted"], alpha=0.92, align="center", bold=True, max_lines=1)

    # Top hairline progress bar across entire 1-hour movie
    ctx.set_source_rgba(*get_color("amber", th), 0.78)
    ctx.rectangle(0, 0, W * max(0.0, min(1.0, movie_progress)), 4)
    ctx.fill()

    # Crisp Sketchbook Subtitle Bar (y = 0.82..0.955)
    if subtitle_text:
        ctx.select_font_face(FONT_HAND, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        fsz = 25.0
        ctx.set_font_size(fsz)
        max_sub_w = W - 150
        words = subtitle_text.split()
        lines = []
        cur = ""
        for wd in words:
            cand = wd if not cur else f"{cur} {wd}"
            if ctx.text_extents(cand).width <= max_sub_w or not cur:
                cur = cand
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        lines = lines[:2]
        line_widths = [ctx.text_extents(ln).width for ln in lines]
        box_w = min(W - 90, max(line_widths) + 46)
        box_h = 22 + len(lines) * 32
        bx = (W - box_w) / 2
        by = H - 24 - box_h
        rounded_rect_path(ctx, bx, by, box_w, box_h, 14)
        ctx.set_source_rgba(*th["sub_bg"])
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.16)
        ctx.set_line_width(1.6)
        ctx.stroke()
        ctx.set_source_rgba(*th["sub_fg"], 1.0)
        sy = by + 31
        for ln, lw_ in zip(lines, line_widths):
            ctx.move_to((W - lw_) / 2, sy)
            ctx.show_text(ln)
            sy += 32


# ---------------------------------------------------------------------------
# Cinematic Transitions
# ---------------------------------------------------------------------------

def apply_transition(
    dst_ctx: cairo.Context,
    prev_surf: Optional[cairo.ImageSurface],
    curr_surf: cairo.ImageSurface,
    kind: str,
    p: float,
) -> None:
    p = max(0.0, min(1.0, p))
    e = ease_out_cubic(p)
    if prev_surf is None or p >= 1.0:
        dst_ctx.set_source_surface(curr_surf, 0, 0)
        dst_ctx.paint()
        return

    if kind == "page_turn":
        dst_ctx.set_source_surface(curr_surf, 0, 0)
        dst_ctx.paint()
        cut = W * (1.0 - e)
        dst_ctx.save()
        dst_ctx.rectangle(0, 0, cut, H)
        dst_ctx.clip()
        dst_ctx.set_source_surface(prev_surf, 0, 0)
        dst_ctx.paint()
        dst_ctx.restore()
        # Soft page fold shadow strip
        grad = cairo.LinearGradient(cut - 18, 0, cut + 42, 0)
        grad.add_color_stop_rgba(0, 0, 0, 0, 0.0)
        grad.add_color_stop_rgba(0.32, 0, 0, 0, 0.36)
        grad.add_color_stop_rgba(0.35, 1, 0.98, 0.92, 0.25)
        grad.add_color_stop_rgba(1, 0, 0, 0, 0.0)
        dst_ctx.set_source(grad)
        dst_ctx.rectangle(cut - 18, 0, 60, H)
        dst_ctx.fill()
    elif kind == "whoosh":
        ox = W * e
        dst_ctx.set_source_surface(prev_surf, -ox, 0)
        dst_ctx.paint()
        dst_ctx.set_source_surface(curr_surf, W - ox, 0)
        dst_ctx.paint()
    elif kind == "iris":
        dst_ctx.set_source_surface(prev_surf, 0, 0)
        dst_ctx.paint()
        dst_ctx.save()
        rad = math.hypot(W, H) * 0.56 * e
        dst_ctx.arc(W / 2, H / 2, max(1, rad), 0, math.tau)
        dst_ctx.clip()
        dst_ctx.set_source_surface(curr_surf, 0, 0)
        dst_ctx.paint()
        dst_ctx.restore()
    elif kind == "eraser":
        dst_ctx.set_source_surface(prev_surf, 0, 0)
        dst_ctx.paint()
        edge = (W + 300) * e - 150
        dst_ctx.save()
        dst_ctx.move_to(0, 0)
        dst_ctx.line_to(edge + 160, 0)
        dst_ctx.line_to(edge - 80, H)
        dst_ctx.line_to(0, H)
        dst_ctx.close_path()
        dst_ctx.clip()
        dst_ctx.set_source_surface(curr_surf, 0, 0)
        dst_ctx.paint()
        dst_ctx.restore()
    else:  # fade
        dst_ctx.set_source_surface(prev_surf, 0, 0)
        dst_ctx.paint()
        dst_ctx.set_source_surface(curr_surf, 0, 0)
        dst_ctx.paint_with_alpha(e)


def compute_camera(camera: str, frac: float) -> Tuple[float, float, float]:
    """Return (scale, tx, ty) for subtle Ken Burns motion."""
    f = ease_out_cubic(min(1.0, max(0.0, frac)))
    if camera == "zoom_in":
        return 1.0 + 0.032 * f, 0.0, -4.0 * f
    elif camera == "zoom_out":
        return 1.035 - 0.035 * f, 0.0, 0.0
    elif camera == "pan_right":
        return 1.028, 12.0 - 24.0 * f, 0.0
    elif camera == "pan_left":
        return 1.028, -12.0 + 24.0 * f, 0.0
    return 1.0, 0.0, 0.0


def render_scene_frame(
    surface: cairo.ImageSurface,
    scene: Dict[str, Any],
    t_local: float,
    scene_dur: float,
    ch_num: int,
    ch_title: str,
    movie_progress: float,
    subtitle_text: str,
) -> None:
    ctx = cairo.Context(surface)
    theme_name = scene.get("theme", "paper")
    th = THEMES.get(theme_name, THEMES["paper"])
    bg = get_theme_bg(theme_name)
    boil = int(t_local * 2.5) % 3
    s_seed = _seed(scene.get("id", "sc"))

    # Background
    ctx.set_source_surface(bg, 0, 0)
    ctx.paint()

    # Ambient dust/ink motes
    draw_ambient_motes(ctx, t_local, th)

    # Apply subtle Ken Burns camera ONLY to scene artwork (not subtitle bar!)
    scale, tx, ty = compute_camera(scene.get("camera", "static"), t_local / max(1.0, scene_dur))
    ctx.save()
    ctx.translate(W / 2 + tx, H * 0.44 + ty)
    ctx.scale(scale, scale)
    ctx.translate(-W / 2, -H * 0.44)

    elements = scene.get("elements", [])
    ordered = [el for el in elements if el.get("type") != "mascot"] + [el for el in elements if el.get("type") == "mascot"]
    for el in ordered:
        af = float(el.get("at_frac", 0.05))
        t_start = af * max(1.0, scene_dur * 0.90)
        anim_dur = 2.6 if el.get("type") == "code" else (1.1 if el.get("type") in ("timeline", "bullets", "tree", "bars") else 0.75)
        prog = (t_local - t_start) / anim_dur
        if prog > 0.0:
            draw_element(ctx, el, th, t_local, min(1.0, prog), boil, s_seed)
    ctx.restore()

    # Static crisp chrome & bottom subtitle card
    draw_chrome(ctx, ch_num, ch_title, movie_progress, subtitle_text, th)
