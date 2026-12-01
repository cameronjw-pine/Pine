# ICT Range Engine — LEDGER (running list)

Authority for decisions and briefs: `ict-re/PLAN.md`.

## Open

- **v6.7.0 build (C-56)** — brief B dispatched 2026-12-01. Then audit R1.
- **Offline gates** — brief T dispatched 2026-12-01.
- **Visual twin, direction D-1** — brief C dispatched 2026-12-01.
- **TradingView compile and runtime check of v6.7.0 and of the swing probe** (Cameron).
- **Probe marks against the toodegrees indicator on one chart** (Cameron).
- **`FP core` equal between the v6.6.3 and v6.7.0 `_fp` builds on one chart** (Cameron). H-1.
- **Corpus citation for intermediate-term and long-term swings.** Which volume or session
  defines them. Grade stays B until it is in hand.
- **Three screenshots of v6.6.3 on Cameron's charts**, for the visual lane. Until then the
  "before" image is a reconstruction from the code.
- **v7.0.0 rebuild** (brief A): not written. Waits for v6.7.0 to be accepted; freezes v6.7.0,
  not v6.6.3, as its parity reference.

### Questions that need a transcript (not decided, not changed)

- **Q-J1 · Judas band reads the bar, not the day.** `dropOK` tests the current bar's
  excursion beyond the open against 15–30 and the one-third cap. A bar at 25 after an earlier
  bar at 45 still qualifies; only the 60 abort stops it. Is the cap meant for the day's
  largest excursion? Sessions 12.3 and 12.5.
- **Q-T1 · Templates on the chart.** The direction agreed after v6.2-M2 was that the chart
  states facts and template classification moves to the Python ledger. v6.6.3 still builds the
  TEMPLATE text on every bar. To be settled in the v7.1 panel brief.

### Ideas not yet decided

- **C-57 candidate · requested tiers known at their close.** Under C-24 a requested tier bar
  is stepped on the first confirmed chart bar after it closes, so an H1 event on a 15-minute
  chart is alerted 15 minutes after the hour closed. Its inputs are closed-bar values and are
  believed fixed at the open of that chart bar. Changes alert timing and the meaning of
  `knownAt`; history is believed unchanged. Not verified.
- **Register pools from the hierarchy.** A raid of an intermediate or long-term high is "more
  than a plain swing". Candidate pool bits for the breaker test (grade C today).
- **Alert texts.** Six say `ICT-RE6.2`, one says `ICT-RE`. Make them version-free in the
  contract pass of v7.0.0.
- **C-58 candidate · the register's swings.** C-38 is still strict on ties, so the register
  misses a plateau that the hierarchy now marks (see Agreed). Bring C-38 to the same rule in
  its own ledgered change; C-56 does not touch the register.

## Agreed

- 2026-12-01 · Cameron: "Proceed" on the plan put to him: a rebuild with identical research
  outputs, logic changes pre-registered one at a time, the visual lane in parallel.
- 2026-12-01 · Cameron: upgrade the pivot logic using toodegrees' "Simple ICT Market
  Structure". Became C-56 (PLAN §2).
- 2026-12-01 · Mind: C-56 ships first, on the single file, as v6.7.0 (J-1). The rebuild
  follows and freezes v6.7.0.
- 2026-12-01 · Mind: ties revised before the first compile. Equal neighbouring highs (lows)
  count as one candle; a plateau is one swing on its last bar (PLAN §2.1, grade C). Reason:
  the twin on ten years of EURUSD H1 showed strict ties drop 609 of 26,564 short-term swings
  that the reference marks, all of them plateaus, and shift about 3% of intermediate and 4%
  of long-term marks; the reference's own rule also marks flat steps on a slope.
- Carried from earlier sessions: modules stay in one indicator; order blocks are shown as
  short lines, not boxes; events are stamped with when they became known; signals only on
  charts of 15 minutes or less.

## Pre-registered (before any chart was looked at)

- H-1, H-2, H-3 as written in PLAN §2.9, 2026-12-01.

## Done

- 2026-12-01 · Baseline v6.6.3 frozen, reference stored, PLAN and LEDGER opened.

## Not verified

- That any file here compiles. No Pine compiler in the build environment.
- The tie rule of `ta.highestbars` / `ta.lowestbars` in the reference.
- That TradingView keys saved input values by declaration position (J-5). If settings look
  wrong after the update, remove the indicator and add it again.
- That replacing an int input in place with a string input resets only that one setting.
- Counts on the baseline (57 plot-family calls, 12 requests, 128 inputs) were taken by text
  search, not by a parser. Brief T re-measures them.
