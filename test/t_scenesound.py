"""The sounds of the scenes in the extra dungeons (U_SocSound): each is heard for as long as it is meant to be - the sound chip's own length
counter must not cut it off, as it did up to build 30 - the voice is the right one, and the music goes on after it.
The lengths and pitches are fitted to recordings of the GBA's sounds.   python3 test/t_scenesound.py [-v]"""
from common import *

# length counter of the sound chip, by the upper five bits of the last register (in half frames)
LENGTH = [10, 254, 20, 2, 40, 4, 80, 6, 160, 8, 60, 10, 14, 12, 26, 14, 12, 16, 24, 18, 48, 20, 96, 22, 192, 24, 72, 26, 16, 28, 32, 30]
NAMES = "lock way healed fits bite roar voice hop flies steps".split()
CPU = 1789773
g = Game(level=20)
S = g.sym
g.warp(1)
g.wait(200)
at = g.bk["lut_Sounds"] * 0x4000 + (S["lut_Sounds"] & 0x3FFF)
prg = open(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), "rb").read()[16:]
for k, name in enumerate(NAMES):
    square, r0, r1, r2, r3, frames, times = prg[at + 7 * k:at + 7 * k + 7]
    # how long one is heard: until the length counter is empty, the envelope is down to 0, or the next one starts
    counter = 9999 if r0 & 0x20 else LENGTH[r3 >> 3]
    fade = 9999 if r0 & 0x10 else 15 * ((r0 & 15) + 1) / 4
    length = min(counter / 2, fade, frames)
    check(counter / 2 >= min(fade, frames), "%s: not cut off by the length counter (%d half frames; it fades in %.0f frames and has %d)" % (name, counter, fade, frames))
    f = g.frame
    g.sub("U_SocSound", a=k, cycles=6000000)
    n = g.frame - f
    check(abs(n - frames * times) <= 2, "%s: the scene waits %d frames for it (%d x %d)" % (name, n, times, frames))
    if square:
        hz = CPU / 16 / ((r2 | (r3 & 7) << 8) + 1)
        check(1000 < hz < 5000, "%s: a high tone, %d Hz" % (name, hz))
        g.wait(3)
        check(g.r(S["sq2_sfx"]) == 0, "%s: the music has its voice back" % name)
    print("   %-8s %2d x %.2f s" % (name, times, length / 60)) if VERBOSE else None
done()
