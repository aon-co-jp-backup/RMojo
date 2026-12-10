from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


class Geo(BaseModel):
    lat: float
    lng: float = 0.0


class Address(BaseModel):
    city: str
    zip: str = "000"
    geo: Geo


class User(BaseModel):
    name: str
    age: int
    home: Address
    vip: bool = False


@app.post("/users")
def create_user(user: User):
    if user.age < 0:
        raise HTTPException(status_code=400, detail="bad age")
    where = user.home.city + "/" + user.home.zip
    return {"name": user.name, "where": where, "lat": user.home.geo.lat, "lng": user.home.geo.lng,
            "vip": user.vip, "next_age": user.age + 1}


REQUESTS = [
    ("POST", "/users", '{"name": "ann", "age": 30, "home": {"city": "Tokyo", "geo": {"lat": 35.68}}}'),
    ("POST", "/users", '{"name": "bob", "age": "41", "vip": true, "home": {"zip": "123", "city": "Osaka", "geo": {"lng": 135.5, "lat": 34.69}}}'),
    ("POST", "/users", '{"home": {"geo": {"lat": 1, "extra": [1, {"x": 2}]}, "city": "\\u4eac\\u90fd"}, "age": 5, "name": "c"}'),
    ("POST", "/users", '{"name": "neg", "age": -1, "home": {"city": "x", "geo": {"lat": 0}}}'),
    ("POST", "/users", '{"name": "nohome", "age": 1}'),
    ("POST", "/users", '{"name": "nullhome", "age": 1, "home": null}'),
    ("POST", "/users", '{"name": "numhome", "age": 1, "home": 5}'),
    ("POST", "/users", '{"name": "arrhome", "age": 1, "home": [1]}'),
    ("POST", "/users", '{"name": "nogeo", "age": 1, "home": {"city": "x"}}'),
    ("POST", "/users", '{"name": "badlat", "age": 1, "home": {"city": "x", "geo": {"lat": "n"}}}'),
    ("POST", "/users", '{"name": "nocity", "age": 1, "home": {"geo": {"lat": 2}}}'),
    ("POST", "/users", '{"name": "broken", "age": 1, "home": {"city": "x", "geo": {"lat": 2}'),
    ("GET", "/users"),
]
