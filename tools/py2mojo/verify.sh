#!/usr/bin/env bash
# WSL (Ubuntu-24.04) で元の Python / FastAPI と変換後 Mojo の出力を比べる。
# Compares the original Python (or FastAPI app via TestClient) with the converted Mojo.
# usage: bash verify.sh [name...]   (default: every samples/*.py)
#   samples/api_*.py are FastAPI/RFastAPI apps (reference: /root/fa-venv with fastapi+httpx),
#   other samples are plain Python (reference: python3).
#   RFASTAPI_PY: dir holding the real rfastapi package + built rfastapi_cext (default /root/rfa/python).
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/samples"
names=("$@")
if [ ${#names[@]} -eq 0 ]; then for f in *.py; do names+=("${f%.py}"); done; fi
fail=0
for n in "${names[@]}"; do
  if [[ $n == api_* ]]; then
    python3 "$here/fastapi2mojo.py" "$n.py" "/tmp/p2m_$n.mojo" || { echo "TODO $n"; fail=1; continue; }
    PYTHONPATH="${RFASTAPI_PY:-/root/rfa/python}" /root/fa-venv/bin/python -W ignore "$here/ref_fastapi.py" "$n.py" > "/tmp/p2m_py_$n.txt"
  else
    python3 "$here/py2mojo.py" "$n.py" "/tmp/p2m_$n.mojo" || { echo "TODO $n"; fail=1; continue; }
    python3 "$n.py" > "/tmp/p2m_py_$n.txt"
  fi
  (source /root/mojo-venv/bin/activate && mojo "/tmp/p2m_$n.mojo") > "/tmp/p2m_mj_$n.txt" 2> "/tmp/p2m_err_$n.txt"
  if cmp -s "/tmp/p2m_py_$n.txt" "/tmp/p2m_mj_$n.txt" && [ ! -s "/tmp/p2m_err_$n.txt" ]; then
    echo "MATCH $n"
  else
    echo "DIFF $n"; fail=1
  fi
done
exit $fail
