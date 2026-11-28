# P1 · exact-edit plan (builder's own, written before any code)

Recon: read `wolf/PLAN.md`, `wolf/LEDGER.md`, `indicators/HarmonicTimeCircle.pine`
(style reference only). Repo is on `claude/ulf-wolf-v0-1`, `wolf/` untracked, the four
subfolders exist and are empty. python3 + numpy 2.5 + matplotlib 3.11 present.
Pine cannot be compiled here.

## Files (all CREATE, nothing else touched)

1. `wolf/tools/twin.py`
2. `wolf/src/ULF_Wolf_v0_1_0.pine`
3. `wolf/tools/checks.json` (written by twin.py)
4. `wolf/shots/01_overview.png`, `02_band_closeup.png`, `03_table.png` (written by twin.py)
5. `wolf/scratch/edit_plan.md` (this), `wolf/scratch/iterations.md`

## twin.py layout

- `ENGINE` block (no matplotlib): constants from `math.log` only; `Pivot`, `Frame`
  records; `Engine.step(i)` = one confirmed bar: strict pivots on `i-1`, ordering rule,
  FSM (init / running), seal, then tally. `run(tape, tier, upto)` returns frames,
  per-bar active-frame snapshot `(id, L, H)`, tally counters, counted-pivot log.
- `TAPE`: exactly the P1.5 recipe (seed 7, 6000 bars, 20000, mintick 0.25).
- `DISPLAY MODEL`: pure function "what Pine has on the chart as of bar T": past boxes
  (resolved frames, `kBar → next kBar`), active-frame level list with the P1.4 colours,
  styles, transparencies, label texts; table rows as strings (same formatting as Pine).
- `RENDER`: matplotlib, TradingView-dark; `01` (Limma, last 900 bars, as of last bar),
  `02` (frame with most closes in band, as-of snapshot, 148 candles + 12 label bars,
  y = price(1/2 ± 6κ)), `03` (table at last bar).
- `CHECKS`: the 18 keys of P1.5, booleans, plus `"detail"` sibling. Pine checks are
  static text scans of the .pine file. Exit code 1 if any false.

## Pine layout

```
//@version=6
// header block (name, version, grade line, J-W1..J-W14 one line each)
indicator(...)                      exactly as P1.4
// ══ ENGINE ══
//   E0 tier input (only engine input; first input so group "01 Frame" order holds)
//   E1 constants (math.log only)
//   E2 types: Pivot, Frame, Fsm, Tally
//   E3 coordinate map f_price / f_u
//   E4 FSM functions (mutate fields of the var Fsm object)
//   E5 per-bar: strict pivots, ordering, FSM, tally  — all under barstate.isconfirmed
//   E6 engine outputs: active frame, frame count, live u / χ / state, expected counts
// ══ DISPLAY ══
//   D0 display inputs (rest of 01, 02, 03, 04, 05)
//   D1 display constants (transparencies, pad 12, back-guard, table colours)
//   D2 helpers (make-or-move line / label, table rows)
//   D3 frame change: past box for the retired frame, delete its objects
//   D4 barstate.islast: make-or-move the active set (lines, linefills, labels)
//   D5 barstate.islast: table
```

Mechanics decided here (brief is silent):
- fills on the active frame are `linefill` between the two edge lines (moves with the
  lines, no extra updates); past frames are one `box` each.
- active objects live in `var` handles; created lazily on `barstate.islast`, moved with
  `set_*`; frame change (checked every bar, cheap) deletes them and writes the past box.
  So history costs one box per frame and nothing else.
- engine state lives in fields of `var` UDT objects so functions can advance it.
- left x of anything is clamped to `bar_index − 9000` (bar_index drawing back-limit).

## Order of work

1. twin engine + tape + math checks → run.
2. Pine file → static checks.
3. renders; iterate ≥ 3 passes on 01 and 02; log in `iterations.md`.
4. report in P1.6 format.

---

# P1-F1 · fix pass, exact-edit plan (written before the fix edits)

Source: PLAN.md section "P1-F1 · Fix brief". Same files, edited in place. v0.1.0 stays.

Engine (twin.py and .pine, same change in both):
- `seal` becomes `emit`: one new frame version (anc → ext, own kBar) when a leg is born
  AND on every move of `ext`. Transitions untouched. Twin keeps a leg number per
  version in its audit trail only (the Pine frame record is unchanged).
- `D_DECOY = κ/4 + f/2 − 1/4`; fold coordinates deleted. Tally code unchanged (its rule
  "frame already active on the previous bar" already means "no count on a bar where a
  version is made").

Display:
- Pine: remove fold input / colours / bands / labels; `Show decoy` default false; P4/P5
  transp 60; labels by style (lower_left above, upper_left below, left on the line),
  transparent bodies, no blank-line padding; DCY pinned at the left end of its band;
  endpoint labels at the active version's two pivots.
- Twin display model mirrors that; renders take a `show_decoy` flag (01 off, 02 on).

Checks: `fsm_frames_alternate` → `fsm_legs_alternate`; `decoy_clear_of_chain` extended
(new centres, zones disjoint from wolf zones and from P4/P5); add `no_fold_objects`,
`null_bias_small` (seeds 100…139, report-only, nothing tuned to it); typed-constant
scan gets the new decoy digits; `fsm_causal` now reruns on a physically truncated tape.
Extra measured numbers go under `detail._live_frame`.
