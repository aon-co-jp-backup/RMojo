# -*- coding: utf-8 -*-
"""Mojo-syntax test: `rmojo run X.mojo` must print exactly X.expected (made with official Mojo 1.3 `mojo run`). Usage: python tests/run_mojo.py <rmojo binary>"""
import glob
import subprocess
import sys

exe, bad = sys.argv[1], 0
for f in sorted(glob.glob("tests/mojo/*.mojo")):
    want = open(f[:-5] + ".expected", encoding="utf-8").read()
    got = subprocess.run([exe, "run", f], capture_output=True, text=True)
    ok = got.stdout == want and got.returncode == 0
    print(("OK   " if ok else "DIFF ") + f)
    if not ok:
        bad += 1
        print("--- official\n" + want + "--- rmojo\n" + got.stdout + got.stderr)
print("mojo differences=%d" % bad)
sys.exit(1 if bad else 0)
