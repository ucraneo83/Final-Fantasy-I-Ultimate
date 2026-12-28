"""The items of Dawn of Souls: in the menu, in battle, what monsters drop, Equip in
battle, and saves of the builds before them.   python3 test/t_items.py [part ...] [-v]
"""
import random
import struct
from common import *

BAG = 0x6020
CH = lambda c: 0x6100 + 64 * c
MP = lambda c: 0x6320 + 64 * c
PARTS = [a for a in ARGS if a[0] != "-"]
load = lambda n: open(os.path.join(ROOT, "src/gba", n), "rb").read()
NAMES = {l[:3]: l[4:].rstrip("\n") for l in open(os.path.join(ROOT, "src/gba/names_plain.txt"))}
ID = {NAMES["I%02X" % i]: i for i in range(0x16, 0xC7)}
OLD = os.path.expanduser("~/ff1-work/old/b3.nes")


def tap(g, *keys):
    for k in keys:
        g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12))


def char(g, c):
    return dict(ail=g.r(CH(c) + 1), hp=g.r16(CH(c) + 0xA), mhp=g.r16(CH(c) + 0xC), mp=g.r16(MP(c)), mmp=g.r16(MP(c) + 2), st=[g.r(CH(c) + 0x10 + k) for k in range(5)])


def menu():
    """every item on characters in every state, against a model"""
    HEAL = {"Potion": (50, 0), "Hi-Potion": (150, 0), "X-Potion": (999, 0), "Ether": (0, 50), "Turbo Ether": (0, 150), "Dry Ether": (0, 999), "Elixir": (999, 999), "Megalixir": (999, 999)}
    STAT = {"Power Plus": 0, "Speed Plus": 1, "Mind Plus": 2, "Stamina Plus": 3, "Luck Plus": 4}
    g = Game(level=20, classes="0,3,4,5")
    random.seed(1)
    steps = set()
    for name, i in ID.items():
        if i >= 0x41 or name in ("Sleeping Bag", "Tent", "Cottage", "Emergency Exit"):
            continue
        ok = True
        for ail in (0, 0, 0, 1, 2, 3):
            for _ in range(6):
                mhp, mmp = random.choice((300, 995, 999)), random.choice((0, 100, 997, 999))
                a = dict(ail=ail, hp=0 if ail == 1 else random.choice((1, mhp - 20, mhp, mhp // 2)), mhp=mhp, mp=random.choice((0, mmp, mmp // 2)), mmp=mmp, st=[random.choice((5, 50, 97, 99)) for _ in range(5)])
                g.w(CH(1) + 1, ail), g.w16(CH(1) + 0xA, a["hp"]), g.w16(CH(1) + 0xC, mhp), g.w16(MP(1), a["mp"]), g.w16(MP(1) + 2, mmp)
                for k in range(5):
                    g.w(CH(1) + 0x10 + k, a["st"][k])
                *_, p = g.sub("U_UseItem", a=i, x=0x40)
                b, w, use = char(g, 1), dict(a, st=list(a["st"])), False
                if ail in (0, 3) and name in HEAL:
                    h, m = HEAL[name]
                    use = bool(h and a["hp"] < mhp or m and a["mp"] < mmp)
                    w["hp"], w["mp"] = min(mhp, a["hp"] + h), min(mmp, a["mp"] + m)
                elif name == "Phoenix Down" and ail == 1:
                    use, w["ail"], w["hp"] = True, 0, 1
                elif name == "Gold Needle" and ail == 2 or name in ("Antidote", "Remedy") and ail == 3:
                    use, w["ail"] = True, 0
                elif ail in (0, 3) and name in ("Golden Apple", "Silver Apple"):
                    use, w["mhp"] = mhp < 999, min(999, mhp + (10 if name[0] == "G" else 5))     # (not used up at 999)
                elif ail in (0, 3) and name == "Soma Drop":
                    use, w["mmp"] = mmp < 999, min(999, mmp + 5)
                elif ail in (0, 3) and name in STAT and a["st"][STAT[name]] < 99:
                    use, k = True, STAT[name]
                    d = b["st"][k] - a["st"][k]
                    if a["st"][k] < 97:
                        steps.add(d)
                    if 1 <= d <= 3:
                        w["st"][k] = b["st"][k]
                ok &= b == w and (not p & 1) == use
                if b != w or (not p & 1) != use:
                    check(False, "%s: %s -> %s, not %s (%s)" % (name, a, b, w, use))
        check(ok, "menu: " + name)
    check(steps == {1, 2, 3}, "a Plus adds 1, 2 or 3: %s" % steps)


def ui():
    """through the screens: use one, the bag, the tents, the exit"""
    g = Game(level=30, classes="0,3,4,5")
    S = g.sym
    order = []
    def start(name, n=2, town=False):
        h = Game(level=30, classes="0,3,4,5", spells="all")
        h.w(BAG + ID[name], n)
        for c in range(4):
            h.w16(CH(c) + 0xA, 10), h.w16(MP(c), min(10, h.r16(MP(c) + 2)))
        if town:
            h.warp(13), h.wait(200)
        tap(h, "start", 60, "a", 80)
        return h
    h = start("Hi-Potion")
    tap(h, "a", 60, "right", "a", 60)
    check(h.r16(CH(1) + 0xA) == 160 and h.r(BAG + ID["Hi-Potion"]) == 1, "Hi-Potion on the second character")
    tap(h, "a", 90, "a", 60)
    check(h.r16(CH(1) + 0xA) == 310 or h.r16(CH(0) + 0xA) == 160, "and the next one without going back")
    check(h.r(BAG + ID["Hi-Potion"]) == 0 and h.badvram[0] == 0, "none left")
    for name, hp, mp in (("Sleeping Bag", 110, 10), ("Tent", 210, 110), ("Cottage", 999, 999)):
        h = start(name)
        tap(h, "a", 120)
        ok = all(h.r16(CH(c) + 0xA) == min(hp, h.r16(CH(c) + 0xC)) and h.r16(MP(c)) == min(mp, h.r16(MP(c) + 2)) for c in range(4))
        check(ok and h.r(BAG + ID[name]) == 1, "%s: %s" % (name, [(h.r16(CH(c) + 0xA), h.r16(MP(c))) for c in range(4)]))
        tap(h, "a", 200)
        s = Game(sav=battery(h))
        check(s.r(BAG + ID[name]) == 1 and s.r(S["cur_file"]) == 1, name + ": saved after it")
        h = start(name, town=True)
        tap(h, "a", 100)
        check(h.r(BAG + ID[name]) == 2 and h.r16(CH(0) + 0xA) == 10, name + ": not inside")
    h = start("Megalixir")
    tap(h, "a", 60, "a", 100)
    check(all(h.r16(CH(c) + 0xA) == h.r16(CH(c) + 0xC) and h.r16(MP(c)) == h.r16(MP(c) + 2) for c in range(4)) and h.r(BAG + ID["Megalixir"]) == 1, "Megalixir for everybody")
    h = start("Emergency Exit", town=True)
    tap(h, "a", 60, "a", 260)
    check(h.r(S["mapflags"]) & 1 == 0 and h.r(BAG + ID["Emergency Exit"]) == 1, "Emergency Exit leads out")
    h = start("Emergency Exit")
    tap(h, "a", 80)
    check(h.r(BAG + ID["Emergency Exit"]) == 2, "Emergency Exit: not outside")
    h = start("Red Fang")
    tap(h, "a", 80)
    check(h.r(BAG + ID["Red Fang"]) == 2 and h.badvram[0] == 0, "Red Fang: only in battle")


def fight(formation=0x0A, **k):
    """a battle, at the first command of the first character"""
    g = Game(level=40, classes="0,3,4,5", spells="all", **k)
    S = g.sym
    for c in range(4):
        g.w16(CH(c) + 0xA, 500), g.w16(CH(c) + 0xC, 600), g.w16(MP(c), 100), g.w16(MP(c) + 2, 400)
    return g


def command(g, formation=0x0A):
    S = g.sym
    g.battle(formation)
    g.trap("PrepAndGetBattleMainCommand")
    for _ in range(400):
        g.step(20)
        if g.hits():
            break
        for c in range(4):
            g.w(CH(c) + 1, 0), g.w16(CH(c) + 0xA, 500)
    g.step(60)


def battle():
    """every item that works in battle, through the menu: used up, and it does something"""
    I = load("items.bin")
    for i in range(0x16, 0x41):
        kind, where = I[4 * (i - 0x16)], I[4 * (i - 0x16) + 1]
        name = NAMES["I%02X" % i]
        g = fight()
        S = g.sym
        g.w(BAG + i, 2)
        command(g)
        for c in range(4):
            g.w16(CH(c) + 0xA, 100)
        ail = {"Phoenix Down": 1, "Gold Needle": 2, "Remedy": 4 | 8, "Antidote": 4, "Eye Drops": 8, "Echo Grass": 64}.get(name, 0)
        tap(g, "down", "down", "a", 60)
        if where == 1:
            check(g.r(S["u_count"]) == 0, "battle: %s is not in the list" % name)
            continue
        if ail:
            g.w(CH(1) + 1, ail)
        used = g.trap("Player_DoDrink")
        before = [char(g, c) for c in range(4)]
        tap(g, "a", 40)
        tap(g, "down", 20) if ail else None             # (the second one)
        if g.r(S["btlcmd_curchar"]) == 0:
            tap(g, "a", 60)
        for _ in range(3):
            tap(g, "a", 30, "a", 50)
        for k in range(9):                              # (nobody dies before the item is used)
            g.w16(S["btl_enemystats"] + 20 * k + S["en_hp"], 9000)
        hit = None
        for _ in range(200):
            g.step(10)
            h = [x for x in g.hits() if x[0] == used]
            if h:
                hit = h[0]
                break
        if not check(hit is not None and g.r(BAG + i) == 1, "battle: %s is used, %d left" % (name, g.r(BAG + i))):
            continue
        hp1 = [char(g, c) for c in range(4)]
        en = bytes(g.r(S["btl_enemystats"] + k) for k in range(180))
        end = g.trap("Battle_EndMagicTurn")
        for _ in range(400):
            g.step(5)
            if any(x[0] == end for x in g.hits()):
                break
        a, after = hp1, [char(g, c) for c in range(4)]
        en2 = bytes(g.r(S["btl_enemystats"] + k) for k in range(180))
        t = 1 if ail else 0
        if name in ("Potion", "Hi-Potion", "X-Potion", "Elixir"):
            w = min(600, a[t]["hp"] + {"Potion": 50, "Hi-Potion": 150}.get(name, 999))
            check(after[t]["hp"] == w, "battle: %s: %d -> %d HP (%d)" % (name, a[t]["hp"], after[t]["hp"], w))
        if name in ("Ether", "Turbo Ether", "Dry Ether", "Elixir"):
            w = min(400, a[t]["mp"] + {"Ether": 50, "Turbo Ether": 150}.get(name, 999))
            check(after[t]["mp"] == w, "battle: %s: %d -> %d MP (%d)" % (name, a[t]["mp"], after[t]["mp"], w))
        if name == "Megalixir":
            check(all(x["hp"] == 600 and x["mp"] == 400 for x in after), "battle: Megalixir: everybody is full %s" % [(x["hp"], x["mp"]) for x in after])
        if ail:
            check(after[1]["ail"] == 0, "battle: %s: ailment %02X -> %02X" % (name, a[1]["ail"], after[1]["ail"]))
        if name == "Phoenix Down":
            check(after[1]["hp"] > 0, "battle: Phoenix Down: %d HP" % after[1]["hp"])
        if name == "Giant's Tonic":
            check(after[0]["mhp"] == 800, "battle: Giant's Tonic: %d HP at most" % after[0]["mhp"])
            g.call("U_BattleEnd")
            check(g.r16(CH(0) + 0xC) == 600, "and 600 again after the battle")
        if name == "Faerie Tonic":
            check(after[0]["mmp"] == 600, "battle: Faerie Tonic: %d MP at most" % after[0]["mmp"])
            g.call("U_BattleEnd")
            check(g.r16(MP(0) + 2) == 400, "and 400 again after the battle")
        if name.endswith("Fang") and name != "Vampire Fang":
            check(en != en2, "battle: %s hurts" % name)
        check(g.badvram[0] == 0, "battle: %s: screen" % name)


def reserve():
    """two characters can't use the same last item"""
    g = fight()
    S = g.sym
    g.w(BAG + ID["Potion"], 1), g.w(BAG + ID["Ether"], 1)
    command(g)
    tap(g, "down", "down", "a", 60)
    check(g.r(S["u_count"]) == 2, "first character: 2 items to choose from")
    tap(g, "a", 40, "a", 80, "down", "down", "a", 60)
    check(g.r(S["u_count"]) == 1 and g.r(S["u_list"]) == ID["Ether"], "second character: the Potion is taken")
    tap(g, "b", 60, "b", 100, "down", "down", "a", 60)
    check(g.r(S["u_count"]) == 2, "back at the first: it is there again")


def casts():
    """what an item or a piece of gear casts is what its description on the GBA says ("casts Fira")"""
    import re
    gba = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
    ptr = lambda o: struct.unpack_from("<I", gba, o)[0] & 0x1FFFFFF
    text = lambda o: gba[o:gba.index(b"\0", o)].decode("shift_jis", "replace").translate({**{0xFF01 + k: 0x21 + k for k in range(94)}, 0x3000: 32})
    src = open(os.path.join(ROOT, "tools/dos_text.py")).read()
    tab = {n: int(re.search(r"^%s = (0x\w+)" % n, src, re.M).group(1), 16) for n in ("G_ITEM", "G_WEAPON", "G_ARMOR")}
    wep, arm, items = load("weapons.bin"), load("armor.bin"), load("items.bin")
    n = 0
    g = Game(level=5)
    for first, count, t in ((0x16, 43, "G_ITEM"), (0x41, 64, "G_WEAPON"), (0x81, 70, "G_ARMOR")):
        for k in range(count):
            i = first + k
            m = re.search(r"[Cc]asts (.+?)( when used)?\.", text(ptr(tab[t] + 12 * k + 8)))
            if i < 0x41:
                if items[4 * k] != 0x12:
                    continue
                _, _, _, _ = r = g.sub("U_ItemAttack", a=i)
                s = r[0]
            else:
                s = (wep[8 * k + 3] if i < 0x81 else arm[210 + k]) - 1
            if m:
                n += 1
                check(s >= 0 and NAMES["S%02X" % s] == m[1], "%s casts %s (its description: %s)" % (NAMES["I%02X" % i], NAMES.get("S%02X" % s), m[1]))
    check(n > 20, "%d descriptions name a spell" % n)


def gear():
    """every weapon and armor that casts a spell, chosen in the battle menu: whose turn it is picks a target if the spell needs one, the
    right spell is cast without MP, and the piece stays"""
    wep, arm = load("weapons.bin"), load("armor.bin")
    spell = {i: wep[8 * (i - 0x41) + 3] if i < 0x81 else arm[3 * 70 + i - 0x81] for i in range(0x41, 0xC7)}
    spell = {i: n for i, n in spell.items() if n}
    check(len(spell) > 15, "%d pieces of gear cast a spell" % len(spell))
    g = fight()
    S = g.sym
    for i in range(0x16, 0xC7):
        g.w(BAG + i, i in spell)
    command(g)
    tap(g, "down", "down", "a", 60)
    have = [g.r(S["u_list"] + k) for k in range(g.r(S["u_count"]))]
    check(sorted(have) == sorted(spell), "all of them are in the list: %d" % len(have))
    todo = g.trap("Player_DoItem")
    for i in have:
        name, n = NAMES["I%02X" % i], spell[i] - 1
        kind = g.rom(0x0C, S["lut_MagicData"] + 8 * n + 3)
        h = g.clone()
        for _ in range(60):
            v = h.r(S["u_cur"])
            if v == have.index(i):
                break
            d = have.index(i) - v
            tap(h, "right" if d >= 4 else "down" if d > 0 else "left" if d <= -4 else "up")
        h.wait(40)                                      # (a new page is drawn)
        tap(h, "a", 60)
        asks = h.r(S["btlcmd_curchar"]) == 0
        check(asks == (kind in (2, 16)), "%s: %s" % (name, "asks for the target" if asks else "no question"))
        if kind == 16:
            tap(h, "down", 10)                          # the second one
        if asks:
            tap(h, "a", 60)
        cmd = [h.r(S["btl_charcmdbuf"] + k) for k in range(3)]
        want = {1: 0xFF, 4: 0x80, 8: 0xFE, 16: 0x81}.get(kind)
        check(cmd[:2] == [0x10, n] and (cmd[2] == want or kind == 2 and h.r(S["btl_enemyIDs"] + cmd[2]) != 0xFF), "%s: spell %d on %02X" % (name, n, cmd[2]))
        mp = [h.r16(MP(c)) for c in range(4)]
        h.hits()
        for _ in range(3):
            tap(h, "a", 30, "a", 50)
        hit = None
        for _ in range(300):
            for c in range(4):                          # (nobody dies or sleeps before it is used)
                h.w(CH(c) + 1, 0), h.w16(CH(c) + 0xA, 500)
            for k in range(9):
                h.w16(S["btl_enemystats"] + 20 * k + S["en_hp"], 9000)
            h.step(10)
            hit = next((x for x in h.hits() if x[0] == todo), None)
            if hit:
                break
        check(hit and hit[2] == n, "%s casts spell %s" % (name, hit and hit[2]))
        h.step(300)
        check([h.r16(MP(c)) for c in range(4)] == mp and h.r(BAG + i) == 1 and h.badvram[0] == 0, "%s: no MP, still there" % name)


def drops():
    D, want = load("drops.bin"), {}
    gba = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
    base = {1: 0x16, 2: 0x41, 3: 0x81}
    ok = True
    for m in range(128):
        r = gba[0x223F4C + 32 * m:0x223F4C + 32 * m + 32]
        ok &= (D[2 * m], D[2 * m + 1]) == ((base[r[26]] + r[27] - 1, r[28]) if r[28] else (0, 0))
    check(ok and sum(1 for m in range(128) if D[2 * m + 1]) == 49, "49 monsters drop what they drop on the GBA")
    g = Game(level=20)
    g.battle(1), g.step(300)
    S = g.sym
    for m in range(128):
        it, pct = D[2 * m], D[2 * m + 1]
        if not pct:
            continue
        for die in (0, pct, pct + 1, 99):
            for k in range(9):
                g.w(S["bt_ids"] + k, 0xFF)
            g.w(S["bt_ids"] + 4, m)
            g.w16(S["btl_enemystats"] + 80 + 13, 10), g.w16(S["btl_enemystats"] + 80 + 15, 10)
            g.w(BAG + it, 5)
            g.dice([die])
            g.sub("U_Drops")
            g.dice(None)
            n = g.r(S["u_count"])
            check((n, g.r(BAG + it)) == ((1, 6) if die <= pct else (0, 5)), "drop of monster %d (%d%%), roll %d: %d" % (m, pct, die, n))
        g.w(S["bt_ids"] + 4, m), g.w16(S["btl_enemystats"] + 80 + 13, 0), g.w16(S["btl_enemystats"] + 80 + 15, 0)
        g.dice([0]), g.sub("U_Drops"), g.dice(None)
        check(g.r(S["u_count"]) == 0, "nothing from monster %d that ran away" % m)
    # through a real battle: the text and the bag
    g = Game(level=50, classes="0,0,0,0", weapons="0:39*,1:39*,2:39*,3:39*")
    S = g.sym
    b = S["u_drops"] & 0x3FFF
    for m in range(128):
        g.prg[0x10 * 0x4000 + b + 2 * m], g.prg[0x10 * 0x4000 + b + 2 * m + 1] = ID["Cockatrice Claw"], 100
    command(g, 0)
    enemies = 0
    seen = False
    g.trap("U_Drops")
    n = 0
    text = bytes([0x8F, 0xB2, 0xB8, 0xB1, 0xA7, 0xFF, 0x8C])
    for i in range(12000):
        g.hold("a" if i % 12 < 4 else ""), g.step()
        if g.hits():                                    # (the ones that ran away leave nothing)
            enemies = sum(g.r(S["bt_ids"] + k) != 0xFF and any(g.r(S["btl_enemystats"] + 20 * k + 13 + j) for j in range(4)) for k in range(9))
        if i % 6 == 0 and text in bytes(g.nt[:0x3C0]):
            if not seen:
                g.hold(""), g.step(20)
                k = bytes(g.nt[:0x3C0]).find(text)
                line = bytes(g.nt[k:k + 23]).hex(" ")
                g.shot(OUT + "/found.png")
            seen = True
        if g.r(BAG + ID["Cockatrice Claw"]) and seen and g.bank not in (0x0B, 0x0C, 0x10):
            break
    check(line == '8f b2 b8 b1 a7 ff 8c b2 a6 ae a4 b7 b5 ac a6 a8 ff 8c af a4 ba c4 fb', "the text and the edge of its box: " + line)
    check(seen and g.r(BAG + ID["Cockatrice Claw"]) == enemies and g.badvram[0] == 0, "a whole battle: %d monsters, %d things found, shown" % (enemies, g.r(BAG + ID["Cockatrice Claw"])))


def equip():
    """gear changes in battle: the numbers, what spells did to them, the bag, the turn"""
    random.seed(3)
    for turn in range(10):
        g = fight(weapons="0:3*,1:2*", armor="0:1*,1:1*")
        S = g.sym
        for i in range(0x41, 0xC7):
            g.w(BAG + i, random.randrange(2))
        command(g)
        keys = ("btlch_dmg", "btlch_hitrate", "btlch_absorb", "btlch_evade")
        ob = lambda: [g.r(CH(0) + 0x20), g.r(CH(0) + 0x21), g.r(CH(0) + 0x22), g.r(CH(0) + 0x23)]
        own = lambda: sorted([i for i in range(0x41, 0xC7) for _ in range(g.r(BAG + i))] + [(g.r(CH(c) + o) & 0x7F) + (0x40 if o == 0x18 else 0x80) for c in range(4) for o in (0x18, 0x1C, 0x1D, 0x1E, 0x1F) if g.r(CH(c) + o) & 0x7F])
        n0 = own()
        put = g.trap("U_EqPut")
        buff = 0
        for step in range(4):
            slot = random.randrange(5)
            tap(g, "down", "down", "down", "a", 60)
            if step == 1:                               # as if TMPR had worked
                q = g.r16(S["btl_ib_charstat_ptr"]) + S["btlch_dmg"]
                g.w(q, min(255, g.r(q) + 14)); buff = 14
            for _ in range(slot):
                tap(g, "down")
            tap(g, "a", 60)
            for _ in range(random.randrange(6)):
                tap(g, "down")
            old = ob()
            tap(g, "a", 60)
            if any(x[0] == put for x in g.hits()):
                q = g.r16(S["btl_ib_charstat_ptr"])
                now = [g.r(q + S[k]) for k in keys]
                want = ob()
                want[0] = min(255, want[0] + buff)
                check(now == want, "equip in battle: attack, accuracy, defense, evade %s, not %s (%s before)" % (now, want, old))
                w = g.r(CH(0) + 0x18) & 0x7F
                gfx = load("weapons.bin")[8 * w - 2] if w else 0
                check(g.r(q + S["btlch_wepgfx"]) == gfx and g.r(q + S["btlch_critrate"]) == w, "the new weapon is in the hand")
            tap(g, "b", 60, "b", 60, "b", 60)
            check(g.r(S["btlcmd_curchar"]) == 0, "the turn is still there")
        check(own() == n0 and g.badvram[0] == 0, "nothing lost, screen fine")
        for _ in range(4):
            tap(g, "a", 30, "a", 60)
        g.step(600)
        check(g.badvram[0] == 0, "and the battle goes on")


def shops():
    """the bottle of the caravan, and all items can be sold in an item shop"""
    g = Game(level=20, gold=60000)
    S = g.sym
    g.shop(70), g.wait(150), tap(g, "a", 90, "a", 90, "up", "a", 90)
    check(g.r(BAG + 0x0F) == 1 and g.r24(0x601C) == 10000, "caravan: one bottle for 50,000 gil")
    g = Game(level=20)
    for i in range(0x16, 0x41):
        g.w(BAG + i, 1)
    g.shop(61), g.wait(150), tap(g, "down", "a", 90)
    seen = set()
    for _ in range(9):
        seen |= {g.r(S["item_box"] + k) for k in range(5)} - {0}
        tap(g, "up", 70)
    check(seen == set(range(0x16, 0x41)), "item shop: everything is in the list to sell (%d)" % len(seen))


def save3():
    """a save of build 3: the same things with the new numbers"""
    if not os.path.exists(OLD):
        print("(no build 3 to test old saves with)")
        return
    M = load("idmap.bin")
    for seed in range(4):
        r = random.Random(seed)
        import mksave
        o = Nes(OLD, mksave.make(classes="0,3,4,5", level="30", spells="all", gold="777"))
        o.step(120), o.press("start"), o.step(60), o.press("start"), o.step(200)
        bag = {i: r.choice((0, 1, 5, 99)) for i in range(1, 0x6C) if i < 0x12 or i >= 0x16}
        for i, n in bag.items():
            o.w(0x6020 + i, n)
        worn = []
        for c in range(4):
            w = [r.randrange(41), r.randrange(17), r.choice((0,) + tuple(range(17, 26))), r.choice((0,) + tuple(range(26, 33))), r.choice((0,) + tuple(range(33, 41)))]
            worn.append(w)
            for k, v in zip((0x18, 0x1C, 0x1D, 0x1E, 0x1F), w):
                o.w(CH(c) + k, v and v | 0x80)
        o.press("start"), o.wait(70), o.press("up"), o.wait(12), o.press("a"), o.wait(50), o.press("a"), o.wait(300), o.press("a"), o.wait(60)
        sav = bytearray(0x2000)
        sav[0x400:0x800] = o.wram[0x400:0x800]
        g = Game(sav=bytes(sav))
        ok = all(g.r(BAG + M[i]) == n for i, n in bag.items()) and sum(g.r(BAG + i) for i in range(1, 0xC7)) == sum(bag.values())
        check(ok, "build 3 save: the bag")
        for c in range(4):
            w = [g.r(CH(c) + k) & 0x7F for k in (0x18, 0x1C, 0x1D, 0x1E, 0x1F)]
            want = [worn[c][0]] + [M[0x43 + v] - 0x80 if v else 0 for v in worn[c][1:]]
            check(w == want and g.r24(0x601C) == 777 and bytes(g.r(0x60F0 + k) for k in range(4)) == b"FF1\4", "build 3 save: worn %s, not %s" % (w, want))


for f in (menu, ui, battle, reserve, casts, gear, drops, equip, shops, save3):
    if not PARTS or f.__name__ in PARTS:
        f()
done()
