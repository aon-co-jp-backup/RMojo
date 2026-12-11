from fastapi import Cookie, Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

app = FastAPI()


@app.exception_handler(RequestValidationError)
def bad_request(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"ok": False, "errors": exc.errors()})


def paging(limit: int = 10, z: int = Header()) -> int:
    return limit


@app.get("/a/{n}")
def a(n: int, f: float = 1.0, b: bool = False, s: str = Header(), k: int = Cookie(0), q: int = Depends(paging)):
    return {"n": n, "f": f, "b": b, "s": s, "k": k, "q": q}


REQUESTS = [
    ("GET", "/a/x?f=y&b=z&limit=w", "", {"z": "1"}),
    ("GET", "/a/2.5?f=1e5", "", {"s": "x", "z": "q", "cookie": "k=1.5"}),
    ("GET", "/a/1"),
    ("GET", "/a/7?b=yes&limit=3", "", {"s": "tea", "z": "1", "cookie": "k=4"}),
]
