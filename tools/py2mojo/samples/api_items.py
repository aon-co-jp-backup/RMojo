from fastapi import FastAPI, HTTPException

app = FastAPI()


def price_of(item_id: int) -> int:
    return item_id * 100 + 50


@app.get("/")
def root():
    return {"message": "hello", "ok": True}


@app.get("/items/{item_id}")
def read_item(item_id: int, q: str = "none", qty: int = 1):
    if item_id > 100:
        raise HTTPException(status_code=404, detail="item not found")
    return {"item_id": item_id, "q": q, "total": price_of(item_id) * qty}


@app.get("/users/{name}/tags")
def tags(name: str, n: int):
    out: list[str] = []
    for i in range(n):
        out.append(name + "-" + str(i))
    return {"user": name, "tags": out, "count": len(out)}


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    return {"deleted": item_id}


@app.get("/count")
def count():
    return 42


REQUESTS = [
    ("GET", "/"),
    ("GET", "/items/3"),
    ("GET", "/items/7?q=abc&qty=3"),
    ("GET", "/items/500"),
    ("GET", "/items/abc"),
    ("GET", "/items/5?qty=x"),
    ("GET", "/users/amy/tags?n=3"),
    ("GET", "/users/amy/tags"),
    ("DELETE", "/items/9"),
    ("POST", "/items/9"),
    ("GET", "/nothing/here"),
    ("GET", "/count"),
]
