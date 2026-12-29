"""Seven pieces of gear with a rule of their own, as in Dawn of Souls, in real battles: Ultima Weapon, Rune Axe, Orichalcum, Sage's Staff,
Red Jacket, Elven Cloak, Angel's Ring; and Blink three times.  (The same against the GBA's own code: gba_compare.py rest)
python3 test/t_gear.py [-v]"""
from common import *

CH, MP = lambda c: 0x6100 + 64 * c, lambda c: 0x6320 + 64 * c
WEAPON, BODY, SHIELD, GLOVES = 0x18, 0x1C, 0x1D, 0x1F
GOBLIN, SKELETON = 0x00, 0x01                      # (groups of one kind that cast nothing; skeletons are undead)


def battle(formation, on, hp=(900, 999), mp=(200, 999), level=60, classes="0,3,4,5"):
    """the first character, who wears `on`, against the group; the others are dead.  At the commands of the first round"""
    g = Game(level=level, classes=classes, spells="all")
    S = g.sym
    g.w(S["respondrate"], 7)
    for o in range(0x18, 0x20):
        g.w(CH(0) + o, 0)
    for o, n in on.items():
        g.w(CH(0) + o, n | 0x80)
    g.sub("U_Recalc", x=0)
    for c in range(1, 4):
        g.w(CH(c) + 1, 1), g.w16(CH(c) + 0xA, 0)
    g.w(S["ch_agil"], 1), g.w(S["ch_luck"], 1)     # (no first strike, and with these dice no surprise)
    g.t_menu = g.trap("PrepAndGetBattleMainCommand")
    g.dice([50] * 60)
    g.battle(formation)
    menu(g)
    g.dice(None)
    g.w16(CH(0) + 0xA, hp[0]), g.w16(CH(0) + 0xC, hp[1]), g.w16(MP(0), mp[0]), g.w16(MP(0) + 2, mp[1])
    for k in range(9):                             # monsters that last
        if g.r(S["btl_enemyIDs"] + k) != 255:
            g.w16(EN(g, k, "hp"), 5000), g.w16(EN(g, k, "unknown12"), 5100)
    return g


def menu(g, n=6000):
    for _ in range(n):
        g.step()
        if any(h[0] == g.t_menu for h in g.hits()):
            g.step(25)
            return True
    return check(False, "the commands come")


EN = lambda g, k, f: g.sym["btl_enemystats"] + 20 * k + g.sym["en_" + f]
hp = lambda g: g.r16(CH(0) + 0xA)
foes = lambda g: [g.r16(EN(g, k, "hp")) for k in range(9) if g.r(g.sym["btl_enemyIDs"] + k) != 255]


def attack(g, sleep=True):
    """Attack, the first target; the monsters sleep.  To the next commands; the damage that was done"""
    if sleep:
        for k in range(9):
            g.w(EN(g, k, "ailments"), 0x20)
    a = foes(g)
    for _ in range(2):
        g.press("a"), g.wait(22)
    menu(g)
    return sum(a) - sum(foes(g))


# ---- Ultima Weapon: the fewer HP, the weaker
S = labels()[0]
for h in (999, 500, 9):
    g = battle(GOBLIN, {WEAPON: 41}, hp=(h, 999))
    d = attack(g)
    want = min(99, g.r(CH(0) + 0x10) + g.r(S["ch_bonus"])) // 2 + 99 * h // 999
    check(g.r(S["btl_attacker_strength"]) == want and d > 0, "Ultima Weapon with %d of 999 HP: attack %d (damage %d)" % (h, want, d))

# ---- Rune Axe: 25 MP, and all hits are critical
for mp in (100, 25, 24):
    g = battle(GOBLIN, {WEAPON: 54}, mp=(mp, 999))
    hits = g.trap("G_Hits")
    attack(g)
    n, k = g.r(S["battle_hitsconnected"]), g.r(S["battle_critsconnected"])
    check((g.r16(MP(0)), k) == ((mp - 25, n) if mp > 24 else (mp, 0)) and n, "Rune Axe with %d MP: %d hits, %d critical, %d MP left" % (mp, n, k, g.r16(MP(0))))

# ---- Orichalcum: a quarter of the damage comes back
g = battle(GOBLIN, {WEAPON: 61}, hp=(300, 999))
seen, t = False, g.trap("DrawBattleMessageCombatBox")
g.hits()
for k in range(9):
    g.w(EN(g, k, "ailments"), 0x20)
a = foes(g)
for _ in range(2):
    g.press("a"), g.wait(22)
for _ in range(3000):
    g.step()
    q = g.hits()
    if any(h[0] == t and h[2] == 1 for h in q):    # (message 1: "HP up!")
        g.step(12), g.shot(OUT + "/orichalcum.png")
        seen = True
    if any(h[0] == g.t_menu for h in q):
        break
d = sum(a) - sum(foes(g))
check(d > 0 and hp(g) == 300 + d // 4 and seen, "Orichalcum: %d damage, HP 300 -> %d, and it says so" % (d, hp(g)))
g = battle(GOBLIN, {WEAPON: 61}, hp=(995, 999))
attack(g)
check(hp(g) == 999, "not above the maximum")
g = battle(SKELETON, {WEAPON: 61}, hp=(900, 999))
d = attack(g)
check(d == -100 and hp(g) < 900 and g.r(CH(0) + 1) == 0, "the undead: they get the HP (%d, not above their maximum), and the one who attacks loses some: %d" % (-d, hp(g)))
g = battle(SKELETON, {WEAPON: 61}, hp=(1, 999))
g.w(CH(1) + 1, 0), g.w16(CH(1) + 0xA, 900), g.w16(CH(1) + 0xC, 999)              # (somebody else lives)
for who in range(2):
    for k in range(9):
        g.w(EN(g, k, "ailments"), 0x20)
    for _ in range(2):
        g.press("a"), g.wait(22)
    menu(g)
check(hp(g) == 0 and g.r(CH(0) + 1) == 1 and g.r(S["btlcmd_curchar"]) == 1, "and may die of it: HP %d, dead %d; the battle goes on with the next one" % (hp(g), g.r(CH(0) + 1)))

# ---- Angel's Ring: a tenth of the maximum after each round, before the poison
g = battle(GOBLIN, {GLOVES: 69}, hp=(300, 999))
attack(g)
check(hp(g) == 399, "Angel's Ring: HP 300 -> %d" % hp(g))
g.w(CH(0) + 1, 4)
attack(g)
check(hp(g) == 399 + 99 - 49, "with poison: %d" % hp(g))

# ---- Elven Cloak: one attack in three goes past
for r, miss in ((0, True), (1, False)):
    g = battle(GOBLIN, {SHIELD: 41}, hp=(900, 999))
    t = g.trap("G_Setup"), g.trap("DrawCharacterStatus")
    for _ in range(2):
        g.press("a"), g.wait(22)
    g.hits()
    on = False
    for _ in range(6000):
        g.step()
        q = [h[0] for h in g.hits()]
        if t[0] in q and g.r(S["btl_attacker"]) < 9 and not on:
            on, before = True, hp(g)
            g.dice([r] * 300)                      # (all rolls of this one attack)
        elif on and t[1] in q:
            break
    g.dice(None)
    check(on and (hp(g) == before) == miss, "Elven Cloak, roll %d: HP %d -> %d" % (r, before, hp(g)))

# ---- Holy with the Sage's Staff
dmg = []
for staff in (64, 45):
    g = battle(GOBLIN, {WEAPON: staff}, classes="4,3,0,5")
    g.w(CH(0) + 0x12, 99)                          # (the staffs add intelligence too: 99 is the most)
    q, b = S["btl_charcmdbuf"], g.r16(EN(g, 0, "hp"))
    g.w(q, 0x40), g.w(q + 1, 57), g.w(q + 2, 0xFF), g.w(S["btl_charcmdconsumetype"], 1), g.w(S["btl_charcmdconsumeid"], 57)
    g.dice([100] * 100)
    g.call("Battle_DoPlayerTurn", a=0x80, cycles=60000000)
    dmg.append(b - g.r16(EN(g, 0, "hp")))
check(dmg[0] == dmg[1] * 3 // 2 and dmg[1] > 0, "Holy with the Sage's Staff %d, with another staff %d" % tuple(dmg))

# ---- fire against the Red Jacket: a monster casts it
PRG = open(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), "rb").read()[16:]
AI, AIOF = (open(os.path.join(ROOT, "src/gba", n), "rb").read() for n in ("ai.bin", "aiof.bin"))
FORM = open(VANILLA, "rb").read()[16 + 0x2C400:]
SP = lambda n: PRG[0x0C * 0x4000 + (S["lut_MagicData"] & 0x3FFF) + 8 * n:][:5]
f, e, pos, n = next((f, e, k, n) for f in range(0x73) for e in FORM[16 * f + 2:16 * f + 3] if FORM[16 * f + 6] for k, n in enumerate(AI[16 * AIOF[e] + 2:][:8])
                    if AI[16 * AIOF[e]] and n < 64 and SP(n)[2] == 0x10 and SP(n)[4] == 1)
for body in (22, 0):
    g = battle(f, {BODY: body} if body else {}, hp=(900, 999))
    t = [g.trap(x) for x in ("Enemy_DoMagicEffect", "Battle_EndMagicTurn")]
    first = True
    for k in range(9):
        if g.r(S["btl_enemyIDs"] + k) == e and first:
            g.w(EN(g, k, "aimagpos"), pos), g.w(EN(g, k, "ailments"), 0)
            first = False
        else:
            g.w(EN(g, k, "ailments"), 0x20), g.w(S["u_newail"] + 4 + k, 1)
    for _ in range(2):
        g.press("a"), g.wait(22)
    g.hits()
    g.dice([0] * 400)
    used = None
    for i in range(9000):
        g.step()
        q = [h[0] for h in g.hits()]
        if t[0] in q and used is None:
            used, before = g.r(S["btl_attackid"]), hp(g)
        if used is not None and i % 4 == 0 and body and g.r(S["math_basedamage"]) == 0:
            g.shot(OUT + "/jacket.png")
        if t[1] in q and used is not None:
            break
    check(used == n and (hp(g) == before) == (body == 22), "spell %02X of monster %02X %s: HP %d -> %d" % (n, e, "against the Red Jacket" if body else "without it", before, hp(g)))
    check(g.badvram[0] == 0, "no writes to the screen at a wrong time")
done()
