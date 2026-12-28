"""The music of Dawn of Souls that the NES does not have: Mini Boss Battle, Boss Battle A and B, Last Boss, Church, The Ruined
Castle, Build that Bridge!, Restoration of the Crystals, Into the Depths.  Arranged by hand, section by section, for the voices of the
original game's own songs, so that they sound like them: a 25% square wave, a 12.5% one, the triangle; its curves of loudness; no drums.
Taken from the user's own ROMs at build time.
python3 tools/tunes.py <nes rom> <gba rom> <out>
    tune_*.bin, tune_curves.bin.  A row of bytes for each voice: $00-$3E a note (0 = rest, 1 = key 33...), $3F = the same goes on, as long
    as the last $40+n said (n + 1 times 3 ticks), $80+n = phrase n, $C0+n = curve n (CURVES), $E0 = the end of a phrase, $E1 = back to
    the start of the loop (2 bytes: how far back from there)"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dos_film import CLOCKS

BAR = 96
# The original's curves: (number of its pattern, eighths of a step in a frame); which one a note has goes by how long it lasts, as in the
# song of the original that is nearest: (up to so many frames, curve), for the tune and for the second voice
PATTERNS = (0, 1, 2, 10, 11, 12, 14)
CURVES = ((0, 24), (0, 8), (1, 24), (1, 8), (2, 32), (2, 24), (2, 8), (10, 12), (11, 48), (12, 16), (14, 12), (14, 8))
curve = lambda pattern, speed: CURVES.index((pattern, speed))
BATTLE = ((11, curve(0, 24)), (34, curve(0, 8)), (999, curve(14, 8))), ((8, curve(11, 48)), (14, curve(1, 24)), (34, curve(12, 16)), (999, curve(14, 8)))
TEMPLE = ((999, curve(14, 8)),), ((999, curve(14, 8)),)
CASTLE = ((20, curve(1, 8)), (999, curve(14, 8))), ((999, curve(2, 32)),)
PROLOGUE = ((16, curve(1, 8)), (999, curve(14, 12))), ((999, curve(10, 12)),)
PRELUDE = ((999, curve(0, 24)),), ((999, curve(2, 24)),)
SLOWLY = ((999, curve(0, 8)),), ((999, curve(2, 8)),)

# Who has the tune, who answers, who is the bass: each voice is a list of sections
#   (from: bar, tick), (to: bar, tick), instrument, half tones up, options
# instrument: a number; (a, b) = they share a line; [a, b] = b only where a is silent.  Of a chord the highest note is taken; "low" = the
# lowest, if there is another one; "bottom" = the lowest; ("min", k) = nothing below key k
E = (99, 0)
SONGS = {                           # (Inn, Game Over and The Lute are the original's shop music, $52 and Prelude, note for note)
    "mini": (0xE715D4, BATTLE,
             [((0, 0), (6, 45), 0, 0), ((6, 45), (19, 45), 2, 0), ((19, 45), (20, 22), 3, 0), ((20, 22), (23, 24), 2, 0), ((23, 24), E, 0, 12)],
             [((0, 0), (3, 0), 2, 0), ((3, 0), (3, 24), 3, 0), ((3, 24), (6, 20), 2, 0), ((6, 20), (10, 46), 3, 0),
              ((10, 46), (19, 45), 0, 0),       # (the horns answer the strings)
              ((19, 45), (20, 22), 2, -12), ((20, 22), (23, 24), [3, 9], 0), ((23, 24), E, 4, -12)],
             [((0, 0), E, 6, 0)]),
    "boss_a": (0xE723F8, BATTLE,
               [((0, 0), (24, 95), 2, 0), ((24, 95), (33, 82), 5, 0), ((33, 82), E, 2, 0)],
               [((0, 0), (12, 48), 5, 0), ((12, 48), (14, 0), 3, 0), ((14, 0), (21, 0), 5, 0), ((22, 95), (24, 95), 3, 0), ((24, 95), (33, 82), 6, 0),
                ((33, 82), E, 3, 0)],
               [((0, 0), E, 9, 12)]),
    "boss_b": (0xE73B54, BATTLE,
               [((0, 0), (3, 12), 4, 0), ((3, 12), (3, 95), 5, 0), ((3, 95), (8, 78), 4, 0), ((8, 78), (16, 12), 5, 0), ((16, 12), (19, 58), 8, 0),
                ((19, 58), (30, 11), 4, 0), ((30, 11), (33, 95), 11, 0), ((33, 95), E, 4, 0)],
               [((0, 0), (7, 58), 6, 0), ((7, 58), (7, 95), 5, 0), ((8, 10), (9, 58), 6, 0), ((9, 58), (14, 10), 8, 0), ((14, 10), (19, 58), 6, 0),
                ((19, 58), (29, 36), 8, 0), ((29, 36), (30, 11), 5, 0), ((30, 11), E, 10, 0)],
               [((0, 0), (20, 0), 2, 12), ((20, 0), (22, 12), 7, 12), ((22, 12), (30, 12), 2, 12), ((30, 12), (34, 12), 8, 12)]),
    "last": (0xE7522C, BATTLE,
             [((0, 0), (3, 70), 6, 0, ("min", 57)), ((3, 70), (3, 84), 2, 0), ((3, 84), (6, 71), 11, 0), ((6, 71), (9, 72), 3, 0), ((9, 72), (15, 70), 2, 0),
              ((15, 70), (20, 24), 3, 0), ((20, 24), (20, 72), 8, 0), ((20, 72), (24, 24), 3, 0), ((24, 24), (28, 0), 5, 12), ((28, 0), (32, 24), 2, 0),
              ((32, 24), (35, 70), 6, 12), ((35, 70), (36, 22), 2, 0), ((36, 22), E, 11, 0)],
             [((0, 0), (3, 70), 5, 0), ((3, 70), (6, 71), 4, 0), ((6, 71), (9, 72), 11, -12), ((9, 72), (15, 70), 8, 0), ((15, 70), (24, 24), 4, 0),
              ((24, 24), (28, 0), 3, 0), ((28, 0), (30, 20), 4, 0), ((30, 20), (35, 70), 3, 0), ((35, 70), (38, 0), 4, 0, "low"), ((38, 0), E, 2, 0)],
             [((0, 0), E, 9, 12)]),
    "church": (0xE6FCCC, TEMPLE, [((0, 0), E, (0, 1), 0)], [((0, 0), E, 4, 0)], [((0, 0), (17, 0), 3, 0), ((17, 0), E, 3, 12)]),
    "ruined": (0xE78258, CASTLE,
               [((0, 0), (8, 0), [5, 4], 0, "bottom", ("min", 60)), ((8, 0), (24, 0), 2, 0), ((24, 0), E, [5, 4], 0, "bottom", ("min", 60))],
               [((0, 0), E, 9, 12)], [((0, 0), E, 1, 24)]),
    "bridge": (0xE76F40, PROLOGUE,
               [((0, 0), (3, 22), 0, -12), ((3, 22), (4, 4), 2, 0), ((4, 4), E, 0, -12)],
               [((0, 0), (1, 52), 1, 0), ((1, 52), (2, 4), 2, 0), ((2, 4), E, 1, 0)], [((0, 0), E, 10, 0)]),
    "restore": (0xE78B68, PRELUDE,              # (the second voice is the harp again, a little later, as in the Prelude)
                [((0, 0), (4, 0), 3, 0), ((4, 0), E, 1, 0)], [((0, 0), (4, 0), 5, 0), ((4, 0), E, 2, 0)], [((0, 0), (4, 0), 2, 0), ((4, 0), E, 3, 0)]),
    "depths": (0xE7691C, SLOWLY, [((0, 0), E, (0, 1, 2), 0)], [((0, 0), E, (0, 1, 2), 0, "low")], [((0, 0), E, 3, 12)]),
}


# How many half tones a sample of the GBA sounds above its key (measured: how often its wave comes back when key 60 is played), None
# = no tone at all (cymbals and knocks); the ones that are not here sound at their key.  The organ and the horn are not even in C.
SOUNDS = {0xB919CC: 18, 0x91B298: 9, 0x9776A4: 12, 0x8E9450: 12, 0x986B98: 12, 0xC87614: -12, 0xA80D70: -12, 0x8E1D30: -12, 0xC6C844: 12,
          0xE028CC: -12, 0xE0E61C: -12, 0xE1B634: -12, 0xE2843C: -12, 0xE3080C: -12, 0xE35E74: -12, 0xE3CFA8: -12, 0xE41544: -12, 0xE44DF4: -12,
          0x97D6E4: -24, 0x95CAC0: -24, 0xA86FFC: 12, 0x979F08: 12, 0x98DA28: 24, 0x937DBC: 24, 0xC67260: -24, 0x918104: -15,
          0xD979F8: -18, 0xD9C19C: -18, 0xDA04B8: -25, 0xDA4B8C: -25, 0xDAB848: -27, 0xC860F4: -12,      # (harp chords: their root)
          0xC70F50: None, 0xD3FD64: None, 0xD4DEA8: None, 0xD45854: None,
          0xDD6890: None, 0xDD6F38: None, 0xDD5DD4: None}
DEEP = {0xC860F4}                   # a drum that is tuned: it can be the bass, but no melody
LOW, HIGH = 33, 94                  # the keys of the numbers 1 and $3E (the triangle sounds an octave lower than its number)


def sample(g, voices, program, key):
    """where the sample is that is played for this key"""
    word = lambda a: struct.unpack_from("<I", g, a)[0]
    a = voices + 12 * program
    if g[a] == 0x40:
        a = (word(a + 4) & 0xFFFFFF) + 12 * g[(word(a + 8) & 0xFFFFFF) + key]
    return word(a + 4) & 0xFFFFFF if g[a] & 7 == 0 else None


def sounding(g, voices, program, key):
    """the key that is heard, or None"""
    word = lambda a: struct.unpack_from("<I", g, a)[0]
    a = voices + 12 * program
    if g[a] == 0x40:                    # (another sample for each range of keys)
        a = (word(a + 4) & 0xFFFFFF) + 12 * g[(word(a + 8) & 0xFFFFFF) + key]
    elif g[a] == 0x80:                  # (drums)
        return None
    if g[a] & 7 in (1, 2):
        return key
    if g[a] & 7 == 3:                   # (the wave channel: an octave lower)
        return key - 12
    if g[a] & 7 == 4:
        return None
    up = SOUNDS.get(word(a + 4) & 0xFFFFFF, 0)
    return None if up is None else key + up


def track(g, p):
    """an instrument: notes [tick, key, length, program], the loop (from, to), [(tick, beats per minute)]"""
    t, notes, tempo, back, run, key, tied, at, prog, bends, wide = 0, [], [], [], 0, 60, {}, {}, 0, [(0, 0)], 2
    while True:
        at.setdefault(p, t)
        c = g[p]
        if c < 0x80:
            c = run
        else:
            p += 1
            run = c if c >= 0xBD else run
        if c <= 0xB0:
            t += CLOCKS[c - 0x80]
        elif c == 0xB1:
            return bent(notes, bends), None, tempo
        elif c == 0xB2:
            return bent(notes, bends), (at[struct.unpack_from("<I", g, p)[0] & 0xFFFFFF], t), tempo
        elif c == 0xB3:
            back.append(p + 4)
            p = struct.unpack_from("<I", g, p)[0] & 0xFFFFFF
        elif c == 0xB4:
            p = back.pop() if back else p
        elif c == 0xCE:
            if g[p] < 0x80:
                key, p = g[p], p + 1
            if key in tied:
                notes[tied.pop(key)][2] += t
        elif c >= 0xCF:
            more = []
            while g[p] < 0x80 and len(more) < 3:
                more.append(g[p])
                p += 1
            key = more[0] if more else key
            n = 0 if c == 0xCF else CLOCKS[c - 0xCF] + (more[2] if len(more) > 2 else 0)
            if c == 0xCF:
                tied[key], n = len(notes), -t
            notes.append([t, key, n, prog])
        else:
            if c == 0xBB:
                tempo.append((t, g[p] * 2))
            elif c == 0xBD:
                prog = g[p]
            elif c == 0xC1:
                wide = g[p]
            elif c == 0xC0:
                bends.append((t, round((g[p] - 64) * wide / 64)))
            p += 1


def bent(notes, bends):
    """a note that slides becomes one note for each half tone on its way (what is shorter than 6 ticks belongs to the next)"""
    out = []
    for t, k, d, p in notes:
        cut = [(t, [b for q, b in bends if q <= t][-1])] + [(q, b) for q, b in bends if t < q < t + d]
        cut = [c for c, n in zip(cut, cut[1:] + [(t + d, 0)]) if n[0] - c[0] >= 6 or n[0] == t + d]
        cut = [c for i, c in enumerate(cut) if not i or c[1] != cut[i - 1][1]] or [(t, 0)]
        cut[0] = t, cut[0][1]
        out += [[q, k + b, n - q, p] for (q, b), n in zip(cut, [c[0] for c in cut[1:]] + [t + d])]
    return out


grid = lambda t: int(round(t / 3)) * 3


def single(notes, low):
    """what an instrument plays as one line: of a chord one note, a short gap before the next one closes"""
    chords = {}
    for t, k, d in notes:
        chords.setdefault(grid(t), []).append((k, d))
    out = [[t, *(min(c) if low else max(c))] for t, c in sorted(chords.items())]
    for a, b in zip(out, out[1:]):
        if a[0] + a[2] >= b[0] - 5:
            a[2] = b[0] - a[0]
    return [(t, k, max(6 if d > 3 else 3, grid(d))) for t, k, d in out]


def voice(parts, plan, end):
    """one voice, [(tick, key, length)], out of its sections"""
    out = []
    for start, stop, who, up, *options in plan:
        a, b = start[0] * BAR + start[1], min(end, stop[0] * BAR + stop[1])
        low, least = "low" in options, next((o[1] for o in options if o[0] == "min"), 0)
        line = []
        for nth, one in enumerate(who if isinstance(who, list) else [who]):
            notes = [n for i in (one if isinstance(one, tuple) else (one,)) for n in parts[i] if a <= n[0] < b and n[1] >= least]
            more = single(notes, low or "bottom" in options)
            if low:                                             # (what the upper voice has not)
                more = [n for n in more if n[1] < max([k for t, k, d in notes if grid(t) == n[0]] + [0]) or n[1] < 72]
            line += [n for n in more if not nth or not any(x[0] < n[0] + n[2] - 3 and n[0] < x[0] + x[2] + 9 for x in line)]
        out += [(t, k + up, min(d, grid(b) - t)) for t, k, d in line if grid(b) > t]
    out = sorted(out, key=lambda n: n[0])
    return [(t, k, d) for t, k, d in ((n[0], n[1], min(n[2], m[0] - n[0])) for n, m in zip(out, out[1:] + [(end + BAR,)])) if d > 0]


def shaped(line, curves, end, tempo):
    """[(tick, key, length, curve)]"""
    out = []
    for i, (t, k, d) in enumerate(line):
        frames = (min(t + d, line[i + 1][0] if i + 1 < len(line) else end) - t) * 150 / [b for q, b in tempo if q <= t][-1]
        out.append((t, k, d, next(c for most, c in curves if frames <= most)))
    return out


def tokens(line, start, end):
    """the line as bytes, from start on; end = where the loop goes back"""
    out, now, length, sound = [], start, None, None

    def put(what, n):
        nonlocal length
        while n > 0:
            m = min(n, 64)
            if m != length:
                out.append(0x40 + m - 1)
                length = m
            out.append(what)
            n -= m
            what = what if not what else 0x3F          # ($3F: the same goes on)
    line = [x for x in line if start <= x[0] < end]
    for i, (t, k, d, s) in enumerate(line):
        nxt = line[i + 1][0] if i + 1 < len(line) else end
        if t > now:
            put(0, (t - now) // 3)
        stop = nxt if t + d >= nxt - 5 else t + max(3, round(d / 3) * 3)
        if s is not None and s != sound:
            out.append(0xC0 + s)
            sound = s
        put(k - LOW + 1, (stop - t) // 3)
        now = stop
    if now < end:
        put(0, (end - now) // 3)
    return out


def phrases(rows, most=64):
    """what comes more than once in the rows of all voices becomes a phrase of its own (longest gain first)"""
    table = []
    while len(table) < most:
        seen = {}
        for r, row in enumerate(rows):
            for n in range(4, 49):
                for i in range(len(row) - n + 1):
                    s = tuple(row[i:i + n])
                    if any(x >= 0x80 and x < 0xC0 for x in s):
                        continue
                    seen.setdefault(s, []).append((r, i))
        best = None
        for s, at in seen.items():
            if len(at) < 2:
                continue
            count, last = 0, (-1, 0)
            for r, i in at:
                if r != last[0] or i >= last[1]:
                    count, last = count + 1, (r, i + len(s))
            gain = (len(s) - 1) * count - len(s) - 3
            if gain > 2 and (best is None or gain > best[0]):
                best = gain, s
        if best is None:
            break
        s, code = best[1], 0x80 + len(table)
        table.append(s)
        for row in rows:
            i = 0
            while i <= len(row) - len(s):
                if tuple(row[i:i + len(s)]) == s:
                    row[i:i + len(s)] = [code]
                i += 1
    return table


def arrange(g, name):
    """the three voices of a song [(tick, key, length)], its loop, its speed, its end"""
    address, _, lead, second, bass = SONGS[name]
    T = [track(g, struct.unpack_from("<I", g, address + 8 + 4 * i)[0] & 0xFFFFFF) for i in range(g[address])]
    loop, tempo = T[0][1], T[0][2]
    end = loop[1] if loop else max(n[0] + n[2] for t in T for n in t[0]) // 24 * 24 + 24
    voices = struct.unpack_from("<I", g, address + 4)[0] & 0xFFFFFF
    all_ = [sorted((t, k, d, s) for t, k, d, s in ((t, sounding(g, voices, p, k), d, sample(g, voices, p, k)) for t, k, d, p in x[0]) if t < end and k is not None) for x in T]
    parts, deep = [[n[:3] for n in x if n[3] not in DEEP] for x in all_], [[n[:3] for n in x] for x in all_]
    # (the triangle sounds an octave lower than its number)
    lines = voice(parts, lead, end), voice(parts, second, end), [(t, k + 12, d) for t, k, d in voice(deep, bass, end)]
    for line in lines:
        assert all(LOW <= n[1] <= HIGH for n in line), (name, [n for n in line if not LOW <= n[1] <= HIGH][:4])
    return lines, loop, tempo, end


def song(g, name):
    lines, loop, tempo, end = arrange(g, name)
    curves = SONGS[name][1]
    a = grid(loop[0]) if loop else end
    rows = []                                               # each voice: before the loop, the loop; the fourth only counts
    for line in (shaped(lines[0], curves[0], end, tempo), shaped(lines[1], curves[1], end, tempo), [(*n, None) for n in lines[2]], []):
        # (a curve is said again at the start of the loop)
        rows += [tokens(line, 0, a) if a else [], tokens(line, a, end) if loop else tokens([], 0, 24)]
    return rows, tempo, a // 24 if loop else 0xFF           # ($FF: once, then the music of the map again)


def beats(tempo):
    """[(beat, its speed)]: where it changes within a beat, the beat takes as long as on the GBA"""
    at = lambda t: [b for q, b in tempo if q <= t][-1]
    out = []
    for beat in sorted({t // 24 + k for t, _ in tempo for k in (0, 1)}):
        cut = [24 * beat] + [t for t, _ in tempo if 24 * beat < t < 24 * beat + 24] + [24 * beat + 24]
        v = 24 / sum((y - x) / at(x) for x, y in zip(cut, cut[1:]))
        if not out or abs(out[-1][1] - v) > .01:
            out.append((beat, v))
    return out


def main():
    nes, g, out = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read(), sys.argv[3]
    curves = nes[0x373D9:][:512]                            # (its 16 patterns of 32 steps, bank $0D)
    assert max(curves) == 15 and curves[0] == 15 and curves[31] == 0
    open(os.path.join(out, "tune_curves.bin"), "wb").write(b"".join(curves[32 * k:32 * k + 32] for k in PATTERNS) + bytes(32 * PATTERNS.index(k) for k, _ in CURVES)
                                                           + bytes(v for _, v in CURVES))
    data, inc = bytearray(), ["; the tunes (tools/tunes.py)"]
    for name in SONGS:
        rows, tempo, again = song(g, name)
        tempo = beats(tempo)
        before = sum(map(len, rows))
        table = phrases(rows)
        at, starts, ptr = len(data), [], []
        body = bytearray()
        for v in range(4):
            starts.append(len(body))
            body += bytes(rows[2 * v])
            loop = len(body)
            body += bytes(rows[2 * v + 1])
            body += b"\xe1" + struct.pack("<H", len(body) - loop)
        for s in table:
            ptr.append(len(body))
            body += bytes(s) + b"\xe0"
        head = 8 + 2 * len(ptr) + 2 + 3 * len(tempo) + 1
        blob = b"".join(struct.pack("<H", head + x) for x in starts) + bytes([len(ptr), again]) + b"".join(struct.pack("<H", head + x) for x in ptr)
        # speed: ticks in a frame * 256, and from which beat on
        blob += b"".join(struct.pack("<BH", t, round(b / 150 * 256)) for t, b in tempo) + b"\xff"
        assert len(blob) == head
        blob += body
        inc.append("TUNE_%s = %d    ; %d bytes (%d before the phrases), %d phrases" % (name.upper(), at, len(blob), before, len(table)))
        open(os.path.join(out, "tune_%s.bin" % name), "wb").write(blob)
        data += blob
        print("tune %s: %d bytes, %d phrases, %d before; tempo %s" % (name, len(blob), len(table), before, tempo))
    open(os.path.join(out, "tunes.inc"), "w").write("\n".join(inc) + "\n")


if __name__ == "__main__":
    main()
