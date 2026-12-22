# Rules of Ultimate

"GBA" = Dawn of Souls. Spells and items have their NES names here; on the screen they have
the GBA's (`docs/TEXT.md`). The formulas follow the GBA code; `test/gba_compare.py` runs
both on the same dice.

## Characters
- Start: stats, HP, MP and gear (a knife or staff, and clothes) of the GBA. 400 G as on the NES.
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
  shop refuses, and the menus show `--`. Who may learn what is as on the NES.
- Knights and Ninjas have 0 MP at the class change and gain them per level.
- LIFE, LIF2 and SOFT work in battle. Silence stops spells, not items or potions.
- HEAL potion: 50 HP.

## Battle
- Chance to hit: 205 + accuracy - evade (-40 blind attacker, +40 blind target, +40 for
  the element or kind the target is weak to), against 0-200. Hits: accuracy/32 + 1.
- Damage of a hit: attack + 0 to attack, up to 255, - defense. Critical (the weapon's
  number out of 201): + attack. Sleeping or paralysed targets: attack + 1/4, no evade.
- Spell damage: power x intelligence/10 (slower from 50 on) + (intelligence + luck)/2 +
  0 to luck/2; half if resisted, half more if weak. The party's magic defense takes 1/8,
  1/4 (over 100) or 1/2 (over 200) away.
- Cures: (power + intelligence) x 1, 2 or 3 + 0 to half the target's luck.
- Poison and regeneration: 1/20 of the maximum HP per round.
- 15 monsters have the GBA's numbers (Chaos: 20,000 HP); the other 113 are the same in
  both games. Their spells and turns are the NES's.
- Enemies flee by the leader's level once, not twice (levels go up to 99).

## Bag and equipment
- Weapons and armor are in one bag for everybody, up to 99 of each: chests, shops and the
  smith put them there, shops buy from it. A chest with a 100th piece stays closed.
- EQUIP in the main menu: five slots; damage, hit, defense and evade are shown before
  confirming. Left and right change the character. SELECT puts on the best gear of the bag:
  the weapon by attack, then accuracy; the rest by defense, then evasion.
- Items in battle: potions, and the gear that casts a spell (the character's own and the
  bag's).

## Shops and gil
- The amount is chosen before buying and selling (up and down 1, left and right 10), with
  how many are in the bag and worn. For gear, what every character has now and would have.
- Item shops buy too. Prices of Dawn of Souls, selling for half; 500 gil at the start.

## Main menu
- Order (it was only on SELECT), Config and Save are new.
- Config: dash with B held or always (B then walks); the battle cursor starts on Attack or
  where each character left it (command, spell, item); battle speed. Kept in the save.
- Save works anywhere, inside of towns and dungeons too, and shows the place and the time
  played. The maps on the way back are saved with it, so stairs, Teleport and Exit work as
  before. More than 10 maps deep (only in the pillars of the Citadel of Trials) the nearest
  ones are left out: Teleport then goes further back.

## Moving
- B held: twice the speed on foot, in the canoe and the ship.

## Bugs of the original that are fixed
TMPR and SABR raise the attack; LOCK and LOK2 lower the evade; XFER takes resistances
away; HEL2 has its strength; whole-party spells of enemies include their caster; weapons
use their element and kind; enemies attack with their own element, not their weakness;
HARM does nothing to the party; attacks and spells at a defeated enemy go to a random
living one, as on the GBA; enemies stay asleep; a confused enemy ends its turn properly (the battle could
hang); running uses the level; Black Belt defense; party order after battles; CUR4 for
the dead and stoned; the House restores MP before saving; the colours of the third group
in mixed formations; the FOG of an enemy adds up.

## Saves
A save of the original game is converted when it is continued: level, stats, spells and
the gear in use stay, the other gear goes to the bag, the MP are estimated from the
level, and the EXP are moved inside the level's range of the new table. Ultimate marks
its saves with "FF1" and a format number at $60F0. $60F4-$60FA: Config, battle speed and the
time played; $6324 and on ($A5 = inside of a map): the place and the maps on the way back.
