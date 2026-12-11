from fastapi import Cookie, Depends, FastAPI, Header, HTTPException

app = FastAPI()


def api_key(x_api_key: str = Header()) -> str:
    if x_api_key != "k-123":
        raise HTTPException(status_code=401, detail="bad api key")
    return x_api_key


@app.get("/whoami")
def whoami(user_agent: str = Header("unknown"), x_debug: bool = Header(False), session: str = Cookie("")):
    return {"agent": user_agent, "debug": x_debug, "session": session}


@app.get("/limits")
def limits(x_rate: int = Header(), theme: str = Cookie(default="light"), visits: int = Cookie(0)):
    return {"rate": x_rate * 2, "theme": theme, "visits": visits + 1}


@app.get("/secret")
def secret(key: str = Depends(api_key), lang: str = Header("en")):
    return {"ok": True, "lang": lang}


REQUESTS = [
    ("GET", "/whoami", "", {"User-Agent": "mojo-test/1.0"}),
    ("GET", "/whoami", "", {"User-Agent": "a", "X-Debug": "yes", "Cookie": "session=abc123"}),
    ("GET", "/whoami", "", {"user-agent": "b", "x-debug": "maybe"}),
    ("GET", "/whoami", "", {"User-Agent": "c", "Cookie": "a=1; session = s2 ;b=2"}),
    ("GET", "/whoami", "", {"User-Agent": "d", "Cookie": "session=x; session=y"}),
    ("GET", "/limits", "", {"X-Rate": "5"}),
    ("GET", "/limits", "", {"X-Rate": " 7 ", "Cookie": "theme=dark; visits=41"}),
    ("GET", "/limits", "", {"X-Rate": "5", "Cookie": "visits=many"}),
    ("GET", "/limits", "", {"X-Rate": "x"}),
    ("GET", "/limits", "", {}),
    ("GET", "/secret", "", {"X-API-Key": "k-123"}),
    ("GET", "/secret", "", {"X-API-Key": "k-123", "Lang": "ja"}),
    ("GET", "/secret", "", {"X-API-Key": "nope"}),
    ("GET", "/secret", "", {}),
]
