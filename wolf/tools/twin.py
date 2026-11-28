#!/usr/bin/env python3
"""ULF Wolf v0.1.0 — Python twin.

One command, no network, deterministic:

    python3 wolf/tools/twin.py

It (1) builds the seeded synthetic tape of PLAN P1.5, (2) runs a reference
implementation of the Wolf ENGINE (PLAN P1.4 as amended by the fix brief P1-F1:
live-leg frame versions, local decoy, no octave repeats) on it, (3) renders what
the Pine DISPLAY would put on a chart, and (4) writes wolf/tools/checks.json.

Layout mirrors the Pine file: ENGINE knows nothing about drawing; the display
model and the renders only read engine outputs.

Exploratory, Grade C. The tape is synthetic: nothing here says anything about
markets.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import random
import re
import sys
from dataclasses import dataclass, asdict
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
WOLF = os.path.dirname(HERE)
PINE_PATH = os.path.join(WOLF, "src", "ULF_Wolf_v0_1_0.pine")
SHOTS = os.path.join(WOLF, "shots")
CHECKS_PATH = os.path.join(HERE, "checks.json")

# ═════════════════════════════════════════════════════════════════════════════
#  ENGINE  (reference twin of the Pine ENGINE section — no drawing code here)
# ═════════════════════════════════════════════════════════════════════════════
# E1 · constants — every one computed from math.log, none typed (J-W11)
LN2 = math.log(2.0)
LN3 = math.log(3.0)
LOG2_3 = LN3 / LN2
HALF = 1.0 / 2.0
F_FIFTH = LOG2_3 - 1                 # f : the fifth, in octaves
KAPPA = 12 * LOG2_3 - 19             # κ : Pythagorean comma, in octaves
Q_COMMA = 12 * LN3 - 19 * LN2        # tier quanta, natural-log price
Q_LIMMA = 8 * LN2 - 5 * LN3
Q_TONE = 2 * LN3 - 3 * LN2
D_DECOY = KAPPA / 4 + F_FIFTH / 2 - HALF / 2   # decoy offset from 1/2 (J-W6′): midway band edge ↔ P5
TAU = KAPPA / 8                      # tally zone half-width (§2)
RES_TICKS = 16                       # resolution guard (J-W8), not an input

U_D5 = HALF - KAPPA / 2
U_A4 = HALF + KAPPA / 2
U_TT = HALF
U_P4 = 1 - F_FIFTH
U_P5 = F_FIFTH
U_DCY_LO = HALF - D_DECOY            # decoy band centres
U_DCY_HI = HALF + D_DECOY

TIER_TONE = "Tone · macro"
TIER_LIMMA = "Limma · structural"
TIER_COMMA = "Comma · local"
TIERS = {TIER_TONE: Q_TONE, TIER_LIMMA: Q_LIMMA, TIER_COMMA: Q_COMMA}
TIER_SHORT = {TIER_TONE: "Tone", TIER_LIMMA: "Limma", TIER_COMMA: "Comma"}

# tally classes (§2): zone centres and total width in u
ZONES = {
    "wolf_edges": [U_D5, U_A4],
    "wolf_mid": [U_TT],
    "decoy_edges": [U_DCY_LO - KAPPA / 2, U_DCY_LO + KAPPA / 2,
                    U_DCY_HI - KAPPA / 2, U_DCY_HI + KAPPA / 2],
    "decoy_mid": [U_DCY_LO, U_DCY_HI],
}
ZONE_WIDTH = {"wolf_edges": KAPPA / 2, "wolf_mid": KAPPA / 4,
              "decoy_edges": KAPPA, "decoy_mid": KAPPA / 2}
ZONE_ORDER = ["wolf_edges", "wolf_mid", "decoy_edges", "decoy_mid"]


def f_price(L: float, H: float, u: float) -> float:
    """J-W1: price(u) = L·(H/L)^u."""
    return L * math.exp(u * math.log(H / L))


def f_u(L: float, H: float, p: float) -> float:
    """J-W1: u(p) = ln(p/L) / ln(H/L)."""
    return math.log(p / L) / math.log(H / L)


@dataclass
class Pivot:
    p: float
    bar: int
    t: int


@dataclass(frozen=True)
class Frame:
    id: int
    tA: int
    pA: float
    barA: int
    tS: int
    pS: float
    barS: int
    kBar: int
    kTime: int
    L: float
    H: float
    dir: int
    legQ: float
    resolved: bool


class Engine:
    """Quantum-leg FSM on strict pivots + tally. One call of step(i) = one
    confirmed bar i. Reads bars <= i only.

    J-W4′: the frame is the live leg. A new frame *version* (its own record,
    its own kBar) is emitted when a leg is born and every time the leg's running
    extreme moves. Within a version L and H never change."""

    def __init__(self, tape: dict, q: float, mintick: float):
        self.tp = tape
        self.q = q
        self.mintick = mintick
        self.dir = 0
        self.ext = None            # running extreme
        self.anc = None            # leg origin
        self.hi = None             # init: highest pivot high so far
        self.lo = None             # init: lowest pivot low so far
        self.cur = None            # active frame version (the only one Pine keeps)
        self.count = 0             # versions emitted so far
        self.N = 0
        self.obs = {k: 0 for k in ZONE_ORDER}
        # audit trails (twin only; Pine keeps none of these)
        self.frames = []           # every frame version
        self.legs = 0              # legs born so far
        self.frame_leg = []        # leg number of each version (parallel to frames)
        self.active = []           # per bar: (id, L, H) of the active frame or None
        self.counted = []          # every tallied pivot

    # -- FSM -----------------------------------------------------------------
    def _emit(self, i: int, born: bool) -> None:
        """New frame version (anc → ext), known on bar i."""
        a, e = self.anc, self.ext
        if born:
            self.legs += 1
        lo = min(a.p, e.p)
        hi = max(a.p, e.p)
        band_w = f_price(lo, hi, U_A4) - f_price(lo, hi, U_D5)
        self.count += 1
        self.cur = Frame(
            id=self.count, tA=a.t, pA=a.p, barA=a.bar, tS=e.t, pS=e.p, barS=e.bar,
            kBar=i, kTime=self.tp["TC"][i], L=lo, H=hi,
            dir=1 if e.p > a.p else -1,
            legQ=math.log(hi / lo) / self.q,
            resolved=band_w >= RES_TICKS * self.mintick)
        self.frames.append(self.cur)
        self.frame_leg.append(self.legs)

    def _on_pivot(self, i: int, is_high: bool, p: float, b: int, t: int, up_bar: bool) -> None:
        pv = Pivot(p, b, t)
        if self.dir == 0:
            if is_high:
                if self.hi is None or p > self.hi.p:
                    self.hi = pv
            else:
                if self.lo is None or p < self.lo.p:
                    self.lo = pv
            if self.hi is not None and self.lo is not None:
                if math.log(self.hi.p / self.lo.p) >= self.q:
                    up = self.hi.bar > self.lo.bar or (self.hi.bar == self.lo.bar and up_bar)
                    if up:
                        self.anc, self.ext, self.dir = self.lo, self.hi, 1
                    else:
                        self.anc, self.ext, self.dir = self.hi, self.lo, -1
                    self._emit(i, born=True)
        elif self.dir == 1:
            if is_high:
                if p > self.ext.p:
                    self.ext = pv                       # leg extension: same leg, new version
                    self._emit(i, born=False)
            elif math.log(self.ext.p / p) >= self.q:
                self.anc, self.ext, self.dir = self.ext, pv, -1
                self._emit(i, born=True)
        else:
            if not is_high:
                if p < self.ext.p:
                    self.ext = pv
                    self._emit(i, born=False)
            elif math.log(p / self.ext.p) >= self.q:
                self.anc, self.ext, self.dir = self.ext, pv, 1
                self._emit(i, born=True)

    # -- tally ---------------------------------------------------------------
    def _tally(self, i: int, kind: str, p: float) -> None:
        fr = self.cur
        u = f_u(fr.L, fr.H, p)
        if u >= 0 and u < 1:
            self.N += 1
            zone = None
            for name in ZONE_ORDER:
                if any(abs(u - c) <= TAU for c in ZONES[name]):
                    self.obs[name] += 1
                    zone = name
                    break
            self.counted.append({"kBar": i, "pivotBar": i - 1, "kind": kind, "price": p,
                                 "u": u, "frame": fr.id, "zone": zone})

    # -- one confirmed bar -----------------------------------------------------
    def step(self, i: int) -> None:
        tp = self.tp
        if i >= 2:
            h1, l1 = tp["H"][i - 1], tp["L"][i - 1]
            has_ph = h1 > tp["H"][i - 2] and h1 > tp["H"][i]
            has_pl = l1 < tp["L"][i - 2] and l1 < tp["L"][i]
            up_bar = tp["C"][i - 1] >= tp["O"][i - 1]
            t1 = tp["T"][i - 1]
            ph_first = self.dir >= 0
            if has_ph and ph_first:
                self._on_pivot(i, True, h1, i - 1, t1, up_bar)
            if has_pl:
                self._on_pivot(i, False, l1, i - 1, t1, up_bar)
            if has_ph and not ph_first:
                self._on_pivot(i, True, h1, i - 1, t1, up_bar)
            # tally: in the version that was active on the previous bar, and never on a
            # bar where any new version was created
            if self.cur is not None and self.cur.kBar < i and self.cur.resolved:
                if has_ph:
                    self._tally(i, "PH", h1)
                if has_pl:
                    self._tally(i, "PL", l1)
        fr = self.cur
        self.active.append(None if fr is None else (fr.id, fr.L, fr.H))

    # -- engine outputs ----------------------------------------------------------
    def expected(self) -> dict:
        return {k: self.N * ZONE_WIDTH[k] for k in ZONE_ORDER}

    def readout(self, close: float):
        """J-W9 on the live close: (u, chi, state) or None."""
        fr = self.cur
        if fr is None:
            return None
        u = f_u(fr.L, fr.H, close)
        chi = (u - HALF) / KAPPA
        state = 0 if abs(chi) <= HALF else (1 if chi > 0 else -1)
        return u, chi, state


def run(tape: dict, tier: str, mintick: float, upto: int | None = None) -> Engine:
    """Run the engine on bars 0..upto inclusive (default: whole tape)."""
    eng = Engine(tape, TIERS[tier], mintick)
    last = len(tape["C"]) - 1 if upto is None else upto
    for i in range(last + 1):
        eng.step(i)
    return eng


# ═════════════════════════════════════════════════════════════════════════════
#  TAPE  (PLAN P1.5, verbatim recipe)
# ═════════════════════════════════════════════════════════════════════════════
TAPE_SEED = 7
TAPE_BARS = 6000
TAPE_START = 20000.0
MINTICK = 0.25
BAR_MS = 15 * 60 * 1000
T0_MS = 1767571200000          # 2026-01-05 00:00 UTC, arbitrary synthetic origin


def make_tape(seed: int = TAPE_SEED) -> dict:
    random.seed(seed)
    sig = 0.03 / math.sqrt(96)
    p = TAPE_START
    O, H, L, C, T, TC = [], [], [], [], [], []

    def rt(x):
        return round(x / MINTICK) * MINTICK

    for i in range(TAPE_BARS):
        o = p
        p *= math.exp(random.gauss(0, sig))
        h = max(o, p) * math.exp(abs(random.gauss(0, sig * .4)))
        l = min(o, p) * math.exp(-abs(random.gauss(0, sig * .4)))
        ro, rh, rl, rc = rt(o), rt(h), rt(l), rt(p)
        rh = max(rh, ro, rc)
        rl = min(rl, ro, rc)
        O.append(ro); H.append(rh); L.append(rl); C.append(rc)
        T.append(T0_MS + i * BAR_MS)
        TC.append(T0_MS + (i + 1) * BAR_MS)
    return {"O": O, "H": H, "L": L, "C": C, "T": T, "TC": TC}


# ═════════════════════════════════════════════════════════════════════════════
#  DISPLAY MODEL  (what the Pine DISPLAY section has on the chart as of a bar)
# ═════════════════════════════════════════════════════════════════════════════
BG = "#131722"
UP = "#26a69a"
DN = "#ef5350"
AMBER = "#E0A84B"
STEEL = "#6FA8DC"
GREY = "#787B86"
LABEL_PAD = 12                 # bars to the right of the current bar
TBL_BG, TBL_BG_T = "#1E222D", 12
TBL_HEAD_BG, TBL_HEAD_T = "#2A2E39", 35
TBL_FRAME = "#2A2E39"
TBL_KEY = "#9598A1"
FOOTER = "Exploratory · Grade C · level overlay, not a signal"


def rgba(hex_colour: str, transp: float):
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[k:k + 2], 16) / 255 for k in (0, 2, 4))
    return (r, g, b, (100 - transp) / 100)


def tick_decimals(mintick: float) -> int:
    s = f"{mintick:.10f}".rstrip("0")
    return len(s.split(".")[1]) if "." in s else 0


def fmt_tick(x: float, mintick: float) -> str:
    """str.tostring(x, format.mintick): nearest tick, trailing zeros kept."""
    v = math.floor(x / mintick + HALF) * mintick
    return f"{v:.{tick_decimals(mintick)}f}"


def fmt_pct(u: float) -> str:
    return f"{u * 100:.2f}"


def fmt_signed(x: float, plus: bool) -> str:
    return ("−" if x < 0 else "+" if plus else "") + f"{abs(x):.2f}"


def active_elements(fr: Frame, mintick: float, tier: str, show_decoy: bool) -> dict:
    """Lines / fills / labels of the active frame version, with the P1.4 colours and
    styles as amended by P1-F1 (no folds, P4/P5 at transp 60, label styles, decoy
    off by default and labelled at its left end)."""
    def P(u):
        return f_price(fr.L, fr.H, u)

    k2 = KAPPA / 2
    lines, fills = [], []
    labels = []                 # right-hand column, rides at current bar + 12: (text, price, colour, style)
    fixed = []                  # fixed in place: (bar, price, text, colour, style)
    if fr.resolved and show_decoy:
        for c in (U_DCY_LO, U_DCY_HI):
            fills.append((P(c - k2), P(c + k2), GREY, 92))
            lines.append((P(c - k2), GREY, 70, "dashed"))
            lines.append((P(c + k2), GREY, 70, "dashed"))
            fixed.append((fr.kBar, P(c), "DCY", GREY, "left"))     # left end of the band
    lines.append((fr.L, GREY, 55, "dotted"))                      # rails
    lines.append((fr.H, GREY, 55, "dotted"))
    if fr.resolved:
        lines.append((P(U_P4), STEEL, 60, "solid"))
        lines.append((P(U_P5), STEEL, 60, "solid"))
        fills.append((P(U_D5), P(U_A4), AMBER, 86))               # the band
        lines.append((P(U_TT), AMBER, 60, "dotted"))
        lines.append((P(U_D5), AMBER, 35, "solid"))
        lines.append((P(U_A4), AMBER, 35, "solid"))
        # J-W16: lower_left = text above its line, upper_left = text below, left = on the line
        labels += [
            ("A4 " + fmt_pct(U_A4), P(U_A4), AMBER, "lower_left"),
            ("TT", P(U_TT), AMBER, "left"),
            ("d5 " + fmt_pct(U_D5), P(U_D5), AMBER, "upper_left"),
            ("P5 " + fmt_pct(U_P5), P(U_P5), STEEL, "lower_left"),
            ("P4 " + fmt_pct(U_P4), P(U_P4), STEEL, "upper_left"),
            ("H", fr.H, GREY, "left"),
            ("L", fr.L, GREY, "left"),
        ]
    short = TIER_SHORT[tier]
    a_low = fr.pA < fr.pS
    # anchor labels at the version's two endpoints: text left of the pivot, outward
    fixed.append((fr.barA, fr.pA, short + (" low" if a_low else " high"), GREY,
                  "upper_right" if a_low else "lower_right"))
    fixed.append((fr.barS, fr.pS, short + (" high" if a_low else " low"), GREY,
                  "lower_right" if a_low else "upper_right"))
    return {"lines": lines, "fills": fills, "labels": labels, "fixed": fixed}


def past_boxes(frames: list) -> list:
    """One band box per superseded, resolved version: kBar -> superseding version's kBar."""
    out = []
    for a, b in zip(frames[:-1], frames[1:]):
        if a.resolved and b.kBar > a.kBar:
            out.append((a.kBar, b.kBar, f_price(a.L, a.H, U_D5), f_price(a.L, a.H, U_A4)))
    return out


DASH = "—"


def table_rows(eng: Engine, close: float, tier: str, mintick: float) -> list:
    """Rows of the readout table, same strings as the Pine DISPLAY builds.
    Each row: (kind, key, value, value_colour) with kind in head/kv/sub/foot."""
    WHITE = "#FFFFFF"
    fr = eng.cur
    rows = [("head", "ULF Wolf · v0.1.0", "", WHITE),
            ("kv", "Tier", tier, WHITE)]
    frame_s = leg_s = band_s = u_s = chi_s = DASH
    state_s, state_c = "Awaiting first " + TIER_SHORT[tier] + " frame", WHITE
    if fr is not None:
        frame_s = fmt_tick(fr.L, mintick) + " – " + fmt_tick(fr.H, mintick) + (" ▲" if fr.dir > 0 else " ▼")
        leg_s = f"{fr.legQ:.2f} q"
        if not fr.resolved:
            state_s = "Below resolution"
        else:
            p_d5, p_a4 = f_price(fr.L, fr.H, U_D5), f_price(fr.L, fr.H, U_A4)
            ticks = int(math.floor((p_a4 - p_d5) / mintick + HALF))
            band_s = fmt_tick(p_d5, mintick) + " – " + fmt_tick(p_a4, mintick) + " · " + str(ticks) + " t"
            u, chi, st = eng.readout(close)
            u_s = fmt_signed(u * 100, False) + " %"
            chi_s = fmt_signed(chi, True) + " c"
            state_s = "In band" if st == 0 else ("Above band" if st > 0 else "Below band")
            state_c = AMBER if st == 0 else WHITE
    rows += [("kv", "Frame", frame_s, WHITE), ("kv", "Leg", leg_s, WHITE),
             ("kv", "Band", band_s, WHITE), ("kv", "u", u_s, WHITE),
             ("kv", "χ", chi_s, WHITE), ("kv", "State", state_s, state_c),
             ("sub", "Pivots · obs / exp (N = " + str(eng.N) + ")", "", WHITE)]
    exp = eng.expected()
    for key, name in (("wolf_edges", "Wolf edges"), ("wolf_mid", "Wolf mid"),
                      ("decoy_edges", "Decoy edges"), ("decoy_mid", "Decoy mid")):
        rows.append(("kv", name, f"{eng.obs[key]} / {exp[key]:.1f}", WHITE))
    rows.append(("foot", FOOTER, "", WHITE))
    return rows


# ═════════════════════════════════════════════════════════════════════════════
#  RENDER  (matplotlib, TradingView-dark)
# ═════════════════════════════════════════════════════════════════════════════
AXIS_TXT = "#787B86"
LEGEND_TXT = "#B2B5BE"
GRID = "#1C212D"               # barely off the background
FONT_STACK = ["Inter", "DejaVu Sans"]
TINY_PT = 6.9                  # stands in for Pine size.tiny
DPI = 100
RENDER_AUDIT = {}


def _mpl():
    import matplotlib
    matplotlib.use("Agg")
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    have = {f.name for f in fm.fontManager.ttflist}
    stack = [f for f in FONT_STACK if f in have] or ["DejaVu Sans"]
    plt.rcParams.update({
        "font.family": stack, "font.size": 9, "text.color": AXIS_TXT,
        "axes.unicode_minus": False, "figure.facecolor": BG, "savefig.facecolor": BG,
    })
    return plt


def _candles(ax, tp, i0, i1, px_per_bar):
    from matplotlib.collections import LineCollection, PolyCollection
    wick_up, wick_dn, body_up, body_dn = [], [], [], []
    y0, y1 = ax.get_ylim()
    px_y = (y1 - y0) / (ax.get_window_extent().height)       # price per pixel
    half = max(0.31, 0.5 / px_per_bar)                        # body half-width in bars (>= 1 px wide)
    half = min(half, 0.36)
    for i in range(max(i0, 0), i1 + 1):
        o, h, l, c = tp["O"][i], tp["H"][i], tp["L"][i], tp["C"][i]
        up = c >= o
        lo, hi = min(o, c), max(o, c)
        if hi - lo < px_y:                                    # doji: keep one pixel of body
            mid = (hi + lo) / 2
            lo, hi = mid - px_y / 2, mid + px_y / 2
        (wick_up if up else wick_dn).append([(i, l), (i, h)])
        (body_up if up else body_dn).append([(i - half, lo), (i + half, lo), (i + half, hi), (i - half, hi)])
    wick_lw = 0.72 if px_per_bar < 4 else 0.9
    for wicks, bodies, col in ((wick_up, body_up, UP), (wick_dn, body_dn, DN)):
        ax.add_collection(LineCollection(wicks, colors=col, linewidths=wick_lw, zorder=3, capstyle="butt"))
        ax.add_collection(PolyCollection(bodies, facecolors=col, edgecolors=col,
                                         linewidths=0.25 if px_per_bar < 4 else 0.0, zorder=3.1))


def _time_axis(ax, tp, x0, x1, closeup):
    import datetime as dt
    n = len(tp["T"])
    step = 16 if closeup else 96                              # 4 h / 1 day of 15m bars
    ticks, labels = [], []
    first = int(math.ceil((max(x0, 0) + 0.03 * (x1 - x0)) / step) * step)   # keep labels off the left edge
    for i in range(first, min(int(x1), n - 1) + 1, step):
        d = dt.datetime.fromtimestamp(tp["T"][i] / 1000, dt.timezone.utc)
        if closeup:
            labels.append(d.strftime("%-d %b") if d.hour == 0 else d.strftime("%H:%M"))
        else:
            labels.append(d.strftime("%b") if d.day == 1 else str(d.day))
        ticks.append(i)
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels)


def _dash(style):
    # dash units are line widths (= pixels here): dots 1.5 on / 2 off, dashes 4 on / 4 off
    return {"solid": "-", "dotted": (0, (1.5, 2.0)), "dashed": (0, (4.0, 4.0))}[style]


# label styles: (dx px, dy px, ha, va) of the text relative to the anchor
LABEL_STYLE = {
    "left": (8, 0, "left", "center_baseline"),          # label.style_label_left
    "lower_left": (4, 3, "left", "bottom"),             # label.style_label_lower_left: text above-right
    "upper_left": (4, -3, "left", "top"),               # label.style_label_upper_left: text below-right
    "lower_right": (-4, 3, "right", "bottom"),          # label.style_label_lower_right: text above-left
    "upper_right": (-4, -3, "right", "top"),            # label.style_label_upper_right: text below-left
}


def render_chart(path, tp, tier, asof, n_bars, ylim_fn, title_note, closeup, show_decoy):
    """Chart as Pine would show it with bar `asof` as the current bar."""
    plt = _mpl()
    from matplotlib.patches import Rectangle
    eng = run(tp, tier, MINTICK, upto=asof)
    fr = eng.cur
    W, H = 1600, 900
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    left, right, bottom, top = 10, 68, 30, 58                 # px margins; the top strip holds the legend
    ax = fig.add_axes([left / W, bottom / H, (W - left - right) / W, (H - bottom - top) / H])
    ax.set_facecolor(BG)
    ax_w = W - left - right
    label_px = 66                                             # room right of bar+12 for label text
    base = n_bars + LABEL_PAD + 2
    room = label_px * base / (ax_w - label_px)
    x0 = asof - n_bars + 1 - 1.5
    x_lab = asof + LABEL_PAD
    x1 = x_lab + room
    ppb = ax_w / (x1 - x0)
    ax.set_xlim(x0, x1)
    i0 = max(int(math.floor(x0)), 0)
    els = active_elements(fr, MINTICK, tier, show_decoy) if fr is not None else None
    y_lo, y_hi = ylim_fn(tp, fr, i0, asof)
    ax.set_ylim(y_lo, y_hi)

    # chrome
    ax.grid(True, color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.yaxis.tick_right()
    ax.tick_params(axis="both", length=0, labelsize=8.5, labelcolor=AXIS_TXT, pad=6)
    _time_axis(ax, tp, x0, asof, closeup)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:,.2f}"))

    _candles(ax, tp, i0, asof, ppb)

    px_lw = 72 / DPI                                          # one pixel, in points
    # past frames: one band box each
    for (k0, k1, yd, ya) in past_boxes(eng.frames):
        if k1 < x0 or k0 > x1:
            continue
        ax.add_patch(Rectangle((k0, yd), k1 - k0, ya - yd, facecolor=rgba(AMBER, 92),
                               edgecolor=rgba(AMBER, 75), linewidth=px_lw, zorder=4))
    texts = []
    if els is not None:
        xl = max(fr.kBar, x0)
        for (ya, yb, col, tr) in els["fills"]:
            ax.add_patch(Rectangle((xl, ya), x_lab - xl, yb - ya, facecolor=rgba(col, tr),
                                   edgecolor="none", zorder=4))
        for (y, col, tr, sty) in els["lines"]:
            ax.plot([xl, x_lab], [y, y], color=rgba(col, tr), linewidth=px_lw,
                    linestyle=_dash(sty), solid_capstyle="butt", dash_capstyle="butt", zorder=5)
        for (txt, y, col, sty) in els["labels"]:
            if not (y_lo <= y <= y_hi):
                continue
            dx, dy, ha, va = LABEL_STYLE[sty]
            t = ax.annotate(txt, (x_lab, y), xytext=(dx, dy), textcoords="offset pixels",
                            ha=ha, va=va, fontsize=TINY_PT, color=rgba(col, 20),
                            zorder=6, annotation_clip=False)
            texts.append((txt, t, True))
        for (b, y, txt, col, sty) in els["fixed"]:
            if b < x0 + 2 or not (y_lo <= y <= y_hi):
                continue
            dx, dy, ha, va = LABEL_STYLE[sty]
            t = ax.annotate(txt, (b, y), xytext=(dx, dy), textcoords="offset pixels",
                            ha=ha, va=va, fontsize=TINY_PT, color=rgba(col, 20), zorder=6)
            texts.append((txt, t, False))

    # TradingView-style legend lines (render chrome, not indicator content)
    fig.text((left + 8) / W, 1 - 20 / H, "SYNTH · 15 · twin tape (seed 7)", fontsize=10.5,
             color=LEGEND_TXT, ha="left", va="center")
    fig.text((left + 8) / W, 1 - 40 / H, "ULF Wolf  " + tier + "   " + title_note, fontsize=9,
             color=AXIS_TXT, ha="left", va="center")

    # layout audit: label boxes must not overlap each other, nor the last candle
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    boxes = [(name, t.get_window_extent(rend)) for name, t, _ in texts]
    overlaps = []
    for a in range(len(boxes)):
        for b in range(a + 1, len(boxes)):
            if boxes[a][1].overlaps(boxes[b][1]):
                overlaps.append([boxes[a][0], boxes[b][0]])
    last_candle_px = ax.transData.transform((asof + 0.36, 0))[0]
    level_left = min([t.get_window_extent(rend).x0 for _, t, col in texts if col], default=None)

    def ypx(price):
        return ax.transData.transform((0, price))[1]

    RENDER_AUDIT[os.path.basename(path)] = {
        "asof_bar": asof, "frame_id": None if fr is None else fr.id, "show_decoy": show_decoy,
        "px_per_bar": round(ppb, 2), "labels_drawn": len(boxes), "label_overlaps": overlaps,
        "gap_last_candle_to_labels_px": None if level_left is None else round(level_left - last_candle_px, 1),
        "band_height_px": None if fr is None else round(
            abs(ypx(f_price(fr.L, fr.H, U_A4)) - ypx(f_price(fr.L, fr.H, U_D5))), 1),
        "frame_height_px": None if fr is None else round(abs(ypx(fr.H) - ypx(fr.L)), 1),
        "active_lines_px": None if fr is None else round(
            ax.transData.transform((x_lab, 0))[0] - ax.transData.transform((max(fr.kBar, x0), 0))[0], 1),
        "past_boxes_in_view": sum(1 for (k0, k1, _, _) in past_boxes(eng.frames) if k1 >= x0 and k0 <= x1),
    }
    fig.savefig(path, dpi=DPI)
    plt.close(fig)


def ylim_overview(tp, fr, i0, asof):
    lo = min(tp["L"][i0:asof + 1])
    hi = max(tp["H"][i0:asof + 1])
    if fr is not None:
        lo, hi = min(lo, fr.L), max(hi, fr.H)
    pad = (hi - lo) * 0.045
    return lo - pad, hi + pad


def ylim_closeup(tp, fr, i0, asof):
    return f_price(fr.L, fr.H, HALF - 6 * KAPPA), f_price(fr.L, fr.H, HALF + 6 * KAPPA)


CLOSEUP_CANDLES = 148          # + 12 label bars = ~160 bars wide


def pick_closeup(tp, eng: Engine):
    """Frame version with the most closes inside its band while active, and the
    as-of bar whose trailing window holds the most of them."""
    n = len(tp["C"])
    best = None
    for j, fr in enumerate(eng.frames):
        if not fr.resolved:
            continue
        end = eng.frames[j + 1].kBar if j + 1 < len(eng.frames) else n
        chis = [(f_u(fr.L, fr.H, tp["C"][i]) - HALF) / KAPPA for i in range(fr.kBar, end)]
        cnt = sum(1 for c in chis if abs(c) <= HALF)
        if best is None or cnt > best[0]:
            best = (cnt, fr, end, chis)
    cnt, fr, end, chis = best
    scores = []
    for T in range(fr.kBar, end):
        a = max(fr.kBar, T - CLOSEUP_CANDLES + 1)
        win = chis[a - fr.kBar:T - fr.kBar + 1]
        scores.append((sum(1 for c in win if abs(c) <= HALF), sum(1 for c in win if abs(c) <= 6)))
    top = max(scores)
    asof = fr.kBar + scores.index(top)
    return fr, asof, cnt, top[0]


def render_table(path, rows):
    plt = _mpl()
    from matplotlib.patches import Rectangle
    S = 2                                   # pixel scale
    col_w, row_h, pad = 332, 23, 22
    W, H = col_w + 2 * pad, row_h * len(rows) + 2 * pad
    fig = plt.figure(figsize=(W * S / DPI, H * S / DPI), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), W, H, facecolor=BG, edgecolor="none"))
    ax.add_patch(Rectangle((pad, pad), col_w, row_h * len(rows), facecolor=rgba(TBL_BG, TBL_BG_T),
                           edgecolor=TBL_FRAME, linewidth=S * 72 / DPI))
    fs = 7.5 * S * 72 / DPI                 # ~size.small, in points at this scale
    for r, (kind, key, val, vc) in enumerate(rows):
        y = pad + r * row_h + row_h / 2
        if kind in ("head", "sub"):
            ax.add_patch(Rectangle((pad, pad + r * row_h), col_w, row_h, facecolor=rgba(TBL_HEAD_BG, TBL_HEAD_T),
                                   edgecolor="none"))
            ax.text(pad + col_w / 2, y, key, ha="center", va="center", fontsize=fs,
                    color="#FFFFFF" if kind == "head" else TBL_KEY)
        elif kind == "foot":
            ax.text(pad + col_w / 2, y, key, ha="center", va="center", fontsize=fs, color=TBL_KEY)
        else:
            ax.text(pad + 10, y, key, ha="left", va="center", fontsize=fs, color=TBL_KEY)
            ax.text(pad + col_w - 10, y, val, ha="right", va="center", fontsize=fs, color=vc)
    fig.savefig(path, dpi=DPI)
    plt.close(fig)


# ═════════════════════════════════════════════════════════════════════════════
#  CHECKS
# ═════════════════════════════════════════════════════════════════════════════


def frac(x: float) -> float:
    return x - math.floor(x)


def strip_pine(src: str) -> str:
    """Pine source with string literals emptied and // comments removed."""
    out = []
    for line in src.splitlines():
        res, i, n = [], 0, len(line)
        while i < n:
            ch = line[i]
            if ch in "\"'":
                j = i + 1
                while j < n and line[j] != ch:
                    j += 2 if line[j] == "\\" else 1
                res.append(ch + ch)
                i = j + 1
            elif ch == "/" and i + 1 < n and line[i + 1] == "/":
                break
            else:
                res.append(ch)
                i += 1
        out.append("".join(res))
    return "\n".join(out)


def math_checks(checks, detail):
    exact = math.log2(Fraction(3 ** 12, 2 ** 19))
    d = abs(KAPPA - exact)
    checks["kappa_exact"] = d < 1e-12
    detail["kappa_exact"] = {"kappa": KAPPA, "log2(3^12/2^19)": exact, "abs_diff": d,
                             "qComma_minus_kappa_ln2": Q_COMMA - KAPPA * LN2}

    up, dn = frac(6 * F_FIFTH), frac(-6 * F_FIFTH)
    d_up, d_dn = abs(up - (HALF + KAPPA / 2)), abs(dn - (HALF - KAPPA / 2))
    checks["edges_are_six_fifths"] = d_up < 1e-12 and d_dn < 1e-12
    detail["edges_are_six_fifths"] = {"frac(6f)": up, "1/2+k/2": U_A4, "diff_up": d_up,
                                      "frac(-6f)": dn, "1/2-k/2": U_D5, "diff_dn": d_dn}

    def flip_err(levels):
        return max(min(abs((1 - u) - v) for v in levels) for u in levels)

    jw5 = [U_D5, U_A4, U_TT, U_P4, U_P5, 0.0, 1.0]
    k2 = KAPPA / 2
    full = jw5 + [c + s for c in (U_DCY_LO, U_DCY_HI) for s in (-k2, 0.0, k2)]
    e1, e2 = flip_err(jw5), flip_err(full)
    checks["level_set_flip_invariant"] = e1 < 1e-12 and e2 < 1e-12
    detail["level_set_flip_invariant"] = {"jw5_levels": jw5, "max_flip_error_jw5": e1,
                                          "max_flip_error_with_decoys": e2}

    # J-W6′ decoy: centred midway between the band edge and P5 (and the mirror), off the
    # 13-node chain, its tally zones disjoint from the wolf zones and clear of P4 / P5
    mid_err = max(abs(U_DCY_HI - (U_A4 + U_P5) / 2), abs(U_DCY_LO - (U_D5 + U_P4) / 2))
    chain = {k: frac(k * F_FIFTH) for k in range(-6, 7)}
    inside, clear = [], {}
    for name, c in (("lower", U_DCY_LO), ("upper", U_DCY_HI)):
        lo, hi = c - k2, c + k2
        for k, v in chain.items():
            if lo - TAU <= v <= hi + TAU:
                inside.append([name, k, v])
        clear[name] = {"centre": c, "band": [lo, hi],
                       "nearest_chain_node_gap_from_zones": min(max(lo - TAU - v, v - hi - TAU)
                                                                for v in chain.values()),
                       "gap_P4_P5_from_zones": min(max(lo - TAU - v, v - hi - TAU) for v in (U_P4, U_P5))}
    dz = [(c - TAU, c + TAU) for nm in ("decoy_edges", "decoy_mid") for c in ZONES[nm]]
    wz = [(c - TAU, c + TAU) for nm in ("wolf_edges", "wolf_mid") for c in ZONES[nm]]
    zone_gap = min(max(a0 - b1, b0 - a1) for (a0, a1) in dz for (b0, b1) in wz)
    checks["decoy_clear_of_chain"] = (not inside and mid_err < 1e-12 and zone_gap > 0 and all(
        c["nearest_chain_node_gap_from_zones"] > 0 and c["gap_P4_P5_from_zones"] > 0 for c in clear.values()))
    detail["decoy_clear_of_chain"] = {"offset_from_half": D_DECOY, "midway_error": mid_err,
                                      "chain_nodes": {str(k): v for k, v in chain.items()},
                                      "nodes_inside": inside, "bands": clear,
                                      "min_gap_decoy_zones_to_wolf_zones": zone_gap,
                                      "min_gap_in_kappa": zone_gap / KAPPA}

    iv = sorted((c - TAU, c + TAU, name) for name, cs in ZONES.items() for c in cs)
    gaps = [iv[k + 1][0] - iv[k][1] for k in range(len(iv) - 1)]
    checks["zones_disjoint"] = min(gaps) > 0
    detail["zones_disjoint"] = {"zones": [[a, b, nm] for a, b, nm in iv], "n_zones": len(iv),
                                "min_gap": min(gaps), "min_gap_in_kappa": min(gaps) / KAPPA}


def engine_checks(checks, detail, tape, runs):
    legs, alt, causal, frozen, selfc, expc, tiers = {}, {}, {}, {}, {}, {}, {}
    ok_legs = ok_alt = ok_causal = ok_frozen = ok_self = ok_exp = True
    for tier, eng in runs.items():
        frames = eng.frames
        short = TIER_SHORT[tier]
        # every frame meets the quantum
        raw = [math.log(f.H / f.L) - eng.q for f in frames]
        legs[short] = {"frames": len(frames), "min_legQ": min((f.legQ for f in frames), default=None),
                       "min_lnHL_minus_q": min(raw, default=None)}
        ok_legs &= all(r >= 0 for r in raw)
        # legs alternate; versions within a leg share anchor and direction
        by_leg = {}
        for f, lg in zip(frames, eng.frame_leg):
            by_leg.setdefault(lg, []).append(f)
        leg_ids = sorted(by_leg)
        not_opposite = sum(1 for a, b in zip(leg_ids[:-1], leg_ids[1:])
                           if by_leg[a][0].dir != -by_leg[b][0].dir)
        not_chained = sum(1 for a, b in zip(leg_ids[:-1], leg_ids[1:])
                          if (by_leg[b][0].barA, by_leg[b][0].pA) != (by_leg[a][-1].barS, by_leg[a][-1].pS))
        split_anchor = sum(1 for vs in by_leg.values()
                           if len({(v.tA, v.pA, v.barA, v.dir) for v in vs}) != 1)
        not_extending = sum(1 for vs in by_leg.values() for a, b in zip(vs[:-1], vs[1:])
                            if not (b.pS - a.pS) * a.dir > 0)
        alt[short] = {"legs": len(leg_ids), "versions": len(frames),
                      "max_versions_in_a_leg": max((len(v) for v in by_leg.values()), default=0),
                      "consecutive_legs_not_opposite": not_opposite,
                      "legs_not_starting_at_previous_extreme": not_chained,
                      "legs_with_mixed_anchor_or_dir": split_anchor,
                      "versions_not_extending_their_leg": not_extending}
        ok_alt &= not_opposite == 0 and not_chained == 0 and split_anchor == 0 and not_extending == 0
        # causal: rerun on a tape physically truncated at kBar
        mism, kb = 0, 0
        for f in frames:
            re_eng = run({k: v[:f.kBar + 1] for k, v in tape.items()}, tier, MINTICK)
            twin_f = next((g for g in re_eng.frames if g.id == f.id), None)
            if twin_f != f or (re_eng.frames and re_eng.frames[-1].kBar != f.kBar):
                mism += 1
            if not f.kBar > f.barS:
                kb += 1
        causal[short] = {"frames_rerun": len(frames), "mismatches": mism, "kBar_not_after_barS": kb,
                         "min_kBar_minus_barS": min((f.kBar - f.barS for f in frames), default=None)}
        ok_causal &= mism == 0 and kb == 0
        # frozen: within a version, L,H seen on every active bar equal the values at creation
        by_id = {f.id: f for f in frames}
        seen, drift = {}, 0
        for snap in eng.active:
            if snap is None:
                continue
            fid, L, H = snap
            seen.setdefault(fid, set()).add((L, H))
            if (L, H) != (by_id[fid].L, by_id[fid].H):
                drift += 1
        frozen[short] = {"bars_with_active_frame": sum(1 for s in eng.active if s is not None),
                         "frames_seen_active": len(seen),
                         "max_distinct_LH_per_frame": max((len(v) for v in seen.values()), default=0),
                         "drift_bars": drift}
        ok_frozen &= drift == 0 and all(len(v) == 1 for v in seen.values())
        # no self count
        own = sum(1 for c in eng.counted
                  if c["kBar"] == by_id[c["frame"]].kBar
                  or (c["pivotBar"] == by_id[c["frame"]].barS
                      and c["kind"] == ("PH" if by_id[c["frame"]].dir > 0 else "PL")))
        outside = sum(1 for c in eng.counted if not (0 <= c["u"] < 1))
        unres = sum(1 for c in eng.counted if not by_id[c["frame"]].resolved)
        selfc[short] = {"pivots_counted": len(eng.counted), "sealing_pivots_counted": own,
                        "counted_outside_0_1": outside, "counted_in_unresolved_frame": unres}
        ok_self &= own == 0 and outside == 0 and unres == 0 and len(eng.counted) == eng.N
        # expected = N × width, widths re-measured from the zone intervals
        exp = eng.expected()
        meas = {k: sum(2 * TAU for _ in ZONES[k]) for k in ZONE_ORDER}
        target = {"wolf_edges": KAPPA / 2, "wolf_mid": KAPPA / 4, "decoy_edges": KAPPA, "decoy_mid": KAPPA / 2}
        err = max(abs(exp[k] - eng.N * meas[k]) for k in ZONE_ORDER)
        werr = max(abs(meas[k] - target[k]) for k in ZONE_ORDER)
        relog = {k: sum(1 for c in eng.counted if c["zone"] == k) for k in ZONE_ORDER}
        expc[short] = {"N": eng.N, "observed": dict(eng.obs), "expected": exp,
                       "max_abs_err_expected": err, "max_abs_err_width": werr,
                       "observed_matches_log": relog == eng.obs}
        ok_exp &= err < 1e-9 and werr < 1e-15 and relog == eng.obs
        tiers[short] = {"q": eng.q, "frames": len(frames), "ran_clean": True,
                        "resolved_frames": sum(1 for f in frames if f.resolved)}
    checks["fsm_legs_meet_quantum"] = ok_legs
    detail["fsm_legs_meet_quantum"] = legs
    checks["fsm_legs_alternate"] = ok_alt
    detail["fsm_legs_alternate"] = alt
    checks["fsm_causal"] = ok_causal
    detail["fsm_causal"] = causal
    checks["frames_frozen"] = ok_frozen
    detail["frames_frozen"] = frozen
    checks["tally_no_self_count"] = ok_self
    detail["tally_no_self_count"] = selfc
    checks["tally_expected_consistent"] = ok_exp
    detail["tally_expected_consistent"] = expc
    checks["tiers_all_run"] = len(tiers) == 3 and all(t["ran_clean"] for t in tiers.values())
    detail["tiers_all_run"] = tiers


TYPED_FORBIDDEN = ["0.0195", "0.4902", "0.5097", "0.4150", "0.5849", "1.0136", "0.1534", "0.8465", "0.3465",
                   "0.4526", "0.5473", "0.0473"]      # last three: J-W6′ decoy centres and their offset


def pine_checks(checks, detail):
    keys = ["pine_version_6", "pine_no_lookahead", "pine_no_typed_constants", "pine_plot_budget",
            "pine_footer_exact", "pine_engine_display_split", "no_fold_objects"]
    if not os.path.exists(PINE_PATH):
        for k in keys:
            checks[k] = False
            detail[k] = {"error": "pine file missing"}
        return
    src = open(PINE_PATH, encoding="utf-8").read()
    code = strip_pine(src)
    lines = src.splitlines()

    first = next((ln.strip() for ln in lines if ln.strip()), "")
    checks["pine_version_6"] = first == "//@version=6"
    detail["pine_version_6"] = {"first_line": first, "sha256": hashlib.sha256(src.encode()).hexdigest()[:12],
                                "lines": len(lines)}

    pats = {"request.": r"\brequest\s*\.", "lookahead": r"lookahead", "security(": r"\bsecurity\s*\(",
            "negative offset": r"\boffset\s*=\s*-", "negative history index": r"\[\s*-",
            "plot offset": r"\bplot\w*\s*\([^)]*offset"}
    hits = {k: len(re.findall(p, code)) for k, p in pats.items()}
    hits_all_text = len(re.findall(r"request\.security|lookahead", src))
    checks["pine_no_lookahead"] = sum(hits.values()) == 0 and hits_all_text == 0
    detail["pine_no_lookahead"] = {"hits_in_code": hits, "hits_incl_comments_and_strings": hits_all_text}

    # numeric literals: scan the whole text (comments and strings too), colours removed
    no_hex = re.sub(r"#[0-9A-Fa-f]{6,8}\b", "", src)
    decimals = re.findall(r"(?<![\w.])\d*\.\d+(?:[eE][-+]?\d+)?", no_hex)
    levels = {"kappa": KAPPA, "d5": U_D5, "A4": U_A4, "P4": U_P4, "P5": U_P5, "comma_ratio": 2 ** KAPPA,
              "decoy_lo": U_DCY_LO, "decoy_hi": U_DCY_HI, "decoy_offset": D_DECOY, "ln2/2": LN2 / 2,
              "tau": TAU, "ln2": LN2,
              "ln3": LN3, "log2_3": LOG2_3, "qComma": Q_COMMA, "qLimma": Q_LIMMA, "qTone": Q_TONE,
              "fifth": 3 / 2, "fourth": 4 / 3, "tone": 9 / 8}
    bad = []
    for lit in decimals:
        norm = lit if not lit.startswith(".") else "0" + lit
        if any(norm.startswith(f) for f in TYPED_FORBIDDEN):
            bad.append(lit)
            continue
        v = float(lit)
        digits = len(norm.split(".")[1].split("e")[0].split("E")[0])
        if digits >= 3 and any(abs(v - lv) < 10 ** (-digits) for lv in levels.values()):
            bad.append(lit)
    code_decimals = sorted(set(re.findall(r"(?<![\w.])\d*\.\d+(?:[eE][-+]?\d+)?",
                                          re.sub(r"#[0-9A-Fa-f]{6,8}\b", "", code))))
    checks["pine_no_typed_constants"] = not bad
    detail["pine_no_typed_constants"] = {"forbidden_prefixes": TYPED_FORBIDDEN, "matches": bad,
                                         "distinct_decimal_literals_in_code": code_decimals,
                                         "math_log_calls": len(re.findall(r"\bmath\.log\s*\(", code))}

    plots = re.findall(r"(?<![\w.])(plot\w*|fill|hline|bgcolor|barcolor)\s*\(", code)
    checks["pine_plot_budget"] = len(plots) * 2 <= 64
    detail["pine_plot_budget"] = {"plot_fill_hline_calls": len(plots), "worst_case_budget_used": len(plots) * 2,
                                  "limit": 64}

    quoted = '"' + FOOTER + '"'
    checks["pine_footer_exact"] = src.count(quoted) == 1
    detail["pine_footer_exact"] = {"footer": FOOTER, "occurrences_as_string_literal": src.count(quoted)}

    code_lines = code.splitlines()
    eng_at = [k for k, ln in enumerate(lines) if re.match(r"^//\s+ENGINE\b", ln)]
    dis_at = [k for k, ln in enumerate(lines) if re.match(r"^//\s+DISPLAY\b", ln)]
    ok = len(eng_at) == 1 and len(dis_at) == 1 and eng_at[0] < dis_at[0]
    d = {"engine_marker_lines": [k + 1 for k in eng_at], "display_marker_lines": [k + 1 for k in dis_at]}
    if ok:
        eng_code = "\n".join(code_lines[eng_at[0]:dis_at[0]])
        dis_code = "\n".join(code_lines[dis_at[0]:])
        pre_code = "\n".join(code_lines[:eng_at[0]])
        draw = re.findall(r"(?<![\w.])(line|box|label|table|linefill|polyline)\s*[.(]", eng_code)
        draw += re.findall(r"(?<![\w.])(plot\w*|fill|hline|bgcolor|barcolor)\s*\(", eng_code)
        # DISPLAY never feeds ENGINE: no write to any engine-declared name or engine object field
        eng_names = set(re.findall(r"^(?:var\s+)?(?:const\s+)?(?:[A-Za-z_][\w.<>]*\s+)([A-Za-z_]\w*)\s*=(?!=)",
                                   eng_code, flags=re.M))
        writes = [m for m in re.findall(r"^\s*([A-Za-z_][\w.]*)\s*(?::=|\+=|-=|\*=|/=)", dis_code, flags=re.M)
                  if m.split(".")[0] in eng_names]
        dis_in_pre = re.findall(r"(?<![\w.])(line|box|label|table|linefill)\s*\.", pre_code)
        ok = not draw and not writes
        d.update({"engine_code_lines": dis_at[0] - eng_at[0], "display_code_lines": len(lines) - dis_at[0],
                  "drawing_calls_in_engine": draw, "engine_names_tracked": len(eng_names),
                  "display_writes_to_engine_names": writes, "drawing_refs_before_engine": len(dis_in_pre),
                  "confirmed_guards_in_engine": len(re.findall(r"barstate\.isconfirmed", eng_code)),
                  "display_draw_calls": len(re.findall(r"\b(?:line|box|label|table|linefill)\.\w+\s*\(", dis_code))})
    checks["pine_engine_display_split"] = ok
    detail["pine_engine_display_split"] = d

    # J-W7 withdrawn: nothing of the octave folds may remain, comments included
    marks = len(re.findall(r"8v[ab]", src, flags=re.I))
    fold_inputs = [ln.strip() for ln in lines if re.search(r"\binput\b", ln) and re.search(r"fold", ln, flags=re.I)]
    fold_code = len(re.findall(r"fold", code, flags=re.I))
    fold_strings = [m for m in re.findall(r'"[^"\n]*"', src) if re.search(r"fold", m, flags=re.I)]
    checks["no_fold_objects"] = marks == 0 and not fold_inputs and fold_code == 0 and not fold_strings
    detail["no_fold_objects"] = {"8va_8vb_occurrences_anywhere": marks, "fold_inputs": fold_inputs,
                                 "fold_identifiers_in_code": fold_code, "fold_string_literals": fold_strings}


NULL_SEEDS = range(100, 140)
NULL_TOLERANCE = 0.10            # PLAN P1-F1; a pre-set bar, not a tuning target


def null_bias_check(checks, detail):
    """Noise-only base rates: pooled obs/exp per class over 40 other seeds of the
    same tape generator. Reported as measured; nothing is tuned to it."""
    out, ok = {}, True
    for tier in (TIER_LIMMA, TIER_COMMA):
        N, obs = 0, {k: 0 for k in ZONE_ORDER}
        for seed in NULL_SEEDS:
            eng = run(make_tape(seed), tier, MINTICK)
            N += eng.N
            for k in ZONE_ORDER:
                obs[k] += eng.obs[k]
        ratio = {k: obs[k] / (N * ZONE_WIDTH[k]) for k in ZONE_ORDER}
        diff = abs(ratio["wolf_edges"] - ratio["decoy_edges"])
        ok &= diff <= NULL_TOLERANCE
        out[TIER_SHORT[tier]] = {"pooled_N": N, "observed": obs,
                                 "expected": {k: N * ZONE_WIDTH[k] for k in ZONE_ORDER},
                                 "obs_over_exp": ratio, "abs_diff_wolf_edges_vs_decoy_edges": diff,
                                 "within_tolerance": diff <= NULL_TOLERANCE}
    checks["null_bias_small"] = ok
    detail["null_bias_small"] = {"seeds": [NULL_SEEDS.start, NULL_SEEDS.stop - 1], "tolerance": NULL_TOLERANCE,
                                 "tiers": out}


def live_frame_stats(tape, eng: Engine) -> dict:
    """How well the live-leg frame keeps price inside its octave (J-W4′)."""
    n = len(tape["C"])
    frames = eng.frames
    with_close, legs_with_close = 0, set()
    for j, fr in enumerate(frames):
        end = frames[j + 1].kBar if j + 1 < len(frames) else n
        if any(abs((f_u(fr.L, fr.H, tape["C"][i]) - HALF) / KAPPA) <= HALF for i in range(fr.kBar, end)):
            with_close += 1
            legs_with_close.add(eng.frame_leg[j])
    by_id = {f.id: f for f in frames}
    outside = run_len = max_run = active = 0
    for i, snap in enumerate(eng.active):
        if snap is None:
            continue
        active += 1
        fr = by_id[snap[0]]
        u = f_u(fr.L, fr.H, tape["C"][i])
        if 0 <= u <= 1:
            run_len = 0
        else:
            outside += 1
            run_len += 1
            max_run = max(max_run, run_len)
    u, chi, st = eng.readout(tape["C"][-1])
    return {"versions": len(frames), "legs": eng.legs,
            "versions_with_a_close_in_band_while_active": with_close,
            "legs_with_a_close_in_band_while_active": len(legs_with_close),
            "bars_with_active_frame": active, "bars_with_close_outside_octave": outside,
            "longest_run_of_closes_outside_octave": max_run,
            "last_bar_u": u, "last_bar_chi": chi, "last_bar_state": st}


# ═════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═════════════════════════════════════════════════════════════════════════════
CHECK_ORDER = [
    "kappa_exact", "edges_are_six_fifths", "level_set_flip_invariant", "decoy_clear_of_chain",
    "zones_disjoint", "fsm_legs_meet_quantum", "fsm_legs_alternate", "fsm_causal", "frames_frozen",
    "tally_no_self_count", "tally_expected_consistent", "tiers_all_run", "pine_version_6",
    "pine_no_lookahead", "pine_no_typed_constants", "pine_plot_budget", "pine_footer_exact",
    "pine_engine_display_split", "no_fold_objects", "null_bias_small",
]


def main() -> int:
    os.makedirs(SHOTS, exist_ok=True)
    tape = make_tape()
    n = len(tape["C"])
    checks, detail = {}, {}

    math_checks(checks, detail)
    runs = {}
    try:
        for tier in TIERS:
            runs[tier] = run(tape, tier, MINTICK)
        engine_checks(checks, detail, tape, runs)
    except Exception as exc:                                   # a tier that cannot run is a failed check
        for k in CHECK_ORDER[5:12]:                           # the seven engine checks
            checks.setdefault(k, False)
            detail.setdefault(k, {"error": repr(exc)})
    pine_checks(checks, detail)
    null_bias_check(checks, detail)

    # renders (Limma tier): 01 with the decoy at its default (off), 02 with it on
    eng = runs[TIER_LIMMA]
    render_chart(os.path.join(SHOTS, "01_overview.png"), tape, TIER_LIMMA, n - 1, 900, ylim_overview,
                 "as of last bar", closeup=False, show_decoy=False)
    fr, asof, cnt, top = pick_closeup(tape, eng)
    render_chart(os.path.join(SHOTS, "02_band_closeup.png"), tape, TIER_LIMMA, asof, CLOSEUP_CANDLES,
                 ylim_closeup, f"version {fr.id} · as of bar {asof} · decoy shown", closeup=True,
                 show_decoy=True)
    rows = table_rows(eng, tape["C"][-1], TIER_LIMMA, MINTICK)
    render_table(os.path.join(SHOTS, "03_table.png"), rows)

    out = {k: bool(checks.get(k, False)) for k in CHECK_ORDER}
    detail["_tape"] = {"seed": TAPE_SEED, "bars": n, "mintick": MINTICK, "first_close": tape["C"][0],
                       "last_close": tape["C"][-1], "min_low": min(tape["L"]), "max_high": max(tape["H"]),
                       "sha256": hashlib.sha256(json.dumps(tape, sort_keys=True).encode()).hexdigest()[:12]}
    detail["_live_frame"] = {TIER_SHORT[t]: live_frame_stats(tape, e) for t, e in runs.items()}
    detail["_renders"] = {"closeup": {"frame_id": fr.id, "frame": asdict(fr), "asof_bar": asof,
                                      "closes_in_band_while_active": cnt, "closes_in_band_in_window": top},
                          "layout_audit": RENDER_AUDIT,
                          "table_rows": [[r[1], r[2]] for r in rows]}
    out["detail"] = detail
    with open(CHECKS_PATH, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    n_true = sum(1 for k in CHECK_ORDER if out[k])
    print(f"checks: {n_true}/{len(CHECK_ORDER)} true")
    for k in CHECK_ORDER:
        if not out[k]:
            print("  FALSE", k, json.dumps(detail.get(k), ensure_ascii=False)[:400])
    for name, a in RENDER_AUDIT.items():
        print(" ", name, json.dumps(a))
    print("  live frame (Limma):", json.dumps(detail["_live_frame"]["Limma"]))
    for t, v in detail["null_bias_small"]["tiers"].items():
        print("  null", t, {k: round(r, 3) for k, r in v["obs_over_exp"].items()},
              "diff", round(v["abs_diff_wolf_edges_vs_decoy_edges"], 3))
    for r in rows:
        print("   |", r[1], "|", r[2])
    return 0 if n_true == len(CHECK_ORDER) else 1


if __name__ == "__main__":
    sys.exit(main())
