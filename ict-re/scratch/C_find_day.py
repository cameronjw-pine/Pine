"""Scratch: list candidate specimen days in the cached EURUSD M1 file (untrusted data, text only).
Run:  python3 -I ict-re/scratch/C_find_day.py <csv>
Only winter days are considered (US standard time and EU winter time), where the file's stamps equal
New York wall time under both readings of the stamp clock (documented fixed EST, or the EET-7 clock the
weekend gaps point to).
"""
import sys, datetime as dt, collections, math
path = sys.argv[1]
M1 = []
with open(path, newline="") as fh:
    for line in fh:
        p = line.strip().split(";")
        if len(p) != 6:
            continue
        t = dt.datetime.strptime(p[0], "%Y%m%d %H%M%S")
        M1.append((t, float(p[1]), float(p[2]), float(p[3]), float(p[4])))

def winter(d):
    return (dt.date(2025, 1, 2) <= d <= dt.date(2025, 3, 7)) or (dt.date(2025, 11, 3) <= d <= dt.date(2025, 12, 30))

# 5-minute bars keyed by NY open time (stamp == NY in winter)
bars = collections.OrderedDict()
for t, o, h, l, c in M1:
    k = t.replace(minute=t.minute - t.minute % 5, second=0)
    b = bars.get(k)
    if b is None:
        bars[k] = [o, h, l, c, 1]
    else:
        b[1] = max(b[1], h); b[2] = min(b[2], l); b[3] = c; b[4] += 1
keys = list(bars.keys())

# FX daily bars 17:00 -> 17:00 NY, labelled by the date they end on (TradingView labels by trading date)
daily = collections.OrderedDict()
for k in keys:
    d = (k + dt.timedelta(hours=7)).date()
    b = bars[k]
    x = daily.get(d)
    if x is None:
        daily[d] = [b[1], b[2]]
    else:
        x[0] = max(x[0], b[1]); x[1] = min(x[1], b[2])
dlist = list(daily.items())

def adr5(day):
    prev = [(d, v) for d, v in dlist if d < day and d.weekday() < 5 and (v[0] - v[1]) > 0][-5:]
    if len(prev) < 5:
        return None
    return sum(v[0] - v[1] for _, v in prev) / 5.0

def window(a, b):
    return [(k, bars[k]) for k in keys if a <= k < b]

out = []
day = dt.date(2025, 1, 6)
while day <= dt.date(2025, 12, 30):
    d0 = dt.datetime.combine(day, dt.time(0, 0))
    if day.weekday() in (1, 2) and winter(day):          # Tuesday, Wednesday
        fl = window(d0 - dt.timedelta(hours=8), d0)
        dayb = window(d0, d0 + dt.timedelta(hours=15))
        a = adr5(day)
        if len(fl) == 96 and len(dayb) == 180 and a:
            fh = max(b[1] for _, b in fl); flo = min(b[2] for _, b in fl)
            u = fh - flo
            omid = dayb[0][1][0]
            lon = window(d0 + dt.timedelta(hours=1), d0 + dt.timedelta(hours=5))
            lonL = min(b[2] for _, b in lon); lonH = max(b[1] for _, b in lon)
            # Judas by the baseline rule: first 02:00-04:00 bar whose own excursion below the open is inside 15-30 % of ADR5
            jud = None
            below_max = 0.0
            for k, b in dayb:
                tm = k.hour * 60 + k.minute
                drop = omid - b[2]
                if tm < 420:
                    below_max = max(below_max, drop)
                over = below_max >= 0.60 * a
                if 120 <= tm < 240 and jud is None and 0.15 * a <= drop <= 0.30 * a and drop <= 0.33 * a and not over:
                    jud = (k, drop)
            dayH = max(b[1] for _, b in dayb); dayL = min(b[2] for _, b in dayb)
            lowAt = min(dayb, key=lambda kb: kb[1][2])[0]
            highAt = max(dayb, key=lambda kb: kb[1][1])[0]
            maxUp = (dayH - fh) / u
            maxDn = (flo - dayL) / u
            last = dayb[-1][1]
            pos = (last[3] - fh) / u
            out.append((day, u * 1e4, a * 1e4, maxUp, maxDn, pos, jud, lowAt, highAt, lonL <= dayL + 1e-9, (omid - flo) / u))
    day += dt.timedelta(days=1)

print("day        dow unit  adr5  maxUp maxDn posEnd  judas(drop pips)   lowAt highAt lonLowHolds openInUnit")
for r in out:
    day, u, a, mu, md, pos, jud, la, ha, holds, oin = r
    j = "%s %.1f" % (jud[0].strftime("%H:%M"), jud[1] * 1e4) if jud else "-"
    flag = "*" if (jud and holds and mu >= 2.0 and 12 <= u <= 40) else " "
    print("%s %s %s %5.1f %5.1f %5.2f %5.2f %5.2f  %-14s %s %s %s %.2f" % (flag, day, day.strftime("%a"), u, a, mu, md, pos, j, la.strftime("%H:%M"), ha.strftime("%H:%M"), "Y" if holds else "n", oin))
