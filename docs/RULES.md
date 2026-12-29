# Rules of Ultimate

"GBA" = Dawn of Souls. Spells and items have their NES names here; on the screen they have
the GBA's (`docs/TEXT.md`). The formulas follow the GBA code; `test/gba_compare.py` runs
both on the same dice.

## Characters
- Start: stats, HP, MP and gear (a knife or staff, and clothes) of the GBA. 500 gil.
- EXP table and growth of the GBA, level 99 at 981,637 EXP; several levels per battle.
- HP per level: vitality/4 + 1, plus 20-25 on strong levels. MP: intelligence/4 + 1,
  plus 10-12. Each stat: sure on its levels, else 1 in 7.
- Attack: strength/2 + weapon (+1 for Black Belts, Black Mages and their promotions).
  Unarmed: Black Belt + 3/4 vitality, Master + vitality, twice the hits, critical
  rate = vitality.
- Accuracy and evade: base + agility + gear; the base grows per level (GBA table).
- Black Belts and Masters get defense for an empty body, head and hands, whatever
  the weapon.

## MP and spells
- One pool up to 999. The cost is under each name in both magic menus.
- A spell level needs a character level (GBA): mages 1, 3, 8, 13, 19, 26, 33, 39; Red
  Mages 1, 4, 9, 15, 22, 29, 37; Knights (levels 1-3) and Ninjas (1-4) 15. Below it the
  shop refuses, and the menus show `--`. Who may learn what is the same in both games.
- Knights and Ninjas have 0 MP at the class change and gain them per level.
- LIFE, LIF2 and SOFT work in battle. Silence stops spells, not items.

## Battle
- Chance to hit: 205 + accuracy - evade (-40 blind attacker, +40 blind target, +40 for
  the element or kind the target is weak to), against 0-200. Hits: accuracy/32 + 1.
- Damage of a hit: attack + 0 to attack, up to 255, - defense. Critical (the weapon's
  number out of 201): + attack. Sleeping or paralysed targets: attack + 1/4, no evade.
- What spells and tonics add (Temper, Saber, Haste, Focus, Strength Tonic...) is kept apart from a fighter's own numbers (`src/ult_gear.inc`, GBA 0x7BE2C):
  accuracy and attack up to 255 more, evade 255 up or down. The sums may be above 255, and accuracy gives hits with all of it. Death and stone take it
  away (0x7028C). Dispel: no wall holds any more in this battle.
- Seven pieces of gear with a rule of their own (GBA 0x7CB40 to 0x7CDC0; `test/t_gear.py`):
  Ultima Weapon: attack = strength/2 + (maximum HP/10) x HP / maximum HP. Rune Axe: with 25 MP every hit is critical, and they are gone.
  Orichalcum: a quarter of the damage comes back as HP; the undead get the damage as HP, and the attacker loses the quarter, and may die of it.
  Sage's Staff: Holy x 1.5. Red Jacket: fire (spells and blows) does nothing. Elven Cloak: 1 attack in 3 does nothing. Angel's Ring: 1/10 of the maximum HP each round, before poison.
- Spell damage: power x intelligence/10 (slower from 50 on) + (intelligence + luck)/2 +
  0 to luck/2; half if resisted, half more if weak. The party's magic defense takes 1/8,
  1/4 (over 100) or 1/2 (over 200) away.
- Cures: (power + intelligence) x 1, 2 or 3 + 0 to half the target's luck.
  In the menu too (0x304DC), a roll for each one; who has all HP is not cured, and if nobody is, no MP are lost. Curaja takes poison away only in battle.
- Poison and regeneration: 1/20 of the maximum HP per round.
- 15 monsters have the GBA's numbers (Chaos: 20,000 HP); the other 113 are the same in
  both games. What they do, see below.
- Who acts first: agility + 0 to 39, highest first; on a tie the party (GBA code 0x79D34).
  The NES shuffled everybody. Monsters have the GBA's agility.

## What monsters do, surprises, running (build 17, `src/ult_ai.asm`)
Compared with the GBA routines on the same dice (`test/gba_compare.py monsters`), and every spell and special
used in a real battle (`test/t_magic.py`).
- A monster (0x79B3C) flees if morale - the leader's level + 0 to 49 is below 80 (the NES took the level twice),
  never from a battle that the party cannot leave. Else it casts a spell with its chance out of 200 (NES: 128, so
  it casts about a third less), else a special with its chance out of 128, else it attacks. The lists of spells and specials
  are the same in both games, but for Chaos: another order, and a spell 1 time in 5 (NES: 1 in 2).
- Silenced, it casts no spells; specials and attacks go on (NES: the turn was lost).
- Confused (0x79BBE), it attacks a random monster of its own side, or itself, with its normal attack (NES: a FIRE). 1 time in 5
  it comes to its senses instead.
- Surprise (0x78970): s = (agility + luck of the leader) / 8; v = s + 0 to 99-s - the formation's rate. Up to 10 the party is
  surprised, over 90 it strikes first. The NES counted s twice and struck first much more often with a good leader.
- Running (0x7ACEC): a roll below intelligence + agility + luck has to be higher than one below the average of the monsters'
  evade + (morale - 100) / 16. The NES: luck against the level.
- Two numbers of the GBA wrap around below 0 (or over 255), and do the opposite of what they are for. Here they do not:
  a formation that is good at surprising surprises (on the GBA the party then strikes first), and monsters far below
  the leader's level flee (on the GBA they stay).

## When battles start (build 18, `src/ult_steps.asm`)
Dawn of Souls 0x5B534 and 0x6682C, compared step by step (`test/gba_compare.py monsters`, `test/t_steps.py`).
- `battlecounter` counts the steps on ground with battles, up to 15, since the last battle or since the map was entered. The chance is
  a number out of 1024 from one of six rows of 15 (`st_rates`): grass, forest, inside of a big forest, marsh, marsh of the south (y from 192 on),
  desert, river, sea; each dungeon floor has its row (`lut_BattleRates` holds the row + 1, 0 = no battles).
- The areas (8 x 8 on the world map), their eight groups and the odds of each are the same in both games. The GBA has a few other
  groups for deserts and for the southern marshes, and one set for all rivers.
- The inside of the big forests is painted on the GBA's map tile by tile; `tools/dos_data.py` reads it. About one tile in ten at the
  edge of a terrain counts as the neighbouring terrain on the GBA; here a tile counts as what it shows.
- NES map 34 is two maps on the GBA: the part above y = 15 has another row than the rest.
- The random numbers of the steps are their own (`StepRoll`, 16 bits, with the frame counter): the ones of the NES gave the same battles
  after the same steps from power-on.
- Formations 0E, 5D, 65, 67 have one more monster, 26 (variant B) another smallest number: now all are the GBA's.

## Bag and equipment
- Weapons and armor are in one bag for everybody, up to 99 of each: chests, shops and the
  smith put them there, shops buy from it. A chest with a 100th piece stays closed.
- An opened chest looks open. The NES game has no picture for it: `tools/rip.py` draws one
  (lid and inside; the front is the chest's own, wood or metal) in tiles $7A-$7D of the map
  sets, which are free. Each chest is a tile of its own, so `U_OpenChests` changes its
  four pictures in RAM when a map is loaded, and `ShowOpenChest` when one is opened.
- Shops: the party and the table at the left change in the same frame (`ShopFrame`).
- EQUIP in the main menu: five slots; damage, hit, defense and evade are shown before
  confirming. Left and right change the character. SELECT puts on the best gear of the bag:
  the weapon by attack, then accuracy; the rest by defense, then evasion.
- All 64 weapons and 70 armors of the GBA are in the tables, with the evade and the stats
  they add (`test/gba_compare.py`). In the base game that means Deathbringer, Kikuichimonji,
  Rune Staff and Genji Armor, which some monsters drop.
- Equip in battle: gear can be changed before choosing the action, as often as one likes;
  the turn is not used up. What spells did to the numbers stays.

## Items
- SELECT in the item menu: items or key items. Both lists are always in the GBA's order, so
  there is no Sort command.
- The 43 items of the GBA, with its effects (codes 0x3110C for the menu, 0x7BE2C for battle).
  HP: Potion 50, Hi-Potion 150, X-Potion all. MP: Ether 50, Turbo Ether 150, Dry Ether all.
  Elixir and Megalixir (everybody): all of both. Phoenix Down: back with 1 HP. Remedy: all
  ailments but death and stone. Emergency Exit: out of a dungeon.
- Outdoors: Sleeping Bag 100 HP, Tent 200 HP and 100 MP, Cottage all (measured in the GBA game).
- Apples and Soma Drop: +10, +5 maximum HP, +5 maximum MP. The five Plus: 1 (half of the
  times), 2 or 3.
- Only in battle: fangs, curtains, Spider's Silk, Hermes' Shoes, Vampire Fang and Cockatrice
  Claw cast their spell; Giant's and Faerie Tonic: 200 more maximum HP or MP until the end of
  the battle; Strength Tonic attack + 10, Protect Drink defense + 10, Speed Drink accuracy + 32.
- An item that another character has already asked for in the same round is not in the list.
- Gear that casts a spell on one target asks for the target. The spells are the GBA's (builds 1 to 28 had others: its numbers were
  read as the NES's, so the Mage's Staff cast Stona and not Fira).
- White Fang: Blizzara, Red Fang: Fira, as their descriptions say. On the GBA it is the other way round.
- Chests: 224 of the 249 on the maps have the same things in both games; the others have what
  the GBA has (`CHESTS` in `tools/dos_data.py`: which chest is which). Shops: the GBA's stock.
- Drops: 49 of the 128 monsters leave something, with the GBA's chance (a roll of 0-99 not
  above the number); not the ones that run away.

## Shops and gil
- The amount is chosen before buying and selling (up and down 1, left and right 10), with
  how many are in the bag and worn, and what the item is.
- While browsing gear: the change of attack and accuracy, or defense and evasion, for every
  character. The ones it makes better move and have an arrow up; down, "=" and "E" (worn) too;
  the ones that cannot use it crouch. Magic shops: first the spell, then who learns it, with
  who can, who has it already, and the level it takes.
- Item shops buy too. Prices of Dawn of Souls, selling for half; 500 gil at the start.

## Main menu
- Magic: SELECT forgets a spell, after a question; the ones behind it move up.
- Config has the bestiary: 195 monsters (128 of the normal game, with Chaos since build 29: Game Clear data keeps him; 67 of the extra dungeons), known
  once defeated, with picture, numbers, weak and strong points and what they leave. The
  pictures are the NES's, found in the formations at build time. Kept in each file.
- New game: the D-pad goes to any of the four characters, A writes a name, B changes the class, SELECT gives one of the
  GBA's names (the 25 with up to 4 letters), START goes on (who has no name gets one) and asks once.
- Order (it was only on SELECT), Config and Save are new.
- Config: dash with B held or always (B then walks); cursor: Default or Memory. With Memory the battle menu opens where
  each character left it (command, spell, item), and since build 29 the main menu, the character, the item list, the slot of
  Equip and the spell as well, as on the GBA; battle speed; the colour of the windows. Kept in the save.
- Window colour (build 29): the GBA mixes red, green and blue in 8 steps each. Here it is one of 26 colours of the NES on
  which white letters can be read (`lut_WindowColors`); it holds for menus, shops and texts. The battle keeps its black boxes.
- New game: under the four characters it says what the class of the chosen one is good at (GBA 0x1E1690).
- Save works anywhere, inside of towns and dungeons too, and shows the place and the time
  played. The maps on the way back are saved with it, so stairs, Teleport and Exit work as
  before. More than 10 maps deep (only in the pillars of the Citadel of Trials) the nearest
  ones are left out: Teleport then goes further back.

## The 15 Puzzle (build 29, `src/ult_puzzle.inc`)
On the ship: hold A and press B 23 times (NES: B 55 times, always 100 gil). As on the GBA (0x3C144-0x3E500): it asks first; a clock;
pieces in their place are red; START shows the three best times, times won and played and the win rate, and the clock stands
still; B asks whether to stop, and hides the pieces. The first records are 0:30, 1:00 and 2:00.
- Solved: something from the list of the record that was broken (1st: Megalixir; 2nd: Turbo Ether, Elixir, Remedy, Hermes' Shoes,
  Emergency Exit; 3rd: fangs, curtains, Spider's Silk, Vampire Fang, Cockatrice Claw), and always one of Potion, Antidote, Gold
  Needle, Ether, Eye Drops, Echo Grass, Phoenix Down or 100 gil (0x1DC318).
- 4096 random steps of the empty place mix it. The song is Build that Bridge!, then the victory.
- `test/t_puzzle.py` solves it with the pad.

## Game Clear data (build 29, `U_GameClear`)
After THE END a button leads on: the game can be saved as Game Clear data. Choosing that file starts a new game that keeps the
bestiary, and nothing else (GBA 0x4E794). The file stays; saving over it warns.

## The world map (build 29, `src/ult_map.asm`)
B and SELECT, as before. The pad goes through the GBA's list: here, the ship, the airship, and each of the 29 places where the
party has been. The title of the picture becomes the name, a second mark blinks at the place.

## The Citadel of Trials (build 29)
The throne works when the old man has been spoken to (NES: at once, with the crown). Before that it says why.

## Moving
- B held: twice the speed in towns and dungeons. Not on the world map.

## Bugs of the original that are fixed
The critical rate of a weapon is its own (the original took the weapon's number, which is the same for its 40 weapons and not for the 24 of Dawn of Souls);
more than 32,767 HP counted as less than nothing: the first hit, or any spell, felled such a monster (the NES has none;
Omega and Shinryu, with 35,000, fell like that up to build 28);
TMPR and SABR raise the attack; LOCK and LOK2 lower the evade; XFER takes resistances
away; HEL2 has its strength; whole-party spells of enemies include their caster; weapons
use their element and kind; enemies attack with their own element, not their weakness;
HARM does nothing to the party; attacks and spells at a defeated enemy go to a random
living one, as on the GBA; sleep and paralysis end as on the GBA (see below; the original woke every enemy
at once); a confused enemy ends its turn properly (the battle could
hang); running does not read the wrong number; Black Belt defense; party order after battles; CUR4 for
the dead and stoned; the House restores MP before saving; the colours of the third group
in mixed formations; the FOG of an enemy adds up; a door closes where it stands (the original drew it
where the last door was opened: wrong after a menu or a battle on the door).

## Sleep and paralysis (build 16)
As Dawn of Souls (0x71A3C, called once at the end of every round, for the party and the monsters alike;
`U_RoundAil`, compared with the GBA routine on the same dice in `test/gba_compare.py`):
- asleep: awake if the maximum HP is above a number of 0-80. So only those with 80 HP or less can go on
  sleeping, and even 1 HP wakes up 1 time in 81;
- paralysed: free again 1 time in 4;
- not in the round in which the fighter got an ailment by a hit or a spell (0x716EC sets a mark; `u_newail`).
At the turn of somebody asleep or paralysed there is only the message; nothing is rolled there. So Sleep
costs a monster the rest of the round it is cast in and the whole next round. Before build 16 the roll was
at the fighter's own turn (as on the NES), which cost one turn only.

## Found by the audit of build 14 (four reviewers of the code, `test/t_audit.py`)
- The picture of THE END was drawn in memory at $6800: since build 5 that is save file 2 and 3. Now $7000.
- The 17th byte of the name buffer was the state of the battle dice: every item, spell or monster
  name put them to 0. The dice are at $6E72 now.
- Faerie Tonic: bit 7 of `ch_origmp+1` says that one was taken (0 MP is a real maximum). Golden and
  Silver Apple and Soma Drop are not used up at 999.
- Equip in battle: the difference to the numbers has 9 bits (spells of +128 and more were lost), and
  the hits that higher accuracy gave are kept.
- A game saved on a door tile and loaded: leaving the room wrote into the tile pictures.
- The orb altars: a timed loop crossed a page (the beam was slanted); the build stops if it does again.
- Battle lists with ten pages and more; a drop with 99 in the bag is not announced; the bestiary's
  last page; battery memory that was never written; a text that was wiped at once (Bottled Faerie);
  SELECT pressed during a question acted afterwards; what stayed on the screen after selling the last
  piece; the cursor in Config after the bestiary; the boxes of the title screen.

## Saves
Three files. Save in the main menu asks for one, and asks again before replacing another game.
Inns and tents save to the file in use, and after loading one stands on the world map (outside of the town), as in the
original; Save in the menu keeps the exact place. A new game without one takes the first empty file, and if
there is none it is not saved there (the inn says so). A damaged file counts as empty.

- $60E7 the best times, $6017 won, $6019 played, $601B the colour of the windows; bit 7 of $60F4: Game Clear data. Bit 3 of
  `game_flags` + map: the party was there.
- $6400-$6BD2: 3 x 667 bytes: "U4", checksum, the used parts of $6000-$63FF (`lut_Kept`) and
  the bestiary. `src/ult_files.asm`. The battle's own memory, which was there, is now $0400-$07FF
  (the map's tiles are loaded again after a battle).
- A save of the original game or of builds 1-4 (1 KB at $6400) becomes file 1. Original: level,
  stats, spells and the gear in use stay, the other gear goes to the bag, the MP are estimated
  from the level, and the EXP are moved inside the level's range of the new table.
- Inside the game: "FF1" and a format number at $60F0 (4: with the records of the puzzle; 3, of builds 4-28, gets the first
  records; 2, of builds 1-3, has other item numbers: `u_oldid`). $60F4-$60FA: Config, battle speed and the time played; $6324 and
  on ($A5 = inside of a map): the place and the maps on the way back.

## The bridge is built (`U_Scene`, `scene()` in `tools/soc.py`)
When the party leaves Castle Cornelia for the first time after the king's order it sees the men who build the bridge, as on the GBA: ten
soldiers at the broken half, then the finished one, with the song "Build that Bridge!". It is one more floor (number 92) of the engine
of the extra dungeons. A bit of `game_flags` that nobody uses ($33) says that it was shown. The party has the picture of the men's leader.
