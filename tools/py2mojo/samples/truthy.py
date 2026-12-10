class Account:
    def __init__(self, cents: int):
        self.cents = cents

    def __bool__(self) -> bool:
        return self.cents > 0


class Queue:
    def __init__(self):
        self.items: list[int] = []

    def push(self, x: int):
        self.items.append(x)

    def pop(self) -> int:
        x = self.items[0]
        rest: list[int] = []
        for i in range(1, len(self.items)):
            rest.append(self.items[i])
        self.items = list(rest)
        return x

    def __len__(self) -> int:
        return len(self.items)


class Plain:
    def __init__(self):
        self.n = 1


a = Account(0)
print("empty" if not a else "funded")
a.cents = 50
if a:
    print("funded now")
q = Queue()
print(not q)
for v in [3, 1, 4]:
    q.push(v)
total = 0
while q:
    total += q.pop()
print(total, len(q), not q)
p = Plain()
if p:
    print("plain objects are true")
print(not p)
