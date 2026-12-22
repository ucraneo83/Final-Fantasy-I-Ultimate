# FF1 Ultimate: what to test

Build 1 (2026-12-21), `ff1-ult.nes` CRC32 `9DA12F58`. When something looks wrong, a
screenshot and the save file (`.sav`) are enough.

## Checked by the test programs
| What | How much |
|---|---|
| Formulas (attack, accuracy, defense, evade, level-ups, hits, spells, cures, ailments, buffs) | 24,000 random cases, NES code against the real GBA code: 0 different |
| Every enemy formation fought to the end | 245 of 245: right EXP and gold |
| Random buttons in battles and menus | 24 parties: no crash, no lost gear |
| Dash | 61 maps and the overworld draw the same as when walking |
| Levels 1 to 99, 12 classes | done |
| All 256 chests, smith, buying, selling, magic shop | done |
| Saves of the original (4 parties), saving at the inn, House | done |
| Menus, a shop and a battle in Mesen | looked at |

## Please try
1. **New game**: walk with B held, first fights, inn, buy and equip a weapon.
2. **Your own save** of the original game: level, spells, worn gear, bag. Are the MP fair?
3. **EQUIP**: do the numbers and the list feel right? Is anything missing on the screen?
4. **Magic**: the MP under the names, `--` for spells above the level, LIFE in battle.
5. **Shops**: the list to sell goes on when the cursor leaves the bottom.
6. **Difficulty**: the bosses have the GBA's HP (Garland 212, Lich 1,200, Chaos 20,000).
   Shop prices, gold and EXP per monster are the NES's.
7. **Class change**, then a Knight or Ninja: 0 MP at first, MP with each level.

## Not tested
- A complete playthrough, the ending, and a real console.

## Bugs of the original that are fixed
TMPR and SABR; LOCK and LOK2; XFER; HEL2; enemy whole-party spells skipping their
caster; weapon elements and kinds; enemy attack elements; HARM against the party;
attacks at a defeated enemy; sleeping enemies that woke at once; the confused last
enemy (the battle could hang); running; several levels in one battle; Black Belt
defense; party order after a battle; CUR4 for the dead; MP missing in a save made with
a House; colours of some mixed groups.
