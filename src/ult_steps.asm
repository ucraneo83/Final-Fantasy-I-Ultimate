;;  FF1 Ultimate: when a battle starts, and against whom, as in Dawn of Souls (0x5B534, 0x6682C).
;;
;;    Every step on a tile with battles makes the next one more likely: rows of 16 chances out of
;;  1024, by the steps since the last battle or since the map was entered (battlecounter, 1-15). Which
;;  row: the terrain on the world map, the floor in a dungeon.  The tables come from the user's ROMs
;;  (tools/dos_data.py -> src/gba/).

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"

.export U_StepOW, U_StepSM, StepRoll, U_SocPick, StepRoll

.import WorldRow, FarJsr

.segment "BANK_15"

en_ptr  = $9E                   ; 2, given back

st_rates:   .incbin "gba/stepodds.bin"      ; 6 rows of 16 words
st_sets:    .incbin "gba/groups.bin"        ; 8 groups each: 64 areas, the rivers (2), the sea, 64 areas for deserts, 64 for the southern marshes
st_maps:    .incbin "gba/mapgroups.bin"     ; 8 groups for each of the 64 maps
st_weight:  .incbin "gba/groupodds.bin"     ; 64: which of the 8
st_tile:    .incbin "gba/terrain.bin"       ; 128: the terrain of each tile of the world map (0-5)
st_deep:    .incbin "gba/deepwood.bin"      ; the inside of the big forests: rows (y), first x, last x; NDEEP of each
NDEEP = (* - st_deep) / 3

;                 grass  forest desert marsh  river  sea
st_row:     .byte 2,     1,     4,     3,     4,     5
st_seta:    .word st_sets, st_sets, st_sets+$218, st_sets, st_sets+$200, st_sets+$210

DEEP_ROW    = 0                 ; (inside of a forest)
MARSH_ROW   = 4                 ; (the marshes of the south, from y = 192 on)

;;  StepRoll: a random number of 0 to XA-1 (XA: a power of 2), in XA.  Not the dice of the battles: those have
;;  only 256 states, and the player's timing is part of this one
StepRoll:
    SEC
    SBC #1
    STA u_t+6                   ; the mask
    TXA
    SBC #0
    STA u_t+7
    LDA u_rnd
    EOR framecounter
    STA u_rnd
    ORA u_rnd+1
    BNE :+
      INC u_rnd                 ; (0 would stay 0)
  : LDA u_rnd+1                 ; xorshift, 16 bits (George Marsaglia; shifts 7, 9, 8 as published by John Metcalf)
    LSR A
    LDA u_rnd
    ROR A
    EOR u_rnd+1
    STA u_rnd+1
    ROR A
    EOR u_rnd
    STA u_rnd
    EOR u_rnd+1
    STA u_rnd+1
    AND u_t+7
    TAX
    LDA u_rnd
    AND u_t+6
    RTS

;;  Step: one more step with row A.  C set: a battle
Step:
    ASL A                       ; 32 bytes a row
    ASL A
    ASL A
    ASL A
    ASL A
    STA u_t+5
    LDA battlecounter
    CMP #15
    BCS :+
      INC battlecounter
  : LDA battlecounter           ; (1-15)
    ASL A
    ADC u_t+5
    STA u_t+5
    LDA #<1024
    LDX #>1024
    JSR StepRoll
    LDY u_t+5
    CMP st_rates-2, Y
    TXA
    SBC st_rates-1, Y
    BCS @No
    LDA #0
    STA battlecounter
    SEC
    RTS
  @No:
    CLC
    RTS

;;  Pick: A = one of the 8 groups at en_ptr
Pick:
    LDA #64
    LDX #0
    JSR StepRoll
    TAX
    LDY st_weight, X
    LDA (en_ptr), Y
    RTS

;;  U_StepOW: a step onto tile A of the world map, at X, Y.  C set: a battle against group A
U_StepOW:
    STX u_t+1                   ; x, y
    STY u_t+2
    TAX
    LDY st_tile, X
    STY u_t+3                   ; the terrain
    LDA st_row, Y
    STA u_t
    TYA
    ASL A
    TAX
    LDA st_seta, X
    STA u_t+4
    LDA st_seta+1, X
    PHA                         ; (the set of groups: u_t+4 and the stack)
    CPY #3
    BNE @NoMarsh
      LDA u_t+2
      CMP #192
      BCC @Go
      LDA #MARSH_ROW
      STA u_t
      PLA
      LDA #<(st_sets+$418)
      STA u_t+4
      LDA #>(st_sets+$418)
      PHA
      BNE @Go                   ; (always)
  @NoMarsh:
    CPY #1
    BNE @Go
      LDX #0                    ; inside of a big forest?
    @Deep:
      LDA st_deep, X
      CMP u_t+2
      BNE :+
      LDA u_t+1
      CMP st_deep+NDEEP, X
      BCC :+
      CMP st_deep+2*NDEEP, X
      BEQ @Inside
      BCC @Inside
    : INX
      CPX #NDEEP
      BNE @Deep
      BEQ @Go
    @Inside:
      LDA #DEEP_ROW
      STA u_t
  @Go:
    LDA u_t
    JSR Step
    PLA                         ; (C stays)
    BCC @Done
    LDX en_ptr                  ; the area: 8 x 8 of 32 x 32 tiles; rivers and sea have one set
    STX u_t
    LDX en_ptr+1
    STX u_t+5
    STA en_ptr+1
    LDA u_t+4
    STA en_ptr
    LDA u_t+3
    CMP #4
    BCS @Pick
      LDA #0                    ; y / 32 * 64 + x / 32 * 8
      STA u_t+3
      LDA u_t+2
      AND #%11100000
      ASL A
      ROL u_t+3
      STA u_t+4
      LDA u_t+1
      LSR A
      LSR A
      AND #%00111000
      ORA u_t+4
      CLC
      ADC en_ptr
      STA en_ptr
      LDA u_t+3
      ADC en_ptr+1
      STA en_ptr+1
  @Pick:
    JSR Pick
    JMP Give
  @Done:
    RTS

;;  an extra dungeon: A = which of the 8 groups of the floor (U_SocBattle)
U_SocPick:
    LDA #64
    LDX #0
    JSR StepRoll
    TAX
    LDA st_weight, X
    RTS

;;  U_StepSM: a step in a dungeon. battlerate = 1-6 the row of this map + 1, 0 = no battles.  C set: a
;;  battle against group A
U_StepSM:
    LDA battlerate
    BEQ @None
    LDX cur_map                 ; (this floor of the ice cavern is two maps on the GBA)
    BPL @Ordinary
      FARJSR WorldRow
      CMP #0
      BNE :+
      LDA battlerate
      BNE :+                    ; (always)
  @Ordinary:
    CPX #34
    BNE :+
      LDA sm_scroll_y
      CLC
      ADC #7
      AND #$3F
      CMP #15
      LDA battlerate
      BCC :+
      LDA #3
  : SEC
    SBC #1
    JSR Step
    BCC @None
    BIT cur_map
    BPL :+
      JSR U_SocPick
      SEC
      RTS
  : LDX en_ptr
    STX u_t
    LDX en_ptr+1
    STX u_t+5
    LDA #0
    STA en_ptr+1
    LDA cur_map
    ASL A
    ASL A
    ROL en_ptr+1
    ASL A
    ROL en_ptr+1
    CLC
    ADC #<st_maps
    STA en_ptr
    LDA en_ptr+1
    ADC #>st_maps
    STA en_ptr+1
    JSR Pick
    JMP Give
  @None:
    CLC
    RTS

Give:                           ; en_ptr as it was; C set, A kept
    LDX u_t
    STX en_ptr
    LDX u_t+5
    STX en_ptr+1
    SEC
    RTS
