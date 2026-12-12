"""Mojo から Reaxt の SSR ページを登録して取得する / A Reaxt SSR page registered from Mojo.

Run (WSL, Mojo 1.2.0):
    RPOREA_LIB=/path/to/librporea_ffi.so mojo test_page.mojo
"""
from std.ffi import OwnedDLHandle
from std.os import getenv
from std.python import Python


def main() raises:
    var lib = OwnedDLHandle(getenv("RPOREA_LIB", "librporea_ffi.so"))
    var title = String("mojo reaxt")
    var b = lib.call["rporea_new", Int](Int(title.unsafe_ptr()))
    var path = String("/")
    var tree = String('["main",{"class":"app"},["h1","Hello <Mojo>"],["p","SSR by Reaxt"]]')
    var rc = lib.call["rporea_page", Int32](b, Int(path.unsafe_ptr()), Int(tree.unsafe_ptr()))
    print("page rc:", rc)
    var port = lib.call["rporea_start", Int32](b, UInt16(0))
    if port <= 0:
        raise Error("rporea_start failed")
    var http = Python.import_module("http.client")
    var c = http.HTTPConnection("127.0.0.1", Int(port), timeout=10)
    c.request("GET", "/")
    var r = c.getresponse()
    var text = String(py=r.read().decode("utf-8"))
    print("status:", r.status)
    var want = String('<main class="app"><h1>Hello &lt;Mojo&gt;</h1><p>SSR by Reaxt</p></main>')
    if Int(py=r.status) != 200 or text.find(want) < 0:
        print(text)
        raise Error("unexpected page")
    print("ALL OK")
