# What was compared with Dawn of Souls, and how

A record of the audits, so that they can be repeated. "Test" = a program in `test/` that fails if it is not so any more;
"by eye" = somebody looked at both side by side, once. The sheets with the GBA's pictures are not in this repository (they are the game's).

| What | How | Result (build 30) |
|---|---|---|
| Numbers of all 195 monsters, what they cast, do and leave; 64 weapons, 70 pieces of armor; who may learn which spell; the chests of the normal game | test `t_rom`: the finished ROM against the GBA ROM | 877 checks, all equal |
| Accuracy, power, element, targets, effect of 64 spells and 37 attacks | test `gba_compare` | equal |
| Hits, damage, criticals, spells, ailments, order of a round, surprise, running, steps to a battle, level-ups, the numbers of a character in battle | test `gba_compare`: the GBA's own routines on the same dice | equal but for the two cases in `docs/RULES.md` |
| The 67 new monsters' pictures | test `t_pics` (figure, outline, colour as a whole); by eye, all 67 | 50 use the same figure as on the GBA, 17 have the outline of the GBA's picture; two are smaller (`docs/DIFFERENCES.md`) |
| Figures of the extra dungeons (62), their steps and turns | by eye, each in four directions; which frame is which: read from the GBA's animations | the NES's figure where it has the same character, else drawn from the GBA's, in three colours |
| Tile sets of the extra dungeons (19) | by eye: the same places on both; test `t_deep outside` for the edges | 14 small maps had stripes around them, corrected in build 29 |
| Sounds in the scenes of the extra dungeons | the commands of the GBA's scripts, one by one; a sound without a counterpart stops the build (`SOUNDS` in `tools/soc.py`); test `t_deep m183` for the dwarfs and the Titan | all there since build 30; made for the NES from what was measured of the GBA's samples, not listened to side by side |
| The nine songs | tests `t_tunes`, `notes.py`: every note against the pitch of the GBA's samples; listened to by the maintainer | 3,569 notes, 0 wrong |
| Texts | test `t_all` (every message is spoken), `t_dialogue` (every page on the screen) | all |
| Movements in scenes | not compared: they are left out (`docs/DIFFERENCES.md`) | |

Not compared: the maps of the extra dungeons square by square (they are drawn from the GBA's own data at build time), and nothing was tried on a real console.
