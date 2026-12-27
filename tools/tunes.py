"""The music of Dawn of Souls that the NES does not have: Mini Boss Battle, Boss Battle A and B, Last Boss, Church, Inn, The Ruined
Castle, Game Over, arranged for its two square waves, triangle and noise.  Taken from the user's own GBA ROM at build time.
python3 tools/tunes.py <gba rom> <out>
    tunes.bin, tunes.inc.  A row of bytes for each voice: $00-$3F a note (0 = rest, 1 = key 28...; drums: which one) as long as the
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
# plays (which of its notes at the same time, sound); bass; drums: (instrument, program or None, key or None): which drum
SONGS = (
    ("mini", 0xE715D4, ((3, HORN), (2, HORN)), ((0, SECOND_), (9, SECOND_)), (6,), {(8, None, 36): SNARE, (8, None, 37): CRASH, (7, None, None): 0}),
    ("boss_a", 0xE723F8, ((2, LEAD_), (5, HORN), (3, LEAD_), (6, HORN)), ((5, HORN), (3, SECOND_), (6, SECOND_), (4, SECOND_)), (9, 10),
     {(0, 124, None): SNARE, (0, 125, None): ROLL, (1, 121, None): CRASH, (1, 122, None): CRASH}),
    ("boss_b", 0xE73B54, ((5, LEAD_), (4, HORN), (8, HORN), (7, HORN)), ((4, HORN), (6, SECOND_), (8, SECOND_), (3, SECOND_)), (2, 7, 11),
     {(1, 124, None): SNARE, (1, 125, None): ROLL, (0, 121, None): CRASH, (0, 122, None): CRASH, (3, 41, None): TOM}),
    ("last", 0xE7522C, ((5, LEAD_), (3, LEAD_), (4, LEAD_), (2, HORN), (8, PLUCK)), ((4, SECOND_), (8, PLUCK), (10, SECOND_), (11, SECOND_), (9, PLUCK)), (1, 9),
     {(0, None, 36): KICK, (0, None, 37): SNARE, (0, None, 38): HAT, (0, None, 39): CRASH, (0, None, 40): CRASH, (0, None, 41): CRASH, (0, None, 42): TOM,
      (0, None, 43): TOM, (0, None, 44): TOM, (0, None, 45): TOM, (0, None, 46): HAT}),
    ("church", 0xE6FCCC, ((0, ORGAN), (1, ORGAN)), ((4, ORGAN), (5, ORGAN)), (2, 3), {}),
    ("inn", 0xE62C5C, ((4, HORN), (3, SECOND_)), ((3, SECOND_), (2, SECOND_)), (6, 0), {}),
    ("ruined", 0xE78258, ((2, HORN), (4, PLUCK)), ((9, PLUCK),), (1, 8), {}),
    ("bridge", 0xE76F40, ((0, HORN), (2, HORN)), ((1, SECOND_),), (3, 5), {}),
    ("lute", 0xE76380, ((0, PLUCK),), ((2, PLUCK), (5, PLUCK)), (1,), {}),
    ("restore", 0xE78B68, ((3, PLUCK),), ((4, SECOND_), (1, SECOND_)), (2,), {}),
    ("depths", 0xE7691C, ((0, PLUCK), (2, PLUCK), (7, PLUCK), (6, PLUCK)), ((7, PLUCK), (6, PLUCK), (1, PLUCK), (4, SECOND_)), (3, 1), {}),
    ("over", 0xE6F508, ((0, HORN),), ((4, SECOND_), (2, SECOND_)), (5, 7), {}),
)


def track(g, p):
    """an instrument: notes [tick, key, length, program], the loop (from, to), [(tick, beats per minute)]"""
    t, notes, tempo, back, run, key, tied, at, prog = 0, [], [], [], 0, 60, {}, {}, 0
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
            return notes, None, tempo
        elif c == 0xB2:
            return notes, (at[struct.unpack_from("<I", g, p)[0] & 0xFFFFFF], t), tempo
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
            p += 1


def voice(tracks, order, end, low=False, taken=None):
    """one line of notes [(tick, key, length, sound)] out of the instruments, bar by bar"""
    out, used = [], []
    for bar in range((end + BAR - 1) // BAR):
        a, b = bar * BAR, min(end, (bar + 1) * BAR)
        pick = next((o for o in order if (not taken or taken[bar] != o[0]) and any(a <= n[0] < b for n in tracks[o[0]])), None)
        used.append(pick and pick[0])
        if pick:
            chords = {}
            for t, k, d, _ in tracks[pick[0]]:
                if a <= t < b:
                    chords.setdefault(round(t / 3) * 3, []).append((k, d))
            for t, c in sorted(chords.items()):
                k, d = min(c) if low else max(c)
                out.append((t, k, d, pick[1]))
    return out, used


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
    for i, (t, k, d, s) in enumerate(line):
        nxt = line[i + 1][0] if i + 1 < len(line) else end
        if t > now:
            put(0, (t - now) // 3)
        stop = nxt if drums or t + d >= nxt - 5 else t + max(3, round(d / 3) * 3)
        if s != sound:
            out.append(0xC0 + s)
            sound = s
        put(k if drums else min(max(k - 27, 1), 0x3E), (stop - t) // 3)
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


def song(g, address, lead, second, bass, drums):
    n = g[address]
    T = [track(g, struct.unpack_from("<I", g, address + 8 + 4 * i)[0] & 0xFFFFFF) for i in range(n)]
    notes, loop, tempo = [t[0] for t in T], T[0][1], T[0][2]
    a, end = loop or (max(n[0] + n[2] for t in notes for n in t) // 24 * 24 + 24,) * 2
    L, used = voice(notes, lead, end)
    S, _ = voice(notes, second, end, taken=used)
    B, _ = voice(notes, [(k, BASS_) for k in bass], end, low=True)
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


def main():
    g, out = open(sys.argv[1], "rb").read(), sys.argv[2]
    data, inc = bytearray(), ["; the tunes (tools/tunes.py)"]
    for name, address, lead, second, bass, drums in SONGS:
        rows, tempo, again = song(g, address, lead, second, bass, drums)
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
        blob += b"".join(struct.pack("<BH", t // 24, round(b / 150 * 256)) for t, b in tempo) + b"\xff"
        assert len(blob) == head
        blob += body
        inc.append("TUNE_%s = %d    ; %d bytes (%d before the phrases), %d phrases" % (name.upper(), at, len(blob), before, len(table)))
        open(os.path.join(out, "tune_%s.bin" % name), "wb").write(blob)
        data += blob
        print("tune %s: %d bytes, %d phrases, %d before; tempo %s" % (name, len(blob), len(table), before, tempo))
    open(os.path.join(out, "tunes.inc"), "w").write("\n".join(inc) + "\n")


if __name__ == "__main__":
    main()
