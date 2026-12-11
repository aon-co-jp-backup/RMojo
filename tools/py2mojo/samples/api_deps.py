from collections.abc import Iterator
from typing import Generator

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()


def page_size(limit: int = 10, big: bool = False) -> int:
    if limit < 1:
        raise HTTPException(status_code=400, detail="limit must be positive")
    if big:
        return limit * 10
    return limit


def current_user(token: str = "") -> str:
    if token == "":
        raise HTTPException(status_code=401, detail="not authenticated")
    if token != "s3cret" and token != "admin":
        raise HTTPException(status_code=403, detail="bad token")
    return "admin" if token == "admin" else "alice"


def ratio(scale: float = 1.0) -> float:
    return scale / 2


def db_name(tenant: str = "main") -> Iterator[str]:
    if tenant == "blocked":
        raise HTTPException(status_code=423, detail="tenant locked")
    name = "db_" + tenant
    yield name


def retries(n: int = 3) -> Generator[int, None, None]:
    yield n * 2


@app.get("/db")
def db(name: str = Depends(db_name), r: int = Depends(retries)):
    return {"db": name, "retries": r}


@app.get("/items")
def items(size: int = Depends(page_size), offset: int = 0):
    return {"size": size, "offset": offset}


@app.get("/me")
def me(user: str = Depends(current_user)):
    return {"user": user}


@app.get("/users/{uid}/report")
def report(uid: int, user: str = Depends(current_user), size: int = Depends(page_size), r: float = Depends(ratio)):
    if user != "admin" and uid != 1:
        raise HTTPException(status_code=404, detail="no such report")
    return {"uid": uid, "by": user, "size": size, "half": r}


REQUESTS = [
    ("GET", "/db"),
    ("GET", "/db?tenant=acme&n=1"),
    ("GET", "/db?tenant=blocked"),
    ("GET", "/db?n=x"),
    ("GET", "/items"),
    ("GET", "/items?limit=5"),
    ("GET", "/items?limit=5&big=yes"),
    ("GET", "/items?limit=0"),
    ("GET", "/items?limit=x"),
    ("GET", "/items?limit=0&offset=x"),
    ("GET", "/items?offset=3&limit=2.0"),
    ("GET", "/me"),
    ("GET", "/me?token=s3cret"),
    ("GET", "/me?token=nope"),
    ("GET", "/me?token=admin"),
    ("GET", "/users/1/report?token=s3cret"),
    ("GET", "/users/2/report?token=s3cret"),
    ("GET", "/users/2/report?token=admin&limit=3&scale=5"),
    ("GET", "/users/2/report?limit=3"),
    ("GET", "/users/x/report?token=admin"),
    ("GET", "/users/x/report"),
    ("GET", "/users/1/report?token=admin&limit=x"),
    ("GET", "/users/1/report?token=bad&limit=x"),
    ("GET", "/users/1/report?token=admin&limit=0"),
    ("GET", "/users/1/report?token=admin&scale=abc"),
]
