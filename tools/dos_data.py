"""Take the rules data of Dawn of Souls out of the user's own GBA ROM, in the
form the NES code uses.

Usage: python3 -I tools/dos_data.py <Final Fantasy (USA).nes> <Dawn of Souls.gba> <outdir>

Nothing of the output is ever committed (src/gba/ is ignored).
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soc
import soc_monsters

NES_SHA1 = "e8f34d93576048528be4cb736f292edb431083e0"
GBA_SHA1 = "6472695d69661490f78245e2982e1e676c080be7"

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
G_SHOP = 0x1DFB04       # 8 bytes: kind and count, pointer to the list
G_CHEST = 0x217FB4     # 4 bytes by chest number: type, id, 0, 80 or gil
G_NAMES = 0x1E178E     # 13 bytes each
G_ACT_OF = 0x22F0B8    # which of the action lists each monster has
G_ACT = 0x22F17C       # 16 bytes: the action lists
G_STEPS = 0x21B334     # rows of 16 chances out of 1024: a battle after 1-15 steps
G_MAPGROUPS = 0x2177CC # 8 groups for each map
G_WORLD = 0x47E7D8     # the terrain of the world map: 255 x 255
G_FORMATION = 0x22D3E4 # 20 bytes each
G_SPELL = 0x1A1980     # 16 bytes, 1-based: 32 white, 32 black, enemy attacks, items

N_WEAPON, N_ARMOR, N_MAGIC, N_ENEMY = 0x30000, 0x30140, 0x301E0, 0x30520

FX_POTION = 19         # fixed HP; the other effect numbers are the NES's
FX_FIXED = 25          # as much damage as the power says (Excalipur)


NES_ARMOR = list(range(16)) + list(range(27, 36)) + list(range(41, 48)) + list(range(57, 65))
# how the weapons that the NES does not have look (its own graphics and palettes)
LOOKS = [(0x8C, 0x28), (0x80, 0x28), (0x84, 0x24), (0x8C, 0x27), (0xA4, 0x2A), (0xA4, 0x24), (0x80, 0x22), (0x90, 0x2C),
         (0x8C, 0x25), (0x80, 0x23), (0x90, 0x28), (0x9C, 0x27), (0x9C, 0x20), (0x9C, 0x22), (0x9C, 0x24), (0x84, 0x28),
         (0x84, 0x22), (0x84, 0x20), (0x94, 0x24), (0x98, 0x23), (0x98, 0x28), (0x98, 0x22), (0x98, 0x25), (0xA4, 0x28)]
# NES shop -> GBA shop: weapons, armor, white and black magic, items
SHOPS = {1: 0, 2: 5, 3: 10, 4: 17, 5: 21, 6: 29, 11: 1, 12: 6, 13: 11, 14: 18, 15: 22, 16: 30, 61: 2, 62: 7, 63: 12,
          64: 23, 65: 31, 66: 26, 21: 3, 22: 8, 23: 13, 26: 14, 24: 19, 25: 24, 31: 4, 32: 9, 33: 15, 36: 16,
          34: 20, 35: 25, 27: 32, 37: 34, 28: 33, 29: 27, 38: 35, 39: 28, 30: 36, 40: 37,
          7: 48, 17: 49, 67: 50, 71: 44, 72: 45, 73: 46, 74: 47}        # (the fair of Whisperwind Cove)
# NES chest -> GBA chest (255 = none), found by their places on the maps
CHESTS = [255, 6, 7, 8, 9, 10, 11, 0, 1, 2, 5, 3, 4, 12, 13, 14, 15, 16, 18, 17, 135, 136, 137, 140, 130, 129, 127,
          128, 139, 134, 142, 143, 144, 117, 118, 119, 120, 123, 121, 122, 124, 125, 126, 241, 243, 242, 30,
          31, 32, 33, 29, 34, 35, 36, 37, 38, 39, 40, 42, 44, 43, 41, 52, 53, 51, 46, 47, 48, 49, 45, 151,
          152, 153, 154, 161, 163, 165, 167, 171, 170, 169, 166, 162, 164, 168, 172, 160, 159, 158, 157, 156,
          155, 180, 179, 178, 186, 187, 181, 182, 183, 184, 176, 177, 173, 175, 174, 190, 192, 193, 194, 195,
          196, 199, 197, 255, 204, 203, 207, 206, 202, 205, 200, 201, 19, 25, 26, 27, 21, 22, 23, 20, 28, 116,
          115, 114, 112, 113, 107, 109, 108, 105, 106, 104, 111, 110, 255, 255, 255, 255, 55, 56, 57, 58, 59,
          60, 61, 62, 63, 64, 65, 66, 68, 67, 71, 70, 69, 72, 73, 75, 76, 77, 74, 78, 79, 80, 84, 81, 85, 82,
          83, 244, 145, 146, 147, 148, 149, 150, 255, 255, 255, 255, 255, 255, 255, 255, 255, 87, 88, 89, 90,
          86, 93, 92, 91, 99, 100, 101, 102, 103, 98, 97, 96, 95, 94, 208, 209, 210, 211, 212, 213, 214, 215,
          216, 217, 225, 226, 223, 222, 224, 218, 219, 221, 220, 255, 232, 231, 233, 234, 239, 237, 238, 236,
          235, 240, 227, 229, 228, 230, 251, 250, 249, 247, 248, 245, 246, 255]


def element(e):
    """The GBA splits two of the eight NES elements into more bits."""
    b = e & 0xFF
    if e & 0x3E00:
        b |= 1
    if e & 0x0100:
        b |= 2
    return b


def encounters(prg, gba, put):
    """when battles start and against whom (0x5B534, 0x6682C)"""
    put("stepodds.bin", gba[G_STEPS:G_STEPS + 6 * 32])
    put("groupodds.bin", gba[0x2170A0:0x2170E0])
    put("groups.bin", gba[0x2170E0:0x2176F8])
    old = prg[0x2C000:0x2C400]
    assert gba[0x2170E0:0x2172F8] == old[:67 * 8]                  # the areas, rivers and sea are the NES's
    # the maps: the one with the same groups on the GBA; its row (1-6) and groups
    have = {}
    for k in range(135):
        have.setdefault(gba[G_MAPGROUPS + 8 * k:G_MAPGROUPS + 8 * k + 8], []).append(k)
    rows, groups = bytearray(1), bytearray()
    for m in range(63):
        own = old[8 * (64 + m):8 * (64 + m) + 8]
        ks = [96] if m == 51 else have.get(own, []) if m > 2 and any(own) else []      # (51: two of its groups are swapped)
        row = {gba[0x2160D0 + 8 * k + 6] for k in ks} or {0}
        assert len(row) == 1 or (m == 34 and row == {2, 3})                         # (34: two maps; ult_steps.asm)
        assert not (m > 2 and any(own)) or ks, m
        rows.append(min(row))
        groups += gba[G_MAPGROUPS + 8 * ks[0]:G_MAPGROUPS + 8 * ks[0] + 8] if ks else bytes(8)
    assert [r for r in rows if r > 6] == [] and sorted(rows)[-1] == 5
    put("mapsteps.bin", rows)
    put("mapgroups.bin", groups + bytes(8))
    # the terrain of the tiles of the world map: 0 grass, 1 forest, 2 desert, 3 marsh, 4 river, 5 sea
    kind = bytearray(128)
    for k, tiles in ((1, "03 04 05 13 14 15 23 24 25"), (2, "42 43 45 52 53"), (3, "55 62 63 72 73"), (4, "40 41 44 50 51")):
        for t in bytes.fromhex(tiles):
            kind[t] = k
    for t in range(128):
        if prg[2 * t + 1] & 0xC3 == 0x42:
            kind[t] = 5
        assert (kind[t] == 4) == (prg[2 * t + 1] & 0xC3 == 0x41)
        assert not kind[t] or prg[2 * t + 1] & 0x40, t
    put("terrain.bin", kind)
    # the inside of the big forests has a row of its own on the GBA's map (type 5; it is 7 tiles off)
    runs = []
    for y in range(256):
        p, x = 0x4000 + struct.unpack_from("<H", prg, 0x4000 + 2 * y)[0] - 0x8000, 0
        while prg[p] != 0xFF:
            t, n = prg[p] & 0x7F, 1
            if prg[p] & 0x80:
                p += 1
                n = prg[p] or 256
            p += 1
            for x in range(x, x + n):
                gx, gy = x - 7, y - 7
                if kind[t] == 1 and gx >= 0 and gy >= 0 and gba[G_WORLD + 4 + 255 * gy + gx] == 5:
                    if runs and runs[-1][0] == y and runs[-1][2] == x - 1:
                        runs[-1][2] = x
                    else:
                        runs.append([y, x, x])
            x += 1
    assert 0 < len(runs) < 256 and sum(b - a + 1 for _, a, b in runs) > 600
    put("deepwood.bin", bytes(r[k] for k in range(3) for r in runs))

    # the formations: five have one more monster, or another smallest number, on the GBA
    f = bytearray(prg[0x2C400:0x2C400 + 128 * 16])
    for i, k, monster, amount, picture, palette in ((0x0E, 3, 6, 0x02, 1, 0), (0x5D, 2, 19, 0x01, 3, 0), (0x65, 3, 93, 0x01, 3, 0), (0x67, 2, 58, 0x02, 3, 1)):
        r = 16 * i
        assert f[r + 6 + k] == 0 and not f[r + 13] >> (7 - k) & 1 and not f[r + 1] >> 2 * k & 3
        f[r + 2 + k], f[r + 6 + k] = monster, amount
        f[r + 1] |= picture << 2 * k
        f[r + 13] |= palette << (7 - k)
    assert f[0x26 * 16 + 15] == 0x13
    f[0x26 * 16 + 15] = 0x03
    for i in range(128):                                           # now all of them are the GBA's
        for b in (0, 128):
            q = f[16 * i + 14:16 * i + 16] if b else f[16 * i + 6:16 * i + 10]
            g = gba[G_FORMATION + 20 * (i + b):G_FORMATION + 20 * (i + b) + 20]
            a = sorted((f[16 * i + 2 + k], x >> 4, x & 15) for k, x in enumerate(q) if x)
            assert not a or a == sorted((g[4 + 4 * k], g[5 + 4 * k], g[6 + 4 * k]) for k in range(4) if g[4 + 4 * k] != 255 and g[6 + 4 * k]), (i, b)
    put("formations.bin", f)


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

    # spells: 64 in the NES order (4 white + 4 black per level), 2 potions, 26 enemy attacks + the new ones
    def gba_id(n):
        if n < 64:
            return (n // 8) * 4 + n % 8 + 1 + (28 if n % 8 >= 4 else 0)
        return n - 1 if n >= 66 else None
    magic, cost = bytearray(prg[N_MAGIC:N_MAGIC + 92 * 8]), bytearray()
    for n in range(92, 92 + soc_monsters.NEW_ATTACKS):      # (the rest as an old one for the same targets)
        t = gba[G_SPELL + 16 * gba_id(n) + 1]
        magic += next(magic[8 * k:8 * k + 8] for k in range(66, 92) if magic[8 * k + 3] == t)
    for n in range(92 + soc_monsters.NEW_ATTACKS):
        g = gba_id(n)
        rec = magic[8 * n:8 * n + 8]
        if g is None:                    # potions: 50 HP, and the cure of poison
            if n == 64:
                rec[1], rec[4] = u16(G_SPELL + 16 * 102 + 2), FX_POTION
        else:
            s = gba[G_SPELL + 16 * g:G_SPELL + 16 * g + 16]
            power = u16(G_SPELL + 16 * g + 2)
            fx = s[6]
            if fx == 23:                 # (Excalipur: fixed damage.  23 is an item's effect here)
                fx = FX_FIXED
            assert fx < 19 or fx == FX_FIXED, ("no such effect of a spell or attack", n, fx)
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
    encounters(prg, gba, put)
    put("enemyagi.bin", bytes(gba[G_ENEMY + 32 * i + 13] for i in range(128)))

    # what they do: chance of a spell and of a special attack, 8 spells, FF, 4 specials, FF
    nes_id = {gba_id(k): k for k in range(92 + soc_monsters.NEW_ATTACKS) if gba_id(k)}
    acts, act_of = bytearray(), gba[G_ACT_OF:G_ACT_OF + 128 + soc_monsters.COUNT]
    assert all(a == (b if b != 255 else 44) for a, b in zip(act_of[:128], en[7::20]))
    for k in range(max(act_of) + 1):
        a = gba[G_ACT + 16 * k:G_ACT + 16 * k + 16]
        assert a[10] == a[15] == 255 and (a[2] != 255 or not a[0]) and (a[11] != 255 or not a[1]), k
        acts += a[:2] + bytes(255 if s == 255 else nes_id[s] for s in a[2:10]) + b"\xff"
        acts += bytes(255 if s == 255 else nes_id[65 + s] for s in a[11:15]) + b"\xff"
    put("ai.bin", acts)
    put("aiof.bin", act_of)
    # how hard it is to run from them: evade + (morale - 100) / 16
    put("runno.bin", bytes(gba[G_ENEMY + 32 * i + 8] + (gba[G_ENEMY + 32 * i + 6] - 100 >> 4) for i in range(128 + soc_monsters.COUNT)))

    # the weapons, and the first 16 armors, are the same in both games
    for i in range(40):
        w, s = prg[N_WEAPON + 8 * i:N_WEAPON + 8 * i + 8], gba[G_WEAPON + 28 * (i + 1):G_WEAPON + 28 * (i + 2)]
        assert (w[0], w[1], w[4], w[5], i + 1) == (s[5], s[4], s[8], s[10], s[15]), ("weapon", i)
    for i in range(16):
        a, s = prg[N_ARMOR + 4 * i:N_ARMOR + 4 * i + 4], gba[G_ARMOR + 28 * (i + 1):G_ARMOR + 28 * (i + 2)]
        assert (a[0], a[1], a[2]) == (s[5], s[4], element(s[8] | s[9] << 8)), ("armor", i)

    # --- item numbers of Ultimate: 1-17 key items, then all of the GBA's items, weapons and
    # armor in its own order; idmap = the number of each NES item (saves of before)
    ITEM, WEP, ARM, END = 0x16, 0x41, 0x81, 0xC7
    idmap = bytearray(range(0x16))
    idmap += bytes([ITEM + k for k in (15, 16, 17, 0, 10, 11)])
    idmap += bytes(range(WEP, WEP + 40))
    idmap += bytes([ARM + k for k in NES_ARMOR])
    put("idmap.bin", idmap)

    def gear(kind, k):                      # GBA (type, 1-based number) -> our number
        return {1: ITEM, 2: WEP, 3: ARM}[kind] + k - 1

    # weapons: 8 bytes in the NES layout; armor: 4 planes of 70 (weight, defense, element, spell);
    # bonus: number, evade, str, agi, int, vit of the gear that has some (the rest is 0)
    # (the spell that a piece casts: the GBA counts all white spells first, then all black ones)
    nes_spell = {0: 0, **{gba_id(k): k + 1 for k in range(64)}}
    wep, arm, can, bonus = bytearray(), [bytearray() for _ in range(4)], [], bytearray()
    for i in range(1, 65):
        s = gba[G_WEAPON + 28 * i:G_WEAPON + 28 * i + 28]
        gfx = prg[N_WEAPON + 8 * i - 2:N_WEAPON + 8 * i] if i <= 40 else bytes(LOOKS[i - 41])
        wep += bytes([s[5], s[4], s[15], nes_spell[s[7]], element(s[8] | s[9] << 8), s[10]]) + gfx
        if i <= 40:
            old = prg[N_WEAPON + 8 * i - 8:N_WEAPON + 8 * i]
            assert wep[-8:] == old[:2] + bytes([i]) + old[3:], ("weapon", i)
        can.append((s[2], s[3]))
        if s[6] or any(s[11:15]):
            bonus += bytes([WEP + i - 1, s[6], s[11], s[13], s[14], s[12]])
    for i in range(1, 71):
        s = gba[G_ARMOR + 28 * i:G_ARMOR + 28 * i + 28]
        for k, x in enumerate((s[5], s[4], element(s[8] | s[9] << 8), nes_spell[s[7]])):
            arm[k].append(x)
        can.append((s[2], s[3]))
        if s[6] or any(s[10:14]):
            bonus += bytes([ARM + i - 1, s[6], s[10], s[12], s[13], s[11]])
    put("weapons.bin", wep)
    put("armor.bin", b"".join(arm))
    put("bonus.bin", b"".join(bonus[k::6] for k in range(6)))     # planes: number, evade, str, agi, int, vit
    # who can use it: a set bit = this class cannot (0x800 fighter ... 0x001 black wizard)
    words = []
    for lo, hi in can:
        w = 0
        for c in range(6):
            w |= (0 if lo >> c & 1 else 0x800 >> c) | (0 if hi >> c & 1 else 0x20 >> c)
        words.append(w)
    put("whocan.bin", struct.pack("<%dH" % len(words), *words))

    # items: kind of effect, where it works (4 anywhere, 1 menu, 2 battle), power
    # (the GBA has the spells of the White and the Red Fang the wrong way round: White says Blizzara and casts Fira.  Here they do what they say)
    says = {19: 20, 20: 19}
    put("items.bin", b"".join(gba[G_ITEM + 16 * k + 2:G_ITEM + 16 * k + 3] + gba[G_ITEM + 16 * k + 4:G_ITEM + 16 * k + 5]
                              + gba[G_ITEM + 16 * says.get(k, k) + 6:G_ITEM + 16 * says.get(k, k) + 8] for k in range(43)))

    # prices
    price = bytearray(512)

    def setp(tab, n, o, sells=True):
        v, sell = struct.unpack_from("<II", gba, o)
        if sells and sell != v // 2:        # what no shop has: it sells for less
            v = 2 * sell
        assert 0 < v < 65536, (n, v)
        tab[2 * n:2 * n + 2] = v.to_bytes(2, "little")

    for k in range(43):
        setp(price, ITEM + k, G_ITEM + 16 * k + 8)
    for i in range(63):
        setp(price, WEP + i, G_WEAPON + 28 * (i + 1) + 20)
    for i in range(70):
        setp(price, ARM + i, G_ARMOR + 28 * (i + 1) + 20)
    price[2 * 15:2 * 16] = struct.pack("<H", 40000)        # the bottle of the caravan (50000 on the NES; its shop there, seen on the screen)
    assert price[2 * ITEM] == 40
    put("prices.bin", price[:2 * END])
    sp = bytearray(128)
    for i in range(64):
        setp(sp, i, G_SPELL + 16 * gba_id(i) + 12, False)
    assert sp[0] == 50
    put("spellprices.bin", sp)

    # shops: NES shop number -> GBA shop
    def stock(n):
        a = struct.unpack_from("<I", gba, G_SHOP + 8 * n + 4)[0] & 0xFFFFFF
        cnt = gba[G_SHOP + 8 * n] & 15
        kind = {0xFE: 1, 0xFD: 2, 0xFC: 3}.get(gba[a])
        if kind:
            return bytes(gear(kind, k) for k in gba[a + 1:a + 1 + cnt])
        nes_of = {gba_id(k): k + 1 for k in range(64)}
        return bytes(nes_of[k] for k in gba[a:a + cnt])

    old = prg[0x38300:0x38480]
    tab, blob, seen = [], bytearray(), {}
    count = 75
    for n in range(count):
        a = struct.unpack_from("<H", old, 2 * n)[0] - 0x8300 if n < 71 else 0
        lst = bytes(old[a:a + 5]).split(b"\0")[0]
        if n in SHOPS:
            new = stock(SHOPS[n])
            if 21 <= n <= 40:
                assert sorted(new) == sorted(k - 0xAF for k in lst), n
            lst = (new + b"\0")[:5]                      # (five fill the box: no end)
        elif n == 58:
            lst = struct.pack("<H", 1000)                # the inns of the extra dungeons
        elif 41 <= n <= 57 and n not in (47, 48, 49, 50):
            lst = bytes(old[a:a + 2])                   # clinic and inn: the price
        else:
            lst = lst[:5] + b"\0" if n == 70 else b"\0"
        if lst not in seen:
            seen[lst] = len(blob)
            blob += lst
        tab.append(0x8300 + 2 * count + seen[lst])
    blob = struct.pack("<%dH" % count, *tab) + blob
    assert len(blob) <= 384, len(blob)
    put("shops.bin", blob.ljust(384, b"\0"))

    # chests: two planes of 256 (low, high): gil, or high = $FF and an item
    lo, hi = bytearray(256), bytearray(256)
    for n in range(256):
        c, k = CHESTS[n], prg[0x3100 + n]
        if c != 255:
            r = gba[G_CHEST + 4 * c:G_CHEST + 4 * c + 4]
            if r[3] & 0x80 and r[0]:
                lo[n], hi[n] = gear(r[0], r[1]), 255
                continue
            if not r[3] & 0x80:
                v = struct.unpack("<I", r)[0]
                assert v < 0xFF00
                lo[n], hi[n] = v & 255, v >> 8
                continue
        if k < 0x6C:                                    # key items, and chests the GBA does not have
            lo[n], hi[n] = idmap[k], 255
        else:
            lo[n], hi[n] = prg[0x37C00 + 2 * k], prg[0x37C01 + 2 * k]
    put("chests.bin", lo + hi)

    # what the monsters drop: number and chance in percent (0 = nothing)
    drop = bytearray()
    for i in range(128):
        m = gba[G_ENEMY + 32 * i:G_ENEMY + 32 * i + 32]
        drop += bytes([gear(m[26], m[27]), m[28]]) if m[28] else b"\0\0"
    put("drops.bin", drop)

    # the bestiary: where the picture of each monster is, from the NES formations. Planes: graphics
    # page + $10 second picture + $20 large (or $40 fiend + $10 * number), first palette, second palette
    pic = [bytearray(128) for _ in range(3)]
    for i in reversed(range(128)):
        f = prg[0x2C400 + 16 * i:0x2C410 + 16 * i]
        for k in range(4):
            if f[6 + k] or (k < 2 and f[14 + k]):
                e, g, pal = f[2 + k], f[1] >> 2 * k & 3, f[10 + (f[13] >> (7 - k) & 1)]
                if f[0] >> 4 >= 3:
                    pic[0][e], pic[1][e], pic[2][e] = f[0] & 15 | 0x40 | (f[1] & 3) << 4, f[10], f[11]
                else:
                    kind = f[0] & 15 | (g >> 1) << 4 | (g & 1) << 5
                    assert pic[0][e] in (0, kind), (i, e)
                    pic[0][e], pic[1][e], pic[2][e] = kind, pal, pal
    put("pictures.bin", b"".join(pic))

    # the places of the world map in the order of Dawn of Souls' list (0x81DC4C8...): map (its flag "seen"), x, y
    ow, prop = [], prg[0:0x100]
    for y in range(256):
        p, row = 0x4000 + struct.unpack_from("<H", prg, 0x4000 + 2 * y)[0] - 0x8000, []
        while prg[p] != 0xFF:
            t, n = prg[p] & 0x7F, 1
            if prg[p] & 0x80:
                p += 1
                n = prg[p] or 256
            row += [t] * n
            p += 1
        ow.append(row)
    where = {}
    for y in range(256):
        for x in range(len(ow[y])):
            k = prop[2 * ow[y][x] + 1]
            if k & 0x80:
                where.setdefault(prg[0x2C40 + (k & 0x3F)], (x, y))
    where[16] = where[17]                       # (the Dragon Caves: the one in the middle)
    where[0x3D] = next((x, y) for y in range(256) for x in range(len(ow[y])) if prop[2 * ow[y][x]] & 0xC0 == 0x80)       # the caravan
    first, caves = 0x80, [(134, 141), (95, 60), (98, 162), (204, 179)]
    order = [9, 2, 6, 5, 0x3D, 4, 8, 0, 10, 1, 3, 7, 13, 12, 60, 14, 21, 15, 11, 18, 16, 19, 22, 20, 23]
    rows = [(m, *where[m]) for m in order]
    import soc
    for d, c in zip(soc.DUNGEONS, caves):
        rows.append((first, *c))
        first += len(d["maps"])
    put("mapplaces.inc", ("lut_MapPlaces:      ; map, x, y\n" + "".join("  .BYTE $%02X, %d, %d\n" % r for r in rows) + "MAP_PLACES = %d\n" % len(rows)).encode())

    # Soul of Chaos: the floors, what is in their chests, and their monsters
    chunks = soc.build(gba, prg, put, out)
    put("soc_items.bin", soc.things(gba, gear))
    soc_monsters.build(gba, prg, put, element, gear, pic, *soc.encounters(gba), [d["bosses"] for d in soc.DUNGEONS], soc.FIGHTS, chunks)
    chunks.out(put)

    # the names that "Auto-Name" gives, the ones of up to 4 letters
    def letters(o):
        s = ""
        while gba[o] == 0x82:
            s += chr(gba[o + 1] - 0x60 + 65) if gba[o + 1] < 0x81 else chr(gba[o + 1] - 0x81 + 97)
            o += 2
        return s
    names = [n for n in (letters(G_NAMES + 13 * k) for k in range(60)) if len(n) <= 4]
    assert names[0] == "Leo" and names[-1] == "Nina" and len(names) == 25, names
    put("autonames.bin", b"".join(bytes((0x8A + ord(c) - 65) if c < "a" else 0xA4 + ord(c) - 97 for c in n).ljust(4, b"\xff") for n in names))

    # in battle: the potions and tonics are 14 more attacks after the 26 of the monsters
    for g in range(102, 116):
        s = gba[G_SPELL + 16 * g:G_SPELL + 16 * g + 16]
        pw, fx = min(255, u16(G_SPELL + 16 * g + 2)), s[6]
        fx = {(19, 1): 19, (19, 2): 20, (19, 3): 21, (20, 0): 22, (21, 0): 23, (22, 0): 24}.get((fx, s[8]), fx)
        look = 0 if g < 111 else 8 * 18                 # (the colours of CURE, or of TMPR)
        magic += bytes([0, pw, 0, s[1], fx]) + magic[look + 5:look + 8]
    put("magic.bin", magic)


main()
