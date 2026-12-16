#!/usr/bin/env python3
"""FastAPI / RFastAPI の経路処理 (GET 等の @app.<method> 関数) を Mojo へ変換する。

Converts the routing of a small FastAPI (or a FastAPI app sped up by RFastAPI: `rfastapi.accelerate(app)`; the older `from rfastapi import FastAPI` shape is still read) app into one Mojo file:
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
  - a JSON request body bound to one pydantic `BaseModel` of int/float/str/bool fields (literal defaults allowed):
    missing required field, wrong type, malformed JSON -> 422; int accepts a JSON integer or a quoted integer
    (pydantic lax mode), float a JSON number or a quoted one in strict JSON number form, str only a JSON string, bool only true/false; unknown keys are ignored.
    REQUESTS entries may carry the body as a third item: ("POST", "/items", '{"name": "pen"}').
Float fields, nested models, several body models, dependencies, response models, async I/O, headers and cookies
are NOT supported (raises Unsupported -> TODO). JSON \\uXXXX escapes inside body strings are not decoded.
Handler bodies use the same subset as py2mojo.py.

使い方 / usage:
    python fastapi2mojo.py <app.py> [out.mojo]
"""
import ast
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from py2mojo import Conv, Unsupported, ann_type, q, SCALAR, mojo_type, is_super_call, HELPERS as PY_HELPERS  # noqa: E402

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
    var tb = t.as_bytes()
    var sb = sub.as_bytes()
    var i = start
    while i + m <= n:
        # compare bytes: a text slice may not end inside a UTF-8 character in Mojo
        var hit = True
        for j in range(m):
            if tb[i + j] != sb[j]:
                hit = False
                break
        if hit:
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


def _qget(qs: String, name: String) raises -> String:
    # the last occurrence wins, as in Starlette's QueryParams
    var out = String("")
    for part in _split_amp(qs):
        var e = _find(part, "=", 0)
        if e >= 0 and _slice(part, 0, e) == name:
            out = _pct(_slice(part, e + 1, part.byte_length()), True)
        if e < 0 and part == name:
            out = String("")
    return out


def _hexv(c: Int) -> Int:
    if c >= 48 and c <= 57:
        return c - 48
    if c >= 97 and c <= 102:
        return c - 87
    if c >= 65 and c <= 70:
        return c - 55
    return -1


def _u8more(c0: Int) -> Int:
    """Continuation bytes after the UTF-8 lead byte c0, or -1 when c0 cannot start a character."""
    if c0 < 128:
        return 0
    if c0 >= 194 and c0 <= 223:
        return 1
    if c0 >= 224 and c0 <= 239:
        return 2
    if c0 >= 240 and c0 <= 244:
        return 3
    return -1


def _pct(s: String, plus: Bool) raises -> String:
    """URL decoding of %XX (and + as a space in a query) into UTF-8 text, as Starlette does (urllib's unquote:
    invalid UTF-8 becomes U+FFFD by CPython's maximal-subpart rule)."""
    var b = s.as_bytes()
    var bs = List[Int]()
    var i = 0
    while i < len(b):
        var c = Int(b[i])
        if c == 37 and i + 2 < len(b) and _hexv(Int(b[i + 1])) >= 0 and _hexv(Int(b[i + 2])) >= 0:
            bs.append(_hexv(Int(b[i + 1])) * 16 + _hexv(Int(b[i + 2])))
            i += 3
            continue
        bs.append(32 if plus and c == 43 else c)
        i += 1
    var out = String("")
    var k = 0
    while k < len(bs):
        var c0 = bs[k]
        var n = _u8more(c0)
        if n < 0:
            out += chr(65533)  # Python's errors="replace": one U+FFFD per byte that cannot start a character
            k += 1
            continue
        var cp = c0 if n == 0 else (c0 - 192 if n == 1 else (c0 - 224 if n == 2 else c0 - 240))
        var got = 0
        for j in range(1, n + 1):
            if k + j >= len(bs):
                break
            var cc = bs[k + j]
            # the second byte's range depends on the lead (no overlongs, surrogates or > U+10FFFF)
            var lo = 160 if (j == 1 and c0 == 224) else (144 if (j == 1 and c0 == 240) else 128)
            var hi = 159 if (j == 1 and c0 == 237) else (143 if (j == 1 and c0 == 244) else 191)
            if cc < lo or cc > hi:
                break
            cp = cp * 64 + (cc - 128)
            got += 1
        if got < n:
            out += chr(65533)  # the maximal valid prefix becomes one U+FFFD, as CPython does
            k += got + 1
            continue
        out += chr(cp)
        k += n + 1
    return out


def _joinc(xs: List[String]) -> String:
    var out = String("")
    for i in range(len(xs)):
        if i > 0:
            out += ","
        out += xs[i]
    return out


def _xpart(s: String, i: Int) -> String:
    """Part i of a text split on chr(31) (message and field values of a custom exception)."""
    var k = 0
    var start = 0
    var sep = chr(31)
    while True:
        var e = _find(s, sep, start)
        if k == i:
            return _slice(s, start, e if e >= 0 else s.byte_length())
        if e < 0:
            return String("")
        start = e + 1
        k += 1


def _hfind(hs: String, name: String) -> Int:
    """Start of the value of the first header line `name: value` (names are lower-case), or -1."""
    var start = 0
    var n = hs.byte_length()
    while start < n:
        var e = _find(hs, "\n", start)
        if e < 0:
            e = n
        var c = _find(hs, ": ", start)
        if c >= 0 and c < e and _slice(hs, start, c) == name:
            return c + 2
        start = e + 1
    return -1


def _hhas(hs: String, name: String) -> Bool:
    return _hfind(hs, name) >= 0


def _hget(hs: String, name: String) -> String:
    var v = _hfind(hs, name)
    if v < 0:
        return String("")
    var e = _find(hs, "\n", v)
    return _latin1(_slice(hs, v, e if e >= 0 else hs.byte_length()))


def _latin1(s: String) -> String:
    """Starlette decodes header bytes as latin-1: every UTF-8 byte of a non-ASCII value becomes one character."""
    var b = s.as_bytes()
    var out = String("")
    for i in range(len(b)):
        out += chr(Int(b[i]))
    return out


def _strip(s: String) -> String:
    var a = 0
    var z = s.byte_length()
    while a < z and _slice(s, a, a + 1) == " ":
        a += 1
    while z > a and _slice(s, z - 1, z) == " ":
        z -= 1
    return _slice(s, a, z)


def _cookie(hs: String, name: String, want: Bool) -> String:
    """Starlette's cookie_parser: `;`-separated `key=value` chunks, stripped; the last one wins.
    want=False answers "1"/"" for presence."""
    var found = False
    var out = String("")
    if not _hhas(hs, "cookie"):
        return String("")
    var v = _hget(hs, "cookie")
    var start = 0
    var n = v.byte_length()
    while start <= n:
        var e = _find(v, ";", start)
        if e < 0:
            e = n
        var chunk = _slice(v, start, e)
        var eq = _find(chunk, "=", 0)
        var key = _strip(_slice(chunk, 0, eq)) if eq >= 0 else String("")
        var val = _strip(_slice(chunk, eq + 1, chunk.byte_length())) if eq >= 0 else _strip(chunk)
        if key == name:
            found = True
            out = val
        start = e + 1
    if not want:
        return String("1") if found else String("")
    return out


def _chas(hs: String, name: String) -> Bool:
    return _cookie(hs, name, False) == "1"


def _cget(hs: String, name: String) -> String:
    return _cookie(hs, name, True)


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
    # scan bytes, cut only at ASCII escapes, so multi-byte UTF-8 characters are never split
    var b = s.as_bytes()
    var out = String("\"")
    var start = 0
    for i in range(len(b)):
        var c = Int(b[i])
        if c == 34 or c == 92 or c < 32:
            out += String(s[byte=start:i])
            if c == 34:
                out += "\\\""
            elif c == 92:
                out += "\\\\"
            elif c == 10:
                out += "\\n"
            elif c == 9:
                out += "\\t"
            elif c == 13:
                out += "\\r"
            elif c == 8:
                out += "\\b"
            elif c == 12:
                out += "\\f"
            else:
                # other control characters as \u00XX with lowercase hex, like Python's json
                var hx = "0123456789abcdef"
                out += "\\u00" + String(hx[byte=c // 16:c // 16 + 1]) + String(hx[byte=c % 16:c % 16 + 1])
            start = i + 1
    out += String(s[byte=start:len(b)])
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


def _jlb(xs: List[Bool]) -> String:
    var out = String("[")
    for i in range(len(xs)):
        if i > 0:
            out += ","
        out += _jb(xs[i])
    return out + "]"


def _jf(x: Float64) raises -> String:
    """A float in JSON: Python's repr; inf/nan cannot be rendered (FastAPI answers 500)."""
    if x != x or x > 1.7976931348623157e308 or x < -1.7976931348623157e308:
        raise Error("!500")
    return String(x)


def _jlf(xs: List[Float64]) raises -> String:
    # Float64 prints like Python's repr, which is also what json.dumps writes
    var out = String("[")
    for i in range(len(xs)):
        if i > 0:
            out += ","
        out += _jf(xs[i])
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
    if t == "rawjson":  # exc.detail inside an HTTPException handler: already JSON text
        return text
    if t == "float":
        return "_jf(%s)" % text
    if t == "int":
        return "String(%s)" % text
    if t == "str":
        return "_js(%s)" % text
    if t == "bool":
        return "_jb(%s)" % text
    if t == "list[int]":
        return "_jli(%s)" % text
    if t == "list[float]":
        return "_jlf(%s)" % text
    if t == "list[bool]":
        return "_jlb(%s)" % text
    if t == "list[str]":
        return "_jls(%s)" % text
    raise Unsupported("JSON of %s" % t)


BODY_HELPERS = r'''
def _jc(s: String, i0: Int, mut out: List[String]) raises -> Int:
    """Validate the JSON value at i0 and append it to out[0] as Python's json.dumps would write it back
    (compact, no ASCII escaping); non-finite numbers become chr(1). Returns the end, or -1 when malformed."""
    var b = s.as_bytes()
    var n = len(b)
    var i = _jskip(s, i0)
    if i >= n:
        return -1
    var c = Int(b[i])
    if c == 34:
        var e = _jend(s, i)
        if e < 0:
            return -1
        out[0] += _js(_junq(_slice(s, i, e)))
        return e
    if c == 123 or c == 91:
        var close = 125 if c == 123 else 93
        out[0] += "{" if c == 123 else "["
        i = _jskip(s, i + 1)
        if i < n and Int(b[i]) == close:
            out[0] += "}" if c == 123 else "]"
            return i + 1
        # an object keeps each key at its first position with its last value (as a Python dict)
        var keys = List[String]()
        var vals = List[String]()
        var first = True
        while True:
            var key = String("")
            if c == 91:
                if not first:
                    out[0] += ","
                first = False
            if c == 123:
                i = _jskip(s, i)
                if i >= n or Int(b[i]) != 34:
                    return -1
                var ke = _jend(s, i)
                if ke < 0:
                    return -1
                key = _js(_junq(_slice(s, i, ke)))
                i = _jskip(s, ke)
                if i >= n or Int(b[i]) != 58:
                    return -1
                i += 1
            if c == 123:
                var tmp = List[String]()
                tmp.append(String(""))
                i = _jc(s, i, tmp)
                if i < 0:
                    return -1
                var at = -1
                for x in range(len(keys)):
                    if keys[x] == key:
                        at = x
                if at < 0:
                    keys.append(key)
                    vals.append(tmp[0])
                else:
                    vals[at] = tmp[0]
            else:
                i = _jc(s, i, out)
                if i < 0:
                    return -1
            i = _jskip(s, i)
            if i < n and Int(b[i]) == 44:
                i += 1
                continue
            if i < n and Int(b[i]) == close:
                for x in range(len(keys)):
                    if x > 0:
                        out[0] += ","
                    out[0] += keys[x] + ":" + vals[x]
                out[0] += "}" if c == 123 else "]"
                return i + 1
            return -1
    var e = i
    while e < n:
        var d = Int(b[e])
        if d == 44 or d == 125 or d == 93 or d == 58 or d == 32 or d == 9 or d == 10 or d == 13:
            break
        e += 1
    var tok = _slice(s, i, e)
    if tok == "true" or tok == "false" or tok == "null":
        out[0] += tok
    elif tok == "Infinity" or tok == "-Infinity" or tok == "NaN":
        out[0] += chr(1)
    elif _is_num(tok):
        if _find(tok, ".", 0) >= 0 or _find(tok, "e", 0) >= 0 or _find(tok, "E", 0) >= 0:
            var f = atof(tok)
            if f != f or f > 1.7976931348623157e308 or f < -1.7976931348623157e308:
                out[0] += chr(1)
            else:
                out[0] += String(f)
        else:
            out[0] += String("0") if tok == "-0" else tok
    else:
        return -1
    return e


def _jcanon(s: String) raises -> String:
    """`s` as FastAPI writes a parsed JSON value back (error inputs), or "!invalid"."""
    var out = List[String]()
    out.append(String(""))
    var e = _jc(s, 0, out)
    if e < 0 or _jskip(s, e) != s.byte_length():
        return String("!invalid")
    return out[0]


def _nobom(s: String) -> String:
    var b = s.as_bytes()
    if len(b) >= 3 and Int(b[0]) == 239 and Int(b[1]) == 187 and Int(b[2]) == 191:
        return String(s[byte=3:len(b)])
    return s


def _jval(s: String, i: Int, mut err: List[String]) -> Int:
    """Scan one value as Python's json does: end index, or -1 with err[0] set, or -2 when no value starts at i."""
    var b = s.as_bytes()
    var n = len(b)
    if i >= n:
        return -2
    var c = Int(b[i])
    if c == 34:
        return _jstr(s, i, err)
    if c == 123 or c == 91:
        var close = 125 if c == 123 else 93
        var j = _jskip(s, i + 1)
        if j < n and Int(b[j]) == close:
            return j + 1
        while True:
            if c == 123:
                if j >= n or Int(b[j]) != 34:
                    return _jfail(s, j, "Expecting property name enclosed in double quotes", err)
                j = _jstr(s, j, err)
                if j < 0:
                    return -1
                j = _jskip(s, j)
                if j >= n or Int(b[j]) != 58:
                    return _jfail(s, j, "Expecting ':' delimiter", err)
                j = _jskip(s, j + 1)
            var e = _jval(s, j, err)
            if e == -2:
                return _jfail(s, j, "Expecting value", err)
            if e < 0:
                return -1
            j = _jskip(s, e)
            if j < n and Int(b[j]) == close:
                return j + 1
            if j >= n or Int(b[j]) != 44:
                return _jfail(s, j, "Expecting ',' delimiter", err)
            j = _jskip(s, j + 1)
    for word in ["null", "true", "false", "NaN", "Infinity", "-Infinity"]:
        var w = word.as_bytes()
        var m = 0
        while m < len(w) and i + m < n and b[i + m] == w[m]:
            m += 1
        if m == len(w):
            return i + m
    var e = i + 1 if c == 45 else i
    if e >= n or Int(b[e]) < 48 or Int(b[e]) > 57:
        return -2
    if Int(b[e]) == 48:
        e += 1
    else:
        e = _jdigits(s, e)
    if e + 1 < n and Int(b[e]) == 46 and _jdigits(s, e + 1) > e + 1:
        e = _jdigits(s, e + 1)
    if e + 1 < n and (Int(b[e]) == 101 or Int(b[e]) == 69):
        var k = e + 2 if Int(b[e + 1]) == 43 or Int(b[e + 1]) == 45 else e + 1
        if _jdigits(s, k) > k:
            e = _jdigits(s, k)
    return e


def _jdigits(s: String, i0: Int) -> Int:
    var b = s.as_bytes()
    var i = i0
    while i < len(b) and Int(b[i]) >= 48 and Int(b[i]) <= 57:
        i += 1
    return i


def _jfail(s: String, at: Int, msg: String, mut err: List[String]) -> Int:
    """Record "POS MSG"; POS counts characters, not bytes."""
    var b = s.as_bytes()
    var pos = 0
    for k in range(min(at, len(b))):
        if Int(b[k]) < 128 or Int(b[k]) >= 192:
            pos += 1
    err[0] = String(pos) + " " + msg
    return -1


def _jstr(s: String, i0: Int, mut err: List[String]) -> Int:
    var b = s.as_bytes()
    var n = len(b)
    var i = i0 + 1
    while i < n:
        var c = Int(b[i])
        if c == 34:
            return i + 1
        if c < 32:
            return _jfail(s, i, "Invalid control character at", err)
        if c != 92:
            i += 1
            continue
        if i + 1 >= n:
            break
        var e = Int(b[i + 1])
        if e == 117:
            if i + 6 >= n or _hex4(s, i + 2) < 0:
                return _jfail(s, i + 1, "Invalid \\uXXXX escape", err)
            i += 6
            continue
        if e != 34 and e != 92 and e != 47 and e != 98 and e != 102 and e != 110 and e != 114 and e != 116:
            return _jfail(s, i, "Invalid \\escape", err)
        i += 2
    return _jfail(s, i0, "Unterminated string starting at", err)


def _jerr(s: String) -> String:
    """"" when `s` is JSON that Python's json accepts, else "POS MSG" of its JSONDecodeError."""
    var err = List[String]()
    err.append(String(""))
    var i = _jskip(s, 0)
    var e = _jval(s, i, err)
    if e == -2:
        _ = _jfail(s, i, "Expecting value", err)
    elif e >= 0 and _jskip(s, e) != s.byte_length():
        _ = _jfail(s, _jskip(s, e), "Extra data", err)
    return err[0]


def _jerrs(je: String) raises -> String:
    var sp = _find(je, " ", 0)
    var msg = _slice(je, sp + 1, je.byte_length())
    var out = String("[{\"type\":\"json_invalid\",\"loc\":[\"body\",") + _slice(je, 0, sp)
    out += "],\"msg\":\"JSON decode error\",\"input\":{},\"ctx\":{\"error\":"
    # the messages hold no quotes; only the backslashes need escaping
    out += "\"" + msg.replace("\\", "\\\\") + "\"}}]"
    return out


def _jbad(je: String) raises -> String:
    return String("422 {\"detail\":") + _jerrs(je) + "}"


def _jisobj(raw: String) -> Bool:
    return raw.byte_length() > 0 and _slice(raw, 0, 1) == "{"


def _berr(typ: String, loc: String, msg: String, inp: String) raises -> String:
    """One pydantic error object; an inf/nan input cannot be rendered, so FastAPI answers 500."""
    if _find(inp, chr(1), 0) >= 0:
        raise Error("!500")
    return String("{\"type\":\"") + typ + "\",\"loc\":" + loc + ",\"msg\":\"" + msg + "\",\"input\":" + inp + "}"


def _bshape(raw: String) -> String:
    var c = _slice(raw, 0, 1)
    if c == "n" or c == "[" or c == "{":
        return String("type")
    if c == "\"":
        return String("str")
    return String("num")


def _bint(raw: String, loc: String) raises -> String:
    if _lax_num(raw, True) != "!bad":
        return String("")
    var k = _bshape(raw)
    if k == "type":
        return _berr("int_type", loc, "Input should be a valid integer", _jcanon(raw))
    if k == "str":
        return _berr("int_parsing", loc, "Input should be a valid integer, unable to parse string as an integer", _jcanon(raw))
    if raw == "NaN" or raw == "Infinity" or raw == "-Infinity":
        return _berr("finite_number", loc, "Input should be a finite number", _jcanon(raw))
    if _is_num(raw):
        var f = atof(raw)
        if f - f != 0.0:
            return _berr("finite_number", loc, "Input should be a finite number", _jcanon(raw))
        if f >= 9223372036854775808.0 or f <= -9223372036854775808.0:
            return _berr("int_parsing_size", loc, "Unable to parse input string as an integer, exceeded maximum size", _jcanon(raw))
    return _berr("int_from_float", loc, "Input should be a valid integer, got a number with a fractional part", _jcanon(raw))


def _bfloat(raw: String, loc: String) raises -> String:
    if _lax_num(raw, False) != "!bad":
        return String("")
    if _bshape(raw) == "type":
        return _berr("float_type", loc, "Input should be a valid number", _jcanon(raw))
    return _berr("float_parsing", loc, "Input should be a valid number, unable to parse string as a number", _jcanon(raw))


def _bstr(raw: String, loc: String) raises -> String:
    if _jisstr(raw):
        return String("")
    return _berr("string_type", loc, "Input should be a valid string", _jcanon(raw))


def _bbool(raw: String, loc: String) raises -> String:
    if _lax_bool(raw) != "!bad":
        return String("")
    var k = _bshape(raw)
    if k == "num" and _is_num(raw) and not _is_int(raw):
        # a number with a fractional part is not even tried as a boolean
        var f = atof(raw)
        if f != f or f > 9007199254740992.0 or f < -9007199254740992.0 or f != Float64(Int(f)):
            k = String("type")
    if k == "type":
        return _berr("bool_type", loc, "Input should be a valid boolean", _jcanon(raw))
    return _berr("bool_parsing", loc, "Input should be a valid boolean, unable to interpret input", _jcanon(raw))


def _blist(raw: String, loc: String) raises -> String:
    if _slice(raw, 0, 1) == "[":
        return String("")
    return _berr("list_type", loc, "Input should be a valid list", _jcanon(raw))


def _jskip(s: String, i0: Int) -> Int:
    var b = s.as_bytes()
    var i = i0
    while i < len(b) and (Int(b[i]) == 32 or Int(b[i]) == 9 or Int(b[i]) == 10 or Int(b[i]) == 13):
        i += 1
    return i


def _jend(s: String, i0: Int) -> Int:
    """End (exclusive) of the JSON value starting at i0, or -1 when it is malformed."""
    var b = s.as_bytes()
    var n = len(b)
    if i0 >= n:
        return -1
    var c = Int(b[i0])
    if c == 34:
        var i = i0 + 1
        while i < n:
            if Int(b[i]) == 92:
                # strict JSON escapes only: \" \\ \/ \b \f \n \r \t \uXXXX
                if i + 1 >= n:
                    return -1
                var e = Int(b[i + 1])
                if e == 117:
                    if _hex4(s, i + 2) < 0:
                        return -1
                    i += 6
                    continue
                if e != 34 and e != 92 and e != 47 and e != 98 and e != 102 and e != 110 and e != 114 and e != 116:
                    return -1
                i += 2
                continue
            if Int(b[i]) == 34:
                return i + 1
            if Int(b[i]) < 32:
                return -1  # raw control characters are not allowed inside JSON strings
            i += 1
        return -1
    if c == 123 or c == 91:
        var depth = 0
        var i = i0
        while i < n:
            var d = Int(b[i])
            if d == 34:
                var e = _jend(s, i)
                if e < 0:
                    return -1
                i = e
                continue
            if d == 123 or d == 91:
                depth += 1
            elif d == 125 or d == 93:
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1
        return -1
    var i = i0
    while i < n:
        var d = Int(b[i])
        if d == 44 or d == 125 or d == 93 or d == 32 or d == 9 or d == 10 or d == 13:
            break
        i += 1
    if i == i0:
        return -1
    return i


def _jfield(s: String, key: String) -> String:
    """Raw JSON text of `key` in the top-level object `s`; "!missing" or "!invalid" otherwise (last duplicate wins)."""
    var b = s.as_bytes()
    var n = len(b)
    var found = String("!missing")
    var i = _jskip(s, 0)
    if i >= n or Int(b[i]) != 123:
        return String("!invalid")
    i = _jskip(s, i + 1)
    if i < n and Int(b[i]) == 125:
        i = _jskip(s, i + 1)
        return found if i == n else String("!invalid")
    while True:
        if i >= n or Int(b[i]) != 34:
            return String("!invalid")
        var e = _jend(s, i)
        if e < 0:
            return String("!invalid")
        var k = String(s[byte=i:e])
        i = _jskip(s, e)
        if i >= n or Int(b[i]) != 58:
            return String("!invalid")
        i = _jskip(s, i + 1)
        e = _jend(s, i)
        if e < 0:
            return String("!invalid")
        var same = k == "\"" + key + "\""
        if not same and k.find("\\") >= 0:
            try:
                same = _junq(k) == key
            except:
                pass
        if same:
            found = String(s[byte=i:e])
        i = _jskip(s, e)
        if i < n and Int(b[i]) == 44:
            i = _jskip(s, i + 1)
            continue
        if i < n and Int(b[i]) == 125:
            i = _jskip(s, i + 1)
            break
        return String("!invalid")
    if i != n:
        return String("!invalid")
    return found


def _is_num(s: String) -> Bool:
    """JSON number grammar: -?digits(.digits)?([eE][+-]?digits)?"""
    var b = s.as_bytes()
    var n = len(b)
    var i = 0
    if i < n and Int(b[i]) == 45:
        i += 1
    var d0 = i
    while i < n and Int(b[i]) >= 48 and Int(b[i]) <= 57:
        i += 1
    if i == d0:
        return False
    if i < n and Int(b[i]) == 46:
        i += 1
        var f0 = i
        while i < n and Int(b[i]) >= 48 and Int(b[i]) <= 57:
            i += 1
        if i == f0:
            return False
    if i < n and (Int(b[i]) == 101 or Int(b[i]) == 69):
        i += 1
        if i < n and (Int(b[i]) == 43 or Int(b[i]) == 45):
            i += 1
        var e0 = i
        while i < n and Int(b[i]) >= 48 and Int(b[i]) <= 57:
            i += 1
        if i == e0:
            return False
    return i == n


def _lax_num(raw: String, want_int: Bool) raises -> String:
    """pydantic lax-mode number: the normalized digits, or "!bad"."""
    if raw == "true":
        return String("1")
    if raw == "false":
        return String("0")
    if _jisstr(raw):
        return _lax_text(_junq(raw), want_int)
    if not want_int and (raw == "Infinity" or raw == "-Infinity" or raw == "NaN"):
        return String("nan") if raw == "NaN" else (String("-inf") if raw == "-Infinity" else String("inf"))
    return _lax_fin(raw, want_int)


def _lax_text(t: String, want_int: Bool) raises -> String:
    """pydantic lax-mode number from a string (a quoted JSON value, or a path/query parameter)."""
    var b = t.as_bytes()
    var a = 0
    var z = len(b)
    while a < z and (Int(b[a]) == 32 or Int(b[a]) == 9 or Int(b[a]) == 10 or Int(b[a]) == 13):
        a += 1
    while z > a and (Int(b[z - 1]) == 32 or Int(b[z - 1]) == 9 or Int(b[z - 1]) == 10 or Int(b[z - 1]) == 13):
        z -= 1
    if not want_int:
        var w = String("")
        for k in range(a, z):
            var c = Int(b[k])
            if c >= 128:
                break
            if c != 95:
                w += chr(c + 32) if c >= 65 and c <= 90 else chr(c)
        var neg = w.startswith("-")
        if w.startswith("-") or w.startswith("+"):
            w = _slice(w, 1, w.byte_length())
        if w == "inf" or w == "infinity":
            return String("-inf") if neg else String("inf")
        if w == "nan":
            return String("nan")
    # an underscore is allowed only between two digits (as in Python's int()/float())
    var u = String("")
    for k in range(a, z):
        var c = Int(b[k])
        if c >= 128:
            return String("!bad")
        if c == 95:
            if want_int and u.find(".") >= 0:
                return String("!bad")
            if k == a or k + 1 >= z or Int(b[k - 1]) < 48 or Int(b[k - 1]) > 57 or Int(b[k + 1]) < 48 or Int(b[k + 1]) > 57:
                return String("!bad")
            continue
        u += String(t[byte=k:k + 1])
    if want_int:
        return _int_text(u)
    var v = _pynorm(u)
    if v == "!bad":
        return v
    return _lax_fin(v, want_int)


def _int_text(u: String) -> String:
    """pydantic int from a string: [+-]digits[.000], no exponent; exact beyond 2^53. "!bad" otherwise."""
    var b = u.as_bytes()
    var n = len(b)
    var i = 0
    var neg = False
    if i < n and (Int(b[i]) == 43 or Int(b[i]) == 45):
        neg = Int(b[i]) == 45
        i += 1
    var d0 = i
    var ip = String("")
    while i < n and Int(b[i]) >= 48 and Int(b[i]) <= 57:
        if Int(b[i]) != 48 or ip.byte_length() > 0:
            ip += String(u[byte=i:i + 1])
        i += 1
    if i == d0:
        return String("!bad")
    if i < n and Int(b[i]) == 46:
        i += 1
        var f0 = i
        while i < n and Int(b[i]) == 48:
            i += 1
        if i == f0:
            return String("!bad")
    if i != n:
        return String("!bad")
    if ip.byte_length() == 0:
        return String("0")
    return (String("-") if neg else String("")) + ip


def _pynorm(u: String) -> String:
    """Python float()/int() spelling ([+-], `.5`, `1.`) rewritten in the JSON number grammar, or "!bad"."""
    var b = u.as_bytes()
    var n = len(b)
    var i = 0
    var out = String("")
    if i < n and (Int(b[i]) == 43 or Int(b[i]) == 45):
        if Int(b[i]) == 45:
            out += "-"
        i += 1
    var ip = String("")
    while i < n and Int(b[i]) >= 48 and Int(b[i]) <= 57:
        ip += String(u[byte=i:i + 1])
        i += 1
    var fp = String("")
    var dot = False
    if i < n and Int(b[i]) == 46:
        dot = True
        i += 1
        while i < n and Int(b[i]) >= 48 and Int(b[i]) <= 57:
            fp += String(u[byte=i:i + 1])
            i += 1
    if ip.byte_length() == 0 and fp.byte_length() == 0:
        return String("!bad")
    out += ip if ip.byte_length() > 0 else String("0")
    if dot:
        out += "." + (fp if fp.byte_length() > 0 else String("0"))
    if i < n and (Int(b[i]) == 101 or Int(b[i]) == 69):
        out += "e"
        i += 1
        if i < n and (Int(b[i]) == 43 or Int(b[i]) == 45):
            out += String(u[byte=i:i + 1])
            i += 1
        var e0 = i
        while i < n and Int(b[i]) >= 48 and Int(b[i]) <= 57:
            out += String(u[byte=i:i + 1])
            i += 1
        if i == e0:
            return String("!bad")
    if i != n:
        return String("!bad")
    return out


def _lax_fin(u: String, want_int: Bool) raises -> String:
    if not _is_num(u):
        return String("!bad")
    if not want_int or _is_int(u):
        return u
    var f = atof(u)
    if f != f or f >= 9223372036854775808.0 or f <= -9223372036854775808.0 or f != Float64(Int(f)):
        return String("!bad")
    return String(Int(f))


def _jitems(s: String) -> List[String]:
    """Raw items of the JSON array `s`, or ["!invalid"] when `s` is not a well-formed array."""
    var out = List[String]()
    var bad = List[String]()
    bad.append(String("!invalid"))
    var b = s.as_bytes()
    var n = len(b)
    var i = _jskip(s, 0)
    if i >= n or Int(b[i]) != 91:
        return bad^
    i = _jskip(s, i + 1)
    if i < n and Int(b[i]) == 93:
        i = _jskip(s, i + 1)
        if i == n:
            return out^
        return bad^
    while True:
        var e = _jend(s, i)
        if e < 0:
            return bad^
        out.append(String(s[byte=i:e]))
        i = _jskip(s, e)
        if i < n and Int(b[i]) == 44:
            i = _jskip(s, i + 1)
            continue
        if i < n and Int(b[i]) == 93:
            i = _jskip(s, i + 1)
            break
        return bad^
    if i != n:
        return bad^
    return out^


def _lax_bool(raw: String) raises -> String:
    # pydantic lax mode (measured): true/false, the numbers 0 and 1 (also 1.0, 1e0, -0), and the strings
    # 0/1/off/on/f/t/false/true/n/y/no/yes in any case; anything else is a validation error
    if raw == "true" or raw == "false":
        return String("1") if raw == "true" else String("0")
    if _is_num(raw):
        var f = atof(raw)
        if f == 1.0:
            return String("1")
        if f == 0.0:
            return String("0")
        return String("!bad")
    if not _jisstr(raw):
        return String("!bad")
    return _lax_btext(_junq(raw))


def _lax_btext(t: String) -> String:
    var w = t.lower()
    if w == "1" or w == "on" or w == "t" or w == "true" or w == "y" or w == "yes":
        return String("1")
    if w == "0" or w == "off" or w == "f" or w == "false" or w == "n" or w == "no":
        return String("0")
    return String("!bad")


def _jisstr(raw: String) -> Bool:
    return raw.byte_length() >= 2 and _slice(raw, 0, 1) == "\""


def _junq(raw: String) raises -> String:
    """JSON string literal -> text (handles the escapes for quote, backslash, slash, n and t)."""
    var b = raw.as_bytes()
    var out = String("")
    var i = 1
    var n = raw.byte_length() - 1
    while i < n:
        var j = i
        while j < n and Int(b[j]) != 92:
            j += 1
        out += String(raw[byte=i:j])
        if j >= n:
            break
        var c = _slice(raw, j + 1, j + 2)
        if c == "u":
            # \uXXXX, joining a surrogate pair into one code point (validated by _jend)
            var cp = _hex4(raw, j + 2)
            i = j + 6
            if cp >= 0xD800 and cp <= 0xDBFF and i + 6 <= n and _slice(raw, i, i + 2) == "\\u":
                var lo = _hex4(raw, i + 2)
                if lo >= 0xDC00 and lo <= 0xDFFF:
                    cp = 0x10000 + (cp - 0xD800) * 1024 + (lo - 0xDC00)
                    i += 6
            if cp >= 0xD800 and cp <= 0xDFFF:
                raise Error("lone surrogate in JSON string")
            out += chr(cp)
            continue
        if c == "n":
            out += "\n"
        elif c == "t":
            out += "\t"
        elif c == "r":
            out += "\r"
        elif c == "b":
            out += chr(8)
        elif c == "f":
            out += chr(12)
        else:
            out += c
        i = j + 2
    return out


def _hex4(s: String, at: Int) -> Int:
    """Value of 4 hex digits at byte offset `at`, or -1."""
    var b = s.as_bytes()
    if at + 4 > len(b):
        return -1
    var v = 0
    for k in range(4):
        var c = Int(b[at + k])
        var d = -1
        if c >= 48 and c <= 57:
            d = c - 48
        elif c >= 97 and c <= 102:
            d = c - 87
        elif c >= 65 and c <= 70:
            d = c - 55
        if d < 0:
            return -1
        v = v * 16 + d
    return v
'''


class RouteConv(Conv):
    """Handler bodies: `return <dict/str/int>` becomes the JSON text with a status prefix."""

    in_handler = False
    body_vars = {}  # handler parameter bound to a BaseModel -> {field: type}

    def expr(self, n, env, want=None):
        if isinstance(n, ast.Attribute):
            attrs, base = [], n
            while isinstance(base, ast.Attribute):
                attrs.insert(0, base.attr)
                base = base.value
            if isinstance(base, ast.Name) and base.id in self.body_vars:
                fields = self.body_vars[base.id]
                key = "__".join(attrs)
                if key in fields:
                    if fields[key] not in SCALAR and getattr(self, "copying", False):
                        raise Unsupported("aliasing %s.%s (write list(...) to copy)" % (base.id, ".".join(attrs)))
                    return "%s__%s" % (base.id, key), fields[key]
                if any(f.startswith(key + "__") for f in fields):
                    raise Unsupported("nested model %s.%s used as a whole (only its fields)" % (base.id, ".".join(attrs)))
                raise Unsupported("unknown field %s.%s" % (base.id, ".".join(attrs)))
        if isinstance(n, ast.Name) and n.id in self.body_vars:
            raise Unsupported("model object %s used as a whole (only its fields)" % n.id)
        return super().expr(n, env, want)

    def json_value(self, v, env):
        if isinstance(v, ast.Dict):
            parts = []
            for k, val in zip(v.keys, v.values):
                if not (isinstance(k, ast.Constant) and isinstance(k.value, str)):
                    raise Unsupported("non-string JSON key")
                txt, t = self.expr(val, env)
                parts.append('String(%s) + %s' % (q(('"%s":' % k.value)), json_of(txt, t)))
            body = ' + String(",") + '.join(parts) if parts else 'String("")'
            return 'String("{") + %s + String("}")' % body
        txt, t = self.expr(v, env)
        return json_of(txt, t)

    def http_exc(self, s, env):
        kw = {k.arg: k.value for k in s.exc.keywords}
        args = list(s.exc.args)
        code = kw.get("status_code", args[0] if args else None)
        detail = kw.get("detail", args[1] if len(args) > 1 else None)
        if not (isinstance(code, ast.Constant) and isinstance(code.value, int)):
            raise Unsupported("HTTPException status must be a literal int")
        if detail is None:
            raise Unsupported("HTTPException without detail")
        txt, t = self.expr(detail, env)
        if getattr(self, "http_h", None):
            # an overridden HTTPException handler builds the response from status_code and the detail's JSON
            return "x_%s(%d, %s)" % (self.http_h, code.value, json_of(txt, t))
        return 'String("%d {\\"detail\\":") + %s + String("}")' % (code.value, json_of(txt, t))

    def stmt(self, s, env, ind):
        excs = getattr(self, "excs", {})
        if isinstance(s, ast.Try) and (excs or getattr(self, "has_deps", False)):
            # `except Exception` would also catch the markers used for HTTPException and custom exceptions
            raise Unsupported("try/except in an app with dependencies or exception handlers")
        if isinstance(s, ast.Raise) and isinstance(s.exc, ast.Call) and isinstance(s.exc.func, ast.Name) \
                and s.exc.func.id in excs:
            e = s.exc
            info = getattr(self, "excfields", {}).get(e.func.id)
            if info:
                # bind the arguments to the __init__ parameters, then build the message and the field values
                names = [x for x, _t in info["params"]]
                given = dict(zip(names, e.args))
                for k in e.keywords:
                    if k.arg not in names or k.arg in given:
                        raise Unsupported("raise %s: argument %s" % (e.func.id, k.arg))
                    given[k.arg] = k.value
                if len(e.args) > len(names) or set(given) != set(names):
                    raise Unsupported("raise %s: every __init__ parameter must be given" % e.func.id)
                env2 = dict(env)
                ren = {}
                ptype = dict(info["params"])
                order = names[:len(e.args)] + [k.arg for k in e.keywords]  # Python evaluates in source order
                for x in order:
                    t = ptype[x]
                    v, tv = self.expr(given[x], env)
                    if tv != t:
                        raise Unsupported("raise %s: %s must be %s" % (e.func.id, x, t))
                    self.xn = getattr(self, "xn", 0) + 1
                    tmp = "_xa%d" % self.xn
                    self.emit(ind, "var %s = %s" % (tmp, v))
                    env2[tmp] = t
                    ren[x] = tmp

                class Ren(ast.NodeTransformer):
                    def visit_Name(self, n):
                        return ast.Name(id=ren[n.id], ctx=ast.Load()) if n.id in ren else n
                m, tm = self.expr(Ren().visit(copy.deepcopy(info["msg"])), env2)
                if tm != "str":
                    raise Unsupported("exception %s: super().__init__ message must be a str" % e.func.id)
                parts = [m] + ["String(%s)" % ren[pn] for _f, pn, _t in info["fields"]]
                self.emit(ind, 'raise Error(String("!exc %s ") + %s)' % (e.func.id, " + String(chr(31)) + ".join(parts)))
                return
            if e.keywords or len(e.args) > 1:
                raise Unsupported("raise %s with several arguments" % e.func.id)
            m = 'String("")'
            if e.args:
                m, t = self.expr(e.args[0], env)
                if t != "str":
                    raise Unsupported("raise %s: the message must be a str" % e.func.id)
            # str(exc) is the message; the router hands it to the matching @app.exception_handler
            self.emit(ind, 'raise Error(String("!exc %s ") + %s)' % (e.func.id, m))
            return
        if isinstance(s, ast.Return) and getattr(self, "in_exc_handler", False):
            v = s.value
            kw = {k.arg: k.value for k in v.keywords} if isinstance(v, ast.Call) else {}
            if not (isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "JSONResponse"
                    and not v.args and set(kw) == {"status_code", "content"}):
                raise Unsupported("exception handler must return JSONResponse(status_code=..., content=...)")
            ctxt, ct = self.expr(kw["status_code"], env)
            if ct != "int":
                raise Unsupported("exception handler status_code must be an int")
            self.emit(ind, "return String(%s) + String(\" \") + %s" % (ctxt, self.json_value(kw["content"], env)))
            return
        if (getattr(self, "in_dep", False) or (self.in_handler and getattr(self, "raise_http", False))) \
                and isinstance(s, ast.Raise) and isinstance(s.exc, ast.Call) \
                and isinstance(s.exc.func, ast.Name) and s.exc.func.id == "HTTPException":
            # a dependency stops the request: the router turns this marker back into the response
            self.emit(ind, 'raise Error(String("!http ") + %s)' % self.http_exc(s, env))
            return
        if not self.in_handler:
            return super().stmt(s, env, ind)
        if isinstance(s, ast.Return) and s.value is not None:
            self.emit(ind, 'return String("200 ") + %s' % self.json_value(s.value, env))
            return
        if isinstance(s, ast.Raise) and isinstance(s.exc, ast.Call) and isinstance(s.exc.func, ast.Name) \
                and s.exc.func.id == "HTTPException":
            self.emit(ind, "return " + self.http_exc(s, env))
            return
        if isinstance(s, ast.Return):
            raise Unsupported("handler returning None")
        return super().stmt(s, env, ind)


def source_of(d, t, where):
    """`Header()`/`Cookie()` defaults: (kind, default constant or None); plain defaults: (None, d)."""
    if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id in ("Header", "Cookie"):
        kw = {k.arg: k.value for k in d.keywords}
        if set(kw) - {"default"} or len(d.args) > 1 or (d.args and kw):
            raise Unsupported("%s options in %s (only a default)" % (d.func.id, where))
        dv = d.args[0] if d.args else kw.get("default")
        if isinstance(dv, ast.Constant) and dv.value is Ellipsis:
            dv = None
        if dv is not None and not (isinstance(dv, ast.Constant) and type(dv.value).__name__ == t):
            raise Unsupported("default of %s (a %s constant; None/Optional is not supported)" % (where, t))
        return d.func.id.lower(), dv
    if d is not None and not (isinstance(d, ast.Constant) and type(d.value).__name__ == t):
        raise Unsupported("default of %s" % where)
    return None, d


CLEANUP_NAMES = {"print", "str", "len", "int", "float", "abs", "min", "max", "round", "True", "False", "None"}


LOC_ORDER = {"path": 0, "query": 1, "header": 2, "cookie": 3}
ERR = {"int": ("int_parsing", "Input should be a valid integer, unable to parse string as an integer"),
       "float": ("float_parsing", "Input should be a valid number, unable to parse string as a number"),
       "bool": ("bool_parsing", "Input should be a valid boolean, unable to interpret input")}


def err_json(kind, key, typ, msg, inp):
    """Mojo expression of one FastAPI/pydantic error object (`inp`: Mojo text of the input, None for null)."""
    head = '{"type":"%s","loc":["%s","%s"],"msg":"%s","input":' % (typ, kind, key, msg)
    return "String(%s) + %s + String(\"}\")" % (q(head), "_js(%s)" % inp if inp else 'String("null")')


def scalar_arg_err(conv, name, var, t, kind, d, segs, extra):
    """Errors mode: like scalar_arg, but every validation error is appended to `errs` as FastAPI's JSON object."""
    has, get, src_s, key = {"query": ("_qhas", "_qget", "qs", name),
                            "header": ("_hhas", "_hget", "headers", name.replace("_", "-").lower()),
                            "cookie": ("_chas", "_cget", "headers", name)}.get(kind, (None, None, None, None))
    req = kind != "path" and d is None
    if kind == "path":
        key = name
        src = "_pct(segs[%d], False)" % segs.index("{%s}" % name)
    elif d is None:
        src = "(%s(%s, %s) if %s(%s, %s) else String(\"\"))" % (get, src_s, q(key), has, src_s, q(key))
    else:
        dv = {"int": str, "float": repr, "bool": lambda v: "true" if v else "false"}.get(t, lambda v: v)(d.value)
        src = "(%s(%s, %s) if %s(%s, %s) else String(%s))" % (get, src_s, q(key), has, src_s, q(key), q(dv))
    conv.emit(3, "var a_%s = %s" % (var, src))
    if req:
        conv.emit(3, "var h_%s = %s(%s, %s)" % (var, has, src_s, q(key)))
        conv.emit(3, "if not h_%s:" % var)
        conv.emit(4, "errs.append(%s)" % err_json(kind, key, "missing", "Field required", None))
        if extra:
            conv.emit(4, extra)
    if t not in ERR:
        return "a_%s" % var
    if t == "bool":
        conv.emit(3, "var n_%s = _lax_btext(a_%s)" % (var, var))
    else:
        conv.emit(3, "var n_%s = _lax_text(a_%s, %s)" % (var, var, "True" if t == "int" else "False"))
    conv.emit(3, "if %sn_%s == \"!bad\":" % ("h_%s and " % var if req else "", var))
    conv.emit(4, "errs.append(%s)" % err_json(kind, key, ERR[t][0], ERR[t][1], "a_%s" % var))
    if extra:
        conv.emit(4, extra)
    if t == "bool":
        return "n_%s == \"1\"" % var
    return "%s(n_%s)" % ("atol" if t == "int" else "atof", var)


def scalar_arg(conv, name, var, t, kind, d, segs, fail):
    """Emit the parsing of one path/query parameter; on a validation error run `fail`. Returns the argument text."""
    # where the value comes from: query string, request headers (FastAPI: `x_token` -> `x-token`, any case) or cookies
    has, get, src_s, key = {"query": ("_qhas", "_qget", "qs", name),
                            "header": ("_hhas", "_hget", "headers", name.replace("_", "-").lower()),
                            "cookie": ("_chas", "_cget", "headers", name)}.get(kind, (None, None, None, None))
    if kind == "path":
        src = "_pct(segs[%d], False)" % segs.index("{%s}" % name)
    elif d is None:
        conv.emit(3, "if not %s(%s, %s):" % (has, src_s, q(key)))
        conv.emit(4, fail)
        src = "%s(%s, %s)" % (get, src_s, q(key))
    else:
        dv = {"int": str, "float": repr, "bool": lambda v: "true" if v else "false"}.get(t, lambda v: v)(d.value)
        src = "(%s(%s, %s) if %s(%s, %s) else String(%s))" % (get, src_s, q(key), has, src_s, q(key), q(dv))
    conv.emit(3, "var a_%s = %s" % (var, src))
    if t in ("int", "float"):
        # pydantic lax mode from a string: spaces, `_` between digits, Python float spellings, whole floats for int
        conv.emit(3, "var n_%s = _lax_text(a_%s, %s)" % (var, var, "True" if t == "int" else "False"))
        conv.emit(3, "if n_%s == \"!bad\":" % var)
        conv.emit(4, fail)
        return "%s(n_%s)" % ("atol" if t == "int" else "atof", var)  # used only once validation passed
    if t == "bool":
        conv.emit(3, "var n_%s = _lax_btext(a_%s)" % (var, var))
        conv.emit(3, "if n_%s == \"!bad\":" % var)
        conv.emit(4, fail)
        return "n_%s == \"1\"" % var
    return "a_%s" % var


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
    funcs, routes, plain, requests, models = {}, [], [], None, {}
    excs, exc_handlers, http_handlers, http_alias, rve_handler = {}, {}, {}, None, None
    excfields = {}  # exception class -> {"params", "msg" (AST), "fields": [(field, param, type)]}  # exception class -> parent (None: Exception); class -> handler FunctionDef
    for s in tree.body:
        if isinstance(s, (ast.Import, ast.ImportFrom)):
            mod = s.module if isinstance(s, ast.ImportFrom) else None
            names = {a.name for a in s.names}
            if mod in ("fastapi", "rfastapi") and names <= {"FastAPI", "HTTPException", "Depends", "Request", "Header", "Cookie"}:
                continue
            if mod == "fastapi.exceptions" and names <= {"RequestValidationError"}:
                continue
            if mod == "starlette.exceptions" and len(s.names) == 1 and s.names[0].name == "HTTPException" \
                    and s.names[0].asname:
                http_alias = s.names[0].asname  # Starlette's HTTPException: also routing's 404/405
                continue
            if mod in ("fastapi.responses", "starlette.responses") and names <= {"JSONResponse"}:
                continue
            if mod in ("typing", "collections.abc") and names <= {"Iterator", "Generator"}:
                continue  # annotations of `yield` dependencies
            if mod == "pydantic" and names <= {"BaseModel"}:
                continue
            if mod is None and names == {"rfastapi"} and not s.names[0].asname:
                continue  # real RFastAPI: `import rfastapi` + `rfastapi.accelerate(app)`
            raise Unsupported("import %s" % ast.unparse(s))
        if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name):
            name = s.targets[0].id
            if isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name) and s.value.func.id == "FastAPI":
                continue
            if name == "REQUESTS":
                requests = ast.literal_eval(s.value)
                continue
        if isinstance(s, ast.ClassDef) and len(s.bases) == 1 and isinstance(s.bases[0], ast.Name) \
                and (s.bases[0].id == "Exception" or s.bases[0].id in excs) and not s.decorator_list and not s.keywords:
            # a custom exception: a docstring / pass, and optionally an __init__ that calls super().__init__(message)
            # and keeps some parameters as fields (str(exc) is the message, as in Python)
            if s.bases[0].id in excfields:
                raise Unsupported("exception %s derives from %s, which has fields" % (s.name, s.bases[0].id))
            for b in s.body:
                if isinstance(b, ast.Pass) or (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant)):
                    continue
                if not (isinstance(b, ast.FunctionDef) and b.name == "__init__" and not b.decorator_list):
                    raise Unsupported("exception class %s: only pass/docstring/__init__" % s.name)
                a_ = b.args
                if a_.vararg or a_.kwarg or a_.kwonlyargs or a_.defaults or not a_.args or a_.args[0].arg != "self":
                    raise Unsupported("exception %s.__init__ shape (self, plain annotated parameters)" % s.name)
                ps_ = [(x.arg, ann_type(x.annotation) if x.annotation is not None else None) for x in a_.args[1:]]
                if any(t not in ("int", "float", "str", "bool") for _x, t in ps_):
                    raise Unsupported("exception %s.__init__ parameters: int/float/str/bool" % s.name)
                st0 = b.body[0] if b.body else None
                if not (isinstance(st0, ast.Expr) and isinstance(st0.value, ast.Call) and is_super_call(st0.value, "__init__")
                        and len(st0.value.args) == 1 and not st0.value.keywords):
                    raise Unsupported("exception %s.__init__ must start with super().__init__(message)" % s.name)
                flds = []
                for st in b.body[1:]:
                    if not (isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Attribute)
                            and isinstance(st.targets[0].value, ast.Name) and st.targets[0].value.id == "self"
                            and isinstance(st.value, ast.Name) and st.value.id in [x for x, _t in ps_]):
                        raise Unsupported("exception %s.__init__: only `self.field = parameter` after super()" % s.name)
                    flds.append((st.targets[0].attr, st.value.id, dict(ps_)[st.value.id]))
                excfields[s.name] = {"params": ps_, "msg": st0.value.args[0], "fields": flds}
            excs[s.name] = None if s.bases[0].id == "Exception" else s.bases[0].id
            continue
        if isinstance(s, ast.ClassDef) and [ast.unparse(b) for b in s.bases] == ["BaseModel"] and not s.decorator_list:
            # request body model: flat fields of int/str/bool, optional literal defaults
            fields = []
            for f in s.body:
                if isinstance(f, ast.Expr) and isinstance(f.value, ast.Constant):
                    continue
                if not (isinstance(f, ast.AnnAssign) and isinstance(f.target, ast.Name)):
                    raise Unsupported("model %s: only annotated fields" % s.name)
                if "__" in f.target.id:
                    raise Unsupported("model field name with '__': %s.%s" % (s.name, f.target.id))
                if isinstance(f.annotation, ast.Name) and f.annotation.id in models:
                    # nested model: flattened into <field>__<subfield>; the JSON is looked up level by level
                    if f.value is not None:
                        raise Unsupported("default of nested model field %s.%s" % (s.name, f.target.id))
                    fields += [("%s__%s" % (f.target.id, sf), st, sd) for sf, st, sd in models[f.annotation.id]]
                    continue
                ft = ann_type(f.annotation)
                if ft not in ("int", "float", "str", "bool", "list[int]", "list[float]", "list[str]", "list[bool]"):
                    raise Unsupported("model field %s.%s (int/float/str/bool/list[int|float|str] only)" % (s.name, f.target.id))
                if ft.startswith("list[") and f.value is not None:
                    raise Unsupported("default of list field %s.%s" % (s.name, f.target.id))
                if f.value is not None and not (isinstance(f.value, ast.Constant) and type(f.value.value).__name__ == ft):
                    raise Unsupported("default of %s.%s" % (s.name, f.target.id))
                fields.append((f.target.id, ft, f.value))
            models[s.name] = fields
            continue
        if isinstance(s, ast.If) and ast.unparse(s.test) == "__name__ == '__main__'":
            continue
        if isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant):
            continue
        if isinstance(s, ast.Expr) and ast.unparse(s.value) == "rfastapi.accelerate(app)":
            # accelerate only narrows route candidates; RFastAPI's equivalence tests keep status/body identical
            continue
        if isinstance(s, ast.FunctionDef) and len(s.decorator_list) == 1 and isinstance(s.decorator_list[0], ast.Call) \
                and ast.unparse(s.decorator_list[0].func) == "app.exception_handler":
            d = s.decorator_list[0]
            if len(d.args) == 1 and not d.keywords and isinstance(d.args[0], ast.Name) \
                    and d.args[0].id == "RequestValidationError" and rve_handler is None:
                rve_handler = s
                continue
            if len(d.args) == 1 and not d.keywords and isinstance(d.args[0], ast.Name) \
                    and d.args[0].id in ("HTTPException", http_alias) and d.args[0].id not in http_handlers:
                http_handlers[d.args[0].id] = s
                continue
            if len(d.args) != 1 or d.keywords or not isinstance(d.args[0], ast.Name) or d.args[0].id not in excs \
                    or d.args[0].id in exc_handlers:
                raise Unsupported("exception_handler for %s (custom Exception subclasses defined above, once)"
                                  % ast.unparse(d.args))
            exc_handlers[d.args[0].id] = s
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

    # dependencies: `x: T = Depends(fn)` where fn is a plain function whose parameters are query/path
    # parameters (defaults allowed) and that returns a scalar; it may raise HTTPException
    def dep_of(d):
        if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == "Depends":
            if len(d.args) != 1 or d.keywords or not isinstance(d.args[0], ast.Name):
                raise Unsupported("Depends(...) form %s" % ast.unparse(d))
            return d.args[0].id
        return None
    dep_names = {dep_of(d) for _r, fn in routes for d in fn.args.defaults if dep_of(d)}
    deps = {s.name: s for s in plain if s.name in dep_names}
    if dep_names - set(deps):
        raise Unsupported("Depends on an unknown function %s" % sorted(dep_names - set(deps)))
    plain = [s for s in plain if s.name not in deps]
    dep_params = {}
    captured = {}  # dependency -> locals its cleanup uses
    cleanups = {}  # dependency -> {"finally"/"after": (FunctionDef, yielded name or None)}
    uses_headers = any(source_of(d, ann_type(a.annotation) if a.annotation is not None else None, a.arg)[0]
                       for _r, fn in routes
                       for a, d in zip(fn.args.args, [None] * (len(fn.args.args) - len(fn.args.defaults)) + list(fn.args.defaults))
                       if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id in ("Header", "Cookie"))
    for s in deps.values():
        ys = [n for n in ast.walk(s) if isinstance(n, (ast.Yield, ast.YieldFrom))]
        if ys:
            # `yield` dependency: the yielded value is the dependency's value. FastAPI runs the code after `yield`
            # once the response is done (outside what a route can observe here), so only a final `yield v` with
            # nothing after it is converted; `try/finally` cleanup and anything after the yield are refused
            # forms: `...; yield v; AFTER` and `...; try: yield v / finally: FIN; AFTER`. FastAPI throws an
            # exception (HTTPException, validation error, ...) into the generator: then only FIN runs; on success
            # FIN then AFTER run, before the response reaches the client (TestClient)
            pos = None
            fin = []
            for k_, st in enumerate(s.body):
                if isinstance(st, ast.Expr) and st.value is ys[0]:
                    pos = k_
                elif isinstance(st, ast.Try) and len(st.body) == 1 and isinstance(st.body[0], ast.Expr) \
                        and st.body[0].value is ys[0] and not st.handlers and not st.orelse and st.finalbody:
                    pos, fin = k_, st.finalbody
            if len(ys) != 1 or pos is None or not isinstance(ys[0], ast.Yield) or ys[0].value is None:
                raise Unsupported("yield dependency %s: one `yield value` at the top level or alone in try/finally"
                                  % s.name)
            after = s.body[pos + 1:]
            ynode = ys[0].value
            s.body = s.body[:pos] + [ast.Expr(value=ynode)]  # the last statement is replaced by `return` below
            ys_last = True
            r = s.returns
            ok = isinstance(r, ast.Subscript) and isinstance(r.value, ast.Name) and r.value.id in ("Iterator", "Generator")
            if not ok:
                raise Unsupported("yield dependency %s needs -> Iterator[T] or Generator[T, None, None]" % s.name)
            inner = r.slice.elts[0] if isinstance(r.slice, ast.Tuple) else r.slice
            if r.value.id == "Generator" and not (isinstance(r.slice, ast.Tuple) and len(r.slice.elts) == 3
                                                  and all(ast.unparse(e) == "None" for e in r.slice.elts[1:])):
                raise Unsupported("yield dependency %s: Generator[T, None, None] only" % s.name)
            s.returns = inner
            s.body[-1] = ast.Return(value=ynode)
            ast.fix_missing_locations(s)
            if fin or after:
                pnames_ = [x.arg for x in s.args.args]
                yname = ynode.id if isinstance(ynode, ast.Name) and ynode.id not in pnames_ else None
                # locals set before the yield (plain `x = ...` at the top level) may be used by the cleanup: the
                # dependency hands their values out through `mut` parameters
                pre_locals = []
                for st in s.body[:-1]:
                    tg = st.targets[0] if isinstance(st, ast.Assign) and len(st.targets) == 1 else (
                        st.target if isinstance(st, ast.AnnAssign) else None)
                    if isinstance(tg, ast.Name) and tg.id not in pnames_ and tg.id != yname and tg.id not in pre_locals:
                        pre_locals.append(tg.id)
                used = {n.id for b in fin + after for n in ast.walk(b) if isinstance(n, ast.Name)
                        and isinstance(n.ctx, ast.Load)}
                capt = [x for x in pre_locals if x in used]
                captured[s.name] = capt
                for part, nm in ((fin, "finally"), (after, "after")):
                    if not part:
                        continue
                    stored = {n.id for b in part for n in ast.walk(b) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
                    for b in part:
                        for n in ast.walk(b):
                            if isinstance(n, (ast.Raise, ast.Return, ast.Yield, ast.Try)):
                                raise Unsupported("cleanup of %s: no raise/return/try" % s.name)
                            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in pnames_ \
                                    and n.id != yname and n.id not in stored and n.id not in CLEANUP_NAMES \
                                    and n.id not in capt \
                                    and n.id not in [p_.name for p_ in plain]:
                                raise Unsupported("cleanup of %s uses %s (only its parameters and the yielded name)"
                                                  % (s.name, n.id))
                    cargs = list(s.args.args) + ([ast.arg(arg=yname, annotation=s.returns)] if yname else []) \
                        + [ast.arg(arg=x, annotation=None) for x in capt]
                    fd = ast.FunctionDef(name="%s__%s" % (s.name, nm), args=ast.arguments(
                        posonlyargs=[], args=cargs, vararg=None, kwonlyargs=[], kw_defaults=[], kwarg=None, defaults=[]),
                        body=part, decorator_list=[], returns=None, type_params=[])
                    ast.fix_missing_locations(fd)
                    cleanups.setdefault(s.name, {})[nm] = (fd, yname)
        a = s.args
        if a.vararg or a.kwarg or a.kwonlyargs or s.decorator_list:
            raise Unsupported("dependency shape of %s" % s.name)
        dd = [None] * (len(a.args) - len(a.defaults)) + list(a.defaults)
        ps = []
        for x, d in zip(a.args, dd):
            t = ann_type(x.annotation) if x.annotation is not None else None
            if t not in ("int", "str", "float", "bool") or dep_of(d):
                raise Unsupported("parameter %s of dependency %s (int/float/bool/str only)" % (x.arg, s.name))
            k, d = source_of(d, t, x.arg)
            ps.append((x.arg, t, d, k))
        rt = ann_type(s.returns) if s.returns else None
        if rt not in ("int", "str", "float", "bool"):
            raise Unsupported("dependency %s must return int/float/bool/str" % s.name)
        dep_params[s.name] = ps
        funcs[s.name] = ([p[1] for p in ps], rt)
        uses_headers = uses_headers or any(p[3] for p in ps)

    # signatures: plain helpers as in py2mojo; handlers return the "STATUS BODY" string
    for s in plain:
        if s.args.defaults or s.args.vararg or s.args.kwarg:
            raise Unsupported("function shape of %s" % s.name)
        funcs[s.name] = ([ann_type(a.annotation) for a in s.args.args], ann_type(s.returns) if s.returns else None)
    conv = RouteConv(funcs)
    conv.body_vars = {}
    conv.emit(0, "# Generated by RMojo tools/py2mojo/fastapi2mojo.py")
    conv.lines.extend(HELPERS.strip("\n").split("\n"))
    if True:  # body helpers also hold the lax number/bool rules used by path and query parameters
        conv.emit(0, "")
        conv.emit(0, "")
        conv.lines.extend(BODY_HELPERS.strip("\n").split("\n"))
    conv.emit(0, "")
    conv.emit(0, "")
    from py2mojo import emit_function
    conv.excs = excs
    conv.excfields = excfields
    conv.has_deps = bool(deps)
    fa_h = http_handlers.get("HTTPException") or http_handlers.get(http_alias)
    conv.http_h = fa_h.name if fa_h else None
    for s in plain:
        emit_function(conv, s)
    # without body models every 422 is a parameter error, which is reproduced in full (FastAPI's "detail" list)
    errmode = True
    conv.in_dep = True
    cap_types = {}
    for s in deps.values():
        s.args.defaults = []  # the router passes every value
        capt = captured.get(s.name) or []
        if not capt:
            emit_function(conv, s)
            continue
        # emit, read the locals' types from the body's environment, then add `mut cl_x` outputs
        start = len(conv.lines)
        orig = conv.body
        seen = {}

        def cap_body(body, env, ind, _orig=orig, _seen=seen):
            if "env" not in _seen:
                _seen["env"] = env
            return _orig(body, env, ind)
        conv.body = cap_body
        try:
            emit_function(conv, s)
        finally:
            del conv.body
        env = seen["env"]
        cap_types[s.name] = []
        for x in capt:
            if env.get(x) not in ("int", "float", "str", "bool"):
                raise Unsupported("cleanup of %s uses %s of type %s (int/float/bool/str only)" % (s.name, x, env.get(x)))
            cap_types[s.name].append(env[x])
        # one list of texts (RMojo shares lists like Mojo's `mut`, but not `mut` scalars); read back by type
        extra = "mut cl_out: List[String]"
        hdr = conv.lines[start]
        k_ = hdr.index(") raises")
        conv.lines[start] = hdr[:k_] + (", " if hdr[k_ - 1] != "(" else "") + extra + hdr[k_:]
        last = max(i for i in range(start, len(conv.lines)) if conv.lines[i].startswith("    return "))
        conv.lines[last:last] = ["    cl_out.append(String(%s))" % x for x in capt]
    conv.in_dep = False
    for dn, parts in cleanups.items():
        for nm, (fd, yname) in parts.items():
            funcs[fd.name] = (funcs[dn][0] + ([funcs[dn][1]] if yname else []) + cap_types.get(dn, []), None)
            emit_function(conv, fd)
    conv.raise_http = bool(cleanups)
    raise_errs = bool(excs) or bool(cleanups)
    fa_h = http_handlers.get("HTTPException") or http_handlers.get(http_alias)
    st_h = http_handlers.get(http_alias)
    for cname, h in http_handlers.items():
        a = h.args
        if len(a.args) != 2 or a.defaults or a.vararg or a.kwarg or a.kwonlyargs \
                or ast.unparse(a.args[0].annotation or ast.Constant(None)) != "Request" \
                or not (isinstance(a.args[1].annotation, ast.Name) and a.args[1].annotation.id == cname):
            raise Unsupported("exception handler %s must be (request: Request, exc: %s)" % (h.name, cname))
        rq, ex = a.args[0].arg, a.args[1].arg
        # exc.status_code (int) anywhere; exc.detail only as a value of the response's content dict (copied as JSON)
        allowed = set()
        for r in ast.walk(h):
            if isinstance(r, ast.Return) and isinstance(r.value, ast.Call):
                for k in r.value.keywords:
                    if k.arg == "content" and isinstance(k.value, ast.Dict):
                        allowed |= {id(v) for v in k.value.values}

        class Fields(ast.NodeTransformer):
            def visit_Attribute(self, n):
                if isinstance(n.value, ast.Name) and n.value.id == ex:
                    if n.attr == "status_code":
                        return ast.Name(id="exc__code", ctx=ast.Load())
                    if n.attr == "detail" and id(n) in allowed:
                        return ast.Name(id="exc__detail", ctx=ast.Load())
                return self.generic_visit(n)
        body = [Fields().visit(b) for b in h.body]
        for b in body:
            for n in ast.walk(b):
                if isinstance(n, ast.Name) and n.id in (rq, ex):
                    raise Unsupported("HTTPException handler %s: only exc.status_code, and exc.detail as a content "
                                      "value, may be used" % h.name)
        conv.emit(0, "def x_%s(exc__code: Int, exc__detail: String) raises -> String:" % h.name)
        conv.in_exc_handler = True
        conv.ret = "str"
        conv.params = {"exc__code", "exc__detail"}
        conv.body(body, {"exc__code": "int", "exc__detail": "rawjson"}, 1)
        conv.in_exc_handler = False
        conv.emit(0, "")
        conv.emit(0, "")
    if rve_handler is not None:
        h = rve_handler
        a = h.args
        if len(a.args) != 2 or a.defaults or a.vararg or a.kwarg or a.kwonlyargs \
                or ast.unparse(a.args[0].annotation or ast.Constant(None)) != "Request" \
                or ast.unparse(a.args[1].annotation or ast.Constant(None)) != "RequestValidationError":
            raise Unsupported("exception handler %s must be (request: Request, exc: RequestValidationError)" % h.name)
        # exc.errors() may be used as a value of the response's content dict (parameter errors only: see errmode)
        ex = a.args[1].arg
        allowed = set()
        for r in ast.walk(h):
            if isinstance(r, ast.Return) and isinstance(r.value, ast.Call):
                for k in r.value.keywords:
                    if k.arg == "content" and isinstance(k.value, ast.Dict):
                        allowed |= {id(v) for v in k.value.values}

        class Errs(ast.NodeTransformer):
            def visit_Call(self, n):
                if id(n) in allowed and isinstance(n.func, ast.Attribute) and n.func.attr == "errors" and not n.args \
                        and not n.keywords and isinstance(n.func.value, ast.Name) and n.func.value.id == ex:
                    return ast.Name(id="exc__errors", ctx=ast.Load())
                return self.generic_visit(n)
        body = [Errs().visit(b) for b in h.body]
        if any(isinstance(n, ast.Name) and n.id in (a.args[0].arg, ex) for b in body for n in ast.walk(b)):
            raise Unsupported("RequestValidationError handler %s: only exc.errors() as a content value may be used"
                              % h.name)
        conv.emit(0, "def x_%s(%s) raises -> String:" % (h.name, "exc__errors: String" if errmode else ""))
        conv.in_exc_handler = True
        conv.ret = "str"
        conv.params = {"exc__errors"}
        conv.body(body, {"exc__errors": "rawjson"}, 1)
        conv.in_exc_handler = False
        conv.emit(0, "")
        conv.emit(0, "")
    for cname, h in exc_handlers.items():
        a = h.args
        if len(a.args) != 2 or a.defaults or a.vararg or a.kwarg or a.kwonlyargs \
                or ast.unparse(a.args[0].annotation or ast.Constant(None)) != "Request" \
                or not (isinstance(a.args[1].annotation, ast.Name) and a.args[1].annotation.id == cname):
            raise Unsupported("exception handler %s must be (request: Request, exc: %s)" % (h.name, cname))
        rq, ex = a.args[0].arg, a.args[1].arg
        # str(exc) and {exc} in an f-string are the message; anything else about exc or request is refused
        class Msg(ast.NodeTransformer):
            def visit_Call(self, n):
                self.generic_visit(n)
                if isinstance(n.func, ast.Name) and n.func.id == "str" and len(n.args) == 1 and not n.keywords \
                        and isinstance(n.args[0], ast.Name) and n.args[0].id == ex:
                    return ast.Name(id="exc__msg", ctx=ast.Load())
                return n

            def visit_FormattedValue(self, n):
                if isinstance(n.value, ast.Name) and n.value.id == ex and n.conversion == -1 and n.format_spec is None:
                    n.value = ast.Name(id="exc__msg", ctx=ast.Load())
                    return n
                return self.generic_visit(n)
        flds = {f: (i + 1, t) for i, (f, _p, t) in enumerate(excfields.get(cname, {}).get("fields", []))}

        class Fld(ast.NodeTransformer):
            def visit_Attribute(self, n):
                if isinstance(n.value, ast.Name) and n.value.id == ex and n.attr in flds:
                    return ast.Name(id="exc__" + n.attr, ctx=ast.Load())
                return self.generic_visit(n)
        body = [Fld().visit(Msg().visit(b)) for b in h.body]
        for b in body:
            for n in ast.walk(b):
                if isinstance(n, ast.Name) and n.id in (rq, ex):
                    raise Unsupported("exception handler %s uses %s other than str(%s) and its fields" % (h.name, n.id, ex))
        conv.emit(0, "def x_%s(exc__payload: String) raises -> String:" % h.name)
        # the payload is the message, then the field values, separated by chr(31)
        used = {n.id for b in body for n in ast.walk(b) if isinstance(n, ast.Name)}
        henv = {}
        if "exc__msg" in used:
            conv.emit(1, "var exc__msg = _xpart(exc__payload, 0)")
            henv["exc__msg"] = "str"
        for f, (i, t) in flds.items():
            if "exc__" + f in used:
                conv.emit(1, "var exc__%s = %s" % (f, {"int": "atol(%s)", "float": "atof(%s)", "str": "%s",
                                                       "bool": "(%s == \"True\")"}[t] % ("_xpart(exc__payload, %d)" % i)))
                henv["exc__" + f] = t
        conv.in_exc_handler = True
        conv.ret = "str"
        conv.params = set(henv)
        conv.body(body, henv, 1)
        conv.in_exc_handler = False
        conv.emit(0, "")
        conv.emit(0, "")
    if raise_errs:
        # Starlette looks the handler up along the exception's MRO; with none, the error propagates
        conv.emit(0, "def _route_err(m: String) raises -> String:")
        conv.emit(1, "if _slice(m, 0, 6) == \"!http \":")
        conv.emit(2, "return _slice(m, 6, m.byte_length())")
        for cname in excs:
            c = cname
            while c is not None and c not in exc_handlers:
                c = excs[c]
            if c is None:
                continue
            mark = "!exc %s " % cname
            conv.emit(1, "if _slice(m, 0, %d) == %s:" % (len(mark), q(mark)))
            conv.emit(2, "return x_%s(_slice(m, %d, m.byte_length()))" % (exc_handlers[c].name, len(mark)))
        conv.emit(1, "raise Error(m)")
        conv.emit(0, "")
        conv.emit(0, "")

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
        body_vars = {}
        for a, d in zip(args.args, defaults):
            if dep_of(d):
                t = ann_type(a.annotation) if a.annotation is not None else None
                if t != funcs[dep_of(d)][1]:
                    raise Unsupported("%s: Depends(%s) returns %s" % (a.arg, dep_of(d), funcs[dep_of(d)][1]))
                params.append((a.arg, t, "dep", dep_of(d)))
                continue
            if isinstance(a.annotation, ast.Name) and a.annotation.id in models:
                if body_vars or d is not None:
                    raise Unsupported("several body models / body default in %s" % fn.name)
                body_vars[a.arg] = models[a.annotation.id]
                params.append((a.arg, a.annotation.id, "body", None))
                continue
            t = ann_type(a.annotation) if a.annotation is not None else None
            if t not in ("int", "str", "float", "bool"):
                raise Unsupported("parameter %s of %s (int/float/bool/str only)" % (a.arg, fn.name))
            k, d = source_of(d, t, a.arg)
            params.append((a.arg, t, k or ("path" if a.arg in pnames else "query"), d))
        for p in params:
            if p[2] == "dep":
                for x, _t, _d, _k in dep_params[p[3]]:
                    if x in [q_[0] for q_ in params if q_[2] != "dep"]:
                        raise Unsupported("%s is both a parameter of %s and of dependency %s" % (x, fn.name, p[3]))
        used = {x for p in params if p[2] == "dep" for x, _t, _d, _k in dep_params[p[3]]}
        for pn in pnames:
            if pn not in [p[0] for p in params] and pn not in used:
                raise Unsupported("path param %s has no argument" % pn)
        hname = "h_" + fn.name
        sig = []
        for p in params:
            if p[2] == "body":
                sig += ["%s__%s: %s" % (p[0], f, mojo_type(ft)) for f, ft, _ in models[p[1]]]
            else:
                sig.append("%s: %s" % (p[0], SCALAR[p[1]]))
        conv.emit(0, "def %s(%s) raises -> String:" % (hname, ", ".join(sig)))
        conv.ret = "str"
        conv.params = {p[0] for p in params}
        conv.body_vars = {k: {f: ft for f, ft, _ in v} for k, v in body_vars.items()}
        conv.body(fn.body, {p[0]: p[1] for p in params if p[2] != "body"}, 1)
        conv.body_vars = {}
        conv.emit(0, "")
        conv.emit(0, "")
        infos.append((method, segs, params, hname))

    # router
    any_body = any(kind == "body" for _m, _s, ps, _h in infos for _n, _t, kind, _d in ps)
    conv.emit(0, "def handle(method: String, target: String, %s: String%s) raises -> String:"
              % ("raw_body" if any_body else "body", ", headers: String" if uses_headers else ""))
    if any_body:
        conv.emit(1, "var body = _nobom(raw_body)")
    conv.emit(1, "var qi = _find(target, \"?\", 0)")
    conv.emit(1, "var path = target if qi < 0 else _slice(target, 0, qi)")
    if any(kind == "query" for _m, _s, ps, _h in infos for _n, _t, kind, _d in ps) or any(
            xk is None and "{%s}" % x not in sg for _m, sg, ps, _h in infos for _n, _t, kind, d in ps if kind == "dep"
            for x, _xt, _xd, xk in dep_params[d]):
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
        started = []
        L0 = len(conv.lines)
        # FastAPI solves dependencies first: each one validates its own parameters and, when they are valid,
        # runs (an HTTPException from it is the response); errors are collected and answered as one 422 later
        done = set()
        has_body = any(k == "body" for _n, _t, k, _d in params)
        if has_body:
            # malformed JSON: FastAPI stops before any other validation (a UTF-8 BOM is skipped)
            conv.emit(3, "if raw_body.byte_length() > 0:")
            conv.emit(4, "var je = _jerr(body)")
            conv.emit(4, "if je.byte_length() > 0:")
            conv.emit(5, "return _jbad(je)")
            conv.emit(3, "var berrs = List[String]()")
        L_errs = len(conv.lines)
        if errmode:
            conv.emit(3, "var errs = List[String]()")
        elif any(k == "dep" for _n, _t, k, _d in params):
            conv.emit(3, "var bad = False")
        for name, t, kind, d in params:
            if kind != "dep" or d in done:
                continue
            done.add(d)
            conv.emit(3, "var ok_%s = True" % d)
            if errmode:
                # FastAPI reports a dependency's errors grouped by location: path, query, header, cookie
                kinds = {x: xk or ("path" if "{%s}" % x in segs else "query") for x, _xt, _xd, xk in dep_params[d]}
                got = {x: scalar_arg_err(conv, x, "%s_%s" % (d, x), xt, kinds[x], xd, segs, "ok_%s = False" % d)
                       for x, xt, xd, _xk in sorted(dep_params[d], key=lambda p_: LOC_ORDER[kinds[p_[0]]])}
                dargs = [got[x] for x, _xt, _xd, _xk in dep_params[d]]
            else:
                dargs = [scalar_arg(conv, x, "%s_%s" % (d, x), xt, xk or ("path" if "{%s}" % x in segs else "query"), xd,
                                    segs, "ok_%s = False" % d) for x, xt, xd, xk in dep_params[d]]
            zero = {"int": "0", "float": "0.0", "str": 'String("")', "bool": "False"}[t]
            conv.emit(3, "var dv_%s = %s" % (d, zero))
            if captured.get(d):
                conv.emit(3, "var cl_%s = List[String]()" % d)
            if d in cleanups:
                conv.emit(3, "var started_%s = False" % d)
                started.append((d, dargs))
            if errmode:
                conv.emit(3, "if ok_%s:" % d)
            else:
                conv.emit(3, "if not ok_%s:" % d)
                conv.emit(4, "bad = True")
                conv.emit(3, "else:")
            conv.emit(4, "try:")
            capt = captured.get(d) or []
            conv.emit(5, "dv_%s = %s(%s)" % (d, d, ", ".join(dargs + (["cl_%s" % d] if capt else []))))
            if d in cleanups:
                conv.emit(5, "started_%s = True" % d)
            conv.emit(4, "except _e:")
            if raise_errs:
                conv.emit(5, "return _route_err(String(_e))")
            else:
                conv.emit(5, "var m = String(_e)")
                conv.emit(5, "if _slice(m, 0, 6) == \"!http \":")
                conv.emit(6, "return _slice(m, 6, m.byte_length())")
                conv.emit(5, "raise Error(m)")
        if done and not errmode:
            conv.emit(3, "if bad:")
            conv.emit(4, "return String(\"422\")")
        pending = []
        for name, t, kind, d in params:
            if kind == "body":
                # pydantic (lax mode), every error collected as FastAPI reports it (after the other parameters)
                def loc_of(path_):
                    return q(json.dumps(["body"] + path_, separators=(",", ":")))
                conv.emit(3, "var bok = True")
                conv.emit(3, "if body.byte_length() == 0:")
                conv.emit(4, "berrs.append(String(%s))" % q('{"type":"missing","loc":["body"],"msg":"Field required","input":null}'))
                conv.emit(4, "bok = False")
                conv.emit(3, "elif not _jisobj(body):")
                conv.emit(4, "berrs.append(_berr(\"model_attributes_type\", String(%s), \"Input should be a valid dictionary or object to extract fields from\", _jcanon(body)))" % loc_of([]))
                conv.emit(4, "bok = False")
                opened = {}
                for f, ft, fd in models[t]:
                    v = "a_%s__%s" % (name, f)
                    parts = f.split("__")
                    src, guard = "body", "bok"
                    for k in range(1, len(parts)):
                        pkey = "__".join(parts[:k])
                        if pkey not in opened:
                            # a nested model is required: missing -> missing, anything but an object -> model_attributes_type
                            o, okn = "o_%s__%s" % (name, pkey), "ok_%s__%s" % (name, pkey)
                            conv.emit(3, "var %s = String(\"\")" % o)
                            conv.emit(3, "var %s = False" % okn)
                            conv.emit(3, "if %s:" % guard)
                            conv.emit(4, "%s = _jfield(%s, %s)" % (o, src, q(parts[k - 1])))
                            conv.emit(4, "if %s == \"!missing\":" % o)
                            conv.emit(5, "berrs.append(_berr(\"missing\", String(%s), \"Field required\", _jcanon(%s)))" % (loc_of(parts[:k]), src))
                            conv.emit(4, "elif not _jisobj(%s):" % o)
                            conv.emit(5, "berrs.append(_berr(\"model_attributes_type\", String(%s), \"Input should be a valid dictionary or object to extract fields from\", _jcanon(%s)))" % (loc_of(parts[:k]), o))
                            conv.emit(4, "else:")
                            conv.emit(5, "%s = True" % okn)
                            opened[pkey] = (o, okn)
                        src, guard = opened[pkey]
                    dflt = {"list[int]": "List[Int]()", "list[float]": "List[Float64]()", "list[str]": "List[String]()", "list[bool]": "List[Bool]()",
                            "int": str(fd.value) if fd is not None and ft == "int" else "0",
                            "float": repr(fd.value) if fd is not None and ft == "float" else "0.0",
                            "str": "String(%s)" % q(fd.value) if fd is not None and ft == "str" else 'String("")',
                            "bool": ("True" if fd.value else "False") if fd is not None and ft == "bool" else "False"}[ft]
                    conv.emit(3, "var %s = %s" % (v, dflt))
                    raw = "r_%s__%s" % (name, f)
                    loc = loc_of(parts)
                    conv.emit(3, "if %s:" % guard)
                    conv.emit(4, "var %s = _jfield(%s, %s)" % (raw, src, q(parts[-1])))
                    conv.emit(4, "if %s == \"!missing\":" % raw)
                    if fd is None:
                        conv.emit(5, "berrs.append(_berr(\"missing\", String(%s), \"Field required\", _jcanon(%s)))" % (loc, src))
                    else:
                        conv.emit(5, "pass")
                    conv.emit(4, "else:")
                    if ft.startswith("list["):
                        conv.emit(5, "var le = _blist(%s, String(%s))" % (raw, loc))
                        conv.emit(5, "if le.byte_length() > 0:")
                        conv.emit(6, "berrs.append(le)")
                        conv.emit(5, "else:")
                        conv.emit(6, "var its = _jitems(%s)" % raw)
                        conv.emit(6, "for ix in range(len(its)):")
                        conv.emit(7, "var it = its[ix]")
                        iloc = "String(%s) + String(ix) + String(\"]\")" % q(json.dumps(["body"] + parts, separators=(",", ":"))[:-1] + ",")
                        chk = {"list[int]": "_bint", "list[float]": "_bfloat", "list[str]": "_bstr", "list[bool]": "_bbool"}[ft]
                        conv.emit(7, "var ie = %s(it, %s)" % (chk, iloc))
                        conv.emit(7, "if ie.byte_length() > 0:")
                        conv.emit(8, "berrs.append(ie)")
                        conv.emit(7, "else:")
                        if ft in ("list[int]", "list[float]"):
                            conv.emit(8, "%s.append(%s(_lax_num(it, %s)))" % (v, "atol" if ft == "list[int]" else "atof", "True" if ft == "list[int]" else "False"))
                        elif ft == "list[bool]":
                            conv.emit(8, "%s.append(_lax_bool(it) == \"1\")" % v)
                        else:
                            conv.emit(8, "%s.append(_junq(it))" % v)
                    else:
                        chk = {"int": "_bint", "float": "_bfloat", "str": "_bstr", "bool": "_bbool"}[ft]
                        conv.emit(5, "var fe = %s(%s, String(%s))" % (chk, raw, loc))
                        conv.emit(5, "if fe.byte_length() > 0:")
                        conv.emit(6, "berrs.append(fe)")
                        conv.emit(5, "else:")
                        if ft in ("int", "float"):
                            conv.emit(6, "%s = %s(_lax_num(%s, %s))" % (v, "atol" if ft == "int" else "atof", raw, "True" if ft == "int" else "False"))
                        elif ft == "str":
                            conv.emit(6, "%s = _junq(%s)" % (v, raw))
                        else:
                            conv.emit(6, "%s = _lax_bool(%s) == \"1\"" % (v, raw))
                    call.append(v)
                continue
            if kind == "dep":
                call.append("dv_%s" % d)
                continue
            if errmode:
                pending.append((len(call), name, t, kind, d))
                call.append(None)
                continue
            call.append(scalar_arg(conv, name, name, t, kind, d, segs, 'return String("422")'))
        if errmode:
            for i_, name, t, kind, d in sorted(pending, key=lambda p_: LOC_ORDER[p_[3]]):
                call[i_] = scalar_arg_err(conv, name, name, t, kind, d, segs, None)
            if not pending and not done and not has_body:
                del conv.lines[L_errs]
            else:
                if has_body:
                    conv.emit(3, "for be in berrs:")
                    conv.emit(4, "errs.append(be)")
                conv.emit(3, "if len(errs) > 0:")
                lst = 'String("[") + _joinc(errs) + String("]")'
                if rve_handler is not None:
                    conv.emit(4, "return x_%s(%s)" % (rve_handler.name, lst))
                else:
                    conv.emit(4, 'return String("422 {\\"detail\\":") + %s + String("}")' % lst)
        if raise_errs:
            conv.emit(3, "try:")
            conv.emit(4, "return %s(%s)" % (hname, ", ".join(call)))
            conv.emit(3, "except _e:")
            conv.emit(4, "return _route_err(String(_e))")
        else:
            conv.emit(3, "return %s(%s)" % (hname, ", ".join(call)))
        if started:
            # run the cleanups of the yield dependencies that started, newest first, before every return:
            # `finally` always, the code after `yield` only when the route function itself returned normally
            new = conv.lines[:L0]
            for ln in conv.lines[L0:]:
                m_ = re.match(r"^(\s*)return (.*)$", ln)
                if not m_:
                    new.append(ln)
                    continue
                ind_, ex_ = m_.group(1), m_.group(2)
                ok_ = ex_.startswith(hname + "(")
                conv.ret_n = getattr(conv, "ret_n", 0) + 1
                rv = "_res%d" % conv.ret_n
                new.append("%svar %s = %s" % (ind_, rv, ex_))
                for d, dargs in reversed(started):
                    yn = [y for _f, y in cleanups[d].values()][0]
                    back = {"int": "atol(%s)", "float": "atof(%s)", "str": "%s", "bool": "(%s == \"True\")"}
                    cargs = ", ".join(dargs + (["dv_%s" % d] if yn else []) + [
                        back[xt] % ("cl_%s[%d]" % (d, i_)) for i_, xt in enumerate(cap_types.get(d, []))])
                    for nm in (("finally", "after") if ok_ else ("finally",)):
                        if nm in cleanups[d]:
                            new.append("%sif started_%s:" % (ind_, d))
                            new.append("%s    %s__%s(%s)" % (ind_, d, nm, cargs))
                new.append("%sreturn %s" % (ind_, rv))
            conv.lines[:] = new
    conv.emit(1, "if path_matched:")
    if st_h:
        # routing raises Starlette's HTTPException, which only a handler for that class sees
        conv.emit(2, 'return x_%s(405, String("\\"Method Not Allowed\\""))' % st_h.name)
        conv.emit(1, 'return x_%s(404, String("\\"Not Found\\""))' % st_h.name)
    else:
        conv.emit(2, 'return String("405 {\\"detail\\":\\"Method Not Allowed\\"}")')
        conv.emit(1, 'return String("404 {\\"detail\\":\\"Not Found\\"}")')
    conv.emit(0, "")
    conv.emit(0, "")
    conv.emit(0, "def main() raises:")
    for r in requests:
        m, t, b, hd = (tuple(r) + ("", {})[len(r) - 2:])[:4]
        if hd and not uses_headers:
            raise Unsupported("REQUESTS with headers but no Header()/Cookie() parameter")
        shown = "%s %s" % (m, t) + (" " + b if b else "") + "".join(" [%s: %s]" % kv for kv in hd.items())
        hs = "".join("%s: %s\n" % (k.lower(), v) for k, v in hd.items())
        conv.emit(1, "print(%s, handle(%s, %s, %s%s))" % (q(shown), q(m), q(t), q(b), (", " + q(hs)) if uses_headers else ""))
    for name in sorted(conv.need, reverse=True):  # py2mojo runtime helpers used by handler bodies
        conv.lines[1:1] = [""] + PY_HELPERS[name].split("\n") + [""]
    out = "\n".join(conv.lines).rstrip() + "\n"
    if rve_handler is not None:
        # every 422 the router answers is FastAPI's RequestValidationError (parameters and bodies alike)
        out = out.replace("_jbad(je)\n", "x_%s(_jerrs(je))\n" % rve_handler.name)
    if "_jf(" in out:
        # an inf/nan in a response: json.dumps fails and the server answers 500 (Starlette's plain text)
        sig = re.search(r"def handle\((.*)\) raises -> String:", out)
        names = ", ".join(x.split(":")[0].strip() for x in sig.group(1).split(","))
        out = out.replace(sig.group(0), "def _handle0(%s) raises -> String:" % sig.group(1), 1)
        wrap = ("def handle(%s) raises -> String:\n    try:\n        return _handle0(%s)\n    except _e:\n"
                "        var m = String(_e)\n        if m == \"!500\":\n"
                "            return String(\"500 Internal Server Error\")\n        raise Error(m)\n\n\n" % (sig.group(1), names))
        out = out.replace("def main() raises:", wrap + "def main() raises:", 1)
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
