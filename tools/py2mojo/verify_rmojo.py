"""Run every samples/*.mojo with RMojo itself (`rmojo run`) and compare with the reference output.
Plain samples are re-converted by this interpreter first (messages such as ZeroDivisionError's differ between
Python versions), and the reference is the Python source run by the same interpreter.
api_* samples: the reference is samples/<name>.expected, written from the real FastAPI TestClient (ref_fastapi.py).
Works on Windows and Linux; no Mojo needed.
usage: python tools/py2mojo/verify_rmojo.py <path to rmojo binary>"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

here = Path(__file__).resolve().parent / "samples"
rmojo = sys.argv[1]
env = dict(os.environ, RMOJO_NO_UPDATE="1", PYTHONIOENCODING="utf-8")
bad = 0
for src in sorted(here.glob("*.py")):
    name = src.stem
    mj = src.with_suffix(".mojo")
    if name.startswith("api_"):
        want = (here / (name + ".expected")).read_text(encoding="utf-8")
    else:
        want = subprocess.run([sys.executable, str(mj.with_suffix(".py"))], capture_output=True, text=True, encoding="utf-8", env=env).stdout
    if not name.startswith("api_"):
        import py2mojo  # noqa: E402
        mj = Path(os.environ.get("TEMP", "/tmp")) / ("p2m_rmojo_" + name + ".mojo")
        mj.write_text(py2mojo.convert((here / (name + ".py")).read_text(encoding="utf-8")), encoding="utf-8")
    got = subprocess.run([rmojo, "run", str(mj)], capture_output=True, text=True, encoding="utf-8", env=env)
    same = got.stdout.replace("\r\n", "\n") == want.replace("\r\n", "\n") and got.returncode == 0
    print(("MATCH " if same else "DIFF ") + name)
    if not same:
        bad += 1
        sys.stdout.buffer.write((got.stdout[-800:] + got.stderr[-800:]).encode("utf-8", "replace"))
sys.exit(1 if bad else 0)
