"""The player of test/t_whole.py: story.Player, who fights with fighter.py, heals and equips in the menus, and notes what was seen."""
import os
from common import *
import story
import walk
from story import *
from fighter import *

WHITE = ["Cure", "Protect", "Blink", "Silence", "NulShock", "Invis", "Cura", "Diara", "NulBlaze", "Poisona", "Fear", "NulFrost",
         "Curaga", "Life", "Healara", "Protera", "Invisira", "Exit", "Curaja", "Healaga", "Diaja", "FullLife", "Holy", "NulAll"]
BLACK = ["Fire", "Sleep", "Thunder", "Blizzard", "Temper", "Slow", "Fira", "Hold", "Thundara", "Haste", "Blizzara", "Confuse",
         "Firaga", "Scourge", "Teleport", "Thundaga", "Death", "Quake", "Blizzaga", "Saber", "Break", "Flare", "Stop", "Kill"]


class Hero(Player):
    """what was done: maps, chests, people, shops, monsters"""
    notes = dict(maps=set(), chests=set(), people=set(), shops=set(), foes=set(), silent=set())

    def __init__(s, g, world=None, log=None):
        super().__init__(g, world or Hero.__dict__.get("world_"), log)
        Hero.world_ = s.w
        s.fighter = Fighter(g, s.log)
        walk.FIGHT[0] = s.battle

    def battle(s, g=None):
        """a battle has begun: to its end"""
        ids = s.fighter.fight()
        s.battles += bool(ids)
        new = bool(s.g.r(s.S["soc_btl"]))
        Hero.notes["foes"] |= {m + 128 if m < 67 and new else m for m in ids}
        return ids

    def ready(s, n=1):
        """True if the game asked the pad in each of the last n frames"""
        g = s.g
        for _ in range(n):
            g.step()
            h = g.hits()
            if any(x[0] == s.fighter.menu for x in h) and s.fighter.on():
                g.press("b", 1, 0)                      # (cannot be: the fight is waited for in settle)
            if not any(x[0] in (s.t_sm, s.t_ow) for x in h):
                return False
        return True

    def settle(s, limit=30000):
        g = s.g
        g.hold("")
        for i in range(limit):
            if s.ready(3):
                if s.on_map():
                    Hero.notes["maps"].add(s.r("cur_map"))
                return i
            if g.bank == 0x0C:
                g.hold("")
                s.battle()
                continue
            g.hold("a" if i % 10 < 3 else "")
            g.step()
            g.hits()
        raise Stuck("the game does not come back to the map (bank %02X, pc %04X)" % (g.bank, g.pc))

    def talk(s, obj, what="", settle=True):
        super().talk(obj, what, settle)
        Hero.notes["people"].add((s.r("cur_map") if s.on_map() else -1, obj))

    def chest(s, item=None, cid=None):
        c = super().chest(item, cid)
        if s.g.r(s.S["game_flags"] + c) & 4:
            Hero.notes["chests"].add(c)
        return c

    # ---------------------------------------------------------------- menus
    def open(s, line):
        """the main menu, and line number line of it"""
        s.keys("start", 90)
        s.down_to(line)
        s.keys("a", 60)

    def down_to(s, line, limit=12):
        for _ in range(limit):
            v = s.r("cursor")
            if v == line:
                return True
            s.keys("down" if v < line else "up")
        return False

    def who(s, c, row=False):
        """one of the four, two by two; row: beside each other ("Use it on whom?")"""
        for _ in range(6):
            v = s.r("cursor") & 3
            if v == c:
                break
            s.keys("right" if row or (v ^ c) & 1 else "down")
        assert s.r("cursor") & 3 == c, "the cursor is on %d, not on %d" % (s.r("cursor"), c)
        s.keys("a", 60)

    def close(s):
        for _ in range(5):
            s.keys("b", 60)
        s.settle()

    def spell(s, c, name, target=None):
        """in the menu"""
        f = s.fighter
        k = f.spells(c)[S_[name]]
        s.open(1), s.who(c)
        for _ in range(60):
            v = s.r("cursor")
            if v == k:
                break
            s.keys("down" if k // 4 > v // 4 else "up" if k // 4 < v // 4 else "right" if k > v else "left")
        s.keys("a", 60)
        if target is not None:
            s.who(target, row=True)
        s.keys("a", 60, "b", 40)
        s.close()

    def item(s, name, target=None):
        i = I_[name]
        s.keys("start", 90, "a", 70)
        l = [s.r("u_list", k) for k in range(s.r("cursor_max"))]
        if i not in l:
            s.close()
            return False
        for _ in range(60):
            v = s.r("cursor")
            if v == l.index(i):
                break
            s.keys("right" if v + 16 <= l.index(i) else "down" if v < l.index(i) else "up")
        n = s.g.r(BAG + i)
        s.keys("a", 70)
        if target is not None:
            s.who(target, row=True)
        s.keys("a", 60)
        s.close()
        return s.g.r(BAG + i) < n

    def best_gear(s):
        for c in range(4):
            s.open(2), s.who(c)
            s.keys("select", 60)
            s.close()

    def care(s, full=.95):
        """everybody well again, with spells and items, as a player would"""
        f, g = s.fighter, s.g
        for _ in range(14):
            dead = [c for c in range(4) if f.ail(c) & DEAD]
            ill = [c for c in range(4) if f.ail(c) & ~DEAD & 0xFF]
            low = [c for c in range(4) if not f.ail(c) & (DEAD | STONE) and f.hp(c) < full * f.top(c)]
            w = next((c for c in range(4) if f.cls(c) == 4 and not f.ail(c) & (DEAD | STONE)), None)
            tired = [c for c in range(4) if f.spells(c) and f.mp(c) < .5 * g.r16(MPB(c) + 2)]
            if dead:
                if w is not None and f.can(w, "FullLife"):
                    s.spell(w, "FullLife", dead[0])
                elif not s.item("Phoenix Down", dead[0]):
                    raise Stuck("nobody can be raised")
            elif ill:
                s.item("Gold Needle" if f.ail(ill[0]) & STONE else "Remedy", ill[0])
            elif low and w is not None and f.can(w, "Healaga"):
                s.spell(w, "Healaga")
            elif low:
                s.item("X-Potion", low[0])
            elif tired:
                if not s.item("Dry Ether", tired[0]):
                    return
            else:
                return

    # ---------------------------------------------------------------- everything there is on a map
    def chests_of(s, m):
        """numbers of the chests of map m (as far as there are any)"""
        w = s.w
        return sorted({w.p(m, x, y)[1] for y in range(64) for x in range(64) if w.p(m, x, y)[0] & 0x1E == 8})

    def tour(s, maps, people=True, shops=True, skip=()):
        """each chest that is still closed, everybody who is there, every shop"""
        g, S, n = s.g, s.S, Hero.notes
        missed = []
        for m in maps:
            goal = lambda mm, reach, edge, m=m: mm == m
            for c in s.chests_of(m):
                if g.r(S["game_flags"] + c) & 4:
                    n["chests"].add(c)
                    continue
                try:
                    s.chest(cid=c)
                    if not g.r(S["game_flags"] + c) & 4:
                        missed.append(("chest", m, c, "still closed"))
                except Stuck as e:
                    missed.append(("chest", m, c, str(e)[:60]))
            if people:
                for o, x, y, f in s.w.objs[m]:
                    if (m, o) in n["people"] or o < 0x20 or o == 0xCA or o in skip or not g.r(S["game_flags"] + o) & 1:
                        continue
                    try:
                        s.talk(o)
                    except Stuck as e:
                        missed.append(("person", m, o, str(e)[:60]))
            if shops:
                doors = sorted({s.w.p(m, x, y)[1] for y in range(64) for x in range(64) if s.w.p(m, x, y)[0] & 0x1E in (2, 4) and s.w.p(m, x, y)[1]})
                for d in doors:
                    if d in n["shops"] or d == 0xBF:            # (no shop: the way into the past, treasure rooms)
                        continue
                    try:
                        s.reach(lambda mm, reach, edge, m=m, d=d: mm == m and any(s.w.p(m, *q)[0] & 0x1E in (2, 4) and s.w.p(m, *q)[1] == d for q in reach | edge), "shop %d" % d)
                        s.visit_shop(d)
                    except Stuck as e:
                        missed.append(("shop", m, d, str(e)[:60]))
            if min(s.fighter.hp(c) for c in range(4)) < 500:
                s.care()
        return missed

    def visit_shop(s, d):
        """in, one of the first thing, out"""
        g, S = s.g, s.S
        s.shop_door([d])
        gil = g.r24(0x601C)
        s.raw_step("up", 220)
        if g.r(S["shop_id"]) != d or g.bank != 0x0E:
            g.step(120)
        ok = g.r(S["shop_id"]) == d
        s.keys("a", 110, "a", 110, "a", 200, "a", 110)
        for _ in range(9):
            s.keys("b", 60)
        s.settle()
        if ok:
            Hero.notes["shops"].add(d)
        s.log("shop %d: %d gil spent" % (d, gil - g.r24(0x601C)))
        return ok
