"""Brief T calibration: dump the facts pynescript's AST holds about a Pine file, as JSON.
Run under isolation:  python3 -I scratch/T_ast_dump.py <site-dir> <pine-file> <out.json>
The facts are compared with the gate's own reading by scratch/T_ast_compare.py."""
import json, sys, time
site, src_path, out_path = sys.argv[1:4]
sys.path.insert(0, site)
import pynescript.ast as past
from pynescript.ast import node as N

t0 = time.time()
tree = past.parse(open(src_path, "rb").read().decode("utf-8"))
facts = {"calls": [], "funcs": [], "types": [], "decls": [], "assigns": [], "names": [], "top": len(tree.body),
         "tuples": [], "structs": []}

def dotted(e):
    out = []
    while isinstance(e, N.Attribute):
        out.append(e.attr); e = e.value
    if isinstance(e, N.Specialize):
        return dotted(e.value)
    if not isinstance(e, N.Name):
        return None
    out.append(e.id)
    return ".".join(reversed(out))

def member(e):
    if isinstance(e, N.Specialize):
        e = e.value
    return e.attr if isinstance(e, N.Attribute) else None

def visit(n, top=False):
    if isinstance(n, list):
        for x in n: visit(x, top)
        return
    if not isinstance(n, N.AST):
        return
    if isinstance(n, N.Call):
        facts["calls"].append([n.lineno, dotted(n.func), member(n.func),
                               sum(1 for a in n.args if a.name is None), [a.name for a in n.args if a.name is not None]])
    elif isinstance(n, N.FunctionDef):
        facts["funcs"].append([n.lineno, n.name, bool(n.method), [p.name for p in n.args]])
    elif isinstance(n, N.TypeDef):
        facts["types"].append([n.lineno, n.name, [dotted(s.target) for s in n.body]])
    elif isinstance(n, N.Assign):
        t = n.target
        names = [e.id for e in t.elts] if isinstance(t, N.Tuple) else [dotted(t)]
        facts["decls"].append([n.lineno, names, type(n.mode).__name__ if n.mode is not None else None, top])
        if isinstance(t, N.Tuple):
            facts["tuples"].append([n.lineno, len(names)])
    elif isinstance(n, (N.ReAssign, N.AugAssign)):
        facts["assigns"].append([n.lineno, dotted(n.target)])
    elif isinstance(n, N.Name):
        facts["names"].append([n.lineno, n.id])
    elif isinstance(n, (N.If, N.ForTo, N.ForIn, N.While, N.Switch)):
        facts["structs"].append([n.lineno, type(n).__name__])
    for f in getattr(n, "_fields", ()):
        v = getattr(n, f, None)
        if isinstance(n, N.Assign) and f == "target":
            continue          # declared names are not uses
        if isinstance(v, (list, N.AST)):
            visit(v, False)

for st in tree.body:
    visit(st, True)
import hashlib
facts["source_sha256"] = hashlib.sha256(open(src_path, "rb").read()).hexdigest()
facts["seconds"] = round(time.time() - t0, 1)
json.dump(facts, open(out_path, "w"))
print({k: (len(v) if isinstance(v, list) else v) for k, v in facts.items()})
