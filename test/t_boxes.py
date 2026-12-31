"""The boxes of a battle: who, against whom, what comes of it.  Every name of a monster with everything that can stand beside it: both are
whole, the boxes are whole, and every name begins in the same column (up to build 34 those of 11 letters or more began one before).
And that music leaves the memory alone in which a text box counts its rows (up to build 34 its upper edge was missing under the new songs).

  python3 test/t_boxes.py [names|music] [-v]
"""
import t_names as T
from soul import *

R = lambda p: open(os.path.join(ROOT, "src/gba", p), "rb").read()
FAR = {("Yamatano Orochi", "Thunderbolt"), ("Yellow Dragon", "Thunderbolt")}         # no line has room for both: the end of the name is covered


def attacks(m):
    """the special attacks and spells of monster m"""
    if m < 128:
        prg = open(os.path.expanduser("~/ff1-roms/ff1.nes"), "rb").read()[16:]
        a = prg[0x30520 + 20 * m + 7]
        r = prg[0x31020 + 16 * a:0x31030 + 16 * a]
    else:
        a = R("soc_stats.bin")[20 * (m - 128) + 7]
        r = R("soc_ai.bin")[16 * (a - 44):16 * (a - 43)] if 44 <= a < 255 else b"\xff" * 16
    if a == 255:
        return []
    return [T.NAMES[k] for k in ["S%02X" % x for x in r[2:10]] + ["A%02X" % x for x in r[11:15]] if k in T.NAMES]


def names():
    g0 = Game(classes="0,3,4,5", level=20)
    g0.battle(0), g0.wait(420)
    for a in range(384):                                            # the menu of the battle away
        g0.w(g0.sym["btl_msgbuffer"] + a, 0)
    tiles, moved, bad = T.D.tiles, set(), []
    for m in range(195):
        nm = T.NAMES["M%02X" % m]
        if not nm.strip():
            continue
        for t in sorted({"Missed!", "9 Hits!", "16 Hits!", "20DMG", "9999DMG", *attacks(m)}):
            if (nm, t) in FAR:
                continue
            g = g0.clone()
            for k, x in ((0, nm), (2, nm), (1, t), (3, t)):             # the order of a real attack
                T.box(g, k, tiles(x))
            b = T.buffer(g)
            short = t[:-1] if t[-1] == "!" and len(nm) + len(t) > 21 else t
            col = 1 if len(nm) + len(short) <= 21 else 0
            for y in (2, 5):
                row, x0 = b[y], b[y].find(bytes(tiles(nm)))
                x1 = row.find(bytes(tiles(short)), max(x0, 0) + len(nm))
                ok = x0 == col + 1 and x1 > 0
                ok = ok and b[y - 1][col] == 0xF7 and row[col] == 0xFA and b[y + 1][col] == 0xFC and (col == 0 or not row[0])
                ok = ok and b[y - 1][x1 - 1] == 0xF7 and row[x1 - 1] == 0xFA and b[y + 1][x1 - 1] == 0xFC and x1 - 1 > x0 + len(nm) - 1
                end = max(x1 + len(short), x1 + 6)
                ok = ok and end <= 24 and b[y - 1][end] == 0xF9 and row[end] == 0xFB and b[y + 1][end] == 0xFE and not any(row[end + 1:])
                if not ok:
                    bad.append((nm, t, y, row.hex()))
            if not col:
                moved.add((nm, t))
    check(not bad, "names and what stands beside them: %d wrong: %s" % (len(bad), bad[:4]))
    print("a column further to the left (no other room):", sorted(moved))


def music():
    keep = [0x10 + k for k in range(16) if k not in (0, 1, 8, 9, 14)]                  # (these five the original's player uses itself)
    for track in (0x64, 0x66, 0x68, 0x6A, 0x6B, 0x60, 0x61, 0x62, 0x63):
        g = Game(level=20, classes="0,3,4,5")
        S = g.sym
        g.warp(1), g.wait(200)
        g.w(S["music_track"], track)
        g.sub("CallMusicPlay_L" if "CallMusicPlay_L" in S else "CallMusicPlay")
        for k in keep:
            g.w(k, 0xA0 + (k & 15))
        for _ in range(700):
            g.sub("CallMusicPlay_L" if "CallMusicPlay_L" in S else "CallMusicPlay")
        check(g.r(S["tune_on"]) and all(g.r(k) == 0xA0 + (k & 15) for k in keep), "song %02X: %s" % (track, bytes(g.r(k) for k in keep).hex()))


for p in PARTS or ("names", "music"):
    globals()[p]()
done()
