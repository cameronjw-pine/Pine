"""Brief T calibration: compare the gate's own reading of a Pine file with the facts pynescript's AST
holds (scratch/T_ast_dump.py). Any difference is a defect in the gate's parser, or a named exception.
Usage: python3 scratch/T_ast_compare.py <pine-file> <facts.json>"""
import collections, json, re, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import pine_gate as pg

src, facts_path = sys.argv[1:3]
F = json.load(open(facts_path))
import hashlib
sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
assert F.get("source_sha256") == sha, "facts were dumped from another file"
g = pg.analyze(pg.read_text(src), src)
assert not g.findings, g.findings[:3]

calls, names, decls, assigns, funcs, types, tuples, structs = [], [], [], [], [], [], [], []

def walk(e):
    k = e[0]
    if k == "name":
        names.append((e[2], e[1]))
    elif k == "attr":
        walk(e[1])
    elif k == "call":
        path = pg.dotted(e[1])
        calls.append((e[5], ".".join(path) if path else None, e[1][2] if e[1][0] == "attr" else None,
                      len(e[3]), tuple(n for n, _, _ in e[4])))
        walk(e[1])
        for spec in e[2]:
            typenames(spec, e[5])
        for a in e[3]: walk(a)
        for _, v, _ in e[4]: walk(v)
    elif k in ("index",):
        walk(e[1]); walk(e[2])
    elif k == "unary":
        walk(e[2])
    elif k == "bin":
        walk(e[2]); walk(e[3])
    elif k == "tern":
        walk(e[1]); walk(e[2]); walk(e[3])
    elif k == "tuple":
        for x in e[1]: walk(x)
    elif k == "paren":
        walk(e[1])

def typenames(spec, line):
    for n in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", spec or ""):
        names.append((line, n))

def stmt(st, top):
    if st.kind == "func":
        funcs.append((st.line, st.name, st.is_method, tuple(p[0] for p in st.params)))
        for _, ptype, default in st.params:
            typenames(ptype, st.line)
            if default: walk(default)
    elif st.kind == "type":
        types.append((st.line, st.name, tuple(f.name for f in st.children)))
    elif st.kind == "field":
        decls.append((st.line, (st.name,), None, False)); typenames(st.type, st.line)
    elif st.kind in ("decl", "tuple"):
        decls.append((st.line, tuple(st.names), {"var": "Var", "varip": "VarIp"}.get(st.mode), top))
        typenames(st.type, st.line)
        if st.kind == "tuple": tuples.append((st.line, len(st.names)))
    elif st.kind == "assign":
        assigns.append((st.line, ".".join(pg.dotted(st.target))))
        walk(st.target)
    if st.kind in ("if", "elif"): structs.append((st.line, "If"))
    if st.kind == "for" or st.struct == "for":
        structs.append((st.line, "ForIn" if len(st.loop_exprs) == 1 else "ForTo"))
        names.extend((st.line, v) for v in st.loop_vars)      # pynescript lists the loop variable as a Name
    if st.kind == "while": structs.append((st.line, "While"))
    if st.kind == "switch" or st.struct == "switch": structs.append((st.line, "Switch"))
    for e in [st.expr, st.cond] + list(st.loop_exprs):
        if e is not None: walk(e)
    if st.inline is not None: stmt(st.inline, False)
    for c in st.children: stmt(c, False)

for st in g.root.children:
    stmt(st, True)

def diff(label, mine, theirs, key=lambda x: x):
    a = collections.Counter(key(x) for x in mine)
    b = collections.Counter(key(tuple(tuple(y) if isinstance(y, list) else y for y in x)) for x in theirs)
    only_a, only_b = a - b, b - a
    print("%-10s gate %5d  pynescript %5d  only gate %d  only pynescript %d" % (label, sum(a.values()), sum(b.values()), sum(only_a.values()), sum(only_b.values())))
    for x in list(only_a.items())[:6]: print("     only gate:", x)
    for x in list(only_b.items())[:6]: print("     only pynescript:", x)
    return not only_a and not only_b

ok = True
ok &= diff("calls", calls, F["calls"])
ok &= diff("functions", funcs, F["funcs"])
ok &= diff("types", types, F["types"])
ok &= diff("decls", decls, F["decls"])
ok &= diff("assigns", assigns, F["assigns"])
ok &= diff("tuples", tuples, F["tuples"])
ok &= diff("names", names, F["names"])
# pynescript reports `else if` as an If at the line of that `if`; while/for/switch at their keyword
ok &= diff("structs", structs, F["structs"])
print("top-level statements: gate %d (of which %d else/else-if lines), pynescript %d" % (
    len(g.root.children), sum(1 for s in g.root.children if s.kind in ("else", "elif")), F["top"]))
ok &= len(g.root.children) - sum(1 for s in g.root.children if s.kind in ("else", "elif")) == F["top"]
print("AGREE" if ok else "DIFFER")
sys.exit(0 if ok else 1)
