# FF1 Ultimate: what to test

Build 2 (2026-12-21), `ff1-ult.nes` CRC32 `1DEC0D54`. When something looks wrong, a
screenshot and the save file (`.sav`) are enough.

## Checked by the test programs
| What | How much |
|---|---|
| Every dialogue, page by page, on the screen | 281 texts, 393 pages |
| Who says what at each step of the story (people with several texts) | 42 cases |
| Every name in full on every screen (battle, bag, equip, magic, shops) | 835 checks |
| Formulas against the real GBA code | 0 different |
| Every enemy formation fought to the end | 245 of 245 |
| Rules, chests, shops, saves, bug fixes | done |
| Random buttons in battles and menus | 16 parties: no crash, no lost gear |
| Menus, shops, talk, battle, bridge scene and the whole ending in Mesen | looked at |

## Please try (new in build 2)
1. **The King** on the first visit (long talk), then the dancer in Cornelia as the story goes on.
2. **Reading**: is the text easy to read, do the pages end in good places?
3. **Battle**: Items with potions, Magic in two columns, monsters with long names.
4. **Shops and the bag**: the new lists, the pages of the item menu.
5. **A save of build 1**: does it go on as before?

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
