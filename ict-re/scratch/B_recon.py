"""Recon helper (scratch): what is declared in baseline lines 250-1231 and what touches it outside."""
import re, sys
P = '/home/claude/pine/ict-re/baseline/ICT_Range_Engine_v6.6.3.pine'
L = open(P, 'rb').read().decode('utf-8').split('\r\n')
A, Z = 250, 1231

def strip_strings(s):
    out = []; q = None; i = 0
    while i < len(s):
        c = s[i]
        if q:
            if c == '\\': i += 2; out.append('__'); continue
            if c == q: q = None; out.append(c)
            else: out.append('_')
        else:
            if c in '"\'': q = c; out.append(c)
            elif c == '/' and s[i:i+2] == '//': break
            else: out.append(c)
        i += 1
    return ''.join(out)

decl = {}
for n in range(A, Z + 1):
    raw = L[n - 1]
    if not raw or raw[0] in ' \t': continue
    s = strip_strings(raw)
    m = re.match(r'\[([^\]]+)\]\s*=[^=>]', s)
    if m:
        for nm in m.group(1).split(','): decl.setdefault(nm.strip(), n)
        continue
    if re.match(r'(method\s+)?[A-Za-z_]\w*\s*\(.*\)\s*=>', s): 
        nm = re.match(r'(?:method\s+)?([A-Za-z_]\w*)', s).group(1); decl.setdefault('FN:' + nm, n); continue
    if re.match(r'type\s+\w+', s): decl.setdefault('TYPE:' + s.split()[1], n); continue
    m = re.match(r'(?:var\s+|varip\s+)?(?:(?:array<\w+>|[A-Za-z_]\w*)\s+)?([A-Za-z_]\w*)\s*=[^=>]', s)
    if m: decl.setdefault(m.group(1), n)
names = {k for k in decl if ':' not in k}
print(len(decl), 'declared;', len(names), 'variables;', sorted(k for k in decl if ':' in k))
# outside touches
asg = re.compile(r'^\s*([A-Za-z_]\w*)((?:\.\w+)*)\s*(:=|\+=|-=|\*=|/=|%=)')
for n, raw in enumerate(L, 1):
    if A <= n <= Z: continue
    s = strip_strings(raw)
    m = asg.match(s)
    if m and m.group(1) in names:
        print('ASSIGN', n, raw.strip()[:120])
    m = re.match(r'^(\s*)(?:var\s+)?(?:(?:array<\w+>|[A-Za-z_]\w*)\s+)?([A-Za-z_]\w*)\s*=[^=>]', s)
    if m and m.group(2) in names:
        print('REDECL', n, 'indent', len(m.group(1)), raw.strip()[:120])
    for mm in re.finditer(r'\b([A-Za-z_]\w*)\.(push|pop|shift|unshift|set|clear|remove|insert|cap|sort|reverse|fill|track)\(', s):
        if mm.group(1) in names:
            print('MUTCALL', n, raw.strip()[:120])

if len(sys.argv) > 1 and sys.argv[1] == 'names':
    print(sorted(names))
    cand = '''h1 h2 l1 l2 t1 ev sAH sBH sBHt iAH iBH iBHt lBH lBHt sAL sBL sBLt iAL iBL iBLt lBL lBLt
    stH stHAt itH itHAt ltH ltHAt stL stLAt itL itLAt ltL ltLAt rh rl ph pl priorHigh priorLow lastHigh lastLow lastHighAt lastLowAt
    tierHigh tierLow tip pool keep tier isHigh price at glyph fade structST structIT structLT structGroup structTier showStructST showStructIT showStructLT
    swStH swStHAt swItH swItHAt swLtH swLtHAt swStL swStLAt swItL swItLAt swLtL swLtLAt swEv st it lt
    mmNTierH mmNTierL mmHTierH mmHTierL mm4TierH mm4TierL mmDTierH mmDTierL f_swings f_tier f_structMark'''.split()
    print('COLLISIONS with day-engine globals:', [c for c in cand if c in names])
    allids = set()
    for raw in L:
        for m in re.finditer(r'[A-Za-z_]\w*', strip_strings(raw)): allids.add(m.group(0))
    print('ALREADY USED ANYWHERE in baseline:', [c for c in cand if c in allids])
