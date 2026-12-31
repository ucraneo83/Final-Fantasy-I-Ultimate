"""Cut the data files of the source out of the user's own NES ROM.

Usage: python3 -I tools/rip.py <Final Fantasy (USA).nes> <outdir>

Nothing of the output is ever committed (src/bin/ is ignored).
"""
import hashlib
import os
import sys

SHA1 = "e8f34d93576048528be4cb736f292edb431083e0"

# name, PRG offset, length
FILES = [
    ("0B_8000_battledomains.bin", 0x2C000, 1024),
    ("0B_8400_battleformations.bin", 0x2C400, 2048),
    ("0B_8C00_mapencounterrates.bin", 0x2CC00, 64),
    ("0B_8C40_battlemessages.bin", 0x2CC40, 940),
    ("0B_9094_levelupdata.bin", 0x2D094, 588),
    ("0B_92E0_fiendtsa.bin", 0x2D2E0, 320),
    ("0B_9420_chaostsa.bin", 0x2D420, 192),
    ("0B_94E0_enemynames.bin", 0x2D4E0, 1136),
    ("0B_A800_endingbridge_chrnt.bin", 0x2E800, 6144),
    ("0C_8000_weapondata.bin", 0x30000, 320),
    ("0C_8140_armordata.bin", 0x30140, 160),
    ("0C_81E0_magicdata.bin", 0x301E0, 736),
    ("0C_8520_enemydata.bin", 0x30520, 2560),
    ("0C_8F20_battlepalettes.bin", 0x30F20, 256),
    ("0C_9020_aidata.bin", 0x31020, 704),
    ("0D_8000_scoredata.bin", 0x34000, 7584),
    ("0D_9E00_puzzle_1bpp.chr", 0x35E00, 512),
    ("0D_A000_theenddrawdata.bin", 0x36000, 1024),
    ("0D_A681_theendluts.bin", 0x36681, 248),
    ("0D_A800_storytext.bin", 0x36800, 1536),
    ("0D_B5C9_unknown.bin", 0x375C9, 567),
    ("0D_BB00_credittext.bin", 0x37B00, 142),
    ("0D_BB8E_unknown.bin", 0x37B8E, 626),
    ("0D_BF20_introtext.bin", 0x37F20, 224),
    ("0E_8000_shopstrings.bin", 0x38000, 768),
    ("0E_8300_shopdata.bin", 0x38300, 384),
    ("0E_8500_menutext.bin", 0x38500, 2160),
    ("0E_95D5_objectdata.bin", 0x395D5, 832),
    ("0F_F100_rngtable.bin", 0x3F100, 256),
    ("0F_FCF1_rngtable.bin", 0x3FCF1, 256),
    ("bank_01_data.bin", 0x4000, 16192),
    ("bank_09_data.bin", 0x24000, 12288),
    ("minimap_b980.bin", 0x27980, 384),
    ("minimap_decor.chr", 0x27400, 768),
    ("minimap_nt.nam", 0x27000, 1024),
    ("minimap_sprite.chr", 0x27F00, 32),
    ("minimap_tileset.bin", 0x27F80, 128),
    ("minimap_title.chr", 0x27700, 640),
] + [(f"bank_{b:02X}.dat", b * 0x4000, 0x4000)
     for b in (0, 2, 3, 4, 5, 6, 7, 8, 10)]

# The open chest (new, the original has none): 16 x 16 dots, . black  # line  o wood.
# The rows below are those of each set's own closed chest.
LID = """
...#############
...#oooooooooo.#
...#o.......oo.#
...#oooo....oo.#
...#oooooooooo.#
...#############
..#..........#o#
.#..........#oo#
############.oo#
""".split()
ROW9 = "#ooo###oooo#ooo#", "#oooooooooo#ooo#"       # with the lock; set 6 (Flying Fortress) has none
CHEST, OPEN = (0x2A, 0x2B, 0x3A, 0x3B), 0x7A      # tiles of the closed one; $7A-$7D are free in every set


def open_chests(bank):
    """bank 03 (tiles of the 8 map sets) with an open chest in the sets 1-7"""
    b = bytearray(bank)
    for s in range(1, 8):
        art = [[".#o".index(c) or 3 for c in r] for r in LID + [ROW9[s == 6]]]
        for y in range(len(art), 16):           # (never colour 0: it is not hidden outside of the rooms)
            two = [s * 0x800 + 16 * CHEST[2 * (y > 7) + k] + y % 8 for k in (0, 1)]
            art.append([bank[p] >> 7 - x & 1 | (bank[p + 8] >> 7 - x & 1) << 1 for p in two for x in range(8)])
        for k in range(4):
            to = s * 0x800 + 16 * (OPEN + k)
            for y in range(8):
                row = art[y + 8 * (k > 1)][8 * (k & 1):][:8]
                b[to + y] = sum((c & 1) << 7 - x for x, c in enumerate(row))
                b[to + 8 + y] = sum((c >> 1) << 7 - x for x, c in enumerate(row))
    return bytes(rocks(b, bank))


# A rock for the caves (set 2) and the pillar of the Chaos Shrine for the Flying Fortress (set 6), which have nothing that stands in
# the way but walls; and the Sunken Shrine's water with the colours of a room, for the pools in rooms (set 5).  In squares and tiles that the original leaves unused; for the extra dungeons (tools/soc.py).  . is the ground
ROCK = """
................
................
......###.......
....##oo%#......
...#%ooo%%#.....
..#%oo%%%%-#....
..#oo%%%%%-###..
.#%o%%#%%-##%%#.
.#%%%%%#--#oo%-#
#%o%%%%%-#%o%%-#
#%%%%#%%-#%%%--#
#-%%%%%--#%%-%-#
#--%%%---##----#
.##------#.####.
...######.......
................
""".split()
OWN_SQUARES = {2: (0x39, (0x6B, 0x6C, 0x6D, 0x6E), 0x41), 5: (0x0D, (0x68, 0x69, 0x78, 0x79), 0x53),
               6: (0x31, (0x0F, 0x1F, 0x7E, 0x7F), 0x4B)}       # set: square, its tiles, the floor
PILLAR = 7, (0x6A, 0x6B, 0x6C, 0x6D)                    # where the pillar is: set, tiles


def rocks(b, bank):
    """their pictures, into bank 03"""
    for y in range(16):
        for x in range(16):
            q, bit = 2 * (y > 7) + (x > 7), 7 - x % 8
            ground = 2 * 0x800 + 16 * (0x0B, 0x0C, 0x1B, 0x1C)[q] + y % 8        # (the floor's four tiles)
            c = ".#-%o".index(ROCK[y][x]) - 1
            c = c if c >= 0 else bank[ground] >> bit & 1 | (bank[ground + 8] >> bit & 1) << 1
            to = 2 * 0x800 + 16 * OWN_SQUARES[2][1][q] + y % 8
            assert not b[to] >> bit & 1 and not b[to + 8] >> bit & 1
            b[to] |= (c & 1) << bit
            b[to + 8] |= (c >> 1) << bit
    for k, to in zip(PILLAR[1], OWN_SQUARES[6][1]):
        b[6 * 0x800 + 16 * to:6 * 0x800 + 16 * to + 16] = bank[PILLAR[0] * 0x800 + 16 * k:PILLAR[0] * 0x800 + 16 * k + 16]
    return b


def own_squares(b):
    """bank 00: what the two squares are: not to be walked on, four tiles, the colours of the floor"""
    for n, (k, tiles, floor) in OWN_SQUARES.items():
        b[0x800 + 256 * n + 2 * k:0x802 + 256 * n + 2 * k] = bytes((1, 0))
        for q in range(4):
            b[0x1000 + 512 * n + 128 * q + k] = tiles[q]
        b[0x400 + 128 * n + k] = b[0x400 + 128 * n + floor]
    return b


# people of Dawn of Souls that the NES does not have, with unused numbers: (map, number, x, y, flags, picture).  Four teachers, whom
# the GBA has inside of Cornelia's inn, stand in its yard (two beside the door, two at the wall: nobody is in a way, and never more
# than three with the party in a line, as the NES shows eight sprites there); the Chancellor is beside the king
PEOPLE = [(0, 0x21, 10, 19, 0x40, 11), (0, 0x24, 12, 19, 0x40, 11), (0, 0x27, 9, 22, 0x40, 11), (0, 0x28, 13, 22, 0x40, 11), (24, 0x2D, 13, 5, 0xC0, 12)]


def more_people(bank):
    """bank 00 (what is on the maps, from $3400 on 15 x (number, x, y) for each; their pictures at $2E00)"""
    b = bytearray(bank)
    for m, k, x, y, f, pic in PEOPLE:
        o = next(o for o in range(0x3400 + 48 * m, 0x3400 + 48 * m + 45, 3) if not b[o])
        b[o:o + 3] = bytes([k, x | f, y])
        b[0x2E00 + k] = pic
    return bytes(own_squares(b))


def main():
    raw = open(sys.argv[1], "rb").read()
    if hashlib.sha1(raw).hexdigest() != SHA1:
        sys.exit("not the expected ROM: Final Fantasy (USA).nes, SHA-1 " + SHA1)
    prg = raw[16:]
    os.makedirs(sys.argv[2], exist_ok=True)
    for name, off, n in FILES:
        with open(os.path.join(sys.argv[2], name), "wb") as f:
            f.write({"bank_00.dat": more_people, "bank_03.dat": open_chests}.get(name, bytes)(prg[off:off + n]))


if __name__ == "__main__":
    main()
