#!/usr/bin/env python3
"""selftest.py - mutation calibration of the four offline tools (PLAN brief T).

Usage:  python3 selftest.py [--no-parser]
Exit:   0 every check true, 1 otherwise.
Writes  ../checks/T.json and ../scratch/T_mutants.md.

Every mutant is one anchored edit of the frozen baseline; an anchor that does not match exactly
one line aborts the run. A gate mutant counts as caught only when a finding of the expected
check lands on the expected line. Mutants are judged by the structural stage. The parser stage
is run on the baseline and on the one mutant aimed at it; its verdicts are cached by sha256.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import add_fp  # noqa: E402
import compare  # noqa: E402
import pine_gate  # noqa: E402

BASELINE = os.path.join(ROOT, "baseline", "ICT_Range_Engine_v6.6.3.pine")
BASELINE_SHA = "16a4d20731db38c5354428785ccb6d29f1b1151da5ef33fa95a9e3dcbc9c22c9"
FP_OUT = os.path.join(TOOLS, "out", "ICT_Range_Engine_v6.6.3_fp.pine")
REGION = (250, 1231)                      # PLAN 2.8: inputs 1 to 7 and the day engine
DOWNLOADS = [    # PyPI wheels under .cache/T/wheels, installed with `pip install --target .cache/T/site`
    ("pynescript-0.3.0-py3-none-any.whl", "https://files.pythonhosted.org/packages/d3/19/0e412839e6c3f42c80d53bb21f28651149ab1a8468b7a29e665df68b8b74/pynescript-0.3.0-py3-none-any.whl", "0a24fac07afad68bb9e3150fa3686f7c9b6d9316c971e91f4799abd4b921c6a1"),
    ("antlr4_python3_runtime-4.13.2-py3-none-any.whl", "https://files.pythonhosted.org/packages/89/03/a851e84fcbb85214dc637b6378121ef9a0dd61b4c65264675d8a5c9b1ae7/antlr4_python3_runtime-4.13.2-py3-none-any.whl", "fe3835eb8d33daece0e799090eda89719dbccee7aa39ef94eed3818cafa5a7e8"),
    ("click-8.5.1-py3-none-any.whl", "https://files.pythonhosted.org/packages/31/7d/164b7ffc8624fe9efb4221bf9af485d5c1e41b9ae118045d2b6dc5457d8b/click-8.5.1-py3-none-any.whl", "8bb5376d2006950386f8c6427613334a2acadc5f559cb80e638d00b4df957e37"),
]


class Edit:
    """Anchored edits on the baseline's lines. `at` is the 1-based line the mutant is expected on."""

    def __init__(self, lines):
        self.l, self.at = list(lines), None

    def idx(self, anchor):
        pre = anchor[:-1] if anchor.endswith("…") else None
        hits = [i for i, s in enumerate(self.l) if (s.startswith(pre) if pre is not None else s == anchor)]
        if len(hits) != 1:
            raise SystemExit("selftest: anchor matches %d lines, expected 1: %r" % (len(hits), anchor))
        return hits[0]

    def sub(self, anchor, old, new):
        i = self.idx(anchor)
        if self.l[i].count(old) != 1:
            raise SystemExit("selftest: %r occurs %d times in the anchored line" % (old, self.l[i].count(old)))
        self.l[i], self.at = self.l[i].replace(old, new), i + 1

    def drop(self, anchor):                 # expected on the line above (the header left without a body)
        i = self.idx(anchor)
        del self.l[i]
        self.at = i

    def add(self, anchor, *new):            # expected on the first inserted line
        i = self.idx(anchor)
        self.l[i + 1:i + 1] = new
        self.at = i + 2

    def move(self, anchor, n, dest=None):   # n lines from anchor to after dest (or to the end of the file)
        i = self.idx(anchor)
        block = self.l[i:i + n]
        del self.l[i:i + n]
        j = self.idx(dest) if dest is not None else len(self.l) - 1
        self.l[j + 1:j + 1] = block
        self.at = j + 2

    def tail(self, *new):
        self.at = len(self.l) + 1
        self.l += new

    def everywhere(self, old, new):
        self.l = [s.replace(old, new) for s in self.l]

    def text(self):
        return "\r\n".join(self.l)


# shorthand for long anchors
L616 = '[poEnd, poHi, poLo, poT0, poStartObs, poEndObs, poContig] = po.track(f_in("0000-0030"), brk, weekendReopen, "0000-0030")'
L619 = "         border_color = color.new(ink, 100), bgcolor = color.new(ink, 92)))"
L877 = "        [snH, snL, snS] = f_snapRange(srcHi, srcLo, grid)"
L1308 = '[vWHi, vWLo, vWeekTrend] = request.security(syminfo.tickerid, "W", f_modStructure(), lookahead = barmerge.lookahead_on)'
L1311 = "     [ta.highest(high, v8Range)[1], ta.lowest(low, v8Range)[1], ta.ema(close, 9)[1],…"
L1803 = "    [time[lag], time_close[lag], time[lag + 1],…"
L1805 = "[mmNT, mmNEnd, mmNPrev,…"
L2559 = "            g.tierBar(own, false, true, levels, manualRes, manualSup, dayHigh, dayLow, premise, parent, events)"
PLOT1206 = 'plot(showXray ? smCum : float(na), "X-Ray professional (selected model)", accent, 1)'

# (id, class, edit in words, edit, expected check, where: None = edited line | offset | anchor of another line)
MUTANTS = [
    ("A1", "dropped bracket", "')' of a one-line call removed", lambda e: e.sub("hNY = hour(time, tzNY)", "tzNY)", "tzNY"), "bracket", None),
    ("A2", "dropped bracket", "']' of a tuple of names removed", lambda e: e.sub(L616, "poContig]", "poContig"), "bracket", None),
    ("A3", "dropped bracket", "last ')' of a wrapped call removed", lambda e: e.sub(L619, "92)))", "92))"), "bracket", -1),
    ("A4", "dropped bracket", "'(' of a function header removed", lambda e: e.sub("f_in(string sess) =>", "f_in(", "f_in "), "bracket", None),
    ("B1", "unterminated string", "closing quote removed", lambda e: e.sub('tzNY = "America/New_York"', 'York"', "York"), "quote", None),
    ("C1", "broken indent", "first body line of a function at 3 spaces", lambda e: e.sub("    int pos = isEnd ? 5 : 0", "    int", "   int"), "indent", None),
    ("C2", "broken indent", "block line at 5 spaces", lambda e: e.sub("    took15 := false", "    took15", "     took15"), "indent", None),
    ("C3", "broken indent", "wrapped line moved from 9 to 8 spaces", lambda e: e.sub(L619, "         border_color", "        border_color"), "indent", None),
    ("C4", "broken indent", "statement two levels under its if", lambda e: e.sub("    dayKey := nyDate", "    dayKey", "        dayKey"), "indent", None),
    ("C5", "broken indent", "only line of a block dedented to column 0", lambda e: e.sub("    took15 := true", "    took15", "took15"), "body", -1),
    ("C6", "broken indent", "wrapped line at 3 spaces under a statement at 4", lambda e: e.sub("         color = color.new(#5b7fa6, 30), width = 1)", "         color = ", "   color = "), "indent", None),
    ("D1", "use before declaration", "a name misspelt where it is read", lambda e: e.sub("tmins = hNY * 60 + mNY", "+ mNY", "+ mNYY"), "undeclared", None),
    ("D2", "use before declaration", "global moved below its first use", lambda e: e.move('tzNY = "America/New_York"', 1, "hNY = hour(time, tzNY)"), "undeclared", "hNY = hour(time, tzNY)"),
    ("D3", "use before declaration", "function moved below its first call", lambda e: e.move("f_mmBit(int mask, int bit) =>", 2), "undeclared", "        if f_mmBit(ev, bit) and not f_mmBit(mask, bit)"),
    ("D4", "use before declaration", "local read after its block has ended", lambda e: e.sub("    float uSize = fullRng * (halfUnit ? 0.5 : 1.0)", "fullRng", "snH"), "undeclared", None),
    ("D5", "use before declaration", "method moved below its first call", lambda e: e.move("method edgeLo(OBBlock k) =>", 2), "undeclared", "        float lower = k.edgeLo()"),
    ("D6", "use before declaration", "type name misspelt in a declaration", lambda e: e.sub("var Policy pol = na", "Policy", "Policyy"), "undeclared", None),
    ("D7", "use before declaration", "':=' to a name never declared", lambda e: e.sub("    took15 := false", "took15", "took16"), "undeclared", None),
    ("E1", "wrong tuple arity", "one name fewer on the left of a user function", lambda e: e.sub(L877, "[snH, snL, snS]", "[snH, snL]"), "tuple", None),
    ("E2", "wrong tuple arity", "one value more in a function's return tuple", lambda e: e.sub("    [uH, uL, snapped]", "snapped]", "snapped, figInt]"), "tuple", L877),
    ("E3", "wrong tuple arity", "one value fewer in the literal tuple of request.security", lambda e: e.sub(L1311, ", ta.ema(close, 40)[1]]", "]"), "tuple", -1),
    ("E4", "wrong tuple arity", "one name more on request.security of a user function", lambda e: e.sub(L1308, "vWeekTrend]", "vWeekTrend, vWeekExtra]"), "tuple", None),
    ("E5", "wrong tuple arity", "one value fewer in f_mmPacket's 19-tuple", lambda e: e.sub(L1803, ", gap[lag]]", "]"), "tuple", L1805),
    ("E6", "wrong tuple arity", "a tuple-returning function given to one name", lambda e: e.add(L877, "        float tProbe = f_snapRange(srcHi, srcLo, grid)"), "tuple", None),
    ("F1", "wrong argument count", "one argument fewer to a user function", lambda e: e.sub('        f_lvl(unit.sourceStart, eq, tEnd, color.new(ink, 45), "dot", 1)', '"dot", 1)', '"dot")'), "call", None),
    ("F2", "wrong argument count", "one argument more to a user function", lambda e: e.sub("nyDate = f_ymd(time)", "f_ymd(time)", "f_ymd(time, tzNY)"), "call", None),
    ("F3", "wrong argument count", "one argument more to a method", lambda e: e.sub("    seedPool.cap(daysKeep)", "daysKeep)", "daysKeep, 1)"), "call", None),
    ("F4", "wrong argument count", "one argument fewer to a method", lambda e: e.sub(L2559, ", parent, events)", ", parent)"), "call", None),
    ("F5", "wrong argument count", "one positional value too many in .new", lambda e: e.sub("                    p.atExtreme := MMCandle.new(hi, op, lo, b.t)", "b.t)", "b.t, 0)"), "call", None),
    ("F6", "wrong argument count", "a field name that does not exist in .new", lambda e: e.sub("    pol := Policy.new(unitId = unit.id,…", "bias = dir", "biass = dir"), "call", None),
    ("G1", "duplicate declaration", "global declared twice", lambda e: e.add("var int dayKey = na", "var int dayKey = na"), "duplicate", None),
    ("G2", "duplicate declaration", "function declared twice", lambda e: e.add("    devSeed + (k - 1) * devStep", "f_rung(int k) =>", "    devSeed + (k - 1) * devStep"), "duplicate", None),
    ("G3", "duplicate declaration", "tuple name that is already a global", lambda e: e.sub("[flEnd, flHi, flLo,…", "flHi", "poHi"), "duplicate", None),
    ("G4", "duplicate declaration", "local declared twice in one block", lambda e: e.sub("    float uL = srcLo", "float uL", "float uH"), "duplicate", None),
    ("G5", "duplicate declaration", "method overload declared twice", lambda e: e.add("        line.delete(a.shift())", "method cap(array<line> a, int n) =>", "    while a.size() > n", "        line.delete(a.shift())"), "duplicate", None),
    ("G6", "duplicate declaration", "type declared twice", lambda e: e.add("    int objReason", "type Policy", "    int unitId"), "duplicate", None),
    ("H1", "missing => body", "body of a function deleted", lambda e: e.drop("    devSeed + (k - 1) * devStep"), "body", None),
    ("H2", "missing => body", "'=>' removed from a function header", lambda e: e.sub("f_rung(int k) =>", " =>", ""), "syntax", None),
    ("H3", "missing => body", "body of a method deleted", lambda e: e.drop("    k.state == 2 and k.breaker ? k.l : k.c"), "body", None),
    ("H4", "missing => body", "value of a switch arm deleted", lambda e: e.sub("            => 0.0", "=> 0.0", "=>"), "body", None),
    ("H5", "missing => body", "body of an if deleted", lambda e: e.drop("    took15 := false"), "body", None),
    ("I1", "function writes a global", "':=' to a global inside a function", lambda e: e.add("f_retire() =>", "    xraySig := 0"), "scope", None),
    ("J1", "budget overflow", "8 plots appended (65 plot-family calls)", lambda e: e.tail(*['plot(close, "T budget %d")' % k for k in range(8)]), "budget", 7),
    ("J2", "budget overflow", "29 requests appended (41 request.* calls)", lambda e: e.tail(*['tBudget%d = request.security(syminfo.tickerid, "D", close)' % k for k in range(29)]), "budget", 28),
    ("K1", "other syntax", "an operator deleted", lambda e: e.sub("tmins = hNY * 60 + mNY", "60 + mNY", "60 mNY"), "syntax", None),
    ("K2", "other syntax", "a statement between an if block and its else if", lambda e: e.add("    lastFullOK := false", "tProbe = 0"), "syntax", 1),
    ("P1", "other syntax", "comma between the first two arguments of indicator() deleted (aimed at the parser stage too)", lambda e: e.sub('indicator("ICT Range Engine v6.6.3 —…', 'Modules", "ICT', 'Modules" "ICT'), "syntax", None),
]

PROBE = ["f_tProbe() =>", "    float h1 = high[1]", "    var float sB = na", "    int ev = 0",
         "    if h1 > high[2] and h1 > high", "        sB := h1", "        ev += 1",
         "    [sB, sB, sB, sB, sB, sB, sB, sB, sB, sB, sB, sB, ev]",
         "[tA, tB, tC, tD, tE, tF, tG, tH, tI, tJ, tK, tL, tEv] = f_tProbe()"]
# edits that keep the file valid: zero findings required
CONTROLS = [
    ("Z1", "blank line and comment line inside a block", lambda e: e.add("    took15 := false", "", "    // a comment")),
    ("Z2", "one-line call re-wrapped with a 5-space line", lambda e: e.sub("hNY = hour(time, tzNY)", "hour(time, tzNY)", "hour(time,\r\n     tzNY)")),
    ("Z3", "a local renamed in every place", lambda e: e.everywhere("snH", "snapHigh")),
    ("Z4", "'=' for ':=' inside a block: a new local, legal Pine, reported as a shadowing note", lambda e: e.sub("    took15 := false", ":=", "=")),
    ("Z5", "a function with var state returning a 13-tuple, called once (the shape of PLAN 2.3)", lambda e: e.tail(*PROBE)),
]


def judge(base, m):
    mid, cls, what, fn, expect, where = m
    e = Edit(base)
    fn(e)
    g = pine_gate.analyze(e.text(), mid)
    line = e.idx(where) + 1 if isinstance(where, str) else e.at + (where or 0)
    hits = [f for f in g.findings if f["check"] == expect and f["line"] == line]
    shown = hits[0] if hits else (g.findings[0] if g.findings else None)
    return {"id": mid, "class": cls, "edit": what, "line": line, "expected": expect, "caught": bool(hits),
            "findings": len(g.findings), "checks": sorted({f["check"] for f in g.findings}),
            "message": ("line %d [%s] %s" % (shown["line"], shown["check"], shown["message"])) if shown else "none"}, e


def tool_mutants(base, raw):
    """Seeded breaks for compare.py and add_fp.py. Each is caught only by the named reason."""
    out = []

    def cmp(mid, what, fn, pick, extra=False):
        e = Edit(base)
        fn(e)
        rep = compare.compare(raw, e.text().encode("utf-8"), REGION)
        reasons = pick(rep)
        out.append({"id": mid, "tool": "compare.py", "edit": what, "extra": extra,
                    "caught": bool(reasons) and not rep["clean"], "message": str(reasons[0])[:160] if reasons else "none"})

    def fp(mid, what, text, needle, extra=False, must_pass_gate=True):
        gate_ok = not pine_gate.analyze(text, mid).findings
        res, why, _ = add_fp.add_fp(text.encode("utf-8"))
        hit = [w for w in why if needle in w]
        out.append({"id": mid, "tool": "add_fp.py", "edit": what, "extra": extra,
                    "caught": res is None and bool(hit) and (gate_ok or not must_pass_gate),
                    "message": hit[0][:160] if hit else "none"})

    cmp("T1", "an input moved out of order (snap00 after snap20)",
        lambda e: e.move('snap00 = input.bool(true, "00", group = gU, inline = "st")', 1,
                         'snap20 = input.bool(true, "20", group = gU, inline = "st")'),
        lambda r: r["inputs"]["violations"])
    cmp("T2", "a plot inserted after the sixth plot-family call",
        lambda e: e.add(PLOT1206, 'plot(close, "T probe")'), lambda r: r["plots"]["violations"])
    cmp("T3", "one character changed inside old lines 250..1231",
        lambda e: e.sub("tmins = hNY * 60 + mNY", "60", "61"),
        lambda r: [] if r["region"]["identical"] else [v for v in r["violations"] if "byte-identical" in v], True)
    cmp("T4", "':=' at the end of the file to a variable declared inside lines 250..1231",
        lambda e: e.tail("if barstate.isconfirmed", "    touchCount := 0"),
        lambda r: [v for v in r["violations"] if "assigns a variable declared inside the region" in v], True)
    e = Edit(base)
    e.everywhere("pendDropped", "pendDroppedX")
    fp("T5", "a name the block reads is missing (pendDropped renamed in every place)", e.text(),
       "not declared at global scope in the input: pendDropped")
    e = Edit(base)
    e.tail(*['plot(close, "T budget %d")' % k for k in range(6)])
    fp("T6", "63 plot-family calls: no room for two more", e.text(), "exceed the budget")
    once, _, _ = add_fp.add_fp(raw)
    fp("T7", "the block is already in the file", once.decode("utf-8"), "already declared", True)
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    t_start = time.time()
    raw = open(BASELINE, "rb").read()
    text = raw.decode("utf-8")
    base = text.split("\r\n")
    assert "\r\n".join(base) == text
    T = {"brief": "T", "baseline": os.path.relpath(BASELINE, ROOT), "baseline_sha256": hashlib.sha256(raw).hexdigest()}
    T["baseline_sha256_matches_plan"] = T["baseline_sha256"] == BASELINE_SHA

    # 1. the gate on the baseline
    vocab = [pine_gate.Gate(pine_gate.read_text(f), f) for f in pine_gate.default_vocab_files()]
    g = pine_gate.analyze(text, BASELINE, vocab)
    rep = g.report()
    kinds = rep["budgets"]["plot_family"]["by_kind"]
    T["gate_passes_baseline_zero_findings"] = not g.findings
    T["baseline_notes"] = len(g.notes)
    T["budget_plots_57"] = len(g.plots) == 57 and kinds == {"plot": 43, "plotshape": 4, "bgcolor": 1, "alertcondition": 9}
    T["budget_requests_12"] = len(g.requests) == 12
    T["inputs_128"] = len(g.inputs) == 128 and (g.inputs[0]["line"], g.inputs[-1]["line"]) == (252, 1684)
    T["tuple_arity_sites_checked"] = rep["tuple_sites_checked"]
    T["tuple_arity_sites_all_verified"] = rep["tuple_sites_checked"] == len(g.tuple_sites) > 0
    T["counts"] = dict(rep["stats"], lines=rep["lines"], eol=rep["eol"], final_newline=rep["final_newline"],
                       plot_family=kinds, requests_expanded=rep["budgets"]["requests"]["expanded_through_call_sites"])
    T["counts_match_plan_section_0"] = (rep["stats"]["types"], rep["stats"]["methods"], rep["stats"]["functions"],
                                        rep["stats"]["global_var_keyword"]) == (12, 26, 70, 165)
    t_gate = time.time()

    # 2. mutants and controls, structural stage
    rows, p1_text = [], None
    for m in MUTANTS:
        row, e = judge(base, m)
        rows.append(row)
        if m[0] == "P1":
            p1_text = e.text()
    controls = []
    for cid, what, fn in CONTROLS:
        e = Edit(base)
        fn(e)
        c = pine_gate.analyze(e.text(), cid)
        controls.append({"id": cid, "edit": what, "findings": len(c.findings),
                         "shadow_notes": sum(1 for n in c.notes if n["kind"] == "shadow"),
                         "message": "line %d [%s] %s" % (c.findings[0]["line"], c.findings[0]["check"],
                                                         c.findings[0]["message"]) if c.findings else "none"})
    lf = pine_gate.analyze(text.replace("\r\n", "\n") + "\n", "Z6")
    controls.append({"id": "Z6", "edit": "LF line ends and a final newline", "findings": len(lf.findings),
                     "shadow_notes": 0, "message": "none" if not lf.findings else lf.findings[0]["message"]})
    T["mutants_total"] = len(rows)
    T["mutants_caught"] = sum(r["caught"] for r in rows)
    T["mutants_all_caught"] = T["mutants_caught"] == T["mutants_total"] >= 12
    T["mutant_classes"] = len({r["class"] for r in rows})
    T["mutant_classes_at_least_six"] = T["mutant_classes"] >= 6
    T["controls_total"] = len(controls)
    T["controls_clean"] = all(c["findings"] == 0 for c in controls) and controls[3]["shadow_notes"] == 1
    T["catch_matrix"] = "ict-re/scratch/T_mutants.md"

    # 3. the other tools
    same = compare.compare(raw, raw, REGION)
    T["compare_baseline_with_itself_clean"] = same["clean"] and same["region"]["new_lines"] == list(REGION) \
        and same["outside"]["region_variables"] > 0
    tools = tool_mutants(base, raw)
    T["tool_mutants_total"] = len(tools)
    T["tool_mutants_caught"] = sum(t["caught"] for t in tools)
    T["tool_mutants_all_caught"] = T["tool_mutants_caught"] == len(tools)

    # 4. the fingerprint variant on disk
    fresh, why, facts = add_fp.add_fp(raw)
    fp_raw = open(FP_OUT, "rb").read() if os.path.exists(FP_OUT) else b""
    fg = pine_gate.analyze(fp_raw.decode("utf-8"), FP_OUT, vocab)
    T["fp_names_all_declared"] = not add_fp.check(g) and all(n in g.gscope.names for n in add_fp.names_read())
    T["fp_out_file_is_current"] = fresh is not None and fresh == fp_raw
    T["fp_plots_are_the_last_two"] = [(p["kind"], p["title"]) for p in fg.plots[-2:]] == [("plot", "FP core"), ("plot", "FP modules")] \
        and [(p["kind"], p["title"]) for p in fg.plots[:-2]] == [(p["kind"], p["title"]) for p in g.plots]
    T["fp_block_j8_notes"] = [n["message"] for n in fg.notes if n["kind"] == "j8"]
    T["fp_block_uses_baseline_built_ins_only"] = bool(fp_raw) and not T["fp_block_j8_notes"]
    fp_vs = compare.compare(raw, fp_raw, REGION) if fp_raw else {"clean": False, "plots": {"appended": []}}
    T["compare_baseline_with_fp_variant_clean"] = fp_vs["clean"] and len(fp_vs["plots"]["appended"]) == 2
    T["fp"] = dict(facts, file=os.path.relpath(FP_OUT, ROOT), sha256=hashlib.sha256(fp_raw).hexdigest(),
                   plot_family=len(fg.plots), refusal_reasons=why)
    t_tools = time.time()

    # 5. parser stage: the baseline, the one mutant aimed at it, and the cached verdict of the fp variant
    T["parser_stage_accepts_baseline"] = T["parser_stage_rejects_its_mutant"] = None
    cache = {}
    try:
        cache = json.load(open(pine_gate.PARSER_CACHE))
    except Exception:
        pass
    fp_verdict = cache.get(T["fp"]["sha256"], {"status": "not cached"})
    if "--no-parser" in argv:
        T["parser_path"] = "stage S only (stage P skipped: --no-parser)"
    else:
        os.makedirs(os.path.join(pine_gate.CACHE_DIR, "mutants"), exist_ok=True)
        p1 = os.path.join(pine_gate.CACHE_DIR, "mutants", "P1.pine")
        with open(p1, "wb") as fh:
            fh.write(p1_text.encode("utf-8"))
        v = pine_gate.run_parser([BASELINE, p1])
        vb, vm = v[BASELINE], v[p1]
        if vb["status"] in ("ok", "error"):
            T["parser_stage_accepts_baseline"] = vb["status"] == "ok"
            T["parser_stage_rejects_its_mutant"] = vm["status"] == "error"
            T["parser_path"] = ("stage P available: %s parses the baseline unmodified (%s s%s); the gate runs it "
                                "when importable and always runs stage S" % (vb.get("parser"), vb.get("seconds"),
                                                                             ", cached" if vb.get("cached") else ""))
            for r in rows:
                if r["id"] == "P1":
                    r["parser"] = "%s: %s (line %s)" % (vm["status"], vm.get("detail"), vm.get("line"))
        else:
            T["parser_path"] = "stage S only (stage P %s: %s)" % (vb["status"], vb.get("detail"))
    T["fp_variant_parser_stage"] = fp_verdict.get("status")
    T["fp_variant_passes_gate"] = bool(fp_raw) and not fg.findings and fp_verdict.get("status") != "error"

    # 6. calibration against pynescript's AST, when the facts are in the cache
    T["gate_reading_agrees_with_pynescript_ast"] = None
    facts_json = os.path.join(pine_gate.CACHE_DIR, "calib", "baseline_ast_facts.json")
    script = os.path.join(ROOT, "scratch", "T_ast_compare.py")
    if os.path.exists(facts_json) and os.path.exists(script):
        r = subprocess.run([sys.executable, script, BASELINE, facts_json], capture_output=True, text=True)
        T["gate_reading_agrees_with_pynescript_ast"] = r.returncode == 0
        T["ast_comparison"] = [x.strip() for x in r.stdout.splitlines() if x.strip()][:10]

    T["downloads"] = []
    for name, url, sha in DOWNLOADS:
        local = os.path.join(pine_gate.CACHE_DIR, "wheels", name)
        T["downloads"].append({"url": url, "sha256": sha, "local_copy_matches":
                               hashlib.sha256(open(local, "rb").read()).hexdigest() == sha if os.path.exists(local) else None})
    T["seconds"] = {"gate_on_baseline": round(t_gate - t_start, 1), "mutants_and_tools": round(t_tools - t_gate, 1),
                    "total": round(time.time() - t_start, 1)}
    bools = {k: v for k, v in T.items() if isinstance(v, bool)}
    T["true"], T["total"] = sum(bools.values()), len(bools)
    T["false_keys"] = sorted(k for k, v in bools.items() if not v)
    T["null_keys"] = sorted(k for k, v in T.items() if v is None)

    with open(os.path.join(ROOT, "checks", "T.json"), "w", encoding="utf-8") as fh:
        json.dump(T, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    write_matrix(T, rows, controls, tools)
    print("selftest: %d/%d checks true%s" % (T["true"], T["total"], "" if not T["false_keys"] else "; false: " + ", ".join(T["false_keys"])))
    print("  baseline: %d findings · mutants %d/%d caught in %d classes · controls %d/%d clean · tool mutants %d/%d"
          % (len(g.findings), T["mutants_caught"], T["mutants_total"], T["mutant_classes"],
             sum(c["findings"] == 0 for c in controls), len(controls), T["tool_mutants_caught"], len(tools)))
    print("  %s" % T["parser_path"])
    print("  %.0f s; wrote checks/T.json and scratch/T_mutants.md" % T["seconds"]["total"])
    for r in rows + tools:
        if not r["caught"]:
            print("  NOT CAUGHT %s: %s -> %s" % (r["id"], r["edit"], r["message"]))
    return 0 if not T["false_keys"] else 1


def write_matrix(T, rows, controls, tools):
    def cell(s):
        return str(s).replace("|", "\\|")
    out = ["# Brief T — catch matrix", "",
           "Written by `tools/selftest.py`. Baseline sha256 `%s`, structural stage: %s findings."
           % (T["baseline_sha256"][:16], "0" if T["gate_passes_baseline_zero_findings"] else "SOME"),
           "A gate mutant is caught only when a finding of the expected check lands on the expected line.", "",
           "## Gate mutants: %d of %d caught, %d classes" % (T["mutants_caught"], T["mutants_total"], T["mutant_classes"]), "",
           "| id | class | edit | line | expected | caught | all findings | finding |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append("| %s | %s | %s | %d | %s | %s | %d (%s) | %s |" % (
            r["id"], r["class"], cell(r["edit"]), r["line"], r["expected"], "yes" if r["caught"] else "**NO**",
            r["findings"], ", ".join(r["checks"]), cell(r["message"][:150])))
    p1 = [r for r in rows if r["id"] == "P1" and "parser" in r]
    out += ["", "Parser stage (run on the baseline and on P1 only): %s" % T["parser_path"]]
    if p1:
        out.append("P1 under the parser stage: %s" % cell(p1[0]["parser"]))
    out += ["", "## Controls (valid edits): %d of %d with zero findings" % (sum(c["findings"] == 0 for c in controls), len(controls)), "",
            "| id | edit | findings | shadowing notes | first finding |", "|---|---|---|---|---|"]
    for c in controls:
        out.append("| %s | %s | %d | %d | %s |" % (c["id"], cell(c["edit"]), c["findings"], c["shadow_notes"], cell(c["message"][:120])))
    out += ["", "## Mutants for the other tools: %d of %d caught" % (T["tool_mutants_caught"], len(tools)), "",
            "T1, T2, T5, T6 are the four asked for; T3, T4, T7 are extra.", "",
            "| id | tool | edit | caught | reason given by the tool |", "|---|---|---|---|---|"]
    for t in tools:
        out.append("| %s | %s | %s | %s | %s |" % (t["id"], t["tool"], cell(t["edit"]), "yes" if t["caught"] else "**NO**", cell(t["message"])))
    out += ["", "Baseline against itself with `--region 250 1231`: %s." % ("clean" if T["compare_baseline_with_itself_clean"] else "NOT clean"),
            "Baseline against its `_fp` variant: %s (two plots appended)." % ("clean" if T["compare_baseline_with_fp_variant_clean"] else "NOT clean"), ""]
    with open(os.path.join(ROOT, "scratch", "T_mutants.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())
