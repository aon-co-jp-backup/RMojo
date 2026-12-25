@fieldwise_init
struct P(Copyable, Movable):
    var x: Int
    var y: Int

def add(a: P, b: P) -> P:
    return P(a.x + b.x, a.y + b.y)

def main():
    var x: Float64 = 3.75
    print("{}".format(x))
    var v = List[Int](length=8, fill=0)
    for i in range(8):
        v[i] = i * i
    print("v7={}".format(v[7]))
    var r = add(P(1, 2), P(10, 20))
    print("{} {}".format(r.x, r.y))
    print("{}".format(Float64(3.0)))
