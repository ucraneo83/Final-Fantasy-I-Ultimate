"""Playing the game like a player does: the world read from the ROM, the way found over maps and
the world map (on foot, by canoe, ship and airship), talking, chests, battles, the menus.
Used by test/t_story.py."""
import os
import struct
from collections import deque
from common import *
sys.path.insert(0, os.path.join(ROOT, "tools"))
from maps import unrle
from walk import DIRS, here, objects, way

PAD = {"right": 1, "left": 2, "down": 4, "up": 8}
FOOT, CANOE, SHIP, AIR = 1, 2, 4, 8


BARREL = 6, 46, 30


class Stuck(Exception):
    pass


class World:
    """what does not change: maps, tiles, teleports, who stands where"""
    def __init__(s, g):
        P = bytes(g.prg[:0x40000])
        B = lambda bank, a: bank * 0x4000 + (a & 0x3FFF)
        s.ow = []
        for y in range(256):                            # the world map: 256 rows, each packed
            a = B(1, P[B(1, 0x8000) + 2 * y] | P[B(1, 0x8000) + 2 * y + 1] << 8)
            row = []
            while len(row) < 256:
                c = P[a]; a += 1
                if c == 0xFF:
                    break
                if c & 0x80:
                    n = P[a]; a += 1
                    row += [c & 0x7F] * (n or 256)
                else:
                    row.append(c)
            s.ow.append(bytes((row + [0] * 256)[:256]))
        s.owprop = [(P[B(0, 0x8000) + 2 * t], P[B(0, 0x8000) + 2 * t + 1]) for t in range(128)]
        s.entr = [(P[B(0, 0xAC40) + i], P[B(0, 0xAC00) + i], P[B(0, 0xAC20) + i]) for i in range(32)]      # map, x, y
        s.norm = [(P[B(0, 0xAD80) + i], P[B(0, 0xAD00) + i], P[B(0, 0xAD40) + i]) for i in range(64)]
        s.exit = [(P[B(0, 0xAC60) + i], P[B(0, 0xAC70) + i]) for i in range(16)]
        s.tileset = [P[B(0, 0xACC0) + m] for m in range(64)]
        s.prop = [[(P[B(0, 0x8800) + 256 * t + 2 * k], P[B(0, 0x8800) + 256 * t + 2 * k + 1]) for k in range(128)] for t in range(8)]
        s.maps, s.objs = [], []
        old = open(os.path.expanduser("~/ff1-roms/ff1.nes"), "rb").read()[16 + 0x10000:16 + 0x1C000]
        for m in range(61):
            s.maps.append(unrle(old, struct.unpack_from("<H", old, 2 * m)[0]))       # (packed in the game: t_maps.py compares them)
            s.objs.append([(P[B(0, 0xB400) + 48 * m + 3 * k], P[B(0, 0xB400) + 48 * m + 3 * k + 1] & 63, P[B(0, 0xB400) + 48 * m + 3 * k + 2] & 63,
                            P[B(0, 0xB400) + 48 * m + 3 * k + 1] & 0xC0)        # number, x, y, $40 = stands still ($80 = in a room)
                           for k in range(16) if P[B(0, 0xB400) + 48 * m + 3 * k]])
        s.owtele = {}                                   # entrance number -> its tiles on the world map
        for y in range(256):
            for x in range(256):
                p = s.owprop[s.ow[y][x]]
                if p[1] & 0x80:
                    s.owtele.setdefault(p[1] & 0x3F, []).append((x, y))

    def p(s, m, x, y):
        return s.prop[s.tileset[m]][s.maps[m][64 * (y & 63) + (x & 63)]]

    def fill(s, m, x, y, key=True, block=frozenset()):
        """from a place of map m: the places one can walk to, and what is at their edge.
        block = places where somebody stands who does not move"""
        cache = s.__dict__.setdefault("_fill", {})
        key = (key, block)
        hit = cache.get((m, x & 63, y & 63, key))
        if hit:
            return hit
        doors = (2, 4) if key[0] else (2,)
        free = lambda a: not (a & 1 and (a & 0x1E) not in doors or a & 0xC0)
        seen, edge, todo = {(x, y)}, set(), deque([(x, y)])
        while todo:
            px, py = todo.popleft()
            for dx, dy in DIRS.values():
                q = (px + dx) & 63, (py + dy) & 63
                if q in seen or q in edge or q in block:
                    continue
                if free(s.p(m, *q)[0]):
                    seen.add(q), todo.append(q)
                else:
                    edge.add(q)
        if not free(s.p(m, x, y)[0]):                  # (arrived on a stair: it is a way on, too)
            edge.add((x & 63, y & 63))
        for q in seen:
            cache[(m, q[0], q[1], key)] = seen, edge
        return seen, edge

    def route(s, m, x, y, goal, stack=(), key=True, block=lambda m: frozenset()):
        """the teleports to take from (m, x, y) until goal(map, reach, edge) holds: [(map, tile x, tile y, kind)].
        stack = the places one came down from (a "warp" tile leads back to the last one, or out)"""
        first = (m, x, y)
        seen, todo = {first: None}, deque([(first, tuple(stack))])

        def path_to(n, hop=None):
            path = [hop] if hop else []
            while seen[n]:
                n, h = seen[n]
                path.append(h)
            return path[::-1]
        while todo:
            n, st = todo.popleft()
            reach, edge = s.fill(*n, key, block(n[0]))
            if goal(n[0], reach, edge):
                return path_to(n)
            for q in sorted(edge):
                a, b = s.p(n[0], *q)
                k = a & 0xC0
                hop = (n[0], q[0], q[1], k)
                if k == 0x80:
                    t, st2 = s.norm[b & 63], st + ((n[0], q[0], q[1]),)
                elif k == 0x40 and st:
                    t, st2 = st[-1], st[:-1]
                elif k:                                 # out to the world map
                    if goal("ow", {s.exit[b & 15]} if k == 0xC0 else set(), set()):
                        return path_to(n, hop)
                    continue
                else:
                    continue
                if t not in seen:
                    seen[t] = n, hop
                    todo.append((t, st2))
        return None


class Player:
    """the pad: one step, one press, and waiting until the game wants input again"""
    def __init__(s, g, world=None, log=None):
        s.g, s.S = g, g.sym
        s.w = world or World(g)
        s.t_sm, s.t_ow = g.trap("ProcessSMInput"), g.trap("ProcessOWInput")
        s.stack, s.battles, s.steps, s.log = [], 0, 0, log or (lambda *a: None)
        s.shots, s.nshot = os.environ.get("SHOTS"), 0
        g.hits()

    def r(s, name, off=0):
        return s.g.r(s.S[name] + off)

    def snap(s, name):
        """a picture for the album of the journey (SHOTS=dir)"""
        if s.shots:
            Player.album = getattr(Player, "album", 0) + 1
            s.g.shot("%s/%03d_%s.png" % (s.shots, Player.album, name))

    def block(s, m):
        """where on map m somebody stands still (and is there now)"""
        return frozenset((x, y) for i, x, y, f in s.w.objs[m] if f & 0x40 and s.g.r(s.S["game_flags"] + i) & 1)

    def on_map(s):
        return bool(s.r("mapflags") & 1)

    def pos(s):
        return here(s.g) if s.on_map() else ((s.r("ow_scroll_x") + 7) & 255, (s.r("ow_scroll_y") + 7) & 255)

    def ready(s, n=1):
        """True if the game asked the pad in each of the last n frames"""
        g = s.g
        for _ in range(n):
            g.step()
            if not any(h[0] in (s.t_sm, s.t_ow) for h in g.hits()):
                return False
        return True

    def settle(s, limit=30000):
        """until the player can move again: texts are read and battles fought with A"""
        g, bank0 = s.g, None
        g.hold("")
        fight = False
        for i in range(limit):
            if s.ready(3):
                if fight:
                    s.battles += 1
                return i
            if g.bank == 0x0C and not fight:
                fight = True
            g.hold("a" if i % 10 < 3 else "")
            g.step()
            g.hits()
        raise Stuck("the game does not come back to the map (bank %02X, pc %04X)" % (g.bank, g.pc))

    def press(s, key, settle=True):
        g = s.g
        g.hold(key), g.step(4), g.hold(""), g.step(2), g.hits()
        if settle:
            s.settle()

    def step(s, d, dash=True):
        """one step in a direction (or a turn, if the way is not free); True if the place changed"""
        g, a, m = s.g, s.pos(), (s.on_map(), s.r("cur_map"), s.r("vehicle"))
        g.hold(d + ("+b" if dash and s.on_map() else ""))
        for _ in range(8):
            g.step()
            if s.r("move_speed") or s.pos() != a:
                break
        g.hold("")
        for _ in range(40):                             # the move itself
            g.step()
            if not s.r("move_speed"):
                break
        g.hits()
        s.settle()
        s.steps += 1
        return s.pos() != a or (s.on_map(), s.r("cur_map"), s.r("vehicle")) != m

    # ---------------------------------------------------------------- the world map
    def ow_path(s, goals, any_vehicle=False):
        """the pads (and "a" for the airship) from here to one of the places in goals, on foot at the end"""
        W, r = s.w, s.r
        prop = lambda x, y: W.owprop[W.ow[y][x]]
        ship = (r("ship_x"), r("ship_y")) if r("ship_vis") else None
        air = (r("airship_x"), r("airship_y")) if r("airship_vis") else None
        bridge = (r("bridge_x"), r("bridge_y")) if r("bridge_vis") else None
        canal = (r("canal_x"), r("canal_y")) if r("canal_vis") else None
        canoe, chime = r("has_canoe"), r("item_chime")
        x, y = s.pos()
        v = r("vehicle")
        first = (x, y, v, ship is not None and v != SHIP, air is not None and v != AIR)
        seen, todo = {first: None}, deque([first])

        def foot(n, p):                                 # may one walk onto n?
            if p[0] & 1:
                return n == bridge or n == canal
            if (p[0] & 0xC0 == 0x40 and not chime) or ((p[0] & 0xC0 == 0x80 or p[1] & 0x80) and n not in goals):
                return False
            return True
        while todo:
            st = todo.popleft()
            x, y, v, sok, aok = st
            if (x, y) in goals and (v in (FOOT, CANOE) or any_vehicle is True or v == any_vehicle) and st != first:
                path = []
                while seen[st]:
                    st, d = seen[st]
                    path.append(d)
                return path[::-1]
            nxt = []
            if v == FOOT and aok and (x, y) == air:
                nxt.append(("a", (x, y, AIR, sok, False)))
            if v == AIR and not prop(x, y)[0] & 8 and not prop(x, y)[1] & 0x80:
                nxt.append(("a", (x, y, FOOT, sok, False)))
            for d, (dx, dy) in DIRS.items():
                n = (x + dx) & 255, (y + dy) & 255
                p = prop(*n)
                if v == AIR:
                    nxt.append((d, (*n, AIR, sok, False)))
                elif v == FOOT:
                    if foot(n, p):
                        nxt.append((d, (*n, FOOT, sok, aok)))
                    elif p[0] & 1 and canoe and not p[0] & 2 and (not p[1] & 0x80 or n in goals):
                        nxt.append((d, (*n, CANOE, sok, aok)))
                    elif p[0] & 1 and sok and n == ship:
                        nxt.append((d, (*n, SHIP, False, aok)))
                elif v == SHIP:
                    if not p[0] & 4:
                        if n != canal:
                            nxt.append((d, (*n, SHIP, False, aok)))
                    elif canoe and not p[0] & 2:
                        nxt.append((d, (*n, CANOE, False, aok)))
                    elif p[0] & 0x21 == 0x20 and foot(n, p):
                        nxt.append((d, (*n, FOOT, False, aok)))
                elif v == CANOE:
                    if not p[0] & 2:
                        if not p[1] & 0x80 or n in goals:       # (a cave in the river is entered by canoe)
                            nxt.append((d, (*n, CANOE, sok, aok)))
                    elif foot(n, p):
                        nxt.append((d, (*n, FOOT, sok, aok)))
                    elif p[0] & 1 and sok and n == ship:
                        nxt.append((d, (*n, SHIP, False, aok)))
            for d, t in nxt:
                if t not in seen:
                    seen[t] = st, d
                    todo.append(t)
        return None

    def ow_go(s, goals, any_vehicle=False):
        """over the world map to one of goals (a set of places); the vehicles used"""
        goals, used = set(goals), [s.r("vehicle")]
        for attempt in range(60):
            if s.on_map():
                return used
            if s.pos() in goals and (s.r("vehicle") in (FOOT, CANOE) or any_vehicle is True or s.r("vehicle") == any_vehicle) and attempt:
                return used
            path = s.ow_path(goals, any_vehicle)
            if path is None:
                raise Stuck("no way on the world map from %s (vehicle %d) to %s" % (s.pos(), s.r("vehicle"), sorted(goals)[:4]))
            if not path:
                return used
            for d in path:
                a, v = s.pos(), s.r("vehicle")
                if d == "a":
                    s.press("a")
                    s.g.step(30), s.settle()
                    ok = s.r("vehicle") != v
                else:
                    ok = s.step(d, dash=False)
                    if not ok:                          # (a pause after boarding: once more)
                        s.g.step(8)
                        ok = s.step(d, dash=False)
                if s.r("vehicle") != used[-1]:
                    used.append(s.r("vehicle"))
                if s.on_map() or not ok:
                    break
        else:
            raise Stuck("the world map: not there after many tries, at %s" % (s.pos(),))
        return used

    def enter(s, m):
        """from the world map into map m"""
        tiles = {t for n, e in enumerate(s.w.entr) if e[0] == m for t in s.w.owtele.get(n, ())}
        if not tiles:
            raise Stuck("map %d has no entrance on the world map" % m)
        used = s.ow_go(tiles)
        if not s.on_map() or s.r("cur_map") != m:
            raise Stuck("wanted to enter map %d, am at %s on map %s" % (m, s.pos(), s.r("cur_map") if s.on_map() else "world"))
        s.stack = []
        s.log("entered map %d at %s" % (m, s.pos()))
        return used

    # ---------------------------------------------------------------- towns and dungeons
    def way(s, goal, beside=False, people=True):
        """pads from here to goal (or to beside it) on this map; people=False: as if nobody stood in the way"""
        g = s.g
        start = s.pos()                                 # (those who are gone do not stand in the way)
        ob = {q for q, i in objects(g).items() if g.r(s.S["game_flags"] + i) & 1} if people else set()
        M, P = bytes(g.wram[0x1000:0x2000]), s.S["tileset_prop"]
        doors = (2, 4) if s.r("item_mystickey") else (2,)
        free = [not (a & 1 and (a & 0x1E) not in doors or a & 0xC0) for a in (g.r(P + 2 * k) for k in range(128))]
        seen, todo = {start: None}, deque([start])
        while todo:
            q = todo.popleft()
            for d, (dx, dy) in DIRS.items():
                n = (q[0] + dx) & 63, (q[1] + dy) & 63
                if n in seen:
                    continue
                if n == goal:
                    path, last = ([] if beside else [d]), d
                    while seen[q]:
                        q, e = seen[q]
                        path.append(e)
                    return path[::-1], last
                if not free[M[64 * n[1] + n[0]] & 0x7F] or n in ob:
                    continue
                seen[n] = q, d
                todo.append(n)
        return None, None

    def aside(s, n, free=lambda: False, frames=240):
        """up to n steps away from here, and there until the way is free, or for so many frames (not onto a stair or a door).  Nobody
        but the party goes through a door: a bat in front of one, at the end of a tunnel, gets out only while the party is not in it"""
        g = s.g
        ob = {q for q, i in objects(g).items() if g.r(s.S["game_flags"] + i) & 1}
        M, P = bytes(g.wram[0x1000:0x2000]), s.S["tileset_prop"]
        open_ = [a & 0xDF in (0, 0x0A) for a in (g.r(P + 2 * k) for k in range(128))]        # ($0A: ground with battles)
        seen, todo, far = {s.pos(): []}, deque([s.pos()]), []
        while todo:
            q = todo.popleft()
            far = seen[q]
            for d, (dx, dy) in DIRS.items():
                k = (q[0] + dx) & 63, (q[1] + dy) & 63
                if k not in seen and k not in ob and open_[M[64 * k[1] + k[0]] & 0x7F] and len(seen[q]) < n:
                    seen[k] = seen[q] + [d]
                    todo.append(k)
        for d in far:
            if not s.step(d):
                break
        for _ in range(frames // 16):
            g.step(16)
            if frames > 240 and free():
                break
        g.hits()

    def walk_to(s, goal, beside=False):
        """to a place of this map (or beside it, facing it)"""
        g, m, goal = s.g, s.r("cur_map"), tuple(goal)
        waited = 0
        for _ in range(3000):
            if not s.on_map() or s.r("cur_map") != m:
                return True                             # (a stair on the way: the caller looks again)
            if not beside and s.pos() == goal:
                return True
            path, last = s.way(goal, beside)
            if path is None:                            # somebody is in the only way: go up to them and wait
                path, last = s.way(goal, beside, people=False)
                if path is None:
                    raise Stuck("map %d: no way from %s to %s" % (m, s.pos(), goal))
                waited += 1
                if waited % 100 == 1:
                    s.log("  map %d at %s: waiting for somebody in the way to %s (%d)" % (m, s.pos(), goal, waited))
                if waited > 1500:
                    raise Stuck("map %d: somebody stands in the way from %s to %s for good" % (m, s.pos(), goal))
                if not path or not s.step(path[0]):
                    g.step(16), g.hits()
                    if waited % 25 == 24:               # (and go away for a moment, to let them out)
                        s.aside(min(4 + waited // 25 * 2, 40), lambda: s.way(goal, beside)[0] is not None, 240 if waited < 100 else 3600)
                continue
            if not path:
                if beside:
                    s.g.hold(last), s.g.step(3), s.g.hold(""), s.g.step(4), s.g.hits()
                    s.settle()
                return True
            for d in path[:3]:
                a = s.pos()
                moved = s.step(d)
                if moved and s.on_map() and s.pos() != ((a[0] + DIRS[d][0]) & 63, (a[1] + DIRS[d][1]) & 63):
                    return True                         # (taken somewhere else on the same map)
                if not moved:
                    break
        raise Stuck("map %d: walking to %s takes too long, at %s" % (m, goal, s.pos()))

    def go(s, goal, what=""):
        """through stairs and doors until goal(map, reach, edge) holds for where the party stands"""
        for _ in range(80):
            if not s.on_map():
                if goal("ow", {s.pos()}, set()):
                    return
                raise Stuck("on the world map, looking for " + what)
            m, (x, y) = s.r("cur_map"), s.pos()
            path = s.w.route(m, x, y, goal, s.stack, bool(s.r("item_mystickey")), s.block)
            if path is None:
                raise Stuck("map %d at %s: no way to %s" % (m, (x, y), what))
            if not path:
                return
            hm, hx, hy, kind = path[0]
            if s.pos() == (hx, hy):                     # standing on the stair: off and on again
                for d in DIRS:
                    if s.step(d):
                        break
            if (hm, hx, hy) == BARREL:                  # (asked for, not walked into)
                s.walk_to((hx, hy), beside=True)
                s.press("a", settle=False)
                s.g.step(110), s.g.hits()
                s.snap("barrel")
                s.press("a")
            else:
                s.walk_to((hx, hy))
            dest = s.w.norm[s.w.p(m, hx, hy)[1] & 63] if kind == 0x80 else None
            if s.on_map() and s.r("cur_map") == m and (s.r("cur_map"), *s.pos()) != dest:
                continue
            if kind == 0x80:
                s.stack.append((m, hx, hy))
            elif kind == 0x40 and s.stack:
                s.stack.pop()
            else:
                s.stack = []
            s.log("  %s -> %s" % ((m, hx, hy), (s.r("cur_map"), *s.pos()) if s.on_map() else ("world", *s.pos())))
        raise Stuck("too many stairs on the way to " + what)

    def leave(s):
        """out to the world map"""
        s.go(lambda m, reach, edge: m == "ow", "the world map")

    def find(s, obj):
        """where that person is (of several with the same number: one to whom there is a way)"""
        all_ = [q for q, i in objects(s.g).items() if i == obj]
        return next((q for q in all_ if len(all_) > 1 and s.way(q, beside=True)[0] is not None), all_[0] if all_ else None)

    def talk(s, obj, what="", settle=True):
        """to the person with this number, wherever on this floor or behind stairs"""
        near = lambda reach, o: any(((o[1] + dx) & 63, (o[2] + dy) & 63) in reach for dx, dy in list(DIRS.values()) + [(0, 0)])
        s.reach(lambda m, reach, edge: m != "ow" and any(o[0] == obj and near(reach, o) for o in s.w.objs[m]), what or "object %02X" % obj)
        for _ in range(8):
            at = s.find(obj)
            if at is None:
                raise Stuck("object %02X (%s) is not on map %d" % (obj, what, s.r("cur_map")))
            s.walk_to(at, beside=True)
            x, y = s.pos()
            if s.find(obj) == at and abs((at[0] - x + 32) % 64 - 32) + abs((at[1] - y + 32) % 64 - 32) == 1:
                break                                   # (it may have walked on meanwhile)
        m = s.r("cur_map")
        s.press("a", settle=False)
        s.g.step(50), s.g.hits()
        s.snap("talk_%s" % (what or "%02X" % obj).replace(" ", "_"))
        if settle:
            s.settle()
        s.log("talked to %s (%02X) on map %d" % (what, obj, m))

    def chest(s, item=None, cid=None):
        """open the chest with this content (or this number)"""
        if cid is None:
            C = open(os.path.join(ROOT, "src/gba/chests.bin"), "rb").read()
            cid = next(k for k in range(256) if C[256 + k] == 0xFF and C[k] == item)
        is_it = lambda m, q: s.w.p(m, *q)[0] & 0x1E == 8 and s.w.p(m, *q)[1] == cid
        s.reach(lambda m, reach, edge: m != "ow" and any(is_it(m, q) for q in edge), "chest %02X" % cid)
        m = s.r("cur_map")
        reach, edge = s.w.fill(m, *s.pos(), bool(s.r("item_mystickey")), s.block(m))
        q = next(q for q in sorted(edge) if is_it(m, q))
        s.walk_to(q, beside=True)
        s.press("a", settle=False)
        s.g.step(50), s.g.hits()
        s.snap("chest_%02X" % cid)
        s.settle()
        s.log("opened chest %02X on map %d" % (cid, m))
        return cid

    def step_on(s, pred, what=""):
        """walk onto the nearest tile whose two property bytes fit"""
        s.reach(lambda m, reach, edge: m != "ow" and any(pred(*s.w.p(m, *q)) for q in reach | edge), what)
        m = s.r("cur_map")
        reach, edge = s.w.fill(m, *s.pos(), bool(s.r("item_mystickey")), s.block(m))
        q = min((q for q in reach | edge if pred(*s.w.p(m, *q))), key=lambda q: abs(q[0] - s.pos()[0]) + abs(q[1] - s.pos()[1]))
        s.walk_to(q)
        s.log("stepped on %s at %s, map %d" % (what, q, m))

    def reach(s, goal, what=""):
        """from anywhere: over the world map into the right place, and through it"""
        for _ in range(4):
            if s.on_map():
                m, (x, y) = s.r("cur_map"), s.pos()
                if s.w.route(m, x, y, goal, s.stack, bool(s.r("item_mystickey")), s.block) is not None:
                    return s.go(goal, what)
                s.leave()
            s.log("  on the world map at %s, looking for the way to %s" % (s.pos(), what))
            key = bool(s.r("item_mystickey"))
            cand = {t: n for n, e in enumerate(s.w.entr[:30]) if s.w.route(*e, goal, (), key, s.block) is not None for t in s.w.owtele.get(n, ())}
            if not cand:
                raise Stuck("no place of the world leads to " + what)
            try:
                s.ow_go(set(cand))
            except Stuck:
                s.tunnel()                              # (the other side of the mountains: through the Titan's tunnel)
                continue
            if not s.on_map():
                raise Stuck("could not get to an entrance for " + what)
            s.stack = []
            s.log("entered map %d at %s for %s" % (s.r("cur_map"), s.pos(), what))
        raise Stuck("no way to " + what)

    # ---------------------------------------------------------------- menus
    def keys(s, *ks):
        g = s.g
        for k in ks:
            if isinstance(k, int):
                g.step(k)
            else:
                g.press(k), g.step(12)
        g.hits()

    def save(s, file=None):
        """Save in the main menu: to the file in use (the first one in a new game), or to file 1-3"""
        cur = max(s.r("cur_file"), 1)
        down = ["down"] * ((file - cur) % 3) if file else []
        s.keys("start", 90, "up", "a", 70, *down, "a", 300, "a", 300 if file else 60, "a" if file else 1, 80, "b", 80, "b", 150)
        s.settle()
        return battery(s.g)

    def use_key_item(s, name):
        """Items, SELECT, the item, A; the menu is left afterwards"""
        g, it = s.g, s.S["item_" + name] - s.S["items"]
        s.keys("start", 90, "a", 70)
        if s.r("il_mode") == 0:
            s.keys("select", 70)
        lst = [s.r("u_list", k) for k in range(s.r("cursor_max"))]
        if it not in lst:
            raise Stuck("%s is not among the key items %s" % (name, lst))
        s.keys(*["down"] * lst.index(it), "a", 240, "a", 60, "b", 90, "b", 150)
        s.settle()

    def tunnel(s, m=60):
        """through a place with two ways out (the Titan's tunnel) to the other side"""
        tiles = {t for n, e in enumerate(s.w.entr) if e[0] == m for t in s.w.owtele.get(n, ())}
        s.ow_go(tiles)
        if not s.on_map():
            raise Stuck("no way to the tunnel")
        s.stack, inside = [], s.pos()
        back = {t for n, e in enumerate(s.w.entr) if e == (m, *inside) for t in s.w.owtele.get(n, ())}    # where we came in
        far = lambda m2, reach, edge: m2 == "ow" and not (reach & back)
        if s.find(0x14) is not None and s.g.r(s.S["game_flags"] + 0x14) & 1:
            s.talk(0x14, "the Titan")
        s.log("  in the tunnel at %s: the Titan is %s, the ways back lead to %s" % (s.pos(), "there" if s.g.r(s.S["game_flags"] + 0x14) & 1 else "gone", sorted(back)))
        s.go(far, "the other end of the tunnel")
        s.log("through the tunnel to %s" % (s.pos(),))

    def shop_door(s, kinds):
        """the door of a shop of this map with a number in kinds; stands in front of it"""
        m = s.r("cur_map")
        reach, edge = s.w.fill(m, *s.pos(), bool(s.r("item_mystickey")), s.block(m))
        doors = [q for q in sorted(reach | edge) if s.w.p(m, *q)[0] & 0x1E in (2, 4) and s.w.p(m, *q)[1] in kinds]
        if not doors:
            raise Stuck("map %d has no such shop" % m)
        q = min(doors, key=lambda q: abs(q[0] - s.pos()[0]) + abs(q[1] - s.pos()[1]))
        s.walk_to(((q[0]), (q[1] + 1) & 63))            # (shops are entered from below)
        return q

    def raw_step(s, d, frames):
        g = s.g
        g.hold(d), g.step(6), g.hold(""), g.step(frames), g.hits()

    def inn(s):
        """sleep at the inn of this town; the battery as it is then"""
        s.shop_door(range(51, 61))
        s.raw_step("up", 220)
        old, gil = battery(s.g), s.g.r24(0x601C)
        s.keys("a", 120, "a", 500)                      # (rest and save?  50 gil, OK?)
        sav = battery(s.g)
        check(sav != old and s.g.r24(0x601C) < gil, "the inn is paid and saves")
        s.keys("a", 150, "b", 150)
        s.settle()
        return sav

    def caravan(s):
        """buy the Bottled Faerie at the caravan in the desert"""
        tiles = [(x, y) for y in range(256) for x in range(256) if s.w.owprop[s.w.ow[y][x]][0] & 0xC0 == 0x80]
        t = tiles[0]
        beside = {((t[0] + dx) & 255, (t[1] + dy) & 255): d for d, (dx, dy) in [("left", (1, 0)), ("right", (-1, 0)), ("up", (0, 1)), ("down", (0, -1))]}
        s.ow_go(set(beside))
        s.raw_step(beside[s.pos()], 260)
        s.keys("a", 100, "a", 100, "a", 200, "b", 100, "b", 100, "b", 200)
        s.settle()

    def floater_tiles(s):
        return {(x, y) for y in range(256) for x in range(256) if s.w.owprop[s.w.ow[y][x]][0] & 0xC0 == 0xC0}
