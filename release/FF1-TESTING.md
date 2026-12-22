# FF1 Ultimate: what to test

Build 8 (2026-12-22), `ff1-ult.nes` CRC32 `F719C4A4`. When something looks wrong, a
screenshot and the save file (`.sav`) are enough.

## Checked by the test programs
| What | How much |
|---|---|
| Every dialogue, page by page, on the screen | 329 texts, 447 pages |
| Who says what at each step of the story (people with several texts) | 42 cases |
| Every name in full on every screen (battle, bag, equip, magic, shops) | 845 checks |
| Formulas, and all weapons and armor, against the real GBA code | 0 different |
| Every enemy formation fought to the end | 245 of 245 |
| Rules, chests, shops, saves, bug fixes | done |
| Save, power off, go on: overworld, canoe, ship, airship, town, dungeons up to 5 maps deep; the way back out | done |
| Buying and selling any amount, with little and with much gil, full and empty bags | 8 shops |
| SELECT in Equip: nothing in the bag is better, nothing is lost | 32 characters |
| What the shops show while browsing: change, arrow, who can use it, who can learn | 8 gear and 5 magic shops |
| Every item in the menu and in battle: effect, used up, not used up without effect | 43 items |
| What monsters leave, at the chance of the GBA | 49 monsters |
| Equip in battle: numbers, spells that were cast before, bag, turn | 40 changes |
| Saves of build 3: bag and worn gear | 4 saves |
| Three files: save, load, replace, damaged file, inn with and without an empty file | 20 checks |
| Inn in Cornelia as played: through the door, sleep, switch off, load, walk, go in again | 7 checks |
| Battle boxes: every edge, with every monster's name; nothing in the last lines | 128 monsters |
| Earthgift Shrine on foot: 8 whole visits, every chest, a save on every floor | done |
| Its four bosses: words, fight to the end, loot, barred door, way out | 4 of 4 |
| Its formations fought to the end, HP and intelligence as in the GBA ROM | 46 of 46 |
| The battles that come by themselves: only the ones of that floor and depth | 4 visits |
| The order of its floors | all 24 come |
| Hellfire Chasm on foot: whole visits, every chest, a save on every floor | 6 visits |
| Its bosses: words, fight to the end, loot, barred door, the way on and out | 5 of 5 |
| Its 72 formations fought to the end (long ones shortened after 40 seconds) | 72 of 72 |
| Its battles that come by themselves, on land and at sea | 4 visits |
| Every formation of both dungeons started 12 times: who, how many, never nobody | 118 of 118 |
| In a room with somebody at the door: one gets out | done |
| The three worlds: a way to every chest place, to Thule and out; no river without a canoe, no landing at a coast without a dock, none on water; around the world by airship; saves on board and in the air | 3 of 3 |
| The people of the maze and the bats: they walk, and one can talk to them | 4 visits |
| A file saved by build 7 in Earthgift Shrine | goes on |
| A save made by build 4 itself, loaded here | 0 different |
| Bestiary: who is recorded, name, frame and picture page of each monster | 186 monsters |
| Who acts first, against the real GBA code | 500 rounds, 0 different |
| Config, play time, Order, battle cursor | done |
| Random buttons in battles and menus | 16 parties: no crash, no lost gear |
| Menus, shops, talk, battle, bridge scene and the whole ending in Mesen | looked at |

## Please try (new in build 8)
1. **Hellfire Chasm**: with the airship to the marshy peninsula in the north, north-west of Cornelia
   (Marilith must be defeated). Land on the grass at its east end and walk west.
2. **The worlds**: on some visits a floor is a little world. The ship waits near the start. With the
   levistone or the airship of your own, an airship stands in a desert: A to take off and to land.
   Where the ship waits is my guess: I could not find it in the GBA's data.
3. **The bosses**: 4,000 to 15,000 HP. Too hard, too easy?
4. **The maze**: do the people get in your way too much?
5. **Bestiary**: the new monsters and bosses.

## Still good to try from build 7
1. **Earthgift Shrine**: from Cornelia west, the cave at the foot of the mountains (Lich must be
   defeated). Talk to the dwarf before and after that.
2. **The floors**: forest, desert (the stairs are at the oasis), caves. Do they look right on your screen?
3. **The bosses** of B5: your level against the GBA's numbers (4,000 to 5,000 HP). Too hard, too easy?
4. **Save on a floor**, switch off, load: the same place, and the open chests stay open.
5. Which of the monsters' colours do you not like?

## Still good to try from build 6
1. **Battle**: is every box whole on your screen now, names, damage and messages?
2. **Inn**: sleep, switch off, load: at the door of the inn, in town.
3. **New game**: SELECT changes only the selected character.

## Still good to try from build 5
1. **Your save of build 4**: it should be File 1. Keep a copy first.
2. **Save to File 2 and 3**, load each one, and rest at an inn: does it save to the right file?
3. **Battles**: fast characters act first more often now. Does it feel right?
4. **Config, Bestiary** after some battles: pictures, numbers, left and right.
5. **Items, SELECT** (key items) and **Magic, SELECT** (forget a spell).

## Still good to try from build 4
1. **Shops**: is it clear now who can use a weapon or armor, and who gets better?
2. **Magic shops**: the spell first, then the character.
3. **Items**: the new list with descriptions; use some in the menu and in battle.
4. **Equip in battle**: change a weapon, then attack.
5. **Your save of build 3**: is everything still in the bag?
6. **Dash**: only in towns and dungeons.

## Still good to try from build 3
1. **Save in a dungeon**, switch off, go on: same place? Then walk out, or use Teleport and Exit.
2. **Shops**: buy several at once, sell from the bag, look at the numbers for each character.
3. **Equip, SELECT**: do you agree with the gear it picks?
4. **Config**: always dash, battle cursor on Memory. Which should be the default?
5. **Gil**: start a new game with 500 gil and the new prices. Too easy, too hard?

## Still good to try from build 2
1. **The King** on the first visit (long talk), then the dancer in Cornelia as the story goes on.
2. **Reading**: is the text easy to read, do the pages end in good places?
3. **Battle**: Items with potions, Magic in two columns, monsters with long names.
4. **Shops and the bag**: the new lists, the pages of the item menu.
5. **A save of build 1 or 2**: does it go on as before?

## Still good to try from build 1
1. Your own save of the original game: level, spells, worn gear, bag. Are the MP fair?
2. Difficulty: the bosses have the GBA's HP (Garland 212, Lich 1,200, Chaos 20,000).
3. Class change, then a Knight or Ninja: 0 MP at first, MP with each level.

## Not tested
- A complete playthrough and a real console.

## Bugs of the original that are fixed
TMPR and SABR; LOCK and LOK2; XFER; HEL2; enemy whole-party spells skipping their
caster; weapon elements and kinds; enemy attack elements; HARM against the party;
attacks at a defeated enemy (they go to another one); sleeping enemies that woke at once; the confused last
enemy (the battle could hang); running; several levels in one battle; Black Belt
defense; party order after a battle; CUR4 for the dead; MP missing in a save made with
a House; colours of some mixed groups.
