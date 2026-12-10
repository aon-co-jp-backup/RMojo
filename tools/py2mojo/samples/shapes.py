class Shape:
    def __init__(self, name: str, sides: int):
        self.name = name
        self.sides = sides
        self.moves = 0

    def move(self, n: int):
        self.moves += n

    def area(self) -> float:
        return 0.0

    def describe(self) -> str:
        return f"{self.name} sides={self.sides} area={self.area()} moves={self.moves}"


class Rect(Shape):
    def __init__(self, w: float, h: float):
        super().__init__("rect", 4)
        self.w = w
        self.h = h

    def area(self) -> float:
        return self.w * self.h


class Square(Rect):
    def __init__(self, side: float):
        super().__init__(side, side)
        self.name = "square"

    def grow(self, d: float):
        self.w += d
        self.h += d


s = Shape("blob", 0)
r = Rect(2.0, 3.5)
q = Square(1.5)
r.move(3)
q.grow(0.5)
q.move(1)
q.move(2)
print(s.describe())
print(r.describe())
print(q.describe())
sq: list[Square] = []
sq.append(Square(2.0))
sq.append(Square(0.25))
for x in sq:
    x.grow(1.0)
    print(x.describe(), x.area())
