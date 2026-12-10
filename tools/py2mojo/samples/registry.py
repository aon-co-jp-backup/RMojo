class Account:
    def __init__(self, owner: str, balance: float):
        self.owner = owner
        self.balance = balance
        self.ops = 0

    def deposit(self, amount: float):
        if amount <= 0.0:
            raise ValueError("bad amount")
        self.balance += amount
        self.ops += 1

    def show(self) -> str:
        return f"{self.owner}:{self.balance}:{self.ops}"


class Bank:
    def __init__(self):
        self.accounts: dict[str, Account] = {}

    def open(self, key: str, owner: str):
        if key in self.accounts:
            raise KeyError(key)
        self.accounts[key] = Account(owner, 0.0)

    def pay(self, key: str, amount: float):
        self.accounts[key].deposit(amount)

    def total(self) -> float:
        t = 0.0
        for k in self.accounts:
            t += self.accounts[k].balance
        return t


book: dict[str, Account] = {}
book["a1"] = Account("ann", 10.0)
book["b2"] = Account("bob", 2.5)
book["a1"].deposit(5.25)
book["b2"].balance *= 2
for k in book:
    print(k, book[k].show())
print(len(book), "a1" in book, "zz" in book)

bank = Bank()
bank.open("x", "xavier")
bank.open("y", "yuki")
bank.pay("x", 100.0)
bank.pay("y", 0.5)
bank.pay("x", 1.0)
print(bank.accounts["x"].show(), bank.total())
try:
    bank.open("x", "again")
except Exception as e:
    print("error:", e)
try:
    bank.pay("y", -1.0)
except Exception as e:
    print("error:", e)
