class Money:
    def __init__(self, cents: int):
        self.cents = cents

    def __add__(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def __sub__(self, other: "Money") -> "Money":
        return Money(self.cents - other.cents)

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
