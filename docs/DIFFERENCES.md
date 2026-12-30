# What is different from Dawn of Souls

Everything that is known, in one place. The rules, numbers, names and texts of the game are the GBA's (`docs/RULES.md`, `docs/TEXT.md`,
`docs/SOUL_OF_CHAOS.md`); this is what is not.

## Kept from the NES on purpose
- Graphics, screens, sounds and songs, the walks of people in the scenes of the story, and the credits.
- Names of characters have four letters.
- White and Red Fang cast what their descriptions say. On the GBA the two are the wrong way round.

## Left out or smaller, because of the NES
- **Scenes of the extra dungeons**: the texts, questions, battles, gifts, doors, sounds, steps, turns, fades and the "!" are there. Only the party's own
  gestures are not: it does not lift its arms, nor look around when the Titan has gone (`LEFT_OUT` in `tools/soc.py`).
- **Railings** (Flying Fortress, Chaos Shrine and others): on the GBA one can step on them from above and from the sides, not from below. Here they are
  walls: some paths are one square narrower, and nine squares of a dead end on map 154 cannot be entered. Nothing is lost.
- A floor has 8 places for chests at most; two of the GBA's (169 and 174) have 10. As many chests as there come, with the same things.
- 15 people at a time on a floor, the nearest ones; the GBA has up to 32. The others wait where they are until the party comes near.
- The five gardens have fewer dancers side by side: the NES shows eight sprites in a line.
- Shinryu and Atomos are 113 and 115 points high on the GBA and 96 here (the picture is made smaller); Echidna, Rubicante and the Phantom Train lose the
  highest 1 to 8 rows. All new monsters have the NES's few colours.
- The bestiary has no count of how many of a monster were defeated: the battery memory has no room for it. All other numbers of the page are there.
- 26 colours for the windows, the NES's.
- There is no Sort command: both lists of items are always in the GBA's order.

## Other
- Experience stops at 999,999 (GBA: 2,000,000). Level 99 needs 981,637.
- Where the ship of an outdoor floor is at first was not found in the GBA's data: here at the first place of the open sea that the party comes to.
- Two numbers of the GBA wrap around and do the opposite of what they are for; here they do not (`docs/RULES.md`).
- At the edge of a terrain of the world map the GBA counts a square as the neighbouring terrain when it looks for battles; here a square counts as what it shows.
  On the four outdoor floors of the extra dungeons, too: about 60 squares at the edges of marshes have battles a little more often or less often than there.
- On two cave floors (144 and 147) the GBA has no battles on some patches of bare ground, about 150 squares; the NES's cave has one floor for all, with
  battles. Inside closed rooms there are none here, as in the original.
