"""Every test of this folder, side by side as independent jobs; what passed is kept and not run again for the same ROM, test and helpers.

  python3 test/run_all.py [workers]          the results: build/tests/run_<CRC32 of the ROM>.jsonl, pictures: build/tests/m*
  NODUNGEONS=1  without the extra dungeons    NOMESEN=1  without the parts that run in Mesen (test/run.sh)

Needs the user's own ROMs (README.md).  About 140 minutes of work in all.  Workers wait while the machine is busy or short of memory;
a number in build/tests/max limits them while they run; WORKERS=n: so many, whatever the load.  The whole game as one test is not among them: python3 test/t_whole.py -v"""
import glob, hashlib, json, os, re, subprocess, sys, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
OUT = os.path.join(ROOT, "build/tests")
os.makedirs(OUT, exist_ok=True)
W = int(sys.argv[1]) if len(sys.argv) > 1 else 2
crc = lambda: "%08X" % zlib.crc32(open("rom/Final Fantasy - Ultimate.nes", "rb").read())


def parts(t):
    """the parts of a test, as they stand in its file"""
    s = open("test/%s.py" % t).read()
    return re.findall(r"\w+", (re.search(r"^for f in \((.*?)\):", s, re.M | re.S) or re.search(r"^parts = \[(.*?)\]", s, re.M | re.S))[1])


PARTY = "classes=0,3,4,5 level=20 gold=50000 spells=all items=heal:5,lute:1,crown:1".split()
quarter = ["-%d/4" % k for k in (1, 2, 3, 4)]
jobs = [("t_random", [q]) for q in quarter] + [("mesen", ["ending"]), ("t_rules", ["fixes"]), ("t_story", [])]
jobs += [("t_chests", [str(m) for m in range(k, 61, 4)]) for k in range(4)]
jobs += [("t_steps", ["odds"]), ("t_steps", ["walk"])] + [("t_magic", [p]) for p in ("party", "confused", "new")] + [("t_magic", ["monsters", q]) for q in quarter]
for t in ("t_items", "t_qol", "t_rules", "t_extras", "t_audit"):
    jobs += [(t, [p]) for p in parts(t) if p != "fixes"]
jobs += [(t, []) for t in ("t_battles", "t_names", "t_boxes", "t_dash", "t_dialogue", "t_save", "t_rooms", "t_talk", "t_sources", "t_all", "t_rom", "t_pics", "t_scenes", "t_music", "t_maps",
                           "t_puzzle", "t_clear", "t_settings", "t_worldmap", "t_gear", "t_texts", "t_stack", "t_places")]
jobs += [("t_looks", [p]) for p in ("main", "items", "magic", "equip", "status", "order", "config", "bestiary", "files", "title", "shops", "fight")]
jobs += [("t_tunes", [p]) for p in ("mini", "boss_a", "boss_b", "last", "church", "ruined", "bridge", "restore", "depths")]
jobs += [("t_film", [p]) for p in ("timing", "film", "logo", "crystals", "music", "start")]
jobs += [("gba_compare", [p]) for p in ("rest", "levels", "monsters")]
jobs += [("mesen", [p]) for p in ("menus", "items", "bridge", "talk", "new", "battle", "beasts")]
if not os.environ.get("NODUNGEONS"):
    n = lambda name, k: [name + str(i) for i in range(k)]
    jobs += [("t_soul", [p]) for p in ["files", "door", "erest", "hrest"] + n("starts", 6) + n("hfloors", 6) + n("hfights", 8)
             + [a + str(k) for k in range(4) for a in ("efloors", "eboss", "hboss", "efights", "folk", "ewalk", "hwalk")]
             + ["world" + a + str(k) for k in range(3) for a in ("chests", "thule", "ship", "air")]]
    jobs += [("t_squares", ["1/2"]), ("t_squares", ["2/2"]), ("t_scenesound", [])]
    jobs += [("t_deep", [p]) for p in ["m%d" % k for k in (150, 153, 161, 164, 172, 175, 176, 183, 188, 193, 200, 209)] + ["b%d" % k for k in (151, 152, 170, 171, 173)]
             + ["soldiers", "cutoff", "sleep", "houses", "fair", "figures", "outside", "pictures", "giants"] + ["l%d-%d" % (v, k) for v in (0, 1) for k in (1, 2)]
             + ["w%d-%d" % (v, k) for v in (0, 1) for k in (1, 2, 3, 4)]]
if os.path.exists(os.environ.get("QUICKNES", os.path.expanduser("~/emu/QuickNES_Core/quicknes_libretro.so"))):       # (test/nes/qnes.py)
    jobs += [("t_quick", [p]) for p in ("title", "new", "maps", "menus", "shops", "battles", "dungeons", "puzzle", "saves")]
if os.environ.get("NOMESEN"):
    jobs = [j for j in jobs if j[0] != "mesen"]

memory = lambda: int(re.search(r"MemAvailable:\s+(\d+)", open("/proc/meminfo").read())[1]) // 1024
lock, now, mesen = threading.Lock(), [0], threading.Lock()


def allowed():
    """workers at the moment: one while the load is above 9, two, three below 5"""
    if os.environ.get("WORKERS"):                       # (a machine of its own: so many, whatever the load)
        return int(os.environ["WORKERS"])
    load = os.getloadavg()[0]
    most = 1 if load > 9 else 3 if load < 5 else 2
    try:
        return min(most, int(open(OUT + "/max").read()))
    except (OSError, ValueError):
        return most


def run(j):
    while True:
        with lock:
            if now[0] < allowed() and memory() > (1000 if os.environ.get("WORKERS") else 2500) and (j[0] != "mesen" or mesen.acquire(blocking=False)):      # (one Mesen at a time)
                now[0] += 1
                break
        time.sleep(5)
    try:
        t, a = j
        t0, env = time.time(), dict(os.environ, JOBS="1")
        cmd = ["python3", "test/%s.py" % t] + a
        if t == "mesen":
            env.update(PART=a[0], TMO="2400")
            cmd = ["bash", "test/run.sh", "test/text.lua", OUT + "/m" + a[0]] + PARTY
        r = subprocess.run(["nice", "-n", "10"] + cmd, env=env, capture_output=True, text=True)
        o = r.stdout + r.stderr
        m = re.findall(r"(\d+) checks, (\d+) failed", o)
        n = int(m[-1][0]) if m else -1
        return t, a, r.returncode == 0 and (t == "mesen" and "PASS" in o or n > 0 and m[-1][1] == "0"), n, time.time() - t0, o
    finally:
        with lock:
            now[0] -= 1
            if j[0] == "mesen":
                mesen.release()


c0, t0 = crc(), time.time()
HELP = b"".join(open(f, "rb").read() for f in sorted(glob.glob("test/nes/*.[cp]*") + ["test/" + f for f in ("common.py", "mksave.py", "walk.py", "story.py", "soul.py", "sail.py", "lib.lua", "run.sh")]) if os.path.isfile(f))


def key(t, a):
    src = open("test/text.lua" if t == "mesen" else "test/%s.py" % t, "rb").read()
    return hashlib.sha1(c0.encode() + HELP + src + repr((t, a)).encode()).hexdigest()


LOG = "%s/run_%s.jsonl" % (OUT, c0)
old = {r["key"]: r for r in map(json.loads, open(LOG))} if os.path.exists(LOG) else {}
todo = [j for j in jobs if not old.get(key(*j), {}).get("ok")]
print("ROM", c0, "|", len(jobs), "jobs,", len(jobs) - len(todo), "passed before", flush=True)
total, bad, times = {}, 0, []
for j in jobs:
    r = old.get(key(*j))
    if r and r["ok"]:
        total[j[0]] = total.get(j[0], 0) + max(r["n"], 1)
with ThreadPoolExecutor(W) as ex, open(LOG, "a") as log:
    for f in as_completed([ex.submit(run, j) for j in todo]):
        t, a, ok, n, s, o = f.result()
        total[t] = total.get(t, 0) + max(n, 1)
        times.append((round(s), t, *a))
        print(json.dumps(dict(key=key(t, a), t=t, a=a, ok=ok, n=n, s=round(s))), file=log, flush=True)
        if not ok:
            bad += 1
            print("BAD", t, a, n, o[-900:], flush=True)
print("ROM", c0, "the same at the end" if crc() == c0 else "CHANGED DURING THE RUN", "|", len(jobs), "jobs,", bad, "bad, %d s" % (time.time() - t0))
print("checks:", total, "\nlongest:", sorted(times, reverse=True)[:6])
sys.exit(bad > 0)
