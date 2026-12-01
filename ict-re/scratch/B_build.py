#!/usr/bin/env python3
"""Brief B, C-56: the edit list for ICT Range Engine v6.6.3 -> v6.7.0, as data.

One source for three things:
  python3 ict-re/scratch/B_build.py plan    writes ict-re/scratch/B_edit_plan.md   (the plan, before any build)
  python3 ict-re/scratch/B_build.py build   writes ict-re/src/ICT_Range_Engine_v6.7.0.pine
                                            and    ict-re/swings/ICT_RE_Swing_Probe.pine

Every edit names baseline line numbers (1-based, the file split on CRLF) and carries the exact
text it expects there. The build stops if the baseline does not hold that text. The baseline is
never written. Checking the result is not this script's job: ict-re/swings/selfcheck.py does it
without importing anything from here.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASELINE = os.path.join(ROOT, 'baseline', 'ICT_Range_Engine_v6.6.3.pine')
ENGINE = os.path.join(ROOT, 'src', 'ICT_Range_Engine_v6.7.0.pine')
PROBE = os.path.join(ROOT, 'swings', 'ICT_RE_Swing_Probe.pine')
PLAN_MD = os.path.join(HERE, 'B_edit_plan.md')
BASELINE_SHA = '16a4d20731db38c5354428785ccb6d29f1b1151da5ef33fa95a9e3dcbc9c22c9'
EOL = '\r\n'


def baseline_lines():
    raw = open(BASELINE, 'rb').read()
    assert hashlib.sha256(raw).hexdigest() == BASELINE_SHA, 'baseline hash differs from PLAN §0'
    text = raw.decode('utf-8')
    assert text.count('\r\n') == text.count('\n') == text.count('\r'), 'baseline is not pure CRLF'
    return text.split(EOL)


# ───────────────────────────── the new texts ─────────────────────────────

ATTRIBUTION = ('//  Swing hierarchy (short, intermediate, long term) adapted from "Simple ICT Market Structure" '
               'by toodegrees (Mozilla Public License 2.0 — https://mozilla.org/MPL/2.0/).')

V670_LINE = ('//  v6.7.0: one swing hierarchy for every module (C-56). Short-term swings are three candles; '
             'intermediate and long term are built from them; levels and trend take the tier of one input. '
             'Day engine unchanged.')


def table_row(label, value, grade, width):
    return '//   ' + label.ljust(25) + value.ljust(width) + grade


V4_ROWS = [
    ('Short-term swing', 'three candles: strictly above (below) the bar before and the bar after', 'A  (V4)'),
    ('Intermediate-term swing', 'a short-term swing between two lower (higher) short-term swings',
     'B  (reference: toodegrees; corpus citation owed)'),
    ('Long-term swing', 'an intermediate-term swing between two lower (higher) ones',
     'B  (reference: toodegrees; corpus citation owed)'),
    ('Ties', 'equal neighbours count as one candle; a run of equal highs (lows) is one swing, on its last bar', 'C'),
    ('Default tier', 'Intermediate, for levels and trend', 'C'),
]
V4_TABLE_WIDTH = max(len(v) for _, v, _ in V4_ROWS) + 1
assert all(len(k) < 25 for k, _, _ in V4_ROWS)
V4_TABLE = [
    '//  ----------------------------------------------------------------------------',
    "//  V4 SWING HIERARCHY (v6.7.0, C-56) — grade A is sourced, grade B is an outside reference whose corpus "
    "citation is owed, grade C is the module's own choice",
] + [table_row(k, v, g, V4_TABLE_WIDTH) for k, v, g in V4_ROWS]

PROFILE_ROW = table_row('Swing', 'three candles (short term), shared', 'A  (V4, C-56)', 37)

STRUCT_TIER = [
    'structTier = input.string("Intermediate", "Structure tier for levels and trend", options = ["Short", "Intermediate", "Long"], group = modGroup,',
    '     tooltip = "Which swings supply the old high and old low of H1, H4, D and W (the profile level set, the register\'s at-a-level bit, '
    'governing support and resistance of V2, V8 and V9) and the close-beyond trend of the symbol and of the Dollar Index. '
    'Short: three-candle swings. Intermediate: a short-term swing between two lower (higher) ones. '
    'Long: an intermediate-term swing between two lower (higher) ones. '
    'Proof swings, sweep references and the V9 hourly swing always use short-term swings. Grade C.")',
]

SWINGS_CALL = '[stH, stHAt, itH, itHAt, ltH, ltHAt, stL, stLAt, itL, itLAt, ltL, ltLAt, ev] = f_swings()'

F_SWINGS = [
    '// C-56 (v6.7.0). One swing hierarchy for every module. Short term: a bar whose high is strictly above the',
    '// high of the bar after it and strictly above the nearest earlier high that differs from it. Equal',
    '// neighbouring highs therefore count as one candle: a run of equal highs is one swing, marked on its last',
    '// bar, when the bar before the run and the bar after the run are both lower. With no equal neighbours',
    '// this is the three-candle swing. Known at the close of the bar after it. Intermediate term: a short-term',
    '// high whose two neighbours in the sequence of short-term highs are both strictly lower; known when the',
    '// short-term high after it becomes known. Long term: the same test in the sequence of intermediate-term',
    '// highs. Lows mirror highs. Highs and lows are separate sequences: nothing forces them to alternate.',
    '// No minimum size, no dedupe, no other filter. bH and bL hold the nearest earlier high and low that',
    '// differ from those of the bar before this one.',
    '// Rule adapted from "Simple ICT Market Structure" by toodegrees (MPL 2.0). State is prices and times.',
    '// Returns the latest short, intermediate and long-term high, then low, each with its bar\'s open time,',
    '// then the events of this bar: 1 ST high, 2 ST low, 4 IT high, 8 IT low, 16 LT high, 32 LT low.',
    '// Nothing is offset here. Each caller applies its own offset, so a swing is used only once it is known.',
    'f_swings() =>',
    '    float h1 = high[1]',
    '    float h2 = high[2]',
    '    float l1 = low[1]',
    '    float l2 = low[2]',
    '    int t1 = time[1]',
    '    var float sAH = na',
    '    var float sBH = na',
    '    var int sBHt = na',
    '    var float iAH = na',
    '    var float iBH = na',
    '    var int iBHt = na',
    '    var float lBH = na',
    '    var int lBHt = na',
    '    var float bH = na',
    '    var float sAL = na',
    '    var float sBL = na',
    '    var int sBLt = na',
    '    var float iAL = na',
    '    var float iBL = na',
    '    var int iBLt = na',
    '    var float lBL = na',
    '    var int lBLt = na',
    '    var float bL = na',
    '    int ev = 0',
    '    if not na(h2) and h1 != h2',
    '        bH := h2',
    '    if h1 > high and not na(bH) and h1 > bH',
    '        if not na(sAH) and sBH > sAH and sBH > h1',
    '            if not na(iAH) and iBH > iAH and iBH > sBH',
    '                lBH := iBH',
    '                lBHt := iBHt',
    '                ev += 16',
    '            iAH := iBH',
    '            iBH := sBH',
    '            iBHt := sBHt',
    '            ev += 4',
    '        sAH := sBH',
    '        sBH := h1',
    '        sBHt := t1',
    '        ev += 1',
    '    if not na(l2) and l1 != l2',
    '        bL := l2',
    '    if l1 < low and not na(bL) and l1 < bL',
    '        if not na(sAL) and sBL < sAL and sBL < l1',
    '            if not na(iAL) and iBL < iAL and iBL < sBL',
    '                lBL := iBL',
    '                lBLt := iBLt',
    '                ev += 32',
    '            iAL := iBL',
    '            iBL := sBL',
    '            iBLt := sBLt',
    '            ev += 8',
    '        sAL := sBL',
    '        sBL := l1',
    '        sBLt := t1',
    '        ev += 2',
    '    [sBH, sBHt, iBH, iBHt, lBH, lBHt, sBL, sBLt, iBL, iBLt, lBL, lBLt, ev]',
]

F_TIER = [
    '// The tier a level and structure reader takes. Swing readers take the short term, always.',
    'f_tier(float st, float it, float lt) =>',
    '    structTier == "Short" ? st : structTier == "Long" ? lt : it',
]

GLOBAL_CALL = ('[swStH, swStHAt, swItH, swItHAt, swLtH, swLtHAt, swStL, swStLAt, swItL, swItLAt, swLtL, swLtLAt, swEv]'
               ' = f_swings()')

CHART_SWINGS = [
    '// v6.7.0, C-56: the chart timeframe\'s swing hierarchy. Volume 9 reads its short-term swings on an hourly',
    '// chart; the structure marks and the last Data Window plot read the whole tuple.',
    GLOBAL_CALL,
    '// The short-term swing that became known on this bar, else na: bits 1 and 2 of the event mask, tested',
    '// as f_mmBit tests them (it is declared further down). Then the latest one known before this bar.',
    'float phMod = swEv % 2 == 1 ? swStH : na',
    'float plMod = math.floor(swEv / 2) % 2 == 1 ? swStL : na',
    'float prevPh = swStH[1]',
    'float prevPl = swStL[1]',
]

STRUCT_INPUTS = [
    'structGroup = "⑧f V4 · Market structure marks"',
    'showStructST = input.bool(false, "Short-term swings", group = structGroup, tooltip = "A · at every short-term swing of the chart timeframe: '
    'a bar whose high (low) is strictly above (below) the bar after it and the nearest earlier high (low) that differs from it. '
    'Three candles; equal neighbours count as one candle (grade C). Grade A.")',
    'showStructIT = input.bool(true, "Intermediate-term swings", group = structGroup, tooltip = "A △ or ▽ at every intermediate-term swing of the chart timeframe: '
    'a short-term swing between two lower (higher) short-term swings. Reference: toodegrees; corpus citation owed. Grade B.")',
    'showStructLT = input.bool(true, "Long-term swings", group = structGroup, tooltip = "A ▲ or ▼ at every long-term swing of the chart timeframe: '
    'an intermediate-term swing between two lower (higher) ones. Reference: toodegrees; corpus citation owed. Grade B.")',
]

MARKS = [
    '// ─── V4 structure marks. Display only, chart timeframe only (v6.7.0, C-56).',
    '// One label per event of the chart timeframe\'s swing hierarchy, made on confirmed bars only, at the',
    '// swing\'s own bar and price: "·" short term, "△" / "▽" intermediate term, "▲" / "▼" long term. Every',
    '// mark is in ink: structure is neutral, the accents stay reserved for bias. The section reads the',
    '// tuple of the global f_swings() call and nothing else from research. Nothing below changes a swing.',
    'var array<label> structST = array.new<label>()',
    'var array<label> structIT = array.new<label>()',
    'var array<label> structLT = array.new<label>()',
    '// Tooltip: the tier and side with the price, the swing\'s bar, and the close of the bar it became known on.',
    'f_structMark(array<label> pool, int keep, string tier, bool isHigh, float price, int at, string glyph, int fade) =>',
    '    string tip = tier + (isHigh ? " high " : " low ") + f_modPx(price) + "\\n" +',
    '         "bar " + str.format_time(at, "yyyy-MM-dd HH:mm", tzNY) + " NY\\n" +',
    '         "known " + str.format_time(time_close, "yyyy-MM-dd HH:mm", tzNY) + " NY"',
    '    pool.push(label.new(at, price, glyph, xloc = xloc.bar_time, yloc = yloc.price, style = isHigh ? label.style_label_down : label.style_label_up,',
    '         color = color.new(ink, 100), textcolor = color.new(ink, fade), size = size.tiny, tooltip = tip))',
    '    pool.cap(keep)',
    'if barstate.isconfirmed',
    '    if showStructST',
    '        if f_mmBit(swEv, 1)',
    '            f_structMark(structST, 200, "Short-term", true, swStH, swStHAt, "·", 50)',
    '        if f_mmBit(swEv, 2)',
    '            f_structMark(structST, 200, "Short-term", false, swStL, swStLAt, "·", 50)',
    '    if showStructIT',
    '        if f_mmBit(swEv, 4)',
    '            f_structMark(structIT, 80, "Intermediate-term", true, swItH, swItHAt, "△", 20)',
    '        if f_mmBit(swEv, 8)',
    '            f_structMark(structIT, 80, "Intermediate-term", false, swItL, swItLAt, "▽", 20)',
    '    if showStructLT',
    '        if f_mmBit(swEv, 16)',
    '            f_structMark(structLT, 40, "Long-term", true, swLtH, swLtHAt, "▲", 0)',
    '        if f_mmBit(swEv, 32)',
    '            f_structMark(structLT, 40, "Long-term", false, swLtL, swLtLAt, "▼", 0)',
]

EVENT_PLOT = 'plot(swEv, "V4 swing events (chart)", display = vDisp, precision = 0)'

TIER_NAMES = {'N': ('mmNTierH', 'mmNTierL'), 'H': ('mmHTierH', 'mmHTierL'),
              '4': ('mm4TierH', 'mm4TierL'), 'D': ('mmDTierH', 'mmDTierL')}


def swap(line, old, new):
    assert line.count(old) == 1, (old, line[:80])
    return line.replace(old, new)


def edits(base):
    """The edit list, in baseline line order. Each: id, site, first, last (inclusive; last = first - 1
    means an insertion before `first`), before (list), after (list), note."""
    def B(a, b=None):
        return base[a - 1:(b or a)]

    E = []

    def rep(eid, site, a, b, after, note):
        E.append(dict(id=eid, site=site, first=a, last=b, before=B(a, b), after=after, note=note))

    def ins(eid, site, after_line, new, note):
        E.append(dict(id=eid, site=site, first=after_line + 1, last=after_line, before=[], after=new, note=note))

    # ── header and indicator() (PLAN §2.7)
    rep('E01', 'header banner', 3, 3, [swap(base[2], 'v6.6.3', 'v6.7.0')],
        'The banner would otherwise state a false version (§2.7, last sentence).')
    ins('E02', 'header attribution, beside the figure-snap attribution', 7, [ATTRIBUTION],
        'The line of §2.7, on one line so that it can be searched whole.')
    ins('E03', 'header, one line above the v6.6.3 line', 8, [V670_LINE], 'Wording composed from §2.4; no new claim.')
    rep('E04', 'header, V6/V7 profile table, the "Swing shoulder" row', 109, 109, [PROFILE_ROW],
        'Corrected to the new fact: the profile swing is the three-candle short-term swing, grade A.')
    ins('E05', 'header, new graded table after the V5 register table', 123, V4_TABLE,
        'The five grade lines of §2.1, in the style of the two tables above it.')
    rep('E06', 'indicator()', 246, 248,
        [swap(swap(base[245], 'ICT Range Engine v6.6.3', 'ICT Range Engine v6.7.0'), '"ICT v6.6.3"', '"ICT v6.7.0"'),
         base[246], swap(base[247], 'max_labels_count = 250', 'max_labels_count = 500')],
        'Title, short title, and the label budget of §2.6.')

    # ── §2.5 row 1: the input
    rep('E07', '§2.5 · 1240 input modShoulder', 1240, 1240, STRUCT_TIER,
        'Replaced in place by exactly one input (J-5), wrapped as line 1243–1244 is.')

    # ── §2.3: the two functions, before f_modStructure
    ins('E08', '§2.3 · f_swings() and f_tier(), defined after f_meets (1291–1292) and before f_modStructure',
        1293, F_SWINGS + [''] + F_TIER + [''],
        'structTier (1240) is declared above; f_modStructure (1296) is the first reader.')

    # ── §2.5 row 2
    rep('E09', '§2.5 · 1296 f_modStructure()', 1297, 1300,
        ['    ' + SWINGS_CALL, '    float rh = f_tier(stH, itH, ltH)', '    float rl = f_tier(stL, itL, ltL)'],
        'Lines 1301–1306 (trend rule, three outputs) are untouched.')

    # ── §2.5 row 3
    rep('E10', '§2.5 · 1392–1397 chart pivots', 1392, 1397, CHART_SWINGS,
        'phId and plId had no reader: deleted. f_mmBit is declared at 1758, so its body is written out here.')

    # ── §2.5 row 4
    rep('E11', '§2.5 · 1466 f_hPacket()', 1467, 1471,
        ['    ' + SWINGS_CALL,
         '    float ph = ev % 2 == 1 ? stH : na',
         '    float pl = math.floor(ev / 2) % 2 == 1 ? stL : na',
         '    float priorHigh = stH[1]',
         '    float priorLow = stL[1]',
         swap(base[1470], 'time[modShoulder + 1]]', 'time[2]]')],
        'Ten outputs, same order, same meanings. The swing bar is one bar before the bar it became known on.')

    # ── §2.5 rows 5 and 6
    rep('E12', '§2.5 · 1528 pivotAt', 1528, 1528, [swap(base[1527], 'time[modShoulder]', 'time[1]')], '')
    rep('E13', '§2.5 · 1641 SMT request', 1641, 1641,
        [swap(base[1640], '[time[1], time[modShoulder + 1], low[modShoulder + 1], high[modShoulder + 1]]',
              '[time[1], time[2], low[2], high[2]]')], 'Line 1640 (the destructuring) is untouched.')

    # ── §2.6: the three inputs
    ins('E14', '§2.6 · three inputs appended after profileBlocks (1684)', 1684, STRUCT_INPUTS,
        'After the last existing input in file order (J-5). Inputs 129 to 131.')

    # ── §2.5 row 7
    rep('E15a', '§2.5 · 1793 f_mmPacket(lag), the swing lines', 1794, 1799,
        ['    ' + SWINGS_CALL,
         '    float lastHigh = stH',
         '    float lastLow = stL',
         '    int lastHighAt = stHAt',
         '    int lastLowAt = stLAt',
         '    float tierHigh = f_tier(stH, itH, ltH)',
         '    float tierLow = f_tier(stL, itL, ltL)'],
        'The four names the tuple already returns keep their names and meanings, now fed from ST.')
    rep('E15b', '§2.5 · 1793 f_mmPacket(lag), the returned tuple', 1803, 1803,
        [swap(base[1802], 'gap[lag]]', 'gap[lag], tierHigh[lag], tierLow[lag]]')],
        'Elements 20 and 21 appended: the chosen tier\'s high and low, [lag].')
    for eid, n, key in (('E16a', 1805, 'N'), ('E16b', 1806, 'H'), ('E16c', 1808, '4'), ('E16d', 1810, 'D')):
        hi, lo = TIER_NAMES[key]
        gap = 'mm%sGap]' % key
        rep(eid, '§2.5 · f_mmPacket destructuring, line %d' % n, n, n,
            [swap(base[n - 1], gap, gap[:-1] + ', %s, %s]' % (hi, lo))],
            'Two names appended to the list. MMBar.new (1812–1815) and the MMBar type are untouched.')

    # ── §2.5 rows 8 and 9
    rep('E17', '§2.5 · 2194 mmLevels', 2194, 2194,
        [swap(base[2193], 'array.from(nz(hPH, hRes), nz(hPL, hSup), mm4PH, mm4PL, vDHi',
              'array.from(mmHTierH, mmHTierL, mm4TierH, mm4TierL, vDHi')],
        'Slots 0–3 from the H1 and H4 packets. Slots 4–7 keep their names; f_modStructure now feeds them the tier.')

    # ── §2.6: the marks section
    ins('E18', '§2.6 · marks section, just before "// ─── Dashboard" (3293)', 3292, MARKS + [''], '')

    # ── §2.7: dashboard title and the appended plot
    rep('E19', '§2.7 · dashboard title string', 3335, 3335,
        [swap(base[3334], '"ICT RANGE ENGINE v6.6.3"', '"ICT RANGE ENGINE v6.7.0"')], '')
    ins('E20', '§2.7 · one plot appended after the last existing plot (3450, the last line)', 3450, [EVENT_PLOT],
        'The baseline ends without a line break; so does the new file.')
    return E


EXPECT_BEFORE = {   # the baseline text each replaced range must hold, checked before anything is written
    3: ['//  ICT RANGE ENGINE v6.6.3 Modules — Unit Sources · Figure Snapping · Deviation Ladder'],
    109: ['//   Swing shoulder           2 bars, shared with the other modules C'],
    1240: ['modShoulder = input.int(2, "Confirmed swing shoulder", minval = 1, maxval = 8, group = modGroup)'],
    1297: ['    float ph = ta.pivothigh(high, modShoulder, modShoulder)',
           '    float pl = ta.pivotlow(low, modShoulder, modShoulder)',
           '    float rh = ta.valuewhen(not na(ph), ph, 0)',
           '    float rl = ta.valuewhen(not na(pl), pl, 0)'],
    1392: ['float phMod = ta.pivothigh(high, modShoulder, modShoulder)',
           'float plMod = ta.pivotlow(low, modShoulder, modShoulder)',
           'float prevPh = ta.valuewhen(not na(phMod), phMod, 0)[1]',
           'float prevPl = ta.valuewhen(not na(plMod), plMod, 0)[1]',
           'int phId = ta.valuewhen(not na(phMod), bar_index - modShoulder, 0)[1]',
           'int plId = ta.valuewhen(not na(plMod), bar_index - modShoulder, 0)[1]'],
    1467: ['    float ph = ta.pivothigh(high, modShoulder, modShoulder)',
           '    float pl = ta.pivotlow(low, modShoulder, modShoulder)',
           '    float priorHigh = ta.valuewhen(not na(ph), ph, 0)[1]',
           '    float priorLow = ta.valuewhen(not na(pl), pl, 0)[1]',
           '    [time[1], open[1], high[1], low[1], close[1], priorHigh[1], priorLow[1], ph[1], pl[1], time[modShoulder + 1]]'],
    1528: ['        int pivotAt = nativeH ? time[modShoulder] : hPivotAt'],
    1794: ['    float ph = ta.pivothigh(high, modShoulder, modShoulder)',
           '    float pl = ta.pivotlow(low, modShoulder, modShoulder)',
           '    float lastHigh = ta.valuewhen(not na(ph), ph, 0)',
           '    float lastLow = ta.valuewhen(not na(pl), pl, 0)',
           '    int lastHighAt = ta.valuewhen(not na(ph), time[modShoulder], 0)',
           '    int lastLowAt = ta.valuewhen(not na(pl), time[modShoulder], 0)'],
    2194: ['array<float> mmLevels = array.from(nz(hPH, hRes), nz(hPL, hSup), mm4PH, mm4PL, vDHi, vDLo, vWHi, vWLo)'],
}

EXPECT_ANCHOR = {   # neighbours of every insertion, so an insertion cannot land in the wrong place
    7: '//  (Mozilla Public License 2.0 — https://mozilla.org/MPL/2.0/).',
    8: '//  ----------------------------------------------------------------------------',
    9: '//  v6.6.3: display only (C-55): in Lines mode each cluster gains a faint dotted line at its far edge.',
    123: '//   Breaker test             raid beyond a plain swing, no hold, inside the window C',
    124: '//  ----------------------------------------------------------------------------',
    1292: '    not na(lower) and not na(upper) and hi >= lower and lo <= upper',
    1293: '',
    1294: '// Both the structure break and the pivot supplying its level must be known.',
    1296: 'f_modStructure() =>',
    1466: 'f_hPacket() =>',
    1685: 'profileChart = chart.is_standard and timeframe.isminutes and (timeframe.multiplier == 5 or timeframe.multiplier == 15)',
    1793: 'f_mmPacket(simple int lag) =>',
    3292: '',
    3293: '// ─── Dashboard',
    3450: 'plot(xraySig, "xraySig", display = vDisp, precision = 0)',
}


def check_expectations(base):
    assert len(base) == 3450, len(base)
    for n, want in EXPECT_BEFORE.items():
        got = base[n - 1:n - 1 + len(want)]
        assert got == want, 'baseline line %d is not what the plan expects:\n%r' % (n, got)
    for n, want in EXPECT_ANCHOR.items():
        assert base[n - 1] == want, 'baseline line %d is not the expected anchor: %r' % (n, base[n - 1])
    assert base[1683].startswith('profileBlocks = input.bool(false, "Order blocks as profile levels"')
    assert table_row('Return band', '62 to 79 % of the leg', 'A', 37) == base[109], 'profile table columns'
    assert table_row('Tiers', 'H1, H4, D', 'A', 54) == base[114], 'register table columns'


def apply(base, E):
    out = []
    cur = 1
    for e in sorted(E, key=lambda e: (e['first'], e['last'])):
        assert e['first'] >= cur, (e['id'], cur)
        out.extend(base[cur - 1:e['first'] - 1])
        out.extend(e['after'])
        cur = max(cur, e['last'] + 1)
    out.extend(base[cur - 1:])
    return out


def probe_lines(base):
    """The standalone probe (brief B, build item 3)."""
    ink = swap(base[329], ', group = gE)', ')')
    assert base[329] == 'ink = input.color(color.new(#8a8f98, 0), "Ink (structure)", group = gE)'
    cap = base[438:441]
    assert cap[0] == 'method cap(array<label> a, int n) =>', cap
    tz = base[449]
    assert tz == 'tzNY = "America/New_York"'
    mod_px = base[1288:1290]
    assert mod_px[0] == 'f_modPx(float p) =>'
    mm_bit = base[1757:1759]
    assert mm_bit[0] == 'f_mmBit(int mask, int bit) =>'
    return [
        '//@version=6',
        '// ============================================================================',
        '//  ICT-RE SWING PROBE v6.7.0 — the V4 swing hierarchy of the ICT Range Engine, on its own',
        '//  Holds f_swings() and the structure marks section of ICT Range Engine v6.7.0 (C-56), byte for byte,',
        '//  with the few declarations they need, and nothing else. Lay it over the reference indicator.',
        ATTRIBUTION,
        '// ============================================================================',
        'indicator("ICT-RE Swing Probe v6.7.0 — V4 swing hierarchy", "ICT-RE swings v6.7.0",',
        '     overlay = true, max_labels_count = 500)',
        '',
        '// ─── Declarations the two engine texts need, each as the engine has it (ink without its group)',
        ink,
    ] + STRUCT_INPUTS + cap + [tz] + mod_px + mm_bit + [''] + F_SWINGS + [''] + [
        '// The chart timeframe\'s swing hierarchy: the one global call, as in the engine.',
        GLOBAL_CALL,
        '',
    ] + MARKS + ['']


# ───────────────────────────── plan rendering ─────────────────────────────

def fence(lines):
    if not lines:
        return ['```', '(nothing: insertion)', '```']
    return ['```pine'] + lines + ['```']


def render_plan(base, E):
    md = []
    md += ['# Brief B — exact-edit plan for C-56 (v6.6.3 → v6.7.0)', '']
    md += ['Written before the build, from `ict-re/scratch/B_build.py`, which holds this list as data and applies it.',
           'Line numbers are baseline lines (1-based, CRLF). The baseline has 3,450 lines; the last one has no line',
           'break, which is why `wc -l` and PLAN §0 say 3,449. Every new line is written with CRLF, as the baseline is.',
           '']
    md += ['**Revision R-B1 (2026-12-01, after PLAN §2.1 to §2.3 were revised).** Equal neighbouring highs (lows) count as',
           'one candle. Three texts changed and nothing else: `f_swings()` in E08 (its comment, two more `var float`,',
           '`bH` and `bL`, their two updates, and the two short-term tests), the "Ties" row of the table in E05, and',
           'the tooltip of `showStructST` in E14, which no longer held. The probe takes the same texts.',
           '']
    md += ['## Recon', '',
           '- `modShoulder`, `ta.pivothigh`, `ta.pivotlow` occur at 1240, 1297–1298, 1392–1393, 1396–1397, 1467–1468,',
           '  1471, 1528, 1641, 1794–1795, 1798–1799. Each is inside a site of PLAN §2.5; there is no other.',
           '- Readers of the chart pivots: 1524–1528 only (Volume 9 on an hourly chart). `phId`, `plId`: no reader.',
           '- Readers of the H1 packet: 1524–1528, 1649–1658 (SMT) and 2194 (slots 0–1, which leave it).',
           '- `f_mmPacket` returns 19 elements, destructured at 1805 (direct), 1806, 1808, 1810 (requests) and passed',
           '  positionally to `MMBar.new` at 1812–1815. The two new elements go at the end of the five lists only.',
           '- `f_mmBit` is declared at 1758. The chart pivots (1392) and `f_hPacket` (1466) come before it, so those',
           '  two sites test bits 1 and 2 with the body of `f_mmBit` written out. The marks section (3293) calls it.',
           '- Day-engine region 250–1231: 301 global variables declared. In the baseline no line outside the region',
           '  assigns one of them. None of the new names is one of them.',
           '- Budgets on the baseline, counted: 43 `plot`, 4 `plotshape`, 1 `bgcolor`, 9 `alertcondition` = 57;',
           '  12 `request.security`; 128 inputs (252–1684).',
           '']
    md += ['## Where things go', '',
           '| What | Where |', '|---|---|',
           '| `f_swings()` and `f_tier()` | inserted after baseline 1293, before the comment of `f_modStructure` (E08) |',
           '| the three new inputs | inserted after baseline 1684 `profileBlocks`, before `profileChart` (E14) |',
           '| the marks section | inserted after baseline 3292, just before `// ─── Dashboard` (E18) |',
           '| the appended plot | after baseline 3450, the last line (E20) |',
           '| header edits | E01–E05; `indicator()` E06; dashboard title E19 |',
           '| the nine rows of §2.5 | E07, E09, E10, E11, E12, E13, E15a–E16d, E17 (slots 0–3 and 4–7) |',
           '']
    md += ['## The edits', '']
    for e in E:
        if e['before']:
            where = 'baseline %d' % e['first'] if e['first'] == e['last'] else 'baseline %d–%d' % (e['first'], e['last'])
        else:
            where = 'inserted after baseline %d' % e['last']
        md += ['### %s · %s (%s)' % (e['id'], e['site'], where), '']
        if e['note']:
            md += [e['note'], '']
        md += ['Before:', ''] + fence(e['before']) + ['', 'After:', ''] + fence(e['after']) + ['']
    md += ['## The probe (`ict-re/swings/ICT_RE_Swing_Probe.pine`)', '',
           'Built by the same script from the same strings, so `f_swings()` and the marks section cannot differ from',
           'the engine\'s. Its whole text:', ''] + fence(probe_lines(base)) + ['']
    md += ['## Judgments made where PLAN is silent (each also in the report)', '',
           '1. **Names.** State inside `f_swings()` uses the names of §2.3 with H or L added (`sAH`, `sBH`, `sBHt`, …; `bH`, `bL`).',
           '   The global tuple is `swStH … swEv`. The appended packet elements are `mm?TierH`, `mm?TierL`. The pools',
           '   are `structST`, `structIT`, `structLT`; the group variable is `structGroup`. None exists in the baseline.',
           '2. **Bit tests before `f_mmBit` exists** (E10, E11): `ev % 2 == 1` and `math.floor(ev / 2) % 2 == 1`,',
           '   the body of `f_mmBit` (baseline 1759) for bits 1 and 2. Moving `f_mmBit` up would be a larger change.',
           '3. **Wording I had to supply.** PLAN gives `tooltip = …` for `structTier`, asks for a tooltip "ending in its',
           '   grade" on the three inputs without giving titles or text, asks for a `v6.7.0: …` line and a graded',
           '   table. All of it is composed from the sentences of §2.1, §2.4 and §2.6. No rule, number or grade is new.',
           '   Tier names in tooltips: "Short-term", "Intermediate-term", "Long-term" (§2.1).',
           '4. **One helper for the six label calls** (`f_structMark`), in the idiom of `f_mmEnd` and `f_tag`.',
           '5. **E01.** The banner on line 3 is edited because it would state a false version (§2.7, last sentence).',
           '6. **Left alone, and asked about in the report:** the tooltip of `profileBlocks` (1684) and the C-45',
           '   comment (2657–2658) say that the gate off "keeps v6.5.0 behaviour". After C-56 that is true of the',
           '   gate and no longer of the module. Existing inputs keep their text, so neither was touched.',
           '7. **The probe\'s `ink`** is the engine\'s line without `group = gE`, so that `gE` is not needed.',
           '8. **File ending.** The baseline\'s last line has no line break. The new last line has none either.',
           '']
    return md


def main(argv):
    mode = argv[1] if len(argv) > 1 else ''
    base = baseline_lines()
    check_expectations(base)
    E = edits(base)
    if mode == 'plan':
        with open(PLAN_MD, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(render_plan(base, E)) + '\n')
        print('wrote', os.path.relpath(PLAN_MD, ROOT), '·', len(E), 'edits')
    elif mode == 'build':
        assert os.path.exists(PLAN_MD), 'write the plan first: B_build.py plan'
        new = apply(base, E)
        for path, lines in ((ENGINE, new), (PROBE, probe_lines(base))):
            data = EOL.join(lines).encode('utf-8')
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'wb') as f:
                f.write(data)
            print('wrote', os.path.relpath(path, ROOT), '·', len(lines), 'lines ·', len(data), 'bytes ·',
                  hashlib.sha256(data).hexdigest()[:16])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
