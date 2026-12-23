"""Walking like a player: find the way over the map in memory and press the pad"""
from collections import deque
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def here(g):
    return (g.r(g.sym["sm_scroll_x"]) + 7) & 63, (g.r(g.sym["sm_scroll_y"]) + 7) & 63


def tile(g, x, y):
    return g.r(0x7000 + 64 * (y & 63) + (x & 63)) & 0x7F


def prop(g, x, y):
    t = tile(g, x, y)
    return g.r(g.sym["tileset_prop"] + 2 * t), g.r(g.sym["tileset_prop"] + 2 * t + 1)


def objects(g):
    m = g.sym["mapobj"]
    return {(g.r(m + 16 * k + 2), g.r(m + 16 * k + 3)): g.r(m + 16 * k) for k in range(15) if g.r(m + 16 * k)}


def way(g, goal, beside=False):
    """directions to goal (a place, or a function of x, y); beside = next to it is enough"""
    start, ob = here(g), objects(g)
    ok = goal if callable(goal) else lambda x, y: (x, y) == goal
    M, P = bytes(g.wram[0x1000:0x2000]), g.sym["tileset_prop"]
    P = [g.r(P + 2 * k) for k in range(128)]
    doors = (2, 4) if g.r(g.sym["item_mystickey"]) else (2,)            # (4: locked)
    free = [not (a & 1 and (a & 0x1E) not in doors or a & 0xC0) for a in P]     # (doors are "special": one can go in)
    seen, todo = {start: None}, deque([start])
    while todo:
        p = todo.popleft()
        for d, (dx, dy) in DIRS.items():
            q = (p[0] + dx) & 63, (p[1] + dy) & 63
            if q in seen:
                continue
            if ok(*q):
                path = [] if beside else [d]
                last = d
                while seen[p]:
                    p, d = seen[p]
                    path.append(d)
                return path[::-1], last
            if not free[M[64 * q[1] + q[0]] & 0x7F] or q in ob:
                continue
            seen[q] = p, d
            todo.append(q)
    return None, None


longest = [0]                               # seconds that somebody stood in the way


def walk(g, goal, beside=False, quiet=True):
    """goes there. False = no way.  quiet = no battles on the way"""
    m = g.r(g.sym["cur_map"])
    for _ in range(400):
        if quiet:
            g.w(g.sym["battlerate"], 0)
        path, last = way(g, goal, beside)
        waited = 0                          # (somebody may stand in the way, and walks on)
        while path is None and len(objects(g)) > 6 and waited < 90:
            g.wait(30)
            waited += 1
            if waited % 6 == 0:             # (in a dead end he cannot leave while one stands there)
                for d in ("left", "up", "right", "down")[waited // 6 % 4:][:1] * 3:
                    g.press(d, hold=4), g.wait(20)
            path, last = way(g, goal, beside)
        longest[0] = max(longest[0], waited / 2)
        if path is None:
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
            if here(g) != ((a[0] + DIRS[d][0]) & 63, (a[1] + DIRS[d][1]) & 63):
                g.wait(10)
                break                       # (a door, or somebody in the way: look again)
            if not beside and i == len(path) - 1:
                return True
        else:
            g.press(last, hold=2), g.wait(20)
            return last
    return False
