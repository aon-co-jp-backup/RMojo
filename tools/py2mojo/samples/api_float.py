from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


class Order(BaseModel):
    item: str
    price: float
    qty: int = 1
    rate: float = 0.1


@app.post("/orders")
def create_order(order: Order):
    if order.price < 0.0:
        raise HTTPException(status_code=400, detail="negative price")
    sub = order.price * order.qty
    tax = sub * order.rate
    return {"item": order.item, "subtotal": sub, "tax": tax, "total": sub + tax, "half": order.price / 2}


@app.get("/scale/{k}")
def scale(k: int, by: int = 3):
    return {"k": k, "v": k * by}


REQUESTS = [
    ("POST", "/orders", '{"item": "pen", "price": 1.5}'),
    ("POST", "/orders", '{"item": "box", "price": 3, "qty": 3}'),
    ("POST", "/orders", '{"item": "gem", "price": 0.1, "qty": 3, "rate": 0.2}'),
    ("POST", "/orders", '{"item": "big", "price": 1e20}'),
    ("POST", "/orders", '{"item": "tiny", "price": 2.5E-5, "rate": 0}'),
    ("POST", "/orders", '{"item": "q", "price": "7.25"}'),
    ("POST", "/orders", '{"item": "neg", "price": -1.0}'),
    ("POST", "/orders", '{"item": "z", "price": -0.0}'),
    ("POST", "/orders", '{"item": "bad", "price": "abc"}'),
    ("POST", "/orders", '{"item": "bad2", "price": 1.}'),
    ("POST", "/orders", '{"item": "bad3", "price": [1.5]}'),
    ("POST", "/orders", '{"item": "miss"}'),
    ("POST", "/orders", '{"item": "nul", "price": null}'),
    ("POST", "/orders", '{"item": "t", "price": true}'),
    ("POST", "/orders", '{"item": "sp", "price": " 2.5 ", "qty": " 4 "}'),
    ("POST", "/orders", '{"item": "us", "price": "1_0.5", "qty": "1_0"}'),
    ("POST", "/orders", '{"item": "us2", "price": "1__0"}'),
    ("POST", "/orders", '{"item": "w", "price": 1, "qty": 3.0}'),
    ("POST", "/orders", '{"item": "w2", "price": 1, "qty": "2.0"}'),
    ("POST", "/orders", '{"item": "w3", "price": 1, "qty": 1e2}'),
    ("POST", "/orders", '{"item": "frac", "price": 1, "qty": 2.5}'),
    ("POST", "/orders", '{"item": "qt", "price": 1, "qty": true}'),
    ("POST", "/orders", '{"item": "jp", "price": 1, "qty": "日"}'),
    ("GET", "/scale/4"),
]
