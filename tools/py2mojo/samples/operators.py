class Money:
    def __init__(self, cents: int):
        self.cents = cents

    def __add__(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def __sub__(self, other: "Money") -> "Money":
        return Money(self.cents - other.cents)

    def __mul__(self, k: int) -> "Money":
        return Money(self.cents * k)

    def __rmul__(self, k: int) -> "Money":
        return Money(self.cents * k)

    def __floordiv__(self, k: int) -> "Money":
        return Money(self.cents // k)

    def __mod__(self, k: int) -> "Money":
        return Money(self.cents % k)

    def __neg__(self) -> "Money":
        return Money(-self.cents)

    def __lt__(self, other: "Money") -> bool:
        return self.cents < other.cents

    def __le__(self, other: "Money") -> bool:
        return self.cents <= other.cents

    def __eq__(self, other: "Money") -> bool:
        return self.cents == other.cents

    def __str__(self) -> str:
        return f"{self.cents // 100}.{self.cents % 100}"


class Vec:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y

    def __add__(self, o: "Vec") -> "Vec":
        return Vec(self.x + o.x, self.y + o.y)

    def __mul__(self, o: "Vec") -> "Vec":
        return Vec(self.x * o.x, self.y * o.y)

    def __truediv__(self, k: float) -> "Vec":
        return Vec(self.x / k, self.y / k)

    def __rmul__(self, k: float) -> "Vec":
        return Vec(self.x * k, self.y * k)

    def __gt__(self, o: "Vec") -> bool:
        return self.x * self.x + self.y * self.y > o.x * o.x + o.y * o.y

    def __str__(self) -> str:
        return f"({self.x}, {self.y})"


a = Money(1050)
b = Money(275)
c = a + b
d = c - a - b
print(c, d, a < b, b < a, a > b, a <= a, a >= b, a == b, a != b)
total = Money(0)
for p in [5, 10, 20]:
    total = total + Money(p)
print(total, total < a)
u = Vec(1.5, 2.0)
v = Vec(0.5, -1.0)
w = u + v * u
print(w, u > v, u < v, v > u)
if u > v and not (v > u):
    print("u wins")


class Wallet:
    def __init__(self):
        self.total = Money(0)
        self.count = 0

    def take(self, m: Money):
        self.total += m
        self.count += 1


w2 = Wallet()
w2.take(Money(150))
w2.take(Money(275))
print(w2.total, w2.count)
acc = Money(1)
for q in [2, 3]:
    acc += Money(q)
acc -= Money(1)
pos = Vec(0.0, 0.0)
pos += Vec(1.5, -2.0)
pos *= Vec(2.0, 2.0)
print(acc, pos)
fee = Money(125)
print(fee * 3, 4 * fee, 2 * fee + fee * 2)
fee *= 10
print(fee, 0.5 * pos, 2.0 * pos * Vec(1.0, 0.5))
bill = Money(1000)
print(bill // 3, bill % 300, -bill, -(bill // 4) + bill)
pos /= 4.0
print(pos, Vec(1.0, 3.0) / 0.5)
try:
    print(bill // 0)
except Exception as e:
    print("error:", e)
