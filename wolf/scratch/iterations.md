# P1 · render iterations (twin shots judged against the P1.5 pass bar)

Pass bar: the amber band reads as the one important object; P4/P5 quieter; decoys
visible only if you look; candles never obscured; no label overlaps another.
Colours, transparencies, styles and widths are the P1.4 table and were not touched in
any pass. What moved between passes is layout only (label anchoring, text size,
dash rendering, window choice, chrome).

The twin prints a layout audit for each chart (label bounding boxes tested pairwise,
gap from last candle to the label column, band height in px). Numbers below are from it.

## 01_overview.png  (Limma, last 900 bars, as of the last bar)

**Pass 1** — first render.
- Wrong: four label collisions (A4/TT, TT/d5, A4/P5, d5/P4). The band is 4.2 px tall
  at this zoom (frame is 5% of price, view is 17%), so three tiny labels on levels
  2 px apart cannot sit on their own lines.
- Wrong: `Limma low` was drawn under its pivot and later candles ran through it.
- Wrong: lines rendered 1.25 px (spec is width 1); dotted rails read as a faint smear.

**Pass 2**
- Labels: A4 and P5 ride one text line above their level, d5 and P4 one below, TT on
  its line. The five now read as one stacked legend at the end of the band. Audit:
  0 overlaps, 13 labels.
- Anchor labels moved to the left of their pivot (text ends at the pivot, half a line
  outward). That side is already history when the frame seals, so no later candle can
  cross it. Both anchors clear.
- Lines to exactly 1 px. Tiny text 7.6 pt → 6.9 pt (closer to Pine `size.tiny`).

**Pass 3**
- Dotted pattern 1.1/2.6 → 1.5/2.0 px and dashed 5/4 → 4/4 px: rails and TT now read as
  dotted lines rather than noise; decoys stay a quiet dashed pair.
- Time ticks kept 3% off the left edge (no clipped tick label).
- Checked at 2.5× zoom on the label column: every label legible, amber stack distinct
  from the steel P4/P5 text. Audit: 0 overlaps, 25.5 px between last candle and labels.

Left as is, and why: at this zoom the band is a 4 px amber strip, so "the one important
object" rests on colour, not area. That is the tape (price ends 0.84 octave below the
frozen frame, past 8vb), not something layout can change. P4/P5 at transp 40 are single
lines but nearly as bright as the band edges at transp 35; quieter would need a
different transparency, which is a PLAN decision.

## 02_band_closeup.png  (frame 10, as-of snapshot, 148 candles + 12 label bars, ±6κ)

**Pass 1** — first render.
- Wrong: as-of bar was the median of the tied windows (2112), which cut the last
  candles that are still inside the view.
- Wrong: A4 / d5 half-line offsets were fine here but inconsistent with what 01 needs.
- Wrong: leftmost time tick clipped (`12:00` read `2:00`).

**Pass 2**
- As-of bar now maximises closes in band, then closes inside the ±6κ view, earliest
  wins → bar 2116. All 8 in-band closes and the exit below P4 are in frame.
- Same label rule as 01 (one rule for every zoom). Audit: 0 overlaps, band 71.5 px.
- Lines to 1 px; candles (9 px per bar) stay fully readable through the 14% fill.

**Pass 3**
- Denser dotted pattern: the TT midline is now visible across the whole band without
  competing with the edges.
- Time ticks kept off the left edge.
- Checked at 2.5× zoom: edges crisp, midline legible, A4 / TT / d5 / P5 / P4 legible.

Left as is, and why: the left two thirds of the window are empty. The frame was
active from bar 1960 but price only came back into the ±6κ view around bar 2085
(29 closes in view over the frame's whole life). The window width and vertical span
are the brief's; the emptiness is the tape. The band is 72 ticks (18 points) against a
median bar range of 70.75 points on this tape, so candles cross it in one or two bars.

## 03_table.png

One pass plus one fix: `u` used an ASCII minus while `χ` used a typographic one; both
now go through the same signed formatter (Pine `f_signed`, twin `fmt_signed`).

---

# P1-F1 · fix pass (live-leg frame, local decoy, no folds, quieter P4/P5, label styles)

Everything above this line describes the first build and is history. Colours and
transparencies are again the brief's (P1.4 as amended: P4/P5 now transp 60); only
layout moved between passes. Layout audit numbers are from the twin's own printout.

## 01_overview.png  (Limma, last 900 bars, as of the last bar, decoy off = default)

**F1 pass 1** — first render with frame versions.
- Right: past versions leave a staircase of band boxes that follows each leg (46 in
  view); the frame now spans the whole current leg (H 17686 at the leg's origin, L 15924
  at its running low; 479 px of the chart's height). 9 labels, 0 overlaps with the new label
  styles, band 9.4 px.
- Wrong: the chart legend shared the plotting area and a tall candle ran through it in
  02 (same chrome code), so it had to move for both.
- Noted, not a layout fault: the active version is 7 bars old, so its lines are 30 px
  stubs at the right edge. The brief starts the active lines at the version's own kBar.

**F1 pass 2**
- Legend moved into its own 58 px strip above the plotting area. Nothing can cross it.
- Audit: 0 overlaps, 22.6 px between the last candle and the label column.

**F1 pass 3**
- Top padding of the price range made equal to the bottom (the legend strip made the
  extra head-room pointless); frame height 464.5 px, band 9.1 px.
- Checked the right 350 px at 3× zoom: P5 / A4 / TT / d5 / P4 read as one clean stack,
  H and L stubs and both endpoint labels (`Limma high`, `Limma low`) clear of candles.
- TT sits about 4 px further right than A4 / d5. That is the twin's guess at the
  pointer of `label.style_label_left` against the corner styles; left as modelled.

Pass bar: the amber trail plus the band is the one thing the eye follows; P4/P5 at
transp 60 are clearly quieter than the band edges; decoy not drawn (default); no label
overlap; no candle obscured.

## 02_band_closeup.png  (version 232, as of bar 5774, 148 candles + 12, ±6κ, decoy ON)

**F1 pass 1** — first render with frame versions and the decoy shown.
- Right: the window is now full of candles (the live frame keeps price in view); the
  superseded version's band box sits to the left of the active band, one step higher;
  both decoy bands are faint dashed pairs with `DCY` at their left end (the version's
  kBar), away from the level column. 7 labels, 0 overlaps.
- Wrong: a tall candle ran through the legend text at the top left.

**F1 pass 2**
- Legend in its own strip (see 01). Band 67.7 px.

**F1 pass 3**
- Checked the right half at 2× zoom: candles readable through the band fill and
  through the decoy fill; dashed decoy edges visible only when looked for; A4 / TT / d5
  / P5 / P4 and both DCY labels legible. No change needed after the check.

Left as is, and why: candles are still tall against the band (band 138 ticks at the
last bar, median bar range 283 ticks), so price crosses the band in a bar or two.
That is the tape and the tier, not layout.

## 03_table.png

Regenerated, no layout change. Values now from the live version: Frame
15924.00 – 17686.00 ▼, Leg 2.01 q, u 6.62 %, χ −22.19 c, Below band.
