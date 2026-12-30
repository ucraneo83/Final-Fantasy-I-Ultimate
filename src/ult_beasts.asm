;;  FF1 Ultimate: the bestiary (in Config).  Called with FARJSR.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "text.inc"

.export U_Config

.import FarJsr, DrawComplexString, DrawBox, DrawCursor, ClearOAM, PlaySFX_Error, MonsterName, ItemName, LoadMonsterCHR
.import ClearNT, TurnMenuScreenOn_ClearOAM, MenuFrame, PlaySFX_MenuSel, PlaySFX_MenuMove, PrintNumber_5Digit
.import U_SocBeast, U_SocBossCHR, U_SocBossShow
.import WindowColor, DrawPalette, WaitForVBlank_L, ChaosPicture, LoadMenuCHRPal, BeastInfo, U_Dec3, U_BeastDrop, U_BeastWits, FiendTiles

BANK_THIS = $14
BEASTS    = 195
CHAOS     = 127

bs_cur      = $0344             ; 0-194: the entry
bs_pic      = $034D             ; picture: page + $10 second + $20 large, or $40 a Fiend, or $80 a boss of Soul of Chaos
bs_x        = $0345
cf_cur      = $0350             ; the line of Config
CF_LINES    = 5
bs_y        = $0346
bs_n        = $0347
bs_v        = $0348             ; 2
bs_bits     = $034A
bs_col      = $034B
bs_i        = $034C
bs_info     = u_list            ; 20 bytes of the monster, then two palettes

.macro TEXTAT cx, cy, txt
    LDA #<(txt)
    STA text_ptr
    LDA #>(txt)
    STA text_ptr+1
    LDX #cx
    LDY #cy
    JSR DrawAt
.endmacro
.macro BOXAT cx, cy, cw, ch
    LDA #cx
    STA box_x
    LDA #cy
    STA box_y
    LDA #cw
    STA box_wd
    LDA #ch
    STA box_ht
    JSR DrawBoxHere
.endmacro
.macro NUMAT cx, cy, lo, hi     ; five digits
    LDA lo
    STA tmp
    LDA hi
    STA tmp+1
    LDX #cx
    LDY #cy
    JSR DrawNum
.endmacro

.segment "BANK_14"

DrawAt:
    STX dest_x
    STY dest_y
    LDA #BANK_THIS
    STA cur_bank
    STA ret_bank
    JMP DrawComplexString
DrawStr:                        ; str_buf
    LDA #<str_buf
    STA text_ptr
    LDA #>str_buf
    STA text_ptr+1
    JMP DrawAt
DrawBoxHere:
    LDA #BANK_THIS
    STA cur_bank
    JMP DrawBox
DrawNum:
    STX bs_x
    STY bs_y
    LDA #0
    STA tmp+2
    FARJSR PrintNumber_5Digit
    LDX bs_x
    LDY bs_y
    JMP DrawAt

;;  Z clear if monster X was defeated.  X kept
Known:
    TXA
    PHA
    JSR Id
    JSR @Bit
    PLA
    TAX
    LDA bs_v
    RTS
  @Bit:
    TXA
    LSR A
    LSR A
    LSR A
    TAY
    TXA
    AND #7
    STA tmp
    LDA bestiary, Y
    LDY tmp
    AND lut_Bit, Y
    STA bs_v
    RTS

;;  X = the monster of entry X
Id:
    RTS                         ; (all of them, in this order; builds before 29 left out Chaos)

lut_Bit: .byte 1, 2, 4, 8, 16, 32, 64, 128

U_Config:
    LDA #0
    STA cf_cur
  Config:
    LDA #0
    STA $2001
    STA menustall
    FARJSR ClearNT
    BOXAT 1, 2, 10, 3
    BOXAT 1, 5, 30, 13
    BOXAT 1, 18, 30, 9
    TEXTAT 2, 3, CfTitle
    TEXTAT 4, 7, CfNames
    TEXTAT 4, 20, CfHelp
    JSR DrawConfig
    FARJSR TurnMenuScreenOn_ClearOAM
    LDA #1
    STA menustall
    LDA #$0F
    STA joy_prevdir
  @Loop:
    LDA cf_cur
    ASL A
    ASL A
    ASL A
    ASL A
    ADC #7*8
    STA spr_y
    LDA #$10
    STA spr_x
    JSR ClearOAM
    JSR DrawCursor
    JSR Buttons
    LDX joy_b
    BEQ :+
      RTS
  : LDX joy_a                   ; (A is like right)
    BEQ :+
      LDX cf_cur                ; the last line: the bestiary
      CPX #CF_LINES-1
      BNE @AIsRight
        JSR U_Bestiary
        LDA #CF_LINES-1
        STA cf_cur
        JMP Config
  @AIsRight:
      LDX #0
      STX joy_a
      LDA #$01
  : LSR A
    BCS @Right
    LSR A
    BCS @Left
    LSR A
    BCS @Down
    LSR A
    BCC @Loop
      DEC cf_cur
      BPL @Loop
      LDA #CF_LINES-1
      STA cf_cur
  @Again:
      JMP @Loop
  @Down:
      INC cf_cur
      LDA cf_cur
      CMP #CF_LINES
      BNE @Again
      LDA #0
      STA cf_cur
      BEQ @Again
  @Left:
      LDY #<-1
      BNE @Change
  @Right:
      LDY #1
  @Change:
    LDX cf_cur
    BEQ @Dash
    DEX
    BEQ @Memory
    DEX
    BEQ @Speed
    DEX
    BNE @Again                  ; (the bestiary has nothing to change)
      TYA                       ; the colour of the windows
      CLC
      ADC cfg_color
      BPL :+
        LDA #WINDOW_COLORS-1
    : CMP #WINDOW_COLORS
      BCC :+
        LDA #0
    : STA cfg_color
      JSR WindowColor
      STA cur_pal+2             ; (the box of the orbs and the others of the main menu)
      STA cur_pal+6
      STA cur_pal+10
      JSR WaitForVBlank_L
      JSR DrawPalette
      LDA #0
      STA $2005
      STA $2005
      BEQ @Redraw
  @Speed:
      TYA
      CLC
      ADC respondrate
      AND #7
      STA respondrate
      TAX
      INX
      STX cfg_speed
      BPL @Redraw
  @Dash:
      LDA #1
      BNE @Flip
  @Memory:
      LDA #0                    ; (nothing remembered yet)
      LDX #5
    : STA mem_menu, X
      DEX
      BPL :-
      LDA #2
  @Flip:
      EOR cfg_flags
      STA cfg_flags
  @Redraw:
    JSR DrawConfig
    JMP @Loop

DrawConfig:                     ; the values
    LDA cfg_flags
    LSR A
    BCS :+
      TEXTAT 19, 7, CfHold
      JMP :++
  : TEXTAT 19, 7, CfAlways
  : LDA cfg_flags
    AND #2
    BNE :+
      TEXTAT 19, 9, CfReset
      JMP :++
  : TEXTAT 19, 9, CfMemory
  : LDA #$FF
    STA str_buf+1
    LDA #0
    STA str_buf+2
    LDA respondrate
    CLC
    ADC #$81
    STA str_buf
    LDX #19
    LDY #11
    JSR DrawStr
    LDX cfg_color               ; 1-26
    INX
    TXA
    LDX #0
    FARJSR U_Dec3
    LDX #0
    LDA u_dig+1
    CMP #$FF
    BEQ :+
      STA str_buf
      INX
  : LDA u_dig+2
    STA str_buf, X
    LDA #$FF
    STA str_buf+1, X
    LDA #0
    STA str_buf+2, X
    LDX #19
    LDY #13
    JMP DrawStr

CfTitle:  .byte "Config", 0
CfNames:  .byte "Dash", 1, "Cursor", 1, "Battle speed", 1, "Window color", 1, "Bestiary", 0
CfHold:   .byte "Hold B", 0
CfAlways: .byte "Always", 0
CfReset:  .byte "Default", 0
CfMemory: .byte "Memory ", 0
CfHelp:   .byte "Left and right: change", 1, "A on Bestiary: open it", 1, "B: back", 0

U_Bestiary:
    LDA #0
    STA bs_cur
  List:
    LDA #0
    STA $2001
    STA menustall
    FARJSR ClearNT
    BOXAT 1, 1, 30, 4
    BOXAT 1, 5, 30, 18
    BOXAT 1, 23, 30, 5
    TEXTAT 3, 2, TxTitle
    TEXTAT 3, 24, TxHelp
    LDA #0                      ; how many
    STA bs_n
    LDX #0
  : JSR Known
    BEQ :+
      INC bs_n
  : INX
    CPX #BEASTS
    BNE :--
    LDA bs_n
    STA tmp
    LDA #0
    STA tmp+1
    LDX #17
    LDY #3
    JSR DrawNum
    TEXTAT 22, 3, TxOf
    LDA bs_cur
    AND #$F0
    STA bs_i
  @Line:
    LDA bs_i
    CMP #BEASTS
    BCS @Lines
    CLC                         ; the number
    ADC #1
    LDX #0
    FARJSR U_Dec3
    LDX #2
  : LDA u_dig, X
    STA str_buf, X
    DEX
    BPL :-
    LDA #$FF
    STA str_buf+3
    LDX bs_i
    JSR Known
    BEQ @Unknown
      JSR Id
      TXA
      JSR MonsterName
      LDX #0
    : LDA u_name, X
      STA str_buf+4, X
      INX
      CPX #15
      BNE :-
      BEQ :++
  @Unknown:
      LDX #0
    : LDA #$C2                  ; "-------"
      STA str_buf+4, X
      INX
      CPX #7
      BNE :-
  : LDA #0
    STA str_buf+4, X
    LDA bs_i
    AND #$0F
    CLC
    ADC #6
    TAY
    LDX #4
    JSR DrawStr
    INC bs_i
    LDA bs_i
    AND #$0F
    BNE @Line
  @Lines:
    FARJSR TurnMenuScreenOn_ClearOAM
    LDA #1
    STA menustall
    LDA #$0F
    STA joy_prevdir
  @Loop:
    JSR ClearOAM
    LDA bs_cur
    AND #$0F
    ASL A
    ASL A
    ASL A
    ADC #6*8-4
    STA spr_y
    LDA #$10
    STA spr_x
    JSR DrawCursor
    JSR Buttons
    LDX joy_b
    BNE @Back
    LDX joy_a
    BNE @Look
    LDX bs_cur
    LSR A
    BCS @Right
    LSR A
    BCS @Left
    LSR A
    BCS @Down
    LSR A
    BCC @Loop
      DEX
      BPL @Set
      LDX #BEASTS-1
      BNE @Set
  @Down:
      INX
      CPX #BEASTS
      BNE @Set
      LDX #0
      BEQ @Set
  @Right:
      TXA
      CLC
      ADC #16
      TAX
      CMP #BEASTS
      BCC @Set
      LDX #BEASTS-1             ; (the last page is short: from the page before one gets to its end)
      LDA bs_cur
      CMP #(BEASTS-1) & $F0
      BCC @Set
      LDX #0
      BEQ @Set
  @Left:
      TXA
      SEC
      SBC #16
      TAX
      BCS @Set
      LDX #BEASTS-1
  @Set:
    TXA
    EOR bs_cur
    AND #$F0
    STX bs_cur
    BEQ @Loop
    JMP List                    ; another page
  @Look:
    FARJSR PlaySFX_MenuSel
    LDX bs_cur
    JSR Known
    BNE :+
      JSR PlaySFX_Error
      JMP @Loop
  : JMP Look
  @Back:
    FARJSR PlaySFX_MenuSel
    LDA #0
    STA $2001
    STA joy_a
    STA joy_b
    FARJSR LoadMenuCHRPal       ; (the pictures were where the orbs are)
    RTS

;;  a frame; A = directions just pressed (held down: again and again)
Buttons:
    FARJSR MenuFrame
    LDA joy
    AND #$0F
    CMP joy_prevdir
    BNE @New
      CMP #0
      BEQ @Nothing
      DEC bs_n
      BNE @Nothing
      LDX #5
      BNE :+
  @New:
      LDX #24
  : STX bs_n
    STA joy_prevdir
    CMP #0
    BEQ @Nothing
    PHA
    FARJSR PlaySFX_MenuMove
    PLA
    RTS
  @Nothing:
    LDA #0
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  one monster: picture, numbers, weak and strong points, what it leaves

Look:
    LDA #0
    STA $2001
    STA menustall
    FARJSR ClearNT
    BOXAT 1, 15, 30, 14

    LDX bs_cur                  ; numbers, palettes, picture
    JSR Id
    CPX #128
    BCS @New
      LDA lut_Pic, X
      STA bs_pic
      LDA lut_Pic+$80, X
      LDY lut_Pic+$100, X
      FARJSR BeastInfo
      LDA bs_cur
      CMP #CHAOS
      BNE :+
        LDA bs_pic              ; (his picture is as large as those of the new bosses)
        ORA #$80
        STA bs_pic
        BNE :+
  @New:
      TXA
      AND #$7F
      TAX
      FARJSR U_SocBeast
      STA bs_pic
  : LDX #7
  : LDA bs_info+20, X
    STA cur_pal+4, X
    DEX
    BPL :-
    LDA bs_pic
    AND #$0F
    FARJSR LoadMonsterCHR
    LDX bs_cur
    JSR Id
    TXA
    JSR MonsterName
    LDA #0                      ; (no blank on the frame)
    STA u_name+15
    BIT bs_pic
    BMI @Boss
      BOXAT 1, 1, 13, 14
      BOXAT 14, 1, 17, 14
      JSR DrawPicture
      LDX #15                   ; (15 letters just fit)
      LDY #4
      JSR DrawName
      TEXTAT 16, 7, TxTop
      JMP @Numbers
  @Boss:                        ; 14 x 12 tiles: a larger box, and the name in two lines
      BOXAT 1, 1, 16, 14
      BOXAT 17, 1, 14, 14
      LDA bs_cur
      CMP #CHAOS
      BNE :+
        FARJSR ChaosPicture
        JMP :++
    : FARJSR U_SocBossCHR
      FARJSR U_SocBossShow
    :
      LDX #14                   ; (no blanks at the end: this box is smaller)
    : LDA u_name, X
      CMP #$FF
      BNE :+
      LDA #0
      STA u_name, X
      DEX
      BPL :-
    : LDX #0
    : LDA u_name, X
      BEQ :++
      CMP #$FF
      BEQ :+
      INX
      BNE :-
    : LDA u_name+1, X           ; (a blank with a letter behind it)
      CMP #$FF
      BEQ :+
      CMP #0
      BEQ :+
        LDA #5
        STA u_name, X
    : LDX #18
      LDY #3
      JSR DrawName
      TEXTAT 18, 7, TxTop
  @Numbers:
    NUMAT 23, 7, bs_info+4, bs_info+5       ; HP
    NUMAT 23, 9, bs_info+0, bs_info+1       ; EXP
    NUMAT 23, 11, bs_info+2, bs_info+3      ; gil
    TEXTAT 3, 16, TxLow
    LDX bs_cur
    JSR Id
    FARJSR U_BeastWits          ; A = agility, Y = intelligence
    STA bs_info+$0E             ; (in place of two numbers that are not shown)
    STY bs_info+$0F
    LDX #0
  @Number:                      ; eight of one byte
    STX bs_i
    LDY lut_Numbers+2, X
    LDA bs_info, Y
    STA tmp
    LDA #0
    STA tmp+1
    LDY lut_Numbers+1, X
    LDA lut_Numbers, X
    TAX
    JSR DrawNum
    LDX bs_i
    INX
    INX
    INX
    CPX #24
    BNE @Number
    LDA bs_info+$12             ; (one line for each of the 195)
    LDY #21
    JSR DrawElements
    LDA bs_info+$13             ; (three at most)
    LDY #23
    JSR DrawElements
    LDX bs_cur                  ; what it leaves
    JSR Id
    FARJSR U_BeastDrop          ; A = item, Y = percent
    CPY #0
    BEQ @NoDrop
      STY bs_n
      JSR ItemName
      LDX #14                   ; without the spaces at the end
    : LDA u_name, X
      CMP #$FF
      BNE :+
      DEX
      BPL :-
    : STX bs_i
      INC bs_i
    : LDA u_name, X
      STA str_buf, X
      DEX
      BPL :-
      LDA bs_n
      LDX #0
      FARJSR U_Dec3
      LDX bs_i
      LDA #$FF                  ; one blank, then the digits there are
      STA str_buf, X
      INX
      LDY #0
    : LDA u_dig, Y
      CMP #$FF
      BEQ :+
        STA str_buf, X
        INX
    : INY
      CPY #3
      BNE :--
      LDA #$E0                  ; "%"
      STA str_buf, X
      LDA #0
      STA str_buf+1, X
      LDX #11
      LDY #26
      JSR DrawStr
      JMP :+
  @NoDrop:
      TEXTAT 11, 26, TxNone
  : FARJSR TurnMenuScreenOn_ClearOAM
    LDA #1
    STA menustall
    LDA #$0F
    STA joy_prevdir
  @Loop:
    JSR ClearOAM
    JSR Buttons
    LDX joy_b
    BNE @Back
    LDX joy_a
    BNE @Next                   ; (A is like right)
    LSR A
    BCS @Next
    LSR A
    BCC @Loop
  @Prev:
      LDX bs_cur
    : DEX
      BPL :+
        LDX #BEASTS-1
    : JSR Known
      BEQ :--
      BNE @Show
  @Next:
      LDX bs_cur
    : INX
      CPX #BEASTS
      BNE :+
        LDX #0
    : JSR Known
      BEQ :--
  @Show:
    STX bs_cur
    LDA #0
    STA joy_a
    JMP Look
  @Back:
    FARJSR PlaySFX_MenuSel
    LDA #0
    STA joy_b
    JMP List

DrawName:                       ; u_name at column X, row Y
    LDA #<u_name
    STA text_ptr
    LDA #>u_name
    STA text_ptr+1
    JMP DrawAt

;;  the elements of A, in up to two lines from row Y on, column 11
DrawElements:
    STA bs_bits
    STY bs_y
    LDA #0
    STA bs_i                    ; element
    STA bs_col                  ; letters in the line
    LDX #0
    LDA bs_bits
    BNE @Element
      LDX #<TxNone
      STX text_ptr
      LDX #>TxNone
      STX text_ptr+1
      LDX #11
      JMP DrawAt
  @Element:
    LSR bs_bits
    BCC @Next
      LDY bs_i
      LDA bs_col
      CLC
      ADC lut_ElemLen, Y
      CMP #20
      BCC :+
        DEX                     ; (no blank at the end: 19 letters just fit)
        LDA #5                  ; the next line
        STA str_buf, X
        INX
        LDA #0
        STA bs_col
    : LDA bs_col
      CLC
      ADC lut_ElemLen, Y
      ADC #1
      STA bs_col
      LDA lut_ElemAt, Y
      TAY
    : LDA TxElements, Y
      BEQ :+
      STA str_buf, X
      INX
      INY
      BNE :-
    : LDA #$FF
      STA str_buf, X
      INX
  @Next:
    INC bs_i
    LDA bs_i
    CMP #8
    BNE @Element
    DEX
    LDA #0
    STA str_buf, X
    LDX #11
    LDY bs_y
    JMP DrawStr

;;  the picture in its box: 4x4 or 6x6 tiles, or 8x8 for a fiend.  Screen off
DrawPicture:
    LDA $2002
    LDY #2                      ; the inside of the box black
  @Row:
    TYA
    PHA
    LDX #2
    JSR SetPPU
    LDX #11
    LDA #0
  : STA $2007
    DEX
    BNE :-
    PLA
    TAY
    INY
    CPY #14
    BNE @Row

    LDA bs_pic
    AND #$40
    BNE @Fiend
    LDA #4                      ; small: tiles $12, $22. In the middle of 8x8 from (4,4) on
    STA bs_n
    LDA bs_pic
    AND #$20
    BEQ :+
      LDA #6                    ; large: $32, $56
      STA bs_n
  : LDY #$12
    LDA bs_pic
    AND #$30
    BEQ :+
    LDY #$22
    CMP #$10
    BEQ :+
    LDY #$32
    CMP #$20
    BEQ :+
    LDY #$56
  : STY bs_v
    LDA #8
    SEC
    SBC bs_n
    LSR A
    ADC #4                      ; (C is clear)
    STA bs_i
    LDY #0
  @Line:
    STY bs_y
    TYA
    CLC
    ADC bs_i
    TAY
    LDX bs_i
    JSR SetPPU
    LDX bs_n
  : LDA bs_v
    STA $2007
    INC bs_v
    DEX
    BNE :-
    LDY bs_y
    INY
    CPY bs_n
    BNE @Line
    LDA #$55                    ; all with the first palette
    STA $0350
    STA $0351
    STA $0352
    STA $0353
    JMP @Attributes

  @Fiend:
    LDA bs_pic
    LSR A
    LSR A
    LSR A
    LSR A
    AND #3
    FARJSR FiendTiles           ; in bs_info+28
    LDY #0
    STY bs_y
    STY bs_i
  @FLine:
    LDA bs_y
    CLC
    ADC #4
    TAY
    LDX #4
    JSR SetPPU
    LDX #8
    LDY bs_i
  : LDA bs_info+28, Y
    STA $2007
    INY
    DEX
    BNE :-
    STY bs_i
    INC bs_y
    LDA bs_y
    CMP #8
    BNE @FLine

  @Attributes:                  ; the picture starts at (4,4): four bytes of palettes
    LDA $2002
    LDA #$23
    STA $2006
    LDA #$C9
    STA $2006
    LDA $0350
    STA $2007
    LDA $0351
    STA $2007
    LDA #$23
    STA $2006
    LDA #$D1
    STA $2006
    LDA $0352
    STA $2007
    LDA $0353
    STA $2007
    RTS

SetPPU:                         ; column X, row Y
    TYA
    LSR A
    LSR A
    LSR A
    ORA #$20
    STA $2006
    TYA
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    STA tmp
    TXA
    ORA tmp
    STA $2006
    RTS

lut_Pic: .incbin "gba/pictures.bin"     ; 3 planes of 128: page and kind of picture, two palettes

lut_Numbers:                    ; column, row, which: attack, accuracy, defense, evasion, hits, magic defense, agility, intelligence
    .byte 10, 16, $0C,  25, 16, $0B,  10, 17, $09,  25, 17, $08,  10, 18, $0A,  25, 18, $11,  10, 19, $0E,  25, 19, $0F

TxTitle:    .byte "Bestiary", 5, "Defeated", 0
TxOf:       .byte " of 195", 0
TxHelp:     .byte "A: look   B: back", 5, "Left and right: 16 lines", 0
TxTop:      .byte "HP", 1, "EXP", 1, "Gil", 0
TxLow:      .byte "Attack        Accuracy", 5, "Defense       Evasion", 5, "Hits          Magic d.", 5
            .byte "Agility       Intel.", 1, "Weak", 1, "Strong", 5, 5, 5, "Leaves", 0
TxNone:     .byte "--", 0
TxElements:
El0: .byte "Status", 0
El1: .byte "Poison", 0
El2: .byte "Time", 0
El3: .byte "Death", 0
El4: .byte "Fire", 0
El5: .byte "Ice", 0
El6: .byte "Bolt", 0
El7: .byte "Earth", 0
lut_ElemAt:  .byte El0-TxElements, El1-TxElements, El2-TxElements, El3-TxElements, El4-TxElements, El5-TxElements, El6-TxElements, El7-TxElements
lut_ElemLen: .byte 6, 6, 4, 5, 4, 3, 4, 5
