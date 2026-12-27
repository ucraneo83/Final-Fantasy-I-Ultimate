# Names and script of Dawn of Souls

`tools/dos_text.py` reads every name and text from the user's GBA ROM at build time and
writes them in the form the NES uses (`src/gba/`, ignored). The repository holds message
numbers and the short words of the interface only.

## Dialogue
- The GBA kept the numbers of the NES dialogue ($01-$FF). Event scenes have their own
  numbers; `DIALOGUE` in the tool says which ones make up an NES dialogue, `EXTRA` adds
  texts the NES did not have.
- More than 800 texts of up to 8 x 24 letters a page, in two pairs of banks: numbers up to $1FF in 11 and 12, the others (of the extra
  dungeons) in $1D and $1E; pair codes that can hold pairs again. The code is in `src/ult_dialogue.asm`.
- An arrow at the lower right means there is another page: A turns it. Walking closes the
  box only on the last page. While a page turns, each frame draws one line and splits the
  screen on the same scanline as the others (`DLG_BURN`; checked by `test/t_dialogue.py`).
- New, with the conditions of the GBA scripts: the King's long talk on the first visit
  (event flag of object 1), the hints of the dancer and of the sage in Cornelia, Marilith
  and Tiamat naming the Fiends already beaten, Watts and Smyth.
- A question ends with "A: Yes  B: No": only those two count then. After a no what would follow is left out (`U_DlgAsk`).
- The four teachers of Cornelia's inn stand in front of it (the NES has no inside); where they speak of the commands "Optimal" and "Discard"
  they name SELECT, which does that here. The Chancellor is in the throne room.
- Pressing A in front of nothing opens no box ("Nothing here." is not in the GBA).
- One text has no GBA message (the spring in Gaia, $F7): the NES text stays.

## Names (bank 0A)
- Up to 15 letters, no icons. "Full-Life" is "FullLife": the magic menus have 8 letters.
- Item numbers: 1-$11 key items, $16 items, $41 weapons, $81 armor, all in the GBA's order;
  spells have numbers of their own (`SpellName`). Descriptions: bank 13.

## Screens
- Battle: boxes as wide as their text and three lines high, none over another, and nothing in
  the last line of the screen (29: many emulators and TVs do not show it); the monsters and
  Attack / Magic / Items / Equip / Flee. Items has the items that work in battle and the gear
  that casts a spell, with the spell below. Magic lists only known spells, in two columns.
- Shops: name, level of a spell and price on one line, below the shopkeeper.
- Items: 16 lines and pages, with the description of the item or key item at the cursor. Equip: one column, left and right turn pages.
- Status: HP and MP too. Party creation, title, film (`docs/FILM.md`), bridge scene (6 pages) and ending
  (20 pages) have the texts of the GBA; the credits are the NES's.
- The letters are the NES's plus : " * ( ) & + ; and a dash; the "g" is redrawn.
