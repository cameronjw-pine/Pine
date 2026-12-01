#!/usr/bin/env python3
"""add_fp.py - append the regression-fingerprint block to any version of the engine (brief T).

Usage:  python3 add_fp.py <in.pine> <out.pine>
Exit:   0 written, 1 refused (reasons listed, nothing written), 2 cannot run.

The block is the same text for every version; only its line ends follow the input file. It is
appended after the last line, so its two plots, "FP core" and "FP modules", are the last two.
It is refused when a name it reads is not a global of <in>, when a field it reads is not in the
declared type, when a bool or a number it reads is declared as something else, when one of its
own names is taken, when two more plots do not fit the budget, or when the result does not pass
the structural gate. Nothing here compiles Pine: the block uses baseline constructs only (J-8).
"""
from __future__ import annotations

import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_gate  # noqa: E402

# What the block reads, in hash order (PLAN brief T, item 4). kind: how the value enters the hash.
CORE = [("dayKey", "int"), ("dayRoll", "bool"), ("weekendReopen", "bool"), ("degraded", "bool"), ("owned", "bool"),
        ("unit.id", "owned"), ("unit.ownerDay", "owned"), ("unit.size", "owned-price"),
        ("pol.bias", "policy"), ("pol.objective", "policy"), ("activeObjective", "int"), ("installEvent", "bool"),
        ("judasFire", "bool"), ("nyVarFire", "bool"), ("reachPub", "bool"), ("reachExt", "bool"),
        ("sdLockout", "bool"), ("touchCount", "int"), ("bigConsec", "int"), ("overshoot", "bool"),
        ("londonBroke", "bool"), ("maxUp", "ratio"), ("maxDn", "ratio"), ("tgtRaw", "price"), ("xraySig", "int"),
        ("sigAge", "int"), ("gmtHeldSides", "int"), ("lastRejectReason", "int"), ("pendDropped", "int")]
MODULES = [("volumeMask", "int"), ("swingPhase", "int"), ("mmCB", "int"), ("mmCS", "int"), ("mmHB", "int"),
           ("mmHS", "int"), ("mm4B", "int"), ("mm4S", "int"), ("mmDB", "int"), ("mmDS", "int"),
           ("obEvents", "size"), ("cotQualified", "int"), ("governingSup", "price"), ("governingRes", "price"),
           ("dollarVerdict", "int"), ("vWeekTrend", "int"), ("vDayTrend", "int")]
OWN_NAMES = ["f_fpMix", "fpCore", "fpMods"]
FIELDS = {"unit": ["id", "ownerDay", "size"], "pol": ["bias", "objective"]}

SOURCE = {
    "int": "{n}", "bool": "{n} ? 1 : 0", "ratio": "{n} * 10000", "price": "{n} / syminfo.mintick",
    "owned": "owned ? {n} : int(na)", "owned-price": "owned ? {n} / syminfo.mintick : float(na)",
    "policy": "not na(pol) ? {n} : int(na)", "size": "{n}.size()",
}

HEAD = """\
// ─── Regression fingerprint. Appended by tools/add_fp.py: not part of the engine, and it changes nothing above.
// Two rolling hashes, to compare two versions on one chart bar by bar: equal inputs give equal numbers.
// Confirmed bars only: h := (h * 1000003 + x) % 2147483647. na counts as 999983. Every other value is rounded
// to an integer and offset by 1000000000, so a negative stays positive (down to -1000000000).
// Prices enter in ticks (p / syminfo.mintick), ratios × 10000, bools as 1 or 0.
f_fpMix(int h, float x) =>
    int v = 999983
    if not na(x)
        v := int(math.round(x)) + 1000000000
    (h * 1000003 + v) % 2147483647
var int fpCore = 0
var int fpMods = 0
if barstate.isconfirmed
"""
TAIL = """\
plot(fpCore, "FP core", display = display.data_window, precision = 0)
plot(fpMods, "FP modules", display = display.data_window, precision = 0)
"""


def block_text():
    """The block, LF line ends, final newline. Identical for every version of the engine."""
    rows = ["    fpCore := f_fpMix(fpCore, %s)" % SOURCE[k].format(n=n) for n, k in CORE]
    rows += ["    fpMods := f_fpMix(fpMods, %s)" % SOURCE[k].format(n=n) for n, k in MODULES]
    return HEAD + "\n".join(rows) + "\n" + TAIL


def names_read():
    """Global names the block reads, each once, in first-use order."""
    out = []
    for n, k in CORE + MODULES:
        for g in ([n.split(".")[0]] + (["owned"] if k.startswith("owned") else [])):
            if g not in out:
                out.append(g)
    return out


def kind_of(decl):
    """'bool', 'number', 'other:<type>' or None (cannot tell) for a global's declaration."""
    t = decl.get("type")
    if t:
        return "bool" if t == "bool" else "number" if t in ("int", "float") else "other:" + t
    e = decl.get("expr")
    while e is not None and e[0] == "paren":
        e = e[1]
    if e is None:
        return None
    if (e[0] == "bin" and e[1] in ("and", "or", "==", "!=", "<", "<=", ">", ">=")) or (e[0] == "unary" and e[1] == "not") \
            or e[0] == "const":
        return "bool"
    if e[0] == "num":
        return "number"
    return None


def check(gate):
    """Reasons why the block cannot be appended to the analysed file. Empty list: it can."""
    why, g = [], gate.gscope.names
    missing = [n for n in names_read() if n not in g]
    if missing:
        why.append("not declared at global scope in the input: " + ", ".join(missing))
    for var, fields in FIELDS.items():
        if var in g:
            t = g[var].get("type")
            have = gate.types.get(t, {}).get("fields")
            if have is None:
                why.append("'%s' is not declared with a user type (found %r), so its fields %s cannot be checked"
                           % (var, t, ", ".join(fields)))
            else:
                lost = [f for f in fields if f not in have]
                if lost:
                    why.append("type %s of '%s' has no field: %s" % (t, var, ", ".join(lost)))
    for n, k in CORE + MODULES:
        root = n.split(".")[0]
        if root not in g or "." in n:
            continue
        got = kind_of(g[root])
        if k == "size":
            if not (g[root].get("type") or "").startswith("array<"):
                why.append("'%s' is not declared as an array (found %r): .size() is not confirmed"
                           % (n, g[root].get("type")))
        elif k == "bool" and got != "bool":
            why.append("'%s' must be a bool for '%s ? 1 : 0' (%s)" % (n, n, "declared as " + got.split(":")[-1] if got
                       else "untyped, and its right side is not a comparison or a logical expression"))
        elif k != "bool" and got is not None and got != "number":
            why.append("'%s' must be a number, but is %s" % (n, "a bool" if got == "bool" else got.split(":")[-1]))
    if "owned" in g and kind_of(g["owned"]) != "bool":
        why.append("'owned' must be a bool for 'owned ? ... : ...'")
    taken = [n for n in OWN_NAMES if n in g or n in gate.funcs]
    if taken:
        why.append("the block's own names are already declared (is the block already there?): " + ", ".join(taken))
    if len(gate.plots) + 2 > pine_gate.PLOT_BUDGET:
        why.append("%d plot-family calls already: two more exceed the budget of %d"
                   % (len(gate.plots), pine_gate.PLOT_BUDGET))
    return why


def add_fp(raw):
    """(output bytes or None, reasons, facts). `raw` is the input file's bytes."""
    text = raw.decode("utf-8")
    gate = pine_gate.analyze(text, "<in>")
    why = check(gate)
    eol = "\r\n" if "\r\n" in text else "\n"
    block = block_text().replace("\n", eol)
    out = text + ("" if text.endswith("\n") else eol) + block
    facts = {"names_read": names_read(), "core_values": len(CORE), "module_values": len(MODULES),
             "block_lines": block_text().count("\n"), "eol": "CRLF" if eol == "\r\n" else "LF",
             "input_gate_findings": len(gate.findings)}
    if why:
        return None, why, facts
    after = pine_gate.analyze(out, "<out>")
    if after.findings:
        why += ["the result does not pass the structural gate: line %d [%s] %s" % (f["line"], f["check"], f["message"])
                for f in after.findings[:10]]
        return None, why, facts
    last = [(p["kind"], p["title"]) for p in after.plots[-2:]]
    if last != [("plot", "FP core"), ("plot", "FP modules")]:
        return None, ["the two FP plots are not the last two plot-family calls: %r" % last], facts
    facts["plot_family_after"] = len(after.plots)
    return out.encode("utf-8"), [], facts


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0].startswith("-"):
        sys.stderr.write(__doc__)
        return 2
    src, dst = argv
    if os.path.abspath(src) == os.path.abspath(dst):
        sys.stderr.write("add_fp: <out> must not be <in>\n")
        return 2
    try:
        raw = open(src, "rb").read()
        out, why, facts = add_fp(raw)
    except (OSError, UnicodeDecodeError) as exc:
        sys.stderr.write("add_fp: %s\n" % exc)
        return 2
    if out is None:
        sys.stderr.write("add_fp: refused, nothing written. %d reason(s):\n" % len(why))
        for w in why:
            sys.stderr.write("  - %s\n" % w)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    with open(dst, "wb") as fh:
        fh.write(out)
    print("add_fp: %s -> %s" % (src, dst))
    print("  in  sha256 %s" % hashlib.sha256(raw).hexdigest())
    print("  out sha256 %s" % hashlib.sha256(out).hexdigest())
    print("  %d lines appended (%s), %d values in FP core, %d in FP modules, %d names read, plot-family now %d/%d"
          % (facts["block_lines"], facts["eol"], facts["core_values"], facts["module_values"],
             len(facts["names_read"]), facts["plot_family_after"], pine_gate.PLOT_BUDGET))
    return 0


if __name__ == "__main__":
    sys.exit(main())
