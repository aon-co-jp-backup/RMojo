def fib(n: int) -> int:
    a = 0
    b = 1
    i = 0
    while i < n:
        t = a + b
        a = b
        b = t
        i += 1
    return a


def classify(x: int) -> str:
    if x < 0:
        return "neg"
    elif x == 0:
        return "zero"
    elif x % 2 == 0:
        return "even"
    else:
        return "odd"


def total(xs: list[int]) -> int:
    s = 0
    for x in xs:
        s += x
    return s


def count_words(words: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for w in words:
        if w in counts:
            counts[w] = counts[w] + 1
        else:
            counts[w] = 1
    return counts


nums = [3, -1, 0, 8, 5]
for n in nums:
    print(n, classify(n))
print("total", total(nums))
squares: list[int] = []
for i in range(1, 6):
    squares.append(i * i)
print("len", len(squares), "last", squares[len(squares) - 1])
squares[0] = 100
print("first", squares[0], "sum", total(squares))
for k in range(10):
    if k == 3:
        continue
    if k > 6:
        break
    print(f"fib({k}) = {fib(k)}")
c = count_words(["a", "b", "a", "c", "b", "a"])
for w, n in c.items():
    print(w, n)
print("has a:", "a" in c, "has z:", "z" in c)
print("get z", c.get("z", 0))
ages = {"bob": 20, "amy": 31}
ages["cat"] = 7
for name in ages:
    print(name.upper(), ages[name])
msg = "n=" + str(len(ages)) + " ok=" + str(len(ages) == 3)
print(msg, -fib(7) // 2, 17 % 5, max(3, 9), abs(-4))
