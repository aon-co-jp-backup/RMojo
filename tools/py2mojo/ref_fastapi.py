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
client = TestClient(mod.app, raise_server_exceptions=False)  # a 500 is a response too
import pydantic  # noqa: E402
has_models = any(isinstance(v, type) and issubclass(v, pydantic.BaseModel) and v is not pydantic.BaseModel
                 for v in vars(mod).values())
if "rfastapi.accelerate" in src:
    import rfastapi
    sys.stderr.write("rfastapi backend: %s\n" % rfastapi.backend())
for req in mod.REQUESTS:
    method, target, sent, hd = (tuple(req) + ("", {})[len(req) - 2:])[:4]
    # header values go out as raw UTF-8 bytes (httpx refuses non-ASCII str); Starlette reads them as latin-1
    headers = {k: v.encode("utf-8") for k, v in hd.items()}
    if sent:
        headers["content-type"] = "application/json"
        r = client.request(method, target, content=sent.encode("utf-8"), headers=headers)
    else:
        r = client.request(method, target, headers=headers)
    # 422 bodies (FastAPI's validation details) are compared only for apps without body models
    # malformed JSON: Python's json error message and position are not reproduced, only the kind
    body = " !json_invalid" if '"json_invalid"' in r.text else " " + r.text
    shown = "%s %s" % (method, target) + (" " + sent if sent else "") + "".join(" [%s: %s]" % kv for kv in hd.items())
    print("%s %d%s" % (shown, r.status_code, body))
if "rfastapi.accelerate" in src:
    sys.stderr.write("rfastapi accelerated: %s\n" % (getattr(mod.app.router, "_rfastapi_state", None) is not None))
