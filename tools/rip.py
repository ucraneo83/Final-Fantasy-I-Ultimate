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


def main():
    raw = open(sys.argv[1], "rb").read()
    if hashlib.sha1(raw).hexdigest() != SHA1:
        sys.exit("not the expected ROM: Final Fantasy (USA).nes, SHA-1 " + SHA1)
    prg = raw[16:]
    os.makedirs(sys.argv[2], exist_ok=True)
    for name, off, n in FILES:
        with open(os.path.join(sys.argv[2], name), "wb") as f:
            f.write(prg[off:off + n])


main()
