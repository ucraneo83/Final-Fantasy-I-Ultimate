"""Walking like a player: find the way over the map and press the pad.  Places are (x, y) on the whole floor, also on the
floors of Soul of Chaos that are larger than the memory of the map; there every step compares that memory with the floor"""
import os
import pickle
from collections import deque
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
_pkl = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src/gba/soc_floors.pkl")
FLOORS = pickle.load(open(_pkl, "rb")) if os.path.exists(_pkl) else []
wrong, looked = [], [0]             # what window() found, and how often it looked


def floor(g):
    """the floor of Soul of Chaos the party is on, or None"""
    m = g.r(g.sym["cur_map"])
    return FLOORS[m & 0x7F] if m & 0x80 and g.r(g.sym["mapflags"]) & 1 else None


def size(g):
    f = floor(g)
    return (len(f["tiles"][0]), len(f["tiles"])) if f else (64, 64)


def whole(g, x, y):
    """a place of the memory of the map: where it is on the floor"""
    if not floor(g):
        return x, y
    w = g.sym["big_w"]
    return 16 * g.r(w + (x >> 4)) + (x & 15), 16 * g.r(w + 4 + (y >> 4)) + (y & 15)


def here(g):
    return whole(g, (g.r(g.sym["sm_scroll_x"]) + 7) & 63, (g.r(g.sym["sm_scroll_y"]) + 7) & 63)


def dressed(g):
    """what this visit puts on the floor: {place: tile}"""
    f, S, d = floor(g), g.sym, {}
    if g.r(S["soc_floor"]):
        for i, (x, y) in enumerate(f["chests"][:8]):
            if g.r(S["soc_mask"]) >> i & 1:
                room, open_ = f["tiles"][y][x] == f["room"], g.r(S["soc_open"]) >> i & 1
                d[x, y] = (0x64, 0x65, 0x6D, 0x6E)[room + 2 * open_]
    for c, x, y, t in f["squares"]:
        if holds(g, c):
            d[x, y] = t
    return d


def holds(g, c):
    """is condition c of a floor true? (Cond in ult_soc.asm)"""
    S = g.sym
    if c == 0xFF:
        return True
    if c & 0x70 == 0x40:
        v = not g.r(S["orb_fire"] + (S["orb_earth"] - S["orb_fire"], 0, S["orb_water"] - S["orb_fire"], S["orb_air"] - S["orb_fire"])[g.r(S["soc_dun"])])
    elif c & 0x70 == 0x50:
        v = die(g, 3) != c & 15
    else:
        v = bool(g.r16(S["soc_flag"]) >> (c & 15) & 1)
    return v == (c >= 0x80)


def die(g, n):
    """what a die with n sides shows on this floor (Dice)"""
    S = g.sym
    lo, hi = g.r(S["soc_seed"]), g.r(S["soc_seed"] + 1)
    a = (g.r(S["soc_floor"]) * 8 & 255) + lo                    # (with its carries, as the 6502 adds)
    c, a = a >> 8, (a & 255) ^ hi
    a += n + c
    c, a = a >> 8, a & 255
    c, a = a >> 7, a << 1 & 255
    a += c
    c, a = a >> 8, a & 255
    a = a + hi + c & 255
    return a % n


def squares(g):
    """all tiles, as rows"""
    f = floor(g)
    if not f:
        M = bytes(g.wram[0x1000:0x2000])
        return [bytes(t & 0x7F for t in M[64 * y:64 * y + 64]) for y in range(64)]
    T = [bytearray(r) for r in f["tiles"]]
    for (x, y), t in dressed(g).items():
        T[y][x] = t
    return T


def tile(g, x, y):
    f = floor(g)
    if not f:
        return g.r(0x7000 + 64 * (y & 63) + (x & 63)) & 0x7F
    W, H = size(g)
    return dressed(g).get((x % W, y % H), f["tiles"][y % H][x % W])


def view(g):
    """the squares around the party that are in the memory"""
    X, Y = (g.r(g.sym["sm_scroll_x"]) + 7) & 63, (g.r(g.sym["sm_scroll_y"]) + 7) & 63
    return bytes(g.wram[0x1000 + 64 * ((Y + b) & 63) + ((X + a) & 63)] for b in range(-8, 9) for a in range(-9, 10))


def window(g):
    """are the squares around the party the ones of the floor?"""
    if not floor(g):
        return True
    (x, y), (W, H), T = here(g), size(g), squares(g)
    looked[0] += 1
    ok = view(g) == bytes(T[(y + b) % H][(x + a) % W] for b in range(-8, 9) for a in range(-9, 10))
    if g.r(g.sym["big_half"]) & 0x80 and not any(g.r(g.sym["big_need"] + k) for k in range(4)):
        if ok and lost(g):                  # (after a battle they come one by one; and when all 15 places were taken, whoever had none
            h = g.clone()                   #  comes in the first 24 of each 128 frames, once a place is free: then all have to be there)
            for _ in range(20):
                h.wait(8)
                if here(h) != (x, y) or not lost(h):
                    break
            else:
                ok = False
    if not ok:
        wrong.append((g.r(g.sym["cur_map"]), x, y, lost(g)[:2]))
    return ok


def prop(g, x, y):
    t = tile(g, x, y)
    return g.r(g.sym["tileset_prop"] + 2 * t), g.r(g.sym["tileset_prop"] + 2 * t + 1)


def bit(g, name, k):
    return k < 32 and g.r(g.sym[name] + k // 8) >> k % 8 & 1


def lost(g):
    """people who should be there and are not, who are there and should not, or who stand in a wrong place"""
    f, S, (W, H), (x, y) = floor(g), g.sym, size(g), here(g)
    who, m, out = [g.r(S["soc_home"] + k) for k in range(15)], S["mapobj"], []
    for k, i in enumerate(who):
        if (i != 0xFF) != bool(g.r(m + 16 * k)):
            out.append(("slot", k, i))
        if i == 0xFF:
            continue
        r = f["people"][i]
        placed = bit(g, "soc_side", i)
        if g.r(m + 16 * k) != r[1] or not placed and (bit(g, "soc_gone", i) or not holds(g, r[5])):
            out.append(("not one of them", k, i))
        elif r[4] & 0x40 and not placed and person(g, k) != tuple(r[2:4]):
            out.append(("moved", k, i))
    if 0xFF in who:
        near = lambda a, b, n: min((a - b) % n, (b - a) % n)
        for i, r in enumerate(f["people"]):
            if r[4] & 0x40 and i not in who and not bit(g, "soc_side", i) and not bit(g, "soc_gone", i) and holds(g, r[5]) and near(r[2], x, W) < 8 and near(r[3], y, H) < 8:
                out.append(("missing", i))
    return out


def person(g, k):
    """where number k of the people is"""
    m = g.sym["mapobj"] + 16 * k
    return whole(g, g.r(m + 2) & 63, g.r(m + 3) & 63)


def objects(g):
    m = g.sym["mapobj"]
    return {person(g, k): g.r(m + 16 * k) for k in range(15) if g.r(m + 16 * k)}


def way(g, goal, beside=False, alone=False):
    """directions to goal (a place, or a function of x, y); beside = next to it is enough"""
    start, ob, (W, H) = here(g), {} if alone else objects(g), size(g)
    ok = goal if callable(goal) else lambda x, y: (x, y) == goal
    M, P = squares(g), g.sym["tileset_prop"]
    P = [g.r(P + 2 * k) for k in range(128)]
    doors = (2, 4) if g.r(g.sym["item_mystickey"]) else (2,)            # (4: locked)
    free = [not (a & 1 and (a & 0x1E) not in doors or a & 0xC0) for a in P]     # (doors are "special": one can go in)
    seen, todo = {start: None}, deque([start])
    while todo:
        p = todo.popleft()
        for d, (dx, dy) in DIRS.items():
            q = (p[0] + dx) % W, (p[1] + dy) % H
            if q in seen:
                continue
            if ok(*q) and (beside or q not in ob):      # (somebody right on the goal is in the way as well)
                path = [] if beside else [d]
                last = d
                while seen[p]:
                    p, d = seen[p]
                    path.append(d)
                return path[::-1], last
            if not free[M[q[1]][q[0]]] or q in ob:
                continue
            seen[q] = p, d
            todo.append(q)
    return None, None


FIGHT = [None]                              # a function that fights a battle like a player (t_whole.py); None = the monsters fall at the
                                            # first blow, and none come by themselves
longest = [0]                               # seconds that somebody stood in the way


def busy(g):
    return g.r(g.sym["soc_ev"] + 1) != 0


def finish(g, yes=True):
    """whatever happens now, to its end: texts, questions, battles"""
    S = g.sym
    quiet, fought, after, inside, shop = 0, [], 0, 0, False
    over = lambda: g.r(S["mapflags"]) & 1 and g.bank not in (0x0B, 0x0C) and not g.r(S["dlg_state"]) and not busy(g)
    for _ in range(4000):
        if g.r(S["entering_shop"]):
            shop = True
        elif shop and not busy(g):                      # (a shop uses this byte for the thing at its cursor: no text is open,
            g.w(S["dlg_state"], 0)                      #  and A would be the next talk to the shopkeeper)
            shop = False
        if over():
            quiet += 1
            g.wait(1)
            if quiet > 24:
                break
            continue
        quiet = 0
        if shop and g.bank in (0x0B, 0x0C):             # (for a moment when it closes: no battle)
            g.wait(1)
            continue
        if g.bank in (0x0B, 0x0C) and FIGHT[0]:
            fought += [m for m in FIGHT[0](g) if m not in fought]
            inside, after = 1, 150
            continue
        if g.bank in (0x0B, 0x0C):
            inside += 1
            if inside > 8:                          # (before that the numbers of the last battle are still there)
                fought += [m for m in (g.r(S["btl_enemyIDs"] + k) for k in range(9)) if m != 0xFF and m not in fought]
            for k in range(9):
                if 1 < g.r16(0x6BD3 + 20 * k + 2) < 60000:
                    g.w16(0x6BD3 + 20 * k + 2, 1)
            if inside < 4:                          # (the game looks into this bank once more when a battle is over)
                g.wait(2)
                continue
            g.press("a"), g.wait(4)
            after = 150
        elif after:                                 # (back from a battle: if nothing more is said, A would be a talk to the next one)
            if inside:
                g.w(S["dlg_state"], 0)              # (the battle has used this memory: every text sets it anew)
            g.wait(1)
            after, inside = after - 1, 0
        else:
            g.press("b" if FIGHT[0] and g.bank == 0x0E else "a" if yes or not g.r(S["soc_ask"]) else "b", hold=2, after=1)     # (B: out of a shop)
            for _ in range(10):                     # (not once more when it is over: that would be the next talk)
                g.wait(1)
                if over():
                    break
    return fought


def calm(g):
    """t_whole.py: the last step may have begun a battle, which shows about a second later.  It is fought.  True = there was one"""
    for _ in range(24 if FIGHT[0] else 0):
        g.wait(5)
        if g.bank in (0x0B, 0x0C):
            finish(g)
            return True
    return False


def fight_through(g, goal, beside):
    """a soldier of the forest (map 138), a guard of the castle (174) stands in the only way: he is spoken to, and beaten"""
    path, p, ob, (W, H) = way(g, goal, beside, True)[0], here(g), objects(g), size(g)
    for n, d in enumerate(path or ()):
        q = (p[0] + DIRS[d][0]) % W, (p[1] + DIRS[d][1]) % H
        if q in ob:
            for e in path[:n]:
                g.press(e, hold=4), g.wait(24)
            if here(g) == p:
                g.press(d, hold=4), g.wait(24), g.press("a"), g.wait(8)
                return finish(g) != []
            return True                         # (somebody else was in the way: again)
        p = q
    return False


def up_to(g, goal, beside):
    """somebody walks about in the way to goal: goes up to them, but not onto the goal (a stair).  True = a step was made"""
    path, (W, H), first = way(g, goal, beside, True)[0], size(g), here(g)
    for d in (path or ()) if beside else (path or ())[:-1]:
        q = (here(g)[0] + DIRS[d][0]) % W, (here(g)[1] + DIRS[d][1]) % H
        for _ in range(60):
            if q not in objects(g):
                break
            g.wait(10)
        else:
            break
        g.press(d, hold=4), g.wait(24)
        window(g)
        if here(g) != q:
            break
    return here(g) != first


def aside(g, n):
    """goes up to n steps away, not onto a stair or a door, and stays there for a few seconds: whoever stood in a dead end can leave"""
    ob, (W, H), M, P = objects(g), size(g), squares(g), g.sym["tileset_prop"]
    free = [g.r(P + 2 * k) & 0xDF in (0, 0x0A) for k in range(128)]             # ($0A: ground with battles)
    ways = {tuple(e[:2]) for e in floor(g)["exits"]} if floor(g) else set()
    seen, todo, far = {here(g): []}, deque([here(g)]), []
    while todo:
        q = todo.popleft()
        far = seen[q]
        for d, (dx, dy) in DIRS.items():
            k = (q[0] + dx) % W, (q[1] + dy) % H
            if k not in seen and k not in ob and k not in ways and free[M[k[1]][k[0]]] and len(seen[q]) < n:
                seen[k] = seen[q] + [d]
                todo.append(k)
    for d in far:
        a = here(g)
        g.press(d, hold=4), g.wait(24)
        window(g)
        if g.bank in (0x0B, 0x0C) or here(g) == a:
            return
    g.wait(360)


def face(g, d):
    """turns to somebody who stands there (right after a battle the first press may come too early)"""
    for _ in range(6):
        g.press(d, hold=2), g.wait(20)
        if g.r(g.sym["facing"]) == dict(right=1, left=2, down=4, up=8)[d]:
            break


def walk(g, goal, beside=False, quiet=True):
    """goes there. False = no way.  quiet = no battles on the way"""
    m, (W, H) = g.r(g.sym["cur_map"]), size(g)
    ups = 0
    for _ in range(400):
        if busy(g) and g.bank == 0x0E:              # (a shop is still open, or again: out of it, or the walk would be the cursor's)
            for _ in range(12):
                g.press("b"), g.wait(40)
                if not busy(g):
                    break
        if FIGHT[0]:
            if g.bank in (0x0B, 0x0C):              # (somebody was met on the way)
                finish(g)
        elif quiet:
            g.w(g.sym["battlerate"], 0)
        path, last = way(g, goal, beside)
        if path is None and way(g, goal, beside, True)[0] is None:
            return False
        if path is None and floor(g) and floor(g)["n"] in (138, 174) and fight_through(g, goal, beside):
            continue
        waited = 0                          # (somebody may stand in the way, and walks on)
        while path is None and objects(g) and waited < (12 if ups < 4 else 90):      # (first closer, then with patience)
            g.wait(30)
            waited += 1
            if waited % 6 == 0:             # (in a dead end he cannot leave while one stands there)
                for d in ("left", "up", "right", "down")[waited // 6 % 4:][:1] * 3:
                    g.press(d, hold=4), g.wait(20)
            if ups >= 4 and waited % 9 == 0:        # (nor in a long one: right away from there, and some patience)
                aside(g, 6 + waited // 6)
            path, last = way(g, goal, beside)
        longest[0] = max(longest[0], waited / 2)
        if path is None:                    # (a crowd: the whole way is never free at once.  Up to the next one, and past them)
            if ups < 40 and up_to(g, goal, beside):
                ups += 1
                continue
            if ups < 4:
                ups = 4
                continue
            return False
        for i, d in enumerate(path):
            a = here(g)
            g.press(d, hold=4)
            for _ in range(20):
                g.wait(2)
                if g.r(g.sym["move_speed"]) == 0:
                    break
            if g.r(g.sym["cur_map"]) != m or not g.r(g.sym["mapflags"]) & 1:
                return True
            if not beside and i == len(path) - 1 and here(g) != a:
                return True                 # (there; or already somewhere else, by a stair)
            window(g)
            if here(g) != ((a[0] + DIRS[d][0]) % W, (a[1] + DIRS[d][1]) % H):
                g.wait(10)
                break                       # (a door, or somebody in the way: look again)
            if not beside and i == len(path) - 1:
                return True
        else:
            face(g, last)
            return last
    return False
