from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class Msg(BaseModel):
    text: str
    tag: str = "-"


@app.post("/msg")
def post_msg(msg: Msg):
    return {"text": msg.text, "len": len(msg.text), "tag": msg.tag, "upper": msg.text.upper()}


REQUESTS = [
    ("POST", "/msg", r'{"text": "café"}'),
    ("POST", "/msg", r'{"text": "日本語", "tag": "Ab"}'),
    ("POST", "/msg", r'{"text": "smile 😀!"}'),
    ("POST", "/msg", r'{"text": "a\/b\\c\"d"}'),
    ("POST", "/msg", r'{"text": "tab\there\nnew\rcr"}'),
    ("POST", "/msg", r'{"text": "bell\u0007 bs\b ff\f nul\u0000 esc\u001b"}'),
    ("POST", "/msg", r'{"text": "del\u007f end"}'),
    ("POST", "/msg", r'{"text": "bad \x41"}'),
    ("POST", "/msg", r'{"text": "bad \u12G4"}'),
    ("POST", "/msg", r'{"text": "short \u12"}'),
    ("POST", "/msg", '{"text": "raw\tTAB"}'),
    ("POST", "/msg", r'{"text": "日本 ok"}'),
]
