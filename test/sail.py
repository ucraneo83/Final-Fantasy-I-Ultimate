"""The floors of Soul of Chaos that are a world: find the way on foot, by canoe, ship and airship, and go it"""
import os
from collections import deque
from walk import DIRS, FIGHT, face, finish, here, objects, size, squares, window
KIND = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src/gba/soc_kinds.bin"), "rb").read()
RIVER, SEA, ROCK, DOCK = 4, 5, 6, 7


def state(g):
    v = lambda n: g.r(g.sym[n])
    return (*here(g), v("soc_vnext"), v("soc_shipx"), v("soc_shipy"), v("soc_airx"), v("soc_airy"))


def route(g, goal, beside=False, air=True):
    """a list of pads and "a" to goal, or None"""
    M, ob, (W, H) = [[KIND[t] for t in r] for r in squares(g)], objects(g), size(g)
    first = state(g)
    seen, todo = {first: None}, deque([first])
    while todo:
        s = todo.popleft()
        x, y, v, sx, sy, ax, ay = s
        nxt = []
        if air and v == 0 and (x, y) == (ax, ay):
            nxt.append(("a", (x, y, 8, sx, sy, ax, ay)))
        if v == 8 and M[y][x] & 0x80:
            nxt.append(("a", (x, y, 0, sx, sy, x, y)))
        for d, (dx, dy) in DIRS.items():
            p, q = (x + dx) % W, (y + dy) % H
            k = M[q][p] & 0x7F
            if (p, q) == goal and v != 8:
                if beside or v != 4 and goal == (sx, sy) or not (k in (SEA, ROCK) or v == 4 and k != DOCK):
                    path, t = ([] if beside else [d]), s
                    while seen[t]:
                        t, e = seen[t]
                        path.append(e)
                    return path[::-1], d
            if v == 8:
                nxt.append((d, (p, q, 8, sx, sy, ax, ay)))
                continue
            if (p, q) in ob or k == 8:
                continue
            if v == 4:
                if k == SEA:
                    nxt.append((d, (p, q, 4, sx, sy, ax, ay)))
                elif k in (DOCK, RIVER):
                    nxt.append((d, (p, q, 2 if k == RIVER else 0, x, y, ax, ay)))
            elif (p, q) == (sx, sy):
                nxt.append((d, (p, q, 4, sx, sy, ax, ay)))
            elif k not in (SEA, ROCK):
                nxt.append((d, (p, q, 2 if k == RIVER else 0, sx, sy, ax, ay)))
        for d, t in nxt:
            if t not in seen:
                seen[t] = s, d
                todo.append(t)
    return None, None


def sail(g, goal, beside=False, air=True, look=None):
    """goes there; the vehicles used on the way, or None"""
    used, m, (W, H) = [g.r(g.sym["soc_veh"])], g.r(g.sym["cur_map"]), size(g)
    for _ in range(400 if FIGHT[0] else 40):            # (each battle on the way is a new beginning)
        if not FIGHT[0]:
            g.w(g.sym["battlerate"], 0)
        elif g.bank in (0x0B, 0x0C):
            finish(g)
        path, last = route(g, goal, beside, air)
        if path is None:
            return None
        for d in path:
            a = here(g)
            g.press(d, hold=4)
            for _ in range(20):
                g.wait(2)
                if g.r(g.sym["move_speed"]) == 0:
                    break
            g.wait(2)
            if g.r(g.sym["cur_map"]) != m or not g.r(g.sym["mapflags"]) & 1:
                return used
            v = g.r(g.sym["soc_veh"])
            if v != used[-1]:
                used.append(v)
                if look:
                    look(g, v)
            window(g)
            if d != "a" and here(g) != ((a[0] + DIRS[d][0]) % W, (a[1] + DIRS[d][1]) % H):
                g.wait(10)
                break
        else:
            if beside:
                face(g, last)
            return used
    return None
