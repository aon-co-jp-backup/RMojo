from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Flags(BaseModel):
    name: str
    on: bool
    bits: list[bool]
    strict: bool = False


@app.post("/flags")
def flags(f: Flags):
    count = 0
    flipped: list[bool] = []
    for b in f.bits:
        if b:
            count += 1
        flipped.append(not b)
    return {"name": f.name, "on": f.on, "strict": f.strict, "count": count, "bits": f.bits, "flipped": flipped}


REQUESTS = [
    ("POST", "/flags", '{"name": "a", "on": true, "bits": [true, false, true]}'),
    ("POST", "/flags", '{"name": "b", "on": 0, "bits": [], "strict": "yes"}'),
    ("POST", "/flags", '{"name": "c", "on": "ON", "bits": [1, 0, 1.0, 1e0, -0, "t", "F", "y", "No", "off", "1", "0", "True"]}'),
    ("POST", "/flags", '{"name": "d", "on": "Off", "bits": [true], "strict": "n"}'),
    ("POST", "/flags", '{"name": "e", "on": 2, "bits": []}'),
    ("POST", "/flags", '{"name": "f", "on": true, "bits": [0.5]}'),
    ("POST", "/flags", '{"name": "g", "on": " true ", "bits": []}'),
    ("POST", "/flags", '{"name": "h", "on": true, "bits": ["01"]}'),
    ("POST", "/flags", '{"name": "i", "on": null, "bits": []}'),
    ("POST", "/flags", '{"name": "j", "on": true, "bits": [""]}'),
    ("POST", "/flags", '{"name": "k", "on": true, "bits": true}'),
    ("POST", "/flags", '{"name": "l", "bits": []}'),
]
