;;  FF1 Ultimate: what the monsters do, surprises and running, as in Dawn of Souls.
;;
;;    Called with FARJSR. The tables come from the user's GBA ROM at build time
;;  (tools/dos_data.py -> src/gba/); the addresses in the comments are the routines
;;  of the GBA game (file offsets) that the code follows (test/gba_compare.py runs both).

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"

.export U_Surprise, U_TryRun, U_EnemyPlan

.import FarJsr, Roll, CharIndex, EffInt, EffAgi

.segment "BANK_15"

ai_ptr  = $9E                   ; 2 (local to the turn of a monster)

u_ai:     .incbin "gba/ai.bin"          ; 16 bytes: chance of a spell (of 200), of a special (of 128),
                                        ;   8 spells, $FF, 4 specials, $FF ($FF ends a list)
u_aiof:   .incbin "gba/aiof.bin"        ; which of them each monster has
u_runno:  .incbin "gba/runno.bin"       ; how well each monster keeps the party from running

u_en20:   .byte 0, 20, 40, 60, 80, 100, 120, 140, 160

;;  U_Surprise (0x78970): A = 0 a normal battle, 1 the party strikes first, 2 the party is surprised.
;;    s = (agility + luck of the leader) / 8;  v = s + (0 to 99-s) - the surprise rate
;;    v up to 10: surprised.  v over 90: first strike
;;  (Below 0 the GBA's 16-bit number wraps around, and the monsters that are the best at surprising
;;  lose the first round. Here it is what it was meant to be, and what the NES has: a surprise)
U_Surprise:
    LDA ch_agil
    CLC
    ADC ch_luck                 ; (99 + 99 at most)
    LSR A
    LSR A
    LSR A
    STA u_col
    LDA #100
    SEC
    SBC u_col
    LDX #0
    FARJSR Roll
    CLC
    ADC u_col
    SEC
    SBC btlform_surprise
    BCC @Surprised
    CMP #11
    BCC @Surprised
    CMP #91
    LDA #0
    ROL A                       ; (C set: first strike)
    RTS
  @Surprised:
    LDA #2
    RTS

;;  U_TryRun (0x7ACEC): C set if character A (0-3) gets the party away:
;;    a roll below its intelligence + agility + luck is higher than one below the average of the
;;  monsters that are left: evade + (morale - 100) / 16
U_TryRun:
    FARJSR CharIndex            ; (X = the character)
    FARJSR EffInt
    STA u_t
    LDA #0
    STA u_t+1
    FARJSR EffAgi
    JSR @Add
    LDA ch_luck, X
    JSR @Add
    LDA u_t
    LDX u_t+1
    BNE :+
    CMP #0
    BNE :+
      LDA #1
  : FARJSR Roll
    STA u_t+2                   ; the party's roll
    STX u_t+3

    LDA #0                      ; the average
    STA u_t
    STA u_t+1
    STA u_t+4                   ; (how many)
    LDX #8
  @Sum:
    LDY btl_enemyIDs, X
    CPY #$FF
    BEQ :+
      JSR NewOnes
      LDA u_runno, Y
      JSR @Add
      INC u_t+4
  : DEX
    BPL @Sum
    LDY #0
  @Div:
    LDA u_t
    SEC
    SBC u_t+4
    TAX
    LDA u_t+1
    SBC #0
    BCC @Divided
    STX u_t
    STA u_t+1
    INY
    BNE @Div                    ; (at most 150)
  @Divided:
    TYA
    BNE :+
      LDA #1
  : LDX #0
    FARJSR Roll
    CMP u_t+2                   ; C clear if the party's is higher
    LDA #0
    SBC u_t+3
    BCC @Away
    CLC
    RTS
  @Away:
    SEC
    RTS

  @Add:                         ; u_t (2) + A.  X, Y kept
    CLC
    ADC u_t
    STA u_t
    BCC :+
      INC u_t+1
  : RTS

NewOnes:                        ; Y = the number of a monster on the GBA (in the extra dungeons 0-66 are 128-194).  X kept
    LDA soc_btl
    BEQ :+
    CPY #SOC_MONSTERS
    BCS :+
      TYA
      ORA #$80
      TAY
  : RTS

;;  U_EnemyPlan (0x79B3C, 0x79928, 0x79A30): what monster X (0-8) does.  A = 0 attack, 1 spell or special
;;  attack number u_t, 2 run away
;;    It runs if morale - the leader's level + 0-49 is below 80; not from a battle that the party cannot
;;  leave either.  Spells: not if silenced; the chance is out of 200 (the NES: 128).  Specials: of 128
;;  (The bytes of the GBA wrap around here too: with a morale below the leader's level it stays, and with
;;  one of 255 it may run. Here the first runs and the second does not, as on the NES)
U_EnemyPlan:
    STX u_idx
    LDA #50
    LDX #0
    FARJSR Roll
    STA u_col
    LDA btlform_norun
    AND #1
    BNE @Stay
    LDX u_idx
    LDY u_en20, X
    LDA btl_enemystats+en_morale, Y
    CLC                         ; - (level + 1): the level is kept 0-based
    SBC ch_level
    BCC @Run
    CLC
    ADC u_col
    BCS @Stay
    CMP #80
    BCS @Stay
  @Run:
    LDA #2
    RTS

  @Stay:
    LDX u_idx                   ; its actions
    LDY btl_enemyIDs, X
    JSR NewOnes
    LDA u_aiof, Y
    LDY #0
    STY ai_ptr+1
    LDY #4
  : ASL A
    ROL ai_ptr+1
    DEY
    BNE :-
    CLC
    ADC #<u_ai
    STA ai_ptr
    LDA ai_ptr+1
    ADC #>u_ai
    STA ai_ptr+1

    LDY u_en20, X
    LDA btl_enemystats+en_ailments, Y
    AND #AIL_MUTE
    BNE @NoSpell
      LDA #200
      LDX #0
      FARJSR Roll
      LDY #0
      CMP (ai_ptr), Y
      BCS @NoSpell
      LDX u_idx
      LDA u_en20, X
      TAX
    @Spell:
      LDA btl_enemystats+en_aimagpos, X
      INC btl_enemystats+en_aimagpos, X
      CLC
      ADC #2
      TAY
      LDA (ai_ptr), Y
      CMP #$FF
      BNE @Do
      LDA #0                    ; (the end of the list: from the first one again)
      STA btl_enemystats+en_aimagpos, X
      BEQ @Spell

  @NoSpell:
    LDA #128
    LDX #0
    FARJSR Roll
    LDY #1
    CMP (ai_ptr), Y
    BCS @Attack
      LDX u_idx
      LDA u_en20, X
      TAX
    @Special:
      LDA btl_enemystats+en_aiatkpos, X
      INC btl_enemystats+en_aiatkpos, X
      CLC
      ADC #11
      TAY
      LDA (ai_ptr), Y
      CMP #$FF
      BNE @Do                   ; (their numbers are the ones of lut_MagicData: tools/dos_data.py)
      LDA #0
      STA btl_enemystats+en_aiatkpos, X
      BEQ @Special
  @Do:
    STA u_t
    LDA #1
    RTS
  @Attack:
    LDA #0
    RTS
