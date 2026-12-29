"""The pictures of the 67 monsters that Dawn of Souls adds, as the bestiary draws them, against those of the GBA: the same figure as the
monster whose picture the GBA uses again, and near its colours; those with a picture of their own have its outline.
python3 test/t_pics.py [-v]"""
import colorsys
import math
import struct
from collections import Counter
from common import *
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soc_monsters as M

G = open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
NAME = {l[:3]: l[4:].strip() for l in open(os.path.join(ROOT, "src/gba/names_plain.txt")) if l.strip()}
g = Game(level=50)
S = g.sym
for k in range(25):
    g.w(S["bestiary"] + k, 0xFF)


def tap(*ks):
    for k in ks:
        g.wait(k) if isinstance(k, int) else (g.press(k), g.wait(12))


def screen():
    """the picture box: which points are drawn (a row = a number, a bit for each point), and how often each colour is there"""
    rows, seen = [], Counter()
    for y in range(16, 112):
        v = 0
        for x in range(12):
            t = g.nt[32 * (y >> 3) + 2 + x]
            if not 0x12 <= t < 0x80:                    # (the frame and letters)
                continue
            b = g.chr[16 * t + (y & 7)] | g.chr[16 * t + 8 + (y & 7)]
            for k in range(8):
                if b >> 7 - k & 1:
                    v |= 1 << 8 * x + k
                    seen[g.fb[256 * y + 16 + 8 * x + k] & 63] += 1
        rows.append(v)
    return rows, seen


tap("start", 60, "up", "up", "a", 70, "down", "down", "down", "down", "a", 90, "a", 60)
shots, last = {}, -1
for _ in range(400):
    n = g.r(S["bs_cur"])
    if n == last:
        break
    last = n
    g.wait(10)
    shots[n] = screen()
    g.press("right"), g.wait(14)
check(len(shots) >= 190, "%d pages of the bestiary" % len(shots))
ptr = lambda m: struct.unpack_from("<I", G, M.G_PIC + 12 * m)[0]
base = {}
for m in range(127, -1, -1):
    base[ptr(m)] = m
mask = lambda p: [sum(1 << x for x, c in enumerate(r) if c) for r in p]         # a row = a number, a bit for each point
ones = lambda v: bin(v).count("1")


def covers(a, t, w=96):
    """how much of both outlines is common at the best place, of all that is in the box"""
    best, full = 0, (1 << w) - 1
    wide = max(v.bit_length() for v in t)
    for dy in range(-max(0, len(t) - 60), len(a) - 30, 1):
        rows = [(a[y], t[y - dy] if 0 <= y - dy < len(t) else 0) for y in range(len(a))]
        for dx in range(-max(0, wide - 60), w - 30, 1):
            both = one = 0
            for u, v in rows:
                v = (v << dx if dx >= 0 else v >> -dx) & full
                both += ones(u & v)
                one += ones(u | v)
            best = max(best, both / max(1, one))
    return best


def hue(cs):
    """the colour of a picture as a whole: its place on the circle of colours, and how strong it is (0 = grey, 1)"""
    x = y = t = 0
    for c, n in cs.items():
        h, sat, v = colorsys.rgb_to_hsv(*(k / 255 for k in c))
        x, y, t = x + n * sat * v * math.cos(2 * math.pi * h), y + n * sat * v * math.sin(2 * math.pi * h), t + n * v
    return math.degrees(math.atan2(y, x)), math.hypot(x, y) / max(t, 1)


own = 0
for m in range(128, 195):
    name = NAME["M%02X" % m]
    if not check(m in shots, "%s has a page" % name):
        continue
    a, b = shots[m][0], base.get(ptr(m))
    if b is not None:
        check(a == shots[b][0], "%s: the figure of %s, as on the GBA" % (name, NAME["M%02X" % b]))
    else:
        own += 1
        p = M.picture(G, m)
        high = len(p)
        if high > 112:                                  # (the NES's place for it has 96 rows: made smaller)
            f = high / 96
            p = [[p[int(y * f)][int(x * f)] for x in range(int(len(p[0]) / f))] for y in range(96)]
        r = covers(a, mask(p))
        check(r > (.75 if high > 112 else .9), "%s: a picture of its own, %d%% of its outline is the GBA's%s" % (name, 100 * r, " (%d rows there, made smaller)" % high if high > 112 else ""))
    (h1, s1), (h2, s2) = hue(Counter(tuple(c) for r in M.picture(G, m) for c in r if c)), hue(Counter({M.rgb(k): n for k, n in shots[m][1].items() if k & 15 < 13}))
    off = abs((h1 - h2 + 180) % 360 - 180) * s1                         # (degrees; the greyer the GBA's, the less it counts)
    check(off < 25, "%s: the colour as a whole is %d degrees from the GBA's" % (name, off))
check(own == 17, "%d with a picture of their own" % own)
done()
