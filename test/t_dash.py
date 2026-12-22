"""Dash (B held): twice the speed on all 61 maps, and the map drawn is the same as
walking. Not on the overworld (foot, canoe, ship, airship)."""
import random
from common import *

def patch(g, name, code):
    b = g.bk[name]
    for i, c in enumerate(code):
        g.prg[(b if b is not None else 0x1F) * 0x4000 + (g.sym[name] + i & 0x3FFF)] = c

def move(g, d, dash):
    g.hold(d + ("+b" if dash else ""))
    n = 0
    g.step(2)
    while g.r(0x34) == 0 and n < 5:
        g.step(); n += 1
    g.hold("")
    n = 1
    while g.r(0x34) and n < 40:
        g.step(); n += 1
    return n

def compare(name, a, b, path):
    ok = True
    for i, d in enumerate(path):
        move(a, d, False), move(b, d, True)
        a.step(3), b.step(3)
        sa, sb = [bytes(g.nt[:0x800]) for g in (a, b)], [bytes(g.ram[0x27:0x30]) for g in (a, b)]
        if sa[0] != sa[1] or sb[0] != sb[1]:
            ok = False
            bad = [k for k in range(0x800) if sa[0][k] != sa[1][k]][:6]
            check(False, f"{name}: step {i} ({d}) differs, nt {[hex(x) for x in bad]} scroll {sb[0].hex()} {sb[1].hex()}")
            break
    check(ok and a.badvram[0] == 0 and b.badvram[0] == 0, f"{name}: {len(path)} steps, same map; vram writes in time")

DIRS = ["up", "down", "left", "right"]
def path(n, seed):
    r = random.Random(seed); p = []
    while len(p) < n:
        p += [r.choice(DIRS)] * r.randint(1, 6)
    return p[:n]

base = Game(level=20, items="canoe:1")
patch(base, "OWCanMove", (0x18, 0x60))
patch(base, "CanPlayerMoveSM", (0x18, 0x60))
if "speed" not in ARGS or 1:
    for v, name, want in ((1, "foot", (16, 16)), (2, "canoe", (16, 16)), (4, "ship", (8, 8)), (8, "airship", (4, 4))):
        t = []
        for dash in (0, 1):
            g = base.clone(); g.w(0x42, v), g.w(0x46, v)
            f = g.frame; move(g, "right", dash); t.append(move(g, "right", dash))
        check(abs(t[0] - want[0]) <= 1 and abs(t[1] - want[1]) <= 1, f"{name}: a step takes {t[0]} frames, dashing {t[1]}")
        a, b = base.clone(), base.clone()
        for g in (a, b): g.w(0x42, v), g.w(0x46, v)
        compare("overworld " + name, a, b, path(150, v))
maps = range(61)
for m in maps:
    g = base.clone()
    for lut, val in (("lut_EntrTele_Map", m), ("lut_EntrTele_X", 7 + 5), ("lut_EntrTele_Y", 7 + 9)):
        g.prg[g.sym[lut] & 0x3FFF] = val
    g.warp(0); g.step(200)
    assert g.r(0x48) == m and g.r(0x2D) & 1, m
    compare(f"map {m}", g.clone(), g.clone(), path(60, 100 + m))
done()
