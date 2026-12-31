# Final Fantasy I Ultimate (NES)

Final Fantasy (USA, NES) with the rules, names and script of Dawn of Souls (GBA), a shared bag for
weapons and armor, one MP pool, level 99, dash, and the bugs of the original fixed.

    make ROM=<Final Fantasy (USA).nes> GBA=<Final Fantasy I & II - Dawn of Souls (USA).gba>

gives `rom/Final Fantasy - Ultimate.nes` (MMC3, 512 KB, 8 KB battery RAM) and
`rom/Final Fantasy - Ultimate.bps`, a patch for the original ROM (file CRC32 8125B019, without its 16-byte header CEBD2A31). Needs cc65 and Python 3 with numpy.

Built from Disch's disassembly (github.com/Entroper/FF1Disassembly). No ROM and no data
files of either game are in this repository: `tools/rip.py` cuts the data out of your own
NES ROM, `tools/dos_data.py` and `tools/dos_text.py` out of your own GBA ROM, at build time.
(The disassembled code keeps the small tables that are part of it.) The first
commit (tag `vanilla`) rebuilds the original ROM byte for byte.

- `docs/RULES.md`: what is different from the original, and where the rules come from
- `docs/SOUL_OF_CHAOS.md`: the four extra dungeons of Dawn of Souls (Earthgift Shrine, Hellfire Chasm, Lifespring Grotto, Whisperwind
  Cove), how their floors, people, events, bosses and music come out of your own ROM, and what is different
- `docs/DIFFERENCES.md`: everything that is not as in Dawn of Souls
- `docs/AUDIT.md`: what was compared with Dawn of Souls, and how
- `docs/TEXT.md`: the names and the script, and the screens made for them
- `src/ult_rules.asm`, `src/ult_menus.asm`, `src/ult_items.asm` (bank $10), `src/ult_dialogue.asm` (banks $11,
  $12), `src/ult_files.asm` and `src/ult_beasts.asm` ($14: save files, bestiary): the new code; the rest is the disassembly, edited
- `tools/pack.py`: a small packer for the NES, quick to unpack; `tools/maps.py`: the original's 61 maps with it (44 KB become 26)
- `src/ult_film.asm` (banks $16-$17): the title and the opening film; `tools/dos_film.py` draws their pictures and arranges the film's
  music for the NES out of your own ROMs at build time (`docs/FILM.md`)
- `src/ult_soc.asm`, `src/ult_socbtl.asm`, `src/ult_socdata.asm` and `tools/soc*.py`: the extra dungeons; `src/ult_tunes.asm`, `src/tuneplay.inc` and
  `tools/tunes.py`: the nine songs that Dawn of Souls has and the NES has not
- `src/ult_ride.asm` and `tools/ride.py`: the ride in the barrel from Onrac to the Sunken Shrine
- `src/ult_puzzle*.inc`: the 15 Puzzle of the ship; `src/ult_map.asm`, `src/ult_map.inc`: the names on the world map
- `src/ult_ai.asm` (bank $15): what the monsters do, surprises, running; `src/ult_steps.asm`: when battles start
- `test/`: `t_steps` (how often battles start), `t_magic` (every spell and special in a real battle), `t_dash`, `t_battles` (every formation), `t_rules`, `t_random`, `t_dialogue`
  (every text), `t_save` (saving anywhere), `t_qol` (Config, shops, best gear), `t_items` (items, drops, Equip in battle), `t_extras` (three files, key items, bestiary, names), `t_talk` (who says what), `t_rooms` (people outside of a room walk on), `t_chests` (opened chests look open), `t_audit` (what the audit of build 14 found), `t_story` (the whole game played from New Game to THE END; `test/story.py` finds the way), `t_sources` (where every item comes from), `t_all` (is everything of the extra dungeons in?), `t_soul` and `t_deep` (the dungeons played), `t_scenes` (teachers, Chancellor, the men at the bridge), `t_music` (which song plays where), `t_tunes` (the nine songs of Dawn of Souls, note by note), `t_film` (title and film: timing, scenes, texts), `t_maps` (every map, unpacked by the game, against the original ROM), `t_puzzle` (the 15 Puzzle, solved with the pad), `t_clear` (Game Clear data after the ending), `t_settings` (window colour, cursor memory, class texts), `t_worldmap` (the names on the world map), `t_rom` (the finished ROM against the GBA ROM: monsters, gear, spells, chests), `t_pics` (pictures of the new monsters), `t_whole` (one game with everything optional in it, fought through the menus by a strong party: `test/hero.py`, `test/fighter.py`), `t_names` (every name on every screen), and
  `gba_compare` (the NES routines against the real GBA ones on the same dice, and which monsters come on each floor), `t_gear` (gear with a rule of its
  own), `t_squares` (the maps of the extra dungeons square by square), `t_texts` (every dialogue word by word), `t_scenesound` (the sounds of the scenes),
  `t_places` (chests, people, shops and prices of the normal game place by place, all messages of the extra dungeons), `t_stack` (forty teleporters in a row),
  `t_whole` (the whole game, played by script). They
  run on a small NES core (`test/nes`); `test/run.sh` runs Lua scripts in Mesen; `test/run_all.py` runs all of them side by side.

## AI disclosure

What this project adds was written with Claude, an AI model from Anthropic, under the maintainer's supervision.

## Builds
| Build | Date | CRC32 | What |
|---|---|---|---|
| 35 | 2026-12-31 | `F4A53D8F` | long names in line in battle; six outdoor floors of the extra dungeons whole again (scrambled in builds 31 to 34); the bridge scene, towns and gardens drawn anew; text boxes whole under every song |
| 34 | 2026-12-31 | `F482A3DA` | extra dungeons: rocks, pillars and water where pieces of wall were drawn |
| 33 | 2026-12-30 | `64C718D7` | the title without the ribbon and its word |
| 32 | 2026-12-30 | `37AF47D0` | the bottle for 40,000 gil, scenes after a reset, many teleporters in a row, solid graves, menus put in order |
| 31 | 2026-12-29 | `60CAE0C3` | monsters of the extra dungeons by depth, powers of gear, scenes that move |
| 30 | 2026-12-29 | `C21D85DA` | critical hits of 24 weapons, Excalipur, bestiary |

All of them since the first one: `release/FF1-README.txt`; what to look at while playing: `release/FF1-TESTING.md`.

## Who made this
All of this project's own code (`src/ult_*.asm`, the changes in the other sources, `tools/`, `test/`) was built with Claude,
from Anthropic, under the maintainer's supervision.

Not ours, and not covered by this: the disassembly it builds on, by Disch; the 16-bit xorshift random number method in
`src/ult_steps.asm`, by George Marsaglia, with the shifts published by John Metcalf (retroprogramming.com). Final Fantasy and its data belong to Square Enix;
this is an unofficial fan project.

## Licence

What this project adds is licensed under PolyForm Noncommercial 1.0.0; see [LICENSE](LICENSE).
Other people's work keeps its own terms.
