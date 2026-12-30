;;  FF1 Ultimate: Soul of Chaos: its monsters.  Called with FARJSR.
;;
;;    In these battles a monster number below SOC_MONSTERS is one of the new ones (128 + number);
;;  the others are the base game's.  soc_btl says that it is such a battle.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "gba/soc_nums.inc"
.import SMBack
.export U_Trim
.import FarCopy
.include "gba/soc_dun.inc"

.export U_SocBattle, U_SocForm, U_SocStats, U_SocMore, U_SocBossCHR, U_SocBossLay, U_SocBossPal, U_SocBeast, U_SocBossShow
.import FarJsr

FORM = 28                       ; bytes: 16 as in lut_BattleFormations, 8 colours, 4 pictures

.segment "BANK_18"

soc_forms:      .incbin "gba/soc_forms.bin"
soc_encounters: .incbin "gba/soc_encounters.bin"        ; rows of 8
soc_rowof:      .incbin "gba/soc_rowof.bin"             ; for each floor: its row for depth 1 (a world: for land, then water)
lut_DunForms:   SOC_FORMS soc_forms                     ; each dungeon has its own formations: first the bosses
soc_stats:      .incbin "gba/soc_stats.bin"
u_socmore:      .incbin "gba/soc_more.bin"      ; intelligence, agility, then drops (item, chance)

;;  U_SocBattle: a formation for this place
;;  Each map that is entered from another one stays on the stack with 7 bytes, for the way back.  Who goes round and round through
;;  teleporters (Citadel of Trials) would get to the numbers of the battle at $0157 after about 19 maps (in the original the stack was full
;;  after 31).  From about 12 on the map that was just left is taken out: the way back then leads to the one before, as after loading a save
U_Trim:
    TSX
    CPX #$98
    BCS @Shallow
      STX tmp
  : INX                         ; where DoStandardMap returns to
    LDA $0100, X
    CMP #<(SMBack-1)
    BNE :-
    LDA $0101, X
    CMP #>(SMBack-1)
    BNE :-
  : DEX                         ; what is below it goes up by 7
    CPX tmp
    BEQ :+
      LDA $0100, X
      STA $0107, X
      JMP :-
  : TXA
    CLC
    ADC #7
    TAX
    TXS
  @Shallow:
    RTS

U_SocBattle:
    LDA cur_map
    AND #$7F
    TAX
    LDA soc_floor               ; a row for each ten floors: 1-10, 11-20... (GBA 0x5B85C)
    SEC
    SBC #1
    LDY #<-1
  : INY
    SBC #10
    BCS :-
    LDA soc_set
    CMP #SET_WORLD
    BNE :+
    CPX #SOC_LONE
    BEQ :+
      LDY #0
      LDA soc_vnext             ; on board of the ship (rivers have the row of the land)
      CMP #4
      BNE :+
        INY
  : TYA
    CLC
    ADC soc_rowof, X
    LDX #0                      ; (there are more than 255 rows)
    BCC :+
      INX
  : STX soc_t+1
    ASL A
    ROL soc_t+1
    ASL A
    ROL soc_t+1
    ASL A
    ROL soc_t+1
    STA soc_t
    LDA btlformation            ; (0-7: from U_StepSM)
    ORA soc_t
    CLC
    ADC #<soc_encounters
    STA soc_p
    LDA soc_t+1
    ADC #>soc_encounters
    STA soc_p+1
    LDY #0
    LDA (soc_p), Y
    STA btlformation
    RTS

lut_SocFirst: .byte $80
    SOC_NEXT

;;  U_SocForm: everything about formation btlformation: btl_formdata, soc_pals, soc_gfx, soc_stat
U_SocForm:
    LDA #1
    STA soc_btl
    LDA #0
    STA tmp+1
    LDA btlformation            ; * 28 = * 32 - * 4
    ASL A
    ASL A
    ROL tmp+1
    STA tmp
    STA tmp+2
    LDA tmp+1
    STA tmp+3
    LDX #3
  : ASL tmp
    ROL tmp+1
    DEX
    BNE :-
    SEC
    LDA tmp
    SBC tmp+2
    STA tmp
    LDA tmp+1
    SBC tmp+3
    STA tmp+1
    LDX #SOC_DUNGEONS-1         ; which dungeon
    LDA cur_map
  : CPX #0
    BEQ :+
    CMP lut_SocFirst, X
    BCS :+
    DEX
    BPL :-
  : TXA
    ASL A
    TAX
    CLC
    LDA tmp
    ADC lut_DunForms, X
    STA tmp
    LDA tmp+1
    ADC lut_DunForms+1, X
    STA tmp+1
    LDY #16                     ; no colours: it is only the number of a battle of the original
    LDA (tmp), Y
    BNE :+
      TAY
      STA soc_btl
      LDA (tmp), Y
      STA btlformation
      RTS
  : LDY #15
  : LDA (tmp), Y
    STA btl_formdata, Y
    DEY
    BPL :-
    LDY #FORM-1
  : LDA (tmp), Y
    STA soc_pals-16, Y          ; (soc_gfx follows soc_pals)
    DEY
    CPY #15
    BNE :-

    RTS

;;  U_SocStats: the 20 numbers of new monster A at u_list; number 4 and on at soc_enemy + 16 * its place in the
;;  formation; A = the low byte of that place
U_SocStats:
    PHA
    JSR Numbers
    PLA
    LDX #3
  : CMP btlform_enids, X
    BEQ :+
    DEX
    BNE :-
  : TXA                         ; hits, weaknesses... are looked up during the battle: 16 for each
    ASL A
    ASL A
    ASL A
    ASL A
    PHA
    TAX
    LDY #4
  : LDA u_list, Y
    STA soc_enemy, X
    INX
    INY
    CPY #20
    BNE :-
    PLA
    CLC
    ADC #<(soc_enemy-4)
    RTS
    .assert >(soc_enemy-4) = >(soc_enemy+48+16-1), error, "soc_enemy"

Numbers:                        ; the 20 numbers of new monster A at u_list
    LDY #0
    STY tmp+1
    ASL A                       ; * 20
    ASL A
    ROL tmp+1
    STA tmp
    LDY tmp+1
    STY tmp+3
    ASL A
    ROL tmp+1
    ASL A
    ROL tmp+1
    CLC
    ADC tmp
    STA tmp
    LDA tmp+1
    ADC tmp+3
    STA tmp+1
    CLC
    LDA tmp
    ADC #<soc_stats
    STA tmp
    LDA tmp+1
    ADC #>soc_stats
    STA tmp+1
    LDY #19
  : LDA (tmp), Y
    STA u_list, Y
    DEY
    BPL :-
    RTS

;;  U_SocMore: A = number A of monster Y: 0 = intelligence, 1 = agility, 2 = the item it leaves,
;;  3 = the chance of that.  X, Y kept
U_SocMore:
    STA soc_t+1
    TXA
    PHA
    TYA
    LDX soc_t+1
    CPX #2
    BCS @Drop
      CLC
      ADC @Add, X
      TAX
      LDA u_socmore, X
      JMP @Done
  @Drop:
    ASL A
    CPX #3
    BNE :+
      ADC #0                    ; (C is set by the CPX: + 1)
  : TAX
    LDA u_socmore+2*SOC_MONSTERS, X
  @Done:
    STA soc_t+1
    PLA
    TAX
    LDA soc_t+1
    RTS
  @Add: .byte 0, SOC_MONSTERS

;;  U_SocBeast: for the bestiary: u_list = the 20 numbers of new monster X and two palettes;
;;  A = its picture (soc_gfx of a boss is set)
U_SocBeast:
    STX soc_t+1
    TXA
    JSR Numbers
    LDA #0                      ; * 4: picture, three colours
    STA tmp+1
    LDA soc_t+1
    ASL A
    ASL A
    ROL tmp+1
    CLC
    ADC #<soc_beast
    STA tmp
    LDA tmp+1
    ADC #>soc_beast
    STA tmp+1
    LDY #3
  : LDA (tmp), Y
    STA u_list+20, Y
    STA u_list+24, Y
    DEY
    BPL :-
    PHA
    LDA #$0F
    STA u_list+20
    STA u_list+24
    PLA
    BPL @Exit
      AND #$7F                  ; a boss: both palettes, as in its battle
      STA soc_gfx+1
      TAX
      LDY #0
      LDA lut_BossPal, X
      TAX
    : LDA soc_bosspal, X
      STA u_list+20, Y
      INX
      INY
      CPY #8
      BNE :-
      LDA soc_gfx+1
      ORA #$80
  @Exit:
    RTS
lut_BossPal:
.repeat SOC_BOSSES, k
    .byte k*8
.endrepeat
soc_bosspal: .incbin "gba/soc_bosspal.bin"      ; both palettes of each
soc_beast: .incbin "gba/soc_beast.bin"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  the pictures of the bosses: 14 x 12 tiles, from tile $12 on

.segment "BANK_19"

soc_lay:     .incbin "gba/soc_bosslay.bin"      ; for each: 168 tiles, 16 bytes of palettes
LAY = 184

.segment "BANK_0F"
  .include "gba/soc_bosses.inc"

;;  U_SocBossCHR: its tiles to the PPU.  Screen off
U_SocBossCHR:
    LDX soc_gfx+1
    LDA lut_BossTiles, X
    STA soc_t                   ; tiles left
    LDA lut_BossLo, X
    STA tmp+6
    LDA lut_BossHi, X
    STA tmp+7
    LDA $2002
    LDA #$01
    STA $2006
    LDA #$20
    STA $2006
  @Eight:
    LDX soc_gfx+1
    LDA lut_BossBank, X
    LDX #128
    JSR FarCopy
    LDX #0
  @Tile:
    LDY #16
  : LDA big_copy, X
    STA $2007
    INX
    DEY
    BNE :-
    DEC soc_t
    BEQ @Done
    CPX #128
    BNE @Tile
    LDA tmp+6
    CLC
    ADC #128
    STA tmp+6
    BCC @Eight
    INC tmp+7
    BNE @Eight                  ; (always)
  @Done:
    RTS

.segment "BANK_19"
;;  U_SocBossLay: btltmp+4 = its layout, btltmp+9 = the bank of that
U_SocBossLay:
    LDX soc_gfx+1
    LDA lut_LayLo, X
    STA btltmp+4
    LDA lut_LayHi, X
    STA btltmp+5
    LDA #<.BANK(soc_lay)
    STA btltmp+9
    RTS
lut_LayLo:
.repeat SOC_BOSSES, k
    .byte <(soc_lay + k*LAY)
.endrepeat
lut_LayHi:
.repeat SOC_BOSSES, k
    .byte >(soc_lay + k*LAY)
.endrepeat

;;  U_SocBossPal: its palettes (after the layout: at btltmp+4) to btltmp_attr
U_SocBossPal:
    LDY #0
  : LDX @Offset, Y
    LDA (btltmp+4), Y
    STA btltmp_attr, X
    INY
    CPY #$10
    BNE :-
    RTS
  @Offset: .byte $08, $09, $0A, $0B, $10, $11, $12, $13, $18, $19, $1A, $1B, $20, $21, $22, $23

;;  U_SocBossShow: a boss in the bestiary: at column 2, row 2.  Screen off
U_SocBossShow:
    LDX soc_gfx+1
    LDA lut_LayLo, X
    STA tmp
    LDA lut_LayHi, X
    STA tmp+1
    LDA $2002
    LDA #$42
    STA tmp+2
    LDA #$20
    STA tmp+3
    LDY #0
    LDX #12
  @Row:
    LDA tmp+3
    STA $2006
    LDA tmp+2
    STA $2006
    TXA
    PHA
    LDX #14
  : LDA (tmp), Y
    STA $2007
    INY
    DEX
    BNE :-
    LDA tmp+2
    CLC
    ADC #$20
    STA tmp+2
    BCC :+
      INC tmp+3
  : PLA
    TAX
    DEX
    BNE @Row
    LDA soc_gfx+1               ; the palettes: 4 x 4 bytes
    ASL A
    ASL A
    ASL A
    ASL A
    TAX
    LDY #$C0
  @Palettes:
    LDA #$23
    STA $2006
    STY $2006
    LDA #4
    STA tmp
  : LDA soc_att, X
    STA $2007
    INX
    DEC tmp
    BNE :-
    TYA
    CLC
    ADC #8
    TAY
    CPY #$E0
    BNE @Palettes
    RTS
soc_att: .incbin "gba/soc_bossatt.bin"
