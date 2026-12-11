from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

app = FastAPI()


@app.exception_handler(HTTPException)
def http_error(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code + 1, content={"message": exc.detail})


@app.get("/a/{n}")
def a(n: int):
    if n < 0:
        raise HTTPException(status_code=400, detail="negative")
    return n


REQUESTS = [
    ("GET", "/a/1"),
    ("GET", "/a/-1"),
    ("GET", "/zzz"),
    ("DELETE", "/a/1"),
]
