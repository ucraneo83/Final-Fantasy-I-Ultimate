"""Show any dialogue in the running game (also ids nobody says)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "nes"))
from nes import L, Game

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def texts():
    """the pages of each dialogue as tools/dos_text.py laid them out"""
    t = open(os.path.join(ROOT, "src/gba/dlg_plain.txt"), encoding="utf8").read().split("\n\0\n")
    return [[p.split("\n") for p in x.split("\f")] for x in t]


def tilemap():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import dos_text
    return dos_text


def in_town(entrance=8, **save):
    g = Game(**save)
    g.warp(entrance)
    g.wait(200)
    return g


def say(g, n, nxt=None):
    """press A in front of nothing and put dialogue n in place of what is found"""
    g.stop("TalkToSMTile")
    g.joy = 0x01
    for _ in range(10):
        if L.nes_frame(g.h, g.joy):
            break
    else:
        raise RuntimeError("nobody listens")
    g.stop()
    g.joy = 0
    g.w(g.sym["dlg_hi"], n >> 8)
    if nxt is not None:
        g.w(g.sym["dlg_next"], nxt & 255), g.w(g.sym["dlg_nextf"], 1 + (nxt >> 8))
    ret = g.r(0x100 + ((g.sp + 1) & 255)) | g.r(0x100 + ((g.sp + 2) & 255)) << 8
    g.sp = (g.sp + 2) & 255
    g.pc = ret + 1
    g.a = n & 255


def box(g):
    """the 8 lines of the open box, as tile numbers"""
    x0, y0 = g.r(g.sym["box_x"]), g.r(g.sym["box_y"])
    out = []
    for r in range(8):
        y = (y0 + r) % 30
        ln = []
        for c in range(25):
            x = (x0 + c) & 63
            ln.append(g.nt[(0x400 if x & 32 else 0) + y * 32 + (x & 31)])
        out.append(ln)
    return out
