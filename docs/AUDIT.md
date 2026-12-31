# What was compared with Dawn of Souls, and how

A record of the audits, so that they can be repeated. "Test" = a program in `test/` that fails if it is not so any more;
"by eye" = somebody looked at both side by side, once. The sheets with the GBA's pictures are not in this repository (they are the game's).

| What | How | Result (build 35) |
|---|---|---|
| Numbers of all 195 monsters, what they cast, do and leave; 64 weapons, 70 pieces of armor; who may learn which spell; the chests of the normal game | test `t_rom`: the finished ROM against the GBA ROM | 876 checks, all equal |
| Accuracy, power, element, targets, effect of 64 spells and 37 attacks | test `gba_compare` | equal |
| Hits, damage, criticals, spells, ailments, order of a round, surprise, running, steps to a battle, level-ups, the numbers of a character in battle | test `gba_compare`: the GBA's own routines on the same dice | equal but for the two cases in `docs/RULES.md` |
| Which monsters come on each floor of the extra dungeons | test `gba_compare monsters`: the GBA's routine for every floor, depth and kind of ground | equal since build 31; wrong rows on most floors before |
| How often battles come on those floors, and on which squares | test `gba_compare monsters` (the GBA's whole routine on every floor, those without battles included); test `t_squares`: the attribute of every square | equal since build 32; up to 31 also on harbours, among houses and on river banks of the outdoor floors |
| Chests, people, shops, inns, healers, caravan of the normal game | test `t_places`, without the port's own tables: contents and order of the chests on each floor, what the people of each place say, the goods of each town's shops; the prices of the 7 inns, 6 healers and the caravan read from the GBA's screen | equal since build 32; the bottle cost 50,000 instead of 40,000 before |
| Every message in the scripts of the extra dungeons' people and things | test `t_places` | 213, all there |
| Every menu, shop and battle list, with the longest names and largest numbers | test `t_looks`: about 1,200 pictures, all looked at; no hole in any frame of the menus and shops | nothing cut off; lines out of place corrected in build 32 |
| Order of the floors, entrances, number, places and contents of the chests | read in the GBA's code (0x64DDC, 0x5C834) beside ours | the same |
| The 67 new monsters' pictures | test `t_pics` (figure, outline, colour as a whole); by eye, all 67 | 50 use the same figure as on the GBA, 17 have the outline of the GBA's picture; two are smaller (`docs/DIFFERENCES.md`) |
| Figures of the extra dungeons (62), their steps and turns | by eye, each in four directions; which frame is which: read from the GBA's animations | the NES's figure where it has the same character, else drawn from the GBA's, in three colours |
| Tile sets of the extra dungeons (19) | by eye: the same places on both; test `t_deep outside` for the edges | 14 small maps had stripes around them, corrected in build 29 |
| Gear with a rule of its own; what spells add; items and cures in the menus | test `t_gear`; test `gba_compare`: the GBA's own routines on the same numbers | equal since build 31 (seven pieces of gear had no rule, sums stopped at 255) |
| The 87 maps of the extra dungeons that are not worlds, square by square: where one can walk, stairs, black outside | test `t_squares` against the GBA's maps | equal since build 31 but for the railings (`docs/DIFFERENCES.md`); four floors had holes to the outside, eleven were drawn beyond their edge |
| What stands in the way on the floors with the NES's caves: rock, crystal, pillar, water or wall | by eye: every such floor beside the GBA's; test `t_squares` | drawn as what it is since build 34; pieces of wall on 55 floors before (found by the maintainer) |
| The floors of the extra dungeons with drawings of their own (towns, gardens, houses, the bridge scene) | by eye: every one beside the GBA's; test `t_scenes bridge` | sixteen of them drawn anew in build 35: wrong pieces, dark patches under chains and walls (found by the maintainer) |
| The pictures of every floor as they are in the console's memory | test `t_deep pictures`: every tile of the 93 floors against what was drawn for it, also after the menu | all right in build 35; those of the six outdoor floors were scrambled in builds 31 to 34, and no test looked at them |
| Sounds in the scenes of the extra dungeons | the commands of the GBA's scripts, one by one; a sound without a counterpart stops the build (`SOUNDS` in `tools/soc.py`); each one recorded once from both games and fitted by length, loudness and pitch over time; test `t_scenesound` sees to it that they stay so (it does not listen to the GBA again) | since build 31 close in length and pitch, in the NES's voices; most were cut off after 0.1 seconds before |
| The nine songs | tests `t_tunes`, `notes.py`: every note against the pitch of the GBA's samples; listened to by the maintainer | 3,569 notes, 0 wrong |
| Texts | test `t_all` (every message is spoken), `t_dialogue` (every page on the screen); test `t_texts`: every dialogue of the finished ROM word by word; test `t_talk`: who says what and when | 767 dialogues, 13,481 words equal; six people said something else until build 31 |
| Movements in the scenes of the extra dungeons | filmed in the GBA game, frame by frame; test `t_deep` (m150, m172, m183, m188) | the same steps, turns, pictures, fades and pauses since build 31 |

Run in Mesen as well (build 35): the menus, items, battles, texts and the ending of the normal game (`test/text.lua`), 88 floors of the extra dungeons on foot
and their new scenes (`test/caves.lua`); in QuickNES the same picture as in our own core (`t_quick`).

Not compared: nothing was tried on a real console.
