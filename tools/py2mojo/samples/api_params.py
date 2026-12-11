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


@app.get("/hello/{who}")
def hello(who: str):
    return {"hello": who, "n": len(who)}


@app.get("/page/{n}")
def page(n: int, size: float = 0.5):
    return {"n": n, "size": size}


REQUESTS = [
    ("GET", "/hello/J%C3%BCrgen"),
    ("GET", "/hello/%E6%9D%B1%E4%BA%AC+x"),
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
    ("GET", "/flag?on=1&name=caf%C3%A9+%E6%97%A5%E6%9C%AC"),
    ("GET", "/flag?on=1&name=%F0%9F%98%80%20ok"),
    ("GET", "/flag?on=1&name=%41%42c%25"),
    ("GET", "/flag?on=1&name=a%FFb%C3"),
    ("GET", "/flag?on=1&name=%E6%97x%ED%A0%80%F0%9F%98"),
    ("GET", "/flag?on=1&name=%C0%AF%E0%80%AF%F4%90%80%80%80z"),
    ("GET", "/hello/%C3%28"),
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
