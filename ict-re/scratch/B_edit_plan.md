# Brief B — exact-edit plan for C-56 (v6.6.3 → v6.7.0)

Written before the build, from `ict-re/scratch/B_build.py`, which holds this list as data and applies it.
Line numbers are baseline lines (1-based, CRLF). The baseline has 3,450 lines; the last one has no line
break, which is why `wc -l` and PLAN §0 say 3,449. Every new line is written with CRLF, as the baseline is.

**Revision R-B1 (2026-12-01, after PLAN §2.1 to §2.3 were revised).** Equal neighbouring highs (lows) count as
one candle. Three texts changed and nothing else: `f_swings()` in E08 (its comment, two more `var float`,
`bH` and `bL`, their two updates, and the two short-term tests), the "Ties" row of the table in E05, and
the tooltip of `showStructST` in E14, which no longer held. The probe takes the same texts.

## Recon

- `modShoulder`, `ta.pivothigh`, `ta.pivotlow` occur at 1240, 1297–1298, 1392–1393, 1396–1397, 1467–1468,
  1471, 1528, 1641, 1794–1795, 1798–1799. Each is inside a site of PLAN §2.5; there is no other.
- Readers of the chart pivots: 1524–1528 only (Volume 9 on an hourly chart). `phId`, `plId`: no reader.
- Readers of the H1 packet: 1524–1528, 1649–1658 (SMT) and 2194 (slots 0–1, which leave it).
- `f_mmPacket` returns 19 elements, destructured at 1805 (direct), 1806, 1808, 1810 (requests) and passed
  positionally to `MMBar.new` at 1812–1815. The two new elements go at the end of the five lists only.
- `f_mmBit` is declared at 1758. The chart pivots (1392) and `f_hPacket` (1466) come before it, so those
  two sites test bits 1 and 2 with the body of `f_mmBit` written out. The marks section (3293) calls it.
- Day-engine region 250–1231: 301 global variables declared. In the baseline no line outside the region
  assigns one of them. None of the new names is one of them.
- Budgets on the baseline, counted: 43 `plot`, 4 `plotshape`, 1 `bgcolor`, 9 `alertcondition` = 57;
  12 `request.security`; 128 inputs (252–1684).

## Where things go

| What | Where |
|---|---|
| `f_swings()` and `f_tier()` | inserted after baseline 1293, before the comment of `f_modStructure` (E08) |
| the three new inputs | inserted after baseline 1684 `profileBlocks`, before `profileChart` (E14) |
| the marks section | inserted after baseline 3292, just before `// ─── Dashboard` (E18) |
| the appended plot | after baseline 3450, the last line (E20) |
| header edits | E01–E05; `indicator()` E06; dashboard title E19 |
| the nine rows of §2.5 | E07, E09, E10, E11, E12, E13, E15a–E16d, E17 (slots 0–3 and 4–7) |

## The edits

### E01 · header banner (baseline 3)

The banner would otherwise state a false version (§2.7, last sentence).

Before:

```pine
//  ICT RANGE ENGINE v6.6.3 Modules — Unit Sources · Figure Snapping · Deviation Ladder
```

After:

```pine
//  ICT RANGE ENGINE v6.7.0 Modules — Unit Sources · Figure Snapping · Deviation Ladder
```

### E02 · header attribution, beside the figure-snap attribution (inserted after baseline 7)

The line of §2.7, on one line so that it can be searched whole.

Before:

```
(nothing: insertion)
```

After:

```pine
//  Swing hierarchy (short, intermediate, long term) adapted from "Simple ICT Market Structure" by toodegrees (Mozilla Public License 2.0 — https://mozilla.org/MPL/2.0/).
```

### E03 · header, one line above the v6.6.3 line (inserted after baseline 8)

Wording composed from §2.4; no new claim.

Before:

```
(nothing: insertion)
```

After:

```pine
//  v6.7.0: one swing hierarchy for every module (C-56). Short-term swings are three candles; intermediate and long term are built from them; levels and trend take the tier of one input. Day engine unchanged.
```

### E04 · header, V6/V7 profile table, the "Swing shoulder" row (baseline 109)

Corrected to the new fact: the profile swing is the three-candle short-term swing, grade A.

Before:

```pine
//   Swing shoulder           2 bars, shared with the other modules C
```

After:

```pine
//   Swing                    three candles (short term), shared   A  (V4, C-56)
```

### E05 · header, new graded table after the V5 register table (inserted after baseline 123)

The five grade lines of §2.1, in the style of the two tables above it.

Before:

```
(nothing: insertion)
```

After:

```pine
//  ----------------------------------------------------------------------------
//  V4 SWING HIERARCHY (v6.7.0, C-56) — grade A is sourced, grade B is an outside reference whose corpus citation is owed, grade C is the module's own choice
//   Short-term swing         three candles: strictly above (below) the bar before and the bar after                          A  (V4)
//   Intermediate-term swing  a short-term swing between two lower (higher) short-term swings                                 B  (reference: toodegrees; corpus citation owed)
//   Long-term swing          an intermediate-term swing between two lower (higher) ones                                      B  (reference: toodegrees; corpus citation owed)
//   Ties                     equal neighbours count as one candle; a run of equal highs (lows) is one swing, on its last bar C
//   Default tier             Intermediate, for levels and trend                                                              C
```

### E06 · indicator() (baseline 246–248)

Title, short title, and the label budget of §2.6.

Before:

```pine
indicator("ICT Range Engine v6.6.3 — Institutional Order Flow Modules", "ICT v6.6.3",
     overlay = true, max_lines_count = 500, max_boxes_count = 250,
     max_labels_count = 250)
```

After:

```pine
indicator("ICT Range Engine v6.7.0 — Institutional Order Flow Modules", "ICT v6.7.0",
     overlay = true, max_lines_count = 500, max_boxes_count = 250,
     max_labels_count = 500)
```

### E07 · §2.5 · 1240 input modShoulder (baseline 1240)

Replaced in place by exactly one input (J-5), wrapped as line 1243–1244 is.

Before:

```pine
modShoulder = input.int(2, "Confirmed swing shoulder", minval = 1, maxval = 8, group = modGroup)
```

After:

```pine
structTier = input.string("Intermediate", "Structure tier for levels and trend", options = ["Short", "Intermediate", "Long"], group = modGroup,
     tooltip = "Which swings supply the old high and old low of H1, H4, D and W (the profile level set, the register's at-a-level bit, governing support and resistance of V2, V8 and V9) and the close-beyond trend of the symbol and of the Dollar Index. Short: three-candle swings. Intermediate: a short-term swing between two lower (higher) ones. Long: an intermediate-term swing between two lower (higher) ones. Proof swings, sweep references and the V9 hourly swing always use short-term swings. Grade C.")
```

### E08 · §2.3 · f_swings() and f_tier(), defined after f_meets (1291–1292) and before f_modStructure (inserted after baseline 1293)

structTier (1240) is declared above; f_modStructure (1296) is the first reader.

Before:

```
(nothing: insertion)
```

After:

```pine
// C-56 (v6.7.0). One swing hierarchy for every module. Short term: a bar whose high is strictly above the
// high of the bar after it and strictly above the nearest earlier high that differs from it. Equal
// neighbouring highs therefore count as one candle: a run of equal highs is one swing, marked on its last
// bar, when the bar before the run and the bar after the run are both lower. With no equal neighbours
// this is the three-candle swing. Known at the close of the bar after it. Intermediate term: a short-term
// high whose two neighbours in the sequence of short-term highs are both strictly lower; known when the
// short-term high after it becomes known. Long term: the same test in the sequence of intermediate-term
// highs. Lows mirror highs. Highs and lows are separate sequences: nothing forces them to alternate.
// No minimum size, no dedupe, no other filter. bH and bL hold the nearest earlier high and low that
// differ from those of the bar before this one.
// Rule adapted from "Simple ICT Market Structure" by toodegrees (MPL 2.0). State is prices and times.
// Returns the latest short, intermediate and long-term high, then low, each with its bar's open time,
// then the events of this bar: 1 ST high, 2 ST low, 4 IT high, 8 IT low, 16 LT high, 32 LT low.
// Nothing is offset here. Each caller applies its own offset, so a swing is used only once it is known.
f_swings() =>
    float h1 = high[1]
    float h2 = high[2]
    float l1 = low[1]
    float l2 = low[2]
    int t1 = time[1]
    var float sAH = na
    var float sBH = na
    var int sBHt = na
    var float iAH = na
    var float iBH = na
    var int iBHt = na
    var float lBH = na
    var int lBHt = na
    var float bH = na
    var float sAL = na
    var float sBL = na
    var int sBLt = na
    var float iAL = na
    var float iBL = na
    var int iBLt = na
    var float lBL = na
    var int lBLt = na
    var float bL = na
    int ev = 0
    if not na(h2) and h1 != h2
        bH := h2
    if h1 > high and not na(bH) and h1 > bH
        if not na(sAH) and sBH > sAH and sBH > h1
            if not na(iAH) and iBH > iAH and iBH > sBH
                lBH := iBH
                lBHt := iBHt
                ev += 16
            iAH := iBH
            iBH := sBH
            iBHt := sBHt
            ev += 4
        sAH := sBH
        sBH := h1
        sBHt := t1
        ev += 1
    if not na(l2) and l1 != l2
        bL := l2
    if l1 < low and not na(bL) and l1 < bL
        if not na(sAL) and sBL < sAL and sBL < l1
            if not na(iAL) and iBL < iAL and iBL < sBL
                lBL := iBL
                lBLt := iBLt
                ev += 32
            iAL := iBL
            iBL := sBL
            iBLt := sBLt
            ev += 8
        sAL := sBL
        sBL := l1
        sBLt := t1
        ev += 2
    [sBH, sBHt, iBH, iBHt, lBH, lBHt, sBL, sBLt, iBL, iBLt, lBL, lBLt, ev]

// The tier a level and structure reader takes. Swing readers take the short term, always.
f_tier(float st, float it, float lt) =>
    structTier == "Short" ? st : structTier == "Long" ? lt : it

```

### E09 · §2.5 · 1296 f_modStructure() (baseline 1297–1300)

Lines 1301–1306 (trend rule, three outputs) are untouched.

Before:

```pine
    float ph = ta.pivothigh(high, modShoulder, modShoulder)
    float pl = ta.pivotlow(low, modShoulder, modShoulder)
    float rh = ta.valuewhen(not na(ph), ph, 0)
    float rl = ta.valuewhen(not na(pl), pl, 0)
```

After:

```pine
    [stH, stHAt, itH, itHAt, ltH, ltHAt, stL, stLAt, itL, itLAt, ltL, ltLAt, ev] = f_swings()
    float rh = f_tier(stH, itH, ltH)
    float rl = f_tier(stL, itL, ltL)
```

### E10 · §2.5 · 1392–1397 chart pivots (baseline 1392–1397)

phId and plId had no reader: deleted. f_mmBit is declared at 1758, so its body is written out here.

Before:

```pine
float phMod = ta.pivothigh(high, modShoulder, modShoulder)
float plMod = ta.pivotlow(low, modShoulder, modShoulder)
float prevPh = ta.valuewhen(not na(phMod), phMod, 0)[1]
float prevPl = ta.valuewhen(not na(plMod), plMod, 0)[1]
int phId = ta.valuewhen(not na(phMod), bar_index - modShoulder, 0)[1]
int plId = ta.valuewhen(not na(plMod), bar_index - modShoulder, 0)[1]
```

After:

```pine
// v6.7.0, C-56: the chart timeframe's swing hierarchy. Volume 9 reads its short-term swings on an hourly
// chart; the structure marks and the last Data Window plot read the whole tuple.
[swStH, swStHAt, swItH, swItHAt, swLtH, swLtHAt, swStL, swStLAt, swItL, swItLAt, swLtL, swLtLAt, swEv] = f_swings()
// The short-term swing that became known on this bar, else na: bits 1 and 2 of the event mask, tested
// as f_mmBit tests them (it is declared further down). Then the latest one known before this bar.
float phMod = swEv % 2 == 1 ? swStH : na
float plMod = math.floor(swEv / 2) % 2 == 1 ? swStL : na
float prevPh = swStH[1]
float prevPl = swStL[1]
```

### E11 · §2.5 · 1466 f_hPacket() (baseline 1467–1471)

Ten outputs, same order, same meanings. The swing bar is one bar before the bar it became known on.

Before:

```pine
    float ph = ta.pivothigh(high, modShoulder, modShoulder)
    float pl = ta.pivotlow(low, modShoulder, modShoulder)
    float priorHigh = ta.valuewhen(not na(ph), ph, 0)[1]
    float priorLow = ta.valuewhen(not na(pl), pl, 0)[1]
    [time[1], open[1], high[1], low[1], close[1], priorHigh[1], priorLow[1], ph[1], pl[1], time[modShoulder + 1]]
```

After:

```pine
    [stH, stHAt, itH, itHAt, ltH, ltHAt, stL, stLAt, itL, itLAt, ltL, ltLAt, ev] = f_swings()
    float ph = ev % 2 == 1 ? stH : na
    float pl = math.floor(ev / 2) % 2 == 1 ? stL : na
    float priorHigh = stH[1]
    float priorLow = stL[1]
    [time[1], open[1], high[1], low[1], close[1], priorHigh[1], priorLow[1], ph[1], pl[1], time[2]]
```

### E12 · §2.5 · 1528 pivotAt (baseline 1528)

Before:

```pine
        int pivotAt = nativeH ? time[modShoulder] : hPivotAt
```

After:

```pine
        int pivotAt = nativeH ? time[1] : hPivotAt
```

### E13 · §2.5 · 1641 SMT request (baseline 1641)

Line 1640 (the destructuring) is untouched.

Before:

```pine
     [time[1], time[modShoulder + 1], low[modShoulder + 1], high[modShoulder + 1]], lookahead = barmerge.lookahead_on, ignore_invalid_symbol = true)
```

After:

```pine
     [time[1], time[2], low[2], high[2]], lookahead = barmerge.lookahead_on, ignore_invalid_symbol = true)
```

### E14 · §2.6 · three inputs appended after profileBlocks (1684) (inserted after baseline 1684)

After the last existing input in file order (J-5). Inputs 129 to 131.

Before:

```
(nothing: insertion)
```

After:

```pine
structGroup = "⑧f V4 · Market structure marks"
showStructST = input.bool(false, "Short-term swings", group = structGroup, tooltip = "A · at every short-term swing of the chart timeframe: a bar whose high (low) is strictly above (below) the bar after it and the nearest earlier high (low) that differs from it. Three candles; equal neighbours count as one candle (grade C). Grade A.")
showStructIT = input.bool(true, "Intermediate-term swings", group = structGroup, tooltip = "A △ or ▽ at every intermediate-term swing of the chart timeframe: a short-term swing between two lower (higher) short-term swings. Reference: toodegrees; corpus citation owed. Grade B.")
showStructLT = input.bool(true, "Long-term swings", group = structGroup, tooltip = "A ▲ or ▼ at every long-term swing of the chart timeframe: an intermediate-term swing between two lower (higher) ones. Reference: toodegrees; corpus citation owed. Grade B.")
```

### E15a · §2.5 · 1793 f_mmPacket(lag), the swing lines (baseline 1794–1799)

The four names the tuple already returns keep their names and meanings, now fed from ST.

Before:

```pine
    float ph = ta.pivothigh(high, modShoulder, modShoulder)
    float pl = ta.pivotlow(low, modShoulder, modShoulder)
    float lastHigh = ta.valuewhen(not na(ph), ph, 0)
    float lastLow = ta.valuewhen(not na(pl), pl, 0)
    int lastHighAt = ta.valuewhen(not na(ph), time[modShoulder], 0)
    int lastLowAt = ta.valuewhen(not na(pl), time[modShoulder], 0)
```

After:

```pine
    [stH, stHAt, itH, itHAt, ltH, ltHAt, stL, stLAt, itL, itLAt, ltL, ltLAt, ev] = f_swings()
    float lastHigh = stH
    float lastLow = stL
    int lastHighAt = stHAt
    int lastLowAt = stLAt
    float tierHigh = f_tier(stH, itH, ltH)
    float tierLow = f_tier(stL, itL, ltL)
```

### E15b · §2.5 · 1793 f_mmPacket(lag), the returned tuple (baseline 1803)

Elements 20 and 21 appended: the chosen tier's high and low, [lag].

Before:

```pine
    [time[lag], time_close[lag], time[lag + 1], open[lag], high[lag], low[lag], close[lag], top[lag], bottom[lag], start[lag], lastHigh[lag], lastHighAt[lag], lastLow[lag], lastLowAt[lag], lastHigh[lag + 1], lastLow[lag + 1], high[lag + 1], low[lag + 1], gap[lag]]
```

After:

```pine
    [time[lag], time_close[lag], time[lag + 1], open[lag], high[lag], low[lag], close[lag], top[lag], bottom[lag], start[lag], lastHigh[lag], lastHighAt[lag], lastLow[lag], lastLowAt[lag], lastHigh[lag + 1], lastLow[lag + 1], high[lag + 1], low[lag + 1], gap[lag], tierHigh[lag], tierLow[lag]]
```

### E16a · §2.5 · f_mmPacket destructuring, line 1805 (baseline 1805)

Two names appended to the list. MMBar.new (1812–1815) and the MMBar type are untouched.

Before:

```pine
[mmNT, mmNEnd, mmNPrev, mmNO, mmNH, mmNL, mmNC, mmNTop, mmNBottom, mmNStart, mmNPH, mmNPHAt, mmNPL, mmNPLAt, mmNPH0, mmNPL0, mmNPrevH, mmNPrevL, mmNGap] = f_mmPacket(0)
```

After:

```pine
[mmNT, mmNEnd, mmNPrev, mmNO, mmNH, mmNL, mmNC, mmNTop, mmNBottom, mmNStart, mmNPH, mmNPHAt, mmNPL, mmNPLAt, mmNPH0, mmNPL0, mmNPrevH, mmNPrevL, mmNGap, mmNTierH, mmNTierL] = f_mmPacket(0)
```

### E16b · §2.5 · f_mmPacket destructuring, line 1806 (baseline 1806)

Two names appended to the list. MMBar.new (1812–1815) and the MMBar type are untouched.

Before:

```pine
[mmHT, mmHEnd, mmHPrev, mmHO, mmHH, mmHL, mmHC, mmHTop, mmHBottom, mmHStart, mmHPH, mmHPHAt, mmHPL, mmHPLAt, mmHPH0, mmHPL0, mmHPrevH, mmHPrevL, mmHGap] = request.security(syminfo.tickerid, "60",
```

After:

```pine
[mmHT, mmHEnd, mmHPrev, mmHO, mmHH, mmHL, mmHC, mmHTop, mmHBottom, mmHStart, mmHPH, mmHPHAt, mmHPL, mmHPLAt, mmHPH0, mmHPL0, mmHPrevH, mmHPrevL, mmHGap, mmHTierH, mmHTierL] = request.security(syminfo.tickerid, "60",
```

### E16c · §2.5 · f_mmPacket destructuring, line 1808 (baseline 1808)

Two names appended to the list. MMBar.new (1812–1815) and the MMBar type are untouched.

Before:

```pine
[mm4T, mm4End, mm4Prev, mm4O, mm4H, mm4L, mm4C, mm4Top, mm4Bottom, mm4Start, mm4PH, mm4PHAt, mm4PL, mm4PLAt, mm4PH0, mm4PL0, mm4PrevH, mm4PrevL, mm4Gap] = request.security(syminfo.tickerid, "240",
```

After:

```pine
[mm4T, mm4End, mm4Prev, mm4O, mm4H, mm4L, mm4C, mm4Top, mm4Bottom, mm4Start, mm4PH, mm4PHAt, mm4PL, mm4PLAt, mm4PH0, mm4PL0, mm4PrevH, mm4PrevL, mm4Gap, mm4TierH, mm4TierL] = request.security(syminfo.tickerid, "240",
```

### E16d · §2.5 · f_mmPacket destructuring, line 1810 (baseline 1810)

Two names appended to the list. MMBar.new (1812–1815) and the MMBar type are untouched.

Before:

```pine
[mmDT, mmDEnd, mmDPrev, mmDO, mmDH, mmDL, mmDC, mmDTop, mmDBottom, mmDStart, mmDPH, mmDPHAt, mmDPL, mmDPLAt, mmDPH0, mmDPL0, mmDPrevH, mmDPrevL, mmDGap] = request.security(syminfo.tickerid, "D",
```

After:

```pine
[mmDT, mmDEnd, mmDPrev, mmDO, mmDH, mmDL, mmDC, mmDTop, mmDBottom, mmDStart, mmDPH, mmDPHAt, mmDPL, mmDPLAt, mmDPH0, mmDPL0, mmDPrevH, mmDPrevL, mmDGap, mmDTierH, mmDTierL] = request.security(syminfo.tickerid, "D",
```

### E17 · §2.5 · 2194 mmLevels (baseline 2194)

Slots 0–3 from the H1 and H4 packets. Slots 4–7 keep their names; f_modStructure now feeds them the tier.

Before:

```pine
array<float> mmLevels = array.from(nz(hPH, hRes), nz(hPL, hSup), mm4PH, mm4PL, vDHi, vDLo, vWHi, vWLo)
```

After:

```pine
array<float> mmLevels = array.from(mmHTierH, mmHTierL, mm4TierH, mm4TierL, vDHi, vDLo, vWHi, vWLo)
```

### E18 · §2.6 · marks section, just before "// ─── Dashboard" (3293) (inserted after baseline 3292)

Before:

```
(nothing: insertion)
```

After:

```pine
// ─── V4 structure marks. Display only, chart timeframe only (v6.7.0, C-56).
// One label per event of the chart timeframe's swing hierarchy, made on confirmed bars only, at the
// swing's own bar and price: "·" short term, "△" / "▽" intermediate term, "▲" / "▼" long term. Every
// mark is in ink: structure is neutral, the accents stay reserved for bias. The section reads the
// tuple of the global f_swings() call and nothing else from research. Nothing below changes a swing.
var array<label> structST = array.new<label>()
var array<label> structIT = array.new<label>()
var array<label> structLT = array.new<label>()
// Tooltip: the tier and side with the price, the swing's bar, and the close of the bar it became known on.
f_structMark(array<label> pool, int keep, string tier, bool isHigh, float price, int at, string glyph, int fade) =>
    string tip = tier + (isHigh ? " high " : " low ") + f_modPx(price) + "\n" +
         "bar " + str.format_time(at, "yyyy-MM-dd HH:mm", tzNY) + " NY\n" +
         "known " + str.format_time(time_close, "yyyy-MM-dd HH:mm", tzNY) + " NY"
    pool.push(label.new(at, price, glyph, xloc = xloc.bar_time, yloc = yloc.price, style = isHigh ? label.style_label_down : label.style_label_up,
         color = color.new(ink, 100), textcolor = color.new(ink, fade), size = size.tiny, tooltip = tip))
    pool.cap(keep)
if barstate.isconfirmed
    if showStructST
        if f_mmBit(swEv, 1)
            f_structMark(structST, 200, "Short-term", true, swStH, swStHAt, "·", 50)
        if f_mmBit(swEv, 2)
            f_structMark(structST, 200, "Short-term", false, swStL, swStLAt, "·", 50)
    if showStructIT
        if f_mmBit(swEv, 4)
            f_structMark(structIT, 80, "Intermediate-term", true, swItH, swItHAt, "△", 20)
        if f_mmBit(swEv, 8)
            f_structMark(structIT, 80, "Intermediate-term", false, swItL, swItLAt, "▽", 20)
    if showStructLT
        if f_mmBit(swEv, 16)
            f_structMark(structLT, 40, "Long-term", true, swLtH, swLtHAt, "▲", 0)
        if f_mmBit(swEv, 32)
            f_structMark(structLT, 40, "Long-term", false, swLtL, swLtLAt, "▼", 0)

```

### E19 · §2.7 · dashboard title string (baseline 3335)

Before:

```pine
    tb.cell(0, 0, "ICT RANGE ENGINE v6.6.3", text_color = color.new(accent, 0), text_size = size.small, text_halign = text.align_left)
```

After:

```pine
    tb.cell(0, 0, "ICT RANGE ENGINE v6.7.0", text_color = color.new(accent, 0), text_size = size.small, text_halign = text.align_left)
```

### E20 · §2.7 · one plot appended after the last existing plot (3450, the last line) (inserted after baseline 3450)

The baseline ends without a line break; so does the new file.

Before:

```
(nothing: insertion)
```

After:

```pine
plot(swEv, "V4 swing events (chart)", display = vDisp, precision = 0)
```

## The probe (`ict-re/swings/ICT_RE_Swing_Probe.pine`)

Built by the same script from the same strings, so `f_swings()` and the marks section cannot differ from
the engine's. Its whole text:

```pine
//@version=6
// ============================================================================
//  ICT-RE SWING PROBE v6.7.0 — the V4 swing hierarchy of the ICT Range Engine, on its own
//  Holds f_swings() and the structure marks section of ICT Range Engine v6.7.0 (C-56), byte for byte,
//  with the few declarations they need, and nothing else. Lay it over the reference indicator.
//  Swing hierarchy (short, intermediate, long term) adapted from "Simple ICT Market Structure" by toodegrees (Mozilla Public License 2.0 — https://mozilla.org/MPL/2.0/).
// ============================================================================
indicator("ICT-RE Swing Probe v6.7.0 — V4 swing hierarchy", "ICT-RE swings v6.7.0",
     overlay = true, max_labels_count = 500)

// ─── Declarations the two engine texts need, each as the engine has it (ink without its group)
ink = input.color(color.new(#8a8f98, 0), "Ink (structure)")
structGroup = "⑧f V4 · Market structure marks"
showStructST = input.bool(false, "Short-term swings", group = structGroup, tooltip = "A · at every short-term swing of the chart timeframe: a bar whose high (low) is strictly above (below) the bar after it and the nearest earlier high (low) that differs from it. Three candles; equal neighbours count as one candle (grade C). Grade A.")
showStructIT = input.bool(true, "Intermediate-term swings", group = structGroup, tooltip = "A △ or ▽ at every intermediate-term swing of the chart timeframe: a short-term swing between two lower (higher) short-term swings. Reference: toodegrees; corpus citation owed. Grade B.")
showStructLT = input.bool(true, "Long-term swings", group = structGroup, tooltip = "A ▲ or ▼ at every long-term swing of the chart timeframe: an intermediate-term swing between two lower (higher) ones. Reference: toodegrees; corpus citation owed. Grade B.")
method cap(array<label> a, int n) =>
    while a.size() > n
        label.delete(a.shift())
tzNY = "America/New_York"
f_modPx(float p) =>
    na(p) ? "—" : str.tostring(p, format.mintick)
f_mmBit(int mask, int bit) =>
    math.floor(mask / bit) % 2 == 1

// C-56 (v6.7.0). One swing hierarchy for every module. Short term: a bar whose high is strictly above the
// high of the bar after it and strictly above the nearest earlier high that differs from it. Equal
// neighbouring highs therefore count as one candle: a run of equal highs is one swing, marked on its last
// bar, when the bar before the run and the bar after the run are both lower. With no equal neighbours
// this is the three-candle swing. Known at the close of the bar after it. Intermediate term: a short-term
// high whose two neighbours in the sequence of short-term highs are both strictly lower; known when the
// short-term high after it becomes known. Long term: the same test in the sequence of intermediate-term
// highs. Lows mirror highs. Highs and lows are separate sequences: nothing forces them to alternate.
// No minimum size, no dedupe, no other filter. bH and bL hold the nearest earlier high and low that
// differ from those of the bar before this one.
// Rule adapted from "Simple ICT Market Structure" by toodegrees (MPL 2.0). State is prices and times.
// Returns the latest short, intermediate and long-term high, then low, each with its bar's open time,
// then the events of this bar: 1 ST high, 2 ST low, 4 IT high, 8 IT low, 16 LT high, 32 LT low.
// Nothing is offset here. Each caller applies its own offset, so a swing is used only once it is known.
f_swings() =>
    float h1 = high[1]
    float h2 = high[2]
    float l1 = low[1]
    float l2 = low[2]
    int t1 = time[1]
    var float sAH = na
    var float sBH = na
    var int sBHt = na
    var float iAH = na
    var float iBH = na
    var int iBHt = na
    var float lBH = na
    var int lBHt = na
    var float bH = na
    var float sAL = na
    var float sBL = na
    var int sBLt = na
    var float iAL = na
    var float iBL = na
    var int iBLt = na
    var float lBL = na
    var int lBLt = na
    var float bL = na
    int ev = 0
    if not na(h2) and h1 != h2
        bH := h2
    if h1 > high and not na(bH) and h1 > bH
        if not na(sAH) and sBH > sAH and sBH > h1
            if not na(iAH) and iBH > iAH and iBH > sBH
                lBH := iBH
                lBHt := iBHt
                ev += 16
            iAH := iBH
            iBH := sBH
            iBHt := sBHt
            ev += 4
        sAH := sBH
        sBH := h1
        sBHt := t1
        ev += 1
    if not na(l2) and l1 != l2
        bL := l2
    if l1 < low and not na(bL) and l1 < bL
        if not na(sAL) and sBL < sAL and sBL < l1
            if not na(iAL) and iBL < iAL and iBL < sBL
                lBL := iBL
                lBLt := iBLt
                ev += 32
            iAL := iBL
            iBL := sBL
            iBLt := sBLt
            ev += 8
        sAL := sBL
        sBL := l1
        sBLt := t1
        ev += 2
    [sBH, sBHt, iBH, iBHt, lBH, lBHt, sBL, sBLt, iBL, iBLt, lBL, lBLt, ev]

// The chart timeframe's swing hierarchy: the one global call, as in the engine.
[swStH, swStHAt, swItH, swItHAt, swLtH, swLtHAt, swStL, swStLAt, swItL, swItLAt, swLtL, swLtLAt, swEv] = f_swings()

// ─── V4 structure marks. Display only, chart timeframe only (v6.7.0, C-56).
// One label per event of the chart timeframe's swing hierarchy, made on confirmed bars only, at the
// swing's own bar and price: "·" short term, "△" / "▽" intermediate term, "▲" / "▼" long term. Every
// mark is in ink: structure is neutral, the accents stay reserved for bias. The section reads the
// tuple of the global f_swings() call and nothing else from research. Nothing below changes a swing.
var array<label> structST = array.new<label>()
var array<label> structIT = array.new<label>()
var array<label> structLT = array.new<label>()
// Tooltip: the tier and side with the price, the swing's bar, and the close of the bar it became known on.
f_structMark(array<label> pool, int keep, string tier, bool isHigh, float price, int at, string glyph, int fade) =>
    string tip = tier + (isHigh ? " high " : " low ") + f_modPx(price) + "\n" +
         "bar " + str.format_time(at, "yyyy-MM-dd HH:mm", tzNY) + " NY\n" +
         "known " + str.format_time(time_close, "yyyy-MM-dd HH:mm", tzNY) + " NY"
    pool.push(label.new(at, price, glyph, xloc = xloc.bar_time, yloc = yloc.price, style = isHigh ? label.style_label_down : label.style_label_up,
         color = color.new(ink, 100), textcolor = color.new(ink, fade), size = size.tiny, tooltip = tip))
    pool.cap(keep)
if barstate.isconfirmed
    if showStructST
        if f_mmBit(swEv, 1)
            f_structMark(structST, 200, "Short-term", true, swStH, swStHAt, "·", 50)
        if f_mmBit(swEv, 2)
            f_structMark(structST, 200, "Short-term", false, swStL, swStLAt, "·", 50)
    if showStructIT
        if f_mmBit(swEv, 4)
            f_structMark(structIT, 80, "Intermediate-term", true, swItH, swItHAt, "△", 20)
        if f_mmBit(swEv, 8)
            f_structMark(structIT, 80, "Intermediate-term", false, swItL, swItLAt, "▽", 20)
    if showStructLT
        if f_mmBit(swEv, 16)
            f_structMark(structLT, 40, "Long-term", true, swLtH, swLtHAt, "▲", 0)
        if f_mmBit(swEv, 32)
            f_structMark(structLT, 40, "Long-term", false, swLtL, swLtLAt, "▼", 0)

```

## Judgments made where PLAN is silent (each also in the report)

1. **Names.** State inside `f_swings()` uses the names of §2.3 with H or L added (`sAH`, `sBH`, `sBHt`, …; `bH`, `bL`).
   The global tuple is `swStH … swEv`. The appended packet elements are `mm?TierH`, `mm?TierL`. The pools
   are `structST`, `structIT`, `structLT`; the group variable is `structGroup`. None exists in the baseline.
2. **Bit tests before `f_mmBit` exists** (E10, E11): `ev % 2 == 1` and `math.floor(ev / 2) % 2 == 1`,
   the body of `f_mmBit` (baseline 1759) for bits 1 and 2. Moving `f_mmBit` up would be a larger change.
3. **Wording I had to supply.** PLAN gives `tooltip = …` for `structTier`, asks for a tooltip "ending in its
   grade" on the three inputs without giving titles or text, asks for a `v6.7.0: …` line and a graded
   table. All of it is composed from the sentences of §2.1, §2.4 and §2.6. No rule, number or grade is new.
   Tier names in tooltips: "Short-term", "Intermediate-term", "Long-term" (§2.1).
4. **One helper for the six label calls** (`f_structMark`), in the idiom of `f_mmEnd` and `f_tag`.
5. **E01.** The banner on line 3 is edited because it would state a false version (§2.7, last sentence).
6. **Left alone, and asked about in the report:** the tooltip of `profileBlocks` (1684) and the C-45
   comment (2657–2658) say that the gate off "keeps v6.5.0 behaviour". After C-56 that is true of the
   gate and no longer of the module. Existing inputs keep their text, so neither was touched.
7. **The probe's `ink`** is the engine's line without `group = gE`, so that `gE` is not needed.
8. **File ending.** The baseline's last line has no line break. The new last line has none either.

