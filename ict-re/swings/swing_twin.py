#!/usr/bin/env python3
"""C-56 swing hierarchy twin (brief B; PLAN §2.1 to §2.3, §5).

    python3 ict-re/swings/swing_twin.py               checks, ties report, three shots
    python3 ict-re/swings/swing_twin.py --no-shots    checks and ties report only
    python3 -I ict-re/swings/swing_twin.py --real <csv> --url <url>
                                                      optional real tape. The file is untrusted
                                                      data: it is only read under -I.

Three independent statements of one rule, plus the reference:

    ours(tape)             PLAN §2.3 exactly: one pass, scalar state, equal neighbours as one candle.
                           The Pine f_swings().
    definition(tape)       PLAN §2.1 read literally: whole-sequence tests on runs of equal highs, no state.
    ours_strict(tape)      the first draft of §2.3, kept for comparison: a bar strictly beyond both
                           neighbours, so a plateau is no swing. definition(tape, strict=True) is its reading.
    reference(tape, tie)   a literal port of ict-re/reference/toodegrees_simple_ict_market_structure_v5.pine:
                           label arrays, the test repeated on every bar, dedupe by price.
                           tie = which of two equal bars ta.highestbars / ta.lowestbars is taken to return.

Prices are integer ticks, so every comparison is exact. "Time" is the bar index: the open time of
a bar is its index, and "known at the close of bar i" is written i.

Standard library for everything but the shots (numpy and matplotlib).
"""
import argparse
import csv
import hashlib
import json
import math
import operator
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRATCH = os.path.join(ROOT, 'scratch')
SHOTS = os.path.join(ROOT, 'shots')
TIES_MD = os.path.join(SCRATCH, 'B_ties.md')
REAL_JSON = os.path.join(SCRATCH, 'B_real_tape.json')

SEEDS = (1, 2, 3, 4, 5)          # fixed before any tape was looked at
N_BARS = 5000
STEPS = 24                       # sub-steps of the walk inside one bar
SIGMA = 8.0                      # pips: standard deviation of one bar's open-to-close move
START = 11000.0                  # pips: 1.10000
PIP = 0.0001                     # price of one pip, for axes only
FINE_TICK = 1e-8                 # pips. Tie-free in every three-bar window (asserted).
COARSE_TICK = 1.0                # pips. Many ties.

TIERS = ('ST', 'IT', 'LT')
SIDES = ('H', 'L')
KEYS = tuple((t, s) for t in TIERS for s in SIDES)
TIER_NAME = {'ST': 'short term', 'IT': 'intermediate term', 'LT': 'long term'}


# ───────────────────────────── tapes ─────────────────────────────

class Tape:
    """OHLC in integer ticks. `tick` is the size of one tick in pips (axes and report only)."""

    def __init__(self, name, tick, o, h, l, c, stamps=None):
        self.name, self.tick = name, tick
        self.o, self.h, self.l, self.c = tuple(o), tuple(h), tuple(l), tuple(c)
        self.stamps = stamps
        self.n = len(self.h)
        assert all(self.h[i] >= max(self.o[i], self.c[i]) and self.l[i] <= min(self.o[i], self.c[i])
                   for i in range(self.n)), name

    def price(self, ticks):
        return ticks * self.tick * PIP


def walk(seed, n=N_BARS):
    """A seeded random walk in pips, as floats. Only random.Random.random() is used: its stream is the
    one part of the module that Python guarantees not to change between versions.

    A bar is STEPS consecutive points of the walk; its open is the first of them. No bar shares a point
    with its neighbour, so a bar that closes on its high does not hand that price to the next bar as its
    open: the tape has no built-in ties, only those a coarse tick makes."""
    rnd = random.Random(seed)
    u = rnd.random
    scale = SIGMA / math.sqrt(STEPS) * math.sqrt(3.0)   # the sum of four uniforms has variance 1/3
    x = START
    bars = []
    for _ in range(n):
        o = hi = lo = None
        for _ in range(STEPS):
            x += (u() + u() + u() + u() - 2.0) * scale
            if o is None:
                o = hi = lo = x
            if x > hi:
                hi = x
            if x < lo:
                lo = x
        bars.append((o, hi, lo, x))
    return bars


def quantize(name, bars, tick):
    q = [tuple(int(round(v / tick)) for v in bar) for bar in bars]
    return Tape(name, tick, *zip(*q))


def synthetic_tapes():
    fine, coarse = [], []
    for seed in SEEDS:
        bars = walk(seed)
        fine.append(quantize('seed %d fine' % seed, bars, FINE_TICK))
        coarse.append(quantize('seed %d coarse' % seed, bars, COARSE_TICK))
    return fine, coarse


def tie_windows(series):
    """Bars i whose three-bar window (i-2, i-1, i) holds two equal values."""
    return [i for i in range(2, len(series))
            if series[i] == series[i - 1] or series[i] == series[i - 2] or series[i - 1] == series[i - 2]]


def tie_kinds(tape):
    """Where ties come from. `adjacent`: two neighbouring bars with the same high (low). `handed_over`:
    those of them where the first bar closes on its high (low) and the next bar opens there and never
    trades beyond it, so the tie is made by the session being continuous, not by the tick size."""
    out = {}
    for side, x in (('H', tape.h), ('L', tape.l)):
        adjacent = [i for i in range(1, tape.n) if x[i] == x[i - 1]]
        handed = [i for i in adjacent if tape.c[i - 1] == x[i - 1] and tape.o[i] == x[i]]
        out[side] = {'adjacent': len(adjacent), 'handed_over': len(handed)}
    return out


# ───────────────────────────── na ─────────────────────────────
# Pine: a comparison with na is false. None stands for na.

def gt(a, b):
    return a is not None and b is not None and a > b


def lt(a, b):
    return a is not None and b is not None and a < b


def ne(a, b):
    return a is not None and b is not None and a != b


def bit(mask, b):
    """f_mmBit of the engine."""
    return math.floor(mask / b) % 2 == 1


# ───────────────────────────── ours: PLAN §2.3 ─────────────────────────────

def ours(tape, strict=False):
    """f_swings() bar by bar. Returns one tuple per bar, exactly what the Pine function returns:
    (stH, stHAt, itH, itHAt, ltH, ltHAt, stL, stLAt, itL, itLAt, ltL, ltLAt, ev).
    bH (bL) is the nearest earlier high (low) that differs from h1 (l1): equal neighbours are one candle.
    strict=True swaps in the short-term test of the first draft; nothing else differs."""
    H, L = tape.h, tape.l
    sAH = sBH = sBHt = iAH = iBH = iBHt = lBH = lBHt = bH = None      # var … = na
    sAL = sBL = sBLt = iAL = iBL = iBLt = lBL = lBLt = bL = None
    out = []
    for i in range(tape.n):
        high, low = H[i], L[i]
        h1 = H[i - 1] if i >= 1 else None
        h2 = H[i - 2] if i >= 2 else None
        l1 = L[i - 1] if i >= 1 else None
        l2 = L[i - 2] if i >= 2 else None
        t1 = i - 1 if i >= 1 else None
        ev = 0
        if h2 is not None and ne(h1, h2):
            bH = h2
        if (gt(h1, h2) and gt(h1, high)) if strict else (gt(h1, high) and bH is not None and gt(h1, bH)):
            if sAH is not None and gt(sBH, sAH) and gt(sBH, h1):
                if iAH is not None and gt(iBH, iAH) and gt(iBH, sBH):
                    lBH = iBH
                    lBHt = iBHt
                    ev += 16
                iAH = iBH
                iBH = sBH
                iBHt = sBHt
                ev += 4
            sAH = sBH
            sBH = h1
            sBHt = t1
            ev += 1
        if l2 is not None and ne(l1, l2):
            bL = l2
        if (lt(l1, l2) and lt(l1, low)) if strict else (lt(l1, low) and bL is not None and lt(l1, bL)):
            if sAL is not None and lt(sBL, sAL) and lt(sBL, l1):
                if iAL is not None and lt(iBL, iAL) and lt(iBL, sBL):
                    lBL = iBL
                    lBLt = iBLt
                    ev += 32
                iAL = iBL
                iBL = sBL
                iBLt = sBLt
                ev += 8
            sAL = sBL
            sBL = l1
            sBLt = t1
            ev += 2
        out.append((sBH, sBHt, iBH, iBHt, lBH, lBHt, sBL, sBLt, iBL, iBLt, lBL, lBLt, ev))
    return out


def ours_strict(tape):
    """The first draft of §2.3: strict ties. Kept only to measure what the equal-neighbour rule changes."""
    return ours(tape, strict=True)


# What the marks section of the engine reads: (event bit, tier, side, price slot, time slot).
MARK_SLOTS = ((1, 'ST', 'H', 0, 1), (2, 'ST', 'L', 6, 7), (4, 'IT', 'H', 2, 3),
              (8, 'IT', 'L', 8, 9), (16, 'LT', 'H', 4, 5), (32, 'LT', 'L', 10, 11))


def marks_of(series):
    """The engine's marks section: on a bar whose mask holds a bit, one mark at the swing's own bar and
    price. A mark is (swing bar, price, bar it became known on)."""
    marks = {k: [] for k in KEYS}
    for i, row in enumerate(series):
        for b, tier, side, px, at in MARK_SLOTS:
            if bit(row[12], b):
                marks[(tier, side)].append((row[at], row[px], i))
    return marks


def ours_with_builtin_ties(tape, tie):
    """The machinery of §2.3 with one change: the short-term test is the reference's built-in call
    (`tie` as in reference()). Used only to separate the two causes of a difference on tied tapes."""
    chart = _Chart(tape, tie, 'price', None)
    marks = {k: [] for k in KEYS}
    for side, series, better, find in (('H', tape.h, gt, chart.highestbars3), ('L', tape.l, lt, chart.lowestbars3)):
        sA = sB = sBt = iA = iB = iBt = None
        for i in range(tape.n):
            chart.bar_index = i
            if find() == -1:
                s = series[i - 1]
                if sA is not None and better(sB, sA) and better(sB, s):
                    if iA is not None and better(iB, iA) and better(iB, sB):
                        marks[('LT', side)].append((iBt, iB, i))
                    iA, iB, iBt = iB, sB, sBt
                    marks[('IT', side)].append((iBt, iB, i))
                sA, sB, sBt = sB, s, i - 1
                marks[('ST', side)].append((sBt, sB, i))
    return marks


# ───────────────────────────── the Pine text itself ─────────────────────────────

def pine_f_swings(lines):
    """Turn the text of the Pine function f_swings() into a runnable step, so that the text which goes
    to TradingView is what gets tested, not a retyped copy of it. Only the few statement forms the
    function uses are understood; any other line stops the translation. Pine semantics kept: `var`
    names persist from bar to bar, other names are set anew on each bar, a comparison with na is false,
    a history read before the first bar is na. Returns step(i, tape, state) -> the returned tuple."""
    import re
    assert lines[0] == 'f_swings() =>', lines[0]
    var_names, local_names, code = [], [], ['def step(v, hist):']

    def name(tok):
        assert re.fullmatch(r'[A-Za-z_]\w*', tok), tok
        assert tok in var_names or tok in local_names or tok in ('high', 'low'), 'unknown name: ' + tok
        return "v['%s']" % tok

    def cond(expr):
        terms = []
        for term in expr.split(' and '):
            m = re.fullmatch(r'not na\((\w+)\)', term)
            if m:
                terms.append('%s is not None' % name(m.group(1)))
                continue
            m = re.fullmatch(r'(\w+) ([<>]|!=) (\w+)', term)
            assert m, 'not a form f_swings may use: ' + term
            terms.append('%s(%s, %s)' % ({'>': 'gt', '<': 'lt', '!=': 'ne'}[m.group(2)], name(m.group(1)), name(m.group(3))))
        return ' and '.join(terms)

    for raw in lines[1:]:
        if not raw.strip() or raw.strip().startswith('//'):
            continue
        pad, t = raw[:len(raw) - len(raw.lstrip(' '))], raw.strip()
        assert len(pad) % 4 == 0 and len(pad) >= 4, raw
        m = re.fullmatch(r'(float|int) (\w+) = (high|low|time)\[(\d)\]', t)
        if m:
            assert len(pad) == 4, 'history is read at the top scope of the function: ' + t
            local_names.append(m.group(2))
            code.append("%sv['%s'] = hist('%s', %s)" % (pad, m.group(2), m.group(3), m.group(4)))
            continue
        m = re.fullmatch(r'var (float|int) (\w+) = na', t)
        if m:
            assert len(pad) == 4
            var_names.append(m.group(2))
            continue
        m = re.fullmatch(r'int (\w+) = (\d+)', t)
        if m:
            local_names.append(m.group(1))
            code.append("%sv['%s'] = %s" % (pad, m.group(1), m.group(2)))
            continue
        m = re.fullmatch(r'if (.+)', t)
        if m:
            code.append('%sif %s:' % (pad, cond(m.group(1))))
            continue
        m = re.fullmatch(r'(\w+) := (\w+)', t)
        if m:
            assert m.group(1) in var_names, 'only its own var state may be assigned: ' + t
            code.append('%s%s = %s' % (pad, name(m.group(1)), name(m.group(2))))
            continue
        m = re.fullmatch(r'(\w+) \+= (\d+)', t)
        if m:
            assert m.group(1) in local_names, t
            code.append('%s%s += %s' % (pad, name(m.group(1)), m.group(2)))
            continue
        m = re.fullmatch(r'\[(.+)\]', t)
        if m:
            assert len(pad) == 4 and raw is lines[-1], 'the tuple is the last line: ' + t
            code.append('%sreturn (%s,)' % (pad, ', '.join(name(x.strip()) for x in m.group(1).split(','))))
            continue
        raise ValueError('not a form f_swings may use: ' + t)
    scope = {'gt': gt, 'lt': lt, 'ne': ne}
    exec('\n'.join(code), scope)                 # the text is our own file, translated line by line above
    step = scope['step']

    def run(tape):
        v = {n: None for n in var_names}
        series = {'high': tape.h, 'low': tape.l, 'time': range(tape.n)}
        out = []
        for i in range(tape.n):
            v['high'], v['low'] = tape.h[i], tape.l[i]
            out.append(step(v, lambda nm, back: series[nm][i - back] if i - back >= 0 else None))
        return out
    return run, var_names


# ───────────────────────────── definition: PLAN §2.1 ─────────────────────────────

def runs(x):
    """Maximal runs of equal neighbouring values: (first bar, last bar)."""
    out, i = [], 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[j + 1] == x[i]:
            j += 1
        out.append((i, j))
        i = j + 1
    return out


def definition(tape, strict=False):
    """§2.1 read literally. A maximal run of equal highs, bars i to j, is one short-term high on bar j if
    and only if bar i-1 exists with a lower high and bar j+1 exists with a lower high; known at the close
    of bar j+1. An intermediate-term high is a short-term high whose two neighbours in the sequence of
    short-term highs are both strictly lower, known when the one after it becomes known. A long-term
    high is the same among intermediate-term highs. Lows mirror.
    strict=True is the first draft: a bar strictly beyond both neighbours."""
    marks = {}
    for side, x, better in (('H', tape.h, operator.gt), ('L', tape.l, operator.lt)):
        if strict:
            st = [(j, x[j], j + 1) for j in range(1, tape.n - 1) if better(x[j], x[j - 1]) and better(x[j], x[j + 1])]
        else:
            st = [(j, x[j], j + 1) for i, j in runs(x)
                  if i >= 1 and j + 1 < tape.n and better(x[i], x[i - 1]) and better(x[j], x[j + 1])]
        it = [(st[k][0], st[k][1], st[k + 1][2]) for k in range(1, len(st) - 1)
              if better(st[k][1], st[k - 1][1]) and better(st[k][1], st[k + 1][1])]
        lg = [(it[k][0], it[k][1], it[k + 1][2]) for k in range(1, len(it) - 1)
              if better(it[k][1], it[k - 1][1]) and better(it[k][1], it[k + 1][1])]
        marks[('ST', side)], marks[('IT', side)], marks[('LT', side)] = st, it, lg
    return marks


# ───────────────────────────── the reference, ported literally ─────────────────────────────

class _Label:
    """A label as the reference uses one: x (bar index), y (price). `born` is the bar the object was
    made on and `serial` its order of creation: both are instrumentation, not part of the reference."""
    __slots__ = ('x', 'y', 'born', 'serial')

    def __init__(self, x, y, born, serial):
        self.x, self.y, self.born, self.serial = x, y, born, serial


class _Chart:
    """What the reference reads from the runtime.

    tie      'newest' | 'oldest': which of two equal bars ta.highestbars(3) / ta.lowestbars(3) returns.
             'strict': not the built-in at all, but the strict test of §2.1 (used for one cross-check).
    dedupe   'price': reference lines 68 and 77 as written. 'bar': the same guard keyed on the swing's
             bar instead of its price (used to isolate what the price guard costs).
    budget   None: labels live for ever. 500: the reference's max_labels_count. The oldest labels are
             taken to be deleted beyond it and label.get_y of a deleted label to be na (not verified)."""

    def __init__(self, tape, tie, dedupe, budget):
        assert tie in ('newest', 'oldest', 'strict') and dedupe in ('price', 'bar')
        self.tape, self.tie, self.dedupe, self.budget = tape, tie, dedupe, budget
        self.bar_index = 0
        self.created = 0
        self.dropped = []     # distinct swings the price guard refused: (tier, side, bar, price, at bar)
        self._refused = set()

    # history: high[1], low[1]. na before the first bar.
    def high(self, back):
        j = self.bar_index - back
        return self.tape.h[j] if j >= 0 else None

    def low(self, back):
        j = self.bar_index - back
        return self.tape.l[j] if j >= 0 else None

    def _extreme_bars3(self, series, better):
        # Assumption: na until three bars exist.
        i = self.bar_index
        if i < 2:
            return None
        if self.tie == 'strict':
            return -1 if better(series[i - 1], series[i]) and better(series[i - 1], series[i - 2]) else 0
        best = series[i]
        for back in (1, 2):
            if better(series[i - back], best):
                best = series[i - back]
        offsets = [-back for back in (0, 1, 2) if series[i - back] == best]
        return max(offsets) if self.tie == 'newest' else min(offsets)

    def highestbars3(self):
        return self._extreme_bars3(self.tape.h, operator.gt)

    def lowestbars3(self):
        return self._extreme_bars3(self.tape.l, operator.lt)

    def label_new(self, x, y):
        self.created += 1
        return _Label(x, y, self.bar_index, self.created)

    def label_copy(self, lab):
        self.created += 1
        return _Label(lab.x, lab.y, self.bar_index, self.created)

    def get_y(self, lab):
        if self.budget is not None and lab.serial <= self.created - self.budget:
            return None
        return lab.y

    def differs(self, last, new, tier, side):
        """Reference lines 68 and 77: label.get_y(last) != label.get_y(new)."""
        if self.dedupe == 'bar':
            return last.x != new.x
        push = ne(self.get_y(last), self.get_y(new))
        if not push and last.x != new.x:
            item = (tier, side, new.x, new.y)
            if item not in self._refused:       # the test repeats on every bar: count the swing once
                self._refused.add(item)
                self.dropped.append(item + (self.bar_index,))
        return push


def _old_swing(chart, a, kind):
    """Reference lines 21 to 28, method oldSwing."""
    y1, y2, y3 = chart.get_y(a[-1]), chart.get_y(a[-2]), chart.get_y(a[-3])
    if kind == 'high':
        return lt(y1, y2) and gt(y2, y3)
    elif kind == 'low':
        return gt(y1, y2) and lt(y2, y3)


def _swing_structure(chart, stA, itA, ltA, kind):
    """Reference lines 31 to 78, ict_SwingStructure. Label texts and styles carry no logic and are left out."""
    side = 'H' if kind == 'high' else 'L'
    swing = None
    price = None
    if kind == 'high':
        swing = chart.highestbars3()
        price = chart.high(1)
    elif kind == 'low':
        swing = chart.lowestbars3()
        price = chart.low(1)

    if swing == -1:
        stA.append(chart.label_new(chart.bar_index - 1, price))

    if len(stA) > 2:
        if _old_swing(chart, stA, kind):
            it = chart.label_copy(stA[-2])
            if not (len(itA) > 0):
                itA.append(it)
            elif chart.differs(itA[-1], it, 'IT', side):
                itA.append(it)

    if len(itA) > 2:
        if _old_swing(chart, itA, kind):
            lg = chart.label_copy(itA[-2])
            if not (len(ltA) > 0):
                ltA.append(lg)
            elif chart.differs(ltA[-1], lg, 'LT', side):
                ltA.append(lg)


def reference(tape, tie, dedupe='price', budget=None, want_chart=False):
    """The reference indicator run over a tape. Returns marks in the same shape as marks_of()."""
    chart = _Chart(tape, tie, dedupe, budget)
    stHigh, itHigh, ltHigh = [], [], []          # reference lines 104 to 110
    stLow, itLow, ltLow = [], [], []
    for i in range(tape.n):
        chart.bar_index = i
        _swing_structure(chart, stHigh, itHigh, ltHigh, 'high')      # lines 84 to 91
        _swing_structure(chart, stLow, itLow, ltLow, 'low')
    arrays = {('ST', 'H'): stHigh, ('IT', 'H'): itHigh, ('LT', 'H'): ltHigh,
              ('ST', 'L'): stLow, ('IT', 'L'): itLow, ('LT', 'L'): ltLow}
    marks = {k: [(lab.x, lab.y, lab.born) for lab in arrays[k]] for k in KEYS}
    return (marks, chart) if want_chart else marks


# ───────────────────────────── comparisons ─────────────────────────────

def swings(marks, key):
    return {(m[0], m[1]) for m in marks[key]}


def only(a, b, tiers=TIERS):
    """Marks of a that b does not hold, by swing (bar and price), per tier."""
    return {t: sum(len(swings(a, (t, s)) - swings(b, (t, s))) for s in SIDES) for t in tiers}


def count(marks):
    return {t: sum(len(marks[(t, s)]) for s in SIDES) for t in TIERS}


def run_of(x, bar):
    """The maximal run of equal neighbouring values that holds `bar`: (first bar, last bar)."""
    i = j = bar
    while i - 1 >= 0 and x[i - 1] == x[bar]:
        i -= 1
    while j + 1 < len(x) and x[j + 1] == x[bar]:
        j += 1
    return i, j


def st_difference_kind(tape, side, bar, other_bars):
    """Why one side marks a short-term swing on `bar` and the other side does not.
    'plateau': the other side marks another bar of the same run of equal highs (lows): one swing, two bars.
    'step':    the run is a flat step on a slope: beyond one of its ends the price goes on, so it is no swing.
    'edge':    the run touches the first or the last bar of the tape.   'other': none of these."""
    x = tape.h if side == 'H' else tape.l
    better = operator.gt if side == 'H' else operator.lt
    i, j = run_of(x, bar)
    if any(b in other_bars for b in range(i, j + 1) if b != bar):
        return 'plateau'
    if i == 0 or j == tape.n - 1:
        return 'edge'
    if better(x[i - 1], x[i]) or better(x[j + 1], x[j]):
        return 'step'
    return 'other'


def wiring_facts(series, marks):
    """Two facts the rewired readers of the engine lean on (PLAN §2.5).

    swing_bar_is_the_bar_before: on a bar whose mask holds bit 1 (2), the short-term high (low) it
    returns sits on the bar before. That is why f_hPacket's pivot time is time[2] behind its [1]
    offset, why the hourly chart reads time[1], and why the SMT request uses offsets of 2.
    latest_is_last_known: on every bar each returned price and time is the last mark of its kind known
    by that bar's close, na before the first. So `x[1]` is the latest swing known before this bar."""
    bar_before = all(row[at] == i - 1 for i, row in enumerate(series)
                     for b, tier, _side, _px, at in MARK_SLOTS if tier == 'ST' and bit(row[12], b))
    latest = True
    for _b, tier, side, px, at in MARK_SLOTS:
        queue = marks[(tier, side)]
        k, cur = 0, (None, None)
        for i, row in enumerate(series):
            while k < len(queue) and queue[k][2] <= i:
                cur = (queue[k][1], queue[k][0])
                k += 1
            if (row[px], row[at]) != cur:
                latest = False
    return {'swing_bar_is_the_bar_before': bar_before, 'latest_is_last_known': latest}


def analyse(tape):
    """Everything the checks and the ties report need for one tape."""
    series = ours(tape)
    mine = marks_of(series)
    strict = marks_of(ours_strict(tape))
    res = {'name': tape.name, 'bars': tape.n, 'tick_pips': tape.tick,
           'tie_windows': {'H': len(tie_windows(tape.h)), 'L': len(tie_windows(tape.l))},
           'tie_kinds': tie_kinds(tape),
           'ours': count(mine), 'strict': count(strict), 'series': series, 'marks': mine, 'strict_marks': strict}
    mine_swings = {k: swings(mine, k) for k in KEYS}
    mine_marks = {k: set(mine[k]) for k in KEYS}
    truth = definition(tape)
    res['ours_equals_definition'] = mine == truth
    res['wiring'] = wiring_facts(series, truth)       # against the definition's marks, not the function's own
    res['subset'] = all(swings(mine, ('IT', s)) <= swings(mine, ('ST', s)) and
                        swings(mine, ('LT', s)) <= swings(mine, ('IT', s)) for s in SIDES)
    res['known_after'] = (all(m[2] > m[0] for k in KEYS for m in mine[k]) and
                          all(m[2] == m[0] + 1 for s in SIDES for m in mine[('ST', s)]))
    # the strict draft, for comparison
    res['ours_equals_strict'] = mine == strict
    res['strict_equals_its_definition'] = strict == definition(tape, strict=True)
    res['strict_port_equals_strict'] = reference(tape, 'strict', dedupe='bar') == strict
    res['vs_strict'] = {'ours_only': only(mine, strict), 'strict_only': only(strict, mine)}
    res['variants'] = {}
    for tie in ('newest', 'oldest'):
        ref, chart = reference(tape, tie, want_chart=True)
        hybrid = ours_with_builtin_ties(tape, tie)
        capped = reference(tape, tie, budget=500)
        ref_kinds = {'step': 0, 'plateau': 0, 'edge': 0, 'other': 0}
        ours_kinds = {'step': 0, 'plateau': 0, 'edge': 0, 'other': 0}
        for side in SIDES:
            mine_bars = {m[0] for m in mine[('ST', side)]}
            ref_bars = {m[0] for m in ref[('ST', side)]}
            for bar in ref_bars - mine_bars:
                ref_kinds[st_difference_kind(tape, side, bar, mine_bars)] += 1
            for bar in mine_bars - ref_bars:
                ours_kinds[st_difference_kind(tape, side, bar, ref_bars)] += 1
        v = {
            'equal': ref == mine,
            'ref': count(ref),
            'ref_only': only(ref, mine),
            'ours_only': only(mine, ref),
            'same_swing_other_known_bar': sum(
                1 for k in KEYS for m in ref[k] if (m[0], m[1]) in mine_swings[k] and m not in mine_marks[k]),
            'st_ref_only_kinds': ref_kinds,
            'st_ours_only_kinds': ours_kinds,
            'st_differences_explained': (ref_kinds['other'] == 0 and ours_kinds['other'] == 0 and ours_kinds['step'] == 0
                                         and ours_kinds['edge'] == 0 and ours_kinds['plateau'] == ref_kinds['plateau']),
            # cause 1, the tie rule alone: §2.3 fed with the built-in's short-term test
            'tie_rule_adds': only(hybrid, mine),
            'tie_rule_removes': only(mine, hybrid),
            # cause 2, the price guard alone: what the literal port then changes
            'price_guard_adds': only(ref, hybrid),
            'price_guard_removes': only(hybrid, ref),
            'price_guard_refusals': {t: sum(1 for d in chart.dropped if d[0] == t) for t in ('IT', 'LT')},
            # nothing else: the port with the guard keyed on the bar is the hybrid, mark for mark
            'port_without_price_guard_equals_hybrid': reference(tape, tie, dedupe='bar') == hybrid,
            'labels_created': chart.created,
            'labels_per_bar': chart.created / tape.n,
            'budget500_changes': sum(only(ref, capped).values()) + sum(only(capped, ref).values()),
            'marks': ref, 'hybrid': hybrid, 'dropped': chart.dropped,
        }
        res['variants'][tie] = v
    return res


def holds(a):
    """The structural checks for one tape, tied or not (also used for the optional real tape)."""
    return (a['ours_equals_definition'] and a['subset'] and a['known_after'] and all(a['wiring'].values())
            and a['strict_equals_its_definition'] and a['strict_port_equals_strict']
            and a['vs_strict']['strict_only']['ST'] == 0
            and all(v['port_without_price_guard_equals_hybrid'] and v['st_differences_explained']
                    for v in a['variants'].values()))


def verify(fine=None, coarse=None):
    """The twin's checks. Returns (checks, extra, details, analyses of the fine and of the coarse tapes)."""
    if fine is None:
        fine, coarse = synthetic_tapes()
    fa = [analyse(t) for t in fine]
    ca = [analyse(t) for t in coarse]
    tie_free = all(a['tie_windows'] == {'H': 0, 'L': 0} for a in fa)
    assert tie_free, 'a fine tape holds a tie in a three-bar window: make FINE_TICK finer'
    assert all(a['tie_windows']['H'] > 100 and a['tie_windows']['L'] > 100 for a in ca), 'coarse tapes: too few ties'
    every = fa + ca
    both = ('newest', 'oldest')
    checks = {
        'twin_equals_reference_on_tie_free_tapes': all(a['variants'][tie]['equal'] for a in fa for tie in both),
        'it_subset_of_st_and_lt_subset_of_it': all(a['subset'] for a in every),
        'known_at_is_after_the_swing_bar': all(a['known_after'] for a in every),
        'ours_equals_plateau_definition': all(a['ours_equals_definition'] for a in every),
        'ours_equals_strict_on_tie_free_tapes': all(a['ours_equals_strict'] for a in fa),
    }
    extra = {
        'fine_tapes_tie_free_in_every_three_bar_window': tie_free,
        'the_equal_neighbour_rule_changes_marks_on_every_tied_tape': all(not a['ours_equals_strict'] for a in ca),
        'every_strict_short_term_swing_is_also_ours_on_every_tape': all(a['vs_strict']['strict_only']['ST'] == 0 for a in every),
        'strict_variant_equals_its_own_definition_on_every_tape': all(a['strict_equals_its_definition'] for a in every),
        'a_new_short_term_swing_sits_on_the_bar_before_on_every_tape':
            all(a['wiring']['swing_bar_is_the_bar_before'] for a in every),
        'each_returned_value_is_the_last_swing_known_by_that_bar_on_every_tape':
            all(a['wiring']['latest_is_last_known'] for a in every),
        'port_with_strict_ties_and_bar_guard_equals_the_strict_variant_on_every_tape':
            all(a['strict_port_equals_strict'] for a in every),
        'port_without_price_guard_equals_ours_with_builtin_ties_on_every_tape':
            all(a['variants'][tie]['port_without_price_guard_equals_hybrid'] for a in every for tie in both),
        'every_short_term_difference_from_the_reference_is_a_flat_step_or_another_bar_of_one_plateau':
            all(a['variants'][tie]['st_differences_explained'] for a in every for tie in both),
        'label_budget_500_changes_no_mark_on_these_tapes':
            all(a['variants'][tie]['budget500_changes'] == 0 for a in every for tie in both),
    }
    details = {'seeds': list(SEEDS), 'bars_per_tape': N_BARS, 'fine_tick_pips': FINE_TICK, 'coarse_tick_pips': COARSE_TICK,
               'tapes': [summary(a) for a in every]}
    return checks, extra, details, fa, ca


def summary(a):
    """An analysis without its bulky parts, for JSON."""
    out = {k: v for k, v in a.items() if k not in ('series', 'marks', 'strict_marks', 'variants', '_tape')}
    out['variants'] = {tie: {k: v for k, v in var.items() if k not in ('marks', 'hybrid', 'dropped')}
                       for tie, var in a['variants'].items()}
    return out


# ───────────────────────────── ties report ─────────────────────────────

def _triple(d):
    return '%d / %d / %d' % (d['ST'], d['IT'], d['LT'])


def _pair(x, y, tier):
    return '%d / %d' % (x[tier], y[tier])


def _example_st(tape, a, tie, kind):
    """The first short-term mark only the reference has that is of the given kind, in words."""
    v, mine = a['variants'][tie], a['marks']
    for side in SIDES:
        x = tape.h if side == 'H' else tape.l
        mine_bars = {m[0] for m in mine[('ST', side)]}
        word = 'highs' if side == 'H' else 'lows'
        for m in v['marks'][('ST', side)]:
            if m[0] in mine_bars or st_difference_kind(tape, side, m[0], mine_bars) != kind:
                continue
            i, j = run_of(x, m[0])
            around = ', '.join(str(x[k]) for k in range(i - 1, j + 2))
            if kind == 'step':
                return ('%s, %s: bars %d to %d have %s %s ticks. The reference marks bar %d. The run of equal %s is a '
                        'step on a slope, no swing, so ours marks nothing.'
                        % (tape.name, word, i - 1, j + 1, word, around, m[0], word))
            return ('%s, %s: bars %d to %d have %s %s ticks. One swing: the reference marks its first bar, %d, '
                    'ours its last, %d.' % (tape.name, word, i - 1, j + 1, word, around, m[0], j))
    return 'none on this tape'


def _example_refusal(tape, a, tie):
    v = a['variants'][tie]
    for tier, side, bar, price, at in v['dropped']:
        prev = [m for m in v['marks'][(tier, side)] if m[2] <= at]
        if prev:
            return ('%s, %s %s: the swing of bar %d at %d ticks qualifies on bar %d, but the last kept one '
                    '(bar %d) has the same price, so the reference does not keep it. Ours keeps both.'
                    % (tape.name, TIER_NAME[tier], 'high' if side == 'H' else 'low', bar, price, at, prev[-1][0]))
    return 'none on this tape'


def _reference_rows(w, name, variants):
    for tie in ('newest', 'oldest'):
        v = variants[tie]
        rk, ok = v['st_ref_only_kinds'], v['st_ours_only_kinds']
        w('| %s%s | %d | %d | %d | %d | %s | %s | %d | %d, %d |' % (
            name + ' | ' if name else '', tie, rk['step'], rk['plateau'], rk['edge'] + rk['other'], ok['plateau'],
            _pair(v['ref_only'], v['ours_only'], 'IT'), _pair(v['ref_only'], v['ours_only'], 'LT'),
            v['same_swing_other_known_bar'], v['price_guard_refusals']['IT'], v['price_guard_refusals']['LT']))


def ties_report(fa, ca, real=None):
    L = []
    w = L.append
    w('# Brief B — ties: ours against the reference and against the strict draft')
    w('')
    w('Written by `ict-re/swings/swing_twin.py`. Do not edit: `selfcheck.py` regenerates it and compares.')
    w('Revision R-B1: ours is now the equal-neighbour rule of PLAN §2.1; the strict rule is kept as a variant.')
    w('')
    w('## What is compared')
    w('')
    w('- **ours**: PLAN §2.3, the algorithm of `f_swings()`. Equal neighbouring highs (lows) count as one candle:')
    w('  a run of equal highs is one swing, on its last bar, when the bar before the run and the bar after it are')
    w('  both lower. A swing is kept whatever its price.')
    w('- **strict**: the first draft. A bar strictly beyond both neighbours; a plateau is no swing.')
    w('- **reference**: `ict-re/reference/toodegrees_simple_ict_market_structure_v5.pine` ported line by line: label')
    w('  arrays, the intermediate and long-term tests repeated on every bar, a new mark kept only if its price')
    w('  differs from the last kept one (lines 68 and 77).')
    w('- **tie rule**: the reference finds a short-term swing with `ta.highestbars(3) == -1` (lows:')
    w('  `ta.lowestbars(3)`). What that returns when two of the three bars are equal is not verified, so both')
    w('  readings are run: **newest** (the later of two equal bars) and **oldest** (the earlier one).')
    w('- A mark is a swing: its bar and its price. Counts add highs and lows. A cell with three numbers reads')
    w('  short term / intermediate term / long term.')
    w('- Tapes: seeds %s, %d bars each, one random walk per seed, rounded to a fine tick (%g pip) and to a'
      % (', '.join(str(x) for x in SEEDS), N_BARS, FINE_TICK))
    w('  coarse tick (%g pip). Bar index stands for time.' % COARSE_TICK)
    w('- Assumed for the port, not verified: the built-ins return na until three bars exist; a comparison with')
    w('  na is false.')
    w('')
    w('## Tie-free tapes (fine tick)')
    w('')
    w('No two equal highs and no two equal lows in any three-bar window (asserted). On these tapes ours, strict')
    w('and the reference under both readings are the same marks, known-at bar included.')
    w('')
    w('| tape | three-bar windows with a tie (highs, lows) | marks, ours | strict | reference, newest | reference, oldest |')
    w('|---|---|---|---|---|---|')
    for a in fa:
        w('| %s | %d, %d | %s | %s | %s | %s |' % (
            a['name'], a['tie_windows']['H'], a['tie_windows']['L'], _triple(a['ours']),
            'equal' if a['ours_equals_strict'] else 'DIFFERENT',
            'equal' if a['variants']['newest']['equal'] else 'DIFFERENT',
            'equal' if a['variants']['oldest']['equal'] else 'DIFFERENT'))
    w('')
    w('## Tied tapes (coarse tick)')
    w('')
    w('### Counts')
    w('')
    w('| tape | three-bar windows with a tie (highs, lows) | strict | ours | reference, newest | reference, oldest |')
    w('|---|---|---|---|---|---|')
    for a in ca:
        w('| %s | %d, %d | %s | %s | %s | %s |' % (
            a['name'], a['tie_windows']['H'], a['tie_windows']['L'], _triple(a['strict']), _triple(a['ours']),
            _triple(a['variants']['newest']['ref']), _triple(a['variants']['oldest']['ref'])))
    w('')
    w('### Ours against strict')
    w('')
    w('Every short-term swing of the strict draft is also ours (checked). "Only ours", short term: the plateaus')
    w('the strict draft drops. The other cells are what those do to the two slower tiers.')
    w('')
    w('| tape | only ours | only strict |')
    w('|---|---|---|')
    for a in ca:
        w('| %s | %s | %s |' % (a['name'], _triple(a['vs_strict']['ours_only']), _triple(a['vs_strict']['strict_only'])))
    w('')
    w('### Ours against the reference')
    w('')
    w('Short-term marks only the reference has are sorted by what the run of equal bars is. *Flat step*: the')
    w('price goes on beyond one end of the run, so it is no swing. *Same plateau*: the run is a swing for both')
    w('and each marks a different bar of it. Intermediate and long-term cells read only reference / only ours.')
    w('"Other bar": swings both mark, which the reference learns of on a different bar.')
    w('')
    w('| tape | tie rule | ST only reference: flat step on a slope | ST only reference: another bar of the same plateau | '
      'ST only reference: run at the tape edge | ST only ours: the last bar of those plateaus | IT | LT | other bar | '
      'refused by the price guard (IT, LT) |')
    w('|---|---|---|---|---|---|---|---|---|---|')
    for a in ca:
        _reference_rows(w, a['name'], a['variants'])
    w('')
    w('### Explained')
    w('')
    w('1. **One bar of every equal pair.** The reference looks at three bars and no further. Under *newest* it')
    w('   marks the later bar of two equal highs when the next bar is lower; under *oldest* the earlier bar when')
    w('   the bar before is lower. What lies beyond the pair is not looked at. So it marks a **flat step on a')
    w('   slope**: under *newest* a pair with higher highs before it, under *oldest* a pair after which the highs')
    w('   go higher. Ours marks neither: there is no swing. Under *oldest* it also marks the **first bar** of a')
    w('   plateau that is a swing, where ours marks the last: one swing, one price, two bars. Under *newest* both')
    w('   mark the last bar. Checked on every tape: every short-term difference is one of these, or a run that')
    w('   touches the first or last bar of the tape.')
    w('2. **Cascade.** An extra or a moved short-term swing changes the neighbours of the swings around it, so')
    w('   intermediate and long-term marks differ in both directions.')
    w('3. **Price guard.** The reference keeps an intermediate or long-term mark only if its price differs')
    w('   from the last one kept. It needs that guard because it repeats its test on every bar. The guard')
    w('   also refuses a different swing at the same price. Ours tests once, when a new short-term swing')
    w('   arrives, needs no guard and keeps both. A refused intermediate swing changes the long-term marks')
    w('   after it.')
    w('4. **Nothing else.** Checked on all ten tapes: the port with the guard keyed on the bar equals §2.3 with')
    w('   the built-in short-term test, and the port with strict ties and that guard equals the strict draft. So')
    w('   the short-term test and the price guard account for every difference; repeating the test on every bar')
    w('   adds none.')
    w('')
    w('### One example of each (first on the tape)')
    w('')
    ex = ca[0]
    tape0 = ex['_tape']
    w('- Flat step, newest. %s' % _example_st(tape0, ex, 'newest', 'step'))
    w('- Flat step, oldest. %s' % _example_st(tape0, ex, 'oldest', 'step'))
    w('- Same plateau, oldest. %s' % _example_st(tape0, ex, 'oldest', 'plateau'))
    w('- Price guard, newest. %s' % _example_refusal(tape0, ex, 'newest'))
    w('')
    w('### The reference\'s label budget (an inference from its code, not verified on a chart)')
    w('')
    lpb = [a['variants'][tie]['labels_per_bar'] for a in fa + ca for tie in ('newest', 'oldest')]
    w('The reference copies a label on every bar on which the last three swings pass the test (lines 64 and')
    w('73), whether or not the copy is kept. On these tapes it creates %.2f to %.2f labels per bar. With its'
      % (min(lpb), max(lpb)))
    w('`max_labels_count = 500` that is about %d to %d bars of marks before the oldest are deleted. On the chart,'
      % (int(500 / max(lpb)), int(500 / min(lpb))))
    w('compare the probe with the reference over the latest %d bars or so. Taking the price of a deleted'
      % (int(500 / max(lpb) / 50) * 50))
    w('label as na, the budget changed %s on these tapes.'
      % ('no mark' if all(a['variants'][tie]['budget500_changes'] == 0 for a in fa + ca for tie in ('newest', 'oldest'))
         else 'some marks'))
    w('')
    w('## Real tape (optional)')
    w('')
    if not real:
        w('Not run. `python3 -I ict-re/swings/swing_twin.py --real <csv> --url <url>` adds it.')
    else:
        vn, vo, vs = real['variants']['newest'], real['variants']['oldest'], real['vs_strict']
        w('%s, %d bars, %s to %s, prices in points of %g. Source: %s (sha256 `%s`).'
          % (real['label'], real['bars'], real['first'], real['last'], real['point'], real['url'], real['sha256']))
        w('')
        w('| | strict | ours | reference, newest | reference, oldest |')
        w('|---|---|---|---|---|')
        w('| short-term swings | %d | %d | %d | %d |' % (real['strict']['ST'], real['ours']['ST'], vn['ref']['ST'], vo['ref']['ST']))
        w('| intermediate-term swings | %d | %d | %d | %d |' % (real['strict']['IT'], real['ours']['IT'], vn['ref']['IT'], vo['ref']['IT']))
        w('| long-term swings | %d | %d | %d | %d |' % (real['strict']['LT'], real['ours']['LT'], vn['ref']['LT'], vo['ref']['LT']))
        w('| short-term marks it has and ours lacks | %d | | %d | %d |' % (vs['strict_only']['ST'], vn['ref_only']['ST'], vo['ref_only']['ST']))
        w('| · of those, a flat step on a slope | | | %d | %d |' % (vn['st_ref_only_kinds']['step'], vo['st_ref_only_kinds']['step']))
        w('| · of those, another bar of the same plateau | | | %d | %d |' % (vn['st_ref_only_kinds']['plateau'], vo['st_ref_only_kinds']['plateau']))
        w('| · of those, a run at the tape edge or unexplained | | | %d | %d |' % (
            vn['st_ref_only_kinds']['edge'] + vn['st_ref_only_kinds']['other'], vo['st_ref_only_kinds']['edge'] + vo['st_ref_only_kinds']['other']))
        w('| short-term marks ours has and it lacks | %d | | %d | %d |' % (vs['ours_only']['ST'], vn['ours_only']['ST'], vo['ours_only']['ST']))
        w('| intermediate-term: only it / only ours | %s | | %s | %s |' % (
            _pair(vs['strict_only'], vs['ours_only'], 'IT'), _pair(vn['ref_only'], vn['ours_only'], 'IT'), _pair(vo['ref_only'], vo['ours_only'], 'IT')))
        w('| long-term: only it / only ours | %s | | %s | %s |' % (
            _pair(vs['strict_only'], vs['ours_only'], 'LT'), _pair(vn['ref_only'], vn['ours_only'], 'LT'), _pair(vo['ref_only'], vo['ours_only'], 'LT')))
        w('| swings the price guard refused (IT, LT) | | | %d, %d | %d, %d |' % (
            vn['price_guard_refusals']['IT'], vn['price_guard_refusals']['LT'], vo['price_guard_refusals']['IT'], vo['price_guard_refusals']['LT']))
        w('')
        kinds = real['tie_kinds']
        w('- A tie sits in %.1f %% of the three-bar windows of highs and in %.1f %% of those of lows.'
          % (100.0 * real['tie_windows']['H'] / real['bars'], 100.0 * real['tie_windows']['L'] / real['bars']))
        w('- Two neighbouring bars share a high %d times and a low %d times. In %d and %d of those the first bar'
          % (kinds['H']['adjacent'], kinds['L']['adjacent'], kinds['H']['handed_over'], kinds['L']['handed_over']))
        w('  closes on that price and the next opens on it: the tick size makes these ties, not the continuous session.')
        w('- The equal-neighbour rule adds %d short-term swings to the strict draft\'s %d: the plateaus it dropped.'
          % (vs['ours_only']['ST'], real['strict']['ST']))
        w('- The same structural checks as on the synthetic tapes (ours equals the plateau definition, the strict')
        w('  variant equals its own, both port identities, every short-term difference explained): %s.'
          % ('all hold' if real['all_checks'] else 'NOT ALL HOLD'))
        w('- The label budget changed %s on this tape (same assumption as above).'
          % ('no mark' if all(real['variants'][t]['budget500_changes'] == 0 for t in ('newest', 'oldest')) else 'some marks'))
    w('')
    return '\n'.join(L)


def analyses():
    """Tapes and their analyses, with each tape attached for the report's examples and the shots."""
    fine, coarse = synthetic_tapes()
    checks, extra, details, fa, ca = verify(fine, coarse)
    for a, t in zip(fa + ca, fine + coarse):
        a['_tape'] = t
    return checks, extra, details, fa, ca


def load_real_summary():
    if os.path.exists(REAL_JSON):
        with open(REAL_JSON, encoding='utf-8') as f:
            return json.load(f)
    return None


# ───────────────────────────── optional real tape ─────────────────────────────

def run_real(path, url, label):
    assert sys.flags.isolated, 'a downloaded file is untrusted data: run this with python3 -I'
    raw = open(path, 'rb').read()
    sha = hashlib.sha256(raw).hexdigest()
    rows = list(csv.reader(raw.decode('utf-8').splitlines()))
    head, rows = [c.strip().lower() for c in rows[0]], rows[1:]
    col = {name: head.index(name) for name in ('open', 'high', 'low', 'close')}
    o, h, l, c, stamps = [], [], [], [], []
    for r in rows:
        vals = [float(r[col[k]]) for k in ('open', 'high', 'low', 'close')]
        ints = [int(round(v)) for v in vals]
        assert all(abs(v - i) < 1e-6 for v, i in zip(vals, ints)), 'prices are expected in whole points'
        o.append(ints[0]); h.append(ints[1]); l.append(ints[2]); c.append(ints[3])
        stamps.append(r[0])
    tape = Tape(label, 0.1, o, h, l, c, stamps)      # one point is a tenth of a pip
    a = analyse(tape)
    ok = holds(a)
    out = summary(a)
    out.update(label=label, url=url, sha256=sha, file=os.path.relpath(path, ROOT), point=1e-5,
               first=stamps[0], last=stamps[-1], all_checks=ok)
    with open(REAL_JSON, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write('\n')
    print('real tape:', label, tape.n, 'bars · checks hold:', ok, '· wrote', os.path.relpath(REAL_JSON, ROOT))
    return 0 if ok else 1


# ───────────────────────────── shots ─────────────────────────────
# Dark TradingView surface. Candles are neutral so that colour is free for what the shot is about.
# The accent pair and the three-step ramp were run through the dataviz palette validator against
# this surface (categorical, all pairs; ordinal ramp): all checks pass.

SURFACE = '#131722'
INK = '#e6e8ee'            # titles, marks
INK2 = '#9aa0aa'           # axes, captions, legend
CANDLE = '#6f7482'
THIN_DOWN = '#7d8291'      # where a candle is too thin to be drawn hollow: two steps of the same ink
THIN_UP = '#a9aebb'
GRID = '#1f2431'
AXIS = '#2a2f3d'
REF_ONLY = '#d28e05'       # only the reference has it
OURS_ONLY = '#338ced'      # only ours has it
RAMP = {'ST': '#2370cd', 'IT': '#6aabf1', 'LT': '#cce3fd'}   # one hue; the lightest step is the strongest on dark

MARK_STYLE = {   # tier: (marker for highs, for lows, size in points, hollow)
    'ST': ('o', 'o', 4.4, False),
    'IT': ('^', 'v', 7.6, True),
    'LT': ('^', 'v', 9.2, False),
}
STACK = {'ST': 8.0, 'IT': 17.5, 'LT': 29.0}      # points beyond the bar's high or low
STACK_WIDE = {'ST': 9.0, 'IT': 24.0, 'LT': 39.0}  # where rings must not touch


def _figure(title, subtitle, rows=1, hspace=0.16, top=0.865, bottom=0.062):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.unicode_minus': False})
    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=SURFACE)
    gs = fig.add_gridspec(rows, 1, left=0.028, right=0.938, top=top, bottom=bottom, hspace=hspace)
    axes = [fig.add_subplot(gs[r, 0]) for r in range(rows)]
    fig.text(0.028, 0.957, title, color=INK, fontsize=17, fontweight='bold', va='center', ha='left')
    fig.text(0.028, 0.918, subtitle, color=INK2, fontsize=11, va='center', ha='left')
    for ax in axes:
        ax.set_facecolor(SURFACE)
        for side in ('top', 'left'):
            ax.spines[side].set_visible(False)
        for side in ('bottom', 'right'):
            ax.spines[side].set_color(AXIS)
            ax.spines[side].set_linewidth(1)
        ax.yaxis.tick_right()
        ax.tick_params(axis='both', colors=INK2, labelsize=9.5, length=3, width=1, color=AXIS)
        ax.grid(axis='y', color=GRID, linewidth=1, linestyle='-')
        ax.set_axisbelow(True)
    return fig, axes


def _legend(fig, handles, second_row=False):
    """One row of keys: at the right of the title row, or alone on the second row when it is long."""
    where = dict(loc='center left', bbox_to_anchor=(0.026, 0.918)) if second_row else \
        dict(loc='center right', bbox_to_anchor=(0.938, 0.957))
    fig.legend(handles=handles, ncol=len(handles), frameon=False, fontsize=10.5, labelcolor=INK2, handletextpad=0.45,
               columnspacing=1.7, handlelength=1.8, borderaxespad=0, **where)


def _mark_key(tier, text, color=INK):
    from matplotlib.lines import Line2D
    marker, _lo, size, hollow = MARK_STYLE[tier]
    return Line2D([], [], linestyle='none', marker=marker, markersize=size, markerfacecolor=SURFACE if hollow else color,
                  markeredgecolor=color, markeredgewidth=1.25 if hollow else 0, label=text)


def _ring_key(color, text):
    from matplotlib.lines import Line2D
    return Line2D([], [], linestyle='none', marker='o', markersize=12, markerfacecolor='none', markeredgecolor=color,
                  markeredgewidth=1.6, label=text)


def _price_axis(ax, tape, digits=4, nbins=8):
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    ax.yaxis.set_major_locator(MaxNLocator(nbins=nbins))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: ('%.' + str(digits) + 'f') % tape.price(v)))


def _candles(ax, tape, a, b, body=0.62, wick=1.0, hollow=True):
    """Bars a..b-1 in one neutral ink. Wide enough: up candles hollow, down candles filled.
    Too thin for that: up candles a lighter step."""
    from matplotlib.collections import LineCollection, PatchCollection
    from matplotlib.patches import Rectangle
    wicks, ups, downs = [], [], []
    for i in range(a, b):
        o, h, l, c = tape.o[i], tape.h[i], tape.l[i], tape.c[i]
        lo, hi = min(o, c), max(o, c)
        wicks.append([(i, l), (i, lo)])
        wicks.append([(i, hi), (i, h)])
        rect = Rectangle((i - body / 2, lo), body, max(hi - lo, (h - l) * 0.02))
        (ups if c >= o else downs).append(rect)
    ax.add_collection(LineCollection(wicks, colors=CANDLE if hollow else THIN_DOWN, linewidths=wick, zorder=2))
    if hollow:
        ax.add_collection(PatchCollection(ups, facecolor=SURFACE, edgecolor=CANDLE, linewidths=1.0, zorder=3))
        ax.add_collection(PatchCollection(downs, facecolor=CANDLE, edgecolor=CANDLE, linewidths=1.0, zorder=3))
    else:
        ax.add_collection(PatchCollection(ups, facecolor=THIN_UP, edgecolor='none', zorder=3))
        ax.add_collection(PatchCollection(downs, facecolor=THIN_DOWN, edgecolor='none', zorder=3))


def _offset(ax, points):
    from matplotlib.transforms import ScaledTranslation
    return ax.transData + ScaledTranslation(0, points / 72.0, ax.figure.dpi_scale_trans)


def _draw_marks(ax, marks, a, b, color=INK, tiers=TIERS, stack=STACK, scale=1.0, zorder=6):
    """Our marks for swings whose bar lies in a..b-1: dot, hollow triangle, filled triangle, stacked
    outward from the bar so that a swing of several tiers shows each of them."""
    for tier in tiers:
        hi_marker, lo_marker, size, hollow = MARK_STYLE[tier]
        for side in SIDES:
            pts = [m for m in marks[(tier, side)] if a <= m[0] < b]
            if not pts:
                continue
            sign = 1 if side == 'H' else -1
            ax.plot([m[0] for m in pts], [m[1] for m in pts], linestyle='none',
                    marker=hi_marker if side == 'H' else lo_marker, markersize=size * scale,
                    markerfacecolor=SURFACE if hollow else color, markeredgecolor=color,
                    markeredgewidth=1.25 if hollow else 0,
                    transform=_offset(ax, sign * stack[tier]), zorder=zorder, clip_on=False)


def _limits(ax, tape, a, b, pad=0.10):
    lo, hi = min(tape.l[a:b]), max(tape.h[a:b])
    span = hi - lo
    ax.set_xlim(a - 1.2, b + 0.2)
    ax.set_ylim(lo - pad * span, hi + pad * span)


def _pick_window(marks, n, width, step=20, need=(('LT', 'H'), ('LT', 'L')), start=200):
    """The first window that holds a long-term high and a long-term low away from its edges."""
    for a in range(start, n - width, step):
        if all(any(a + 12 <= m[0] and m[2] < a + width - 4 for m in marks[k]) for k in need):
            return a
    return start


def shot_marks(fa, path):
    """B_01: 160 bars of a fine-tick tape with our marks."""
    a0 = fa[0]
    tape, marks = a0['_tape'], a0['marks']
    width = 160
    a = _pick_window(marks, tape.n, width)
    b = a + width
    inview = {t: sum(1 for s in SIDES for m in marks[(t, s)] if a <= m[0] < b) for t in TIERS}
    fig, (ax,) = _figure(
        'C-56 twin · one swing hierarchy',
        '%s tick · bars %d to %d · in view: %d short-term, %d intermediate-term and %d long-term swings · '
        'a mark sits on the swing\'s own bar, highs above it and lows below'
        % (tape.name, a, b - 1, inview['ST'], inview['IT'], inview['LT']))
    _candles(ax, tape, a, b)
    _draw_marks(ax, marks, a, b)
    _limits(ax, tape, a, b, pad=0.13)
    _price_axis(ax, tape)
    ax.set_xlabel('bar', color=INK2, fontsize=10)
    # One swing of each tier carries its known-at bar: a hairline at the swing's price from its own bar
    # to the bar whose close made it known.
    span = ax.get_ylim()[1] - ax.get_ylim()[0]
    used = []
    notes = {}

    def room(m, side):      # how far the next 30 bars stay on the bar's side of the swing: space for the text
        nxt = range(m[0] + 1, min(m[0] + 31, tape.n))
        return min(m[1] - tape.h[j] for j in nxt) if side == 'H' else min(tape.l[j] - m[1] for j in nxt)

    for tier, side in (('LT', 'H'), ('IT', 'L'), ('ST', 'H')):
        higher = {'ST': 'IT', 'IT': 'LT'}.get(tier)
        cands = [m for m in marks[(tier, side)] if a + 8 <= m[0] and m[2] < b - 30
                 and all(abs(m[0] - u) > 20 for u in used)]
        if higher:      # one that is not also of the tier above, so the example shows this tier alone
            cands = [m for m in cands if (m[0], m[1]) not in swings(marks, (higher, side))] or cands
        if not cands:
            continue
        m = max(cands, key=lambda c: (room(c, side), -c[0]))
        used.append(m[0])
        ax.plot([m[0], m[2]], [m[1], m[1]], color=INK2, linewidth=1, zorder=4, solid_capstyle='butt')
        ax.plot([m[2], m[2]], [m[1] - 0.011 * span, m[1] + 0.011 * span], color=INK2, linewidth=1, zorder=4)
        lag = m[2] - m[0]
        dy = (STACK[tier] + 15) * (1 if side == 'H' else -1)
        ax.annotate('%s %s · known %d bar%s later' % (TIER_NAME[tier], 'high' if side == 'H' else 'low', lag,
                                                    '' if lag == 1 else 's'),
                    xy=(m[0], m[1]), xytext=(-3, dy), textcoords='offset points', color=INK, fontsize=10,
                    va='bottom' if side == 'H' else 'top', ha='left', zorder=8)
        notes['%s %s' % (tier, side)] = {'bar': m[0], 'known': m[2]}
    _legend(fig, [_mark_key('ST', 'short term · three candles'),
                  _mark_key('IT', 'intermediate term · △ high, ▽ low'),
                  _mark_key('LT', 'long term · ▲ high, ▼ low')])
    fig.savefig(path, facecolor=SURFACE)
    return {'tape': tape.name, 'bars': [a, b - 1], 'in_view': inview, 'known_at_examples': notes}


def _diff_points(mine, other, a, b):
    """Swings in a..b-1 that one side has and the other lacks: [(tier, side, bar, price, 'ref' | 'ours')]."""
    out = []
    for k in KEYS:
        have_mine, have_other = swings(mine, k), swings(other, k)
        for bar, price in sorted(have_other - have_mine):
            if a <= bar < b:
                out.append((k[0], k[1], bar, price, 'ref'))
        for bar, price in sorted(have_mine - have_other):
            if a <= bar < b:
                out.append((k[0], k[1], bar, price, 'ours'))
    return out


def shot_ties(ca, path):
    """B_02: one coarse-tick window twice, once per tie rule; marks that differ are ringed."""
    a0 = ca[0]
    tape, mine = a0['_tape'], a0['marks']
    width = 96
    every = {tie: _diff_points(mine, a0['variants'][tie]['marks'], 0, tape.n) for tie in ('newest', 'oldest')}
    best, best_score = 200, -1
    for a in range(200, tape.n - width, 8):          # the window with the widest mix of differences
        score = 0
        for tie in ('newest', 'oldest'):
            d = [x for x in every[tie] if a + 6 <= x[2] < a + width - 6]
            kinds = {(t, who) for t, _s, _b, _p, who in d}
            score += 3 * len(kinds) - 0.15 * max(0, len(d) - 9)
            for tier, side, bar, _price, at in a0['variants'][tie]['dropped']:
                if a + 6 <= bar < a + width - 6:
                    kept = [m for m in a0['variants'][tie]['marks'][(tier, side)] if m[2] <= at]
                    score += 4 if kept and kept[-1][0] >= a + 6 else 1      # both swings of the pair in view
        if score > best_score:
            best, best_score = a, score
    a, b = best, best + width
    fig, axes = _figure('C-56 twin · ours against the literal port of the reference, where bars tie', '',
                        rows=2, hspace=0.27, top=0.838)
    fig.text(0.938, 0.957, '%s tick (1 pip) · bars %d to %d' % (tape.name, a, b - 1), color=INK2, fontsize=11,
             va='center', ha='right')
    info = {'tape': tape.name, 'bars': [a, b - 1]}
    for ax, tie in zip(axes, ('newest', 'oldest')):
        v = a0['variants'][tie]
        _candles(ax, tape, a, b)
        _draw_marks(ax, mine, a, b, stack=STACK_WIDE)
        diffs = [x for x in every[tie] if a <= x[2] < b]
        for tier, side, bar, price, who in diffs:
            sign = 1 if side == 'H' else -1
            color = REF_ONLY if who == 'ref' else OURS_ONLY
            tr = _offset(ax, sign * STACK_WIDE[tier])
            if who == 'ref':        # the reference's own mark, in its colour, then the ring
                hi_marker, lo_marker, size, hollow = MARK_STYLE[tier]
                ax.plot([bar], [price], linestyle='none', marker=hi_marker if side == 'H' else lo_marker,
                        markersize=size, markerfacecolor=SURFACE if hollow else color, markeredgecolor=color,
                        markeredgewidth=1.25 if hollow else 0, transform=tr, zorder=7, clip_on=False)
                if tier == 'ST':    # the plateau: the two equal bars
                    pair = (bar - 1, bar) if tie == 'newest' else (bar, bar + 1)
                    ax.plot([pair[0] - 0.36, pair[1] + 0.36], [price, price], color=color, linewidth=2.2,
                            solid_capstyle='butt', zorder=5)
            ax.plot([bar], [price], linestyle='none', marker='o', markersize=14.5, markerfacecolor='none',
                    markeredgecolor=color, markeredgewidth=1.5, transform=tr, zorder=8, clip_on=False)
        # A swing the price guard refused: joined to the last kept mark, which has the same price.
        refused = [x for x in v['dropped'] if a <= x[2] < b]
        for tier, side, bar, price, at in refused:
            kept = [m for m in v['marks'][(tier, side)] if m[2] <= at]
            if not kept:
                continue
            sign = 1 if side == 'H' else -1
            tr = _offset(ax, sign * STACK_WIDE[tier])
            ax.plot([max(kept[-1][0], a - 1), bar], [price, price], color=OURS_ONLY, linewidth=1.0, transform=tr,
                    zorder=5, clip_on=True)
            ax.plot([bar], [price], linestyle='none', marker='|', markersize=9, markeredgecolor=OURS_ONLY,
                    markeredgewidth=1.4, transform=tr, zorder=5)      # the refused swing, also where no one marks it
        _limits(ax, tape, a, b, pad=0.34)
        ax.set_xlim(a - 1.6, b + 1.2)
        _price_axis(ax, tape, nbins=6)
        n_ref = sum(1 for d in diffs if d[4] == 'ref')
        n_ours = sum(1 for d in diffs if d[4] == 'ours')
        ax.text(0.0, 1.045, 'tie rule: %s' % tie, transform=ax.transAxes, color=INK, fontsize=12, fontweight='bold',
                va='bottom', ha='left')
        ax.text(0.112, 1.045,
                ('the built-in is taken to return the %s of two equal bars · in view: %d swing%s only the reference '
                 'marks, %d only ours, %d refused by the price guard'
                 % ('later' if tie == 'newest' else 'earlier', n_ref, '' if n_ref == 1 else 's', n_ours, len(refused))),
                transform=ax.transAxes, color=INK2, fontsize=10.5, va='bottom', ha='left')
        info[tie] = {'only_reference': n_ref, 'only_ours': n_ours, 'refused_by_price_guard': len(refused)}
    axes[1].set_xlabel('bar', color=INK2, fontsize=10)
    from matplotlib.lines import Line2D
    _legend(fig, [_mark_key('ST', 'ours: short term'), _mark_key('IT', 'intermediate term'), _mark_key('LT', 'long term'),
                  _ring_key(REF_ONLY, 'only the reference marks it'), _ring_key(OURS_ONLY, 'only ours marks it'),
                  Line2D([], [], color=REF_ONLY, linewidth=2.2, label='two equal bars'),
                  Line2D([], [], color=OURS_ONLY, linewidth=1.0, marker='|', markersize=9, markeredgewidth=1.4,
                         markevery=[1], label='same price as the last one kept: refused')],
            second_row=True)
    fig.savefig(path, facecolor=SURFACE)
    return info


def shot_levels(fa, path):
    """B_03: 600 bars; the latest ST, IT and LT high and low, one pair of step lines per panel.
    A level is drawn from the bar that made it known until the next one replaces it. On the two slower
    tiers a thin lead-in runs from the swing's own bar to that bar."""
    from matplotlib.collections import LineCollection
    from matplotlib.lines import Line2D
    a0 = fa[0]
    tape, series, marks = a0['_tape'], a0['series'], a0['marks']
    width = 600
    a = 900
    b = a + width
    slots = {('ST', 'H'): (0, 1), ('IT', 'H'): (2, 3), ('LT', 'H'): (4, 5),
             ('ST', 'L'): (6, 7), ('IT', 'L'): (8, 9), ('LT', 'L'): (10, 11)}
    lw = {'ST': 1.3, 'IT': 1.7, 'LT': 2.1}
    fig, axes = _figure('C-56 twin · what each tier offers as a level', '', rows=3, hspace=0.11, top=0.872)
    margin = 44                                      # bars of empty space at the right for the labels
    total, held = {}, {}
    for ax, tier in zip(axes, TIERS):
        _candles(ax, tape, a, b, body=0.6, wick=0.8, hollow=False)
        new = 0
        spans = []
        ends = []
        for side in SIDES:
            px, at = slots[(tier, side)]
            levels, leads = [], []
            start = a
            for i in range(a, b + 1):
                last = i == b
                if last or (i > a and (series[i][px], series[i][at]) != (series[i - 1][px], series[i - 1][at])):
                    y, t = series[i - 1][px], series[i - 1][at]
                    if y is not None:
                        levels.append([(start, y), (i, y)])
                        if start > a:
                            new += 1
                            spans.append(i - start)
                            if tier != 'ST' and t >= a:
                                leads.append([(t, y), (start, y)])
                    start = i
            ax.add_collection(LineCollection(leads, colors=RAMP[tier], linewidths=0.8, alpha=0.55, zorder=4))
            ax.add_collection(LineCollection(levels, colors=RAMP[tier], linewidths=lw[tier], zorder=5,
                                             capstyle='butt'))
            ends.append((series[b - 1][px], '%s %s' % (tier, 'high' if side == 'H' else 'low')))
        if tier != 'ST':      # the swings behind the levels: only those already known at the last bar in view
            known = {k: [m for m in marks[k] if m[2] < b] for k in KEYS}
            _draw_marks(ax, known, a, b, tiers=(tier,), stack={tier: 7.5}, scale=0.72)
        total[tier] = new
        held[tier] = sorted(spans)[len(spans) // 2] if spans else 0
        _limits(ax, tape, a, b, pad=0.09)
        ax.set_xlim(a - 3, b + margin)
        _price_axis(ax, tape, nbins=5)
        # Direct labels at the right end, moved apart where they would touch, each tied to its level.
        lo, hi = ax.get_ylim()
        gap = (hi - lo) * 0.085
        ends.sort()
        ys = [e[0] for e in ends]
        if ys[1] - ys[0] < gap:
            mid = (ys[0] + ys[1]) / 2
            ys = [mid - gap / 2, mid + gap / 2]
        for (y0, text), y in zip(ends, ys):
            ax.plot([b, b + 3, b + 7], [y0, y0, y], color=RAMP[tier], linewidth=1.0, zorder=4)
            ax.text(b + 9, y, text, color=INK, fontsize=10, va='center', ha='left', zorder=8)
        ax.text(0.004, 0.93, '%s · %d new levels in view · a level stands for %d bars (median)'
                % (TIER_NAME[tier], total[tier], held[tier]),
                transform=ax.transAxes, color=INK, fontsize=10.5, va='top', ha='left', zorder=9)
        if ax is not axes[-1]:
            ax.tick_params(axis='x', labelbottom=False)
    axes[-1].set_xlabel('bar', color=INK2, fontsize=10)
    fig.texts[1].set_text('%s tick · bars %d to %d · the latest swing of each tier, drawn as a level from the bar whose close '
                          'made it known until the next one replaces it' % (tape.name, a, b - 1))
    _legend(fig, [Line2D([], [], color=RAMP['IT'], linewidth=2.2, label='a level, from the bar that made it known'),
                  Line2D([], [], color=RAMP['IT'], linewidth=0.8, alpha=0.55, label='from the swing\'s own bar to that bar'),
                  _mark_key('IT', 'the swing')])
    fig.savefig(path, facecolor=SURFACE)
    return {'tape': tape.name, 'bars': [a, b - 1], 'new_levels_in_view': total, 'median_bars_a_level_stands': held}


def shots(fa, ca, which=(1, 2, 3)):
    import matplotlib.pyplot as plt  # noqa: F401  (imported late: the checks need only the standard library)
    os.makedirs(SHOTS, exist_ok=True)
    out = {}
    for number, (name, fn, arg) in enumerate((('B_01_twin_marks.png', shot_marks, fa),
                                              ('B_02_ours_vs_reference_ties.png', shot_ties, ca),
                                              ('B_03_tier_levels.png', shot_levels, fa)), 1):
        if number not in which:
            continue
        out[name] = fn(arg, os.path.join(SHOTS, name))
        plt.close('all')
    return out


# ───────────────────────────── main ─────────────────────────────

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--no-shots', action='store_true')
    ap.add_argument('--shots', default='1,2,3', help='which of the three shots to write, e.g. 2')
    ap.add_argument('--real', metavar='CSV')
    ap.add_argument('--url', default='')
    ap.add_argument('--label', default='EURUSD H1')
    args = ap.parse_args(argv)
    if args.real:
        return run_real(args.real, args.url, args.label)

    checks, extra, details, fa, ca = analyses()
    os.makedirs(SCRATCH, exist_ok=True)
    text = ties_report(fa, ca, load_real_summary())
    with open(TIES_MD, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('tapes: %d fine + %d coarse, %d bars each, seeds %s' % (len(fa), len(ca), N_BARS, list(SEEDS)))
    for a in fa + ca:
        print('  %-14s ties H/L %4d %4d   ours ST/IT/LT %s   ref newest %s   ref oldest %s' % (
            a['name'], a['tie_windows']['H'], a['tie_windows']['L'], _triple(a['ours']),
            'equal' if a['variants']['newest']['equal'] else _triple(a['variants']['newest']['ref']),
            'equal' if a['variants']['oldest']['equal'] else _triple(a['variants']['oldest']['ref'])))
    for name, ok in list(checks.items()) + list(extra.items()):
        print('  %-5s %s' % ('true' if ok else 'FALSE', name))
    print('wrote', os.path.relpath(TIES_MD, ROOT))
    if not args.no_shots:
        for name, info in shots(fa, ca, [int(x) for x in args.shots.split(',')]).items():
            print('wrote', os.path.join('shots', name), json.dumps(info))
    return 0 if all(checks.values()) and all(extra.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
