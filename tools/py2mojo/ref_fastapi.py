"""Reference side of the FastAPI check: run REQUESTS against the real app with TestClient.
Prints the same "METHOD TARGET STATUS BODY" lines as the generated Mojo main() (422: status only).
usage (needs fastapi + httpx): python ref_fastapi.py <app.py>"""
import importlib.util
import sys
import types

from fastapi.testclient import TestClient

path = sys.argv[1]
src = open(path, encoding="utf-8").read()
# RFastAPI apps import `rfastapi`; for the reference run they are served by FastAPI itself (same routing rules).
if "rfastapi" in src and importlib.util.find_spec("rfastapi") is None:
    import fastapi
    shim = types.ModuleType("rfastapi")
    shim.FastAPI = fastapi.FastAPI
    shim.HTTPException = fastapi.HTTPException
    sys.modules["rfastapi"] = shim
spec = importlib.util.spec_from_file_location("app_under_test", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
client = TestClient(mod.app)
for method, target in mod.REQUESTS:
    r = client.request(method, target)
    body = "" if r.status_code == 422 else " " + r.text
    print("%s %s %d%s" % (method, target, r.status_code, body))
