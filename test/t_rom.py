"""The finished ROM itself against the user's Dawn of Souls ROM, read by the labels of the build: are the files that the tools made in it,
byte for byte, and are the numbers of all 195 monsters (with what they cast, do and leave), of the 64 weapons and 70 pieces of armor,
who may learn which spell and the things in the chests of the normal game those of the GBA?   python3 test/t_rom.py [-v]"""
import re
import struct
from collections import Counter
from common import *

G = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
PRG = open(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), "rb").read()[16:]
S, BK = labels()
at = lambda name, o=0: BK[name] * 0x4000 + (S[name] & 0x3FFF) + o
rom = lambda name, o, n: PRG[at(name, o):at(name, o) + n]
u16 = lambda o: struct.unpack_from("<H", G, o)[0]
el8 = lambda e: e & 255 | (1 if e & 0x3E00 else 0) | (2 if e & 0x100 else 0)       # (the GBA has more elements than eight)
NAME = {l[:3]: l[4:].strip() for l in open(os.path.join(ROOT, "src/gba/names_plain.txt")) if l.strip()}
FIRST = {1: 0x16, 2: 0x41, 3: 0x81}                 # our number of the first item, weapon, piece of armor
SPELL = {0: 0xFF, 0xFF: 0xFF}
for k in range(32):                                 # the GBA counts the white spells first, then the black ones; the NES four and four
    SPELL[1 + k], SPELL[33 + k] = k // 4 * 8 + k % 4, k // 4 * 8 + 4 + k % 4

# ---- what the tools made is what is in the ROM
n = 0
for f in sorted(os.listdir(os.path.join(ROOT, "src"))):
    if not f.endswith((".asm", ".inc")):
        continue
    for m in re.finditer(r'^(\w+):\s*\.incbin "(gba/[^"]+)"(?:, *(\d+), *\$?(\w+))?', open(os.path.join(ROOT, "src", f)).read(), re.M):
        if m[1] not in S:
            continue
        d = open(os.path.join(ROOT, "src", m[2]), "rb").read()
        d = d[int(m[3]):int(m[3]) + int(m[4], 16)] if m[3] else d
        n += 1
        check(rom(m[1], 0, len(d)) == d, "%s is in the ROM (%d bytes)" % (m[2], len(d)))
check(n >= 80, "%d files looked at" % n)

# ---- monsters
for m in range(195):
    e = 0x223F4C + 32 * m
    r, name = G[e:e + 32], NAME["M%02X" % m]
    b = rom("data_EnemyStats", 20 * m, 20) if m < 128 else rom("soc_stats", 20 * (m - 128), 20)
    more = (lambda k: rom("u_enemyint", k, 1)[0], lambda k: rom("u_enemyagi", k, 1)[0]) if m < 128 else (lambda k: rom("u_socmore", k - 128, 1)[0], lambda k: rom("u_socmore", 67 + k - 128, 1)[0])
    here = dict(EXP=b[0] | b[1] << 8, gil=b[2] | b[3] << 8, HP=b[4] | b[5] << 8, morale=b[6], evade=b[8], defense=b[9], hits=b[10], accuracy=b[11], attack=b[12], critical=b[13], element=b[14],
                ailment=b[15], kind=b[16], magic_defense=b[17], weak=b[18], strong=b[19], intelligence=more[0](m), agility=more[1](m))
    there = dict(EXP=u16(e), gil=u16(e + 2), HP=u16(e + 4), morale=r[6], evade=r[8], defense=r[9], hits=r[10], accuracy=r[11], attack=r[12], critical=r[15], element=el8(u16(e + 0x10)),
                 ailment=r[18], kind=r[19], magic_defense=r[20], weak=el8(u16(e + 0x16)), strong=el8(u16(e + 0x18)), intelligence=r[14], agility=r[13])
    check(here == there, "%s: %d numbers" % (name, len(here)) + ("" if here == there else ", (here, there) %s" % {k: (here[k], there[k]) for k in here if here[k] != there[k]}))
    d = rom("u_drops", 2 * m, 2) if m < 128 else rom("u_socmore", 134 + 2 * (m - 128), 2)
    want = bytes([FIRST[r[26]] + r[27] - 1, r[28]]) if r[28] and r[26] else b"\0\0"
    check(d == want or not d[1] and not want[1], "%s leaves %s" % (name, NAME.get("I%02X" % d[0], "nothing") if d[1] else "nothing"))
    # what it casts and does
    i = G[0x22F0B8 + m]
    a = G[0x22F17C + 16 * i:][:16]
    k = rom("u_aiof", m, 1)[0]
    q = rom("u_ai", 16 * k, 16)
    check(q[:2] == a[:2] and list(q[2:10]) == [SPELL[x] for x in a[2:10]] and list(q[11:15]) == [x if x == 0xFF else 0x42 + x for x in a[11:15]],
          "%s casts and does the same: %s" % (name, [NAME.get("S%02X" % x, x) for x in q[2:10] if x != 0xFF] + [NAME.get("A%02X" % (x - 0x42), x) for x in q[11:15] if x != 0xFF]))

# ---- weapons and armor
B = rom("u_bonus", 0, len(open(os.path.join(ROOT, "src/gba/bonus.bin"), "rb").read()))
B = {B[k]: tuple(B[k + j * (len(B) // 6)] for j in range(1, 6)) for k in range(len(B) // 6)}      # evade, strength, agility, intelligence, vitality
cast = lambda x: 0 if not x else SPELL[x] + 1
for k in range(64):
    s, b = G[0x19F33C + 28 * (k + 1):][:28], rom("u_wep", 8 * k, 6)
    want = bytes([s[5], s[4], s[15], cast(s[7]), el8(s[8] | s[9] << 8), s[10]])
    check(b == want and B.get(0x41 + k, (0,) * 5) == (s[6], s[11], s[13], s[14], s[12]), "%s: accuracy, attack, critical, spell, element, kind, bonus %s" % (NAME["I%02X" % (0x41 + k)], b.hex()))
for k in range(70):
    s, b = G[0x19FA58 + 28 * (k + 1):][:28], bytes(rom("u_arm", 70 * j + k, 1)[0] for j in range(4))
    want = bytes([s[5], s[4], el8(s[8] | s[9] << 8), cast(s[7])])
    check(b == want and B.get(0x81 + k, (0,) * 5) == (s[6], s[10], s[12], s[13], s[11]), "%s: weight, defense, resistances, spell, bonus %s" % (NAME["I%02X" % (0x81 + k)], b.hex()))

# ---- who may learn which spell (the GBA: 64 words from 0x1A20C2 on, bits 0-5 the six classes, 8-13 after the class change)
p = at("lut_MagicPermisPtr")
for n in range(64):
    k = next(k for k, v in SPELL.items() if v == n) - 1
    there = u16(0x1A20C2 + 2 * k)
    here = 0
    for c in range(12):                             # (ours, as the NES: for each class 8 bytes, a set bit = cannot)
        q = struct.unpack_from("<H", PRG, p + 2 * c)[0]
        if not PRG[(p & ~0x3FFF) + (q & 0x3FFF) + n // 8] >> 7 - n % 8 & 1:
            here |= 1 << (c if c < 6 else c + 2)
    check(here == there, "%s: the same classes may learn it (%d of 12)" % (NAME["S%02X" % n], bin(here).count("1")))

# ---- the chests of the normal game: as many of each thing
there, here = Counter(), Counter()
for m in range(119):
    w, i = struct.unpack_from("<900H", G, struct.unpack_from("<I", G, 0x1E4F40 + 4 * m)[0] & 0xFFFFFF), 5
    while w[i] != 0xFFFF and i < 880:
        if w[i] == 3:
            there[w[i + 1]] = 1
        i += 8 if w[i] == 2 else 4
box = lambda r: FIRST[r[0]] + r[1] - 1 if r[3] & 0x80 and r[0] in FIRST else ("gil", r[0] | r[1] << 8 | r[2] << 16) if not r[3] & 0x80 else ("key", r[1])
there = Counter(box(G[0x217FB4 + 4 * c:][:4]) for c in there)
import story                                        # (the maps as the game unpacks them: some numbers of chests are on none)
w = story.World(Game(level=50))
for c in {w.p(m, x, y)[1] for m in range(61) for x in range(64) for y in range(64) if w.p(m, x, y)[0] & 0x1E == 8}:
    lo, hi = rom("u_chest", c, 1)[0], rom("u_chest", 256 + c, 1)[0]
    here[lo if hi == 0xFF and lo >= 0x16 else ("key", lo) if hi == 0xFF else ("gil", lo | hi << 8)] += 1
word = lambda c: {NAME.get("I%02X" % k, k) if isinstance(k, int) else k: v for k, v in c.items()}
a, b = (Counter({k: v for k, v in c.items() if not isinstance(k, tuple) or k[0] == "gil"}) for c in (there, here))
check(a == b and sum(a.values()) > 200, "%d chests hold the same things%s" % (sum(b.values()), "" if a == b else "; only there %s, only here %s" % (word(a - b), word(b - a))))
done()
