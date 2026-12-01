#!/usr/bin/env python3
"""compare.py - contract diff between two versions of the engine (PLAN J-5, J-6, section 2.8; brief T).

Usage:  python3 compare.py <old.pine> <new.pine> [--region A B] [--json]
Exit:   0 contract kept, 1 contract broken, 2 cannot run.

Checks: input order (kept, replaced in place, appended); plot-family sequence (kept, appended);
alert texts; request.security count; with --region A B (line numbers of the OLD file): the bytes
of old lines A..B occur once in the new file, and nothing outside that range in the new file
assigns to, or calls a possibly changing method on, a variable declared inside it.
Both files are read by the structural stage of pine_gate.py (same folder).
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pine_gate  # noqa: E402

# methods that only read an object; any other call on a region variable from outside is reported
READERS = set("""size get first last copy slice includes indexof lastindexof join avg sum min max median mode
 range stdev variance keys values contains binary_search every some percentrank abs""".split())


def strings_of(tokens):
    return [t.text for t in tokens if t.kind == "str"]


def split_bytes(raw):
    """Lines as bytes, each with its own terminator, so offsets are line boundaries."""
    return raw.splitlines(keepends=True)


def compare_inputs(old, new):
    o = [(i["var"], i["kind"], i["title"]) for i in old.inputs]
    n = [(i["var"], i["kind"], i["title"]) for i in new.inputs]
    ovars, nvars = {x[0] for x in o}, {x[0] for x in n}
    out = {"old": len(o), "new": len(n), "kept": 0, "replaced": [], "appended": [], "retitled": [],
           "changed_arguments": [], "violations": []}
    for i, (ov, ok, ot) in enumerate(o):
        if i >= len(n):
            out["violations"].append("input %d '%s' has no counterpart: the new file has %d inputs" % (i + 1, ov, len(n)))
            continue
        nv, nk, nt = n[i]
        if nv == ov and nk == ok:
            out["kept"] += 1
            if nt != ot:
                out["retitled"].append({"position": i + 1, "var": ov, "old": ot, "new": nt})
            if old.inputs[i]["text"] != new.inputs[i]["text"]:
                out["changed_arguments"].append({"position": i + 1, "var": ov, "new_line": new.inputs[i]["line"]})
        elif nv == ov or (nv not in ovars and ov not in nvars):
            out["replaced"].append({"position": i + 1, "old": {"var": ov, "kind": ok, "title": ot},
                                    "new": {"var": nv, "kind": nk, "title": nt}, "new_line": new.inputs[i]["line"]})
        else:
            out["violations"].append("input position %d holds '%s' (old: '%s'): the declaration order changed"
                                     % (i + 1, nv, ov))
    for j in range(len(o), len(n)):
        nv, nk, nt = n[j]
        if nv in ovars:
            out["violations"].append("existing input '%s' now sits at position %d, after the old inputs" % (nv, j + 1))
        out["appended"].append({"position": j + 1, "var": nv, "kind": nk, "title": nt, "line": new.inputs[j]["line"]})
    return out


def compare_plots(old, new):
    o = [(p["kind"], p["title"]) for p in old.plots]
    n = [(p["kind"], p["title"]) for p in new.plots]
    out = {"old": len(o), "new": len(n), "kept": 0, "appended": [], "changed_text": [], "violations": []}
    for i, x in enumerate(o):
        if i < len(n) and n[i] == x:
            out["kept"] += 1
            if old.plots[i]["text"] != new.plots[i]["text"]:
                out["changed_text"].append({"position": i + 1, "kind": x[0], "title": x[1],
                                            "new_line": new.plots[i]["line"]})
        else:
            got = "%s %r at line %d" % (n[i][0], n[i][1], new.plots[i]["line"]) if i < len(n) else "nothing"
            out["violations"].append("plot-family position %d: old %s %r, new %s: an existing call was moved, "
                                     "removed or retitled, or a new one is not appended last" % (i + 1, x[0], x[1], got))
            break
    if not out["violations"]:
        out["appended"] = [{"position": j + 1, "kind": n[j][0], "title": n[j][1], "line": new.plots[j]["line"]}
                           for j in range(len(o), len(n))]
    return out


def compare_alerts(old, new):
    """alertcondition titles and messages, and whole alert() statements, stay byte-identical."""
    out = {"alertcondition_old": 0, "alert_old": len(old.alerts), "alert_new": len(new.alerts), "violations": []}
    oc = [p for p in old.plots if p["kind"] == "alertcondition"]
    nc = [p for p in new.plots if p["kind"] == "alertcondition"]
    out["alertcondition_old"] = len(oc)
    for i, p in enumerate(oc):
        if i >= len(nc):
            break                       # already a plot-family violation
        a = strings_of(pine_gate.Gate(p["text"]).root.children[0].toks) if p["text"] else []
        b = strings_of(pine_gate.Gate(nc[i]["text"]).root.children[0].toks) if nc[i]["text"] else []
        if a != b:
            out["violations"].append("alertcondition %d (%r): title or message text changed at new line %d"
                                     % (i + 1, p["title"], nc[i]["line"]))
    texts = [a["text"] for a in new.alerts]
    pos = 0
    for a in old.alerts:
        try:
            pos = texts.index(a["text"], pos) + 1
        except ValueError:
            out["violations"].append("alert() statement of old line %d is not in the new file unchanged" % a["line"])
    return out


def compare_region(old_raw, new_raw, a, b):
    ol, nl = split_bytes(old_raw), split_bytes(new_raw)
    out = {"old_lines": [a, b], "identical": False, "occurrences": 0, "new_lines": None, "diff": []}
    if not (1 <= a <= b <= len(ol)):
        out["error"] = "old file has %d lines; region %d..%d is outside it" % (len(ol), a, b)
        return out
    block = ol[a - 1:b]
    blob = b"".join(block)
    out["bytes"], out["sha256"] = len(blob), hashlib.sha256(blob).hexdigest()
    starts = [i for i in range(len(nl) - len(block) + 1) if nl[i] == block[0] and nl[i:i + len(block)] == block]
    out["occurrences"] = len(starts)
    if len(starts) == 1:
        out["identical"] = True
        out["new_lines"] = [starts[0] + 1, starts[0] + len(block)]
        return out
    if not starts:      # show where it differs: align the old block against the whole new file
        sm = difflib.SequenceMatcher(None, block, nl, autojunk=False)
        ops = [op for op in sm.get_opcodes() if not (op[0] == "insert" and (op[1] == 0 or op[1] == len(block)))]
        for tag, i1, i2, j1, j2 in ops:
            if tag == "equal" or len(out["diff"]) >= 12:
                continue
            out["diff"].append({"change": tag, "old_lines": [a + i1, a + i2 - 1] if i2 > i1 else None,
                                "new_lines": [j1 + 1, j2] if j2 > j1 else None,
                                "old_text": block[i1].decode("utf-8", "replace").rstrip("\r\n")[:120] if i2 > i1 else None,
                                "new_text": nl[j1].decode("utf-8", "replace").rstrip("\r\n")[:120] if j2 > j1 else None})
    return out


def outside_access(old, new, region, old_range):
    """Assignments and possibly changing calls, outside the region, on globals declared inside it."""
    out = {"region_variables": 0, "assignments": [], "calls_that_may_change": [], "skipped": None}
    if not region["identical"]:
        out["skipped"] = "the region is not located in the new file, so 'outside' is undefined"
        return out
    lo, hi = region["new_lines"]
    names = {n for n, d in new.gscope.names.items() if lo <= d["line"] <= hi}
    out["region_variables"] = len(names)

    def inside(line):
        return lo <= line <= hi

    out["assignments"] = [a for a in new.assignments
                          if a["scope"] == "global" and a["name"] in names and not inside(a["line"])]
    olo, ohi = old_range
    seen = {}
    for c in old.receiver_calls:
        if c["scope"] == "global" and not (olo <= c["line"] <= ohi):
            seen[(c["name"], c["member"])] = seen.get((c["name"], c["member"]), 0) + 1
    for c in new.receiver_calls:
        key = (c["name"], c["member"])
        if c["scope"] != "global" or c["name"] not in names or inside(c["line"]):
            continue
        if c["member"] in READERS or c["member"].startswith("get_"):
            continue
        if seen.get(key, 0) > 0:
            seen[key] -= 1              # the old file already had this call outside the region
            continue
        out["calls_that_may_change"].append(c)
    return out


def compare(old_raw, new_raw, region=None, old_name="old", new_name="new"):
    old = pine_gate.analyze(old_raw.decode("utf-8"), old_name)
    new = pine_gate.analyze(new_raw.decode("utf-8"), new_name)
    rep = {"old": {"file": old_name, "sha256": hashlib.sha256(old_raw).hexdigest(), "gate_findings": len(old.findings)},
           "new": {"file": new_name, "sha256": hashlib.sha256(new_raw).hexdigest(), "gate_findings": len(new.findings)},
           "inputs": compare_inputs(old, new), "plots": compare_plots(old, new), "alerts": compare_alerts(old, new)}
    sec = [sum(1 for r in g.requests if r["function"] == "request.security") for g in (old, new)]
    rep["requests"] = {"security_old": sec[0], "security_new": sec[1], "all_old": len(old.requests),
                       "all_new": len(new.requests), "same": sec[0] == sec[1] and len(old.requests) == len(new.requests)}
    v = []
    for side in ("old", "new"):
        if rep[side]["gate_findings"]:
            v.append("the %s file has %d gate finding(s): run pine_gate.py on it first, this comparison may be "
                     "unreliable" % (side, rep[side]["gate_findings"]))
    v += rep["inputs"]["violations"] + rep["plots"]["violations"] + rep["alerts"]["violations"]
    if not rep["requests"]["same"]:
        v.append("request.security calls: %d in the old file, %d in the new (all request.*: %d, %d)"
                 % (sec[0], sec[1], len(old.requests), len(new.requests)))
    if region is not None:
        rep["region"] = compare_region(old_raw, new_raw, *region)
        rep["outside"] = outside_access(old, new, rep["region"], region)
        r = rep["region"]
        if not r["identical"]:
            v.append(r.get("error") or "old lines %d..%d %s in the new file" % (
                region[0], region[1], "occur %d times" % r["occurrences"] if r["occurrences"] else "are not byte-identical"))
        for a in rep["outside"]["assignments"]:
            v.append("new line %d: '%s%s %s' assigns a variable declared inside the region (new line %d)"
                     % (a["line"], a["name"], "." + a["field"] if a["field"] else "", a["op"], a["declared_at"]))
        for c in rep["outside"]["calls_that_may_change"]:
            v.append("new line %d: '%s.%s()' is called on a variable declared inside the region; the old file has "
                     "no such call outside it" % (c["line"], c["name"], c["member"]))
    rep["violations"], rep["clean"] = v, not v
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description="Contract diff between two versions of the engine.")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--region", nargs=2, type=int, metavar=("A", "B"), help="line range of the OLD file that "
                    "must reappear byte-identical in the new file (PLAN 2.8 uses 250 1231)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        old_raw, new_raw = open(a.old, "rb").read(), open(a.new, "rb").read()
        rep = compare(old_raw, new_raw, tuple(a.region) if a.region else None, a.old, a.new)
    except (OSError, UnicodeDecodeError) as exc:
        sys.stderr.write("compare: %s\n" % exc)
        return 2
    if a.json:
        print(json.dumps(rep, indent=1, ensure_ascii=False))
        return 0 if rep["clean"] else 1
    i, p, q = rep["inputs"], rep["plots"], rep["requests"]
    print("old %s  sha256 %s" % (a.old, rep["old"]["sha256"][:16]))
    print("new %s  sha256 %s" % (a.new, rep["new"]["sha256"][:16]))
    print("  inputs       %d -> %d: %d kept, %d replaced in place, %d appended, %d retitled, %d with changed "
          "arguments" % (i["old"], i["new"], i["kept"], len(i["replaced"]), len(i["appended"]), len(i["retitled"]),
                         len(i["changed_arguments"])))
    for r in i["replaced"]:
        print("      position %d: %s %s %r -> %s %s %r (new line %d)" % (
            r["position"], r["old"]["var"], r["old"]["kind"], r["old"]["title"], r["new"]["var"], r["new"]["kind"],
            r["new"]["title"], r["new_line"]))
    for r in i["appended"]:
        print("      appended %d: %s %s %r (line %d)" % (r["position"], r["var"], r["kind"], r["title"], r["line"]))
    for r in i["retitled"]:
        print("      retitled %d: %s %r -> %r" % (r["position"], r["var"], r["old"], r["new"]))
    for r in i["changed_arguments"]:
        print("      arguments changed %d: %s (new line %d)" % (r["position"], r["var"], r["new_line"]))
    print("  plot-family  %d -> %d: %d kept in order, %d appended, %d with changed text"
          % (p["old"], p["new"], p["kept"], len(p["appended"]), len(p["changed_text"])))
    for r in p["appended"]:
        print("      appended %d: %s %r (line %d)" % (r["position"], r["kind"], r["title"], r["line"]))
    for r in p["changed_text"]:
        print("      text changed %d: %s %r (new line %d)" % (r["position"], r["kind"], r["title"], r["new_line"]))
    print("  alerts       %d alertcondition texts and %d alert() statements checked"
          % (rep["alerts"]["alertcondition_old"], rep["alerts"]["alert_old"]))
    print("  requests     request.security %d -> %d, all request.* %d -> %d"
          % (q["security_old"], q["security_new"], q["all_old"], q["all_new"]))
    if "region" in rep:
        r, o = rep["region"], rep["outside"]
        where = "new lines %d..%d" % tuple(r["new_lines"]) if r["identical"] else "NOT identical"
        print("  region       old lines %d..%d, %s bytes: %s" % (r["old_lines"][0], r["old_lines"][1], r.get("bytes"), where))
        for d in r["diff"]:
            print("      %s old %s new %s | %s | %s" % (d["change"], d["old_lines"], d["new_lines"], d["old_text"], d["new_text"]))
        print("  outside      %s" % (o["skipped"] or "%d region variables, %d assignments outside, %d possibly "
              "changing calls outside" % (o["region_variables"], len(o["assignments"]), len(o["calls_that_may_change"]))))
    for x in rep["violations"]:
        print("  VIOLATION: %s" % x)
    print("  %s: %d violation(s)" % ("CLEAN" if rep["clean"] else "BROKEN", len(rep["violations"])))
    return 0 if rep["clean"] else 1


if __name__ == "__main__":
    sys.exit(main())
