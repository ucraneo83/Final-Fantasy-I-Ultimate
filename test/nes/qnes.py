"""An NES ROM in the QuickNES libretro core, without a window: what RetroArch runs on Android and the Steam Deck.

  from qnes import QNes;  g = QNes("game.nes", sav=None);  g.press("start"); g.step(60); g.shot("x.png"); g.r(0x10)

The core: QUICKNES=path, else ~/emu/QuickNES_Core/quicknes_libretro.so (made from github.com/libretro/QuickNES_Core with "make").
Memory: r, w for $0000-$07FF and the battery RAM $6000-$7FFF.  One game at a time: a new one ends the one before."""
import ctypes as C
import os

CORE = os.environ.get("QUICKNES", os.path.expanduser("~/emu/QuickNES_Core/quicknes_libretro.so"))
KEYS = dict(b=0, select=2, start=3, up=4, down=5, left=6, right=7, a=8)
VAL = {}


class Info(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class Var(C.Structure):
    _fields_ = [("key", C.c_char_p), ("value", C.c_char_p)]


class QNes:
    live = False

    def __init__(s, rom, sav=None, options=None):
        s.rom = open(rom, "rb").read() if isinstance(rom, str) else rom
        s.opt = {k.encode(): v.encode() for k, v in dict(dict(quicknes_use_overscan_h="enabled", quicknes_use_overscan_v="enabled"), **(options or {})).items()}
        L = s.L = C.CDLL(CORE)
        s.joy, s.pic, s.size, s.bpp, s.n, s.pcm = set(), b"", (0, 0, 0), 2, 0, []
        F = C.CFUNCTYPE

        def env(cmd, d):
            cmd &= 0xFFFF
            if cmd == 10:                                       # the format of the points: 0 = 555, 1 = 8888, 2 = 565
                s.fmt = C.cast(d, C.POINTER(C.c_int))[0]
                s.bpp = 4 if s.fmt == 1 else 2
                return True
            if cmd in (9, 31):
                C.cast(d, C.POINTER(C.c_char_p))[0] = b"/tmp"
                return True
            if cmd == 15:                                       # an option
                v = C.cast(d, C.POINTER(Var))[0]
                VAL[v.key] = s.opt.get(v.key)
                C.cast(d, C.POINTER(Var))[0].value = VAL[v.key]
                return VAL[v.key] is not None
            return False

        def video(p, w, h, pitch):
            if p:
                s.pic, s.size = C.string_at(p, h * pitch), (w, h, pitch)
        s.cb = [F(C.c_bool, C.c_uint, C.c_void_p)(env), F(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)(video), F(None, C.c_int16, C.c_int16)(lambda l, r: None),
                F(C.c_size_t, C.c_void_p, C.c_size_t)(lambda p, n: (s.pcm.append(C.string_at(p, 4 * n)) if s.pcm is not None else None, n)[1]), F(None)(lambda: None),
                F(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)(lambda port, dev, ix, b: int(port == 0 and b in s.joy))]
        for f, c in zip(("environment", "video_refresh", "audio_sample", "audio_sample_batch", "input_poll", "input_state"), s.cb):
            getattr(L, "retro_set_" + f)(c)
        L.retro_load_game.restype, L.retro_load_game.argtypes = C.c_bool, [C.POINTER(Info)]
        L.retro_get_memory_data.restype, L.retro_get_memory_size.restype = C.c_void_p, C.c_size_t
        if QNes.live:                                           # (one game at a time: the one before is over)
            L.retro_unload_game(), L.retro_deinit()
        QNes.live = True
        L.retro_init()
        s.buf = C.create_string_buffer(s.rom, len(s.rom))
        if not L.retro_load_game(C.byref(Info(b"game.nes", C.cast(s.buf, C.c_void_p), len(s.rom), None))):
            raise RuntimeError("the core does not take this ROM")
        mem = lambda k: C.cast(L.retro_get_memory_data(k), C.POINTER(C.c_uint8 * L.retro_get_memory_size(k))).contents
        s.wram, s.ram = mem(0), mem(2)
        if sav:
            C.memmove(s.wram, bytes(sav), min(len(sav), len(s.wram)))
        s.pcm = None

    def step(s, n=1):
        for _ in range(n):
            s.L.retro_run()
        s.n += n
    wait = step

    def hold(s, keys=""):
        s.joy = {KEYS[k] for k in keys.split("+") if k}

    def press(s, key, hold=3, after=3):
        s.hold(key), s.step(hold), s.hold(), s.step(after)

    r = lambda s, a: s.ram[a] if a < 0x800 else s.wram[a - 0x6000]

    def w(s, a, v):
        if a < 0x800:
            s.ram[a] = v
        else:
            s.wram[a - 0x6000] = v
    r16 = lambda s, a: s.r(a) | s.r(a + 1) << 8

    def w16(s, a, v):
        s.w(a, v & 255), s.w(a + 1, v >> 8 & 255)

    def rows(s):
        """the picture: 240 rows of 256 points, each a number that stands for its colour"""
        import numpy as np
        w, h, pitch = s.size
        return np.frombuffer(s.pic, "<u4" if s.bpp == 4 else "<u2").reshape(h, pitch // s.bpp)[:, :w]

    def shot(s, path):
        import numpy as np
        from PIL import Image
        v = s.rows().astype(np.uint32)
        if s.bpp == 4:
            c = [v >> 16 & 255, v >> 8 & 255, v & 255]
        elif s.fmt == 2:
            c = [(v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31]
        else:
            c = [(v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31]
        Image.fromarray(np.dstack(c).astype("uint8")).save(path)
