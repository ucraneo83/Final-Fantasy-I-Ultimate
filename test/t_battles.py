"""Every battle formation (and its B variant) is fought to the end by a strong party
that keeps attacking: it must end, back on the map, with the EXP the monsters are
worth, and nothing written to the screen outside of vblank.   python3 test/t_battles.py [-v]
"""
from multiprocessing import Pool
from common import *

def fight(f):
    random_seed = f * 7 & 255
    g = Game(level=50, classes="0,2,3,5", weapons="0:39*,2:38*,3:25*", armor="0:10*,0:22*,0:31*,0:39*,1:14*,2:9*,3:16*,3:13", spells="all", gold=100)
    S = g.sym
    for c in range(4):                                  # strong enough for all of them
        b = 0x6100 + 64 * c
        for k in range(5):
            g.w(b + 0x10 + k, 99)
        g.w16(b + 0xA, 999), g.w16(b + 0xC, 999)
        g.w(b + 0x27, 200)
        g.w(b + 0x26, 60), g.w(b + 0x7, 0), g.w(b + 0x8, 0), g.w(b + 0x9, 7)      # level 61, some EXP
        g.sub("U_Recalc", x=64 * c)
    g.w(S["respondrate"], 7)
    g.w(S["btl_rngstate"], random_seed)
    e0, gp0 = [g.r24(0x6107 + 64 * c) for c in range(4)], g.r24(0x601C)
    g.battle(f)
    if not g.till(lambda: g.r(S["btl_enemycount"]) and g.bank == 0x0C and g.r(S["btl_result"]) == 0, 600):
        return f, "did not start"
    g.step(60)
    ids = [g.r(S["btl_enemyIDs"] + i) for i in range(9)]
    prg = g.prg
    base = 0x0C * 0x4000 + (S["data_EnemyStats"] & 0x3FFF)
    stat = lambda i, o: prg[base + 20 * i + o] | prg[base + 20 * i + o + 1] << 8
    names = [i for i in ids if i != 255]
    if not names:
        return f, "no monsters"
    # fight: A picks FIGHT and the first target; everybody is healed between the rounds
    n = 0
    while g.r(S["battle_bank"]) in (0x0C, 0x10) and n < 40000:
        g.hold("a" if n % 10 < 4 else ""), g.step()
        n += 1
        if n % 50 == 0:
            for c in range(4):
                b = 0x6100 + 64 * c
                if g.r(b + 1) & 1 == 0:
                    g.w16(b + 0xA, 999)
                g.w(b + 1, 0)
        if g.r(S["btl_result"]) in (1, 3) and g.bank == 0x0C:
            return f, f"result {g.r(S['btl_result'])}"
    if n >= 40000:
        return f, "no end: " + " ".join("%02X" % g.r(S["btl_enemyIDs"] + i) for i in range(9))
    ran = [i for i in range(9) if ids[i] != 255 and g.r16(S["btl_enemystats"] + 20 * i + 13) == 0]
    if f == 0x7B:                                       # Chaos: the ending starts
        g.step(1500)
        return f, None if g.badvram[0] == 0 else f"vram {g.badvram}"
    g.trap("EnterOverworldLoop")
    back = False
    for i in range(20000):                              # the messages, until the map is back
        g.hold("a" if i % 10 < 4 else ""), g.step()
        if g.hits():
            back = True
            break
    if not back:
        return f, "the map does not come back"
    g.hold(""), g.step(100)
    exp = sum(stat(i, 0) for k, i in enumerate(ids) if i != 255 and k not in ran)
    gp = sum(stat(i, 2) for k, i in enumerate(ids) if i != 255 and k not in ran)
    got = [g.r24(0x6107 + 64 * c) - e0[c] for c in range(4)]
    want = max(1, exp // 4)
    if got != [want] * 4:
        return f, f"EXP {got}, not {want} (monsters {names}, ran {ran})"
    if g.r24(0x601C) - gp0 != gp:
        return f, f"gold {g.r24(0x601C) - gp0}, not {gp}"
    if g.badvram[0]:
        return f, f"vram {g.badvram}"
    return f, None

if __name__ == "__main__":
    form = open(VANILLA, "rb").read()[16 + 0x2C400:]
    used = lambda f: f < 128 or any(q & 15 for q in form[16 * (f & 127) + 14:16 * (f & 127) + 16])       # (some have no B variant)
    fs = [int(a, 16) for a in ARGS if a != "-v"] or [f for f in range(256) if used(f)]
    with Pool(int(os.environ.get("JOBS", min(16, os.cpu_count())))) as p:
        for f, why in p.imap(fight, fs):
            check(why is None, f"formation {f:02X}" + (": " + why if why else ""))
    done()
