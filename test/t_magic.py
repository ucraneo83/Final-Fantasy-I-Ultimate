"""Every spell and every special attack in a real battle.   python3 test/t_magic.py [party] [monsters] [confused] [-v]

party     each of the 64 spells is chosen in the menu and cast, once with dice that let it take hold and once with
          dice that do not: who is hit, what changes (and nothing else), the MP
monsters  each entry of each monster's list of spells and specials, chosen by the monster itself (U_EnemyPlan)
new       the same for the monsters of the extra dungeons
confused  a confused monster attacks its own side, a silenced one casts nothing, both to the end of the round
The amounts themselves are compared with the GBA code in test/gba_compare.py.
"""
from multiprocessing import Pool
from common import *

CH, MP = lambda c: 0x6100 + 64 * c, lambda c: 0x6320 + 64 * c
PARTS = [a for a in ARGS if a[0] not in "-"] or ["party", "monsters", "new", "confused"]
S, BK = labels()
PRG = open(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), "rb").read()[16:]
at = lambda name, o=0: BK[name] * 0x4000 + (S[name] & 0x3FFF) + o
DATA = lambda n: PRG[at("lut_MagicData", 8 * n):at("lut_MagicData", 8 * n + 8)]          # accuracy, power, element, target, effect
NEW = [False]                                      # a battle of the extra dungeons: there 0-66 are the new monsters
STAT = lambda e: GBA("soc_stats.bin")[20 * e:20 * e + 20] if NEW[0] and e < 67 else PRG[at("data_EnemyStats", 20 * e):at("data_EnemyStats", 20 * e + 20)]
GBA = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
FORM = open(VANILLA, "rb").read()[16 + 0x2C400:]
EN = lambda k, f: S["btl_enemystats"] + 20 * k + S["en_" + f]
IB = lambda c, f: S["btl_chstats"] + 18 * c + S["btlch_" + f]
DEAD, STONE, MUTE, CONF = 1, 2, 0x40, 0x80


def who_is_in(f):
    """monsters of formation f (+ 80: its variant B), with their smallest and largest number"""
    r = FORM[16 * (f & 127):16 * (f & 127) + 16]
    q = r[14:16] if f & 128 else r[6:10]
    return [(r[2 + k], x >> 4, x & 15) for k, x in enumerate(q) if x]


def enemy(g, k):
    d = {n: g.r(EN(k, f)) for n, f in (("def", "defense"), ("mult", "numhitsmult"), ("ail", "ailments"), ("morale", "morale"), ("eva", "evade"), ("atk", "strength"))}
    d["acc"] = g.r(S["u_enhit"] + k)
    for n, v in added(g, k).items():
        d[n] += v
    d.update(hp=g.r16(EN(k, "hp")), res=g.r(S["u_enres"] + k), there=g.r(S["btl_enemyIDs"] + k) != 255)
    return d


def player(g, c):
    d = {n: g.r(IB(c, f)) for n, f in (("def", "absorb"), ("mult", "numhitsmult"), ("eva", "evade"), ("atk", "dmg"), ("acc", "hitrate"), ("res", "elemresist"))}
    for n, v in added(g, c + 9).items():
        d[n] += v
    d.update(ail=g.r(CH(c) + 1), hp=g.r16(CH(c) + 0xA), top=g.r16(CH(c) + 0xC), topmp=g.r16(S["ch_maxmp16"] + 64 * c), morale=0, there=True)
    return d


def snap(g):
    return [player(g, c) for c in range(4)] + [enemy(g, k) for k in range(9)]


def start(f, **k):
    """formation f, at the commands of the first character; everybody has HP to spare"""
    k.setdefault("level", 50), k.setdefault("classes", "10,3,0,2")
    g = Game(**k) if isinstance(f, int) else in_dungeon(f[0], **k)
    g.w(S["respondrate"], 7)
    for c in range(4):
        g.w16(CH(c) + 0xA, 600), g.w16(CH(c) + 0xC, 900), g.w16(MP(c), 500), g.w16(MP(c) + 2, 500)
    for x in (("ch_agil", 1), ("ch_luck", 1)):     # no first strike, and with the dice below no surprise
        g.w(S[x[0]], x[1])
    g.menu = g.trap("PrepAndGetBattleMainCommand")
    g.dice([50] * 60)
    if isinstance(f, int):
        g.battle(f)
    else:
        g.w(S["btlformation"], f[1]), g.w(S["tileprop"], 0x20)
    if not commands(g, 0):
        raise RuntimeError("no commands in formation %s" % (f,))
    g.dice(None)
    return g


def in_dungeon(d, **k):
    """on the first floor of extra dungeon d"""
    import soul
    g = soul.visit(d, seed=77, **k)
    soul.deep(g, 1)
    return g


def new_places():
    """for each entry of the lists of the new monsters: a formation with one that has it"""
    import soul
    jobs, done_ = [], set()
    for d in range(4):
        for i in range(soul.STARTS[d], soul.STARTS[d + 1]):
            r = soul.FORMS[28 * i:28 * i + 28]
            for e, q in zip(r[2:6], r[6:10]):
                a = AIOF[128 + e] if e < 67 and q else 44
                if a == 44 or a in done_:
                    continue
                done_.add(a)
                L = AI[16 * a:16 * a + 16]
                jobs += [((d, i - soul.STARTS[d]), e, "spell", k, n) for k, n in enumerate(L[2:10]) if n != 255 and L[0]]
                jobs += [((d, i - soul.STARTS[d]), e, "special", k, n) for k, n in enumerate(L[11:15]) if n != 255 and L[1]]
    return jobs, done_


BEGUN = {}


def begin(f, **k):
    """a copy of the battle that start() made (once in each process)"""
    if f not in BEGUN:
        BEGUN.clear()
        BEGUN[f] = start(f, **k)
    g = Game.clone(BEGUN[f])
    g.hits()
    return g


def commands(g, c, n=4000):
    for i in range(n):
        g.step()
        if any(h[0] == g.menu for h in g.hits()) and g.r(S["btlcmd_curchar"]) == c:
            g.step(25)
            return True
    return False


def fight(g, c):
    """character c chooses Attack, and the first target if there is one to choose (not with a fiend)"""
    for press in range(2):
        g.hold("a")
        for i in range(34):                        # (not longer than needed: the round may start with a fast monster)
            if i == 3:
                g.hold("")
            g.step()
            if g.r(S["btl_charcmdbuf"] + 4 * c):
                g.hold("")
                return


def attack(g, first):
    """the others choose Attack"""
    for c in range(first, 4):
        if not commands(g, c, 600):
            return False
        fight(g, c)
    return True


def until(g, trap, n=9000):
    for i in range(n):
        g.step()
        h = [x for x in g.hits() if x[0] == trap]
        if h:
            return h[0]


def expected(t, m, n, kind, mdef, weak, cat, roll):
    """what spell m does to the target t (a copy is changed) if the roll of 0-200 is this one"""
    acc, pw, el, _, fx = m[:5]
    q = dict(t)
    if fx not in (8, 15) and t["ail"] & (DEAD | STONE):
        return q
    took = 148 + acc - mdef - (148 if t["res"] & el else 0) + (40 if weak & el else 0) >= roll
    if fx == 3 and took and not t["ail"] & pw:
        q["ail"] |= pw
    if fx == 4 and took:
        q["mult"] = max(0, t["mult"] - 1)
    if fx == 5 and took and kind == "enemy":
        q["morale"] = max(0, t["morale"] - pw)
    if fx == 8 and t["ail"] & pw:
        q["ail"] &= ~pw
        if t["ail"] & pw & 1:
            q["hp"] = 900 if acc == 255 else 1
    if fx == 9:
        q["def"] = min(255, t["def"] + pw)
    if fx == 10:
        q["res"] |= pw
    if fx == 11:
        q["acc"], q["atk"] = t["acc"] + acc, t["atk"] + pw
    if fx == 12:
        q["mult"] = min(2, t["mult"] + 1)
    if fx == 13:
        q["atk"] = t["atk"] + pw
    if fx == 14 and (took or n == 0x17):
        q["eva"] = t["eva"] - pw
    if fx == 15 and not t["ail"] & 3:
        q["ail"], q["hp"] = 0, None                # (all: the maximum)
    if fx == 16:
        q["eva"] = t["eva"] + pw
    if fx == 17 and took:
        q["res"] = 0
    if fx == 25:                                   # (Excalipur)
        q["hp"] = max(0, t["hp"] - pw)
        q["ail"] |= q["hp"] == 0
    if not fx < 19 and fx != 25:
        q["hp"] = "no rule for effect %d" % fx
    if fx == 18 and not t["res"] & el and t["hp"] <= 300 and not t["ail"] & pw:
        q["ail"] |= pw
    return q


def judge(before, after, n, caster, target, roll, facts):
    """compare a snapshot before and after with what spell n should have done; the first difference as text"""
    m = DATA(n)
    fx, el = m[4], m[2]
    side = range(4, 13) if (caster < 4) == (m[3] in (1, 2)) else range(4)
    hit = [caster] if m[3] == 4 else [i for i in side if before[i]["there"] and not (caster >= 4 and i < 4 and before[i]["ail"] & 3)] if m[3] in (1, 8) else target
    bad = []
    for i in range(13):
        b, a = before[i], after[i]
        if not b["there"]:
            continue
        kind, mdef, weak, cat, mhp = facts[i]
        if i not in hit:
            if a != b:
                bad.append(f"{i} is no target but changed: {[(k, b[k], a[k]) for k in b if a[k] != b[k]]}")
            continue
        q = expected(b, m, n, kind, mdef, weak, cat, roll)
        if fx in (1, 2, 6, 7) and not b["ail"] & 3:
            d = a["hp"] - b["hp"]
            if fx == 2 and not cat & 8:
                ok = d == 0
            elif fx in (1, 2):
                ok = d < 0 and (a["hp"] > 0 or a["ail"] & 1)
                if a["hp"] == 0:
                    q["ail"] |= 1
            else:
                ok = d > 0 and a["hp"] <= mhp
            q["hp"] = a["hp"]
            if not ok:
                bad.append(f"{i}: HP {b['hp']} -> {a['hp']}")
        if fx == 15 and q["hp"] is None:
            q["hp"] = mhp
        if kind == "player" and q["ail"] & 1 and not b["ail"] & 1:
            q["hp"] = 0 if a["hp"] != b["hp"] else b["hp"]     # (0 at once or when the status is drawn; it is looked at again after the round)
        if kind == "enemy" and q["ail"] & 3:
            q["there"] = False
        dif = [(k, "was", b[k], "is", a[k], "not", q[k]) for k in q if a[k] != q[k]]
        if dif:
            bad.append(f"{i}: {dif}")
    return "; ".join(bad)


def facts_of(g):
    r = [("player", g.r(IB(c, "magdef")), g.r(IB(c, "elemweak")), 0, g.r16(CH(c) + 0xC)) for c in range(4)]
    for k in range(9):
        e = g.r(S["btl_enemyIDs"] + k)
        s = STAT(e) if e != 255 else bytes(20)
        r.append(("enemy", s[17], s[18], s[16], s[4] | s[5] << 8))
    return r


# ---------------------------------------------------------------- the party
UNDEAD = lambda e: STAT(e)[16] & 8
MIXED = [f for f in range(0x73) if not FORM[16 * f + 13] & 1 and any(UNDEAD(e) and lo for e, lo, hi in who_is_in(f)) and any(not UNDEAD(e) and lo for e, lo, hi in who_is_in(f))]


def party(job):
    n, hits = job
    m = DATA(n)
    name = "spell %02X (effect %d, target %d), %s" % (n, m[4], m[3], "it takes hold" if hits else "it fails")
    try:
        g = begin(MIXED[0], spells="none")
        L = n // 8
        g.w(S["ch_spells"] + 4 * L, n + 1)
        g.step(1)
        ail = 0
        if m[4] == 8:                              # something to cure
            ail = m[1] & -m[1] if m[1] & 3 else m[1]
        for k in range(9):
            g.w16(EN(k, "hp"), 250 if m[4] == 18 else 5000), g.w(EN(k, "numhitsmult"), 1)
        g.w(IB(1, "numhitsmult"), 1), g.w(IB(0, "numhitsmult"), 1)
        if m[4] == 17:
            for k in range(9):
                g.w(S["u_enres"] + k, 0x70)
        if ail:
            g.w(CH(1) + 1, ail)
            if ail & 1:
                g.w16(CH(1) + 0xA, 0)
        mp0 = g.r16(MP(0))
        g.press("down"), g.wait(12), g.press("a"), g.wait(50)          # Magic
        g.press("a"), g.wait(20)                                        # the only one in the list
        if m[4] == 0:                              # (no use in battle)
            pass
        if m[3] == 16:
            g.press("down"), g.wait(12)            # the second one
        if m[3] in (2, 16):
            g.press("a"), g.wait(3)
        cmd = [g.r(S["btl_charcmdbuf"] + i) for i in range(4)]
        if cmd[0] != 0x40 or cmd[1] != n:
            return name, f"the command is {cmd}"
        use, end = g.trap("Player_DoMagic"), g.trap("Battle_EndMagicTurn")
        nothing = g.trap("ShowAltBattleMessage_ClearAllBoxes")
        g.hits()
        rest = [c for c in range(1, 4) if not g.r(CH(c) + 1) & 0x33]
        for c in rest:
            if not commands(g, c, 900):
                return name, f"no commands for {c}"
            fight(g, c)
        for i in range(12000):                     # up to the turn of the caster
            g.step()
            if any(h[0] == use for h in g.hits()):
                break
            for k in range(9):                     # (the others attack: nobody dies before)
                if g.r(S["btl_enemyIDs"] + k) != 255:
                    g.w16(EN(k, "hp"), 250 if m[4] == 18 else 5000)
            for c in range(4):
                if g.r(CH(c) + 1) & 3 == 0:
                    g.w16(CH(c) + 0xA, 600)
        else:
            return name, "never cast"
        roll = 0 if hits else 200
        g.dice([roll] * 200)                       # (Roll: the number % the range)
        before, facts = snap(g), facts_of(g)
        for i in range(9000):
            g.step()
            h = {x[0] for x in g.hits()}
            if end in h or nothing in h:
                break
        else:
            return name, "the turn does not end"
        after = snap(g)
        if g.r16(MP(0)) != mp0 - GBA("mpcost.bin")[n]:
            return name, f"MP {mp0} -> {g.r16(MP(0))}, cost {GBA('mpcost.bin')[n]}"
        t = g.r(S["btl_defender"])
        why = judge(before, after, n, 0, [t & 3 if t & 0x80 else t + 4], roll, facts) if m[4] else ("something changed" if before != after else "")
        if m[3] == 16 and t != 0x81:
            why = f"target {t:02X}, not the second character"
        g.dice(None)
        if not why:                                # and the round goes on to the next commands, or the battle ends
            for i in range(9000):
                g.step()
                if any(h[0] == g.menu for h in g.hits()) or g.r(S["btl_result"]):
                    break
                for c in range(4):
                    if g.r(CH(c) + 1) & 3 == 0:
                        g.w16(CH(c) + 0xA, 600)
            else:
                why = "the round does not end"
        if not why and g.badvram[0]:
            why = f"vram {g.badvram}"
        return name, why
    except RuntimeError as e:
        return name, str(e)[:200]


# ---------------------------------------------------------------- the monsters
AI, AIOF = GBA("ai.bin"), GBA("aiof.bin")


def places():
    """(monster, formation) for every list, and its entries: (kind, place in the list, spell)"""
    out, seen = [], set()
    for f in range(0x100):
        for e, lo, hi in who_is_in(f):
            if lo and AIOF[e] not in seen and AIOF[e] != 44:
                seen.add(AIOF[e])
                a = AI[16 * AIOF[e]:16 * AIOF[e] + 16]
                out += [(f, e, "spell", p, a[2 + p]) for p in range(8) if a[2 + p] != 255]
                out += [(f, e, "special", p, a[11 + p]) for p in range(4) if a[11 + p] != 255]
    return out, seen


def monsters(job):
    f, e, what, pos, n = job
    NEW[0] = not isinstance(f, int)
    m = DATA(n)
    name = "monster %02X, %s %d: %02X (effect %d, target %d)" % (e, what, pos, n, m[4], m[3])
    try:
        g = begin(f)
        ks = [k for k in range(9) if g.r(S["btl_enemyIDs"] + k) == e]
        if not ks:
            return name, f"not in formation {f}"
        me = ks[-1]
        for k in range(9):
            if g.r(S["btl_enemyIDs"] + k) == 255:
                continue
            g.w16(EN(k, "hp"), 5000)
            g.w(EN(k, "morale"), 255), g.w(EN(k, "numhitsmult"), 1)
            g.w(EN(k, "ailments"), 0x20 if k != me else MUTE if what == "special" else 0)
            g.w(S["u_newail"] + 4 + k, 1)
        g.w(EN(me, "aimagpos" if what == "spell" else "aiatkpos"), pos)
        for c in range(4):
            g.w(IB(c, "numhitsmult"), 1)
        fight(g, 0)
        if not attack(g, 1):
            return name, "no commands"
        do, end, plan = g.trap("Enemy_DoMagicEffect"), g.trap("Battle_EndMagicTurn"), g.trap("U_EnemyPlan")
        g.hits()
        g.dice([0] * 400)                          # it does what is on the list, and it takes hold
        low = m[4] == 18                           # (only for 300 HP or less)
        planned = False
        for i in range(12000):
            g.step()
            h = [x for x in g.hits()]
            planned |= any(x[0] == plan for x in h)
            if any(x[0] == do for x in h):
                break
            for c in range(4):
                if g.r(CH(c) + 1) & 3 == 0:
                    g.w16(CH(c) + 0xA, 250 if low else 900 if m[4] in (1, 2) else 600)
            for k in range(9):
                if g.r(S["btl_enemyIDs"] + k) != 255:
                    g.w16(EN(k, "hp"), 5000)
        else:
            return name, "never used" + ("" if planned else " (it had no turn)")
        if m[4] in (6, 7, 15):                     # (hurt before the cure begins; the maximum is far below 5000)
            for k in range(9):
                if g.r(S["btl_enemyIDs"] + k) != 255:
                    g.w16(EN(k, "hp"), 1)
        before, facts = snap(g), facts_of(g)
        if g.r(S["btl_attackid"]) != n:
            return name, "it used %02X" % g.r(S["btl_attackid"])
        if until(g, end) is None:
            return name, "the turn does not end"
        after = snap(g)
        t = g.r(S["btl_defender"])
        why = judge(before, after, n, 4 + me, [t & 3 if t & 0x80 else t + 4], 0, facts)
        if not why and g.r(S["btl_attacker"]) != me:
            why = "attacker %02X" % g.r(S["btl_attacker"])
        g.dice(None)
        if not why:
            for i in range(12000):
                g.step()
                if any(h[0] == g.menu for h in g.hits()) or g.r(S["btl_result"]):
                    break
            else:
                why = "the round does not end"
        for c in range(4):
            if not why and g.r(CH(c) + 1) & 1 and g.r16(CH(c) + 0xA):
                why = f"character {c} is dead with {g.r16(CH(c) + 0xA)} HP"
        if not why and g.badvram[0]:
            why = f"vram {g.badvram}"
        return name, why
    except RuntimeError as e:
        return name, str(e)[:200]


# ---------------------------------------------------------------- confused and silenced monsters
def confused(job):
    what, seed = job
    name = "%s, dice %02X" % (what, seed)
    try:
        f = 0x1E if what != "silenced" else next(f for f in range(0x73) if any(AI[16 * AIOF[e]] and lo for e, lo, hi in who_is_in(f)))
        g = begin(f)
        there = [k for k in range(9) if g.r(S["btl_enemyIDs"] + k) != 255]
        last = what == "confused, alone, 1 HP"
        for k in there:
            g.w16(EN(k, "hp"), 5000), g.w(EN(k, "ailments"), MUTE if what == "silenced" else CONF), g.w(EN(k, "morale"), 255)
            if last and k != there[0]:
                g.w(S["btl_enemyIDs"] + k, 255)
        there = there[:1] if last else there
        cast, hit = g.trap("Enemy_DoMagicEffect"), g.trap("EnemyAttackEnemy_Physical")
        plan, turn = g.trap("U_EnemyPlan"), g.trap("Battle_DoEnemyTurn")
        g.w(S["btl_rngstate"], seed)
        fight(g, 0)
        if not attack(g, 1):
            return name, "no commands"
        g.hits()
        if what != "silenced":                     # (the party does nothing: all the damage is the monsters')
            for c in range(16):
                g.w(S["btl_charcmdbuf"] + c, 0)
        if last:                                   # (the next hit is the last one)
            g.w16(EN(there[0], "hp"), 1)
        done_, damage = g.trap("DoPhysicalAttack_Exit"), 0
        n, spells = dict.fromkeys((cast, hit, plan, turn), 0), []
        for i in range(12000):
            g.step()
            hs = g.hits()
            spells += [h[2] for h in hs if h[0] == cast and h[2] < 0x40]
            hs = [h[0] for h in hs]
            damage += g.r16(S["battle_totaldamage"]) if done_ in hs else 0
            for h in hs:
                if h in n:
                    n[h] += 1
            if g.menu in hs or g.r(S["btl_result"]):
                break
            if what == "silenced":
                for k in there:
                    if g.r(S["btl_enemyIDs"] + k) != 255 and g.r16(EN(k, "hp")) < 3000:
                        g.w16(EN(k, "hp"), 5000)
        else:
            return name, "the round does not end"
        alive = [k for k in there if g.r(S["btl_enemyIDs"] + k) != 255]
        well = [k for k in alive if not g.r(EN(k, "ailments")) & CONF]
        for c in range(4):
            if what != "silenced" and g.r16(CH(c) + 0xA) != 600:
                return name, "character %d was hurt by a confused monster" % c
        if n[turn] != len(there):
            return name, "%d turns of %d monsters" % (n[turn], len(there))
        if what == "silenced":
            return name, "" if n[plan] == len(there) and not spells else f"{n} {spells}"
        if n[cast] or n[plan]:
            return name, "a confused monster did something else"
        if n[hit] + len(well) != len(there):
            return name, "%d attacks, %d recovered, %d monsters" % (n[hit], len(well), len(there))
        if last and n[hit] and (alive or g.r(S["btl_result"]) != 2):
            return name, "it beat itself, the battle does not end (%s, result %d)" % (alive, g.r(S["btl_result"]))
        if what == "confused" and sum(5000 - g.r16(EN(k, "hp")) for k in there) != damage:
            return name, "damage %d, HP left %s of 5000" % (damage, [g.r16(EN(k, "hp")) for k in there])
        if g.badvram[0]:
            return name, f"vram {g.badvram}"
        return name + ": %d attacks, %d recovered" % (n[hit], len(well)), ""
    except RuntimeError as e:
        return name, str(e)[:200]


def run(fn, jobs):
    with Pool(int(os.environ.get("JOBS", min(8, os.cpu_count())))) as p:
        for name, why in p.imap(fn, jobs, chunksize=4):
            check(not why, name + (": " + why if why else ""))


if __name__ == "__main__":
    if "party" in PARTS:
        run(party, [(n, h) for n in range(64) for h in (1, 0)])
    if "monsters" in PARTS:                       # (264 cases, a minute or more)
        jobs, seen = places()
        check(seen >= {a for a in AIOF[:128] if a != 44}, "every list of the monsters is met in a formation (missing: %s)" % sorted({a for a in AIOF[:128] if a != 44} - seen))
        part = [a[1:].split("/") for a in ARGS if a[0] == "-" and "/" in a]       # (-1/3: the first third)
        run(monsters, jobs[int(part[0][0]) - 1::int(part[0][1])] if part else jobs)
    if "new" in PARTS:
        jobs, seen = new_places()
        check(seen >= {a for a in AIOF[128:] if a != 44}, "every list of the new monsters is met in a formation (missing: %s)" % sorted({a for a in AIOF[128:] if a != 44} - seen))
        used = {j[4] for j in jobs if j[2] == "special" and j[4] >= 92}
        check(used == set(range(92, 103)), "all new attacks are on them: %s" % sorted(used))
        run(monsters, jobs)
    if "confused" in PARTS:
        run(confused, [(w, 37 * k & 255) for w in ("confused", "confused, alone, 1 HP", "silenced") for k in range(8)])
    done()
