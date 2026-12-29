"""Python side of the test core (nes.cpp). The library is compiled on first use.

    from nes import Nes, Game
    g = Game("rom/Final Fantasy - Ultimate.nes", level=20, classes="0,3,4,5")   # a save is made and continued
    g.press("start"); g.wait(60); g.shot("menu.png")
"""
import ctypes as C
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SO = os.path.expanduser("~/ff1-work/nescore.so")
SRC = os.path.join(HERE, "nes.cpp")
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(SRC):
    subprocess.check_call(["g++", "-O2", "-shared", "-fPIC", "-o", SO + str(os.getpid()), SRC])
    os.replace(SO + str(os.getpid()), SO)
L = C.CDLL(SO)
P, u8, u16, u32, u64, I = C.c_void_p, C.c_uint8, C.c_uint16, C.c_uint32, C.c_uint64, C.c_int
for n, r, a in (("new", P, [C.c_char_p, u32, C.c_char_p]), ("free", None, [P]), ("clone", P, [P]), ("copy", None, [P, P]),
                ("reset", None, [P]), ("frame", I, [P, u8]), ("run", I, [P, u64]), ("stop", None, [P, I, I]),
                ("call", I, [P, u16, u8, u8, u8, u8, u64]), ("trap", I, [P, u16, I]), ("untrap", None, [P]),
                ("watch", None, [P, I]), ("render", None, [P, I]), ("bank", I, [P]), ("ptr", P, [P, I]),
                ("get", u32, [P, I]), ("set", None, [P, I, u32]), ("bankset", None, [P, I]), ("read", u8, [P, u16]),
                ("dice", None, [P, I, I, C.POINTER(u16), I]), ("dpos", I, [P])):
    f = getattr(L, "nes_" + n)
    f.restype, f.argtypes = r, a
BTN = dict(right=1, left=2, down=4, up=8, start=0x10, select=0x20, b=0x40, a=0x80)
# the pad is read A first; the core shifts bit 0 out first
PAD = dict(a=1, b=2, select=4, start=8, up=16, down=32, left=64, right=128)
PALETTE = [0x666666, 0x002A88, 0x1412A7, 0x3B00A4, 0x5C007E, 0x6E0040, 0x6C0600, 0x561D00, 0x333500, 0x0B4800, 0x005200, 0x004F08, 0x00404D, 0, 0, 0,
           0xADADAD, 0x155FD9, 0x4240FF, 0x7527FE, 0xA01ACC, 0xB71E7B, 0xB53120, 0x994E00, 0x6B6D00, 0x388700, 0x0C9300, 0x008F32, 0x007C8D, 0, 0, 0,
           0xFFFEFF, 0x64B0FF, 0x9290FF, 0xC676FF, 0xF36AFF, 0xFE6ECC, 0xFE8170, 0xEA9E22, 0xBCBE00, 0x88D800, 0x5CE430, 0x45E082, 0x48CDDE, 0x4F4F4F, 0, 0,
           0xFFFEFF, 0xC0DFFF, 0xD3D2FF, 0xE8C8FF, 0xFBC2FF, 0xFEC4EA, 0xFEC8C5, 0xF7D8A5, 0xE4E594, 0xCFEF96, 0xBDF4AB, 0xB3F3CC, 0xB5EBF2, 0xB8B8B8, 0, 0]


def labels(path=None):
    """{name: address} and {name: bank} of the build (ld65 debug file)"""
    path = path or os.path.join(ROOT, "build/u/ff1-ult.dbg")
    segs, sym, bank = {}, {}, {}
    rows = []
    for l in open(path):
        k, _, rest = l.partition("\t")
        if k not in ("seg", "sym"):
            continue
        d = dict(x.split("=", 1) for x in rest.strip().split(",") if "=" in x)
        if k == "seg":
            segs[d["id"]] = int(d["ooffs"]) // 0x4000 if "ooffs" in d else None
        else:
            rows.append(d)
    for d in rows:
        n = d["name"].strip('"')
        if "val" in d and d.get("type") != "imp" and "parent" not in d and n not in sym:
            sym[n] = int(d["val"], 16)
            bank[n] = segs.get(d.get("seg"))
    return sym, bank


FILL = 0xFF             # what is in the memory when it is switched on: as in QuickNES (consoles: anything)


class Hit(C.Structure):
    _fields_ = [("trap", u32), ("frame", u32), ("a", u8), ("x", u8), ("y", u8), ("p", u8), ("s", u8)]


class Nes:
    def __init__(s, rom, sav=None, h=None):
        fresh = h is None
        if fresh:
            data = open(rom, "rb").read() if isinstance(rom, str) else rom
            h = L.nes_new(data, len(data), sav)
        s.h = h
        ptr = lambda k, t, n: C.cast(L.nes_ptr(h, k), C.POINTER(t * n)).contents
        s.ram, s.wram, s.chr, s.nt = ptr(0, u8, 0x800), ptr(1, u8, 0x2000), ptr(2, u8, 0x2000), ptr(3, u8, 0x1000)
        s.pal, s.oam, s.fb = ptr(4, u8, 32), ptr(5, u8, 256), ptr(7, u8, 256 * 240)
        s.prg = ptr(6, u8, 0x80000 if L.nes_bank else 0)
        s.rd, s.wr, s.wrpc, s.wrbank = ptr(8, u8, 0x10000), ptr(9, u8, 0x10000), ptr(10, u16, 0x10000), ptr(11, u8, 0x10000)
        s._hits, s._ring = ptr(12, Hit, 65536), ptr(13, u16, 256)
        s.joy = 0
        if fresh:
            C.memset(s.ram, FILL, 0x800)

    def __del__(s):
        if getattr(s, "h", None):
            L.nes_free(s.h)

    def clone(s):
        n = Nes.__new__(type(s))
        n.__dict__.update({k: v for k, v in s.__dict__.items() if k not in ("h",)})
        Nes.__init__(n, None, h=L.nes_clone(s.h))
        return n

    def restore(s, o):
        L.nes_copy(s.h, o.h)

    # memory
    def r(s, a):
        return s.ram[a] if a < 0x800 else s.wram[a - 0x6000]

    def w(s, a, v):
        if a < 0x800:
            s.ram[a] = v
        else:
            s.wram[a - 0x6000] = v

    def r16(s, a):
        return s.r(a) | s.r(a + 1) << 8

    def r24(s, a):
        return s.r16(a) | s.r(a + 2) << 16

    def w16(s, a, v):
        s.w(a, v & 255), s.w(a + 1, v >> 8 & 255)

    def rom(s, bank, a):
        return s.prg[bank * 0x4000 + (a & 0x3FFF)]

    # running
    def crash(s, why):
        ring = [s._ring[(L.nes_get(s.h, 11) + i) & 255] for i in range(226, 256)]
        raise RuntimeError(f"{why}: pc={s.pc:04X} bank={s.bank:02X} frame={s.frame} last: " + " ".join("%04X" % x for x in ring))

    def step(s, n=1):
        for _ in range(n):
            r = L.nes_frame(s.h, s.joy)
            if r == 2:
                s.crash("the cpu ran into an unknown instruction")
        return r

    wait = step

    def hold(s, b):
        s.joy = sum(PAD[x] for x in b.split("+")) if b else 0

    def press(s, b, hold=3, after=3):
        s.hold(b), s.step(hold), s.hold(""), s.step(after)

    def till(s, cond, n=600, joy=None):
        for i in range(n):
            if cond():
                return True
            if joy and i % 8 < 3:
                s.hold(joy)
            else:
                s.hold("")
            s.step()
        s.hold("")
        return cond()

    a, x, y, sp, p, pc = (property(lambda s, k=k: L.nes_get(s.h, k), lambda s, v, k=k: L.nes_set(s.h, k, v)) for k in range(6))
    frame = property(lambda s: L.nes_get(s.h, 6))
    bank = property(lambda s: L.nes_bank(s.h))
    badvram = property(lambda s: (L.nes_get(s.h, 7), L.nes_get(s.h, 8), L.nes_get(s.h, 9)), lambda s, v: L.nes_set(s.h, 7, v))

    def shot(s, path, scale=1):
        import zlib
        rows = b"".join(b"\0" + b"".join(PALETTE[s.fb[y * 256 + x] & 63].to_bytes(3, "big") * scale for x in range(256))
                        for y in range(240) for _ in range(scale))
        ch = lambda t, d: len(d).to_bytes(4, "big") + t + d + zlib.crc32(t + d).to_bytes(4, "big")
        open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", (256 * scale).to_bytes(4, "big") + (240 * scale).to_bytes(4, "big") + b"\x08\x02\0\0\0")
                               + ch(b"IDAT", zlib.compress(rows, 6)) + ch(b"IEND", b""))


class Game(Nes):
    """The game with labels. A save made by mksave.py is continued unless sav=False."""
    def __init__(s, rom=None, sav=None, sym=None, **save):
        sys.path.insert(0, os.path.join(ROOT, "test"))
        import mksave
        s.ult = rom is None
        rom = rom or os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes")
        if sav is None:
            sav = mksave.make(**{k: str(v) for k, v in save.items()})
        super().__init__(rom, sav or None)
        s.sym, s.bk = sym or labels()
        if sav:
            s.go_on()

    def go_on(s):
        s.step(120), s.press("start"), s.step(60), s.press("start")
        if s.ult:                                  # the file screen
            s.step(60), s.press("start")
        s.step(200)

    def call(s, name, a=0, x=0, y=0, c=0, cycles=2000000):
        """call a routine by its label (its bank is put in); True if it returned"""
        b = s.bk[name]
        if b is not None and b < 0x1F:
            L.nes_bankset(s.h, b)
            if s.ult:
                s.ram[s.sym["prg_bank"]] = b
        r = L.nes_call(s.h, s.sym[name], a, x, y, c, cycles)
        if r != 1:
            s.crash(name + (" did not return" if r == 0 else ""))
        return True

    def sub(s, name, **k):
        """call a routine in the middle of the game, which then goes on as if nothing had happened; returns a, x, y, p"""
        r = [L.nes_get(s.h, i) for i in range(6)]
        b, pb = s.bank, s.ram[s.sym["prg_bank"]] if s.ult else 0
        s.call(name, **k)
        out = s.a, s.x, s.y, s.p
        L.nes_bankset(s.h, b)
        if s.ult:
            s.ram[s.sym["prg_bank"]] = pb
        for i, v in enumerate(r):
            L.nes_set(s.h, i, v)
        return out

    def trap(s, name):
        return L.nes_trap(s.h, s.sym[name], s.bk[name] if s.bk[name] is not None else -1)

    def hits(s, clear=True):
        n = L.nes_get(s.h, 10)
        r = [(h.trap, h.frame, h.a, h.x, h.y, h.p) for h in s._hits[:n]]
        if clear:
            L.nes_set(s.h, 10, 0)
        return r

    def stop(s, name=None):
        L.nes_stop(s.h, s.sym[name] if name else -1, s.bk[name] if name and s.bk[name] is not None else -1)

    def dice(s, values):
        """the next random numbers of the new rules (Roll): value % range; None = the game's own"""
        s._dice = (u16 * len(values))(*values) if values else None
        L.nes_dice(s.h, s.sym["Roll"], s.bk["Roll"], s._dice, len(values) if values else 0)

    # overworld shortcuts, standing still
    def battle(s, f):
        s.w(0x6A, f), s.w(0x45, 0x40)

    def warp(s, e):
        s.w(0x45, 0x80 | e)

    def shop(s, i):
        s.w(0x51, i), s.w(0x50, 1)
