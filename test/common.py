import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "nes"))
from nes import *
ARGS = sys.argv[1:]
VERBOSE = "-v" in ARGS
OUT = os.path.expanduser("~/ff1-work/out/" + os.path.basename(sys.argv[0]).replace(".py", ""))
os.makedirs(OUT, exist_ok=True)
VANILLA = os.path.expanduser("~/ff1-roms/ff1.nes")
fails = passes = 0

def check(ok, text):
    global fails, passes
    if ok:
        passes += 1
    else:
        fails += 1
    if not ok or VERBOSE:
        print(("ok    " if ok else "FAIL  ") + text, flush=True)
    return ok

def battery(g):
    """only the three save files: what a load has to work with"""
    b = bytearray(0x2000)
    b[0x400:0xBD3] = g.wram[0x400:0xBD3]
    return bytes(b)

def done():
    print(f"{'PASS' if not fails else 'FAIL'}  {os.path.basename(sys.argv[0])}: {passes} checks, {fails} failed")
    sys.exit(1 if fails else 0)
