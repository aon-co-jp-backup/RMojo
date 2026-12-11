from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    a: int


@app.post("/i")
def add(item: Item):
    return {"a": item.a}


REQUESTS = [
    ("POST", "/i", '  '),
    ("POST", "/i", '{'),
    ("POST", "/i", '{"a":1,}'),
    ("POST", "/i", '{"a" 1}'),
    ("POST", "/i", '[1,]'),
    ("POST", "/i", 'nul'),
    ("POST", "/i", '{a:1}'),
    ("POST", "/i", '"abc'),
    ("POST", "/i", '{"a":1}x'),
    ("POST", "/i", '"\\x"'),
    ("POST", "/i", '"a\tb"'),
    ("POST", "/i", '01'),
    ("POST", "/i", '1.'),
    ("POST", "/i", '1e+'),
    ("POST", "/i", '-'),
    ("POST", "/i", '{"a":}'),
    ("POST", "/i", '[1 2]'),
    ("POST", "/i", '"\\u12"'),
    ("POST", "/i", '"\\u1234'),
    ("POST", "/i", '"\\'),
    ("POST", "/i", '{"é":"é" x}'),
    ("POST", "/i", '{"a":{"b":[1,{"c" 2}]}}'),
    ("POST", "/i", '﻿{"a":2}'),
    ("POST", "/i", '﻿'),
    ("POST", "/i", '{"a":3}'),
]
