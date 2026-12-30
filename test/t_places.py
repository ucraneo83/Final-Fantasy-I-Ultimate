"""The normal game beside Dawn of Souls, place by place, without the tables that the port was made with: every chest lies where the one with the
same contents lies there, every person says what the one of the same place says, every town has the same shops with the same goods, and inns,
healers and the caravan ask the same.   python3 test/t_places.py [-v]"""
import os, struct, sys
from collections import Counter, defaultdict
from common import *
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soc, story
import dos_text as D
G = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
P = bytes(open(os.path.join(ROOT, "rom", "Final Fantasy - Ultimate.nes"), "rb").read()[16:])
G_SHOP = 0x1DFB04
RD = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
u32 = lambda o: struct.unpack_from("<I", G, o)[0]
g = Game(level=20)
S, w = g.sym, story.World(g)
towns = {0: 58, 1: 98, 2: 7, 3: 106, 4: 47, 5: 71, 6: 17, 7: 112}
ev = {n: soc.events(G, n) for n in range(135)}

# chests: what is in them, and where
ITEM, first = 0x16, {1: 0x16, 2: 0x41, 3: 0x81}
G_CHEST, C, NONE = 0x217FB4, RD("chests.bin"), {}
def there(k):
    t, i, _, f = G[G_CHEST + 4 * k:][:4]
    return ("gil", struct.unpack_from("<H", G, G_CHEST + 4 * k)[0]) if not f & 0x80 else ("key", i) if t == 0 else ("item", first[t] + i - 1)
def here(i):
    return ("gil", C[i] | C[256 + i] << 8) if C[256 + i] != 255 else ("key", C[i]) if C[i] < ITEM else ("item", C[i])
gba = {n: [(e[2], e[3], e[1]) for e in ev[n] if e[0] == 3] for n in range(119)}
ns = {"__file__": os.path.join(ROOT, "tools/dos_data.py"), "__name__": "dos_data"}
exec(open(os.path.join(ROOT, "tools/dos_data.py")).read().split("\ndef element(")[0], ns)
PAIR, where, places = ns["CHESTS"], defaultdict(list), defaultdict(list)        # the pairs that the port claims: they are what is checked here
for n in gba:
    for x, y, k in sorted(gba[n], key=lambda e: (e[1], e[0])):
        where[k].append((n, x, y))
mine = {m: [(x, y, w.p(m, x, y)[1]) for y in range(64) for x in range(64) if w.p(m, x, y)[0] & 0x1E == 8] for m in range(61)}
for m in mine:
    for x, y, i in mine[m]:
        places[i].append((m, x, y))
total, pairs_ = 0, 0
for m in mine:
    if not mine[m]:
        continue
    row, wrong, by = [], [], defaultdict(list)
    for x, y, i in mine[m]:
        k = PAIR[i]
        if k == 255:
            row.append(i)
            continue
        if here(i) != there(k) or len(places[i]) != len(where[k]):
            wrong.append((i, here(i), k, there(k)))
            continue
        n, a, b = where[k][places[i].index((m, x, y))]
        by[n].append((x, y, a, b, i))
    turned = [(p[4], q[4]) for l in by.values() for z, p in enumerate(l) for q in l[:z] for c in (0, 1)
              if (p[c] - q[c]) * (p[c + 2] - q[c + 2]) < 0 and max(abs(p[c] - q[c]), abs(p[c + 2] - q[c + 2])) > 1
              and not (abs(p[1 - c] - q[1 - c]) > 20 and (p[1 - c] - q[1 - c]) * (p[3 - c] - q[3 - c]) > 0)]     # (rooms far apart may have moved)
    total += sum(map(len, by.values()))
    pairs_ += sum(len(l) * (len(l) - 1) // 2 for l in by.values())
    check(not wrong and not turned, "map %d: %d chests, the same contents in the same order as on floor %s there%s%s%s" % (m, len(mine[m]), "+".join(map(str, by)),
          "; WRONG %s" % wrong[:4] if wrong else "", "; TURNED %s" % turned[:4] if turned else "", "; without one there: %s" % [(i, here(i)) for i in row] if row else ""))
twice = [k for k, c in Counter(PAIR[i] for i in places if PAIR[i] != 255).items() if c > 1]
lost = sorted(k for n in gba for _, _, k in gba[n] if k not in {PAIR[i] for i in places})
check(not twice and not lost, "%d chests, %d pairs of them compared; none there is left out %s %s" % (total, pairs_, twice, lost))

# people: the messages of their scripts there
def msgs(e):
    a = next((u32(t + 4 * (e - lo)) & 0xFFFFFF for lo, hi, t in ((0xFA0, 0x1194, 0x7900), (0x1388, 0x1F40, 0x7788), (0x1F40, 0x2328, 0x73A0),
                                                                (0x2328, 0x2500, 0x6A98)) if lo <= e < hi), 0)
    out, todo, seen = set(), [a] if a else [], set()
    while todo and len(seen) < 600:
        o = todo.pop()
        while o not in seen and 0 < o < 0x40000:
            seen.add(o)
            op, n = G[o], G[o + 1]
            if n < 4 or n & 3:
                break
            if op in (5, 0x29):
                out.add(struct.unpack_from("<H", G, o + 2)[0])
            todo += [v & 0xFFFFFF for v in (u32(o + k) for k in range(4, n, 4)) if 0x8000000 <= v < 0x8040000 and v & 3 == 0]
            if op == 0 or op == 0x0C and n >= 8:
                break
            o += n
    return out
says = {n: [(e[2], e[3], msgs(e[1])) for e in ev[n] if e[0] == 2] for n in range(119)}
talk = 0x0E * 0x4000 + (S["lut_MapObjTalkData"] & 0x3FFF)
def ours(o):
    r = set()
    for k in P[talk + 4 * o + 1:talk + 4 * o + 4]:
        if k and k not in D.SILENT + D.FROM_NES:
            r |= set(D.DIALOGUE.get(k, [k]))
    return r
THANKS = 0x34                                                   # (what the whole castle says after the rescue proves nobody's place)
for m in range(61):
    pe = [(x, y, o) for o, x, y, f in w.objs[m] if o >= 0x20 and ours(o)]
    if not pe:
        continue
    near = [58, 56, 57] if m == 0 else [56, 57] if m in (8, 24) else sorted(says, key=lambda n: -sum(any(ours(o) & s for _, _, s in says[n]) for _, _, o in pe))[:1]
    lost = ["%02X" % o for x, y, o in pe if not any((ours(o) - {THANKS} or ours(o)) & s for n in near for _, _, s in says[n])]
    check(not lost, "map %d: all %d people say what those of map %s say there%s" % (m, len(pe), near, " - NOT %s" % lost if lost else ""))

# the extra dungeons: every message in the scripts of their people, squares and things is among the texts of ours
import pickle
have = {i for k, _ in pickle.load(open(os.path.join(ROOT, "src/gba/soc_texts.pkl"), "rb")) for i in k}
OTHER = {0: "a number, no text", 549: "a stand-in: the next command (9B) puts what this person says there", 259: "inn", 261: "inn", 262: "inn", 626: "inn",
         257: "healer", 260: "healer", 263: "healer", 264: "healer", 265: "healer"}       # (inns and healers have the texts of the shops)
asked, gone = set(), {}
for n in {m for d in soc.DUNGEONS for m in d["maps"]} | {soc.SCENE}:
    for e in soc.events(G, n):
        for k in msgs(e[1]) if e[0] in (1, 2, 4) else ():
            asked.add(k)
            if k not in have and k not in OTHER:
                gone.setdefault(k, (n, e[2], e[3]))
check(len(asked) > 200 and not gone, "the extra dungeons: %d messages in the scripts there, none is missing here %s" % (len(asked), gone or ""))

# shops: which ones a town has, and their goods
def rooms(n):
    p = u32(soc.G_WARPS + 8 * n) & 0xFFFFFF
    return {u32(p + 20 * (e[1] - 1)) for e in ev[n] if e[0] == 1 and 0 < e[1] < 20}
def goods(k):
    a, c = u32(G_SHOP + 8 * k + 4) & 0xFFFFFF, G[G_SHOP + 8 * k] & 15
    f = {0xFE: 0x16, 0xFD: 0x41, 0xFC: 0x81}.get(G[a])
    return frozenset(f + x - 1 for x in G[a + 1:a + 1 + c]) if f else frozenset(G[a:a + c])
SH, price = RD("shops.bin"), lambda i: struct.unpack_from("<H", RD("prices.bin"), 2 * i)[0]
def stock(k):
    o = struct.unpack_from("<H", SH, 2 * k)[0] - 0x8300
    return (SH[o:o + 5] + b"\0").split(b"\0")[0]
cost = lambda k: struct.unpack_from("<H", SH, struct.unpack_from("<H", SH, 2 * k)[0] - 0x8300)[0]
INN = {0: 30, 1: 50, 2: 100, 3: 100, 4: 200, 5: 500, 6: 300}     # (read from the screen of the GBA in each of them)
HEALER = {0: 40, 1: 80, 2: 200, 4: 400, 5: 750, 6: 750}
for m, n in towns.items():
    doors = {w.p(m, x, y)[1] for y in range(64) for x in range(64) if w.p(m, x, y)[0] & 0x1E in (2, 4)} - {0}
    a = [frozenset(stock(d)) for d in doors if d <= 20 or 61 <= d < 70]
    b = [goods(e[1]) for q in rooms(n) if q < 135 for e in ev[q] if e[0] == 5]
    k_ = [G[G_SHOP + 8 * e[1]] >> 4 for q in rooms(n) if q < 135 for e in ev[q] if e[0] == 5]
    arms = [x for x, k in zip(b, k_) if k not in (5, 6) and x != goods(38)]
    magic = [frozenset(1 + 8 * ((i - 1) % 32 // 4) + (i - 1) % 4 + 4 * (i > 32) for i in x) for x, k in zip(b, k_) if k in (5, 6)]
    check(Counter(a) == Counter(arms), "town %d: %d shops with weapons, armor and items, the same goods as there%s" % (m, len(a), "" if Counter(a) == Counter(arms) else " %s | %s" % ([sorted(x) for x in a], [sorted(x) for x in arms])))
    spells = [frozenset(stock(d)) for d in doors if 21 <= d <= 40]
    check(Counter(spells) == Counter(magic), "town %d: %d shops with the same spells as there%s" % (m, len(spells), "" if Counter(spells) == Counter(magic) else
          " %s | %s" % ([[hex(i) for i in sorted(x)] for x in spells], [[hex(i) for i in sorted(x)] for x in magic])))
    check([cost(d) for d in doors if 51 <= d < 60] == [INN[k] for k in [m] if k in INN], "town %d: a night costs %s" % (m, INN.get(m, "nothing, there is no inn")))
    check([cost(d) for d in doors if 41 <= d < 50] == [HEALER[k] for k in [m] if k in HEALER], "town %d: the healer asks %s" % (m, HEALER.get(m, "nothing, there is none")))
check(list(stock(70)) == [15] and price(15) == 40000, "the caravan: the bottle for %d" % price(15))
done()
