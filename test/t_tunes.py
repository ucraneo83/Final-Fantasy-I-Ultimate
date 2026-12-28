"""The songs that only Dawn of Souls has: do they play what tools/tunes.py arranged?  (Which one plays where: t_music.py)
python3 test/t_tunes.py"""
import os
import sys
from soul import *

sys.path.insert(0, os.path.join(ROOT, "tools"))
import notes
import tunes

GBA_ = os.path.expanduser("~/ff1-roms/ff12dos.gba")
MAP_SONGS = {"church": 0x64, "ruined": 0x66, "bridge": 0x68, "restore": 0x6A, "depths": 0x6B}


def fight(f):
    """in battle f of the original"""
    g = Game(level=50, classes="0,0,3,4", spells="all")
    g.battle(f)
    return g


# ---- the arrangement against the GBA itself (test/notes.py)
gba = open(GBA_, "rb").read()
for name, (n, wrong, leaps) in notes.every(gba, os.path.join(ROOT, "src/gba")).items():
    check(n > 30 and not wrong and not leaps, "%s: %d notes sound on the GBA too; wrong: %s, octave leaps: %s" % (name, n, wrong[:4], leaps[:4]))

def lengths(row):
    """how long each note of a row is, in steps"""
    length = 1
    for c in row:
        if c < 0x40:
            yield length
        elif c < 0x80:
            length = c - 0x3F


# ---- the notes: what the registers play, against the arrangement
for k, name in enumerate(tunes.SONGS):
    if PARTS and name not in PARTS:
        continue
    rows, tempo, again = tunes.song(gba, name)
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
    # and again: from the start of the loop, without a gap (or, what plays only once, the music of the map)
    first = sum(length_ for length_ in lengths(rows[0]))
    if again != 0xFF:
        after, wrong = [], []
        for _ in range(500):
            g.step(1)
            step = g.r(0xDB) * 8 + 8 - g.r(0xDA)
            if step < last or after:
                if not after or step != after[-1]:
                    after.append(step)
                    now, at = [g.r(0xC8 + v) for v in range(3)], step - 8 * again + first
                    if at < n and now != [l[at] for l in line[:3]]:
                        wrong.append((step, now, [l[at] for l in line[:3]]))
        check(len(after) > 60 and after[0] == 8 * again and not wrong, "%s: from its end back to beat %d: %d steps, wrong: %s" % (name, again, len(after), wrong[:3]))
    else:
        g.wait(90)
        check(not g.r(S["tune_on"]) and playing(g) and min(playing(g)) < 0x60, "%s: once, then the music of the map" % name)
    seconds = sum(((tempo[i + 1][0] if i + 1 < len(tempo) else 3 * n) - t) / (b / 150) for i, (t, b) in enumerate(tempo)) / 60
    check(steps >= n - 2 and not bad, "%s: %d steps of all voices as arranged, wrong: %s" % (name, steps, bad[:3]))
    check(abs(frames / 60 - seconds) < 1.0, "%s: as long as on the GBA: %.1f and %.1f seconds" % (name, frames / 60, seconds))
done()
