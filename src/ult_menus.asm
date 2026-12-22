;;  FF1 Ultimate: the equip screen and the text of the magic menu.
;;    Called with FARJSR from the menu bank.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "text.inc"

.export U_EquipMenu, U_DrawMagicMenu, CanEquip, U_ItemList, U_DrawItemPage

.import FarJsr, ItemName
.import DrawComplexString, DrawBox, DrawCursor, DrawOBSprite, ClearOAM, PlaySFX_Error
.import ClearNT, TurnMenuScreenOn_ClearOAM, MenuFrame, PlaySFX_MenuSel, PlaySFX_MenuMove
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
    TEXTAT 3, 7, EqSlots
    TEXTAT 23, 7, EqStats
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
    JSR SlotItem                ; what was in the slot goes to the bag
    STA eq_was
    CMP #0
    BEQ :+
      JSR U_BagAdd
      BCC :+
      JSR PlaySFX_Error         ; no room for it
      JMP @Loop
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
    JSR DrawSlot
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
