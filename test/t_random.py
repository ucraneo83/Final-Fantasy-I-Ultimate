"""Random buttons in battles and in the menus: nothing crashes, nothing is written to
the screen outside of vblank, the numbers stay in range and no weapon or armor is
lost or made.   python3 test/t_random.py [-v] [seeds] [-1/4: the first quarter of them]
"""
import random
from multiprocessing import Pool
from common import *

CH, MP, BAG = lambda c: 0x6100 + 64 * c, lambda c: 0x6320 + 64 * c, 0x6020
SHOW = "-v" in ARGS

def pieces(g):
    n = [g.r(BAG + i) for i in range(0xC7)]
    for c in range(4):
        for k in range(8):
            v = g.r(CH(c) + 0x18 + k)
            if v:
                n[(v & 0x7F) + (0x40 if k == 0 else 0x80)] += 1
    return n[0x41:]

def bad(g, n0):
    for c in range(4):
        b = CH(c)
        hp, mx, mp, mm = g.r16(b + 0xA), g.r16(b + 0xC), g.r16(MP(c)), g.r16(MP(c) + 2)
        if hp > mx or mx > 999 or mp > mm or mm > 999 or g.r(b + 0x26) > 98 or g.r(b) > 11 or max(g.r(b + 0x10 + k) for k in range(5)) > 99:
            return f"character {c}: HP {hp}/{mx} MP {mp}/{mm} level {g.r(b + 0x26) + 1} class {g.r(b)}"
        if any(g.r(b + 0x18 + k) for k in (1, 2, 3)):
            return f"character {c}: gear in an unused slot"
    if pieces(g) != n0:
        return "weapons or armor changed: " + str([(hex(i + 0x41), a, b) for i, (a, b) in enumerate(zip(n0, pieces(g))) if a != b])
    if g.badvram[0]:
        return f"vram written at the wrong time {g.badvram}"

def play(seed):
    R = random.Random(seed)
    g = Game(classes=",".join(str(R.randrange(12)) for _ in range(4)), level=R.randrange(1, 51), spells="all", items="heal:50,pure:50,soft:20,tent:9,cabin:9,house:9")
    o = 0x10 * 0x4000 + (g.sym["u_drops"] & 0x3FFF)
    for k in range(256):                            # (no drops: the pieces are counted)
        g.prg[o + k] = 0
    S = g.sym
    for i in range(0x41, 0xC7):
        g.w(BAG + i, R.choice((0, 0, 1, 2)))
    for c in range(4):
        g.w(CH(c) + 0x26, R.randrange(99))
        g.w16(MP(c), 300), g.w16(MP(c) + 2, 300)
    g.w(S["respondrate"], 7)
    g.trap("EnterOverworldLoop"), g.trap("U_Film"), g.trap("EnterTitleScreen")
    n0, log = pieces(g), []
    battles = menus = levels = over = 0
    for part in range(24):
        keep = g.clone()
        g.hits()
        if R.random() < .6:
            f = R.randrange(0x73) | R.choice((0, 0x80))
            g.battle(f), g.step(200)
            battles += 1
            end = False
            for i in range(700):
                g.press(R.choice(["a"] * 6 + ["down", "down", "up", "left", "right", "b"]), R.randrange(2, 5), R.randrange(2, 14))
                h = g.hits()
                if h:
                    end = True
                    if any(x[0] != 0 for x in h):       # the party was beaten: back to before
                        over += 1
                        end = False
                    break
            if not end:                                 # (or the battle was too long)
                g.restore(keep)
                n0 = pieces(g)
                g.step(1)
                R.random()
                continue
            g.step(100)
            what = f"battle {f:02X}"
        else:
            menus += 1
            g.press("start"), g.step(60)
            for i in range(120):
                g.press(R.choice(["a", "a", "a", "down", "down", "up", "left", "right", "b"]), R.randrange(2, 5), R.randrange(4, 40))
            for i in range(9):
                g.press("b", 3, 60)
            what = "menu"
        w = bad(g, n0)
        if w:
            return seed, f"{what} (part {part}): {w}", ""
        for c in range(4):                              # the dead come back for the next part
            if g.r(CH(c) + 1) or R.random() < .1:
                g.w(CH(c) + 1, 0), g.w16(CH(c) + 0xA, g.r16(CH(c) + 0xC))
    return seed, None, f"{battles} battles ({over} lost), {menus} menus, levels {[g.r(CH(c) + 0x26) + 1 for c in range(4)]}"

if __name__ == "__main__":
    n = int(next((a for a in ARGS if a.isdigit()), 24))
    k, m = next((map(int, a[1:].split("/")) for a in ARGS if "/" in a), (1, 1))
    with Pool(int(os.environ.get("JOBS", min(16, os.cpu_count())))) as p:
        for s, why, info in p.imap(play, range(k - 1, n, m)):
            check(why is None, f"seed {s}: {why or info}")
    done()
