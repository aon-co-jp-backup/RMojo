class Engine:
    def __init__(self, power: int):
        self.power = power
        self.running = False
        self.starts = 0

    def start(self):
        if self.running:
            raise RuntimeError("already running")
        self.running = True
        self.starts += 1

    def stop(self):
        self.running = False

    def status(self) -> str:
        return "on" if self.running else "off"


class Tank:
    def __init__(self, cap: float):
        self.cap = cap
        self.level = 0.0
        self.log: list[str] = []

    def fill(self, amount: float):
        self.level = min(self.cap, self.level + amount)
        self.log.append("fill " + str(amount))


class Car:
    def __init__(self, name: str, power: int):
        self.name = name
        self.engine = Engine(power)
        self.tank = Tank(40.0)
        self.km = 0

    def drive(self, km: int):
        if not self.engine.running:
            self.engine.start()
        self.km += km
        self.tank.level -= km * 0.05

    def park(self):
        self.engine.stop()

    def report(self) -> str:
        return f"{self.name}: {self.engine.status()} {self.km}km {self.tank.level} starts={self.engine.starts}"


def refuel(c: Car, amount: float):
    c.tank.fill(amount)


def describe(c: Car) -> str:
    return c.report() + " log=" + str(len(c.tank.log))


car = Car("mini", 90)
print(car.report())
refuel(car, 30.5)
car.drive(100)
print(car.report())
car.park()
car.drive(20)
print(describe(car))
car.engine.power += 10
print(car.engine.power, car.tank.log[0])
try:
    car.engine.start()
except Exception as e:
    print("error:", e)
refuel(car, 100.0)
print(car.tank.level, len(car.tank.log))
