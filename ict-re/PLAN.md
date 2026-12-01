# ICT Range Engine — PLAN (authority document)

Status, open items and commits live in `ict-re/LEDGER.md`. This file holds the decisions and
the agent briefs. A new session or agent reads these two files and nothing else.

---

## 0. Ground facts

- **Baseline.** `ict-re/baseline/ICT_Range_Engine_v6.6.3.pine`, 3,450 lines (CRLF, no final
  line break), sha256
  `16a4d20731db38c5354428785ccb6d29f1b1151da5ef33fa95a9e3dcbc9c22c9`. Frozen: never edited.
  Cameron runs the v6.6 series on TradingView, so the baseline is treated as known to compile.
  Its header carries the change ledger C-01 … C-55 and the graded threshold tables. That header
  is the only earlier ledger this repo has (the v6.2-era PLAN/REGISTER were never pushed).
- **Reference for C-56.** `ict-re/reference/toodegrees_simple_ict_market_structure_v5.pine`,
  © toodegrees, Mozilla Public License 2.0. Frozen: never edited.
- **No Pine compiler here.** TradingView compile and runtime checks are Cameron's. Everything
  else has to be proven offline (§5).
- **Budgets measured on the baseline.** 57 of 64 plot-family calls (43 `plot`, 4 `plotshape`,
  1 `bgcolor`, 9 `alertcondition`), 12 of 40 `request.security`, 128 inputs (lines 252–1684),
  165 global `var`s, 12 types, 26 methods, 70 functions.
- **Grades.** A: sourced in the corpus. B: a reading, or an outside reference whose corpus
  citation is owed. C: the module's own choice.

## 1. Decisions (J series)

- **J-1 · Order of work.** (1) v6.7.0 = v6.6.3 + C-56 (one swing hierarchy), on the single
  file. (2) v7.0.0 = v6.7.0 rebuilt into sectioned source with research outputs identical.
  (3) v7.1 = the display language of §4. (4) Further logic, one pre-registered change at a
  time. C-56 goes first because Cameron asked for it and it must not wait on the rebuild's
  compile gate; it is small, and what it cannot touch is provable offline (§5).
- **J-2 · One indicator, one pasted file.** No libraries. Modules stay in the one indicator.
- **J-3 · Research and display are separate.** Research code never calls a line, box, label,
  table or plot function. Display code never assigns a research variable and never mutates a
  research object. New code obeys this from its first line.
- **J-4 · No methodology change without a ledger line and a grade.** Nothing is "improved"
  silently. If the corpus wording is not in hand, the grade is B or C and LEDGER says so.
- **J-5 · Input contract.** The declaration order of existing inputs never changes. A retired
  input is replaced in place by exactly one input. New inputs are appended after the last
  existing input in file order. (TradingView is believed to key saved settings by
  declaration position. Not verified.)
- **J-6 · Output contract.** Existing plot-family calls keep their relative order; new ones
  are appended after the last existing one. Alert schemas `ICT-profile-2` and `ICT-blocks-1`
  and every existing alert text stay byte-identical.
- **J-7 · Known-at discipline.** A value from another timeframe is offset inside its own
  timeframe, so only closed bars reach the chart, exactly as the baseline does. A swing is
  used only from the bar on which it became known.
- **J-8 · Pine constructs.** New Pine uses only constructs that already occur in the baseline
  or the reference, in the baseline's idiom (wrapping, typing, naming). Anything else is
  listed in the report as an unconfirmed Pine point with file and line.
- **J-9 · C-56, the swing hierarchy.** §2 is the complete specification.
- **J-10 · Visual direction D-1.** §4. Exploratory: nothing is ported to Pine until the mind
  has judged rendered images.

## 2. C-56 — one swing hierarchy for every module

### 2.1 Definitions (per timeframe; lows mirror highs with the inequalities reversed)

- **Short-term high (ST).** A bar whose high is strictly above the high of the bar after it
  and strictly above the nearest earlier high that differs from it. Equal neighbouring highs
  therefore count as one candle: a run of equal highs is one swing, marked on its last bar,
  when the bar before the run and the bar after the run are both lower. With no equal
  neighbours this is exactly the three-candle swing. Price: that bar's high. Time: that
  bar's open time. Known at the close of the bar after it.
- **Intermediate-term high (IT).** An ST high whose two neighbours in the sequence of ST
  highs, the one before and the one after, are both strictly lower. Known when the ST high
  after it becomes known.
- **Long-term high (LT).** An IT high whose two neighbours in the sequence of IT highs are
  both strictly lower. Known when the IT high after it becomes known.
- Highs and lows are separate sequences. Nothing forces them to alternate.
- That is the whole rule. No minimum size, no dedupe, no "broken" state, no other filter.

Grades: ST is A (Volume 4: three candles, per the baseline header and C-38). IT and LT are B
(reference: toodegrees; corpus citation owed). The equal-neighbour rule is C. The default
tier is C.

### 2.2 Deliberate differences from the reference

1. State is prices and times, never labels (J-3).
2. The IT and LT tests run once, when a new ST arrives, instead of on every bar. So no
   dedupe-by-price is needed, and two different swings at one price are both kept (the
   reference drops the second).
3. Ties: equal neighbours count as one candle (§2.1). The reference uses
   `ta.highestbars(3) == -1` / `ta.lowestbars(3) == -1`, whose result on equal highs depends
   on the built-in's tie rule (not verified here); under either reading it marks one bar of
   every equal pair whatever lies beyond the pair, so it also marks a flat step on a slope.
   Strict comparison (the first draft of this plan, and C-38's rule) has the opposite fault:
   it drops every plateau. Measured by the twin on ten years of EURUSD H1 (57,600 bars):
   strict drops 609 of 26,564 short-term swings and moves about 3% of the intermediate and
   4% of the long-term marks. Revised 2026-12-01 on that evidence.
4. Marks are separate labels at the swing's own bar, not label copies.

### 2.3 The function (exact algorithm)

One function, `f_swings()`, no parameters, defined once, before `f_modStructure`. State is
`var` scalars only: no arrays, no drawing objects. History reads are taken at the function's
top scope (`float h1 = high[1]`, `float h2 = high[2]`, `int t1 = time[1]`, and the lows), not
inside `if` blocks.

```
highs:  sA = ST high before the latest   sB, sBt = latest ST high and its bar time
        iA = IT high before the latest   iB, iBt = latest IT high and its bar time
        lB, lBt = latest LT high and its bar time
        bH = the nearest earlier high that differs from h1          (all start na)
ev = 0
if not na(h2) and h1 != h2:  bH := h2           # h1 begins a new run; else the run goes on
if h1 > high and not na(bH) and h1 > bH:        # a new ST high, s = h1 at t1
    if not na(sA) and sB > sA and sB > s:       # sB is intermediate-term
        if not na(iA) and iB > iA and iB > sB:  # iB is long-term
            lB := iB ; lBt := iBt ; ev += 16
        iA := iB ; iB := sB ; iBt := sBt ; ev += 4
    sA := sB ; sB := s ; sBt := t1 ; ev += 1
lows:   the mirror (its own bL), with bits 2 (ST), 8 (IT), 32 (LT)
return [stH, stHAt, itH, itHAt, ltH, ltHAt, stL, stLAt, itL, itLAt, ltL, ltLAt, ev]
        = latest ST / IT / LT high, then low, each with its bar time, then the event mask
```

The function returns unshifted series. Each caller applies the offsets it already applies
(`[1]`, `[lag]`, `[lag + 1]`). `f_swings()` is called inside the functions that already run
in each context, so the number of `request.security` calls stays 12:
`f_modStructure` (W and D, symbol and Dollar Index), `f_hPacket` (H1), `f_mmPacket` (chart,
H1, H4, D), plus one call at global scope for the chart timeframe.

Tier choice, used wherever a "level and structure" reader needs a value:
`f_tier(st, it, lt) => structTier == "Short" ? st : structTier == "Long" ? lt : it`.

### 2.4 Roles

- **Swing role = ST, always.** The profile proof swing (C-28) and sweep reference (C-31) in
  `f_mmPacket`; the Volume 9 hourly swing (proof wall, first-swing target, trailing wall) fed
  by `f_hPacket` and by the chart-timeframe values; the Volume 9 SMT comparison hour.
- **Level and structure role = the tier chosen by one input, default Intermediate.** The old
  high and old low of H1, H4, D and W (profile level set, register "at a level" bit, governing
  support and resistance for Volumes 2, 8, 9) and the close-beyond trend of `f_modStructure`
  (symbol and Dollar Index).
- **Not touched.** The register's own three-candle swings (C-38, still strict on ties: see
  LEDGER), the X-Ray line pivots (`pivSh`, `f_pivLow`, `f_pivHigh`), and the whole day engine.

A level is the latest swing of its tier whether or not price has since traded through it, as
in the baseline.

### 2.5 Rewiring table (baseline line numbers)

| Site | Before | After |
|---|---|---|
| 1240 input `modShoulder` | int shoulder, default 2 | replaced in place by `structTier = input.string("Intermediate", "Structure tier for levels and trend", options = ["Short", "Intermediate", "Long"], group = modGroup, tooltip = …)` |
| 1296 `f_modStructure()` | `rh`, `rl` = latest `ta.pivot*` | `rh`, `rl` = `f_tier` of the highs, of the lows; trend rule and the three outputs unchanged |
| 1392–1397 chart pivots | `phMod`, `plMod`, `prevPh`, `prevPl`, `phId`, `plId` | one global call of `f_swings()`; `phMod` / `plMod` = the ST price that became known on this bar, else na; `prevPh` / `prevPl` = latest ST known before this bar; `phId`, `plId` are unused: delete |
| 1466 `f_hPacket()` | `ta.pivot*`; pivot time `time[modShoulder + 1]` | the same ten outputs with the same meanings, fed from ST; pivot time `time[2]` |
| 1528 `pivotAt` | `time[modShoulder]` | `time[1]` |
| 1641 SMT request | offsets `modShoulder + 1` | offsets `2` |
| 1793 `f_mmPacket(lag)` | `lastHigh`, `lastLow` and their times from `ta.pivot*` | from ST; two elements appended to the tuple: the chosen tier's high and low, `[lag]` |
| 2194 `mmLevels` slots 0–3 | `nz(hPH, hRes)`, `nz(hPL, hSup)`, `mm4PH`, `mm4PL` | the appended elements of the H1 packet, then of the H4 packet |
| 2194 slots 4–7 | `vDHi`, `vDLo`, `vWHi`, `vWLo` | same names, now tier-fed through `f_modStructure` |

After the change the file contains no `modShoulder`, no `ta.pivothigh`, no `ta.pivotlow`.

### 2.6 Marks (display only, chart timeframe only)

- New section placed just before `// ─── Dashboard`. It reads the global chart-timeframe
  tuple and nothing else from research. It creates labels only when `barstate.isconfirmed`.
- One label per event, at the swing's own bar (`xloc.bar_time`, the swing's time) and price.
  Highs use `label.style_label_down`, lows `label.style_label_up`, background fully
  transparent, `size.tiny`.
- Glyphs and ink transparency: ST `·` at 50; IT `△` / `▽` at 20; LT `▲` / `▼` at 0. Colour is
  `ink` for every tier and both sides: structure is neutral, the accents stay reserved for
  bias.
- Tooltip, three lines: `<tier name> high|low <price>` / `bar <yyyy-MM-dd HH:mm> NY` /
  `known <yyyy-MM-dd HH:mm> NY` (the close of the bar on which it became known).
- Three pools with caps: ST 200, IT 80, LT 40. `max_labels_count` in `indicator()` goes from
  250 to 500.
- Three inputs appended after `profileBlocks` (baseline line 1684) in a new group
  `"⑧f V4 · Market structure marks"`: `showStructST` (false), `showStructIT` (true),
  `showStructLT` (true). Each carries a tooltip ending in its grade.

### 2.7 Outputs and header

- One Data Window plot appended after the last existing plot:
  `plot(<chart event mask>, "V4 swing events (chart)", display = vDisp, precision = 0)`.
  Plot-family total becomes 58 of 64.
- `indicator()` title and short title, and the dashboard title string, read v6.7.0.
- Header: one line `v6.7.0: …` above the v6.6.3 line; an attribution line beside the
  figure-snap attribution: `Swing hierarchy (short, intermediate, long term) adapted from
  "Simple ICT Market Structure" by toodegrees (Mozilla Public License 2.0 —
  https://mozilla.org/MPL/2.0/).`; a graded table `V4 SWING HIERARCHY (v6.7.0, C-56)` in the
  style of the existing tables, with the five grade lines of §2.1; the profile table's
  "Swing shoulder 2 bars" row corrected to the new fact. Any other comment or tooltip is
  edited only where it would otherwise state something false.

### 2.8 C-56 must not change

Baseline lines 250–1231 (inputs ① to ⑦ and the whole day engine) stay byte-identical. No
assignment to a variable declared in those lines may appear anywhere else. The register's
`blockStep` and `sideStep`, the X-Ray code, the profile state machine `profileStep`, the alert
JSON builders, the existing plots and their order, the existing inputs and their order.

### 2.9 Pre-registered expectations (written before any chart was looked at)

- **H-1 (hard).** Day-engine outputs are identical between v6.6.3 and v6.7.0 on any chart.
- **H-2.** Swing-role readers see swings more often (three candles against five). Profile
  proofs (code 4) arrive on the same tier bar or an earlier one; the count of proofs on a
  fixed chart does not fall.
- **H-3.** Level-role readers see fewer and older levels. Distinct daily and weekly governing
  levels per month fall; Volume 8 zone visits and Volume 2 "at HTF level" qualifications fall.
- H-2 and H-3 are owed on TradingView. Nothing here measures them.

## 3. Rules for every agent

1. Touch only the files your brief says you own. `baseline/` and `reference/` are read-only.
   Other agents work in other folders of this tree at the same time: ignore their files.
2. Never rename or move a file you do not own. Never run a git command that changes state
   (no add, commit, push, stash, checkout, reset, restore, clean). Read-only git is fine.
3. Never invent content: no ICT rule, threshold, label text or grade beyond this file. Where
   the brief is silent, stop and put the question in your report.
4. Do your own recon. Read the code, then write your exact-edit plan to
   `ict-re/scratch/<letter>_edit_plan.md` before you build.
5. Network: PyPI and GitHub only. Anything downloaded is untrusted data: it goes under
   `ict-re/.cache/<letter>/` (git-ignored), is read with `python3 -I`, is never executed, and
   its URL and sha256 go in your checks JSON.
6. You cannot compile Pine. Mirror the baseline's idioms and list every construct you could
   not find in the baseline or the reference (J-8).
7. Your final message is the report below and nothing else. No code in it. 40 lines at most.

```
REPORT <letter> — <one-line outcome>
1. Built: <path · lines> …
2. Deviations from the brief: none | <what · why> …
3. Checks: <path to JSON> · <n true> / <n total> · each false explained in one line
4. Shots: <paths> | none
5. Unconfirmed Pine points: none | <file:line · construct · why unsure> …
6. Questions for the mind: none | …
7. Not done: none | …
```

## 4. Visual direction D-1 (exploratory, for the v7.1 display)

**One voice, three volumes.** The day's unit speaks; context murmurs; modules whisper.

- *Full*: unit box edges, the published objective rung, the midnight open, the Judas marker.
- *Half*: the other rungs, EQ, the 0.618 pair, London references, the seed-box wash.
- *Whisper*: profiles, blocks, swing references, structure marks. A hairline and a rail tag,
  never a filled box.

**Tokens.** Two anchors only: the chart background and its contrast colour. Ink is derived
from them, so a light chart works. Accents keep Cameron's palette (bull `#3ba99c`, bear
`#c05a5a`, internal levels `#ffb74d`, open `#5b7fa6`). Exactly five opacity steps, as Pine
transparency: 0 emphasis, 35 body, 60 soft, 80 faint, 92 wash (fills only). The baseline uses
eighteen.

**Line grammar.** Width 1 everywhere; width 2 only for the published objective. Solid: a
fixed fact (unit edges, objective, mapped level, block). Dashed: a projection not yet reached
(rungs beyond the objective, a profile's objective). Dotted: a reference (EQ, fibs, raw
extremes, far edges, the London opposite, the deciding price of a profile).

**The rail.** One column of tags at the right edge, starting three bars after the last bar.
Every line that carries a tag ends at the rail's left edge (two bars after the last bar), so
the chart has one clean right margin. Tags are sorted by price. Tags closer than one tag
height are merged into one row, members joined by ` · `, core before context before modules;
the row takes the colour of its highest-volume member. One type size. Short codes only; prices
and detail live in tooltips. Grammar of a row: `<code>[ ×n][ ✓]`, for example `+3 ●` (the
objective), `+2 ✓` (touched), `EQ`, `00:00` (midnight open), `H1 MIT · BRK ▼ ×2`, `OB ×2`,
`clear`. The baseline anchors ladder tags 24 h after the bind, profile texts 2 bars out, block
texts 4 bars out and swing guides 5 bars out, each unaware of the others.

**The panel.** Compact by default, six rows: title and New York clock; BIAS as a coloured
chip; PHASE; UNIT with its flags; POSITION and DRAW on one line; one module line of status
glyphs. Long sentences move to tooltips. Full mode keeps today's rows. Background and text
come from the tokens.

**Structure marks.** As §2.6.

### 4.1 D-1 after the twin (2026-12-01, five rounds, shots `C_01` to `C_07`)

Accepted as drawn: the rail (one column, every tagged line ending on its edge, tags sorted by
price, close tags merged), rail text at label `size.normal`, core rows in the bias colour and
module rows in ink, rungs dashed until touched and solid after, the Judas marker under its bar
with the structure mark nearest the wick, no Judas background column, the compact six-row
panel, the light theme.

Decided by the mind, on the agent's questions and its own eye:

1. **The 0.618 pair carries no rail tag.** With EQ it always falls inside one tag height, so
   the row "EQ · 0.618 ▲ · 0.618 ▼" would be permanent. The pair keeps its own colour input
   (dotted, faint step): the colour is the label. EQ keeps its tag. "Show prices" still tags
   all three.
2. **Unreached rungs stay in the bias colour** (soft step, dashed), not ink, so the ladder
   reads as one object.
3. **×n** appears only on a row with a single member and counts its returns in its present
   state, as C-49 and C-53 have it. The §4 example that shows ×2 on a merged row is wrong.
4. **A merged row lists its members by volume**, core first, not by price.
5. **Glyph grammar.** Structure marks point away from the candle (△ ▲ above a high, ▽ ▼ below
   a low), in ink. Signals point into the candle, in the bias colour (the Judas triangle).
   Block returns on bars become a bullet in the side colour at the soft step, keeping their
   tooltip; they no longer use triangles.
6. **A row leaves the rail when its fact expires.** London references run to the rail until
   14:00 New York and then retire, line and tag.
7. **Unit wash** covers the source window only (for the Float, 16:00 to 00:00); the edges run
   on as lines.
8. **Structure marks in five steps:** short term soft (60), intermediate body (35), long term
   emphasis (0). v6.7.0 draws 50 / 20 / 0 until the display is ported.
9. **Panel.** Position stays an input; its default moves to bottom left when the rail ships,
   because both right-hand corners sit on the rail and top left is TradingView's legend. A
   third size, Mini (two rows: bias and phase; position and draw), is added for narrow panes.
   Pine cannot see the pane's width, so the user chooses.
10. **Volume 9 references** join the rail as module rows. Not drawn in the twin.

Needs a stand-in in Pine, which has no pixels: "closer than one tag height" becomes a fraction
of the unit or of the mean tier range, as the block clusters do today; no row can be
truncated, so the merge rule must keep rows short. The rail needs free bars to the right of
the last bar; the script cannot make them.

Not judged: anything on TradingView. Font metrics, label padding and dash lengths in the twin
are approximations (grade B). The "before" frame is a reconstruction from the baseline's
drawing code, not a chart.

## 5. What proves what

| Claim | Proof | Where |
|---|---|---|
| The hierarchy is the reference's rule | Python twin equals a literal port of the reference on tie-free tapes; differences on tied tapes counted and explained | offline, brief B |
| The day engine is untouched | lines 250–1231 byte-identical; no outside assignment to its variables | offline, briefs B and T (two independent tools) |
| The file is structurally sound | gate that passes the baseline and catches seeded mutants; tuple and call arity; declared before use | offline, brief T |
| The edit matches §2 | a fresh agent audits the diff against §2 | offline, audit R1 |
| It compiles and runs | paste into TradingView | Cameron |
| The marks are right on a real chart | probe indicator laid over the reference indicator | Cameron |
| H-1 on a real chart | `FP core` equal between the two `_fp` builds on one chart | Cameron |

## 6. Briefs

### Brief B — C-56 build (swing hierarchy)

**Decision.** §2, all of it. Why: the engine's shared swing definition (a two-bar shoulder,
grade C) is replaced by the three-candle swing the corpus gives (grade A) and by the
intermediate and long-term tiers of the reference, with one definition feeding every reader.

**You own.** `ict-re/src/ICT_Range_Engine_v6.7.0.pine`, `ict-re/swings/**`,
`ict-re/scratch/B_*`, `ict-re/checks/B.json`, `ict-re/shots/B_*.png`, `ict-re/.cache/B/`.

**Build, in this order.**
1. `ict-re/swings/swing_twin.py` (standard library plus numpy and matplotlib): `ours(bars)`
   implementing §2.3 exactly, and `reference(bars, tie)` as a literal port of the reference
   file (per-bar re-check, dedupe by price, `tie` = which of two equal bars the built-in is
   taken to return, both variants). Tapes: seeded random walks, five seeds of 5,000 bars at a
   fine tick (tie-free in every three-bar window; assert that) and the same five at a coarse
   tick (many ties). A real OHLC tape from a public GitHub dataset is welcome, not required.
2. `ict-re/src/ICT_Range_Engine_v6.7.0.pine`: a copy of the baseline with §2.3 to §2.8
   applied. Nothing else changes.
3. `ict-re/swings/ICT_RE_Swing_Probe.pine`: a standalone `//@version=6` overlay indicator
   holding the same `f_swings()` text and the same marks section, byte-identical to the
   engine's, with the few declarations they need (`ink`, the three show inputs, `tzNY`,
   `f_modPx`, `f_mmBit`, the label `cap` method). Nothing else. Cameron lays it over the
   reference indicator.
4. `ict-re/swings/selfcheck.py`: the static checks below, written to `ict-re/checks/B.json`.

**Verification.** Run `python3 ict-re/swings/swing_twin.py` and
`python3 ict-re/swings/selfcheck.py`. Shots (1600×900):
`B_01_twin_marks.png` (160 bars of a fine-tick tape, candles, our ST dots, IT hollow and LT
filled triangles), `B_02_ours_vs_reference_ties.png` (a coarse-tick window, marks that differ
ringed), `B_03_tier_levels.png` (600 bars; the latest ST, IT and LT high and low drawn as
three pairs of step lines, to show what each tier offers as a level). Write the tie counts to
`ict-re/scratch/B_ties.md`. `checks/B.json` must hold, all true:

```
twin_equals_reference_on_tie_free_tapes      it_subset_of_st_and_lt_subset_of_it
known_at_is_after_the_swing_bar              ties_report_written
no_modShoulder_left                          no_ta_pivot_calls_left
lines_250_1231_identical_to_baseline         no_outside_assignment_to_day_engine_vars
inputs_first_128_same_order_one_replaced     inputs_total_131
plot_family_is_baseline_plus_one_appended    plot_family_total_58
request_security_calls_12                    f_swings_identical_in_engine_and_probe
marks_section_identical_in_engine_and_probe  blockStep_sideStep_profileStep_unchanged
xray_code_unchanged                          alert_texts_and_schemas_unchanged
header_has_v670_line_attribution_and_table   tuple_arity_matches_at_every_f_mmPacket_site
```

### Brief T — offline gates

**Decision.** With no compiler, every build is checked by tools that are themselves proven:
each gate must pass the baseline and must catch seeded mutants of it. Why: a compile error
costs Cameron a round trip; a silent contract change costs more.

**You own.** `ict-re/tools/**`, `ict-re/scratch/T_*`, `ict-re/checks/T.json`,
`ict-re/.cache/T/`. Standard library only, unless a Pine parser installs from PyPI or GitHub.

**Build.**
1. `tools/pine_gate.py <file> [--json]`. First try a real parser (for example `pynescript`):
   use it only if it parses the baseline unmodified; say which path you took. Always run the
   structural checks: bracket and quote balance across wrapped lines; indentation grammar
   (blocks in fours, wrapped lines not in fours, as the baseline does); every user identifier,
   function, method and type declared before its first use, with parameters, locals, loop
   variables and tuple names scoped correctly; no duplicate global declaration; tuple arity at
   every `[a, b, …] = f(…)` and every `request.security` whose expression is a user function
   or a literal tuple; argument counts at every call of a user function, method or `.new`;
   budgets (plot-family ≤ 64, `request.*` ≤ 40) with the ordered list of plot-family calls
   (kind and title) and of inputs (variable, kind, title).
2. `tools/selftest.py`: mutation calibration. At least twelve mutants of the baseline across
   at least six classes (dropped bracket, broken indent, use before declaration, wrong tuple
   arity, wrong argument count, duplicate declaration, missing `=>` body). Every mutant must
   be caught; the baseline must produce zero findings.
3. `tools/compare.py <old> <new> [--region A B]`: input contract (order kept, replaced in
   place, appended), plot-family sequence (kept, appended), `request.security` count, byte
   identity of an old-file line range located in the new file, and assignments in the new
   file, outside that range, to variables declared inside it.
4. `tools/add_fp.py <in> <out>`: appends a fingerprint block, identical text for any version,
   and fails if a name it reads is not declared in `<in>`. Two rolling hashes updated on
   confirmed bars, `h := (h * 1000003 + x) % 2147483647`, na mapped to 999983, prices as
   `math.round(p / syminfo.mintick)`, ratios ×10000 rounded, negatives offset to positive:
   - `FP core` over: `dayKey`, `dayRoll`, `weekendReopen`, `degraded`, `owned`, the owned
     unit's `id`, `ownerDay` and `size`, the policy's `bias` and `objective`,
     `activeObjective`, `installEvent`, `judasFire`, `nyVarFire`, `reachPub`, `reachExt`,
     `sdLockout`, `touchCount`, `bigConsec`, `overshoot`, `londonBroke`, `maxUp`, `maxDn`,
     `tgtRaw`, `xraySig`, `sigAge`, `gmtHeldSides`, `lastRejectReason`, `pendDropped`.
   - `FP modules` over: `volumeMask`, `swingPhase`, the eight profile event codes
     (`mmCB` … `mmDS`), `obEvents.size()`, `cotQualified`, `governingSup`, `governingRes`,
     `dollarVerdict`, `vWeekTrend`, `vDayTrend`.
   Two plots appended last, `"FP core"` and `"FP modules"`, `display.data_window`,
   `precision = 0`. The block obeys J-8.
5. Emit `ict-re/tools/out/ICT_Range_Engine_v6.6.3_fp.pine` from the baseline.

**Verification.** Run `python3 ict-re/tools/selftest.py`. `checks/T.json` must hold: which
parser path was taken; `gate_passes_baseline_zero_findings`; `mutants_total` ≥ 12 and
`mutants_caught` equal to it, with the catch matrix in `scratch/T_mutants.md`;
`budget_plots_57`, `budget_requests_12`, `inputs_128`; `tuple_arity_sites_checked` (the
count); `compare_baseline_with_itself_clean`; `fp_variant_passes_gate`;
`fp_plots_are_the_last_two`; `fp_names_all_declared`. No shots.

### Brief C — visual twin and direction D-1

**Decision.** The display language of §4 is designed on rendered images before any Pine is
written, because the only real renderer is TradingView and the mind has to see the work.

**You own.** `ict-re/twin/**`, `ict-re/scratch/C_*`, `ict-re/checks/C.json`,
`ict-re/shots/C_*.png`, `ict-re/.cache/C/`.

**Build.** A scene-driven renderer in Python (matplotlib or Pillow), `twin/render.py`, that
draws a TradingView-like chart (dark `#131722` and light `#ffffff`, right price axis, default
candle colours) from a candle tape and `twin/scene.json`. The tape is one New York day of
EURUSD on 5 minutes plus the evening before, real if a public GitHub dataset supplies it,
otherwise seeded synthetic; say which. The scene: Float 16:00–00:00 and its unit taken from
the tape; bullish ladder −1, +1 … +4 with objective +3; midnight open; seed box; 0.618 pair
and EQ; London low as stop reference; one Judas marker inside 02:00–04:00; one H1 buy profile
at stage 3 with its lines; block candidates (one MIT cluster, one RCL, one live OB);
structure marks; panel values. Module facts in the scene are illustrative placements for
design, marked `"illustrative": true`; they are not research claims.

Two languages from the same scene: `v663`, what the baseline draws (derive colours,
transparencies, styles, texts and anchors from its drawing code: do your own recon), and
`v71`, §4. Iterate `v71` at least three times against `v663` and §4: render, list what
breaks the rules or the eye, change, render again. Log each round in
`scratch/C_iterations.md`.

**Verification.** Shots (1600×900 unless a close-up): `C_01_v663_dark.png`,
`C_02_v71_dark.png`, `C_03_v71_light.png`, `C_04_rail_closeup.png`, `C_05_panel_closeup.png`,
`C_06_marks_closeup.png`. `checks/C.json`: `both_languages_from_one_scene`,
`iterations_logged` ≥ 3, `v71_opacity_steps` ≤ 5, `v71_rail_overlaps` = 0,
`v71_tagged_lines_end_at_rail_edge`, `v71_min_text_contrast_dark` and `_light` ≥ 3.0,
`v71_panel_width_pct` ≤ 22, `v663_label_overlaps` (count, for information), `shots_present`.

### Audit R1 and brief A

R1 (a fresh agent audits the v6.7.0 diff against §2) was not run: the mind read the 191-line
diff itself, to save budget (LEDGER, Agreed). Brief A (the v7.0.0 rebuild) is written when
v6.7.x is accepted. The gate's parser stage is required for any build handed to Cameron.
