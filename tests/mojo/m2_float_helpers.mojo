def _f64(x: Float64) -> String:
    var s = String(x)
    if s.endswith(".0"):
        return String(s.removesuffix(".0"))
    return s

def _fmtp(x: Float64, p: Int) -> String:
    var neg = x < 0
    var a = x
    if neg:
        a = -x
    var scale = 1
    for _ in range(p):
        scale *= 10
    var n = Int(round(a * Float64(scale)))
    var r = String(n // scale)
    if p > 0:
        var fs = String(n % scale)
        var pad = String("")
        for _ in range(p - fs.byte_length()):
            pad += "0"
        r = r + "." + pad + fs
    if neg:
        return "-" + r
    return r

def main():
    print(_f64(3.0), _f64(3.75), _f64(-2.5), _f64(100.0))
    print(_fmtp(3.75, 2), _fmtp(-0.001, 2), _fmtp(2.5, 0), _fmtp(1234.5678, 1), _fmtp(0.05, 1))
