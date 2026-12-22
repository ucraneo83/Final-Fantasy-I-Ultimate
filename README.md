# Final Fantasy I Ultimate (NES)

Final Fantasy (USA, NES) with the rules of Dawn of Souls (GBA), a shared bag for
weapons and armor, one MP pool, level 99, dash, and the bugs of the original fixed.

    make ROM=<Final Fantasy (USA).nes> GBA=<Final Fantasy I & II - Dawn of Souls (USA).gba>

gives `rom/ff1-ult.nes` (MMC3, 512 KB, 8 KB battery RAM) and `rom/ff1-ult.bps`, a
patch for the original ROM. Needs cc65 and Python 3.

Built from Disch's disassembly (github.com/Entroper/FF1Disassembly). No ROM, ROM
data or GBA data is in this repository: `tools/rip.py` cuts the data out of your own
NES ROM and `tools/dos_data.py` out of your own GBA ROM, at build time. The first
commit (tag `vanilla`) rebuilds the original ROM byte for byte.

- `docs/RULES.md`: what is different from the original, and where the rules come from
- `src/ult_rules.asm`, `src/ult_menus.asm`: the new code (bank $10); the rest is the
  disassembly, edited
- `test/`: `t_dash`, `t_battles` (every formation), `t_rules`, `t_random`, and
  `gba_compare` (the NES routines against the real GBA ones on the same dice). They
  run on a small NES core (`test/nes`); `test/run.sh` runs Lua scripts in Mesen.
