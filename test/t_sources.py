"""Where every item, weapon and armor comes from: the same ones as in the normal game of Dawn of Souls, and none that it
keeps for its extra dungeons.   python3 test/t_sources.py [-v]"""
import struct
from common import *
ns = {}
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
for n in ns["SHOPS"]:
    o = u("<H", shops, 2 * n)[0] - 0x8300
    while not 21 <= n <= 40 and shops[o]:
        here[shops[o]].add("shop")
        o += 1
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
done()
