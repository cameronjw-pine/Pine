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

## In progress

- **B1 · v1.8 display-layer release** (brief in `PLAN.md`). Mono lines approved by Cameron 2026-11-30. Signal set frozen to v1.7.

## Done

| Item | Commit |
|---|---|
| v1.7 baseline added to the repo as supplied | see `git log -- indicators/XR-AD.pine` (first commit) |
| Plan and running list created | same branch, second commit |

## Verification still owed (cannot be done off TradingView)

- Compile v1.8 in the Pine editor.
- Two screenshots on a Daily chart with real gaps (an index future or a stock): `xr-ad-v18-pane.png` (pane + HUD, at least one ACC or DST, one SMT, one PRO visible) and `xr-ad-v18-chart.png` (price chart showing a live ladder at the right edge with a ghosted opposing frame).
- Signal parity: same symbol and settings, v1.7 and v1.8 side by side, same markers on the same bars.
