"""Reads OTLP messages in the binary format and returns the same shape as OTLP/JSON. Only the fields used here."""
import struct
def fields(b):
    i = 0
    def varint():
        nonlocal i; n = s = 0
        while True:
            c = b[i]; i += 1; n |= (c & 127) << s; s += 7
            if c < 128: return n
    while i < len(b):
        k = varint(); w = k & 7
        if w == 0: v = varint()
        elif w == 1: v = b[i:i+8]; i += 8
        elif w == 5: v = b[i:i+4]; i += 4
        elif w == 2: n = varint(); v = b[i:i+n]; i += n
        else: raise ValueError(w)
        yield k >> 3, v
def many(b, n): return [v for k, v in fields(b) if k == n]
def one(b, n, d=b""): return next(iter(many(b, n)), d)
text = lambda b: b.decode("utf-8", "replace")
def value(b):
    for k, v in fields(b):
        if k == 1: return {"stringValue": text(v)}
        if k == 2: return {"boolValue": bool(v)}
        if k == 3: return {"intValue": v - (1 << 64) if v >> 63 else v}
        if k == 4: return {"doubleValue": struct.unpack("<d", v)[0]}
        if k == 5: return {"arrayValue": [value(x) for x in many(v, 1)]}
        if k == 6: return {"kvlistValue": attrs(many(v, 1))}
    return {}
def attrs(kv): return [{"key": text(one(x, 1)), "value": value(one(x, 2))} for x in kv]
def span(b): return {"name": text(one(b, 5)), "spanId": one(b, 2).hex(), "attributes": attrs(many(b, 9)), "events": [{"name": text(one(e, 2)), "attributes": attrs(many(e, 3))} for e in many(b, 11)]}
def log(b): return {"body": value(one(b, 5)), "severityText": text(one(b, 3)), "eventName": text(one(b, 12)), "attributes": attrs(many(b, 6))}
def metric(b):
    out = {"name": text(one(b, 1))}
    for n, name, at, val in ((5, "gauge", 7, 6), (7, "sum", 7, 6), (9, "histogram", 9, 4)):
        for g in many(b, n):
            out[name] = {"dataPoints": [{"attributes": attrs(many(p, at)), "asInt": (lambda v: int.from_bytes(v, "little") if isinstance(v, bytes) else v)(one(p, val, 0))} for p in many(g, 1)]}
    return out
def decode(path, b):
    outer, inner, leaf, f = {"traces": ("resourceSpans", "scopeSpans", "spans", span), "logs": ("resourceLogs", "scopeLogs", "logRecords", log), "metrics": ("resourceMetrics", "scopeMetrics", "metrics", metric)}[path.rsplit("/", 1)[1]]
    return {outer: [{"resource": {"attributes": attrs(many(one(r, 1), 1))}, inner: [{leaf: [f(x) for x in many(s, 2)]} for s in many(r, 2)]} for r in many(b, 1)]}
