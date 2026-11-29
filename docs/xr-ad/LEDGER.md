# XR-AD — running list

Authority for what is open, agreed and done on `indicators/XR-AD.pine`.
Briefs live in `PLAN.md`. Grades: A = proven (algebra or direct reading of the code), B = read but not run, C = conjecture.
Nothing here has been compiled or run on TradingView unless a line says so. No corpus claim has been checked against transcripts.

## Open — needs Cameron's call (each changes which signals fire or which frames build)

- **O1 · Display mode changes the signal set.** SM-stream pivots are taken on the normalised series (`sigSM`), so Raw / Z-Score / Window % produce different SMT and PRO signals, hence different B qualification and frames. No SMT/PRO can exist for the first `normLen` bars. Breaks engine/display separation. Proposal: pivot on raw `smLine` always. Grade B.
- **O2 · Degeneracy gate is open during warm-up.** `degPct` is `na` until `degLen` bars exist, so `degenerate` is false and signals pass ungated on dead frames for the first 200 bars. Proposal: treat warm-up as not ready. Grade B.
- **O3 · B evidence is read once.** Qualification and caution are evaluated at build. When `pivS > pivX`, an SMT or PRO that confirms later inside the window is ignored. Proposal: re-evaluate the live frame when a signal confirms inside its window. Grade B.
- **O4 · Qualified B need not be the interior extreme.** Price can trade beyond a DST- or SMT-qualified B before C. v1.8 discloses this in the B tooltip only. Policy question: allow, flag harder, or refuse. Grade A that it can happen.
- **O5 · Frames have no lifecycle.** A frame lives until replaced; nothing invalidates it and reached levels are not marked. Proposal for v1.9: body-based invalidation and level-reached state, preregistered before looking at outcomes. Grade A that it is absent.
- **O6 · Daily mandate versus the gate.** The gate admits weekly and monthly, where the RT line is a different object (weekend gap only). Alternative: build both lines from a daily feed regardless of chart timeframe. Needs a transcript check first. Grade C.
- **O7 · DST and SMT ▼ are one evidence family.** `SM + RT = close − first open` exactly (Grade A). So when both pivot bars close up, DST (ΔPX > 0, ΔSM < 0) forces ΔRT > 0: the SMT ▼ inequality sampled at price pivots. They should not be scored as independent confirmations; on a degenerate frame XRAY can fire only from body-versus-close artefacts (Grade B). Question: does the B hierarchy wording need to say this.
- **O8 · SMT samples the RT line at SM pivots**, not at RT's own pivots. Disclosed simplification or something to change. Grade A that it does.
- **O9 · Dynamic `alert()` payloads** (class, deltas, A/B/C, levels, provenance) alongside the fixed `alertcondition` set.
- **O10 · Bar store is a shifting FIFO, not a ring.** Five `array.shift` calls per bar once full. Performance only.

## Agreed — decided, not yet built

- none

## Built — awaiting verification on TradingView

- **B1 · v1.8 display-layer release** — commit `9fefb15`. Mono lines approved by Cameron 2026-11-30. Signal set frozen to v1.7.
  - Builder's structural checks: all pass (engine sections ②, ③, ③b, ③c, ④ byte-identical to v1.7; 16 classifier / frame-validity / regime sentinel lines intact; input order preserved; alert titles unchanged; drawing budget within 500).
  - Independent audit R1 (read the whole file, no access to the builder's notes): 0 blockers, 0 majors, 1 minor (plot order, fixed), engine freeze holds. The audit predates fix round 1; the lead read the three blocks that round touched (`f_buildExt` B search and tooltip, pin, focus).
  - No Pine parser could be installed, so no tool has syntax-checked the file.

### Verification owed (cannot be done off TradingView)

1. Compile v1.8 in the Pine editor; send any error text verbatim.
2. Two screenshots on a Daily chart with real gaps (an index future or a stock):
   - `xr-ad-v18-pane.png` — pane and HUD, with at least one ACC or DST, one SMT and one PRO visible.
   - `xr-ad-v18-chart.png` — price chart with a live ladder at the right edge and, if present, a ghosted opposing frame.
3. Signal parity: same symbol and settings, v1.7 and v1.8 side by side, same markers on the same bars.

### Pine behaviour relied on but not confirmed in the manual (Grade B)

- A label body set to `color.new(c, 100)` is invisible while its text and tooltip behave normally.
- Plots stack in call order, last call on top.
- Inputs sharing a `group` string are gathered under one header even when declared apart (`hudMode` is declared after the group ⑦ inputs).
- `color.new` replaces, rather than compounds, existing transparency.
- Whether `line.set_x2` re-validates an untouched `x1` more than 10,000 bars back. Guarded anyway: the last-bar pin skips level lines once C is more than 9,000 bars back. Accepted side effect: on such a frame with "Extend levels right" off, lines stay where built while ratio labels sit at the right edge.

## Done

| Item | Commit |
|---|---|
| v1.7 baseline added to the repo as supplied | `e1a8a03` |
| Plan and running list created | `9778683` |
| v1.8 display-layer release built (B1 + addendum) | `9fefb15` |

## Decisions log

- 2026-11-30 · Release split: v1.8 is display layer plus fixes that cannot change the signal set; engine changes wait in Open. (lead)
- 2026-11-30 · Mono lines; colour means verdict only. (Cameron approved)
- 2026-11-30 · Plot order changed so the hero line draws last; saved style overrides need a reset after updating. (lead)
- 2026-11-30 · B tooltip compares B with the interior extreme in B's own geometry. (lead)
- 2026-11-30 · Legacy spread fill kept as opt-in, default off; it draws above the lines when on. (lead)
