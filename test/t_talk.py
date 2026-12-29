"""Who says what: the talk routines of the NPCs whose texts depend on the story,
with the state of the game set by hand.

  python3 test/t_talk.py [-v]
"""
import os
import re
import sys

from dlgtool import ROOT, Game

V = "-v" in sys.argv
g0 = Game(classes="0,3,4,5", level=20)
S = g0.sym
X = {m[1]: int(m[2], 16) for m in re.finditer(r"DLGX_(\w+)\s*= \$(\w+)", open(os.path.join(ROOT, "src/gba/dlg.inc")).read())}
td = open(os.path.join(ROOT, "src/gba/talkdata.bin"), "rb").read()
GF = S["game_flags"]
bad = n = 0


def talk(obj, **st):
    """dialogue numbers (with $100 for the added ones) that the object answers"""
    g = g0.clone()
    g.w(S["dlg_hi"], 0), g.w(S["dlg_nextf"], 0)
    for k, v in st.items():
        if k.startswith("seen_"):                 # map object visible (bit 0) / event done (bit 1)
            a = GF + S["OBJID_" + k[5:].upper()]
            g.w(a, (g.r(a) & ~1) | v)
        elif k.startswith("done_"):
            a = GF + S["OBJID_" + k[5:].upper()]
            g.w(a, (g.r(a) & ~2) | (2 if v else 0))
        else:
            g.w(S[k], v)
    for i in range(4):
        g.w(S["tmp"] + i, td[4 * obj + i])
    g.w(S["talkobj"], 0)
    t = S["lut_MapObjTalkJumpTbl"] + 2 * obj
    adr = g.rom(0x0E, t) | g.rom(0x0E, t + 1) << 8
    S["_talk"], g.bk["_talk"] = adr, 0x0E
    g.call("_talk")
    first = g.a | g.r(S["dlg_hi"]) << 8
    f = g.r(S["dlg_nextf"])
    return (first,) if not f else (first, g.r(S["dlg_next"]) | (f - 1) << 8), g


def check(what, got, want):
    global bad, n
    n += 1
    if got != want:
        bad += 1
    if got != want or V:
        print("%s %s: %s, expected %s" % ("ok  " if got == want else "BAD ", what, ["%X" % x for x in got], ["%X" % x for x in want]))


x = lambda nm: 0x100 + X[nm]
# the King
king = dict(seen_princess_2=0, bridge_vis=0)
r, g = talk(1, done_king=0, **king)
check("King, first visit", r, (x("KING_FIRST"),))
check("King, later", talk(1, done_king=1, **king)[0], (1,))
r, g = talk(1, seen_princess_2=1, bridge_vis=0)
check("King, Sarah is back", r, (2,))
check("  and the bridge is there", (g.r(S["bridge_vis"]),), (1,))
check("King, after that", talk(1, seen_princess_2=1, bridge_vis=1)[0], (3,))
# the dancer: each step of the story in turn
st = dict(item_lute=0, bridgescene=0, ship_vis=0, done_matoya=0, item_crown=0, seen_astos=1, done_elfprince=0, item_herb=0,
          item_mystickey=0, canal_vis=1, item_tnt=0)
check("dancer, at the start", talk(0x35, **st)[0], (0x47,))
for step, hint in ((dict(item_lute=1), "BRIDGE"), (dict(bridgescene=0x80), "SHIP"), (dict(ship_vis=1), "MATOYA"),
                   (dict(done_matoya=1), "CROWN"), (dict(item_crown=1), "ASTOS"), (dict(seen_astos=0), "EYE"),
                   (dict(item_herb=1), "TONIC"), (dict(item_herb=0, done_elfprince=1), "TONIC"), (dict(item_mystickey=1), "KEY"),
                   (dict(item_tnt=1), "CANAL"), (dict(item_tnt=0, canal_vis=0), "DANCE")):
    st.update(step)
    check("dancer, " + hint, talk(0x35, **st)[0], (0x47, x("DANCE_" + hint)))
# the sage in Cornelia
st = dict(orb_fire=0, orb_water=0, orb_air=0, orb_earth=0, done_bahamut=0, item_tail=0, airship_vis=0, item_floater=0, has_canoe=0,
          ship_vis=0, bridgescene=0)
check("sage, at the start", talk(0x34, **st)[0], (0x44,))
for step, hint in ((dict(bridgescene=0x80), "SHIP"), (dict(ship_vis=1), "CRYSTAL"), (dict(orb_earth=1), "CANOE"), (dict(has_canoe=1), "AIRSHIP"),
                   (dict(item_floater=1), "CRESCENT"), (dict(airship_vis=1), "DRAGON"), (dict(item_tail=1), "TAIL")):
    st.update(step)
    check("sage, " + hint, talk(0x34, **st)[0], (0x44, x("SAGE_" + hint)))
st.update(done_bahamut=1)
check("sage, after the class change", talk(0x34, **st)[0], (0x44,))
st.update(orb_fire=1, orb_water=1, orb_air=1)
check("sage, all four crystals", talk(0x34, **st)[0], (0x45,))
# Smyth, the Fiends
check("Smyth, sword made", talk(9, done_smith=1)[0], (x("SMITH_DONE"),))
check("Smyth, nothing to work with", talk(9, done_smith=0, item_adamant=0)[0], (0x15,))
check("Smyth, adamantite", talk(9, done_smith=0, item_adamant=1)[0], (0x16,))
for w, a, t in ((0, 0, (0xFB,)), (1, 0, (x("FIRE_WATER"),)), (0, 1, (x("FIRE_AIR"),)), (1, 1, (x("FIRE_123"),))):
    check("Marilith, water %d wind %d" % (w, a), talk(0x1C, orb_water=w, orb_air=a, orb_earth=1)[0], t)
for f, w, t in ((0, 0, (0xFD,)), (1, 0, (x("AIR_FIRE"),)), (0, 1, (x("AIR_WATER"),)), (1, 1, (x("AIR_123"),))):
    check("Tiamat, fire %d water %d" % (f, w), talk(0x1E, orb_fire=f, orb_water=w)[0], t)
r, g = talk(0x0A, item_herb=0, item_crystal=1, done_matoya=0)
check("Matoya, with the crystal eye", r, (0x19,))
check("  the dancer knows it", (g.r(GF + S["OBJID_MATOYA"]) & 2,), (2,))
check("Watts, the earth is dying", talk(0x74, orb_earth=0)[0], (0x8B,))
check("Watts, the earth lives", talk(0x74, orb_earth=1)[0], (0x9D,))
# who sleeps says the same but for the prince; three people of Cornelia before and after Sarah's rescue; a dwarf who knows of the crystal eye
check("the prince of the elves, asleep", talk(6, done_elfprince=0)[0], (x("PRINCE_SLEEPS"),))
check("the man who sleeps all day", talk(0x81, orb_fire=0)[0], (0x10,))
check("  when fire burns again", talk(0x81, orb_fire=1)[0], (0x9F,))
for obj, before, after in ((0x22, 0x33, 0x39), (0x37, 0x38, 0x49), (0x38, 0x3A, 0x4A), (0x20, 0x31, 0x32), (0x25, 0x37, 0x34), (0x30, 0x31, 0x34)):
    for back, want in ((0, before), (1, after)):
        check("Cornelia, person %02X, Sarah is %s" % (obj, "back" if back else "gone"), talk(obj, seen_princess_2=back)[0], (want,))
for eye in (0, 1):
    check("a dwarf about the crystal eye", talk(0x5C, item_crystal=eye)[0], (0x71,))
print("%s  t_talk.py: %d checks, %d failed" % ("FAIL" if bad else "PASS", n, bad))
sys.exit(bad > 0)
