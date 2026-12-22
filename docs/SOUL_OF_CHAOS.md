# Soul of Chaos: does it fit?

Measured 2026-12-21 in the user's Dawn of Souls ROM. Free now: banks 13-1E (192 KB) and the
ends of banks 10-12 (19 KB): 211 KB. Nothing of this is built yet.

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

## What needs work, apart from space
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

## Where it is in the GBA ROM
- Map records: 0x21F280, 32 bytes: name x3, event list, count, layout (LZ77: 8 bytes with
  the size, then 16 bits per tile), tileset, kind.
- Monster pictures: 0x222600 + 12 * row; monsters 0-126 are rows 39-166 (Chaos 166), the
  bosses 128-144 rows 167-183, the other monsters 145-194 rows 184-233.
