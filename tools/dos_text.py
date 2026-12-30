"""Take the names and the script of Dawn of Souls out of the user's own GBA ROM
and write them in the form the NES code uses.

Usage: python3 -I tools/dos_text.py <Final Fantasy (USA).nes> <Dawn of Souls.gba> <outdir>

This file holds only message NUMBERS and how they are put together, no text.
Nothing of the output is ever committed (src/gba/ is ignored).

Dialogue: the GBA kept the numbers of the NES dialogue ($01-$FF); the event
scenes have their own numbers from $100. DIALOGUE says which GBA messages make
up each NES dialogue, EXTRA adds the ones the NES game did not have.
"""
import os
import pickle
import struct
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soc
import soc_monsters

G_MSG = 0x211770          # u32 pointers, by message number
G_ITEM = 0x19E818         # 12 bytes: name, name, description
G_KEY = 0x19E65C          # the same: Lute (item 01) first
G_WEAPON = 0x19EA28       # the same
G_ARMOR = 0x19ED34
G_SPELL = 0x1A1658        # 8 bytes: name, description; 32 white, 32 black, enemy attacks
G_SHOP = 0xEDF1EC         # u32 pointers to the lines of the shopkeepers
G_ENDING = (0x1D871C, 0x1D88F4)     # u32 pointers, 0 between paragraphs
G_BRIDGE = (0x1D9228, 0x1D9274)
G_INTRO = (0x1D8E60, 0x1D8E6C, 0x1D8E78, 0x1D8E84, 0x1D8E90, 0x1D8E9C, 0x1D8EA8, 0x1D8EB4)
G_MONSTER = 0x1DDD38      # u32 pointers
G_CLASS = 0x1DA938
G_CLASSTEXT = 0x1E1690   # u32 pointers: what the six classes are good at (the screen of a new game)

COLS, ROWS = 25, 8        # text area of the dialogue box; the last column is
WIDTH = 24                # kept for the "more" arrow

# --- tiles -----------------------------------------------------------------
TILE = {c: 0x80 + i for i, c in enumerate("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")}
TILE.update({" ": 0xFF, "'": 0xBE, ",": 0xBF, ".": 0xC0, "-": 0xC2, "\u2025": 0xC3, "!": 0xC4, "?": 0xC5,
             "/": 0x7A, "%": 0xE0})
NEW = {                   # new letters, one byte per line (white on the box colour)
    ":": "0000606000606000", '"': "0066664400000000", "*": "0010543854100000", "\u2014": "00000000ff000000",
    "(": "0018303030301800", ")": "0030181818183000", "&": "003048304a443a00", "+": "000010107c101000",
    ";": "0000606000602040", "\u25bc": "000000fe7c381000",
}
REDRAWN = {               # two NES letters that do not read well in long texts
    "\u2025": "0000000000006666", "g": "00001f36361e063c",      # dots on the line; a g that is not a delta
}
for _i, _c in enumerate(NEW):
    TILE[_c] = 0xC6 + _i
TILE["\u2192"] = 0xD4                       # an arrow, in the place of an icon that nothing uses now
CTL = {"\n": 1, "\f": 2, "\x03": 3}
PAIR = list(range(0x04, 0x7A)) + list(range(0xD4, 0xF7))     # codes free for pairs of codes

# --- which messages --------------------------------------------------------
DIALOGUE = {
    0x02: [0x120, 0x127], 0x04: [0x130, 0x131], 0x05: [0x132], 0x06: [0x129, 0x006, 0x10A],
    0x08: [0x220, 0x008, 0x221], 0x09: [0x222, 0x224], 0x0C: [0x150, 0x151], 0x0E: [0x152, 0x153, 0x154],
    0x12: [0x1F0, 0x1F1, 0x1F2], 0x14: [0x1E0, 0x1E4, 0x1E1, 0x1E5, 0x1E8],
    0x16: [0x1E9, 0x1EA, 0x1EB, 0x1EC, 0x1ED], 0x19: [0x214, 0x215, 0x216],
    0x1C: [0x230, 0x231, 0x232, 0x233, 0x234, 0x235], 0x1D: [0x140, 0x141], 0x1E: [0x219, 0x21A],
    0x20: [0x1D0, 0x1D1, 0x1D2], 0x23: [0x1C1, 0x1C0, 0x1C2], 0x26: [0x170, 0x171, 0x172],
    0x27: [0x027, 0x241], 0x2A: [0x217, 0x218], 0x2B: [0x1B0, 0x1B1], 0x2E: [0x190, 0x191, 0x192],
    0x2F: [0x193, 0x194], 0x30: [0x195, 0x196], 0x45: [0x096], 0x46: [0x110], 0x6F: [0x077],
    0xCD: [0x0CD, 0x240], 0xFA: [0x145, 0x143, 0x144], 0xFB: [0x1A0, 0x1A1], 0xFC: [0x180, 0x181],
    0xFD: [0x204, 0x201],
}
FROM_NES = (0xF7,)        # the GBA has no message for this
SILENT = (0x00,)          # "Nothing here.": no box at all, as on the GBA
EXTRA = [
    ("KING_FIRST", [0x121, 0x122, 0x123, 0x124, 0x125, 0x126]),
    ("SMITH_DONE", [0x014]),
    ("AIR_FIRE", [0x202, 0x201]), ("FIRE_123", [0x1A2, 0x1A1]), ("AIR_WATER", [0x203, 0x201]),      # (even and odd numbers are in
    ("FIRE_WATER", [0x1A4, 0x1A1]), ("AIR_123", [0x200, 0x201]), ("FIRE_AIR", [0x1A3, 0x1A1]),        #  two banks: both have to fit)
    ("DANCE_BRIDGE", [0x111]), ("DANCE_SHIP", [0x112]), ("DANCE_MATOYA", [0x11A]), ("DANCE_CROWN", [0x113]),
    ("DANCE_ASTOS", [0x114]), ("DANCE_EYE", [0x115]), ("DANCE_TONIC", [0x116]), ("DANCE_KEY", [0x117]),
    ("DANCE_CANAL", [0x118]), ("DANCE_DANCE", [0x119]),
    ("SAGE_SHIP", [0x250]), ("SAGE_CRYSTAL", [0x257]), ("SAGE_CANOE", [0x251]), ("SAGE_AIRSHIP", [0x252]),
    ("SAGE_CRESCENT", [0x256]), ("SAGE_DRAGON", [0x253]), ("SAGE_TAIL", [0x255]),
    ("CHANCELLOR", [0x019]), ("GEAR", [0x226]), ("ASK_GEAR", [0x225]), ("MAGIC", [0x228]), ("ASK_MAGIC", [0x227]),
    ("ITEMS", [0x22A]), ("ASK_ITEMS", [0x229]), ("MONSTERS", [0x22C]), ("ASK_MONSTERS", [0x22B]),
    ("ASK_BARREL", [0x173]), ("SAGE_TRIALS", [0x254]), ("PERMISSION", [0x100]),
    ("PRINCE_SLEEPS", [0x012]),                 # (0x10 is what everybody else says who sleeps)
    ("SPARE", [0x010]),                         # (not used: with an odd number of them the two banks of the texts are about equally full)
]
# the teachers speak of commands that are a button here
OUR_WAY = [('Selecting "Optimal" will', 'Pressing SELECT there will'), ('You can use the "Discard" command to', 'You can press SELECT there to')]
# talk data of map objects that say something else than on the NES: (object, byte, dialogue)
TALKDATA = [(0x74, 1, 0x9D), (0x22, 2, 0x39), (0x37, 1, 0x38), (0x38, 1, 0x3A), (0x5C, 1, 0x71)]


class Rom:
    def __init__(self, nes, gba):
        self.p, self.g = nes[16:], gba
        dte = 0x3F050
        self.d2, self.d1 = self.p[dte:dte + 0x50], self.p[dte + 0x50:dte + 0xA0]

    def z(self, o):
        """GBA text at offset o, as plain characters"""
        g, s = self.g, ""
        while g[o]:
            if g[o] == 0x87:                    # (an icon)
                o += 2
            elif 0x81 <= g[o] <= 0x9F:
                s += g[o:o + 2].decode("cp932")
                o += 2
            else:
                s += chr(g[o])
                o += 1
        s = unicodedata.normalize("NFKC", s)
        for a, b in (("\u2019", "'"), ("\u201d", '"'), ("\u201c", '"'), ("\u2010", "\u2014")):
            s = s.replace(a, b)
        return s

    def ptr(self, o):
        a = struct.unpack_from("<I", self.g, o)[0]
        assert a >> 24 == 8, "%X is not a pointer" % o
        return a & 0xFFFFFF

    def msg(self, n):
        s = self.z(self.ptr(G_MSG + 4 * n))
        assert s.strip().upper().lstrip("0") != "%X" % n, "message %X is empty" % n
        return s

    def nes_dialogue(self, n):
        o = 0x28000 + struct.unpack_from("<H", self.p, 0x28000 + 2 * n)[0] - 0x8000
        inv = {v: k for k, v in TILE.items()}
        s = ""
        while self.p[o]:
            c = self.p[o]
            if 0x1A <= c < 0x6A:
                s += inv[self.d1[c - 0x1A]] + inv[self.d2[c - 0x1A]]
            else:
                s += "\n" if c in (1, 5) else inv[c]
            o += 1
        return s


def tiles(s):
    """characters -> tile numbers; two dots share one tile"""
    s = s.replace("..", "\u2025")
    return [CTL[c] if c in CTL else TILE[c] for c in s]


def width(s):
    n = 0
    for c in s.replace("..", "\u2025"):
        n += 14 if c == "\x03" else 1          # the longest item name
    return n


def paragraphs(s):
    """The GBA box has three lines, so a message is a row of three-line screens.
    Inside a screen a line end is only a wrap, unless the next word would still
    have fitted."""
    s = s.replace("%0", "\x03").rstrip("\n ")
    lines = s.split("\n")
    out, cur = [], ""

    def flush():
        nonlocal cur
        if cur.strip():
            out.append(cur.strip())
        cur = ""

    for i, ln in enumerate(lines):
        if i % 3 == 0 and cur and cur.rstrip()[-1] in '.!?"\u2014*':
            flush()
        if not ln.strip():
            flush()
            continue
        if cur:
            prev = lines[i - 1]
            room = 38 - len(prev)
            if prev.rstrip()[-1:] in "!?.*" and len(ln.split()[0]) + 6 < room:
                flush()
        cur += (" " if cur else "") + ln.strip()
    flush()
    return out


def wrap(par):
    lines, cur = [], ""
    words = par.replace("\u2014", "\u2014\u200b").split(" ")
    parts = []
    for w in words:                             # a line may also end after a dash
        bits = [b for b in w.split("\u200b") if b]
        for k, b in enumerate(bits):
            parts.append((b, k == 0))
    for w, space in parts:
        t = cur + (" " if cur and space else "") + w
        if width(t) <= WIDTH:
            cur = t
        else:
            assert cur, par
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def pages(messages):
    """paragraphs -> pages of up to 8 lines. Two paragraphs share a page when
    both fit with a blank line between them."""
    out, page = [], []
    for m in messages:
        for par in paragraphs(m):
            ls = wrap(par)
            assert len(ls) <= ROWS, par
            if page and len(page) + 1 + len(ls) <= ROWS:
                page += [""] + ls
            else:
                if page:
                    out.append(page)
                page = ls
    out.append(page)
    return out


def pack(texts):
    """byte-pair codes, one after the other the most frequent pair"""
    seqs = [list(t) for t in texts]
    table, depth = {}, {}
    for code in PAIR:
        cnt = {}
        for q in seqs:
            last = None
            for a, b in zip(q, q[1:]):
                if a < 4 or b < 4:
                    last = None
                    continue
                if a == b and last == (a, b):    # aaa holds only one pair aa
                    last = None
                    continue
                cnt[(a, b)] = cnt.get((a, b), 0) + 1
                last = (a, b)
        cnt = {k: v for k, v in cnt.items() if max(depth.get(k[0], 0), depth.get(k[1], 0)) < 9}
        best = max(cnt, key=lambda k: (cnt[k], k))
        if cnt[best] < 4:
            break
        table[code] = best
        depth[code] = 1 + max(depth.get(best[0], 0), depth.get(best[1], 0))
        for i, q in enumerate(seqs):
            r, j = [], 0
            while j < len(q):
                if j + 1 < len(q) and (q[j], q[j + 1]) == best:
                    r.append(code)
                    j += 2
                else:
                    r.append(q[j])
                    j += 1
            seqs[i] = r
    return seqs, table


def dialogue(rom, put):
    entries = []
    for n in range(256):
        if n in SILENT:
            entries.append([""])
        elif n in FROM_NES:
            entries.append([rom.nes_dialogue(n)])
        else:
            entries.append([rom.msg(m) for m in DIALOGUE.get(n, [n])])
    for name, ms in EXTRA:
        entries.append([rom.msg(m) for m in ms])
        for a, b in OUR_WAY:                    # (what a button does here)
            entries[-1] = [m.replace(a, b) for m in entries[-1]]
        if name[:4] == "ASK_":
            entries[-1][-1] += "\n\nA: Yes   B: No"
    for ms, ask in pickle.load(open(os.path.join(sys.argv[3], "soc_texts.pkl"), "rb")):       # (the extra dungeons: soc.py)
        ms = [rom.msg(m).replace("%s: %d", "\x03").replace("%2d", "\x03").replace("%d", "\x03") for m in ms]
        if ask:
            ms[-1] += ("\nA: Yes   B: No", "\nA: Right   B: Left")[ask - 1]
        if len(entries) == 256 + len(EXTRA) + soc.FIRST_TEXTS:
            entries += [[""]] * (512 - len(entries))
        entries.append(ms)
    assert len(entries) <= 1024
    plain = []
    for ms in entries:
        pg = pages(ms) if ms != [""] else [[""]]
        plain.append("\f".join("\n".join(p) for p in pg))
    seqs, table = pack([tiles(t) for t in plain])
    first, second = bytearray(256), bytearray(256)
    for c in PAIR:
        first[c], second[c] = table.get(c, (0xFF, 0xFF))
    # four banks: up to $1FF even numbers in the first, odd ones in the second; from $200 on the same in the others
    for b in range(4):
        data, ptr = bytearray(), []
        for q in seqs[512 * (b >> 1):512 * (b >> 1) + 512][b & 1::2]:
            ptr.append(len(data))
            data += bytes(q) + b"\0"
        put("dlg%d.bin" % b, data)
        put("dlg%d_lo.bin" % b, [x & 255 for x in ptr])
        put("dlg%d_hi.bin" % b, [x >> 8 for x in ptr])
        print("dialogue bank %d: %d texts, %d bytes" % (b, len(ptr), len(data)))
    put("dlg_pair1.bin", first)
    put("dlg_pair2.bin", second)
    inc = ["; dialogue numbers of tools/dos_text.py ($100 and up: dlg_hi = 1)"]
    inc += ["DLGX_%-13s = $%02X" % (nm, i) for i, (nm, _) in enumerate(EXTRA)]
    inc += ["DLGX_COUNT = %d" % len(EXTRA)]
    inc += ["DLG_COLON = $%02X" % TILE[":"]]
    names_ = [rom.z(rom.ptr(G_MONSTER + 4 * m)) for m in (66, 67, 68, 106, 107, 153, 154, 171, 172)]      # the dragons of Bahamut
    put("soc_kindnames.bin", b"".join(bytes(tiles(n))[:15].ljust(16, b"\0") for n in names_))
    inc += ["DLG_ARROW = $%02X" % TILE["\u25bc"], "DLG_COLS = %d" % COLS, "DLG_ROWS = %d" % ROWS]
    put("dlg.inc", ("\n".join(inc) + "\n").encode())
    put("dlg_plain.txt", ("\n\0\n".join(plain)).encode())      # for the tests
    td = bytearray(rom.p[0x395D5:0x395D5 + 0x340])
    for obj, k, v in TALKDATA:
        td[4 * obj + k] = v
    put("talkdata.bin", td)


def font(rom, put):
    """the NES letters plus the new ones, tiles $80-$FF"""
    f = bytearray(rom.p[0x24800:0x25000])
    for c, h in list(NEW.items()) + list(REDRAWN.items()) + [("\u2192", "000010087e081000")]:
        o = (TILE[c] - 0x80) * 16
        f[o:o + 16] = bytes.fromhex(h) + b"\xff" * 8
    for new, old in ((0xEB, 0xC8), (0xEC, 0xC9)):       # "leep" of the battle's "Asleep" moves to unused tiles
        f[(new - 0x80) * 16:(new - 0x7F) * 16] = rom.p[0x24000 + old * 16:0x24010 + old * 16]
    put("font.bin", f)


# --- names (bank 0A) -------------------------------------------------------
NAME_LEN = 15
SHORTER = {"Full-Life": "FullLife"}        # the magic menus have 8 letters per spell
ITEM, WEP, ARM = 0x16, 0x41, 0x81          # the first number of each kind


def names(rom, put):
    """bank 0A: strings from $8000, pointers at $B500 (monsters), $B600 (enemy
    attacks), $B700 (items, gear, classes) and $B900 (spells)"""
    s = lambda o: rom.z(rom.ptr(o))
    item, spell = [""] * 256, []
    for i in range(1, 0x12):
        item[i] = s(G_KEY + 12 * (i - 1))
    for i in range(43):
        item[ITEM + i] = s(G_ITEM + 12 * i)
    for i in range(64):
        item[WEP + i] = s(G_WEAPON + 12 * i)
    for i in range(70):
        item[ARM + i] = s(G_ARMOR + 12 * i)
    for i in range(64):
        n = s(G_SPELL + 8 * ((i // 8) * 4 + i % 4 + (32 if i & 4 else 0)))
        spell.append(SHORTER.get(n, n))
        assert len(spell[i]) <= 8, n
    for i in range(12):
        item[0xF0 + i] = s(G_CLASS + 4 * i)
    attack = [s(G_SPELL + 8 * (64 + i)) for i in range(26 + soc_monsters.NEW_ATTACKS)]
    monster = [s(G_MONSTER + 4 * i) for i in range(195)]
    assert (item[1], item[ITEM], item[ITEM + 15], item[WEP + 38], item[ARM + 64], spell[4], spell[63], item[0xFB]) == \
        ("Lute", "Potion", "Sleeping Bag", "Excalibur", "Protect Ring", "Fire", "Kill", "Black Wizard"), item
    data, where = bytearray(), {}

    def add(raw):
        raw = bytes(raw) + b"\0"
        if raw not in where:
            where[raw] = 0x8000 + len(data)
            data.extend(raw)
        return where[raw]

    def tab(l):
        for n in l:
            assert len(n) <= NAME_LEN, n
        return [add(tiles(n)) for n in l]

    pm, pa, pi, ps = tab(monster), tab(attack), tab(item), tab(spell)
    for i in range(0xFC, 0x100):                # "HP" and the ailments of the main menu: as they were
        o = 0x28000 + struct.unpack_from("<H", rom.p, 0x2B700 + 2 * i)[0] - 0x8000
        pi[i] = add(rom.p[o:rom.p.index(0, o)])
    assert len(data) <= 0x1A00                  # ($9A00-$B4FF: floors of the extra dungeons, tools/soc.py)
    bank = data + b"\xff" * (0x3500 - len(data))
    for l, size in ((pm[:128], 256), (pa, 256), (pi, 512), (ps, 128), (pm[128:], 134)):
        bank += struct.pack("<%dH" % len(l), *l).ljust(size, b"\xff")
    put("names.bin", bank)
    put("names_end.inc", b"NAMES_END = $%04X\n" % len(data))
    put("names_plain.txt", "\n".join(["I%02X %s" % x for x in enumerate(item)] + ["S%02X %s" % x for x in enumerate(spell)] + ["A%02X %s" % x for x in enumerate(attack)]
                                     + ["M%02X %s" % x for x in enumerate(monster)]).encode())
    print("names: %d bytes" % len(data))


# --- strings of the menus, shops and story: "complex strings" ----------------
#   \n = one line down, \r = two lines down, <xx> = a code or tile in hex.
#   [..] = GBA text: M message, D item description (by NES item), S spell
#   description (by NES spell), P shop line. Words of the interface itself are here.
HYPHEN = {"Welcome!": "Welcome", "warrior!": "war-rior!", "resurrect": "resur-rect", "anymore": "any-more",
          "Pleasant": "Pleas-ant", "Anything": "Any-thing", "anything": "any-thing", "services.": "serv-ices.", "interests": "inter-ests"}
SHOP = [
    "Weapons", " Armor", "W.Magic", "B.Magic", " Clinic", "  Inn", " Items", "Caravan", " G", "[P10]",
    "Buy\rSell\rExit", "Buy\rExit", "[P13]", "[P12]", "\rOK?", "Yes\rNo", "[P14]", "How\nmany?", "Not\nsaved:\nno\nempty\nfile.\nSave in\nthe\nmenu.", "[P11]",
    "", "[P17]", "[P16]", "[P24]", "[P22]", "[P27]", "[P28]", "Welcome\nRest\nhere\nand\nsave?", "[M105]",
    "Hold\nRESET\nwhile\nyou\nturn\nthe\npower\noff.", "Nothing\nto sell.", "", "[M107]", "[M101]", "[P26]", "[M108]", "", "[P20]",
]
OUTDOORS = 1                # line of the description that says where it can be used
MENU = {
    0x01: "<04> G", 0x03: "Items", 0x04: "You have nothing.",
    0x05: "The lute shatters the seal!\nA stairway appears.", 0x06: "[D01]", 0x07: "[D02]", 0x08: "[D03]", 0x09: "[D04]",
    0x0A: "[D05]", 0x0B: "[D06]", 0x0C: "[D07]", 0x0D: "[D08]", 0x0E: "[D09]",
    0x0F: "The slab is lifted.\nA stairway appears.", 0x10: "[D0A]",
    0x11: "The levistone glows...\nAn airship rises from the\nsand!", 0x12: "[D0B]", 0x13: "[D0C]", 0x14: "[D0D]", 0x15: "[D0E]",
    0x16: "A faerie comes out of the\nbottle and flies away.", 0x17: "It is empty.", 0x18: "[D10]", 0x19: "[D11]",
    0x1A: "HP restored. Save the game?\nA: Yes\nB: No", 0x1B: "[D25]", 0x1C: "HP restored. Save the game?\nA: Yes\nB: No",
    0x1D: "[D26]", 0x1E: "HP and MP restored.\nSave the game?\nA: Yes   B: No", 0x1F: "[D27]",
    0x20: "Use it on whom?", 0x21: "Use it on whom?", 0x22: "Use it on whom?",
    0x23: "<10><00>", 0x24: "   <10><01>", 0x25: "Lv <10><03>",
    0x26: " HP          <10><05>/<10><06>\r MP          <10><2C>/<10><2D>\r EXP          <10><04>\r Next          <10><42>",
    0x27: " STR  <10><07>\r AGL  <10><08>\r INT  <10><09>\r STA  <10><0A>\r LCK  <10><0B>",
    0x28: " Attack      <10><3C>\r Accuracy    <10><3D>\r Defense     <10><3E>\r Evasion     <10><3F>",
    0x29: "<10><00>",
    0x2B: "Cast it on whom?", 0x2C: "Cast it on the whole party?\nA: Yes   B: No", 0x2D: "Cast it on whom?", 0x2E: "Cast it on whom?",
    0x2F: "[S26]", 0x30: "Cast it on whom?", 0x31: "[S29]", 0x32: "Not enough MP.", 0x33: "It has no effect here.",
    0x34: "\n\nSave here?\nA: Yes   B: No",
    0x35: "Use it on the whole\nparty?\nA: Yes   B: No",
    0x36: "Leave this place?\nA: Yes   B: No",
    0x37: "Not saved: all three files\nhave other games. Use Save\nin the menu.",
    0x38: "SELECT: Key Items", 0x39: "SELECT: Items",
    0x3A: "Forget this spell for good?\nA: Yes   B: No", 0x3B: "A: name   B: class", 0x3D: "SELECT: any name  START: go", 0x3E: "Ready?   A: Yes   B: No", 0x3C: "SELECT: forget a spell",
    0x3F: "Game saved.",
}
BATTLE = {
    1: "HP restored!", 2: "Defense up!", 3: "Evasion up!", 4: "Asleep", 5: "Evasion down!", 6: "Sight recovered",
    7: "Silenced", 8: "Lightning resisted!", 9: "Blinded", 10: "Attack up!", 11: "Slowed!", 12: "Fire resisted!", 13: "Paralyzed",
    14: "Poison cured", 15: "Terrified!", 16: "Ice resisted!", 17: "Silence cured", 18: "Speed up!", 19: "Confused", 20: "Poisoned",
    21: "Erased!", 22: "The earth opens up!", 23: "Paralyzed", 24: "HP fully restored!", 25: "Death resisted!", 26: "Petrified",
    27: "Attack up!", 28: "All attacks resisted!", 29: "Resistance lost!", 30: "Time stops!", 31: "Banished!", 32: "Defeated!",
    33: "No effect.", 34: "Preemptive strike!", 35: "Ambushed!", 36: "Can't escape!", 37: "Ran away", 38: "Close call...",
    39: "Woke up", 40: "Sleeping", 41: "Cured!", 42: "Paralyzed", 43: " Hits!", 44: "Critical hit!", 45: "Magic blocked",
    46: "DMG", 47: "Stopped", 48: "Level up!", 49: "Max HP", 50: " pts.", 51: "Strength", 52: "Agility", 53: "Intelligence",
    54: "Stamina", 55: "Luck", 56: " up", 57: "", 58: "", 59: " down", 60: "defeated", 61: "Monsters ", 62: "'s party ", 63: "Defeated!",
    64: "Missed!", 65: "     ", 66: "<E6><E7><E8><E9>", 67: "<E2><E3><E4><E5>", 68: "Dark", 69: "Stun", 70: "<8A><EA><EB><EC>", 71: "Mute",
    72: "HP  ", 73: " EXP", 74: "No effect.", 75: "Silence", 76: "Confused", 77: "Poison gas!", 78: "Nothing happens",
    79: "MP restored!", 80: "HP and MP restored!", 81: "Max HP up!", 82: "Max MP up!", 83: "Accuracy up!",
}


class Strings:
    """complex strings of all menus, packed with the 80 pair codes $1A-$69"""

    def __init__(self, rom):
        self.rom, self.sets = rom, {}

    def text(self, spec, wd):
        """replace [..] by GBA text, wrapped to wd columns"""
        r = self.rom
        if not spec.startswith("["):
            return spec
        k, n = spec[1], spec[2:-1]
        if k == "M":
            s = r.msg(int(n, 16)).split("\n\n")[0]
            if wd < 10:                                     # (the shopkeepers have little room: one sentence)
                s = s.replace("\n", " ").split(". ")[0]
                s += "" if s[-1] in ".!?" else "."
        elif k == "P":
            s = r.z(r.ptr(G_SHOP + 4 * int(n)))
        elif k == "S":
            i = int(n, 16)
            s = r.z(r.ptr(G_SPELL + 8 * ((i // 8) * 4 + i % 4 + (32 if i & 4 else 0)) + 4))
        else:
            i = int(n, 16)
            o = G_KEY + 12 * (i - 1) if i < 0x16 else G_ITEM + 12 * (i - 0x16)
            s = r.z(r.ptr(o + 8))
            if i in (0x25, 0x26, 0x27):
                s = s.split("\n")[OUTDOORS]
        out, cur = [], ""
        for w in s.replace("\n", " ").split():
            parts = HYPHEN.get(w, w).split("-") if len(w) > wd else [w]
            for j, part in enumerate(parts):
                if j + 1 < len(parts):
                    part += "-"
                if cur and len(cur) + 1 + len(part) <= wd:
                    cur += " " + part
                else:
                    if cur:
                        out.append(cur)
                    cur = part
        out.append(cur)
        assert max(map(len, out)) <= wd, out
        return "\n".join(out)

    def fold(self, s, wd):
        return "\n".join(fold(s.replace("\n", " "), wd))

    def codes(self, s):
        out, i = [], 0
        while i < len(s):
            c = s[i]
            if c == "<":
                out.append(int(s[i + 1:i + 3], 16) + 0x100)     # 0x100: not text
                i += 4
                continue
            if s[i:i + 2] == ".." :
                out.append(TILE["\u2025"])
                i += 2
                continue
            out.append({"\n": 0x105, "\r": 0x101}.get(c) or TILE[c])
            i += 1
        return out

    def add(self, name, texts, wd, ht=99):
        l = []
        for s in texts:
            s = self.text(s, wd)
            assert s.count("\n") + 2 * s.count("\r") < ht, (name, s)
            l.append(self.codes(s))
        self.sets[name] = l

    def write(self, put, limit):
        alls = [q for l in self.sets.values() for q in l]
        seqs, table = [list(q) for q in alls], {}
        for code in range(0x1A, 0x6A):                          # (one level only: DrawComplexString)
            cnt = {}
            for q in seqs:
                last = None
                for a, b in zip(q, q[1:]):
                    ok = 0x7A <= a < 0x100 and 0x7A <= b < 0x100
                    if ok and not (a == b and last == (a, b)):
                        cnt[(a, b)] = cnt.get((a, b), 0) + 1
                        last = (a, b)
                    else:
                        last = None
            best = max(cnt, key=lambda k: (cnt[k], k))
            table[code] = best
            for i, q in enumerate(seqs):
                r, j = [], 0
                while j < len(q):
                    if j + 1 < len(q) and (q[j], q[j + 1]) == best:
                        r.append(code)
                        j += 2
                    else:
                        r.append(q[j])
                        j += 1
                seqs[i] = r
        put("dte1.bin", [table[c][0] for c in range(0x1A, 0x6A)])
        put("dte2.bin", [table[c][1] for c in range(0x1A, 0x6A)])
        i = 0
        for name, l in self.sets.items():
            n = len(l)
            blob, off = bytearray(), []
            seen = {}
            for q in seqs[i:i + n]:
                b = bytes(x & 255 for x in q) + b"\0"
                if b not in seen:
                    seen[b] = len(blob)
                    blob += b
                off.append(seen[b])
            i += n
            # the pointers are made by the assembler: base + offset
            inc = ["  .WORD * + %d" % (2 * (n - k) + o) for k, o in enumerate(off)] if n > 1 else []
            inc += ["  .BYTE " + ",".join("$%02X" % x for x in blob[k:k + 24]) for k in range(0, len(blob), 24)]
            put(name + ".inc", ("\n".join(inc) + "\n").encode())
            size = 2 * n + len(blob)
            print("%s: %d strings, %d bytes" % (name, n, size))
            assert size <= limit.get(name, 0x4000), name


def story_paragraphs(rom, rng):
    out, cur = [], []
    for o in range(rng[0], rng[1] + 8, 4):
        a = struct.unpack_from("<I", rom.g, o)[0]
        if a >> 24 == 8 and o <= rng[1]:
            s = rom.z(a & 0xFFFFFF)
            if s.strip():
                cur.append(s.strip())
                continue
        if cur:
            out.append(" ".join(cur))
            cur = []
    return out


def fold(s, wd):
    out, cur = [], ""
    for w in s.replace("\u2014", "\u2014 ").split():
        t = cur + ("" if not cur or cur.endswith("\u2014") else " ") + w
        if len(t) <= wd:
            cur = t
        else:
            out.append(cur)
            cur = w
    return out + [cur]


def story(rom, st):
    """bridge scene and ending: pages of 16 x 8, a paragraph can take two pages.
    Two short paragraphs share a page."""
    allp, last = [], []
    for rng in (G_BRIDGE, G_ENDING):
        page = []
        for par in story_paragraphs(rom, rng):
            ls = fold(par, 16)
            if page and len(page) + 1 + len(ls) <= 8:
                page += [""] + ls
                continue
            if page:
                allp.append(page)
            while len(ls) > 8:
                k = next((k for k in range(8, 3, -1) if ls[k - 1][-1] in ".,"), 8)
                allp.append(ls[:k])
                ls = ls[k:]
            page = ls
        allp.append(page)
        last.append(len(allp))
    st.add("story", ["\n" * ((8 - len(p)) // 2) + "\n".join(p) for p in allp], 16, 8)
    return last


def intro(rom, st):
    rows = []
    for o in G_INTRO:
        s = rom.z(rom.ptr(o)).strip()
        ls = fold(s.replace("\n", " "), 28)
        rows += ([""] if len(ls) > 1 or not rows or rows[-1] == "" else []) + ls
        if len(ls) > 1:
            rows += [""]
    rows = [r for i, r in enumerate(rows) if r or (i and rows[i - 1])]
    while rows[-1] == "":
        rows.pop()
    while rows[0] == "":
        rows.pop(0)
    assert len(rows) <= 25, len(rows)
    top = (25 - len(rows)) // 2
    st.add("intro", ["\n" * top + "\n".join(" " * ((30 - len(r)) // 2) + r if r else "" for r in rows)], 30, 26)


G_PLACE = 0x21F284          # u32 pointer, 32 bytes per map
# the GBA map that has the name of each NES map; the last one is the world map
PLACES = [58, 98, 7, 106, 47, 71, 17, 112, 56, 6, 88, 77, 31, 1, 41, 66, 85, 85, 83, 87, 97, 55, 89, 80,
          57, 78, 79, 90, 91, 2, 3, 4, 5, 42, 43, 45, 46, 67, 69, 84, 81, 82, 23, 24, 25, 28,
          30, 92, 93, 94, 95, 96, 32, 33, 34, 35, 36, 37, 38, 39, 40, 0]


def menus(rom, put):
    st = Strings(rom)
    st.add("places", [rom.z(rom.ptr(G_PLACE + 32 * n - (4 if n == 0 else 0))).replace("\n", " ") for n in PLACES] + [d["name"] for d in soc.DUNGEONS], 21, 1)
    st.add("shoptext", SHOP, 8, 10)
    st.add("menutext", [MENU.get(i, "") for i in range(0x40)], 28)
    d = lambda o: rom.z(rom.ptr(o + 8))         # the descriptions, for the menu and the shops
    # (always 4 lines of 20 letters: the next one covers it)
    pad = lambda s: "\n".join(l.ljust(20) for l in (s.split("\n") + [""] * 4)[:4])
    st.add("geardesc", [pad("") if o is None else pad(st.fold(d(o), 20)) for o in [None] + [G_KEY + 12 * k for k in range(21)]
                        + [G_ITEM + 12 * k for k in range(43)] + [G_WEAPON + 12 * k for k in range(64)]
                        + [G_ARMOR + 12 * k for k in range(70)] + [None]], 20, 4)
    st.add("btltext", [BATTLE[i] for i in range(1, 84)], 22, 1)
    lines = [[l.replace("\u2212", "-").ljust(22) for l in rom.z(rom.ptr(G_CLASSTEXT + 4 * k)).split("\n")] for k in range(6)]
    assert all(len(l) == 2 and max(map(len, l)) == 22 for l in lines), lines
    q = [bytes(x & 255 for x in st.codes("\n".join(l))) + b"\0" for l in lines]     # (no pair codes: a bank with room)
    put("classtext.inc", ("lut_ClassText: .word %s\n" % ", ".join("ClassText%d" % k for k in range(6))
                          + "".join("ClassText%d: .byte %s\n" % (k, ",".join("$%02X" % c for c in x)) for k, x in enumerate(q))).encode())
    last = story(rom, st)
    intro(rom, st)
    plain = {k: l for k, l in st.sets.items()}
    btl = st.sets.pop("btltext")                # the battle has its own drawing routine: no pair codes
    st.write(put, {"story": 0x600, "intro": 0x200})
    n, blob, off = len(btl), bytearray(), []
    for q in btl:
        off.append(len(blob))
        blob += bytes(x & 255 for x in q) + b"\0"
    inc = ["  .WORD * + %d" % (2 * (n - k) + o) for k, o in enumerate(off)]
    inc += ["  .BYTE " + ",".join("$%02X" % x for x in blob[k:k + 24]) for k in range(0, len(blob), 24)]
    put("btltext.inc", ("\n".join(inc) + "\n").encode())
    print("btltext: %d bytes" % (2 * n + len(blob)))
    put("story_last.inc", ("lut_Bridge_LastPage:  .BYTE %d\nlut_Ending_LastPage:  .BYTE %d\n" % tuple(last)).encode())


def main():
    nes, gba, out = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read(), sys.argv[3]
    os.makedirs(out, exist_ok=True)

    def put(name, data):
        open(os.path.join(out, name), "wb").write(bytes(data))

    rom = Rom(nes, gba)
    font(rom, put)
    dialogue(rom, put)
    names(rom, put)
    menus(rom, put)


if __name__ == "__main__":
    main()
