# Soul of Chaos

The four extra dungeons of Dawn of Souls: all 92 maps at the GBA's full size, with their people, events, bosses, monsters, chests, shops, texts
and music. Everything is made at build time from the user's own Dawn of Souls ROM; nothing of it is in this repository.

| Dungeon | Where | Opens after | Floors | Always the same |
|---|---|---|---|---|
| Earthgift Shrine | cave west of Cornelia (134, 141) | Lich | 5 | B5: Echidna, Cerberus, Ahriman, Two-Headed Dragon |
| Hellfire Chasm | cave on the northern peninsula (95, 60) | Marilith | 10 | B5: Scarmiglione, Cagnazzo. B10: Barbariccia, Rubicante |
| Lifespring Grotto | a ring in the sea, by ship (98, 162) | Kraken | 20 | B5: Gilgamesh. B10: Atomos. B20: Omega, Shinryu |
| Whisperwind Cove | cave (204, 179) | Tiamat | 40 | B10: Typhon. B20: Orthros. B30: Phantom Train. B40: Death Gaze |

The other floors come in another order in each visit (`FloorMap`: from the seed of the visit). A visit is good for one of the bosses of a floor that
has several; the next one begins anew. A visit is kept in each save file, with a sum of its own.

## Floors of any size
- Up to 192 x 64 and 128 x 112 squares. The NES's 4 KB for a map ($7000) are a window of 64 x 64 squares that goes round;
  blocks of 16 x 16 come in while the party walks (`U_BigStep`, in pieces that fit into one frame). `cur_map` $80 and up.
- A block is two bits and tokens for pairs of squares; the table of pairs is one per set (`tools/soc_pack.py`, read at $6D00).
- `soc_open`, `soc_gone`, `soc_side`, `soc_flag`: chests, people and marks of the floor.

## How a floor looks
- Where the GBA uses the walls of a dungeon of the normal game, the floor has the NES's own tiles, colours and music of that dungeon (`STYLES`).
- What stands on the ground there (rocks, stalagmites, crystals, pillars: `ROCKS`) is drawn as such since build 34, and the walls go around it; the
  water's edge of the Sunken Shrine is water (`SHORES`). The NES has a crystal, a stalagmite and a pillar; the rock is ours, and the Flying Fortress
  got the pillar of the Chaos Shrine (`tools/rip.py`, in tiles and squares that the original leaves unused). In rooms: `R_ROCKS`, `POOLS`.
- Towns, castles, gardens, caves of ice and water: tiles made from the GBA's by `tools/soc_art.py` (needs numpy): 112 squares, 84 pictures, three
  palettes for a set; the fourth belongs to the text box. Floors with the same squares share a set.
- The outdoor floors are drawn with the NES's world map: canoe, ship and docks work as there. Thule tells of the airship under the sands; after that
  the palm of the oasis brings it up.

## People and events
- The GBA's event scripts were read command by command and written again as small scripts of our own (`happenings()` in `tools/soc.py`; commands
  0-35 in `src/ult_soc.asm`): texts, questions, battles, marks, doors, gifts, trades, shops, healing, sounds, pauses, steps and
  turns, the "!", the ruby, the fades. A command or a sound that is on neither list stops the build,
  and so does an entry of a map that is of an unknown kind. An entry without a script is a square that nobody can step on (a grave, a table).
- The GBA has up to 32 people on a floor. Here the 15 nearest are there, the others wait where they are until the party comes near.
- People have the NES's pictures where it has the same character, else one made from the GBA's (`tools/soc_people.py`).
- In the forest of Earthgift Shrine 32 soldiers stand about; who speaks to one has a battle. Some of them stand in the only way.

## Battles
- The GBA's formations: each kind of floor has 8 for floors 1 to 10 of a dungeon, 8 for 11 to 20 and so on (0x5B534); the floors that are worlds have
  8 on land and rivers, 8 at sea. `test/gba_compare.py monsters` asks the GBA's routine for every floor and depth. (Up to build 30 every floor
  had another row, and the later ones those of other tables: our tests took the rows from the same tool that had read them.) In these battles monster numbers 0-66 are the new ones (128 and up), 67-127 the normal game's.
- 50 of the 67 new monsters are recoloured ones, as on the GBA; the colours of 27 were chosen by eye beside its pictures (`BY_EYE` in `tools/soc_monsters.py`). The 17 bosses have pictures of their own, with six colours (`boss()` in
  `tools/soc_monsters.py`); Atomos and the train share tiles that look alike, 110 at most.
- Eleven new attacks (numbers 26-36 of the enemy attacks). HP, statistics, spells, attacks and what they leave are the GBA's.

## Music
Mini Boss Battle, Boss Battle A and B, Last Boss, Church, The Ruined Castle, Build that Bridge!, Restoration of the Crystals and Into the
Depths, where Dawn of Souls has them, in the normal game too; everywhere else the NES's own songs (`TRACK` in `tools/soc.py`). Inn, Game Over
and The Lute the NES has itself. `tools/tunes.py` takes the notes out of the user's GBA ROM; the player is `src/tuneplay.inc`.

- **Sound**: like the original's own songs: a 25% square wave for the tune, a 12.5% one for the second voice, the triangle for the bass, the
  original's curves of loudness, no drums.
- **Arrangement**: by hand, section by section (`SONGS`): who has the tune, who answers, who is the bass. (Builds 21 to 26 let a rule choose in
  each bar: right notes, but the tune was often in the second voice or missing, and the bass of two songs was not the bass.)
- **Pitch**: the GBA's samples do not all sound at the key that is written: some are an octave or two away, the organ 18 half tones, the horn 9
  (`SOUNDS`). `test/notes.py` measures the samples by itself and finds every note of the finished tunes on the GBA. A slide becomes one note
  for each half tone.

## Figures and the ride in the barrel
- `tools/soc_people.py` reads which frame is down, up and left from the GBA's own animations (they are not in the same order for all).
  What does not walk is one of three kinds: a thing (always the same picture), a flame (four pictures, 8 frames each) and a figure
  with two pictures (the statues of the Fiends, the dancers). `Things` in `src/ult_soc.asm` shows them.
- The hide-and-seek asks for the kid with the black, blue or red hair: exactly one child of the town has each.
- `src/ult_ride.asm`, `tools/ride.py`: the barrel in Onrac asks first; then the ride down to the Sunken Shrine (light, ruins, bubbles,
  fish) with "Into the Depths", and up again on the way back. A or Start ends it early.

## What is not like on the GBA
In `docs/DIFFERENCES.md`, with all the rest.

## Tests
`test/t_all.py` looks in the build's data whether everything of the user's Dawn of Souls ROM is there (maps, people, texts, formations, attack lists,
songs), `test/t_sources.py` whether every item can be found; `test/t_rom.py` compares the finished ROM with it (numbers of all monsters, weapons and armor,
chests), `test/t_pics.py` the pictures of the new monsters. `test/t_soul.py` plays the first two dungeons, `test/t_deep.py` the last two (each special floor by itself, and whole visits on foot with
every chest), `test/t_music.py` looks which song plays where, `test/t_tunes.py` listens to the added ones.

## GBA tables
Dungeons 0x2187F8 (12 bytes: floors with a fixed place, first of them, pool, first of the pool, places, chest contents), floors 0x217E08 (12: group,
entrances, chest places, two lists), maps 0x21F274, tilesets 0x21DC54, objects 0x1E4F40, events from 0x2328 on 0x6A98, commands 0x213C70, encounters
by group (code 0x5B85C), formations 0x2288B4 (20 bytes), monsters 0x223F4C, attack lists 0x22F17C by 0x22F0B8, pictures 0x222604, chests per floor
0x218400, songs 0x29708C.
