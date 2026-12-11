from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

app = FastAPI()


class ShopError(Exception):
    """Base of the shop's own errors."""


class OutOfStock(ShopError):
    pass


class Closed(ShopError):
    pass


class Banned(Exception):
    pass


class LowStock(ShopError):
    def __init__(self, item: str, left: int, price: float):
        super().__init__(f"only {left} {item} left")
        self.item = item
        self.left = left
        self.price = price


class Limit(Exception):
    def __init__(self, user: str, over: bool):
        super().__init__("limit for " + user)
        self.user = user
        self.over = over


@app.exception_handler(ShopError)
def shop_error(request: Request, exc: ShopError):
    return JSONResponse(status_code=409, content={"error": "shop", "message": str(exc)})


@app.exception_handler(OutOfStock)
def out_of_stock(request: Request, exc: OutOfStock):
    return JSONResponse(status_code=418, content={"message": f"Oops! {exc} is sold out", "retry": True})


@app.exception_handler(Banned)
def banned(request: Request, exc: Banned):
    return JSONResponse(status_code=403, content={"banned": str(exc), "len": len(str(exc))})


@app.exception_handler(LowStock)
def low_stock(request: Request, exc: LowStock):
    return JSONResponse(status_code=409, content={"item": exc.item, "left": exc.left, "cost": exc.price * exc.left,
                                                  "message": str(exc)})


@app.exception_handler(Limit)
def limit(request: Request, exc: Limit):
    if exc.over:
        return JSONResponse(status_code=429, content={"user": exc.user, "why": f"{exc}"})
    return JSONResponse(status_code=402, content={"user": exc.user})


def check_stock(name: str, qty: int) -> int:
    if qty == 4:
        raise LowStock(name, qty - 1, price=2.5)
    if qty == 5:
        raise Limit(over=qty > 4, user=name)
    if qty > 5:
        raise OutOfStock(name)
    return qty * 3


def customer(who: str = "guest") -> str:
    if who == "mallory":
        raise Banned("user " + who)
    return who


@app.get("/buy/{name}")
def buy(name: str, qty: int = 1, user: str = Depends(customer)):
    if name == "night":
        raise Closed("closed at night")
    if name == "free":
        raise HTTPException(status_code=400, detail="nothing is free")
    return {"name": name, "price": check_stock(name, qty), "user": user}


@app.get("/whoami")
def whoami(user: str = Depends(customer)):
    if user == "nobody":
        raise Closed()
    return user


REQUESTS = [
    ("GET", "/buy/tea?qty=4"),
    ("GET", "/buy/tea?qty=5"),
    ("GET", "/buy/tea"),
    ("GET", "/buy/tea?qty=9"),
    ("GET", "/buy/night"),
    ("GET", "/buy/free"),
    ("GET", "/buy/tea?who=mallory"),
    ("GET", "/buy/tea?who=mallory&qty=x"),
    ("GET", "/buy/tea?qty=x"),
    ("GET", "/whoami?who=bob"),
    ("GET", "/whoami?who=nobody"),
    ("GET", "/whoami?who=mallory"),
]
