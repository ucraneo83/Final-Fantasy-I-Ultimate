"""Is everything of Dawn of Souls' four extra dungeons in the game?  Compares what was built with the user's Dawn of Souls ROM: floors, people,
texts, monsters, their attacks and formations, things in chests, music.   python3 test/t_all.py [-v]"""
import pickle, struct, sys
from common import *
sys.path.insert(0, os.path.join(ROOT, "tools"))
import dos_text, soc, soc_monsters
G = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
RD = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
u = struct.unpack_from
NAME = {l[:3]: l[4:].strip() for l in RD("names_plain.txt").decode().split("\n") if l}

# floors
FLOORS = {f["n"]: f for f in pickle.loads(RD("soc_floors.pkl"))}
check(set(FLOORS) == {soc.SCENE, *range(120, 212)}, "all maps of the extra dungeons (120-211): %d" % len(FLOORS))
chests = {}
for n, f in FLOORS.items():
    w, i = u("<4000H", G, u("<I", G, soc.G_OBJECTS + 4 * n)[0] & 0xFFFFFF), 5
    there = []
    while w[i] != 0xFFFF:
        if w[i] == 2:
            there.append(w[i + 1])
        i += 8 if w[i] == 2 else 4
    check(len(f["people"]) >= len(there), "map %d: %d people there, %d here" % (n, len(there), len(f["people"])))
    # (a floor has 8 at most here, two of the GBA's have 10; the last floors have one that is an event there)
    want = 1 if n in (135, 141, 152, 173) else min(8, G[soc.G_FLOORS + 12 * n + 2])
    check(len(f["chests"]) == want or n < 135, "map %d: %d places of chests" % (n, len(f["chests"])))

# texts: all between the first and the last one of the dungeons.  Five are nowhere in the scripts of Dawn of Souls either
NEVER = {0x3A3, 0x3A9, 0x3AA, 0x3CB, 0x454}
rom = dos_text.Rom(b"\0" * 0x80010, G)
used = {m for ms, _ in pickle.loads(RD("soc_texts.pkl")) for m in ms}
for m in (0x270, *range(0x280, 0x471)):
    t = rom.z(rom.ptr(dos_text.G_MSG + 4 * m))
    if not t.startswith("NOT USED"):
        check((m in used) != (m in NEVER), "text %03X %s" % (m, "is spoken" if m in used else "is not there"))
for m in NEVER:                                 # (a script shows a text with 05 08, number)
    check(b"\x05\x08" + struct.pack("<H", m) not in G[:0x40000], "text %03X: in no script of Dawn of Souls" % m)

# monsters
forms, enc, rowof = RD("soc_forms.bin"), RD("soc_encounters.bin"), RD("soc_rowof.bin")
starts = [int(x.split("+")[1]) // 28 for x in RD("soc_nums.inc").decode().split(".word ")[1].split("\n")[0].split(",")] + [len(forms) // 28]
rows, first = soc.encounters(G)
who = lambda n: {G[soc_monsters.G_FORM + 20 * n + 4 + 4 * k] for k in range(4) if G[soc_monsters.G_FORM + 20 * n + 6 + 4 * k]}
seen, at = set(), 0
for d, D in enumerate(soc.DUNGEONS):
    mine = forms[28 * starts[d]:28 * starts[d + 1]]
    for r in rows[d]:
        for n in r:
            k = enc[at]
            at += 1
            f = mine[28 * k:28 * k + 28]
            here = {x + 128 if x < 67 else x for x, c in zip(f[2:6], f[6:10]) if x != 0xFF and c}
            check(len(f) == 28 and (n in soc_monsters.OLD or here == who(n)), "dungeon %d, formation %03X: %s" % (d, n, [NAME["M%02X" % x] for x in sorted(here)]))
            seen |= here
    seen |= set(D["bosses"])
    for n in soc.FIGHTS[d]:
        seen |= who(n)
NOBODY = {m for m in range(128, 195) if m not in seen}
in_gba = {m for n in range(0x180) for m in who(n)}
for m in range(128, 195):
    check(m in seen or m not in in_gba, "%s can be met" % NAME["M%02X" % m])
ai = RD("soc_ai.bin")
# the GBA's number of a spell of ours: 1-32 white, 33-64 black, four of each on a level (gba_compare.py: the same accuracy, power and effect)
gba_number = lambda n: 255 if n == 255 else 1 + n // 8 * 4 + n % 8 if n % 8 < 4 else 33 + n // 8 * 4 + n % 8 - 4
for m in range(128, 195):
    i = G[soc_monsters.G_AIOF + m]
    if i >= 44:
        a, b = G[soc_monsters.G_AI + 16 * i:][:16], ai[16 * (i - 44):][:16]
        check(a[0] == b[0] and (a[1] == b[1] or set(a[11:15]) == {255}) and list(a[2:10]) == [gba_number(x) for x in b[2:10]] and a[11:15] == b[11:15],
              "%s: the same spells and attacks, as often" % NAME["M%02X" % m])
beast = RD("soc_beast.bin")
for k in range(67):
    check(beast[4 * k] != 0xFF, "%s has a picture in the bestiary" % NAME["M%02X" % (128 + k)])

# music: each song of these maps
for n in range(120, 212):
    s = G[soc.G_WARPS + 8 * n + 4]
    check(s in soc.TRACK, "map %d: song %02X" % (n, s))
done()
