#!/usr/bin/env python3
"""
Build the animated GitHub-profile banner (assets/banner*.svg).

The banner is one self-contained SVG:
  * a shan-shui (山水) landscape -- ink-wash mountains, drifting mist, flowing
    water, a waterfall, a pine, a small temple, a fishing boat and birds --
    animated with plain CSS keyframes;
  * a "typewriter" line that types, moves its caret back to edit words,
    deletes and retypes, then loops (the behaviour of Raymo111's intro banner),
    pre-computed here into CSS keyframes so it needs no JavaScript;
  * the Playfair Display font (from loeselitte.github.io), subset and embedded
    as base64, because GitHub shows README images through a proxy that blocks
    external fonts.

Usage (from the repository root):
    python3 assets/src/build_banner.py
writes docs/assets/banner.svg (blue-green) and docs/assets/banner-ink.svg
(ink wash) in French, plus banner-en*.svg and banner-de*.svg.

Requirements: Python 3.9+ and fontTools  (pip install fonttools)
The font sources live in assets/fonts/ (SIL Open Font License 1.1, see the
OFL-PlayfairDisplay.txt there).

Banner design (c) Lieselotte Hsiang-Mei Hsu, CC BY-NC-SA 4.0.
"""
from __future__ import annotations

import base64
import io
import math
import random
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "assets" / "fonts"
OUT_DIR = ROOT / "docs" / "assets"      # served by GitHub Pages too

W, H = 1200, 320            # viewBox
TEXT_X = 44                 # left edge of the typed line
BASELINE = 178              # baseline of the typed line
FONT_SIZE = 38
HEART = "♥"            # placeholder char; drawn as a vector heart

# ---------------------------------------------------------------- palettes --
PALETTES = {
    # 青綠山水 -- blue-green landscape
    "qinglu": dict(
        paper="#eef2ec", sky_top="#dfe9e6", sky_bot="#f1f4ee", moon="#f7f8f2",
        far="#a7bcc4", far2="#bccbcf", mid="#6f9a8e", mid2="#55838a",
        near="#2f4e4b", ink="#1f2d2d", pine="#2c4a3f", pine2="#3f6656",
        water_top="#dbe7e4", water_bot="#c9dad8", ripple="#8fb0ae",
        text="#1f2c2c", accent="#3f6a5a", heart="#a8423a", caret="#1f2c2c",
        temple="#1f2d2d", mist="#f3f6f1",
    ),
    # 水墨 -- monochrome ink wash
    "ink": dict(
        paper="#f2f1ec", sky_top="#e4e3de", sky_bot="#f4f3ee", moon="#fafaf6",
        far="#b9b9b4", far2="#cacac5", mid="#85857f", mid2="#6c6c67",
        near="#3a3a37", ink="#1e1e1c", pine="#33332f", pine2="#55554f",
        water_top="#e6e5e0", water_bot="#d6d5cf", ripple="#a3a29c",
        text="#1e1e1c", accent="#4a4a45", heart="#1e1e1c", caret="#1e1e1c",
        temple="#1e1e1c", mist="#f5f4ef",
    ),
}

# ------------------------------------------------------------------ fonts --
CHARSET = "".join(chr(c) for c in range(0x20, 0x7F)) + "éèêàâçîôûù’…«»"


def load_font(src: str, charset: str = CHARSET, wght: int | None = 400) -> tuple[TTFont, str]:
    """Pin a variable font's weight, subset it, return (font, base64 woff)."""
    font = TTFont(FONT_DIR / src)
    if wght is not None and "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": wght})
    opts = Options()
    opts.layout_features = []          # no kerning / ligatures: widths stay exact
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    opts.flavor = "woff"
    sub = Subsetter(opts)
    sub.populate(text=charset)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff"
    font.save(buf)
    return font, base64.b64encode(buf.getvalue()).decode("ascii")


class Metrics:
    def __init__(self, font: TTFont):
        self.cmap = font.getBestCmap()
        self.hmtx = font["hmtx"]
        self.upm = font["head"].unitsPerEm

    def width(self, s: str, size: float) -> float:
        total = 0
        for ch in s:
            if ch == HEART:
                total += 0.95 * self.upm
                continue
            g = self.cmap.get(ord(ch))
            total += self.hmtx[g][0] if g else 0.5 * self.upm
        return total * size / self.upm


# --------------------------------------------------------------- typing ----
# A state is a list of (char, style, id) plus a caret index. Every typed
# character gets its own id, so it can be drawn as one element that appears
# once, slides when earlier text is edited, and disappears once.
# Styles: "t" plain text, "n" name (italic, accent), "u" url (italic, accent)


class Typist:
    def __init__(self, seed=7):
        self.chars: list[tuple[str, str, int]] = []
        self.next_id = 0
        self.caret = 0
        self.t = 0.0
        self.frames: list[tuple[float, tuple, int]] = []   # (time, chars, caret)
        self.rng = random.Random(seed)
        self._snap()

    def _snap(self):
        self.frames.append((self.t, tuple(self.chars), self.caret))

    def pause(self, ms):
        self.t += ms

    def type(self, text, style="t", speed=70):
        for ch in text:
            self.chars.insert(self.caret, (ch, style, self.next_id))
            self.next_id += 1
            self.caret += 1
            jitter = self.rng.uniform(-0.35, 0.45)
            if ch in ",.!":
                jitter += 1.6
            self.t += speed * (1 + jitter)
            self._snap()

    def delete(self, n, speed=45):
        for _ in range(n):
            if self.caret == 0:
                break
            del self.chars[self.caret - 1]
            self.caret -= 1
            self.t += speed
            self._snap()

    def move(self, n, speed=55):
        step = -1 if n < 0 else 1
        for _ in range(abs(n)):
            self.caret = max(0, min(len(self.chars), self.caret + step))
            self.t += speed
            self._snap()

    def move_to(self, idx, speed=55):
        self.move(idx - self.caret, speed)

    def text(self):
        return "".join(c[0] for c in self.chars)


# Banner wording per language. Friendly register in every language; the edit
# Lieselotte -> Loeselitte (two letters swapped in place) is the same in all.
BANNER_TEXT = {
    "fr": dict(hello="Moi, c’est ", line1_rest=", sinologue de formation.",
               old_tail="de formation.", new_tail="numérique par amour ", insert=None,
               visit="Retrouvez-moi sur ",
               title="Moi, c’est Lieselotte (Loeselitte), sinologue numérique par amour — loeselitte.github.io"),
    "en": dict(hello="Hi! I’m ", line1_rest=", a sinologist by training.",
               old_tail="by training.", new_tail="out of love ", insert=("sinologist", "digital "),
               visit="Catch me on ",
               title="Hi! I’m Lieselotte (Loeselitte), a digital sinologist out of love — loeselitte.github.io"),
    "de": dict(hello="Hallo! Ich bin ", line1_rest=", gelernte Sinologin.",
               old_tail=None, new_tail=None, insert=None,
               visit="Besuch mich auf ",
               title="Hallo! Ich bin Lieselotte (Loeselitte), digitale Sinologin aus Liebe — loeselitte.github.io"),
}


def _swap_name(ty: Typist) -> None:
    """Raymo-style edit in place: Lieselotte -> Loeselitte."""
    name_at = ty.text().index("Lieselotte")
    ty.move_to(name_at + 7)            # after "Lieselo"
    ty.pause(250)
    ty.delete(1, 120)                  # o
    ty.type("i", "n", 110)             # Lieselitte
    ty.pause(200)
    ty.move_to(name_at + 2)            # after "Li"
    ty.pause(250)
    ty.delete(1, 120)                  # i
    ty.type("o", "n", 110)             # Loeselitte
    ty.pause(500)


def script(lang: str = "fr") -> Typist:
    B = BANNER_TEXT[lang]
    ty = Typist()
    ty.pause(900)
    # 1 -- "I'm Lieselotte, a sinologist by training."
    ty.type(B["hello"])
    ty.type("Lieselotte", "n")
    ty.type(B["line1_rest"])
    ty.pause(1900)
    # 2 -- "I'm Loeselitte, a digital sinologist out of love."
    _swap_name(ty)
    if lang == "de":
        # gelernte Sinologin.  ->  digitale Sinologin aus Liebe ♥.
        at = ty.text().index("gelernte ") + len("gelernte ")
        ty.move_to(at)
        ty.pause(250)
        ty.delete(len("gelernte "), 50)
        ty.type("digitale ")
        ty.pause(300)
        ty.move_to(len(ty.chars) - 1, 30)          # just before the full stop
        ty.pause(250)
        ty.type(" aus Liebe ")
        ty.pause(150)
        ty.type(HEART, "h", 120)
        ty.move_to(len(ty.chars), 30)              # caret back to the end before clearing
    else:
        ty.move_to(len(ty.chars), 30)
        ty.pause(300)
        ty.delete(len(B["old_tail"]), 50)
        ty.pause(250)
        ty.type(B["new_tail"])
        ty.pause(150)
        ty.type(HEART, "h", 120)
        ty.type(".")
        if B["insert"]:
            word, ins = B["insert"]                 # go back and add "digital "
            ty.pause(500)
            ty.move_to(ty.text().index(word), 30)
            ty.pause(250)
            ty.type(ins)
            ty.pause(300)
            ty.move_to(len(ty.chars), 30)
    ty.still = tuple(ty.chars)                      # shown to reduced-motion viewers
    ty.pause(2600)
    # 3 -- "Catch me on loeselitte.github.io/"
    ty.delete(len(ty.chars), 22)
    ty.pause(450)
    ty.type(B["visit"])
    ty.type("loeselitte.github.io/", "u", 62)
    ty.pause(3600)
    ty.delete(len(ty.chars), 22)
    ty.pause(700)
    return ty


# ------------------------------------------------------------ geometry -----
def fmt(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def pct(t: float, total: float) -> str:
    s = f"{100 * min(max(t, 0), total) / total:.3f}".rstrip("0").rstrip(".")
    return (s or "0") + "%"



def ridge(x0, x1, base, peaks, rng, step=4, rough=2.2):
    """Return ridge points: each peak = (cx, top_y, half_width, sharpness)."""
    pts = []
    phase = rng.uniform(0, 10)
    for i in range(int((x1 - x0) / step) + 1):
        x = x0 + i * step
        y = base
        for cx, top, hw, p in peaks:
            u = abs(x - cx) / hw
            if u < 1:
                # rounded top, steep flanks -- typical shan-shui silhouette
                h = (math.cos(u * math.pi / 2) ** p)
                y = min(y, base - (base - top) * h)
        y += rough * (math.sin(x * 0.09 + phase) + 0.6 * math.sin(x * 0.23 + 2 * phase))
        pts.append((x, min(y, base)))
    return pts


def ridge_path(pts, bottom):
    d = f"M{fmt(pts[0][0])},{fmt(bottom)} " + " ".join(
        f"L{fmt(x)},{fmt(y)}" for x, y in pts
    ) + f" L{fmt(pts[-1][0])},{fmt(bottom)} Z"
    return d


def ridge_line(pts, base, cut=6):
    """Only the parts of the ridge that rise above the base (for ink outline)."""
    segs, cur = [], []
    for x, y in pts:
        if y < base - cut:
            cur.append((x, y))
        elif cur:
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    return " ".join(
        "M" + " L".join(f"{fmt(x)},{fmt(y)}" for x, y in s) for s in segs if len(s) > 2
    )


def cun_strokes(pts, base, rng, count, length=(10, 26)):
    """Short texture strokes (皴法) hanging from the ridge."""
    high = [p for p in pts if p[1] < base - 20]
    out = []
    for _ in range(count if high else 0):
        x, y = rng.choice(high)
        y += rng.uniform(4, 18)
        L = rng.uniform(*length)
        dx = rng.uniform(-6, 6)
        out.append(f"M{fmt(x)},{fmt(y)} q{fmt(dx * .3)},{fmt(L * .5)} {fmt(dx)},{fmt(L)}")
    return " ".join(out)


def pine(x, y, s, P):
    """A leaning pine growing from a cliff at (x, y), scale s."""
    trunk = (f"M{x},{y} c{-6*s},{-14*s} {-4*s},{-26*s} {-16*s},{-36*s} "
             f"c{-8*s},{-7*s} {-12*s},{-14*s} {-26*s},{-18*s}")
    branches = [
        (-14, -33, 22, 6), (-30, -44, 26, 7), (-2, -22, 18, 5),
        (-44, -52, 20, 6), (-20, -50, 16, 5),
    ]
    g = [f'<path d="{trunk}" fill="none" stroke="{P["ink"]}" stroke-width="{2.6*s:.1f}" stroke-linecap="round"/>',
         f'<path d="M{x-9*s:.1f},{y-23*s:.1f} l{14*s:.1f},{-5*s:.1f} M{x-26*s:.1f},{y-46*s:.1f} l{-10*s:.1f},{-4*s:.1f}" '
         f'stroke="{P["ink"]}" stroke-width="{1.4*s:.1f}" stroke-linecap="round"/>']
    for i, (dx, dy, rx, ry) in enumerate(branches):
        col = P["pine"] if i % 2 == 0 else P["pine2"]
        pad = "".join(
            f'<ellipse cx="{x+(dx+ox*rx)*s:.1f}" cy="{y+(dy+oy*ry)*s:.1f}" rx="{rx*k*s:.1f}" ry="{ry*k*s:.1f}" fill="{col}"/>'
            for ox, oy, k in ((-.35, .15, .6), (.3, .2, .65), (0, -.25, .55)))
        g.append(f'<g class="sway" opacity=".9">{pad}</g>')
        # needle hatching
        for k in range(5):
            hx = x + (dx - rx * .7 + k * rx * .35) * s
            g.append(f'<path d="M{hx:.1f},{y+(dy-ry*.2)*s:.1f} l{1.5*s:.1f},{-ry*.9*s:.1f}" stroke="{P["ink"]}" stroke-width=".7" opacity=".5"/>')
    return "\n".join(g)


def temple(x, y, s, P):
    """Three-tier pagoda with upturned eaves, base centred at (x, y)."""
    c = P["temple"]
    parts = [f'<rect x="{x-9*s:.1f}" y="{y-6*s:.1f}" width="{18*s:.1f}" height="{6*s:.1f}" fill="{c}" opacity=".85"/>']
    tier_y = y - 6 * s
    widths = [15, 12, 9]
    for i, hw in enumerate(widths):
        body_h = 7 * s
        bw = hw * .55
        parts.append(f'<rect x="{x-bw*s:.1f}" y="{tier_y-body_h:.1f}" width="{2*bw*s:.1f}" height="{body_h:.1f}" fill="{c}" opacity=".78"/>')
        # little lit window
        parts.append(f'<rect class="lamp" x="{x-1.4*s:.1f}" y="{tier_y-body_h+2*s:.1f}" width="{2.8*s:.1f}" height="{3.4*s:.1f}" fill="#e9d79c"/>')
        ry = tier_y - body_h
        roof = (f"M{x-hw*s:.1f},{ry-1*s:.1f} q{3*s:.1f},{1.5*s:.1f} {5*s:.1f},{-1*s:.1f} "
                f"L{x:.1f},{ry-5.5*s:.1f} L{x+(hw-5)*s:.1f},{ry-0.5*s:.1f} "
                f"q{2*s:.1f},{2.5*s:.1f} {5*s:.1f},{-0.5*s:.1f} "
                f"q{-4*s:.1f},{3*s:.1f} {-9*s:.1f},{3*s:.1f} L{x-(hw-4)*s:.1f},{ry+2*s:.1f} "
                f"q{-4*s:.1f},{0:.1f} {-4*s:.1f},{-3*s:.1f} Z")
        parts.append(f'<path d="{roof}" fill="{c}"/>')
        tier_y = ry - 3 * s
    parts.append(f'<path d="M{x:.1f},{tier_y:.1f} v{-9*s:.1f}" stroke="{c}" stroke-width="{1.2*s:.1f}"/>')
    parts.append(f'<circle cx="{x:.1f}" cy="{tier_y-4*s:.1f}" r="{1.3*s:.1f}" fill="{c}"/>')
    return "\n".join(parts)


def heart_path(x, size, color):
    """Vector heart occupying 0.95em, baseline-aligned at BASELINE."""
    s = size / 36
    cx = x + 0.475 * size
    top = BASELINE - 0.62 * size
    d = (f"M{cx:.1f},{BASELINE+1*s:.1f} "
         f"C{cx-9*s:.1f},{BASELINE-6*s:.1f} {cx-15*s:.1f},{top+11*s:.1f} {cx-12*s:.1f},{top+4*s:.1f} "
         f"C{cx-9.5*s:.1f},{top-1.5*s:.1f} {cx-2.5*s:.1f},{top-1.5*s:.1f} {cx:.1f},{top+5*s:.1f} "
         f"C{cx+2.5*s:.1f},{top-1.5*s:.1f} {cx+9.5*s:.1f},{top-1.5*s:.1f} {cx+12*s:.1f},{top+4*s:.1f} "
         f"C{cx+15*s:.1f},{top+11*s:.1f} {cx+9*s:.1f},{BASELINE-6*s:.1f} {cx:.1f},{BASELINE+1*s:.1f} Z")
    return f'<path d="{d}" fill="{color}"/>'


# ------------------------------------------------------------- build -------
def build(palette: str, fonts, lang: str = "fr") -> str:
    P = PALETTES[palette]
    (roman, roman_b64), (italic, italic_b64) = fonts
    mr, mi = Metrics(roman), Metrics(italic)
    rng = random.Random(42)

    def run_width(text, style):
        return (mi if style in "nu" else mr).width(text, FONT_SIZE)

    # ---- typed frames -> CSS
    ty = script(lang)
    T = ty.t
    # one element per typed character: visible from its birth to its deletion,
    # shifted (step-wise) whenever an edit earlier in the line moves it
    css, frames_svg = [], []
    tracks: dict[int, list] = {}          # id -> [(t, x or None)]
    info: dict[int, tuple] = {}
    for t, chars, _ in ty.frames:
        x = TEXT_X
        present = set()
        for ch, st, cid in chars:
            present.add(cid)
            info[cid] = (ch, st)
            tr = tracks.setdefault(cid, [])
            if not tr or tr[-1][1] is None or abs(tr[-1][1] - x) > 0.05:
                tr.append((t, x))
            x += run_width(ch, st)
        for cid, tr in tracks.items():
            if cid not in present and tr[-1][1] is not None:
                tr.append((t, None))
    for cid, tr in tracks.items():
        ch, st = info[cid]
        x0 = tr[0][1]
        kf = [f"0%{{opacity:0;transform:translateX(0)}}"]
        for t, x in tr:
            kf.append(f"{pct(t,T)}{{opacity:{0 if x is None else 1}" +
                      ("" if x is None else f";transform:translateX({x - x0:.1f}px)") + "}")
        if tr[-1][1] is not None:
            kf.append("100%{opacity:0}")
        css.append(f"@keyframes c{cid}{{{''.join(kf)}}}.c{cid}{{animation-name:c{cid}}}")
        if st == "h":
            frames_svg.append(f'<g class="ch c{cid}">{heart_path(x0, FONT_SIZE, P["heart"])}</g>')
        else:
            frames_svg.append(f'<text x="{x0:.1f}" y="{BASELINE}" class="ch {st} c{cid}">{esc(ch)}</text>')

    # caret: x position per frame + blink while idle
    caret_x = []
    for t, chars, c in ty.frames:
        caret_x.append((t, TEXT_X + sum(run_width(ch, st) for ch, st, _ in chars[:c])))
    kx = []
    last = None
    for t, x in caret_x:
        if last is None or abs(x - last) > 0.05:
            kx.append(f"{pct(t,T)}{{transform:translateX({x - TEXT_X:.1f}px)}}")
            last = x
    kx.append(f"100%{{transform:translateX({caret_x[-1][1] - TEXT_X:.1f}px)}}")
    css.append("@keyframes cx{" + "".join(kx) + "}")

    blink = []
    BL = 530
    for i, (t, _, _) in enumerate(ty.frames):
        end = ty.frames[i + 1][0] if i + 1 < len(ty.frames) else T
        blink.append(f"{pct(t,T)}{{opacity:1}}")
        if end - t > 2 * BL:
            tt, on = t + BL, False
            while tt < end - 60:
                blink.append(f"{pct(tt,T)}{{opacity:{1 if on else 0}}}")
                on = not on
                tt += BL
    blink.append("100%{opacity:1}")
    css.append("@keyframes cb{" + "".join(blink) + "}")

    # still frame for prefers-reduced-motion
    still_chars = tuple((ch, st) for ch, st, _ in ty.still)
    still = f'<g class="still">{render_line(still_chars, run_width, P)}</g>'

    # ---- landscape
    rng_m = random.Random(3)
    far = ridge(-10, W + 10, 250, [(560, 205, 150, 1.4), (760, 150, 130, 1.6), (900, 120, 120, 1.8),
                                    (1010, 150, 110, 1.6), (1150, 110, 120, 1.7), (330, 222, 160, 1.2),
                                    (80, 228, 140, 1.2)], rng_m, rough=1.6)
    far2 = ridge(-10, W + 10, 255, [(650, 190, 120, 1.5), (840, 168, 110, 1.6), (1090, 160, 100, 1.5),
                                     (200, 232, 120, 1.2), (450, 226, 100, 1.3)], rng_m, rough=1.6)
    mid = ridge(600, W + 10, 268, [(760, 200, 90, 1.8), (880, 160, 85, 2.0), (960, 182, 70, 1.9),
                                    (1130, 150, 90, 1.9)], rng_m, rough=2.0)
    near = ridge(940, W + 10, 285, [(1045, 96, 58, 2.6), (1000, 170, 60, 1.8), (1150, 140, 70, 1.8),
                                     (1200, 120, 60, 1.6)], rng_m, rough=2.4)
    peak = min(near, key=lambda p: p[1])
    # pine rooted on the right-hand ridge, leaning out over the gorge
    pine_x, pine_y = min((p for p in near if 1150 <= p[0] <= 1170), key=lambda p: p[1])
    pine_y += 3

    # reeds in the foreground water, bottom left
    reeds = []
    rr = random.Random(11)
    for i in range(9):
        bx = 26 + i * 9 + rr.uniform(-3, 3)
        hgt = rr.uniform(26, 48)
        lean = rr.uniform(-10, 4)
        reeds.append(f'<path class="reed" style="animation-delay:{-rr.uniform(0, 5):.1f}s" '
                     f'd="M{bx:.1f},{H} q{lean*.3:.1f},{-hgt*.6:.1f} {lean:.1f},{-hgt:.1f}" fill="none" '
                     f'stroke="{P["pine"]}" stroke-width="{rr.uniform(1, 1.8):.1f}" stroke-linecap="round" opacity=".75"/>')
        if i % 3 == 1:
            reeds.append(f'<ellipse class="reed" cx="{bx+lean:.1f}" cy="{H-hgt-4:.1f}" rx="1.6" ry="5" '
                         f'fill="{P["ink"]}" opacity=".7" style="animation-delay:{-i*.6:.1f}s"/>')

    def mountain(pts, base, bottom, col, grad_id, line_op, cun_n, blur=None, cls=""):
        out = [f'<linearGradient id="{grad_id}" x1="0" y1="0" x2="0" y2="1">'
               f'<stop offset="0" stop-color="{col}" stop-opacity="1"/>'
               f'<stop offset=".55" stop-color="{col}" stop-opacity=".55"/>'
               f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></linearGradient>']
        filt = f' filter="url(#{blur})"' if blur else ""
        out.append(f'<g{filt} class="{cls}"><path d="{ridge_path(pts, bottom)}" fill="url(#{grad_id})"/>')
        if line_op:
            out.append(f'<path d="{ridge_line(pts, base)}" fill="none" stroke="{P["ink"]}" '
                       f'stroke-width="1.1" stroke-linejoin="round" opacity="{line_op}"/>')
        if cun_n:
            out.append(f'<path d="{cun_strokes(pts, base, rng, cun_n)}" fill="none" stroke="{P["ink"]}" '
                       f'stroke-width=".9" stroke-linecap="round" opacity="{line_op*0.7:.2f}"/>')
        out.append("</g>")
        return "\n".join(out)

    birds = []
    for i, (bx, by, sc, dur, delay) in enumerate([(0, 62, 1, 46, 0), (26, 54, .8, 46, 0), (14, 74, .7, 46, 0),
                                                   (0, 40, .6, 61, -30)]):
        birds.append(
            f'<g class="bird" style="animation-duration:{dur}s;animation-delay:{delay}s">'
            f'<g transform="translate({bx},{by}) scale({sc})"><path class="wing" '
            f'd="M-7,0 q4,-5 7,0 q3,-5 7,0" fill="none" stroke="{P["ink"]}" stroke-width="1.5" '
            f'stroke-linecap="round" style="animation-delay:{-i*0.17:.2f}s"/></g></g>')

    ripples = []
    for i, (y, dash, dur, op) in enumerate([(276, "26 40 8 52", 9, .55), (284, "40 60 12 30", 12, .45),
                                            (292, "18 34 30 70", 7, .5), (301, "50 80 16 44", 14, .4),
                                            (310, "22 46 34 58", 10, .35)]):
        period = sum(int(v) for v in dash.split())
        css.append(f"@keyframes rp{i}{{to{{stroke-dashoffset:-{period}}}}}")
        ripples.append(f'<path d="M0,{y} Q300,{y-1.5} 600,{y} T1200,{y}" fill="none" stroke="{P["ripple"]}" '
                       f'stroke-width="1.3" stroke-linecap="round" stroke-dasharray="{dash}" opacity="{op}" '
                       f'style="animation:rp{i} {dur}s linear infinite{" reverse" if i % 2 else ""}"/>')

    # waterfall down the near cliff, left of the pagoda peak
    fall_x = 1012
    fall = (f'<path d="M{fall_x},176 C{fall_x-2},210 {fall_x+3},240 {fall_x},280" fill="none" stroke="{P["paper"]}" '
            f'stroke-width="5" opacity=".75"/>'
            f'<path class="fall" d="M{fall_x},176 C{fall_x-2},210 {fall_x+3},240 {fall_x},280" fill="none" '
            f'stroke="{P["ripple"]}" stroke-width="1.6" stroke-dasharray="6 9" opacity=".8"/>'
            f'<path class="fall" d="M{fall_x+2},180 C{fall_x},212 {fall_x+5},242 {fall_x+2},280" fill="none" '
            f'stroke="#ffffff" stroke-width="1.1" stroke-dasharray="3 12" opacity=".9" style="animation-duration:1.1s"/>')

    boat = (f'<g class="boat"><g class="bob">'
            f'<path d="M-22,0 Q0,9 24,-1 L19,-3 Q0,4 -18,-2 Z" fill="{P["ink"]}"/>'
            f'<path d="M-2,-3 l1,-9" stroke="{P["ink"]}" stroke-width="1.6"/>'
            f'<path d="M-8,-12 q7,-6 13,0 z" fill="{P["ink"]}"/>'
            f'<path d="M3,-10 Q22,-30 40,-26" fill="none" stroke="{P["ink"]}" stroke-width=".9"/>'
            f'<path d="M40,-26 v18" stroke="{P["ink"]}" stroke-width=".5" opacity=".6"/>'
            f'<path d="M-24,4 q22,4 50,0" fill="none" stroke="{P["ripple"]}" stroke-width="1" opacity=".8"/>'
            f'</g></g>')

    mist = []
    for i, (cx, cy, rx, ry, dur, dx, op) in enumerate([(300, 246, 360, 18, 38, 70, .85), (850, 238, 300, 14, 46, -80, .8),
                                                      (1080, 206, 170, 10, 33, 60, .7), (640, 262, 420, 12, 52, -50, .8),
                                                      (930, 128, 120, 6, 41, 50, .55)]):
        css.append(f"@keyframes ms{i}{{from{{transform:translateX(0)}}to{{transform:translateX({dx}px)}}}}")
        mist.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx * 1.15:.0f}" ry="{ry * 2.4:.0f}" fill="url(#mistg)" opacity="{op}" '
                    f'style="animation:ms{i} {dur}s ease-in-out infinite alternate"/>')

    font_css = (
        f"@font-face{{font-family:'PF';font-style:normal;font-weight:400;"
        f"src:url(data:font/woff;base64,{roman_b64}) format('woff')}}"
        f"@font-face{{font-family:'PF';font-style:italic;font-weight:400;"
        f"src:url(data:font/woff;base64,{italic_b64}) format('woff')}}"
    )

    base_css = f"""
{font_css}
text{{font-family:'PF','Playfair Display',Georgia,serif;font-size:{FONT_SIZE}px;font-kerning:none;font-variant-ligatures:none;white-space:pre}}
.t{{fill:{P["text"]}}} .n,.u{{fill:{P["accent"]};font-style:italic}}
.ch{{opacity:0;animation-duration:{T/1000:.3f}s;animation-iteration-count:infinite;animation-timing-function:step-end}}
.caret{{animation:cx {T/1000:.3f}s step-end infinite}}
.caret rect{{animation:cb {T/1000:.3f}s step-end infinite}}
.still{{display:none}}
.bird{{animation-name:fly;animation-timing-function:linear;animation-iteration-count:infinite}}
@keyframes fly{{from{{transform:translate(1260px,0)}}to{{transform:translate(-80px,-26px)}}}}
.wing{{animation:flap .9s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}}
@keyframes flap{{to{{transform:scaleY(.45)}}}}
.boat{{animation:drift 70s ease-in-out infinite alternate}}
@keyframes drift{{from{{transform:translate(560px,290px)}}to{{transform:translate(760px,290px)}}}}
.bob{{animation:bob 4.2s ease-in-out infinite alternate}}
@keyframes bob{{to{{transform:translateY(1.6px) rotate(-1.2deg)}}}}
.fall{{animation:fall 1.6s linear infinite}}
@keyframes fall{{to{{stroke-dashoffset:-30}}}}
.sway{{animation:sway 6s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:right center}}
@keyframes sway{{to{{transform:rotate(-1.6deg)}}}}
.reed{{animation:reed 5s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:bottom center}}
@keyframes reed{{from{{transform:rotate(-2deg)}}to{{transform:rotate(3deg)}}}}
.lamp{{animation:lamp 3.5s ease-in-out infinite alternate}}
@keyframes lamp{{from{{opacity:.35}}to{{opacity:.95}}}}
@media (prefers-reduced-motion:reduce){{
  *{{animation:none!important}} .ch,.caret{{display:none}} .still{{display:inline}}
}}
""" + "\n".join(css)

    title = BANNER_TEXT[lang]["title"]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="ttl dsc">
<title id="ttl">{title}</title>
<desc id="dsc">Animated banner: a typewriter line over a shan-shui landscape of misty mountains, flowing water, a pine, a small temple, a fishing boat and birds. Banner © Lieselotte Hsiang-Mei Hsu, CC BY-NC-SA 4.0. Font: Playfair Display (SIL OFL 1.1).</desc>
<defs>
<style>{base_css}</style>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{P["sky_top"]}"/><stop offset="1" stop-color="{P["sky_bot"]}"/></linearGradient>
<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{P["water_top"]}"/><stop offset="1" stop-color="{P["water_bot"]}"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="{P["paper"]}" stop-opacity=".92"/><stop offset=".7" stop-color="{P["paper"]}" stop-opacity=".6"/><stop offset="1" stop-color="{P["paper"]}" stop-opacity="0"/></radialGradient>
<radialGradient id="mistg"><stop offset="0" stop-color="{P["mist"]}"/><stop offset=".55" stop-color="{P["mist"]}" stop-opacity=".75"/><stop offset="1" stop-color="{P["mist"]}" stop-opacity="0"/></radialGradient>
<filter id="soft" x="-20%" y="-200%" width="140%" height="500%"><feGaussianBlur stdDeviation="9"/></filter>
<filter id="haze" x="-5%" y="-20%" width="110%" height="140%"><feGaussianBlur stdDeviation="1.6"/></filter>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<circle cx="905" cy="62" r="30" fill="{P["moon"]}" opacity=".95"/>
<circle cx="905" cy="62" r="30" fill="none" stroke="{P["far"]}" stroke-width=".8" opacity=".5"/>
{mountain(far, 250, 270, P["far"], "gfar", 0.18, 0, "haze")}
{mountain(far2, 255, 272, P["far2"], "gfar2", 0, 0, "haze")}
{mist[4]}
{mountain(mid, 268, 280, P["mid2"], "gmid2", 0.0, 0)}
{mountain(mid, 268, 280, P["mid"], "gmid", 0.45, 26)}
{mountain(near, 285, 290, P["near"], "gnear", 0.7, 40)}
{temple(peak[0] + 2, peak[1] + 3, 1.1, P)}
{pine(pine_x, pine_y, 1.0, P)}
{fall}
<rect y="268" width="{W}" height="{H-268}" fill="url(#water)"/>
<path d="M0,268 Q300,266 600,268 T1200,268" fill="none" stroke="{P["ripple"]}" stroke-width=".8" opacity=".5"/>
{"".join(ripples)}
{boat}
{mist[0]}{mist[1]}{mist[2]}{mist[3]}
{"".join(birds)}
{"".join(reeds)}
<ellipse cx="560" cy="{BASELINE-12}" rx="660" ry="58" fill="url(#glow)"/>
{"".join(frames_svg)}
{still}
<g class="caret"><rect x="{TEXT_X+1}" y="{BASELINE-FONT_SIZE*0.82:.1f}" width="2.4" height="{FONT_SIZE*1.0:.1f}" fill="{P["caret"]}"/></g>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="13.5" fill="none" stroke="{P["near"]}" stroke-opacity=".25" stroke-width="1.5"/>
</g>
</svg>
'''
    return svg


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_line(chars, run_width, P) -> str:
    """Render runs as absolutely positioned <text>/<path> so the caret matches."""
    runs = []
    for ch, st in chars:
        if runs and runs[-1][1] == st and st != "h":
            runs[-1][0] += ch
        else:
            runs.append([ch, st])
    out, x = [], TEXT_X
    for text, st in runs:
        if st == "h":
            out.append(heart_path(x, FONT_SIZE, P["heart"]))
        else:
            out.append(f'<text x="{x:.1f}" y="{BASELINE}" class="{st}">{esc(text)}</text>')
        x += run_width(text, st)
    return "".join(out)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fonts = (load_font("PlayfairDisplay[wght].ttf"), load_font("PlayfairDisplay-Italic[wght].ttf"))
    mr, mi = Metrics(fonts[0][0]), Metrics(fonts[1][0])
    # French is the default (README); other languages get a suffix.
    for lang in BANNER_TEXT:
        suffix = "" if lang == "fr" else f"-{lang}"
        for name, style in [("qinglu", ""), ("ink", "-ink")]:
            fn = f"banner{suffix}{style}.svg"
            svg = build(name, fonts, lang)
            (OUT_DIR / fn).write_text(svg, encoding="utf-8")
            print(f"wrote {fn}: {len(svg)/1024:.0f} KiB")
        ty = script(lang)
        widest = max(sum((mi if st in "nu" else mr).width(ch, FONT_SIZE) for ch, st, _ in chars)
                     for _, chars, _ in ty.frames)
        print(f"  {lang}: loop {ty.t/1000:.1f}s, widest line {widest:.0f}px, "
              f"still: {''.join(c for c, _, _ in ty.still)}")


if __name__ == "__main__":
    main()
