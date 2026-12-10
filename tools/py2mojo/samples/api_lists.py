from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Batch(BaseModel):
    name: str
    nums: list[int]
    tags: list[str]


@app.post("/batch")
def batch(b: Batch):
    total = 0
    for n in b.nums:
        total += n
    joined = ""
    for t in b.tags:
        if joined != "":
            joined += "+"
        joined += t.upper()
    evens: list[int] = []
    for n in b.nums:
        if n % 2 == 0:
            evens.append(n)
    return {"name": b.name, "count": len(b.nums), "total": total, "tags": b.tags, "joined": joined, "evens": evens,
            "nums": b.nums}


REQUESTS = [
    ("POST", "/batch", '{"name": "a", "nums": [1, 2, 3, 4], "tags": ["x", "y"]}'),
    ("POST", "/batch", '{"name": "empty", "nums": [], "tags": []}'),
    ("POST", "/batch", '{"name": "lax", "nums": [1.0, "2", " 3 ", true, "1_0"], "tags": ["caf\\u00e9", "日本"]}'),
    ("POST", "/batch", '{"name": "nested", "nums": [ 5 ,6 ], "tags": [ "a" , "b,c" ], "extra": [[1], {"k": [2]}]}'),
    ("POST", "/batch", '{"name": "badnum", "nums": [1, "x"], "tags": []}'),
    ("POST", "/batch", '{"name": "frac", "nums": [1.5], "tags": []}'),
    ("POST", "/batch", '{"name": "numtag", "nums": [], "tags": [1]}'),
    ("POST", "/batch", '{"name": "nulltag", "nums": [], "tags": [null]}'),
    ("POST", "/batch", '{"name": "notlist", "nums": 5, "tags": []}'),
    ("POST", "/batch", '{"name": "strlist", "nums": "123", "tags": []}'),
    ("POST", "/batch", '{"name": "objlist", "nums": {"a": 1}, "tags": []}'),
    ("POST", "/batch", '{"name": "nulllist", "nums": null, "tags": []}'),
    ("POST", "/batch", '{"name": "miss", "tags": []}'),
    ("POST", "/batch", '{"name": "trail", "nums": [1,], "tags": []}'),
]
