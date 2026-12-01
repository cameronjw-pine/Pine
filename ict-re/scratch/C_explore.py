"""Scratch: first look at the cached HistData EURUSD M1 file (untrusted data, read as text only).
Run:  python3 -I ict-re/scratch/C_explore.py <csv>
"""
import sys, csv, datetime as dt, collections
path = sys.argv[1]
rows = 0
first = last = None
bad = 0
week_first = collections.OrderedDict()   # iso week -> first stamp
prev = None
gaps = collections.Counter()
with open(path, newline="") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        parts = line.split(";")
        if len(parts) != 6:
            bad += 1
            continue
        try:
            t = dt.datetime.strptime(parts[0], "%Y%m%d %H%M%S")
            o, h, l, c = (float(x) for x in parts[1:5])
        except ValueError:
            bad += 1
            continue
        rows += 1
        if first is None:
            first = (t, o, h, l, c)
        last = (t, o, h, l, c)
        if prev is not None and (t - prev) > dt.timedelta(hours=30):
            week_first[t.strftime("%Y-%m-%d")] = (prev, t)
        prev = t
print("rows", rows, "bad", bad)
print("first", first)
print("last", last)
print("weekend gaps (last bar before -> first bar after), fixed-EST stamps:")
for k, (a, b) in list(week_first.items()):
    print("  ", a.strftime("%a %Y-%m-%d %H:%M"), "->", b.strftime("%a %Y-%m-%d %H:%M"))
