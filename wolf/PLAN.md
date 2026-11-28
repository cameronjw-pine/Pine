# ULF Wolf — PLAN (authority document)

Status and commits live in `wolf/LEDGER.md`. This file holds the decisions and the
agent briefs. A new session or agent reads these two files and nothing else.

Exploratory, Grade C. Not core ULF. Observer-only, non-repainting, non-predictive.

---

## 0. What this is and why

Pythagorean tuning stacks pure fifths (3:2) and folds by octaves (2:1). Twelve fifths
miss seven octaves by the Pythagorean comma, 3^12 / 2^19. Folded into one octave, a
twelve-fifth ladder sits within 1% of the octave from plain twelfths, so a "fifths
ladder" on price cannot be told apart from dividing a range by 12. The only object
unique to 3:2 stacking is the place the cycle fails to close.

That place is the middle of the octave: six fifths up folds to `1/2 + κ/2`, six fifths
down folds to `1/2 − κ/2`, where `κ = 12·log2(3) − 19` is the comma in octaves. The gap
between them is exactly one comma, centred exactly on the tritone `1/2`.

ULF Wolf maps a sealed price frame to one octave and draws that comma band, plus the
two lowest-height neighbours (fourth and fifth), and nothing else. It is the price
analogue of the Harmonic Time Circle's noon comma envelope (d5 / A4 around TT).

## 1. Decisions (J-W series)

- **J-W1 · Price is pitch, frame is octave, log rule.** For a frame with low `L` and
  high `H`: `u(p) = ln(p/L) / ln(H/L)`, and `price(u) = L·(H/L)^u`. `u` is the pitch in
  octaves above `L`.
- **J-W2 · Frames = quantum-leg FSM on strict pivots (re-specified here).** Same idea
  as Comma Cycles J-CC2. The Navigator / Comma Cycles FSM source is not in this repo,
  so the spec in P1.4 is the definition for Wolf. Byte-equality with the Navigator's
  frames is NOT claimed.
- **J-W3 · Tiers.** Quanta in natural-log price: Comma `12·ln3 − 19·ln2`, Limma
  `8·ln2 − 5·ln3`, Tone `2·ln3 − 3·ln2`. Labels: `Tone · macro`, `Limma · structural`,
  `Comma · local`. One tier at a time, default `Limma · structural`.
- **J-W4 · Frames freeze at seal.** A frame's `L`, `H` never change after its
  knowledge bar. Price beyond the frame is handled by octave folding (J-W7), not by
  stretching the frame.
- **J-W5 · Level set (complete, no others).** With `f = log2(3) − 1`,
  `κ = 12·log2(3) − 19`:
  - `d5` lower band edge `u = 1/2 − κ/2`
  - `A4` upper band edge `u = 1/2 + κ/2`
  - `TT` midline `u = 1/2`
  - `P4` `u = 1 − f`, `P5` `u = f`
  - rails `u = 0` (L) and `u = 1` (H)
  The set is invariant under `u → 1 − u`, so leg direction does not change it. Labels
  follow price upward (P4 below P5).
- **J-W6 · Registered decoy.** Two decoy bands of width `κ` centred at
  `u = 1/2 ± (ln 2)/2`. Comma-sized, off the 13-node chain (k = −6…6), clear of P4/P5
  and the rails. Disclosed weakness: the lower decoy contains the minor 14.6% retrace
  level and the upper its mirror. Registered before any live look. Label `DCY`.
- **J-W7 · Octave folds.** The band (band only) repeats at `u = 1/2 ± 1`, i.e. one
  octave above and one below the frame, drawn dimmer, labelled `8va` / `8vb`.
- **J-W8 · Resolution guard.** If the band's price width is under
  `16 × syminfo.mintick`, the frame is "below resolution": nothing but the rails is
  drawn for it, it is excluded from the tally, and the table says so. Constant, not an
  input.
- **J-W9 · Readout.** `χ = (u − 1/2) / κ`, signed, in commas from the band centre,
  computed on the live close. State: `In band` when `|χ| ≤ 1/2`, else `Above band` /
  `Below band`.
- **J-W10 · Tally (pre-registered, see §2).** Counts strict pivots by zone and shows
  observed against uniform-expected. Counts only; no significance claim in the
  indicator.
- **J-W11 · No free numeric knobs.** Inputs are tier, visibility toggles and colours.
  All mathematical constants are computed at runtime from `math.log`. No hand-typed
  decimals for any ratio, comma, or level.
- **J-W12 · Engine / display split.** One file, two sections. ENGINE computes
  constants, pivots, FSM, frames, coordinates, tally. DISPLAY only reads engine
  outputs and draws. DISPLAY never feeds ENGINE.
- **J-W13 · Time is out of scope.** The time version of this band already exists as
  the Time Circle's noon comma envelope. Wolf is price-only.
- **J-W14 · Drawings, not plots.** Levels are `line` / `box` / `label` objects.
  Past frames stay on the chart (band box only) until Pine's object caps evict the
  oldest; there is no time-based expiry.

## 2. Pre-registration (written before any chart is looked at)

Population: strict pivots (P1.4 definition) confirmed while a frame is active and above
the resolution guard, whose pivot price has `0 ≤ u < 1` in that frame. Call the count
`N`. Zone half-width `τ = κ/8`.

| Zone class | Zones (centre ± τ) | Total width in u |
|---|---|---|
| Wolf edges | `1/2 − κ/2`, `1/2 + κ/2` | `κ/2` |
| Wolf mid | `1/2` | `κ/4` |
| Decoy edges | the four edges of the two decoy bands | `κ` |
| Decoy mid | the two decoy centres | `κ/2` |

Expected count under uniform pivots = `N × width`. The table shows `observed / expected`
per class.

- **H1.** Wolf-edge ratio (obs/exp) exceeds decoy-edge ratio.
- **H2.** Wolf-edge ratio exceeds Wolf-mid ratio (the comma adds something beyond
  equilibrium).
- **Counts against:** Wolf-edge ratio ≤ decoy-edge ratio, or ≤ Wolf-mid ratio. If so the
  comma band adds nothing over the 50% level and we say that.
- Uniform is a crude baseline (pivots are not uniform in u). The decoy comparison is the
  control. A formal test belongs in the research engine, not the indicator. Grade C until
  then; salience never exceeds evidence (F46).

---

## P1 · Brief — build v0.1.0

### P1.1 Decision

Build the indicator in §1 exactly, a Python twin that implements the same engine on a
seeded synthetic tape, renders of the twin, and a checks JSON.

### P1.2 Files the agent owns

- CREATE `wolf/src/ULF_Wolf_v0_1_0.pine`
- CREATE `wolf/tools/twin.py` (engine twin + renders + all checks, one command)
- CREATE `wolf/tools/checks.json` (written by twin.py)
- CREATE `wolf/shots/01_overview.png`, `wolf/shots/02_band_closeup.png`,
  `wolf/shots/03_table.png`
- CREATE `wolf/scratch/edit_plan.md`, `wolf/scratch/iterations.md`
- READ ONLY: `wolf/PLAN.md`, `wolf/LEDGER.md`, and anything else in the repo for Pine
  v6 style reference (`indicators/HarmonicTimeCircle.pine`).

### P1.3 Hard rules

1. Touch nothing outside the files in P1.2. Never rename or delete anything.
2. Never commit, never push, never change branches.
3. Never invent content: no extra levels, inputs, labels, alerts, or readouts beyond
   this brief. If the brief is silent or contradictory, pick the smallest reading,
   and list it under "Judgments I made" in the report.
4. No hand-typed decimals for mathematical constants, in Pine or in the twin's engine.
   Colour hex values and transparencies are display constants and are fine.
5. No `request.security`, no `lookahead`, no negative `offset`, no `plot` with a
   forward shift. Engine state changes only on confirmed bars.
6. Do your own recon. Write your exact-edit plan to `wolf/scratch/edit_plan.md` before
   writing code.
7. You cannot compile Pine here. Say so. List every Pine point you could not confirm.

### P1.4 Exact intent

**Header.** `//@version=6`. `indicator("ULF Wolf · Pythagorean comma band [v0.1.0]",
shorttitle = "ULF Wolf", overlay = true, max_boxes_count = 500, max_lines_count = 500,
max_labels_count = 500)`. A header comment block: name, version, "Exploratory · Grade
C · observer-only", and the J-W list in one line each.

**Constants (runtime).** `LN2 = math.log(2)`, `LN3 = math.log(3)`,
`f = LN3/LN2 − 1`, `κ = 12·LN3/LN2 − 19`, `qComma = 12·LN3 − 19·LN2`,
`qLimma = 8·LN2 − 5·LN3`, `qTone = 2·LN3 − 3·LN2`, `dDecoy = LN2/2`, `τ = κ/8`.

**Strict pivots.** Evaluated on each confirmed bar `i`:
`PH` if `high[1] > high[2] and high[1] > high[0]`, pivot price `high[1]`, pivot bar
`i − 1`. `PL` if `low[1] < low[2] and low[1] < low[0]`, price `low[1]`. The knowledge
bar of the pivot is bar `i`. If both fire on the same bar, process the one that would
extend the current leg first (dir +1: PH first; dir −1: PL first; dir 0: PH first).

**FSM.** `q` = selected tier quantum. State: `dir ∈ {0, +1, −1}`; running extreme
`ext` (price, bar, time); leg origin `anc` (price, bar, time).

- *Init (dir = 0).* Track `hi` = highest pivot high so far and `lo` = lowest pivot low
  so far (price, bar, time each). After each pivot, if both exist and
  `ln(hi/lo) ≥ q`: the earlier one in bar order becomes `anc`, the later becomes
  `ext`; `dir = +1` if the later is the high, else `−1`. (Same pivot bar for both: up
  leg if `close[1] ≥ open[1]`, else down.) Seal a frame `(anc → ext)` on this bar.
- *Running, dir = +1.* A `PH` above `ext` moves `ext` to it (leg extension; the sealed
  frame does not change). A `PL` with `ln(ext / PL) ≥ q` starts a down leg:
  `anc = old ext`, `ext = this PL`, `dir = −1`, and seals a new frame `(anc → ext)`
  on this bar.
- *Running, dir = −1.* Mirror image.

**Frame record.** `tA, pA, barA` (anchor pivot), `tS, pS, barS` (sealing pivot),
`kBar` (knowledge bar index), `kTime` (close time of the knowledge bar),
`L = min(pA, pS)`, `H = max(pA, pS)`, `dir = sign(pS − pA)`, `legQ = ln(H/L)/q`,
`resolved = (price(1/2 + κ/2) − price(1/2 − κ/2)) ≥ 16·mintick`. A frame is active
from `kBar` until the next frame's `kBar`. One active frame at a time.

**Tally (engine).** Per J-W10 and §2. Count a pivot once, on its knowledge bar, in the
frame active at that knowledge bar, only if that frame was already active on the
previous bar (so a frame's own sealing pivot is never counted) and the frame is
resolved. `PH` uses `high[1]`, `PL` uses `low[1]`. Keep `N` and four observed counters
as running totals over the whole chart history for the selected tier.

**Display — active frame (resolved).** Horizontal, from the frame's knowledge bar to
the current bar + 12 bars (room for labels; this is a static level, not a projection
in time). Updated in place each bar, not re-created.

| Element | Draw | Colour (default) | Style |
|---|---|---|---|
| Band | fill between d5 and A4 | amber `#E0A84B`, fill transp 86 | — |
| d5, A4 edges | lines | amber, transp 35 | solid, width 1 |
| TT midline | line | amber, transp 60 | dotted, width 1 |
| P4, P5 | lines | steel `#6FA8DC`, transp 40 | solid, width 1 |
| Rails L, H | lines | grey `#787B86`, transp 55 | dotted, width 1 |
| Decoy bands | fill + edges | grey `#787B86`, fill transp 92, edges transp 70 | dashed, width 1 |
| Fold bands (8va, 8vb) | fill + edges | amber, fill transp 93, edges transp 70 | solid, width 1 |

Labels: `label.style_none`, `size.tiny`, text colour = element colour at transp 20,
placed at current bar + 12, left-aligned text. Texts: `A4 <pct>`, `d5 <pct>`, `TT`,
`P5 <pct>`, `P4 <pct>`, `H`, `L`, `DCY`, `8va`, `8vb`, where `<pct>` is `u·100` to two
decimals computed at runtime (e.g. the A4 label reads `A4 50.98`). Tooltip = price to
mintick. One anchor label at each frame endpoint (tiny, grey): `<Tier> low` / `<Tier>
high`, tooltip = price.

**Display — active frame (below resolution).** Rails and anchor labels only.

**Display — past frames.** When a frame is replaced, delete its lines, labels, decoys
and folds; keep one box for its band from its `kBar` to the replacing frame's `kBar`:
amber fill transp 92, border amber transp 75, width 1. (Unresolved past frames keep
nothing.) Toggle `Show past frames`, default true.

**Inputs (groups in this order).**
`01 Frame`: tier (three options above), show past frames, show anchor labels.
`02 Levels`: show P4/P5, show TT midline, show octave folds, show rails, show labels.
`03 Decoy`: show decoy (default true).
`04 Table`: show table (default true).
`05 Colours`: band, harmonic (P4/P5), decoy, rail.
All toggles default true.

**Table (top right, `size.small`, dark translucent background, grey text; values white;
two columns unless noted).**

1. Header, merged: `ULF Wolf · v0.1.0`
2. `Tier` | e.g. `Limma · structural`
3. `Frame` | `<L> – <H> ▲` or `▼` (leg direction), prices to mintick
4. `Leg` | `<legQ to 2 dp> q`
5. `Band` | `<d5 price> – <A4 price> · <width in ticks, integer> t`
6. `u` | `<u·100 to 2 dp> %`
7. `χ` | signed, 2 dp, suffix ` c` (e.g. `+3.71 c`)
8. `State` | `In band` (amber) / `Above band` / `Below band`
9. Sub-header, merged: `Pivots · obs / exp (N = <N>)`
10. `Wolf edges` | `<obs> / <exp to 1 dp>`
11. `Wolf mid` | same
12. `Decoy edges` | same
13. `Decoy mid` | same
14. Footer, merged: `Exploratory · Grade C · level overlay, not a signal` — exact text.

Before the first frame: rows 3–8 show `—` and State reads `Awaiting first <tier> frame`.
Active frame below resolution: rows 5–8 show `—` and State reads `Below resolution`.

### P1.5 Verification

Run: `python3 wolf/tools/twin.py` (no network, deterministic). It regenerates
`checks.json` and the three shots.

**Twin tape.** `random.seed(7)`, `N = 6000` bars of 15m, start price `20000`,
`mintick = 0.25`, `sig = 0.03/sqrt(96)`; per bar:
`o = p; p *= exp(gauss(0, sig)); h = max(o, p)*exp(abs(gauss(0, sig*.4)));
l = min(o, p)*exp(-abs(gauss(0, sig*.4)))`; round o/h/l/c to mintick, keeping
`h ≥ max(o,c)`, `l ≤ min(o,c)`.

**Shots (matplotlib, TradingView-dark look: bg `#131722`, up `#26a69a`, down
`#ef5350`, grid barely visible).**
- `01_overview.png` (1600×900): Limma tier, the last ~900 bars, candles, past-frame
  band boxes, the active frame with the full level set, decoys, folds, labels.
- `02_band_closeup.png` (1600×900): the frame with the most bars inside its band, ~160
  bars wide, vertical span about ±6κ around TT; candles clearly readable through the
  fill; edges, midline and labels legible.
- `03_table.png`: the table as an image with real values from the twin's last bar.

Iterate at least three times on 01 and 02 against that reference look, logging each
pass (what was wrong, what changed) in `wolf/scratch/iterations.md`. Pass bar: at a
glance the amber band reads as the one important object; P4/P5 are quieter; decoys are
visible only if you look for them; candles are never obscured; no label overlaps
another.

**checks.json — every value must be `true`.**

```json
{
  "kappa_exact": "κ equals log2(Fraction(3**12, 2**19)) to 1e-12",
  "edges_are_six_fifths": "frac(6f) = 1/2+κ/2 and frac(−6f) = 1/2−κ/2 to 1e-12",
  "level_set_flip_invariant": "level set maps to itself under u → 1−u",
  "decoy_clear_of_chain": "no chain node k=−6..6 inside either decoy band",
  "zones_disjoint": "all tally zones pairwise disjoint",
  "fsm_legs_meet_quantum": "every frame has ln(H/L) ≥ q",
  "fsm_frames_alternate": "consecutive frames have opposite dir",
  "fsm_causal": "for every frame, rerunning the FSM on the tape truncated at kBar reproduces that frame exactly, and kBar > barS",
  "frames_frozen": "L and H of a frame are identical on every bar it is active",
  "tally_no_self_count": "no frame's sealing pivot is counted in its own tally",
  "tally_expected_consistent": "expected = N × width for all four classes",
  "tiers_all_run": "Comma, Limma and Tone tiers each produce at least one frame or report zero cleanly",
  "pine_version_6": "first code line is //@version=6",
  "pine_no_lookahead": "no request.security, lookahead, or negative offset",
  "pine_no_typed_constants": "no numeric literal in the .pine matches a level, ratio or comma value (0.0195, 0.4902, 0.5097, 0.4150, 0.5849, 1.0136, 0.1534, 0.8465, 0.3465)",
  "pine_plot_budget": "plot/fill/hline count ≤ 64 (counting non-constant-colour plots twice)",
  "pine_footer_exact": "footer string present exactly",
  "pine_engine_display_split": "ENGINE section contains no line/box/label/table calls"
}
```

Each key's value in the real file is a boolean; add a sibling object `"detail"` with
the measured numbers behind each check.

### P1.6 Report format (fixed for every agent on this project)

```
STATUS: BUILT | BLOCKED
FILES: <path> <sha256 first 12> <lines>   (one per file)
CHECKS: <n true>/<n total>; list any false with the measured value
SHOTS: <paths>
ITERATIONS: <count on 01>, <count on 02>; one line each on what changed
JUDGMENTS I MADE: numbered, each one sentence (things the brief did not decide)
UNCONFIRMED PINE POINTS: numbered (things only a TradingView compile can settle)
VERIFIED vs BELIEVED: two short lists
```

---

## P1-F1 · Fix brief (supersedes the listed parts of §1, §2 and P1)

Raised by Claude's review of the first build, 2026-11-28. No market data had been
looked at; the evidence is the twin on seeded noise. Version stays v0.1.0 (the first
build never shipped). Edit the existing files in place.

### Why

1. **Frozen frames leave price behind.** On the twin, 10 of 25 Limma frames never had
   a close within ±6κ of TT, and the last bar sat 0.84 octave below its frame. A band
   that is usually nowhere near price is not a usable observer. Root cause: J-W4.
2. **The decoy was not a neutral control.** Over 40 noise seeds the Limma tally gave
   wolf edges 0.85 vs decoy edges 1.15 (obs/exp). Pivots pile up near the rails, and
   the decoy sat near the rails. Root cause: J-W6 placement.
3. **Eye pass.** P4/P5 read as loud as the band edges. The blank-line label padding is
   a hack that TradingView may trim.

### Amended decisions

- **J-W4′ · The frame is the live leg.** A frame runs from the leg origin `anc` to the
  leg's running extreme `ext`. A new frame *version* is created (a) when a leg is born
  (the seal, as before) and (b) every time `ext` moves to a new confirmed extreme
  pivot. Each version is its own frame record with its own `kBar`; within a version
  `L`, `H` never change. The active frame is the latest version. Replaces J-W4.
- **J-W6′ · Local decoy.** Two decoy bands of width `κ` centred at
  `u = 1/2 ± (κ/4 + f/2 − 1/4)`, i.e. midway between the band edge and P5 (and its
  mirror between the band and P4). Still off the 13-node chain. Replaces J-W6.
  The decoy is always tallied. `Show decoy` now defaults to **false**. When shown, its
  `DCY` label sits at the LEFT end of the band (the version's `kBar`), not in the
  right-hand label column.
- **J-W7 withdrawn · No octave folds.** With a live frame, price leaves the octave for
  at most the bar or two before a new extreme confirms. Remove the fold bands, the
  `8va` / `8vb` labels and the `Show octave folds` input.
- **J-W15 · Quieter harmonics.** P4/P5 lines at transp 60 (was 40).
- **J-W16 · Labels without padding tricks.** No blank-line padding. A4 and P5 use
  `label.style_label_lower_left` (text sits above its line), d5 and P4 use
  `label.style_label_upper_left` (text below its line), TT, H, L use
  `label.style_label_left`. All with a fully transparent body.

### Consequences to carry through (agent: apply all)

- FSM: unchanged transitions. Emit a frame version on seal and on every `ext` move.
- Tally: a pivot is counted in the version that was active on the previous bar, never
  on a bar where any new version is created, and only if `0 ≤ u < 1` in that version.
  Zones for the decoy use the new centres. Widths and τ are unchanged.
- Display: past versions keep their band box from their `kBar` to the superseding
  version's `kBar` (same style as before). The active version's lines start at its own
  `kBar`. Anchor labels sit at the active version's two endpoints.
- Table: unchanged rows. `Leg` shows the live version's `legQ`.
- §2 pre-registration: H1 and H2 stand, with the J-W6′ decoy. Record in the Pine
  header comment that the decoy was moved after a noise-only calibration, before any
  market data.
- Checks: replace `fsm_frames_alternate` with `fsm_legs_alternate` (consecutive legs
  opposite; versions within a leg share `anc` and `dir`); `decoy_clear_of_chain` uses
  the new centres and also requires the decoy zones disjoint from the wolf zones and
  from P4/P5; keep every other check. Add:
  - `no_fold_objects`: the .pine contains no `8va`, `8vb` or fold input.
  - `null_bias_small`: over seeds 100…139 on the same tape generator, pooled obs/exp
    for wolf edges and for decoy edges differ by ≤ 0.10, at Limma and at Comma.
    **If this is false, report the numbers. Do not move, resize or tune anything to
    make it pass.** Put the pooled ratios for all four classes and both tiers in
    `detail`.
  - Typed-constant scan: add the new decoy centres' leading digits.
- Shots: regenerate all three. Same pass bar as P1.5, plus: in 01 the active frame must
  visibly span the current leg; with `Show decoy` at its default (false) the level
  stack reads cleanly. Render 02 with the decoy ON so the control can be seen once.
  Iterate at least three times on 01 and 02; append to `wolf/scratch/iterations.md`.

Hard rules and report format: P1.3 and P1.6, unchanged. The tree is dirty with your own
first build; build on top of it.
