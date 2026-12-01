"""Brief T recon (throwaway): physical-line facts of the frozen baseline. Read-only.
Usage: python3 scratch/T_recon.py baseline/ICT_Range_Engine_v6.6.3.pine"""
import re, sys, collections
path = sys.argv[1]
raw = open(path, "rb").read().decode("utf-8")
lines = raw.split("\r\n") if "\r\n" in raw else raw.split("\n")
print("physical lines:", len(lines))

TOK = re.compile(r"""
  (?P<ws>[ \t]+)
 |(?P<comment>//.*)
 |(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
 |(?P<badstr>["'])
 |(?P<color>\#[0-9A-Fa-f]{6,8}\b)
 |(?P<num>(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)
 |(?P<id>[A-Za-z_][A-Za-z0-9_]*)
 |(?P<op>=>|:=|==|!=|<=|>=|\+=|-=|\*=|/=|%=|[-+*/%<>=?:,.()\[\]])
 |(?P<other>.)
""", re.X)

def lex(s):
    out = []
    for m in TOK.finditer(s):
        k = m.lastgroup
        if k == "ws": continue
        out.append((k, m.group(), m.start()))
    return out

phys = []
for i, s in enumerate(lines, 1):
    ind = len(s) - len(s.lstrip(" "))
    toks = lex(s)
    code = [t for t in toks if t[0] != "comment"]
    phys.append((i, ind, toks, code, s))

others = [(i, t) for i, ind, toks, code, s in phys for t in toks if t[0] in ("other", "badstr")]
print("unlexable tokens:", others[:20], len(others))

# continuation analysis
cont_delta = collections.Counter(); prev_end = collections.Counter()
stmt_ind = None; depth = 0; last_code = None; last_was_blank = False
anom = []
level_hist = collections.Counter()
for i, ind, toks, code, s in phys:
    if not code:
        last_was_blank = True
        continue
    if ind % 4 != 0:
        cont_delta[ind - stmt_ind] += 1
        prev_end[(last_code[-1][1] if last_code else None, depth > 0)] += 1
        if last_was_blank: anom.append(("continuation after blank/comment line", i))
        if not (depth > 0) and last_code[-1][1] not in ("and", "or", "+", "-", "*", "/", "?", ":", ",", "=", ":=", "==") :
            anom.append(("continuation without open bracket or trailing operator", i, last_code[-1][1], code[0][1]))
    else:
        if depth != 0: anom.append(("multiple-of-4 line while brackets open", i, depth))
        stmt_ind = ind; depth = 0
        level_hist[ind // 4] += 1
    for k, t, c in code:
        if t in "([": depth += 1
        elif t in ")]": depth -= 1
    last_code = code; last_was_blank = False
print("continuation indent minus statement indent:", dict(cont_delta))
print("token ending the line before a continuation, (token, inside brackets):", dict(prev_end))
print("anomalies:", anom[:20], len(anom))
print("statement levels:", dict(sorted(level_hist.items())))
print("final depth:", depth)

# trailing comments on code lines; comment-only lines inside wrapped statements
tc = [i for i, ind, toks, code, s in phys if code and any(t[0] == "comment" for t in toks)]
print("code lines with trailing comment:", len(tc), tc[:12])
# first tokens histogram for statement lines
first = collections.Counter()
for i, ind, toks, code, s in phys:
    if code and ind % 4 == 0:
        first[code[0][1] if code[0][1] in ("if","else","for","while","switch","type","method","var","varip","import","export","break","continue","enum") else code[0][0]] += 1
print("statement first token:", dict(first))
# numbers and odd literals
nums = collections.Counter(t for i, ind, toks, code, s in phys for k, t, c in code if k == "num")
print("number shapes:", sorted(set(re.sub(r"\d", "9", n) for n in nums)))
print("largest int literals:", sorted((int(n) for n in nums if n.isdigit()), reverse=True)[:8])
ids = collections.Counter(t for i, ind, toks, code, s in phys for k, t, c in code if k == "id")
print("distinct identifiers:", len(ids))
kw = [w for w in ("if","else","for","while","switch","type","method","var","varip","import","export","break","continue","enum","to","by","in","and","or","not","true","false","na","simple","series","const","input") if w in ids]
print("keywords present:", {w: ids[w] for w in kw})
sq = sum(1 for i, ind, toks, code, s in phys for k, t, c in code if k == "str" and t[0] == "'")
dq = sum(1 for i, ind, toks, code, s in phys for k, t, c in code if k == "str" and t[0] == '"')
print("strings: double", dq, "single", sq)
print("lines containing '=>':", sum(1 for i, ind, toks, code, s in phys if any(t[1] == "=>" for t in code)))
inline_arrow = [(i, s.strip()[:90]) for i, ind, toks, code, s in phys if any(t[1] == "=>" for t in code) and code[-1][1] != "=>"]
print("'=>' with something after it on the line:", inline_arrow)
