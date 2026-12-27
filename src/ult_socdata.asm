;;  FF1 Ultimate: the floors of the extra dungeons and their sets, wherever there is room (tools/soc.py: Chunks), and the pictures of
;;  the people who are not in the original
.include "gba/soc_chunks.inc"

.segment "BANK_14"
  .align 256
.export soc_people_chr
soc_people_chr: .incbin "gba/soc_people.bin"        ; 256 bytes each
