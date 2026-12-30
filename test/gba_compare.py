"""The rules of Ultimate against the real routines of Dawn of Souls: both run on
the same random cases and the same dice.   python3 test/gba_compare.py [-v] [cases] [rest | levels]
"""
import ctypes as C
import random
import struct
import subprocess
from common import *

N = int(next((a for a in ARGS if a.isdigit()), 500))
SRC, SO2 = os.path.join(HERE, "thumb.cpp"), os.path.expanduser("~/ff1-work/thumb.so")
if not os.path.exists(SO2) or os.path.getmtime(SO2) < os.path.getmtime(SRC):
    subprocess.check_call(["g++", "-O2", "-shared", "-fPIC", "-o", SO2, SRC])
T = C.CDLL(SO2)
T.gba_new.restype = T.gba_ew.restype = C.c_void_p
T.gba_new.argtypes = [C.c_char_p, u32]
T.gba_ew.argtypes = T.gba_dpos.argtypes = T.gba_r0.argtypes = T.gba_err.argtypes = T.gba_errpc.argtypes = [C.c_void_p]
T.gba_call.argtypes = [C.c_void_p, u32, u32, u32, u32, u32, C.c_int]
T.gba_hook.argtypes = [C.c_void_p, u32, C.c_int]
T.gba_unhook.argtypes = [C.c_void_p, u32]
T.gba_dice.argtypes = [C.c_void_p, C.POINTER(u16), C.c_int]
T.gba_err.restype, T.gba_errpc.restype, T.gba_r0.restype = C.c_char_p, u32, u32
ROM = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
G = T.gba_new(ROM, len(ROM))
EW = C.cast(T.gba_ew(G), C.POINTER(C.c_uint8 * 0x40000)).contents
T.gba_hook(G, 0x080696AC, 1)                       # the random numbers
for a in (0x080716EC, 0x0807028C, 0x08070028, 0x08070128, 0x08071C38, 0x0806FB7C,
          0x0807D938, 0x08072904, 0x08071828, 0x08073358, 0x08070D68):
    T.gba_hook(G, a, 0)                            # drawing
CTL, BASE, CHARS = 0x02000100, 0x02010000, 0x02030000
UNIT = lambda i: BASE + (0x4C90 + i * 96 if i < 4 else 0x4CB0 + i * 88)

def pk(a, f, *v):
    b = struct.pack("<" + f, *v)
    EW[a & 0x3FFFF:(a & 0x3FFFF) + len(b)] = b
def gt(a, f):
    n = struct.calcsize("<" + f)
    return struct.unpack("<" + f, bytes(EW[a & 0x3FFFF:(a & 0x3FFFF) + n]))
def gba(pc, *r):
    r = list(r) + [0] * 4
    if T.gba_call(G, 0x08000000 + pc, r[0], r[1], r[2], r[3], 400000) < 0:
        raise RuntimeError(f"gba {pc:X}: {T.gba_err(G).decode()} at {T.gba_errpc(G):X}")
    v = T.gba_r0(G)
    return v
def dice(n=64):
    d = [random.randrange(65536) for _ in range(n)]
    a = (u16 * n)(*d)
    dice.keep = a
    T.gba_dice(G, a, n)
    g.dice(d)
def clear():
    C.memset(EW, 0, 0x40000)
    pk(CTL, "I", BASE)
    pk(BASE + 0x4AEC, "I", CHARS)

g = Game(level=5, classes="0,3,4,5")
S = g.sym
g.battle(1), g.step(420)                           # any battle: the routines run from here

# ---- weapons and armor: the GBA item with the numbers of each NES one
prg = open(VANILLA, "rb").read()[16:]
ARM = [prg[0x30140 + i * 4:0x30144 + i * 4] for i in range(40)]
el8 = lambda e: e & 255 | (1 if e & 0x3E00 else 0) | (2 if e & 0x100 else 0)
def find_armor(a):
    for i in range(1, 80):
        s = ROM[0x19FA58 + 28 * i:0x19FA58 + 28 * i + 28]
        if s[4] == a[1] and s[5] == a[0] and el8(s[8] | s[9] << 8) == a[2] and s[6] == 0 and not any(s[10:16]):
            return i
GARM = list(range(1, 71))                           # (Ultimate has all of the GBA's gear, in its order)
TYPE = [0] * 27 + [1] * 14 + [2] * 16 + [3] * 13
check(all(find_armor(a) for a in ARM if a[1] > 1), "the armor of the NES has the same numbers in both games")

def character(cls=None):
    """the same random character on both sides"""
    c = dict(cls=random.randrange(12) if cls is None else cls, lv=random.randrange(98), st=[random.choice((random.randrange(1, 100), 99)) for _ in range(5)],
             acc=random.randrange(256), eva=random.randrange(256), mdef=random.randrange(256),
             hp=random.randrange(25, 1000), mp=random.randrange(0, 1000), wep=random.randrange(65))
    c["arm"] = [random.choice([0] + [i + 1 for i in range(70) if TYPE[i] == t]) if random.random() < .7 else 0 for t in range(4)]
    b = 0x6100
    for i in range(0x40):
        g.w(b + i, 0)
    g.w(b, c["cls"]), g.w16(b + 0xA, c["hp"]), g.w16(b + 0xC, c["hp"])
    for k in range(5):
        g.w(b + 0x10 + k, c["st"][k])
    g.w(b + 0x26, c["lv"]), g.w(b + 0x27, c["acc"]), g.w(b + 0x28, c["eva"]), g.w(b + 0x25, c["mdef"])
    g.w(b + 0x18, c["wep"] and c["wep"] | 0x80)
    for k in range(4):
        g.w(b + 0x1C + k, c["arm"][k] and c["arm"][k] | 0x80)
    g.w16(0x6322, c["mp"]), g.w16(0x6320, c["mp"])
    p = CHARS
    pk(p, "72x")
    pk(p + 13, "BBB", c["cls"], 0, c["lv"] + 1)
    pk(p + 16, "I", 99999999)
    pk(p + 20, "4H", c["hp"], c["hp"], c["mp"], c["mp"])
    pk(p + 28, "6B", 1, *c["st"])
    pk(p + 34, "3H", c["acc"], c["eva"], c["mdef"])
    ga = [GARM[a - 1] if a else 0 for a in c["arm"]]
    pk(p + 40, "5B", c["wep"], ga[1], ga[2], ga[0], ga[3])
    return c

bad = 0
def same(what, nes, gba_, info=""):
    global bad
    ok = nes == gba_
    if not ok:
        bad += 1
        if bad <= 12:
            print(f"  {what}: NES {nes}  GBA {gba_}  {info}")
    return ok

def section(name, fn, n):
    global bad
    bad = 0
    random.seed(name)
    for _ in range(n):
        fn()
    check(bad == 0, f"{name}: {n} cases, {bad} different")

# ---- attack, accuracy, defense, evade
def derived():
    clear()
    c = character()
    g.call("U_Recalc", x=0)
    b = 0x6120
    same("derived", [g.r(b), g.r(b + 1), min(255, g.r(b + 2)), g.r(b + 3)],
         [gba(0x1591C, CHARS), min(255, gba(0x15F44, CHARS)), min(255, gba(0x159B4, CHARS)), gba(0x15ACC, CHARS)], c)

# ---- the numbers with which a character stands in a battle (0x71EC8; our LoadOneCharacterIBStats)
def into_battle():
    clear()
    c = character()
    if random.random() < .5:                       # (the weapons that only Dawn of Souls has, and none, more often)
        w = random.choice([0] + list(range(41, 65)))
        g.w(0x6118, w and w | 0x80), pk(CHARS + 40, "B", w)
        c["wep"] = w
    g.call("U_Recalc", x=0)
    gba(0x71EC8, BASE, 0)
    u = UNIT(0)
    hits, acc, atk, crit = gt(u + 20, "4H")
    eva, df = gt(u + 16, "HH")
    q = dict(hits=hits, acc=min(255, acc), atk=min(255, atk), crit=crit, eva=eva, df=min(255, df), mdef=gt(u + 50, "H")[0], res=el8(gt(u + 36, "H")[0]))
    g.call("LoadOneCharacterIBStats", a=0)
    b = g.r16(0x80)
    f = dict(hits=12, acc=5, atk=9, crit=15, eva=7, df=8, mdef=6, res=10)
    e = {k: g.r(b + o) for k, o in f.items()}
    diff = {k: (e[k], q[k]) for k in e if e[k] != q[k]}
    for k in diff:
        into_battle.seen.setdefault(k, set()).add(c["wep"] if k == "crit" else 0)
    same("into battle (NES, GBA)", diff, {}, c)
into_battle.seen = {}

def level(cls=None, lv=None):
    clear()
    c = character(cls)
    if lv is not None:
        c["lv"] = lv
        g.w(0x6126, lv), pk(CHARS + 15, "B", lv + 1)
    dice()
    gba(0x72358, BASE, 0)
    g.call("U_LevelUp", x=0)
    b, p = 0x6100, CHARS
    nes = [g.r(b + 0x26) + 1, g.r16(b + 0xC), g.r16(0x6322)] + [g.r(b + 0x10 + k) for k in range(5)] + [g.r(b + 0x27), g.r(b + 0x28), g.r(b + 0x25), g.r16(b + 0xA), g.r16(0x6320)]
    q = [*gt(p + 15, "B"), *gt(p + 22, "H"), *gt(p + 26, "H"), *gt(p + 29, "5B"), *gt(p + 34, "3H"), *gt(p + 20, "H"), *gt(p + 24, "H")]
    same("level (the last two: HP and MP now)", nes, q, c)

# ---- all of it: every class from its first numbers to level 99, both games with the same dice
START = [ROM[0x1E1354 + 16 * c:0x1E1354 + 16 * c + 16] for c in range(6)]      # the table that the new game of the GBA reads

def career(base, change=None):
    """change = the level at which Bahamut makes a knight of the warrior (None = never)"""
    clear()
    s, b, p, m = START[base], 0x6100, CHARS, 0x6320
    hp, mp = struct.unpack("<HH", s[:4])
    for i in range(0x40):
        g.w(b + i, 0), g.w(m + i, 0)
    g.w(b, base), g.w16(b + 0xA, hp), g.w16(b + 0xC, hp), g.w16(m, mp), g.w16(m + 2, mp)
    for k in range(5):
        g.w(b + 0x10 + k, s[5 + k])
    g.w(b + 0x27, s[10]), g.w(b + 0x28, s[11]), g.w(b + 0x25, s[12])
    pk(p, "72x"), pk(p + 13, "BBB", base, 0, 1), pk(p + 20, "4H", hp, hp, mp, mp), pk(p + 28, "6B", s[4], *s[5:10]), pk(p + 34, "3H", *s[10:13])
    for lv in range(1, 100):
        nes = [g.r(b + 0x26) + 1, g.r16(b + 0xC), g.r16(m + 2)] + [g.r(b + 0x10 + k) for k in range(5)] + [g.r(b + 0x27), g.r(b + 0x28), g.r(b + 0x25)]
        q = [*gt(p + 15, "B"), *gt(p + 22, "H"), *gt(p + 26, "H"), *gt(p + 29, "5B"), *gt(p + 34, "3H")]
        ml = 0                                     # the magic level: the spells one may cast
        while ml < 8:
            g.call("U_SpellOK", a=8 * ml, x=0)
            if not g.p & 1:
                break
            ml += 1
        if not same("class %d%s at level %d (level, HP, MP, 5 stats, accuracy, evade, magic defense, magic level)" % (base, change and " changed at %d" % change or "", lv),
                    nes + [ml], q + [min(8, *gt(p + 28, "B"))]):
            return
        if lv == 99:
            break
        if lv == change:
            g.w(b, base + 6), pk(p + 13, "B", base + 6)
        need = struct.unpack_from("<I", ROM, 0x1BE3B4 + 4 * lv)[0]
        for e in (need - 1, need):                 # one point too few: no level, on both sides
            g.w16(b + 7, e & 0xFFFF), g.w(b + 9, e >> 16), pk(p + 16, "I", e)
            dice()
            up = gba(0x72358, BASE, 0) & 1
            g.call("U_CheckLevel", x=0)
            mine = g.p & 1
            if mine:
                g.call("U_LevelUp", x=0)
            if not same("class %d, %d EXP at level %d: a new level?" % (base, e, lv), mine, up):
                return

def careers():
    for base in range(6):
        for change in (None, 1, 20, random.randrange(2, 98)):
            career(base, change)

def every_level():
    for cls in range(12):
        for lv in range(98):
            level(cls, lv)

# ---- who acts first: speeds from the same dice, on both sides
def order():
    clear()
    n = 1 + random.randrange(9)
    dice(40)
    ids = [random.randrange(128) for _ in range(n)] + [255] * (9 - n)
    agi = [random.choice((1, 20, 60, 99, 99)) for _ in range(4)]
    for i in range(4):
        pk(UNIT(i) + 55, "B", agi[i])
        g.w(0x6100 + 64 * i + 0x11, agi[i]), g.w(0x6100 + 64 * i + 0x31, 0)
    for i, e in enumerate(ids):
        pk(UNIT(4 + i) + 55, "B", ROM[0x223F4C + 32 * e + 13] if e != 255 else 0)
        g.w(S["btl_enemyIDs"] + i, e)
    gba(0x79D34, CTL)
    q = list(dict.fromkeys(x for x in gt(CTL + 8, "13B") if x < 4 + n))       # (places without a monster give 0 again)
    g.call("U_TurnOrder")
    nes = [g.r(S["btl_turnorder"] + k) for k in range(13)]
    nes = [x & 3 if x & 0x80 else x + 4 for x in nes]
    same("order", (sorted(nes), [x for x in nes if x < 4 + n]), (list(range(13)), q), (agi, ids))

# ---- the end of a round: who wakes up, who can move again (0x71A3C; our U_RoundAil)
for a in (0x0806E630, 0x0806DC60, 0x0806ED50):
    T.gba_hook(G, a, 0)                            # its sound and drawing

def wake():
    clear()
    dice(20)
    units = []
    for i in range(13):
        ail = random.choice((0, 0, 0x20, 0x20, 0x20, 0x10, 0x10, 0x30, 0x04, 0x24, 0x14, 0x48, 0x60))
        mhp = random.choice((1, random.randrange(1, 81), random.randrange(1, 81), 80, 81, 82, random.randrange(81, 1000), 20000))
        new = random.random() < .3
        units.append((ail, mhp, new))
        pk(UNIT(i), "H", ail), pk(UNIT(i) + 8, "HH", mhp, mhp), pk(UNIT(i) + 52, "B", new)
    gba(0x71A3C, BASE)
    q = [(gt(UNIT(i), "H")[0], gt(UNIT(i) + 52, "B")[0]) for i in range(13)]
    nes = []
    for i, (ail, mhp, new) in enumerate(units):
        g.w(S["u_newail"] + i, new), g.w(S["u_t"], ail), g.w16(S["u_t"] + 1, mhp)
        g.call("U_RoundAil", x=i)
        nes.append((ail & ~g.a & 0xFFFF, g.r(S["u_newail"] + i)))
    same("end of the round (ailments, flag)", nes, q, units)

# ---- the start of a battle: surprise and first strike (0x78970; our U_Surprise)
for a in (0x080726FC, 0x0818AC28, 0x0818ABFC, 0x080704F4):
    T.gba_hook(G, a, 0)                            # its sound and drawing
FORM = [ROM[0x22D3E4 + 20 * i:0x22D3E4 + 20 * i + 20] for i in range(256)]
wrapped = {}                                       # cases where a number of the GBA goes below 0 and wraps around: name -> [count, as documented]

def wrap(what, nes, want, info):
    n = wrapped.setdefault(what, [0, 0])
    n[0] += 1
    n[1] += nes == want
    if nes != want and n[0] - n[1] < 5:
        print(f"  {what}: NES {nes}, not {want}  {info}")

def surprise():
    clear()
    dice(4)
    f = random.randrange(256)
    while FORM[f][1]:                              # (without the check on both sides: Battle_AfterFadeIn)
        f = random.randrange(256)
    agi, luck = random.choice(((random.randrange(1, 100), random.randrange(1, 100)), (random.randrange(1, 20), random.randrange(1, 20)), (99, 99)))
    pk(CHARS + 30, "B", agi), pk(CHARS + 33, "B", luck), pk(BASE + 0x4B72, "H", f)
    gba(0x78970, CTL, 0)
    q = gt(BASE + 0x48E7, "B")[0]
    g.w(0x6111, agi), g.w(0x6114, luck), g.w(S["btlform_surprise"], FORM[f][2])
    g.call("U_Surprise")
    a = (agi + luck) >> 3
    if a + dice.keep[0] % (100 - a) < FORM[f][2]:
        return wrap("surprise", g.a, 2, (agi, luck, f))
    same("surprise", g.a, q, (agi, luck, f))

# ---- what a monster does (0x79B3C; our U_EnemyPlan)
def plan():
    clear()
    dice(40)
    f = random.randrange(256)
    lead = random.choice((random.randrange(1, 100), random.randrange(1, 40)))
    pk(0x02000584, "I", CHARS - 0x7AC), pk(CHARS + 15, "B", lead), pk(BASE + 0x4B72, "H", f)
    e = random.choice((random.randrange(128), 127, random.choice([i for i in range(128) if ROM[0x22F0B8 + i] != 44])))
    mor = random.choice((ROM[0x223F4C + 32 * e + 6], random.randrange(256)))
    ail = random.choice((0, 0, 0, 0x40, 0x04, 0x08, 0x4C))
    k = random.randrange(9)                        # one monster, in any place
    L_ = ROM[0x22F17C + 16 * ROM[0x22F0B8 + e]:][:16]
    pos = random.randrange(8 if L_[2] != 255 else 1), random.randrange(4 if L_[11] != 255 else 1)
    for i in range(4):
        pk(UNIT(i) + 8, "HH", 100, 100)
    for i in range(9):
        pk(UNIT(4 + i) + 65, "B", e if i == k else 255)
        g.w(S["btl_enemyIDs"] + i, e if i == k else 255)
    u = UNIT(4 + k)
    pk(u, "H", ail), pk(u + 6, "B", mor), pk(u + 8, "HH", 100, 100), pk(CTL + 32 + 4 * k, "BB", *pos)
    gba(0x79B3C, CTL)
    cmd, num = gt(u + 60, "HH")
    q = {7: (0, 0), 8: (1, num), 9: (2, 0)}[cmd] + gt(CTL + 32 + 4 * k, "BB")
    r = S["btl_enemystats"] + 20 * k
    g.w(r + S["en_ailments"], ail), g.w(r + S["en_morale"], mor), g.w(r + S["en_aimagpos"], pos[0]), g.w(r + S["en_aiatkpos"], pos[1])
    g.w(0x6126, lead - 1), g.w(S["btlform_norun"], FORM[f][1])
    g.call("U_EnemyPlan", x=k)
    n = g.r(S["u_t"])
    nes = (g.a, gid(n) if g.a == 1 else 0, g.r(r + S["en_aimagpos"]), g.r(r + S["en_aiatkpos"]))
    info = (e, "leader", lead, "morale", mor, "formation", f, "ailments", ail, pos)
    v = mor - lead + dice.keep[0] % 50
    if not FORM[f][1] and mor < lead:
        return wrap("monster with a morale below the leader's level", nes[0], 2, info)
    if not FORM[f][1] and v > 255:
        return wrap("monster with a morale near 255", nes[0] != 2, True, info)
    same("what it does", nes, q, info)

# ---- running (0x7ACEC; our U_TryRun)
def running():
    clear()
    dice(4)
    c = character()
    pk(CHARS + 13, "B", c["cls"])
    who = random.randrange(4)
    gba(0x71EC8, BASE, 0)                          # intelligence and agility with the gear
    st = gt(UNIT(0) + 54, "BB") + (c["st"][4],)
    pk(UNIT(who) + 54, "3B", *st), pk(UNIT(who), "H", 0), pk(UNIT(who) + 8, "HH", 100, 100)
    ids = [random.choice((random.randrange(128), 255)) for _ in range(9)]
    if set(ids) == {255}:
        ids[random.randrange(9)] = random.randrange(128)
    for i, e in enumerate(ids):
        pk(UNIT(4 + i) + 65, "B", e), pk(UNIT(4 + i) + 8, "HH", 100, 100)
        g.w(S["btl_enemyIDs"] + i, e)
    pk(CTL + 80, "B", who), pk(CTL + 22, "B", 2), pk(BASE + 0x4B72, "H", 0)
    gba(0x7ACEC, CTL, who)
    q = {3: 1, 4: 0}[gt(CTL + 22, "B")[0]]
    g.call("U_Recalc", x=0)
    for i in range(64):                            # (character 0 is the one with the numbers)
        g.w(0x6100 + 64 * who + i, g.r(0x6100 + i))
    g.call("U_TryRun", a=who)
    same("running", g.p & 1, q, (who, st, ids))

# ---- a step on the map: does a battle start, against which group (0x5B534; our U_StepOW, U_StepSM)
G2 = T.gba_new(ROM, len(ROM))
EW2 = C.cast(T.gba_ew(G2), C.POINTER(C.c_uint8 * 0x40000)).contents
T.gba_hook(G2, 0x080696AC, 2)                      # (the numbers with all their bits)
T.gba_hook(G2, 0x0806858C, 0), T.gba_hook(G2, 0x080692CC, 256 + 6)     # (the tile of a dungeon: one with battles)
FIELD = 0x02010000
nesrom = open(VANILLA, "rb").read()[16:]

def nes_world():
    out = []
    for y in range(256):
        p, r = 0x4000 + struct.unpack_from("<H", nesrom, 0x4000 + 2 * y)[0] - 0x8000, []
        while nesrom[p] != 0xFF:
            t = nesrom[p]
            p += 1
            if t & 0x80:
                r += [t & 0x7F] * (nesrom[p] or 256)
                p += 1
            else:
                r.append(t)
        out.append(r)
    return out
WORLD = nes_world()
TERRAIN = open(os.path.join(ROOT, "src/gba/terrain.bin"), "rb").read()
SAME = ({1, 2}, {3, 4, 5}, {11}, {9, 10}, {6, 7, 8}, {12})      # the GBA's types of our six terrains
seen_ = {}

def step_both(gbamap, x, y, nes):
    """one step with the same dice and the same steps before it: (battle, group, steps) of both"""
    C.memset(EW2, 0, 0x40000)
    def w(a, f, v):
        b = struct.pack("<" + f, v)
        EW2[a & 0x3FFFF:(a & 0x3FFFF) + len(b)] = b
    n = random.choice((0, random.randrange(16), 14, 15))
    d = [random.choice((random.randrange(65536), random.randrange(8192))) for _ in range(2)]
    a = (u16 * 2)(*d)
    T.gba_dice(G2, a, 2)
    w(0x02000584, "I", 0x02030000), w(FIELD + 0xBE0 + 12, "I", gbamap), w(FIELD + 0xBE0 + 48, "I", gbamap != 0)
    w(FIELD + 0x90C4, "h", x - 7), w(FIELD + 0x90C6, "h", y - 7), w(FIELD + 0x3826, "B", n)
    if T.gba_call(G2, 0x0805B534, FIELD, 0, 0, 0, 400000) < 0:
        raise RuntimeError("gba step: " + T.gba_err(G2).decode() + " at %X" % T.gba_errpc(G2))
    hit = T.gba_r0(G2) & 1
    q = (hit, (EW2[0x10BDC] | EW2[0x10BDD] << 8) if hit else 0, EW2[0x13826])
    b = (u16 * 2)(d[0] >> 6, d[1] >> 10)
    L.nes_dice(g.h, S["StepRoll"], g.bk["StepRoll"], b, 2)
    g.w(S["battlecounter"], n)
    nes()
    r = (g.p & 1, g.a if g.p & 1 else 0, g.r(S["battlecounter"]))
    g.dice(None)
    return r, q, (n, d)

PLACES = {}                                        # the GBA's type -> the places with battles (every type is used equally often)
for y in range(7, 256):
    for x in range(7, 256):
        if nesrom[2 * WORLD[y][x] + 1] & 0xC0 == 0x40:
            PLACES.setdefault(ROM[0x47E7D8 + 4 + 255 * (y - 7) + x - 7], []).append((x, y))

def step_world():
    ty = random.randrange(1, 13)
    x, y = random.choice(PLACES[ty])
    t = WORLD[y][x]
    if ty not in SAME[TERRAIN[t]]:                 # (a few tiles at the edges are another terrain on the GBA's map)
        seen_["edge"] = seen_.get("edge", 0) + 1
        return
    seen_[ty] = seen_.get(ty, 0) + 1
    r, q, info = step_both(0, x, y, lambda: g.call("U_StepOW", a=t, x=x, y=y))
    same("step", r, q, (x, y, "tile %02X" % t, "type", ty, info))

ROWS = {}
for k in range(135):
    ROWS.setdefault(ROM[0x2177CC + 8 * k:0x2177CC + 8 * k + 8], []).append(k)
STEPS = open(os.path.join(ROOT, "src/gba/mapsteps.bin"), "rb").read()

def step_dungeon():
    m = random.choice((random.randrange(3, 61), random.randrange(3, 61), random.randrange(3, 61), 34))
    own = nesrom[0x2C200 + 8 * m:0x2C200 + 8 * m + 8]
    ks = [96] if m == 51 else ROWS.get(own, []) if any(own) else []
    if not ks:
        same("no battles here", STEPS[m + 1], 0, m)
        return
    k = random.choice(ks)
    y = random.randrange(64)
    if m == 34:
        k, y = random.choice(((43, random.randrange(2, 11)), (44, random.randrange(19, 51))))
    g.w(0x48, m), g.w(S["sm_scroll_y"], y - 7 & 63), g.w(S["battlerate"], STEPS[m + 1])
    r, q, info = step_both(k, 20, 20, lambda: g.call("U_StepSM"))
    seen_["map"] = seen_.get("map", set()) | {m}
    same("step in a dungeon", r, q, (m, k, y, info))

def floors():
    """which battle a floor of the extra dungeons has: every floor and depth, on land, on a river, at sea (0x5B534 without its odds; our U_SocPick, U_SocBattle)"""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import soc
    M = {}
    for ground in (3, 6, 9, 15):                   # (one for each kind of ground: what the hook says stays)
        G3 = T.gba_new(ROM, len(ROM))
        T.gba_hook(G3, 0x080696AC, 2), T.gba_hook(G3, 0x0806858C, 0), T.gba_hook(G3, 0x080692CC, 256 + ground)
        M[ground] = G3, C.cast(T.gba_ew(G3), C.POINTER(C.c_uint8 * 0x40000)).contents
    enc, rows, at = open(os.path.join(ROOT, "src/gba/soc_encounters.bin"), "rb").read(), soc.encounters(ROM)[0], 0
    for d, D in enumerate(soc.DUNGEONS):
        name = {}                                  # the number of a formation here -> the GBA's
        for n in (n for r in rows[d] for n in r):
            name[enc[at]] = n
            at += 1
        first = sum(len(x["maps"]) for x in soc.DUNGEONS[:d])
        for i, m in enumerate(D["maps"]):
            world = m in soc.WORLDS or m == soc.LONE
            for depth in range(1, soc.DEPTH(D) + 1):
                for ground, veh in ((3, 0), (9, 2), (15, 4)) if m in soc.WORLDS else ((3, 0),):
                    for roll in random.sample(range(64), 3):
                        G3, EW3 = M[ground if world else 6]
                        C.memset(EW3, 0, 0x40000)
                        for a_, f_, v in ((0x02000584, "I", 0x02030000), (FIELD + 0xBE0 + 12, "I", m), (FIELD + 0xBE0 + 48, "I", 0 if world else 1), (0x02030599, "B", depth - 1)):
                            b = struct.pack("<" + f_, v)
                            EW3[a_ & 0x3FFFF:(a_ & 0x3FFFF) + len(b)] = b
                        dg, dn = (u16 * 8)(*[roll << 10 | random.randrange(1024)] * 8), (u16 * 8)(*[roll] * 8)
                        T.gba_dice(G3, dg, 8)
                        if T.gba_call(G3, 0x0805B534, FIELD, 1, 0, 0, 400000) < 0:
                            raise RuntimeError("gba floor: " + T.gba_err(G3).decode())
                        q = EW3[0x10BDC] | EW3[0x10BDD] << 8
                        if not T.gba_r0(G3) & 1 or not q:
                            continue
                        g.w(S["cur_map"], 0x80 | first + i), g.w(S["soc_floor"], depth), g.w(S["soc_set"], 2 if world else 9), g.w(S["soc_vnext"], veh)
                        L.nes_dice(g.h, S["StepRoll"], g.bk["StepRoll"], dn, 8)
                        g.call("U_SocPick")
                        g.w(S["btlformation"], g.a)
                        g.call("U_SocBattle")
                        same("the battles of the floors", name.get(g.r(S["btlformation"])), q, (m, "depth", depth, {0: "on foot", 2: "canoe", 4: "ship"}[veh], roll))
                        seen_["floors"] = seen_.get("floors", set()) | {m}
    g.dice(None)

def odds():
    """how often battles come on every floor of the extra dungeons, those without any included: the same dice and steps on both sides, the odds too
    (0x5B534 whole; our U_SocRate as when the floor is entered, then U_StepSM)"""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import soc
    M = {}
    for ground in (6, 2, 3, 13, 14, 9, 15):          # (1, 16 and more: no battles on such squares: t_squares; 12, some edges of marshes: docs/DIFFERENCES.md)
        G3 = T.gba_new(ROM, len(ROM))
        T.gba_hook(G3, 0x080696AC, 2), T.gba_hook(G3, 0x0806858C, 0), T.gba_hook(G3, 0x080692CC, 256 + ground)
        M[ground] = G3, C.cast(T.gba_ew(G3), C.POINTER(C.c_uint8 * 0x40000)).contents
    KIND = {6: "wood", 2: "grass", 3: "grass", 13: "marsh", 14: "sand", 9: "river", 15: "sea"}
    kinds = [k & 15 for k in open(os.path.join(ROOT, "src/gba/soc_kinds.bin"), "rb").read()]
    maps = [(d, m) for d, D in enumerate(soc.DUNGEONS) for m in D["maps"]]
    for i, (d, m) in enumerate(maps):
        world = m in soc.WORLDS or m == soc.LONE
        for ground in M if world else (6,):
            for _ in range(6 if world else 24):
                G3, EW3 = M[ground]
                C.memset(EW3, 0, 0x40000)
                n, depth = random.choice((0, 3, 7, 11, 13, 14, 15)), random.randrange(1, soc.DEPTH(soc.DUNGEONS[d]) + 1)
                veh = {9: 2, 15: 4}.get(ground, 0) if world else 0
                for a_, f_, v in ((0x02000584, "I", 0x02030000), (FIELD + 0xBE0 + 12, "I", m), (FIELD + 0xBE0 + 48, "I", 0 if world else 1), (0x02030599, "B", depth - 1), (FIELD + 0x3826, "B", n)):
                    b = struct.pack("<" + f_, v)
                    EW3[a_ & 0x3FFFF:(a_ & 0x3FFFF) + len(b)] = b
                dice = [random.choice((random.randrange(65536), random.randrange(8192), random.randrange(16384))), random.randrange(65536)]
                T.gba_dice(G3, (u16 * 2)(*dice), 2)
                if T.gba_call(G3, 0x0805B534, FIELD, 0, 0, 0, 400000) < 0:
                    raise RuntimeError("gba odds: " + T.gba_err(G3).decode())
                q = T.gba_r0(G3) & 1 and (EW3[0x10BDC] | EW3[0x10BDD] << 8) != 0, EW3[0x13826]
                g.w(S["cur_map"], 0x80 | i), g.w(S["soc_floor"], depth), g.w(S["soc_set"], 2 if world else 9), g.w(S["soc_vnext"], veh), g.w(S["battlecounter"], n)
                g.w(S["tmp"] + 4, 0), g.w(S["tmp"] + 5, 0), g.w(S["mapdata"], kinds.index(soc.W_KIND[KIND[ground]]))
                L.nes_dice(g.h, S["StepRoll"], g.bk["StepRoll"], (u16 * 2)(dice[0] >> 6, dice[1] >> 10), 2)
                g.call("U_SocRate")
                g.w(S["battlerate"], g.a)
                g.call("U_StepSM")
                none = not g.r(S["battlerate"])                     # (nobody counts the steps where there are no battles)
                same("the odds on the floors", (bool(g.p & 1), q[1] if none and not q[0] else g.r(S["battlecounter"])), (bool(q[0]), q[1]), (m, "depth", depth, "ground", ground, "steps", n, dice))
                k = "hits" if q[0] else "calm"
                seen_.setdefault(k, set()).add(m)
    g.dice(None)

# ---- physical attacks, with the gear that has rules of its own and with what spells have added (above 255 too)
ULTIMA, RUNEAXE, ORICHALCUM, STAFF, JACKET, CLOAK, RING = 41, 54, 61, 64, 22, 41, 69
def bonus(i, acc, atk, eva, none=0):
    """what spells have added to fighter i (GBA number): ours apart, the GBA's in its own fields"""
    k = i + 9 if i < 4 else i - 4
    for n, v in (("bon_acc", acc), ("bon_atk", atk), ("bon_eva", eva & 255), ("bon_neg", 255 if eva < 0 else 0), ("bon_open", none)):
        g.w(S[n] + k, v)
    pk(UNIT(i) + 38, "hh", atk, acc), pk(UNIT(i) + 44, "h", eva)
def bonuses(i):
    k = i + 9 if i < 4 else i - 4
    return dict(acc=g.r(S["bon_acc"] + k), atk=g.r(S["bon_atk"] + k), eva=g.r(S["bon_eva"] + k) - (256 if g.r(S["bon_neg"] + k) else 0))
def gear(c, wep=0, body=0, shield=0, gloves=0, st=(30, 30, 30, 30, 30), hp=(500, 999), mp=(500, 999)):
    """character c wears it, on both sides"""
    b, p = 0x6100 + 0x40 * c, CHARS + 72 * c
    for k in range(0x40):
        g.w(b + k, 0)
    g.w16(b + 0xA, hp[0]), g.w16(b + 0xC, hp[1]), g.w16(0x6320 + 0x40 * c, mp[0]), g.w16(0x6322 + 0x40 * c, mp[1])
    for k in range(5):
        g.w(b + 0x10 + k, st[k])
    for o, v in ((0x18, wep), (0x1C, body), (0x1D, shield), (0x1F, gloves)):
        g.w(b + o, v and v | 0x80)
    g.call("U_Recalc", x=0x40 * c)
    pk(p, "72x"), pk(p + 20, "4H", *hp, *mp), pk(p + 28, "6B", 1, *st), pk(p + 40, "5B", wep, shield, 0, body, gloves)
    pk(UNIT(c) + 8, "4H", *hp, *mp)
met = {}
def physical(confused=False):
    clear()
    enemy = confused or random.random() < .6       # an enemy attacks (confused: another enemy)
    r = lambda n: random.randrange(n)
    A = dict(atk=random.choice((r(60), r(256))), acc=random.choice((r(60), r(256))), crit=random.choice((r(41), r(100))), hits=1 + r(12), mult=r(3),
             el=random.choice((0, 1 << r(8))), cat=random.choice((0, 1 << r(8))), ail=random.choice((0, 0, 8, 16, 64)), aa=random.choice((0, 4, 16, 1)) if enemy else 0)
    D = dict(eva=random.choice((r(70), r(256))), df=random.choice((r(40), r(256))), mdef=random.choice((r(100), r(256))), weak=r(256) if r(2) else 0, res=r(256) if r(2) else 0,
             cat=random.choice((0, r(256))), ail=random.choice((0, 0, 0, 8, 16, 32, 64)))
    a, d = (4, 5) if confused else (4, 0) if enemy else (0, 4)
    mhp = random.choice((9, r(999) + 1, 999))
    H = dict(st=[r(100) for _ in range(5)], hp=(1 + r(mhp), mhp), mp=(random.choice((r(60), r(1000))), 999))
    if enemy:                                      # (what a character is hit with: the Red Jacket, the Elven Cloak)
        H.update(body=random.choice((0, JACKET)), shield=random.choice((0, 5, CLOAK)))
        A["el"] = random.choice((A["el"], 16))
        D["cat"] = 0 if not confused else D["cat"]
    else:
        H["wep"] = random.choice((0, 1, ULTIMA, RUNEAXE, ORICHALCUM))
    gear(0, **H)
    for i, u in ((a, A), (d, D)):
        pk(UNIT(i), "H", u["ail"])
        if i > 3:
            pk(UNIT(i) + 8, "HH", 999, 999)
    more = lambda n: random.choice((0, 0, r(60), r(256)))
    Ba, Bd = dict(acc=more(0), atk=more(0), eva=0), dict(acc=0, atk=0, eva=random.choice((0, 0, r(100), r(256), -r(256))))
    bonus(a, **Ba), bonus(d, **Bd)
    if not enemy:                                  # (a character's hits follow the accuracy: 0x71FF8, twice as many for the Monk's fists)
        k = 1 + r(2)
        A["hits"] = (A["acc"] // 32 + 1) * k
    u = UNIT(a)
    pk(u + 7, "B", A["mult"]), pk(u + 20, "4H", A["hits"] if enemy else ((A["acc"] + Ba["acc"]) // 32 + 1) * k, A["acc"] + Ba["acc"], A["atk"] + Ba["atk"], A["crit"])
    pk(u + 28, "HH", A["el"], A["cat"]), pk(u + 32, "B", A["aa"]), pk(u + 58, "B", d)
    u = UNIT(d)
    pk(u + 16, "hH", D["eva"] + Bd["eva"], D["df"]), pk(u + 33, "B", D["cat"]), pk(u + 34, "HH", D["weak"], D["res"]), pk(u + 50, "H", D["mdef"])
    dice(300)
    pk(CTL + 72, "I", UNIT(a)), pk(CTL + 80, "B", a)      # (whose turn it is)
    gba(0x7B18C, CTL, a)
    rec = BASE + 0x51E0
    total, hits, ail = gt(rec + 4, "I")[0] & 0xFFFF, *gt(rec + 8, "B"), *gt(rec + 16, "H")
    back, how = gt(rec + 24, "I")[0], gt(rec + 32, "H")[0]             # (Orichalcum: the second record is the attacker's; bit 8 = HP come back)
    turned = gt(rec + 12, "H")[0] & 0x100
    q = [0 if turned else total, hits, ail]
    for k, v in dict(attacker_strength=A["atk"], attacker_hitrate=A["acc"], attacker_critrate=A["crit"], attacker_numhits=A["hits"], attacker_numhitsmult=A["mult"], attacker_element=A["el"],
                     attacker_category=A["cat"], attacker_ailments=A["ail"], attacker_attackailment=A["aa"], defender_evade=D["eva"], defender_absorb=D["df"], defender_magdef=D["mdef"],
                     defender_elemweakness=D["weak"], defender_elemresist=D["res"], defender_category=D["cat"], defender_ailments=D["ail"]).items():
        g.w(S["btl_" + k], v)
    g.w(S["battle_defenderisplayer"], enemy and not confused)
    g.w(S["btl_attacker"], 0x80 if a < 4 else a - 4), g.w(S["btl_defender"], 0x80 if d < 4 else d - 4)
    g.w16(0x84, S["btl_enemystats"]), g.w16(S["btl_enemystats"] + S["en_unknown12"], 999), g.w16(S["btl_defender_hp"], 700)
    g.call("G_Setup"), g.call("G_Hits")
    n = [g.r16(S["battle_totaldamage"]), g.r(S["battle_hitsconnected"]), g.r(S["u_ail"])]
    if not enemy:                                  # what it costs and gives the one who attacks
        hp, mp = H["hp"][0], gt(UNIT(0) + 12, "H")[0]
        q += [min(H["hp"][1], hp + back) if how & 0x100 else max(0, hp - back), mp, min(999, 700 + total) if turned else 700]
        n += [g.r16(0x610A), g.r16(0x6320), g.r16(S["btl_defender_hp"])]
    w = H.get("wep") or (H.get("body"), H.get("shield"))
    met[w] = met.get(w, 0) + (n[1] > 0)
    same("physical", n, q, (A, D, Ba, Bd, H, enemy))

def ring():
    """the end of a round: 1/10 of the maximum HP for those who wear the Angel's Ring and are neither dead nor stone"""
    clear()
    H = []
    for c in range(4):
        mhp = 1 + random.randrange(999)
        H.append(dict(gloves=random.choice((0, 5, RING, RING)), hp=(1 + random.randrange(mhp), mhp)))
        gear(c, **H[c])
        ail = random.choice((0, 0, 4, 32, 1, 2))
        pk(UNIT(c), "H", ail), g.w(0x6101 + 0x40 * c, ail)
    gba(0x7CBA8, CTL)
    q = [min(h["hp"][1], h["hp"][0] + gt(BASE + 0x51E0 + 20 * c + 4, "I")[0]) for c, h in enumerate(H)]
    g.call("U_Ring")
    same("ring", [g.r16(0x610A + 0x40 * c) for c in range(4)], q, H)

def death():
    """who dies or turns to stone loses what spells have done; ours: when the character comes back"""
    clear()
    c, ail = random.randrange(4), random.choice((1, 2))
    gear(c, body=random.randrange(1, 28))
    u, r = UNIT(c), lambda: random.randrange(1, 256)
    bonus(c, r(), r(), random.choice((r(), -r())), 1)
    pk(u, "HHH", ail, 0, 0), pk(u + 7, "B", random.choice((0, 2))), pk(u + 38, "6H", r(), r(), r(), r(), r(), 0xFFFF)
    T.gba_unhook(G, 0x0807028C)                    # (this once: elsewhere it is left out, it also draws)
    for a in (0x080728CC, 0x0803AE08):
        T.gba_hook(G, a, 0)
    gba(0x7028C, BASE, c)
    for a in (0x080728CC, 0x0803AE08):
        T.gba_unhook(G, a)
    T.gba_hook(G, 0x0807028C, 0)
    check_ = [*gt(u + 7, "B"), *gt(u + 38, "6H")]
    g.w(S["btl_defender"], 0x80 | c)
    for k, v in dict(defender_ailments=ail, effectivity=ail, hitrate=0, effect=8, defender_numhitsmult=2, defender_absorb=255, defender_elemresist=255).items():
        g.w(S["btlmag_" + k], v)
    g.call("BtlMag_Effect_CureAilment")
    b = bonuses(c)
    n = [g.r(S["btlmag_defender_numhitsmult"]), b["atk"], b["acc"], g.r(S["btlmag_defender_absorb"]) - g.r(0x6122 + 0x40 * c), b["eva"],
         g.r(S["btlmag_defender_elemresist"]) ^ g.r(0x6124 + 0x40 * c), g.r(S["bon_open"] + 9 + c)]
    same("back from death or stone: hits, attack, accuracy, defense, evade, walls, Dispel", n, check_, (c, ail))

# ---- items used in the menu (0x3110C; what is used up when: t_items.py menu)
MENU, used = 0x02020000, set()
def menu_item():
    clear()
    i = random.choice([*range(1, 8), 9, *range(36, 44)])            # (the rest cure ailments, open the tent or are for battles)
    r = random.randrange
    mhp, mmp = random.choice((r(999) + 1, 990, 999)), random.choice((r(1000), 996, 999))
    dead = i == 9
    H = dict(st=[random.choice((1 + r(99), 97, 98)) for _ in range(5)], hp=(0 if dead else 1 + r(mhp), mhp), mp=(r(mmp + 1), mmp))
    if i in (36, 37) and mhp == 999 or i == 38 and mmp == 999 or not dead and i < 4 and H["hp"][0] == mhp or 3 < i < 7 and H["mp"][0] == mmp or i == 7 and (H["hp"][0], H["mp"][0]) == (mhp, mmp):
        return                                     # (it is not used at all)
    gear(1, **H)
    p = CHARS + 72
    pk(MENU + 0x5714, "I", CHARS), pk(p + 14, "B", dead), g.w(0x6141, dead)
    dice(8)
    gba(0x3110C, MENU, i, 1)
    d = dice.keep[0]
    g.dice([d] * 4)                                # (the menu's own seed: only what is made of the number counts)
    g.call("U_UseItem", a=0x15 + i, x=0x40)
    n = [g.r(0x6141), g.r16(0x614A), g.r16(0x614C), g.r16(0x6360), g.r16(0x6362)] + [g.r(0x6150 + k) for k in range(5)]
    q = [*gt(p + 14, "B"), *gt(p + 20, "4H"), *gt(p + 29, "5B")]
    if n != [int(dead), *H["hp"], *H["mp"], *H["st"]]:
        used.add(i)
    same("item %d in the menu (ailment, HP, MP, five stats)" % i, n, q, H)

# ---- spells
gid = lambda n: (n // 8) * 4 + n % 8 + 1 + (28 if n % 8 >= 4 else 0) if n < 64 else n - 1
MAG = lambda n: [g.rom(0x0C, S["lut_MagicData"] + n * 8 + k) for k in range(5)]
HOLY = 57
STAT = ("hp", "ail", "mult", "morale", "eva", "df", "atk", "acc", "res")
def menu_heal():
    """a cure in the magic menu (0x304DC): each one who is healed with a roll of the own luck"""
    clear()
    r = random.randrange
    n = random.choice([k for k in range(64) if MAG(k)[4] in (6, 7)])
    who, on = r(4), r(4)
    for c in range(4):
        gear(c, st=[1 + r(99) for _ in range(4)] + [2 + r(98)], hp=(1, 999), mp=(500, 999))
    pk(MENU + 0x5714, "I", CHARS)
    dice(8)
    gba(0x304DC, MENU, gid(n), who, on)
    q = [gt(CHARS + 72 * c + 20, "H")[0] - 1 for c in range(4)]
    to = range(4) if MAG(n)[3] == 8 else [on]
    d = iter(dice.keep)
    m = [0] * 4
    for c in to:
        g.dice([next(d)] * 4)
        g.call("U_MenuHeal", a=n, x=0x40 * who, y=0x40 * c)
        m[c] = min(998, g.a | g.x << 8)
    healed.add(n)
    same("cure %d in the menu by %d on %d" % (n, who, on), m, q)
healed = set()

def spell(n=None, fx=None):
    clear()
    r = lambda k: random.randrange(k)
    while True:
        n = r(103) if n is None else n
        m = MAG(n)
        if n not in (64, 65) and m[4] and (fx is None or m[4] in fx):
            break
        n = None
    if fx and 2 in fx and r(4) == 0:
        n, m = HOLY, MAG(HOLY)                      # (the Sage's Staff)
    caster_enemy = n >= 66 or r(3) == 0
    # who is hit follows from the spell: 1,2 = the other side; 4 = itself; 8,10 = its own side
    other = m[3] in (1, 2)
    target_enemy = caster_enemy != other
    cu, tu = (4 if caster_enemy else 0), (5 if caster_enemy else 1) if not other else (0 if caster_enemy else 4)
    if m[3] == 4:
        tu = cu
    it, lk, tl = (random.choice((r(60), r(100))) for _ in range(3))
    if tu == cu:
        tl = lk
    U = dict(hp=1 + r(999), mhp=999, ail=random.choice((0, 0, 0, 4, 8, 16, 32, 64, 128, 0x44)), mult=r(3), morale=r(256) if target_enemy else 255, eva=r(200), df=r(200), atk=r(200),
             acc=r(200), res=random.choice((0, r(256))), weak=random.choice((0, r(256))), mdef=random.choice((r(100), r(256))), cat=random.choice((0, 8, r(256))) if target_enemy else 0)
    if m[4] == 8 and not target_enemy and r(2):
        U["ail"] = random.choice((1, 2))
        U["hp"] = 0 if U["ail"] == 1 else U["hp"]
    if m[4] == 5 and not target_enemy:
        return
    wide = lambda e: e & 0xFF | (0x3E00 if e & 1 else 0) | (0x100 if e & 2 else 0)
    for i in {cu, tu}:                             # (the Sage's Staff, the Red Jacket)
        if i < 4:
            gear(i, wep=random.choice((0, STAFF)), body=random.choice((0, JACKET)))
    if U["ail"] & 3 and tu < 4:                    # (dead or stone: nothing that spells have done is left)
        U.update(mult=1, df=g.r(0x6122 + 0x40 * tu), res=g.r(0x6124 + 0x40 * tu))
    u = UNIT(cu)
    pk(u + 8, "HH", 500, 999), pk(u + 54, "BBB", it, 10, lk), pk(u + 60, "HHH", 1, gid(n), 0), pk(u + 58, "B", tu)
    t = UNIT(tu)
    pk(t, "H", U["ail"]), pk(t + 6, "BB", U["morale"], U["mult"]), pk(t + 8, "HH", U["hp"], U["mhp"]), pk(t + 33, "B", U["cat"]), pk(t + 34, "HH", wide(U["weak"]), wide(U["res"])), pk(t + 50, "H", U["mdef"]), pk(t + 56, "B", tl)
    pk(t + 16, "HH", U["eva"], U["df"]), pk(t + 20, "3H", 1, U["acc"], U["atk"])
    for s in range(9):                             # which enemies are there
        pk(BASE + 0x51CD + s, "B", 0 if 4 + s in (cu, tu) else 1)
    for i in range(4, 13):
        if i not in (cu, tu):
            pk(UNIT(i), "H", 1)
    for i in range(4):
        if i not in (cu, tu):
            pk(UNIT(i), "H", 1)
    # what earlier spells have done: added numbers, and Dispel (then nothing is resisted)
    B = dict(acc=random.choice((0, r(256))), atk=random.choice((0, r(256))), eva=random.choice((0, r(256), -r(256))), none=random.choice((0, 0, 1)))
    if U["ail"] & 3:
        B = dict(acc=0, atk=0, eva=0, none=0)
    bonus(tu, **B)
    if B["none"]:
        U["res"] = 0
        pk(t + 36, "H", 0), pk(t + 48, "H", 0xFFFF)
    pk(CTL + 72, "I", UNIT(cu)), pk(CTL + 80, "B", cu)
    dice(200)
    gba(0x7B568, CTL)
    rec = next(BASE + 0x51E0 + 20 * k for k in range(13) if gt(BASE + 0x51E0 + 20 * k + 1, "B")[0] == tu) if any(gt(BASE + 0x51E0 + 20 * k + 1, "B")[0] == tu and k or gt(BASE + 0x51E0 + 1, "B")[0] == tu for k in range(13)) else None
    if rec is None:
        same("spell %d: no record of the target" % n, 0, 1, (cu, tu))
        return
    # the dice of a spell on all are used up by its other targets: only the target's own count
    amount, hit, flags = gt(rec + 4, "I")[0], gt(rec + 8, "B")[0], gt(rec + 12, "H")[0]
    # NES
    g.w(S["btl_attacker"], (0x80 | cu) if cu < 4 else cu - 4)
    for w, i, l in ((tu, 7, tl), (cu, it, lk)):
        if w < 4:
            g.w(0x6100 + 0x40 * w + 0x12, i), g.w(0x6100 + 0x40 * w + 0x14, l), g.w(0x6100 + 0x40 * w + 0x32, 0)
        else:
            g.w(S["u_enint"] + w - 4, i), g.w(S["u_enluck"] + w - 4, l)
    g.w(S["btl_defender"], (0x80 | tu) if tu < 4 else tu - 4)
    g.w(S["btl_attackid"], n)
    for k, v in dict(hitrate=m[0], effectivity=m[1], element=m[2], effect=m[4], defender_ailments=U["ail"], defender_magdef=U["mdef"], defender_elemweakness=U["weak"], defender_elemresist=U["res"],
                     defender_numhitsmult=U["mult"], defender_morale=U["morale"], defender_absorb=U["df"], defender_strength=U["atk"], defender_evade=U["eva"], defender_category=U["cat"], spellconnected=0).items():
        g.w(S["btlmag_" + k], v)
    g.w16(S["btlmag_defender_hp"], U["hp"]), g.w16(S["btlmag_defender_hpmax"], U["mhp"]), g.w(S["u_defhit"], U["acc"])
    info = f"spell {n} {m} caster {cu} target {tu} int {it} luck {lk}/{tl} {U}"
    if m[4] in (1, 2):
        if m[4] == 2 and not U["cat"] & 8:
            return same("undead only", 0, amount, info)
        g.call("U_SpellDamage")
        return same("damage", g.r16(S["math_basedamage"]), amount, info)
    if m[4] in (6, 7):
        if U["ail"] & 3:
            return
        if m[3] == 8:                              # (on all: the caster, who comes first, takes the first die)
            g.dice(list(dice.keep)[1:])
        g.call("U_SpellHeal")
        return same("cure", g.a | g.x << 8, amount, info)
    # the other effects: carried out on both sides, then the target compared
    gba(0x7BE2C, CTL), gba(0x7C574, CTL)
    if m[4] == 25:                                 # (what the GBA takes; what the NES takes is seen in a battle: t_magic.py new)
        return U["ail"] & 3 or same("fixed damage", m[1], amount, info)
    names = {3: "InflictAilment", 4: "Slow", 5: "LowerMorale", 8: "CureAilment", 9: "AbsorbUp", 10: "ElemResist", 11: "AttackUp", 12: "Fast", 13: "AttackUp2", 14: "EvadeDown", 15: "CureAll",
             16: "EvadeUp", 17: "RemoveResist", 18: "InflictAilment2"}
    if U["ail"] & 3 and m[4] != 8:
        return
    g.call("BtlMag_Effect_" + names[m[4]])
    b = lambda o: gt(t + o, "h")[0]
    cap = lambda x: max(0, min(255, x))
    q = dict(hp=gt(t + 8, "H")[0], ail=gt(t, "H")[0], mult=gt(t + 7, "B")[0], morale=gt(t + 6, "B")[0], eva=b(44), df=cap(U["df"] + b(42)), atk=b(38), acc=b(40),
             res=0 if b(48) else U["res"] | el8(gt(t + 46, "H")[0]))
    e = dict(hp=g.r16(S["btlmag_defender_hp"]), ail=g.r(S["btlmag_defender_ailments"]), mult=g.r(S["btlmag_defender_numhitsmult"]), morale=g.r(S["btlmag_defender_morale"]),
             df=g.r(S["btlmag_defender_absorb"]), res=g.r(S["btlmag_defender_elemresist"]), **bonuses(tu))
    if e["ail"] & 1 and not U["ail"] & 1:          # a death spell: the NES sets the HP to 0 later
        e["hp"] = q["hp"]
    diff = {k: (e[k], q[k]) for k in e if e[k] != q[k]}
    same("effect %d (NES, GBA)" % m[4], diff, {}, info)

if "rest" not in ARGS and "levels" not in ARGS:    # (three parts, to run side by side: monsters, rest, levels)
    section("surprise and first strike", surprise, 4 * N)
    section("what the monsters do: attack, spell, special, run away", plan, 6 * N)
    section("running", running, 2 * N)
    section("a step on the world map: battle, group, steps", step_world, 12 * N)
    check(set(range(1, 13)) <= set(seen_) and seen_["edge"] < .3 * 12 * N, "all 12 terrains of the GBA met (%s)" % {k: v for k, v in seen_.items() if k != "map"})
    section("a step in a dungeon: battle, group, steps", step_dungeon, 6 * N)
    check(len(seen_["map"]) >= 41, "%d floors with groups compared" % len(seen_["map"]))
    section("the battles of the extra dungeons' floors, by depth and ground", floors, 1)
    check(len(seen_["floors"]) > 50, "%d floors with battles" % len(seen_["floors"]))
    section("how often battles come on those floors", odds, 1)
    check(len(seen_["hits"]) > 50 and len(seen_["calm"] - seen_["hits"]) > 25, "%d floors where battles came, %d without any" % (len(seen_["hits"]), len(seen_["calm"] - seen_["hits"])))
    section("a confused monster attacks another one", lambda: physical(True), N)
    for w, (n, ok) in wrapped.items():
        check(n == ok, f"{w}: {n} cases (the GBA's number wraps around: docs/RULES.md), {n - ok} not as meant")
if "monsters" not in ARGS and "levels" not in ARGS:
    section("attack, accuracy, defense, evade", derived, N)
    section("the numbers of a character in battle: hits, accuracy, attack, criticals, evade, defense, resistances", into_battle, 2 * N)
    section("level up", level, N)
    section("physical attacks", physical, 3 * N)
    check(all(met.get(w, 0) >= N // 25 for w in (ULTIMA, RUNEAXE, ORICHALCUM, (JACKET, 0), (0, CLOAK))), "Ultima Weapon, Rune Axe, Orichalcum, Red Jacket and Elven Cloak were met: %s" % met)
    section("the Angel's Ring", ring, N // 4)
    section("back from death or stone", death, N // 4)
    section("who acts first", order, N)
    section("sleep and paralysis at the end of a round", wake, N)
    section("damage spells", lambda: spell(fx=(1, 2)), N)
    section("cures", lambda: spell(fx=(6, 7)), N)
    section("fixed damage", lambda: spell(fx=(25,)), 60)
    table = []                                     # what the ROM has of each spell and each attack of a monster
    for n in range(103):
        t = ROM[0x1A1980 + 16 * gid(n):][:16] if n not in (64, 65) else None
        if t:
            pw, el, fx = t[2] | t[3] << 8, el8(t[4] | t[5] << 8), {23: 25}.get(t[6], t[6])
            want = [t[8], el8(pw) if fx in (10, 17) else pw, el, t[1], fx]
            if MAG(n) != want:
                table.append((n, MAG(n), want))
    check(not table, "accuracy, power, element, targets and effect of the 64 spells and 37 attacks of monsters as in the GBA's table: %s" % table[:6])
    T.gba_hook(G, 0x08039908, 0)                   # (draws)
    section("items in the menu", menu_item, N)
    check(len(used) == 16, "all 16 of them did something: %s" % sorted(used))
    section("cures in the magic menu", menu_heal, N)
    check(len(healed) == 6, "with all six: %s" % sorted(healed))
    section("ailments, buffs and the rest", lambda: spell(fx=(3, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18)), N)
if "rest" not in ARGS and "monsters" not in ARGS:
    section("level up: all 12 classes x 98 levels (rounds)", every_level, 2)
    section("24 careers from level 1 to 99, with and without the class change (rounds)", careers, 2)
if os.environ.get("COVER"):                        # (which of the GBA's code these comparisons have run: test/gba_cover.py)
    T.gba_cov.restype, T.gba_cov.argtypes = C.POINTER(C.c_uint8 * 0x100000), [C.c_void_p]
    open(os.environ["COVER"], "wb").write(bytes(T.gba_cov(G).contents))
done()
