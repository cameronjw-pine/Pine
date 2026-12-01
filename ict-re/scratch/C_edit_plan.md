# C · edit plan — visual twin and direction D-1

Agent C, 2026-12-01. Written before any twin code. Authority: PLAN §3, §4, §2.6, brief C.
Baseline read in full: `ict-re/baseline/ICT_Range_Engine_v6.6.3.pine` (sha256 16a4d207…22c9).

## 1. What the baseline draws (my own reading; line numbers are baseline lines)

Transparency is Pine transparency (0 opaque, 100 invisible). `ink` #8a8f98, `accent` #3ba99c,
`accentBear` #c05a5a, `fibCol` #ffb74d are the input defaults (328–331). x anchors are
`xloc.bar_time` unless said. `tEnd` = `pol.boundAt + 24 h`; for a Float unit the bind is the
close of the 00:00 bar, so on 5 minutes `boundAt` = 00:05 and `tEnd` = 00:05 next day.
`tc` = `time_close` of the last bar; `bar` = one chart bar.

### 1a. Day engine

| # | Lines | Object | x1 → x2 | y | Colour · transp | Style · width | Text · label style · size |
|---|---|---|---|---|---|---|---|
| A1 | 618–620 | box, seed (pool keeps `daysKeep` = 4) | 00:00 → 00:00 + 24 h | seed high / low | fill ink 92 · border ink 100 | — | — |
| A2 | 902–903 | box, pending unit | sourceStart → knownAt | unit high / low | fill ink 94 · border ink 100 | — | lives only until the bind; for Float that is the same bar, so never seen |
| A3 | 943–945 | box, unit (pool keeps 1) | sourceStart → tEnd | unit high / low | fill ink 94 · border ink 100 | — | — |
| A4 | 946–947 | lines, unit edges | sourceStart → tEnd | unit high, low | ink 55 | solid 1 | none |
| A5 | 948–954 | lines, raw extremes | sourceStart → knownAt | raw high / low | ink 62 | dotted 1 | `raw H` / `raw L`, style_none, tiny, ink 55. Only when snapped (off by default) |
| A6 | 955–972 | lines, with-bias rungs k = 1…4 | boundAt → tEnd | uH + k·size | acc; objective 15, else min(78, 45 + 10·(k−1)) = 45, 55, –, 75 | objective solid 2; beyond it dashed 1; before it dotted 1 | `+k` at (tEnd, y), style_none, tiny, acc 15 (objective) or 50 |
| A7 | 973–988 | line, against-bias rung | boundAt → tEnd | uL − size | acc 25 | dotted 1 | `−1` at (tEnd, y), style_none, tiny, acc 35 |
| A8 | 989–999 | lines, 0.618 pair | sourceStart → tEnd | uL + 0.618·R, uH − 0.618·R | fibCol 30 | dashed 1 | `0.618 ▲` label_lower_left (sits above its line), `0.618 ▼` label_upper_left (below), at tEnd; bubble fibCol 100, text fibCol 20, tiny |
| A9 | 1000–1003 | line, EQ | sourceStart → tEnd | (uH + uL)/2 | ink 45 | dotted 1 | `EQ` at (tEnd, y), style_none, tiny, ink 35 |
| A10 | 1024–1025 | line, midnight open | 00:00 → 00:00 + 24 h | open of the 00:00 bar | #5b7fa6 30 | solid 1 | none |
| A11 | 1034–1041 | lines, CBDR / Asian ticks | settle bar → + 24 h | hi / lo | ink 78 / ink 85 | dotted 1 | none. `showCBDR` off by default |
| A12 | 1093–1096 | line, London protective extreme | 05:00 → 05:00 + 9 h (14:00) | London low (bull) | accent 20 | solid 1 | `LDN low · stop ref — never trail inside` centred at (14:00, y), style_none, tiny, accent 20 |
| A13 | 1094 | line, London opposite | same | London high | ink 72 | dotted 1 | none |
| A14 | 1098–1099 | lines, both London extremes | same | | ink 72 | dotted 1 | only with no bias |
| A15 | 1201–1202 | plotshape, Judas | trigger bar | below bar (bull) / above (bear) | accent / accentBear 0 | triangleup / triangledown, tiny | — |
| A16 | 1203–1204 | plotshape, X-Ray diamonds | X-Ray event bar | below / above | accent / accentBear | diamond, tiny | not in this scene |
| A17 | 1205 | bgcolor | trigger bar, full height | — | accent 85 (bear: accentBear 85); ink 94 during S&D lockout | — | — |
| A18 | 1206–1207 | plots, X-Ray lines | — | — | accent; ink 20 | width 1 | `showXray` off by default |
| A19 | 824–837 | ghost ladders | retired lines restyled | — | ink 88 | dotted 1 | `showGhost` off by default |

Not drawn by the day engine: any tag for the unit edges, the midnight open, the London opposite.

### 1b. Modules

| # | Lines | Object | x1 → x2 | y | Colour · transp | Style · width | Text · label style · size |
|---|---|---|---|---|---|---|---|
| B1 | 2822–2841 | labels, profile event captions (pool 56) | the tier bar's last chart bar | far texts above the bar high (buy: label_lower_left); near texts below the low, or below the level less 0.1·H (buy: label_upper_left) | bubble shade 100; text shade 0 | — | `H1 run`, `H1 failed`, `H1 support failed`; `H1 support`, `H1 SMR`, `H1 low-risk buy[ · OTE]`, `H1 cleared[ · parent ▲]`; tiny. Only the first return is written (C-50) |
| B2 | 2843–2848 | trace of an ended profile (pool 8) | box originStart → id; line id → endAt | origin; objective | box fill shade 100, border shade 60; line shade 65 | dashed | — |
| B3 | 2865 | box, profile origin | originStart → id | originHi / originLo | fill shade 92 · border shade 60 | solid 1 | — |
| B4 | 2867–2868 | line, profile objective | id → tc | originHi (buy) | shade 0 | dashed 1 | `clear`, label_left at tc + 2 bars, bubble 100, text shade 0, tiny |
| B5 | 2874–2875 | line, mapped level | id → tc | dest | ink 20 | solid 1 | `H4 old low` (f_mmKind) [+ ` · OB[ ×n]` when the block is within tolerance], same anchor, text ink 0 |
| B6 | 2876–2878 | line, swing before proof (stage 2) | extremeAt → tc | wall | shade 30 | dotted 1 | `swing` |
| B7 | 2880 | line, extreme after proof (stage 3) | extremeAt → tc | extreme | shade 30 | dotted 1 | none |
| B8 | 2881–2884 | line, profile block (stage 3) | block.at → tc | block.lvl | shade 0 | solid 1 | `OB[ ×n]` (n = returns, from 2), same anchor, text shade 0 |
| B9 | 2915–2931 | V9 swing guides | bar_index → bar_index + 5 | level | ink / fibCol / accentBear / accent 0 | solid 1 | label_left at bar_index + 5, bubble col 88 (the only tinted bubble), text col, tiny: `H1 origin`, `H1 limit ref`, `H1 stop ref`, `H1 first swing`, `H1 200%`, `Parent 200%`. Only at swing phase ≥ 2 |
| B10 | 3036–3053 | labels, block event glyphs (pool 40) | bar that made the tier bar's extreme | abovebar / belowbar | `▼` blockSellMark 0 / `▲` blockBuyMark 0 | style_none | tiny |
| B11 | 3075–3096 | Bands mode: band, mid line, end text | k.t → tc | body or candle | fill shade 88 · border shade 50 (dashed for a reclaim); mid shade 30 dotted | — | `mit ▼`, `brk ▼`, `rcl ▲`, `rcl? ▲` at tc + 2 bars. Not the default |
| B12 | 3155–3180 | Lines mode (default): one cluster | tc + 1 bar → tc + 4 bars | lead member's edge; far edge | solid shade 20 (live-only cluster 40); far edge shade 60 | solid 1; far edge dotted 1 | `H1 MIT ▼`, `H1 MIT · BRK ▼`, `H1 RCL ▲ ×n`, `H1 OB ▲`: prefix + distinct kinds nearest first + glyph + tally (single failed or recovered member with ≥ 2 hits); label_left at tc + 4 bars; bubble 100; text shade 0, or #8a8f98 40 for a live-only cluster; tiny |
| B13 | 3254 | Bands mode + live: line from each live candle | k.t → tc | level | blockLiveCol 40 | solid 1 | — |
| B14 | 3297–3389 | table, dashboard | top right | 2 columns × 16 rows (10 + 4 module + 2 profile) | bg rgb(18,20,24) 12; frame #8a8f98 60 width 1; cell border 100 | — | row 0 size.small: title accent 0 left, clock ink 10 right. Rows 1–15 size.tiny: key ink 20 left; value right in the row's colour (ink 10; BIAS and DRAW in the bias colour; NOTES ink 35; footer ink 50; module rows ink 0) |

Cluster rule of B12 (3184–3200): candidates of one expected side, sorted by line price, share a
cluster while neighbours are within `join` = 0.5 × mean range of the last 20 tier bars. A
candidate is left out when the drawn tier's proved profile "already marks the spot" (3061–3068):
its band overlaps [extreme, block level] widened by the block tolerance.

Counted by literal: eighteen distinct transparencies below 100 in `color.new(…)` (0, 10, 20, 30,
35, 40, 45, 50, 55, 60, 62, 65, 72, 78, 85, 88, 92, 94), as PLAN §4 says. Computed ones (15, 25,
75, and 12 for the table) come on top.

Five x anchors for texts, each unaware of the others: tEnd (ladder, EQ, fibs), 14:00 (London),
tc + 2 bars (profile), tc + 4 bars (blocks), bar_index + 5 (V9).

## 2. TradingView → pixels

Nothing here can be checked against TradingView from this machine. Sources, in order of trust:
(a) the Pine v6 manual's size table, read from a public GitHub mirror
(`codenamedevan/pinescriptv6`, visuals/texts_and_shapes.md): tables and boxes tiny 8, small 10,
normal 14; labels tiny ~7, small ~10, normal 12. (b) Measurements published in the open-source
project `degenview/degenview` (src/ui/pine/geometry.rs at c25d9cf, "measured on TradingView"),
used as a second opinion, not as fact. (c) My memory of the default theme. Grade B at best.

| TradingView thing | Twin, in CSS px at 1× | From |
|---|---|---|
| label text `size.tiny` / `size.small` / `size.normal` | 7 / 9.5 / 12 px font | (a), (b) |
| label body | text width + 1.55 em, text line (1.2 em) + 0.9 em; so 2.1 em high | (b) |
| label pointer | 0.5 em | (b) |
| `label.style_none` | text centred on the anchor | (b), manual |
| `label.style_label_left` | body starts 0.5 em right of the anchor, centred on y; text centred in the body, so it starts 1.275 em right of the anchor | (b) |
| `label.style_label_lower_left` / `upper_left` | anchor is the body's lower-left / upper-left corner; text centred in the body | (b), manual, C-51 comment |
| `label.style_label_down` / `label_up` (marks, §2.6) | body centred above / below the anchor, 0.5 em away | (b) |
| `yloc.abovebar` / `belowbar` label | anchor 8 px beyond the bar's high / low | (b), their choice |
| `plotshape` triangle, `size.tiny`, belowbar | 9 px wide, 7 px high, centre 8 px below the low | (b), partly measured |
| `bgcolor` | the bar's whole slot, full pane height | manual |
| table text `size.tiny` / `size.small` | 8 / 10 px font | (a), (b) |
| table cell | text + 0.58 em wide, 1.68 em high; column width = widest cell | (b) |
| table position | 10 px from the pane edges; drawn over everything | (b) |
| `line.style_dashed` / `dotted`, width 1 | 6 on 4 off / 1 on 3 off | (b), their choice |
| time → x | a time lands on the bar slot that contains it; future times continue at the bar spacing | manual |
| chart | dark #131722, light #ffffff; grid fg at 6 %; candles #089981 / #f23645; scale text 12 px; price scale 64 px; time scale 28 px | (c) |
| font | DejaVu Sans everywhere (carries △ ▽ ▲ ▼ · ● ✓ × ★). TradingView uses the system UI face, narrower by roughly a tenth | brief |

Known unknowns, to be said in the report: exact font and its metrics, label padding, the
abovebar offset, dash lengths, where TradingView puts a table relative to its own legend.
Drawing objects do not move TradingView's auto-scale; the twin's price range is a hand-set
view that shows −1 to +4.

## 3. The tape

- Source: `asiertrades/HISDATA-EURUSD` on GitHub, file `DAT_ASCII_EURUSD_M1_2025.csv` at commit
  7057b9fd5cc1797cb551b70929b93ffdd2945436, sha256
  d476f9b73a5210e5dd0a7a2f1b2e6da28fbc6ee9b124b05a04c892bd8731d984, 20,092,536 bytes, bid quotes,
  semicolon separated, no header. Cached under `ict-re/.cache/C/histdata_eurusd/`, read as text
  with `python3 -I`, never executed, not committed. No licence file in that repository.
- Clock. The upstream note says "EST without daylight saving". The file itself disagrees: the
  week opens at stamp 17:00 all summer and at 16:00 only between the US and the EU clock changes
  (9–30 March, 26 October–2 November 2025). So the stamps follow New York wall time shifted by the
  EU calendar (a "server time − 7 h" clock). I use only a day where both readings give the same
  New York time: US standard time and EU winter time.
- Day: Tuesday 2025-02-25, window Monday 15:00 → Tuesday 15:00 New York, 288 five-minute bars
  resampled from the 1-minute rows. One hour before the Float is kept so its left edge shows.
- How it was picked (scratch/C_find_day.py): winter Tuesdays and Wednesdays with a complete
  Float and day; the baseline's own Judas test fires inside 02:00–04:00; the London low holds;
  the day trades at least two units above the Float high; unit between 12 and 40 pips. Two days
  passed; this is the cleaner one. It is a specimen chosen to carry every element of the brief,
  not a sample: it says nothing about how often the model works.
- Only the derived 288-bar tape goes to `twin/tape.csv`. The raw file stays in the cache.

## 4. The scene

Computed from the tape by `twin/build_scene.py` (the baseline's own formulas, ported): Float
high and low, unit, bind time, rungs −1 and +1…+4 with objective 3, touched flags, EQ, 0.618
pair, midnight open, today's seed box and yesterday's (the pool keeps four, each 24 h long, so
yesterday's reaches into the window), London low and high with their 05:00 → 14:00 span, ADR5,
maxUp, position, raw and rounded target, phase and template strings, unit and tolerance strings.

Illustrative, marked `"illustrative": true`, each with a `basis` line:
- Judas bar: the bar the ported rule fires on (15–30 % of ADR5 below the open, first such bar in
  02:00–04:00). Illustrative because ADR5 here comes from my own 17:00-to-17:00 daily bars.
- H1 buy profile at stage 3. On a day that has traded above the Float high, a buy profile can
  only still be open if its original consolidation lies above the day's high, so before the
  window. Placed on the Sunday-evening hours above the market; mapped level = the H4 old low
  known at departure; extreme, block and return count follow the stage rules on the real H1
  bars. Fewer than the baseline's eight bars in the origin: not a box the engine would accept.
- Block candidates on named real H1 candles: two failed bullish blocks in one cluster (MIT ▼),
  one recovered block (RCL ▲), one live block (OB ▲, needs `Show live order blocks` on). Chosen
  so the baseline's own join and "already marked" rules leave three separate drawings.
- Block return glyphs on the two or three bars where those candidates were reached.
- Structure marks: PLAN §2.3 run by the twin on five-minute bars with several days of lead-in.
  Not checked against brief B's twin.
- Module rows of the panel. COT reads what the default rows give on a 2025 chart.

Not in the scene, because the brief does not list them: V9 swing guides, X-Ray diamonds, raw
extremes, CBDR ticks, ghost ladders. To be raised as a question, not added.

## 5. v71: how each thing is re-voiced (PLAN §4)

Same facts, same colour meanings as the baseline; volume, line grammar, rail and panel from §4.

| Thing | v663 | v71 |
|---|---|---|
| Unit | fill 94 + two edges ink 55 | two edges, ink 0, solid 1. No fill (§4 lists none) |
| Objective rung | acc 15 solid 2 | accent 0 solid 2 · tag `+3 ●` |
| Other rungs | dotted / dashed, 45–75 | Half. Reached or before the objective: solid? No: dotted is "a reference". Before the objective: a fixed fact once touched; beyond it dashed. Decide on the image; log it |
| EQ, 0.618 pair | dotted ink 45; dashed amber 30 | Half, dotted (references) · tags `EQ`, `0.618 ▲`, `0.618 ▼` |
| Midnight open | #5b7fa6 30, no tag | Full, solid, tag `00:00` |
| London low / high | accent 20 solid + sentence; ink 72 dotted | Half. Low solid, tag `LDN low`; high dotted, no tag |
| Seed box | fill ink 92, 24 h | Half, wash 92, to the rail edge |
| Judas | tiny triangle + column 85 | Full, triangle. Column: not in §4, left out; say so |
| Profile | origin box 92/60, three lines at 0–30, end texts at tc + 2 | Whisper hairlines: objective dashed, mapped level solid, block solid, extreme dotted; tags `clear`, `H4 old low`, `OB ×n`. No box |
| Blocks | stub tc+1 → tc+4, text at tc + 4 | Whisper hairline stub ending at the rail edge, far edge dotted, tag in the rail |
| Structure marks | none | §2.6 glyphs |
| Panel | 16 rows, top right | six rows; place to be settled on the image, since the rail owns the right margin |

Rail: tags are `label_left` labels at the slot three bars after the last bar, one size; every
tagged line ends at the slot two bars after it. Rows: sort by price; neighbours closer than one
tag height share a row; members ordered Full, Half, Whisper, then by price; the row sits on and
takes the colour of its highest-volume member. Row grammar `<code>[ ×n][ ✓]`.

Tokens: bg and fg per theme; ink derived from the two; four accents; transparencies 0, 35, 60,
80, 92 only. Text contrast is measured on both themes; if an accent cannot reach 3.0 on white
as text, that is a finding to report, not something to hide.

Two conflicts already visible in PLAN, to be reported rather than settled silently:
§2.6 gives the marks 50 / 20 / 0, §4 allows only 0 / 35 / 60 / 80 / 92; and "tags closer than
one tag height" is a pixel distance, which Pine cannot read.

## 6. Files

- `twin/build_scene.py` — cache → `twin/tape.csv` + `twin/scene.json`. Run with `python3 -I`.
- `twin/scene.json`, `twin/tape.csv` — the one scene both languages read.
- `twin/tv.py` — camera, TradingView-like chrome, primitives (line, box, label, shape, table)
  with the pixel model of §2, and their bounding boxes.
- `twin/lang_v663.py`, `twin/lang_v71.py` — scene → display list. No drawing code in them.
- `twin/render.py` — the entry point: six shots and `checks/C.json`. Checks read the same
  display lists the images are painted from.
- `scratch/C_iterations.md` — one section per round.

## 7. Changed after this plan was written (kept for the record; the plan above is as first written)

- The tape is not kept under `twin/`. `build_scene.py` writes it to `.cache/C/tape_5m.csv`
  (git-ignored); `scene.json` names it with its sha256 and holds no candle. There is no synthetic
  fallback: without the cached download the build prints the fetch command and stops.
- Marks follow PLAN §2.3 as revised on 2026-12-01 (equal neighbours count as one candle).
- After the mind's review (scratch/M_C_round1_review.md): rail in label `size.normal` (12 px);
  the loudness order of that review; Judas glyph in an event slot under its bar; chip in the key
  column; a phone view, `C_07_v71_phone.png`. `twin/tv.py` has no `tape.csv` reader of its own.
- §5's open points were settled on the images; see scratch/C_iterations.md.
