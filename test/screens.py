"""Pictures of the menus, shops and battle lists: python3 test/screens.py <out dir> [name ...]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "nes"))
from nes import Game

out = sys.argv[1]
only = sys.argv[2:]
os.makedirs(out, exist_ok=True)
SAVE = dict(classes="0,3,4,5", level=40, spells="all", gold=99999, items="heal:20,tent:5,house:3,pure:9,soft:3,cabin:2")


def game():
    g = Game(**SAVE)
    s = g.sym
    for i in list(range(1, 0x12)):            # every key item
        g.w(s["items"] + i, 1)
    for i in range(0x41, 0xC7):
        g.w(s["items"] + i, 1 + i % 5)
    return g


def seq(name, *steps):
    """steps: a button, a number of frames to wait, or 'name!' to take a picture"""
    if only and name not in only:
        return
    g = game()
    if name.startswith("shop"):
        g.shop(int(name[4:]))
        g.wait(150)
    elif name.startswith("battle"):
        g.battle(int(name[6:], 16))
        g.wait(420)
    n = 0
    for x in steps:
        if x == "!":
            g.shot(f"{out}/{name}_{n}.png")
            n += 1
        elif isinstance(x, int):
            g.wait(x)
        else:
            g.press(x)
            g.wait(12)


seq("item", "start", 60, "!", "a", 60, "!", "a", 40, "!", "left", 40, "!")
seq("magic", "start", 60, "down", "a", 10, "right", "a", 60, "!", "b", 60, "right", "right", "a", 60, "!")
seq("equip", "start", 60, "down", "down", "a", 10, "a", 90, "!", "a", 40, "!", "right", 30, "a", 40, "down", "a", 40, "!")
seq("status", "start", 60, "up", "a", 10, "a", 60, "!")
for i in (1, 11, 21, 31, 51, 61, 70):
    seq("shop%d" % i, "!", "a", 60, "!", "a", 60, "!", "a", 60, "!")
seq("battle10", "!", "down", "a", 40, "!", "b", 40, "down", "down", "a", 40, "!", "down", "down", 20, "!", "down", "right", "right", 40, "!")
if not only or "round" in only:             # monsters and the party act: every box
    SAVE["classes"] = "4,5,0,5"
    for n, f in enumerate((0x10, 0x6E, 0x77, 0x7B)):
        g = game()
        g.battle(f)
        g.wait(420)
        for b in ("down", "a", "right", "a"):   # the first two cast, the others fight
            g.press(b), g.wait(40)
        for b in ("down", "a", "right", "down", "a", "a", "a", "a", "a", "a"):
            g.press(b), g.wait(40)
        k, last = 0, None
        for _ in range(100):
            g.wait(10)
            m = bytes(g.r(g.sym["btl_msgbuffer"] + k) for k in range(0x180))
            if m != last:
                last = m
                if k < 14:
                    g.shot(f"{out}/round{n}_{k:02d}.png")
                    k += 1
if not only or "new" in only:
    g = Game(sav=False)
    g.step(120), g.press("start"), g.wait(60), g.press("start"), g.wait(60)
    g.shot(out + "/new_0.png")
    g.press("a"), g.wait(40), g.shot(out + "/new_1.png")
    for _ in range(4):
        g.press("a"), g.wait(12)
    g.wait(30), g.shot(out + "/new_2.png")
if not only or "intro" in only:
    g = Game(sav=False)
    g.step(1500)
    g.shot(out + "/intro_0.png")
