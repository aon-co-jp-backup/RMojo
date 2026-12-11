from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Reading(BaseModel):
    x: float
    n: int = 0


@app.get("/q")
def check(x: float):
    return {"pos": x > 0, "same": x == x}


@app.get("/echo")
def echo(x: float):
    return {"x": x}


@app.post("/b")
def body(r: Reading):
    return {"pos": r.x > 0, "same": r.x == r.x, "n": r.n}


REQUESTS = [
    ("GET", "/q?x=inf"),
    ("GET", "/q?x=nan"),
    ("GET", "/q?x=-Infinity"),
    ("GET", "/q?x=%20INF%20"),
    ("GET", "/q?x=in_f"),
    ("GET", "/q?x=%2Bnan"),
    ("GET", "/q?x=1e400"),
    ("GET", "/q?x=-1e400"),
    ("GET", "/q?x=infx"),
    ("GET", "/echo?x=inf"),
    ("GET", "/echo?x=2.5"),
    ("POST", "/b", '{"x": "inf"}'),
    ("POST", "/b", '{"x": Infinity}'),
    ("POST", "/b", '{"x": -Infinity}'),
    ("POST", "/b", '{"x": NaN}'),
    ("POST", "/b", '{"x": 1e400}'),
    ("POST", "/b", '{"x": 1, "n": "inf"}'),
    ("POST", "/b", '{"x": 1, "n": 1e400}'),
    ("POST", "/b", '{"x": 1, "n": Infinity}'),
]
