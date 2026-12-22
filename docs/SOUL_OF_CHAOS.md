# Soul of Chaos

The four extra dungeons of Dawn of Souls. **Earthgift Shrine (build 7) and Hellfire Chasm (build 8) are
in.** The others are measured only: see the end.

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

## Hellfire Chasm
- The cave on the peninsula in the north (95, 60); it opens when Marilith is defeated. 10 floors: B5 and B10 are
  always the same, the other eight come in another order in each visit. 2, 2, 3, 3, -, 3, 4, 4, 5 chests.
- B5: Scarmiglione (after his defeat he speaks and fights again) or Cagnazzo. The crater behind them goes to the
  closed room with the stairs to B6 and the way out. B10: Barbariccia or Rubicante, and a chest.
- Three new attacks: Thunder, Scorch, Ray (numbers 26-28 of the enemy attacks).
- The maze has 32 people on the GBA, the ruins 32 bats. The NES can have 15 on a map: which ones follows from the visit.
- One floor (GBA map 149) is one of three worlds: 149, 210, 211 (table 0x214CA0). Theirs are 115 x 90, 120 x 100 and
  110 x 90 squares, the NES's maps 64 x 64: see "thin" below. Canoe, ship and docks work as on the world map. An airship
  stands in the desert if the party has the levistone or had it; without it the second world, which can only be left by
  air, does not come.
- **Guess:** where the ship is at first. Nothing in the GBA's data was found; here it is at the first place of the open
  sea that the party comes to. (Thule's island in the second world can only be reached by ship, so it must be there
  from the beginning.)

## How it is made
- Maps larger than 64 x 64: `thin` in `tools/soc.py` takes out winding lines of squares where walls, sea or corridors
  are longer than needed. No path opens or closes, corridors of two squares stay two squares wide, and the
  starts, stairs and chests stay. The build stops if a start cannot reach the stairs and every chest place.
- The worlds are drawn with the NES's world map tiles; which square is what is learnt by laying the two games' world
  maps over each other (the GBA's lies 7 squares up and left). `U_SocTravel`, `U_SocBoard`: the vehicles; `soc_veh`,
  `soc_shipx`... are kept in the save (3 of the 5 bytes with a sum of their own, so files of build 7 load).
- The layout of a formation (nine small, four large, 2 + 6) follows from the sizes of the NES's pictures, not from the
  GBA's kind: there a wolf is a large one.
- The text box shares a palette with the map outdoors (`SocBoxPalette`).
- Each dungeon has its own list of formations (`lut_DunForms`), its bosses first: a formation number is one byte.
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
  whole map in 4 KB of RAM. Those of Hellfire Chasm could be made smaller without losing anything (`thin`).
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
