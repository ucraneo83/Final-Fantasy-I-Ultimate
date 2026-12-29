"""The dialogues of the finished ROM, word by word, against the messages of the user's Dawn of Souls ROM; and which of the GBA's messages no
dialogue uses (UNUSED says why).  (What is on the screen: t_dialogue.py.)   python3 test/t_texts.py [-v]"""
import pickle
import re
from common import *
sys.path.insert(0, os.path.join(ROOT, "tools"))
import dos_text as D
import soc

NES, GBA_ = open(VANILLA, "rb").read(), open(os.path.expanduser("~/ff1-roms/ff12dos.gba"), "rb").read()
PRG = open(os.path.join(ROOT, "rom/Final Fantasy - Ultimate.nes"), "rb").read()[16:]
R = D.Rom(NES, GBA_)
CHAR = {v: k for k, v in D.TILE.items()}
CHAR.update({1: " ", 2: " ", 3: "\x03"})


def msgs(n):
    """the messages of the GBA that dialogue n is made of"""
    if n < 256:
        return None if n in D.SILENT + D.FROM_NES else D.DIALOGUE.get(n, [n])
    if n < 256 + len(D.EXTRA):
        return D.EXTRA[n - 256][1]
    k = n - 256 - len(D.EXTRA)
    if k >= soc.FIRST_TEXTS:
        k -= 512 - 256 - len(D.EXTRA) - soc.FIRST_TEXTS
        if k < soc.FIRST_TEXTS:
            return None                             # (numbers to spare)
    return SOC[k][0] if k < len(SOC) else None


SOC = pickle.load(open(os.path.join(ROOT, "src/gba/soc_texts.pkl"), "rb"))
PART = {n: open(os.path.join(ROOT, "src/gba", n), "rb").read() for n in ["dlg_pair1.bin", "dlg_pair2.bin"] + ["dlg%d%s.bin" % (b, e) for b in range(4) for e in ("_lo", "_hi", "")]}
AT = {n: PRG.find(d) for n, d in PART.items()}
check(all(a >= 0 for a in AT.values()) and all(len({AT["dlg%d%s.bin" % (b, e)] >> 14 for e in ("_lo", "_hi", "")}) == 1 for b in range(4)), "the texts are in the ROM, each part whole in its bank")
first, second = (PRG[AT[n]:][:256] for n in ("dlg_pair1.bin", "dlg_pair2.bin"))


def text(n):
    """dialogue n as the ROM has it"""
    b, k = (n >> 9) * 2 + (n & 1), (n & 511) >> 1
    o, out = AT["dlg%d.bin" % b] + (PRG[AT["dlg%d_lo.bin" % b] + k] | PRG[AT["dlg%d_hi.bin" % b] + k] << 8), []
    while PRG[o]:
        out.append(PRG[o])
        o += 1
    todo, s = out[::-1], ""
    while todo:
        c = todo.pop()
        if c in D.PAIR and (first[c], second[c]) != (0xFF, 0xFF):
            todo += [second[c], first[c]]
        else:
            s += CHAR[c]
    return s


words = lambda s: re.sub(r"\s+", " ", s.replace("\u2025", "..").replace("\u2026", "...")).strip()      # (two of three dots share a tile)
used, bad, n_, total = set(), 0, 0, 0
for n in range(256 + len(D.EXTRA) + (512 - 256 - len(D.EXTRA) - soc.FIRST_TEXTS) + len(SOC)):
    m = msgs(n)
    if not m:
        continue
    want = " ".join(R.msg(k) for k in m)
    for a, b in D.OUR_WAY:
        want = want.replace(a, b)
    want = words(re.sub(r"%s: %d|%2d|%d|%0", "\x03", want))
    got = words(re.sub(r"\s*A: (Yes|Right)\s+B: (No|Left)\s*$", "", text(n)))
    used |= set(m)
    n_ += 1
    total += len(want.split())
    if got != want:
        bad += 1
        check(False, "dialogue %03X\n   ours %r\n   GBA  %r" % (n, got, want))
check(bad == 0, "%d dialogues, %d words: the same as on the GBA" % (n_, total))
count = next(k for k in range(0x300, 0x2000) if GBA_[D.G_MSG + 4 * k + 3] != 8)
spare = []
for k in range(1, count):
    s = R.z(R.ptr(D.G_MSG + 4 * k)).strip()
    if k not in used and s.upper().lstrip("0") != "%X" % k and s:
        spare.append((k, s))
# "NOT USED ..."; the lines of the healers and the inn (ours: the texts of the shops, SHOP in tools/dos_text.py); "You obtain ..." after a chest (ours:
# "... obtained from the chest!", 0F0, for every thing); Matoya's words one by one (217: all of them); and seven that no script of the GBA shows
UNUSED = {*range(0x101, 0x10A), *range(0x10B, 0x110), 0x128, 0x142, 0x1F3, 0x210, 0x211, 0x212, 0x213, 0x22D, 0x272, 0x3A3, 0x3A9, 0x3AA, 0x3CB, 0x454}
rest = {k: s for k, s in spare if not s.startswith("NOT USED") and k not in UNUSED}
check(not rest, "%d messages on the GBA, %d in ours, and it is known why the others are not: %s" % (count, len(used), {"%03X" % k: s[:60] for k, s in rest.items()}))
done()
