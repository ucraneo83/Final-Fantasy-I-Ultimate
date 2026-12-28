; The original banks that hold only data (graphics, maps, text), cut from the ROM

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"

.segment "BANK_00"
    .INCBIN "bin/bank_00.dat"
.segment "BANK_02"
    .INCBIN "bin/bank_02.dat"
.segment "BANK_03"
    .INCBIN "bin/bank_03.dat"           ; the map tiles, with an open chest (tools/rip.py)
; the maps, packed (tools/maps.py); bank 06, where the last of them were, is free
.segment "BANK_04"
.export maps_ptr
maps_ptr:
    .INCBIN "gba/maps_0.bin"
.segment "BANK_05"
    .INCBIN "gba/maps_1.bin"
.segment "BANK_07"
    .INCBIN "bin/bank_07.dat"
.segment "BANK_08"
    .INCBIN "bin/bank_08.dat"
.segment "BANK_0A"
    .include "gba/names_end.inc"
names_start:
    .INCBIN "gba/names.bin", 0, NAMES_END   ; names of Dawn of Souls (tools/dos_text.py)
    .include "ult_puzzle.inc"               ; (between them)
    .RES $1A00 - (* - names_start), $FF
    .include "gba/soc_names.inc"            ; (what fits between them and their pointers: tools/soc.py)
    .assert * = $B500, error, "the pointers of the names"
    .INCBIN "gba/names.bin", $3500

    lut_IntroStoryText:                     ; a complex string
      .include "gba/intro.inc"
.export lut_IntroStoryText
