def parse_age(s: str) -> int:
    if len(s) == 0:
        raise ValueError("empty age")
    n = 0
    for i in range(len(s)):
        c = s[i]
        if c < "0" or c > "9":
            raise ValueError("bad digit " + c + " in " + s)
        n = n * 10 + int(c)
    return n


def safe_div(a: int, b: int) -> int:
    if b == 0:
        raise RuntimeError(f"division of {a} by zero")
    return a // b


inputs = ["42", "", "7x", "130"]
ok: list[int] = []
bad: list[str] = []
for s in inputs:
    try:
        v = parse_age(s)
        ok.append(v)
        print("ok", v)
    except Exception as e:
        bad.append(s)
        print("error:", e)
print(ok, len(ok))
print(bad)
names = ["it's", "plain", "say \"hi\""]
print(names)
for b in [3, 0]:
    try:
        print(safe_div(10, b))
    except:
        print("caught")
try:
    try:
        safe_div(1, 0)
    except Exception as inner:
        print("inner", inner)
        raise Exception("rethrown: " + str(inner))
except Exception as outer:
    print("outer", outer)
