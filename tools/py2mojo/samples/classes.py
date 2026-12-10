class Counter:
    def __init__(self, name: str, start: int):
        self.name = name
        self.count = start
        self.history: list[int] = []

    def bump(self, by: int):
        self.count += by
        self.history.append(self.count)

    def bump_twice(self):
        self.bump(1)
        self.bump(1)

    def describe(self) -> str:
        return f"{self.name}={self.count} after {len(self.history)} bumps"


class Account:
    def __init__(self, owner: str, balance: float):
        self.owner = owner
        self.balance = balance
        self.log: dict[str, int] = {}

    def deposit(self, amount: float):
        if amount <= 0:
            raise ValueError("deposit must be positive")
        self.balance += amount
        self.log["deposit"] = self.log.get("deposit", 0) + 1

    def withdraw(self, amount: float) -> bool:
        if amount > self.balance:
            self.log["refused"] = self.log.get("refused", 0) + 1
            return False
        self.balance -= amount
        return True

    def ratio(self, other_total: float) -> float:
        return self.balance / other_total


c = Counter("clicks", 10)
c.bump(5)
c.bump_twice()
print(c.describe(), c.history)
c.name = "taps"
c.count = 0
print(c.describe())
a = Account("amy", 100.0)
a.deposit(50.5)
print(a.withdraw(500.0), a.withdraw(20.0), a.balance)
try:
    a.deposit(-1.0)
except Exception as e:
    print("error:", e)
for k in a.log:
    print(k, a.log[k])
try:
    print(a.ratio(0.0))
except Exception as e:
    print("ratio:", e)
print(a.ratio(261.0), a.owner.upper())
