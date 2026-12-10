def evens_squared(n: int) -> list[int]:
    out = [i * i for i in range(n) if i % 2 == 0]
    return out


words = ["apple", "kiwi", "banana", "fig", "cherry"]
lengths = [len(w) for w in words]
print(lengths)
long_upper = [w.upper() for w in words if len(w) > 4]
print(long_upper)
print(evens_squared(10))
pairs = [a * 10 + b for a in range(1, 4) for b in range(3) if a != b]
print(pairs)
by_len = {w: len(w) for w in words}
for k, v in by_len.items():
    print(k, v)
inv = {by_len[w]: w for w in by_len if by_len[w] < 6}
for k in inv:
    print(k, inv[k])
halves = [x / 2 for x in lengths]
total = 0.0
for h in halves:
    total += h
print("total", total, f"n={len(halves)}")
