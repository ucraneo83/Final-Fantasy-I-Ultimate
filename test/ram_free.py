"""Which RAM does the ORIGINAL game never touch? (where new variables may go)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "nes"))
from nes import *
g = Game(os.path.expanduser("~/ff1-roms/ff1.nes"), level=30, classes="0,3,4,5", spells="all", items="heal:90,tent:3,pure:5,house:3,soft:2,lute:1,canoe:1", weapons="0:5*,0:7", armor="0:3*,1:17*", gold=90000)
L.nes_watch(g.h, 1)
def spam(n, k=("a",), gap=10):
    for i in range(n):
        g.press(k[i % len(k)], 3, gap)
for k in ("left", "up", "right", "down"):
    g.hold(k); g.step(90); g.hold("")
g.press("select"); g.step(120); spam(4, ("a", "down")); spam(3, ("b",)); g.step(120)
g.hold("select+b"); g.step(5); g.hold(""); g.step(500); spam(2); g.step(200)
for m in range(5):
    g.press("start"); g.step(120)
    for _ in range(m): g.press("down")
    spam(12, ("a", "right", "a", "down")); spam(8, ("b",)); g.step(100)
for f in (0x00, 0x08, 0x30, 0x7A, 0x78, 0x7C, 0x81, 0x45, 0x3B, 0x7B):
    g.battle(f); g.step(200)
    for i in range(400):
        for c in range(4): g.w16(0x610A + c * 64, 400)
        g.press(("a", "a", "down", "a")[i % 4], 3, 9)
        if g.r(0x6B86) == 2: break
    spam(80, gap=12)
    g.step(300)
    if f == 0x7B: break
print("after battles", g.pc, g.bank)
g = [g][0]
seen = set(i for i in range(0x10000) if g.rd[i] or g.wr[i])
g = Game(os.path.expanduser("~/ff1-roms/ff1.nes"), level=30, classes="0,3,4,5", spells="all", items="heal:90,tent:3", gold=90000, weapons="0:5*,0:7")
L.nes_watch(g.h, 1)
for s in (1, 11, 21, 31, 41, 51, 61, 65):
    g.shop(s); g.step(200); spam(25, ("a", "a", "down")); spam(12, ("b",)); g.step(120)
for w in (0, 8, 5):
    g.warp(w); g.step(300)
    for k in ("up", "left", "down", "right", "up"): g.hold(k); g.step(200); g.hold(""); spam(4)
    g.shot(os.path.expanduser(f"~/ff1-work/out/map{w}.png"))
    g.restore(Game(os.path.expanduser("~/ff1-roms/ff1.nes"), level=30))
    L.nes_watch(g.h, 1)
seen |= set(i for i in range(0x10000) if g.rd[i] or g.wr[i])
# new game
g = Game(os.path.expanduser("~/ff1-roms/ff1.nes"), sav=False); L.nes_watch(g.h, 1)
g.step(300); g.press("start"); g.step(60); spam(80, gap=8)
seen |= set(i for i in range(0x10000) if g.rd[i] or g.wr[i])
def free(lo, hi):
    out, a = [], None
    for i in range(lo, hi + 2):
        f = i <= hi and i not in seen
        if f and a is None: a = i
        elif not f and a is not None: out.append("%04X-%04X" % (a, i - 1)); a = None
    return " ".join(out)
for lo, hi in ((0, 0xFF), (0x100, 0x1FF), (0x300, 0x3FF), (0x780, 0x7FF), (0x6800, 0x6FFF)):
    print("%04X:" % lo, free(lo, hi))
