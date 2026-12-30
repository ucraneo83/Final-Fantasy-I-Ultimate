.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  FF1 Ultimate: the ride in the barrel, as in Dawn of Souls: from Onrac down to the Sunken Shrine, and up again.  Two screens, one
;;  below the other (tools/ride.py draws them): the light at the surface, and the ruins.  Bubbles rise, fish swim by.
;;
;;  A in front of the barrel asks (U_SocLook, U_Barrel); after a yes the teleport of its square begins (U_DlgAsk), and before the
;;  other map is loaded U_Ride is called, with the screen off.  mapdata is free then: the pictures are unpacked there.

.import U_Trim
.import FarJsr, UnpackMap, WaitForVBlank_L, CallMusicPlay, UpdateJoy, ClearOAM
.export U_Ride, U_Barrel

MAP_ONRAC   = 6
MAP_SHRINE  = 44
MAP_CITADEL = 11
T_THRONE    = $61               ; the throne there
T_BARREL    = $48               ; its square in Onrac
TELE_BARREL = 32                ; the way of that square
RIDE_TUNE   = $6B
RIDE_START  = 48                ; frames until it moves
RIDE_END    = 700               ; frames in all
BUBBLES     = 7

rd_up       = $6C00             ; (this page is free on a map) 1 = upwards
rd_t        = $6C01             ; 2: frames
rd_y        = $6C03             ; lines from the top, 0-240
rd_i        = $6C04
rd_x        = $6C05             ; where a thing is
rd_sy       = $6C06
rd_n        = $6C07
rd_dim      = $6C08             ; how dark, 0-3
rd_seed     = $6C09
rd_bx       = $6C10             ; the bubbles: place
rd_by       = $6C18

.segment "BANK_06"
RideNames:                      ; the two screens and the pictures of the sprites to mapdata
    LDA #<@Data
    STA tmp
    LDA #>@Data
    STA tmp+1
    JMP UnpackMap
  @Data: .incbin "gba/ride_names.z"

.segment "BANK_14"
;;  U_Barrel: A in front of the square at tmp+4, tmp+5 of a map of the original.  C set, A = what is said, if it is the barrel,
;;  or the throne of the Citadel of Trials as long as the party may not go there
U_Barrel:
    LDA cur_map
    CMP #MAP_ONRAC
    BEQ :+
    CMP #MAP_CITADEL
    BNE @No
  : LDA tmp+5
    LSR A
    LSR A
    ORA #>mapdata
    STA tmp+7
    LDA tmp+5
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ORA tmp+4
    STA tmp+6
    LDY #0
    LDA (tmp+6), Y
    AND #$7F
    LDX cur_map
    CPX #MAP_CITADEL
    BEQ @Throne
    CMP #T_BARREL
    BNE @No
      STY joy_b
      LDA #1
      STA soc_ask
      LDA #$80                  ; (U_DlgAsk: a yes gets in)
      STA u_ride
      LDA #DLGX_ASK_BARREL
  @Say:
      LDX #1
      STX dlg_hi
      SEC
      RTS
  @Throne:
    CMP #T_THRONE
    BNE @No
      LDA game_flags+OBJID_CITADEL
      LSR A
      LDA #DLGX_PERMISSION
      BCS @Say
      LDX item_crown
      BEQ @Say
  @No:
    CLC
    RTS

U_Ride:
    LDX #0
    LDA u_ride
    CMP #1
    BEQ @Go
    LDA cur_map
    CMP #MAP_ONRAC
    BNE @None
    LDA u_lastmap
    CMP #MAP_SHRINE
    BNE @None
    LDA mapflags                ; (0: from the world, after the spell Exit)
    BEQ @None
      INX
      BNE @Go                   ; (always)
  @None:
    LDA #0
    STA u_ride
    LDA cur_map
    STA u_lastmap
    FARJSR U_Trim
    RTS

  @Go:
    STX rd_up
    LDA #<.BANK(U_Ride)
    STA cur_bank                ; (CallMusicPlay comes back to it)
    LDA #<RidePics
    STA tmp
    LDA #>RidePics
    STA tmp+1
    JSR UnpackMap
    LDX #11                     ; 176 pictures for the screens
    LDA #$00
    JSR ToPPU
    FARJSR RideNames
    LDA #1
    STA $A000                   ; the screens are one below the other (from here on)
    LDX #4
    LDA #$20
    JSR ToPPU
    LDX #4
    LDA #$28
    JSR ToPPU_On
    LDX #3                      ; 48 for the sprites
    LDA #$10
    JSR ToPPU_On
    LDA #RIDE_TUNE
    STA music_track
    LDA #0
    STA rd_t
    STA rd_t+1
    STA joy_a
    STA joy_start
    LDX #BUBBLES-1
  : LDA @Xs, X
    STA rd_bx, X
    LDA @Ys, X
    STA rd_by, X
    DEX
    BPL :-

  @Frame:
    JSR Where
    JSR Things
    JSR WaitForVBlank_L
    LDA #>oam
    STA $4014
    JSR Colours
    LDA rd_y                    ; line 240 is the first one of the other screen
    CMP #240
    LDA #$08
    BCC :+
      LDA #$0A
  : STA soft2000
    STA $2000
    LDA $2002
    LDA #0
    STA $2005
    LDA rd_y
    CMP #240
    BCC :+
      LDA #0
  : STA $2005
    LDA #$1E
    STA $2001
    JSR CallMusicPlay
    JSR UpdateJoy
    INC rd_t
    BNE :+
      INC rd_t+1
  : LDA joy_a                   ; (who has seen it goes on with A or Start)
    ORA joy_start
    BNE @Skip
    LDA rd_t+1
    CMP #>RIDE_END
    BNE @On
    LDA rd_t
    CMP #<RIDE_END
    BCS @Done
  @On:
    JMP @Frame
  @Done:
    JSR WaitForVBlank_L
    LDA #0
    STA $2000
    STA $2001
    STA $A000
    STA joy_a
    STA joy_start
    STA joy_b
    LDA #$08
    STA soft2000
    JSR ClearOAM
    JMP @None
  @Skip:                        ; the end, but for the last bit, in which it gets dark
    LDA #0
    STA joy_a
    STA joy_start
    LDA rd_t+1
    CMP #>(RIDE_END-32)
    BCC :+
    LDA rd_t
    CMP #<(RIDE_END-32)
    BCS @On
  : LDA #<(RIDE_END-32)
    STA rd_t
    LDA #>(RIDE_END-32)
    STA rd_t+1
    BNE @On                     ; (always)
  @Xs: .byte 40, 200, 96, 160, 24, 224, 124
  @Ys: .byte 210, 60, 130, 190, 100, 20, 240

;;  X pages of mapdata (from the start, or going on) to the PPU at A * 256
ToPPU:
    LDY #0
    STY tmp
    LDY #>mapdata
    STY tmp+1
ToPPU_On:
    LDY $2002
    LDY #0
    STA $2006
    STY $2006
  : LDA (tmp), Y
    STA $2007
    INY
    BNE :-
    INC tmp+1
    DEX
    BNE :-
    RTS

;;  rd_y and rd_dim for this frame: half a line in each, after a pause
Where:
    LDA rd_t
    SEC
    SBC #RIDE_START
    TAX
    LDA rd_t+1
    SBC #0
    BCS :+
      LDX #0
      TXA
  : LSR A
    TAY                         ; (512 and more: at the end)
    TXA
    ROR A
    CPY #0
    BNE @End
    CMP #240
    BCC :+
  @End:
      LDA #240
  : LDX rd_up
    BEQ :+
      STA rd_y
      LDA #240
      SEC
      SBC rd_y
  : STA rd_y
    LDA rd_t+1                  ; dark at both ends
    BNE :+
      LDA rd_t
      LSR A
      LSR A
      LSR A
      CMP #3
      BCS @Bright
      EOR #3
      STA rd_dim
      RTS
  : LDA #<RIDE_END
    SEC
    SBC rd_t
    TAX
    LDA #>RIDE_END
    SBC rd_t+1
    BNE @Bright
    TXA
    LSR A
    LSR A
    LSR A
    CMP #3
    BCS @Bright
    EOR #3
    STA rd_dim
    RTS
  @Bright:
    LDA #0
    STA rd_dim
    RTS

Colours:
    LDA $2002
    LDA #$3F
    STA $2006
    LDX #0
    STX $2006
  @One:
    LDA RideColours, X
    LDY rd_dim
    BEQ @Write
  : CMP #$0F
    BEQ @Write
    SEC
    SBC #$10
    BCS :+
      LDA #$0F
  : DEY
    BNE :--
  @Write:
    STA $2007
    INX
    CPX #32
    BNE @One
    LDA #0                      ; (not on a colour when the picture begins)
    STA $2006
    STA $2006
    RTS

;;  the bubbles and the fish as sprites
Things:
    JSR ClearOAM
    LDA #0
    STA sprindex
    LDX #BUBBLES-1
  @Bubble:
    STX rd_i
    LDA rd_by, X                ; up it goes, the large one faster
    SEC
    SBC @Speed, X
    STA rd_by, X
    CMP #240
    BCC :+
      LDA rd_t                  ; above the screen: a new one from below
      ADC rd_bx, X
      ASL A
      ADC #0
      EOR rd_seed
      STA rd_seed
      STA rd_bx, X
      LDA #236
      STA rd_by, X
  : STA rd_sy
    LDA rd_t                    ; from side to side
    LSR A
    LSR A
    LSR A
    ADC rd_i
    ADC rd_i
    AND #15
    TAY
    LDA @Side, Y
    CLC
    ADC rd_bx, X
    STA rd_x
    LDA @Kind, X
    JSR Draw
    LDX rd_i
    DEX
    BPL @Bubble
    ; the fish have a place in the water: the shoal at line 250, three more at line 150
    LDA #250
    SEC
    SBC rd_y
    CMP #224
    BCS :+
      STA rd_sy
      LDA rd_t+1
      LSR A
      LDA rd_t
      ROR A
      EOR #$FF
      STA rd_x
      LDA #3
      JSR Draw
  : LDA #150
    SEC
    SBC rd_y
    BCC :+
      STA rd_sy
      LDA rd_t
      EOR #$FF
      STA rd_x
      LDA rd_t
      AND #8
      CMP #1
      LDA #4
      ADC #0
      JSR Draw
  : RTS
  @Speed: .byte 2, 1, 1, 1, 1, 1, 2
  @Kind:  .byte 1, 0, 1, 0, 0, 1, 2
  @Side:  .byte 0, 1, 2, 3, 3, 3, 2, 1, 0, 255, 254, 253, 253, 253, 254, 255

;;  thing A at rd_x, rd_sy
Draw:
    ASL A
    TAX
    LDA @At, X
    STA tmp
    LDA @At+1, X
    STA tmp+1
    LDY #0
    LDA (tmp), Y
    STA rd_n
    INY
  @Sprite:
    LDX sprindex
    LDA (tmp), Y
    INY
    CLC
    ADC rd_x
    STA oam+3, X
    LDA (tmp), Y
    INY
    CLC
    ADC rd_sy
    CMP #236
    BCC :+
      LDA #$F8                  ; (below the screen)
  : STA oam, X
    LDA (tmp), Y
    INY
    STA oam+1, X
    LDA (tmp), Y
    INY
    STA oam+2, X
    TXA
    CLC
    ADC #4
    STA sprindex
    BEQ @Full
    DEC rd_n
    BNE @Sprite
  @Full:
    RTS
  @At: .word RdTiny, RdSmall, RdLarge, RdShoal, RdFish0, RdFish1

.include "gba/ride.inc"
.include "gba/dlg.inc"
RideColours: .incbin "gba/ride_pal.bin"
RidePics:    .incbin "gba/ride_pics.z"
