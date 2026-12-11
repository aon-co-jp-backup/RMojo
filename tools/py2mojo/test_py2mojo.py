"""Tests for py2mojo / fastapi2mojo that need no Mojo: the committed samples/*.mojo must equal a fresh conversion
(the real-Mojo comparison is verify.sh), and unsupported Python must be refused, never mis-converted.
usage: python tools/py2mojo/test_py2mojo.py"""
import sys
import unittest
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import fastapi2mojo  # noqa: E402
import py2mojo  # noqa: E402
from py2mojo import Unsupported  # noqa: E402


@unittest.skipUnless(py2mojo.zero_msg("1 % 0") == "integer modulo by zero",
                     "samples/*.mojo hold the ZeroDivisionError texts of Python 3.12 (the WSL reference); "
                     "Python 3.14 words them differently. verify_rmojo.py re-converts with this Python instead.")
class Golden(unittest.TestCase):
    def test_samples_match_committed_mojo(self):
        for src in sorted((here / "samples").glob("*.py")):
            conv = fastapi2mojo if src.name.startswith("api_") else py2mojo
            out = conv.convert(src.read_text(encoding="utf-8"))
            golden = src.with_suffix(".mojo").read_text(encoding="utf-8")
            self.assertEqual(out, golden, src.name)


class Refuses(unittest.TestCase):
    def bad(self, code):
        with self.assertRaises(Unsupported):
            py2mojo.convert(code)

    def test_aliasing_is_refused(self):
        self.bad("def f(xs: list[int]) -> int:\n    ys = xs\n    ys.append(1)\n    return len(ys)\nprint(f([1]))\n")

    def test_float_print_of_list_class(self):
        # floats are supported, but an int where a float is annotated is refused (Python keeps the int)
        self.bad("x: float = 1\nprint(x)\n")
        self.bad("def f() -> float:\n    return 0\nprint(f())\n")
        self.bad("def g(a: float) -> float:\n    return a\nprint(g(2))\n")
        self.bad("print([[1], [2]])\n")
        self.bad("class A:\n    pass\n")

    def test_exception_rules(self):
        # typed handlers would catch everything in Mojo (one Error type) -> refused
        self.bad("try:\n    print(1)\nexcept ValueError:\n    print(2)\n")
        # an exception object is not a str in Python
        self.bad("try:\n    print(1)\nexcept Exception as e:\n    print('x' + e)\n")
        self.bad("try:\n    print(1)\nexcept Exception:\n    print(2)\nfinally:\n    print(3)\n")

    def test_class_reference_semantics_are_refused(self):
        cls = "class P:\n    def __init__(self, x: int):\n        self.x = x\n"
        self.bad(cls + "p = P(1)\nq = p\nq.x = 2\nprint(p.x)\n")          # aliasing: Python shares, a struct copies
        self.bad(cls + "p = P(1)\nprint(p == P(1))\n")                  # identity vs value
        # instances as parameters / return values: allowed only where Python and Mojo agree
        out = py2mojo.convert(cls + "def g(p: P):\n    p.x += 1\ndef h(p: P):\n    g(p)\ndef r(p: P) -> int:\n    return p.x\n"
                              "def mk() -> P:\n    return P(3)\np = mk()\nh(p)\nprint(r(p), r(P(5)))\n")
        self.assertIn("def g(mut p: P) raises:", out)
        self.assertIn("def h(mut p: P) raises:", out)     # changes it through g
        self.assertIn("def r(p: P) raises -> Int:", out)  # read-only borrow
        self.bad(cls + "def f(p: P) -> P:\n    return p\n")                 # returning the caller's object
        self.bad(cls + "def f(p: P):\n    p = P(2)\n")                      # rebinding a parameter
        self.bad(cls + "def f(a: P, b: P):\n    a.x = b.x\np = P(1)\nf(p, p)\n")  # one object twice
        self.bad(cls + "def f(p: P):\n    p.x = 2\nf(P(1))\n")               # a temporary into a mut parameter
        # objects into methods: read-only borrows only
        self.assertIn("def __init__(out self, p: P)", py2mojo.convert(cls + "class Q:\n    def __init__(self, p: P):\n        self.y = p.x\n"))
        for body in ("        self.p = p\n", "        p.x = 2\n        self.y = 1\n", "        q = p\n        self.y = 1\n"):
            self.bad(cls + "class Q:\n    def __init__(self, p: P):\n" + body)
        # object fields: only a fresh instance made in __init__, never the class itself or a shared object
        out = py2mojo.convert(cls + "class Q:\n    def __init__(self):\n        self.p = P(1)\n    def bump(self):\n"
                              "        self.p.x += 1\nq = Q()\nq.bump()\nprint(q.p.x)\n")
        self.assertIn("var p: P", out)
        self.assertIn("def bump(mut self) raises:", out)
        self.bad("class R:\n    def __init__(self):\n        self.r = R()\n")
        # lists of objects: only new instances go in, no element leaves, no list of objects crosses a function
        out = py2mojo.convert(cls + "ps: list[P] = []\nps.append(P(1))\nps[0].x += 1\nprint(ps[0].x)\n")
        self.assertIn("struct P(Copyable, Movable):", out)
        out = py2mojo.convert(cls + "ps: list[P] = []\nps.append(P(1))\nfor p in ps:\n    print(p.x)\nfor q in ps:\n    q.x += 1\n")
        self.assertIn("for p in ps:", out)       # read-only: Mojo's default reference
        self.assertIn("for ref q in ps:", out)   # changed: the element itself, as in Python
        self.bad(cls + "ps: list[P] = []\np = P(1)\nps.append(p)\n")
        self.bad(cls + "ps: list[P] = []\nps.append(P(1))\nq = ps[0]\n")
        self.bad(cls + "def f(ps: list[P]) -> int:\n    return len(ps)\n")
        self.bad(cls + "class Q:\n    def __init__(self):\n        self.p = P(1)\nq = Q()\nr = q.p\n")
        self.bad(cls + "p = P(1)\nprint(p)\n")                          # printing an object
        self.bad("class Q(P):\n    pass\n")                             # inheritance
        self.bad(cls.replace("        self.x = x\n", "        self.x = x\n    def __hash__(self) -> int:\n        return 1\n") + "print(1)\n")
        # arithmetic dunders must return a fresh instance (returning self would alias)
        self.bad(cls.replace("        self.x = x\n", "        self.x = x\n    def __add__(self, o: \"P\") -> \"P\":\n        return self\n") + "print(1)\n")
        add = cls.replace("        self.x = x\n", "        self.x = x\n    def __add__(self, o: \"P\") -> \"P\":\n        return P(self.x + o.x)\n")
        self.assertIn("a.__add__(b)", py2mojo.convert(add + "a = P(1)\nb = P(2)\nc = a + b\nprint(c.x)\n"))
        self.bad(add + "a = P(1)\nc = a - a\n")
        # a number operand needs the matching method and annotation: m * 3 -> __mul__(int), 3 * m -> __rmul__(int)
        mul = cls.replace("        self.x = x\n", "        self.x = x\n    def __mul__(self, k: int) -> \"P\":\n        return P(self.x * k)\n")
        self.assertIn("a.__mul__(3)", py2mojo.convert(mul + "a = P(1)\nprint((a * 3).x)\n"))
        self.bad(mul + "a = P(1)\nprint((3 * a).x)\n")     # no __rmul__
        self.bad(mul + "a = P(1)\nprint((a * 2.5).x)\n")   # float where int is annotated
        # truthiness: __bool__, else __len__() != 0, else always true (as in Python)
        self.assertIn("(not _known(a, True))", py2mojo.convert(cls + "a = P(1)\nprint(not a)\n"))
        self.bad(cls.replace("        self.x = x\n", "        self.x = x\n    def __bool__(self) -> int:\n        return 1\n") + "print(1)\n")
        self.bad(cls + "a = P(1)\nb = -a\n")                # no __neg__
        neg = cls.replace("        self.x = x\n", "        self.x = x\n    def __neg__(self) -> \"P\":\n        return P(-self.x)\n")
        self.assertIn("a.__neg__()", py2mojo.convert(neg + "a = P(1)\nprint((-a).x)\n"))
        # == needs the class's own __eq__; < and identity-like uses stay refused
        eq = cls.replace("        self.x = x\n", "        self.x = x\n    def __eq__(self, o: \"P\") -> bool:\n        return self.x == o.x\n")
        self.assertIn("not a.__eq__(b)", py2mojo.convert(eq + "a = P(1)\nb = P(1)\nprint(a != b)\n"))
        self.bad(eq + "a = P(1)\nb = P(1)\nprint(a < b)\n")
        self.bad(cls + "a = P(1)\nprint(len(a))\n")
        # inheritance is flattened; anything that would need dynamic dispatch is refused
        base = "class A:\n    def __init__(self, x: int):\n        self.x = x\n    def f(self) -> int:\n        return 1\n" \
               "class B(A):\n    def f(self) -> int:\n        return 2\n"
        self.assertIn("struct B", py2mojo.convert(base + "b = B(1)\nprint(b.f(), b.x)\n"))
        for tail in ("def g(a: A) -> int:\n    return a.f()\nprint(g(B(1)))\n", "xs: list[A] = []\nxs.append(B(1))\n",
                     "a: A = B(1)\nprint(a.f())\n",
                     "class C(A):\n    def f(self) -> int:\n        return super().f()\n"):
            self.bad(base + tail)
        # isinstance is decided statically from the exact type (bool counts as int, as in Python)
        out = py2mojo.convert(base + "b = B(1)\nn = True\nprint(isinstance(b, A), isinstance(n, int))\n")
        self.assertIn("_known(b, True)", out)
        self.assertIn("_known(n, True)", out)
        self.bad(base + "print(isinstance(B(1), A))\n")
        self.bad("class L:\n    def __init__(self):\n        self.xs: list[int] = []\nl = L()\nys = l.xs\n")

    def test_unannotated_param(self):
        self.bad("def f(x):\n    return x\n")

    def test_route_with_body_model_is_refused(self):
        with self.assertRaises(Unsupported):
            fastapi2mojo.convert("from fastapi import FastAPI\napp = FastAPI()\n@app.post('/x')\ndef x(item: dict):\n    return 1\nREQUESTS = []\n")

    def test_body_model_limits(self):
        head = "from fastapi import FastAPI\nfrom pydantic import BaseModel\napp = FastAPI()\n"
        # list defaults, aliasing a list field, an int default on a float field,
        # and two body models are not supported
        for src in (                    "class M(BaseModel):\n    x: list[int] = []\n@app.post('/m')\ndef m(b: M):\n    return {'x': 1}\n",
                    "class M(BaseModel):\n    x: list[int]\n@app.post('/m')\ndef m(b: M):\n    ys = b.x\n    return {'x': 1}\n",
                    "class M(BaseModel):\n    x: float = 1\n@app.post('/m')\ndef m(b: M):\n    return {'x': 1}\n",
                    # a nested model used as a whole, and a nested model with a default
                    "class G(BaseModel):\n    x: int\nclass M(BaseModel):\n    g: G\n@app.post('/m')\ndef m(b: M):\n    return {'g': b.g}\n",
                    "class G(BaseModel):\n    x: int = 1\nclass M(BaseModel):\n    g: G = G()\n@app.post('/m')\ndef m(b: M):\n    return {'x': 1}\n",
                    "class M(BaseModel):\n    x: int\n@app.post('/m')\ndef m(a: M, b: M):\n    return {'x': 1}\n",
                    "class M(BaseModel):\n    x: int\n@app.post('/m')\ndef m(b: M):\n    return {'y': b.y}\n"):
            with self.assertRaises(Unsupported):
                fastapi2mojo.convert(head + src + "REQUESTS = []\n")
        out = fastapi2mojo.convert(head + "class M(BaseModel):\n    x: int = 3\n@app.post('/m')\ndef m(b: M):\n    return {'x': b.x}\nREQUESTS = [('POST', '/m', '{}')]\n")
        self.assertIn("def h_m(b__x: Int) raises -> String:", out)

    def test_depends_limits(self):
        head = "from fastapi import Depends, FastAPI\napp = FastAPI()\n"
        ok = head + "def d(n: int = 1) -> int:\n    return n\n@app.get('/a')\ndef a(x: int = Depends(d)):\n    return {'x': x}\nREQUESTS = []\n"
        self.assertIn("dv_d = d(", fastapi2mojo.convert(ok))
        for bad in (ok.replace("-> int", "-> str"),                       # return type differs from the parameter
                    ok.replace("def d(n: int = 1) -> int:\n    return n", "def d(xs: list[int]) -> int:\n    return 1"),
                    ok.replace("x: int = Depends(d)", "n: int, x: int = Depends(d)"),   # same name in both
                    ok.replace("Depends(d)", "Depends(nope)")):
            with self.assertRaises(Unsupported):
                fastapi2mojo.convert(bad)

    def test_exception_handler_limits(self):
        head = ("from fastapi import FastAPI, Request\nfrom fastapi.responses import JSONResponse\napp = FastAPI()\n"
                "class E(Exception):\n    pass\n")
        h = "@app.exception_handler(E)\ndef h(request: Request, exc: E):\n    return JSONResponse(status_code=418, content={'m': str(exc)})\n"
        route = "@app.get('/a')\ndef a():\n    raise E('x')\nREQUESTS = []\n"
        self.assertIn("_route_err", fastapi2mojo.convert(head + h + route))
        for bad in (head + h.replace("str(exc)", "exc.args") + route,              # only str(exc) / {exc}
                    head + h.replace("JSONResponse(status_code=418, content=", "dict(x=") + route,
                    head.replace("    pass", "    code = 3") + h + route,          # exception classes stay empty
                    head + h + route.replace("raise E('x')", "try:\n        raise E('x')\n    except Exception:\n        return 1"),
                    head + h + h.replace("def h", "def h2") + route):           # two handlers for one class
            with self.assertRaises(Unsupported):
                fastapi2mojo.convert(bad)

    def test_http_exception_handler_limits(self):
        head = ("from fastapi import FastAPI, HTTPException, Request\nfrom fastapi.responses import JSONResponse\napp = FastAPI()\n"
                "@app.exception_handler(HTTPException)\ndef h(request: Request, exc: HTTPException):\n")
        route = "@app.get('/a')\ndef a():\n    raise HTTPException(status_code=400, detail='x')\nREQUESTS = []\n"
        ok = head + "    return JSONResponse(status_code=exc.status_code, content={'e': exc.detail})\n" + route
        self.assertIn("return x_h(400, ", fastapi2mojo.convert(ok))
        for body in ("    return JSONResponse(status_code=400, content={'e': exc.detail + '!'})\n",   # detail is JSON text
                     "    if exc.detail == 'x':\n        return JSONResponse(status_code=1, content={})\n    return JSONResponse(status_code=2, content={})\n",
                     "    return JSONResponse(status_code=400, content={'e': str(exc)})\n",
                     "    return JSONResponse(status_code=400, content={'u': request.url})\n"):
            with self.assertRaises(Unsupported):
                fastapi2mojo.convert(head + body + route)

    def test_yield_dependency_limits(self):
        head = "from collections.abc import Iterator\nfrom fastapi import Depends, FastAPI\napp = FastAPI()\n"
        route = "@app.get('/a')\ndef a(x: int = Depends(d)):\n    return x\nREQUESTS = []\n"
        ok = head + "def d(n: int = 1) -> Iterator[int]:\n    yield n\n" + route
        self.assertIn("return n", fastapi2mojo.convert(ok))
        self.assertIn("d__finally(", fastapi2mojo.convert(head + "def d(n: int = 1) -> Iterator[int]:\n    try:\n        yield n\n    finally:\n        print(n)\n" + route))
        for dep in ("def d(n: int = 1) -> Iterator[int]:\n    k = [n]\n    yield n\n    print(len(k))\n",     # cleanup uses another local
                    "def d(n: int = 1) -> Iterator[int]:\n    try:\n        yield n\n    except Exception:\n        print(1)\n",
                    "def d(n: int = 1) -> Iterator[int]:\n    yield n\n    raise ValueError('x')\n",
                    "def d(n: int = 1) -> int:\n    yield n\n",                                     # not an iterator type
                    "def d(n: int = 1) -> Iterator[int]:\n    yield n\n    yield n\n"):
            with self.assertRaises(Unsupported):
                fastapi2mojo.convert(head + dep + route)

    def test_route_shape(self):
        out = fastapi2mojo.convert("from rfastapi import FastAPI\napp = FastAPI()\n@app.get('/a/{k}')\ndef a(k: int):\n    return {'k': k}\nREQUESTS = [('GET', '/a/1')]\n")
        self.assertIn('def h_a(k: Int) raises -> String:', out)
        self.assertIn('return String("405 {\\"detail\\":\\"Method Not Allowed\\"}")', out)


if __name__ == "__main__":
    unittest.main()
