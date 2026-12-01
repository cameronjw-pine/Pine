#!/usr/bin/env python3
"""Twin · scene builder (brief C).

Reads the cached 1-minute EURUSD file as text, resamples one New York day plus the evening
before to five-minute bars, and writes

    .cache/C/tape_5m.csv  the candle tape (288 bars, New York time): resampled market data,
                          git-ignored, never committed
    twin/scene.json       the facts both display languages read; it names the tape, it does
                          not hold it

Everything under "day" is computed from the tape with the baseline's own formulas, ported by
reading ICT_Range_Engine_v6.6.3.pine (line numbers in the comments are baseline lines).
Everything under "modules" and the module rows of "panel" is an illustrative placement, marked
"illustrative": true with a "basis" line. They are design material, not research output.

The downloaded file is untrusted data. Run isolated, standard library only:

    python3 -I ict-re/twin/build_scene.py [path-to-csv]

It never executes, imports or evals anything from the cache.
"""
import collections
import datetime as dt
import hashlib
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_EVEN
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

SOURCE = {
    "repository": "https://github.com/asiertrades/HISDATA-EURUSD",
    "commit": "7057b9fd5cc1797cb551b70929b93ffdd2945436",
    "url": "https://raw.githubusercontent.com/asiertrades/HISDATA-EURUSD/"
           "7057b9fd5cc1797cb551b70929b93ffdd2945436/DAT_ASCII_EURUSD_M1_2025.csv",
    "sha256": "d476f9b73a5210e5dd0a7a2f1b2e6da28fbc6ee9b124b05a04c892bd8731d984",
    "bytes": 20092536,
    "format": "YYYYMMDD HHMMSS;open;high;low;close;volume  (bid, one row per minute with a quote)",
}
CACHE = os.path.join(ROOT, ".cache", "C")
DEFAULT_RAW = os.path.join(CACHE, "histdata_eurusd", "DAT_ASCII_EURUSD_M1_2025.csv")
TAPE = os.path.join(CACHE, "tape_5m.csv")

DAY = dt.date(2025, 2, 25)                     # the New York day of the scene (a Tuesday)
WINDOW_FROM = dt.datetime(2025, 2, 24, 15, 0)  # one hour before the Float, so its left edge shows
LAST_BAR = dt.datetime(2025, 2, 25, 14, 55)    # the bar still forming; the clock reads 14:58
CLOCK = "14:58"
CONTEXT_FROM = dt.datetime(2025, 1, 20, 0, 0)  # lead-in for daily ranges, H4 pivots, swings
PIP = 0.0001
MINTICK = 0.00001
M5 = dt.timedelta(minutes=5)
H1 = dt.timedelta(hours=1)
NY = ZoneInfo("America/New_York")
SERVER = ZoneInfo("Europe/Athens")             # EET / EEST: the "server time" the stamps trail by 7 h


def px(p):
    return None if p is None else round(p + 0.0, 5)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M")


def fmt_hash(x, pattern="#.##"):
    """Pine str.tostring(x, "#.#") / "#.##": half-even, trailing zeros dropped."""
    places = len(pattern.split(".")[1]) if "." in pattern else 0
    q = Decimal(1).scaleb(-places)
    d = Decimal(repr(round(x, 9))).quantize(q, rounding=ROUND_HALF_EVEN)
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


def fmt_tick(p):
    return "%.5f" % p


# ─── 1. The file ────────────────────────────────────────────────────────────────────────────
def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stamp_to_ny(stamp):
    """The file's stamps open the week at 17:00 except between the US and EU clock changes,
    so they are New York wall time on the EU calendar: server time (EET/EEST) less seven hours."""
    server = (stamp + dt.timedelta(hours=7)).replace(tzinfo=SERVER)
    return server.astimezone(NY).replace(tzinfo=None)


def read_minutes(path, t_from, t_to):
    rows = []
    with open(path, "r", newline="") as fh:
        for line in fh:
            parts = line.strip().split(";")
            if len(parts) != 6:
                continue
            stamp = dt.datetime.strptime(parts[0], "%Y%m%d %H%M%S")
            if stamp < t_from - dt.timedelta(hours=2) or stamp >= t_to + dt.timedelta(hours=2):
                continue
            t = stamp_to_ny(stamp)
            # Both readings of the stamp clock (documented fixed EST; observed EU-shifted New York)
            # agree while the US is on standard time and the EU on winter time. Stay inside that.
            if t != stamp:
                raise SystemExit("stamp and New York time differ at %s: outside the safe window" % stamp)
            if t_from <= t < t_to:
                rows.append((t, float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])))
    return rows


def resample(rows, key):
    out = collections.OrderedDict()
    for t, o, h, l, c in rows:
        k = key(t)
        b = out.get(k)
        if b is None:
            out[k] = [o, h, l, c]
        else:
            if h > b[1]:
                b[1] = h
            if l < b[2]:
                b[2] = l
            b[3] = c
    return out


def key_m5(t):
    return t.replace(minute=t.minute - t.minute % 5, second=0, microsecond=0)


def key_h1(t):
    return t.replace(minute=0, second=0, microsecond=0)


def key_h4(t):
    """Four-hour bars of a 17:00 New York session: 17, 21, 01, 05, 09, 13."""
    s = t - dt.timedelta(hours=17)
    s = s.replace(hour=s.hour - s.hour % 4, minute=0, second=0, microsecond=0)
    return s + dt.timedelta(hours=17)


def key_d(t):
    """Daily bars 17:00 → 17:00 New York, named by the date they close on."""
    return (t + dt.timedelta(hours=7)).date()


# ─── 2. Day engine, ported ──────────────────────────────────────────────────────────────────
def f_r1sf(x):                                   # 504–506
    m = 10 ** math.floor(math.log10(max(x, MINTICK)))
    return max(round(x / m) * m, MINTICK)


def f_rnd(p, adr5):                              # 507–509
    step = f_r1sf(adr5 / 10.0)
    return round(p / step) * step


def phase_text(tmins, in_float, in_lo, in_lc, lokz="0200-0400"):   # 1185–1198
    if in_float:
        return "Float — book building"
    if tmins < 30:
        return "Seed box 00:00–00:30"
    if tmins < 120:
        return "Pre-London (no entries before 02:00)"
    if in_lo:
        return "LONDON KZ " + lokz
    if tmins < 300:
        return "Late London window (to 05:00)"
    if tmins < 420:
        return "London lunch 05:00–07:00 (retrace)"
    if tmins < 510:
        return "07:00 — pay-yourself checkpoint"
    if tmins < 540:
        return "NY KZ — embargo lifts ~08:30"
    if tmins < 630:
        return "SURGE 09:00–10:30 (extension decision)"
    if in_lc:
        return "COMPLETION 10:00–12:00 (high ~70% by 11:00)"
    if tmins < 840:
        return "Late range (out by 14:00)"
    if tmins < 900:
        return "CAPPED — bond close 14:00–15:00"
    return "Day done — the float builds from 16:00"


def build_day(m5, d_bars):
    d0 = dt.datetime.combine(DAY, dt.time(0, 0))
    keys = [k for k in m5 if WINDOW_FROM <= k <= LAST_BAR]
    expect = int((LAST_BAR - WINDOW_FROM) / M5) + 1
    if len(keys) != expect:
        raise SystemExit("tape has %d bars, expected %d" % (len(keys), expect))
    for a, b in zip(keys, keys[1:]):
        if b - a != M5:
            raise SystemExit("gap in the tape at %s" % a)

    def tm(k):
        return k.hour * 60 + k.minute

    # Float 16:00–00:00 (625): high, low; start and end observed, contiguous.
    fl = [k for k in keys if d0 - dt.timedelta(hours=8) <= k < d0]
    assert len(fl) == 96 and fl[0].hour == 16 and fl[0].minute == 0
    u_hi = max(m5[k][1] for k in fl)
    u_lo = min(m5[k][2] for k in fl)
    size = u_hi - u_lo                                            # 881–882, half unit off, snap off
    bound_at = d0 + M5                                            # close of the 00:00 bar (918)
    t_end = bound_at + dt.timedelta(hours=24)                     # 941
    o_mid = m5[d0][0]                                             # 582
    confirmed = [k for k in keys if k < LAST_BAR]                 # the last bar is still forming
    observed = [k for k in confirmed if k >= bound_at]            # obsOK (1005)

    # ADR5: mean range of the five completed daily bars before today's (494).
    today_d = key_d(d0)
    prev_days = [(d, v) for d, v in d_bars.items() if d < today_d]
    adr5 = sum(v[1] - v[2] for _, v in prev_days[-5:]) / 5.0
    adr_days = [str(d) for d, _ in prev_days[-5:]]

    # Big-range count at the roll (673–677): yesterday's New York-date range against 1.25 × ADR5.
    mon = [k for k in m5 if dt.datetime.combine(DAY - dt.timedelta(days=1), dt.time(0, 0)) <= k < d0]
    prev_range = max(m5[k][1] for k in mon) - min(m5[k][2] for k in mon)
    big_consec = 1 if prev_range >= 1.25 * adr5 else 0           # 0 here whatever came before

    bias, objective = 1, (2 if big_consec >= 2 else 3)           # Manual Bullish; 917–918
    rungs = []
    for i in range(4):                                            # 955–972
        k = i + 1
        y = u_hi + k * size
        is_obj, beyond = k == objective, k > objective
        rungs.append({
            "code": "+%d" % k, "k": k, "side": "with", "price": px(y),
            "objective": is_obj, "beyond_objective": beyond,
            "touched": any(m5[b][1] >= y for b in observed),      # 1211–1218
            "v663": {"line_transp": 15 if is_obj else min(78, 45 + i * 10),
                     "style": "solid" if is_obj else "dashed" if beyond else "dotted",
                     "width": 2 if is_obj else 1, "tag_transp": 15 if is_obj else 50},
        })
    y = u_lo - size                                               # 973–988
    rungs.append({
        "code": "−1", "k": -1, "side": "against", "price": px(y),
        "objective": False, "beyond_objective": False,
        "touched": any(m5[b][2] <= y for b in observed),
        "v663": {"line_transp": 25, "style": "dotted", "width": 1, "tag_transp": 35},
    })

    # Seed boxes 00:00–00:30 (616–620): today's and yesterday's (the pool keeps four, each 24 h).
    def seed(day0):
        ks = [k for k in m5 if day0 <= k < day0 + dt.timedelta(minutes=30)]
        assert len(ks) == 6
        return {"start": iso(day0), "end": iso(day0 + dt.timedelta(hours=24)),
                "high": px(max(m5[k][1] for k in ks)), "low": px(min(m5[k][2] for k in ks))}

    # London 01:00–05:00 extremes, drawn at 05:00 for nine hours (1082–1096).
    lon = [k for k in keys if k >= d0 and 60 <= tm(k) < 300]
    lon_hi, lon_lo = max(m5[k][1] for k in lon), min(m5[k][2] for k in lon)
    ldn_from = d0 + dt.timedelta(hours=5)

    # Judas (1100–1128): the first settled bar inside 02:00–04:00 whose own excursion below the
    # open is inside 15–30 % of ADR5 (cap 33 %), no overshoot of 60 % before it.
    j_min, j_max, j_cap, j_abort = 0.15 * adr5, 0.30 * adr5, 0.33 * adr5, 0.60 * adr5
    below, judas = 0.0, None
    for k in confirmed:
        if k < d0:
            continue
        drop = o_mid - m5[k][2]
        if tm(k) < 420:
            below = max(below, drop)
        if judas is None and 120 <= tm(k) < 240 and j_min <= drop <= j_max and drop <= j_cap and below < j_abort:
            judas = {"bar": iso(k), "low": px(m5[k][2]), "drop_pips": round(drop / PIP, 1)}
    if judas is None:
        raise SystemExit("the Judas rule does not fire on this tape")

    # Seek & Destroy lockout (1108–1117), for the template text.
    tol_abs = size * 0.10                                         # 1016
    last_side, alt, hi_swept, lo_swept = 0, 0, False, False
    for k in observed:
        if tm(k) >= 300:
            if m5[k][1] > lon_hi + tol_abs and last_side != 1:
                alt, last_side, hi_swept = alt + 1, 1, True
            if m5[k][2] < lon_lo - tol_abs and last_side != -1:
                alt, last_side, lo_swept = alt + 1, -1, True
    sd_lockout = hi_swept and lo_swept and alt >= 3

    max_up = max((m5[k][1] - u_hi) / size for k in observed)      # 1133–1137
    max_dn = max((u_lo - m5[k][2]) / size for k in observed)
    last = m5[LAST_BAR]
    dev_pos = (last[1] - u_hi) / size                             # 1138, the forming bar's high
    back_inside = last[3] < u_hi + 1 * size                       # 1164
    tgt_raw = u_hi + objective * size                             # 1153
    tgt_round = f_rnd(tgt_raw, adr5)                              # 575–577 with snapping off
    tmins = tm(LAST_BAR)

    if sd_lockout:                                                # 1169–1184, the branches that can apply
        template = "SEEK & DESTROY — stand down"
    elif max_up >= 3:
        template = "Classic delivery (+3)"
    elif max_up >= 2 and tmins >= 420 and back_inside:
        template = ("Reversal (NY open, +" if tmins < 600 else "Reversal (London close, +") + "2 reach)"
    elif tmins >= 420 and max_up < 1.2 and big_consec >= 2:
        template = "Z-Day (pause after expansion)"
    elif below >= j_abort:
        template = "Overshoot beyond the open — London stood down · watch 05:00–07:00 comeback, NY"
    else:
        template = "Classic armed — submit to time"               # the trigger fired today

    round_txt = " (≈ " + fmt_tick(tgt_round) + ")" if abs(tgt_raw - tgt_round) >= MINTICK else ""
    weekday = {0: "Monday", 1: "Tuesday ★ (70% weekly extreme)", 2: "Wednesday",
               3: "Thursday (tail)", 4: "Friday (tail)"}[DAY.weekday()]          # 3316–3320
    panel = {
        "title": "ICT RANGE ENGINE",
        "clock": CLOCK + " NY",
        "bias": "BULLISH", "bias_source": "manual · big×%d" % big_consec,
        "bias_text": "BULLISH  (manual · big×%d)" % big_consec,              # 3337
        "day_text": weekday,
        "phase": phase_text(tmins, False, False, False),
        "template": template,
        "unit_text": "Float  " + fmt_hash(size / PIP, "#.#") + " pips (= 1 dev)",       # 3327–3329
        "unit_source": "Float", "unit_pips": fmt_hash(size / PIP, "#.#"), "unit_flags": [],
        "position_text": fmt_hash(dev_pos) + " dev (max " + fmt_hash(max_up) + ")",    # 3342
        "position": fmt_hash(dev_pos), "position_max": fmt_hash(max_up),
        "draw_text": "+%d dev → " % objective + fmt_tick(tgt_raw) + round_txt,     # 3344
        "draw_rung": "+%d" % objective, "draw_price": fmt_tick(tgt_raw),
        "notes_text": "tol ±" + fmt_hash(tol_abs / PIP, "#.#") + " pips",          # 3345
        "footer": "manage by clock, not emotion",                                       # 3346
    }

    day = {
        "computed": True,
        "inputs_changed_from_default": {"Bias source": "Manual Bullish", "Show live order blocks": True},
        "float": {"start": iso(fl[0]), "end": iso(d0), "high": px(u_hi), "low": px(u_lo)},
        "unit": {"source": "Float", "high": px(u_hi), "low": px(u_lo), "size": px(size),
                 "pips": round(size / PIP, 1), "start": iso(fl[0]), "known_at": iso(bound_at),
                 "bound_at": iso(bound_at), "t_end": iso(t_end), "partial": False},
        "bias": bias, "objective": objective, "active_objective": objective,
        "rungs": rungs,
        "eq": px((u_hi + u_lo) / 2.0),
        "fib_up": px(u_lo + 0.618 * size), "fib_dn": px(u_hi - 0.618 * size),
        "midnight_open": {"time": iso(d0), "end": iso(d0 + dt.timedelta(hours=24)), "price": px(o_mid)},
        "seed": seed(d0),
        "previous_seeds": [seed(d0 - dt.timedelta(days=1))],
        "london": {"from": iso(ldn_from), "to": iso(ldn_from + dt.timedelta(hours=9)),
                   "low": px(lon_lo), "high": px(lon_hi), "protective": "low"},
        "adr5": px(adr5), "adr5_pips": round(adr5 / PIP, 1), "adr5_days": adr_days,
        "big_consec": big_consec,
        "judas": {"illustrative": True,
                  "basis": "the bar the ported rule fires on (1100–1128): first settled bar in 02:00–04:00 "
                           "whose low is 15–30 % of ADR5 below the midnight open; ADR5 from this twin's own "
                           "17:00-to-17:00 daily bars",
                  "band_pips": [round(j_min / PIP, 1), round(j_max / PIP, 1)], **judas},
        "sd_lockout": sd_lockout,
        "max_up": round(max_up, 4), "max_dn": round(max_dn, 4), "dev_pos": round(dev_pos, 4),
        "target_raw": px(tgt_raw), "target_round": px(tgt_round), "tol_abs": px(tol_abs),
        "last_bar": iso(LAST_BAR), "last_close": px(last[3]),
        "day_high": px(max(m5[k][1] for k in keys if k >= d0)),
        "day_low": px(min(m5[k][2] for k in keys if k >= d0)),
    }
    return keys, day, panel


# ─── 3. Illustrative module placements ──────────────────────────────────────────────────────
def pivots(bars, keys, shoulder, want_high):
    """ta.pivothigh / ta.pivotlow(shoulder, shoulder): index → value, known `shoulder` bars later."""
    out = {}
    col = 1 if want_high else 2
    for i in range(shoulder, len(keys) - shoulder):
        v = bars[keys[i]][col]
        side = [bars[keys[j]][col] for j in range(i - shoulder, i + shoulder + 1) if j != i]
        if all(v > x for x in side) if want_high else all(v < x for x in side):
            out[i] = v
    return out


def build_profile(h1, h4):
    """One H1 buy profile, placed by hand on the hours above the market and then walked through
    the stage rules of profileStep (1825–2092) on the real hourly bars."""
    hk = list(h1.keys())
    box = [k for k in hk if dt.datetime(2025, 2, 23, 20) <= k <= dt.datetime(2025, 2, 24, 0)]
    top, bottom = max(h1[k][1] for k in box), min(h1[k][2] for k in box)
    height = top - bottom
    tol = 0.25 * height                                            # profileTouch × H
    i_dep = next(i for i, k in enumerate(hk) if k > box[-1] and h1[k][2] < bottom and h1[k][1] <= top)
    dep = hk[i_dep]

    # Destination: the H4 old low known when the departure hour opens (level set slot 3, kind 22).
    k4 = list(h4.keys())
    piv4 = pivots(h4, k4, 2, False)
    known = [(i, v) for i, v in piv4.items() if k4[i + 2] + dt.timedelta(hours=4) <= dep]
    dest_i, dest = known[-1]
    assert dest <= bottom - 1.0 * height                           # profileRun × H

    ph = pivots(h1, hk, 2, True)
    stage, extreme, extreme_at, wall, proof_at = 1, None, None, None, None
    last_down = at_extreme = block = None
    returns, departed, run_high, first_return = 0, False, None, None
    ended = None
    last_closed = dt.datetime(2025, 2, 25, 13)                     # the 14:00 hour is still open at 14:58
    for i in range(i_dep, len(hk)):
        k = hk[i]
        if k > last_closed:
            break
        o, h, l, c = h1[k]
        fresh = False
        if stage == 1:
            if h > top:
                ended = "failed"
                break
            if l <= dest + tol:
                stage, extreme, extreme_at, fresh = 2, l, k, True
        if stage == 2:
            if l < extreme:
                extreme, extreme_at, fresh = l, k, True
            if fresh:
                wall = h1[hk[i - 1]][1]                            # C-28 fallback: the bar before
                at_extreme = (h, o, l, k) if c < o else last_down  # C-30
            known_p = [(j, v) for j, v in ph.items() if j + 2 <= i and dep <= hk[j] < extreme_at]
            if known_p:
                wall = known_p[-1][1]
            if c < dest - 1.0 * height:
                ended = "lvl failed"
                break
            if c > wall:
                stage, proof_at, block = 3, k, at_extreme
                run_high, departed = h, c > block[0]
                if h > top:
                    ended = "cleared"
                    break
            elif h > top:
                ended = "unresolved"
                break
        elif stage == 3:
            if h > top or c < extreme:
                ended = "cleared or failed"
                break
            if departed and l <= block[0] + tol:
                returns += 1
                departed = False
                first_return = first_return or k
            if l < extreme:
                extreme, extreme_at = l, k
            departed = departed or c > block[0]
            run_high = max(run_high, h)
        if stage in (1, 2) and c < o:
            last_down = (h, o, l, k)
    if ended or stage != 3:
        raise SystemExit("the placed profile is not at stage 3 on this tape (%s)" % ended)

    return {
        "illustrative": True,
        "basis": "placed by hand: the Sunday-evening hours 20:00–01:00 above the market stand in for the "
                 "original consolidation (five H1 bars; the baseline asks for eight and would not box them). "
                 "From there the stage rules of profileStep are walked on the real H1 bars: mapped level = the "
                 "H4 old low known at departure, then extreme, proof, block and returns as they fall out.",
        "tier": "H1", "side": 1, "stage": 3, "status": "entry" if returns else "SMR",
        "origin": {"start": iso(box[0]), "id": iso(dep), "high": px(top), "low": px(bottom),
                   "height_pips": round(height / PIP, 1)},
        "objective": px(top),
        "dest": {"price": px(dest), "kind": 22, "text": "H4 old low",
                 "pivot_bar": iso(k4[dest_i])},
        "extreme": {"price": px(extreme), "at": iso(extreme_at)},
        "wall": px(wall), "proof_at": iso(proof_at),
        "block": {"level": px(block[0]), "open": px(block[1]), "low": px(block[2]), "at": iso(block[3])},
        "returns": returns, "first_return": iso(first_return) if first_return else None,
        "tolerance": px(tol),
        "block_merged_with_level": abs(block[0] - dest) <= tol,
    }


def build_blocks(h1, profile, tape_keys, m5):
    """Three kinds of register candidate on named real H1 candles, each walked through blockStep
    (2330–2397) from a stated starting state, so tallies and return glyphs follow the rules."""
    hk = list(h1.keys())
    last_closed = dt.datetime(2025, 2, 25, 13)
    ranges = {k: h1[k][1] - h1[k][2] for k in hk}

    def mean_range(before):                                       # OBTier.tolerance / meanRange
        prior = [ranges[k] for k in hk if k < before][-20:]
        return sum(prior) / len(prior)

    def walk(candle_t, state, start_after, away):
        o, h, l, c = h1[candle_t]                                  # a bullish block: a down-close candle
        k = {"t": candle_t, "o": o, "h": h, "l": l, "c": c, "state": state, "away": away,
             "hits": 0, "held": 0, "returns": 0, "reclaims": 0, "standing": l}
        events = []
        for t in hk:
            if t <= start_after or t > last_closed:
                continue
            bo, bh, bl, bc = h1[t]
            tol = 0.10 * mean_range(t)
            was, kind = k["state"], 0
            if k["state"] == 1:
                if bl < k["standing"]:
                    k["state"] = 2
                else:
                    if k["away"] and bl <= h + tol:
                        k["held"] += 1; k["hits"] += 1; k["away"] = False; kind = 1
                    if bc > h:
                        k["away"] = True
            elif k["state"] == 2:
                lower, upper = c, o                                # body edges (not a breaker)
                if bc > upper:
                    k["state"] = 3
                else:
                    if k["away"] and bh >= lower - tol:
                        k["returns"] += 1; k["hits"] += 1; k["away"] = False; kind = 2
                    if bc < lower:
                        k["away"] = True
            else:
                if bc < c:
                    k["state"] = 2
                else:
                    if k["away"] and bl <= o + tol:
                        k["reclaims"] += 1; k["hits"] += 1; k["away"] = False; kind = 4
                    if bc > o:
                        k["away"] = True
            if k["state"] != was:
                k["hits"] = 0
                k["away"] = bc < c if k["state"] == 2 else bc > o
            if kind >= 2:                                          # a held return draws nothing
                events.append({"tier_bar": t, "kind": kind, "side": -1 if kind == 2 else 1})
        return k, events

    spec = [  # candle, state at the start, the hour it reached that state, away at that hour's close
        ("mit_a", dt.datetime(2025, 2, 23, 23), 2, dt.datetime(2025, 2, 24, 2), True),
        ("mit_b", dt.datetime(2025, 2, 23, 22), 2, dt.datetime(2025, 2, 24, 2), True),
        ("rcl", dt.datetime(2025, 2, 24, 3), 2, dt.datetime(2025, 2, 24, 4), True),
        ("ob", dt.datetime(2025, 2, 25, 5), 1, dt.datetime(2025, 2, 25, 6), True),
    ]
    cands, events = [], []
    for name, candle_t, state, after, away in spec:
        k, ev = walk(candle_t, state, after, away)
        role = 0 if k["state"] == 1 else 3 if k["state"] == 3 else 1          # role() 2939–2940
        expected = -1 if role == 1 else 1                                      # expected() 3103–3104
        body_lo, body_hi = min(k["o"], k["c"]), max(k["o"], k["c"])
        if role == 0:
            line_at, far_at = k["h"], k["l"]                                   # lineAt / farAt 3105–3111
        elif expected > 0:
            line_at, far_at = body_hi, body_lo
        else:
            line_at, far_at = body_lo, body_hi
        cands.append({
            "name": name, "kind": {0: "OB", 1: "MIT", 3: "RCL"}[role], "role": role,
            "state": k["state"], "expected": expected,
            "candle": iso(candle_t),
            "band": [px(body_lo), px(body_hi)], "line_at": px(line_at), "far_at": px(far_at),
            "hits": k["hits"],
        })
        for e in ev:
            e["candidate"] = name
            events.append(e)

    mean_now = mean_range(last_closed + H1)
    join, tol_now = 0.5 * mean_now, 0.10 * mean_now               # 3264–3268
    # The baseline leaves a candidate out where the drawn tier's proved profile marks the spot (3061–3068).
    lo_m = min(profile["extreme"]["price"], profile["block"]["level"]) - tol_now
    hi_m = max(profile["extreme"]["price"], profile["block"]["level"]) + tol_now
    for cnd in cands:
        if cnd["expected"] > 0:
            assert not (cnd["band"][1] >= lo_m and cnd["band"][0] <= hi_m), cnd["name"] + " is marked by the profile"
    by = {c["name"]: c for c in cands}
    assert abs(by["mit_a"]["line_at"] - by["mit_b"]["line_at"]) <= join      # one cluster
    assert abs(by["rcl"]["line_at"] - by["ob"]["line_at"]) > join            # two drawings

    # Return glyphs (3013–3053): on the chart bar inside the tier bar that made its high (▼) or low (▲).
    glyphs = {}
    for e in events:
        t0 = e["tier_bar"]
        inside = [k for k in tape_keys if t0 <= k < t0 + H1]
        if len(inside) < 12:
            continue                                               # the tier bar starts before the window
        if e["side"] < 0:
            bar = max(inside, key=lambda k: (m5[k][1], k))
            key = (iso(bar), "▼")
        else:
            bar = min(inside, key=lambda k: (m5[k][2], -k.timestamp()))
            key = (iso(bar), "▲")
        glyphs.setdefault(key, []).append(e["candidate"])
    return {
        "illustrative": True,
        "basis": "named real H1 candles given a starting state by hand (two failed bullish blocks from "
                 "Sunday evening, one from Monday's London that later recovered, one live block before the "
                 "06:00 expansion), then walked through blockStep on the real H1 bars for hits and returns. "
                 "Chosen so the baseline's join and already-marked rules leave three separate drawings.",
        "tier": "H1", "prefix": "H1 ",
        "mean_range_20": px(mean_now), "join": px(join), "tolerance": px(tol_now),
        "candidates": cands,
        "return_glyphs": [{"bar": b, "glyph": g, "candidates": sorted(set(c))} for (b, g), c in sorted(glyphs.items())],
    }


def build_structure(m5_ctx, tape_keys):
    """PLAN §2.3 as it stands, on five-minute bars with lead-in; marks whose own bar is in the window
    and that are known by the last settled bar."""
    ks = [k for k in m5_ctx if k < LAST_BAR]                        # settled bars only
    names = {"ST": "Short-term", "IT": "Intermediate-term", "LT": "Long-term"}
    marks = []

    def run(col, sign, side):
        sA = sB = sBt = iA = iB = iBt = bX = None
        for i in range(2, len(ks)):
            x1, x2, x0 = (sign * m5_ctx[ks[j]][col] for j in (i - 1, i - 2, i))
            known = ks[i] + M5                                      # the close of the bar it became known on
            if x1 != x2:
                bX = x2                                             # x1 begins a new run; else the run goes on
            if x1 > x0 and bX is not None and x1 > bX:              # a new short-term swing at bar i-1
                s, t1 = x1, ks[i - 1]
                if sA is not None and sB > sA and sB > s:           # sB is intermediate-term
                    if iA is not None and iB > iA and iB > sB:      # iB is long-term
                        marks.append(("LT", side, sign * iB, iBt, known))
                    iA, iB, iBt = iB, sB, sBt
                    marks.append(("IT", side, sign * iB, iBt, known))
                sA, sB, sBt = sB, s, t1
                marks.append(("ST", side, sign * s, t1, known))

    run(1, 1, "high")
    run(2, -1, "low")
    first = tape_keys[0]
    out = []
    for tier, side, price, bar, known in marks:
        if bar >= first:
            out.append({
                "tier": tier, "side": side, "price": px(price), "bar": iso(bar), "known": iso(known),
                "tooltip": "%s %s %s\nbar %s NY\nknown %s NY" % (
                    names[tier], side, fmt_tick(price), bar.strftime("%Y-%m-%d %H:%M"),
                    known.strftime("%Y-%m-%d %H:%M")),
            })
    out.sort(key=lambda m: (m["bar"], m["side"], {"ST": 0, "IT": 1, "LT": 2}[m["tier"]]))
    return {
        "illustrative": True,
        "basis": "PLAN §2.3 (as revised 2026-12-01: equal neighbours count as one candle) run by this twin on "
                 "five-minute bars from %s; not checked against brief B's twin or TradingView" % iso(ks[0]),
        "defaults": {"ST": False, "IT": True, "LT": True},
        "counts": {t: sum(1 for m in out if m["tier"] == t) for t in ("ST", "IT", "LT")},
        "marks": out,
    }


def module_rows(day, profile, blocks, d_bars):
    """The module rows of the dashboard (3349–3389), in the baseline's own words."""
    today = key_d(dt.datetime.combine(DAY, dt.time(0, 0)))
    prev20 = [v for d, v in d_bars.items() if d < today][-20:]     # v8Range = 20 completed daily bars
    eq_htf = (max(v[1] for v in prev20) + min(v[2] for v in prev20)) / 2.0
    close = day["last_close"]
    zone = "discount" if close < eq_htf else "premium" if close > eq_htf else "EQ"
    armed = [c for c in blocks["candidates"] if c["state"] != 1]
    near = min(armed, key=lambda c: max(c["band"][0] - close, close - c["band"][1], 0.0))
    arrow = "▲" if near["expected"] > 0 else "▼"
    return {
        "illustrative": True,
        "basis": "COT: what the baseline's default rows (November 2026) give on a 2025 chart. BLOCK and PROFILE: "
                 "the illustrative candidates and profile above, H4 and D left empty. OPEN: discount or premium "
                 "computed against the 20-day range of this tape; the rest as with no qualified zone. H1 swing: "
                 "no dollar index in the tape.",
        "cot": "need 2 published reports",
        "block": "D — · H4 — · H1 %s %s" % (near["kind"], arrow),
        "open": "bull · %s · watch" % zone,
        "swing": "DXY neutral / unavailable · stand aside",
        "profile": "D — · H4 — · H1 ▲ %s" % profile["status"],
        "premise": "none · bias ▲",
        "eq_htf": px(eq_htf),
        # One arrow per module for the compact line: the side the row above reports today.
        "glyphs": [["V2", "—"], ["V5", arrow], ["V8", "▲"], ["V9", "—"], ["V6/7", "▲"]],
    }


# ─── 4. Main ────────────────────────────────────────────────────────────────────────────────
def main():
    raw = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_RAW
    if not os.path.isfile(raw):
        raise SystemExit("missing %s\nfetch it into its own folder with:\n  curl --fail -o %s %s" % (raw, raw, SOURCE["url"]))
    digest = sha256_of(raw)
    if digest != SOURCE["sha256"]:
        raise SystemExit("sha256 mismatch: %s" % digest)

    rows = read_minutes(raw, CONTEXT_FROM, LAST_BAR + M5)
    m5 = resample(rows, key_m5)
    h1 = resample(rows, key_h1)
    h4 = resample(rows, key_h4)
    d_bars = resample(rows, key_d)

    tape_keys, day, panel = build_day(m5, d_bars)
    profile = build_profile(h1, h4)
    blocks = build_blocks(h1, profile, tape_keys, m5)
    structure = build_structure(m5, tape_keys)
    panel["modules"] = module_rows(day, profile, blocks, d_bars)

    with open(TAPE, "w", newline="") as fh:
        fh.write("time_ny,open,high,low,close\n")
        for k in tape_keys:
            o, h, l, c = m5[k]
            fh.write("%s,%.5f,%.5f,%.5f,%.5f\n" % (iso(k), o, h, l, c))
    tape_sha = sha256_of(TAPE)

    scene = {
        "meta": {
            "what": "One scene for both display languages of the twin (brief C). 'day' is computed from the "
                    "tape; 'modules' and the module rows of 'panel' are illustrative placements.",
            "symbol": "EURUSD", "timeframe": "5", "timezone": "America/New_York",
            "day": str(DAY), "pip": PIP, "mintick": MINTICK,
            "tape": {"file": "../.cache/C/tape_5m.csv", "sha256": tape_sha, "bars": len(tape_keys),
                     "from": iso(tape_keys[0]), "last_bar": iso(tape_keys[-1]), "kind": "real",
                     "derived_from": "1-minute bid rows of the source, resampled to 5 minutes",
                     "committed": False,
                     "rebuild": "python3 -I ict-re/twin/build_scene.py  (needs the source file in ict-re/.cache/C/)"},
            "source": dict(SOURCE, stamp_clock="upstream documents EST without daylight saving; the file's weekend "
                           "gaps show New York wall time on the EU calendar. The window lies where both agree."),
            "selection": "a specimen, not a sample: winter Tuesday or Wednesday, complete Float and day, the "
                         "baseline's Judas test fires inside 02:00–04:00, the London low holds, the day trades "
                         "two units above the Float high, unit 12–40 pips (scratch/C_find_day.py)",
            "built_by": "twin/build_scene.py",
        },
        "camera": {
            "note": "hand-set views, not facts: TradingView's auto-scale ignores drawing objects, and the right "
                    "margin is the user's. The phone view leaves the panel's height free under the lowest rung.",
            "desktop": {"width": 1600, "height": 900, "scale_w": 64, "from": iso(tape_keys[0]),
                        "right_margin_bars": 52, "price_top": 1.05670, "price_bottom": 1.04300},
            "phone": {"width": 390, "height": 844, "scale_w": 56, "from": "2025-02-25T09:00",
                      "right_margin_bars": 47, "price_top": 1.05600, "price_bottom": 1.04212},
        },
        "day": day,
        "modules": {"profile": profile, "blocks": blocks, "structure": structure},
        "panel": panel,
    }
    with open(os.path.join(HERE, "scene.json"), "w") as fh:
        json.dump(scene, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    print("tape %d bars %s → %s" % (len(tape_keys), iso(tape_keys[0]), iso(tape_keys[-1])))
    print("unit %.5f–%.5f = %.1f pips · ADR5 %.1f pips · Judas %s (%.1f pips)" % (
        day["unit"]["low"], day["unit"]["high"], day["unit"]["pips"], day["adr5_pips"],
        day["judas"]["bar"], day["judas"]["drop_pips"]))
    print("profile: dest %.5f extreme %.5f @%s proof %s block %.5f returns %d" % (
        profile["dest"]["price"], profile["extreme"]["price"], profile["extreme"]["at"],
        profile["proof_at"], profile["block"]["level"], profile["returns"]))
    for c in blocks["candidates"]:
        print("block %-5s %-3s state %d line %.5f far %.5f hits %d" % (
            c["name"], c["kind"], c["state"], c["line_at"], c["far_at"], c["hits"]))
    print("glyphs", [(g["bar"][11:], g["glyph"]) for g in blocks["return_glyphs"]])
    print("marks", structure["counts"])
    print("panel", json.dumps({k: v for k, v in panel.items() if k != "modules"}, ensure_ascii=False))
    print("modules", json.dumps(panel["modules"], ensure_ascii=False))


if __name__ == "__main__":
    main()
