;;  FF1 Ultimate: the rules of Dawn of Souls.
;;
;;    Called with FARJSR. The numbers come from the user's GBA ROM at build
;;  time (tools/dos_data.py -> src/gba/); the addresses in the comments are the
;;  routines of the GBA game (file offsets) that the code follows.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "text.inc"

.import U_NewRecords
.export Roll, U_Recalc, U_LevelUp, U_CheckLevel, U_NextExp, U_NewGame, U_Convert, U_BagAdd
.export U_NewAilment, U_RoundAil, EffInt, EffAgi
.export U_Ring, U_PhysSetup, U_PhysHits, U_SpellHit, U_SpellDamage, U_SpellHeal, U_EnemyInit
.export U_SpellOK, U_CanCast, U_PayMP, U_ItemSpell, U_DrawBattleList, U_BattleMagicList
.export U_CombatBoxSide, U_Dec3, U_Twentieth, U_MenuHeal, u_mpcost, u_armtype

.import U_SocMore
.import BattleRNG_L, ItemName, SpellName, FarJsr
.import U_Avail, GetStats, Preview
.import BattleDraw_AddBlockToBuffer, DrawBattleBoxAndText, BattleDrawMessageBuffer, GetBattleMessagePtr

.segment "BANK_10"

u_wep:      .incbin "gba/weapons.bin"               ; 8 bytes: hit, damage, crit, spell, element, category
u_arm:      .incbin "gba/armor.bin"             ; 4 planes: weight, defense, resist, spell
NARM        = 70
u_bonus:    .incbin "gba/bonus.bin"             ; 6 planes: number, evade, str, agi, int, vit
NBONUS      = (* - u_bonus) / 6
u_oldid:    .incbin "gba/idmap.bin"             ; the number of each item of the original
u_chest:    .incbin "gba/chests.bin"
u_drops:    .incbin "gba/drops.bin"
u_enemyagi: .incbin "gba/enemyagi.bin"
u_names:    .incbin "gba/autonames.bin"         ; 4 letters each
.export u_enemyagi, u_enemyint, u_names
u_items:    .incbin "gba/items.bin"             ; 4 bytes: kind, where, power (2)
; 4 bytes: evade penalty, defense, resist, spell
u_exp:      .incbin "gba/exp.bin"
u_growth:   .incbin "gba/growth.bin"
u_clsacc:   .incbin "gba/clsacc.bin"
u_clsmdef:  .incbin "gba/clsmdef.bin"
u_magiclv:  .incbin "gba/magiclv.bin"
u_start:    .incbin "gba/start.bin"
u_mpcost:   .incbin "gba/mpcost.bin"
u_enemyint: .incbin "gba/enemyint.bin"
u_magic:    .incbin "gba/magic.bin", 0, $200        ; the 64 spells
u_mark:     .byte $46,$46,$31,4                     ; "FF1", format 4

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Dice and arithmetic

;;  Sleep and paralysis end as in Dawn of Souls (0x71A3C, called once at the end of every round, for
;;  the party and the monsters alike): asleep: awake if the maximum HP is above a number of 0-80;
;;  paralysed: 1 in 4.  A fighter who got an ailment in this round (by a hit or a spell: 0x716EC
;;  sets byte 52 of the fighter) is left out once.

;;  U_NewAilment: btl_defender has just got an ailment
U_NewAilment:
    LDA btl_defender
    BMI :+
      CLC
      ADC #4
      BNE :++
  : AND #$03
  : TAX
    LDA #1
    STA u_newail, X
    RTS

;;  U_RoundAil: fighter X (0-12) at the end of the round; u_t = its ailments, u_t+1 = its maximum HP.
;;  A = the ailment that ends (AIL_SLEEP or AIL_STUN), or 0
U_RoundAil:
    LDA u_newail, X
    BEQ :+
      LDA #0
      STA u_newail, X
      RTS
  : LDA u_t
    AND #AIL_SLEEP
    BEQ @Stun
      LDA #81
      LDX #0
      JSR Roll
      CMP u_t+1
      LDA #0
      SBC u_t+2
      BCS @No                   ; (the number is not below the maximum HP)
      LDA #AIL_SLEEP
      RTS
  @Stun:
    LDA u_t
    AND #AIL_STUN
    BEQ @No
      LDA #100
      LDX #0
      JSR Roll
      CMP #25
      BCS @No
      LDA #AIL_STUN
      RTS
  @No:
    LDA #0
    RTS

;;  Roll: a number between 0 and XA-1 in XA (0 if XA is 0). Y is used up.
;;  Every random number of the new rules comes from here.
Roll:
    STA u_rn
    STX u_rn+1
    JSR BattleRNG_L
    STA u_rr
    LDA #0
    STA u_rv
    STA u_rv+1
    STA u_rv+2
    LDY #8
  @Bit:
    ASL u_rv
    ROL u_rv+1
    ROL u_rv+2
    ASL u_rr
    BCC :+
      CLC
      LDA u_rv
      ADC u_rn
      STA u_rv
      LDA u_rv+1
      ADC u_rn+1
      STA u_rv+1
      BCC :+
      INC u_rv+2
  : DEY
    BNE @Bit
    LDA u_rv+1          ; (random byte * XA) / 256
    LDX u_rv+2
    RTS

;;  Mul: u_mc (2 bytes) = u_ma * u_mb. X, Y kept
Mul:
    TXA
    PHA
    LDA #0
    STA u_mc
    LDX #8
  @Bit:
    LSR u_mb
    BCC :+
      CLC
      ADC u_ma
  : ROR A
    ROR u_mc
    DEX
    BNE @Bit
    STA u_mc+1
    PLA
    TAX
    RTS

;;  Div16: u_mc (2 bytes) / u_ma -> u_mc, remainder in A. Y kept
Div16:
    LDX #16
    LDA #0
  @Bit:
    ASL u_mc
    ROL u_mc+1
    ROL A
    CMP u_ma
    BCC :+
      SBC u_ma
      INC u_mc
  : DEX
    BNE @Bit
    RTS

;;  U_Twentieth: XA = XA / 20 (poison, regeneration)
U_Twentieth:
    STA u_mc
    STX u_mc+1
    LDA #20
    STA u_ma
    JSR Div16
    LDA u_mc
    LDX u_mc+1
    RTS

;;  U_Dec3: the number XA (0-999) as 3 tiles in u_dig, spaces in front
U_Dec3:
    STA u_mc
    STX u_mc+1
    LDA #10
    STA u_ma
    LDY #2
  @Digit:
    JSR Div16
    ORA #$80
    STA u_dig, Y
    DEY
    BPL @Digit
    LDY #0
  @Trim:
    LDA u_dig, Y
    CMP #$80
    BNE :+
      LDA #$FF
      STA u_dig, Y
      INY
      CPY #2
      BNE @Trim
  : RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Characters.  X = character index (00,40,80,C0) in all of these

;;  far_ptr = data of weapon A (1-based).  X kept
WepPtr:
    SEC
    SBC #1
    STA far_ptr
    LDA #0
    ASL far_ptr
    ASL far_ptr
    ASL far_ptr
    ROL A
    STA far_ptr+1
    CLC
    LDA far_ptr
    ADC #<u_wep
    STA far_ptr
    LDA far_ptr+1
    ADC #>u_wep
    STA far_ptr+1
    RTS

;;  U_Recalc: attack, accuracy, defense, evade and resistance from the base
;;  stats and the gear in use  (0x1591C, 0x159B4, 0x15ACC, 0x15F44)
U_Recalc:
    STX u_char
    JSR GearBonus
    LDA #0
    STA u_t         ; defense
    STA u_t+1       ; evade penalty
    STA u_t+2       ; resistance
    LDA #4
    STA u_t+3
  @Armor:
    LDA ch_armor, X
    AND #$7F
    BEQ @NoPiece
      TAY
      CLC
      LDA u_t
      ADC u_arm+NARM-1, Y
      STA u_t
      CLC
      LDA u_t+1
      ADC u_arm-1, Y
      STA u_t+1
      LDA u_t+2
      ORA u_arm+2*NARM-1, Y
      STA u_t+2
  @NoPiece:
    INX
    DEC u_t+3
    BNE @Armor
    LDX u_char
    LDA u_t+2
    STA ch_resist, X

    LDA ch_class, X             ; Black Belts and Masters: a bonus for empty slots
    CMP #CLS_BB
    BEQ @BlackBelt
    CMP #CLS_MA
    BNE @DefDone
      LDA ch_armor, X
      BNE @HeadHands
      JSR EffVit
      LSR A
      JMP @BodyBonus
  @BlackBelt:
    LDA ch_armor, X
    BNE @HeadHands
      JSR EffVit
      LSR A
      LSR A
      STA u_t+3
      LSR A
      CLC
      ADC u_t+3
  @BodyBonus:
    CLC
    ADC u_t
    STA u_t
  @HeadHands:
    LDA ch_armor+2, X
    JSR @EighthIfEmpty
    LDA ch_armor+3, X
    JSR @EighthIfEmpty
  @DefDone:
    LDA u_t
    STA ch_absorb, X

    JSR EffAgi                  ; evade = base + agility - weight of the armor
    CLC
    ADC ch_baseevade, X
    STA u_t
    LDA #0
    ADC #0
    STA u_t+3
    SEC
    LDA u_t
    SBC u_t+1
    STA u_t
    LDA u_t+3
    SBC #0
    STA u_t+3
    CLC                         ;  + what the gear adds
    LDA u_t+4
    ADC u_t
    STA u_t
    LDA u_t+6
    ADC u_t+3
    LDY u_t
    CMP #0
    BPL :+
      LDY #0                    ; below 0
      LDA #0
  : BEQ :+
      LDY #255                  ; above 255
  : TYA
    STA ch_evade, X

    JSR EffStr
    LSR A
    STA u_t
    LDA #0
    STA u_t+1                   ; the weapon's accuracy
    LDA ch_weapons, X
    AND #$7F
    BEQ @Unarmed
      JSR WepPtr
      LDY #0
      LDA (far_ptr), Y
      STA u_t+1
      INY
      LDA (far_ptr), Y
      CLC
      ADC u_t
      STA u_t
      LDA ch_class, X           ; Black Belts, Black Mages and their promotions: +1
      SEC
  @Mod3:
      SBC #3
      BCS @Mod3
      CMP #<(2-3)
      BNE @AtkDone
      INC u_t
      BNE @AtkDone
  @Unarmed:
    LDA ch_class, X
    CMP #CLS_MA
    BEQ @Master
    CMP #CLS_BB
    BNE @AtkDone
      JSR EffVit             ; 3/4 of the vitality
      LSR A
      LSR A
      STA u_t+3
      JSR EffVit
      SEC
      SBC u_t+3
      JMP @AddFist
  @Master:
    JSR EffVit
  @AddFist:
    CLC
    ADC u_t
    STA u_t
  @AtkDone:
    LDA u_t
    STA ch_dmg, X

    JSR EffAgi
    CLC
    ADC ch_basehit, X
    BCS @HitMax
    ADC u_t+1
    BCC :+
  @HitMax:
      LDA #255
  : STA ch_hitrate, X
    RTS

  @EighthIfEmpty:
    BNE :+
      JSR EffVit
      LSR A
      LSR A
      LSR A
      CLC
      ADC u_t
      STA u_t
  : RTS

;;  a stat of character X with what the gear adds, 0-99
EffStr:
    LDA ch_str, X
    CLC
    ADC ch_bonus, X
    JMP Eff
EffAgi:
    LDA ch_agil, X
    CLC
    ADC ch_bonus+1, X
    JMP Eff
EffInt:
    LDA ch_int, X
    CLC
    ADC ch_bonus+2, X
    JMP Eff
EffVit:
    LDA ch_vit, X
    CLC
    ADC ch_bonus+3, X
Eff:                            ; (a bonus is never below 0: over 127 is much, not little)
    CMP #100
    BCC :+
      LDA #99
  : CMP #0
    RTS

;;  ch_bonus and u_t+4, u_t+6 (evade) = the sum of the gear of character X.  X kept
GearBonus:
    LDA #0
    STA ch_bonus, X
    STA ch_bonus+1, X
    STA ch_bonus+2, X
    STA ch_bonus+3, X
    STA u_t+4
    STA u_t+6
    LDA ch_weapons, X
    AND #$7F
    BEQ :+
      CLC
      ADC #TCITYPE_WEPSTART-1
      JSR @Add
  : LDY #0
  @Armor:
    STY u_t+5
    TYA
    CLC
    ADC u_char
    TAX
    LDA ch_armor, X
    LDX u_char
    AND #$7F
    BEQ :+
      CLC
      ADC #TCITYPE_ARMSTART-1
      JSR @Add
  : LDY u_t+5
    INY
    CPY #4
    BNE @Armor
    RTS

  @Add:
    LDY #NBONUS-1
  : CMP u_bonus, Y
    BEQ :+
    DEY
    BPL :-
    RTS
  : CMP #TCITYPE_ARMSTART
    BCS :+
      LDA u_bonus+NBONUS, Y     ; (signed for a weapon)
      BPL :+
        DEC u_t+6
  : CLC
    LDA u_t+4
    ADC u_bonus+NBONUS, Y
    STA u_t+4
    BCC :+
      INC u_t+6
  : CLC
    LDA ch_bonus, X
    ADC u_bonus+2*NBONUS, Y
    STA ch_bonus, X
    CLC
    LDA ch_bonus+1, X
    ADC u_bonus+3*NBONUS, Y
    STA ch_bonus+1, X
    CLC
    LDA ch_bonus+2, X
    ADC u_bonus+4*NBONUS, Y
    STA ch_bonus+2, X
    CLC
    LDA ch_bonus+3, X
    ADC u_bonus+5*NBONUS, Y
    STA ch_bonus+3, X
    RTS

;;  base class (0-5) of character X in A
BaseClass:
    LDA ch_class, X
    CMP #6
    BCC :+
      SBC #6
  : RTS

;;  C set if the character has a class without MP: Fighter, Thief, Black Belt, Master
NoMagicClass:
    LDA ch_class, X
    CMP #CLS_MA
    BEQ @None
    CMP #CLS_RM
    BCC @None
    CLC
    RTS
  @None:
    SEC
    RTS

;;  U_LevelUp  (0x72358, 0x6A190).  u_gains = the five stats that went up
U_LevelUp:
    STX u_char
    JSR GrowthPtr
    LDY ch_level, X
    LDA (far_ptr), Y
    STA u_t+4                   ; bit 0 HP, 1 MP, 2-6 stats: the sure gains

    JSR @Lucky                  ; HP: vitality/4 + 1, and 20-25 more
    LDA #0
    BCC :+
      LDA #6
      LDX #0
      JSR Roll
      CLC
      ADC #20
  : LDX u_char
    STA u_t+5
    LDA ch_vit, X
    LSR A
    LSR A
    SEC
    ADC u_t+5
    JSR AddMaxHP

    JSR @Lucky                  ; MP: intelligence/4 + 1, and 10-12 more
    LDA #0
    ROL A
    STA u_t+6
    LDX u_char
    JSR NoMagicClass
    BCS @Stats
      LDA u_t+6
      BEQ :+
        LDA #3
        LDX #0
        JSR Roll
        CLC
        ADC #10
    : LDX u_char
      STA u_t+5
      LDA ch_int, X
      LSR A
      LSR A
      SEC
      ADC u_t+5
      JSR AddMaxMP

  @Stats:
    LDA #0
    STA u_idx
  @StatLoop:
    JSR @Lucky
    LDA #0
    BCC @Store
      LDA u_char
      ADC u_idx
      SEC
      SBC #1                    ; (C was set)
      TAX
      LDA ch_str, X
      CMP #99
      LDA #0
      BCS @Store
        INC ch_str, X
        LDA #1
  @Store:
    LDX u_idx
    STA u_gains, X
    INC u_idx
    LDA u_idx
    CMP #5
    BNE @StatLoop

    LDX u_char
    LDY ch_class, X
    LDA ch_basehit, X
    CLC
    ADC u_clsacc, Y
    JSR @Cap
    STA ch_basehit, X
    LDA ch_magdef, X
    CLC
    ADC u_clsmdef, Y
    JSR @Cap
    STA ch_magdef, X
    LDA ch_baseevade, X
    CLC
    ADC u_gains+1
    JSR @Cap
    STA ch_baseevade, X
    INC ch_level, X
    JMP U_Recalc

  @Cap:
    BCC :+
      LDA #255
  : RTS

  @Lucky:                       ; C = the next bit of the growth byte; if clear, 1 in 7
    LSR u_t+4
    BCS :+
      LDA #7
      LDX #0
      JSR Roll
      CMP #1                    ; C clear only for a 0
      BCS @No
      SEC
  : RTS
  @No:
    CLC
    RTS

;;  far_ptr = growth bytes of the class of X
GrowthPtr:
    JSR BaseClass
    TAY
    LDA @Lo, Y
    STA far_ptr
    LDA @Hi, Y
    STA far_ptr+1
    RTS
  @Lo: .byte <u_growth, <(u_growth+98), <(u_growth+98*2), <(u_growth+98*3), <(u_growth+98*4), <(u_growth+98*5)
  @Hi: .byte >u_growth, >(u_growth+98), >(u_growth+98*2), >(u_growth+98*3), >(u_growth+98*4), >(u_growth+98*5)

;;  add A to the maximum HP / MP, up to 999
AddMaxHP:
    CLC
    ADC ch_maxhp, X
    STA ch_maxhp, X
    BCC :+
      INC ch_maxhp+1, X
  : LDA ch_maxhp, X
    CMP #<1000
    LDA ch_maxhp+1, X
    SBC #>1000
    BCC :+
      LDA #<999
      STA ch_maxhp, X
      LDA #>999
      STA ch_maxhp+1, X
  : RTS

AddMaxMP:
    CLC
    ADC ch_maxmp16, X
    STA ch_maxmp16, X
    BCC :+
      INC ch_maxmp16+1, X
  : LDA ch_maxmp16, X
    CMP #<1000
    LDA ch_maxmp16+1, X
    SBC #>1000
    BCC :+
      LDA #<999
      STA ch_maxmp16, X
      LDA #>999
      STA ch_maxmp16+1, X
  : RTS

;;  U_NextExp: u_next = the EXP that ends the level of X; ch_exptonext is set.
;;  At level 99: C set, and 0 to go.
U_NextExp:
    LDA ch_level, X
    CMP #98
    BCC :+
      LDA #0
      STA ch_exptonext, X
      STA ch_exptonext+1, X
      SEC
      RTS
  : JSR ExpAt
    SEC
    LDA u_next
    SBC ch_exp, X
    STA ch_exptonext, X
    LDA u_next+1
    SBC ch_exp+1, X
    STA ch_exptonext+1, X
    CLC
    RTS

;;  u_next = u_exp[A]
ExpAt:
    STA far_ptr
    TAY
    LDA #0
    STA far_ptr+1
    ASL far_ptr                 ; *3
    ROL far_ptr+1
    TYA
    CLC
    ADC far_ptr
    STA far_ptr
    BCC :+
      INC far_ptr+1
      CLC
  : LDA far_ptr
    ADC #<u_exp
    STA far_ptr
    LDA far_ptr+1
    ADC #>u_exp
    STA far_ptr+1
    LDY #2
  : LDA (far_ptr), Y
    STA u_next, Y
    DEY
    BPL :-
    RTS

;;  U_CheckLevel: C set if X has the EXP for another level
U_CheckLevel:
    JSR U_NextExp
    BCS @No
    LDA ch_exp, X
    CMP u_next
    LDA ch_exp+1, X
    SBC u_next+1
    LDA ch_exp+2, X
    SBC u_next+2
    RTS
  @No:
    CLC
    RTS

;;  U_BagAdd: one more of item A in the bag; C set if there are 99 already.  X, Y kept
U_BagAdd:
    STX u_keep
    TAX
    LDA items, X
    CMP #99
    BCS :+
      INC items, X
  : LDX u_keep
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  New game: the start of each class (0x4E580), an empty bag

U_NewGame:
    LDA #<500                   ; gil, as on the GBA
    STA gold
    LDA #>500
    STA gold+1
    JSR ClearBag
    LDX #0
  @Char:
    STX u_char
    JSR StartPtr
    LDY #0
    LDA (far_ptr), Y
    STA ch_curhp, X
    STA ch_maxhp, X
    INY
    LDA (far_ptr), Y
    STA ch_curhp+1, X
    STA ch_maxhp+1, X
    INY
    LDA (far_ptr), Y
    STA ch_curmp16, X
    STA ch_maxmp16, X
    INY
    LDA (far_ptr), Y
    STA ch_curmp16+1, X
    STA ch_maxmp16+1, X
    INY
  @Stat:                        ; 5 stats
    LDA (far_ptr), Y
    STA ch_str, X
    INX
    INY
    CPY #9
    BNE @Stat
    LDX u_char
    LDA (far_ptr), Y
    STA ch_basehit, X
    INY
    LDA (far_ptr), Y
    STA ch_baseevade, X
    INY
    LDA (far_ptr), Y
    STA ch_magdef, X
    INY
    LDA (far_ptr), Y
    ORA #$80
    STA ch_weapons, X
    INY
    LDA (far_ptr), Y
    ORA #$80
    STA ch_armor, X
    JSR U_Recalc
    JSR U_NextExp
    TXA
    CLC
    ADC #$40
    TAX
    BCC @Char
    ; <- flow into

SetMark:
    LDX #3
  : LDA u_mark, X
    STA save_mark, X
    DEX
    BPL :-
    FARJSR U_NewRecords
    RTS

ClearBag:
    LDX #I_POTION
    LDA #0
  : STA items, X
    INX
    CPX #<(unsram+$100-items)
    BNE :-
    RTS

;;  far_ptr = start data of the class of X
StartPtr:
    JSR BaseClass
    ASL A
    ASL A
    ASL A
    ASL A
    CLC
    ADC #<u_start
    STA far_ptr
    LDA #0
    ADC #>u_start
    STA far_ptr+1
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_Convert: a save of the original game, just copied to unsram, gets the new
;;  format. Level, stats, spells and the gear in use stay; the other gear goes
;;  to the bag; the spell charges become MP.

U_Convert:
    LDX #3
  : LDA save_mark, X
    CMP u_mark, X
    BNE @Old
    DEX
    BPL :-
    RTS
  @Old:
    LDA save_mark               ; a save of the first builds: only the numbers changed
    CMP u_mark
    BNE @NES
    LDA save_mark+2
    CMP u_mark+2
    BNE @NES
    LDA save_mark+3
    CMP #3                      ; (builds 4 to 28: nothing of the puzzle yet)
    BEQ SetMark
    CMP #2
    BNE @NES
      JSR @Numbers
      LDX #0
    @Worn:
      STX u_char
      LDY #4
    : LDA ch_armor, X
      AND #$7F
      BEQ :+
        JSR @NewArmor
        ORA #$80
        STA ch_armor, X
    : INX
      DEY
      BNE :--
      LDX u_char
      JSR U_Recalc
      TXA
      CLC
      ADC #$40
      TAX
      BCC @Worn
      JMP SetMark
  @NES:
    LDA #0
    LDX #$1C
  : STA items, X
    INX
    CPX #<(unsram+$100-items)
    BNE :-
    JSR @Numbers
    LDX #0
  @Char:
    STX u_char
    JSR @Gear
    JSR StartPtr

    LDY #5                      ; evade: the start of the class + the agility gained
    SEC
    LDA ch_agil, X
    SBC (far_ptr), Y
    BCS :+
      LDA #0
  : LDY #10
    CLC
    ADC (far_ptr), Y
    STA ch_baseevade, X
    LDY #9                      ; accuracy and magic defense: start + gain per level
    LDA (far_ptr), Y
    STA u_t
    LDY ch_class, X
    LDA u_clsacc, Y
    JSR @PerLevel
    STA ch_basehit, X
    LDY #11
    LDA (far_ptr), Y
    STA u_t
    LDY ch_class, X
    LDA u_clsmdef, Y
    JSR @PerLevel
    STA ch_magdef, X

    JSR @MP
    JSR @Exp
    JSR U_Recalc
    TXA
    CLC
    ADC #$40
    TAX
    BCC @Char
    JMP SetMark

  @NewArmor:                    ; A = the new number of armor A (1-40).  X, Y kept
    STY u_keep
    TAY
    LDA u_oldid+$43, Y
    SEC
    SBC #TCITYPE_ARMSTART-1
    LDY u_keep
    RTS

  @Numbers:                     ; the counts of the items go to their new places
    LDX #$6B
  : LDA items, X
    STA u_list-$16, X
    LDA #0
    STA items, X
    DEX
    CPX #$16
    BCS :-
    LDX #$6B
  : LDY u_oldid, X
    LDA u_list-$16, X
    STA items, Y
    DEX
    CPX #$16
    BCS :-
    RTS

  @PerLevel:                    ; A * levels gained + u_t, up to 255
    STA u_ma
    LDA ch_level, X
    STA u_mb
    JSR Mul
    LDA u_mc+1
    BNE @Full
    LDA u_mc
    CLC
    ADC u_t
    BCC :+
  @Full:
      LDA #255
  : RTS

  @Gear:
    LDY #0
  : LDA ch_weapons, X           ; the 4 weapons and 4 armors to scratch memory
    STA u_t, Y
    LDA #0
    STA ch_weapons, X
    INX
    INY
    CPY #8
    BNE :-
    LDY #0
  @Item:
    LDX u_char
    LDA u_t, Y
    AND #$7F
    BEQ @NextItem
    CMP #41
    BCS @NextItem
    STA u_idx
    CPY #4
    BCS @IsArmor
      LDA u_t, Y
      BPL @WepBag
      LDA ch_weapons, X
      BNE @WepBag
        LDA u_t, Y
        STA ch_weapons, X
        BNE @NextItem
    @WepBag:
      LDA u_idx
      CLC
      ADC #TCITYPE_WEPSTART-1
      JSR U_BagAdd
      JMP @NextItem
  @IsArmor:
    LDA u_idx
    JSR @NewArmor
    STA u_idx
    LDA u_t, Y
    BPL @ArmBag
      LDX u_idx
      LDA u_armtype-1, X
      CLC
      ADC u_char
      TAX
      LDA ch_armor, X
      BNE @ArmBag
        LDA u_idx
        ORA #$80
        STA ch_armor, X
        BNE @NextItem
  @ArmBag:
    LDA u_idx
    CLC
    ADC #TCITYPE_ARMSTART-1
    JSR U_BagAdd
  @NextItem:
    INY
    CPY #8
    BNE @Item
    LDX u_char
    RTS

  @MP:                          ; what the class would have gained on average
    LDA #0
    LDY #8
  : ORA ch_magicdata+$28, X     ; (the original's maximum charges)
    INX
    DEY
    BNE :-
    STA u_t+1
    LDX u_char
    LDY #$20
    LDA #0
  : STA ch_magicdata+$20, X
    INX
    DEY
    BNE :-
    LDX u_char
    JSR NoMagicClass
    BCS @MPDone
    LDY #2                      ; the start of the class
    LDA (far_ptr), Y
    STA ch_maxmp16, X
    LDY #6
    LDA (far_ptr), Y            ; a quarter of the average intelligence, + 1
    CLC
    ADC ch_int, X
    LSR A
    LSR A
    LSR A
    CLC
    ADC #1
    STA u_t+2
    LDA #0
    STA u_t+3
    LDA ch_class, X
    CMP #CLS_KN
    BEQ @Late
    CMP #CLS_NJ
    BNE @Levels
  @Late:                        ; Knights and Ninjas: since the class change
    LDA u_t+1
    BEQ @MPDone
    LDA ch_level, X
    LSR A
    CMP #19
    BCC :+
      LDA #19
  : STA u_t+3
  @Levels:
    LDA far_ptr
    PHA
    LDA far_ptr+1
    PHA
    JSR GrowthPtr
  @LevelLoop:
    LDA u_t+3
    CMP ch_level, X
    BCS @LevelsDone
    TAY
    LDA (far_ptr), Y
    AND #2
    BEQ :+
      LDA #10
  : SEC
    ADC u_t+2
    JSR AddMaxMP
    INC u_t+3
    BNE @LevelLoop
  @LevelsDone:
    PLA
    STA far_ptr+1
    PLA
    STA far_ptr
    LDA ch_maxmp16, X
    STA ch_curmp16, X
    LDA ch_maxmp16+1, X
    STA ch_curmp16+1, X
  @MPDone:
    RTS

  @Exp:                         ; keep the EXP inside the level the character has
    LDA ch_level, X
    BEQ @Top
    SEC
    SBC #1
    JSR ExpAt                   ; where this level starts
    LDA ch_exp, X
    CMP u_next
    LDA ch_exp+1, X
    SBC u_next+1
    LDA ch_exp+2, X
    SBC u_next+2
    BCS @Top
      LDA u_next
      STA ch_exp, X
      LDA u_next+1
      STA ch_exp+1, X
      LDA u_next+2
      STA ch_exp+2, X
  @Top:
    JSR U_CheckLevel
    BCC @ExpDone
      LDA u_next                ; one short of the next level
      SBC #1
      STA ch_exp, X
      LDA u_next+1
      SBC #0
      STA ch_exp+1, X
      LDA u_next+2
      SBC #0
      STA ch_exp+2, X
      JSR U_NextExp
  @ExpDone:
    RTS

u_armtype:                      ; body armor, shield, helmet, gloves
    .res 27, 0
    .res 14, 1
    .res 16, 2
    .res 13, 3

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Magic points and levels

;;  U_SpellOK: C set if character X has the level for spell A (0-63).  X kept
U_SpellOK:
    LSR A
    LSR A
    LSR A
    STA u_t+7
    LDA ch_class, X
    ASL A
    ASL A
    ASL A
    ORA u_t+7
    TAY
    LDA u_magiclv, Y
    STA u_ma                    ; (the level it takes)
    LDA ch_level, X
    CLC
    ADC #1
    CMP u_ma
    RTS

;;  U_CanCast: C set if character X can cast spell A now (level and MP)
U_CanCast:
    PHA
    JSR U_SpellOK
    PLA
    BCC @No
    TAY
    LDA ch_curmp16+1, X
    BNE :+                      ; (C is set)
    LDA ch_curmp16, X
    CMP u_mpcost, Y
  : RTS
  @No:
    CLC
    RTS

;;  U_PayMP: take the MP of spell A from character X.  X kept
U_PayMP:
    TAY
    SEC
    LDA ch_curmp16, X
    SBC u_mpcost, Y
    STA ch_curmp16, X
    LDA ch_curmp16+1, X
    SBC #0
    STA ch_curmp16+1, X
    BCS :+
      LDA #0
      STA ch_curmp16, X
      STA ch_curmp16+1, X
  : RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Physical attacks  (0x7B18C)

;;  U_PhysSetup: u_hit, u_atk, u_crit and u_hits from the btl_attacker_ and
;;  btl_defender_ values
U_PhysSetup:
    LDA btl_attacker
    JSR Fighter
    LDA #0
    STA u_hit+1
    TAY
    LDA btl_attacker_strength   ; the attack, with what spells add
    CLC
    ADC bon_atk, X
    STA u_atk
    STA u_full
    BCC :+
      INY
  : STY u_atk+1
    STY u_full+1
    LDA btl_attacker            ; the hits of a character follow the accuracy: /32 + 1, two times as many without a
    BPL @HitsDone               ;  weapon (Monk, Master: btl_attacker_numhits says so)
      LDA btl_attacker_hitrate
      CLC
      ADC bon_acc, X
      ROR A
      LDY #4
    : LSR A
      DEY
      BNE :-
      STA u_t
      INC u_t
      LDA btl_attacker_hitrate
      LDY #5
    : LSR A
      DEY
      BNE :-
      CMP btl_attacker_numhits
      BCS @HitsDone             ; (never)
      ADC #1
      CMP btl_attacker_numhits
      BEQ :+
        ASL u_t
    : LDA u_t
      STA btl_attacker_numhits
  @HitsDone:
    LDA #205
    STA u_hit
    LDA btl_attacker_ailments
    AND #AIL_DARK
    BEQ :+
      LDA #205-40
      STA u_hit
  : LDA btl_defender_ailments
    AND #AIL_DARK
    BEQ :+
      JSR @HitUp
  : LDA btl_attacker_element
    AND btl_defender_elemweakness
    BNE @Weak
    LDA btl_attacker_category
    AND btl_defender_category
    BEQ @NotWeak
  @Weak:
      JSR @HitUp
      LDA u_atk
      CLC
      ADC #4
      STA u_atk
      BCC @NotWeak
        INC u_atk+1
  @NotWeak:
    LDA btl_defender_ailments
    AND #AIL_STUN | AIL_SLEEP
    BEQ @Awake
      LDA u_atk+1               ; asleep or paralysed: attack + 1/4, no evade
      LSR A
      LDA u_atk
      ROR A
      LSR A
      CLC
      ADC u_atk
      STA u_atk
      BCC @HitDone
        INC u_atk+1
        BCS @HitDone
  @Awake:
    LDA u_hit
    CLC
    ADC btl_attacker_hitrate
    BCC :+
      INC u_hit+1
      CLC
  : ADC bon_acc, X
    BCC :+
      INC u_hit+1
  : SEC
    SBC btl_defender_evade
    BCS :+
      DEC u_hit+1
  : STA u_hit
    LDA btl_defender
    JSR Fighter
    SEC
    LDA u_hit
    SBC bon_eva, X
    STA u_hit
    LDA u_hit+1
    SBC bon_neg, X
    STA u_hit+1
    BMI @Least
  @HitDone:
    LDA u_hit
    ORA u_hit+1
    BNE @HitOK
  @Least:
      LDA #0
      STA u_hit+1
      LDA #1
      STA u_hit
  @HitOK:
    LDA btl_attacker_critrate   ; not more than the chance to hit
    LDY u_hit+1
    BNE :+
    CMP u_hit
    BCC :+
      LDA u_hit
  : STA u_crit

    LDA btl_attacker_numhits
    STA u_ma
    LDA btl_attacker_numhitsmult
    STA u_mb
    JSR Mul
    LDA u_mc
    BNE :+
      LDA #1
  : CMP #100
    BCC :+
      LDA #99
  : STA u_hits
    RTS

  @HitUp:
    LDA u_hit
    CLC
    ADC #40
    STA u_hit
    BCC :+
      INC u_hit+1
  : RTS

;;  U_PhysHits: roll the hits. battle_totaldamage, battle_hitsconnected,
;;  battle_critsconnected; u_ail = nonzero if the attack's ailment took hold
U_PhysHits:
    LDA #0
    STA battle_totaldamage
    STA battle_totaldamage+1
    STA battle_hitsconnected
    STA battle_critsconnected
    STA u_ail
  @Swing:
    LDA #201
    LDX #0
    JSR Roll
    STA u_r
    LDY u_hit+1
    BNE @Hit
    LDA u_hit
    CMP u_r
    BCS @Hit
    JMP @Next

  @Hit:
    LDX u_atk+1                 ; attack + (0 to attack), up to 255
    LDA u_atk
    CLC
    ADC #1
    BCC :+
      INX
  : JSR Roll
    CLC
    ADC u_atk
    TAY
    TXA
    ADC u_atk+1
    BEQ :+
      LDY #255
  : TYA
    SEC
    SBC btl_defender_absorb     ; - defense, at least 1
    BEQ @AtLeast1
    BCS :+
  @AtLeast1:
      LDA #1
  : STA u_dmg
    LDA #0
    STA u_dmg+1
    LDA u_r
    CMP u_crit
    BCS @NoCrit
      LDA u_dmg                 ; critical: + attack
      ADC u_full
      STA u_dmg
      LDA #0
      ADC u_full+1
      STA u_dmg+1
      INC battle_critsconnected
  @NoCrit:
    CLC
    LDA battle_totaldamage
    ADC u_dmg
    STA battle_totaldamage
    LDA battle_totaldamage+1
    ADC u_dmg+1
    STA battle_totaldamage+1
    INC battle_hitsconnected

    LDA battle_defenderisplayer
    BEQ @Next
    LDA btl_attacker_attackailment
    BEQ @Next
      LDX #0                    ; the ailment: 101 - magic defense, or 0 if resisted
      LDA btl_attacker_element
      AND btl_defender_elemresist
      BNE :+
        LDA #101
        SEC
        SBC btl_defender_magdef
        BCC :+
        TAX
    : STX u_dmg+2
      LDA #201
      LDX #0
      JSR Roll
      CMP u_dmg+2
      BCS @Next
      LDA btl_attacker_attackailment
      STA u_ail
  @Next:
    DEC u_hits
    BEQ :+
      JMP @Swing
  : RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Spells and items  (0x7B568)

;;  U_EnemyInit: slot X gets enemy A: intelligence, and a random luck (0x76604)
U_EnemyInit:
    STX u_idx
    TAY
    LDA soc_btl
    BEQ @Rom
    CPY #SOC_MONSTERS
    BCS @Rom
      LDA #0                    ; Soul of Chaos
      FARJSR U_SocMore
      JMP @Int
  @Rom:
    LDA u_enemyint, Y
  @Int:
    STA u_enint, X
    LDA #48
    LDX #0
    JSR Roll
    CLC
    ADC #2
    LDX u_idx
    STA u_enluck, X
    LDY a:btlformation          ; the fiends, Chaos and the other set battles: +20
    CPY #$7F
    BEQ :+
    CPY #$73
    BCC :++
    CPY #$7E
    BCS :++
  : CLC
    ADC #20
    STA u_enluck, X
  : RTS

;;  u_int, u_luck = those of the attacker (Stats: of character or enemy A)
Caster:
    LDA btl_attacker
Stats:
    BPL @Enemy
      JSR CharIndex
      JSR EffInt
      STA u_int
      LDA ch_luck, X
      STA u_luck
      RTS
  @Enemy:
    TAX
    LDA u_enint, X
    STA u_int
    LDA u_enluck, X
    STA u_luck
    RTS

;;  the end of a round: the Angel's Ring, 1/10 of the maximum HP (before the poison)
U_Ring:
    LDX #0
  @Next:
    LDA ch_ailments, X
    AND #AIL_DEAD | AIL_STONE
    BNE @Skip
    LDA ch_armor+3, X
    CMP #$80 | 69
    BNE @Skip
    LDA ch_maxhp, X
    STA u_t
    LDA ch_maxhp+1, X
    STA u_t+1
  @Ten:
    SEC
    LDA u_t
    SBC #10
    STA u_t
    LDA u_t+1
    SBC #0
    STA u_t+1
    BCC @Skip
    LDA ch_curhp, X
    CMP ch_maxhp, X
    LDA ch_curhp+1, X
    SBC ch_maxhp+1, X
    BCS @Skip
    INC ch_curhp, X
    BNE @Ten
    INC ch_curhp+1, X
    BNE @Ten                    ; (always)
  @Skip:
    TXA
    CLC
    ADC #$40
    TAX
    BNE @Next
    RTS

;;  X = the fighter in A: 0-8 the monsters, 9-12 the party ($80-$83)
Fighter:
    ASL A
    BCC :+
      ADC #9*2-1
  : LSR A
    TAX
    RTS

;;  X, A = character index (00,40,80,C0) of character A (0-3)
CharIndex:
    LSR A
    ROR A
    ROR A
    AND #$C0
    TAX
    RTS

;;  a roll below luck/2 (at least 1)
LuckRoll:
    LDA u_luck
    LSR A
    BNE :+
      LDA #1
  : LDX #0
    JMP Roll

;;  U_SpellHit: C set if the spell takes hold of the target:
;;    148 + accuracy - magic defense (-148 resisted, +40 weak) >= 0-200
U_SpellHit:
    JSR SpellAcc
SpellHitRoll:
    LDA #201
    LDX #0
    JSR Roll
    STA u_r
    LDA u_acc+1
    BMI @No
    BNE @Yes
    LDA u_acc
    CMP u_r
    RTS
  @Yes:
    SEC
    RTS
  @No:
    CLC
    RTS

SpellAcc:
    LDA #0
    STA u_acc+1
    LDA #148
    CLC
    ADC btlmag_hitrate
    STA u_acc
    BCC :+
      INC u_acc+1
  : SEC
    SBC btlmag_defender_magdef
    STA u_acc
    BCS :+
      DEC u_acc+1
  : LDA btlmag_element
    AND btlmag_defender_elemresist
    BEQ :+
      LDA u_acc
      SEC
      SBC #148
      STA u_acc
      BCS :+
      DEC u_acc+1
  : LDA btlmag_element
    AND btlmag_defender_elemweakness
    BEQ :+
      LDA u_acc
      CLC
      ADC #40
      STA u_acc
      BCC :+
      INC u_acc+1
  : RTS

;;  U_SpellDamage: math_basedamage
U_SpellDamage:
    JSR Caster
    JSR SpellAcc
    LDA u_int                   ; power * (intelligence/10, slower from 50 on)
    CMP #50
    BCS @Wise
      LDX #0
    : CMP #10
      BCC :+
      SBC #10
      INX
      BNE :-
    : TXA
      BNE @Factor
      LDA #1
      BNE @Factor
  @Wise:
    SBC #50
    LSR A
    LSR A
    LSR A
    LSR A
    CLC
    ADC #5
  @Factor:
    STA u_ma
    LDA btlmag_effectivity
    STA u_mb
    JSR Mul
    LDA u_int                   ; + (intelligence + luck)/2 + a roll of luck/2
    CLC
    ADC u_luck
    ROR A
    CLC
    ADC u_mc
    STA u_dmg
    LDA u_mc+1
    ADC #0
    STA u_dmg+1
    JSR LuckRoll
    CLC
    ADC u_dmg
    STA u_dmg
    BCC :+
      INC u_dmg+1
  : LDA btlmag_element          ; resisted: half. Weak: half more
    AND btlmag_defender_elemresist
    BEQ :+
      LDY #1
      JSR @TakePart
  : LDA btlmag_element
    AND btlmag_defender_elemweakness
    BEQ :+
      JSR @HalfMore
  : JSR SpellHitRoll            ; a full hit: + intelligence/5
    BCC @NoFull
      LDX #0
      LDA u_int
    : CMP #5
      BCC :+
      SBC #5
      INX
      BNE :-
    : TXA
      CLC
      ADC u_dmg
      STA u_dmg
      BCC @NoFull
      INC u_dmg+1
  @NoFull:
    LDA btl_attacker            ; Holy with the Sage's Staff: half more (0x7CE04)
    BPL :+
      JSR CharIndex
      LDA ch_weapons, X
      CMP #$80 | 64
      BNE :+
      LDA btl_attackid
      CMP #MG_FADE - MG_START
      BNE :+
      JSR @HalfMore
  : LDA btl_defender            ; the party's magic defense takes 1/8, 1/4 or 1/2 away
    BPL @Done
      LDY #3
      LDA btlmag_defender_magdef
      CMP #101
      BCC :+
        DEY
        CMP #201
        BCC :+
        DEY
    : JSR @TakePart
      LDA btl_defender          ; the Red Jacket: fire does nothing (0x7CD74)
      JSR CharIndex
      LDA ch_armor, X
      CMP #$80 | 22
      BNE @Done
      LDA btlmag_element
      AND #$10
      BEQ @Done
        LDA #0
        STA u_dmg
        STA u_dmg+1
  @Done:
    LDA u_dmg
    STA math_basedamage
    LDA u_dmg+1
    STA math_basedamage+1
    RTS

  @HalfMore:                    ; u_dmg += u_dmg / 2
    LDA u_dmg+1
    LSR A
    STA u_t+1
    LDA u_dmg
    ROR A
    CLC
    ADC u_dmg
    STA u_dmg
    LDA u_t+1
    ADC u_dmg+1
    STA u_dmg+1
    RTS

  @TakePart:                    ; u_dmg -= u_dmg >> Y
    LDA u_dmg
    STA u_t
    LDA u_dmg+1
    STA u_t+1
  : LSR u_t+1
    ROR u_t
    DEY
    BNE :-
    SEC
    LDA u_dmg
    SBC u_t
    STA u_dmg
    LDA u_dmg+1
    SBC u_t+1
    STA u_dmg+1
    RTS

;;  U_MenuHeal: the same for spell A (0-63) of character X in the magic menu, on character Y (0x304DC)
U_MenuHeal:
    PHA
    TYA
    JSR @Who
    STA btl_defender
    TXA
    JSR @Who
    STA btl_attacker
    PLA
    STA far_ptr                 ; its accuracy and power
    LDA #0
    ASL far_ptr
    ASL far_ptr
    ASL far_ptr
    ROL A
    STA far_ptr+1
    CLC
    LDA far_ptr
    ADC #<u_magic
    STA far_ptr
    LDA far_ptr+1
    ADC #>u_magic
    STA far_ptr+1
    LDY #0
    LDA (far_ptr), Y
    STA btlmag_hitrate
    INY
    LDA (far_ptr), Y
    STA btlmag_effectivity
    LDA btl_rngstate            ; (the dice of the battles stand still in the menus)
    CLC
    ADC framecounter
    STA btl_rngstate
    JMP U_SpellHeal
  @Who:
    ASL A
    ROL A
    ROL A
    AND #3
    ORA #$80
    RTS

;;  U_SpellHeal: XA = HP of a cure: (power + intelligence) * 1-3 + a roll of half
;;  the luck of the one who is cured
U_SpellHeal:
    LDA btl_defender
    JSR Stats
    LDA u_luck
    PHA
    JSR Caster
    PLA
    STA u_luck
    LDA u_int
    BNE :+
      LDA #1
  : LDX #0
    CLC
    ADC btlmag_effectivity
    STA u_t
    BCC :+
      INX
  : STX u_t+1
    LDA #0
    STA u_dmg
    STA u_dmg+1
    LDY btlmag_hitrate
  : CLC
    LDA u_dmg
    ADC u_t
    STA u_dmg
    LDA u_dmg+1
    ADC u_t+1
    STA u_dmg+1
    DEY
    BNE :-
    JSR LuckRoll
    CLC
    ADC u_dmg
    LDX u_dmg+1
    BCC :+
      INX
  : RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Battle menus: MAGIC and ITEM

;;  U_ItemSpell: A = the spell (1-based, 0 = none) of weapon or armor item A.  X kept
U_ItemSpell:
    CMP #TCITYPE_ARMSTART
    BCS @Armor
      SBC #TCITYPE_WEPSTART-2   ; (C is clear) 1-based
      JSR WepPtr
      LDY #3
      LDA (far_ptr), Y
      RTS
  @Armor:
    SBC #TCITYPE_ARMSTART
    TAY
    LDA u_arm+3*NARM, Y
    CMP #0
    RTS

;;  U_CombatBoxSide: where the box right of a name goes (DrawCombatBox): u_cbid, u_cblen = its text + 2, u_cbedge -> u_cbcol, u_cblen.
;;  A letter too long for the line (a name of 15 letters; two long attacks of dragons): "Missed!" and "9 Hits!" do without
;;  their "!", and for others the name box moves a column to the left: then btldraw_blockptrstart is there
U_CombatBoxSide:
    LDA u_cbid
    LSR A
    TAX                         ; line 0 or 1
    LDA u_cblen
    CMP #8
    BCS :+
      LDA #8
      STA u_cblen
  : LDA #25                     ; the last column where there is room
    SEC
    SBC u_cblen
    CMP u_cbedge, X
    BCC :+
      LDA u_cbedge, X
  : STA u_cbcol
    SEC                         ; over the end of the name box, but not over the name
    ADC #0
    CMP u_cbedge, X
    BCS @Exit
    LDA u_cblen                 ; the last letter: 2 bytes for each
    ASL A
    TAY
    LDA btl_stringoutputbuf-5, Y
    CMP #$C4
    BNE @Move
      LDA u_cbsrc               ; the text as it is, without it
      STA far_ptr
      LDA u_cbsrc+1
      STA far_ptr+1
      DEC u_cblen
      LDX #0
      LDY #0
    : LDA btl_stringoutputbuf+1, X
      STA (far_ptr), Y
      INX
      INX
      INY
      TYA
      CLC
      ADC #2                    ; (its box is 2 wider than the text)
      CMP u_cblen
      BNE :-
      LDA #0
      STA (far_ptr), Y
      INC u_cbcol
      LDA u_cbid                ; enough?
      LSR A
      TAX
      LDA u_cbcol
      SEC
      ADC #0
      CMP u_cbedge, X
      BCS @Exit
  @Move:                        ; back to the name box of this line: 5 bytes for each box, 5 for its text
    LDY #1                      ; the line of the names: DrawCombatBox's lut_CombatBoxY
    LDA u_cbid
    CMP #2
    BCC :+
      LDY #4
  : STY u_cbedge
  @Back:
    LDA btldraw_blockptrstart
    SEC
    SBC #10
    STA btldraw_blockptrstart
    BCS :+
      DEC btldraw_blockptrstart+1
  : LDY #2
    LDA (btldraw_blockptrstart), Y
    CMP u_cbedge
    BNE @Back
    DEY                         ; its column, and that of its text
    LDA (btldraw_blockptrstart), Y
    SEC
    SBC #1
    STA (btldraw_blockptrstart), Y
    LDY #6
    LDA (btldraw_blockptrstart), Y
    SBC #1                      ; (C is set)
    STA (btldraw_blockptrstart), Y
  @Exit:
    RTS

;;  the box of both menus, empty, in the message buffer
OpenBox:
    LDY #4
  : LDA @Box, Y
    STA btl_msgdraw_hdr, Y
    DEY
    BPL :-
    JSR BattleDraw_AddBlockToBuffer
    JMP DrawBattleBoxAndText
  @Box: .byte $00, $01, $01, $18, $0A       ; -, x, y, width, height

;;  show the buffer, and count the box so that it can be taken away
ShowBox:
    JSR BattleDrawMessageBuffer
    INC btl_msgdraw_blockcount
    LDA btldraw_blockptrstart
    STA btldraw_blockptrend
    LDA btldraw_blockptrstart+1
    STA btldraw_blockptrend+1
    RTS

;;  $88 = place of row u_row in the buffer
RowPtr:
    LDA u_row
    ASL A
    ADC #2
    TAY
    LDX #2
    JSR GetBattleMessagePtr
    STX $88
    STY $89
    RTS

;;  U_BattleMagicList: u_list = where the character's spells are in the list (0-31)
U_BattleMagicList:
    LDA #$80
    STA u_kind
    LDA #7
    STA u_pgmask
    LDA btlcmd_curchar
    JSR CharIndex
    LDY #0
    STY u_t
  @Loop:
    LDA ch_spells, X
    BEQ :+
      LDA u_t
      STA u_list, Y
      INY
  : INX
    INC u_t
    LDA u_t
    CMP #32
    BNE @Loop
    STY u_count
    RTS

;;  U_DrawBattleList: page u_page of u_list. Each entry has two lines.
;;    Items: the name and how many, below it the spell that gear casts.
;;    Spells, in two columns: the name, below it the MP, or -- if the level is too low.
U_DrawBattleList:
    JSR OpenBox
    LDA btlcmd_curchar
    JSR CharIndex
    STX u_char

    LDX u_pgmask                ; the first entry of the page
    INX
    STX u_t+1
    LDA #0
    LDX u_page
    BEQ :++
  : CLC
    ADC u_t+1
    DEX
    BNE :-
  : STA u_idx
    LDA #0
    STA u_col
  @Column:
    LDA #0
    STA u_row
  @Entry:
    LDX u_idx
    CPX u_count
    BCS @Frame
    JSR RowPtr
    LDX u_idx
    LDA u_list, X
    BIT u_kind
    BMI @Spell
      JSR @Item
      JMP @Next
  @Spell:
      JSR @OneSpell
  @Next:
    INC u_idx
    INC u_row
    LDA u_row
    CMP #4
    BNE @Entry
    LDA u_kind
    BPL @Frame
    LDA u_col
    BNE @Frame
    LDA #11
    STA u_col
    BNE @Column

  @Frame:                       ; on the upper edge: the page, and the MP
    LDX #3
    LDY #1
    JSR GetBattleMessagePtr
    STX $88
    STY $89
    LDA u_count                 ; "1/2"
    LDX #0
  : INX
    CLC
    SBC u_pgmask                ; (C is clear: one more than the mask)
    BEQ :+
    BCS :-
  : CPX #2
    BCC @MP
      LDA u_page
      CLC
      ADC #1
      LDY #1
      JSR @Num
      LDA #$7A
      STA ($88), Y
      INY
      TXA
      JSR @Num
      LDA #$FF
      STA ($88), Y
      LDY #0
      STA ($88), Y
  @MP:
    BIT u_kind
    BPL @Show
    LDX u_char
    LDA ch_curmp16, X
    LDY ch_curmp16+1, X
    STY u_t
    LDX u_t
    JSR U_Dec3
    LDX #0
    LDY #12
  : LDA @MPText, X
    STA ($88), Y
    INY
    INX
    CPX #8
    BNE :-
    LDY #16
    LDX #0
  : LDA u_dig, X
    STA ($88), Y
    INY
    INX
    CPX #3
    BNE :-
  @Show:
    JMP ShowBox

  @MPText: .byte $FF,$96,$99,$FF,$FF,$FF,$FF,$FF

  @Num:                         ; number A (1-99) at Y, with one or two digits.  X kept
    STX u_t
    LDX #$80
  : CMP #10
    BCC :+
    SBC #10
    INX
    BNE :-
  : PHA
    CPX #$80
    BEQ :+
      TXA
      STA ($88), Y
      INY
  : PLA
    ORA #$80
    STA ($88), Y
    INY
    LDX u_t
    RTS

  @Item:                        ; item A
    STA u_itemid
    CMP #0
    BEQ @None
      JSR ItemName
      LDY #1
      JSR @PutName
      JMP @Named
  @None:                        ; an empty slot; in the list of gear: take it off
    LDX #0
    LDA u_kind
    LSR A
    BCS :+
      LDX #@Remove-@Empty
  : LDY #1
  : LDA @Empty, X
    BEQ @Named
    STA ($88), Y
    INX
    INY
    BNE :-
  @Empty:  .byte "--", 0
  @Remove: .byte "Remove", 0
  @Named:
    LDA u_kind
    BNE @Equip
    LDX u_itemid
    CPX #TCITYPE_WEPSTART
    BCC :+
      JMP @Gear
    : JSR U_Avail
      LDX #0
      JSR U_Dec3
      LDY #18
      LDA u_dig+1
      STA ($88), Y
      INY
      LDA u_dig+2
      STA ($88), Y
      RTS
  @Equip:
    LSR A
    BCC @Numbers
      LDA u_idx                 ; the name of the slot
      ASL A
      ASL A
      ASL A
      TAX
      LDY #$23
    : LDA @Slots, X
      BEQ :+
      STA ($88), Y
      INX
      INY
      BNE :-
    : RTS
  @Slots:
    .byte "Weapon", 0, 0, "Armor", 0, 0, 0, "Shield", 0, 0, "Helmet", 0, 0, "Gloves", 0, 0
  @Numbers:                     ; "ATK 10>25  ACC 28>30": what the gear would change
    LDA u_cur
    PHA
    LDA u_idx
    STA u_cur
    JSR GetStats
    JSR @Keep
    JSR Preview
    PLA
    STA u_cur
    LDX #0
    LDA u_slot
    BEQ :+
      LDX #2
  : LDY #$21
    JSR @One
    INX
    LDY #$2C
  @One:
    STX u_t+7
    TXA
    ASL A
    ASL A
    TAX
    LDA #3
    STA u_t+6
  : LDA @Stats, X
    STA ($88), Y
    INX
    INY
    DEC u_t+6
    BNE :-
    LDX u_t+7
    LDA u_stats+4, X            ; now
    JSR @Three
    LDA #$D4                    ; (arrow)
    STA ($88), Y
    INY
    LDX u_t+7
    LDA u_stats, X              ; with it
    JSR @Three
    LDX u_t+7
    RTS
  @Three:
    STY u_t+5
    LDX #0
    JSR U_Dec3
    LDY u_t+5
    LDX #0
  : LDA u_dig, X
    STA ($88), Y
    INY
    INX
    CPX #3
    BNE :-
    RTS
  @Keep:
    LDX #3
  : LDA u_stats, X
    STA u_stats+4, X
    DEX
    BPL :-
    RTS
  @Stats: .byte "ATK", 0, "ACC", 0, "DEF", 0, "EVA", 0

  @Gear:
    LDA u_itemid
    JSR U_ItemSpell
    SEC
    SBC #1
    JSR SpellName
    LDY #$23
    BNE @PutName

  @OneSpell:                    ; spell at place A
    CLC
    ADC u_char
    TAX
    LDA ch_spells, X            ; (1-64 in battle)
    STA u_slot
    SEC
    SBC #1
    JSR SpellName
    LDY u_col
    INY
    JSR @PutName
    LDX u_slot
    DEX
    TXA
    LDX u_char
    JSR SpellCost
    LDA u_col
    CLC
    ADC #$23
    TAY
    LDA u_dig+1
    STA ($88), Y
    INY
    LDA u_dig+2
    STA ($88), Y
    RTS

  @PutName:                     ; u_name at column Y of the row (without the spaces after it)
    LDX #0
  : LDA u_name, X
    CMP #$FF
    BNE :+
      LDA u_name+1, X
      CMP #$FF
      BEQ :++
      LDA #$FF
  : STA ($88), Y
    INY
    INX
    CPX #NAME_LEN-1
    BNE :--
  : RTS

;;  SpellCost: u_dig+1, +2 = the MP of spell A, or "--" if character X is not
;;  ready for it.  X kept
SpellCost:
    STA u_itemid
    STX u_t+6
    JSR U_SpellOK
    BCS :+
      LDA #$C2
      STA u_dig+1
      STA u_dig+2
      RTS
  : LDY u_itemid
    LDA u_mpcost, Y
    LDX #0
    JSR U_Dec3
    LDX u_t+6
    RTS

.export SpellCost, CharIndex

.export AddMaxHP, AddMaxMP, CharIndex, Div16, u_chest, u_items, u_drops
