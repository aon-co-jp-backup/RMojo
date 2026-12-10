from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    name: str
    price: int
    qty: int = 1
    gift: bool = False


class Note(BaseModel):
    text: str


@app.post("/items")
def create_item(item: Item):
    if item.price < 0:
        raise HTTPException(status_code=400, detail="negative price")
    total = item.price * item.qty
    label = item.name.upper() + (" (gift)" if item.gift else "")
    return {"name": item.name, "total": total, "label": label, "gift": item.gift}


@app.put("/items/{item_id}/note")
def put_note(item_id: int, note: Note, loud: int = 0):
    words: list[str] = []
    w = ""
    for i in range(len(note.text)):
        c = note.text[i]
        if c == " ":
            if w != "":
                words.append(w)
            w = ""
        else:
            w += c
    if w != "":
        words.append(w)
    shown = note.text.upper() if loud == 1 else note.text
    return {"item_id": item_id, "text": shown, "words": words, "n": len(words)}


REQUESTS = [
    ("POST", "/items", '{"name": "pen", "price": 120}'),
    ("POST", "/items", '{"name":"box","price":300,"qty":3,"gift":true,"extra":[1,{"a":"}"}]}'),
    ("POST", "/items", '{"name": "cup", "price": "45", "qty": 2}'),
    ("POST", "/items", '{"name": "bad", "price": -5}'),
    ("POST", "/items", '{"name": "x"}'),
    ("POST", "/items", '{"name": 7, "price": 1}'),
    ("POST", "/items", '{"name": "y", "price": 1, "gift": "maybe"}'),
    ("POST", "/items", '{"name": "z", "price": 1'),
    ("POST", "/items", '[1, 2]'),
    ("POST", "/items", '{"name": "say \\"hi\\" \\\\ ok", "price": 2}'),
    ("POST", "/items", '{"name": "café 日本", "price": 10, "qty": 2}'),
    ("GET", "/items"),
    ("PUT", "/items/4/note", '{"text": "  hello  big   world "}'),
    ("PUT", "/items/4/note?loud=1", '{"text": "naïve plan"}'),
    ("PUT", "/items/x/note", '{"text": "a"}'),
    ("PUT", "/items/5/note", '{}'),
]
