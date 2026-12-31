# FF1 Ultimate: what to test

Build 35 (2026-12-31), `Final Fantasy - Ultimate.nes` CRC32 `F4A53D8F`
(called `ff1-ult.nes` before; rename your `.sav` in the same way). When something looks wrong, a
screenshot and the save file (`.sav`, in RetroArch `.srm`) are enough.

## Checked by the test programs
| What | How much |
|---|---|
| Every dialogue, page by page, on the screen | 281 texts, 393 pages |
| Who says what at each step of the story (people with several texts) | 59 cases |
| Every name in full on every screen (battle, bag, equip, magic, shops) | 1132 checks |
| Every menu, shop and battle list with the longest names and largest numbers, looked at in pictures | about 1,200 pictures |
| The boxes of a battle: every monster's name beside everything that can stand there (attacks, spells, hits, damage) | 195 names |
| Formulas, and all weapons and armor, against the real GBA code | 0 different |
| Level-ups against the real GBA routine on the same dice: 12 classes x 98 levels, and careers from level 1 to 99 with and without the class change (EXP needed, HP, MP, stats, accuracy, evade, magic defense, magic level) | 2,352 level-ups and 48 careers, 0 different |
| Every enemy formation fought to the end | 245 of 245 |
| Rules, chests, shops, saves, bug fixes | done |
| Chests, people, shops, inns, healers and the caravan of the normal game, place by place against the GBA ROM and its screens; every message of the scripts of the extra dungeons | 249 chests, 264 people, 39 shops, 14 prices, 213 messages |
| Save, power off, go on: overworld, canoe, ship, airship, town, dungeons up to 5 maps deep; the way back out | done |
| Buying and selling any amount, with little and with much gil, full and empty bags | 8 shops |
| SELECT in Equip: nothing in the bag is better, nothing is lost | 32 characters |
| What the shops show while browsing: change, arrow, who can use it, who can learn | 8 gear and 5 magic shops |
| Every item in the menu and in battle: effect, used up, not used up without effect | 43 items |
| What monsters leave, at the chance of the GBA | 49 monsters |
| Equip in battle: numbers, spells that were cast before, bag, turn | 40 changes |
| Saves of build 3: bag and worn gear | 4 saves |
| Three files: save, load, replace, damaged file, inn with and without an empty file | 20 checks |
| Inn in Cornelia as played: through the door, sleep, switch off, load outside of the town, walk; Save in the menu keeps the place | 7 checks |
| Battle boxes: every edge, with every monster's name; nothing in the last lines | 128 monsters |
| A save made by build 4 itself, loaded here | 0 different |
| Where every item, weapon and armor comes from, against the GBA ROM | 177 of 177 as there (108 without the extra dungeons) |
| The four extra dungeons on foot from top to bottom, every riddle and chest, saving and loading on the way | 4 visits of Earthgift Shrine, 6 of Hellfire Chasm, 2 each of Lifespring Grotto and Whisperwind Cove |
| Omega and Shinryu: 35,000 HP; a hit takes what it shows, a spell without damage nothing | 2 bosses |
| All 17 bosses beaten; every spell and attack of the 67 new monsters in a real battle | 77 cases |
| Is everything of the extra dungeons there? Every map, the people and places of chests, every text (is it spoken?), formations, attack lists, songs: the build's data against the GBA ROM | 1413 checks |
| The finished ROM against the GBA ROM: 18 numbers of each of the 195 monsters, what each casts, does and leaves, all weapons and armor, who may learn which spell, the things in the chests of the normal game | 876 checks |
| Pictures of the 67 new monsters in the bestiary: the same figure as the monster whose picture the GBA uses again (50), the outline of the GBA's own picture (17), the colour as a whole | 203 checks |
| The numbers with which a character goes into battle (hits, accuracy, attack, criticals, evade, defense, resistances), against the real GBA code | 1,000 characters, 0 different |
| Accuracy, power, element, targets and effect of the 64 spells and 37 attacks of monsters against the GBA's table | 101, 0 different |
| Every page of the bestiary: eleven numbers against the GBA ROM | 195 pages |
| QuickNES (RetroArch on Android and Steam Deck) beside our own NES: the same pads, the same picture point by point: title, film, new game, maps, menus, bestiary, shops, battles, extra dungeons, puzzle; saving | 58 scenes, 0 different (while the logo ripples in, some lines come a line sooner or later) |
| Late frames while walking on the 15 fullest floors | 0 |
| In a room with somebody at the door outside: one gets out | 3 rooms |
| Bestiary: who is recorded, name, frame and picture page of each monster | 127 monsters |
| Who acts first, against the real GBA code | 500 rounds, 0 different |
| Config, play time, Order, battle cursor | done |
| Main menu: gil (0, 108, 999999) and orbs in the middle of their boxes, also after the item menu | 27 checks |
| Shops: name and gil (0, 108, 999999) in the middle of their boxes, all 8 kinds, also after buying | 91 checks |
| Items, Magic and Config: titles in the middle of their boxes, also after SELECT, using an item and forgetting a spell | 41 checks |
| Chests: every chest of every map opened from each side: looks open, only it changes, still open after the menu; on foot in Cornelia with save and load; closed if one carries 99 | all chests |
| Shops: the party and the table (gear and spells) change in the same frame, all march in step, also after buying | 97 checks |
| Random buttons in battles and menus | 24 parties: no crash, no lost gear |
| The story alone, played by a script (a strong party, made well again between the chapters): New Game on the title screen, every step of the story walked, sailed, paddled and flown, every battle on the way fought, an inn, the caravan, the class change, saving to all three files and loading between the chapters, Chaos, THE END | about 10,750 steps and 240 battles, 61 checks |
| **Everything in one game, played by a script**: the story, every map, every chest, everybody and every shop of the normal game, the 15 Puzzle, every floor of the four extra dungeons with every boss and riddle, Chaos, THE END. Every battle through the menus, healing only with spells, items and beds. **With help**: after the first save the party gets level 99, a Masamune each, 24 spells for each mage, 900,000 gil and a stock of medicine, before the last two dungeons good armor. So it shows that everything can be reached and works, not how hard the game is for a party that grows from level 1 | 140 of the 154 maps, 439 chests, 331 people, 51 shops, 174 kinds of monsters; 412 checks, nothing missed (build 35, in one run). The other 14 maps have tests of their own: 11 are the houses of Whisperwind Cove, one is the bridge scene, two are worlds of the Hellfire Chasm (the game picks one of three for each visit) |
| Sleep and paralysis at the end of a round, against the real GBA routine on the same dice | 500 rounds of 13 fighters, 0 different |
| The same in battles: a real Sleep spell, who acts in the next rounds, the chances, a character asleep | 13 checks |
| What the audit of build 14 found: dice, tonics and apples, gear in battle, battle list pages, drops with 99, bestiary pages, unwritten battery memory, THE END and the save files, doors | 67 checks |
| The same in the menus: the faerie's text, SELECT during a question, the last piece sold, Config after the bestiary, the title screen | 19 checks |
| Every spell in a real battle, chosen in the menu: who is hit, what changes and that nothing else does, the MP; once taking hold and once failing | 64 spells, 128 battles |
| Every spell and special on every monster's list, chosen by the monster in a real battle | all 44 lists, 260 battles, all 26 specials |
| Confused and silenced monsters, to the end of the round and of the battle | 24 rounds |
| What a monster does, surprise and first strike, running, monster against monster, against the real GBA code on the same dice | 6,500 cases, 0 different (but for two overflows of the GBA, not copied: docs/RULES.md) |
| When a battle starts and against which group, against the real GBA code on the same dice: all terrains of the world map, every dungeon floor | 9,000 steps, 0 different |
| How often battles start with the game's own random numbers, and how often each group comes; walking on grass and in a dungeon | 6 kinds of ground, 156,000 steps |
| Every group of monsters (kinds and numbers), against the GBA ROM | 256, 0 different |
| Title and film with nobody at the pad, to the end and back to the title: every scene and text in order, no frame lost, nothing in the first and last lines | 7,200 frames |
| Title and film: the lines of the ripple and the clouds start at the right place | 1,680 writes |
| Start and A at 64 moments of the title and the film: always to the menu, and it looks as ever | 64 |
| Title: every black dot of the logo's letters against the GBA's | 96 line halves |
| The four crystals: what the NES cannot show of them, dot by dot (build 19: up to 756 dots missing, 161 frames) | 360 frames: whole until they meet, then under 200 dots |
| New game: the D-pad to every character, class, name, START without names, B back, the game starts with them | 270 checks |
| The film's music: every note against the arrangement of the GBA's song | 5,000 frames, 0 different |
| Which song plays where: battles, shops, maps, floors of the extra dungeons | against both ROMs |
| The nine songs of Dawn of Souls: every note against the pitch the GBA's own samples have at that moment | 3,569 notes, 0 wrong |
| Every menu, shop, save, bestiary, title and new-game screen: nothing in the first and last line, sprites, video timing | 177 screens |
| Menus, shops, key items, bestiary, talk, battle, bridge scene and the whole ending to THE END in Mesen (the save files are compared afterwards) | looked at |
| An opened chest and the shop tables frame by frame in Mesen | looked at |
| Weapons, armor and items that cast a spell: the spell against the GBA's description, and all 23 pieces of gear used in a battle | 28 descriptions, 23 pieces |
| The 15 Puzzle: how it is asked for, mixing, clock, records, every prize list against the GBA ROM, a whole game solved with the pad, the save | 68 checks |
| Game Clear data: Chaos beaten, the whole ending, saving, the title, the new game (all but the bestiary is as in any new game) | 35 checks |
| Window colors in every menu, a shop and on maps; the cursors with Default and Memory; the class texts against the GBA ROM | 29 checks |
| World map: the 29 names against the GBA ROM, the mark at each place, only places that were seen, kept in the save | 38 checks |

## New in build 35
- **Outdoor floors of the extra dungeons** (forest and desert of Earthgift Shrine, the worlds with ship and airship in Hellfire Chasm): sea, woods and mountains look like those of the world map; in builds 31 to 34 they were striped.
- **Battles**: Goblin Guard, Winter Wolf, Sahagin Prince...: does every name box begin where the others do? Is any name or number cut?
- **The bridge scene** (leave Cornelia Castle by its door after the king had the bridge built): planks, towers and water. Is any piece in a wrong place?
- **Whisperwind Cove, Lifespring Grotto**: towns, gardens, houses, the castle by the lake. Does anything look like a piece of something else?
- **Text boxes** in the extra dungeons and the Chaos Shrine: the box has its edge on all four sides.

## New in build 34
The caves of the extra dungeons are drawn anew: rocks, stalagmites, crystals and pillars stand on the ground (they were pieces of wall), walls follow
the edge of the cave. Look at the entrance of Earthgift Shrine first, then at any floor: does a wall stand where none makes sense? Can you tell where
you can walk? In rooms: pools, statues, altars.

## New in build 33
The ribbon with ULTIMATE is gone from the title; the logo stands alone above PRESS START. Nothing else changed.

## New in build 32
- **Caravan** in the desert: the Bottled Faerie costs 40,000 gil.
- **Reset in a scene** (somebody talks or walks by himself in an extra dungeon), then load: the game goes on where it was saved, and you can walk.
- **Extra dungeons**: walk against graves, statues, tables: nobody can step on them. Is a way closed that you need? (The test programs found none.)
- **Teleporters**: use as many in a row as you like, then have a battle.
- **15 Puzzle** (on the ship: hold A, press B 23 times): the clock stands at 00:00.00 while it asks whether you want to play.
- **Menus**: Status, Config, the bestiary, "How many?" in the shops, the party of a new game, the messages after a victory. Does any text touch
  a frame, stand out of line or miss a letter?

## New in build 31
- **Monsters of the extra dungeons**: they fit the depth now (floors 1 to 10, 11 to 20...). Hellfire Chasm and Whisperwind Cove above all: easier at the
  start than before? Is anything far too weak or too strong for the floor?
- **Gear with a power** (extra dungeons, and what late monsters leave): Ultima Weapon, Rune Axe, Orichalcum, Sage's Staff, Red Jacket, Elven Cloak,
  Angel's Ring. Can you see what each one does in a battle?
- **Temper, Saber, Haste** cast several times on one fighter: the damage goes on growing now. Too much against bosses?
- **Magic menu**: cure somebody with full HP: nothing happens, and no MP are lost.
- **Whisperwind Cove, the dwarfs' village**: a "!" over the dwarf who has what you need. Bring the Titan his ruby and watch: it rises to him, he turns away
  and eats, and walks off to the right and up. Does it look right, does anything flicker?
- **The fairies' garden**: the screen goes white when a fairy helps and dark when she harms.
- **The village of the undead** (before the Phantom Train): the elder steps over the bridge and to the left.
- **The seabed with Gilgamesh**: if a mermaid has seen the sword, he is in the hollow only after she has told you.
- **The bridge scene** after the king's order: hammers. **The Flying Fortress and the Chaos Shrine**: black around the floors.

## New in build 30
- **Battle speed**: the messages of a battle stay as long as Config says (1 slow ... 8 fast). In RetroArch's QuickNES they were gone in a moment before. Is 1 too slow now?
  Then change it in Config.
- **Cursor: Memory** (Config), in RetroArch: save, close the game, load it, open Items. The items come up, not the key items as before.
- **Weapons of Dawn of Souls** (Deathbringer, Kikuichimonji, Rune Staff, Ultima Weapon, Ragnarok...): fewer or more critical hits than before, now the GBA's.
- **Whisperwind Cove, the dwarfs' village**: each trade and the Titan with his ruby have sounds. Do they fit?
- **Bestiary**: Agility and Intelligence on each page.

## New in build 29
- **15 Puzzle**: on the ship hold A and press B 23 times. Is it easy to play with your buttons? Does the music go on without a stop? Is the
  prize in your bag afterwards?
- **Game Clear data**: after THE END press A. Save it into a free file, then choose that file in Load Game: a new party, and in Config
  the bestiary of the old game.
- **World map** (B and SELECT): left and right. Is the name easy to read, and the red mark easy to see?
- **Config**: the colors of the windows (which do you like?), and "Cursor: Memory" in the menus.
- **Whisperwind Cove**: up the river by canoe and into the cave. Up to build 28 nobody could get in: everything in it is new for you.
- **Omega and Shinryu** (Lifespring Grotto, floor 20): they have their 35,000 HP at last (up to build 28 the first hit felled them). Hard,
  but fair with good armor, Haste, Temper and Invisira?
- **Citadel of Trials**: the throne before and after speaking to the old man.
- **New game**: the two lines about each class.
- **Monsters of the extra dungeons**: 27 have new colors. Does one look wrong or hard to see?
- **Gear that casts** (Items in battle: staffs, Light Axe, Defender, robes, Gauntlets...): does each one do what its description says?

## New in build 28
- Nine songs of Dawn of Souls, arranged anew: Garland, Astos and the Vampire (Mini Boss Battle), the Fiends and the bosses of the extra dungeons
  (Boss Battle A or B), Chaos (Last Boss), churches, old castles (The Ruined Castle), the men at the bridge, a crystal that lights up again,
  the ride in the barrel. Does a note sound wrong or is one missing? The song and about how many seconds in is enough.
- Do they begin again without a gap when they are over? Is the map's music back after the crystal's song and after a battle?

## New in build 23
- Onrac, with the Oxyale: press A in front of the barrel. B stays, A gets in: the ride down with its music, and up again when you leave
  the Sunken Shrine by the way you came.
- Whisperwind Cove, the house with the boy who plays hide-and-seek: is the kid with the hair he names easy to tell from the others?
- The bosses Barbariccia (Hellfire Chasm) and Gilgamesh (Lifespring Grotto): colors.
- Flames, statues of the Fiends, children and cats in the extra dungeons: how they move.

## New in build 21: the four extra dungeons
| Dungeon | Where | Opens after | Floors | Bosses |
|---|---|---|---|---|
| Earthgift Shrine | cave west of Cornelia | Lich | 5 | B5: one of Echidna, Cerberus, Ahriman, Two-Headed Dragon |
| Hellfire Chasm | cave on the northern peninsula | Marilith | 10 | B5: Scarmiglione or Cagnazzo; B10: Barbariccia or Rubicante |
| Lifespring Grotto | a ring in the sea in the south, by ship | Kraken | 20 | B5: Gilgamesh; B10: Atomos; B20: Omega or Shinryu |
| Whisperwind Cove | cave in the south-east | Tiamat | 40 | B10: Typhon; B20: Orthros; B30: Phantom Train; B40: Death Gaze |

Please look at:
1. **Walking on large floors**: does the picture ever jump, or show wrong squares at an edge?
2. **People and riddles**: Gilgamesh, the dragons and Bahamut, the ghosts, the ten dwarfs, the fairies, the robot, the beavers, the children, the
   village and its train, the fair. Does everybody say something that makes sense, and does the way open afterwards?
3. **The outdoor floors** of Hellfire Chasm: canoe, ship, and the airship that a palm brings up (Thule tells you).
4. **Bosses**: picture, colours, music. Too hard or too easy? The numbers are the GBA's.
5. **Cornelia**: the four teachers in the yard of the inn (A yes, B no), the Chancellor, and the men at the bridge when you leave the castle after the
   king's order (only in a game where the bridge was not crossed yet).
6. **The music** in temples, inns, some ruined castles, with the lute, at the crystals, and in boss battles.
7. **Your save of build 20**: does it go on?

Less than on the GBA: at most 8 places of chests on a floor (two floors have 10 there), and at most eight people side by side.

## Changed in build 20
From the play notes on build 19.
1. **New game**: the D-pad goes freely to each of the four; A writes a name, B changes the class, SELECT gives a name, START goes
   on. Who has no name yet gets one. Then "Ready?": A starts, B goes back.
2. **Logo on the title**: the Y had lost the right half of its stem.
3. **The four crystals**: upper and lower one part first, left and right follow; when they meet they do it a little faster. No flicker.
4. **Music of the film**: in the solo the bass played the GBA's soft echo of the melody as loud as the melody, a little late; now
   it holds the first note of the harp in each bar. After it the bass no longer leaves for three high notes. The drum is on the beat.

## Changed in build 19
**Title and opening film** of the GBA, instead of the blue page of text. After power-on: the crystal, the logo that ripples
in, the Warrior of Light, and a ribbon with ULTIMATE (gone since build 33). Press nothing for half a minute and the film starts (about a minute and a half): storm, Mirage
Tower, Onrac, Cave of Earth, the prophecy, the four crystals, the logo. Start or A goes to the menu at any moment.

Please look at:
1. **The clouds**: three bands that move at different speeds. Is there a broken line between them?
2. **The logo while it ripples in**: does the picture shake or tear anywhere?
3. **The four crystals** (see build 20).
4. **The sound**: the film's own music, and thunder with each lightning.

The game itself is that of build 18.

## Changed in build 18
**When battles start** follows the GBA. The chance grows with every step since the last battle or since you entered
the map. Average steps between two battles:

| | builds 1 to 17 | now |
|---|---|---|
| Grass | 26 | 22 |
| Forest, deep inside of a big one | 26 | 16, 12 |
| Marsh, in the south | 26 | 31, 54 |
| Desert, river | 26 | 54 |
| Sea | 85 | 113 |
| Dungeons | 32 on most floors | 16 to 54, 22 on more than half of them |

On the southern rivers you meet the monsters of the northern
ones, as on the GBA. Five groups can have another monster with them, or fewer of one.

## Changed in build 17
Compared with the GBA code, these were still the NES's rules. Now they are the GBA's:
1. **Monsters cast less**: about a third fewer spells. Special attacks (breath, gaze...) are as often as before.
   **Chaos** has the GBA's order of actions and casts 1 time in 5 (it was 1 in 2); more of his turns are special attacks or hits.
2. **A silenced monster** goes on with special attacks and hits. It used to lose those turns.
3. **A confused monster** hits one of its own side, or itself, with its normal attack. It used to be a weak Fire.
4. **Surprise and first strike**: a free first round comes 5 to 7 times in 100 battles, whoever leads. It was 9 at
   the start and up to 40 with a fast, lucky leader. Being surprised: 13 in 100 at the start, 8 in the
   middle of the game (it was 11 and 0), never with a very good leader. Some groups are better at it.
5. **Running**: intelligence, agility and luck of the one who runs, against the monsters that are left. Easy from slow,
   weak monsters, hard from nimble ones.

## Changed in build 16
**Sleep and paralysis** now end as in Dawn of Souls. Everybody who is asleep or paralysed gets one roll at
the end of each round (not at the own turn), and none in the round in which it began. A monster with more
than 80 HP always wakes up at the end of the round after the spell, so Sleep costs it that whole round; one
with 80 HP or less may sleep on. Paralysis ends 1 time in 4. The same goes for your characters.

## Fixed in build 15 (found by an audit of the code; none of it was reported by a player)
1. **THE END erased save files 2 and 3.** If you finished the game with builds 5 to 14, look at those
   files. File 1 was never touched.
2. **The battle dice started again** each time a list with names was shown (items, magic, gear, shops,
   bestiary): battles after a menu began with the same rolls.
3. **Faerie Tonic** stayed for good on a character without MP. A save where a Warrior, Thief, Monk,
   Knight or Ninja has kept 200 MP from one keeps them: tell me and I take them away.
4. **Gear changed in battle** lost strong spells (two times Blink, Temper and Saber many times) and the
   extra hits of a Speed Drink.
5. **Golden Apple, Silver Apple, Soma Drop** were used up at 999.
6. **A game saved on a door** and loaded: black tiles with dots after leaving the room.
7. **The orb altars**: the beam was slanted.
8. Small ones: the text of the Bottled Faerie vanished at once; SELECT pressed during a question acted
   afterwards (best gear, forget a spell, key items); a box stayed after selling the last piece; the
   cursor in Config after the bestiary; battle lists of ten pages and more; "Found" with 99 in the bag;
   one line of the bestiary could not page to the end; the title screen's boxes.

## Please try (new in builds 9 and 10)
1. **Your save**: does it go on? If it was made in an extra dungeon, you are in front of the cave, and
   the cave is gone.
2. **Rooms** in castles and towns: do people get in your way?
3. **Balance**: which monsters, bosses, prices or levels feel too hard or too easy?

## Still good to try from build 6
1. **Battle**: is every box whole on your screen now, names, damage and messages?
2. **Inn**: sleep, switch off, load: outside of the town.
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
- A complete playthrough by a person (a script has finished the game), and a real console.

## Bugs of the original that are fixed
TMPR and SABR; LOCK and LOK2; XFER; HEL2; enemy whole-party spells skipping their
caster; weapon elements and kinds; enemy attack elements; HARM against the party;
attacks at a defeated enemy (they go to another one); sleeping enemies that woke at once; the confused last
enemy (the battle could hang); several levels in one battle; Black Belt
defense; party order after a battle; CUR4 for the dead; MP missing in a save made with
a House; colours of some mixed groups.
