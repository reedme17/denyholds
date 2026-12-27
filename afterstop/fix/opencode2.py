# After a person interrupts a session, notices of finished background work are still stored, but they do not start a turn until the person writes again.
# Applied to the shipped program of OpenCode 2.6.7, which holds its source as text. The length must stay the same, so names used only for tracing are shortened.
# In the source, packages/core/src/session: `interrupt` in session.ts marks the session as held, `prompt` in session.ts ends the hold, and `admit` in inbox.ts,
# through which every message enters a session, does not wake a session that is held.
import os, re, struct
f = os.path.realpath("/usr/local/bin/opencode")
b = open(f, "rb").read(); n = len(b); i = b.index(b'_("Session.prompt")'); lo = b.rindex(b'_("SessionInbox.admit")', 0, i); hi = i + 5000; s = b[lo:hi]
def sub(old, new):
    global s
    assert s.count(old) == 1, (old, s.count(old)); s = s.replace(old, new)
m = re.search(rb'_\("Session\.interrupt"\)\(\((\w+),(\w+)\)=>mr\((\w+)\.interrupt\(\1,\2\)\)\)', s); a, o, c = m.groups()
sub(m[0], b'_("i")((%s,%s)=>mr(((globalThis.HOLD??=new Set).add(%s),%s.interrupt(%s,%s))))' % (a, o, a, c, a, o))
m = re.search(rb'(\w+)\.wake\?\{commit:', s); sub(m[0], b"%s.wake&&!globalThis.HOLD?.has(%s.sessionID)?{commit:" % (m[1], m[1]))
m = re.search(rb'_\("Session\.prompt"\)\(\((\w+),(\w+),(\w+)\)=>', s); a = m[1]
sub(m[0], m[0].replace(b"Session.prompt", b"p"))
k = re.search(rb'let (\w+)=yield\*k\(' + a + rb'\);yield\*Li\(\1\);let (\w+)=\w+\.id\?\?', s); sub(k[0], b"globalThis.HOLD?.delete(" + a + b");" + k[0])
for name in (b"revert.stage", b"revert.clear", b"revert.commit", b"cancelInbox", b"steerInbox", b"queueInbox", b"wait", b"resume", b"shell"):
    spare = len(s) - (hi - lo)
    if spare <= 0: break
    old = b'_("Session.' + name + b'")'
    if s.count(old) == 1: s = s.replace(old, b'_("' + (b"Session." + name)[:max(1, len(b"Session." + name) - spare)] + b'")')
assert len(s) == hi - lo, len(s) - (hi - lo)
b = b[:lo] + s + b[hi:]; assert len(b) == n
# The program also holds this file in compiled form. Its entry in the table of files gets length 0 for that form, so that the text is read.
e = b.rindex(b"\n---- Bun! ----\n"); size, table, length = struct.unpack_from("<QII", b, e - 32); base = e - 32 - size; b = bytearray(b); done = 0
for k in range(length // 52):
    v = struct.unpack_from("<8I", b, base + table + k * 52)
    if base + v[2] <= i < base + v[2] + v[3]: struct.pack_into("<I", b, base + table + k * 52 + 28, 0); done += 1
assert done == 1, done
open(f, "wb").write(b)
