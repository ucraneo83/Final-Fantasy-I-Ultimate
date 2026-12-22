;;  FF1 Ultimate: the equip screen and the text of the magic menu.
;;    Called with FARJSR from the menu bank.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "text.inc"

.export U_EquipMenu, U_DrawMagicMenu, CanEquip, U_ItemList, U_DrawItemPage, U_Config, U_SaveInfo, U_ShopAmount

.import FarJsr, ItemName
.import DrawComplexString, DrawBox, DrawCursor, DrawOBSprite, ClearOAM, PlaySFX_Error
.import ClearNT, TurnMenuScreenOn_ClearOAM, MenuFrame, PlaySFX_MenuSel, PlaySFX_MenuMove
.import ShopFrame, PrintNumber_6Digit, AddGPToParty
.import U_Recalc, U_BagAdd, U_Dec3, SpellCost, CharIndex, u_armtype

BANK_THIS = $10

eq_char     = $03AE         ; the character's index (00,40,80,C0)
eq_page     = $03AF         ; the page of the list on the screen, FF = none
eq_top      = $03B0         ; first entry of that page
eq_new      = $03B1         ; what would be put on (id | $80, 0 = nothing)
eq_was      = $03B2
eq_x        = $03B3
eq_y        = $03B4

LIST_SIZE   = 10            ; lines of the list
GEAR_LEN    = 14            ; letters of the longest name of gear and items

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

.segment "BANK_10"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Who can equip what: a set bit = this class cannot

ClassBit:               ;  FT   TH   BB   RM   WM   BM      KN   NJ   MA   RW   WW   BW
   .WORD                 $800,$400,$200,$100,$080,$040,   $020,$010,$008,$004,$002,$001
WeaponPermissions:
  .WORD   $0DE7,$028A,$0400,$02CB,$074D,   $06CB,$07CF,$02CB,$0DE7,$028A
  .WORD   $05C7,$02CB,$06CB,$07CF,$02CB,   $028A,$06CB,$074D,$07CF,$06CB
  .WORD   $06CB,$02CB,$06CB,$06CB,$02CB,   $06CB,$02CB,$0504,$07CF,$0F6D
  .WORD   $0FAE,$0FCB,$0FFE,$0FCB,$0FCA,   $0FCD,$0FCB,$0FEF,$0FDF,$0000
ArmorPermissions:
  .WORD   $0000,$00C3,$06CB,$07CF,$07DF,   $06CB,$07CF,$07CF,$0FDF,$0FDF
  .WORD   $0000,$0000,$0000,$0000,$0FFD,   $0FFE,$07CF,$07CF,$07CF,$07CF
  .WORD   $07CF,$0FDF,$0FDF,$02CB,$0208,   $0000,$07CF,$07CF,$07CF,$0FDF
  .WORD   $0FCF,$0000,$0000,$07CF,$07CF,   $07CB,$0FCB,$07CB,$0FDF,$0000

;;  CanEquip: Z set if character eq_char can use weapon or armor item X.  X, Y kept
CanEquip:
    STY u_t+2
    LDY eq_char
    LDA ch_class, Y
    ASL A
    TAY
    LDA ClassBit, Y
    STA u_t
    LDA ClassBit+1, Y
    STA u_t+1
    TXA
    SEC
    SBC #TCITYPE_WEPSTART       ; (the armor table follows the weapon table)
    ASL A
    TAY
    LDA WeaponPermissions, Y
    AND u_t
    STA u_t
    LDA WeaponPermissions+1, Y
    AND u_t+1
    ORA u_t
    PHP
    LDY u_t+2
    PLP
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Drawing

DrawAt:                         ; the complex string at text_ptr, at column X, row Y
    STX dest_x
    STY dest_y
    LDA #BANK_THIS
    STA cur_bank
    STA ret_bank
    JMP DrawComplexString

DrawBuf:                        ; the string at str_buf, at eq_x, eq_y
    LDA #<str_buf
    STA text_ptr
    LDA #>str_buf
    STA text_ptr+1
    LDX eq_x
    LDY eq_y
    JMP DrawAt

DrawBoxHere:
    LDA #BANK_THIS
    STA cur_bank
    JMP DrawBox

;;  X = index of the byte that holds slot A (0 weapon, 1 body, 2 shield, 3 helmet, 4 gloves)
SlotIndex:
    CMP #0
    BEQ :+
      CLC
      ADC #3
  : CLC
    ADC eq_char
    TAX
    RTS

;;  A = item id (for the bag and the names) of what is in slot u_slot, 0 = empty
SlotItem:
    LDA u_slot
    JSR SlotIndex
    LDA ch_weapons, X
    AND #$7F
    BEQ @Done
    LDY u_slot
    BEQ @Weapon
      CLC
      ADC #TCITYPE_ARMSTART-1
      RTS
  @Weapon:
      CLC
      ADC #TCITYPE_WEPSTART-1
  @Done:
    RTS

;;  put the name in the string buffer from position X on; X = after it
NameToBuf:
    JSR ItemName
    LDY #0
  : LDA u_name, Y
    STA str_buf, X
    INX
    INY
    CPY #GEAR_LEN
    BNE :-
    RTS

DrawSlot:                       ; the line of slot u_slot
    JSR SlotItem
    LDX #0
    CMP #0
    BEQ @Empty
      JSR NameToBuf
      JMP @End
  @Empty:
    LDA #$C2
    STA str_buf
    STA str_buf+1
    LDA #$FF
    LDX #2
  : STA str_buf, X
    INX
    CPX #GEAR_LEN
    BNE :-
  @End:
    LDA #0
    STA str_buf, X
    LDA #7
    STA eq_x
    LDA u_slot
    ASL A
    ADC #7
    STA eq_y
    JMP DrawBuf

;;  the four numbers of u_stats in the column at A
DrawStats:
    STA eq_x
    LDA #8
    STA eq_y
    LDA #0
    STA u_row
    STA u_col
  @Loop:
    LDX u_row
    LDA u_stats, X
    LDX #0
    JSR U_Dec3
    LDX u_col
    LDY #0
  : LDA u_dig, Y
    STA str_buf, X
    INX
    INY
    CPY #3
    BNE :-
    LDA #1                      ; two lines down
    STA str_buf, X
    INX
    STX u_col
    INC u_row
    LDA u_row
    CMP #4
    BNE @Loop
    LDA #0
    STA str_buf-1, X
    JMP DrawBuf

GetStats:                       ; u_stats = damage, hit, defense, evade as they are
    LDX eq_char
    LDA ch_dmg, X
    STA u_stats
    LDA ch_hitrate, X
    STA u_stats+1
    LDA ch_absorb, X
    STA u_stats+2
    LDA ch_evade, X
    STA u_stats+3
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_EquipMenu: the equip screen of character submenu_targ

U_EquipMenu:
    LDA #0
    STA u_slot
  EquipOpen:                    ; draw everything, with the screen off
    LDA #0
    STA $2001
    STA menustall
    LDA submenu_targ
    JSR CharIndex
    STX eq_char
    FARJSR ClearNT
    BOXAT 1, 1, 30, 5
    BOXAT 1, 6, 21, 12
    BOXAT 22, 6, 9, 12
    BOXAT 1, 18, 30, 12

    LDX #EqHeadEnd-EqHead-1     ; name, class, level
  : LDA EqHead, X
    CMP #$10
    BNE :+
      ORA submenu_targ
  : STA str_buf, X
    DEX
    BPL :--
    LDA #3
    STA eq_x
    STA eq_y
    JSR DrawBuf
    TEXTAT 3, 4, EqBest
    TEXTAT 3, 7, EqSlots
    TEXTAT 23, 7, EqStats
    LDA #0
    STA joy_select
    LDA u_slot
    PHA
    LDA #4
    STA u_slot
  : JSR DrawSlot
    DEC u_slot
    BPL :-
    PLA
    STA u_slot
    JSR GetStats
    LDA #23
    JSR DrawStats
    FARJSR TurnMenuScreenOn_ClearOAM
    LDA #1
    STA menustall
    LDA #$0F                    ; (no direction counts until the pad is let go)
    STA joy_prevdir

  EquipSlots:
    LDA #$08
    STA eq_x
    LDA u_slot                  ; the cursor at the slot
    ASL A
    ASL A
    ASL A
    ASL A
    ADC #7*8
    STA eq_y
    JSR EquipFrame
    LDX joy_b
    BEQ :+
      RTS
  : LDX joy_a
    BNE @Open
    LDX joy_select
    BNE @Best
    LSR A
    BCS @NextChar
    LSR A
    BCS @PrevChar
    LSR A
    BCS @Down
    LSR A
    BCC EquipSlots
      LDX u_slot
      DEX
      BPL @SetSlot
      LDX #4
      BNE @SetSlot
  @Down:
      LDX u_slot
      INX
      CPX #5
      BNE @SetSlot
      LDX #0
  @SetSlot:
    STX u_slot
    JMP EquipSlots
  @NextChar:
    LDA #1
    BNE :+
  @PrevChar:
    LDA #3
  : CLC
    ADC submenu_targ
    AND #3
    STA submenu_targ
    JMP EquipOpen

  @Best:
    JSR BestGear
    FARJSR PlaySFX_MenuSel
    JMP EquipOpen

  @Open:
    JSR BuildList
    LDA u_count
    BNE EquipList
      JSR PlaySFX_Error
      JMP EquipSlots

  EquipList:                    ; choose from the list
    LDA #0
    STA u_cur
    LDA #$FF
    STA eq_page
  @Moved:
    JSR DrawListPage
    JSR Preview
    LDA #27
    JSR DrawStats
  @Loop:
    LDA u_cur
    SEC
    SBC eq_top
    ASL A
    ASL A
    ASL A
    CLC
    ADC #19*8
    STA eq_y
    LDA #$10
    STA eq_x
    JSR EquipFrame
    LDX joy_b
    BEQ :+
      JMP @Close
  :
    LDX joy_a
    BEQ :+
      JMP @Equip
  : LDX u_cur
    LSR A
    BCS @Right
    LSR A
    BCS @Left
    LSR A
    BCS @Down
    LSR A
    BCC @Loop
      DEX                       ; up
      BPL @Set
      LDX u_count
      DEX
      BPL @Set
  @Down:
      INX
      CPX u_count
      BCC @Set
      LDX #0
      BEQ @Set
  @Right:                       ; the next page
      TXA
      CLC
      ADC #LIST_SIZE
      TAX
      CPX u_count
      BCC @Set
      LDA eq_top                ; (or its last entry)
      ADC #LIST_SIZE-1          ; (C is set)
      CMP u_count
      BCS @Loop
      LDX u_count
      DEX
      BPL @Set
  @Left:
      TXA
      SEC
      SBC #LIST_SIZE
      BCC @Loop
      TAX
  @Set:
    STX u_cur
    JMP @Moved

  @Equip:
    JSR PutOn
    BCC :+
      JSR PlaySFX_Error         ; no room for what was in the slot
      JMP @Loop
  : JSR DrawSlot
    JSR GetStats
    LDA #23
    JSR DrawStats

  @Close:
    TEXTAT 27, 8, EqNoStats
    LDA #0                      ; wipe the list
    STA u_count
    LDA #$FF
    STA eq_page
    LDA #0
    STA u_cur
    JSR DrawListPage
    JMP EquipSlots

;;  entry u_cur goes on, what was in the slot goes to the bag (C set: no room there)
PutOn:
    JSR SlotItem
    CMP #0
    BEQ :+
      JSR U_BagAdd
      BCS @Exit
  : LDX u_cur
    LDA u_list, X
    BEQ :+
      TAX
      DEC items, X
  : JSR NewValue
    LDA u_slot
    JSR SlotIndex
    LDA eq_new
    STA ch_weapons, X
    LDX eq_char
    JSR U_Recalc
    CLC
  @Exit:
    RTS

;;  the best of the bag for all slots: a weapon by its attack, then its accuracy; the
;;  rest by defense, then evasion
BestGear:
    LDA #4
    STA u_slot
  @Slot:
    JSR GetStats
    JSR @Score
    LDA #$FF                    ; (what is worn stays, if nothing is better)
    STA eq_top
    JSR BuildList
    LDA u_count
    BEQ @NextSlot
    LDA #0
    STA u_cur
  @Try:
    JSR Preview
    LDX #0
    LDA u_slot
    BEQ :+
      LDX #2
  : LDA u_stats, X
    CMP eq_page
    BCC @NextEntry
    BNE @Better
      LDA eq_was
      CMP u_stats+1, X
      BCS @NextEntry
  @Better:
    JSR @Score
    LDA u_cur
    STA eq_top
  @NextEntry:
    INC u_cur
    LDA u_cur
    CMP u_count
    BNE @Try
    LDA eq_top
    BMI @NextSlot
      STA u_cur
      JSR PutOn
  @NextSlot:
    DEC u_slot
    BPL @Slot
    LDA #0
    STA u_slot
    RTS

  @Score:                       ; keep the two numbers that count for the slot
    LDX #0
    LDA u_slot
    BEQ :+
      LDX #2
  : LDA u_stats, X
    STA eq_page
    LDA u_stats+1, X
    STA eq_was
    RTS

;;  a frame with the cursor at eq_x, eq_y and the character; A = directions just pressed
EquipFrame:
    JSR ClearOAM
    LDA eq_x
    STA spr_x
    LDA eq_y
    STA spr_y
    JSR DrawCursor
    LDA #$D8
    STA spr_x
    LDA #$10
    STA spr_y
    LDA eq_char
    JSR DrawOBSprite
FrameButtons:
    FARJSR MenuFrame
    LDA joy_a
    ORA joy_b
    BEQ :+
      FARJSR PlaySFX_MenuSel
      LDA #0
      RTS
  : LDA joy
    AND #$0F
    CMP joy_prevdir
    BEQ @Nothing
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

;;  u_list, u_count = what the character can put in slot u_slot: 0 = take it off
;;  (if there is something), then the bag
BuildList:
    JSR SlotItem
    LDY #0
    CMP #0
    BEQ :+
      LDA #0
      STA u_list, Y
      INY
  : LDX #TCITYPE_WEPSTART
    LDA u_slot
    BEQ @Loop
    LDX #TCITYPE_ARMSTART
  @Loop:
    LDA items, X
    BEQ @Next
    LDA u_slot
    BEQ @TypeOK
      LDA u_armtype-TCITYPE_ARMSTART, X
      CLC
      ADC #1
      CMP u_slot
      BNE @Next
  @TypeOK:
    JSR CanEquip
    BNE @Next
      TXA
      STA u_list, Y
      INY
  @Next:
    INX
    CPX #TCITYPE_ARMSTART
    BEQ @EndOfWeapons
    CPX #TCITYPE_GPSTART
    BNE @Loop
  @Done:
    STY u_count
    RTS
  @EndOfWeapons:
    LDA u_slot
    BEQ @Done
    BNE @Loop

;;  eq_new = the entry u_cur as it is kept in the slot
NewValue:
    LDX u_cur
    LDA u_list, X
    BEQ @Done
    LDX u_slot
    BEQ @Weapon
      SEC
      SBC #TCITYPE_ARMSTART-1
      BNE :+
  @Weapon:
      SEC
      SBC #TCITYPE_WEPSTART-1
  : ORA #$80
  @Done:
    STA eq_new
    RTS

;;  u_stats = the numbers with entry u_cur in place
Preview:
    JSR NewValue
PreviewNew:                     ; (with eq_new in slot u_slot)
    LDA u_slot
    JSR SlotIndex
    LDA ch_weapons, X
    PHA
    LDA eq_new
    STA ch_weapons, X
    LDX eq_char
    JSR U_Recalc
    JSR GetStats
    LDA u_slot
    JSR SlotIndex
    PLA
    STA ch_weapons, X
    LDX eq_char
    JMP U_Recalc

;;  draw the page of the list that has entry u_cur, if it is not there yet
DrawListPage:
    LDA u_cur
    LDX #0
  : CMP #LIST_SIZE
    BCC :+
    SBC #LIST_SIZE
    INX
    BNE :-
  : CPX eq_page
    BNE @Draw
    RTS
  @Draw:
    STX eq_page
    STA eq_top                  ; (the remainder)
    LDA u_cur
    SEC
    SBC eq_top
    STA eq_top
    STA u_idx
    LDA #19
    STA eq_y
    LDA #4
    STA eq_x
  @Entry:
    LDX #0
    LDY u_idx
    CPY u_count
    BCS @Blank
    LDA u_list, Y
    BEQ @Remove
      JSR NameToBuf
      LDA #$FF
      STA str_buf, X
      STA str_buf+1, X
      LDY u_idx
      LDX u_list, Y
      LDA items, X
      LDX #0
      JSR U_Dec3
      LDA u_dig+1
      STA str_buf+GEAR_LEN+2
      LDA u_dig+2
      STA str_buf+GEAR_LEN+3
      JMP @Show
  @Remove:
    LDA EqRemove, X
    STA str_buf, X
    INX
    CPX #GEAR_LEN+4
    BNE @Remove
    BEQ @Show
  @Blank:
    LDA #$FF
  : STA str_buf, X
    INX
    CPX #GEAR_LEN+4
    BNE :-
  @Show:
    LDA #0
    STA str_buf+GEAR_LEN+4
    JSR DrawBuf
    INC u_idx
    INC eq_y
    LDA eq_y
    CMP #19+LIST_SIZE
    BNE @Entry

    LDX #3                      ; "1/3" if there is more than one
    LDA #$FF
  : STA str_buf, X
    DEX
    BPL :-
    LDA u_count
    CMP #LIST_SIZE+1
    BCC @ShowPages
      LDA eq_page
      CLC
      ADC #$81
      STA str_buf
      LDA #$7A
      STA str_buf+1
      LDA u_count
      LDX #$80
    : INX
      SEC
      SBC #LIST_SIZE
      BEQ :+
      BCS :-
    : STX str_buf+2
  @ShowPages:
    LDA #0
    STA str_buf+3
    LDA #25
    STA eq_x
    LDA #16
    STA eq_y
    JMP DrawBuf

EqHead:
    .byte $10,$00, "  ", $10,$01, "  L", $10,$03, 0
EqHeadEnd:
EqSlots:
    .byte "WPN", 1, "ARM", 1, "SHD", 1, "HLM", 1, "GLV", 0
EqStats:
    .byte "ATK", 1, "ACC", 1, "DEF", 1, "EVA", 0
EqBest:
    .byte "SELECT: best gear", 0
EqNoStats:
    .byte "   ", 1, "   ", 1, "   ", 1, "   ", 0
EqRemove:
    .byte "Remove            "
    .assert * - EqRemove = GEAR_LEN+4, error, "length of the list line"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_DrawMagicMenu: the spells of character submenu_targ, each with its MP under
;;  the name (-- if the level is too low), and the MP at the top. Screen off.

U_DrawMagicMenu:
    LDA submenu_targ
    JSR CharIndex
    STX eq_char
    BOXAT 17, 1, 14, 4
    LDX #MgMPEnd-MgMP-1
  : LDA MgMP, X
    CMP #$10
    BNE :+
      ORA submenu_targ
  : STA str_buf, X
    DEX
    BPL :--
    LDA #18
    STA eq_x
    LDA #3
    STA eq_y
    JSR DrawBuf

    LDA #2
    STA eq_x
    LDA #5
    STA eq_y
    LDA #0
    STA u_row
  @Row:
    JSR @Clear                  ; the names
    LDA u_row
    CLC
    ADC #$81
    STA str_buf
    LDA #0
    STA u_col
  @Name:
    JSR @Spell
    BEQ @NextName
      CLC
      ADC #MG_START
      LDY u_col
      LDX @Column, Y
      JSR ItemName
      LDY #0
    : LDA u_name, Y
      STA str_buf, X
      INX
      INY
      CPY #8
      BNE :-
  @NextName:
    INC u_col
    LDA u_col
    CMP #3
    BNE @Name
    JSR DrawBuf
    INC eq_y

    JSR @Clear                  ; their MP
    LDA #0
    STA u_col
  @Cost:
    JSR @Spell
    BEQ @NextCost
      LDX eq_char
      JSR SpellCost
      LDY u_col
      LDX @Column, Y
      LDA u_dig+1
      STA str_buf+1, X
      LDA u_dig+2
      STA str_buf+2, X
  @NextCost:
    INC u_col
    LDA u_col
    CMP #3
    BNE @Cost
    JSR DrawBuf
    INC eq_y
    INC u_row
    LDA u_row
    CMP #8
    BEQ :+
      JMP @Row
  : RTS

  @Column: .byte 2, 11, 20      ; where each spell of a row starts

  @Clear:
    LDX #27
    LDA #$FF
  : STA str_buf, X
    DEX
    BPL :-
    LDA #0
    STA str_buf+28
    RTS

  @Spell:                       ; A = spell (0-63) u_col of level u_row; Z set if there is none
    LDA u_row
    ASL A
    ASL A
    ORA eq_char
    CLC
    ADC u_col
    TAX
    LDA ch_spells, X            ; (1-8 outside of battle)
    BEQ @NoSpell
    STA u_t
    LDA u_row
    ASL A
    ASL A
    ASL A
    CLC
    ADC u_t
    SEC
    SBC #1
    LDX #1                      ; (Z clear, also for spell 0)
  @NoSpell:
    RTS

MgMP:
    .byte "MP ", $10,$2C, "/", $10,$2D, 0
MgMPEnd:
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  The list of the item menu: two columns of 8, and pages

;;  U_ItemList: item_box, cursor_max = the items the party has; draws the first
;;  page. C set if there are none

U_ItemList:
    LDX #0
    LDY #1
  @Loop:
    LDA items, Y
    BEQ @Next
      TYA
      STA item_box, X
      INX
  @Next:
    INY
    CPY #item_orb_start-items
    BNE :+
      LDY #item_qty_start-items
  : CPY #item_stop-items
    BCC @Loop
    LDA #0
    STA item_box, X
    STA cursor
    STX cursor_max
    CPX #1
    BCS :+
      SEC
      RTS
  : JSR U_DrawItemPage
    CLC
    RTS

;;  U_DrawItemPage: the page with the entry 'cursor'. (str_buf shares its first
;;  bytes with item_box, so the lines are built further on)

U_DrawItemPage:
    LDA cursor
    AND #$F0
    STA u_idx
  @Entry:
    LDX #GEAR_LEN-1
    LDA #$FF
  : STA str_buf+$20, X
    DEX
    BPL :-
    LDA #0
    STA str_buf+$20+GEAR_LEN
    LDX u_idx
    CPX cursor_max
    BCS @Show
    LDA item_box, X
    PHA
    LDX #$20
    JSR NameToBuf
    PLA
    CMP #item_qty_start-items
    BCC @Show
      TAX
      LDA items, X              ; how many
      LDX #0
      JSR U_Dec3
      LDY #GEAR_LEN-3
      LDA str_buf+$20+GEAR_LEN-3    ; ("Sleeping Bag" ends where the tens go)
      CMP #$FF
      BEQ :+
        INY
    : LDA u_dig+1
      CMP #$FF
      BEQ :+
        STA str_buf+$20, Y
    : LDA u_dig+2
      STA str_buf+$21, Y
  @Show:
    LDX #2                      ; the left column
    LDA u_idx
    LSR A
    BCC @Draw
      LDX #17                   ; the right one: 13 letters up to the edge of the box,
      LDA str_buf+$20+GEAR_LEN-1
      CMP #$FF
      BNE :+
        LDA #0
        STA str_buf+$20+GEAR_LEN-1
        BEQ @Draw
    : DEX                       ;  or 14, one column to the left
  @Draw:
    LDA u_idx
    LSR A
    AND #$07
    ASL A
    CLC
    ADC #6
    TAY
    LDA #<(str_buf+$20)
    STA text_ptr
    LDA #>(str_buf+$20)
    STA text_ptr+1
    JSR DrawAt
    INC u_idx
    LDA u_idx
    AND #$0F
    BNE @Entry
    RTS
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_Config: dash, battle cursor, battle speed

CFG_LINES = 3

U_Config:
    LDA #0
    STA $2001
    STA menustall
    STA u_cur
    FARJSR ClearNT
    BOXAT 1, 1, 10, 4
    BOXAT 1, 5, 30, 11
    BOXAT 1, 16, 30, 6
    TEXTAT 2, 3, CfTitle
    TEXTAT 4, 7, CfNames
    TEXTAT 3, 18, CfHelp
    JSR DrawConfig
    FARJSR TurnMenuScreenOn_ClearOAM
    LDA #1
    STA menustall
    LDA #$0F
    STA joy_prevdir
  @Loop:
    LDA u_cur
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
    JSR FrameButtons            ; A = directions just pressed
    LDX joy_b
    BEQ :+
      RTS
  : LDX joy_a                   ; (A is like right)
    BEQ :+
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
      DEC u_cur
      BPL @Loop
      LDA #CFG_LINES-1
      STA u_cur
      BPL @Loop
  @Down:
      INC u_cur
      LDA u_cur
      CMP #CFG_LINES
      BNE @Loop
      LDA #0
      STA u_cur
      BEQ @Loop
  @Left:
      LDA #7                    ; (-1)
      BNE @Change
  @Right:
      LDA #1
  @Change:
    LDX u_cur
    BEQ @Dash
    DEX
    BEQ @Memory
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
  : LDA respondrate
    CLC
    ADC #$81
    STA str_buf
    LDA #0
    STA str_buf+1
    LDA #19
    STA eq_x
    LDA #11
    STA eq_y
    JMP DrawBuf

CfTitle:  .byte "Config", 0
CfNames:  .byte "Dash", 1, "Battle cursor", 1, "Battle speed", 0
CfHold:   .byte "Hold B", 0
CfAlways: .byte "Always", 0
CfReset:  .byte "Reset ", 0
CfMemory: .byte "Memory", 0
CfHelp:   .byte "Left and right: change", 5, "B: back", 0

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_SaveInfo: the first line of the save box: the place, and the time played

U_SaveInfo:
    LDA mapflags
    LSR A
    LDA #PLACE_WORLD
    BCC :+
      LDA cur_map
  : ASL A
    TAX
    LDA lut_Places, X
    STA text_ptr
    LDA lut_Places+1, X
    STA text_ptr+1
    LDX #2
    LDY #24
    JSR DrawAt
    LDA play_time+3             ; hh:mm
    LDX #0
    JSR U_Dec3
    LDA u_dig+1
    STA str_buf
    LDA u_dig+2
    STA str_buf+1
    LDA #$C6
    STA str_buf+2
    LDA play_time+2
    LDX #0
    JSR U_Dec3
    LDA u_dig+1
    CMP #$FF
    BNE :+
      LDA #$80
  : STA str_buf+3
    LDA u_dig+2
    STA str_buf+4
    LDA #0
    STA str_buf+5
    LDA #24
    STA eq_x
    STA eq_y
    JMP DrawBuf

lut_Places:
  .include "gba/places.inc"             ; (tools/dos_text.py)
PLACE_WORLD = 61
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_ShopAmount: how many of sh_item (at sh_price) to buy, or to sell for half the
;;  price (u_idx = 1), with what the party has, and what gear would do for each one.
;;  A = 0 done, 1 no, 2 not enough gil, 3 no room

U_ShopAmount:
    LDX sh_item
    LDA u_idx
    STA sh_sell
    BEQ @Buy
      LSR sh_price+1
      ROR sh_price
      LDA #<999999              ; (as much as fits in the purse)
      STA eq_x
      LDA #>999999
      STA eq_y
      LDA #^999999
      STA eq_top
      LDA items, X
      BNE @Limit
  @Buy:
    LDA gold
    STA eq_x
    LDA gold+1
    STA eq_y
    LDA gold+2
    STA eq_top
    LDA #99
    SEC
    SBC items, X
    BNE @Limit
      LDA #3
      RTS
  @Limit:
    STA eq_was                  ; not more than this
    LDA #0
    STA sh_max
    STA sh_total
    STA sh_total+1
    STA sh_total+2
  @More:
    JSR AddPrice
    LDA eq_x
    CMP sh_total
    LDA eq_y
    SBC sh_total+1
    LDA eq_top
    SBC sh_total+2
    BCC @Enough
    INC sh_max
    LDA sh_max
    CMP eq_was
    BNE @More
  @Enough:
    LDA sh_max
    BNE :+
      LDA #2
      RTS
  : LDA #1
    STA u_count

    BOXAT 9, 17, 22, 12
    LDA sh_item
    LDX #0
    JSR NameToBuf
    LDA #0
    STA str_buf, X
    LDA #10
    STA eq_x
    LDA #18
    STA eq_y
    JSR DrawBuf
    TEXTAT 10, 19, ShHave
    LDX sh_item
    LDA items, X
    LDX #15
    LDY #19
    JSR DrawNumber
    LDA sh_item
    CMP #TCITYPE_WEPSTART
    BCC :+
      JSR DrawGear
  :
    LDA joy
    AND #$0F
    STA joy_prevdir

  @Draw:
    LDA #0                      ; the price of all
    STA sh_total
    STA sh_total+1
    STA sh_total+2
    LDX u_count
  : JSR AddPrice
    DEX
    BNE :-
    LDA u_count
    LDX #10
    LDY #20
    JSR DrawNumber
    LDA sh_total
    STA tmp
    LDA sh_total+1
    STA tmp+1
    LDA sh_total+2
    STA tmp+2
    FARJSR PrintNumber_6Digit
    LDX #16
    LDY #20
    JSR DrawAt
    TEXTAT 22, 20, ShGil
    LDA #$40
    STA shopcurs_x
    LDA #$A0
    STA shopcurs_y
  @Loop:
    LDA #0
    STA joy_a
    STA joy_b
    FARJSR ShopFrame
    LDA joy_b
    BNE @No
    LDA joy_a
    BNE @Yes
    LDA joy
    AND #$0F
    BEQ :+
    CMP joy_prevdir
    BNE @New
      DEC eq_page               ; held down: again and again
      BNE @Loop
      LDY #4
      BNE @Change
  @New:
      LDY #20
  @Change:
    STY eq_page
  : STA joy_prevdir
    LDX u_count
    LSR A
    BCS @Right
    LSR A
    BCS @Left
    LSR A
    BCS @Down
    LSR A
    BCC @Loop
      INX                       ; up: one more, and after the most 1 again
      CPX sh_max
      BCC @Set
      BEQ @Set
      LDX #1
      BNE @Set
  @Down:
      DEX
      BNE @Set
      LDX sh_max
      BNE @Set
  @Right:                       ; ten more
      TXA
      CLC
      ADC #10
      TAX
      CPX sh_max
      BCC @Set
      LDX sh_max
      BNE @Set
  @Left:
      TXA
      SEC
      SBC #10
      TAX
      BEQ :+
      BCS @Set
    : LDX #1
  @Set:
    STX u_count
    JMP @Draw

  @No:
    LDA #0
    STA joy_a
    STA joy_b
    LDA #1
    RTS

  @Yes:
    LDA #0
    STA joy_a
    STA joy_b
    LDX sh_item
    LDA sh_sell
    BNE @Sell
      LDA items, X
      CLC
      ADC u_count
      STA items, X
      LDA gold
      SEC
      SBC sh_total
      STA gold
      LDA gold+1
      SBC sh_total+1
      STA gold+1
      LDA gold+2
      SBC sh_total+2
      STA gold+2
      LDA #0
      RTS
  @Sell:
      LDA items, X
      SEC
      SBC u_count
      STA items, X
      LDA sh_total
      STA tmp
      LDA sh_total+1
      STA tmp+1
      LDA sh_total+2
      STA tmp+2
      JSR AddGPToParty
      LDA #0
      RTS

AddPrice:                       ; sh_total += sh_price
    LDA sh_total
    CLC
    ADC sh_price
    STA sh_total
    LDA sh_total+1
    ADC sh_price+1
    STA sh_total+1
    BCC :+
      INC sh_total+2
  : RTS

DrawNumber:                     ; A in three columns at X, Y
    STX eq_x
    STY eq_y
    LDX #0
    JSR U_Dec3
    LDX #2
  : LDA u_dig, X
    STA str_buf, X
    DEX
    BPL :-
    LDA #0
    STA str_buf+3
    JMP DrawBuf

;;  how many are worn, and the numbers of every character now and with it
DrawGear:
    TEXTAT 19, 19, ShWorn
    LDA sh_item                 ; the slot, and the byte that is kept there
    CMP #TCITYPE_ARMSTART
    BCS @Armor
      SBC #TCITYPE_WEPSTART-2   ; (C is clear)
      LDX #0
      BEQ :+
  @Armor:
      TAY
      LDX u_armtype-TCITYPE_ARMSTART, Y
      INX
      SBC #TCITYPE_ARMSTART-1
  : ORA #$80
    STA eq_new
    STX u_slot
    CPX #0
    BNE :+
      TEXTAT 17, 22, ShWeapon
      JMP :++
  : TEXTAT 17, 22, ShArmor
  : LDA #0
    STA u_pend                  ; worn
    STA sh_char
  @Char:
    LDA sh_char
    JSR CharIndex
    STX eq_char
    LDA u_slot
    JSR SlotIndex
    LDA ch_weapons, X
    ORA #$80
    CMP eq_new
    BNE :+
      INC u_pend
  : LDX eq_char                 ; the name
    LDY #0
  : LDA ch_name, X
    STA str_buf, Y
    INX
    INY
    CPY #4
    BNE :-
    LDA #$FF
  : STA str_buf, Y
    INY
    CPY #20
    BNE :-
    LDA #0
    STA str_buf+20
    LDX sh_item
    JSR CanEquip
    BEQ @Can
      LDA #$C2
      STA str_buf+8
      STA str_buf+16
      BNE @Show
  @Can:
      JSR GetStats
      LDX #5
      JSR @Two
      JSR PreviewNew
      LDX #9
      JSR @Two
  @Show:
    LDA #10
    STA eq_x
    LDA sh_char
    CLC
    ADC #23
    STA eq_y
    JSR DrawBuf
    INC sh_char
    LDA sh_char
    CMP #4
    BNE @Char
    LDA u_pend
    LDX #27
    LDY #19
    JMP DrawNumber

  @Two:                         ; the two numbers of the slot at X and at X + 8
    STX u_t
    LDY #0
    LDA u_slot
    BEQ :+
      LDY #2
  : LDA u_stats+1, Y
    PHA
    LDA u_stats, Y
    JSR @One
    LDA u_t
    CLC
    ADC #8
    STA u_t
    PLA
  @One:
    LDX #0
    JSR U_Dec3
    LDX u_t
    LDY #0
  : LDA u_dig, Y
    STA str_buf, X
    INX
    INY
    CPY #3
    BNE :-
    RTS

ShHave:   .byte "Stock", 0
ShWorn:   .byte "Equipped", 0
ShGil:    .byte " gil", 0
ShWeapon: .byte "ATK     ACC", 0
ShArmor:  .byte "DEF     EVA", 0
