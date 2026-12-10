def safe_ratio(a: int, b: int) -> str:
    try:
        return str(a // b) + " r" + str(a % b) + " q" + str(a / b)
    except Exception as e:
        return "error: " + str(e)


def fsafe(x: float, y: float) -> str:
    try:
        return str(x / y)
    except Exception as e:
        return "error: " + str(e)


for d in [3, -4, 0]:
    print(17, d, safe_ratio(17, d))
print(fsafe(1.0, 4.0), fsafe(1.0, 0.0))
z = 0.0
try:
    print(5.5 // z)
except Exception as e:
    print("floor", e)
try:
    print(5.5 % z)
except Exception as e:
    print("mod", e)
k = 10
try:
    k //= 0
except Exception as e:
    print("aug", e, k)
words = ["héllo", "日本語", "naïve café", "ascii"]
for w in words:
    print(w, len(w), w[0], w[len(w) - 1], w[-1], w.upper())
try:
    print(words[1][3])
except Exception as e:
    print("index", e)
s = ""
for i in range(len(words[2])):
    if words[2][i] != " ":
        s += words[2][i]
print(s, len(s))
