#!/usr/bin/env python3
"""Calibration of ict-re/swings/selfcheck.py: every one of its twenty-two keys must turn false for a seeded
fault of its own kind, and a harmless look-alike must leave it true. Writes ict-re/scratch/B_mutants.md.

    python3 ict-re/scratch/B_mutants.py

Mutants are written to a temporary folder outside the tree. Nothing in the tree is changed except the report.
"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'swings'))
import selfcheck  # noqa: E402
import swing_twin  # noqa: E402

EOL = '\r\n'


def swap(text, old, new, count=1):
    assert text.count(old) == count, (text.count(old), old[:60])
    return text.replace(old, new)


def after(text, anchor, new_line):
    assert text.count(anchor) == 1, (text.count(anchor), anchor[:60])
    return text.replace(anchor, anchor + EOL + new_line)


def before(text, anchor, new_line):
    assert text.count(anchor) == 1, (text.count(anchor), anchor[:60])
    return text.replace(anchor, new_line + EOL + anchor)


def swap_lines(text, a_prefix, b_prefix):
    lines = text.split(EOL)
    ia = next(i for i, l in enumerate(lines) if l.startswith(a_prefix))
    ib = next(i for i, l in enumerate(lines) if l.startswith(b_prefix))
    lines[ia], lines[ib] = lines[ib], lines[ia]
    return EOL.join(lines)


def drop_line(text, prefix):
    lines = text.split(EOL)
    hit = [i for i, l in enumerate(lines) if l.startswith(prefix)]
    assert len(hit) == 1, (prefix, len(hit))
    del lines[hit[0]]
    return EOL.join(lines)


DASH = '// ─── Dashboard'
LAST = 'plot(swEv, "V4 swing events (chart)", display = vDisp, precision = 0)'
XLAST = 'plot(xraySig, "xraySig", display = vDisp, precision = 0)'

# (name, mutation, key expected to turn false; None = every key must stay true)
ENGINE_MUTANTS = [
    ('a comment names modShoulder', lambda e: after(e, '//@version=6', '// modShoulder was here'), 'no_modShoulder_left'),
    ('a comment names ta.pivotlow', lambda e: after(e, '//@version=6', '// was ta.pivotlow(low, 2, 2)'), 'no_ta_pivot_calls_left'),
    ('one digit changed inside the day engine', lambda e: swap(e, 'closeHr = input.int(14,', 'closeHr = input.int(15,'),
     'lines_250_1231_identical_to_baseline'),
    ('one space added inside the day engine', lambda e: swap(e, 'f_r1sf(float x) =>', 'f_r1sf(float  x) =>'),
     'lines_250_1231_identical_to_baseline'),
    ('global line assigns dayKey', lambda e: before(e, DASH, 'dayKey := na'), 'no_outside_assignment_to_day_engine_vars'),
    ('nested block adds to touchCount', lambda e: after(e, '    if showStructST', '        touchCount += 1'),
     'no_outside_assignment_to_day_engine_vars'),
    ('a field of the owned unit is assigned', lambda e: before(e, DASH, 'unit.size := 1.0'), 'no_outside_assignment_to_day_engine_vars'),
    ('oMid is declared again at global scope', lambda e: before(e, DASH, 'float oMid = na'), 'no_outside_assignment_to_day_engine_vars'),
    ('a global loop assigns pubReached', lambda e: before(e, DASH, 'for i = 0 to 1' + EOL + '    pubReached := true'),
     'no_outside_assignment_to_day_engine_vars'),
    ('two existing inputs change places', lambda e: swap_lines(e, 'modPad = input.int(', 'modLife = input.int('),
     'inputs_first_128_same_order_one_replaced'),
    ('the replaced input gets another title', lambda e: swap(e, '"Structure tier for levels and trend"', '"Structure tier"'),
     'inputs_first_128_same_order_one_replaced'),
    ('a new input is declared before an old one', lambda e: before(e, 'modPad = input.int(', 'early = input.bool(true, "Early")'),
     'inputs_first_128_same_order_one_replaced'),
    ('one of the three new inputs is missing', lambda e: drop_line(e, 'showStructLT = input.bool('), 'inputs_total_131'),
    ('a fourth new input', lambda e: after(e, 'structGroup = "⑧f V4 · Market structure marks"', 'extraIn = input.bool(true, "Extra", group = structGroup)'),
     'inputs_total_131'),
    ('the new plot is not the last one', lambda e: swap(swap(e, EOL + LAST, ''), XLAST, LAST + EOL + XLAST),
     'plot_family_is_baseline_plus_one_appended'),
    ('an existing plot gets another title', lambda e: swap(e, 'plot(extPreMet ? 1 : 0, "extPreMet"', 'plot(extPreMet ? 1 : 0, "ext pre met"'),
     'plot_family_is_baseline_plus_one_appended'),
    ('a second new plot', lambda e: e + EOL + 'plot(swEv, "again", display = vDisp, precision = 0)', 'plot_family_total_58'),
    ('a thirteenth request', lambda e: before(e, DASH, 'float extraClose = request.security(syminfo.tickerid, "D", close[1], lookahead = barmerge.lookahead_on)'),
     'request_security_calls_12'),
    ('f_swings differs in the engine', lambda e: swap(e, '                lBH := iBH', '                lBH := sBH'),
     'f_swings_identical_in_engine_and_probe'),
    ('a comment of f_swings differs in the engine', lambda e: swap(e, '// differ from those of the bar before this one.', '// differ.'),
     'f_swings_identical_in_engine_and_probe'),
    ('a mark cap differs in the engine', lambda e: swap(e, 'f_structMark(structLT, 40, "Long-term", true', 'f_structMark(structLT, 60, "Long-term", true'),
     'marks_section_identical_in_engine_and_probe'),
    ('blockStep changed', lambda e: swap(e, '                k.held += 1', '                k.held += 2'), 'blockStep_sideStep_profileStep_unchanged'),
    ('sideStep changed', lambda e: swap(e, '    bool tookSwing = not na(latest) and hi > latest', '    bool tookSwing = not na(latest) and hi >= latest'),
     'blockStep_sideStep_profileStep_unchanged'),
    ('profileStep changed', lambda e: swap(e, '                p.status := "SMR"', '                p.status := "smr"'),
     'blockStep_sideStep_profileStep_unchanged'),
    ('an X-Ray line outside the day engine changed', lambda e: swap(e, '        srcTxt += " · " + xrayBasis', '        srcTxt += " | " + xrayBasis'),
     'xray_code_unchanged'),
    ('an X-Ray verification plot changed', lambda e: swap(e, 'plot(sigAge, "sigAge", display = vDisp, precision = 0)', 'plot(sigAge, "sigAge", display = vDisp, precision = 1)'),
     'xray_code_unchanged'),
    ('an alert text changed', lambda e: swap(e, '"ICT-RE6.2: distribution divergence"', '"ICT-RE: distribution divergence"'),
     'alert_texts_and_schemas_unchanged'),
    ('a schema name changed', lambda e: swap(e, '"schema":"ICT-blocks-1"', '"schema":"ICT-blocks-2"'), 'alert_texts_and_schemas_unchanged'),
    ('a JSON builder changed', lambda e: swap(e, ',"legBars":', ',"leg":'), 'alert_texts_and_schemas_unchanged'),
    ('the attribution line is missing', lambda e: drop_line(e, '//  Swing hierarchy (short, intermediate, long term) adapted from'),
     'header_has_v670_line_attribution_and_table'),
    ('a grade of the table changed', lambda e: swap(e, 'is one swing, on its last bar C', 'is one swing, on its last bar B'),
     'header_has_v670_line_attribution_and_table'),
    ('the v6.7.0 line is missing', lambda e: drop_line(e, '//  v6.7.0: '), 'header_has_v670_line_attribution_and_table'),
    ('the old profile row is back', lambda e: swap(e, '//   Swing                    three candles (short term), shared   A  (V4, C-56)',
                                                  '//   Swing shoulder           2 bars, shared with the other modules C'),
     'header_has_v670_line_attribution_and_table'),
    ('one destructuring list is a name short', lambda e: swap(e, 'mmHGap, mmHTierH, mmHTierL]', 'mmHGap, mmHTierH]'),
     'tuple_arity_matches_at_every_f_mmPacket_site'),
    ('the packet returns one element less', lambda e: swap(e, 'gap[lag], tierHigh[lag], tierLow[lag]]', 'gap[lag], tierHigh[lag]]'),
     'tuple_arity_matches_at_every_f_mmPacket_site'),
    ('MMBar.new takes one more argument', lambda e: swap(e, 'mmNPrevH, mmNPrevL, mmNGap)', 'mmNPrevH, mmNPrevL, mmNGap, mmNTierH)'),
     'tuple_arity_matches_at_every_f_mmPacket_site'),
    ('the MMBar type gains a field', lambda e: after(e, '    float manualSup = na', '    float tierHigh = na'),
     'tuple_arity_matches_at_every_f_mmPacket_site'),
    # look-alikes that must not trip the assignment check
    ('harmless: a function local named like a day-engine variable',
     lambda e: after(e, 'f_tier(float st, float it, float lt) =>', '    int dayKey = 0' + EOL + '    dayKey := 1'), None),
    ('harmless: a block local named like a day-engine variable',
     lambda e: before(e, '// ─── Alerts', 'if barstate.islast' + EOL + '    float oMid = close' + EOL + '    oMid := open'), None),
]

PROBE_MUTANTS = [
    ('a mark transparency differs in the probe', lambda p: swap(p, '"△", 20)', '"△", 30)'), 'marks_section_identical_in_engine_and_probe'),
    ('f_swings differs in the probe', lambda p: swap(p, '        bL := l2', '        bL := l1'),
     'f_swings_identical_in_engine_and_probe'),
]


def twin_mutants():
    """Faults planted in the twin itself, by replacing one of its functions for the duration of one run."""
    real_ours, real_marks, real_ref, real_md = swing_twin.ours, swing_twin.marks_of, swing_twin.reference, swing_twin.TIES_MD
    real_def = swing_twin.definition

    def definition_strict_only(tape, strict=False):      # the plateau definition lost: every run of equals is no swing
        return real_def(tape, True)

    def strict_variant_broken(tape):                     # the strict variant misses the first swings
        rows = real_ours(tape, strict=True)
        return [r[:12] + (0,) for r in rows[:400]] + rows[400:]

    def ours_wrong_long_term(tape, strict=False):          # the long-term test loses its second half
        out, sAH, sBH, sBHt, iAH, iBH, iBHt, lBH, lBHt = [], None, None, None, None, None, None, None, None
        base = real_ours(tape, strict)
        for i, row in enumerate(base):
            ev = row[12]
            h1 = tape.h[i - 1] if i >= 1 else None
            if swing_twin.bit(ev, 1):
                e2 = 0
                if sAH is not None and sBH > sAH and sBH > h1:
                    if iAH is not None and iBH > iAH:
                        lBH, lBHt = iBH, iBHt
                        e2 += 16
                    iAH, iBH, iBHt = iBH, sBH, sBHt
                    e2 += 4
                sAH, sBH, sBHt = sBH, h1, i - 1
                ev = (ev - (16 if swing_twin.bit(ev, 16) else 0) - (4 if swing_twin.bit(ev, 4) else 0)) + e2
            out.append(row[:4] + (lBH, lBHt) + row[6:12] + (ev,))
        return out

    def marks_known_too_early(series):
        m = real_marks(series)
        return {k: [(b, p, b) for b, p, _k in v] for k, v in m.items()}

    def marks_with_a_stray(series):
        m = real_marks(series)
        m[('IT', 'H')] = m[('IT', 'H')] + [(3, 10 ** 15, 9)]
        return m

    def reference_without_guard(tape, tie, dedupe='price', budget=None, want_chart=False):
        res = real_ref(tape, tie, dedupe, budget, True)
        marks, chart = res
        if dedupe == 'price':
            marks = dict(marks)
            marks[('IT', 'L')] = marks[('IT', 'L')][:-1]
        return (marks, chart) if want_chart else marks

    stale = os.path.join(tempfile.gettempdir(), 'B_ties_stale.md')
    with open(stale, 'w', encoding='utf-8') as f:
        f.write(open(real_md, encoding='utf-8').read().replace('seed 1 fine | 0, 0', 'seed 1 fine | 0, 1'))

    yield 'ours: the long-term test loses a condition', ('ours', ours_wrong_long_term), 'twin_equals_reference_on_tie_free_tapes'
    yield 'the port drops a mark', ('reference', reference_without_guard), 'twin_equals_reference_on_tie_free_tapes'
    yield 'marks known on their own bar', ('marks_of', marks_known_too_early), 'known_at_is_after_the_swing_bar'
    yield 'an intermediate mark that is no short-term mark', ('marks_of', marks_with_a_stray), 'it_subset_of_st_and_lt_subset_of_it'
    yield 'the ties report on disk is stale', ('TIES_MD', stale), 'ties_report_written'
    yield 'the definition forgets plateaus', ('definition', definition_strict_only), 'ours_equals_plateau_definition'
    yield 'the strict variant is broken', ('ours_strict', strict_variant_broken), 'ours_equals_strict_on_tie_free_tapes'


def main():
    tmp = tempfile.mkdtemp(prefix='B_mutants_')
    twin = swing_twin.analyses()
    engine = open(selfcheck.ENGINE, 'rb').read().decode('utf-8')
    probe = open(selfcheck.PROBE, 'rb').read().decode('utf-8')
    base_checks, _x, _d, _dl = selfcheck.run(twin=twin)
    assert all(base_checks.values()), 'the unmutated files must pass first'
    keys = list(base_checks)
    rows, hit = [], {k: 0 for k in keys}
    ok = True

    def judge(name, checks, expect):
        nonlocal ok
        false = [k for k in keys if not checks[k]]
        good = (expect in false) if expect else not false
        ok = ok and good
        if expect and good:
            hit[expect] += 1
        rows.append((name, expect or 'none: every key stays true', ', '.join(false) or '—', 'caught' if expect and good else
                     ('left alone' if good else 'MISSED')))

    for name, fn, expect in ENGINE_MUTANTS:
        path = os.path.join(tmp, 'engine.pine')
        with open(path, 'wb') as f:
            f.write(fn(engine).encode('utf-8'))
        try:
            checks = selfcheck.run(engine=path, twin=twin)[0]
        except Exception as exc:                      # a check that cannot even read the mutant has caught it
            checks = {k: True for k in keys}
            if expect:
                checks[expect] = False
            name += ' (stopped: %s)' % type(exc).__name__
        judge(name, checks, expect)
    for name, fn, expect in PROBE_MUTANTS:
        path = os.path.join(tmp, 'probe.pine')
        with open(path, 'wb') as f:
            f.write(fn(probe).encode('utf-8'))
        judge(name, selfcheck.run(probe=path, twin=twin)[0], expect)
    saved = {n: getattr(swing_twin, n) for n in ('ours', 'marks_of', 'reference', 'TIES_MD', 'definition', 'ours_strict')}
    for name, (attr, value), expect in twin_mutants():
        for n, v in saved.items():
            setattr(swing_twin, n, v)
        setattr(swing_twin, attr, value)
        try:
            checks = selfcheck.run()[0]
        except AssertionError:
            checks = {k: True for k in keys}
            checks[expect] = False
            name += ' (stopped by an assertion of the twin)'
        judge(name, checks, expect)
    for n, v in saved.items():
        setattr(swing_twin, n, v)
    shutil.rmtree(tmp, ignore_errors=True)

    uncovered = [k for k in keys if hit[k] == 0]
    md = ['# Brief B — calibration of `swings/selfcheck.py`', '',
          'Written by `ict-re/scratch/B_mutants.py`. One seeded fault per row, applied to a copy of the engine, of the',
          'probe, or to one function of the twin. A key counts only if a fault of its own kind turns it false.', '',
          '| fault | key that must turn false | keys that turned false | verdict |', '|---|---|---|---|']
    md += ['| %s | %s | %s | %s |' % r for r in rows]
    md += ['', '%d faults, %d caught, %d harmless look-alikes left alone, %d missed. Keys with no fault of their own: %s.'
           % (sum(1 for r in rows if not r[1].startswith('none')), sum(1 for r in rows if r[3] == 'caught'),
              sum(1 for r in rows if r[3] == 'left alone'), sum(1 for r in rows if r[3] == 'MISSED'),
              ', '.join(uncovered) or 'none'), '']
    with open(os.path.join(HERE, 'B_mutants.md'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(md))
    print(md[-2])
    for r in rows:
        if r[3] == 'MISSED':
            print('MISSED:', r)
    return 0 if ok and not uncovered else 1


if __name__ == '__main__':
    sys.exit(main())
