# Soul of Chaos

The four extra dungeons of Dawn of Souls. **Earthgift Shrine is in (build 7).** The others are measured
only: see the end.

## Earthgift Shrine
- The cave at the foot of the mountains west of Cornelia (134, 141), where the GBA has it. The gate is
  shut until Lich is defeated; the dwarf in front of it speaks as on the GBA.
- 5 floors. The first four (two caves, a forest, a desert) come in another order in each visit;
  2, 2, 3 and 4 of their chest places have a chest, with the GBA's things for each depth
  (at most as many as a floor has places). B5 has the four bosses.
- Echidna, Cerberus, Ahriman, the Two-Headed Dragon: HP, statistics, attacks and what they leave
  (always; no EXP, no gil) are the GBA's. After one of them the door of its room is barred, so a visit
  is good for one boss. The crater behind it goes to the closed room in the middle, the crater there
  outside. The next visit begins anew.
- Battles: the GBA's formations for each kind of floor and depth (`soc_encounters`), 26 of them.
- One change: the desert has 100 x 100 squares on the GBA and 64 x 64 here. The oasis, the palms (as
  they stand together), the chests and the stairs are where they were, closer together.

## How it is made
- `tools/soc.py`: the walls and paths of the GBA's maps, drawn with the NES's cave tiles by the rules
  of its own caves, or with its world map's tiles. `tools/soc_monsters.py`: numbers, attack lists, formations;
  colours for the monsters that are recoloured ones of the base game (from what the GBA recolours),
  and the bosses' pictures in 2 x 3 colours. All at build time, from the user's ROM.
- Map numbers $80 and up (`cur_map`); hooks in bank 1F ("Soul of Chaos"), code in `src/ult_soc.asm` (bank
  $15) and `src/ult_socbtl.asm` ($16, $17).
- In these battles (`soc_btl`) monster numbers 0-66 are the new ones (128 and up), 67-127 the base game's:
  the battle code takes $80 and up for "nobody".
- A visit is 7 bytes (`soc_seed`...), kept behind each save file with a sum of their own: files of
  before load as before.

## GBA tables
Dungeons 0x2187F8 (12 bytes: floors with a fixed place, first of them, pool, first of the pool, places,
chest contents), floors 0x217E08 (12: group, entrances, chest places, two lists), maps 0x21F274, tilesets
0x21DC54, objects 0x1E4F40, encounters by group (code 0x5B85C), formations 0x2288B4 (20 bytes), monsters
0x223F4C, attack lists 0x22F17C by 0x22F0B8, pictures 0x222604, chests per floor 0x218400, events 0x6A98.

## The rest: does it fit?

Measured 2026-12-21 in the user's Dawn of Souls ROM. Free now: banks 13-1E (192 KB) and the
ends of banks 10-12 (19 KB): 211 KB. (Before Earthgift Shrine, which took 20 KB.)

| Part | How much there is | KB on the NES | How sure |
|---|---|---|---|
| Maps | 91 (records 120-210): 4 entrances, 75 floors, rooms | 48 (LZ); 80 in the NES's own run-length format | measured: 42 maps converted with tiles learnt from the base game's maps |
| Tilesets | 15 that only Soul of Chaos uses; the other 18 match the base game's | 30 (LZ); 45 raw | from the size of the NES tilesets |
| Boss pictures | 17 (1,310 tiles); the other 50 monsters are recoloured base monsters | 20 | measured |
| Texts | 470 messages | 23 | measured, packed like the script |
| Monsters, formations, names | 67 monsters | 6 | estimate |
| Items and gear | about 80 more | 5 | estimate |
| People, chests, stairs, events | 158 event entries | 6 | estimate |
| New people sprites, music | | 7 | estimate |
| Code | | 16 | estimate |
| **Total** | | **about 160** (155-180) | |

It fits in 512 KB with LZ-packed maps and tilesets, with 30-50 KB left. In the formats the
NES game uses now it does not.

### What needs work, apart from space
- 25 floors are larger than 64 x 64 (the biggest 177 x 45 and 106 x 94). The NES keeps a
  whole map in 4 KB of RAM. Way out: read them row by row as the overworld does.
- Item numbers are one byte and all 256 are used. The gold amounts of chests (68 numbers)
  have to become something else. The save has room for the new counts.
- Formation numbers, and names beyond 128 monsters, need a second page.
- A formation can only show pictures of one 2 KB page. New formations mix pages, so each
  picture has to be loaded by itself (CHR RAM allows it).
- Atomos (141 tiles) and the Phantom Train (161) are over the 112 tiles for monsters.
- Boss pictures have 15 colours; the NES has 3 per 16 x 16 square. They need a redraw, not
  only a conversion.

### Where it is in the GBA ROM
- Map records: 0x21F280, 32 bytes: name x3, event list, count, layout (LZ77: 8 bytes with
  the size, then 16 bits per tile), tileset, kind.
- Monster pictures: 0x222600 + 12 * row; monsters 0-126 are rows 39-166 (Chaos 166), the
  bosses 128-144 rows 167-183, the other monsters 145-194 rows 184-233.
