"""Where every item, weapon and armor comes from: in the normal game the same ones as in that of Dawn of Souls, and none that it
keeps for its extra dungeons; in those the same ones, too.   python3 test/t_sources.py [-v]"""
import struct, sys
from common import *
ns = {"__file__": os.path.join(ROOT, "tools/dos_data.py"), "__name__": "dos_data"}
sys.path.insert(0, os.path.join(ROOT, "tools"))
exec(open(os.path.join(ROOT, "tools/dos_data.py")).read().split("\ndef element(")[0], ns)
G = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
PRG = open(VANILLA, "rb").read()[16:]
RD = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
NAME = {int(l[1:3], 16): l[4:].strip() for l in RD("names_plain.txt").decode().split("\n") if l[:1] == "I"}
ITEM, WEP, ARM, END = 0x16, 0x41, 0x81, 0xC7
ALL = list(range(ITEM, ITEM + 43)) + list(range(WEP, WEP + 64)) + list(range(ARM, END))
u, first = struct.unpack_from, {1: ITEM, 2: WEP, 3: ARM}
gba = {i: set() for i in ALL}
here = {i: set() for i in ALL}
# Dawn of Souls: shops, chests on the maps of the normal game (0-119), monsters 0-127
for n in range(38):
    a = u("<I", G, ns["G_SHOP"] + 8 * n + 4)[0] & 0xFFFFFF
    k = {0xFE: 1, 0xFD: 2, 0xFC: 3}.get(G[a])
    for x in G[a + 1:a + 1 + (G[ns["G_SHOP"] + 8 * n] & 15)] if k else ():
        gba[first[k] + x - 1].add("shop")
chests = set()
for m in range(119):
    w, i = u("<900H", G, u("<I", G, 0x1E4F40 + 4 * m)[0] & 0xFFFFFF), 5
    while w[i] != 0xFFFF and i < 880:
        if w[i] == 3:
            chests.add(w[i + 1])
        i += 8 if w[i] == 2 else 4
for c in chests:
    r = G[ns["G_CHEST"] + 4 * c:][:4]
    if r[3] & 0x80 and r[0] in first:
        gba[first[r[0]] + r[1] - 1].add("chest")
for m in range(128):
    r = G[ns["G_ENEMY"] + 32 * m:][:32]
    if r[28]:
        gba[first[r[26]] + r[27] - 1].add("monster")
# this game
shops, ch, drops = RD("shops.bin"), RD("chests.bin"), RD("drops.bin")
import soc
FAIR = set(soc.FAIR.values())
for n in ns["SHOPS"]:
    o = u("<H", shops, 2 * n)[0] - 0x8300
    for x in (shops[o:o + 5] + b"\0").split(b"\0")[0] if not 21 <= n <= 40 and n not in FAIR else ():     # (5 at most; 21-40: magic)
        here[x].add("shop")
used = {PRG[0x801 + 2 * k] for k in range(1024) if PRG[0x800 + 2 * k] & 0x1E == 8}
for n in used:
    if ch[256 + n] == 255 and ch[n] in here:
        here[ch[n]].add("chest")
for m in range(128):
    if drops[2 * m + 1]:
        here[drops[2 * m]].add("monster")
check(len(chests) > 200 and len(used) > 200, "%d chests there, %d here" % (len(chests), len(used)))
for i in ALL:
    check(bool(gba[i]) == bool(here[i]), "%s: %s" % (NAME[i], sorted(here[i]) or "not in the normal game") + ("" if bool(gba[i]) == bool(here[i]) else ", but there %s" % sorted(gba[i])))
print("%d can be found, %d cannot (in Dawn of Souls only in the extra dungeons, or from somebody)" % (sum(map(bool, here.values())), sum(not x for x in here.values())))

# the extra dungeons: chests of each depth, the one of the last floor, the shops of the fair, monsters 128-194
import soc
gba2, here2 = {i: set() for i in ALL}, {i: set() for i in ALL}
ITEMS, row = RD("soc_items.bin"), 0
for d, D in enumerate(soc.DUNGEONS):
    for k in range(max(D["fixed"])):
        a = u("<I", G, D["things"] + 4 * k)[0] & 0xFFFFFF
        there = [G[a + 4 * j:a + 4 * j + 4] for j in range((4, 5, 10, 10)[d])] if a else []
        if k + 1 == max(D["fixed"]):
            there = [G[ns["G_CHEST"] + 4 * D["last"]:][:4]]
        there = [first[r[0]] + r[1] - 1 if r[3] == 0x80 else (r[0] | r[1] << 8 | r[2] << 16,) for r in there]
        mine = [(a if b == 0xFF else (1000 * a,) if b == 0xFE else (a | b << 8,)) for a, b in zip(ITEMS[20 * row:20 * row + 20:2], ITEMS[20 * row + 1:20 * row + 20:2])]
        row += 1
        check(set(there or [(0,)]) == set(mine), "dungeon %d, floor %d: %s" % (d, k + 1, [NAME[x] if x in NAME else x for x in mine]) + ("" if set(there or [(0,)]) == set(mine) else ", there %s" % there))
        for to, l in ((gba2, there), (here2, mine)):
            for x in l:
                if x in to:
                    to[x].add("chest %d-%d" % (d, k + 1))
for n, mine in soc.FAIR.items():
    a = u("<I", G, ns["G_SHOP"] + 8 * n + 4)[0] & 0xFFFFFF
    k = {0xFE: 1, 0xFD: 2, 0xFC: 3}.get(G[a])
    if k:
        l = {first[k] + x - 1 for x in G[a + 1:a + 1 + (G[ns["G_SHOP"] + 8 * n] & 15)]}
        o = u("<H", shops, 2 * mine)[0] - 0x8300
        m = set((shops[o:o + 5] + b"\0").split(b"\0")[0])
        check(l == m, "shop %d of the fair: %s" % (n, [NAME[x] for x in m]))
        for to, q in ((gba2, l), (here2, m)):
            for x in q:
                to[x].add("fair")
more = RD("soc_more.bin")
for m in range(67):
    r, q = G[ns["G_ENEMY"] + 32 * (128 + m):][:32], more[134 + 2 * m:136 + 2 * m]
    want = (first[r[26]] + r[27] - 1, r[28]) if r[28] and r[26] else (0, 0)
    check(tuple(q) == want, "monster %d leaves %s (%d)" % (128 + m, NAME.get(q[0], "nothing"), q[1]))
    if want[1]:
        gba2[want[0]].add("monster"), here2[q[0]].add("monster")
for i in ALL:
    check(bool(gba2[i]) == bool(here2[i]), "%s in the extra dungeons: %s" % (NAME[i], sorted(here2[i])[:3]))
never = [NAME[i] for i in ALL if not here[i] and not here2[i]]
check(never == [NAME[i] for i in ALL if not gba[i] and not gba2[i]], "in neither of the two games to be found: %s" % never)
print("with the extra dungeons %d of %d can be found; not in a shop or chest or from a monster (from somebody): %s" % (len(ALL) - len(never), len(ALL), never))
done()
