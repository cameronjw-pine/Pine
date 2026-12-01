# Brief T — edit plan (written before the build)

Owner: agent T. Authority: `ict-re/PLAN.md` §3, §5, §6 (brief T). Nothing outside `tools/**`,
`scratch/T_*`, `checks/T.json`, `.cache/T/` is written.

## 1. Recon of the baseline (my own, `scratch/T_recon.py`)

- 198,518 bytes, sha256 `16a4d207…c22c9`. **CRLF** line ends, 3,449 terminators, **no final
  newline**: 3,450 lines by content (`wc -l` says 3,449). UTF-8, no BOM, no tabs, no trailing
  whitespace. Line N below is 1-based content line N (line 252 is `floatSess`, as in PLAN §0).
- Wrapping: 131 wrapped lines. Indent of a wrapped line minus indent of its statement is +5
  (118 lines) or +1 (13 lines, the `f_autoInterval` chain). Never a multiple of four, always
  deeper than the statement. The line before a wrapped line ends in `,` `:` `+` or `and`.
  No wrapped line follows a blank or comment-only line. No line indented in fours while a
  bracket is open.
- Blocks: levels 0 to 9, always +1 after an opener. 96 headers `name(params) =>`, all on one
  line, all at column 0, body always on the following lines. The only inline `=>` are the
  three arms of the one `switch` (lines 762–764).
- Parameters: all typed, no defaults; qualifier `simple` three times. Types used: the five
  primitives, `line`/`label`/`box`/`table`, twelve user types, `array<…>`.
- Keywords present: `if else for while switch type method var break to in and or not`.
  Absent: `varip import export enum continue by`. `type` appears nine times as the member
  `syminfo.type`: a word after a dot is a member name, never a keyword.
- Strings: 961 double-quoted, 79 single-quoted (the JSON builders; they contain `"`). One
  string contains `plot(` (line 2909), so a text search counts 44 plots where 43 exist.
- Counts by text search: 128 `input.*(`, 12 `request.security`, 43+4+1+9 plot-family,
  12 `type`, 26 `method`, 70 functions, 166 `var` (165 global, 1 inside `f_modStructure`).
  The gate re-measures all of them from tokens.

## 2. Parser path

- `pynescript` 0.3.0 (PyPI, ANTLR runtime) is downloaded to `.cache/T/wheels/`, installed
  with `pip --target .cache/T/site` (not into the system site-packages: two other agents share
  this machine) and probed by `scratch/T_parser_probe.py` under `python3 -I`.
- Result of the probe: it parses the baseline unmodified. Cold parse 235–320 s, 55,500 tokens.
- So the gate has two stages. Stage P (parser): run when `pynescript` is importable, in a
  `python3 -I` child, verdict cached by sha256 of the file under `.cache/T/`. Stage S
  (structural): always run, standard library only. `--parser off` skips stage P.
  Mutation calibration is required of stage S alone, since stage P may be absent elsewhere.

## 3. `tools/pine_gate.py` — how each check works

Pipeline: bytes → physical lines → tokens → logical lines → block tree → statements with
parsed expressions → one sequential walk with scopes. A finding is `(check, line, message)`.
Zero findings is a pass. Notes never fail the gate.

| check | what it does |
|---|---|
| `quote` | A string is `"…"` or `'…'` with backslash escapes and must close on its own physical line. |
| `bracket` | Counted per logical line over `(` `)` `[` `]`: an unclosed opener when the statement ends, a closer with no opener, or a mismatched pair. `<` `>` are not brackets. |
| `indent` | Physical line with indent not a multiple of four = wrapped line: it must have a statement to continue, be deeper than it, and not follow a blank or comment-only line. Indent in fours = new statement at level indent/4: at most one level deeper than the line before, and only under an opener. A statement in fours while a bracket is open is reported under `bracket` (either reading is the same symptom). Tabs in indentation are refused. |
| `body` | An opener with no block: `name(…) =>` with nothing after `=>` and no indented line, `if`/`else`/`for`/`while` without a block, `type` without fields, `switch` without arms, an arm `x =>` with neither inline value nor block. |
| `syntax` | The statement does not parse with the grammar in §3.1 (left-over tokens, bad header, `else` without `if`, unknown statement form). When the offending token is the first token of a wrapped line that follows a complete line, the class is `indent`. |
| `undeclared` | A name is used at a point where no declaration of it is in scope (§3.2), including types and callees. Message says whether it is declared later (line) or nowhere. |
| `duplicate` | The same name declared twice in one scope: globals (variables, tuple names, types), functions and methods with the same parameter-type list, parameters, fields, locals of one block. Shadowing an outer name is legal Pine and is only a note. |
| `tuple` | §3.4. |
| `call` | §3.3. |
| `scope` | A `:=` or compound assignment inside a function body whose target is a global variable (Pine refuses it). |
| `budget` | plot-family calls > 64, `request.*` calls > 40. |
| `parser` | Stage P: the real parser's syntax error, with its line. |

### 3.1 Grammar (what is a statement)

- Statement head keywords: `if`, `else if`, `else`, `for`, `while`, `switch`, `type`, `enum`,
  `method`, `export`, `import`, `break`, `continue`, `var`, `varip`.
- Otherwise the first depth-0 token among `=>`, `=`, `:=`, `+=` `-=` `*=` `/=` `%=` decides:
  - `=>` at level 0 with head `[method] name(params)` → function or method declaration; inside
    a `switch` block → an arm.
  - `=` → declaration. Left side `[var|varip] [qualifier] [type] name` or `[n1, n2, …]`.
    Right side an expression or a structure (`switch`, `if`, `for`, `while`).
  - `:=` or compound → assignment; target is a name or a field chain `a.b.c`.
  - none → expression statement (a call, or the value a block returns).
- Expressions: ternary, `or`, `and`, `== !=`, `< <= > >=`, `+ -`, `* / %`, unary `not - +`,
  postfix `.member`, call `(args)` with `name = value` arguments, history `[n]`, template
  arguments `<type, …>` when followed by `(`; primaries: number, string, colour `#rrggbb`,
  `true false na`, name, `( … )`, tuple literal `[a, b, …]`.
- Type spec: `name(.name)*`, optional `<spec, …>`, optional `[]`.

### 3.2 Declarations and scopes

- **A declaration** is: a `=` statement (its name, or each tuple name), a function, a method,
  a type, a field (inside its type only), a parameter, a `for` variable.
- **Scopes**: global; one per function body (holding its parameters); one per block (`if`,
  `else`, `for`, `while`, `switch` arm). A name is visible from the statement after its
  declaration to the end of its block. A function body sees its own scope chain, then the
  globals, functions, methods and types declared **above the function's header**.
- The walk is in file order, so "declared before use" is: at the moment a name is read, it is
  already in the chain. The right side of a declaration is read before its name is added.
- Resolution order for a bare name: locals and parameters, globals, user functions, user
  types, then the built-in table (variables, functions, namespaces, types). For `a.b.c` only
  the root `a` is resolved; members are not.
- Built-in table: embedded list of Pine v6 global names. Dotted built-ins and the shape of
  each built-in call (positional count, argument names) are compared with a vocabulary read
  from `baseline/` and `reference/`; anything outside it is a **J-8 note**, not a finding.

### 3.3 Calls

- **A call** is a postfix `(…)`. Its callee decides the check:
  - bare name that is a user function → positional + named arguments against the parameters
    of some overload (too many, unknown name, missing required one).
  - `recv.m(…)` where `m` is a user method and `recv` is not a built-in namespace → the same,
    with the first parameter bound to `recv`. A method called as a function passes all of them.
  - `T.new(…)` where `T` is a user type → positional count ≤ field count, names are fields,
    no field given twice.
  - anything else is a built-in call: not counted, only compared with the vocabulary.

### 3.4 Tuples

- **A tuple** is a `[a, b, …]` literal in primary position: a declaration's left side, a
  block's last expression, or the expression argument of `request.security`.
- Arity of an expression: literal tuple → its length; call of a user function or method → the
  arity of the last statement of its body (through `if`/`else`/`switch` branches, which must
  agree); `request.security` / `request.security_lower_tf` → arity of its third argument (or
  `expression =`); a known built-in tuple function → table; anything else → 1.
- Check at every `[n1 … nk] = rhs`: `k` must equal the arity of `rhs`. A site whose arity
  cannot be established is reported as unverified, never silently passed. A tuple-valued
  right side given to a single name is also a finding. The count of verified sites is in the
  JSON (`tuple_sites`).

### 3.5 Inventory (JSON)

Ordered plot-family calls `(kind, title, line)` for `plot plotshape plotchar plotarrow
plotcandle plotbar bgcolor barcolor fill hline alertcondition`; ordered inputs
`(variable, kind, title, line)`; `request.*` sites; counts of types, methods, functions,
global declarations and global `var`.

## 4. `tools/selftest.py`

- Baseline sha256 checked, gate run: zero findings required.
- Mutants: anchored on unique baseline text (a missing anchor aborts), one edit each, grouped
  in classes: dropped bracket, unterminated string, broken indent, use before declaration,
  wrong tuple arity, wrong argument count, duplicate declaration, missing `=>` body, function
  writes a global, budget overflow. A mutant is **caught** only if a finding of its expected
  class lands on the mutated statement (or the stated consequence line), not merely "some
  finding somewhere".
- Controls: edits that keep the file valid (comments, blank lines, re-wrap, consistent
  rename, LF line ends). They must stay at zero findings.
- `compare.py` and `add_fp.py` are calibrated the same way (they are gates too): seeded
  contract breaks must be reported, the baseline against itself must be clean, `add_fp`
  must refuse a file that lacks a name or already carries the block.
- Writes `checks/T.json` and `scratch/T_mutants.md`.

## 5. `tools/compare.py <old> <new> [--region A B]`

- Inputs (J-5): position by position. Same variable and kind → kept. Different variable, and
  neither variable exists in the other file → replaced in place (reported). Anything else →
  order violation. Inputs beyond the old count → appended.
- Plot-family (J-6): the old `(kind, title)` list must be a prefix of the new one; the rest are
  appended. `alertcondition` and `alert()` texts must be byte-identical.
- `request.security` and `request.*` counts, old and new.
- Region: the bytes of old lines A..B must occur exactly once in the new file, on a line
  boundary; the new line range is reported. Otherwise the first differing lines are shown.
- Outside assignments: variables declared at global scope inside the region; every `:=` or
  compound assignment (also to a field) outside the region whose target resolves to one of
  them through the gate's scopes (a local of the same name does not count).

## 6. `tools/add_fp.py <in> <out>`

- The block is one constant text; only its line ends follow the input file. It is appended
  after the last line, so its two plots are last.
- Before writing: every name it reads must be a global of `<in>` (and the fields it reads must
  be fields of the declared type); every name it declares must be free; plot budget must allow
  two more; the result must pass the structural gate. Any failure lists the names and writes
  nothing.
- Design of the block, all from baseline constructs:
  - one helper in the style of `f_mmBlock` (typed local, `if not na(…)`, last expression):
    `v = 999983`; if the value is not na, `v := int(math.round(x)) + 1000000000`;
    returns `(h * 1000003 + v) % 2147483647`. All `%` operands are `int`, as at baseline
    lines 492 and 1759. The largest intermediate is 2.15e15, exact in 64-bit integers and in
    doubles.
  - prices enter as `p / syminfo.mintick`, ratios as `r * 10000`; the helper rounds, so the
    hashed values are `math.round(p / syminfo.mintick)` and `math.round(r * 10000)`. na
    survives the arithmetic and is mapped in the helper.
  - bools as `b ? 1 : 0`; the owned unit as `owned ? unit.id : int(na)` (baseline line 2713);
    the policy as `not na(pol) ? pol.bias : int(na)` (baseline line 3436).
  - `var int fpCore = 0`, `var int fpMods = 0`, updated inside one `if barstate.isconfirmed`.
  - `plot(fpCore, "FP core", display = display.data_window, precision = 0)` and the same for
    `"FP modules"` (baseline line 2904).
- Field order is the brief's, nothing added, nothing dropped: 29 values in core, 17 in modules.

## 7. Open points I expect to report

- Which numeric type the hash state has (int, see above) against the task note that `%` on
  floats is in the baseline: `math.floor` returns int in Pine, so the baseline shows int `%`.
- The plot budget is counted in calls, as PLAN §0 does. TradingView counts some calls more
  than once (series colours); not measured here.
