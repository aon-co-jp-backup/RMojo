from fastapi import FastAPI

app = FastAPI()


@app.get("/scale/{factor}")
def scale(factor: float, x: int = 2, neg: bool = False):
    v = factor * x
    if neg:
        v = -v
    return {"factor": factor, "x": x, "value": v}


@app.get("/flag")
def flag(on: bool, name: str = "anon"):
    return {"on": on, "name": name}


@app.get("/page/{n}")
def page(n: int, size: float = 0.5):
    return {"n": n, "size": size}


REQUESTS = [
    ("GET", "/scale/1.5"),
    ("GET", "/scale/2?x=3"),
    ("GET", "/scale/0.1?x=3&neg=true"),
    ("GET", "/scale/1e3?neg=yes"),
    ("GET", "/scale/-0.0"),
    ("GET", "/scale/abc"),
    ("GET", "/scale/1.5?x=2.0"),
    ("GET", "/scale/1.5?x=2.5"),
    ("GET", "/scale/1_0.5?x=1_0"),
    ("GET", "/scale/1.5?neg=maybe"),
    ("GET", "/scale/1.5?x=4&x=5"),
    ("GET", "/flag?on=1"),
    ("GET", "/flag?on=yes&name=a+b%20c%21"),
    ("GET", "/scale/2%2E5?x=%203%20"),
    ("GET", "/flag?on=off&name=bob"),
    ("GET", "/flag?on=True"),
    ("GET", "/flag?on=Y"),
    ("GET", "/flag?on=2"),
    ("GET", "/flag?on="),
    ("GET", "/flag"),
    ("GET", "/page/7"),
    ("GET", "/page/7?size=3"),
    ("GET", "/page/7.0"),
    ("GET", "/page/007"),
    ("GET", "/page/+7"),
    ("GET", "/page/7?size=%2B1.5"),
    ("GET", "/page/+7.5"),
    ("GET", "/scale/+.5"),
    ("GET", "/page/7?size=1."),
    ("GET", "/page/7?size=.5"),
]
