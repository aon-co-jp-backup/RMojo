#!/usr/bin/env python3
"""単純な Python を Mojo (.mojo) へ変換する小さな変換器 (tools/cobol2mojo と同じ流儀)。

Converts a small, honest subset of Python into Mojo:
  - functions with annotated parameters/return (int, str, bool, list[int], list[str], dict[str, int], dict[str, str])
  - if / elif / else, for (range(...), list, dict keys, dict.items()), while, break, continue
  - list literals / append / len / index / index assignment, dict literals / get-set / `in`
  - print(...) of scalars, f-strings (plain `{expr}` only), str(), int(), + - * // % and comparisons
  - top-level statements become `def main()`
  - list / dict comprehensions as the whole right-hand side of an assignment
  - float (Float64; print matches Python), raise X("msg"), try with one bare / `except Exception` handler, printing list[int]/list[str]
  - plain classes -> structs. Python objects are references and Mojo structs are values, so: an instance may be
    passed to a function (a `mut` parameter when the callee changes it, otherwise a read-only borrow) and returned when
    it is new or local; aliasing, comparing, printing and storing an instance in a list/dict are refused
Anything else (inheritance, special methods, imports, typed except, finally, lambda, ...)
raises `Unsupported` and the file is reported as TODO instead of being mis-converted.

使い方 / usage:
    python py2mojo.py <in.py> [out.mojo]
"""
import ast
import sys
from pathlib import Path


class Unsupported(Exception):
    pass


# exceptions a converted program may raise; the message (str(e)) is kept, the class is not
RAISABLE = {"Exception", "ValueError", "RuntimeError", "KeyError"}

HELPERS = {
    "_nz": '''def _nz(b: Int, msg: String) raises -> Int:
    if b == 0:
        raise Error(msg)
    return b''',
    "_nzf": '''def _nzf(b: Float64, msg: String) raises -> Float64:
    if b == 0.0:
        raise Error(msg)
    return b''',
    # Python str length / index count code points; Mojo strings are UTF-8 bytes
    "_ulen": '''def _ulen(s: String) -> Int:
    var b = s.as_bytes()
    var n = 0
    for i in range(len(b)):
        if (Int(b[i]) & 192) != 128:
            n += 1
    return n''',
    "_ustart": '''def _ustart(s: String, i: Int) -> Int:
    var b = s.as_bytes()
    var k = 0
    for j in range(len(b)):
        if (Int(b[j]) & 192) != 128:
            if k == i:
                return j
            k += 1
    return len(b)''',
    "_uat": '''def _uat(s: String, i: Int) raises -> String:
    var n = _ulen(s)
    var k = i
    if k < 0:
        k += n
    if k < 0 or k >= n:
        raise Error("string index out of range")
    return String(s[byte=_ustart(s, k):_ustart(s, k + 1)])''',
    "_repr_li": '''def _repr_li(xs: List[Int]) -> String:
    var out = String("[")
    for i in range(len(xs)):
        if i > 0:
            out += ", "
        out += String(xs[i])
    return out + "]"''',
    # Python repr of a str: single quotes unless the text has ' and no "
    "_repr_ls": '''def _repr_ls(xs: List[String]) -> String:
    var out = String("[")
    for i in range(len(xs)):
        if i > 0:
            out += ", "
        var q = String("'")
        if "'" in xs[i] and not ("\\"" in xs[i]):
            q = String("\\"")
        out += q + xs[i] + q
    return out + "]"''',
    # Python's repr(str) for the common characters (str(KeyError(m)) is repr(m))
    # isinstance is decided when converting; reading x keeps the name used and the result opaque to dead-code warnings
    "_known": '''def _known[T: AnyType](x: T, b: Bool) -> Bool:
    return b''',
    "_repr_s": '''def _repr_s(s: String) -> String:
    var q = String("'")
    if "'" in s and not ("\\"" in s):
        q = String("\\"")
    var out = q
    var b = s.as_bytes()
    var start = 0
    for i in range(len(b)):
        var c = Int(b[i])
        if c == 92 or c == 10 or c == 9 or c == 13 or (c == 39 and q == "'"):
            out += String(s[byte=start:i])
            if c == 92:
                out += "\\\\\\\\"
            elif c == 10:
                out += "\\\\n"
            elif c == 9:
                out += "\\\\t"
            elif c == 13:
                out += "\\\\r"
            else:
                out += "\\\\'"
            start = i + 1
    out += String(s[byte=start:len(b)])
    return out + q''',
}


CMP_OPS = {ast.Eq: ("__eq__", "__eq__"), ast.NotEq: ("__ne__", "__ne__"), ast.Lt: ("__lt__", "__gt__"),
           ast.Gt: ("__gt__", "__lt__"), ast.LtE: ("__le__", "__ge__"), ast.GtE: ("__ge__", "__le__")}
CMP_DUNDERS = {"__eq__", "__ne__", "__lt__", "__gt__", "__le__", "__ge__"}
ARITH_OPS = {ast.Add: "__add__", ast.Sub: "__sub__", ast.Mult: "__mul__", ast.Div: "__truediv__",
             ast.FloorDiv: "__floordiv__", ast.Mod: "__mod__"}
RARITH_OPS = {ast.Add: "__radd__", ast.Sub: "__rsub__", ast.Mult: "__rmul__", ast.Div: "__rtruediv__",
              ast.FloorDiv: "__rfloordiv__", ast.Mod: "__rmod__"}
ARITH_DUNDERS = set(ARITH_OPS.values()) | set(RARITH_OPS.values())
SCALAR = {"int": "Int", "str": "String", "bool": "Bool", "float": "Float64"}
NUM = ("int", "float")


def coerce(text, t, want):
    """int inside float arithmetic: Python promotes it, Mojo needs Float64(...)."""
    if want == "float" and t == "int":
        return "Float64(%s)" % text, "float"
    return text, t


def zero_msg(expr):
    """ZeroDivisionError text of this Python for `expr` (it changed between versions)."""
    try:
        eval(expr)
    except ZeroDivisionError as e:
        return str(e)
    raise AssertionError(expr)


def no_int_for_float(t, want, what):
    """Python annotations convert nothing: `x: float = 1` keeps an int (prints 1, not 1.0). Refuse instead of guessing."""
    if want == "float" and t == "int":
        raise Unsupported("int given where float is annotated (%s); write a float literal such as 1.0" % what)


KNOWN_CLASSES = set()  # plain classes of the file being converted (set by convert())


def ann_type(node):
    """Python annotation -> (python type key, Mojo type)."""
    if node is None:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in KNOWN_CLASSES:
        node = ast.Name(id=node.value)  # a quoted forward reference such as other: "Vec"
    if isinstance(node, ast.Name) and node.id in SCALAR:
        return node.id
    if isinstance(node, ast.Name) and node.id in KNOWN_CLASSES:
        return "cls:" + node.id
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
        base = node.value.id
        if base == "list" and isinstance(node.slice, ast.Name) and node.slice.id in SCALAR:
            return "list[%s]" % node.slice.id
        if base == "list" and isinstance(node.slice, ast.Name) and node.slice.id in KNOWN_CLASSES:
            return "list[cls:%s]" % node.slice.id
        if base == "dict" and isinstance(node.slice, ast.Tuple) and len(node.slice.elts) == 2:
            k, v = node.slice.elts
            if isinstance(k, ast.Name) and isinstance(v, ast.Name) and k.id in SCALAR and v.id in SCALAR:
                return "dict[%s,%s]" % (k.id, v.id)
            if isinstance(k, ast.Name) and isinstance(v, ast.Name) and k.id in SCALAR and v.id in KNOWN_CLASSES:
                return "dict[%s,cls:%s]" % (k.id, v.id)
    raise Unsupported("annotation %s" % ast.unparse(node))


def mojo_type(t):
    if t in SCALAR:
        return SCALAR[t]
    if t.startswith("cls:"):
        return t[4:]
    if t.startswith("list["):
        return "List[%s]" % mojo_type(t[5:-1])
    if t.startswith("dict["):
        k, v = t[5:-1].split(",")
        return "Dict[%s, %s]" % (SCALAR[k], mojo_type(v))
    raise Unsupported("type %s" % t)


def elem_type(t):
    if t.startswith("list["):
        return t[5:-1]
    if t.startswith("dict["):
        return t[5:-1].split(",")[1]
    if t == "str":
        return "str"
    raise Unsupported("subscript of %s" % t)


BINOPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.FloorDiv: "//", ast.Mod: "%"}
CMPOPS = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.In: "in", ast.NotIn: "not in"}


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


class Conv:
    def __init__(self, funcs):
        self.funcs = funcs  # name -> (param types, return type)
        self.fmut = {}  # function -> indexes of object parameters it changes (`mut`)
        self.listed = set()  # classes used as list elements
        self.lines = []
        self.pending_dict = None
        self.ret = None
        self.need = set()  # runtime helpers used (see HELPERS)
        self.classes = {}  # name -> {"fields": {f: t}, "init": [pt], "methods": {m: (pts, rt, mut)}}

    # ---- expressions: return (mojo text, python type) ----
    def expr(self, n, env, want=None):
        if isinstance(n, ast.Constant):
            if isinstance(n.value, bool):
                return ("True" if n.value else "False"), "bool"
            if isinstance(n.value, int):
                return str(n.value), "int"
            if isinstance(n.value, str):
                return "String(%s)" % q(n.value), "str"
            if isinstance(n.value, float):
                return "Float64(%r)" % n.value, "float"
            raise Unsupported("constant %r" % (n.value,))
        if isinstance(n, ast.Name):
            if n.id not in env:
                raise Unsupported("unknown name %s" % n.id)
            t = env[n.id]
            if t not in SCALAR and getattr(self, "copying", False):
                # Python would alias the same list/dict; Mojo would copy. Refuse instead of changing meaning.
                raise Unsupported("aliasing %s (write list(%s) / dict(%s) to copy)" % (n.id, n.id, n.id))
            return n.id, t
        if isinstance(n, ast.Attribute):
            copying, self.copying = getattr(self, "copying", False), False
            try:
                o, t = self.expr(n.value, env)
            finally:
                self.copying = copying
            if not t.startswith("cls:"):
                raise Unsupported("attribute %s" % ast.unparse(n))
            fields = self.classes[t[4:]]["fields"]
            if n.attr not in fields:
                raise Unsupported("unknown field %s" % ast.unparse(n))
            ft = fields[n.attr]
            if copying and ft not in SCALAR:
                raise Unsupported("aliasing %s (write list(...) / dict(...) to copy)" % ast.unparse(n))
            return "%s.%s" % (o, n.attr), ft
        if isinstance(n, ast.BinOp) and (type(n.op) in BINOPS or isinstance(n.op, ast.Div)):
            a, ta = self.expr(n.left, env)
            b, tb = self.expr(n.right, env)
            if ta.startswith("cls:") or tb.startswith("cls:"):
                # Python: a.__op__(b) first; a number on the left has no method for the object, so the reflected
                # b.__rop__(a) runs. The other operand must match the annotation exactly (no silent int/float mix)
                def sig(cls_t, name):
                    m = self.classes[cls_t[4:]]["sig"].get(name)
                    return m[0][0] if m else None
                if ta.startswith("cls:") and sig(ta, ARITH_OPS.get(type(n.op))) == tb:
                    return "%s.%s(%s)" % (a, ARITH_OPS[type(n.op)], b), ta
                if not ta.startswith("cls:") and sig(tb, RARITH_OPS.get(type(n.op))) == ta:
                    return "%s.%s(%s)" % (b, RARITH_OPS[type(n.op)], a), tb
                raise Unsupported("binop on objects %s" % ast.unparse(n))
            if ta in NUM and tb in NUM and ("float" in (ta, tb) or isinstance(n.op, ast.Div)):
                # Python promotes int to float; `/` is always true division
                a, _ = coerce(a, ta, "float")
                b, _ = coerce(b, tb, "float")
                b = self.zero_guard(n.op, n.right, b, ta == tb == "int", "float")
                return "(%s %s %s)" % (a, "/" if isinstance(n.op, ast.Div) else BINOPS[type(n.op)], b), "float"
            if ta != tb or (ta == "str" and not isinstance(n.op, ast.Add)) or ta not in ("int", "str"):
                raise Unsupported("binop %s" % ast.unparse(n))
            if ta == "int":
                b = self.zero_guard(n.op, n.right, b, True, "int")
            return "(%s %s %s)" % (a, BINOPS[type(n.op)], b), ta
        if isinstance(n, ast.UnaryOp):
            a, ta = self.expr(n.operand, env)
            if isinstance(n.op, ast.USub) and ta in NUM:
                return "(-%s)" % a, ta
            if isinstance(n.op, ast.USub) and ta.startswith("cls:") and "__neg__" in self.classes[ta[4:]]["methods"]:
                return "%s.__neg__()" % a, ta
            if isinstance(n.op, ast.Not) and ta.startswith("cls:"):
                return "(not %s)" % self.truth(a, ta), "bool"
            if ta.startswith("cls:"):
                raise Unsupported("unary %s on an object" % ast.unparse(n))
            if isinstance(n.op, ast.Not):
                return "(not %s)" % a, "bool"
            raise Unsupported("unary %s" % ast.unparse(n))
        if isinstance(n, ast.BoolOp):
            op = " and " if isinstance(n.op, ast.And) else " or "
            return "(" + op.join(self.expr(v, env)[0] for v in n.values) + ")", "bool"
        if isinstance(n, ast.Compare):
            parts = []
            left, tl = self.expr(n.left, env)
            for op, c in zip(n.ops, n.comparators):
                if type(op) not in CMPOPS:
                    raise Unsupported("compare %s" % ast.unparse(n))
                r, tr = self.expr(c, env)
                if (tl or "").startswith("cls:") or (tr or "").startswith("cls:"):
                    # only the class's own methods give a comparison a meaning both languages share. Python tries
                    # a.__op__(b), then the reflected b.__rop__(a); != falls back to `not __eq__` (Python 3)
                    ms = self.classes[tl[4:]]["methods"] if tl == tr else {}
                    own, refl = CMP_OPS.get(type(op), (None, None))
                    if own in ms:
                        parts.append("%s.%s(%s)" % (left, own, r))
                    elif refl in ms and not isinstance(op, (ast.Eq, ast.NotEq)):
                        parts.append("%s.%s(%s)" % (r, refl, left))
                    elif isinstance(op, ast.NotEq) and "__eq__" in ms:
                        parts.append("not %s.__eq__(%s)" % (left, r))
                    else:
                        raise Unsupported("comparing objects (identity vs value)")
                    left, tl = r, tr
                    continue
                if tl in NUM and tr in NUM and tl != tr:
                    left, _ = coerce(left, tl, "float")
                    r, _ = coerce(r, tr, "float")
                if isinstance(op, (ast.In, ast.NotIn)) and not tr.startswith("dict[") and not tr.startswith("list["):
                    raise Unsupported("in %s" % tr)
                parts.append("%s %s %s" % (left, CMPOPS[type(op)], r))
                left, tl = r, tr
            return "(" + " and ".join(parts) + ")", "bool"
        if isinstance(n, ast.IfExp):
            a, ta = self.expr(n.body, env)
            b, _ = self.expr(n.orelse, env)
            c = self.cond(n.test, env)
            return "(%s if %s else %s)" % (a, c, b), ta
        if isinstance(n, ast.Subscript):
            copying, self.copying = getattr(self, "copying", False), False
            try:
                v, tv = self.expr(n.value, env)
                if isinstance(n.slice, ast.Slice):
                    raise Unsupported("slice")
                i, _ = self.expr(n.slice, env)
            finally:
                self.copying = copying
            if copying and (tv.startswith("list[") or tv.startswith("dict[")) and elem_type(tv) not in SCALAR:
                # an element that is an object: Python shares it, Mojo would copy it
                raise Unsupported("aliasing %s (an object in a list)" % ast.unparse(n))
            if tv == "str":
                self.need.update(("_ustart", "_uat"))
                return "_uat(%s, %s)" % (v, i), "str"
            return "%s[%s]" % (v, i), elem_type(tv)
        if isinstance(n, ast.List):
            if not n.elts:
                if want is None:
                    raise Unsupported("empty list needs an annotation")
                return "%s()" % mojo_type(want), want
            items = [self.expr(e, env) for e in n.elts]
            t = items[0][1]
            if t not in SCALAR or any(x[1] != t for x in items):
                raise Unsupported("list literal")
            return "List[%s]([%s])" % (SCALAR[t], ", ".join(x[0] for x in items)), "list[%s]" % t
        if isinstance(n, ast.Dict):
            if not n.keys:
                if want is None:
                    raise Unsupported("empty dict needs an annotation")
                return "%s()" % mojo_type(want), want
            ks = [self.expr(k, env) for k in n.keys]
            vs = [self.expr(v, env) for v in n.values]
            t = "dict[%s,%s]" % (ks[0][1], vs[0][1])
            # Mojo Dict has no literal: only allowed as an assignment value (built statement by statement)
            return self._dict_lit(ks, vs, t), t
        if isinstance(n, ast.JoinedStr):
            parts = []
            for v in n.values:
                if isinstance(v, ast.Constant):
                    parts.append("String(%s)" % q(v.value))
                elif isinstance(v, ast.FormattedValue) and v.format_spec is None and v.conversion == -1:
                    parts.append(self.to_str(*self.expr(v.value, env)))
                else:
                    raise Unsupported("f-string format")
            return "(" + " + ".join(parts) + ")" if parts else 'String("")', "str"
        if isinstance(n, ast.Call):
            return self.call(n, env)
        raise Unsupported("expression %s" % ast.unparse(n))

    def zero_guard(self, op, right, text, both_int, kind):
        """Python raises ZeroDivisionError (Mojo would crash or give inf): divisors that are not a non-zero
        literal go through _nz/_nzf, which raise Error with Python's exact message."""
        if not isinstance(op, (ast.Div, ast.FloorDiv, ast.Mod)):
            return text
        if isinstance(right, ast.Constant) and isinstance(right.value, (int, float)) and right.value != 0:
            return text
        # the message is the one of the Python running the converter (3.12: "integer modulo by zero" ..., 3.14: "division by zero")
        if isinstance(op, ast.Div):
            msg = zero_msg("1 / 0" if both_int else "1.0 / 0.0")
        elif kind == "int":
            msg = zero_msg("1 // 0" if isinstance(op, ast.FloorDiv) else "1 % 0")
        else:
            msg = zero_msg("1.0 // 0.0" if isinstance(op, ast.FloorDiv) else "1.0 % 0.0")
        fn = "_nz" if kind == "int" else "_nzf"
        self.need.add(fn)
        return "%s(%s, %s)" % (fn, text, q(msg))

    def _dict_lit(self, ks, vs, t):
        self.pending_dict = (ks, vs, t)
        return "__DICT_LITERAL__"

    def truth(self, text, t):
        """Python's truth value of an object: __bool__, else __len__() != 0, else always true."""
        ms = self.classes[t[4:]]["methods"]
        if "__bool__" in ms:
            return "%s.__bool__()" % text
        if "__len__" in ms:
            return "(%s.__len__() != 0)" % text
        self.need.add("_known")
        return "_known(%s, True)" % text

    def cond(self, node, env):
        c, t = self.expr(node, env)
        return self.truth(c, t) if (t or "").startswith("cls:") else c

    def to_str(self, text, t):
        if t in ("str", "exc"):
            return text
        if t in ("int", "bool", "float"):
            return "String(%s)" % text
        if t.startswith("cls:") and "__str__" in self.classes[t[4:]]["methods"]:
            # str(obj) / print(obj) / f"{obj}" call the class's own __str__, as Python does
            return "%s.__str__()" % text
        raise Unsupported("str() of %s" % t)

    def call(self, n, env):
        if n.keywords:
            raise Unsupported("keyword arguments")
        f = n.func
        if isinstance(f, ast.Name):
            if f.id == "isinstance" and len(n.args) == 2:
                # every name has one exact static type (a base-class name never holds a subclass object: refused
                # elsewhere), so isinstance is known when converting; the argument has no side effects to keep
                if not isinstance(n.args[0], (ast.Name, ast.Attribute, ast.Subscript)):
                    raise Unsupported("isinstance of an expression with possible side effects")
                xv, t = self.expr(n.args[0], env)
                kinds = n.args[1].elts if isinstance(n.args[1], ast.Tuple) else [n.args[1]]
                hit = False
                for k in kinds:
                    if not isinstance(k, ast.Name) or (k.id not in SCALAR and k.id not in KNOWN_CLASSES
                                                       and k.id not in ("list", "dict")):
                        raise Unsupported("isinstance against %s" % ast.unparse(k))
                    if k.id in KNOWN_CLASSES and t.startswith("cls:"):
                        hit |= k.id == t[4:] or k.id in ANCESTORS.get(t[4:], set())
                    elif k.id in ("list", "dict"):
                        hit |= t.startswith(k.id + "[")
                    elif k.id == "int":
                        hit |= t in ("int", "bool")  # bool is a subclass of int in Python
                    else:
                        hit |= t == k.id
                self.need.add("_known")
                return "_known(%s, %s)" % (xv, "True" if hit else "False"), "bool"
            if f.id == "len":
                a, t = self.expr(n.args[0], env)
                if t.startswith("cls:"):
                    if "__len__" not in self.classes[t[4:]]["methods"]:
                        raise Unsupported("len() of %s without __len__" % t[4:])
                    return "%s.__len__()" % a, "int"
                if t == "str":
                    self.need.add("_ulen")
                    return "_ulen(%s)" % a, "int"  # code points, as Python's len()
                return "len(%s)" % a, "int"
            if f.id in ("list", "dict") and len(n.args) == 1:
                a, t = self.expr(n.args[0], env)
                if not t.startswith(f.id + "["):
                    raise Unsupported("%s() of %s" % (f.id, t))
                return "%s.copy()" % a, t
            if f.id == "str":
                return self.to_str(*self.expr(n.args[0], env)), "str"
            if f.id == "int":
                a, t = self.expr(n.args[0], env)
                return ("atol(%s)" % a if t == "str" else "Int(%s)" % a), "int"
            if f.id == "float" and len(n.args) == 1:
                a, t = self.expr(n.args[0], env)
                return ("atof(%s)" % a if t == "str" else "Float64(%s)" % a), "float"
            if f.id == "round" and len(n.args) == 1:
                a, t = self.expr(n.args[0], env)
                if t != "float":
                    raise Unsupported("round of %s" % t)
                return "Int(round(%s))" % a, "int"  # both round half to even; Python returns int
            if f.id in ("abs", "min", "max"):
                args = [self.expr(a, env) for a in n.args]
                if any(t not in NUM for _, t in args):
                    raise Unsupported(f.id)
                rt = "float" if any(t == "float" for _, t in args) else "int"
                return "%s(%s)" % (f.id, ", ".join(coerce(a, t, rt)[0] for a, t in args)), rt
            if f.id in self.classes:
                pts = self.classes[f.id]["init"]
                if len(n.args) != len(pts):
                    raise Unsupported("arguments of %s()" % f.id)
                args = []
                for a, pt in zip(n.args, pts):
                    txt, t = self.expr(a, env, pt)
                    no_int_for_float(t, pt, "argument of %s" % f.id)
                    args.append(txt)
                return "%s(%s)" % (f.id, ", ".join(args)), "cls:" + f.id
            if f.id in self.funcs:
                pts, rt = self.funcs[f.id]
                args = []
                passed = []
                for i, (a, pt) in enumerate(zip(n.args, pts)):
                    if (pt or "").startswith("cls:"):
                        # the callee sees the caller's object (Python reference): a `mut` parameter changes it in
                        # place, a read-only one borrows it. One object may not be passed twice (Mojo exclusivity).
                        is_mut = i in self.fmut.get(f.id, set())
                        if isinstance(a, ast.Name) and a.id != "self":
                            if a.id in passed:
                                raise Unsupported("same object passed twice to %s" % f.id)
                            passed.append(a.id)
                        elif is_mut or not (isinstance(a, ast.Call) and isinstance(a.func, ast.Name) and a.func.id in self.classes):
                            raise Unsupported("object argument of %s (a local variable, or a new instance for a read-only parameter)" % f.id)
                    txt, t = self.expr(a, env, pt)
                    no_int_for_float(t, pt, "argument of %s" % f.id)
                    if (pt or "").startswith("cls:") and t != pt:
                        raise Unsupported("argument of %s: %s expected" % (f.id, pt[4:]))
                    args.append(txt)
                return "%s(%s)" % (f.id, ", ".join(args)), rt
            raise Unsupported("call %s" % f.id)
        if isinstance(f, ast.Attribute):
            obj, t = self.expr(f.value, env)
            if f.attr == "get" and t.startswith("dict[") and ",cls:" in t:
                raise Unsupported("get on a dict of objects (the value would be shared in Python)")
            if f.attr == "get" and t.startswith("dict[") and len(n.args) == 2:
                k, _ = self.expr(n.args[0], env)
                d, _ = self.expr(n.args[1], env)
                return "%s.get(%s, %s)" % (obj, k, d), elem_type(t)
            if f.attr in ("upper", "lower") and t == "str" and not n.args:
                return "%s.%s()" % (obj, f.attr), "str"
            if t.startswith("cls:") and f.attr in self.classes[t[4:]]["methods"]:
                pts, rt, is_mut = self.classes[t[4:]]["methods"][f.attr]
                if is_mut and isinstance(f.value, ast.Subscript) and self.expr(f.value.value, env)[1].startswith("dict["):
                    raise Unsupported("mut method on a dict value inside an expression (call it as a statement)")
                if len(n.args) != len(pts):
                    raise Unsupported("arguments of %s" % ast.unparse(f))
                args = []
                for a, pt in zip(n.args, pts):
                    txt, at = self.expr(a, env, pt)
                    no_int_for_float(at, pt, "argument of %s" % f.attr)
                    args.append(txt)
                return "%s.%s(%s)" % (obj, f.attr, ", ".join(args)), rt
        raise Unsupported("call %s" % ast.unparse(n))

    # ---- statements ----
    def emit(self, ind, s):
        self.lines.append("    " * ind + s)

    def copy_expr(self, node, env, want=None):
        """Top-level expression whose collection value is stored: a bare name is copied (Mojo collections are not implicitly copyable)."""
        self.copying = isinstance(node, (ast.Name, ast.Attribute, ast.Subscript))
        try:
            return self.expr(node, env, want)
        finally:
            self.copying = False

    def assign_value(self, ind, target, value_node, env, want=None, declare=False):
        self.pending_dict = None
        if isinstance(value_node, (ast.ListComp, ast.DictComp)):
            return self.comprehension(ind, target, value_node, env, declare)
        v, t = self.copy_expr(value_node, env, want)
        no_int_for_float(t, want, target)
        if want and (want.startswith("cls:") or t.startswith("cls:")) and want != t:
            # a subclass object under a base-class name would call the subclass's methods in Python
            raise Unsupported("%s annotated %s but given %s" % (target, want[4:] if want.startswith("cls:") else want, t))
        if self.pending_dict is not None:
            ks, vs, t = self.pending_dict
            self.emit(ind, "%s%s = %s()" % ("var " if declare else "", target, mojo_type(t)))
            for (k, _), (val, _) in zip(ks, vs):
                self.emit(ind, "%s[%s] = %s" % (target, k, val))
            return t
        self.emit(ind, "%s%s = %s" % ("var " if declare else "", target, v))
        return t

    def comprehension(self, ind, target, node, env, declare):
        """`xs = [e for x in it if c]` / `d = {k: v for ...}` -> an empty collection filled by loops.
        Only as the whole right-hand side of an assignment; loop names must be new (Python does not leak them)."""
        inner = dict(env)
        loops = []
        for g in node.generators:
            if g.is_async or not isinstance(g.target, ast.Name) or g.target.id in env:
                raise Unsupported("comprehension target %s" % ast.unparse(g.target))
            it = g.iter
            if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range":
                src = "range(%s)" % ", ".join(self.expr(a, inner)[0] for a in it.args)
                vt = "int"
            else:
                src, ct = self.expr(it, inner)
                if ct.startswith("list["):
                    vt = ct[5:-1]
                elif ct.startswith("dict["):
                    src, vt = src + ".keys()", ct[5:-1].split(",")[0]
                else:
                    raise Unsupported("comprehension over %s" % ct)
            inner[g.target.id] = vt
            conds = [self.expr(c, inner)[0] for c in g.ifs]
            loops.append((g.target.id, src, conds))
        if isinstance(node, ast.ListComp):
            e, et = self.expr(node.elt, inner)
            if et not in SCALAR:
                raise Unsupported("comprehension element %s" % et)
            t = "list[%s]" % et
            put = "%s.append(%s)" % (target, e)
        else:
            k, kt = self.expr(node.key, inner)
            v, vt = self.expr(node.value, inner)
            if kt not in SCALAR or vt not in SCALAR:
                raise Unsupported("dict comprehension types")
            t = "dict[%s,%s]" % (kt, vt)
            put = "%s[%s] = %s" % (target, k, v)
        if not declare and env.get(target) != t:
            raise Unsupported("type change of %s" % target)
        self.emit(ind, "%s%s = %s()" % ("var " if declare else "", target, mojo_type(t)))
        d = ind
        for name, src, conds in loops:
            self.emit(d, "for %s in %s:" % (name, src))
            d += 1
            for c in conds:
                self.emit(d, "if %s:" % c)
                d += 1
        self.emit(d, put)
        return t

    def body(self, stmts, env, ind):
        if not stmts:
            self.emit(ind, "pass")
        for s in stmts:
            self.stmt(s, env, ind)

    def stmt(self, s, env, ind):
        if isinstance(s, ast.Expr):
            if isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
                return  # docstring
            c = s.value
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == "print":
                if c.keywords:
                    raise Unsupported("print keywords")
                args = []
                for a in c.args:
                    t, ty = self.expr(a, env)
                    if ty in ("list[int]", "list[str]"):
                        fn = "_repr_li" if ty == "list[int]" else "_repr_ls"
                        self.need.add(fn)
                        t = "%s(%s)" % (fn, t)
                    elif ty.startswith("cls:"):
                        t = self.to_str(t, ty)
                    elif ty not in SCALAR and ty != "exc":
                        raise Unsupported("print of %s" % ty)
                    args.append(t)
                self.emit(ind, "print(%s)" % ", ".join(args))
                return
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == "append":
                obj, t = self.expr(c.func.value, env)
                if not t.startswith("list["):
                    raise Unsupported("append on %s" % t)
                if t.startswith("list[cls:") and not (isinstance(c.args[0], ast.Call) and isinstance(c.args[0].func, ast.Name)
                                                      and c.args[0].func.id == t[9:-1]):
                    # Python would share the object with the list; only a new instance keeps the meaning
                    raise Unsupported("append of an existing object to %s (append a new %s(...))" % (t, t[9:-1]))
                v, _ = self.expr(c.args[0], env)
                self.emit(ind, "%s.append(%s)" % (obj, v))
                return
            if isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Subscript):
                # a mut method on a dict value: Mojo's d[k] would hand out a copy, so bind a reference first
                _, rt = self.expr(c.func.value.value, env)
                if rt.startswith("dict[") and ",cls:" in rt:
                    self.refs = getattr(self, "refs", 0) + 1
                    recv, _ = self.expr(c.func.value, env)
                    self.emit(ind, "ref _r%d = %s" % (self.refs, recv))
                    call = ast.Call(func=ast.Attribute(value=ast.Name(id="_r%d" % self.refs, ctx=ast.Load()),
                                                       attr=c.func.attr, ctx=ast.Load()), args=c.args, keywords=[])
                    env["_r%d" % self.refs] = rt[5:-1].split(",")[1]
                    v, vt = self.expr(call, env)
                    self.emit(ind, ("_ = %s" if vt else "%s") % v)
                    return
            v, vt = self.expr(c, env)
            self.emit(ind, ("_ = %s" if vt else "%s") % v)
            return
        if isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Attribute) and s.value is not None:
            return self.stmt(ast.Assign(targets=[s.target], value=s.value), env, ind)
        if isinstance(s, ast.AnnAssign) and isinstance(s.target, ast.Name):
            t = ann_type(s.annotation)
            name = s.target.id
            declare = name not in env
            env[name] = t
            self.assign_value(ind, name, s.value, env, t, declare)
            return
        if isinstance(s, ast.Assign) and len(s.targets) == 1:
            tg = s.targets[0]
            if isinstance(tg, ast.Name):
                declare = tg.id not in env
                t = self.assign_value(ind, tg.id, s.value, env, env.get(tg.id), declare)
                if not declare and env[tg.id] != t:
                    raise Unsupported("type change of %s" % tg.id)
                env[tg.id] = t
                return
            if isinstance(tg, ast.Attribute):
                o, ft = self.expr(tg, env)
                v, t = self.copy_expr(s.value, env, ft)
                no_int_for_float(t, ft, o)
                if t != ft:
                    raise Unsupported("type change of %s" % o)
                self.emit(ind, "%s = %s" % (o, v))
                return
            if isinstance(tg, ast.Subscript):
                o, _ = self.expr(tg.value, env)
                i, _ = self.expr(tg.slice, env)
                v, _ = self.expr(s.value, env)
                self.emit(ind, "%s[%s] = %s" % (o, i, v))
                return
        if isinstance(s, ast.AugAssign) and isinstance(s.op, ast.Div) and not self.expr(s.target, env)[1].startswith("cls:"):
            tgt, tt = self.expr(s.target, env)
            if tt != "float":
                raise Unsupported("/= on %s (would change the type)" % tt)
            v, _ = coerce(*self.expr(s.value, env), "float")
            v = self.zero_guard(s.op, s.value, v, False, "float")
            self.emit(ind, "%s /= %s" % (tgt, v))
            return
        if isinstance(s, ast.AugAssign) and (type(s.op) in BINOPS or isinstance(s.op, ast.Div)):
            tgt, tt = self.expr(s.target, env)
            if tt.startswith("cls:"):
                # without __iadd__ (refused), Python's `a += b` is `a = a.__add__(b)`: it rebinds to the new object
                dn = ARITH_OPS.get(type(s.op))
                v, tv = self.expr(s.value, env)
                sg = self.classes[tt[4:]]["sig"].get(dn)
                if not sg or sg[0][0] != tv:
                    raise Unsupported("augassign on objects %s" % ast.unparse(s))
                self.emit(ind, "%s = %s.%s(%s)" % (tgt, tgt, dn, v))
                return
            v, tv = coerce(*self.expr(s.value, env), tt)
            if tt != tv:
                raise Unsupported("augassign types")
            v = self.zero_guard(s.op, s.value, v, False, tt)
            self.emit(ind, "%s %s= %s" % (tgt, BINOPS[type(s.op)], v))
            return
        if isinstance(s, ast.If):
            c = self.cond(s.test, env)
            self.emit(ind, "if %s:" % c)
            self.body(s.body, env, ind + 1)
            while len(s.orelse) == 1 and isinstance(s.orelse[0], ast.If):
                s = s.orelse[0]
                c = self.cond(s.test, env)
                self.emit(ind, "elif %s:" % c)
                self.body(s.body, env, ind + 1)
            if s.orelse:
                self.emit(ind, "else:")
                self.body(s.orelse, env, ind + 1)
            return
        if isinstance(s, ast.While) and not s.orelse:
            c = self.cond(s.test, env)
            self.emit(ind, "while %s:" % c)
            self.body(s.body, env, ind + 1)
            return
        if isinstance(s, ast.For) and not s.orelse:
            it = s.iter
            if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range" and isinstance(s.target, ast.Name):
                args = [self.expr(a, env)[0] for a in it.args]
                env[s.target.id] = "int"
                used = any(isinstance(x, ast.Name) and x.id == s.target.id for b in s.body for x in ast.walk(b))
                self.emit(ind, "for %s in range(%s):" % (s.target.id if used else "_", ", ".join(args)))
                self.body(s.body, env, ind + 1)
                return
            if isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute) and it.func.attr == "items" \
                    and isinstance(s.target, ast.Tuple) and len(s.target.elts) == 2:
                d, t = self.expr(it.func.value, env)
                if ",cls:" in t:
                    raise Unsupported("items() over a dict of objects (loop over the keys and use d[k])")
                k, v = t[5:-1].split(",")
                kn, vn = s.target.elts[0].id, s.target.elts[1].id
                env[kn], env[vn] = k, v
                if not isinstance(it.func.value, ast.Name):
                    raise Unsupported("items() of an expression")
                self.emit(ind, "for %s in %s.keys():" % (kn, d))
                self.emit(ind + 1, "var %s = %s[%s]" % (vn, d, kn))
                self.body(s.body, env, ind + 1)
                return
            if isinstance(s.target, ast.Name):
                o, t = self.expr(it, env)
                if t.startswith("list["):
                    env[s.target.id] = t[5:-1]
                    # an object element changed in the body: Python's loop name is the element itself, so iterate
                    # by mutable reference (`for ref`) instead of Mojo's default read-only reference
                    ref = t.startswith("list[cls:") and mutates_name(self, s.body, s.target.id, t[9:-1])
                    self.emit(ind, "for %s%s in %s:" % ("ref " if ref else "", s.target.id, o))
                elif t.startswith("dict["):
                    env[s.target.id] = t[5:-1].split(",")[0]
                    self.emit(ind, "for %s in %s.keys():" % (s.target.id, o))
                else:
                    raise Unsupported("for over %s" % t)
                self.body(s.body, env, ind + 1)
                return
        if isinstance(s, ast.Return):
            if s.value is None:
                self.emit(ind, "return")
            else:
                v = s.value
                if isinstance(v, ast.Name) and env.get(v.id) not in SCALAR and v.id in env:
                    if v.id in self.params:
                        raise Unsupported("returning parameter %s (aliasing)" % v.id)
                    self.emit(ind, "return %s^" % v.id)
                else:
                    txt, t = self.copy_expr(v, env, self.ret)
                    no_int_for_float(t, self.ret, "return")
                    self.emit(ind, "return %s" % txt)
            return
        if isinstance(s, ast.Break):
            self.emit(ind, "break")
            return
        if isinstance(s, ast.Continue):
            self.emit(ind, "continue")
            return
        if isinstance(s, ast.Pass):
            self.emit(ind, "pass")
            return
        if isinstance(s, ast.Raise) and s.cause is None:
            e = s.exc
            if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id in RAISABLE                     and len(e.args) == 1 and not e.keywords:
                m, t = self.expr(e.args[0], env)
                m = self.to_str(m, t)
                if e.func.id == "KeyError":
                    # str(KeyError(m)) is repr(m) in Python: 'quoted', with escapes
                    self.need.add("_repr_s")
                    m = "_repr_s(%s)" % m
                self.emit(ind, "raise Error(%s)" % m)
                return
            raise Unsupported("raise form %s" % ast.unparse(s))
        if isinstance(s, ast.Try) and not s.orelse and not s.finalbody and len(s.handlers) == 1:
            h = s.handlers[0]
            # Mojo has one Error type, so only handlers that catch everything keep Python's meaning
            if h.type is not None and not (isinstance(h.type, ast.Name) and h.type.id == "Exception"):
                raise Unsupported("except %s (only bare / Exception)" % ast.unparse(h.type))
            self.emit(ind, "try:")
            self.body(s.body, env, ind + 1)
            self.emit(ind, "except _err:")
            if h.name:
                env[h.name] = "exc"  # usable only through print / str() / f-strings, like a Python exception
                self.emit(ind + 1, "var %s = String(_err)" % h.name)
            self.body(h.body, env, ind + 1)
            return
        raise Unsupported("statement %s" % ast.unparse(s).splitlines()[0])


def is_self_attr(n):
    return isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self"


def mutates_name(conv, nodes, name, cls):
    """Does the code change the object bound to `name` (of class cls): field writes, `.append` on a field, or a
    `mut` method reached through fields/list items?"""
    for b in nodes:
        for x in ast.walk(b):
            if isinstance(x, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                for t in (x.targets if isinstance(x, ast.Assign) else [x.target]):
                    if isinstance(t, (ast.Attribute, ast.Subscript)) and root_name(t) == name:
                        return True
            if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and root_name(x.func.value) == name:
                if x.func.attr == "append" and not isinstance(x.func.value, ast.Name):
                    return True
                oc = chain_class(conv, x.func.value, cls)
                m = conv.classes[oc]["methods"].get(x.func.attr) if oc else None
                if m and m[2]:
                    return True
    return False


def chain_class(conv, node, root_cls):
    """Class of `name.f1[i].f2` where `name` has class root_cls and each step is an object field or an item of a
    list-of-objects field (None otherwise)."""
    steps = []
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        steps.insert(0, node.attr if isinstance(node, ast.Attribute) else None)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    t = "cls:" + root_cls
    for a in steps:
        if a is None:
            if t.startswith("list[cls:"):
                t = t[5:-1]
            elif t.startswith("dict[") and ",cls:" in t:
                t = t[5:-1].split(",")[1]
            else:
                return None
        else:
            if not t.startswith("cls:"):
                return None
            t = conv.classes[t[4:]]["fields"].get(a) or ""
    return t[4:] if t.startswith("cls:") else None


def collect_classes(tree, conv):
    """Plain classes -> Mojo structs. Python objects are references and Mojo structs are values, so an instance may
    only live in one local variable: aliasing it (`q = p`), comparing, printing, putting it in a list/dict, passing it
    to a function or returning it are refused. Fields come from the top-level `self.x = ...` of __init__."""
    classes = {}
    for s in tree.body:
        if not isinstance(s, ast.ClassDef):
            continue
        if s.bases or s.keywords or s.decorator_list:
            raise Unsupported("class %s: bases/decorators" % s.name)
        methods = {}
        for m in s.body:
            if isinstance(m, ast.Expr) and isinstance(m.value, ast.Constant):
                continue
            if not isinstance(m, ast.FunctionDef) or m.decorator_list:
                raise Unsupported("class %s: only plain methods" % s.name)
            a = m.args
            if not a.args or a.args[0].arg != "self" or a.vararg or a.kwarg or a.kwonlyargs or a.defaults:
                raise Unsupported("method shape %s.%s" % (s.name, m.name))
            if m.name == "__str__" and (len(a.args) != 1 or not (isinstance(m.returns, ast.Name) and m.returns.id == "str")):
                raise Unsupported("%s.__str__ must be (self) -> str" % s.name)
            if m.name == "__len__" and (len(a.args) != 1 or not (isinstance(m.returns, ast.Name) and m.returns.id == "int")):
                raise Unsupported("%s.__len__ must be (self) -> int" % s.name)
            if m.name in CMP_DUNDERS and (len(a.args) != 2 or ann_type(a.args[1].annotation) != "cls:" + s.name
                                          or not (isinstance(m.returns, ast.Name) and m.returns.id == "bool")):
                raise Unsupported("%s.%s must be (self, other: %s) -> bool" % (s.name, m.name, s.name))
            if m.name in ARITH_DUNDERS:
                ot = ann_type(a.args[1].annotation) if len(a.args) == 2 else None
                if ot not in ("cls:" + s.name, "int", "float") or ann_type(m.returns) != "cls:" + s.name \
                        or (m.name.startswith("__r") and ot == "cls:" + s.name):
                    raise Unsupported("%s.%s must be (self, other: %s|int|float) -> %s (reflected: int|float)"
                                      % (s.name, m.name, s.name, s.name))
                # Python returns whatever object the method returns; only a fresh instance keeps the value meaning
                for r in ast.walk(m):
                    if isinstance(r, ast.Return) and not (isinstance(r.value, ast.Call) and isinstance(r.value.func, ast.Name)
                                                          and r.value.func.id == s.name):
                        raise Unsupported("%s.%s must return a new %s(...)" % (s.name, m.name, s.name))
            if m.name == "__neg__" and (len(a.args) != 1 or ann_type(m.returns) != "cls:" + s.name or any(
                    isinstance(r, ast.Return) and not (isinstance(r.value, ast.Call) and isinstance(r.value.func, ast.Name)
                                                       and r.value.func.id == s.name) for r in ast.walk(m))):
                raise Unsupported("%s.__neg__ must be (self) -> %s returning a new %s(...)" % (s.name, s.name, s.name))
            if m.name == "__bool__" and (len(a.args) != 1 or not (isinstance(m.returns, ast.Name) and m.returns.id == "bool")):
                raise Unsupported("%s.__bool__ must be (self) -> bool" % s.name)
            if m.name.startswith("__") and m.name not in ("__init__", "__str__", "__len__", "__neg__", "__bool__") + tuple(CMP_DUNDERS) + tuple(ARITH_DUNDERS):
                raise Unsupported("special method %s.%s" % (s.name, m.name))
            methods[m.name] = m
        if "__init__" not in methods:
            raise Unsupported("class %s without __init__" % s.name)
        classes[s.name] = (s, methods)
    for name, (s, methods) in classes.items():
        sig = {}
        for mn, m in methods.items():
            pts = [ann_type(x.annotation) if x.annotation else None for x in m.args.args[1:]]
            if None in pts:
                raise Unsupported("unannotated parameter in %s.%s" % (name, mn))
            for x, t in zip(m.args.args[1:], pts):
                if not t.startswith("cls:"):
                    continue
                # an object argument of a method is a read-only borrow (Mojo's default): refuse anything that
                # changes it, rebinds it or lets it escape (Python would share the caller's object)
                if mutates_name(conv, m.body, x.arg, t[4:]) or any(
                        (isinstance(r, ast.Return) and isinstance(r.value, ast.Name) and r.value.id == x.arg)
                        or (isinstance(r, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and any(
                            isinstance(v, ast.Name) and v.id == x.arg
                            for v in (([] if isinstance(r, ast.AugAssign) else [r.value])
                                      + (r.targets if isinstance(r, ast.Assign) else [r.target]))))
                        or (isinstance(r, ast.Call) and isinstance(r.func, ast.Attribute) and r.func.attr == "append"
                            and any(isinstance(a_, ast.Name) and a_.id == x.arg for a_ in r.args))
                        for r in ast.walk(m)):
                    raise Unsupported("object parameter %s of %s.%s is changed, stored or returned" % (x.arg, name, mn))
            sig[mn] = (pts, ann_type(m.returns) if m.returns else None)
        conv.classes[name] = {"fields": {}, "init": sig["__init__"][0], "methods": {}, "node": s, "defs": methods}
        conv.classes[name]["sig"] = sig
    # field types from __init__ (evaluated with the parameters' types)
    for name, info in conv.classes.items():
        init = info["defs"]["__init__"]
        env = {x.arg: t for x, t in zip(init.args.args[1:], info["init"])}
        for st in init.body:
            if isinstance(st, ast.AnnAssign) and is_self_attr(st.target):
                info["fields"][st.target.attr] = ann_type(st.annotation)
            elif isinstance(st, ast.Assign) and len(st.targets) == 1 and is_self_attr(st.targets[0]):
                f = st.targets[0].attr
                if f not in info["fields"]:
                    conv.copying = False
                    info["fields"][f] = conv.expr(st.value, dict(env))[1]
        for f, t in info["fields"].items():
            if t is None or t == "exc":
                raise Unsupported("field type in %s" % name)
            if t.startswith("cls:"):
                # an object field must be created right there (`self.e = Engine(...)`): then only this field refers
                # to it, and a struct field (a value) means the same as the Python reference
                if t[4:] == name:
                    raise Unsupported("field %s.%s of its own class" % (name, f))
                inits = [st.value for st in init.body if isinstance(st, (ast.Assign, ast.AnnAssign))
                         and any(is_self_attr(x) and x.attr == f for x in (st.targets if isinstance(st, ast.Assign) else [st.target]))]
                if not all(isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == t[4:] for v in inits):
                    raise Unsupported("object field %s.%s must be a new %s(...)" % (name, f, t[4:]))
    # methods that change self (directly, through an object field, or by calling such a method) take `mut self`
    def selfish(d):  # "self" plus loop names over self's object lists (they are the elements themselves)
        return {"self"} | {x.target.id for x in ast.walk(d) if isinstance(x, ast.For) and isinstance(x.target, ast.Name)
                           and root_name(x.iter) == "self"}
    mut = {(c, m) for c, info in conv.classes.items() for m, d in info["defs"].items() if m != "__init__" and any(
        (isinstance(x, (ast.Assign, ast.AugAssign, ast.AnnAssign)) and any(
            isinstance(t, (ast.Attribute, ast.Subscript)) and root_name(t) in selfish(d)
            for t in (x.targets if isinstance(x, ast.Assign) else [x.target])))
        or (isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == "append"
            and not isinstance(x.func.value, ast.Name) and root_name(x.func.value) in selfish(d))
        or (isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr == "append"
            and is_self_attr(x.func.value))
        for x in ast.walk(d))}
    changed = True
    while changed:
        changed = False
        for c, info in conv.classes.items():
            for m, d in info["defs"].items():
                if m == "__init__" or (c, m) in mut:
                    continue
                loops = {x.target.id: x.iter for x in ast.walk(d) if isinstance(x, ast.For) and isinstance(x.target, ast.Name)
                         and root_name(x.iter) == "self"}
                for x in ast.walk(d):
                    if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and root_name(x.func.value) in loops:
                        lt = conv.classes[c]["fields"].get(loops[root_name(x.func.value)].attr, "") if isinstance(loops[root_name(x.func.value)], ast.Attribute) else ""
                        oc = chain_class(conv, x.func.value, lt[9:-1]) if lt.startswith("list[cls:") else None
                        if oc and (oc, x.func.attr) in mut:
                            mut.add((c, m))
                            changed = True
                            break
                    if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and root_name(x.func.value) == "self":
                        oc = chain_class(conv, x.func.value, c)
                        if oc and (oc, x.func.attr) in mut:
                            mut.add((c, m))
                            changed = True
                            break
    for c, info in conv.classes.items():
        for m, (pts, rt) in info["sig"].items():
            if m != "__init__":
                info["methods"][m] = (pts, rt, (c, m) in mut)


def emit_struct(conv, name):
    info = conv.classes[name]
    conv.emit(0, "struct %s%s:" % (name, "(Copyable, Movable)" if name in conv.listed else ""))
    for f, t in info["fields"].items():
        conv.emit(1, "var %s: %s" % (f, mojo_type(t)))
    conv.emit(0, "")
    for mn, m in info["defs"].items():
        args = m.args.args[1:]
        if mn == "__init__":
            pts, rt, selfp = info["init"], None, "out self"
        else:
            pts, rt, is_mut = info["methods"][mn]
            selfp = "mut self" if is_mut else "self"
        params = "".join(", %s: %s" % (x.arg, mojo_type(t)) for x, t in zip(args, pts))
        for x in args:
            if any(isinstance(n, ast.Name) and n.id == x.arg and isinstance(n.ctx, ast.Store) for n in ast.walk(m)):
                raise Unsupported("reassigned parameter %s (rename it in the Python source)" % x.arg)
        conv.emit(1, "def %s(%s%s) raises%s:" % (mn, selfp, params, " -> %s" % mojo_type(rt) if rt else ""))
        env = {x.arg: t for x, t in zip(args, pts)}
        env["self"] = "cls:" + name
        conv.ret = rt
        conv.params = {x.arg for x in args} | {"self"}
        conv.body(m.body, env, 2)
        conv.emit(0, "")
    conv.emit(0, "")


def collect_funcs(tree):
    funcs = {}
    for s in tree.body:
        if isinstance(s, ast.FunctionDef):
            if s.decorator_list or s.args.vararg or s.args.kwarg or s.args.kwonlyargs or s.args.defaults:
                raise Unsupported("function shape of %s" % s.name)
            pts = [ann_type(a.annotation) if a.annotation else None for a in s.args.args]
            if None in pts:
                raise Unsupported("unannotated parameter in %s" % s.name)
            if any(t.startswith("list[cls:") or ",cls:" in t for t in pts + [ann_type(s.returns) if s.returns else ""]):
                raise Unsupported("list of objects as parameter/return of %s" % s.name)
            funcs[s.name] = (pts, ann_type(s.returns) if s.returns else None)
    return funcs


def emit_function(conv, s):
    pts, rt = conv.funcs[s.name]
    env = {a.arg: t for a, t in zip(s.args.args, pts)}
    muts = conv.fmut.get(s.name, set())
    params = ", ".join("%s%s: %s" % ("mut " if i in muts else "", a.arg, mojo_type(t))
                       for i, (a, t) in enumerate(zip(s.args.args, pts)))
    # Mojo parameters are immutable: copy any parameter the body reassigns
    assigned = {n.id for n in ast.walk(s) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    assigned |= {n.target.id for n in ast.walk(s) if isinstance(n, ast.AugAssign) and isinstance(n.target, ast.Name)}
    mutated = {n.func.value.id for n in ast.walk(s) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and n.func.attr == "append" and isinstance(n.func.value, ast.Name)}
    mutated |= {n.value.id for n in ast.walk(s) if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name)}
    conv.emit(0, "def %s(%s) raises%s:" % (s.name, params, " -> %s" % mojo_type(rt) if rt else ""))
    for a in s.args.args:
        if a.arg in assigned or a.arg in mutated:
            raise Unsupported("reassigned parameter %s (rename it in the Python source)" % a.arg)
    conv.ret = rt
    conv.params = {a.arg for a in s.args.args}
    conv.body(s.body, env, 1)
    conv.emit(0, "")
    conv.emit(0, "")


def root_name(n):
    while isinstance(n, (ast.Attribute, ast.Subscript)):
        n = n.value
    return n.id if isinstance(n, ast.Name) else None


def object_param_mutations(tree, conv):
    """Index sets of object parameters each function changes (field writes, `.append` on a field, mut methods, or
    passing it on to such a parameter); those become `mut` parameters. Fixpoint over calls between functions."""
    fdefs = {s.name: s for s in tree.body if isinstance(s, ast.FunctionDef)}
    conv.fmut = {f: set() for f in fdefs}
    changed = True
    while changed:
        changed = False
        for f, d in fdefs.items():
            pts = conv.funcs[f][0]
            objs = {a.arg: i for i, (a, t) in enumerate(zip(d.args.args, pts)) if (t or "").startswith("cls:")}
            if not objs:
                continue
            hit = set()
            for x in ast.walk(d):
                if isinstance(x, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                    for t in (x.targets if isinstance(x, ast.Assign) else [x.target]):
                        if isinstance(t, (ast.Attribute, ast.Subscript)) and root_name(t) in objs:
                            hit.add(objs[root_name(t)])
                if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and root_name(x.func.value) in objs:
                    r = root_name(x.func.value)
                    oc = chain_class(conv, x.func.value, pts[objs[r]][4:])
                    m = conv.classes[oc]["methods"].get(x.func.attr) if oc else None
                    if (m and m[2]) or x.func.attr == "append":
                        hit.add(objs[r])
                if isinstance(x, ast.For) and isinstance(x.target, ast.Name) and isinstance(x.iter, ast.Attribute) \
                        and isinstance(x.iter.value, ast.Name) and x.iter.value.id in objs:
                    # `for e in p.items:` changing e changes p (the loop name is the element itself)
                    lt = conv.classes[pts[objs[x.iter.value.id]][4:]]["fields"].get(x.iter.attr, "")
                    if lt.startswith("list[cls:") and mutates_name(conv, x.body, x.target.id, lt[9:-1]):
                        hit.add(objs[x.iter.value.id])
                if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in conv.fmut:
                    for i, a in enumerate(x.args):
                        if isinstance(a, ast.Name) and a.id in objs and i in conv.fmut[x.func.id]:
                            hit.add(objs[a.id])
            if not hit <= conv.fmut[f]:
                conv.fmut[f] |= hit
                changed = True


def is_super_call(n, attr):
    return (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == attr
            and isinstance(n.func.value, ast.Call) and isinstance(n.func.value.func, ast.Name)
            and n.func.value.func.id == "super" and not n.func.value.args)


ANCESTORS = {}  # class -> every base class above it, kept after flattening for isinstance


def flatten_inheritance(tree):
    """Mojo structs have no inheritance, so a subclass becomes a standalone struct: the parent's methods are copied in
    (the subclass's own definitions win) and `super().__init__(a, b)` is replaced by the parent's __init__ body with its
    parameters substituted. Calls are resolved statically, which matches Python only while no Base-typed name holds a
    subclass object; such mixes are type errors in Mojo (never silently converted) and lists only take new instances
    of their exact element class."""
    import copy
    classes = {}
    for s in tree.body:
        if not isinstance(s, ast.ClassDef):
            continue
        if s.bases:
            if len(s.bases) != 1 or not isinstance(s.bases[0], ast.Name) or s.bases[0].id not in classes or s.keywords:
                raise Unsupported("class %s: only one base class defined earlier in the file" % s.name)
            parent = classes[s.bases[0].id]
            ANCESTORS[s.name] = {s.bases[0].id} | ANCESTORS.get(s.bases[0].id, set())
            own = {m.name for m in s.body if isinstance(m, ast.FunctionDef)}
            ok = {id(c.func.value) for m in s.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"
                  for st in m.body if isinstance(st, ast.Expr) and is_super_call(st.value, "__init__")
                  for c in [st.value]}
            for x in ast.walk(s):
                if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id == "super" and id(x) not in ok:
                    raise Unsupported("super() other than a top-level super().__init__(...) in %s.__init__" % s.name)
            pinit = next((m for m in parent.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"), None)
            for m in s.body:
                if isinstance(m, ast.FunctionDef) and m.name == "__init__":
                    body = []
                    for st in m.body:
                        if isinstance(st, ast.Expr) and is_super_call(st.value, "__init__"):
                            c = st.value
                            pnames = [a.arg for a in pinit.args.args[1:]]
                            if c.keywords or len(c.args) != len(pnames) or not all(
                                    isinstance(a, (ast.Name, ast.Constant)) for a in c.args):
                                raise Unsupported("super().__init__ arguments in %s (plain names or constants)" % s.name)
                            sub = dict(zip(pnames, c.args))

                            class Sub(ast.NodeTransformer):
                                def visit_Name(self, n):
                                    return copy.deepcopy(sub[n.id]) if n.id in sub else n
                            for pst in pinit.body:
                                if isinstance(pst, ast.Expr) and isinstance(pst.value, ast.Constant):
                                    continue
                                body.append(Sub().visit(copy.deepcopy(pst)))
                        else:
                            body.append(st)
                    m.body = body
            inherited = [copy.deepcopy(m) for m in parent.body if isinstance(m, ast.FunctionDef) and m.name not in own]
            s.body = inherited + [m for m in s.body]
            s.bases = []
        classes[s.name] = s
    ast.fix_missing_locations(tree)


def convert(src):
    tree = ast.parse(src)
    ANCESTORS.clear()
    flatten_inheritance(tree)
    KNOWN_CLASSES.clear()
    KNOWN_CLASSES.update(s.name for s in tree.body if isinstance(s, ast.ClassDef))
    funcs = collect_funcs(tree)
    conv = Conv(funcs)
    # classes used as list elements must be Copyable & Movable in Mojo (List's element requirement); copies are never
    # made implicitly by the generated code because aliasing an element (`q = ps[i]`) is refused
    conv.listed = {n.slice.id for n in ast.walk(tree) if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name)
                   and n.value.id == "list" and isinstance(n.slice, ast.Name) and n.slice.id in KNOWN_CLASSES}
    conv.listed |= {n.slice.elts[1].id for n in ast.walk(tree) if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name)
                    and n.value.id == "dict" and isinstance(n.slice, ast.Tuple) and len(n.slice.elts) == 2
                    and isinstance(n.slice.elts[1], ast.Name) and n.slice.elts[1].id in KNOWN_CLASSES}
    collect_classes(tree, conv)
    # a copyable struct needs copyable fields: close the set over object fields (measured: Mojo refuses otherwise)
    grow = True
    while grow:
        grow = False
        for c in list(conv.listed):
            for ft in conv.classes[c]["fields"].values():
                for inner in [x for x in KNOWN_CLASSES if "cls:%s" % x in ft.replace("]", ",").split(",") or ft == "cls:" + x
                              or ft.endswith("cls:%s]" % x)]:
                    if inner not in conv.listed:
                        conv.listed.add(inner)
                        grow = True
    object_param_mutations(tree, conv)
    conv.emit(0, "# Generated by RMojo tools/py2mojo/py2mojo.py")
    conv.emit(0, "")
    main_stmts = []
    for s in tree.body:
        if isinstance(s, ast.ClassDef):
            emit_struct(conv, s.name)
        elif isinstance(s, ast.FunctionDef):
            emit_function(conv, s)
        elif isinstance(s, ast.If) and ast.unparse(s.test) == "__name__ == '__main__'":
            main_stmts.extend(s.body)
        elif isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant) and isinstance(s.value.value, str):
            continue
        else:
            main_stmts.append(s)
    if "main" in funcs:
        if main_stmts and not (len(main_stmts) == 1 and ast.unparse(main_stmts[0]) == "main()"):
            raise Unsupported("both main() and top-level statements")
    else:
        conv.emit(0, "def main() raises:")
        conv.ret = None
        conv.params = set()
        conv.body(main_stmts, {}, 1)
    for name in sorted(conv.need, reverse=True):
        conv.lines[2:2] = HELPERS[name].split("\n") + ["", ""]
    out ="\n".join(conv.lines).rstrip() + "\n"
    if "__DICT_LITERAL__" in out:
        raise Unsupported("dict literal outside a plain assignment")
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    src = Path(argv[1]).read_text(encoding="utf-8")
    try:
        out = convert(src)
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
