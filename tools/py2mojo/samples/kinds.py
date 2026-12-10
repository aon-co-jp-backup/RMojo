class Animal:
    def __init__(self, name: str):
        self.name = name

    def sound(self) -> str:
        return "..."


class Dog(Animal):
    def sound(self) -> str:
        return "woof"


class Puppy(Dog):
    def sound(self) -> str:
        return "yip"


class Rock:
    def __init__(self, kg: int):
        self.kg = kg


def describe(d: Dog) -> str:
    kind = "puppy-ish" if isinstance(d, Puppy) else "dog"
    return d.name + " " + kind + " " + d.sound()


a = Animal("generic")
d = Dog("rex")
p = Puppy("bit")
r = Rock(3)
print(isinstance(a, Animal), isinstance(a, Dog), isinstance(d, Animal), isinstance(p, Animal))
print(isinstance(p, Dog), isinstance(p, (Rock, Puppy)), isinstance(r, Animal), isinstance(r, Rock))
n = 5
flag = True
xs: list[int] = [1]
print(isinstance(n, int), isinstance(flag, int), isinstance(n, bool), isinstance(n, float), isinstance(xs, list))
print(describe(d), "|", describe(Dog("max")))
zoo: list[Puppy] = []
zoo.append(Puppy("tiny"))
for z in zoo:
    if isinstance(z, Animal):
        print(z.name, z.sound())
