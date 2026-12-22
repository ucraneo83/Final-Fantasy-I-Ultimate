"""Take the rules data of Dawn of Souls out of the user's own GBA ROM, in the
form the NES code uses.

Usage: python3 -I tools/dos_data.py <Final Fantasy (USA).nes> <Dawn of Souls.gba> <outdir>

Nothing of the output is ever committed (src/gba/ is ignored).
"""
import hashlib
import os
import struct
import sys

NES_SHA1 = "e8f34d93576048528be4cb736f292edb431083e0"
GBA_SHA1 = "6472695d"

# Dawn of Souls tables (offsets in the ROM)
G_EXP = 0x1BE3B4       # u32 per level: EXP that ends level L (L = 1-98)
G_GROWTH = 0x223ADC    # 6 classes x 99 levels, one byte: HP MP str agi int sta luck magic
G_ACC = 0x226FD6       # accuracy per level, 12 classes
G_MDEF = 0x226FE2      # magic defense per level
G_START = 0x1E1354     # 16 bytes per class
G_ENEMY = 0x223F4C     # 32 bytes per monster
G_WEAPON = 0x19F33C    # 28 bytes, 1-based
G_ARMOR = 0x19FA58     # 28 bytes, 1-based
G_ITEM = 0x19F08C      # 16 bytes: effect, power, buying and selling price
G_SPELL = 0x1A1980     # 16 bytes, 1-based: 32 white, 32 black, enemy attacks, items

N_WEAPON, N_ARMOR, N_MAGIC, N_ENEMY = 0x30000, 0x30140, 0x301E0, 0x30520

FX_POTION = 19         # fixed HP; the other effect numbers are the NES's


def element(e):
    """The GBA splits two of the eight NES elements into more bits."""
    b = e & 0xFF
    if e & 0x3E00:
        b |= 1
    if e & 0x0100:
        b |= 2
    return b


def main():
    nes = open(sys.argv[1], "rb").read()
    gba = open(sys.argv[2], "rb").read()
    out = sys.argv[3]
    if hashlib.sha1(nes).hexdigest() != NES_SHA1:
        sys.exit("not the expected NES ROM")
    if not hashlib.sha1(gba).hexdigest().startswith(GBA_SHA1):
        sys.exit("not the expected GBA ROM: Final Fantasy I & II - Dawn of Souls (USA)")
    prg = nes[16:]
    os.makedirs(out, exist_ok=True)

    def put(name, data):
        open(os.path.join(out, name), "wb").write(bytes(data))

    def u16(o):
        return struct.unpack_from("<H", gba, o)[0]

    # EXP: 3 bytes per level (index 0 = level 1 -> 2)
    exp = [struct.unpack_from("<I", gba, G_EXP + 4 * i)[0] for i in range(1, 99)]
    assert exp[0] == 14 and exp[-1] == 981637 and exp == sorted(exp)
    put("exp.bin", b"".join(e.to_bytes(3, "little") for e in exp))

    # growth: 98 bytes per base class (index 0 = level 1 -> 2)
    put("growth.bin", b"".join(gba[G_GROWTH + 99 * c:G_GROWTH + 99 * c + 98] for c in range(6)))
    put("clsacc.bin", gba[G_ACC:G_ACC + 12])
    put("clsmdef.bin", gba[G_MDEF:G_MDEF + 12])

    # magic level -> character level (1-based) that gives it, 12 classes x 8; FF = never
    ml = bytearray()
    for c in range(12):
        have = gba[G_START + 16 * (c % 6) + 4]
        need = [1 if k <= have else 255 for k in range(1, 9)]
        for lv in range(2, 100):
            if gba[G_GROWTH + 99 * (c % 6) + lv - 2] & 0x80:
                step = {0: 3, 1: 4}.get(c % 6, 1)
                for k in range(have + 1, min(have + step, 8) + 1):
                    need[k - 1] = lv
                have += step
        ml += bytes(need)
    put("magiclv.bin", ml)

    # start of each class: HP(2) MP(2) str agi int vit luck acc evade mdef weapon armor, 2 unused
    st = bytearray()
    for c in range(6):
        r = gba[G_START + 16 * c:G_START + 16 * c + 16]
        st += r[0:4] + r[5:15] + b"\0\0"
    put("start.bin", st)

    # spells: 64 in the NES order (4 white + 4 black per level), 2 potions, 26 enemy attacks
    def gba_id(n):
        if n < 64:
            return (n // 8) * 4 + n % 8 + 1 + (28 if n % 8 >= 4 else 0)
        return n - 1 if n >= 66 else None
    magic, cost = bytearray(prg[N_MAGIC:N_MAGIC + 92 * 8]), bytearray()
    for n in range(92):
        g = gba_id(n)
        rec = magic[8 * n:8 * n + 8]
        if g is None:                    # potions: 50 HP, and the cure of poison
            if n == 64:
                rec[1], rec[4] = u16(G_SPELL + 16 * 102 + 2), FX_POTION
        else:
            s = gba[G_SPELL + 16 * g:G_SPELL + 16 * g + 16]
            power = u16(G_SPELL + 16 * g + 2)
            fx = s[6]
            if fx in (10, 17):           # resistances
                power = element(power)
            assert power < 256 and s[1] == rec[3], n
            rec[0], rec[1], rec[2], rec[4] = s[8], power, element(s[4] | s[5] << 8), fx
            if n < 64:
                assert s[9] == n // 8 + 1
                cost.append(s[10])
        magic[8 * n:8 * n + 8] = rec
    put("magic.bin", magic)
    put("mpcost.bin", cost)

    # monsters, in the NES layout, with the GBA's numbers
    en, enint = bytearray(prg[N_ENEMY:N_ENEMY + 128 * 20]), bytearray()
    for i in range(128):
        m = gba[G_ENEMY + 32 * i:G_ENEMY + 32 * i + 32]
        r = 20 * i
        el = [element(u16(G_ENEMY + 32 * i + o)) for o in (0x10, 0x16, 0x18)]
        en[r:r + 20] = m[0:13] + bytes([m[15], el[0], m[18], m[19], m[20], el[1], el[2]])
        enint.append(m[14])
    put("enemies.bin", en)
    put("enemyint.bin", enint)

    # the weapons, and the first 16 armors, are the same in both games
    for i in range(40):
        w, s = prg[N_WEAPON + 8 * i:N_WEAPON + 8 * i + 8], gba[G_WEAPON + 28 * (i + 1):G_WEAPON + 28 * (i + 2)]
        assert (w[0], w[1], w[4], w[5], i + 1) == (s[5], s[4], s[8], s[10], s[15]), ("weapon", i)
    for i in range(16):
        a, s = prg[N_ARMOR + 4 * i:N_ARMOR + 4 * i + 4], gba[G_ARMOR + 28 * (i + 1):G_ARMOR + 28 * (i + 2)]
        assert (a[0], a[1], a[2]) == (s[5], s[4], element(s[8] | s[9] << 8)), ("armor", i)

    # prices: the NES table of 256 words, with the GBA's prices of items, gear and spells
    price = bytearray(prg[0x37C00:0x37E00])

    def setp(nes_id, o):
        v, sell = struct.unpack_from("<II", gba, o)
        if nes_id < 0xB0 and sell != v // 2:     # two bracelets, that no shop has, sell for 1
            assert sell == 1
            v = 2
        assert 0 < v < 65536, (nes_id, v)
        price[2 * nes_id:2 * nes_id + 2] = v.to_bytes(2, "little")

    for nes_id, k in ((0x16, 15), (0x17, 16), (0x18, 17), (0x19, 0), (0x1A, 10), (0x1B, 11)):
        setp(nes_id, G_ITEM + 16 * k + 8)
    armor = list(range(16)) + list(range(27, 36)) + list(range(41, 48)) + list(range(57, 65))
    for i in range(40):
        setp(0x1C + i, G_WEAPON + 28 * (i + 1) + 20)
        setp(0x44 + i, G_ARMOR + 28 * (armor[i] + 1) + 20)
    for i in range(64):
        k = (i // 8) * 4 + i % 4 + (32 if i & 4 else 0)
        setp(0xB0 + i, G_SPELL + 16 * (k + 1) + 12)
    assert price[2 * 0x19] == 40 and price[2 * 0xB0] == 50
    put("prices.bin", price)


main()
