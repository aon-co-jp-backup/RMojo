from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    name: str
    price: int


@app.exception_handler(RequestValidationError)
def invalid(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={"error": "invalid request", "code": 400})


def page(limit: int = 10) -> int:
    return limit


@app.get("/n/{x}")
def n(x: int, flag: bool = False):
    return {"x": x, "flag": flag}


@app.post("/items")
def add(item: Item, size: int = Depends(page)):
    return {"name": item.name, "price": item.price, "size": size}


REQUESTS = [
    ("GET", "/n/3"),
    ("GET", "/n/x"),
    ("GET", "/n/3?flag=maybe"),
    ("POST", "/items", '{"name": "pen", "price": 3}'),
    ("POST", "/items", '{"name": "pen"}'),
    ("POST", "/items", '{"name": "pen", "price": 3'),
    ("POST", "/items?limit=x", '{"name": "pen", "price": 3}'),
    ("GET", "/missing"),
]
