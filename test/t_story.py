"""The whole game, played: New Game on the title screen, every step of the story on foot, by ship,
canoe and airship, every battle on the way fought, saving and loading between the chapters, to THE END.

  python3 test/t_story.py [first chapter [last chapter]] [-v]      (pictures: SHOTS=dir)

The harness only does this: after the first save the party gets the numbers and gear of a level 50 one
and the EXP for level 99 (so the first battle raises it there with the game's own code), and gil."""
import time
from common import *
from story import *

OUTD = os.path.expanduser("~/ff1-work/out/story")
os.makedirs(OUTD, exist_ok=True)
SHOTS = os.environ.get("SHOTS")
CH, MPB, BAG = lambda c: 0x6100 + 64 * c, lambda c: 0x6300 + 64 * c, 0x6020
T0 = time.time()
PROMOTED = [6, 7, 8, 9]                     # Knight, Ninja, Master, Red Wizard


def log(*a):
    if VERBOSE:
        print("%6.0fs " % (time.time() - T0), *a, flush=True)


def shot(p, name):
    if SHOTS:
        p.g.shot("%s/%s.png" % (SHOTS, name))


def has(p, name):
    return p.g.r(p.S["item_" + name])


def new_game():
    g = Game(sav=False)
    S = g.sym
    g.step(300), g.press("start"), g.step(100), g.press("a"), g.step(150)       # title, New Game
    for c in range(4):                                  # Warrior, Thief, Monk, Red Mage: a name each, next
        g.press("select"), g.step(30), g.press(("right", "down", "left", "up")[c]), g.step(30)
        if c == 1:
            g.press("left"), g.step(30), g.press("right"), g.step(30)
    names = [bytes(g.r(S["ptygen"] + 16 * c + 2 + k) for k in range(4)) for c in range(4)]
    g.press("start"), g.step(60), g.press("a"), g.step(60)
    p = Player(g, log=log)
    p.settle()
    check([g.r(CH(c)) for c in range(4)] == [0, 1, 2, 3] and [bytes(g.r(CH(c) + 2 + k) for k in range(4)) for c in range(4)] == names and len(set(names)) == 4,
          "new game: Warrior, Thief, Monk, Red Mage with four names")
    check(not p.on_map() and p.r("vehicle") == 1 and g.r24(0x601C) == 500 and g.r(S["cur_file"]) == 0, "on the world map with 500 gil, no file yet")
    return p


def boost(p):
    g = p.g
    d = Game(level=50, classes="0,1,2,3", weapons="0:39*,1:39*,3:39*", armor="0:32*,0:40*,1:32*,1:40*,2:32*,3:32*,3:40*")
    X = open(os.path.join(ROOT, "src/gba/exp.bin"), "rb").read()
    top = int.from_bytes(X[3 * 97:3 * 98], "little")
    for c in range(4):
        name = [g.r(CH(c) + 2 + k) for k in range(4)]
        for k in range(64):
            g.w(CH(c) + k, d.r(CH(c) + k)), g.w(MPB(c) + k, d.r(MPB(c) + k))
        for k in range(4):
            g.w(CH(c) + 2 + k, name[k])
        g.w16(CH(c) + 7, top & 0xFFFF), g.w(CH(c) + 9, top >> 16)
    for k, v in enumerate((300000).to_bytes(3, "little")):
        g.w(0x601C + k, v)
    g.w(p.S["respondrate"], 7)


class Load(Game):
    """switch on, Load Game, the file"""
    file = 1

    def go_on(s):
        s.step(120), s.press("start"), s.step(60), s.press("start"), s.step(60)
        for _ in range(s.file - 1):
            s.press("down"), s.step(12)
        s.press("start"), s.step(200)


def resume(sav, stack=(), file=1):
    Load.file = file
    g = Load(sav=sav)
    p = Player(g, log=log)
    p.stack = list(stack)
    p.settle()
    return p


# ------------------------------------------------------------------------------------------ chapters
def c1(p):
    """Cornelia: the king, Garland, the princess, the bridge"""
    S = p.S
    sav = p.save()
    check(p.r("cur_file") == 1 and Game(sav=sav).r(S["cur_file"]) == 1, "the first save goes to file 1")
    boost(p)
    p.talk(0x01, "the King")
    check(not p.r("bridge_vis"), "the King asks for the princess; no bridge yet")
    p.talk(0x02, "Garland")
    check(p.battles >= 1 and p.g.r(S["game_flags"] + 2) & 1 == 0, "Garland is defeated (%d battles so far)" % p.battles)
    check(p.g.r(CH(0) + 0x26) == 98, "and the first battle raised the party to level %d" % (p.g.r(CH(0) + 0x26) + 1))
    p.talk(0x03, "the Princess")
    check(p.on_map() and p.r("cur_map") == 24, "she takes the party back to the castle (map %d)" % p.r("cur_map"))
    p.talk(0x01, "the King")
    check(p.r("bridge_vis"), "the King has the bridge built")
    p.talk(0x12, "the Princess")
    check(has(p, "lute"), "the Princess gives the Lute")
    shot(p, "c1_castle")
    p.leave()
    return p


def rest(p):
    """harness: everybody alive and whole (the script fights with A only and never heals)"""
    g = p.g
    for c in range(4):
        g.w(CH(c) + 1, 0), g.w16(CH(c) + 0xA, g.r16(CH(c) + 0xC)), g.w16(MPB(c) + 0x20, g.r16(MPB(c) + 0x22))


def flag(p, obj):
    return p.g.r(p.S["game_flags"] + obj) & 1


def c2(p):
    """Pravoka to Elfheim: the bridge, Bikke's ship, the crown, Astos, Matoya, the prince's key"""
    S = p.S
    p.talk(0x04, "Bikke")
    check(p.r("bridgescene") & 0x80 or p.r("bridgescene"), "the bridge was crossed and its scene shown")
    b = p.battles
    p.talk(0x04, "Bikke")
    check(p.r("ship_vis") and p.battles > b - 1, "Bikke's pirates are beaten and he gives the ship")
    sav = p.inn()
    q = Game(sav=sav)
    check(not q.r(S["mapflags"]) & 1 and q.r(S["cur_file"]) == 1 and q.r16(CH(0) + 0xA) == q.r16(CH(0) + 0xC), "the inn of Pravoka saved: loaded, one is outside of the town, rested")
    p.chest(item=2)
    check(has(p, "crown"), "the Crown from the Marsh Cave")
    used = []
    rest(p)
    p.talk(0x07, "Astos")
    check(has(p, "crystal") and not flag(p, 7), "Astos is beaten and leaves the Crystal Eye")
    p.talk(0x0A, "Matoya")
    check(has(p, "herb") and not has(p, "crystal"), "Matoya trades it for the Jolt Tonic")
    p.talk(0x05, "the elf doctor")
    p.talk(0x06, "the elf prince")
    check(has(p, "mystickey") and not has(p, "herb"), "the prince wakes up and gives the Mystic Key")
    p.leave()


def c3(p):
    """the Earth orb: Nitro Powder, the canal, the Vampire, the Star Ruby, the Titan, Sarda's rod, Lich"""
    S = p.S
    rest(p)
    p.chest(item=6)
    check(has(p, "tnt"), "the Nitro Powder behind the locked door of Cornelia")
    p.talk(0x08, "Nerrick")
    check(not p.r("canal_vis") and not has(p, "tnt"), "Nerrick blows up the rock: the canal is open")
    p.talk(0x0C, "the Vampire")
    check(not flag(p, 0x0C), "the Vampire is beaten")
    p.chest(item=9)
    check(has(p, "ruby"), "the Star Ruby")
    p.talk(0x0D, "Sarda")
    check(has(p, "rod") and not has(p, "ruby"), "the Titan ate the ruby, and Sarda gives the Earth Rod")
    rest(p)
    p.step_on(lambda a, b: a & 0x1E == 0x14, "the plate of the Earth Cave")
    p.use_key_item("rod")
    check(not flag(p, 0x16), "the rod breaks the plate")
    p.talk(0x1B, "Lich")
    p.step_on(lambda a, b: a & 0x1E == 0x18, "the altar of earth")
    check(p.r("orb_earth") and not flag(p, 0x1B), "Lich is beaten and the Earth orb shines")
    p.leave()


def c4(p):
    """the Fire orb: the canoe of Crescent Lake, Mount Gulg, Marilith"""
    rest(p)
    p.talk(0x15, "the sage with the canoe")
    check(p.r("has_canoe"), "the sages give the canoe")
    p.talk(0x1C, "Marilith")
    p.step_on(lambda a, b: a & 0x1E == 0x1A, "the altar of fire")
    check(p.r("orb_fire") and not flag(p, 0x1C), "Marilith is beaten and the Fire orb shines")
    p.leave()


def c5(p):
    """the airship and the class change: the Levistone, the desert, the Citadel of Trials, Bahamut"""
    rest(p)
    p.chest(item=11)
    check(has(p, "floater"), "the Levistone from the Ice Cavern")
    p.leave()
    p.ow_go(p.floater_tiles())
    p.use_key_item("floater")
    check(p.r("airship_vis"), "the airship rises from the desert")
    rest(p)
    p.talk(0x84, "the old man of the Citadel")
    p.chest(item=13)
    check(has(p, "tail"), "the Rat's Tail from the Citadel of Trials")
    p.talk(0x0E, "Bahamut")
    check([p.g.r(CH(c)) for c in range(4)] == PROMOTED and not has(p, "tail"), "Bahamut: the class change: %s" % PROMOTED)
    p.leave()


def c6(p):
    """the Water orb: the caravan's faerie, Oxyale, the submarine, the Rosetta Stone, Kraken, Dr. Unne, the Chime"""
    rest(p)
    gil = p.g.r24(0x601C)
    p.caravan()
    check(has(p, "bottle") and p.g.r24(0x601C) < gil, "the Bottled Faerie from the caravan (%d gil)" % (gil - p.g.r24(0x601C)))
    p.use_key_item("bottle")
    check(flag(p, 0x13) and not has(p, "bottle"), "the faerie flies away")
    p.talk(0x13, "the faerie")
    check(has(p, "oxyale"), "she gives the Oxyale")
    p.talk(0x10, "the man at the submarine")
    p.chest(item=8)
    check(has(p, "slab"), "the Rosetta Stone from the Sunken Shrine")
    rest(p)
    p.talk(0x1D, "Kraken")
    p.step_on(lambda a, b: a & 0x1E == 0x1C, "the altar of water")
    check(p.r("orb_water") and not flag(p, 0x1D), "Kraken is beaten and the Water orb shines")
    p.talk(0x0B, "Dr. Unne")
    check(not has(p, "slab"), "Dr. Unne reads the stone")
    p.talk(0xBB, "the Lufenian with the Chime")
    check(has(p, "chime"), "the Lufenians give the Chime")
    p.leave()


def c7(p):
    """the Wind orb: the Warp Cube, the Mirage Tower, the Flying Fortress, Tiamat, Excalibur"""
    rest(p)
    p.talk(0x11, "the robot of the waterfall")
    check(has(p, "cube"), "the robot gives the Warp Cube")
    p.chest(item=7)
    check(has(p, "adamant"), "the Adamantite from the Flying Fortress")
    rest(p)
    p.talk(0x1E, "Tiamat")
    p.step_on(lambda a, b: a & 0x1E == 0x1E, "the altar of wind")
    check(p.r("orb_air") and not flag(p, 0x1E), "Tiamat is beaten and the Wind orb shines")
    p.talk(0x09, "the smith")
    check(not has(p, "adamant"), "the smith makes Excalibur")
    p.leave()


def c8(p):
    """the past: the black crystal, the lute, the four fiends again, Chaos, THE END"""
    g, S = p.g, p.S
    rest(p)
    p.talk(0xCA, "the black crystal")
    check(not flag(p, 0xCA), "the four orbs break the black crystal")
    p.step_on(lambda a, b: a & 0x1E == 0x16, "the plate of the past")
    p.use_key_item("lute")
    check(not flag(p, 0x17), "the lute opens the way down")
    files = [bytes(g.wram[0x400 + 667 * k:0x400 + 667 * (k + 1)]) for k in range(3)]
    end = g.trap("DrawFancyTheEndGraphic")
    rest(p)
    p.talk(0x18, "Garland in the past")
    p.talk(0x19, "Garland in the past")
    check(flag(p, 0x1A), "Garland becomes Chaos")
    rest(p)
    p.talk(0x1A, "Chaos", settle=False)
    n, lost = 0, False
    for n in range(60000):                              # Chaos, and the whole ending, with A
        g.hold("a" if n % 10 < 3 else ""), g.step()
        lost = all(g.r16(CH(c) + 0xA) == 0 for c in range(4))
        if lost or any(h[0] == end for h in g.hits()):
            break
    check(n < 59999 and not lost, "Chaos is beaten and the ending runs to THE END (%d frames%s)" % (n, ", the party fell" if lost else ""))
    g.hold(""), g.step(3000)
    now = [bytes(g.wram[0x400 + 667 * k:0x400 + 667 * (k + 1)]) for k in range(3)]
    check(now == files and all(f[:2] == bytes((0x9E, 0x84)) for f in files), "THE END: three games are saved, and they are as they were")
    shot(p, "c8_the_end")
    return "end"


CHAPTERS = [c1, c2, c3, c4, c5, c6, c7, c8]
FILE = [1, 1, 1, 1, 2, 2, 3, 3, 3]                      # the file each chapter is saved to (three games in the end)


if __name__ == "__main__":
    nums = [int(a) for a in ARGS if a.isdigit()]
    first, last = (nums + [1])[0], (nums + [1, len(CHAPTERS)])[1] if len(nums) > 1 else len(CHAPTERS)
    if first == 1:
        p = new_game()
    else:
        p = resume(open("%s/c%d.sav" % (OUTD, first - 1), "rb").read(), file=FILE[first - 1])
    steps = battles = 0
    for n in range(first, last + 1):
        f = CHAPTERS[n - 1]
        try:
            r = f(p)
            steps, battles = steps + p.steps, battles + p.battles
            if r == "end":
                check(p.g.badvram[0] == 0, "chapter %d (%s): %d steps and %d battles in all" % (n, f.__doc__.split(":")[0], steps, battles))
                break
            p.snap("chapter_%d_done" % n)
            file = FILE[n]
            sav = p.save(file if file != FILE[n - 1] else None)
            bad = p.g.badvram[0]
            open("%s/c%d.sav" % (OUTD, n), "wb").write(sav)
            p = resume(sav, file=file)                  # each chapter goes on from the saved game, loaded
            check(p.r("cur_file") == file and p.g.r(p.S["sm_mark"]) != 0xA5 and not p.on_map(), "chapter %d is in file %d" % (n, file))
            check(bad == 0, "chapter %d (%s): %d steps and %d battles so far; no writes to the screen at a wrong time (%d)" % (n, f.__doc__.split(":")[0], steps, battles, bad))
        except Stuck as e:
            check(False, "chapter %d: %s" % (n, e))
            p.g.shot("%s/stuck_c%d.png" % (OUTD, n))
            break
    done()
