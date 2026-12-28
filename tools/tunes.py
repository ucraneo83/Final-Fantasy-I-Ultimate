"""The music of Dawn of Souls that the NES does not have: Mini Boss Battle, Boss Battle A and B, Last Boss, Church, The Ruined
Castle, Build that Bridge!, Restoration of the Crystals, Into the Depths, arranged for its two square waves, triangle and noise.  Taken from the user's own GBA ROM at build time.
python3 tools/tunes.py <gba rom> <out>
    tunes.bin, tunes.inc.  A row of bytes for each voice: $00-$3F a note (0 = rest, 1 = key 33...; drums: which one) as long as the
    last $40+n said (n + 1 times 3 ticks), $80+n = phrase n, $C0+n = another sound, $E0 = the end of a phrase, $E1 = back to the
    start of the loop (2 bytes: how far back from there)"""
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dos_film import CLOCKS

BAR = 96
LEAD_, SECOND_, BASS_, HORN, PLUCK, ORGAN = range(6)        # sounds
KICK, SNARE, HAT, CRASH, TOM, ROLL = range(1, 7)
# the song; for the melody and the second voice the instruments in the order in which they are taken: in each bar the first one that
# plays (instrument or several that share a line, sound, from bar, to bar, 1 = the lowest of its notes instead of the highest);
# bass: (instrument, from bar, to bar); drums: (instrument, program or None, key or None): which drum
SONGS = (                           # (Inn, Game Over and The Lute are the original's shop music, $52 and Prelude, note for note)
    ("mini", 0xE715D4, ((0, HORN),), ((4, PLUCK, 20, 27), (3, SECOND_), (2, SECOND_)), (6,), {(8, None, 36): SNARE, (8, None, 37): CRASH, (7, None, None): 0}),
    ("boss_a", 0xE723F8, ((2, LEAD_), (5, HORN), (3, LEAD_), (6, HORN)), ((5, HORN), (3, SECOND_), (6, SECOND_), (4, SECOND_)), (9, 10),
     {(0, 124, None): SNARE, (0, 125, None): ROLL, (1, 121, None): CRASH, (1, 122, None): CRASH}),
    ("boss_b", 0xE73B54, ((10, PLUCK, 30, 35), (8, HORN, 17, 19), (5, LEAD_), (4, HORN), (8, HORN)),
     ((7, PLUCK, 30, 35), (4, HORN), (6, SECOND_), (8, SECOND_), (3, SECOND_)), (2, (7, 20, 22), (8, 30, 35)),
     {(1, 124, None): SNARE, (1, 125, None): ROLL, (0, 121, None): CRASH, (0, 122, None): CRASH, (3, 41, None): TOM}),
    ("last", 0xE7522C, ((6, LEAD_), (2, HORN), (5, LEAD_), (3, LEAD_), (4, LEAD_), (8, PLUCK)),
     ((2, HORN), (4, SECOND_), (3, SECOND_), (8, PLUCK), (10, SECOND_), (11, SECOND_), (9, PLUCK)), (9, 1),
     {(0, None, 36): KICK, (0, None, 37): SNARE, (0, None, 38): HAT, (0, None, 39): CRASH, (0, None, 40): CRASH, (0, None, 41): CRASH, (0, None, 42): TOM,
      (0, None, 43): TOM, (0, None, 44): TOM, (0, None, 45): TOM, (0, None, 46): HAT}),
    ("church", 0xE6FCCC, ((0, ORGAN), (1, ORGAN)), ((4, ORGAN),), (2, 3), {}),
    ("ruined", 0xE78258, ((2, HORN), (4, PLUCK)), ((9, PLUCK),), (1, 8), {}),
    ("bridge", 0xE76F40, ((0, HORN), (2, HORN)), ((1, SECOND_),), (3, 5), {}),
    ("restore", 0xE78B68, ((3, PLUCK),), ((1, SECOND_),), (2,), {}),
    ("depths", 0xE7691C, (((0, 1, 2), PLUCK),), (((0, 1, 2), PLUCK, 0, 99, 1),), (3,), {}),
)


# How many half tones a sample of the GBA sounds above its key (measured: how often its wave comes back when key 60 is played), None
# = no tone at all (cymbals and knocks); the ones that are not here sound at their key.  The organ and the horn are not even in C.
SOUNDS = {0xB919CC: 18, 0x91B298: 9, 0x9776A4: 12, 0x8E9450: 12, 0x986B98: 12, 0xC87614: -12, 0xA80D70: -12, 0x8E1D30: -12, 0xC6C844: 12,
          0xE028CC: -12, 0xE0E61C: -12, 0xE1B634: -12, 0xE2843C: -12, 0xE3080C: -12, 0xE35E74: -12, 0xE3CFA8: -12, 0xE41544: -12, 0xE44DF4: -12,
          0x97D6E4: -24, 0x95CAC0: -24, 0xA86FFC: 12, 0x979F08: 24, 0x98DA28: 24, 0x937DBC: 24, 0xC67260: -24, 0x918104: -15,
          0xD979F8: -11, 0xD9C19C: -11, 0xDA04B8: -13, 0xDA4B8C: -13, 0xDAB848: -15,        # (bells of several tones: the highest strong one)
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


def voice(tracks, order, end, low=False, taken=None):
    """one line of notes [(tick, key, length, sound)] out of the instruments, bar by bar; and who plays in each bar"""
    out, used = [], []
    order = [(o + (0, 999, low)[len(o) - 2:]) for o in order]
    notes = {o[0]: sorted(n for i in (o[0] if isinstance(o[0], tuple) else (o[0],)) for n in tracks[i]) for o in order}
    long = None                                                 # (who, until when): a note that lasts into the next bar
    for bar in range((end + BAR - 1) // BAR):
        a, b = bar * BAR, min(end, (bar + 1) * BAR)
        can = [(o, [n for n in notes[o[0]] if a <= n[0] < b]) for o in order if o[2] <= bar < o[3] and not (taken and o[0] in taken[bar] and not o[4])]
        can = [c for c in can if c[1]]
        held = long and long[1] >= a + 24 and not (can and order.index(can[0][0]) <= order.index(long[0]))
        if held:                                                # (the ones behind it in the order wait for its end)
            can = [(o, [n for n in line if n[0] >= long[1] - 3]) for o, line in can]
            can = [c for c in can if c[1]]
        play = [(can[0][0], can[0][1], a)] if can else []
        if can and bar and can[0][0][0] not in used[-1]:        # (it begins within the bar: up to there another one)
            first = can[0][1][0][0]
            more = next((c for c in can[1:] if c[0][0] in used[-1] and c[1][0][0] < first - 12), None)
            if more:
                play.append((more[0], [n for n in more[1] if n[0] < first - 3], a))
        used.append({o[0] for o, _, _ in play} | ({long[0][0]} if held else set()))
        if play:
            o, line, _ = play[0]
            long = o, max(n[0] + n[2] for n in line)
        for o, line, _ in play:
            chords = {}
            for t, k, d, _ in line:
                chords.setdefault(round(t / 3) * 3, []).append((k, d))
            for t, c in sorted(chords.items()):
                if o[4] and not low and len(c) < 2:             # (the lower one of two: not when there is only one)
                    continue
                k, d = min(c) if o[4] else max(c)
                out.append((t, k, d, o[1], o[0]))
    return sorted(out, key=lambda n: n[0]), used


def tokens(line, start, end, drums=False):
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
    for i, (t, k, d, s, *_) in enumerate(line):
        nxt = line[i + 1][0] if i + 1 < len(line) else end
        if t > now:
            put(0, (t - now) // 3)
        stop = nxt if drums or t + d >= nxt - 5 else t + max(3, round(d / 3) * 3)
        if s != sound:
            out.append(0xC0 + s)
            sound = s
        put(k if drums else k - LOW + 1, (stop - t) // 3)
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


def fit(line, up, bars=False):
    """all of it so many half tones higher.  What the NES cannot play then is an octave nearer: the whole phrase, not only that note
    (bars: only the bar, for what accompanies)"""
    out, run = [], []
    for i, n in enumerate(line):
        run.append((n[0], n[1] + up, *n[2:]))
        if i + 1 == len(line) or line[i + 1][4] != n[4] or line[i + 1][0] - n[0] - n[2] >= BAR // 2 or bars and line[i + 1][0] // BAR != n[0] // BAR:
            move = 0
            while max(x[1] for x in run) + move > HIGH:
                move -= 12
            while min(x[1] for x in run) + move < LOW:
                move += 12
            assert max(x[1] for x in run) + move <= HIGH, run
            out += [(x[0], x[1] + move, *x[2:]) for x in run]
            run = []
    return out


def song(g, address, lead, second, bass, drums):
    n = g[address]
    T = [track(g, struct.unpack_from("<I", g, address + 8 + 4 * i)[0] & 0xFFFFFF) for i in range(n)]
    notes, loop, tempo = [t[0] for t in T], T[0][1], T[0][2]
    a, end = loop or (max(n[0] + n[2] for t in notes for n in t) // 24 * 24 + 24,) * 2
    voices = struct.unpack_from("<I", g, address + 4)[0] & 0xFFFFFF
    hear = lambda line, no: [x for x in ([t, sounding(g, voices, p, k), d, p] for t, k, d, p in line if sample(g, voices, p, k) not in no) if x[1] is not None]
    heard, high = [hear(line, ()) for line in notes], [hear(line, DEEP) for line in notes]
    L, used = voice(high, lead, end)
    S, _ = voice(high, second, end, taken=used)
    B, _ = voice(heard, [(k, BASS_) if isinstance(k, int) else (k[0], BASS_, k[1], k[2]) for k in bass], end, low=True)
    # both of the upper voices an octave lower when more than a few notes are too high
    down = 12 if sum(x[1] > HIGH for x in L) * 25 > len(L) else 0
    deep = sorted(x[1] for x in B)[len(B) // 2] < 28 if B else False        # (too low for a small loudspeaker)
    L, S, B = fit(L, -down), fit(S, -down, True), fit(B, 24 if deep else 12)
    D = {}
    for (i, prog, key), what in drums.items():
        for t, k, d, p in notes[i]:
            if what and (prog is None or p == prog) and (key is None or k == key) and t < end:
                q = round(t / 3) * 3
                D[q] = max(D.get(q, 0), what, key=lambda w: (0, 3, 4, 1, 6, 5, 2)[w])
    D = [(t, w, 3, 0) for t, w in sorted(D.items())]
    a = round(a / 3) * 3
    rows = []                                               # each voice: before the loop, the loop
    for v, line in enumerate((L, S, B, D)):
        # (a sound is said again at the start of the loop)
        rows += [tokens(line, 0, a, v == 3) if a else [], tokens(line, a, end, v == 3) if loop else tokens([], 0, 24)]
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
    g, out = open(sys.argv[1], "rb").read(), sys.argv[2]
    data, inc = bytearray(), ["; the tunes (tools/tunes.py)"]
    for name, address, lead, second, bass, drums in SONGS:
        rows, tempo, again = song(g, address, lead, second, bass, drums)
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
