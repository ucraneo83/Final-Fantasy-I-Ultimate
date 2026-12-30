"""Going from map to map without ever going back (the teleporters of the Citadel of Trials): each map stays on the stack with 7 bytes.  Forty in a
row, a battle, and back to the world: the stack never comes near the numbers of the battle below it.   python3 test/t_stack.py [-v]"""
from common import *
import nes

g = Game(level=60, classes="0,3,4,5", spells="all")
S = g.sym
low = lambda h: 0x100 + nes.L.nes_get(h.h, 14)              # how deep the stack ever went
LAST = S["u_none"]                                          # the last byte that a battle keeps below the stack
g.warp(8), g.wait(220)
for d in range(40):
    g.w(S["tileprop"], 0x80), g.w(S["tileprop"] + 1, 24 + d % 2)
    g.press("down", hold=10), g.wait(130)
check(g.r(S["mapflags"]) & 1 and low(g) > LAST + 24, "forty maps: the stack went down to $%03X, the battle keeps things up to $%03X" % (low(g), LAST))
h = g.clone()
h.w(S["btlformation"], 0x1C), h.w(S["tileprop"], 0x20), h.wait(300)
fought = h.bank in (0x0B, 0x0C)
for k in range(200):
    h.hold("a" if k % 9 < 4 else ""), h.wait(4)
check(fought and low(h) > LAST + 24, "and a battle there: $%03X" % low(h))
n = 0
while g.r(S["mapflags"]) & 1 and n < 45:
    g.w(S["tileprop"], 0x40), g.w(S["tileprop"] + 1, 0)
    g.press("down", hold=10), g.wait(200)
    n += 1
check(8 <= n <= 16 and g.sp > 0xF0, "the way back ends in the world after %d maps (stack $1%02X)" % (n, g.sp))
done()
