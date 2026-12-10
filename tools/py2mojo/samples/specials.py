class Vec:
    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y

    def __eq__(self, other: "Vec") -> bool:
        return self.x == other.x and self.y == other.y

    def __str__(self) -> str:
        return f"Vec({self.x}, {self.y})"


class Bag:
    def __init__(self):
        self.items: list[str] = []

    def put(self, s: str):
        self.items.append(s)

    def __len__(self) -> int:
        return len(self.items)


a = Vec(1, 2)
b = Vec(1, 2)
c = Vec(3, 4)
print(a == b, a != b, a == c, a != c)
b.x = 9
print(a == b, b)
if a != c:
    print("differ:", a, c)
bag = Bag()
print(len(bag))
bag.put("x")
bag.put("y")
print(len(bag), len(bag) * 10)
vs: list[Vec] = []
vs.append(Vec(1, 2))
vs.append(Vec(5, 6))
n = 0
for v in vs:
    if v == a:
        n += 1
print("matches", n)
