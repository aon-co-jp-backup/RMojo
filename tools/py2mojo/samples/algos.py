def is_prime(n: int) -> bool:
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True


def bubble(xs: list[int]) -> list[int]:
    out = list(xs)
    n = len(out)
    for i in range(n):
        for j in range(n - 1 - i):
            if out[j] > out[j + 1]:
                t = out[j]
                out[j] = out[j + 1]
                out[j + 1] = t
    return out


def join(words: list[str], sep: str) -> str:
    s = ""
    first = True
    for w in words:
        if not first:
            s += sep
        s += w
        first = False
    return s


def collatz(n: int) -> int:
    steps = 0
    x = n
    while True:
        if x == 1:
            break
        x = x // 2 if x % 2 == 0 else 3 * x + 1
        steps += 1
    return steps


def main():
    primes: list[int] = []
    for n in range(30):
        if is_prime(n):
            primes.append(n)
    s: list[str] = []
    for p in primes:
        s.append(str(p))
    print("primes:", join(s, ","))
    data = [5, 2, 9, 1, 7, 3]
    srt = bubble(data)
    out: list[str] = []
    for v in srt:
        out.append(str(v))
    print("sorted:", join(out, " "), "orig first:", data[0])
    best = 0
    arg = 0
    for n in range(1, 30):
        c = collatz(n)
        if c > best:
            best = c
            arg = n
    print(f"collatz max under 30: n={arg} steps={best}")
    grades = {"amy": 91, "bob": 78, "cat": 85}
    hi = ""
    hv = -1
    for name, g in grades.items():
        if g > hv and g >= 80 or name == "zzz":
            hv = g
            hi = name
    print("top", hi, hv, "pass" if hv >= 90 else "fail")


if __name__ == "__main__":
    main()
