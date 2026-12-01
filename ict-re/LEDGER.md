# ICT Range Engine — LEDGER (running list)

Authority for decisions and briefs: `ict-re/PLAN.md`.

## Open

- **TradingView compile and run of v6.7.0** (Cameron). If it fails, the first error line
  comes back to the mind.
- **Probe against the toodegrees indicator on one chart, latest 300 bars or so** (Cameron).
  Expected: marks coincide except at equal neighbouring bars, where the reference also marks a
  flat step on a slope, or marks the other bar of a plateau if its built-in returns the older
  of two equal bars. The reference shows only about its latest 340–400 bars of marks.
- **`FP core` equal between the two `_fp` builds on one chart with the same settings**
  (Cameron). H-1. `FP modules` is expected to differ.
- **Display language D-1.** Twin delivered (five rounds, `checks/C.json` 12/12); the mind's
  rulings are PLAN §4.1. Owed: Cameron's eye on `shots/C_01`, `C_02`, `C_07`. No Pine is
  written for it before v7.0.0.
- **Texts to correct in the next engine build (v6.7.1)**, found after v6.7.0 was frozen:
  (a) the header row "Short-term swing" still says "strictly above (below) the bar before and
  the bar after" (the Ties row beside it is right); (b) the `profileBlocks` tooltip
  "Off keeps v6.5.0 behaviour" and the C-45 comment are true of the gate but no longer of the
  module, whose level set is tier-fed since C-56.
- **Corpus citation for intermediate-term and long-term swings.** Grade stays B until then.
- **Three screenshots of v6.6.3 on Cameron's charts**, for the visual lane. Until then the
  "before" image is a reconstruction from the code.
- **H-2 and H-3** are unmeasured. They need TradingView.
- **v7.0.0 rebuild** (brief A): not written. Freezes the accepted v6.7.x as its reference.

### Questions that need a transcript (not decided, not changed)

- **Q-J1 · Judas band reads the bar, not the day.** `dropOK` tests the current bar's
  excursion beyond the open against 15–30 and the one-third cap. A bar at 25 after an earlier
  bar at 45 still qualifies; only the 60 abort stops it. Is the cap meant for the day's
  largest excursion? Sessions 12.3 and 12.5.
- **Q-T1 · Templates on the chart.** The direction agreed after v6.2-M2 was that the chart
  states facts and template classification moves to the Python ledger. The engine still
  builds the TEMPLATE text on every bar. To be settled in the v7.1 panel brief.

### Ideas not yet decided

- **C-57 candidate · requested tiers known at their close.** Under C-24 a requested tier bar
  is stepped on the first confirmed chart bar after it closes, so an H1 event on a 15-minute
  chart is alerted 15 minutes after the hour closed. Its inputs are closed-bar values and are
  believed fixed at the open of that chart bar. Changes alert timing and the meaning of
  `knownAt`; history is believed unchanged. Not verified.
- **C-58 candidate · the register's swings.** C-38 is still strict on ties, so the file holds
  two tie rules and the register misses a plateau the hierarchy marks. Bring C-38 to the same
  rule in its own ledgered change.
- **Register pools from the hierarchy.** A raid of an intermediate or long-term high is "more
  than a plain swing". Candidate pool bits for the breaker test (grade C today).
- **Alert texts.** Six say `ICT-RE6.2`, one says `ICT-RE`. Make them version-free in the
  contract pass of v7.0.0.

## Agreed

- 2026-12-01 · Cameron: "Proceed" on the plan put to him: a rebuild with identical research
  outputs, logic changes pre-registered one at a time, the visual lane in parallel.
- 2026-12-01 · Cameron: upgrade the pivot logic using toodegrees' "Simple ICT Market
  Structure". Became C-56 (PLAN §2).
- 2026-12-01 · Mind: C-56 ships first, on the single file, as v6.7.0 (J-1). The rebuild
  follows.
- 2026-12-01 · Mind: ties revised before the first compile (revision R-B1). Equal neighbouring
  highs (lows) count as one candle; a plateau is one swing on its last bar (PLAN §2.1,
  grade C). Reason in Findings.
- 2026-12-01 · Mind: the fresh-agent audit R1 was replaced by the mind's own read of the
  191-line diff, to save budget after three parallel agents exhausted the account's 5-hour
  limit in about 50 minutes. A departure from the review rule, recorded as one.
- 2026-12-01 · Mind: agents run one or two at a time from here on, never three.
- 2026-12-01 · Mind: the gate's parser stage is required for any build handed to Cameron and
  optional while an agent iterates. The fingerprint block reads the policy on every bar where
  one exists, as built.
- Carried from earlier sessions: modules stay in one indicator; order blocks are shown as
  short lines, not boxes; events are stamped with when they became known; signals only on
  charts of 15 minutes or less.

## Pre-registered (before any chart was looked at)

- H-1, H-2, H-3 as written in PLAN §2.9, 2026-12-01.

## Done

- 2026-12-01 · `4926604` · Baseline v6.6.3 frozen, reference stored, PLAN and LEDGER opened.
- 2026-12-01 · `61767a3` · PLAN §2 ties revised to the equal-neighbour rule.
- 2026-12-01 · this commit · **v6.7.0 (C-56 with R-B1)**
  `src/ICT_Range_Engine_v6.7.0.pine`, sha256 `a4c78ac85a0939dd…`; the probe
  `swings/ICT_RE_Swing_Probe.pine`; the twin and self-check (`checks/B.json` 22/22, extras
  27/27); the four gates (`checks/T.json` 21/21); the fingerprint pair in `tools/out/`
  (v6.6.3 `0bfbc8071c7973e7…`, v6.7.0 `0700277bf39d693d…`, identical 61-line block).

- 2026-12-01 · this commit · **Visual twin** (`twin/`, shots `C_01` to `C_07`), real EURUSD
  5-minute day of 2025-02-25; the tape stays in the git-ignored cache, `scene.json` holds
  derived levels only.

## Findings (offline; exact as arithmetic, they say nothing about markets)

- **The rule is the reference's rule.** On five tie-free tapes of 5,000 bars the twin equals
  a literal port of the reference mark for mark, known-at bar included. The Pine text of
  `f_swings()`, translated line by line, returns what the twin returns on all ten tapes.
- **Ties, real tape.** EURUSD H1, 57,600 bars, 2012–2022 (URL and sha256 in `checks/B.json`).
  Short-term swings: 25,955 strict, 26,285 ours, 26,564 reference if its built-in returns the
  newer of two equal bars, 26,537 if the older. Reference-only marks under "newer": 279, every
  one a flat step on a slope. Under "older": 582, of which 252 are flat steps and 330 are the
  other bar of a plateau ours also marks. Remaining differences against "newer" (only
  reference / only ours): intermediate 65 / 7, long 24 / 1.
- **The reference's price guard** refuses a different swing at the same price as the last one
  kept: 8 intermediate and 1 long-term swing in those ten years. Ours keeps them.
- **Tier cadence** on a 600-bar synthetic window: a level stands, at the median, 4 bars
  (short), 17 (intermediate), 56 (long). `shots/B_03_tier_levels.png`.
- **Gates.** pynescript 0.3.0 parses the baseline, v6.7.0, the probe and the `_fp` files.
  Structural gate: 0 findings on each. Calibration: 47 of 47 gate mutants in 11 classes and
  7 of 7 tool mutants caught; the gate's reading of the baseline agrees with the parser's
  syntax tree (1,557 calls, 8,808 names, 1,137 declarations, 642 assignments).
- **Contract, v6.6.3 → v6.7.0.** Inputs: 127 kept, 1 replaced in place (position 71), 3
  appended. Plot-family: 57 kept in order, 1 appended (58 of 64). `request.security`: 12.
  Baseline lines 250–1231 byte-identical (new lines 259–1240); 0 assignments from outside to
  the 301 variables declared there. Two independently written tools agree.
- **Size.** 191 changed lines in 24 hunks, all at planned sites. A rough lexical token count
  goes from about 31,700 to 32,500.
- **Correction.** The baseline has 3,450 content lines (CRLF, no final line break). The 3,449
  used earlier counted line breaks.

## Not verified

- The twin's rendering against TradingView's: fonts, padding, dash lengths (grade B).

- **That anything compiles.** No Pine compiler in the build environment.
- Unconfirmed Pine points in v6.7.0 and the probe, each ordinary Pine in the mind's opinion
  and none confirmed by a compiler: a `var` set to na inside a function; `f_swings()` holding
  `var` state while called inside functions that run inside `request.security`;
  `label.style_label_down` / `label_up` (found only in the reference); the `cap` method called
  on a function parameter; a label placed by bar time hundreds of bars back; a 21-element
  tuple through `request.security`; parameters named `st`, `it`, `lt`.
- Unconfirmed points in the fingerprint block: `int(math.round(x))`; integer products near
  2.15e15 (exact only if a Pine int is 64-bit); ten-digit integer literals.
- The tie rule of `ta.highestbars` / `ta.lowestbars` in the reference.
- That TradingView keys saved input values by declaration position (J-5), and that replacing
  an int input in place with a string input resets only that setting. If settings look wrong
  after the update, remove the indicator and add it again.
- The plot budget is counted in calls; TradingView's own count is not measured.
