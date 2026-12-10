#!/usr/bin/env python3
"""FastAPI / RFastAPI の経路処理 (GET 等の @app.<method> 関数) を Mojo へ変換する。

Converts the routing of a small FastAPI (or RFastAPI: `from rfastapi import FastAPI`) app into one Mojo file:
  - each `@app.get/post/put/delete/patch("/path/{param}")` handler becomes a Mojo function returning the JSON body
  - `handle(method, target) -> String` does what FastAPI's router does for these routes and returns "STATUS BODY":
    literal/`{param}` segments, typed path params (int/str; a bad int gives 422), query params
    (int/str, with a default or required -> 422 when missing), 404 `{"detail":"Not Found"}`,
    405 `{"detail":"Method Not Allowed"}` when only the method differs,
    `raise HTTPException(status_code=N, detail="...")` -> `N {"detail":"..."}`
  - returned values: dict literals of int/str/bool/list[int]/list[str], or a plain int/str -> compact JSON
    (the same bytes FastAPI's JSONResponse writes)
  - the module-level `REQUESTS = [("GET", "/items/3?q=x"), ...]` list becomes `main()`, printing one line per request.
    For 422 only the status is printed (FastAPI's validation body is not reproduced).
Request bodies, dependencies, response models, async I/O, headers and cookies are NOT supported (raises Unsupported -> TODO).
Handler bodies use the same subset as py2mojo.py.

使い方 / usage:
    python fastapi2mojo.py <app.py> [out.mojo]
"""
import ast
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from py2mojo import Conv, Unsupported, ann_type, q, SCALAR  # noqa: E402

METHODS = {"get", "post", "put", "delete", "patch"}

HELPERS = r'''
def _slice(t: String, a0: Int, b0: Int) -> String:
    var n = t.byte_length()
    var a = max(a0, 0)
    var b = min(b0, n)
    if a >= b:
        return String("")
    return String(t[byte=a:b])


def _find(t: String, sub: String, start: Int) -> Int:
    var n = t.byte_length()
    var m = sub.byte_length()
    var i = start
    while i + m <= n:
        if _slice(t, i, i + m) == sub:
            return i
        i += 1
    return -1


def _split_path(p: String) -> List[String]:
    var out = List[String]()
    var cur = String("")
    var n = p.byte_length()
    for i in range(n):
        var c = _slice(p, i, i + 1)
        if c == "/":
            if cur.byte_length() > 0:
                out.append(cur)
            cur = String("")
        else:
            cur += c
    if cur.byte_length() > 0:
        out.append(cur)
    return out^


def _is_int(s: String) -> Bool:
    var n = s.byte_length()
    if n == 0:
        return False
    var i = 0
    if _slice(s, 0, 1) == "-" or _slice(s, 0, 1) == "+":
        i = 1
        if n == 1:
            return False
    while i < n:
        var c = _slice(s, i, i + 1)
        if c < "0" or c > "9":
            return False
        i += 1
    return True


def _qhas(qs: String, name: String) -> Bool:
    for part in _split_amp(qs):
        var e = _find(part, "=", 0)
        if e >= 0 and _slice(part, 0, e) == name:
            return True
        if e < 0 and part == name:
            return True
    return False


def _qget(qs: String, name: String) -> String:
    for part in _split_amp(qs):
        var e = _find(part, "=", 0)
        if e >= 0 and _slice(part, 0, e) == name:
            return _slice(part, e + 1, part.byte_length())
        if e < 0 and part == name:
            return String("")
    return String("")


def _split_amp(qs: String) -> List[String]:
    var out = List[String]()
    var cur = String("")
    for i in range(qs.byte_length()):
        var c = _slice(qs, i, i + 1)
        if c == "&":
            if cur.byte_length() > 0:
                out.append(cur)
            cur = String("")
        else:
            cur += c
    if cur.byte_length() > 0:
        out.append(cur)
    return out^


def _js(s: String) -> String:
    var out = String("\"")
    for i in range(s.byte_length()):
        var c = _slice(s, i, i + 1)
        if c == "\"":
            out += "\\\""
        elif c == "\\":
            out += "\\\\"
        elif c == "\n":
            out += "\\n"
        else:
            out += c
    return out + "\""


def _jb(b: Bool) -> String:
    return String("true") if b else String("false")


def _jli(xs: List[Int]) -> String:
    var out = String("[")
    for i in range(len(xs)):
        if i > 0:
            out += ","
        out += String(xs[i])
    return out + "]"


def _jls(xs: List[String]) -> String:
    var out = String("[")
    for i in range(len(xs)):
        if i > 0:
            out += ","
        out += _js(xs[i])
    return out + "]"
'''


def json_of(text, t):
    if t == "int":
        return "String(%s)" % text
    if t == "str":
        return "_js(%s)" % text
    if t == "bool":
        return "_jb(%s)" % text
    if t == "list[int]":
        return "_jli(%s)" % text
    if t == "list[str]":
        return "_jls(%s)" % text
    raise Unsupported("JSON of %s" % t)


class RouteConv(Conv):
    """Handler bodies: `return <dict/str/int>` becomes the JSON text with a status prefix."""

    in_handler = False

    def stmt(self, s, env, ind):
        if not self.in_handler:
            return super().stmt(s, env, ind)
        if isinstance(s, ast.Return) and s.value is not None:
            v = s.value
            if isinstance(v, ast.Dict):
                parts = []
                for k, val in zip(v.keys, v.values):
                    if not (isinstance(k, ast.Constant) and isinstance(k.value, str)):
                        raise Unsupported("non-string JSON key")
                    txt, t = self.expr(val, env)
                    parts.append('String(%s) + %s' % (q(('"%s":' % k.value)), json_of(txt, t)))
                body = ' + String(",") + '.join(parts) if parts else 'String("")'
                self.emit(ind, 'return String("200 {") + %s + String("}")' % body)
                return
            txt, t = self.expr(v, env)
            self.emit(ind, 'return String("200 ") + %s' % json_of(txt, t))
            return
        if isinstance(s, ast.Raise) and isinstance(s.exc, ast.Call) and isinstance(s.exc.func, ast.Name) \
                and s.exc.func.id == "HTTPException":
            kw = {k.arg: k.value for k in s.exc.keywords}
            args = list(s.exc.args)
            code = kw.get("status_code", args[0] if args else None)
            detail = kw.get("detail", args[1] if len(args) > 1 else None)
            if not (isinstance(code, ast.Constant) and isinstance(code.value, int)):
                raise Unsupported("HTTPException status must be a literal int")
            if detail is None:
                raise Unsupported("HTTPException without detail")
            txt, t = self.expr(detail, env)
            self.emit(ind, 'return String("%d {\\"detail\\":") + %s + String("}")' % (code.value, json_of(txt, t)))
            return
        if isinstance(s, ast.Return):
            raise Unsupported("handler returning None")
        return super().stmt(s, env, ind)


def route_of(fn):
    for d in fn.decorator_list:
        if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr in METHODS \
                and isinstance(d.func.value, ast.Name) and d.args and isinstance(d.args[0], ast.Constant):
            if d.keywords:
                raise Unsupported("decorator options on %s" % fn.name)
            return d.func.attr.upper(), d.args[0].value
    return None


def convert(src):
    tree = ast.parse(src)
    funcs, routes, plain, requests = {}, [], [], None
    for s in tree.body:
        if isinstance(s, (ast.Import, ast.ImportFrom)):
            mod = s.module if isinstance(s, ast.ImportFrom) else None
            names = {a.name for a in s.names}
            if mod in ("fastapi", "rfastapi") and names <= {"FastAPI", "HTTPException"}:
                continue
            raise Unsupported("import %s" % ast.unparse(s))
        if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name):
            name = s.targets[0].id
            if isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name) and s.value.func.id == "FastAPI":
                continue
            if name == "REQUESTS":
                requests = ast.literal_eval(s.value)
                continue
        if isinstance(s, ast.If) and ast.unparse(s.test) == "__name__ == '__main__'":
            continue
        if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant):
            continue
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef)):
            r = route_of(s)
            if r is None:
                if s.decorator_list or isinstance(s, ast.AsyncFunctionDef):
                    raise Unsupported("decorator on %s" % s.name)
                plain.append(s)
            else:
                routes.append((r, s))
            continue
        raise Unsupported("top-level %s" % ast.unparse(s).splitlines()[0])
    if requests is None:
        raise Unsupported("REQUESTS list missing")

    # signatures: plain helpers as in py2mojo; handlers return the "STATUS BODY" string
    for s in plain:
        if s.args.defaults or s.args.vararg or s.args.kwarg:
            raise Unsupported("function shape of %s" % s.name)
        funcs[s.name] = ([ann_type(a.annotation) for a in s.args.args], ann_type(s.returns) if s.returns else None)
    conv = RouteConv(funcs)
    conv.emit(0, "# Generated by RMojo tools/py2mojo/fastapi2mojo.py")
    conv.lines.extend(HELPERS.strip("\n").split("\n"))
    conv.emit(0, "")
    conv.emit(0, "")
    from py2mojo import emit_function
    for s in plain:
        emit_function(conv, s)

    infos = []
    conv.in_handler = True
    for (method, path), fn in routes:
        segs = [p for p in path.split("/") if p]
        pnames = [m[1:-1] for m in segs if m.startswith("{") and m.endswith("}")]
        args = fn.args
        if args.vararg or args.kwarg or args.kwonlyargs:
            raise Unsupported("handler shape of %s" % fn.name)
        defaults = [None] * (len(args.args) - len(args.defaults)) + list(args.defaults)
        params = []
        for a, d in zip(args.args, defaults):
            t = ann_type(a.annotation) if a.annotation is not None else None
            if t not in ("int", "str"):
                raise Unsupported("parameter %s of %s (int/str only)" % (a.arg, fn.name))
            if d is not None and not (isinstance(d, ast.Constant) and type(d.value).__name__ == t):
                raise Unsupported("default of %s" % a.arg)
            params.append((a.arg, t, "path" if a.arg in pnames else "query", d))
        for pn in pnames:
            if pn not in [p[0] for p in params]:
                raise Unsupported("path param %s has no argument" % pn)
        hname = "h_" + fn.name
        conv.emit(0, "def %s(%s) raises -> String:" % (hname, ", ".join("%s: %s" % (p[0], SCALAR[p[1]]) for p in params)))
        conv.ret = "str"
        conv.params = {p[0] for p in params}
        conv.body(fn.body, {p[0]: p[1] for p in params}, 1)
        conv.emit(0, "")
        conv.emit(0, "")
        infos.append((method, segs, params, hname))

    # router
    conv.emit(0, "def handle(method: String, target: String) raises -> String:")
    conv.emit(1, "var qi = _find(target, \"?\", 0)")
    conv.emit(1, "var path = target if qi < 0 else _slice(target, 0, qi)")
    conv.emit(1, "var qs = String(\"\") if qi < 0 else _slice(target, qi + 1, target.byte_length())")
    conv.emit(1, "var segs = _split_path(path)")
    conv.emit(1, "var path_matched = False")
    for method, segs, params, hname in infos:
        conds = ["len(segs) == %d" % len(segs)]
        for i, sg in enumerate(segs):
            if not sg.startswith("{"):
                conds.append("segs[%d] == %s" % (i, q(sg)))
        conv.emit(1, "if %s:" % " and ".join(conds))
        conv.emit(2, "path_matched = True")
        conv.emit(2, "if method == %s:" % q(method))
        call = []
        for name, t, kind, d in params:
            if kind == "path":
                src = "segs[%d]" % segs.index("{%s}" % name)
            else:
                if d is None:
                    conv.emit(3, "if not _qhas(qs, %s):" % q(name))
                    conv.emit(4, "return String(\"422\")")
                    src = "_qget(qs, %s)" % q(name)
                else:
                    dv = str(d.value) if t == "int" else d.value
                    src = "(_qget(qs, %s) if _qhas(qs, %s) else String(%s))" % (q(name), q(name), q(dv))
            conv.emit(3, "var a_%s = %s" % (name, src))
            if t == "int":
                conv.emit(3, "if not _is_int(a_%s):" % name)
                conv.emit(4, "return String(\"422\")")
                call.append("atol(a_%s)" % name)
            else:
                call.append("a_%s" % name)
        conv.emit(3, "return %s(%s)" % (hname, ", ".join(call)))
    conv.emit(1, "if path_matched:")
    conv.emit(2, 'return String("405 {\\"detail\\":\\"Method Not Allowed\\"}")')
    conv.emit(1, 'return String("404 {\\"detail\\":\\"Not Found\\"}")')
    conv.emit(0, "")
    conv.emit(0, "")
    conv.emit(0, "def main() raises:")
    for m, t in requests:
        conv.emit(1, "print(%s, %s, handle(%s, %s))" % (q(m), q(t), q(m), q(t)))
    out = "\n".join(conv.lines).rstrip() + "\n"
    if "__DICT_LITERAL__" in out:
        raise Unsupported("dict literal outside a plain assignment")
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    try:
        out = convert(Path(argv[1]).read_text(encoding="utf-8"))
    except Unsupported as e:
        print("TODO %s: %s" % (argv[1], e), file=sys.stderr)
        return 1
    if len(argv) > 2:
        Path(argv[2]).write_text(out, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
