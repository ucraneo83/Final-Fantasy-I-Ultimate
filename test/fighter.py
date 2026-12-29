"""Battles fought like a player: everything through the menus of the battle and nothing else.  Nobody's numbers are touched.

The party: hitters attack; the white mage heals, raises and shields; the black mage makes the hitters faster and stronger, then
casts Flare.  In easy battles all attack.  Used by test/t_whole.py."""
import os
from common import *

CH, MPB, BAG = lambda c: 0x6100 + 64 * c, lambda c: 0x6320 + 64 * c, 0x6020
DEAD, STONE, POISON, DARK, STUN, SLEEP, MUTE, CONF = 1, 2, 4, 8, 16, 32, 64, 128
ATTACK, MAGIC, ITEMS = 0, 1, 2
S_ = {n: k for k, n in ((int(l[1:3], 16), l[4:].rstrip("\n")) for l in open(os.path.join(ROOT, "src/gba/names_plain.txt")) if l[0] == "S")}
I_ = {n: k for k, n in ((int(l[1:3], 16), l[4:].rstrip("\n")) for l in open(os.path.join(ROOT, "src/gba/names_plain.txt")) if l[0] == "I") if n}
COST = open(os.path.join(ROOT, "src/gba/mpcost.bin"), "rb").read()
ROM = open(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), "rb").read()[16:]


class Lost(Exception):
    pass


class Fighter:
    astray = []                                         # commands that did not go to the one who was meant
    blow = 0, None, 0                                   # the hardest blow against a boss: HP taken, from whom, of how many

    def __init__(s, g, log=None):
        s.attach(g)
        s.log = log or (lambda *a: None)
        s.fought, s.rounds, s.low, s.used = 0, 0, 1.0, {}       # battles, rounds, the lowest HP, spells and items used

    def attach(s, g):
        s.g, s.S = g, g.sym
        s.menu = g.trap("PrepAndGetBattleMainCommand")
        s.whom = g.trap("SelectPlayerTarget")
        a = s.S["lut_MagicData"] & 0x3FFF
        s.data = ROM[g.bk["lut_MagicData"] * 0x4000 + a:][:8 * 128]

    # ---- what is on the screen
    hp = lambda s, c: s.g.r16(CH(c) + 0xA)
    top = lambda s, c: s.g.r16(CH(c) + 0xC)
    mp = lambda s, c: s.g.r16(MPB(c))
    ail = lambda s, c: s.g.r(CH(c) + 1)
    cls = lambda s, c: s.g.r(CH(c)) % 6
    on = lambda s: s.g.bank in (0x0B, 0x0C)

    def spells(s, c):
        """{spell: its place}.  (In battle the list has the numbers; else, as in the original, 1-8 of the level of each four)"""
        l = [s.g.r(0x6300 + 64 * c + k) for k in range(32)]
        return {v - 1 + (0 if max(l) > 8 else k // 4 * 8): k for k, v in enumerate(l) if v}

    def can(s, c, name):
        n = S_[name]
        return n in s.spells(c) and s.mp(c) >= COST[n] and not s.ail(c) & MUTE

    def foes(s):
        return [k for k in range(9) if s.g.r(s.S["btl_enemyIDs"] + k) != 0xFF]

    # ---- the pad
    def key(s, k, n=8):
        s.g.hold(k), s.g.step(3), s.g.hold(""), s.g.step(n)

    def until(s, value, want, keys, limit=60):
        """press keys(now) until value() is want"""
        for _ in range(limit):
            v = value()
            if v == want:
                return True
            s.key(keys(v))
        return False

    def given(s, c):
        """has character c a command?"""
        return s.g.r(s.S["btl_charcmdbuf"] + 4 * c) != 0 or s.g.r(s.S["btlcmd_curchar"]) != c or not s.on()

    def choose(s, line):
        S = s.S
        return s.until(lambda: s.g.r(S["btlcurs_y"]) & 7, line, lambda v: "down" if v < line else "up")

    def pick(s, i):
        """entry i of a list"""
        S = s.S
        ok = s.until(lambda: s.g.r(S["u_cur"]), i, lambda v: "right" if v + 4 <= i else "down" if v < i else "left" if v - 4 >= i else "up")
        s.key("a", 14)
        return ok

    def one(s, c, target):
        """whom of the party"""
        for _ in range(8):                              # (the list may not have taken the A: until the party is asked for)
            if any(x[0] == s.whom for x in s.g.hits()):
                break
            s.key("a", 14)
        s.g.step(4)                                     # (the cursor begins at the top)
        s.until(lambda: s.g.r(s.S["btlcurs_y"]) & 3, target, lambda v: "down" if v < target else "up")
        s.key("a", 10)
        s.finish(c)
        got = s.g.r(s.S["btl_charcmdbuf"] + 4 * c + 2)
        if got != 0x80 | target:
            Fighter.astray.append((c, target, got))

    def finish(s, c):
        for _ in range(8):
            if s.given(c):
                return True
            s.key("a", 14)
        return s.given(c)

    def attack(s, c):
        s.choose(ATTACK)
        s.key("a", 14)
        return s.finish(c)

    def cast(s, c, name, target=None):
        n, g, S = S_[name], s.g, s.S
        where = s.spells(c)[n]
        s.choose(MAGIC)
        s.key("a", 40)
        l = [g.r(S["u_list"] + k) for k in range(g.r(S["u_count"]))]
        if where not in l:
            s.key("b", 30)
            return s.attack(c)
        s.pick(l.index(where))
        if s.data[8 * n + 3] == 16:
            s.one(c, c if target is None else target)
        s.used[name] = s.used.get(name, 0) + 1
        return s.finish(c)

    def use(s, c, name, target=None):
        i, g, S = I_[name], s.g, s.S
        s.choose(ITEMS)
        s.key("a", 40)
        l = [g.r(S["u_list"] + k) for k in range(g.r(S["u_count"]))]
        if i not in l:
            s.key("b", 30)
            return s.attack(c)
        s.pick(l.index(i))
        if target is not None and not s.given(c):
            s.one(c, target)
        s.used[name] = s.used.get(name, 0) + 1
        return s.finish(c)

    # ---- who does what
    def act(s, c):
        g = s.g
        have = lambda n: g.r(BAG + I_[n]) > 0
        ratio = [s.hp(k) / max(1, s.top(k)) if not s.ail(k) & (DEAD | STONE) else 2 for k in range(4)]
        dead = [k for k in range(4) if s.ail(k) & DEAD]
        live = [r for r in ratio if r < 2]
        s.low = min([s.low] + live)
        hurt = min(range(4), key=lambda k: ratio[k])
        many = sum(r < .55 for r in live)
        hitters = [k for k in range(4) if s.cls(k) in (0, 1, 2) and not s.ail(k) & (DEAD | STONE)]
        kind = s.cls(c)
        if kind in (4, 3):
            if dead:
                if s.can(c, "FullLife"):
                    return s.cast(c, "FullLife", dead[0])
                if have("Phoenix Down"):
                    return s.use(c, "Phoenix Down", dead[0])
            if many >= 2 and s.can(c, "Healaga"):
                return s.cast(c, "Healaga")
            if ratio[hurt] < .5 and s.can(c, "Curaja"):
                return s.cast(c, "Curaja", hurt)
            if (many or sum(live) < .7 * len(live)) and have("Megalixir") and s.boss:
                return s.use(c, "Megalixir")
            if s.boss and s.mp(c) < 60 and have("Dry Ether"):
                return s.use(c, "Dry Ether", c)
            if s.boss:
                for n, k in (("NulAll", 1), ("Invisira", 3), ("Protera", 2)):       # (blows that miss are the best help)
                    if s.can(c, n) and s.done.count(n) < k:
                        s.done.append(n)
                        return s.cast(c, n)
                if many and s.can(c, "Healaga"):
                    return s.cast(c, "Healaga")
                if s.can(c, "Holy") and s.mp(c) > 200:
                    return s.cast(c, "Holy")
        elif kind == 5 and s.boss:
            for n, k in (("Haste", 1), ("Temper", 3)):
                for t in hitters:
                    if s.done.count((n, t)) < k and s.can(c, n):
                        s.done.append((n, t))
                        return s.cast(c, n, t)
            if s.mp(c) < 40 and have("Dry Ether"):
                return s.use(c, "Dry Ether", c)
            if s.can(c, "Flare"):
                return s.cast(c, "Flare")
        elif dead and s.boss and have("Phoenix Down") and all(s.ail(k) & DEAD for k in range(4) if s.cls(k) == 4):
            return s.use(c, "Phoenix Down", next(k for k in dead if s.cls(k) == 4))
        elif s.boss and ratio[c] < .3 and have("Elixir"):
            return s.use(c, "Elixir", c)
        return s.attack(c)

    def fight(s, limit=400000):
        """from the first frame of a battle until it is over and the messages are read.  Returns who was fought"""
        g, S = s.g, s.S
        s.boss, s.done, ids, last, r0, quiet = False, [], [], None, s.rounds, 0
        begun, result, had = False, 0, 0
        for i in range(limit):
            g.step()
            if s.boss and s.on() and not result:        # (the first enemy's HP: what one blow took)
                now = g.r16(0x6BD5)
                if now < had and had - now > s.blow[0]:
                    Fighter.blow = had - now, ids[0], had
                had = now
            h = [x for x in g.hits() if x[0] == s.menu]
            if h and s.on():
                begun, quiet = True, 0
                g.step(12), g.hits()
                c = g.r(S["btlcmd_curchar"])
                ids += [m for m in (g.r(S["btl_enemyIDs"] + k) for k in range(9)) if m != 0xFF and m not in ids]
                s.boss = bool(g.r(S["btlform_norun"]) & 1)
                if last is None or c <= last:
                    s.rounds += 1
                last = c
                g.hits()
                if not s.act(c):
                    s.log("no command for %d" % c)
                continue
            if s.on():
                quiet = 0
            result = result or begun and g.r(S["btl_result"])       # (its first value: later it counts frames down)
            if result == 1:
                raise Lost("the party lost against %s after %d rounds" % (ids, s.rounds - r0))
            if not s.on():                              # the map comes back (or it was no battle at all: this bank has other things too)
                quiet += 1
                if quiet > (20 if begun else 90):
                    break
            if not s.on() or g.r(S["btl_result"]):      # (the messages after the battle)
                g.hold("a" if i % 12 < 3 else "")
            else:
                g.hold("")
        g.hold("")
        if not begun:
            return []
        s.fought += 1
        if s.boss:
            s.log("boss %s: %d rounds, HP at the lowest %d%%" % (ids, s.rounds - r0, 100 * s.low))
        return ids
