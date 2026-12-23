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
    EW[:] = bytes(0x40000)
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

# ---- physical attacks
def physical():
    clear()
    enemy = random.random() < .6                   # an enemy attacks
    r = lambda n: random.randrange(n)
    A = dict(atk=random.choice((r(60), r(256))), acc=random.choice((r(60), r(256))), crit=random.choice((r(41), r(100))), hits=1 + r(12), mult=r(3),
             el=random.choice((0, 1 << r(8))), cat=random.choice((0, 1 << r(8))), ail=random.choice((0, 0, 8, 16, 64)), aa=random.choice((0, 4, 16, 1)) if enemy else 0)
    D = dict(eva=random.choice((r(70), r(256))), df=random.choice((r(40), r(256))), mdef=random.choice((r(100), r(256))), weak=r(256) if r(2) else 0, res=r(256) if r(2) else 0,
             cat=random.choice((0, r(256))), ail=random.choice((0, 0, 0, 8, 16, 32, 64)))
    a, d = (4, 0) if enemy else (0, 4)
    for i, u in ((a, A), (d, D)):
        pk(UNIT(i), "H", u["ail"])
        pk(UNIT(i) + 8, "HH", 999, 999)
    u = UNIT(a)
    pk(u + 7, "B", A["mult"]), pk(u + 20, "4H", A["hits"], A["acc"], A["atk"], A["crit"]), pk(u + 28, "HH", A["el"], A["cat"]), pk(u + 32, "B", A["aa"]), pk(u + 58, "B", d)
    u = UNIT(d)
    pk(u + 16, "HH", D["eva"], D["df"]), pk(u + 33, "B", D["cat"]), pk(u + 34, "HH", D["weak"], D["res"]), pk(u + 50, "H", D["mdef"])
    dice(300)
    gba(0x7B18C, CTL, a)
    rec = BASE + 0x51E0
    q = [gt(rec + 4, "I")[0] & 0xFFFF, *gt(rec + 8, "B"), *gt(rec + 16, "H")]
    for k, v in dict(attacker_strength=A["atk"], attacker_hitrate=A["acc"], attacker_critrate=A["crit"], attacker_numhits=A["hits"], attacker_numhitsmult=A["mult"], attacker_element=A["el"],
                     attacker_category=A["cat"], attacker_ailments=A["ail"], attacker_attackailment=A["aa"], defender_evade=D["eva"], defender_absorb=D["df"], defender_magdef=D["mdef"],
                     defender_elemweakness=D["weak"], defender_elemresist=D["res"], defender_category=D["cat"], defender_ailments=D["ail"]).items():
        g.w(S["btl_" + k], v)
    g.w(S["battle_defenderisplayer"], enemy)
    g.call("U_PhysSetup"), g.call("U_PhysHits")
    same("physical", [g.r16(S["battle_totaldamage"]), g.r(S["battle_hitsconnected"]), g.r(S["u_ail"])], q, (A, D, enemy))

# ---- spells
gid = lambda n: (n // 8) * 4 + n % 8 + 1 + (28 if n % 8 >= 4 else 0) if n < 64 else n - 1
MAG = lambda n: [g.rom(0x0C, S["lut_MagicData"] + n * 8 + k) for k in range(5)]
STAT = ("hp", "ail", "mult", "morale", "eva", "df", "atk", "acc", "res")
def spell(n=None, fx=None):
    clear()
    r = lambda k: random.randrange(k)
    while True:
        n = r(92) if n is None else n
        m = MAG(n)
        if n not in (64, 65) and m[4] and (fx is None or m[4] in fx):
            break
        n = None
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
    names = {3: "InflictAilment", 4: "Slow", 5: "LowerMorale", 8: "CureAilment", 9: "AbsorbUp", 10: "ElemResist", 11: "AttackUp", 12: "Fast", 13: "AttackUp2", 14: "EvadeDown", 15: "CureAll",
             16: "EvadeUp", 17: "RemoveResist", 18: "InflictAilment2"}
    if U["ail"] & 3 and m[4] != 8:
        return
    g.call("BtlMag_Effect_" + names[m[4]])
    b = lambda o: gt(t + o, "h")[0]
    cap = lambda x: max(0, min(255, x))
    q = dict(hp=gt(t + 8, "H")[0], ail=gt(t, "H")[0], mult=gt(t + 7, "B")[0], morale=gt(t + 6, "B")[0], eva=cap(U["eva"] + b(44)), df=cap(U["df"] + b(42)), atk=cap(U["atk"] + b(38)), acc=cap(U["acc"] + b(40)),
             res=0 if b(48) else U["res"] | el8(gt(t + 46, "H")[0]))
    e = dict(hp=g.r16(S["btlmag_defender_hp"]), ail=g.r(S["btlmag_defender_ailments"]), mult=g.r(S["btlmag_defender_numhitsmult"]), morale=g.r(S["btlmag_defender_morale"]), eva=g.r(S["btlmag_defender_evade"]),
             df=g.r(S["btlmag_defender_absorb"]), atk=g.r(S["btlmag_defender_strength"]), acc=g.r(S["u_defhit"]), res=g.r(S["btlmag_defender_elemresist"]))
    if e["ail"] & 1 and not U["ail"] & 1:          # a death spell: the NES sets the HP to 0 later
        e["hp"] = q["hp"]
    diff = {k: (e[k], q[k]) for k in e if e[k] != q[k]}
    same("effect %d (NES, GBA)" % m[4], diff, {}, info)

if "levels" not in ARGS:                           # (two parts, to run side by side: rest, levels)
    section("attack, accuracy, defense, evade", derived, N)
    section("level up", level, N)
    section("physical attacks", physical, N)
    section("who acts first", order, N)
    section("sleep and paralysis at the end of a round", wake, N)
    section("damage spells", lambda: spell(fx=(1, 2)), N)
    section("cures", lambda: spell(fx=(6, 7)), N)
    section("ailments, buffs and the rest", lambda: spell(fx=(3, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18)), N)
if "rest" not in ARGS:
    section("level up: all 12 classes x 98 levels (rounds)", every_level, 2)
    section("24 careers from level 1 to 99, with and without the class change (rounds)", careers, 2)
done()
