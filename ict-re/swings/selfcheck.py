#!/usr/bin/env python3
"""Brief B self-check (C-56). Static checks of the v6.7.0 engine and the swing probe against the frozen
baseline, plus the twin's checks. Writes ict-re/checks/B.json.

    python3 ict-re/swings/selfcheck.py

It reads the three Pine files as text and knows nothing of how the engine was built: nothing is
imported from ict-re/scratch. The twin's checks are recomputed here, not read from a file.
Standard library only (the twin it imports needs numpy and matplotlib for its shots, not for its checks).
"""
import difflib
import functools
import hashlib
import json
import os
import re
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import swing_twin  # noqa: E402

BASELINE = os.path.join(ROOT, 'baseline', 'ICT_Range_Engine_v6.6.3.pine')
REFERENCE = os.path.join(ROOT, 'reference', 'toodegrees_simple_ict_market_structure_v5.pine')
ENGINE = os.path.join(ROOT, 'src', 'ICT_Range_Engine_v6.7.0.pine')
PROBE = os.path.join(ROOT, 'swings', 'ICT_RE_Swing_Probe.pine')
OUT = os.path.join(ROOT, 'checks', 'B.json')
BASELINE_SHA = '16a4d20731db38c5354428785ccb6d29f1b1151da5ef33fa95a9e3dcbc9c22c9'
REGION = (250, 1231)                      # PLAN §2.8: inputs ① to ⑦ and the whole day engine
ATTRIBUTION = ('Swing hierarchy (short, intermediate, long term) adapted from "Simple ICT Market Structure" by '
               'toodegrees (Mozilla Public License 2.0 — https://mozilla.org/MPL/2.0/).')

# Baseline lines an edit of PLAN §2.5 to §2.7 may replace, and lines an insertion may follow.
PLANNED_REPLACE = [(3, 3), (109, 109), (246, 248), (1240, 1240), (1297, 1300), (1392, 1397), (1467, 1471),
                   (1528, 1528), (1641, 1641), (1794, 1799), (1803, 1803), (1805, 1806), (1808, 1808),
                   (1810, 1810), (2194, 2194), (3335, 3335)]
PLANNED_INSERT_AFTER = [7, 8, 123, 1293, 1684, 3292, 3450]

PLOT_FAMILY = ('plot', 'plotshape', 'plotchar', 'plotarrow', 'plotcandle', 'plotbar', 'bgcolor', 'barcolor', 'fill',
               'hline', 'alertcondition')
XRAY_NAMES = ('xray', 'Xray', 'XR_', 'pivSh', 'f_pivLow', 'f_pivHigh', 'smCum', 'pubCum', 'smA', 'pubA', 'smPL', 'smPH',
              'pubPL', 'pubPH', 'divBullNow', 'divBearNow', 'sigAge', 'xExpired', 'xFresh', 'xAged', 'c14prev',
              'c14time', 'took14', 'closeSample', 'dailyPro', 'dailyPublic', 'dailyEvent', 'dailyDirection',
              'dailyAge', 'dailySupported', 'completedDay', 'freshDays', 'maxAgeDays', 'wkndMode', 'effClose')


# ───────────────────────────── reading Pine as text ─────────────────────────────

def load(path):
    raw = open(path, 'rb').read()
    text = raw.decode('utf-8')
    return raw, text, text.split('\r\n')


def pure_crlf(text):
    return text.count('\r\n') == text.count('\n') == text.count('\r')


@functools.lru_cache(maxsize=None)
def mask(line):
    """The code of a line with string contents blanked (spaces, so that no word is left) and the comment cut off."""
    out, quote, i = [], None, 0
    while i < len(line):
        c = line[i]
        if quote:
            if c == '\\':
                out.append('  ')
                i += 2
                continue
            out.append(c if c == quote else ' ')
            if c == quote:
                quote = None
        elif c in '"\'':
            quote = c
            out.append(c)
        elif line.startswith('//', i):
            break
        else:
            out.append(c)
        i += 1
    return ''.join(out).rstrip()


def indent_of(line):
    return len(line) - len(line.lstrip(' '))


def depth_change(code):
    return sum(code.count(o) for o in '([') - sum(code.count(c) for c in ')]')


def statements(lines):
    """Logical statements: a wrapped line belongs to the statement it continues. A line continues the
    one before it when a bracket is still open or when its indentation is not a multiple of four,
    which is how the baseline wraps. Returns dicts: first, last (1-based), indent, code, raw."""
    out, cur, depth = [], None, 0
    for n, line in enumerate(lines, 1):
        code = mask(line)
        if not code.strip():
            continue
        ind = indent_of(line)
        if cur is not None and (depth > 0 or ind % 4 != 0):
            cur['last'] = n
            cur['code'] += ' ' + code.strip()
            cur['raw'] += ' ' + line.strip()
        else:
            cur = {'first': n, 'last': n, 'indent': ind, 'code': code.strip(), 'raw': line.strip()}
            out.append(cur)
            depth = 0
        depth += depth_change(code)
    return out


def split_top(code, sep=','):
    """Split at separators that sit outside every bracket and string."""
    parts, level, quote, start, i = [], 0, None, 0, 0
    while i < len(code):
        c = code[i]
        if quote:
            if c == '\\':
                i += 1
            elif c == quote:
                quote = None
        elif c in '"\'':
            quote = c
        elif c in '([':
            level += 1
        elif c in ')]':
            level -= 1
        elif c == sep and level == 0:
            parts.append(code[start:i].strip())
            start = i + 1
        i += 1
    tail = code[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def call_args(raw, opener):
    """The arguments of the call that starts at `opener` (text ending in '(') inside a raw statement."""
    i = raw.index(opener) + len(opener)
    level, quote, j = 1, None, i
    while j < len(raw):
        c = raw[j]
        if quote:
            if c == '\\':
                j += 1
            elif c == quote:
                quote = None
        elif c in '"\'':
            quote = c
        elif c in '([':
            level += 1
        elif c in ')]':
            level -= 1
            if level == 0:
                break
        j += 1
    return split_top(raw[i:j])


def unquote(arg):
    arg = arg.strip()
    return arg[1:-1] if len(arg) >= 2 and arg[0] in '"\'' and arg[-1] == arg[0] else None


def inputs(stmts):
    """(variable, kind, title) of every input, in file order."""
    out = []
    for s in stmts:
        m = re.match(r'^([A-Za-z_]\w*)\s*=\s*input(?:\.(\w+))?\(', s['code'])
        if m and s['indent'] == 0:
            args = call_args(s['raw'], 'input.%s(' % m.group(2) if m.group(2) else 'input(')
            out.append((m.group(1), m.group(2) or 'input', unquote(args[1]) if len(args) > 1 else None, s['first']))
    return out


def plot_family(stmts):
    """(kind, title, whole statement) of every plot-family call, in file order."""
    out = []
    for s in stmts:
        m = re.match(r'^(%s)\(' % '|'.join(PLOT_FAMILY), s['code'])
        if m:
            args = call_args(s['raw'], m.group(1) + '(')
            title = unquote(args[1]) if len(args) > 1 else None
            out.append((m.group(1), title, s['raw'], s['first']))
    return out


def count_requests(lines):
    return sum(len(re.findall(r'\brequest\.\w+\(', mask(l))) for l in lines)


def block(lines, pattern, with_comment=False):
    """The lines of the definition whose first line matches `pattern` at indent 0: that line and every
    following line that is indented or blank, without trailing blanks. With with_comment, the comment
    lines directly above it too. Returns (first line number, list of lines) or (None, [])."""
    rx = re.compile(pattern)
    for i, line in enumerate(lines):
        if rx.match(line):
            j = i + 1
            while j < len(lines) and (lines[j].startswith(' ') or lines[j] == ''):
                j += 1
            while j > i + 1 and lines[j - 1] == '':
                j -= 1
            k = i
            if with_comment:
                while k > 0 and lines[k - 1].startswith('//'):
                    k -= 1
            return k + 1, lines[k:j]
    return None, []


def section(lines, header_prefix):
    """A `// ─── ` section: from its header line to the last non-blank line before the next header or the end."""
    for i, line in enumerate(lines):
        if line.startswith(header_prefix):
            j = i + 1
            while j < len(lines) and not lines[j].startswith('// ─── '):
                j += 1
            while j > i + 1 and lines[j - 1] == '':
                j -= 1
            return i + 1, lines[i:j]
    return None, []


def tuple_len(code):
    """Number of top-level elements of a leading [ … ] in a statement."""
    assert code.startswith('['), code[:40]
    level = 0
    for i, c in enumerate(code):
        if c in '([':
            level += 1
        elif c in ')]':
            level -= 1
            if level == 0:
                return len(split_top(code[1:i]))
    raise ValueError(code[:60])


# ───────────────────────────── scopes and assignments ─────────────────────────────

DECL = re.compile(r'^(?:var\s+|varip\s+)?(?:(?:[A-Za-z_]\w*(?:<[\w<>, ]+>)?(?:\[\])?)\s+)?([A-Za-z_]\w*)\s*=(?![=>])')
TUPLE_DECL = re.compile(r'^\[([^\]]+)\]\s*=(?![=>])')
FUNC = re.compile(r'^(?:method\s+)?([A-Za-z_]\w*)\s*\((.*)\)\s*=>')
ASSIGN = re.compile(r'^([A-Za-z_]\w*)((?:\.\w+)*)\s*(:=|\+=|-=|\*=|/=|%=)')
MUTATORS = ('push', 'pop', 'shift', 'unshift', 'set', 'clear', 'remove', 'insert', 'cap', 'sort', 'reverse', 'fill',
            'track')


def global_declarations(stmts, first=1, last=10 ** 9):
    """Names declared at indent 0 inside a line range: variables (with the line), functions, types."""
    names, funcs, types = {}, {}, {}
    in_type = False
    for s in stmts:
        if s['indent'] == 0:
            in_type = False
        if not (first <= s['first'] <= last) or s['indent'] != 0:
            continue
        code = s['code']
        m = FUNC.match(code)
        if m:
            funcs.setdefault(m.group(1), s['first'])
            continue
        m = re.match(r'^type\s+(\w+)', code)
        if m:
            types.setdefault(m.group(1), s['first'])
            in_type = True
            continue
        m = TUPLE_DECL.match(code)
        if m:
            for nm in m.group(1).split(','):
                names.setdefault(nm.strip(), s['first'])
            continue
        m = DECL.match(code)
        if m and not in_type:
            names.setdefault(m.group(1), s['first'])
    return names, funcs, types


def walk_scopes(stmts):
    """Yield (statement, visible local names) with block scoping by indentation. Type bodies are skipped."""
    scopes = {}
    in_type = False
    for s in stmts:
        k, code = s['indent'], s['code']
        if k == 0:
            scopes = {}
            in_type = bool(re.match(r'^type\s+\w+', code))
            m = FUNC.match(code)
            if m:
                params = set()
                for p in split_top(m.group(2)):
                    p = p.split('=')[0].strip()
                    if p:
                        params.add(p.split()[-1])
                scopes[4] = params
        elif in_type:
            continue
        for level in [lv for lv in scopes if lv > k and not (k == 0)]:
            del scopes[level]
        visible = set()
        for level, names in scopes.items():
            if level <= k:
                visible |= names
        yield s, visible
        if k > 0:
            here = scopes.setdefault(k, set())
            m = TUPLE_DECL.match(code)
            if m:
                here.update(nm.strip() for nm in m.group(1).split(','))
            else:
                m = DECL.match(code)
                if m and not ASSIGN.match(code):
                    here.add(m.group(1))
        m = re.match(r'^for\s+(?:\[([^\]]+)\]|(\w+))\s+(?:=|in)\b', code)
        if m:
            loop = scopes.setdefault(k + 4, set())
            loop.update(nm.strip() for nm in (m.group(1) or m.group(2)).split(','))


def touches(stmts, names, skip_first, skip_last):
    """Outside a line range: every statement that assigns to one of `names`, redeclares it at global
    scope, or calls a mutating method on it. A name hidden by a local or a parameter does not count."""
    assigned, redeclared, mutated = [], [], []
    for s, visible in walk_scopes(stmts):
        if skip_first <= s['first'] <= skip_last:
            continue
        code = s['code']
        m = ASSIGN.match(code)
        if m and m.group(1) in names and m.group(1) not in visible:
            assigned.append((s['first'], s['raw'][:100]))
        if s['indent'] == 0 and not FUNC.match(code):
            t = TUPLE_DECL.match(code)
            declared = [nm.strip() for nm in t.group(1).split(',')] if t else \
                ([DECL.match(code).group(1)] if DECL.match(code) else [])
            for nm in declared:
                if nm in names:
                    redeclared.append((s['first'], nm))
        for mm in re.finditer(r'(?<![\w.])([A-Za-z_]\w*)\.(%s)\(' % '|'.join(MUTATORS), code):
            if mm.group(1) in names and mm.group(1) not in visible:
                mutated.append((mm.group(1), mm.group(2), s['raw'][:80]))
    return assigned, redeclared, mutated


# ───────────────────────────── the checks ─────────────────────────────

def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    assert head[:8] == b'\x89PNG\r\n\x1a\n', path
    return struct.unpack('>II', head[16:24])


def run(engine=ENGINE, probe=PROBE, twin=None):
    """Every check, against the given engine and probe files. `twin` lets a caller pass the result of
    swing_twin.analyses() instead of having it recomputed. Returns (checks, extra, details, downloads)."""
    b_raw, b_text, B = load(BASELINE)
    e_raw, e_text, E = load(engine)
    p_raw, p_text, P = load(probe)
    R = open(REFERENCE, encoding='utf-8').read().splitlines()      # the reference has plain line feeds
    assert hashlib.sha256(b_raw).hexdigest() == BASELINE_SHA, 'the baseline is not the frozen file of PLAN §0'
    bs, es, ps = statements(B), statements(E), statements(P)
    checks, extra, details = {}, {}, {}

    # ── the twin
    tw_checks, tw_extra, tw_details, fa, ca = twin if twin is not None else swing_twin.analyses()
    tw_checks = dict(tw_checks)
    added_by_r_b1 = {k: tw_checks.pop(k) for k in ('ours_equals_plateau_definition', 'ours_equals_strict_on_tie_free_tapes')}
    checks.update(tw_checks)
    extra.update({'twin_' + k: v for k, v in tw_extra.items()})
    report = swing_twin.ties_report(fa, ca, swing_twin.load_real_summary())
    on_disk = open(swing_twin.TIES_MD, encoding='utf-8').read() if os.path.exists(swing_twin.TIES_MD) else None
    checks['ties_report_written'] = on_disk is not None and on_disk == report
    details['twin'] = tw_details

    # ── nothing left of the old pivot definition (PLAN §2.5, last line)
    checks['no_modShoulder_left'] = 'modShoulder' not in e_text
    checks['no_ta_pivot_calls_left'] = 'ta.pivothigh' not in e_text and 'ta.pivotlow' not in e_text

    # ── the day engine, bytes and assignments (PLAN §2.8)
    a, z = REGION
    region = '\r\n'.join(B[a - 1:z]) + '\r\n'
    at = e_text.find(region)
    first_new = e_text[:at].count('\r\n') + 1 if at >= 0 else None
    checks['lines_250_1231_identical_to_baseline'] = at >= 0 and e_text.count(region) == 1
    details['day_engine_region'] = {'baseline_lines': [a, z], 'engine_lines': [first_new, first_new + z - a] if at >= 0 else None,
                                    'bytes': len(region.encode('utf-8')),
                                    'sha256': hashlib.sha256(region.encode('utf-8')).hexdigest()}
    day_names, day_funcs, day_types = global_declarations(bs, a, z)
    b_assigned, b_redecl, b_mut = touches(bs, set(day_names), a, z)
    if at >= 0:
        e_assigned, e_redecl, e_mut = touches(es, set(day_names), first_new, first_new + z - a)
    else:
        e_assigned, e_redecl, e_mut = [('?', 'region not found')], [], []
    checks['no_outside_assignment_to_day_engine_vars'] = not e_assigned and not e_redecl
    extra['mutating_calls_on_day_engine_objects_same_as_baseline'] = sorted(e_mut) == sorted(b_mut)
    extra['new_code_declares_no_day_engine_function_or_type'] = True     # set below, once new lines are known
    details['day_engine_vars'] = {'declared_in_region': len(day_names), 'functions': len(day_funcs), 'types': len(day_types),
                                  'outside_assignments_baseline': b_assigned + b_redecl,
                                  'outside_assignments_engine': e_assigned + e_redecl,
                                  'outside_mutating_calls_baseline': len(b_mut), 'outside_mutating_calls_engine': len(e_mut)}

    # ── inputs (J-5)
    bi, ei = inputs(bs), inputs(es)
    same = [i for i in range(min(len(bi), len(ei))) if bi[i][:3] == ei[i][:3]]
    changed = [i for i in range(len(bi)) if i >= len(ei) or bi[i][:3] != ei[i][:3]]
    checks['inputs_first_128_same_order_one_replaced'] = (
        len(bi) == 128 and len(ei) >= 128 and len(changed) == 1 and len(same) == 127
        and bi[changed[0]][0] == 'modShoulder' and ei[changed[0]][:3] == ('structTier', 'string', 'Structure tier for levels and trend'))
    checks['inputs_total_131'] = len(ei) == 131
    details['inputs'] = {'baseline': len(bi), 'engine': len(ei),
                         'replaced': [{'position': i + 1, 'was': list(bi[i][:3]), 'now': list(ei[i][:3]) if i < len(ei) else None} for i in changed],
                         'appended': [list(x[:3]) for x in ei[128:]]}
    extra['appended_inputs_are_the_three_marks_inputs_after_profileBlocks'] = (
        [x[0] for x in ei[127:]] == ['profileBlocks', 'showStructST', 'showStructIT', 'showStructLT']
        and [x[1] for x in ei[128:]] == ['bool'] * 3)

    # ── plot family (J-6) and requests
    bp, ep = plot_family(bs), plot_family(es)
    checks['plot_family_is_baseline_plus_one_appended'] = (
        len(ep) == len(bp) + 1 and [x[:3] for x in ep[:len(bp)]] == [x[:3] for x in bp]
        and ep[-1][0] == 'plot' and ep[-1][1] == 'V4 swing events (chart)' and ep[-1][3] == len(E)
        and ep[-1][2] == 'plot(swEv, "V4 swing events (chart)", display = vDisp, precision = 0)')
    checks['plot_family_total_58'] = len(ep) == 58
    kinds = {}
    for x in ep:
        kinds[x[0]] = kinds.get(x[0], 0) + 1
    details['plot_family'] = {'baseline': len(bp), 'engine': len(ep), 'by_kind': kinds, 'appended': list(ep[-1][:2])}
    checks['request_security_calls_12'] = count_requests(E) == 12 and count_requests(B) == 12
    details['requests'] = {'baseline': count_requests(B), 'engine': count_requests(E)}

    # ── engine and probe hold the same two texts
    fs_e = block(E, r'^f_swings\(\) =>', with_comment=True)
    fs_p = block(P, r'^f_swings\(\) =>', with_comment=True)
    checks['f_swings_identical_in_engine_and_probe'] = bool(fs_e[1]) and fs_e[1] == fs_p[1] and len(fs_e[1]) > 40
    mk_e = section(E, '// ─── V4 structure marks')
    mk_p = section(P, '// ─── V4 structure marks')
    checks['marks_section_identical_in_engine_and_probe'] = bool(mk_e[1]) and mk_e[1] == mk_p[1] and len(mk_e[1]) > 20
    details['shared_texts'] = {
        'f_swings': {'engine_line': fs_e[0], 'probe_line': fs_p[0], 'lines': len(fs_e[1]),
                     'sha256': hashlib.sha256('\r\n'.join(fs_e[1]).encode('utf-8')).hexdigest()},
        'marks': {'engine_line': mk_e[0], 'probe_line': mk_p[0], 'lines': len(mk_e[1]),
                  'sha256': hashlib.sha256('\r\n'.join(mk_e[1]).encode('utf-8')).hexdigest()}}

    # ── what C-56 must not change (PLAN §2.8)
    def same_block(pattern):
        x, y = block(B, pattern), block(E, pattern)
        return bool(x[1]) and x[1] == y[1]

    checks['blockStep_sideStep_profileStep_unchanged'] = all(
        same_block(r'^method %s\(' % nm) for nm in ('blockStep', 'sideStep', 'profileStep'))
    names_xray = re.compile('|'.join(re.escape(nm) for nm in XRAY_NAMES))
    xray_b = [l for l in B if names_xray.search(mask(l))]
    xray_e = [l for l in E if names_xray.search(mask(l))]
    xs_b, xs_e = section(B, '// ─── X-Ray and volatility'), section(E, '// ─── X-Ray and volatility')
    checks['xray_code_unchanged'] = (xray_b == xray_e and len(xray_b) > 80 and bool(xs_b[1]) and xs_b[1] == xs_e[1]
                                     and all(same_block(r'^%s\(' % nm) for nm in ('f_pivLow', 'f_pivHigh', 'f_dailyXray', 'f_xrayPacket')))
    details['xray'] = {'lines_naming_xray_state': len(xray_b), 'section_lines': len(xs_b[1])}

    def alert_statements(stmts):
        return [s['raw'] for s in stmts if re.match(r'^(alert|alertcondition)\(', s['code'])]

    builders = ('f_mmEvent', 'f_obJson', 'f_mmNum', 'f_mmJoin', 'f_mmBlock', 'f_obKind', 'f_mmId')
    schema_lines = lambda L: [l for l in L if 'ICT-profile-2' in l or 'ICT-blocks-1' in l or 'ICT-RE' in l]  # noqa: E731
    checks['alert_texts_and_schemas_unchanged'] = (
        alert_statements(bs) == alert_statements(es) and len(alert_statements(bs)) == 12
        and all(same_block(r'^%s\(' % nm) for nm in builders) and schema_lines(B) == schema_lines(E))
    details['alerts'] = {'alert_and_alertcondition_statements': len(alert_statements(es)), 'json_builders': list(builders),
                         'lines_with_a_schema_or_alert_tag': len(schema_lines(E))}

    # ── header (PLAN §2.7)
    head = E[:E.index(next(l for l in E if l.startswith('indicator(')))]
    v663 = next((i for i, l in enumerate(head) if l.startswith('//  v6.6.3:')), None)
    snap = next((i for i, l in enumerate(head) if 'Figure-snap logic adapted from' in l), None)
    title = next((i for i, l in enumerate(head) if 'V4 SWING HIERARCHY (v6.7.0, C-56)' in l), None)
    rows = head[title + 1:title + 6] if title is not None else []
    grades = [re.search(r'\s([ABC])(?:\s\s\(|$)', r).group(1) if re.search(r'\s([ABC])(?:\s\s\(|$)', r) else '?' for r in rows]
    header_ok = {
        'v670_line_directly_above_v663_line': v663 is not None and head[v663 - 1].startswith('//  v6.7.0: ') and 'C-56' in head[v663 - 1],
        'attribution_line_after_the_figure_snap_attribution': snap is not None and head[snap + 2] == '//  ' + ATTRIBUTION,
        'table_with_five_grade_lines': title is not None and grades == ['A', 'B', 'B', 'C', 'C']
        and [r[5:30].strip() for r in rows] == ['Short-term swing', 'Intermediate-term swing', 'Long-term swing', 'Ties', 'Default tier']
        and head[title - 1].startswith('//  ---') and head[title + 6].startswith('//  ---'),
        'profile_row_corrected': not any('Swing shoulder' in l or '2 bars, shared' in l for l in head)
        and any(l.startswith('//   Swing   ') and 'three candles' in l and 'A' in l.split() for l in head[90:120]),
    }
    checks['header_has_v670_line_attribution_and_table'] = all(header_ok.values())
    details['header'] = header_ok
    ind = next(s for s in es if s['code'].startswith('indicator('))
    extra['titles_read_v670_and_label_budget_500'] = (
        'ICT Range Engine v6.7.0' in ind['raw'] and '"ICT v6.7.0"' in ind['raw'] and 'max_labels_count = 500' in ind['raw']
        and sum('"ICT RANGE ENGINE v6.7.0"' in l for l in E) == 1 and e_text.count('6.6.3') == 1
        and E[2].startswith('//  ICT RANGE ENGINE v6.7.0 Modules'))

    # ── tuple arity at every f_mmPacket site, and that MMBar is untouched
    def body_tuple(lines, pattern):
        first, body = block(lines, pattern)
        st = statements(body)
        return tuple_len(st[-1]['code']) if st and st[-1]['code'].startswith('[') else None

    packet_len = body_tuple(E, r'^f_mmPacket\(')
    sites = [s for s in es if re.match(r'^\[.*\]\s*=\s*(request\.security\(.*f_mmPacket\(1\)|f_mmPacket\(0\))', s['code'])]
    site_lens = [tuple_len(s['code']) for s in sites]
    mmbar_b = [s['raw'] for s in bs if 'MMBar.new(' in s['code']]
    mmbar_e = [s['raw'] for s in es if 'MMBar.new(' in s['code']]
    mmbar_args = [len(call_args(r, 'MMBar.new(')) for r in mmbar_e]
    checks['tuple_arity_matches_at_every_f_mmPacket_site'] = (
        packet_len == 21 and body_tuple(B, r'^f_mmPacket\(') == 19 and len(sites) == 4 and site_lens == [21] * 4
        and mmbar_b == mmbar_e and mmbar_args == [19] * 4 and block(B, r'^type MMBar$')[1] == block(E, r'^type MMBar$')[1]
        and len(block(E, r'^type MMBar$')[1]) > 20)
    swings_len = body_tuple(E, r'^f_swings\(')
    swing_sites = [s for s in es + ps if re.search(r'=\s*f_swings\(\)\s*$', s['code'])]
    e_swing_sites = [s for s in es if re.search(r'=\s*f_swings\(\)\s*$', s['code'])]
    h_sites = [s for s in es if re.match(r'^\[.*\]\s*=\s*request\.security\(.*f_hPacket\(\)', s['code'])]
    m_sites = [s for s in es if re.match(r'^\[.*\]\s*=\s*request\.security\(.*f_modStructure\(\)', s['code'])]
    smt = [s for s in es if s['code'].startswith('[refHour, refAtPivot, refLo, refHi]')]
    extra['other_tuple_arities_match'] = (
        swings_len == 13 and all(tuple_len(s['code']) == 13 for s in swing_sites) and len(e_swing_sites) == 4
        and e_text.count('f_swings()') == 4 + 2      # four calls, the definition and one mention in a comment
        and body_tuple(E, r'^f_hPacket\(') == 10 and len(h_sites) == 1 and tuple_len(h_sites[0]['code']) == 10
        and body_tuple(E, r'^f_modStructure\(') == 3 and len(m_sites) == 4 and all(tuple_len(s['code']) == 3 for s in m_sites)
        and len(smt) == 1 and tuple_len(smt[0]['code']) == 4
        and call_args(smt[0]['raw'], 'request.security(')[2] == '[time[1], time[2], low[2], high[2]]')
    details['tuples'] = {'f_mmPacket_returns': packet_len, 'f_mmPacket_sites': [[s['first'], n] for s, n in zip(sites, site_lens)],
                         'MMBar_new_args': mmbar_args, 'f_swings_returns': swings_len,
                         'f_swings_call_lines_engine': [s['first'] for s in e_swing_sites]}

    # ── the diff touches only the planned sites
    sm = difflib.SequenceMatcher(None, B, E, autojunk=False)
    hunks, unplanned, added = [], [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        hunks.append({'baseline': [i1 + 1, i2], 'engine': [j1 + 1, j2], 'kind': tag})
        added.extend(range(j1 + 1, j2 + 1))
        if tag == 'insert':
            if i1 not in PLANNED_INSERT_AFTER:
                unplanned.append(hunks[-1])
        elif not any(lo <= i1 + 1 and i2 <= hi for lo, hi in PLANNED_REPLACE):
            unplanned.append(hunks[-1])
    extra['diff_touches_only_the_planned_sites'] = not unplanned and len(hunks) >= 20
    details['diff'] = {'hunks': hunks, 'unplanned': unplanned, 'baseline_lines': len(B), 'engine_lines': len(E),
                       'engine_sha256': hashlib.sha256(e_raw).hexdigest(), 'probe_sha256': hashlib.sha256(p_raw).hexdigest(),
                       'probe_lines': len([l for l in P]) - (1 if P and P[-1] == '' else 0)}

    # ── form of the two new files, and of the new lines
    def form(text, lines):
        return (pure_crlf(text) and '\t' not in text and not any(l != l.rstrip() for l in lines))

    stmt_of = {}
    for s in es:
        for n in range(s['first'], s['last'] + 1):
            stmt_of[n] = s
    wrap_ok = all(indent_of(E[n - 1]) % 4 != 0 for n in added if n in stmt_of and stmt_of[n]['first'] != n and mask(E[n - 1]).strip())
    start_ok = all(indent_of(E[n - 1]) % 4 == 0 for n in added if n in stmt_of and stmt_of[n]['first'] == n)
    balance_ok = all(depth_change(s['code']) == 0 for s in es + ps)
    extra['files_are_crlf_without_tabs_or_trailing_blanks'] = form(e_text, E) and form(p_text, P) and not e_text.endswith('\n')
    extra['new_lines_follow_the_indentation_grammar_and_every_statement_balances'] = wrap_ok and start_ok and balance_ok

    # ── J-8: every built-in the new lines use occurs in the baseline or in the reference
    e_names, e_funcs, e_types = global_declarations(es)
    b_names, b_funcs, b_types = global_declarations(bs)
    extra['new_code_declares_no_day_engine_function_or_type'] = not (
        (set(e_funcs) - set(b_funcs)) & set(day_funcs) or (set(e_types) - set(b_types)) & set(day_types))
    b_code = '\n'.join(mask(l) for l in B)
    r_code = '\n'.join(mask(l) for l in R)
    declared_anywhere = set()
    for s, _vis in walk_scopes(es):
        m = FUNC.match(s['code'])
        if m and s['indent'] == 0:
            declared_anywhere.add(m.group(1))
            for prm in split_top(m.group(2)):
                prm = prm.split('=')[0].strip()
                if prm:
                    declared_anywhere.add(prm.split()[-1])
        t = TUPLE_DECL.match(s['code'])
        if t:
            declared_anywhere.update(nm.strip() for nm in t.group(1).split(','))
        elif DECL.match(s['code']):
            declared_anywhere.add(DECL.match(s['code']).group(1))
    declared_anywhere |= set(e_types)
    builtins, unknown = {}, []
    for n in added:
        code = mask(E[n - 1])
        code = re.sub(r'(?<![\w.])([A-Za-z_]\w*)\s*=(?![=>])', lambda m: m.group(0) if code.strip().startswith(m.group(1)) else ' = ', code)
        for m in re.finditer(r'(?<![\w.])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)', code):
            path = m.group(1)
            root = path.split('.')[0]
            if root in declared_anywhere:
                member = path.split('.')[1:]            # a method or a field on one of our own values
                if member and not re.search(r'\.%s\b' % re.escape(member[0]), b_code + r_code):
                    unknown.append((n, path))
                continue
            if re.fullmatch(r'\d+', root):
                continue
            where = None
            rx = re.compile(r'(?<![\w.])%s(?![\w])' % re.escape(path))
            for label, lines_, text_ in (('baseline', B, b_code), ('reference', R, r_code)):
                if rx.search(text_):
                    line_no = next(i for i, l in enumerate(lines_, 1) if rx.search(mask(l)))
                    where = '%s:%d' % (label, line_no)
                    break
            if where:
                builtins.setdefault(path, where)
            else:
                unknown.append((n, path))
    extra['every_built_in_of_the_new_lines_occurs_in_baseline_or_reference'] = not unknown
    details['j8'] = {'built_ins_used_by_new_lines': dict(sorted(builtins.items())), 'not_found': unknown,
                     'from_reference_only': sorted(k for k, v in builtins.items() if v.startswith('reference'))}

    # ── declared before use, for every name the new lines read
    order_bad = []
    first_decl = dict(e_names)
    first_decl.update(e_funcs)
    for s, visible in walk_scopes(es):
        if not any(n in set(added) for n in range(s['first'], s['last'] + 1)):
            continue
        code = s['code']
        lhs = TUPLE_DECL.match(code) or DECL.match(code)
        own = set()
        if lhs and not ASSIGN.match(code):
            own = {nm.strip() for nm in lhs.group(1).split(',')}
        body = code[lhs.end():] if lhs and not ASSIGN.match(code) else code
        fm = FUNC.match(code)
        if fm:
            continue
        body = re.sub(r'(?<![\w.])([A-Za-z_]\w*)\s*=(?![=>])', ' = ', body)         # named arguments
        for m in re.finditer(r'(?<![\w.])([A-Za-z_]\w*)', body):
            nm = m.group(1)
            if nm in visible or nm in own or nm in builtins or nm.isdigit():
                continue
            if nm in first_decl:
                if first_decl[nm] > s['first']:
                    order_bad.append((s['first'], nm, first_decl[nm]))
            elif nm not in e_types and not re.search(r'(?<![\w.])%s(?![\w])' % re.escape(nm), b_code + r_code):
                order_bad.append((s['first'], nm, None))
    extra['every_name_the_new_lines_read_is_declared_above_them'] = not order_bad
    details['declared_before_use_problems'] = order_bad

    # ── the specification's fixed points, read off the text
    fsw = fs_e[1]
    fbody = [l for l in fsw if not l.startswith('//')]
    marks_code = [mask(l) for l in mk_e[1]]
    joined = ' '.join(marks_code)
    st_in = next((s for s in es if s['code'].startswith('structTier = input.string(')), None)
    three = [s for s in es if re.match(r'^showStruct(ST|IT|LT) = input\.bool\(', s['code'])]
    extra['spec_fixed_points'] = bool(
        st_in and call_args(st_in['raw'], 'input.string(')[0] == '"Intermediate"'
        and 'options = ["Short", "Intermediate", "Long"]' in st_in['raw'] and 'group = modGroup' in st_in['raw']
        and st_in['raw'].rstrip().endswith('Grade C.")')
        and [call_args(s['raw'], 'input.bool(')[0] for s in three] == ['false', 'true', 'true']
        and all('group = structGroup' in s['raw'] for s in three)
        and [s['raw'].rstrip()[-10:] for s in three] == ['Grade A.")', 'Grade B.")', 'Grade B.")']
        and any(l == 'structGroup = "⑧f V4 · Market structure marks"' for l in E)
        and all(k in ' '.join(mk_e[1]) for k in ('structST, 200, "Short-term", true, swStH, swStHAt, "·", 50',
                                                  'structST, 200, "Short-term", false, swStL, swStLAt, "·", 50',
                                                  'structIT, 80, "Intermediate-term", true, swItH, swItHAt, "△", 20',
                                                  'structIT, 80, "Intermediate-term", false, swItL, swItLAt, "▽", 20',
                                                  'structLT, 40, "Long-term", true, swLtH, swLtHAt, "▲", 0',
                                                  'structLT, 40, "Long-term", false, swLtL, swLtLAt, "▼", 0'))
        and 'label.style_label_down : label.style_label_up' in joined and 'color.new(ink, 100)' in joined
        and 'textcolor = color.new(ink, fade)' in joined and 'size = size.tiny' in joined and 'xloc = xloc.bar_time' in joined
        and E[mk_e[0] - 1 + len(mk_e[1])] == '' and E[mk_e[0] + len(mk_e[1])] == '// ─── Dashboard'
        and all(('label.new' not in c and ':=' not in c) or 'barstate' in c for c in marks_code[:8])
        and sum(c.strip() == 'if barstate.isconfirmed' for c in marks_code) == 1
        and marks_code.index('if barstate.isconfirmed') > max(i for i, c in enumerate(marks_code) if 'label.new' in c)
        and not any(re.search(r'\b(line|label|box|table)\.|(?<![\w.])plot', mask(l)) for l in fbody)
        and not any(re.search(r'\barray\b|\[\]', mask(l)) for l in fbody[1:-1])
        and all(indent_of(l) == 4 for l in fbody if re.search(r'\b(high|low|time)\[\d\]', mask(l)))
        and 'f_tier(float st, float it, float lt) =>' in E
        and E[E.index('f_tier(float st, float it, float lt) =>') + 1] == '    structTier == "Short" ? st : structTier == "Long" ? lt : it'
        and fs_e[0] < next(i for i, l in enumerate(E, 1) if l.startswith('f_modStructure() =>')))
    extra['marks_and_f_swings_obey_j3'] = (
        not any(ASSIGN.match(c.strip()) for c in marks_code)          # display assigns nothing
        and not any(re.search(r'\b(line|label|box|table)\.(new|delete|set_|copy)', mask(l)) for l in fbody))

    # ── the Pine text of f_swings(), run: it must return on every bar what the twin's ours() returns
    pine_ok, pine_note = False, ''
    try:
        runner, var_names = swing_twin.pine_f_swings(fbody)
        pine_ok = all(runner(a['_tape']) == a['series'] for a in fa + ca) and len(var_names) == 18
        pine_note = '%d var scalars; %d tapes, %d bars each' % (len(var_names), len(fa + ca), fa[0]['bars'])
    except (AssertionError, ValueError) as exc:
        pine_note = 'stopped: %s' % exc
    extra['pine_text_of_f_swings_run_bar_by_bar_equals_the_twin_on_every_tape'] = pine_ok
    details['pine_text_run'] = pine_note

    # ── names line up: what each caller calls a slot is what f_swings() returns in it
    def slot(nm):
        nm = nm[2:] if nm.startswith('sw') else nm
        m = re.fullmatch(r'(st|it|lt|St|It|Lt)([HL])(At)?', nm)
        return (m.group(1).lower(), m.group(2), bool(m.group(3))) if m else ('ev',) if nm in ('ev', 'Ev') else None

    def ret_slot(nm):
        m = re.fullmatch(r'([sil])B([HL])(t)?', nm)
        return ({'s': 'st', 'i': 'it', 'l': 'lt'}[m.group(1)], m.group(2), bool(m.group(3))) if m else ('ev',) if nm == 'ev' else None

    returned = [ret_slot(x.strip()) for x in fbody[-1].strip()[1:-1].split(',')]
    callers = [[slot(x.strip()) for x in TUPLE_DECL.match(s['code']).group(1).split(',')] for s in swing_sites]
    extra['every_caller_names_the_slots_as_f_swings_returns_them'] = (
        None not in returned and len(callers) == 5 and all(c == returned for c in callers)
        and e_text.count('f_tier(stH, itH, ltH)') == 2 and e_text.count('f_tier(stL, itL, ltL)') == 2
        and e_text.count('f_tier(') == 5)

    # ── the marks section pairs each event bit with the right pool, cap, name, side, slots, glyph and ink
    want_marks = {1: ('showStructST', 'structST', '200', '"Short-term"', 'true', 'swStH', 'swStHAt', '"·"', '50'),
                  2: ('showStructST', 'structST', '200', '"Short-term"', 'false', 'swStL', 'swStLAt', '"·"', '50'),
                  4: ('showStructIT', 'structIT', '80', '"Intermediate-term"', 'true', 'swItH', 'swItHAt', '"△"', '20'),
                  8: ('showStructIT', 'structIT', '80', '"Intermediate-term"', 'false', 'swItL', 'swItLAt', '"▽"', '20'),
                  16: ('showStructLT', 'structLT', '40', '"Long-term"', 'true', 'swLtH', 'swLtHAt', '"▲"', '0'),
                  32: ('showStructLT', 'structLT', '40', '"Long-term"', 'false', 'swLtL', 'swLtLAt', '"▼"', '0')}
    got_marks, gate = {}, None
    mlines = [l for l in mk_e[1] if not l.startswith('//')]
    for i, l in enumerate(mlines):
        m = re.fullmatch(r'    if (showStruct\w+)', l)
        if m:
            gate = m.group(1)
        m = re.fullmatch(r'        if f_mmBit\(swEv, (\d+)\)', l)
        if m and i + 1 < len(mlines):
            call = re.fullmatch(r'            f_structMark\((.+)\)', mlines[i + 1])
            if call:
                got_marks[int(m.group(1))] = (gate,) + tuple(a.strip() for a in split_top(call.group(1)))
    sig = next((l for l in mlines if l.startswith('f_structMark(')), '')
    extra['marks_pair_each_event_bit_with_its_pool_cap_name_side_slots_glyph_and_ink'] = (
        got_marks == want_marks
        and sig == 'f_structMark(array<label> pool, int keep, string tier, bool isHigh, float price, int at, string glyph, int fade) =>'
        and sum(l.startswith('            f_structMark(') for l in mlines) == 6)

    # ── the probe is the two texts, their few declarations, and nothing else
    e_set = set(E)
    allowed_new = {l for l in P if l.startswith('//') or l == '' or l.startswith('indicator(') or l.startswith('     overlay')}
    ink_line = next((l for l in P if l.startswith('ink = ')), '')
    stray = [l for l in P if l not in e_set and l not in allowed_new and l != ink_line]
    need = ['structGroup = ', 'showStructST = ', 'showStructIT = ', 'showStructLT = ', 'method cap(array<label> a, int n) =>',
            'tzNY = ', 'f_modPx(float p) =>', 'f_mmBit(int mask, int bit) =>', 'f_swings() =>', '[swStH, ']
    extra['probe_is_the_two_texts_plus_their_declarations'] = (
        P[0] == '//@version=6' and not stray and all(any(l.startswith(k) for l in P) for k in need)
        and ink_line == 'ink = input.color(color.new(#8a8f98, 0), "Ink (structure)")'
        and any(l == ink_line[:-1] + ', group = gE)' for l in E)
        and any('overlay = true' in l and 'max_labels_count = 500' in l for l in P)
        and any(l == '//  ' + ATTRIBUTION for l in P)
        and sum(1 for s in ps if re.match(r'^[A-Za-z_]\w*\s*=\s*input', s['code'])) == 4
        and not any(re.match(r'^(%s)\(' % '|'.join(PLOT_FAMILY), s['code']) for s in ps)
        and count_requests(P) == 0)
    details['probe'] = {'lines_not_in_engine': stray, 'statements': len(ps)}

    # ── shots
    shots = {}
    for name in ('B_01_twin_marks.png', 'B_02_ours_vs_reference_ties.png', 'B_03_tier_levels.png'):
        path = os.path.join(ROOT, 'shots', name)
        shots[name] = list(png_size(path)) if os.path.exists(path) else None
    extra['three_shots_present_at_1600x900'] = all(v == [1600, 900] for v in shots.values())
    details['shots'] = shots

    # ── rough size of the source, for the compile-size risk (not a check)
    def tokens(lines):
        return sum(len(re.findall(r'[A-Za-z_]\w*|\d+\.?\d*|"|\'|[^\s\w]', mask(l))) for l in lines)

    details['size'] = {'baseline_bytes': len(b_raw), 'engine_bytes': len(e_raw), 'rough_tokens_baseline': tokens(B),
                       'rough_tokens_engine': tokens(E), 'growth_percent': round(100.0 * (tokens(E) - tokens(B)) / tokens(B), 2)}

    # ── downloads (rule 3.5)
    downloads = []
    real = swing_twin.load_real_summary()
    if real:
        downloads.append({'url': real['url'], 'sha256': real['sha256'], 'file': 'ict-re/' + real['file'],
                          'used_for': 'optional real tape in scratch/B_ties.md, read under python3 -I', 'bars': real['bars'],
                          'all_twin_checks_hold_on_it': real['all_checks']})

    checks.update(added_by_r_b1)          # revision R-B1: two keys after the brief's twenty
    return checks, extra, details, downloads


def main():
    t0 = time.time()
    checks, extra, details, downloads = run()
    out = dict(checks)
    out['_summary'] = {'brief': 'B', 'true': sum(1 for v in checks.values() if v), 'total': len(checks),
                       'false': sorted(k for k, v in checks.items() if not v),
                       'extra_true': sum(1 for v in extra.values() if v), 'extra_total': len(extra),
                       'extra_false': sorted(k for k, v in extra.items() if not v),
                       'seconds': round(time.time() - t0, 1)}
    out['_extra'] = extra
    out['_details'] = details
    out['_downloads'] = downloads
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write('\n')
    for k, v in checks.items():
        print('%-5s %s' % ('true' if v else 'FALSE', k))
    print('--- extra')
    for k, v in extra.items():
        print('%-5s %s' % ('true' if v else 'FALSE', k))
    print('%d / %d checks true · %d / %d extra true · wrote %s' % (
        out['_summary']['true'], len(checks), out['_summary']['extra_true'], len(extra), os.path.relpath(OUT, ROOT)))
    return 0 if all(checks.values()) and all(extra.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
