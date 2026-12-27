# Title and opening film (since build 19)

After power-on Dawn of Souls shows a title with a crystal, and when nobody presses a button a film that tells the
story of the game. Both are here, drawn again for the NES. They take the place of the original's page of text, which had the
same words. Start or A goes to the menu at any time; a reset goes to the menu directly, as before.

## Where things come from
`tools/dos_film.py` runs at build time and reads the user's own ROMs; nothing of its output is in the repository.

| What | From |
|---|---|
| Crystal, logo, knight; storm, lightning, the four crystals, the light, the logo at the end | pictures of the GBA ROM, reduced to the colours and tiles of the NES |
| Mirage Tower, Onrac, Cave of Earth | the NES's own world map, at the places the GBA shows |
| The eight texts | the GBA ROM, in the NES's letters |
| Music of the film | the GBA's song, its 12 instruments reduced to melody, harp or beat, bass and drum. In the solo the GBA has only echoes below the melody: here the bass holds the harp's first note of each bar |
| The ribbon with ULTIMATE | our own |

Not taken over: the Square Enix logo, "I & II", "Dawn of Souls" and the Emperor of Final Fantasy II.

## How it works (`src/ult_film.asm`)
- The pictures are packed (`tools/pack.py`, 42 KB become 15) and are unpacked while the screen is dark, two or three pages in a frame.
- `Script` is a list of commands with waits. The times are the GBA's, measured frame by frame.
- Colours fade in four groups (picture, text, sprites, background) through tables with four steps to black or to white.
- The logo ripples in line by line, the ribbon slides in from both sides, and the clouds move in three bands (1 1/2,
  3/4 and 3/8 dots in a frame, as on the GBA): writes to the scroll register at the end of the right lines.
  Everything before them takes the same time in every frame (`T_RIPPLE`, `T_CLOUD1`; `test/t_film.py timing`).
- The upper clouds use the tiles of the sprite table, so that a picture can have more than 256 tiles.
- The four crystals: 7 sprites each. The NES shows eight on a line, so the upper and the lower one part first, the others follow,
  and they meet faster than on the GBA; the order in front of each other is fixed, so nothing flickers (`test/t_film.py crystals`).
- The film's music has its own small player (`Tune`): two bytes for a note, seven sounds. The game's player is not touched.
