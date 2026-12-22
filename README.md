# Final Fantasy I Ultimate (NES)

Final Fantasy (USA, NES) with the rules, names and script of Dawn of Souls (GBA), a shared bag for
weapons and armor, one MP pool, level 99, dash, and the bugs of the original fixed.

    make ROM=<Final Fantasy (USA).nes> GBA=<Final Fantasy I & II - Dawn of Souls (USA).gba>

gives `rom/ff1-ult.nes` (MMC3, 512 KB, 8 KB battery RAM) and `rom/ff1-ult.bps`, a
patch for the original ROM. Needs cc65 and Python 3.

Built from Disch's disassembly (github.com/Entroper/FF1Disassembly). No ROM, ROM
data or GBA data is in this repository: `tools/rip.py` cuts the data out of your own
NES ROM, `tools/dos_data.py` and `tools/dos_text.py` out of your own GBA ROM, at build time. The first
commit (tag `vanilla`) rebuilds the original ROM byte for byte.

- `docs/RULES.md`: what is different from the original, and where the rules come from
- `docs/SOUL_OF_CHAOS.md`: the extra dungeons: how Earthgift Shrine is made, what the others need
- `docs/TEXT.md`: the names and the script, and the screens made for them
- `src/ult_rules.asm`, `src/ult_menus.asm`, `src/ult_items.asm` (bank $10), `src/ult_dialogue.asm` (banks $11,
  $12), `src/ult_files.asm` and `src/ult_beasts.asm` ($14: save files, bestiary),
  `src/ult_soc.asm` and `src/ult_socbtl.asm` ($15-$17: Soul of Chaos): the new code; the rest is the disassembly, edited
- `test/`: `t_dash`, `t_battles` (every formation), `t_rules`, `t_random`, `t_dialogue`
  (every text), `t_save` (saving anywhere), `t_qol` (Config, shops, best gear), `t_items` (items, drops, Equip in battle), `t_extras` (three files, key items, bestiary, names), `t_soul` (Earthgift Shrine and Hellfire Chasm on foot, by ship and by air), `t_talk` (who says what), `t_names` (every name on every screen), and
  `gba_compare` (the NES routines against the real GBA ones on the same dice). They
  run on a small NES core (`test/nes`); `test/run.sh` runs Lua scripts in Mesen.
