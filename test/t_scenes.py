"""What the normal game of Dawn of Souls has besides: the four teachers and the Chancellor, the men who build the bridge, the music of the
lute and the crystals.   python3 test/t_scenes.py [-v] [teachers|bridge|songs]"""
import sys
from common import *
from soul import *
from walk import *
import dlgtool
sys.path.insert(0, os.path.join(ROOT, "tools"))
import dos_text
TEXTS = dlgtool.texts()
X = {n: 256 + i for i, (n, _) in enumerate(dos_text.EXTRA)}
PARTS = [a for a in sys.argv[1:] if a[0] != "-"]
P = open(VANILLA, "rb").read()[16:]
CASTLE = next(k for k in range(32) if P[0x2C40 + k] == 8)


def shown(g):
    """(dialogue, page) in the open box, or None"""
    b = dlgtool.box(g)
    for n, ps in enumerate(TEXTS):
        for k, p in enumerate(ps):
            rows = [[dos_text.TILE.get(c) for c in l.replace("...", "\u2025.")] for l in p]
            if any(map(any, rows)) and all(all(t is None or t == b[i][j] for j, t in enumerate(r)) for i, r in enumerate(rows)):
                return n, k
    return None


def read(g, key="a", most=12):
    """what is said: A (or B) after each page"""
    out = []
    for _ in range(most):
        s = shown(g)
        if s is None or out and out[-1] == s:
            break
        out.append(s)
        more = g.r(g.sym["dlg_state"]) or g.r(g.sym["dlg_nextf"])
        g.press(key), g.wait(80)
        if not more:
            break
    return out


def pages(*names):
    return [(X[n], k) for n in names for k in range(len(TEXTS[X[n]]))]


def castle(entrance, **k):
    g = Game(**dict(dict(classes="0,3,4,5", level=20, gold=5000), **k))
    g.warp(entrance), g.wait(200)
    return g


def person_(g, k):
    return next((person(g, i) for i in range(15) if g.r(g.sym["mapobj"] + 16 * i) == k), None)


def go_out(g):
    """by the door to the world"""
    T, prop = squares(g), g.sym["tileset_prop"]
    doors = {(x, y) for y, r in enumerate(T) for x, t in enumerate(r) if g.r(prop + 2 * t) & 0xC0 in (0x40, 0xC0)}
    walk(g, lambda x, y: (x, y) in doors)
    g.wait(150)


def teachers():
    g = castle(1)
    check(g.r(g.sym["cur_map"]) == 0, "in Cornelia: map %d" % g.r(g.sym["cur_map"]))
    for k, n in ((0x21, "GEAR"), (0x24, "MAGIC"), (0x27, "ITEMS"), (0x28, "MONSTERS")) if "short" not in PARTS else ():
        for key in "ab":
            h = g.clone()
            p = person_(h, k)
            check(p and walk(h, p, beside=True), "a way to the one for %s at %s" % (n, p))
            h.press("a"), h.wait(110)
            said = read(h, key)
            check(said == (pages("ASK_" + n, n) if key == "a" else pages("ASK_" + n)), "%s after %s: %d pages" % (n, "yes" if key == "a" else "no", len(said)))
            check(h.badvram[0] == 0, "no writes to the screen at a wrong time")
            if key == "b":                              # nothing of it is left: the next talk is no question
                old = person_(h, 0x39)
                if old and walk(h, old, beside=True):
                    h.press("a"), h.wait(110)
                    check(h.r(h.sym["soc_ask"]) == 0 and shown(h), "the next one only talks")
    # the Chancellor
    g = castle(CASTLE)
    m = {tuple((x, y)): t for y, r in enumerate(squares(g)) for x, t in enumerate(r)}
    up = [p for p, t in m.items() if g.r(g.sym["tileset_prop"] + 2 * t) & 0xC0 == 0x80 and P[0x2D00 + 0x80 + g.r(g.sym["tileset_prop"] + 2 * t + 1)] == 24]
    check(g.r(g.sym["cur_map"]) == 8 and up, "in the castle: map %d, stairs %s" % (g.r(g.sym["cur_map"]), up))
    walk(g, lambda x, y: (x, y) in up), g.wait(200)
    p = person_(g, 0x2D)
    check(g.r(g.sym["cur_map"]) == 24 and p, "the Chancellor is in the throne room: %s" % (p,))
    check(walk(g, p, beside=True), "a way to him")
    g.press("a"), g.wait(110)
    check(read(g) == pages("CHANCELLOR"), "he speaks of the dancer")
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")


def bridge():
    scene = soc.SCENE
    g = castle(CASTLE)
    S = g.sym
    h = g.clone()
    h.w(S["bridge_vis"], 0), h.w(S["bridgescene"], 0), go_out(h)
    check(not h.r(S["mapflags"]) & 1, "before the king's order the castle leads to the world")
    h = g.clone()
    h.w(S["bridge_vis"], 1), h.w(S["bridgescene"], 1), go_out(h)
    check(not h.r(S["mapflags"]) & 1, "nor when it was crossed already (saves of older builds)")
    g.w(S["bridge_vis"], 1), g.w(S["bridgescene"], 0), go_out(g)
    check(n_of(g) == scene and here(g) == tuple(floor(g)["starts"][0]), "after it: the men at the bridge")
    a = dict(objects(g))
    check(len(a) == 10, "ten men: %d" % len(a))
    check(g.r(S["tune_on"]) == 2, "with music of their own")
    blows = {g.r(0x4000) for _ in ()}
    seen, moved, at_, shots = [], 0, 0, {}
    was = {k: person(g, k) for k in range(15) if g.r(S["mapobj"] + 16 * k)}
    for f in range(4000):
        g.wait(1)
        if f == 60 and "-v" in sys.argv:
            g.shot("/tmp/scene_a.png")
        if not g.r(S["mapflags"]) & 1:
            break
        now = {k: person(g, k) for k in range(15) if g.r(S["mapobj"] + 16 * k)}
        moved += sum(now[k] != was.get(k, now[k]) for k in now)
        was = now
        if f % 10 == 0:
            s = shown(g)
            if s and s not in seen:
                seen.append(s)
                at_ = f
                if len(seen) == 2 and "-v" in sys.argv:
                    g.shot("/tmp/scene_b.png")
            if s and f - at_ > 60:
                g.press("a"), g.wait(30)
                at_ = f
    told = [TEXTS[n][k][0] for n, k in seen]
    check(len(seen) == 3 and told[0].startswith("Orders") and told[1].startswith("What does") and told[2].startswith("The four"), "three things are said: %s" % told)
    check(moved > 20, "the men walk about: %d squares" % moved)
    check(not g.r(S["mapflags"]) & 1 and g.r(S["soc_ev"] + 1) == 0, "then the party is on the world map: %d frames" % f)
    p = g.r(S["ow_scroll_x"]) + 7, g.r(S["ow_scroll_y"]) + 7
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
    g.warp(CASTLE), g.wait(200), go_out(g)
    check(not g.r(S["mapflags"]) & 1, "only once")
    print("on the world at", p)


def songs():
    g = castle(CASTLE)
    S = g.sym
    g.w(S["music_track"], 0x69), g.wait(600)
    check(g.r(S["tune_on"]) == 2, "the lute goes on")
    was = g.r(S["dlgmusic_backup"])
    g.w(S["music_track"], 0x6A), g.wait(60)
    check(g.r(S["tune_on"]) == 2, "the crystals")
    n = 0
    while g.r(S["tune_on"]) and n < 2000:
        g.wait(1)
        n += 1
    g.wait(3)
    check(300 < n < 1500 and g.r(S["tune_on"]) == 0, "once, then the music of the map: after %d frames" % n)


def n_of(g):
    return floor(g)["n"] if floor(g) else 0


for p in [q for q in PARTS if q != "short"] or ("teachers", "bridge", "songs"):
    globals()[p]()
done()
