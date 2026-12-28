"""The added music against the user's Dawn of Souls ROM, without trusting the table of tools/tunes.py: the pitch of each sample is measured
from its own wave, and every note of the finished tunes (as the player reads them) must sound on the GBA at that moment, for as long, and
must not leap an octave of its own.   python3 test/notes.py [folder of the tune_*.bin]"""
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import tunes

# several tones at once, or too short for the measurement: the strong ones of their spectrum (half tones above the key)
SPECTRUM = {0xCBD760: (0,), 0xD9C19C: (-18,), 0xD979F8: (-18,), 0xDA04B8: (-25, -13), 0xDA4B8C: (-25, -13), 0xDAB848: (-27, -15),
            0x98DA28: (24,), 0x937DBC: (24.2,), 0xC67260: (-24,), 0xC860F4: (-12,), 0xD2B7E8: (0,), 0xD2C528: (0,), 0xD2D628: (0,), 0xD2DE0C: (0,),
            0xD2E408: (0,), 0xD34448: (0,), 0x97D6E4: (-24,)}
KEYS = "C C#D D#E F F#G G#A A#B "


def name(k):
    k = int(round(k))
    return KEYS[2 * (k % 12):][:2].strip() + str(k // 12 - 1)


def measured(g, w, memo={}):
    """how many half tones above its key the sample sounds: how often its wave comes back; () = no clear tone"""
    if w in SPECTRUM:
        return SPECTRUM[w]
    if w not in memo:
        rate, start, n = (struct.unpack_from("<I", g, w + 4 * k)[0] for k in (1, 2, 3))
        rate /= 1024
        d = np.frombuffer(g[w + 16:w + 16 + n], "i1").astype(float)
        if struct.unpack_from("<H", g, w + 2)[0] & 0x4000 and n - start > 16:
            d = np.concatenate([d] + [d[start:]] * int(np.ceil(rate / (n - start)) + 1))
        found, N = [], int(.12 * rate) if rate > 6000 else 1500
        for a in (.05, .15, .3, .5, .8):
            x = d[int(a * rate):][:2 * N]
            if len(x) < N or abs(x).max() < 2:
                continue
            x, m = x - x.mean(), len(x)
            c = np.fft.irfft(abs(np.fft.rfft(x, 4 * m)) ** 2)[:m]
            c = c / c[0] / (1 - np.arange(m) / m)
            low = max(3, int(rate / 3000))
            q = c[low:min(int(rate / 28), m * 2 // 3)]
            top = [i for i in range(1, len(q) - 1) if q[i] >= q[i - 1] and q[i] > q[i + 1]]
            if top:
                i = next(i for i in top if q[i] > .92 * max(q[k] for k in top))
                if q[i] > .85:
                    p = low + i + .5 * (q[i - 1] - q[i + 1]) / (q[i - 1] - 2 * q[i] + q[i + 1])
                    found.append(12 * np.log2(rate / p / 261.626))
        memo[w] = (float(np.median(found)),) if found else ()
    return memo[w]


def heard(g, address):
    """everything with a tone that the GBA plays: (from, to, key, instrument)"""
    word = lambda a: struct.unpack_from("<I", g, a)[0]
    voices, out = word(address + 4) & 0xFFFFFF, []
    for i in range(g[address]):
        for t, k, d, p in tunes.track(g, word(address + 8 + 4 * i) & 0xFFFFFF)[0]:
            a = voices + 12 * p
            if g[a] == 0x80:
                continue
            if g[a] == 0x40:
                a = (word(a + 4) & 0xFFFFFF) + 12 * g[(word(a + 8) & 0xFFFFFF) + min(k, 127)]
            kind = g[a] & 7
            up = (0,) if kind in (1, 2) else (-12,) if kind == 3 else () if kind == 4 else measured(g, word(a + 4) & 0xFFFFFF)
            out += [(t, t + d, k + u, i) for u in up]
    return out


def played(b):
    """what the player reads out of a tune: [tick, key, length] of the square waves and the triangle, once through"""
    phrase, out = [struct.unpack_from("<H", b, 10 + 2 * i)[0] for i in range(b[8])], []
    for v in range(3):
        p, t, length, line, back = struct.unpack_from("<H", b, 2 * v)[0], 0, 0, [], None
        while b[p] != 0xE1:
            c, p = b[p], p + 1
            if c == 0xE0:
                p = back
            elif 0x80 <= c < 0xC0:
                back, p = p, phrase[c & 63]
            elif 0x40 <= c < 0x80:
                length = 3 * (c - 0x3F)
            elif c < 0x40:
                if c == 0x3F:
                    line[-1][2] += length
                elif c:
                    line.append([t, c + tunes.LOW - 1 - (12 if v == 2 else 0), length])
                t += length
        out.append(line)
    return out


def compare(g, address, blob, passed=((), (), ())):
    """(how many notes, [wrong ones], [octave leaps that the GBA does not have])
    passed: where each voice goes over to another instrument (there it may leap)"""
    G, n, wrong, leaps = heard(g, address), 0, [], []
    off = lambda k, q: abs((k - q + 6) % 12 - 6)
    for v, line in enumerate(played(blob)):
        last = None
        for t, k, d in line:
            n += 1
            near = [(abs(a - t) > 4, abs(k - q), q, i) for a, b, q, i in G if (a - 4 <= t <= a + 4 or a <= t < b) and off(k, q) <= .36]
            at = "voice %d, bar %d.%d: %s" % (v, t // 96, t % 96, name(k))
            if not near:
                wrong.append(at)
                last = None
                continue
            _, _, q, i = min(near)
            for x in range(t + 9, t + d - 5, 12):
                if any(j == i and a - 3 <= x <= b + 6 for a, b, _, j in G) and not any(a - 3 <= x <= b + 6 and off(k, r) <= .7 for a, b, r, _ in G):
                    wrong.append(at + " is held too long")
                    break
            now = {(j, round(k - r)) for _, _, r, j in near}                # (whom it can be following, and how far from them)
            if last and not any(last[1] < p <= t + 4 for p in passed[v]) and not now & last[0] and i == last[2] and t - last[1] < 48 and not (v == 1 and t // 96 != last[1] // 96):
                leaps.append(at)                                            # (what accompanies may change with a bar)
            last = now, t, i
    return n, wrong, leaps


def every(g, folder):
    return {name: compare(g, s[0], open(os.path.join(folder, "tune_%s.bin" % name), "rb").read(), [[p[0][0] * 96 + p[0][1] for p in plan] for plan in s[2:]]) for name, s in tunes.SONGS.items()}


if __name__ == "__main__":
    for k, r in every(open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read(), sys.argv[1] if sys.argv[1:] else os.path.join(ROOT, "src/gba")).items():
        print("%-8s %d notes, wrong %d %s, leaps %d %s" % (k, r[0], len(r[1]), r[1][:4], len(r[2]), r[2][:4]))
