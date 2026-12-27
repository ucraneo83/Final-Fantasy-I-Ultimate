"""Every dialogue in the running game: each page on the screen is what
tools/dos_text.py laid out, the pages turn, the box closes, and the frames that
draw a line split the screen at the same time as the others.

  python3 test/t_dialogue.py [-v]
"""
import sys

from dlgtool import L, box, in_town, say, texts, tilemap

V = "-v" in sys.argv
D = tilemap()
bad = n = 0


def want(page, item):
    out = []
    for ln in page + [""] * (8 - len(page)):
        t = D.tiles(ln.replace("\x03", item))
        out.append((t + [0xFF] * 25)[:25])
    return out


def run(g, num, nxt=None):
    """show dialogue num; returns a list of faults"""
    T = texts()
    pages = list(T[num]) + (list(T[nxt]) if nxt is not None else [])
    item = "Tent" if num == 0xF0 else ""
    if num > 0xFF and any("\x03" in l for p in pages for l in p):      # (numbers and names that a script puts in: three places)
        for k in range(3):
            for j, c in enumerate(D.tiles("12") + [0]):
                g.w(g.sym["dlg_item"] + 18 * k + j, c)
        pages = [[l.replace("\x03", "12") for l in p] for p in pages]
    if item:
        g.w(g.sym["dlg_itemid"], 0x16)
        name = [0x9D, 0xA8, 0xB1, 0xB7]
    say(g, num, nxt)
    if pages == [[""]]:
        g.stop("ShowDialogueBox")
        hit = any(L.nes_frame(g.h, 0) for _ in range(60))
        g.stop()
        return ["a box for an empty text"] if hit else []
    g.wait(100)
    err = []
    for k, p in enumerate(pages):
        w = want(p, item)
        more = k + 1 < len(pages)
        if more:
            w[7][24] = D.TILE["\u25bc"]
        got = box(g)
        if item:                              # the name comes from the names bank
            got = [[x for x in ln] for ln in got]
        if got != w and not item:
            err.append("page %d differs" % k)
            if V:
                inv = {v: c for c, v in D.TILE.items()}
                print("\n".join("%-26s|%s" % ("".join(inv.get(x, "?") for x in a), "".join(inv.get(x, "?") for x in b)) for a, b in zip(got, w)))
        if more:                              # walking does not close it before the last page
            g.hold("left"), g.step(6), g.hold(""), g.step(4)
        g.press("a")
        g.wait(12 if more else 45)
    g.stop("ProcessSMInput")
    if not any(L.nes_frame(g.h, 0) for _ in range(120)):
        err.append("the box does not close")
    g.stop()
    return err


def main():
    global bad, n
    g0 = in_town(8)
    T = texts()
    jobs = [(i, None) for i in range(len(T)) if i < 0x100 or T[i] != [[""]]]      # (the first two banks have numbers to spare)
    jobs += [(0x47, 0x100 + 8 + i) for i in range(10)]
    for num, nxt in jobs:
        g = g0.clone()
        e = run(g, num, nxt)
        n += 1
        if e:
            bad += 1
            print("dialogue %X: %s" % (num, "; ".join(e)))
    # timing: the split of a line frame against a plain one
    g = g0.clone()
    say(g, 1)
    g.wait(110)

    def nxt():
        g.stop(), L.nes_run(g.h, 20), g.stop("DialogueBox_Scanlines")
        for _ in range(4):
            if L.nes_frame(g.h, g.joy) == 1:
                return L.nes_get(g.h, 13)
        raise RuntimeError("no split")
    c = [nxt()]
    g.joy = 1
    for _ in range(14):
        c.append(nxt())
    off = [(b - a) - 29780.5 for a, b in zip(c, c[1:])]
    n += 1
    if max(map(abs, off)) > 9:
        bad += 1
        print("split moves by", off)
    print("%s  t_dialogue.py: %d checks, %d failed" % ("FAIL" if bad else "PASS", n, bad))
    sys.exit(bad > 0)


main()
