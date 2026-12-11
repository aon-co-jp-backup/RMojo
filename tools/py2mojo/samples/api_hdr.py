from fastapi import FastAPI, Header

app = FastAPI()


@app.get("/h")
def h(s: str = Header(), n: int = Header(0)):
    return {"s": s, "len": len(s), "n": n}


REQUESTS = [
    ("GET", "/h", "", {"s": "café"}),
    ("GET", "/h", "", {"s": "日本 ", "n": "4"}),
    ("GET", "/h", "", {"s": "x", "n": "４"}),
]
