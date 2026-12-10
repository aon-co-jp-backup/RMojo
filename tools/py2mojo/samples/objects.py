class Stack:
    def __init__(self, name: str):
        self.name = name
        self.items: list[int] = []
        self.pushes = 0

    def push(self, v: int):
        self.items.append(v)
        self.pushes += 1

    def pop(self) -> int:
        if len(self.items) == 0:
            raise ValueError("pop from empty " + self.name)
        last = self.items[len(self.items) - 1]
        rest: list[int] = []
        for i in range(len(self.items) - 1):
            rest.append(self.items[i])
        self.items = list(rest)
        return last

    def size(self) -> int:
        return len(self.items)


class Point:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y


def fill(s: Stack, n: int):
    # changes the caller's object (Python passes a reference)
    for i in range(n):
        s.push(i * i)


def fill_twice(s: Stack, n: int):
    # passes it on to a function that changes it
    fill(s, n)
    fill(s, 1)


def total(s: Stack) -> int:
    # only reads
    t = 0
    for v in s.items:
        t += v
    return t


def rename(s: Stack, name: str):
    s.name = name


def make_stack(name: str, n: int) -> Stack:
    st = Stack(name)
    fill(st, n)
    return st


def midpoint(a: Point, b: Point) -> Point:
    return Point((a.x + b.x) / 2, (a.y + b.y) / 2)


def shift(p: Point, dx: float):
    p.x += dx


s = Stack("main")
fill(s, 4)
print(s.name, s.size(), s.pushes, total(s))
fill_twice(s, 2)
print(s.size(), s.pushes, total(s))
rename(s, "renamed")
print(s.name, s.pop(), s.size())
t = make_stack("made", 3)
print(t.name, t.size(), total(t), total(Stack("empty")))
t = make_stack("again", 5)
print(t.name, t.size(), total(t))
p = Point(1.0, 2.0)
q = Point(4.0, -2.5)
m = midpoint(p, q)
shift(m, 0.25)
print(m.x, m.y, p.x, q.y)
e = Stack("e")
try:
    e.pop()
except Exception as err:
    print("error:", err)
