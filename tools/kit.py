"""Copies the built ROM into release/ and checks that both kit documents name this very build."""
import re, shutil, sys, zlib
crc = "%08X" % zlib.crc32(open("rom/Final Fantasy - Ultimate.nes", "rb").read())
readme = open("release/FF1-README.txt").read()
testing = open("release/FF1-TESTING.md").read()
builds = re.search(r"^BUILDS\n\s+(\d+)\s+\S+\s+([0-9A-F]{8})", readme, re.M)
named = {"README head": re.search(r"CRC32 ([0-9A-F]{8})", readme).group(1),
         "README BUILDS": builds.group(2),
         "TESTING head": re.search(r"CRC32 `([0-9A-F]{8})`", testing).group(1)}
bad = [k for k, v in named.items() if v != crc]
if bad:
    sys.exit("ROM is %s, but not in: %s" % (crc, ", ".join(bad)))
shutil.copyfile("rom/Final Fantasy - Ultimate.nes", "release/Final Fantasy - Ultimate.nes")
print("release/ is build", builds.group(1), crc)
