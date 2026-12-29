;;  FF1 Ultimate: the items of Dawn of Souls: chests, the menu, battle, what monsters
;;    drop, gear changes in battle.  Called with FARJSR.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "text.inc"

.export U_Chest, U_ChestGil, U_UseItem, U_ItemAttack, U_ItemFx, U_BattleItems, U_Avail, U_Drops, U_BattleEnd
.export U_BeastDrop, U_BeastWits, U_OpenChests
.export U_TurnOrder, U_AutoName, U_Forget
.export U_EqSlots, U_EqGear, U_EqPut, U_EqAfter

.import FarJsr, U_SocMore
.import Roll, CharIndex, Div16, U_Recalc, U_ItemSpell, U_BagAdd
.import AddMaxHP, AddMaxMP, u_enemyagi, u_enemyint, u_names
.import u_chest, u_items, u_drops, BuildList, PutOn, SlotItem

.segment "BANK_10"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_Chest: what is in chest X: A = item, or $FF = gil: the amount in tmp (3 bytes),
;;  and "1455 gil" in dlg_item

U_Chest:
    LDA u_chest, X
    STA tmp
    LDA u_chest+$100, X
    CMP #$FF
    BNE @Gil
      LDA tmp
      RTS
  @Gil:
U_ChestGil:                     ; (the same for tmp + 256 * A gil; A = $FE: 1000 * tmp)
    CMP #$FE
    BEQ @Thousands
    STA tmp+1
    STA u_mc+1
    LDA tmp
    STA u_mc
    LDA #0
    STA tmp+2
    TAY                         ; the digits from the last one on
    BEQ @Digits                 ; (always)
  @Thousands:
    LDA #$80
    PHA
    PHA
    PHA
    LDX tmp
    STX u_mc
    LDA #0
    STA u_mc+1
    STA tmp
    STA tmp+1
    STA tmp+2
  : LDA tmp
    CLC
    ADC #<1000
    STA tmp
    LDA tmp+1
    ADC #>1000
    STA tmp+1
    BCC :+
      INC tmp+2
  : DEX
    BNE :--
    LDY #3
  @Digits:
    LDA #10
    STA u_ma
  : JSR Div16
    ORA #$80
    PHA
    INY
    LDA u_mc
    ORA u_mc+1
    BNE :-
    LDX #0
  : PLA
    STA dlg_item, X
    INX
    DEY
    BNE :-
  : LDA U_GilText, Y
    STA dlg_item, X
    BEQ :+
    INX
    INY
    BNE :-
  : LDA #$FF
    RTS
U_GilText: .byte " gil", 0

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_OpenChests: the chests of this tileset that were opened look open.  Each chest is
;;  a tile of its own, so its four pictures in tsa_* are changed ($7A-$7D, tools/rip.py)

U_OpenChests:
    LDX cur_map                 ; the world map knows this place from now on (U_MapKeys)
    CPX #17                     ; (Bahamut's cave is one of the Dragon Caves)
    BNE :+
      DEX
  : LDA game_flags, X
    ORA #GMFLG_SEEN
    STA game_flags, X
    BIT cur_map                 ; (the floors of Soul of Chaos have a square for it)
    BPL :+
      RTS
  : LDA cur_map
    CMP #6
    BNE :+
      LDA #1                    ; Onrac: one asks for the barrel, and does not walk into it (ult_ride.asm)
      STA tileset_prop+2*$48
  : LDX #0
  @Tile:
    LDA tileset_prop, X
    AND #TP_SPEC_MASK
    CMP #TP_SPEC_TREASURE
    BNE @Next
    LDY tileset_prop+1, X       ; the number of the chest
    LDA game_flags, Y
    AND #GMFLG_TCOPEN
    BEQ @Next
      TXA
      LSR A
      TAY
      LDA #CHR_OPENCHEST
      STA tsa_ul, Y
      LDA #CHR_OPENCHEST+1
      STA tsa_ur, Y
      LDA #CHR_OPENCHEST+2
      STA tsa_dl, Y
      LDA #CHR_OPENCHEST+3
      STA tsa_dr, Y
  @Next:
    INX
    INX
    BNE @Tile
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_UseItem: item A on character X, outside of battle.  C set = no effect

U_UseItem:
    STX u_char
    JSR Record
    LDX u_char
    LDA ch_ailments, X
    BEQ @Alive
      CMP #3
      BEQ @Alive
      CMP #1
      BNE @Stone
        LDA u_items, Y          ; dead: only a Phoenix Down
        CMP #$10
        BNE @No
        LDA #0
        STA ch_ailments, X
        STA ch_curhp+1, X
        LDA #1
        STA ch_curhp, X
        CLC
        RTS
    @Stone:
      LDA u_itemid
      CMP #I_NEEDLE
      BNE @No
    @Cure:
      LDA #0
      STA ch_ailments, X
      CLC
      RTS
  @No:
    SEC
    RTS

  @Alive:
    LDA u_items, Y
    CMP #$0D
    BNE :+
      JMP AddHP
  : CMP #$0E
    BNE :+
      JMP AddMP
  :
    CMP #$0F
    BEQ @Both
    CMP #$11
    BEQ @Poison
    CMP #$12
    BNE :+
      LDA u_itemid
      CMP #I_ANTIDOTE
      BNE @No
  @Poison:
      LDA ch_ailments, X
      CMP #3
      BEQ @Cure
      BNE @No
  : CMP #8
    BCS @No
    JMP Raise

  @Both:                        ; Elixir: all of both
    LDA ch_curhp, X
    CMP ch_maxhp, X
    BNE :+
    LDA ch_curhp+1, X
    CMP ch_maxhp+1, X
    BNE :+
    LDA ch_curmp16, X
    CMP ch_maxmp16, X
    BNE :+
    LDA ch_curmp16+1, X
    CMP ch_maxmp16+1, X
    BEQ @No
  : LDA ch_maxhp, X
    STA ch_curhp, X
    LDA ch_maxhp+1, X
    STA ch_curhp+1, X
    LDA ch_maxmp16, X
    STA ch_curmp16, X
    LDA ch_maxmp16+1, X
    STA ch_curmp16+1, X
    CLC
    RTS

;;  HP or MP of the item at Y for character X.  C set = there was nothing missing
AddHP:
    LDA ch_curhp, X
    CMP ch_maxhp, X
    LDA ch_curhp+1, X
    SBC ch_maxhp+1, X
    BCS @Exit
    LDA ch_curhp, X
    ADC u_items+2, Y            ; (C is clear)
    STA ch_curhp, X
    LDA ch_curhp+1, X
    ADC u_items+3, Y
    STA ch_curhp+1, X
    LDA ch_curhp, X
    CMP ch_maxhp, X
    LDA ch_curhp+1, X
    SBC ch_maxhp+1, X
    BCC @Exit
      LDA ch_maxhp, X
      STA ch_curhp, X
      LDA ch_maxhp+1, X
      STA ch_curhp+1, X
    CLC
  @Exit:
    RTS

AddMP:
    LDA ch_curmp16, X
    CMP ch_maxmp16, X
    LDA ch_curmp16+1, X
    SBC ch_maxmp16+1, X
    BCS @Exit
    LDA ch_curmp16, X
    ADC u_items+2, Y
    STA ch_curmp16, X
    LDA ch_curmp16+1, X
    ADC u_items+3, Y
    STA ch_curmp16+1, X
    LDA ch_curmp16, X
    CMP ch_maxmp16, X
    LDA ch_curmp16+1, X
    SBC ch_maxmp16+1, X
    BCC @Exit
      LDA ch_maxmp16, X
      STA ch_curmp16, X
      LDA ch_maxmp16+1, X
      STA ch_curmp16+1, X
    CLC
  @Exit:
    RTS

;;  the raisers: kind 1 max HP, 2 max MP, 3-7 a stat by 1 (half of the times), 2 or 3
Raise:
    CMP #1
    BEQ @HP
    CMP #2
    BEQ @MP
    TAY
    LDA @Stat-3, Y
    CLC
    ADC u_char
    TAY
    LDA ch_str, Y
    CMP #99
    BCS @Exit
    LDA btl_rngstate            ; (the dice of the battles stand still in the menus)
    CLC
    ADC framecounter
    STA btl_rngstate
    TYA
    PHA
    LDA #4
    LDX #0
    JSR Roll
    CMP #1
    BCS :+
      LDA #1
  : STA u_t
    PLA
    TAY
    LDA ch_str, Y
    CLC
    ADC u_t
    CMP #99
    BCC :+
      LDA #99
  : STA ch_str, Y
    LDX u_char
    JSR U_Recalc
    CLC
  @Exit:
    RTS
  @Stat: .byte 0, 3, 1, 2, 4    ; strength, stamina, agility, intellect, luck
  @HP:
    LDA ch_maxhp, X             ; 999 already: it is not used up (C set)
    CMP #<999
    LDA ch_maxhp+1, X
    SBC #>999
    BCS :+
    LDA u_items+2, Y
    JSR AddMaxHP
    CLC
  : RTS
  @MP:
    LDA ch_maxmp16, X
    CMP #<999
    LDA ch_maxmp16+1, X
    SBC #>999
    BCS :+
    LDA u_items+2, Y
    JSR AddMaxMP
    CLC
  : RTS

;;  Y, u_t+7 = place of item A in u_items.  X kept
Record:
    STA u_itemid
    SEC
    SBC #I_POTION
    ASL A
    ASL A
    TAY
    STY u_t+7
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_BattleItems: u_list = the items that work in battle, then the gear that casts
;;  a spell: what the character btlcmd_curchar has on, and the bag's.  u_count = how many

U_BattleItems:
    LDA #0
    STA u_count
    STA u_kind
    LDA #3
    STA u_pgmask
    LDX #I_POTION
  @Item:
    TXA
    JSR Record
    LDA u_items+1, Y
    CMP #1
    BEQ :+                      ; (only outside of battle)
      JSR U_Avail
      BEQ :+
      LDY u_count
      TXA
      STA u_list, Y
      INC u_count
  : INX
    CPX #I_END
    BNE @Item

    LDA btlcmd_curchar
    JSR CharIndex
    LDA ch_weapons, X
    LDY #TCITYPE_WEPSTART-1
    JSR @Own
    LDA #4
    STA u_t
  : LDA ch_armor, X
    LDY #TCITYPE_ARMSTART-1
    JSR @Own
    INX
    DEC u_t
    BNE :-
    LDX #bag_first
  @Bag:
    LDA items, X
    BEQ :+
      TXA
      JSR @Try
  : INX
    CPX #bag_stop
    BNE @Bag
    RTS

  @Own:
    AND #$7F
    BEQ @TryDone
    STY u_t+1
    CLC
    ADC u_t+1
  @Try:                         ; item A: if it casts, and is not in the list yet
    STA u_itemid
    JSR U_ItemSpell
    BEQ @TryDone
    LDY #0
  : CPY u_count
    BEQ :+
    LDA u_list, Y
    CMP u_itemid
    BEQ @TryDone
    INY
    BNE :-
  : LDA u_itemid
    STA u_list, Y
    INC u_count
  @TryDone:
    RTS

;;  U_Avail: A = how many of item X are left for the character btlcmd_curchar: the ones
;;  before may have asked for some.  X kept
U_Avail:
    LDA items, X
    STA u_t+6
    LDY #3
  @Loop:
    CPY btlcmd_curchar
    BEQ :+
    LDA btl_charcmdconsumetype, Y
    CMP #2
    BNE :+
    TXA
    CMP btl_charcmdconsumeid, Y
    BNE :+
    LDA u_t+6
    BEQ :+
      DEC u_t+6
  : DEY
    BPL @Loop
    LDA u_t+6
    RTS

;;  U_ItemAttack: A = the attack number of item A
U_ItemAttack:
    JSR Record
    LDA u_items, Y
    CMP #$12
    BEQ @Spell
    CMP #$10
    BEQ @Life
    LDA u_itemid
    CMP #I_GIANT
    BCS @Tonic
      SEC
      SBC #<(I_POTION-ATTACK_ITEMS)
      CMP #ATTACK_ITEMS+8       ; (no Phoenix Down in between)
      BCC :+
        SBC #1
    : RTS
  @Tonic:
      SBC #<(I_GIANT-(ATTACK_ITEMS+9))
      RTS
  @Life:
    LDX #18
    BNE :+
  @Spell:
    LDX u_items+2, Y            ; (the GBA's number)
  : DEX
    TXA                         ; white 0-31, black 32-63 -> ours: 4 white, 4 black per level
    AND #3
    STA u_t
    TXA
    AND #$1C
    ASL A
    ORA u_t
    CPX #32
    BCC :+
      ORA #4
  : RTS

;;  U_ItemFx: effects $14 (A = 0) and on, for the one in the btlmag_defender bytes:
;;  MP, HP and MP, more maximum HP, more maximum MP, accuracy.  C set = done
U_ItemFx:
    TAY
    LDA btlmag_defender_ailments
    AND #AIL_DEAD | AIL_STONE
    BEQ :+
      CLC
      RTS
  : LDA btl_defender
    JSR CharIndex
    TYA
    BEQ @MP
    DEY
    BEQ @Both
    DEY
    BEQ @MaxHP
    DEY
    BEQ @MaxMP
      LDA u_defhit
      CLC
      ADC btlmag_effectivity
      BCC :+
        LDA #255
    : STA u_defhit
      SEC
      RTS
  @Both:
    LDA btlmag_defender_hpmax
    STA btlmag_defender_hp
    LDA btlmag_defender_hpmax+1
    STA btlmag_defender_hp+1
  @MP:
    LDA btlmag_effectivity
    CMP #255
    BEQ @AllMP
      CLC
      ADC ch_curmp16, X
      STA ch_curmp16, X
      LDA ch_curmp16+1, X
      ADC #0
      STA ch_curmp16+1, X
      LDA ch_curmp16, X
      CMP ch_maxmp16, X
      LDA ch_curmp16+1, X
      SBC ch_maxmp16+1, X
      BCC @Done
  @AllMP:
    LDA ch_maxmp16, X
    STA ch_curmp16, X
    LDA ch_maxmp16+1, X
    STA ch_curmp16+1, X
  @Done:
    SEC
    RTS
  @MaxHP:
    LDA ch_orighp, X
    ORA ch_orighp+1, X
    BNE :+
      LDA ch_maxhp, X
      STA ch_orighp, X
      LDA ch_maxhp+1, X
      STA ch_orighp+1, X
  : LDA btlmag_effectivity
    JSR AddMaxHP
    LDA ch_maxhp, X
    STA btlmag_defender_hpmax
    LDA ch_maxhp+1, X
    STA btlmag_defender_hpmax+1
    SEC
    RTS
  @MaxMP:
    LDA ch_origmp+1, X
    BMI :+
      LDA ch_maxmp16, X
      STA ch_origmp, X
      LDA ch_maxmp16+1, X
      ORA #$80
      STA ch_origmp+1, X
  : LDA btlmag_effectivity
    JSR AddMaxMP
    SEC
    RTS

;;  U_BattleEnd: the tonics wear off
U_BattleEnd:
    LDX #0
  @Char:
    LDA ch_orighp, X
    ORA ch_orighp+1, X
    BEQ @NoHP
      LDA ch_orighp, X
      STA ch_maxhp, X
      LDA ch_orighp+1, X
      STA ch_maxhp+1, X
      LDA ch_curhp, X
      CMP ch_maxhp, X
      LDA ch_curhp+1, X
      SBC ch_maxhp+1, X
      BCC @NoHP
        LDA ch_maxhp, X
        STA ch_curhp, X
        LDA ch_maxhp+1, X
        STA ch_curhp+1, X
  @NoHP:
    LDA ch_origmp+1, X
    BPL @NoMP
      LDA ch_origmp, X
      STA ch_maxmp16, X
      LDA ch_origmp+1, X
      AND #$7F
      STA ch_maxmp16+1, X
      LDA ch_curmp16, X
      CMP ch_maxmp16, X
      LDA ch_curmp16+1, X
      SBC ch_maxmp16+1, X
      BCC @NoMP
        LDA ch_maxmp16, X
        STA ch_curmp16, X
        LDA ch_maxmp16+1, X
        STA ch_curmp16+1, X
  @NoMP:
    LDA #0
    STA ch_orighp, X
    STA ch_orighp+1, X
    STA ch_origmp, X
    STA ch_origmp+1, X
    TXA
    CLC
    ADC #$40
    TAX
    BCC @Char
    RTS

;;  U_Drops: what the defeated monsters leave goes to the bag, and to u_list (u_count)
U_Drops:
    LDA #0
    STA u_count
    STA u_idx
    STA u_row                   ; 20 bytes per monster
  @Monster:
    LDX u_idx
    LDA bt_ids, X
    CMP #$80
    BCC @Go547
      JMP @Next
  @Go547:
    LDY u_row
    LDA btl_enemystats+en_exp, Y    ; the ones that ran away are worth nothing
    ORA btl_enemystats+en_exp+1, Y
    ORA btl_enemystats+en_gp, Y
    ORA btl_enemystats+en_gp+1, Y
    BNE :+
    LDA btl_battletype          ; (but a boss of Soul of Chaos cannot run, and gives nothing else)
    CMP #4
    BEQ :+
      JMP @Next
  : LDX u_idx
    LDA bt_ids, X               ; defeated: for the bestiary
    LDY soc_btl
    BEQ :+
    CMP #SOC_MONSTERS
    BCS :+
      ORA #$80                  ; (Soul of Chaos: 128 and on)
  : TAY
    LSR A
    LSR A
    LSR A
    TAX
    TYA
    AND #7
    TAY
    LDA @Bit, Y
    ORA bestiary, X
    STA bestiary, X
    LDX u_idx
    LDY bt_ids, X
    LDA soc_btl
    BEQ @Rom
    CPY #SOC_MONSTERS
    BCS @Rom
      LDA #3
      FARJSR U_SocMore
      BEQ @None
      STA u_col
      LDA #2
      FARJSR U_SocMore
      JMP @Roll
  @None:
    JMP @Next
  @Rom:
    TYA
    ASL A
    TAY
    LDA u_drops+1, Y
    BEQ @None
    STA u_col
    LDA u_drops, Y
  @Roll:
    STA u_itemid
    LDA #100
    LDX #0
    JSR Roll
    CMP u_col
    BEQ :+
    BCS @Next
  : LDA u_itemid
    JSR U_BagAdd
    BCS @Next                   ; 99 of it already: nothing is found
    LDX u_count
    LDA u_itemid
    STA u_list, X
    INC u_count
  @Next:
    LDA u_row
    CLC
    ADC #20
    STA u_row
    INC u_idx
    LDA u_idx
    CMP #9
    BEQ :+
      JMP @Monster
  : RTS
  @Bit: .byte 1, 2, 4, 8, 16, 32, 64, 128

;;  U_BeastWits: A = agility, Y = intelligence of monster X
U_BeastWits:
    CPX #$80
    BCC :+
      TXA                       ; Soul of Chaos
      AND #$7F
      TAY
      LDA #0
      FARJSR U_SocMore
      PHA
      LDA #1
      FARJSR U_SocMore
      TAX
      PLA
      TAY
      TXA
      RTS
  : LDY u_enemyint, X
    LDA u_enemyagi, X
    RTS

;;  U_BeastDrop: A = what monster X leaves, Y = the chance in percent (0 = nothing)
U_BeastDrop:
    CPX #$80
    BCC :+
      TXA                       ; Soul of Chaos
      AND #$7F
      TAY
      LDA #3
      FARJSR U_SocMore
      PHA
      LDA #2
      FARJSR U_SocMore
      STA u_itemid
      PLA
      TAY
      LDA u_itemid
      RTS
  : TXA
    ASL A
    TAX
    LDY u_drops+1, X
    LDA u_drops, X
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Gear changes in battle. The turn is not used up.

EQ_CHAR = $03AE                 ; (eq_char of ult_menus)

U_EqSlots:                      ; u_list = what character btlcmd_curchar has on
    LDA btlcmd_curchar
    JSR CharIndex
    STX EQ_CHAR
    LDA #4
    STA u_slot
  : JSR SlotItem
    LDX u_slot
    STA u_list, X
    DEC u_slot
    BPL :-
    LDA #5
    STA u_count
    LDA #1
    STA u_kind
    LDA #3
    STA u_pgmask
    RTS

U_EqGear:                       ; u_list = what can go to slot u_cur
    LDA u_cur
    STA u_slot
    LDA #2
    STA u_kind
    JMP BuildList

;;  entry u_cur goes on.  What spells and tonics have done to the numbers in battle is
;;  kept in u_stats (U_EqAfter puts it on the new numbers).  C set = no room in the bag
U_EqPut:
    LDX EQ_CHAR
    LDA #0
    STA u_stats+6               ; a bit for each: the difference (9 bits) is not below 0
    LDY #btlch_dmg
    LDA (btl_ib_charstat_ptr), Y
    SEC
    SBC ch_dmg, X
    STA u_stats
    ROL u_stats+6
    LDY #btlch_hitrate
    LDA (btl_ib_charstat_ptr), Y
    SEC
    SBC ch_hitrate, X
    STA u_stats+1
    ROL u_stats+6
    LDY #btlch_absorb
    LDA (btl_ib_charstat_ptr), Y
    SEC
    SBC ch_absorb, X
    STA u_stats+2
    ROL u_stats+6
    LDY #btlch_evade
    LDA (btl_ib_charstat_ptr), Y
    SEC
    SBC ch_evade, X
    STA u_stats+3
    ROL u_stats+6
    LDY #btlch_elemresist
    LDA ch_resist, X
    EOR #$FF
    AND (btl_ib_charstat_ptr), Y
    STA u_stats+4
    LDY #btlch_numhitsmult
    LDA (btl_ib_charstat_ptr), Y
    STA u_stats+5
    JMP PutOn

U_EqAfter:
    LDA u_stats+6               ; the four bits to the top: @Add takes one each time
    ASL A
    ASL A
    ASL A
    ASL A
    STA u_stats+6
    LDY #btlch_dmg
    LDA u_stats
    JSR @Add
    LDY #btlch_hitrate
    LDA u_stats+1
    JSR @Add
    LDY #btlch_absorb
    LDA u_stats+2
    JSR @Add
    LDY #btlch_evade
    LDA u_stats+3
    JSR @Add
    LDX EQ_CHAR                 ; the hits that the higher accuracy gave (as BtlMag_SavePlayerDefenderStats)
    LDA ch_hitrate, X
    JSR @By32
    STA u_t
    LDY #btlch_hitrate
    LDA (btl_ib_charstat_ptr), Y
    JSR @By32
    SEC
    SBC u_t
    BCC :+                      ; (never fewer)
      LDY #btlch_numhits
      CLC
      ADC (btl_ib_charstat_ptr), Y
      STA (btl_ib_charstat_ptr), Y
  :
    LDY #btlch_elemresist
    LDA (btl_ib_charstat_ptr), Y
    ORA u_stats+4
    STA (btl_ib_charstat_ptr), Y
    LDY #btlch_numhitsmult
    LDA u_stats+5
    STA (btl_ib_charstat_ptr), Y
    RTS
  @By32:
    LSR A
    LSR A
    LSR A
    LSR A
    LSR A
    RTS
  @Add:                         ; the byte at Y += A (with its sign in u_stats+6), 0-255
    ASL u_stats+6
    BCC @Less
      CLC
      ADC (btl_ib_charstat_ptr), Y
      BCC :+
        LDA #255
    : STA (btl_ib_charstat_ptr), Y
      RTS
  @Less:
      CLC
      ADC (btl_ib_charstat_ptr), Y
      BCS :+
        LDA #0
    : STA (btl_ib_charstat_ptr), Y
      RTS
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_TurnOrder: who acts first in a round (0x79D34): agility + 0-39, up to 255; the
;;  highest first, the party before the monsters if they are equal.  Fills btl_turnorder

SPEED = u_list                  ; 13: 0-3 the party, 4-12 the monsters; done ones are 0 in SPEED+16
U_TurnOrder:
    LDX #0
  @Speed:
    STX u_idx
    LDA #40
    LDX #0
    JSR Roll
    STA u_col
    LDX u_idx
    CPX #4
    BCS @Monster
      TXA
      JSR CharIndex
      CLC
      LDA ch_agil, X
      ADC ch_bonus+1, X
      BPL :+
        LDA #0
    : CMP #100
      BCC @Add
      LDA #99
      BCS @Add
  @Monster:
      LDA btl_enemyIDs-4, X
      BPL :+
        LDA #0                  ; (nobody: last)
        BEQ @Set
    : LDY soc_btl
      BEQ :+
      CMP #SOC_MONSTERS
      BCS :+
        TAY
        LDA #1
        FARJSR U_SocMore
        JMP @Add
    : TAX
      LDA u_enemyagi, X
  @Add:
    CLC
    ADC u_col
    BCC @Set
      LDA #255
  @Set:
    LDX u_idx
    STA SPEED, X
    LDA #1
    STA SPEED+16, X
    INX
    CPX #13
    BNE @Speed

    LDY #0
  @Turn:
    LDX #0
    LDA #$FF
    STA u_idx
  @Find:
    LDA SPEED+16, X
    BEQ @Not
    LDA u_idx
    BMI @Take                   ; the first one that is left
    LDA u_col
    CMP SPEED, X
    BCS @Not
  @Take:
      LDA SPEED, X
      STA u_col
      STX u_idx
  @Not:
    INX
    CPX #13
    BNE @Find
    LDX u_idx
    LDA #0
    STA SPEED+16, X
    TXA
    CMP #4
    BCS :+
      ORA #$80
      BNE :++
  : SBC #4                      ; (C is set)
  : STA btl_turnorder, Y
    INY
    CPY #13
    BNE @Turn
    RTS

;;  U_AutoName: another name of the GBA's list for the character at char_index of the new
;;  game (one that nobody of the party has)
U_AutoName:
    LDA btl_rngstate            ; (once: added for every try, it could go round in a circle for ever)
    CLC
    ADC framecounter
    STA btl_rngstate
  @Try:
    LDA #NNAMES
    LDX #0
    JSR Roll
    ASL A
    ASL A
    TAX
    LDY #48
  @Same:
    LDA u_names, X
    CMP ptygen_name, Y
    BNE :+
    LDA u_names+1, X
    CMP ptygen_name+1, Y
    BNE :+
    LDA u_names+2, X
    CMP ptygen_name+2, Y
    BNE :+
    LDA u_names+3, X
    CMP ptygen_name+3, Y
    BEQ @Try
  : TYA
    SEC
    SBC #16
    TAY
    BCS @Same
    LDY char_index
    LDA u_names, X
    STA ptygen_name, Y
    LDA u_names+1, X
    STA ptygen_name+1, Y
    LDA u_names+2, X
    STA ptygen_name+2, Y
    LDA u_names+3, X
    STA ptygen_name+3, Y
    RTS

;;  U_Forget: the spell at place X (of ch_spells) is gone; the others of its level move up
U_Forget:
    TXA
    AND #3
    TAY
  @Move:
    CPY #2
    BCS @Last
    LDA ch_spells+1, X
    STA ch_spells, X
    INX
    INY
    BNE @Move
  @Last:
    LDA #0
    STA ch_spells, X
    RTS

;;  U_DlgAsk: a question is on the screen: only A (yes) and B (no) count.  After a no the dialogue that would follow does not
.export U_DlgAsk
U_DlgAsk:
    LDA soc_ask
    BEQ @Exit
    LDA joy
    AND #$F0
    STA joy
    LDA joy_b
    BNE @No
    LDA joy_a                   ; yes: what follows is no question any more
    BEQ @Exit
    LDA dlg_state
    BNE @Exit                   ; (only the next page of it)
      STA soc_ask
      LDA u_ride
      BPL @Exit
        LDA #1                  ; into the barrel: the way of its square
        STA u_ride
        LDA #TP_TELE_NORM
        STA tileprop
        LDA #32                 ; (TELE_BARREL)
        STA tileprop+1
    RTS
  @No:
      STA joy_a
      LDA #0
      STA joy_b                 ; (or the next question would have its answer already)
      STA dlg_nextf
      STA u_ride
      LDA #2
      STA soc_ask
  @Exit:
    RTS
