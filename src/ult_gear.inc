;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  Seven pieces of gear with a rule of their own, and what spells add to a fighter's numbers.
;;  Dawn of Souls: 0x7CC58, 0x7CDC0, 0x7CD0C, 0x7CD74, 0x7CB40, 0x7CBA8, 0x7BE2C, 0x7028C.
;;  (The Sage's Staff and the Red Jacket against spells: U_SpellDamage; the Angel's Ring: U_Ring; both in ult_rules.asm)

WEP_ULTIMA      = 41
WEP_RUNEAXE     = 54
WEP_ORICHALCUM  = 61
ARM_REDJACKET   = 22
ARM_CLOAK       = 41
ELE_FIRE        = $10

;;  X = the fighter in A (0-8 the monsters, $80-$83 the party): 0-12
G_Fighter:
    ASL A
    BCC :+
      ADC #9*2-1
  : LSR A
    TAX
    RTS

G_Char:                         ; X = the index of character A (00,40,80,C0)
    LSR A
    ROR A
    ROR A
    AND #$C0
    TAX
    RTS

;;  a battle begins (the soft PPU registers too: PrepBattleVarsAndEnterBattle)
G_Start:
    LDA #0
    STA btl_soft2000
    STA btl_soft2001
    LDX #5*13-1
  : STA bon_acc, X
    DEX
    BPL :-
    RTS

;;  U_PhysSetup, and before it the Ultima Weapon: strength/2 + (max HP/10) * HP / max HP; after it
;;  the Rune Axe: with 25 MP every hit is critical, and they are gone
G_Setup:
    LDA btl_attacker
    BPL @Go
    JSR G_Char
    LDA ch_weapons, X
    CMP #$80 | WEP_ULTIMA
    BNE @Go
      LDA ch_maxhp, X
      STA u_t+3
      LDA ch_maxhp+1, X
      STA u_t+4
      LDA #0
      STA u_t
      STA u_t+1
      STA u_t+2
    @Ten:                       ; for each 10 of the maximum: + HP; whenever the maximum is full, + 1
      SEC
      LDA u_t+3
      SBC #10
      STA u_t+3
      LDA u_t+4
      SBC #0
      STA u_t+4
      BCC @Got
      CLC
      LDA u_t+1
      ADC ch_curhp, X
      STA u_t+1
      LDA u_t+2
      ADC ch_curhp+1, X
      STA u_t+2
      LDA u_t+1
      CMP ch_maxhp, X
      LDA u_t+2
      SBC ch_maxhp+1, X
      BCC @Ten
      STA u_t+2
      LDA u_t+1
      SBC ch_maxhp, X
      STA u_t+1
      INC u_t
      BNE @Ten                  ; (always)
    @Got:
      CLC
      LDA ch_str, X
      ADC ch_bonus, X
      CMP #100
      BCC :+
        LDA #99
    : LSR A
      CLC
      ADC u_t
      STA btl_attacker_strength
  @Go:
    FARJSR U_PhysSetup
    LDA btl_attacker
    BPL @Done
    JSR G_Char
    LDA ch_weapons, X
    CMP #$80 | WEP_RUNEAXE
    BNE @Done
    SEC
    LDA ch_curmp16, X
    SBC #25
    TAY
    LDA ch_curmp16+1, X
    SBC #0
    BCC @Done
    STA ch_curmp16+1, X
    TYA
    STA ch_curmp16, X
    LDA #$FF
    STA u_crit
  @Done:
    RTS

;;  U_PhysHits, and what comes after: Orichalcum, Red Jacket, Elven Cloak
G_Hits:
    FARJSR U_PhysHits
    LDA #0
    STA u_note
    LDA #BTLMSG_MISSED
    STA u_none
    LDA battle_hitsconnected
    BEQ @Done
    LDA btl_attacker
    BPL :+
    JSR G_Char
    LDA ch_weapons, X
    CMP #$80 | WEP_ORICHALCUM
    BNE :+
      JSR @Drain
  : LDA battle_defenderisplayer
    BEQ @Done
    LDA btl_defender
    JSR G_Char
    LDA ch_armor, X
    CMP #$80 | ARM_REDJACKET
    BNE :+
      LDA btl_attacker_element
      AND #ELE_FIRE
      BNE @Nothing
  : LDA ch_armor+1, X
    CMP #$80 | ARM_CLOAK
    BNE @Done
      LDX #0
      LDA #3
      FARJSR Roll
      TAX
      BNE @Done
  @Nothing:
    LDA #0
    STA u_ail
    STA battle_totaldamage
    STA battle_totaldamage+1
    STA battle_hitsconnected
    STA battle_critsconnected
  @Done:
    RTS

  @Drain:                       ; a quarter of the damage goes to character X as HP. From the undead
    LDA battle_totaldamage+1    ;  it is the other way round: they get the damage, X loses the quarter
    LSR A
    STA u_dmg+1
    LDA battle_totaldamage
    ROR A
    LSR u_dmg+1
    ROR A
    STA u_dmg
    LDA btl_defender_category
    AND #CATEGORY_UNDEAD
    BNE @Undead
    CLC
    LDA ch_curhp, X
    ADC u_dmg
    STA ch_curhp, X
    LDA ch_curhp+1, X
    ADC u_dmg+1
    STA ch_curhp+1, X
    LDA ch_maxhp, X
    CMP ch_curhp, X
    LDA ch_maxhp+1, X
    SBC ch_curhp+1, X
    BCS :+
      LDA ch_maxhp, X
      STA ch_curhp, X
      LDA ch_maxhp+1, X
      STA ch_curhp+1, X
  : LDA #BTLMSG_HPUP
    STA u_note
    RTS
  @Undead:
    SEC
    LDA ch_curhp, X
    SBC u_dmg
    STA ch_curhp, X
    LDA ch_curhp+1, X
    SBC u_dmg+1
    STA ch_curhp+1, X
    BCC @Dead
    ORA ch_curhp, X
    BNE :+
  @Dead:
      LDA #0
      STA ch_curhp, X
      STA ch_curhp+1, X
      LDA #AIL_DEAD             ; (goes to the character after the attack: PlayerAttackEnemy_Physical)
      STA btl_attacker_ailments
  : LDY #en_unknown13           ; ($84 = the monster's numbers)
    CLC
    LDA btl_defender_hp
    ADC battle_totaldamage
    STA btl_defender_hp
    LDA btl_defender_hp+1
    ADC battle_totaldamage+1
    STA btl_defender_hp+1
    LDA ($84), Y
    CMP btl_defender_hp+1
    BCC @Full
    BNE :+
    DEY
    LDA ($84), Y
    CMP btl_defender_hp
    BCS :+
  @Full:
      LDY #en_unknown13
      LDA ($84), Y
      STA btl_defender_hp+1
      DEY
      LDA ($84), Y
      STA btl_defender_hp
  : LDA #BTLMSG_HPUP
    STA u_none
    LDA #0
    STA battle_totaldamage
    STA battle_totaldamage+1
    RTS

;;  What spells and tonics add is kept apart from the fighter's own numbers: accuracy and attack up to 255,
;;  evade from -255 to 255.  The sums may be above 255 (U_PhysSetup).  btlmag_effect: $0B Saber, $0D Temper,
;;  $0E less evade, $10 more evade, $18 the Speed Drink
G_Boost:
    LDA btl_defender
    JSR G_Fighter
    LDY btlmag_effectivity
    LDA btlmag_effect
    CMP #$10
    BEQ @Evade
    CMP #$0E
    BEQ @Slower
    CMP #$18
    BEQ @Accuracy
    CMP #$0D
    BEQ @Attack
      LDY btlmag_hitrate
      JSR @Accuracy
      LDY btlmag_effectivity
  @Attack:
    TYA
    CLC
    ADC bon_atk, X
    BCC :+
      LDA #255
  : STA bon_atk, X
    RTS
  @Accuracy:
    TYA
    CLC
    ADC bon_acc, X
    BCC :+
      LDA #255
  : STA bon_acc, X
    RTS
  @Evade:
    TYA
    CLC
    ADC bon_eva, X
    STA bon_eva, X
    BCC @Set
    LDA bon_neg, X
    BEQ :+
      LDA #0                    ; (from below 0 to 0 or more)
      STA bon_neg, X
      RTS
  : LDA #255
    STA bon_eva, X
  @Set:
    RTS
  @Slower:
    LDA bon_eva, X
    SEC
    SBC btlmag_effectivity
    STA bon_eva, X
    LDA bon_neg, X
    BCS :+
      BNE @Least
      DEC bon_neg, X
      RTS
  : BEQ @Set
    LDA bon_eva, X
    BNE @Set
  @Least:
    LDA #<-255
    STA bon_eva, X
    RTS

;;  a wall against elements (A = 0 after Dispel: it does not hold any more)
G_Wall:
    LDA btl_defender
    JSR G_Fighter
    LDA bon_open, X
    BNE :+
      LDA btlmag_effectivity
      ORA btlmag_defender_elemresist
      STA btlmag_defender_elemresist
  : RTS
G_Dispel:
    LDA btl_defender
    JSR G_Fighter
    LDA #0
    STA btlmag_defender_elemresist
    INC bon_open, X
    BNE :+
      INC bon_open, X
  : RTS
