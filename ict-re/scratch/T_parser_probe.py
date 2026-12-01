"""Brief T parser hunt: does a pip-installed Pine parser accept the frozen baseline unmodified?
Usage: python3 -I scratch/T_parser_probe.py <site-dir> <pine-file> [more files]"""
import sys, time, traceback
site, files = sys.argv[1], sys.argv[2:]
sys.path.insert(0, site)
try:
    import pynescript, pynescript.ast as past
    print("pynescript", getattr(pynescript, "__version__", "?"))
except Exception as e:
    print("IMPORT FAIL", repr(e)); sys.exit(2)
for f in files:
    src = open(f, "rb").read().decode("utf-8")
    for label, text in (("unmodified", src), ("lf-only", src.replace("\r\n", "\n"))):
        t0 = time.time()
        try:
            tree = past.parse(text)
            print(f"{f} [{label}]: PARSED in {time.time()-t0:.1f}s ->", type(tree).__name__, "body", len(getattr(tree, "body", [])))
        except BaseException as e:
            msg = str(e).strip().splitlines()
            print(f"{f} [{label}]: FAIL in {time.time()-t0:.1f}s ->", type(e).__name__, "|", " / ".join(msg[:6])[:900])
