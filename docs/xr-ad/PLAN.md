# XR-AD — plan

Authority file for the ICT X-Ray Accumulation Engine (`indicators/XR-AD.pine`).
`LEDGER.md` in this folder is the running list (open / agreed / done, with commits).
A new session or a new agent starts from these two files and nothing else.

## How work runs

- The lead session decides everything that can vary and writes a brief here.
- Agents do their own recon, write an exact-edit plan to scratch, then build only what the brief decides.
- One writer per file set at a time.
- The lead reviews the report, the checks JSON and the render audit, not the diff.

## Standing rules for every agent

1. Touch only the files the brief says you own. Scratch goes in `/home/claude/scratch/xr-ad/`, never in the repo.
2. Never commit, push, stash, reset, or switch branch. Never rename, move or delete files.
3. Never rename existing identifiers, input variables, plot titles or alert titles unless the brief names the rename.
4. Never invent content: no new signals, thresholds, doctrine, corpus claims, or changelog claims beyond the text the brief supplies.
5. If a brief item is ambiguous or looks wrong, do not guess. Skip that item, record it under `questions`, and finish the rest.
6. Any Pine v6 behaviour you are not certain of: confirm it in the TradingView Pine Script v6 reference or user manual (WebSearch / WebFetch) before relying on it. Anything still unconfirmed goes under `unverified`.
7. The tree may be dirty. Build on top of what is there.
8. Pine cannot be compiled in this environment. Say so; never claim "compiles".

## Fixed report format (every agent, every time)

```
REPORT <brief id>
status: done | partial | blocked
files_changed: <paths>
edit_plan: <scratch path>
checks_json: <scratch path>
render_audit: <scratch path>
deviations_from_brief: <numbered, each with the reason; "none" if none>
unverified: <Pine API facts relied on but not confirmed; "none" if none>
questions: <numbered; "none" if none>
```

No prose outside this format.

---

# Brief B1 — v1.8 display-layer release

## Decision

v1.7 gives every signal the same ink, uses teal/rose for two meanings at once (which line, and which direction), and washes the pane with glow, fill and a regime background. v1.8 rebuilds the display on one rule: **salience never exceeds evidence**. Colour means verdict only.

This release is display layer plus fixes that cannot change which signals fire or which frames build. Everything that would change the signal set is held in `LEDGER.md` under Open.

## Files

- Own: `indicators/XR-AD.pine` (currently the v1.7 baseline, 747 lines).
- Read-only reference: `/home/claude/scratch/xr-ad/XR-AD_v1.7_baseline.pine`.
- Scratch (yours): `/home/claude/scratch/xr-ad/B1-edit-plan.md`, `B1-checks.json`, `B1-render-audit.md`, `B1-check.py`, `B1-passes.md`.

## Engine freeze (hard)

For identical inputs and data, v1.8 must commit the same signals at the same anchors, build the same frames (same A, B, C, leg, level prices, provenance, caution) and produce the same regime series as v1.7.

- Sections ②, ③, ③b, ③c and ④ stay byte-identical to the baseline. A section runs from its banner comment to the next banner comment.
- New per-bar display variables go in a new sub-block `④b` placed immediately after ④.
- Every sentinel line below must appear in v1.8 (whitespace-normalised) exactly as many times as in the baseline:

```
float sigSM = normMode == "Raw" ? smLine : smN
bool engineReady = gateMode == "Warn only" or frameOk
if showSmt and dRT > 0 and dSM < 0 and f_flowOk(dSM) and f_spanOk(a.b, sHi.b)
else if showPro and dRT < 0 and dSM > 0 and f_flowOk(dSM) and f_spanOk(a.b, sHi.b)
if showSmt and dRT < 0 and dSM > 0 and f_flowOk(dSM) and f_spanOk(a.b, sLo.b)
else if showPro and dRT > 0 and dSM < 0 and f_flowOk(dSM) and f_spanOk(a.b, sLo.b)
if dPX > 0 and dSM < 0 and f_pxOk(dPX) and f_flowOk(dSM) and f_spanOk(a.b, xHi.b)
if dPX < 0 and dSM > 0 and f_pxOk(dPX) and f_flowOk(dSM) and f_spanOk(a.b, xLo.b)
bool bOk = not na(bV) and bB > a1.b and bB < a2.b and (prov > 0 or allowUnq)
float leg = bOk ? bV - a1.px : na
bool legOk = bOk and (dir > 0 ? leg > 0 : leg < 0)
? (a2.px < bV and (strictC ? a2.px > a1.px : a2.px >= a1.px - sweepTol * math.abs(leg)))
: (a2.px > bV and (strictC ? a2.px < a1.px : a2.px <= a1.px + sweepTol * math.abs(leg))))
float lv = a2.px + leg * r
int effDir = xrayDir != 0 ? xrayDir : sigDir
if regTimeout > 0 and regime != 0 and not na(regimeBar) and bar_index - regimeBar >= regTimeout
```

(Trailing comments on those lines may be dropped by the normaliser.)

## Input compatibility (hard)

- Every v1.7 input keeps its variable name, type, position in the declaration order, and options. Only the changes listed here are allowed.
- New inputs are declared after the last v1.7 input (`chLblOff`), each with its proper `group`.
- Retitles (title text only):
  - `cSM` → `"Bullish accent (accumulation)"`
  - `cRT` → `"Bearish accent (distribution)"`
  - `chBull` → `"Bull extension (A=ACC₁ · B=counter-swing · C=ACC₂)"`
  - `chBear` → `"Bear extension (A=DST₁ · B=counter-swing · C=DST₂)"`
  - `chLblOff` → `"Right-edge offset (bars)"`
  - `fillOn` → `"Spread fill (legacy)"`, with tooltip `"Legacy. The fill colour shows each line's relative position within its own normalisation window. It is not a verdict and not the raw SM − RT spread."`
- Default changes: `glowOn` → `false`; `fillOn` → `false`; `chLblOff` → `3`; `lblStyleIn` options become `["Ranked", "Chip", "Minimal"]` with default `"Ranked"`.
- New inputs (in this order):
  - `hudMode = input.string("Compact", "HUD detail", options = ["Compact", "Full"], group = G_UI)`
  - `chFocus = input.bool(true, "Ghost the frame opposing the regime", group = G_CH)`

## Visual spec

`cc` = `dir > 0 ? cSM : cRT`. `co` = the opposite accent. All transparencies are the second argument of `color.new`.

### Tokens

| Token | Definition | Role |
|---|---|---|
| `cFg` | `chart.fg_color` | theme foreground |
| `cBg` | `chart.bg_color` | theme background |
| `cHero` | `color.new(cFg, 8)` | SM line in neutral regime |
| `cQuiet` | `color.new(cFg, 62)` | RT line |
| `cHair` | `color.new(cFg, 82)` | equilibrium hairline |
| `cMuted` | `color.new(cFg, 45)` | HUD captions (keep the identifier; it stops being a const hex) |
| `cBody` | `color.new(cFg, 12)` | HUD values (replaces every `color.new(color.white, …)`) |
| `cPanel` | `color.new(cBg, 20)` | HUD background (replaces `#0d1418`) |
| `cInk` | unchanged `#0b1215` | text on accent chips |

`smCol = regime == 1 ? cSM : regime == -1 ? cRT : cHero`

### Pane plots — exactly these, in this order (first is drawn underneath)

| # | Title (unchanged) | Series | Colour | Width |
|---|---|---|---|---|
| 1 | `"Equilibrium"` | Raw → `na`; Window % → `50.0`; Z-Score → `0.0` | `cHair` | 1 |
| 2 | `"RT glow"` | `glowOn ? rtN : na` | `color.new(cFg, 90)` | 4 |
| 3 | `"SM glow"` | `glowOn ? smN : na` | `color.new(smCol, 84)` | 5 |
| 4 | `"Textbook Williams A/D"` | `showWad ? wadN : na` | `cWad` | 1 |
| 5 | `"Retail Line (prior close → open)"` | `rtN` | `cQuiet` | 1 |
| 6 | `"Smart-Money Line (open → close)"` | `smN` | `smCol` | 2 |

- `fill` between the SM and RT plots stays, gated by `fillOn`, v1.7 colours.
- The regime `bgcolor(...)` call is removed. No `bgcolor` anywhere.
- `editable = false` stays on Equilibrium and the two glow plots.

### Pane signal markers (`f_label`)

Label style rule for every row: pivot high → `label.style_label_down`; pivot low → `label.style_label_up`. Tooltip text unchanged except the formatter fix below.

Mode `"Ranked"`:

| Class | Text | Body colour | Text colour | Size |
|---|---|---|---|---|
| XRAY (ACC / DST) | `"ACC"` / `"DST"` | `color.new(cc, 0)` | `cInk` | `lblSz` |
| SMT | `dir > 0 ? "▲" : "▼"` | `color.new(cc, 100)` | `color.new(cc, 0)` | `lblSz` |
| PRO | `"•"` | `color.new(cc, 100)` | `color.new(cc, 35)` | `lblSz` |

Modes `"Chip"` and `"Minimal"`: render exactly as v1.7 did for every class.

`f_label` needs to know the class. Add a rank parameter (0 = XRAY, 1 = SMT, 2 = PRO) to `f_label`, `f_chart` and `f_connS`.

### Connectors (when `drawConn`), all label modes

| Stream | Leg | Where | Colour | Width | Style |
|---|---|---|---|---|---|
| X | price leg | chart (`force_overlay`) | `color.new(cc, 15)` | 1 | solid |
| X | SM leg | pane | `color.new(cc, 15)` | 1 | solid |
| S, SMT | SM leg | pane | `color.new(cc, 30)` | 1 | solid |
| S, SMT | RT leg | pane | `color.new(cc, 65)` | 1 | dotted |
| S, PRO | SM leg | pane | `color.new(cc, 60)` | 1 | solid |
| S, PRO | RT leg | pane | `color.new(cc, 80)` | 1 | dotted |

No diamond labels on any connector. Keep the v1.7 `na` guards on `y` / `ry`.

### Chart mirror tags (`f_chart`, when `chartTags`), all label modes

Style rule as above; `size.tiny`; `force_overlay = true`; tooltip unchanged.

| Class | Text | Body colour | Text colour |
|---|---|---|---|
| XRAY | `"ACC"` / `"DST"` | `color.new(cc, 100)` | `color.new(cc, 0)` |
| SMT | `dir > 0 ? "▲" : "▼"` | `color.new(cc, 100)` | `color.new(cc, 20)` |
| PRO | `"•"` | `color.new(cc, 100)` | `color.new(cc, 45)` |

### Extension ladder (`f_buildExt` drawing part only)

| Element | Colour | Width | Style |
|---|---|---|---|
| A→B and B→C legs | `color.new(cc, 55)` | 1 | dotted |
| Letters A, C | text `color.new(cc, 30)` | tiny | `label.style_none` |
| Letter B | text `color.new(co, 30)` | tiny | `label.style_none` |
| Level r = 0 | `color.new(cc, 10)` | 1 | solid |
| Level r = 1 | `color.new(cc, 25)` | 1 | solid |
| Every other level | `color.new(cc, 60)` | 1 | dotted |
| Ratio label, r = 0 | text `color.new(cc, 10)` | tiny | `label.style_label_left`, body `color.new(cc, 100)`, `text.align_left` |
| Ratio label, r = 1 | text `color.new(cc, 25)` | tiny | same |
| Ratio label, other | text `color.new(cc, 45)` | tiny | same |
| B marker | `color.new(cau ? color.orange : co, prov > 0 ? 15 : 45)` | tiny | `label.style_diamond` (unchanged) |

- Ratio label text unchanged: ratio `"#.####"`, two spaces, `·`, two spaces, level at `format.mintick`.
- Right-edge pinning: at build, every level line gets `x1 = a2.b`, `x2 = bar_index + chLblOff`; every ratio label gets `x = bar_index + chLblOff`. On every execution where `barstate.islast`, re-pin both frames' level-line `x2` and ratio-label `x` to `bar_index + chLblOff`. `extend` stays governed by `chExtend`.
- Frame focus (when `chFocus`): a frame is ghosted when `regime != 0 and regime != <frame dir>`. Ghost transparency is `math.min(92, T + 45)` where `T` is the element's base transparency from the table; it applies to every line colour, every label text colour, and the B marker colour of that frame. Not ghosted → base values. Re-apply to both live frames on any bar where `regime != regime[1]` or a frame was rebuilt, and once on `barstate.islast`.
- Do this in a new block `⑨b` placed after the regime state machine (the regime must be final for the bar). `FibExt` may gain fields to remember direction, level lines, ratio labels, the B marker and base transparencies. `prov` and `caution` keep their names and meaning.
- B tooltip, two changes: the geometry word is `"body (DST anchor) "` when `prov == 2`, otherwise the v1.7 `chWick ? "wick " : "body "`. Add one line: `"\nraw interior extreme " + <price at format.mintick> + " @ bar " + <bar>` followed by `" (= B)"` when it equals B's price, else `" (B is not the interior extreme)"`. Compute the raw interior extreme with the existing scan loop, always, into its own variables; it must not feed `bV`, `bB` or `prov` when a qualified B exists.

### HUD (table), when `showTbl`

Background `cPanel`, no border, no frame. Position input unchanged.

`"Compact"` — two rows:

| Cell | Text | Colour | Size | Align |
|---|---|---|---|---|
| (0,0) | regime 1 → `"● ACCUMULATION"`; −1 → `"● DISTRIBUTION"`; 0 → `"○ NEUTRAL"` | `cSM` / `cRT` / `cMuted` | `size.small` | left |
| (1,0) | no signal yet → `"—"`; else `lastSigCode + "  ·  " + <age> + "b"` | `cBody` | `size.tiny` | right |
| (0,1) | `chTxt` (v1.7 `f_extBadge` output, unchanged) | `cBody` | `size.tiny` | left |
| (1,1) | `frameOk` → `""`; else `"● " + engTxt` | `color.orange` | `size.tiny` | right |

`"Full"` — the v1.7 eight rows, same text, with these colour rules: captions `cMuted`; values `cBody`; title row `cMuted`; regime value keeps `regCol` (neutral → `cMuted`); Engine value is `cBody` when `frameOk`, `color.orange` otherwise (READY is not a verdict, so no accent); degenerate-driven oranges unchanged.

`lastSigCode`: new `var string`, default `"—"`, set on the same bars as `lastSigTxt` from a per-bar `sigCode`: `"ACC"`, `"DST"`, `"SMT ▲"`, `"SMT ▼"`, `"PRO ▲"`, `"PRO ▼"`. Last writer wins, same as `sigTxt`.

## Fixes (none may change signals, frames or regime)

1. **Tooltip formatters.** Replace `f_fmt` with two: `f_fmtPx(x)` → sign + `str.tostring(x, format.mintick)`, used for every ΔPX; `f_fmtFlow(x)` → sign + (`unitMode == "Ticks"` ? `str.tostring(x, "#.##")` : `str.tostring(x, format.mintick)`), used for every ΔSM and ΔRT.
2. **Alert flags.** Add per-bar `bool bullSig = false`, `bool bearSig = false`; set the matching one at every signal commit (all six classes). The first two `alertcondition` conditions become `bullSig` and `bearSig`. Titles and messages of all six alerts unchanged. `sigDir`, `xrayDir` and the regime logic unchanged.
3. **Loop guards.** In `f_findQualB` (both loops over the signal history) and `f_frameCaution`, wrap the `for i = 0 to n - 1` loops in a size-greater-than-zero guard. A Pine `for` with `from > to` counts down, so an empty history would index out of bounds. No other change to those functions.
4. Raw-mode equilibrium, right-edge pinning, B tooltip and the input retitles are covered in the visual spec.

## Header

Replace the title block through the v1.6 line with exactly this (the CORPUS DOCTRINE paragraph below it stays as it is):

```
//@version=6
// ═════════════════════════════════════════════════════════════════════════════
//  ICT X-RAY ACCUMULATION ENGINE  —  Williams Open/Close Cumulative Divergence
//  v1.8 · Pine v6 · Confirmed-bar signals · pivot-origin markers backplotted
// ─────────────────────────────────────────────────────────────────────────────
//  v1.8 CHANGELOG — DISPLAY-LAYER RELEASE (signal set unchanged from v1.7):
//   Visual system rebuilt on one rule: salience never exceeds evidence.
//     · Colour means verdict only. The SM line is neutral and takes the
//       regime tint from the CONFIRMATION bar (marker = where it happened,
//       tint = when it was known). The RT line is a quiet neutral. Regime
//       background wash removed; glow and spread fill default OFF.
//     · Signals ranked by ink ("Ranked" label style, new default): XRAY
//       keeps the only text chip, SMT is a bare ▲/▼, PRO is a dot.
//       Connectors are 1px, no diamonds.
//     · Extension ladder: hairlines, ratio labels pinned to the right
//       edge, the frame opposing the regime ghosted. B provenance styling
//       unchanged.
//     · HUD: Compact (default) / Full. Neutrals follow the chart theme.
//   Fixes (none alters which signals fire or which frames build):
//     · Raw mode no longer plots a zero line. Tooltips format ΔPX to
//       mintick and ΔSM/ΔRT per unit mode. Non-extended levels track the
//       last bar. Bull and bear alerts both fire on conflict bars (regime
//       precedence unchanged). B tooltip names its true geometry and
//       discloses the raw interior extreme. Empty-history loop guards.
//       Input labels "B=prot" corrected to "B=counter-swing".
//   Plot order changed (hero line drawn last): reset any saved style
//   overrides after updating.
//
//  v1.7 : signal-qualified B (anchor-role hierarchy), provenance-styled B.
//  v1.6 : external-review integration (geometry, lifecycle, coherence).
//
```

Update section-banner comments and inline comments only where the code under them changed. Keep the 5-space continuation-line convention of the file.

## Method

1. Read the whole baseline. Write the exact-edit plan to `B1-edit-plan.md` (every edit: location, before, after).
2. Build.
3. Three passes against this brief, minimum. Each pass: walk every `plot`, `fill`, `line.new`, `label.new`, `table.cell` and every `set_*` call and compare colour, transparency, width, style, text and placement against the tables above. Log each pass's mismatches and fixes in `B1-passes.md`. Only then verify.

## Verification

Write and run `B1-check.py` (Python, standard library; read both files, do not import from the repo). Produce `B1-checks.json` with exactly these keys:

```json
{
  "sections_identical": true,
  "sentinels_ok": true,
  "inputs_order_preserved": true,
  "new_inputs_after_existing": true,
  "alert_titles_unchanged": true,
  "plot_titles_present": true,
  "plot_order_matches_spec": true,
  "no_bgcolor": true,
  "diamond_label_count": 1,
  "brackets_balanced": true,
  "no_tabs": true,
  "drawing_budget_ok": true,
  "version_header_v18": true,
  "spec_passes_logged": 3,
  "parse_check": "pass | fail | unavailable"
}
```

- `sections_identical`: ②, ③, ③b, ③c, ④ byte-identical to baseline.
- `sentinels_ok`: per the Engine freeze list.
- `inputs_order_preserved`: the v1.7 input variable names appear in the same order; `new_inputs_after_existing`: `hudMode` and `chFocus` are declared after `chLblOff`.
- `alert_titles_unchanged`: the six `alertcondition` titles and messages equal the baseline's.
- `diamond_label_count`: occurrences of `label.style_diamond` (must be 1, the B marker).
- `drawing_budget_ok`: `POOL_LN + 2 × (lines per frame at RATIO_CAP)` ≤ 500 and the same for labels, counted from the code you wrote.
- `parse_check`: try a Pine parser if one installs cleanly (for example `pip install pynescript --break-system-packages`). It is informative only: v6 syntax may be ahead of the parser. Never bend the code to satisfy it. Report `unavailable` if nothing usable installs within a few minutes.

Screenshots are impossible here. In their place write `B1-render-audit.md`: one table, one row per drawing call or styled plot in the final file — element, where (pane / chart), colour expression, transparency, width, style, the spec row it implements.

Then send the fixed report.

## B1 addendum (decided after the first build and the R1 audit; the tables above already reflect items 1–3)

1. **Plot order.** The hero line is drawn last. Order is Equilibrium, RT glow, SM glow, Textbook Williams A/D, Retail Line, Smart-Money Line. Reword the ⑩ comment to match.
2. **`fillOn`** title and tooltip as listed under Input compatibility.
3. **`chLblOff`** title `"Right-edge offset (bars)"` (it also sets where non-extended level lines end).
4. **B tooltip compares like with like.** The raw-interior-extreme line uses B's own geometry: wick only when `chWick and prov != 2`, body otherwise. When that geometry equals the existing fallback scan's geometry, reuse its result; when it differs (DST-qualified B with wicks on), run a separate body scan into its own variables. The line reads `"\nraw interior " + ("wick" | "body") + " extreme " + …` with the same `(= B)` / `(B is not the interior extreme)` suffix. Nothing here may feed `bV`, `bB` or `prov`.
5. **Pin guard.** `FibExt` gains `int cBar` (C's bar index). The last-bar re-pin skips `line.set_x2` for a frame when `bar_index - cBar > 9000`; label `set_x` and frame focus are unaffected. Reason: setters may re-validate an `x1` more than 10,000 bars back.
6. Accepted as is: the legacy fill draws above the lines when switched on; inline input rows are kept for compatibility.

---

# Brief R1 — independent audit of the B1 build

## Decision

Nothing can be compiled here, so the B1 build gets a second reader who has not seen it being made. You audit; you do not fix.

## Files

- Read-only: `indicators/XR-AD.pine` (the v1.8 build, uncommitted in the working tree), `/home/claude/scratch/xr-ad/XR-AD_v1.7_baseline.pine`, this file.
- Do not read anything else in `/home/claude/scratch/xr-ad/` (the builder's own notes and checks). Your judgement must be independent.
- Own: `/home/claude/scratch/xr-ad/review/R1-findings.md`, `R1-checks.json`, and any helper scripts in that folder.
- You must not edit `indicators/XR-AD.pine` or anything in the repo.

## What to audit, in this order

1. **Will it compile and run (Pine v6).** Read the whole v1.8 file as the compiler would. Types and qualifiers, declaration versus reassignment, scoping of locals, functions defined before use, argument names of every built-in call (`label.new`, `line.new`, `table.new`, `table.cell`, `plot`, `fill`, `input.*`, setters), calls that are illegal in local scopes or loops, user-defined type construction and field access, array bounds, `na` handling, line-continuation indentation. Then runtime: index out of bounds, setters on deleted drawings, `na` coordinates, bar offsets ahead of the last bar, drawing-count budget (500 lines, 500 labels).
2. **Engine freeze.** Diff v1.8 against the baseline yourself. For every change outside pure styling, decide whether it could alter which signals commit, their anchors, which frames build (A, B, C, leg, levels, provenance, caution), or the regime series. Look hardest at `f_buildExt`, `f_findQualB`, `f_frameCaution`, the two classifier sections and the regime block.
3. **Brief conformance where it is easy to get wrong.** Right-edge pinning; frame focus (base transparencies stay aligned with the objects they describe, replaced frames are fully deleted, ghost rule is `regime != 0 and regime != frame dir`); the HUD in both modes; `lastSigCode`; the alert flags; the two tooltip formatters used on the right deltas; the B tooltip.

Confirm Pine behaviour against the TradingView v6 reference or manual only for constructs you judge risky. Aim to finish in about fifteen minutes of work.

## Output

`R1-findings.md`: one numbered finding per issue — severity (`blocker` = will not compile or will throw at runtime; `major` = behaviour differs from the brief or the engine freeze; `minor` = everything else), line number, the code, why it is wrong, the smallest fix, and your confidence (`certain` / `likely` / `unsure`). Say explicitly if a category has no findings.

`R1-checks.json`, exactly these keys:

```json
{
  "blockers": 0,
  "majors": 0,
  "minors": 0,
  "engine_freeze_holds": true,
  "read_whole_file": true
}
```

Then send the fixed report (use `render_audit: n/a`, `edit_plan: n/a`, and put the findings path under `checks_json` alongside the JSON path).

---

# Brief B2 — v1.8.1 correctness release (external review)

## Decision

An external review of v1.7 listed eleven items. Three are already fixed in v1.8 (dropped alerts, B tooltip geometry, connector diamonds). This brief fixes the rest that are defects. Two of them touch the engine in corner cases and are disclosed as such; three policy questions go to `LEDGER.md` (O11–O13) and are not built.

## Files

- Own: `indicators/XR-AD.pine` (v1.8, commit `9fefb15`, 936 lines, CRLF).
- Read-only reference: `/home/claude/scratch/xr-ad/XR-AD_v1.8_baseline.pine` (identical to the committed v1.8).
- Scratch (yours): `/home/claude/scratch/xr-ad/B2-edit-plan.md`, `B2-checks.json`, `B2-render-audit.md`, `B2-check.py`, `B2-passes.md`.

## Freeze (hard)

- Every input line, every `plot` / `fill` line and every `alertcondition` line stays byte-identical to the v1.8 baseline.
- Sections may change only as follows. Header: text below. `indicator()` call: item 4. Constants block: new constants named below, removal of `POOL_LN` / `POOL_LB`. Section ②: item 2 only. Section ③b: item 3 only. Section ⑤: items 5 and 6. Sections ⑦ and ⑧: the four `f_sigOpen()` calls of item 6 and nothing else (with those lines removed the sections must be byte-identical to baseline). Section ⑪ (HUD): items 1 and 2.
- Every other section is byte-identical to baseline. That includes ③, ③c, ④, ④b, ⑥ (all of `f_buildExt`, `f_findQualB`, `f_frameCaution`), ⑨, ⑨b, ⑩ and ⑫.
- All sixteen sentinel lines from Brief B1 still appear exactly as many times as in the v1.8 baseline.

## Items

### 1. HUD without merged cells

Full mode loses its title row and the `table.merge_cells` call. Full is seven rows, in order: Engine, Regime, Last, Anchors, Extensions, Gap deg., Frame (rows 0–6). `table.new` rows: Compact 2, Full 7. No `table.merge_cells` anywhere in the file. Colours, sizes and alignment of the remaining cells unchanged.

### 2. Degeneracy estimate with warm-up (engine)

New constant in the constants block: `const int DEG_MIN = 20     // minimum gap sample before the frame can be judged`.

In section ②, `gapDead` and `tfOk` and `engineReady` keep their lines. Replace the `degPct` and `degenerate` lines and the `frameOk` line so the block reads:

```
float deadCum    = ta.cum(gapDead ? 1.0 : 0.0)
float deadWin    = deadCum - nz(deadCum[degLen])
float degPct     = bar_index >= degLen - 1 ? 100.0 * deadWin / degLen :
     bar_index >= DEG_MIN ? 100.0 * deadWin / bar_index : na
bool  degKnown   = not na(degPct)
bool  degenerate = degWatch and degKnown and degPct >= degThresh
bool  degWarm    = degWatch and not degKnown
```

and

```
bool frameOk     = tfOk and not degenerate and not degWarm
```

Intent: from `bar_index >= degLen - 1` the value equals v1.8's `100 * math.sum(dead, degLen) / degLen` exactly. Between bar `DEG_MIN` and that point it is the share of dead gaps among the gaps seen so far (bar 0 has no prior close, so `bar_index` is the gap count). Before `DEG_MIN` it is unknown and the frame is not ready.

HUD consequences (section ⑪):
- `string engWhy = not tfOk ? "sub-daily TF" : degWarm ? "warming up" : "degenerate RT"`, and `engTxt` uses `engWhy` in place of the old inline ternary. Prefixes `"WARN — "` / `"GATED — "` and `"READY"` unchanged.
- Full "Gap deg." value: `degKnown ? str.tostring(degPct, "#.0") + " %" : "warming up"`. Its colour rule is unchanged.

### 3. Bar store capacity (engine)

New constant: `const int RB_PAD = 110      // max pivot strength (100) + margin: A must still be stored when C confirms`.
In section ③b the cap becomes `if rbBar.size() > CH_MAX_SPAN + RB_PAD`. Update the comment beside it. Nothing else in ③b changes.

### 4. History headroom

`max_bars_back = 1200` in the `indicator()` call.

### 5. No marker object at `na`

`f_label` creates nothing when `na(a.y)` (all three label modes). `f_chart`, `f_connS`, `f_connX` unchanged.

### 6. Per-signal drawing pool

Replace the two per-object pools (`sigLn`, `sigLb`, `POOL_LN`, `POOL_LB`) with one FIFO of per-signal bundles.

- `type SigDraw` with fields `array<line> ln` and `array<label> lb`.
- `const int POOL_SIG = 190     // signals kept; each draws at most 2 lines and 2 labels`.
- `var array<SigDraw> sigPool = array.new<SigDraw>()`.
- `f_sigOpen()`: push a new empty `SigDraw`; while `sigPool.size() > POOL_SIG`, shift the oldest bundle and delete every line and label in it.
- `f_ln(line l)` and `f_lb(label x)` keep their names, parameters and return value. They append to `sigPool.last()`. If the pool is empty they call `f_sigOpen()` first.
- Call `f_sigOpen()` exactly once per committed signal, at the four commit sites (SM-pivot-high signal, SM-pivot-low signal, DST, ACC), immediately before that signal's first drawing call.
- Confirm from the code that one signal draws at most 2 lines and 2 labels in every label mode and toggle combination; if not, stop and report under `questions`.
- Update the section ⑤ banner comment to describe the bundle pool truthfully.

## Header

Line 4 becomes:

```
//  v1.8.1 · Pine v6 · Confirmed-bar signals · pivot-origin markers backplotted
```

Insert this block immediately before the existing `//  v1.8 CHANGELOG` line, which stays as it is:

```
//  v1.8.1 CHANGELOG — CORRECTNESS RELEASE (external review):
//   Engine (corner cases only; a warmed-up chart at default pivot strength
//   is unchanged):
//     · Degeneracy estimate is no longer blind during warm-up: from bar 20
//       it uses the gaps seen so far; before that the frame is "warming
//       up" and gated under Enforce. Identical to v1.8 once degLen bars
//       exist.
//     · Bar store holds CH_MAX_SPAN + 110 bars, so a frame spanning up to
//       CH_MAX_SPAN still finds A when pivot strength is above 49.
//   Display:
//     · HUD no longer merges cells (Full mode drops its title row) and
//       shows "warming up" instead of NaN.
//     · Signal drawings are pooled per signal and evicted whole, so a
//       marker never outlives its connector or the reverse.
//     · No pane marker object is created while the SM line is still na.
//   max_bars_back raised to 1200.
//
```

## Method

As Brief B1: exact-edit plan to `B2-edit-plan.md` first, build, three logged passes against this brief (`B2-passes.md`), then verify.

## Verification

`B2-check.py` (standard library) writes `B2-checks.json` with exactly these keys:

```json
{
  "frozen_sections_identical": true,
  "sentinels_ok": true,
  "input_lines_identical": true,
  "plot_fill_lines_identical": true,
  "alert_lines_identical": true,
  "sections_7_8_identical_minus_sigopen": true,
  "sig_open_call_sites": 4,
  "no_merge_cells": true,
  "no_old_pools": true,
  "deg_block_matches_brief": true,
  "deg_equivalence_sim": true,
  "rb_cap_uses_rb_pad": true,
  "max_bars_back_1200": true,
  "per_signal_max_lines": 2,
  "per_signal_max_labels": 2,
  "drawing_budget_ok": true,
  "brackets_balanced": true,
  "no_tabs": true,
  "version_header_v181": true,
  "spec_passes_logged": 3
}
```

- `deg_equivalence_sim`: in Python, simulate the v1.8 formula (rolling sum over `degLen`, `na` until the window is full) and the item 2 formula on random 0/1 series with bar 0 forced to 0, for `degLen` in 20, 200 and 1000. Assert exact equality at every bar `>= degLen - 1`, and that the new value is defined from bar `max(DEG_MIN, …)` as specified. Report the result honestly; this is a simulation of the arithmetic, not of Pine.
- `drawing_budget_ok`: `POOL_SIG × per-signal maxima` plus two frames at `RATIO_CAP` stays within 500 lines and 500 labels.
- `B2-render-audit.md`: only the rows that changed since B1 (HUD rows, pool behaviour, marker guard).

Then send the fixed report.

## B2 answers to the builder's questions

1. No comment on the cap line; the `RB_PAD` constant's comment is enough.
2. At `degLen = 20` the value is known from bar 19, exactly as in v1.8. Accepted as built.
3. A committed signal that draws nothing still opens a bundle. Accepted: it only happens when the user has switched the drawings off or during warm-up.

---

# Brief R2 — independent audit of the B2 change

## Decision

Same reason as R1: nothing can be compiled here. Audit only what changed between v1.8 and the B2 build. You audit; you do not fix.

## Files

- Read-only: `indicators/XR-AD.pine` (the v1.8.1 build, uncommitted), `/home/claude/scratch/xr-ad/XR-AD_v1.8_baseline.pine` (committed v1.8, which compiled on TradingView), this file (Brief B2 is your conformance reference).
- Do not read any other file in `/home/claude/scratch/xr-ad/` outside your own `review/` folder.
- Own: `/home/claude/scratch/xr-ad/review/R2-findings.md`, `R2-checks.json`, helper scripts there.

## What to audit

1. **Diff it yourself** (both files are CRLF). List every changed hunk. Anything changed that Brief B2 does not authorise is a `major`.
2. **Will the changed lines compile and run (Pine v6).** The `SigDraw` type and bundle pool (`f_sigOpen`, `f_ln`, `f_lb`): definition order, the `while` loop, `shift` and `last` on an empty array, a function mutating a global `var` array, functions used as statements. The section ② block: `ta.cum`, the `[degLen]` history reference, the two-line ternary and its `na` branch, types. The HUD: every `table.cell` row index is inside the table's row count in both modes (Compact 2 rows, Full 7), no `table.merge_cells`.
3. **Engine.** Does the section ② block do what B2 item 2 says, and is it the same as v1.8 from `bar_index >= degLen - 1`? Could the ③b cap change alter anything other than keeping more bars? Are sections ⑦ and ⑧ changed only by the four `f_sigOpen()` calls, each placed before that signal's first drawing call?
4. **Pool semantics.** Does every pooled drawing of a signal land in that signal's bundle, is a bundle deleted whole, can any drawing escape the pool (leak past the 500 caps), and are the extension frames' own drawings untouched by it?

Aim for about ten minutes of work.

## Output

`R2-findings.md` in the R1 format (severity, line, code, why, smallest fix, confidence; say so when a category is clean). `R2-checks.json`:

```json
{
  "blockers": 0,
  "majors": 0,
  "minors": 0,
  "unauthorised_changes": 0,
  "engine_change_matches_brief": true,
  "read_every_changed_hunk": true
}
```

Then the fixed report.

## B2 addendum (after the R2 audit: 0 blockers, 0 majors, 0 unauthorised changes)

The audit found the header overclaims: under Enforce, a signal that v1.8 could commit in the first 20 bars of loaded history is gated in v1.8.1, and what it left behind (an A anchor, a history entry, a regime spell) could outlast warm-up. Two text-only edits, nothing else:

1. In the v1.8.1 header block, the Engine paragraph becomes exactly:

```
//   Engine (two corner cases; nothing else in the signal path changed):
//     · Degeneracy estimate is no longer blind during warm-up: from bar 20
//       it uses the gaps seen so far; before that the frame is "warming
//       up" and gated under Enforce, so a signal v1.8 could commit in the
//       first 20 bars of loaded history is no longer committed. The
//       estimate is identical to v1.8 once degLen bars exist.
//     · Bar store holds CH_MAX_SPAN + 110 bars, so a frame spanning up to
//       CH_MAX_SPAN still finds A when pivot strength is above 49.
```

2. The `gateMode` input's tooltip (the one authorised exception to "input lines byte-identical"): the phrase `while the RT frame is degenerate or the timeframe is below the gate` becomes `while the RT frame is degenerate, still warming up (about the first 20 bars), or the timeframe is below the gate`. Nothing else on that line changes.
