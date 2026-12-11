from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    n: int
    s: str = ""


@app.post("/b")
def make(it: Item):
    return {"n": it.n, "s": it.s}


REQUESTS = [
    ("POST", "/b", '{"n": 1, "n": 2}'),
    ("POST", "/b", '{"n": "x", "n": 3}'),
    ("POST", "/b", '{"n": 3, "n": "x"}'),
    ("POST", "/b", '{"\\u006e": 4, "s": "a"}'),
    ("POST", "/b", '{"n": 1, "\\u006e": 5}'),
    ("POST", "/b", '{"s": 1, "z": 1, "s": 2}'),
    ("POST", "/b", '[{"a": 1, "b": 2, "a": 3}]'),
]
