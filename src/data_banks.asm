; The original banks that hold only data (graphics, maps, text), cut from the ROM

.segment "BANK_00"
    .INCBIN "bin/bank_00.dat"
.segment "BANK_02"
    .INCBIN "bin/bank_02.dat"
.segment "BANK_03"
    .INCBIN "bin/bank_03.dat"           ; the map tiles, with an open chest (tools/rip.py)
.segment "BANK_04"
    .INCBIN "bin/bank_04.dat"
.segment "BANK_05"
    .INCBIN "bin/bank_05.dat"
.segment "BANK_06"
    .INCBIN "bin/bank_06.dat"
.segment "BANK_07"
    .INCBIN "bin/bank_07.dat"
.segment "BANK_08"
    .INCBIN "bin/bank_08.dat"
.segment "BANK_0A"
    .INCBIN "gba/names.bin"         ; names of Dawn of Souls (tools/dos_text.py)

    lut_IntroStoryText:                     ; a complex string
      .include "gba/intro.inc"
.export lut_IntroStoryText
