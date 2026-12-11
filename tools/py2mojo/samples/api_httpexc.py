from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()


@app.exception_handler(StarletteHTTPException)
def http_error(request: Request, exc: StarletteHTTPException):
    code = exc.status_code
    kind = "client" if code < 500 else "server"
    return JSONResponse(status_code=code, content={"ok": False, "status": code, "kind": kind, "error": exc.detail})


def token(t: str = "") -> str:
    if t == "":
        raise HTTPException(status_code=401, detail="login first")
    return t


@app.get("/items/{n}")
def item(n: int):
    if n > 10:
        raise HTTPException(status_code=404, detail="no item " + str(n))
    if n == 7:
        raise HTTPException(status_code=503, detail=7)
    return {"n": n}


@app.get("/me")
def me(user: str = Depends(token)):
    return {"user": user}


REQUESTS = [
    ("GET", "/items/3"),
    ("GET", "/items/42"),
    ("GET", "/items/7"),
    ("GET", "/items/x"),
    ("GET", "/me"),
    ("GET", "/me?t=bob"),
    ("GET", "/nowhere"),
    ("POST", "/items/3"),
]
