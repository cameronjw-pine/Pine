# XR-AD — running list

Authority for what is open, agreed and done on `indicators/XR-AD.pine`.
Briefs live in `PLAN.md`. Grades: A = proven (algebra, direct reading of the code, or observed on TradingView), B = read but not run, C = conjecture.
No corpus claim has been checked against transcripts.

## Current state

- `indicators/XR-AD.pine` is **v1.8.1** (`fc870ea`). Not yet compiled.
- **v1.8** (`9fefb15`) compiled on TradingView (Cameron, 2026-12-02). Its runtime behaviour and look are still unobserved.

## Open — needs Cameron's call (each changes which signals fire or which frames build)

- **O1 · Display mode changes the signal set.** SM-stream pivots are taken on the normalised series (`sigSM`), so Raw / Z-Score / Window % produce different SMT and PRO signals, hence different B qualification and frames. No SMT/PRO can exist for the first `normLen` bars. Breaks engine/display separation. Proposal: pivot on raw `smLine` always. Grade B.
- **O3 · B evidence is read once.** Qualification and caution are evaluated at build. When `pivS > pivX`, an SMT or PRO that confirms later inside the window is ignored. Proposal: re-evaluate the live frame when a signal confirms inside its window. Grade B.
- **O4 · Qualified B need not be the interior extreme.** Price can trade beyond a DST- or SMT-qualified B before C. Disclosed in the B tooltip since v1.8. Policy question: allow, flag harder, or refuse. Grade A that it can happen.
- **O5 · Frames have no lifecycle.** A frame lives until replaced; nothing invalidates it and reached levels are not marked. Proposal for v1.9: body-based invalidation and level-reached state, preregistered before looking at outcomes. Grade A that it is absent.
- **O6 · Daily mandate versus the gate.** The gate admits weekly and monthly, where the RT line is a different object (weekend gap only). Alternative: build both lines from a daily feed regardless of chart timeframe. Needs a transcript check first. Grade C.
- **O7 · DST and SMT ▼ are one evidence family.** `SM + RT = close − first open` exactly (Grade A). So when both pivot bars close up, DST (ΔPX > 0, ΔSM < 0) forces ΔRT > 0: the SMT ▼ inequality sampled at price pivots. They should not be scored as independent confirmations; on a degenerate frame XRAY can fire only from body-versus-close artefacts (Grade B). Question: does the B hierarchy wording need to say this.
- **O8 · SMT samples the RT line at SM pivots**, not at RT's own pivots. Disclosed simplification or something to change. Grade A that it does.
- **O9 · Dynamic `alert()` payloads** (class, deltas, A/B/C, levels, provenance) alongside the fixed `alertcondition` set.
- **O10 · Bar store is a shifting FIFO, not a ring.** Five `array.shift` calls per bar once full. Performance only.
- **O11 · Strict C validity excludes back-to-back divergences.** ACC needs a lower low than the previous pivot low. If ACC₂ is the very next pivot low after ACC₁, then C < A, and Strict (C inside A→B) refuses the frame; the same holds mirrored for DST. Under the Strict default a frame builds only when a higher, non-divergent pivot sits between A and C. "Allow sweep" admits the sweep-of-A case. Which is the default is a doctrine call. Grade A for the geometry. Lead's lean: the sweep is the canonical case, so test both as preregistered policies rather than argue it.
- **O12 · Bear side is not the mirror of the bull side.** Two places. (a) Qualification: DST inside a bull window qualifies B, but ACC inside a bear window is treated as contradicting the frame and never qualifies B. (b) Caution: PRO ▲ cautions a bull frame; nothing cautions a bear frame except ACC, so PRO ▼ inside a bear window is silent. v1.7's changelog states (a) as deliberate without a reason. Either there is a source for the asymmetry or the mirror rule applies (ACC qualifies bear B; PRO ▼ cautions it). Grade A that the asymmetry exists; the right answer is Grade C until checked against transcripts.
- **O13 · Flow threshold ignores span.** `minFlowSd` compares a multi-bar ΔSM with the one-bar σ of the SM step. Under a random-walk assumption ΔSM scales with √span, so a fixed multiple is stricter on short spans and looser on long ones. Off by default (0). Option: threshold × √span. Grade A for the statistics under that assumption.

## Feature request 2026-12-02 (Cameron) and how it was read

Asked for: body/wick choice "for SMT"; a higher timeframe than the chart that overlays correctly; better visuals; a custom range (CBDR, Flout, manual session) in place of the daily candle.

- **Q1 · "Bodies or wicks for SMT" — reading taken, unconfirmed.** The SM and RT lines have no wicks, so this was read as the price side of ACC / DST (price pivots on bodies or on highs/lows). Built in B3 as an input, default Bodies. If he meant a two-symbol SMT or the B coordinate (`chWick` already exists), this input is wrong and comes out.
- **Q2 · Custom range semantics — unanswered, not built.** Proposed reading: the range is the candle. SM step = range open → range close; RT step = previous range close → this range open. Hours to confirm, not checked against transcripts: CBDR 14:00–20:00 New York, Flout 15:00–00:00 New York. Concern to raise: a quiet range carries little of the day's variance, so the SM line goes nearly flat and RT ≈ price, which is the degenerate frame in mirror image; a variance-share gate would be needed.
- **Q3 · "Improve the visuals" — blocked on evidence.** No render of v1.8 has been seen by the lead. Aesthetic changes wait for the two screenshots or a statement of what looks wrong.

## Agreed — decided, not yet built

- **B4 · Custom range feed** (after B3 compiles and Q2 is answered). Mechanism to settle then: daily engine context with range values from lower-timeframe intrabars, if nested requests are confirmed; otherwise an event-driven feed.

## In progress

- **B3 · v2.0 engine/display split, engine timeframe, price-pivot source** (brief in `PLAN.md`). Engine logic frozen to v1.8.1; one `request.security` bridge; display draws by time. Parity target: blank engine timeframe + Bodies = v1.8.1.

## Built — awaiting verification on TradingView

- **B1 · v1.8 display-layer release** — `9fefb15`. Mono lines approved by Cameron 2026-11-30. Signal set frozen to v1.7. Compiled (Grade A). Independent audit R1: 0 blockers, 0 majors, engine freeze holds.
- **B2 · v1.8.1 correctness release** — `fc870ea`. From an external review of v1.7 (table below). Everything outside six authorised edits is byte-identical to the compiled v1.8. Independent audit R2 of the diff: 0 blockers, 0 majors, 0 unauthorised changes.
  - Engine changes, disclosed: (1) O2 closed — the degeneracy estimate is armed from bar 20 on the gaps seen so far; unknown before that and gated under Enforce; identical to v1.8 from bar `degLen − 1` (arithmetic simulated in Python, 216 random series, exact match; not a test of Pine's `math.sum`). (2) Bar store is `CH_MAX_SPAN + 110` bars, so A is still stored when pivot strength exceeds 49.
  - Residual of (1), found by the audit: under Enforce, a signal v1.8 could commit in the first 20 bars of loaded history is no longer committed; its A anchor, history entry or regime spell could have outlasted warm-up in v1.8. Rare and far back in history. Parity with v1.7/v1.8 is therefore "identical except possibly downstream of the first 20 bars".
  - Judgements made by the lead: 20-bar floor (`DEG_MIN`, equal to the `degLen` input minimum); "unknown" treated as not ready rather than as healthy; Cameron's bug list taken as sign-off for the two engine edits (he can reverse it).
  - New Pine constructs not present in the compiled v1.8, so its compile is no precedent: a parameterless function, a `while` loop, an array of a user-defined type with `shift` / `last`, `ta.cum`, a history offset of up to 1000 bars.

### External review of v1.7 — where each item landed

| # | Item | Status |
|---|---|---|
| 1 | `table.merge_cells` on every realtime tick | Call removed in v1.8.1 (Full HUD drops its title row). Crash unconfirmed: not found stated in the docs; Cameron has not seen it on v1.7. |
| 2 | Dropped alerts on dual-stream bars | Fixed in v1.8 (`bullSig` / `bearSig`). |
| 3 | Bar store too small for high `pivX` | Fixed in v1.8.1. Grade A arithmetic: span + pivX can reach 1000 against a 950-bar store. |
| 4 | `degPct` NaN / gate blind in warm-up | Fixed in v1.8.1 (was O2). |
| 5 | "wick" tooltip on a DST-qualified B | Fixed in v1.8. |
| 6 | `na` marker objects in warm-up | Fixed in v1.8.1 (`f_label` guard). |
| 7 | Label/line pool imbalance | Diamonds removed in v1.8; per-signal bundle pool in v1.8.1. |
| 8 | Strict C versus consecutive pivots | O11. |
| 9 | Caution asymmetry | O12 (wider than the review states). |
| 10 | Multi-bar ΔSM versus one-bar σ | O13. |
| 11 | `max_bars_back` headroom | 1200 in v1.8.1. Need unconfirmed (Grade C); harmless. |

### Verification owed (cannot be done off TradingView)

1. Compile **v1.8.1** in the Pine editor; send any error text verbatim.
2. Two screenshots on a Daily chart with real gaps (an index future or a stock):
   - `xr-ad-v18-pane.png` — pane and HUD, with at least one ACC or DST, one SMT and one PRO visible.
   - `xr-ad-v18-chart.png` — price chart with a live ladder at the right edge and, if present, a ghosted opposing frame.
3. Signal parity: same symbol and settings, v1.7 beside v1.8.1, same markers on the same bars (see the residual above for the one permitted difference).
4. Leave the Full HUD on a live chart through a few ticks: no runtime error.

### Pine behaviour relied on but not confirmed in the manual (Grade B)

- A label body set to `color.new(c, 100)` is invisible while its text and tooltip behave normally.
- Plots stack in call order, last call on top.
- Inputs sharing a `group` string are gathered under one header even when declared apart (`hudMode` is declared after the group ⑦ inputs).
- `color.new` replaces, rather than compounds, existing transparency.
- Whether `line.set_x2` re-validates an untouched `x1` more than 10,000 bars back. Guarded anyway: the last-bar pin skips level lines once C is more than 9,000 bars back. Accepted side effect: on such a frame with "Extend levels right" off, lines stay where built while ratio labels sit at the right edge.
- A function ending in a `while` loop can be called as a bare statement; `array.shift` returns the removed object; `ta.cum` starts at the first bar; a history offset reaching before the first bar gives `na`.

## Done

| Item | Commit |
|---|---|
| v1.7 baseline added to the repo as supplied | `e1a8a03` |
| Plan and running list created | `9778683` |
| v1.8 display-layer release built (B1 + addendum) | `9fefb15` |
| B1 build, R1 audit, addendum recorded | `385e843` |
| v1.8.1 correctness release built (B2 + addendum) | `fc870ea` |

## Decisions log

- 2026-11-30 · Release split: v1.8 is display layer plus fixes that cannot change the signal set; engine changes wait in Open. (lead)
- 2026-11-30 · Mono lines; colour means verdict only. (Cameron approved)
- 2026-11-30 · Plot order changed so the hero line draws last; saved style overrides need a reset after updating. (lead)
- 2026-11-30 · B tooltip compares B with the interior extreme in B's own geometry. (lead)
- 2026-11-30 · Legacy spread fill kept as opt-in, default off; it draws above the lines when on. (lead)
- 2026-12-02 · External review triaged: items 1–7 and 11 built or already fixed; 8–10 parked as O11–O13. (lead)
- 2026-12-02 · Items 3 and 4 touch the engine in corner cases; Cameron's bug list taken as the sign-off. (lead, reversible)
- 2026-12-02 · Full HUD loses its title row rather than guarding the merge. (lead)
- 2026-12-02 · Signal drawings pooled per signal, 190 signals, evicted whole. (lead)
