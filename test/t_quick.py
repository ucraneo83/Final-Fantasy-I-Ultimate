"""The game in QuickNES (what RetroArch runs on Android and the Steam Deck) beside our own NES: the same pads at the same frames, and the
same picture, point by point, in each scene.   python3 test/t_quick.py [scene ...] [-v]     (needs test/nes/qnes.py's core; SHOTS=dir)"""
import numpy as np
from common import *
import mksave
import soul
from qnes import QNes, CORE

ROMF = os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes")
SHOTS = os.environ.get("SHOTS")
if not os.path.exists(CORE):
    raise SystemExit("no QuickNES core at %s (test/nes/qnes.py says how to make it)" % CORE)


class Quick(QNes):
    """QuickNES with the short cuts of Game: they only write to the memory and press the pads"""
    battle, warp, shop, go_on = Game.battle, Game.warp, Game.shop, Game.go_on
    ult = True

    def __init__(s, sav=None):
        super().__init__(ROMF, sav)
        s.sym, s.bk = labels()


class Both:
    """the two machines side by side"""
    def __init__(s, sav=None):
        s.a, s.b = Game(sav=sav if sav else False), Quick(sav)
        if sav:
            s.b.go_on()
        s.sym = s.a.sym
        for g in (s.a, s.b):                            # (the same dice: they come from the battery memory)
            g.w16(s.sym["u_rnd"], 0x1234), g.w(s.sym["btl_rngstate"], 0x55)

    def do(s, *steps):
        """numbers = frames, words = pads, functions = what is written to both"""
        for x in steps:
            for g in (s.a, s.b):
                g.step(x) if isinstance(x, int) else x(g) if callable(x) else (g.press(x), g.step(12))
        return s

    def differ(s):
        """how many points are not the same: each colour of ours stands for one of the other's"""
        p = np.frombuffer(bytes(s.a.fb), np.uint8).reshape(240, 256)[8:232] & 63
        q = s.b.rows()
        q = q[(q.shape[0] - 224) // 2:][:224]
        x = (256 - q.shape[1]) // 2
        p, n = p[:, x:256 - x], 0
        for c in np.unique(p):
            v = q[p == c]
            n += len(v) - np.unique(v, return_counts=True)[1].max()
        return int(n)

    def same(s, what, most=0, late=3):
        """is the picture the same (up to `late` frames of one machine behind the other)?"""
        d = s.differ()
        for g in (s.a, s.b):                            # (which one is behind is seen by waiting)
            if d <= most:
                break
            for _ in range(late):
                g.step(1)
                d = min(d, s.differ())
                if d <= most:
                    break
        if SHOTS:
            s.a.shot("%s/%s_a.png" % (SHOTS, what.replace(" ", "_"))), s.b.shot("%s/%s_b.png" % (SHOTS, what.replace(" ", "_")))
        return check(d <= most, "%s: %d points differ" % (what, d))


def save(**k):
    return mksave.make(**{a: str(b) for a, b in dict(dict(classes="0,3,4,5", level=30, gold=50000, spells="all", items="heal:5,lute:1,crown:1"), **k).items()})


def title():
    """the title and the film to its end with nobody at the pad"""
    t = Both()
    bad = seen = 0
    for k in range(7700 // 25):
        t.do(25)
        n = 25 * (k + 1)
        # (while the logo ripples in and the ribbon slides, each line has its own place: QuickNES changes some of them a line sooner or later)
        if t.differ() > (3000 if 300 < n < 650 or n > 7550 else 300):
            t.a.step(1)
            d = t.differ()
            t.b.step(1)
            if min(d, t.differ()) > (3000 if 300 < n < 650 or n > 7550 else 300):
                bad += 1
                if VERBOSE or bad < 4:
                    print("  frame %d: %d points" % (25 * (k + 1), d))
                    if SHOTS:
                        t.a.shot("%s/film%d_a.png" % (SHOTS, k)), t.b.shot("%s/film%d_b.png" % (SHOTS, k))
        seen += 1
    check(bad <= 2, "title and film: %d of %d looks are not the same" % (bad, seen))
    t.do("start", 90)
    t.same("the menu of the title")


def new():
    t = Both()
    t.do(300, "start", 100, "down", "a", 200)
    t.same("the four of a new game", 60)


def maps():
    t = Both(save())
    t.do(60)
    t.same("world map", 40)
    for d in ("right", "right", "down"):
        t.do(lambda g: (g.hold(d), g.step(16), g.hold("")), 20)
    t.same("three steps on", 40)
    for e, n in ((1, "Cornelia"), (8, "a castle"), (20, "a cave"), (3, "Elfheim")):
        u = Both(save())
        u.do(60, lambda g: g.warp(e), 220)
        u.same(n, 40)


def menus():
    t = Both(save(armor="0:32*,1:40*", weapons="0:39*,1:12*"))
    S = t.sym
    t.do(60, "start", 90).same("main menu")
    t.do("a", 70).same("items")
    t.do("b", 70, "down", "a", 40, "a", 70).same("magic")
    t.do("b", 70, "b", 40, "start", 90, "down", "down", "a", 40, "a", 70).same("equip")
    t.do("b", 70, "b", 60, "b", 90, "start", 90, "up", "up", "a", 80).same("config")
    t.do(lambda g: [g.w(S["bestiary"] + k, 255) for k in range(25)], "down", "down", "down", "down", "a", 100).same("bestiary, the list")
    t.do("a", 100).same("a page of the bestiary")
    for m in (127, 128, 139, 143, 170):
        t.do(lambda g: g.w(S["bs_cur"], m - 1), "right", 60).same("the page of number %d" % (m + 1))


def shops():
    for i, n in ((1, "weapons"), (11, "armor"), (21, "white magic"), (41, "clinic"), (51, "inn"), (61, "items")):
        t = Both(save())
        t.do(60, lambda g: g.shop(i), 160).same("shop: " + n)


def battles():
    for f, n in ((0, "goblins"), (0x0E, "a larger group"), (0x7A, "Lich"), (0x7E, "Garland's battle"), (0x7B, "Chaos")):
        t = Both(save())
        t.do(60, lambda g: g.battle(f), 420).same("battle: " + n, 30)
        t.do("a", 20, "a", 20, "a", 30, "a", 20, "a", 30, "a", 20, "a", 30, "a", 20, 200)
        t.same("battle: %s, the first round" % n, 400, 12)


def dungeons():
    S = labels()[0]
    for d in (0, 1, 3):
        t = Both(save(level=99))

        def enter(g):
            for o in soul.ORBS:
                g.w(S[o], 1)
            g.w(S["item_canoe"], 1), g.w(S["ow_scroll_x"], soul.CAVE[d][0] - 7), g.w(S["ow_scroll_y"], soul.CAVE[d][1] + 1 - 7)
            if d == 3:
                g.w(S["has_canoe"], 1), g.w(S["vehicle"], 2), g.w(S["vehicle_next"], 2)
        t.do(60, enter, "start", 90, "b", 150).same("before the cave of dungeon %d" % d, 40)
        t.do(lambda g: (g.hold("up"), g.step(14), g.hold("")), 260, lambda g: g.w16(S["soc_seed"], 77)).same("inside of dungeon %d" % d, 40)
        for n in ((135, 138, 139), (140, 149, 142), (), (188, 183, 176, 200, 153))[d]:
            m = next(k for k, f in enumerate(soul.FLOORS) if f["n"] == n)

            def jump(g):
                import t_deep
                t_deep.do(g, 12, m, 0)
            t.do(jump, 300).same("floor %d" % n, 60, 8)


def puzzle():
    import t_puzzle_play as Z
    S = labels()[0]
    t = Both(save())

    def ship(g):
        for n, v in dict(vehicle=4, vehicle_next=4, ship_vis=1, ship_x=98, ship_y=164, ow_scroll_x=98 - 7, ow_scroll_y=164 - 7).items():
            g.w(S[n], v)
    t.do(60, ship, "start", 90, "b", 150).same("on the ship", 40)
    t.do(Z.keys).same("the puzzle is offered", 40)
    t.do("a", 120).same("the puzzle", 40)


def saves():
    """saved in QuickNES, loaded in both"""
    q = Quick(save())
    q.go_on()
    q.w(q.sym["gold"], 77) if "gold" in q.sym else q.w(0x601C, 77)
    for x in ("start", 90, "up", "a", 110, "a", 80, "a", 60, "b", 120):
        q.step(x) if isinstance(x, int) else (q.press(x), q.step(12))
    kept = bytes(q.wram)
    b = bytearray(b"\xFF" * 0x2000)
    b[0x400:0xBD3] = kept[0x400:0xBD3]
    g = Game(sav=bytes(b))
    check(g.r(0x601C) == 77 and g.r(g.sym["cur_file"]) == 1, "saved in QuickNES (%d bytes), loaded in our own" % len(kept))


ALL = dict(title=title, new=new, maps=maps, menus=menus, shops=shops, battles=battles, dungeons=dungeons, puzzle=puzzle, saves=saves)
PARTS = [a for a in ARGS if a in ALL]
if PARTS:
    for p in PARTS:
        ALL[p]()
    done()
else:                                                   # (the core has one game in each process, and Both starts several)
    import subprocess
    bad = 0
    for p in ALL:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), p] + (["-v"] if VERBOSE else []), capture_output=True, text=True)
        print(p.ljust(9), (r.stdout + r.stderr).strip().split("\n")[-1] if not VERBOSE else r.stdout + r.stderr, flush=True)
        bad += r.returncode != 0
    print("%s  t_quick.py: %d checks, %d failed" % ("FAIL" if bad else "PASS", len(ALL), bad))
    sys.exit(bad > 0)
