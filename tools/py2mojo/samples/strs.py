class Money:
    def __init__(self, cents: int):
        self.cents = cents

    def add(self, c: int):
        self.cents += c

    def __str__(self) -> str:
        sign = ""
        c = self.cents
        if c < 0:
            sign = "-"
            c = -c
        return f"{sign}${c // 100}.{c % 100 // 10}{c % 10}"


class Item:
    def __init__(self, name: str, cents: int):
        self.name = name
        self.price = Money(cents)

    def __str__(self) -> str:
        return self.name + " @ " + str(self.price)


m = Money(1999)
print(m)
m.add(-2500)
print(m, "and", str(m))
it = Item("pen", 250)
it.price.add(5)
print(it)
print(f"[{it}] {len(str(it))}")
items: list[Item] = []
items.append(Item("cup", 99))
items.append(Item("box", 100000))
for x in items:
    print(x)
label = "total: " + str(items[1].price)
print(label)
