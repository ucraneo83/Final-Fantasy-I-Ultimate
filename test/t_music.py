"""Which song plays where: the original's, and those that only Dawn of Souls has (battles with bosses, churches, old castles).
python3 test/t_music.py"""
import os
import sys
from soul import *

sys.path.insert(0, os.path.join(ROOT, "tools"))
import soc

GBA_ = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()

names = scores()
check(len(names) == 24 and all(rows[0] for rows in names.values()), "24 songs in the ROM of the original")

# ---- battles: common ones, the fiends (twice), Chaos, the vampire, Astos, the pirates, Garland
FIGHTS = {0x00: 0x50, 0x30: 0x50, 0x73: 0x61, 0x74: 0x62, 0x75: 0x61, 0x76: 0x62, 0x77: 0x62, 0x78: 0x61, 0x79: 0x62, 0x7A: 0x61, 0x7B: 0x63, 0x7C: 0x60, 0x7D: 0x60,
          0x7E: 0x50, 0x7F: 0x60}
for f, song in FIGHTS.items():
    g = Game(level=50, classes="0,0,3,4", spells="all")
    g.battle(f), g.wait(300)
    check(playing(g) == {song}, "battle %02X: %s" % (f, ["%02X" % k for k in playing(g)]))

# ---- after it: the victory, then the music of the map again (from the world: Garland, a fiend)
for f in (0x7F, 0x73):
    g = Game(level=50, classes="0,0,3,4", spells="all")
    g.wait(200)
    S, before, heard = g.sym, playing(g), []
    g.battle(f), g.wait(300)
    for k in range(9):                                                  # (they fall at the first blow)
        if g.r(S["btl_enemyIDs"] + k) != 0xFF:
            g.w16(S["btl_enemystats"] + 20 * k + S["en_hp"], 1)
    for i in range(9000):
        g.hold("a" if i % 10 < 4 else ""), g.step()
        if i % 5 == 0:
            now = playing(g)
            if now and now != (heard or [0])[-1]:
                heard.append(now)
            if g.bank not in (0x0B, 0x0C) and now == before:
                break
    check(heard[0] == {FIGHTS[f]} and any(0x53 in k for k in heard) and heard[-1] == before, "battle %02X, won: %s" % (f, [["%02X" % x for x in k] for k in heard]))

# ---- shops of every kind
g = Game(level=20, classes="0,3,4,5", gold=5000)
g.warp(1), g.wait(200)
for i, what in ((1, "weapons"), (11, "armor"), (21, "white magic"), (31, "black magic"), (soc.CLINIC, "church"), (soc.INN, "inn"), (61, "things")):
    h = g.clone()
    h.shop(i), h.wait(200)
    check(playing(h) == {0x64 if what == "church" else 0x4F}, "%s: %s" % (what, ["%02X" % k for k in playing(h)]))

# ---- the maps: what the original has there
P = open(VANILLA, "rb").read()[16:]
world = Game(level=20, classes="0,3,4,5", gold=5000)
world.wait(200)
OWN = open(os.path.join(ROOT, "src/gba/map_tracks.bin"), "rb").read()
check(set(OWN) == {0, 0x66} and sum(map(bool, OWN)) == 4, "The Ruined Castle plays in %d maps" % sum(map(bool, OWN)))
SONG = (0x47, 0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4D, 0x4E)
for e in range(32):
    m = P[0x2C40 + e]
    h = world.clone()
    h.warp(e), h.wait(260)
    if h.r(h.sym["mapflags"]) & 1 and h.r(h.sym["cur_map"]) == m:      # (two entrances without a map lead to extra dungeons)
        want = OWN[m] or SONG[P[0x2CC0 + m]]
        check(want in playing(h), "map %d: %s, not %02X" % (m, ["%02X" % k for k in playing(h)], want) if want not in playing(h) else "map %d: %02X" % (m, want))

# ---- the floors of the extra dungeons
for k, f in enumerate(FLOORS):
    want = soc.TRACK[GBA_[soc.G_WARPS + 8 * f["n"] + 4]] if k % 6 == 0 or f["n"] in (126, 174, 176) else None
    if want is None:
        continue
    h = visit(3 if f["n"] >= 170 or f["n"] <= 134 else 2)
    S = h.sym
    h.w(S["soc_floor"], 3)
    for i, b in enumerate((12, k, 0, 0)):
        h.w(0x6CC0 + i, b)
    h.w16(S["soc_ev"], 0x6CC0), h.wait(300)
    check(h.r(S["cur_map"]) == 0x80 + k and want in playing(h), "floor %d (map %d): %s, %02X" % (k, f["n"], ["%02X" % x for x in playing(h)], want))
done()
