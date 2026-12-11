from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Geo(BaseModel):
    lat: float


class Item(BaseModel):
    n: int
    x: float = 1.0
    s: str = ""
    f: bool = False
    g: Geo
    xs: list[int]
    tags: list[str]


@app.post("/b")
def make(it: Item, k: int = 0):
    return {"n": it.n, "x": it.x, "s": it.s, "f": it.f, "lat": it.g.lat, "xs": it.xs, "tags": it.tags, "k": k}


REQUESTS = [
    ("POST", "/b", '{"n": 1.5, "g": {"lat": 1}, "xs": [], "tags": []}'),
    ("POST", "/b?k=z", '{"n": "x", "x": "y", "s": 3, "f": 2, "xs": [1, "a", 2.5], "g": {"lat": 0}}'),
    ("POST", "/b?k=z", '{}'),
    ("POST", "/b", '[1, {"a": [true, null]}]'),
    ("POST", "/b", '"str"'),
    ("POST", "/b", 'null'),
    ("POST", "/b"),
    ("POST", "/b", '{"n": 1,}'),
    ("POST", "/b", 'x'),
    ("POST", "/b", '{"n": null, "x": null, "s": null, "f": null, "g": null, "xs": null}'),
    ("POST", "/b", '{"n": true, "x": [1], "s": {"a": 1.0, "b": 1e2}, "f": "maybe", "g": 3}'),
    ("POST", "/b", '{"n": 1, "g": {}, "tags": ["a", 1, "café"]}'),
    ("POST", "/b", '{"n": 1, "g": {"lat": "q", "z": -0}}'),
    ("POST", "/b", '{"n": 1, "xs": 5, "g": {"lat": 2}}'),
    ("POST", "/b", '{"n": 1e400, "g": {"lat": 2}, "xs": [], "tags": []}'),
    ("POST", "/b", '{"n": Infinity, "g": {"lat": 2}, "xs": [], "tags": []}'),
    ("POST", "/b", '{"n": "1.5", "s": 1.0, "g": {"lat": "1e400"}}'),
    ("POST", "/b", '{"n": "\\u00e9", "g": {"lat": 1}, "xs": [], "tags": []}'),
    ("POST", "/b", '{"n": 2, "g": {"lat": 1.5}, "xs": [1, "2"], "tags": ["t"]}'),
    ("POST", "/b", '{"n": 1, "f": 0.5, "g": {"lat": 1}, "xs": [], "tags": []}'),
]
