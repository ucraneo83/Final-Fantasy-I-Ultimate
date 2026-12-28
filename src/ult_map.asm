;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  FF1 Ultimate: the names of the places on the world map (B and SELECT), as in Dawn of Souls
;;
;;  There the map has a list: here, the ship, the airship, and each place where the party has been.  Here the pad goes
;;  through the same list (right and down: the next one, left and up: the one before); the title of the picture
;;  becomes the name (MapTitle in bank_09.asm), and a second mark blinks at the place.  The pad and the marks: ult_map.inc, in the
;;  bank of the picture; the names are made here.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "text.inc"

.import FarJsr, U_PlaceName, lut_DTE1, lut_DTE2
.export U_MapName, U_MapMark

.segment "BANK_15"
MN_CARAVAN  = 3 + 4
MN_DUNGEONS = 3 + 25                    ; the four of Soul of Chaos

;;  the second mark: tile $80 like the first one, at the place that was chosen
U_MapMark:
    LDA mn_cur
    BEQ @None
    LDA framecounter
    AND #$08
    BNE @None
    LDA mn_y                    ; (as Minimap_YouAreHere)
    LSR A
    CLC
    ADC #$34
    STA oam+$FC
    LDA #$80
    STA oam+$FD
    LDA #$01
    STA oam+$FE
    LDA mn_x
    LSR A
    CLC
    ADC #$3D
    STA oam+$FF
    RTS
  @None:
    LDA #$F8
    STA oam+$FC
    RTS

;;  the name of entry mn_cur to mn_text, in the middle; two lines if it has more than 12 letters
U_MapName:
    LDA mn_cur
    LDX #0
    CMP #MN_CARAVAN
    BNE :+
      LDX #Own3-Own
  : CMP #1
    BNE :+
      LDX #Own1-Own
  : CMP #2
    BNE :+
      LDX #Own2-Own
  : CPX #0
    BNE @Own
    CMP #0
    BEQ @Own
      CMP #MN_DUNGEONS
      BCC @Map
        ADC #62-MN_DUNGEONS-1   ; (C is set) the names behind those of the maps and "World Map"
        BNE @Far
    @Map:
      LDA mn_map
    @Far:
      FARJSR U_PlaceName
      JMP @Letters
  @Own:
    LDY #0
  : LDA Own, X
    STA mn_raw, Y
    INX
    INY
    CMP #0
    BNE :-

  @Letters:                     ; pair codes become two letters
    LDY #0
    LDX #0
  @Letter:
    LDA mn_raw, Y
    BEQ @End
    CMP #$7A
    BCS @One
      STY mn_t
      SBC #$1A-1                ; (C is clear)
      TAY
      LDA lut_DTE1, Y
      STA mn_name, X
      INX
      LDA lut_DTE2, Y
      LDY mn_t
  @One:
    STA mn_name, X
    INX
    INY
    BNE @Letter
  @End:                         ; X letters.  The last word goes if there is a number in it (the floor: "B1", "1F")
    STX mn_t
    TXA
    TAY
    LDX #0
  @Back:
    DEY
    BMI @Lines
    LDA mn_name, Y
    CMP #$FF
    BEQ @Blank
    CMP #$8A
    BCS @Back
    INX
    BNE @Back
  @Blank:
    CPX #0
    BEQ @Lines
      STY mn_t
  @Lines:
    LDA mn_t
    PHA
    LDX #39
    LDA #$FF
  : STA mn_text, X
    DEX
    BPL :-
    PLA
    CMP #13
    BCS @Two
      LDX #16                   ; one line
      LDY #0
      JMP Line
  @Two:
    PHA
    LDY #13                     ; the last blank among the first 13
  : DEY
    LDA mn_name, Y
    CMP #$FF
    BNE :-
    TYA
    PHA
    LDX #16
    LDY #0
    JSR Line
    PLA
    TAY
    INY                         ; what is behind it
    STY mn_t
    PLA
    SEC
    SBC mn_t
    LDX #28
    ; <- flow into

;;  A letters from mn_name+Y on to the 12 places from mn_text+X on, in the middle
Line:
    STA mn_dir                  ; (free until the next step)
    LDA #12
    SEC
    SBC mn_dir
    LSR A
    STA mn_t
    TXA
    CLC
    ADC mn_t
    TAX
  : LDA mn_name, Y
    STA mn_text, X
    INX
    INY
    DEC mn_dir
    BNE :-
    RTS

Own:    .byte "Current Position", 0
Own1:   .byte "Ship", 0
Own2:   .byte "Airship", 0
Own3:   .byte "Caravan", 0
