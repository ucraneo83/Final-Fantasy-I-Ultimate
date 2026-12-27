"""The title and the film after power-on (src/ult_film.asm).

timing   where the writes of the moving bands fall: always at the end of the right line
film     the whole film as nobody touches the pad: scenes, texts, no frame lost, nothing drawn while the screen is on
start    Start and A at many moments: always to the menu, and the menu is the same as ever
"""
import os
import struct
import sys

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), d) for d in ("nes", ".")]
from nes import ROOT, Game, L

n = bad = 0


def check(ok, what):
    global n, bad
    n += 1
    if not ok:
        bad += 1
        print("FAIL", what)


def Z(g, name):
    return g.ram[g.sym[name]]


def stores(g, name):
    """addresses of the first write of each pair to $2005, behind the label (not the one still in the blank)"""
    b, a = g.bk[name], g.sym[name]
    code = bytes(g.rom(b, a + i) for i in range(250))
    out, i = [], 0
    while i < 247:
        if code[i] == 0x8D and code[i + 1:i + 3] == b"\x05\x20" and code[i + 3] in (0x8D, 0x8C) and code[i + 4:i + 6] == b"\x05\x20":
            out.append(a + i)
            i += 6
        else:
            i += 1
    return b, out[-3:]


def when(g, addr, bank):
    """(line, dot) of the write, from the start of the blank of this frame"""
    L.nes_stop(g.h, addr, bank)
    assert L.nes_run(g.h, 60000) == 1, "%04X was not reached" % addr
    return L.nes_get(g.h, 13) + 3                   # (the store itself: the write is in its fourth cycle)


def timing():
    g = Game(sav=False)
    for name, scene, first, step in (("RippleBands", 0, 65, 1), ("CloudBands", 1, 71, 40)):
        assert g.till(lambda: Z(g, "f_scene") == scene and Z(g, "f_mask"), 4000), name
        b, at = stores(g, name)
        lo, hi = 999, 0
        for f in range(0, 460, 23):
            g.step(23)
            g.stop("OnNMI")
            L.nes_run(g.h, 60000)
            t0 = L.nes_get(g.h, 13) - 7 - 1.5       # (the interrupt itself, and half of the JMP it waits in)
            for k in range(81 if step == 1 else 3):
                c = when(g, at[k % 3], b)
                dots = (c - t0) * 3 - 21 * 341      # from the start of line 0
                want = first + k * step
                line, dot = divmod(dots, 341)
                if line != want:
                    check(False, "%s: write %d on line %d, not %d (dot %d)" % (name, k, line, want, dot))
                    break
                lo, hi = min(lo, dot), max(hi, dot)
                L.nes_run(g.h, 5)
            L.nes_stop(g.h, -1, -1)
        print(name, "dots %d to %d of the line" % (lo, hi))
        check(lo >= 222 and hi <= 256, "%s: writes at dots %d to %d" % (name, lo, hi))
        if step == 1:                               # nothing pressed: on to the clouds, fast
            L.nes_render(g.h, 0)
        else:
            L.nes_render(g.h, 1)


TEXT = {}


def film():
    g = Game(sav=False)
    gba = lambda f: open(os.path.join(ROOT, "src/gba", f), "rb").read()
    text = gba("film_text.bin")
    rows, seen, scenes, colours = [text[i:i + 32] for i in range(0, len(text), 32)], [], [], {}
    last = lost = None
    lost, still, music, sea = 0, 0, 0, set()
    inc = gba("film.inc").decode()
    tile, low = [int(inc.split(k + " = ")[1].split()[0]) for k in ("SEA_UP", "SEA_LOW")]
    g.step(3)
    g.trap("FilmFrame"), g.trap("MusicAndPad")
    shots = os.environ.get("SHOTS")
    for f in range(8600):
        g.badvram = 0
        r = [h[0] for h in g.hits()]
        g.step()
        h = [x[0] for x in g.hits()]
        music += 1 in h
        if Z(g, "f_mask") and 0 not in h and last == Z(g, "f_scene"):
            lost += 1
        check(g.badvram[0] == 0, "picture memory written while the screen was on: %s" % (g.badvram,)) if g.badvram[0] else None
        s = Z(g, "f_scene")
        if s == 3 and Z(g, "f_mask"):
            sea.add(bytes(g.chr[tile * 16:tile * 16 + 32]) + bytes(g.chr[low * 16:low * 16 + 32]))
        if f == 62:
            check(len(set(g.fb)) == 1, "something is on the screen before the crystal")
        if s == 0 and f == 780:                     # the title is complete: every line in its place
            lines = [(66 + i, g.ram[g.sym["f_nt"] + i], g.ram[g.sym["f_sx"] + i]) for i in range(81)]
            off = [q for q in lines if q[1:] != (0x28, 0) and not 112 <= q[0] < 120]
            check(not off, "lines of the title out of place: %s" % off)
        if s != last:
            scenes.append((s, f))
            last = s
        if shots and f % int(os.environ.get("EVERY", "20")) == 0:
            g.shot("%s/s_%05d.png" % (shots, f))
        if Z(g, "f_mask"):
            top, foot = set(g.fb[0:8 * 256]), set(g.fb[232 * 256:240 * 256])
            if len(top) > 1 or len(foot) > 1:
                still += 1
                where = (s, f)
            for y in range(21, 26):                 # texts: which line is on the screen, and in full colour
                q = bytes(g.nt[y * 32:y * 32 + 32])
                if q in rows and any(q) and s and s < 5:
                    k = rows.index(q)
                    px = {g.fb[(y * 8 + j) * 256 + x] for j in range(8) for x in range(256)}
                    if px & {0x30} and px & {0x0F} and len(px) == 2 and (not seen or k not in seen):
                        seen.append(k)
        if len(scenes) > 9:
            break
    print("scenes (number, frame):", scenes, "texts:", seen)
    check([s for s, _ in scenes[:9]] == [0, 1, 2, 3, 4, 1, 5, 6, 0], "scenes %s" % scenes)
    check(sorted(seen) == list(range(len(rows))) and seen == sorted(seen), "lines of text seen: %s of %d" % (seen, len(rows)))
    check(len(sea) >= 14, "the sea has only %d different pictures" % len(sea))
    check(lost == 0, "%d frames lost" % lost)
    check(still == 0, "%d frames with something in the first or last 8 lines, last (scene, frame) %s" % (still, still and where))
    check(music >= f - 12, "the music was called in %d of %d frames" % (music, f))


def start():
    ref = None
    g = Game(sav=False)
    save = bytes(g.wram[0x800:0xE00])
    for i in range(64):
        g.step(89)
        c = g.clone()
        c.stop("EnterTitleScreen")
        c.hold(("start", "a")[i & 1])
        t = 0
        while c.step() != 1 and t < 40:
            t += 1
        check(t < 20, "%s at frame %d: no menu after %d frames" % (("Start", "A")[i & 1], c.frame, t))
        c.stop(), c.hold(""), c.step(30)
        pic = bytes(c.fb)
        ref = ref or pic
        check(pic == ref, "the menu looks different after frame %d" % g.frame)
        check(bytes(c.wram[0x800:0xE00]) == save, "the saves were changed")
    check(len(set(ref)) > 2, "the menu is empty")


parts = [timing, film, start]
if __name__ == "__main__":
    for f in parts:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f()
    print(n, "checks,", bad, "failed")
    sys.exit(bad > 0)
