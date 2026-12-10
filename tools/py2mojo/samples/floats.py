def mean(xs: list[float]) -> float:
    s = 0.0
    for x in xs:
        s += x
    return s / len(xs)


def celsius(f: float) -> float:
    return (f - 32) * 5 / 9


def compound(principal: float, rate: float, years: int) -> float:
    v = principal
    for _ in range(years):
        v = v * (1 + rate)
    return v


def sqrt_newton(a: float) -> float:
    x = a
    for i in range(30):
        x = (x + a / x) / 2
    return x


temps = [98.6, 212.0, 32.0, -40.0, 0.5]
for t in temps:
    print(t, "F =", celsius(t), "C")
print("mean", mean(temps))
print(0.1 + 0.2, 1 / 3, 7 / 2, 10 // 3, 10.0 // 3, -7.5 % 2)
print("compound", compound(1000.0, 0.05, 10))
print("sqrt2", sqrt_newton(2.0), "sqrt9", sqrt_newton(9.0))
big: float = 1.0
for k in range(25):
    big *= 10
print(big, big / 1e30, 1e-7)
print(int(3.99), int(-3.99), round(2.5), round(3.5), round(-0.5), float("2.25") * 2, float(7))
print(abs(-2.5), max(1, 2.5), min(0.25, 3))
h = 0.0
h += 1
h /= 4
print(f"h={h} half={h / 2} str={str(1.5)}", 3 > 2.5, 2.0 == 2)
n = 1
n += 1
print(n, big - big + n)
