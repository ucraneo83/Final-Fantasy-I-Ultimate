"""Make a battery save in the ORIGINAL game's format (also read by Ultimate,
which converts it).

  python3 -I test/mksave.py out.sav [key=value ...]
  classes=0,3,4,5  level=20  gold=50000  items=heal:20,tent:5,house:3
  weapons=c:id[*],...  (character 0-3, * = equipped)  armor=...
  spells=all | none     x=.. y=..  (overworld scroll)
"""
import os
import sys

ROM = os.path.expanduser("~/ff1-roms/ff1.nes")
NAMES = dict(lute=1, crown=2, crystal=3, herb=4, key=5, tnt=6, adamant=7, slab=8, ruby=9, rod=10,
             floater=11, chime=12, tail=13, cube=14, bottle=15, oxyale=16, canoe=17, fire=18, water=19,
             air=20, earth=21, tent=22, cabin=23, house=24, heal=25, pure=26, soft=27)


def make(**o):
    prg = open(ROM, "rb").read()[16:]
    u = bytearray(0x400)
    u[0:0x100] = prg[0x3000:0x3100]
    u[0x200:0x300] = prg[0x2F00:0x3000]
    classes = [int(c) for c in o.get("classes", "0,2,4,5").split(",")]
    level = int(o.get("level", 1))
    lv = prg[0x2D094:]
    expt = prg[0x2D000:]
    for i, c in enumerate(classes):
        b = 0x100 + 0x40 * i
        base = c % 6
        st = prg[0x3040 + base * 16:0x3050 + base * 16]
        stat = list(st[2:7])
        hp, hit, mdef = st[1], st[8], st[10]
        mp = [2 if 3 <= base <= 5 and k == 0 else 0 for k in range(8)]
        for l in range(level - 1):
            d, m = lv[base * 98 + l * 2], lv[base * 98 + l * 2 + 1]
            hp += stat[3] // 4 + 1 + (22 if d & 0x20 else 0)
            for k in range(5):
                if d & (0x10 >> k) or (l + k) % 4 == 0:
                    stat[k] = min(99, stat[k] + 1)
            hit = min(200, hit + [3, 2, 3, 2, 1, 1][base])
            mdef = min(200, mdef + [3, 2, 4, 2, 2, 2][base])
            if c not in (0, 1):
                mp = [min(4 if c in (6, 7) else 9, x + (m >> k & 1)) for k, x in enumerate(mp)]
        hp = min(999, hp)
        u[b] = c
        u[b + 2:b + 6] = bytes([0x8A + i] * 4)
        e = 0 if level == 1 else int.from_bytes(expt[(level - 2) * 3:(level - 2) * 3 + 3], "little")
        u[b + 7:b + 10] = e.to_bytes(3, "little")
        u[b + 10:b + 12] = u[b + 12:b + 14] = hp.to_bytes(2, "little")
        u[b + 0x10:b + 0x15] = bytes(stat)
        n = int.from_bytes(expt[(level - 1) * 3:(level - 1) * 3 + 3], "little") - e if level < 50 else 0
        u[b + 0x16:b + 0x18] = (n & 0xFFFF).to_bytes(2, "little")
        u[b + 0x20] = stat[0] // 2 + (1 if base == 5 else 0)
        u[b + 0x21], u[b + 0x23], u[b + 0x25] = hit, 48 + stat[1], mdef
        if base == 2:
            u[b + 0x20], u[b + 0x22] = level * 2, level
        u[b + 0x26] = level - 1
        m = 0x300 + 0x40 * i
        u[m + 0x20:m + 0x28] = u[m + 0x28:m + 0x30] = bytes(mp)
        if o.get("spells", "none") == "all":
            w = 0 if base == 4 else 4
            for k in range(8):
                u[m + k * 4:m + k * 4 + 3] = bytes([w + 1, w + 2, w + 3 + (k & 1)]) if 3 <= base <= 5 else b"\0\0\0"
    u[0x1C:0x1F] = int(o.get("gold", 400)).to_bytes(3, "little")
    for it in filter(None, o.get("items", "").split(",")):
        k, n = it.split(":")
        u[0x20 + NAMES[k]] = int(n)
    for key, off in (("weapons", 0x18), ("armor", 0x1C)):
        used = [0] * 4
        for it in filter(None, o.get(key, "").split(",")):
            c, n = it.split(":")
            c = int(c)
            v = int(n.rstrip("*")) | (0x80 if n.endswith("*") else 0)
            u[0x100 + 0x40 * c + off + used[c]] = v
            used[c] += 1
    if "x" in o:
        u[0x10] = int(o["x"])
    if "y" in o:
        u[0x11] = int(o["y"])
    u[0x14] = 1
    u[0xFD], u[0xFE], u[0xFF] = 0, 0x55, 0xAA
    a = c = 0
    for x in range(256):
        for pg in range(4):
            t = a + u[pg * 256 + x] + c
            a, c = t & 255, t >> 8
    u[0xFD] = a ^ 255
    sav = bytearray(b"\xFF" * 0x2000)                   # (outside of the files nothing is 0: a new battery memory may hold anything)
    sav[0x400:0x800] = u
    return bytes(sav)


if __name__ == "__main__":
    kv = dict(a.split("=", 1) for a in sys.argv[2:])
    open(sys.argv[1], "wb").write(make(**kv))
