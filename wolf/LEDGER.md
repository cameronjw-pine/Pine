# ULF Wolf — LEDGER (running list)

Authority for decisions and briefs: `wolf/PLAN.md`.

## Open
- TradingView compile and runtime check of v0.1.0 (Cameron). 15 unconfirmed Pine points are listed in the agent report; the main ones: corner label styles, realtime rollback of drawings, object-cap eviction at Comma tier.
- Eye pass on a real chart (Cameron + Claude).
- Table shows obs / uniform-expected, but on noise all four classes read low (about 0.55 at Limma, 0.82 at Comma) because pivots are thin mid-frame. Only wolf-vs-decoy carries meaning. Candidate for v0.1.1: show the wolf / decoy ratio instead.
- Folds withdrawn, yet closes sit outside the live octave 6.5% of bars at Limma (18.8% at Comma) on the twin. Revisit if it matters on real charts.
- Active version's lines restart at each new extreme, so they are short stubs right after one. Deliberate (no hindsight drawing); revisit after the eye pass.

## Agreed
- Build the comma band ("wolf"), not a fifths ladder (Cameron: "proceed", 2026-11-28).
- J-W1 … J-W14 as written in PLAN §1.
- Pre-registration in PLAN §2 (H1, H2, τ = κ/8, decoy at 1/2 ± ln2/2) fixed before
  any chart was looked at.

## Changed from the first sketch
- "Switch off at comma tier" replaced by the resolution guard J-W8 (16 ticks). The
  tier rule was a guess about frame sizes; the guard is the actual constraint.
- Time version dropped (J-W13): the Time Circle already carries the noon comma
  envelope.

## Findings from the twin (noise only, Grade A as arithmetic, says nothing about markets)
- Frozen frames: 10 of 25 Limma frames never had a close within ±6κ of TT.
- First decoy (1/2 ± ln2/2) biased under the null: Limma wolf edges 0.85 vs decoy edges 1.15 over 40 seeds.
- Limma band (72 ticks) is about a quarter of the median 15m bar range on the twin tape: the band is narrower than a bar on coarse charts.

## Not verified
- Frame equality with the Navigator / Comma Cycles FSM (source not in this repo).
- Any market relevance. Grade C.

## Done
- P1 + P1-F1 · v0.1.0 BUILT (not compiled). Twin 20/20 checks, deterministic. Noise calibration, seeds 100-139: wolf-edge vs decoy-edge obs/exp differ by 0.032 (Limma) and 0.020 (Comma). Commit: see git log for "wolf: v0.1.0 build".
