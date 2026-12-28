"""The battle music that Dawn of Souls added: which battle has which tune, and does it play what tools/tunes.py wrote?
python3 test/t_tunes.py"""
import os
import sys
from soul import *

sys.path.insert(0, os.path.join(ROOT, "tools"))
import notes
import tunes

GBA_ = os.path.expanduser("~/ff1-roms/ff12dos.gba")
NAMES_ = "mini", "boss_a", "boss_b", "last"
MAP_SONGS = {"church": 0x64, "ruined": 0x66, "bridge": 0x68, "restore": 0x6A, "depths": 0x6B}


def fight(f):
    """in battle f of the original"""
    g = Game(level=50, classes="0,0,3,4", spells="all")
    g.battle(f)
    return g


def which(g):
    """number of the tune that plays, or None"""
    S = g.sym
    if not g.r(S["tune_on"]):
        return None
    base = g.r16(0xDC)
    return [S["Tune%d" % k] for k in range(4)].index(base)


# ---- which battle
want = {0x73: 1, 0x74: 2, 0x75: 1, 0x76: 2, 0x77: 2, 0x78: 1, 0x79: 2, 0x7A: 1, 0x7B: 3, 0x7C: 0, 0x7D: 0, 0x7E: None, 0x7F: 0, 0x00: None, 0x30: None}
for f, k in want.items():
    g = fight(f)
    g.wait(120)
    check(which(g) == k and (k is None) == (g.r(g.sym["tune_on"]) == 0), "battle %02X: %s" % (f, NAMES_[k] if k is not None else "the old music"))

# ---- the arrangement against the GBA itself (test/notes.py)
gba = open(GBA_, "rb").read()
for name, (n, wrong, leaps) in notes.every(gba, os.path.join(ROOT, "src/gba")).items():
    check(n > 30 and not wrong and not leaps, "%s: %d notes sound on the GBA too; wrong: %s, octave leaps: %s" % (name, n, wrong[:4], leaps[:4]))

# ---- the notes: what the registers play, against the arrangement
for k, (name, address, lead, second, bass, drums) in enumerate(tunes.SONGS):
    rows, tempo, again = tunes.song(gba, address, lead, second, bass, drums)
    if k < 4:
        g = fight({0: 0x7F, 1: 0x73, 2: 0x74, 3: 0x7B}[k])
        S = g.sym
    else:                                               # the others on a map, by their number
        g = Game(level=50, classes="0,0,3,4")
        S = g.sym
        g.warp(1), g.wait(200)
        g.w(S["music_track"], MAP_SONGS[name])
    for _ in range(600):
        if g.r(S["tune_on"]):
            break
        g.step(1)
    # expected: for every step (3 ticks) the note of each voice
    line = []
    for v in range(4):
        out, length, note = [], 1, 0
        for c in rows[2 * v] + rows[2 * v + 1]:
            if c < 0x40:
                note = note if c == 0x3F else c
                out += [note] * length
            elif c < 0x80:
                length = c - 0x3F
        line.append(out)
    n, seen, bad, frames = min(map(len, line)), [[] for _ in range(4)], [], 0
    steps = 0
    last = None
    while steps < n - 2 and frames < 4200:
        g.step(1)
        frames += 1
        bar = g.r(0xDB)
        step = (bar * 8 + 8 - g.r(0xDA)) if bar != 0xFF else -1
        if step != last and step >= 0:
            now = [g.r(0xC8 + v) for v in range(4)]
            if step < n and now != [l[step] for l in line]:
                bad.append((step, now, [l[step] for l in line]))
            steps, last = max(steps, step), step
        if frames % 60 == 0:                            # (nobody dies meanwhile)
            for c in range(4):
                g.w16(0x610A + 64 * c, 400)
    seconds = sum(((tempo[i + 1][0] if i + 1 < len(tempo) else 3 * n) - t) / (b / 150) for i, (t, b) in enumerate(tempo)) / 60
    check(steps >= n - 2 and not bad, "%s: %d steps of all voices as arranged, wrong: %s" % (name, steps, bad[:3]))
    check(abs(frames / 60 - seconds) < 1.0, "%s: as long as on the GBA: %.1f and %.1f seconds" % (name, frames / 60, seconds))
done()
