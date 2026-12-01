# Brief B — ties: ours against the reference and against the strict draft

Written by `ict-re/swings/swing_twin.py`. Do not edit: `selfcheck.py` regenerates it and compares.
Revision R-B1: ours is now the equal-neighbour rule of PLAN §2.1; the strict rule is kept as a variant.

## What is compared

- **ours**: PLAN §2.3, the algorithm of `f_swings()`. Equal neighbouring highs (lows) count as one candle:
  a run of equal highs is one swing, on its last bar, when the bar before the run and the bar after it are
  both lower. A swing is kept whatever its price.
- **strict**: the first draft. A bar strictly beyond both neighbours; a plateau is no swing.
- **reference**: `ict-re/reference/toodegrees_simple_ict_market_structure_v5.pine` ported line by line: label
  arrays, the intermediate and long-term tests repeated on every bar, a new mark kept only if its price
  differs from the last kept one (lines 68 and 77).
- **tie rule**: the reference finds a short-term swing with `ta.highestbars(3) == -1` (lows:
  `ta.lowestbars(3)`). What that returns when two of the three bars are equal is not verified, so both
  readings are run: **newest** (the later of two equal bars) and **oldest** (the earlier one).
- A mark is a swing: its bar and its price. Counts add highs and lows. A cell with three numbers reads
  short term / intermediate term / long term.
- Tapes: seeds 1, 2, 3, 4, 5, 5000 bars each, one random walk per seed, rounded to a fine tick (1e-08 pip) and to a
  coarse tick (1 pip). Bar index stands for time.
- Assumed for the port, not verified: the built-ins return na until three bars exist; a comparison with
  na is false.

## Tie-free tapes (fine tick)

No two equal highs and no two equal lows in any three-bar window (asserted). On these tapes ours, strict
and the reference under both readings are the same marks, known-at bar included.

| tape | three-bar windows with a tie (highs, lows) | marks, ours | strict | reference, newest | reference, oldest |
|---|---|---|---|---|---|
| seed 1 fine | 0, 0 | 2212 / 570 / 152 | equal | equal | equal |
| seed 2 fine | 0, 0 | 2161 / 545 / 130 | equal | equal | equal |
| seed 3 fine | 0, 0 | 2170 / 512 / 103 | equal | equal | equal |
| seed 4 fine | 0, 0 | 2148 / 526 / 126 | equal | equal | equal |
| seed 5 fine | 0, 0 | 2143 / 519 / 121 | equal | equal | equal |

## Tied tapes (coarse tick)

### Counts

| tape | three-bar windows with a tie (highs, lows) | strict | ours | reference, newest | reference, oldest |
|---|---|---|---|---|---|
| seed 1 coarse | 737, 745 | 1898 / 459 / 110 | 2058 / 494 / 124 | 2187 / 513 / 132 | 2204 / 519 / 131 |
| seed 2 coarse | 848, 826 | 1814 / 431 / 88 | 2012 / 475 / 99 | 2168 / 490 / 110 | 2158 / 487 / 112 |
| seed 3 coarse | 826, 771 | 1841 / 415 / 83 | 2022 / 439 / 86 | 2150 / 461 / 91 | 2184 / 461 / 93 |
| seed 4 coarse | 822, 818 | 1798 / 417 / 99 | 1988 / 449 / 107 | 2134 / 470 / 109 | 2142 / 488 / 116 |
| seed 5 coarse | 803, 817 | 1813 / 401 / 97 | 1979 / 433 / 99 | 2132 / 459 / 107 | 2138 / 459 / 104 |

### Ours against strict

Every short-term swing of the strict draft is also ours (checked). "Only ours", short term: the plateaus
the strict draft drops. The other cells are what those do to the two slower tiers.

| tape | only ours | only strict |
|---|---|---|
| seed 1 coarse | 160 / 62 / 23 | 0 / 27 / 9 |
| seed 2 coarse | 198 / 69 / 19 | 0 / 25 / 8 |
| seed 3 coarse | 181 / 54 / 16 | 0 / 30 / 13 |
| seed 4 coarse | 190 / 66 / 21 | 0 / 34 / 13 |
| seed 5 coarse | 166 / 51 / 11 | 0 / 19 / 9 |

### Ours against the reference

Short-term marks only the reference has are sorted by what the run of equal bars is. *Flat step*: the
price goes on beyond one end of the run, so it is no swing. *Same plateau*: the run is a swing for both
and each marks a different bar of it. Intermediate and long-term cells read only reference / only ours.
"Other bar": swings both mark, which the reference learns of on a different bar.

| tape | tie rule | ST only reference: flat step on a slope | ST only reference: another bar of the same plateau | ST only reference: run at the tape edge | ST only ours: the last bar of those plateaus | IT | LT | other bar | refused by the price guard (IT, LT) |
|---|---|---|---|---|---|---|---|---|---|
| seed 1 coarse | newest | 129 | 0 | 0 | 0 | 30 / 11 | 10 / 2 | 62 | 11, 2 |
| seed 1 coarse | oldest | 146 | 160 | 0 | 160 | 80 / 55 | 22 / 15 | 59 | 10, 3 |
| seed 2 coarse | newest | 155 | 0 | 1 | 0 | 31 / 16 | 11 / 0 | 66 | 16, 0 |
| seed 2 coarse | oldest | 146 | 198 | 0 | 198 | 79 / 67 | 23 / 10 | 65 | 18, 0 |
| seed 3 coarse | newest | 127 | 0 | 1 | 0 | 29 / 7 | 5 / 0 | 34 | 9, 0 |
| seed 3 coarse | oldest | 162 | 181 | 0 | 181 | 71 / 49 | 19 / 12 | 35 | 8, 0 |
| seed 4 coarse | newest | 146 | 0 | 0 | 0 | 27 / 6 | 4 / 2 | 75 | 6, 2 |
| seed 4 coarse | oldest | 153 | 190 | 1 | 190 | 92 / 53 | 26 / 17 | 76 | 7, 2 |
| seed 5 coarse | newest | 152 | 0 | 1 | 0 | 35 / 9 | 10 / 2 | 62 | 10, 2 |
| seed 5 coarse | oldest | 159 | 166 | 0 | 166 | 74 / 48 | 16 / 11 | 69 | 8, 2 |

### Explained

1. **One bar of every equal pair.** The reference looks at three bars and no further. Under *newest* it
   marks the later bar of two equal highs when the next bar is lower; under *oldest* the earlier bar when
   the bar before is lower. What lies beyond the pair is not looked at. So it marks a **flat step on a
   slope**: under *newest* a pair with higher highs before it, under *oldest* a pair after which the highs
   go higher. Ours marks neither: there is no swing. Under *oldest* it also marks the **first bar** of a
   plateau that is a swing, where ours marks the last: one swing, one price, two bars. Under *newest* both
   mark the last bar. Checked on every tape: every short-term difference is one of these, or a run that
   touches the first or last bar of the tape.
2. **Cascade.** An extra or a moved short-term swing changes the neighbours of the swings around it, so
   intermediate and long-term marks differ in both directions.
3. **Price guard.** The reference keeps an intermediate or long-term mark only if its price differs
   from the last one kept. It needs that guard because it repeats its test on every bar. The guard
   also refuses a different swing at the same price. Ours tests once, when a new short-term swing
   arrives, needs no guard and keeps both. A refused intermediate swing changes the long-term marks
   after it.
4. **Nothing else.** Checked on all ten tapes: the port with the guard keyed on the bar equals §2.3 with
   the built-in short-term test, and the port with strict ties and that guard equals the strict draft. So
   the short-term test and the price guard account for every difference; repeating the test on every bar
   adds none.

### One example of each (first on the tape)

- Flat step, newest. seed 1 coarse, highs: bars 15 to 18 have highs 11045, 11041, 11041, 11025 ticks. The reference marks bar 17. The run of equal highs is a step on a slope, no swing, so ours marks nothing.
- Flat step, oldest. seed 1 coarse, highs: bars 12 to 15 have highs 11033, 11041, 11041, 11045 ticks. The reference marks bar 13. The run of equal highs is a step on a slope, no swing, so ours marks nothing.
- Same plateau, oldest. seed 1 coarse, highs: bars 145 to 148 have highs 10942, 10945, 10945, 10935 ticks. One swing: the reference marks its first bar, 146, ours its last, 147.
- Price guard, newest. seed 1 coarse, intermediate term high: the swing of bar 58 at 11028 ticks qualifies on bar 62, but the last kept one (bar 42) has the same price, so the reference does not keep it. Ours keeps both.

### The reference's label budget (an inference from its code, not verified on a chart)

The reference copies a label on every bar on which the last three swings pass the test (lines 64 and
73), whether or not the copy is kept. On these tapes it creates 1.23 to 1.48 labels per bar. With its
`max_labels_count = 500` that is about 337 to 407 bars of marks before the oldest are deleted. On the chart,
compare the probe with the reference over the latest 300 bars or so. Taking the price of a deleted
label as na, the budget changed no mark on these tapes.

## Real tape (optional)

EURUSD H1, 57600 bars, 2012-11-16 00:00:00 to 2022-03-04 23:00:00, prices in points of 1e-05. Source: https://raw.githubusercontent.com/ejtraderLabs/historical-data/main/EURUSD/EURUSDh1.csv (sha256 `1b29ca23bdc7b2645ae48a0ccb06108263b69e586bdc7d0ba40e66d1e5966eb9`).

| | strict | ours | reference, newest | reference, oldest |
|---|---|---|---|---|
| short-term swings | 25955 | 26285 | 26564 | 26537 |
| intermediate-term swings | 6654 | 6729 | 6787 | 6790 |
| long-term swings | 1710 | 1732 | 1755 | 1754 |
| short-term marks it has and ours lacks | 0 | | 279 | 582 |
| · of those, a flat step on a slope | | | 279 | 252 |
| · of those, another bar of the same plateau | | | 0 | 330 |
| · of those, a run at the tape edge or unexplained | | | 0 | 0 |
| short-term marks ours has and it lacks | 330 | | 0 | 330 |
| intermediate-term: only it / only ours | 41 / 116 | | 65 / 7 | 144 / 83 |
| long-term: only it / only ours | 14 / 36 | | 24 / 1 | 43 / 21 |
| swings the price guard refused (IT, LT) | | | 8, 1 | 7, 1 |

- A tie sits in 2.5 % of the three-bar windows of highs and in 2.4 % of those of lows.
- Two neighbouring bars share a high 601 times and a low 557 times. In 18 and 28 of those the first bar
  closes on that price and the next opens on it: the tick size makes these ties, not the continuous session.
- The equal-neighbour rule adds 330 short-term swings to the strict draft's 25955: the plateaus it dropped.
- The same structural checks as on the synthetic tapes (ours equals the plateau definition, the strict
  variant equals its own, both port identities, every short-term difference explained): all hold.
- The label budget changed no mark on this tape (same assumption as above).
