;;  FF1 Ultimate: three save files.  Called with FARJSR.
;;
;;    The 2 KB from $6400 on hold three files of FILE_SIZE bytes: "U4", a sum, and what
;;  has to be kept of the 1 KB the game works with (lut_Kept).  Battles have their data in
;;  the internal memory for this (see EnterBattle).

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "text.inc"
.include "gba/soc_dun.inc"

.import GameStart_L, CyclePalettes, LoadMenuCHRPal
.export U_PlaceName, U_NewRecords, U_NewFile, U_GameClear, U_Migrate, U_AnyFile, U_FileScreen, U_FileSaved, U_SaveCurrent

.import FarJsr, DrawComplexString, DrawBox, DrawCursor, ClearOAM, PlaySFX_Error
.import ClearNT, TurnMenuScreenOn_ClearOAM, MenuFrame, PlaySFX_MenuSel, PlaySFX_MenuMove, PrintNumber_6Digit
.import U_Recalc, U_NextExp, U_Convert, U_Dec3

BANK_THIS = $14

FILE_AREA   = $6400
FILE_SIZE   = 667
FILE_DATA   = 4                 ; after "U4" and the sum
KEPT        = 639               ; bytes of lut_Kept, packed
KEPT_CHARS  = 251               ; where the characters are in them (27 bytes each)
KEPT_PLACE  = 567               ; sm_mark, sm_map
MORE        = 1 + SOC_KEPT + SOC_KEPT2      ; a sum of their own, and soc_seed...
.assert FILE_DATA + KEPT + MORE <= FILE_SIZE, error, "the files are too small"
.assert FILE_AREA + 3 * FILE_SIZE <= btl_enemystats, error, "the files run into the battles"

work        = tmp               ; pointers
file        = tmp+2
len         = tmp+4
dir         = tmp+6             ; 0 = to the file, 1 = from it
fx          = tmp+7

fs_mode     = $0344             ; 0 = load, 1 = save
fs_file     = $0345             ; 0-2
fs_x        = $0346
fs_y        = $0347
fs_ok       = $0348             ; 3: the file can be read
fs_info     = u_list            ; what the screen shows of a file: 4 * (name, level), gil, minutes, hours, map

.segment "BANK_14"

;;  what is kept: address, length (0 = 256), 0 = as it is, 1 = two bytes in one (they are < 16)
lut_Kept:
    .word unsram
    .byte 251, 0
.repeat 4, c
    .word ch_stats + $40*c + $00
    .byte 6, 0                  ; class, ailment, name
    .word ch_stats + $40*c + $07
    .byte 7, 0                  ; EXP, HP
    .word ch_stats + $40*c + $10
    .byte 5, 0                  ; stats
    .word ch_stats + $40*c + $18
    .byte 1, 0                  ; weapon
    .word ch_stats + $40*c + $1C
    .byte 4, 0                  ; armor
    .word ch_stats + $40*c + $25
    .byte 4, 0                  ; magic defense, level, base accuracy and evade
.endrepeat
.repeat 4, c
    .word ch_magicdata + $40*c
    .byte 32, 1                 ; spells
    .word ch_magicdata + $40*c + $20
    .byte 4, 0                  ; MP
.endrepeat
    .word game_flags
    .byte 0, 1
    .word sm_mark               ; the place in a map, and the way back
    .byte 27, 0
    .word sm_lroom
    .byte 20, 0
    .word bestiary
    .byte 25, 0
    .word 0

lut_SocNext: SOC_NEXT               ; the first map of the second dungeon, ...

lut_File:
    .word FILE_AREA, FILE_AREA + FILE_SIZE, FILE_AREA + 2 * FILE_SIZE

FilePtr:                        ; file = file X (0-2), + FILE_DATA.  X kept
    TXA
    ASL A
    TAY
    LDA lut_File, Y
    CLC
    ADC #FILE_DATA
    STA file
    LDA lut_File+1, Y
    ADC #0
    STA file+1
    RTS

;;  copy everything between the working memory and file X (dir)
Transfer:
    JSR FilePtr
    LDX #0
  @Entry:
    LDA lut_Kept+1, X
    BNE :+
      JMP Soul
  : STA work+1
    LDA lut_Kept, X
    STA work
    LDA lut_Kept+2, X
    STA len
    LDA lut_Kept+3, X
    STX fx
    BNE @Packed
      LDY #0
      LDA dir
      BNE @RawIn
    : LDA (work), Y
      STA (file), Y
      INY
      CPY len
      BNE :-
      BEQ @RawDone
    @RawIn:
      LDA (file), Y
      STA (work), Y
      INY
      CPY len
      BNE @RawIn
    @RawDone:
      LDA len
      BNE :+
        INC file+1
    : CLC
      ADC file
      STA file
      BCC @Next
      INC file+1
      BNE @Next
  @Packed:
    LDY #0
    LDX #0
  @Pair:
    LDA dir
    BNE @PairIn
      LDA (work), Y
      STA len+1
      INY
      LDA (work), Y
      ASL A
      ASL A
      ASL A
      ASL A
      ORA len+1
      STA (file, X)
      JMP :+
  @PairIn:
      LDA (file, X)
      PHA
      AND #$0F
      STA (work), Y
      INY
      PLA
      LSR A
      LSR A
      LSR A
      LSR A
      STA (work), Y
  : INC file
    BNE :+
      INC file+1
  : INY
    CPY len
    BNE @Pair
  @Next:
    LDA fx
    CLC
    ADC #4
    TAX
    JMP @Entry

;;  the visit to Soul of Chaos, behind all the rest (file is there).  In files of before there
;;  is something else: then none
Soul:
    LDA dir
    BNE @In
    LDY #SOC_KEPT
  : LDA soc_seed-1, Y
    STA (file), Y
    DEY
    BNE :-
    LDY #SOC_KEPT+SOC_KEPT2
  : LDA soc_gone-1-SOC_KEPT, Y
    STA (file), Y
    DEY
    CPY #SOC_KEPT
    BNE :-
    JSR @Sum
    STA (file), Y
    RTS
  @In:
    LDY #soc_wait-soc_airy      ; soc_airy+1... to soc_wait: what is only there to work with.  A reset may have come in the middle of a
    LDA #0                      ;  scene: it must not go on, and in a new battery memory there may be anything
  : STA soc_airy, Y
    DEY
    BNE :-
    JSR @Sum
    CMP (file), Y
    BNE @None
    LDY #SOC_KEPT
  : LDA (file), Y
    STA soc_seed-1, Y
    DEY
    BNE :-
    LDY #SOC_KEPT+SOC_KEPT2
  : LDA (file), Y
    STA soc_gone-1-SOC_KEPT, Y
    DEY
    CPY #SOC_KEPT
    BNE :-
    RTS
  @None:                        ; none, or one of builds 7 and 8: then the party stands in front of the cave
    LDY #SOC_KEPT
    LDA #0
  : STA soc_seed-1, Y
    DEY
    BNE :-
    LDA sm_map
    BPL :+
      STY sm_mark
  : RTS
  @Sum:                         ; (Y = 0 afterwards)
    LDY #SOC_KEPT+SOC_KEPT2
    LDA #$96
  : CLC
    ADC (file), Y
    EOR #$3C
    DEY
    BNE :-
    RTS

;;  the sum of file X, in len
Sum:
    JSR FilePtr
    LDA #0
    STA len
    STA len+1
    LDY #0
    TXA
    PHA
    LDX #>KEPT                  ; whole pages first
  @Page:
    CPX #0
    BEQ @Rest
  : JSR @Add
    INY
    BNE :-
    INC file+1
    DEX
    JMP @Page
  @Rest:
    CPY #<KEPT
    BEQ :+
    JSR @Add
    INY
    BNE @Rest
  : PLA
    TAX
    RTS
  @Add:
    LDA (file), Y
    CLC
    ADC len
    STA len
    BCC :+
      INC len+1
  : INC len                     ; (so that an area of zeros has a sum too)
    BNE :+
      INC len+1
  : RTS

;;  C set if file X can be read.  X kept
Valid:
    JSR Sum
    TXA
    ASL A
    TAY
    LDA lut_File, Y
    STA file
    LDA lut_File+1, Y
    STA file+1
    LDY #0
    LDA (file), Y
    CMP #'U'
    BNE @No
    INY
    LDA (file), Y
    CMP #'4'
    BNE @No
    INY
    LDA (file), Y
    CMP len
    BNE @No
    INY
    LDA (file), Y
    CMP len+1
    BNE @No
    SEC
    RTS
  @No:
    CLC
    RTS

;;  write the working memory to file X
Write:
    TXA
    ASL A
    TAY
    LDA lut_File, Y
    STA file
    LDA lut_File+1, Y
    STA file+1
    LDA #0                      ; (it does not count until it is complete)
    TAY
    STA (file), Y
    STA dir
    JSR Transfer4
    JSR Sum
    TXA
    ASL A
    TAY
    LDA lut_File, Y
    STA file
    LDA lut_File+1, Y
    STA file+1
    LDY #3
    LDA len+1
    STA (file), Y
    DEY
    LDA len
    STA (file), Y
    DEY
    LDA #'4'
    STA (file), Y
    DEY
    LDA #'U'
    STA (file), Y
    RTS
Transfer4:                      ; (X kept)
    TXA
    PHA
    JSR Transfer
    PLA
    TAX
    RTS

;;  read file X: the working memory was just set up as for a new game
Read:
    LDA #1
    STA dir
    INX
    STX cur_file
    DEX
    JSR Transfer
    LDX #0                      ; the numbers that follow from the others
  : FARJSR U_Recalc
    FARJSR U_NextExp
    TXA
    CLC
    ADC #$40
    TAX
    BNE :-
    FARJSR U_Convert
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_Migrate: at power on.  A save of the original game or of builds 1-4 (1 KB at $6400)
;;  becomes file 1

U_Migrate:
    LDX #0
    STX u_clear
    JSR Valid
    BCS @Exit
    LDA $67FE-$300              ; (sram_assert_55, sram_assert_AA)
    CMP #$55
    BNE @Exit
    LDA $67FF-$300
    CMP #$AA
    BNE @Exit
    LDA #0
    TAX
    CLC
  : ADC $6400, X
    ADC $6500, X
    ADC $6600, X
    ADC $6700, X
    INX
    BNE :-
    CMP #$FF
    BNE @Exit
  : LDA $6400, X
    STA unsram, X
    LDA $6500, X
    STA unsram+$100, X
    LDA $6600, X
    STA unsram+$200, X
    LDA $6700, X
    STA unsram+$300, X
    INX
    BNE :-
    LDX #soc_wait-bestiary      ; (and soc_seed..., and what is left of a scene: a reset may have come in the middle of one)
    LDA #0
  : STA bestiary, X
    DEX
    BPL :-
    FARJSR U_Convert
    LDX #0
    JSR Write
    LDA #0                      ; the other two are empty
    STA FILE_AREA + FILE_SIZE
    STA FILE_AREA + 2 * FILE_SIZE
  @Exit:
    RTS

;;  U_NewRecords: what a new game has besides (and a file of the builds before 29): the records of the 15 Puzzle as in a
;;  new game of Dawn of Souls (0x4E74E), never won or played, the windows as ever
U_NewRecords:
    LDX #8
  : LDA @Records, X
    STA pz_best, X
    DEX
    BPL :-
    LDA #0
    LDX #cfg_color-pz_won
  : STA pz_won, X
    DEX
    BPL :-
    RTS
  @Records:
    .faraddr 1800, 3600, 7200   ; frames: 0:30, 1:00, 2:00

;;  U_NewFile: a new game has no file yet.  With Game Clear data it keeps the bestiary (0x4E794), else that is empty
U_NewFile:
    LDY #0
    STY cur_file
    LDX #soc_wait-bestiary      ; (soc_seed..., soc_ev... are behind it)
  : TYA
    STA bestiary, X
    DEX
    BMI @Done
    CPX #24
    BNE :-
    LDA u_clear
    CMP #CLEAR_MARK
    BNE :-
  @Done:
    STY u_clear
    RTS

;;  U_GameClear: after THE END, as in Dawn of Souls: the game is saved as "Game Clear" data, if one wants
U_GameClear:
    LDA #$04
    FARJSR CyclePalettes        ; the picture goes
    LDA #$08
    STA soft2000
    STA NTsoft2000
    FARJSR LoadMenuCHRPal
    LDA cfg_flags
    ORA #$80
    STA cfg_flags
    LDA #0
    STA sm_mark
  @Ask:
    LDA #2
    JSR U_FileScreen
    BCS @No
    LDX cur_file
    DEX
    JSR Write
    LDA #$56                    ; (the jingle of a save)
    STA music_track
    JSR U_FileSaved
  : JSR Frame
    LDA joy_a
    ORA joy_b
    ORA joy_start
    BEQ :-
  @Title:
    JMP GameStart_L
  @No:
    LDX #<TxNoClear
    LDY #>TxNoClear
    JSR Head
  : JSR Frame
    LDA joy_a
    BNE @Title
    LDA joy_b
    BEQ :-
    JSR NoButtons
    JMP @Ask

;;  U_AnyFile: C set if there is a file to load
U_AnyFile:
    LDX #2
  : JSR Valid
    BCS :+
    DEX
    BPL :-
    CLC
  : RTS

;;  U_SaveCurrent: save to the file in use, or to the first empty one.  C set = there is none
U_SaveCurrent:
    LDX cur_file
    BEQ @Find
      DEX
      JMP @Save
  @Find:
    LDX #0
  : JSR Valid
    BCC @New
    INX
    CPX #3
    BNE :-
    RTS                         ; (C is set)
  @New:
    INX
    STX cur_file
    DEX
  @Save:
    JSR Write
    CLC
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_FileScreen: choose a file, to load it (A = 0) or to save (A = 1, or 2 for Game Clear data: cur_file
;;  is set, the caller saves).  C set = B was pressed, or Game Clear data was loaded (u_clear)

U_FileScreen:
    STA fs_mode
    LDA #0
    STA $2001
    STA menustall
    STA fs_file
    LDX cur_file                ; the cursor at the file in use
    BEQ :+
    CPX #4                      ; (battery memory that was never written can hold anything)
    BCS :+
      DEX
      STX fs_file
  : FARJSR ClearNT
    LDX #0
  : STX fx
    JSR DrawFile
    LDX fs_x
    INX
    CPX #3
    BNE :-
    JSR ModeHead
    LDA fs_mode
    CMP #2
    BNE :+
      LDX #<TxInfo              ; what it is good for
      LDY #>TxInfo
      JSR Head
  : FARJSR TurnMenuScreenOn_ClearOAM
    LDA #1
    STA menustall
    LDA #$0F
    STA joy_prevdir
    JSR NoButtons
    LDA fs_mode
    CMP #2
    BNE @Loop
    : JSR Frame
      LDA joy_a
      ORA joy_start
      BEQ :-
      JSR NoButtons
      JSR ModeHead
  @Loop:
    JSR Frame
    LDA joy_b
    BNE @Back
    LDA joy_a
    ORA joy_start
    BNE @Chosen
    LDA joy
    AND #$0C
    CMP joy_prevdir
    BEQ @Loop
    STA joy_prevdir
    LDX fs_file
    CMP #$08
    BEQ @Up
    CMP #$04
    BNE @Loop
      INX
      CPX #3
      BNE @Set
      LDX #0
      BEQ @Set
  @Up:
      DEX
      BPL @Set
      LDX #2
  @Set:
    STX fs_file
    FARJSR PlaySFX_MenuMove
    JMP @Loop

  @Back:
    JSR NoButtons
    FARJSR PlaySFX_MenuSel
    SEC
    RTS

  @Chosen:
    JSR NoButtons
    LDX fs_file
    LDA fs_mode
    BNE @Save
      LDA fs_ok, X
      BNE :+
        JSR PlaySFX_Error       ; an empty file
        JMP @Loop
    : FARJSR PlaySFX_MenuSel
      LDX fs_file
      JSR Read
      CLC
      BIT cfg_flags
      BPL :+
        LDA #CLEAR_MARK
        STA u_clear
        SEC
    : RTS

  @Save:
    FARJSR PlaySFX_MenuSel
    LDX fs_file
    LDA fs_ok, X
    BEQ @Go                     ; empty
    TAY
    LDA fs_mode                 ; (Game Clear data takes the place of a game: that is asked for each file)
    CMP #2
    BEQ @Sure
    INX
    CPX cur_file
    BEQ @Go                     ; the file in use
  @Sure:
      LDX #<TxOver
      LDA #>TxOver
      CPY #2
      BNE :+
        LDX #<TxOverClear
        LDA #>TxOverClear
    : TAY
      JSR Head
    : JSR Frame
      LDA joy_a
      BNE @Yes
      LDA joy_b
      BEQ :-
        JSR NoButtons
        JSR ModeHead
        JMP @Loop
    @Yes:
      JSR NoButtons
      FARJSR PlaySFX_MenuSel
  @Go:
    LDX fs_file
    INX
    STX cur_file
    CLC
    RTS

;;  after the file was written: its new contents, "Game saved."
U_FileSaved:
    LDX fs_file
    STX fx
    JSR DrawFile
    LDX #<TxDone
    LDY #>TxDone
    JMP Head

NoButtons:
    LDA #0
    STA joy_a
    STA joy_b
    STA joy_start
    RTS

Frame:                          ; a frame with the cursor at file fs_file
    JSR ClearOAM
    LDA fs_file
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A                       ; 64 lines each
    ADC #6*8-4
    STA spr_y
    LDA #0
    STA spr_x
    JSR DrawCursor
    FARJSR MenuFrame
    RTS

ModeHead:                       ; the question that belongs to fs_mode
    LDX fs_mode
    LDY @Hi, X
    LDA @Lo, X
    TAX
    BNE Head                    ; (always: no text is at xx00)
  @Lo: .byte <TxLoad, <TxSave, <TxClear
  @Hi: .byte >TxLoad, >TxSave, >TxClear
.assert <TxLoad <> 0 && <TxSave <> 0 && <TxClear <> 0, error, "ModeHead"

Head:                           ; the text XY in the upper box
    STX fs_x
    STY fs_y
    LDA #1
    STA box_x
    STA box_y
    LDA #30
    STA box_wd
    LDA #4
    STA box_ht
    LDA #BANK_THIS
    STA cur_bank
    JSR DrawBox
    LDA fs_x
    STA text_ptr
    LDA fs_y
    STA text_ptr+1
    LDX #3
    LDY #2
DrawAt:                         ; the complex string at text_ptr, at column X, row Y
    STX dest_x
    STY dest_y
    LDA #BANK_THIS
    STA cur_bank
    STA ret_bank
    JMP DrawComplexString

DrawStr:                        ; the string at str_buf
    LDA #<str_buf
    STA text_ptr
    LDA #>str_buf
    STA text_ptr+1
    JMP DrawAt

;;  the box of file fx: number, gil, time, place, names, levels
DrawFile:
    LDX fx
    STX fs_x
    JSR Valid
    LDA #0
    ROL A
    LDX fs_x
    STA fs_ok, X
    TXA
    ASL A
    ASL A
    ASL A
    ADC #5
    STA fs_y                    ; its first line
    STA box_y
    LDA #1
    STA box_x
    LDA #30
    STA box_wd
    LDA #8
    STA box_ht
    LDA #BANK_THIS
    STA cur_bank
    JSR DrawBox

    LDX #5                      ; "File 1"
  : LDA TxFile, X
    STA str_buf, X
    DEX
    BPL :-
    LDA fs_x
    CLC
    ADC #$81
    STA str_buf+5
    LDA #0
    STA str_buf+6
    LDX #3
    LDY fs_y
    INY
    JSR DrawStr
    LDX fs_x
    LDA fs_ok, X
    BNE :+
      LDA #<TxEmpty
      STA text_ptr
      LDA #>TxEmpty
      STA text_ptr+1
      LDX #3
      LDY fs_y
      INY
      INY
      INY
      JMP DrawAt
  :
    ; everything the screen needs, before other routines use the pointers
    JSR FilePtr
    LDY #$1E                    ; gil
    LDX #2
  : LDA (file), Y
    STA fs_info+20, X
    DEY
    DEX
    BPL :-
    LDY #cfg_flags-unsram       ; Game Clear data?
    LDA (file), Y
    AND #$80
    STA fs_info+26
    BEQ :+
      LDX fs_x
      LDA #2
      STA fs_ok, X
  : LDY #$F9                    ; minutes, hours
    LDA (file), Y
    STA fs_info+23
    INY
    LDA (file), Y
    STA fs_info+24
    LDA file                    ; the characters
    CLC
    ADC #KEPT_CHARS
    STA file
    BCC :+
      INC file+1
  : LDX #0
    LDY #2
  @Char:
    LDA (file), Y
    STA fs_info, X
    INY
    INX
    TXA
    AND #3
    BNE @Char
    TYA                         ; from the end of the name to the level
    CLC
    ADC #24-6
    TAY
    TXA
    LSR A
    LSR A
    STA fx
    LDA (file), Y
    STY len
    LDY fx
    STA fs_info+16-1, Y
    LDA len
    CLC
    ADC #27-24+2
    TAY
    CPX #16
    BNE @Char
    LDA file                    ; the place
    CLC
    ADC #<(KEPT_PLACE-KEPT_CHARS)
    STA file
    LDA file+1
    ADC #>(KEPT_PLACE-KEPT_CHARS)
    STA file+1
    LDY #0
    LDA (file), Y
    CMP #SM_MARK
    BNE :+
      INY
      LDA (file), Y
      BPL :++
      LDX #PLACE_WORLD+1        ; (Soul of Chaos: which dungeon)
    @Dungeon:
      CPX #PLACE_WORLD+SOC_DUNGEONS
      BEQ :+++
      CMP lut_SocNext-PLACE_WORLD-1, X
      BCC :+++
      INX
      BNE @Dungeon
  : LDA #PLACE_WORLD
  : STA fs_info+25
    JMP :++
  : STX fs_info+25
  :

    LDA fs_info+20              ; "  1234 G"
    STA tmp
    LDA fs_info+21
    STA tmp+1
    LDA fs_info+22
    STA tmp+2
    FARJSR PrintNumber_6Digit
    LDX #11
    LDY fs_y
    INY
    JSR DrawAt
    LDA #$FF
    STA str_buf
    LDA #$90                    ; "G"
    STA str_buf+1
    LDA #0
    STA str_buf+2
    LDX #17
    LDY fs_y
    INY
    JSR DrawStr
    LDA fs_info+24              ; "12:34"
    LDX #0
    FARJSR U_Dec3
    LDA u_dig+1
    STA str_buf
    LDA u_dig+2
    STA str_buf+1
    LDA #$C6
    STA str_buf+2
    LDA fs_info+23
    LDX #0
    FARJSR U_Dec3
    LDA u_dig+1
    ORA #$80
    CMP #$FF
    BNE :+
      LDA #$80
  : STA str_buf+3
    LDA u_dig+2
    STA str_buf+4
    LDA #0
    STA str_buf+5
    LDX #24
    LDY fs_y
    INY
    JSR DrawStr

    LDA fs_info+25              ; the place
    ASL A
    TAX
    LDA lut_Places, X
    STA text_ptr
    LDA lut_Places+1, X
    STA text_ptr+1
    LDA fs_info+26
    BEQ :+
      LDA #<TxIsClear
      STA text_ptr
      LDA #>TxIsClear
      STA text_ptr+1
  : LDX #3
    LDY fs_y
    INY
    INY
    JSR DrawAt

    LDY #0                      ; the names, 7 columns each
    LDX #0
  @Name:
    LDA fs_info, Y
    STA str_buf, X
    INX
    INY
    TYA
    AND #3
    BNE @Name
    LDA #$FF
    STA str_buf, X
    STA str_buf+1, X
    STA str_buf+2, X
    INX
    INX
    INX
    CPY #16
    BNE @Name
    LDA #0
    STA str_buf-3, X
    LDX #3
    LDA fs_y
    CLC
    ADC #4
    TAY
    JSR DrawStr
    LDA #0                      ; the levels
    STA len
    TAX
  @Level:
    LDA #$95                    ; "Lv"
    STA str_buf, X
    LDA #$B9
    STA str_buf+1, X
    TXA
    PHA
    LDY len
    LDX fs_info+16, Y
    INX
    TXA
    LDX #0
    FARJSR U_Dec3
    PLA
    TAX
    LDA u_dig+1
    STA str_buf+2, X
    LDA u_dig+2
    STA str_buf+3, X
    LDA #$FF
    STA str_buf+4, X
    STA str_buf+5, X
    STA str_buf+6, X
    TXA
    CLC
    ADC #7
    TAX
    INC len
    LDA len
    CMP #4
    BNE @Level
    LDA #0
    STA str_buf-3, X
    LDX #3
    LDA fs_y
    CLC
    ADC #5
    TAY
    JMP DrawStr

;;  U_PlaceName: name A of lut_Places to mn_raw (letters and pair codes, 0 at the end)
U_PlaceName:
    ASL A
    TAX
    LDA lut_Places, X
    STA tmp
    LDA lut_Places+1, X
    STA tmp+1
    LDY #<-1
  : INY
    LDA (tmp), Y
    STA mn_raw, Y
    BNE :-
    RTS

TxFile:  .byte "File 1"
TxEmpty: .byte "Empty", 0
TxLoad:  .byte "Load which file?", 5, "A: load   B: back", 0
TxSave:  .byte "Save to which file?", 5, "A: save   B: back", 0
TxOver:  .byte "Something is in this file.", 5, "A: replace it   B: no", 0
TxDone:  .byte "Game saved.", 0
TxInfo:  .byte "Game Clear data starts a", 5, "new game, bestiary intact.", 0
TxClear: .byte "Save Game Clear data?", 5, "A: save   B: no", 0
TxOverClear: .byte "This is Game Clear data.", 5, "A: replace it   B: no", 0
TxNoClear: .byte "Not saved. Return to title?", 5, "A: yes   B: no", 0
TxIsClear: .byte "Game Clear", 0

lut_Places:
  .include "gba/places.inc"             ; (tools/dos_text.py)
PLACE_WORLD = 61
