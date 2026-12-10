import rfastapi
from fastapi import FastAPI, HTTPException

app = FastAPI()


def fizz(n: int) -> str:
    if n % 15 == 0:
        return "FizzBuzz"
    if n % 3 == 0:
        return "Fizz"
    if n % 5 == 0:
        return "Buzz"
    return str(n)


@app.get("/fizz/{n}")
def fizz_one(n: int):
    if n <= 0:
        raise HTTPException(status_code=400, detail="n must be positive")
    return {"n": n, "say": fizz(n)}


@app.get("/fizz")
def fizz_range(upto: int = 5, sep: str = ","):
    words: list[str] = []
    i = 1
    while i <= upto:
        words.append(fizz(i))
        i += 1
    joined = ""
    for w in words:
        if joined != "":
            joined += sep
        joined += w
    return {"upto": upto, "text": joined, "words": words}


@app.put("/echo/{word}")
def echo(word: str, times: int = 2):
    nums: list[int] = []
    for i in range(times):
        nums.append(i * i)
    return {"word": word.upper(), "squares": nums, "quoted": "say \"" + word + "\""}


@app.get("/a")
def r_a():
    return {"r": "a"}


@app.get("/b/{k}")
def r_b(k: int):
    return {"r": "b", "k": k}


@app.get("/c")
def r_c():
    return {"r": "c"}


@app.delete("/d/{name}")
def r_d(name: str):
    return {"deleted": name}


@app.get("/e")
def r_e(tag: str = "none"):
    return {"tag": tag}


# RFastAPI: speeds up route lookup only; responses stay FastAPI's (needs 8+ routes to take effect)
rfastapi.accelerate(app)


REQUESTS = [
    ("GET", "/fizz/15"),
    ("GET", "/fizz/9"),
    ("GET", "/fizz/0"),
    ("GET", "/fizz/-3"),
    ("GET", "/fizz"),
    ("GET", "/fizz?upto=16&sep=;"),
    ("PUT", "/echo/hi?times=4"),
    ("GET", "/echo/hi"),
    ("PUT", "/echo"),
    ("GET", "/e"),
    ("GET", "/e?tag=hot"),
    ("GET", "/b/7"),
    ("GET", "/b/x"),
    ("DELETE", "/d/z"),
    ("GET", "/d/z"),
    ("GET", "/c"),
    ("GET", "/zz"),
]
