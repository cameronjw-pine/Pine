# ict-re/tools — offline gates (PLAN brief T)

There is no Pine compiler here. A pass means "no structural error found", never "compiles".
Python 3, standard library. Exit codes: 0 pass · 1 findings, violations or refusal · 2 cannot run.

```
python3 ict-re/tools/pine_gate.py <file.pine> [--json] [--parser auto|on|off]
python3 ict-re/tools/compare.py  <old.pine> <new.pine> [--region A B] [--json]
python3 ict-re/tools/add_fp.py   <in.pine> <out.pine>
python3 ict-re/tools/selftest.py [--no-parser]
```

**pine_gate.py** — one file in, findings out (`file:line: [check] message`).
- Stage S, always, under 1 s: `quote`, `bracket` (across wrapped lines), `indent` (blocks in fours,
  wrapped lines not in fours and deeper than their statement), `body` (opener without block),
  `syntax`, `undeclared` (names, functions, methods, types, in file order with scopes),
  `duplicate`, `tuple` (arity at every `[a, b] = …`, through user functions and
  `request.security`), `call` (argument counts of user functions, methods, `.new`), `scope`
  (a function assigning a global or a parameter), `budget` (plot-family ≤ 64, `request.*` ≤ 40).
- Stage P, when `pynescript` is importable: a real parse in a `python3 -I` child. **About four
  minutes per cold file** of the engine's size (measured 219 to 320 s); the verdict is cached by
  sha256 in `.cache/T/parser_verdicts.json`, so a repeat is instant. `--parser off` skips it.
  Install: `pip install --target ict-re/.cache/T/site pynescript==0.3.0` (a normal install works too).
- Notes never fail: `j8` = a built-in, a call shape or a method that the baseline and the
  reference never use (the list for "Unconfirmed Pine points"); `shadow` = a local hiding an
  outer name (`=` written for `:=`); `tuple-unverified`.
- `--json` adds the ordered plot-family calls (kind, title), inputs (variable, kind, title),
  request sites, tuple sites and counts.
- Not checked: types, members of built-ins, field names. Budgets count calls, as PLAN §0 does.

**compare.py** — contract between two versions: inputs kept in order, replaced in place or
appended (J-5); plot-family sequence kept, new ones last, alert texts identical (J-6);
`request.security` count. With `--region A B` (lines of the old file; PLAN §2.8 is `250 1231`):
those bytes occur once in the new file, and nothing outside them assigns to, or calls a possibly
changing method on, a variable declared inside. Line numbers are content lines, 1-based.

**add_fp.py** — appends the 61-line fingerprint block (same text for every version, line ends
of the input) and so the plots `FP core` and `FP modules`, last. Refuses, with the list, when a
name it reads is missing or of the wrong kind, when its own names are taken, when two plots do
not fit, or when the result fails stage S. On TradingView: load two `_fp` builds on one chart
and compare `FP core` on the same bar in the Data Window.

**selftest.py** — calibration: baseline zero findings, 47 gate mutants in 11 classes, 6 valid
controls, 7 mutants for the other two tools. Writes `checks/T.json` and `scratch/T_mutants.md`.
About 10 s when the baseline's stage-P verdict is cached, about four minutes more when it is not
(mutants are judged by stage S; stage P runs on the baseline and on the one mutant aimed at it).
Re-run it after any change to a tool; regenerate `tools/out/` only when `add_fp.py` changes.
