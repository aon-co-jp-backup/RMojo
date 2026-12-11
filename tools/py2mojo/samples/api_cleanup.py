from collections.abc import Iterator

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()


def db(name: str = "main") -> Iterator[str]:
    conn = "conn:" + name
    print("open", conn)
    try:
        yield conn
    finally:
        print("close", conn)
    print("committed", conn)


def audit(user: str = "anon") -> Iterator[str]:
    print("audit start", user)
    started = len(user) * 10
    tag = "[" + user.upper() + "]"
    yield user
    print("audit end", user, tag, started + 1)


def quota(n: int = 1) -> int:
    if n > 5:
        raise HTTPException(status_code=429, detail="too many")
    return n


@app.get("/rows")
def rows(c: str = Depends(db), who: str = Depends(audit), n: int = Depends(quota), page: int = 1):
    print("handler", c, who, n)
    if page < 1:
        raise HTTPException(status_code=400, detail="bad page")
    return {"conn": c, "who": who, "n": n, "page": page}


@app.get("/plain")
def plain(c: str = Depends(db)):
    return c


REQUESTS = [
    ("GET", "/rows"),
    ("GET", "/rows?name=logs&user=amy&n=2"),
    ("GET", "/rows?page=0"),
    ("GET", "/rows?n=9"),
    ("GET", "/rows?page=x"),
    ("GET", "/rows?n=x"),
    ("GET", "/plain?name=x"),
]
