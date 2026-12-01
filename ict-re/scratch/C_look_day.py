"""Scratch: print the hourly context around a candidate day (untrusted data, text only).
Run:  python3 -I ict-re/scratch/C_look_day.py <csv> 2025-02-25
"""
import sys, datetime as dt, collections
path, day = sys.argv[1], dt.date.fromisoformat(sys.argv[2])
lo_t = dt.datetime.combine(day - dt.timedelta(days=9), dt.time(0, 0))
hi_t = dt.datetime.combine(day, dt.time(17, 0))
H1 = collections.OrderedDict(); M5 = collections.OrderedDict()
with open(path, newline="") as fh:
    for line in fh:
        p = line.strip().split(";")
        if len(p) != 6:
            continue
        t = dt.datetime.strptime(p[0], "%Y%m%d %H%M%S")
        if not (lo_t <= t < hi_t):
            continue
        o, h, l, c = float(p[1]), float(p[2]), float(p[3]), float(p[4])
        for store, k in ((H1, t.replace(minute=0, second=0)), (M5, t.replace(minute=t.minute - t.minute % 5, second=0))):
            b = store.get(k)
            if b is None:
                store[k] = [o, h, l, c]
            else:
                b[1] = max(b[1], h); b[2] = min(b[2], l); b[3] = c
print("H1 bars (NY open time)  O H L C   range pips  dir")
for k, b in H1.items():
    if k >= dt.datetime.combine(day - dt.timedelta(days=4), dt.time(0, 0)):
        print(k.strftime("%a %m-%d %H:%M"), "%.5f %.5f %.5f %.5f  %5.1f %s" % (b[0], b[1], b[2], b[3], (b[1] - b[2]) * 1e4, "dn" if b[3] < b[0] else "up"))
d0 = dt.datetime.combine(day, dt.time(0, 0))
fl = [(k, b) for k, b in M5.items() if d0 - dt.timedelta(hours=8) <= k < d0]
fh = max(b[1] for _, b in fl); flo = min(b[2] for _, b in fl)
print("float", fh, flo, "unit pips", (fh - flo) * 1e4, "midnight open", M5[d0][0])
for n in (-1, 1, 2, 3, 4):
    print(" rung", n, round(fh + n * (fh - flo), 5) if n > 0 else round(flo - (fh - flo), 5))
