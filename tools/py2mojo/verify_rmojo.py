"""Run every samples/*.mojo with RMojo itself (`rmojo run`) and compare with the reference output.
Plain samples: the reference is the Python source run by this interpreter.
api_* samples: the reference is samples/<name>.expected, written from the real FastAPI TestClient (ref_fastapi.py).
Works on Windows and Linux; no Mojo needed.
usage: python tools/py2mojo/verify_rmojo.py <path to rmojo binary>"""
import os
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent / "samples"
rmojo = sys.argv[1]
env = dict(os.environ, RMOJO_NO_UPDATE="1", PYTHONIOENCODING="utf-8")
bad = 0
for mj in sorted(here.glob("*.mojo")):
    name = mj.stem
    if name.startswith("api_"):
        want = (here / (name + ".expected")).read_text(encoding="utf-8")
    else:
        want = subprocess.run([sys.executable, str(mj.with_suffix(".py"))], capture_output=True, text=True, encoding="utf-8", env=env).stdout
    got = subprocess.run([rmojo, "run", str(mj)], capture_output=True, text=True, encoding="utf-8", env=env)
    same = got.stdout.replace("\r\n", "\n") == want.replace("\r\n", "\n") and got.returncode == 0
    print(("MATCH " if same else "DIFF ") + name)
    if not same:
        bad += 1
        print(got.stdout[-800:] + got.stderr[-800:])
sys.exit(1 if bad else 0)
