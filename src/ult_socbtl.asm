;;  FF1 Ultimate: Soul of Chaos: its monsters.  Called with FARJSR.
;;
;;    In these battles a monster number below SOC_MONSTERS is one of the new ones (128 + number);
;;  the others are the base game's.  soc_btl says that it is such a battle.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "gba/soc_nums.inc"
.include "gba/soc_dun.inc"

.export U_SocBattle, U_SocForm, U_SocMore, U_SocBossCHR, U_SocBossLay, U_SocBossPal, U_SocBeast, U_SocBossShow
.import FarJsr, Roll

FORM = 28                       ; bytes: 16 as in lut_BattleFormations, 8 colours, 4 pictures

.segment "BANK_16"

soc_forms:      .incbin "gba/soc_forms.bin"
soc_encounters: .incbin "gba/soc_encounters.bin"        ; rows of 8
soc_rowof:      .incbin "gba/soc_rowof.bin"             ; for each floor: its row for depth 1 (a world: for land, then water)
lut_DunForms:   SOC_FORMS soc_forms                     ; each dungeon has its own formations: first the bosses
soc_stats:      .incbin "gba/soc_stats.bin"
u_socmore:      .incbin "gba/soc_more.bin"      ; intelligence, agility, then drops (item, chance)

;;  U_SocBattle: a formation for this place
U_SocBattle:
    LDA cur_map
    AND #$7F
    TAX
    LDY soc_floor
    DEY
    LDA soc_set
    CMP #SET_WORLD
    BNE :+
      LDY #0
      LDA soc_vnext             ; ship or canoe
      BEQ :+
        INY
  : TYA
    CLC
    ADC soc_rowof, X
    LDX #0
    STX soc_t+1
    ASL A
    ROL soc_t+1
    ASL A
    ROL soc_t+1
    ASL A
    ROL soc_t+1
    STA soc_t
    LDA #8
    LDX #0
    FARJSR Roll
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
    LDY #15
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

    LDX #3                      ; the numbers of its monsters
  @Monster:
    LDA btlform_enids, X
    CMP #SOC_MONSTERS
    BCS @Next
      STA tmp                   ; * 20
      LDA #0
      STA tmp+1
      LDA tmp
      ASL A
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
      LDA lut_Stat, X
      STA tmp+2
      LDA #>soc_stat
      STA tmp+3
      LDY #19
    : LDA (tmp), Y
      STA (tmp+2), Y
      DEY
      BPL :-
  @Next:
    DEX
    BPL @Monster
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
lut_Stat: .byte <soc_stat, <(soc_stat+20), <(soc_stat+40), <(soc_stat+60)

;;  U_SocBeast: for the bestiary: u_list = the 20 numbers of new monster X and two palettes;
;;  A = its picture (soc_gfx of a boss is set)
U_SocBeast:
    STX soc_t+1
    LDA #0
    STA tmp+1
    TXA                         ; * 20
    ASL A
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

.segment "BANK_17"

soc_where:   .incbin "gba/soc_bosswhere.bin"    ; for each: where its tiles start (2), how many
soc_bosschr: .incbin "gba/soc_bosschr.bin"
soc_lay:     .incbin "gba/soc_bosslay.bin"      ; for each: 168 tiles, 16 bytes of palettes
LAY = 184

Three:                          ; X = 3 * the number of the boss
    LDA soc_gfx+1
    ASL A
    ADC soc_gfx+1
    TAX
    RTS

;;  U_SocBossCHR: its tiles to the PPU.  Screen off
U_SocBossCHR:
    JSR Three
    CLC
    LDA soc_where, X
    ADC #<soc_bosschr
    STA tmp
    LDA soc_where+1, X
    ADC #>soc_bosschr
    STA tmp+1
    LDA soc_where+2, X
    TAX
    LDA $2002
    LDA #$01
    STA $2006
    LDA #$20
    STA $2006
    LDY #0
  @Tile:
    LDA (tmp), Y
    STA $2007
    INY
    TYA
    AND #15
    BNE @Tile
    CPY #0
    BNE :+
      INC tmp+1
  : DEX
    BNE @Tile
    RTS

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
