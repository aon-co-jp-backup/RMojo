from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Series(BaseModel):
    label: str
    values: list[float]
    scale: float = 1.0


@app.post("/series")
def series(s: Series):
    total = 0.0
    scaled: list[float] = []
    for v in s.values:
        total += v
        scaled.append(v * s.scale)
    mean = 0.0
    if len(s.values) > 0:
        mean = total / len(s.values)
    return {"label": s.label, "n": len(s.values), "total": total, "mean": mean, "scaled": scaled, "values": s.values}


REQUESTS = [
    ("POST", "/series", '{"label": "a", "values": [1.5, 2, 0.1, 0.2]}'),
    ("POST", "/series", '{"label": "b", "values": [], "scale": 2}'),
    ("POST", "/series", '{"label": "c", "values": [1e20, -0.0, 2.5E-5, "3.25", " 4 ", true, "1_0.5"], "scale": 0.5}'),
    ("POST", "/series", '{"label": "d", "values": [1, "x"]}'),
    ("POST", "/series", '{"label": "e", "values": [null]}'),
    ("POST", "/series", '{"label": "f", "values": 1.5}'),
    ("POST", "/series", '{"label": "g"}'),
]
