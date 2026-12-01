"""Shared look for the profile SVGs: palette, embedded fonts, card frame, effects.

Every SVG embeds its own font subsets (base64 woff2) because GitHub shows
README images through <img>, which cannot load outside files.
"""
import base64
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "fonts"))

# ── palette ────────────────────────────────────────────────────────────────
BG = "#0D0B18"
PANEL = "#151027"
PANEL2 = "#1B1433"
EDGE = "#2C2150"
PINK = "#FF4FA3"
HOT = "#FF2E88"
PURPLE = "#9B4DFF"
CYAN = "#22D3EE"
SUN = "#FFC857"
ORANGE = "#FF8A3D"
TEXT = "#F4E9FF"
DIM = "#A99BC9"
MUTED = "#6E6191"

DISPLAY = "'Orb','Arial Black',Impact,sans-serif"
MONO = "'SMono',Consolas,'Courier New',monospace"

_FONTS = {
    "orb900": ("Orb", 900, "orbitron-900.woff2"),
    "orb700": ("Orb", 700, "orbitron-700.woff2"),
    "mono400": ("SMono", 400, "spacemono-400.woff2"),
    "mono700": ("SMono", 700, "spacemono-700.woff2"),
}


def font_css(*keys):
    keys = keys or tuple(_FONTS)
    out = []
    for k in keys:
        fam, w, fn = _FONTS[k]
        with open(os.path.join(FONT_DIR, fn), "rb") as fh:
            b = base64.b64encode(fh.read()).decode()
        out.append(
            f"@font-face{{font-family:'{fam}';font-weight:{w};"
            f"src:url(data:font/woff2;base64,{b}) format('woff2');}}"
        )
    return "".join(out)


def esc(s):
    return (
        str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    )


def svg_open(w, h, label, fonts=(), extra_css=""):
    css = font_css(*fonts) if fonts else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">'
        f"<style>{css}"
        f".d{{font-family:{DISPLAY};}}.m{{font-family:{MONO};}}{extra_css}</style>"
    )


def neon_defs(uid, accent=PINK, accent2=PURPLE):
    """Gradients and filters shared by the card-style SVGs (ids prefixed by uid)."""
    return f"""
<linearGradient id="{uid}Edge" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="{accent}"/><stop offset=".5" stop-color="{accent2}"/><stop offset="1" stop-color="{accent}"/>
  <animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0;-1 0" dur="6s" repeatCount="indefinite"/>
</linearGradient>
<linearGradient id="{uid}Shine" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".10"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
</linearGradient>
<linearGradient id="{uid}Panel" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="{PANEL2}"/><stop offset="1" stop-color="{PANEL}"/>
</linearGradient>
<filter id="{uid}Glow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="2.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="{uid}Soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>
<pattern id="{uid}Scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#fff" opacity=".025"/></pattern>
"""


def frame(uid, w, h, r=14, pulse="3.2s", begin="0s"):
    """Dark panel with a pulsing neon border and scanlines."""
    return f"""
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}Panel)" stroke="{EDGE}" stroke-width="2"/>
<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}Scan)"/>
<rect x="1.5" y="1.5" width="{w-3}" height="{h-3}" rx="{r}" fill="none" stroke="url(#{uid}Edge)" stroke-width="1.6">
  <animate attributeName="opacity" values=".35;1;.35" dur="{pulse}" begin="{begin}" repeatCount="indefinite"/>
</rect>"""


def shine(uid, w, h, dur="7s", begin="0s"):
    """A soft light bar that sweeps across the card now and then."""
    bw = max(120, w // 4)
    return f"""
<rect x="{-bw}" y="0" width="{bw}" height="{h}" fill="url(#{uid}Shine)" transform="skewX(-18)">
  <animate attributeName="x" values="{-bw*2};{w+bw}" keyTimes="0;1" dur="{dur}" begin="{begin}" repeatCount="indefinite"/>
</rect>"""


def particles(x0, x1, h, n=6, seed=1, colors=(PINK, CYAN, SUN)):
    """Tiny embers drifting upward."""
    rnd = random.Random(seed)
    parts = []
    for i in range(n):
        cx = rnd.uniform(x0, x1)
        r = rnd.uniform(0.8, 1.6)
        dur = rnd.uniform(9, 15)
        beg = -rnd.uniform(0, dur)
        c = colors[i % len(colors)]
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{h+5}" r="{r:.1f}" fill="{c}">'
            f'<animate attributeName="cy" values="{h+5};-5" dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;.7;.6;0" keyTimes="0;.12;.85;1" dur="{dur:.1f}s" begin="{beg:.1f}s" repeatCount="indefinite"/>'
            f"</circle>"
        )
    return "<g>" + "".join(parts) + "</g>"


def window_dots(x, y):
    return (
        f'<circle cx="{x}" cy="{y}" r="5" fill="#FF5F57"/>'
        f'<circle cx="{x+16}" cy="{y}" r="5" fill="#FEBC2E"/>'
        f'<circle cx="{x+32}" cy="{y}" r="5" fill="#28C840"/>'
    )


def header(uid, x, y, title, accent=PINK, size=15):
    """'// TITLE' heading like the section labels in the profile art."""
    return (
        f'<text x="{x}" y="{y}" class="d" font-weight="900" font-size="{size}" fill="{accent}" '
        f'font-style="italic" filter="url(#{uid}Glow)">//</text>'
        f'<text x="{x+size*1.6}" y="{y}" class="d" font-weight="900" font-size="{size}" '
        f'fill="{TEXT}" letter-spacing="1.5">{esc(title)}</text>'
    )


def chip(x, y, label, color, h=20, fs=10.5):
    w = int(len(label) * fs * 0.62 + 18)
    return (
        f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{color}" fill-opacity=".12" '
        f'stroke="{color}" stroke-opacity=".7"/>'
        f'<text x="{x+w/2}" y="{y+h/2+3.6}" text-anchor="middle" class="m" font-weight="700" '
        f'font-size="{fs}" fill="{color}">{esc(label)}</text></g>',
        w,
    )


def close():
    return "</svg>"
