;;  FF1 Ultimate: the title and the opening film of Dawn of Souls, for the NES.
;;
;;    Runs once after power-on, instead of the page of text of the original: the crystal, the logo that
;;  ripples in, and when nobody presses anything the film (storm, desert, sea, the dying land, the
;;  prophecy, the four crystals).  Start or A goes to the menu at any time.
;;    The pictures are made by tools/dos_film.py from the user's own ROMs.
;;
;;    How it works: a list of commands (Script) is read frame by frame.  The colours have four groups, and each
;;  group fades by itself: 0 the picture, 1 the text, 2 the sprites, 3 what stays.  A screen that moves in bands
;;  (the ripple, the clouds) is drawn with writes timed to the line; until then every frame does the same work.

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "gba/film.inc"

.import WaitForVBlank_L, CallMusicPlay, UpdateJoy, FarJsr
.export U_Film

BANK_FILM  = $16

; zero page of the battles: free here
f_cmd      = $80                ; 2: the next command
f_wait     = $82
f_ras      = $83                ; bands: 0 none, 1 the ripple, 2 the clouds
f_fx       = $84                ; what moves
f_p        = $85                ; 2
f_q        = $87                ; 2
f_n        = $89
f_i        = $8A
f_t        = $8B                ; since the effect began (stays at 255)
f_t2       = $8C                ; the ribbon: since it began
f_rib      = $8D                ; the ribbon is on its way
f_rows     = $8E                ; lines of text still to be drawn
f_rsrc     = $8F                ; 2
f_rdst     = $91                ; 2: where the line goes
f_rclr     = $93                ; draw empty lines
f_mask     = $94                ; for $2001
f_flash    = $95                ; frames of lightning left
f_psrc     = $96                ; 2: the colours of the scene
f_way      = $98                ; 2
f_loop     = $9A
f_x1       = $9B                ; 2, 2, 2: the three bands of clouds
f_x2       = $9D
f_job      = $9F                ; the next half of the sea to draw, + $80
f_sent     = $A0                ; a line of text is ready
f_scene    = $A1
f_tune     = $A2                ; the film's own music plays (not the game's)
t_p        = $A3                ; 2
t_n        = $A5                ; volume
t_c        = $A6                ; 2: pitch
f_d        = $A8                ; 2: unpacking: where to
f_m        = $AA                ; 2: what is repeated
f_top      = $AC                ; the page to stop at in this frame, and at the end
f_end      = $AD

f_heap     = $7000              ; 4 KB (the memory of the map)

F_BUFS     = $0400
f_sx       = F_BUFS             ; 81: how far each line is off
f_nt       = F_BUFS+$60         ; 81: and in which name table
f_pal      = F_BUFS+$C0         ; 32: colours of this frame
f_base     = F_BUFS+$E0         ; 32: without fading
g_lev      = F_BUFS+$100        ; 4: 0 = as it is, 3 = gone
g_dst      = F_BUFS+$104
g_spd      = F_BUFS+$108        ; frames for each step
g_cnt      = F_BUFS+$10C
g_tab      = F_BUFS+$110        ; high byte of the table: to black or to white
f_map      = F_BUFS+$114        ; 9: group of each palette, and of the background colour
f_x3       = F_BUFS+$120        ; 2
f_rbuf     = F_BUFS+$124        ; 32: a line of text
f_px       = F_BUFS+$150        ; 24 each: sparks and sand
f_pxl      = F_BUFS+$168
f_py       = F_BUFS+$180
f_pyl      = F_BUFS+$198
; cycles from the blank to the first band (set with test/t_film.py)
T_CLOUD1   = 8925
T_RIPPLE   = 8242
t_lo       = F_BUFS+$1C0        ; the four voices: where each is in its notes
t_hi       = t_lo+4
t_len      = t_lo+8             ; frames left of this note
t_note     = t_lo+12            ; 0: a rest
t_age      = t_lo+16
t_snd      = t_lo+20            ; which sound
t_old      = t_lo+24            ; the high byte of the pitch that was written
t_tie      = t_lo+28            ; the note goes on after this
f_boom     = t_lo+32            ; thunder
RIPPLE     = 81                 ; lines, from line 66 on (a multiple of 3)
SPARKS     = 24

FX_STILL   = 0
FX_LOGO    = 1
FX_STORM   = 2
FX_SAND    = 3
FX_SEA     = 4
FX_FOUR    = 5
FX_SPARKS  = 6

.segment "BANK_16"

; ----------------------------------------------------------------------------------- colours and tables
.align $100
; fading: 64 colours each, from as it is to gone
f_black:
.repeat 4, S
  .repeat 64, C
    .if S = 0
      .byte C
    .elseif S = 3
      .byte $0F
    .elseif C - S*$10 < 0
      .byte $0F
    .elseif (C - S*$10 = $0D)
      .byte $0F
    .else
      .byte C - S*$10
    .endif
  .endrepeat
.endrepeat
f_white:
.repeat 4, S
  .repeat 64, C
    .if S = 0
      .byte C
    .elseif S = 3
      .byte $30
    .elseif ((C & $0F) >= $0D)
      .byte (S-1)*$10
    .elseif C + S*$10 >= $40
      .byte $30
    .else
      .byte C + S*$10
    .endif
  .endrepeat
.endrepeat

fw_wave:    .incbin "gba/film_wave.bin"     ; 16 strengths x 32
fw_slide:   .incbin "gba/film_slide.bin"    ; 64
fw_start:                                   ; when each line of the logo comes, from below
.repeat 42, K
    .byte K*15/4
.endrepeat
fw_amp:                                     ; how strongly it still ripples, by how long it is there
.repeat 96, K
    .byte 15 - K*15/95
.endrepeat
f_oam:      .incbin "gba/film_oam.bin"
f_copy:     .incbin "gba/film_copy.bin"
f_bolts:    .incbin "gba/film_bolt.bin"
f_four:     .incbin "gba/film_four.bin"
f_ways:     .incbin "gba/film_way.bin"
f_spark:    .incbin "gba/film_spark.bin"    ; 24 each: x low, x high, y low, y high
f_text:     .incbin "gba/film_text.bin"
f_tunes:    .incbin "gba/film_tune.bin"
f_pitch:    .incbin "gba/film_pitch.bin"  ; from note 28 on
f_sea:      .incbin "gba/film_sea.bin"
    FILM_TEXT_TABLES

p_title:    .incbin "gba/film_tpal.bin"
K = $0F
p_storm:    .byte K,$2D,$00,$10, K,$2D,$00,$10, K,$2D,$00,$10, K,K,K,$30
            .byte K,$21,$31,$30, K,$21,$31,$30, K,K,K,K, K,K,K,K
p_flash:    .byte K,$0C,$00,$3C, K,$0C,$00,$3C, K,$0C,$00,$3C
p_desert:   .byte K,$08,$07,$17, K,$08,$07,$17, K,$08,$07,$17, K,K,K,$30
            .byte K,K,$27,$27, K,K,$37,$37, K,K,K,K, K,K,K,K
p_sea:      .byte K,$0A,$07,$17, K,$0A,$19,$09, K,$0A,$11,$02, K,K,K,$30
            .res 16, K
p_earth:    .byte K,$0A,$07,$17, K,$0A,$19,$09, K,$0A,$1C,$0C, K,K,K,$30
            .res 16, K
p_four:     .byte K,$04,$14,$30, K,$04,$14,$30, K,$04,$14,$30, K,K,K,$30
            .byte K,$02,$11,$31, K,$07,$27,$38, K,$05,$15,$35, K,$0B,$1A,$3B
p_logo:     .byte $30,$0F,$11,$21, $30,$0F,$11,$21, $30,$0F,$11,$21, $30,$0F,$11,$21
            .res 16, $30

; groups of the palettes: 4 for the background, 4 for the sprites, the background colour
m_title:    .byte 3,0,0,1, 2,2,2,2, 3
m_film:     .byte 0,0,0,1, 2,2,2,2, 0

; the scenes: colours, groups, parts to load
s_pal:      .word p_title, p_storm, p_desert, p_sea, p_earth, p_four, p_logo
s_map:      .byte 0, 9, 9, 9, 9, 9, 9       ; (from m_title)
s_part:     .byte pt_title-parts, pt_storm-parts, pt_desert-parts, pt_sea-parts, pt_earth-parts, pt_four-parts, pt_logo-parts
S_TITLE = 0
S_STORM = 1
S_DESERT = 2
S_SEA = 3
S_EARTH = 4
S_FOUR = 5
S_LOGO = 6

.macro PART adr, ppu, pages, rate           ; what (packed), where in the picture memory (high byte), how much; pages in a frame
    .byte ppu, pages, rate
    .word adr
.endmacro
parts:
pt_title:   PART f_ztitle, $00, 16, 2
            PART f_ztitlen, $20, 4, 3
            PART f_zcrystal, $10, 5, 3
            .byte $FE, $FF                  ; (the other name table empty)
pt_storm:   PART f_z0, $00, 16, 2
            PART f_z0hi, $10, 16, 2
            PART f_z0n, $20, 4, 2
            PART f_z0n, $24, 4, 2
            .byte $FF
pt_desert:  PART f_z1, $00, 16, 3
            PART f_zspr, $10, 2, 2
            PART f_z1n, $20, 4, 2
            .byte $FF
pt_sea:     PART f_z2, $00, 16, 3
            PART f_z2n, $20, 4, 2
            .byte $FF
pt_earth:   PART f_z3, $00, 16, 3
            PART f_z3n, $20, 4, 2
            .byte $FF
pt_four:    PART f_z4, $00, 16, 3
            PART f_zspr, $10, 2, 2
            PART f_z4n, $20, 4, 2
            .byte $FF
pt_logo:    PART f_z5, $00, 16, 2
            PART f_z5n, $20, 4, 2
            .byte $FF

; ----------------------------------------------------------------------------------- what happens when
.enum
C_WAIT                          ; frames
C_SCENE                         ; scene
C_FADE                          ; group, to which step, frames for each step
C_TABLE                         ; group, >f_black or >f_white
C_LEVEL                         ; group, step (at once)
C_SHOW                          ; bits for $2001
C_FX                            ; what moves
C_RIBBON
C_COPY                          ; the two lines at the foot of the title
C_TEXT                          ; which
C_CLEAR                         ; the text goes
C_INK                           ; colour of the text
C_BOLT                          ; which lightning, where
C_GROUND                        ; colour of the ground
C_MUSIC
C_LOOP                          ; how often
C_AGAIN                         ; back to the last C_LOOP
C_GOTO
C_NOSPR
C_STAR                          ; the four become a light
.endenum

.macro WAITF n                              ; any number of frames
  .if (n) > 250
    .byte C_WAIT, 250
    .if (n) > 500
      .byte C_WAIT, 250
      .if (n) > 750
        .byte C_WAIT, 250, C_WAIT, (n)-750
      .else
        .byte C_WAIT, (n)-500
      .endif
    .else
      .byte C_WAIT, (n)-250
    .endif
  .else
    .byte C_WAIT, n
  .endif
.endmacro
.macro FADE g, to, speed
    .byte C_FADE, g, to, speed
.endmacro
.macro TEXTIN n                             ; (40 frames, as on the GBA)
    .byte C_TEXT, n
    FADE 1, 0, 11
.endmacro
.macro TEXTOUT
    FADE 1, 3, 11
.endmacro
BOLT_1 = 0
BOLT_2 = BOLT_B

Script:
    .byte C_MUSIC, $41                      ; the Prelude
    .byte C_SCENE, S_TITLE
    .byte C_TABLE, 3, >f_black, C_LEVEL, 3, 3
    FADE 3, 0, 8                            ; black to white (nothing is shown yet)
    WAITF 32
Title:
    .byte C_TABLE, 0, >f_white, C_TABLE, 1, >f_white, C_TABLE, 2, >f_white, C_TABLE, 3, >f_white
    .byte C_LEVEL, 0, 3, C_LEVEL, 1, 3, C_LEVEL, 2, 3, C_LEVEL, 3, 0
    .byte C_SHOW, $1E
    WAITF 20
    FADE 2, 0, 36                           ; the crystal
    WAITF 210
    .byte C_FX, FX_LOGO                     ; the knight, and the logo from below
    FADE 0, 0, 24
    WAITF 220
    .byte C_RIBBON
    WAITF 170
    .byte C_COPY
    WAITF 60
    .byte C_LOOP, 6                         ; PRESS START
    FADE 1, 0, 10
    WAITF 150
    FADE 1, 3, 10
    WAITF 60
    .byte C_AGAIN
    FADE 0, 3, 18
    FADE 2, 3, 18
    FADE 3, 3, 18
    WAITF 66
Film:
    .byte C_MUSIC, 1                        ; silence at first
    .byte C_SCENE, S_STORM
    .byte C_TABLE, 0, >f_white, C_LEVEL, 0, 3
    .byte C_TABLE, 1, >f_black, C_LEVEL, 1, 3, C_TABLE, 2, >f_black, C_LEVEL, 2, 0
    .byte C_FX, FX_STORM, C_SHOW, $1E
    FADE 0, 0, 22
    WAITF 90
    .byte C_MUSIC, 0                        ; the film's own
    WAITF 70
    .byte C_TABLE, 0, >f_black
    .byte C_BOLT, BOLT_1, 170
    WAITF 54
    .byte C_BOLT, BOLT_2, 20
    WAITF 30
    .byte C_BOLT, BOLT_2, 26
    WAITF 40
    TEXTIN 0                                ; The world lies shrouded in darkness.
    WAITF 96
    .byte C_BOLT, BOLT_1, 176
    WAITF 56
    .byte C_BOLT, BOLT_2, 60
    WAITF 130
    TEXTOUT
    WAITF 34
    .byte C_BOLT, BOLT_1, 130
    WAITF 10
    FADE 0, 3, 26
    WAITF 84
    .byte C_SCENE, S_DESERT
    .byte C_FX, FX_SAND, C_SHOW, $1E
    FADE 0, 0, 16
    FADE 2, 0, 16
    WAITF 170
    FADE 2, 2, 45                           ; the wind dies: the sand gets the colour of the ground
    WAITF 90
    .byte C_NOSPR
    WAITF 40
    TEXTIN 1                                ; The winds die...
    WAITF 162
    TEXTOUT
    WAITF 40
    FADE 0, 3, 26
    WAITF 84
    .byte C_SCENE, S_SEA
    .byte C_FX, FX_SEA, C_SHOW, $1E
    FADE 0, 0, 22
    WAITF 360
    TEXTIN 2                                ; The seas rage...
    WAITF 162
    TEXTOUT
    WAITF 40
    FADE 0, 3, 26
    WAITF 84
    .byte C_SCENE, S_EARTH
    .byte C_SHOW, $1E
    FADE 0, 0, 22
    WAITF 190
    .byte C_GROUND, $09                     ; green to brown
    WAITF 60
    .byte C_GROUND, $08
    WAITF 60
    .byte C_GROUND, $18
    WAITF 60
    TEXTIN 3                                ; The earth decays...
    WAITF 192
    TEXTOUT
    WAITF 40
    FADE 0, 3, 26
    WAITF 80
    .byte C_SCENE, S_STORM
    .byte C_LEVEL, 2, 0
    .byte C_FX, FX_STORM, C_SHOW, $1E
    FADE 0, 0, 26
    WAITF 100
    TEXTIN 4                                ; But the people believe...
    WAITF 172
    .byte C_BOLT, BOLT_2, 28
    WAITF 30
    .byte C_BOLT, BOLT_2, 34
    WAITF 102
    TEXTOUT
    WAITF 32
    .byte C_BOLT, BOLT_1, 176
    WAITF 12
    .byte C_CLEAR
    .byte C_TABLE, 0, >f_white
    FADE 0, 3, 32                           ; into the light
    WAITF 100
    .byte C_INK, $0F, C_TABLE, 1, >f_white
    TEXTIN 5                                ; "When darkness veils the world...
    WAITF 286
    TEXTOUT
    WAITF 40
    .byte C_CLEAR
    WAITF 4
    FADE 0, 0, 32
    WAITF 110
    .byte C_INK, $30, C_TABLE, 0, >f_black, C_TABLE, 1, >f_black
    WAITF 4
    TEXTIN 6                                ; After a long journey...
    WAITF 214
    .byte C_BOLT, BOLT_1, 184
    WAITF 88
    .byte C_BOLT, BOLT_2, 48
    WAITF 10
    TEXTOUT
    WAITF 40
    .byte C_CLEAR
    WAITF 34
    TEXTIN 7                                ; ...and in the hand of each
    WAITF 90
    .byte C_BOLT, BOLT_1, 158
    WAITF 56
    .byte C_BOLT, BOLT_1, 164
    WAITF 40
    .byte C_BOLT, BOLT_2, 38
    WAITF 80
    TEXTOUT
    WAITF 40
    FADE 0, 3, 28
    WAITF 90
    .byte C_SCENE, S_FOUR
    .byte C_LEVEL, 2, 3
    .byte C_FX, FX_FOUR, C_SHOW, $1E
    FADE 2, 0, 20
    WAITF 250
    WAITF 110
    .byte C_STAR                            ; they meet
    FADE 0, 0, 3
    WAITF 14
    .byte C_TABLE, 0, >f_white, C_TABLE, 2, >f_white
    FADE 0, 3, 24
    FADE 2, 3, 24
    WAITF 98
    .byte C_NOSPR
    .byte C_SCENE, S_LOGO
    .byte C_LEVEL, 0, 3, C_SHOW, $1E
    FADE 0, 0, 40
    WAITF 250
    FADE 0, 3, 36
    WAITF 138
    .byte C_MUSIC, $41
    .byte C_SCENE, S_TITLE
    .byte C_GOTO
    .word Title

; ----------------------------------------------------------------------------------- the player
U_Film:
    JSR PowerOn
    LDA #BANK_FILM
    STA cur_bank                ; (CallMusicPlay comes back to it)
    LDA #$28                    ; background from table 0, sprites of 8 x 16
    STA soft2000
    LDA #0
    NOP                         ; (PowerOn has done what stood here; nothing behind this may move)
    NOP
    NOP
    NOP
    TAX
  : STA F_BUFS, X
    STA F_BUFS+$100, X
    INX
    BNE :-
    STA joy_a
    STA joy_b
    STA joy_start
    JSR HideSprites
    LDA #<Script
    STA f_cmd
    LDA #>Script
    STA f_cmd+1
    JSR IdleLine
  @Loop:
    JSR FilmFrame
    JSR Commands
    LDA joy_start
    ORA joy_a
    BEQ @Loop
    JSR WaitForVBlank_L         ; to the menu
    LDA #0
    STA $2001
    STA $4015
    STA joy_a
    STA joy_start
    JSR HideSprites
    LDA #$08
    STA soft2000
    RTS

HideSprites:
    LDX #0
    LDA #$F8
  : STA oam, X
    INX
    BNE :-
    RTS

IdleLine:                       ; the line of text that is drawn when there is none: an empty one at the foot
    LDA #<$2380
    STA f_rdst
    LDA #>$2380
    STA f_rdst+1
    LDX #31
    LDA #0
    STA f_sent
  : STA f_rbuf, X
    DEX
    BPL :-
    RTS

;;  One frame: what must happen in the blank, the bands, then everything that takes time.  (In one page: a loop
;;  that crosses into another one takes longer.)
.align $100
FilmFrame:
    JSR WaitForVBlank_L
    LDA #>oam                   ; from here to the last band every frame takes the same time
    STA $4014
    LDA #$3F
    STA $2006
    LDA #0
    STA $2006
    TAX
  : LDA f_pal, X
    STA $2007
    INX
    CPX #32
    BNE :-
    LDA f_ras
    BNE @Line
    LDA f_job                   ; (the sea has no bands: its tiles may be changed instead)
    BPL @Line
      JSR SeaTiles
      JMP @Drawn
  @Line:
    LDA f_rdst+1
    STA $2006
    LDA f_rdst
    STA $2006
    LDX #0
  : LDA f_rbuf, X
    STA $2007
    INX
    CPX #32
    BNE :-
  @Drawn:
    LDA #0
    STA $2006
    STA $2006
    LDA f_mask
    STA $2001
    LDA f_ras
    BEQ @Still
    CMP #2
    BEQ @Clouds
      JMP RippleBands
  @Clouds:
      JMP CloudBands
  @Still:
    LDA #0
    STA $2005
    STA $2005
    LDA #$28
    STA $2000
    .assert >* = >FilmFrame, error, "the frame crosses a page"
FrameRest:                      ; (the bands come back here)
    JSR NextLine
    JSR Fades
    JSR Colours
    JSR Effects
    JSR Lightning
MusicAndPad:
    LDA f_tune
    BNE :+
      JSR CallMusicPlay
      JMP UpdateJoy
  : JSR Tune
    JMP UpdateJoy

; ----------------------------------------------------------------------------------- the film's own music
; tools/dos_film.py takes it from the GBA's: melody, harmony, bass and drum.  A note is two bytes: which one
; (0 a rest, 1 the same goes on) and how many frames; $80 + n: another sound; $FF: the end

t_start:    TUNE_STARTS
t_quiet:    .byte $FF
;                  strings bell  harp  beat  bass  soft  drum
t_duty:     .byte $70,   $B0,  $70,  $30,  $B0,  $B0,  $30
t_env:                                      ; volume, two frames each; the last one stays
    .byte  3, 5, 7, 8, 9,10,10,10, 9, 9, 9, 9, 8, 8, 8, 8
    .byte 13,12,11,10, 9, 9, 8, 8, 7, 7, 6, 6, 5, 5, 4, 4
    .byte  9, 7, 6, 5, 4, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1, 0
    .byte  8, 7, 5, 4, 3, 2, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0
    .byte 15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15
    .byte  2, 3, 4, 5, 6, 6, 6, 6, 5, 5, 5, 5, 5, 5, 5, 5
    .byte  7, 5, 3, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
t_sway:     .byte 0, 1, 1, 1, 0, $FF, $FF, $FF
t_reg:      .byte 0, 4, 8, 12               ; the registers of each voice

TuneStart:                      ; A: 0 from the start, else silence
    PHA
    LDX #3
  @Voice:
    TXA
    ASL A
    TAY
    PLA
    PHA
    BNE @Quiet
      LDA t_start, Y
      STA t_lo, X
      LDA t_start+1, Y
      BNE @Set                  ; (always)
  @Quiet:
    LDA #<t_quiet
    STA t_lo, X
    LDA #>t_quiet
  @Set:
    STA t_hi, X
    LDA #0
    STA t_len, X
    STA t_note, X
    DEX
    BPL @Voice
    PLA
    LDA #1
    STA f_tune
    LDA #$0F
    STA $4015
    LDA #$30
    STA $4000
    STA $4004
    STA $400C
    LDA #$08                    ; no sweeps
    STA $4001
    STA $4005
    RTS

Tune:
    LDX #3
  @Voice:
    LDA t_len, X
    BNE @Play
      JSR TuneRead
  @Play:
    DEC t_len, X
    JSR TuneVoice
    DEX
    BPL @Voice
    RTS

TuneRead:
    LDA t_lo, X
    STA t_p
    LDA t_hi, X
    STA t_p+1
    LDY #0
  @Byte:
    LDA (t_p), Y
    BPL @Note
    CMP #$FF
    BEQ @End
    AND #$7F
    STA t_snd, X
    INY
    BNE @Byte                   ; (always)
  @End:                         ; silence from now on
    LDA #0
    STA t_note, X
    STA t_tie, X
    LDA #255
    STA t_len, X
    RTS
  @Note:
    CMP #1
    BEQ @GoesOn
      STA t_note, X
      LDA #0
      STA t_age, X
      LDA #$FF
      STA t_old, X
  @GoesOn:
    INY
    LDA (t_p), Y
    STA t_len, X
    INY
    LDA (t_p), Y                ; (what comes then?)
    EOR #1
    STA t_tie, X                ; 0: the same note
    TYA
    CLC
    ADC t_p
    STA t_lo, X
    LDA t_p+1
    ADC #0
    STA t_hi, X
    RTS

TuneVoice:                      ; X: voice (kept)
    LDA #0
    STA t_n
    LDA t_note, X
    BEQ @Loud
    LDA t_snd, X                ; how loud
    ASL A
    ASL A
    ASL A
    ASL A
    STA t_c
    LDA t_age, X
    LSR A
    CMP #16
    BCC :+
      LDA #15
  : ORA t_c
    TAY
    LDA t_env, Y
    STA t_n
    LDA t_age, X                ; (stays at 127, so that the swaying can go on: 64 to 127)
    CLC
    ADC #1
    BPL :+
      LDA #64
  : STA t_age, X
    LDA t_tie, X                ; the last frames of a note die away
    BEQ @Loud
    LDA t_len, X
    CMP t_n
    BCS @Loud
      STA t_n
  @Loud:
    CPX #2
    BEQ @Bass
    BCS @Noise
    LDY t_snd, X
    LDA t_duty, Y
    ORA t_n
    LDY t_reg, X
    STA $4000, Y
    LDA t_note, X
    BNE @Pitch
    RTS
  @Bass:
    LDA t_note, X
    BNE :+
      LDA #$80
      STA $4008
      RTS
  : LDA #$FF
    STA $4008
  @Pitch:
    LDA t_note, X               ; the pitch, 2 bytes
    ASL A
    TAY
    LDA f_pitch-56, Y
    STA t_c
    LDA f_pitch-55, Y
    STA t_c+1
    LDA t_age, X                ; long notes sway a little
    CMP #30
    BCC @Write
    LSR A
    AND #7
    TAY
    LDA t_sway, Y
    BMI @Lower
      CLC
      ADC t_c
      STA t_c
      BCC @Write
        INC t_c+1
        BNE @Write              ; (always)
  @Lower:
    CLC
    ADC t_c
    STA t_c
    BCS @Write
      DEC t_c+1
  @Write:
    LDY t_reg, X
    LDA t_c
    STA $4002, Y
    LDA t_c+1
    CMP t_old, X                ; (writing it starts the wave again: only when it changes)
    BEQ :+
      STA t_old, X
      ORA #$08
      STA $4003, Y
  : RTS
  @Noise:
    LDY #$0D                    ; the drum
    LDA f_boom
    BEQ :+
      DEC f_boom                ; thunder covers it
      LSR A
      LSR A
      CMP t_n
      BCC :+
        STA t_n
        LDY #$0E
  : STY $400E
    LDA t_n
    ORA #$30
    STA $400C
    LDA #$08
    STA $400F
    RTS

;;  The bands.  Lines are 113 2/3 cycles long; each write is made at the very end of a line, so that the next
;;  one is drawn with it.  A test checks where the writes fall (test/t_film.py).

.macro SPEND cycles             ; exactly so many (at least 60); X and Y are lost
  .local inner, outer, rest, l1, l2
  outer = (cycles)/1200 + 1
  inner = (((cycles) - 3) / outer - 6) / 5
  rest = (cycles) - 1 - outer*(5*inner+6)
    LDY #outer
  l2:
    LDX #inner
  l1:
    DEX
    BNE l1
    DEY
    BNE l2
  .assert rest >= 2, error
  .if rest & 1
    BIT $80
    .repeat (rest-3)/2
      NOP
    .endrepeat
  .else
    .repeat rest/2
      NOP
    .endrepeat
  .endif
.endmacro

.align $100
CloudBands:
    LDA f_x1+1
    STA $2005
    LDA #0
    STA $2005
    LDA #$38                    ; the upper band has the tiles of the other table
    STA $2000
    SPEND T_CLOUD1
    LDA f_x2+1
    LDX #$28
    LDY #0
    STA $2005
    STY $2005
    STX $2000
    SPEND 4547-22
    LDA f_x3+1
    LDX #$28
    LDY #0
    STA $2005
    STY $2005
    STX $2000
    SPEND 4547-22
    LDA #0
    LDX #$28
    TAY
    STA $2005
    STY $2005
    STX $2000
    .assert >* = >CloudBands, error, "the bands cross a page"
    JMP FrameRest

.align $100
RippleBands:
    LDA #0
    STA $2005
    STA $2005
    LDA #$28
    STA $2000
    SPEND T_RIPPLE
    LDX #0
  @Three:                       ; three lines in 341 cycles
    LDA f_nt, X                 ; 4
    STA $2000                   ; 4
    LDA f_sx, X                 ; 4
    STA $2005                   ; 4
    STA $2005                   ; 4
    INX                         ; 2
    LDY #18                     ; 2 + 18*5-1
  : DEY
    BNE :-                      ; = 113
    NOP                         ; (115, and the third line ends 341 cycles after the first began)
    LDA f_nt, X
    STA $2000
    LDA f_sx, X
    STA $2005
    STA $2005
    INX
    LDY #18
  : DEY
    BNE :-                      ; = 113
    LDA f_nt, X
    STA $2000
    LDA f_sx, X
    STA $2005
    STA $2005
    INX
    LDY #17
  : DEY
    BNE :-                      ; = 108
    CPX #RIPPLE                 ; 2
    BNE @Three                  ; 3 = 113
    .assert >* = >RippleBands, error, "the ripple crosses a page"
    LDA #$28
    STA $2000
    JMP FrameRest

;;  The next line of a text, or an empty one.
NextLine:
    LDA f_sent                  ; the line in the buffer has been drawn now
    BEQ :+
      JSR IdleLine
  : LDA f_rows
    BEQ @Done
    DEC f_rows
    LDY #31
    LDA f_rclr
    BNE @Empty
  : LDA (f_rsrc), Y
    STA f_rbuf, Y
    DEY
    BPL :-
    LDA f_rsrc
    CLC
    ADC #32
    STA f_rsrc
    BCC @Where
      INC f_rsrc+1
      BNE @Where                ; (always)
  @Empty:
    LDA #0
  : STA f_rbuf, Y
    DEY
    BPL :-
  @Where:
    INC f_sent
    LDA f_q                     ; row
    LSR A                       ; * 32
    ROR f_rdst
    LSR A
    ROR f_rdst
    LSR A
    ROR f_rdst
    ORA #$20
    STA f_rdst+1
    LDA f_rdst
    AND #$E0
    STA f_rdst
    LDA f_q
    CLC
    ADC f_q+1                   ; every line, or every other one
    STA f_q
  @Done:
    RTS

;;  Fading, a step of the groups that are not where they should be.
Fades:
    LDX #3
  @Group:
    LDA g_lev, X
    CMP g_dst, X
    BEQ @Next
    DEC g_cnt, X
    BNE @Next
    BCS @Down                   ; (more gone than it should be)
      INC g_lev, X
      BNE @Set                  ; (always)
  @Down:
    DEC g_lev, X
  @Set:
    LDA g_spd, X
    STA g_cnt, X
  @Next:
    DEX
    BPL @Group
    RTS

Colours:
    LDA #<f_black
    STA f_p
    LDX #0
  @Palette:
    TXA
    LSR A
    LSR A
    TAY
    LDA f_map, Y
    TAY
    LDA g_tab, Y
    STA f_p+1
    LDA g_lev, Y
    LSR A                       ; * 64
    ROR A
    ROR A
    AND #$C0
    STA f_n
    INX
  .repeat 3
    LDA f_base, X
    ORA f_n
    TAY
    LDA (f_p), Y
    STA f_pal, X
    INX
  .endrepeat
    CPX #32
    BCC @Palette
    LDY f_map+8                 ; the background colour
    LDA g_tab, Y
    STA f_p+1
    LDA g_lev, Y
    LSR A
    ROR A
    ROR A
    AND #$C0
    ORA f_base
    TAY
    LDA (f_p), Y
    LDX #28
  : STA f_pal, X
    DEX
    DEX
    DEX
    DEX
    BPL :-
    RTS

; ----------------------------------------------------------------------------------- the commands
Next:                           ; the next byte of the list
    LDY #0
    LDA (f_cmd), Y
    INC f_cmd
    BNE :+
      INC f_cmd+1
  : TAY                         ; (the flags of it)
    RTS

Commands:
    LDA f_wait
    BEQ @Go
      DEC f_wait
      RTS
  @Go:
    JSR Next
    ASL A
    TAX
    LDA c_code+1, X
    PHA
    LDA c_code, X
    PHA
    RTS                         ; to the command; those return to Commands or to the player

c_code:
    .word DoWait-1, DoScene-1, DoFade-1, DoTable-1, DoLevel-1, DoShow-1, DoFx-1, DoRibbon-1, DoCopy-1, DoText-1
    .word DoClear-1, DoInk-1, DoBolt-1, DoGround-1, DoMusic-1, DoLoop-1, DoAgain-1, DoGoto-1, DoNoSpr-1, DoStar-1

DoWait:
    JSR Next
    STA f_wait
    DEC f_wait
    RTS

DoFade:
    JSR Next
    TAX
    JSR Next
    STA g_dst, X
    JSR Next
    STA g_spd, X
    STA g_cnt, X
    JMP Commands

DoTable:
    JSR Next
    TAX
    JSR Next
    STA g_tab, X
    JMP Commands

DoLevel:
    JSR Next
    TAX
    JSR Next
    STA g_lev, X
    STA g_dst, X
    JSR Colours
    JMP Commands

DoShow:
    JSR Next
    STA f_mask
    JMP Commands

DoFx:
    JSR Next
    STA f_fx
    TAX
    LDA #0
    STA f_t
    CPX #FX_SAND
    BNE :+
      JSR SandStart
      JMP Commands
  : CPX #FX_FOUR
    BNE :+
      LDA #<f_ways
      STA f_way
      LDA #>f_ways
      STA f_way+1
  : JMP Commands

DoRibbon:
    LDA #0
    STA f_t2
    INC f_rib
    JMP Commands

DoCopy:
    LDA #<f_copy
    LDX #>f_copy
    LDY #2
    STA f_rsrc
    STX f_rsrc+1
    STY f_rows
    LDA #25
    STA f_q
    LDA #1
    STA f_q+1
    LDA #0
    STA f_rclr
    JMP Commands

DoText:
    JSR Next
    TAX
    LDA ft_at, X                ; * 32
    LSR A
    LSR A
    LSR A
    STA f_rsrc+1
    LDA ft_at, X
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    CLC
    ADC #<f_text
    STA f_rsrc
    LDA f_rsrc+1
    ADC #>f_text
    STA f_rsrc+1
    LDA ft_rows, X
    STA f_rows
    LDA ft_top, X
    STA f_q
    LDA #2
    STA f_q+1
    LDA #0
    STA f_rclr
    JMP Commands

DoClear:
    LDA #5
    STA f_rows
    STA f_rclr
    LDA #21
    STA f_q
    LDA #1
    STA f_q+1
    JMP Commands

DoInk:
    JSR Next
    STA f_base+15
    JMP Commands

DoGround:
    JSR Next
    STA f_base+1
    STA f_base+5
    STA f_base+9
    JMP Commands

DoMusic:                        ; a track of the game, or 0: the film's own, 1: silence
    JSR Next
    CMP #2
    BCC @Own
      STA music_track
      LDA #0
      STA f_tune
      JMP Commands
  @Own:
    JSR TuneStart
    JMP Commands

DoLoop:
    JSR Next
    STA f_loop
    LDA f_cmd
    STA f_way
    LDA f_cmd+1
    STA f_way+1
    JMP Commands

DoAgain:
    DEC f_loop
    BEQ :+
      LDA f_way
      STA f_cmd
      LDA f_way+1
      STA f_cmd+1
  : JMP Commands

DoGoto:
    LDY #0
    LDA (f_cmd), Y
    TAX
    INY
    LDA (f_cmd), Y
    STX f_cmd
    STA f_cmd+1
    JMP Commands

DoNoSpr:
    JSR HideSprites
    LDA #0
    STA f_fx
    JMP Commands

DoStar:                         ; sparks from where the four met
    JSR HideSprites
    LDA #FX_SPARKS
    STA f_fx
    LDX #SPARKS-1
  : LDA #177
    STA f_px, X
    LDA #113
    STA f_py, X
    LDA #0
    STA f_pxl, X
    STA f_pyl, X
    DEX
    BPL :-
    LDA #$30                    ; (white)
    STA f_base+17
    STA f_base+18
    STA f_base+19
    JMP Commands

; a thunderclap: which lightning, where.  Seven frames of light
DoBolt:
    JSR HideSprites
    JSR Next
    TAX
    JSR Next
    STA f_n                     ; x
    LDA f_bolts, X
    STA f_i
    INX
    LDY #0
  @Sprite:
    LDA f_bolts, X
    CLC
    ADC #51
    STA oam_y, Y
    LDA f_bolts+1, X
    STA oam_t, Y
    LDA #0
    STA oam_a, Y
    LDA f_bolts+2, X
    CLC
    ADC f_n
    STA oam_x, Y
    BCC :+
      LDA #$F8                  ; (over the edge)
      STA oam_y, Y
  : INX
    INX
    INX
    INY
    INY
    INY
    INY
    DEC f_i
    BNE @Sprite
    LDX #11
  : LDA p_flash, X
    STA f_base, X
    DEX
    BPL :-
    LDA #7
    STA f_flash
    LDA #59                     ; the thunder
    STA f_boom
    JMP Commands

Lightning:
    LDA f_flash
    BEQ @Done
    DEC f_flash
    BNE @Done
    JSR HideSprites
    LDY #11                     ; the colours of the scene again
  : LDA (f_psrc), Y
    STA f_base, Y
    DEY
    BPL :-
  @Done:
    RTS

;;  Load a scene: the screen is off and shows only the background colour; the music goes on.
DoScene:
    JSR Next
    STA f_scene
    JSR WaitForVBlank_L
    LDA #0
    STA $2001
    STA f_mask
    STA f_ras
    STA f_fx
    STA f_rib
    STA f_rows
    STA f_job
    STA f_flash
    JSR HideSprites
    JSR IdleLine
    JSR MusicAndPad
    LDX f_scene
    LDA s_part, X
    PHA
    LDY s_map, X
    LDA #0
    STA f_n
  : LDA m_title, Y
    INY
    LDX f_n
    STA f_map, X
    INC f_n
    CPX #8
    BNE :-
    PLA
    TAX
  @Part:
    LDA parts, X
    CMP #$FF
    BEQ @Loaded
    CMP #$FE
    BNE :+
      INX
      TXA
      PHA
      JSR EmptyTable
      PLA
      TAX
      JMP @Part
  : STA f_q                     ; where
    LDA parts+3, X
    STA f_p
    LDA parts+4, X
    STA f_p+1
    LDA parts+1, X
    CLC
    ADC #>f_heap
    STA f_end                   ; how much
    LDA parts+2, X
    STA f_q+1                   ; pages in a frame
    LDA #0
    STA f_d
    LDA #>f_heap
    STA f_d+1
    TXA
    CLC
    ADC #5
    PHA
  @Pages:
    JSR WaitForVBlank_L
    LDA f_d+1
    CLC
    ADC f_q+1
    CMP f_end
    BCC :+
      LDA f_end
  : STA f_top
    FARJSR Unpack
    JSR MusicAndPad
    LDA f_d+1
    CMP f_end
    BCC @Pages
    PLA
    TAX
    JMP @Part

  @Loaded:
    LDA f_scene
    ASL A
    TAX
    LDA s_pal, X
    STA f_psrc
    LDA s_pal+1, X
    STA f_psrc+1
    LDY #31
  : LDA (f_psrc), Y
    STA f_base, Y
    DEY
    BPL :-
    LDA f_scene
    CMP #S_TITLE
    BNE :+
      JSR TitleStart
      JMP Commands
  : CMP #S_STORM
    BNE :+
      LDA #2
      STA f_ras
  : JMP Commands

EmptyTable:
    JSR WaitForVBlank_L
    LDA #$24
    STA $2006
    LDA #0
    STA $2006
    LDX #4
    TAY
  : STA $2007
    INY
    BNE :-
    DEX
    BNE :-
    JMP MusicAndPad

TitleStart:                     ; the crystal, and every line of the logo still away
    LDX #TITLE_SPRITES*4-1
  : LDA f_oam, X
    STA oam, X
    DEX
    CPX #$FF
    BNE :-
    LDX #RIPPLE-1
  : LDA #0
    STA f_sx, X
    LDA #$29
    STA f_nt, X
    DEX
    BPL :-
    LDA #$28
    STA f_nt+RIPPLE-1
    STA f_nt+RIPPLE-2
    STA f_nt+RIPPLE-3
    STA f_nt                    ; (above the logo there is only the knight, who fades in)
    STA f_nt+1
    STA f_nt+2
    STA f_nt+3
    LDA #1
    STA f_ras
    RTS

; ----------------------------------------------------------------------------------- what moves
Effects:
    LDA f_fx
    ASL A
    TAX
    LDA e_code+1, X
    PHA
    LDA e_code, X
    PHA
    RTS
e_code:
    .word E_Still-1, E_Logo-1, E_Storm-1, E_Sand-1, E_Sea-1, E_Four-1, E_Sparks-1

E_Still:
    RTS

;;  The logo comes line by line from below, and each line swings until it is at rest.  Lines of f_sx: 0 = line 66;
;;  the logo has lines 70 to 111, the ribbon 120 to 143.
E_Logo:
    LDA f_t
    CMP #255
    BEQ @Ribbon                 ; (all at rest)
    INC f_t
    LDY #0                      ; from below
    LDX #111-66
  @Line:
    LDA f_t
    SEC
    SBC fw_start, Y
    BCC @Lines                  ; not yet, and those above neither
    CMP #96
    BCC @Swing
      LDA #0
      STA f_sx, X
      LDA #$28
      BNE @Set                  ; (always)
  @Swing:
    STX f_i
    TAX
    LDA fw_amp, X
    PHA
    LSR A                       ; * 32
    LSR A
    LSR A
    CLC
    ADC #>fw_wave
    STA f_p+1
    PLA
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    STA f_p
    TYA                         ; the place in the wave: by line and time
    STA f_n
    ASL A
    CLC
    ADC f_n
    SEC
    SBC f_t
    AND #31
    ORA f_p
    STA f_p
    STY f_n
    LDY #0
    LDA (f_p), Y
    LDY f_n
    LDX f_i
    STA f_sx, X
    CMP #$80
    LDA #$28                    ; to the left of the screen is the empty one
    ADC #0
  @Set:
    STA f_nt, X
    DEX
    INY
    CPY #42
    BNE @Line
  @Lines:
  @Ribbon:
    LDA f_rib
    BEQ @Done
    LDA f_t2
    CMP #255
    BEQ @Done
    INC f_t2
    LDX #120-66
    LDA f_t2
    STA f_n                     ; how long this line is on its way
  @Bar:
    LDY f_n
    CPY #64
    BCC :+
      LDY #63
  : LDA fw_slide, Y
    STA f_i
    TXA
    LSR A
    BCC @FromRight
      LDA f_i
      STA f_sx, X
      LDA #$28
      BNE @BarSet               ; (always)
  @FromRight:
    LDA #0
    SEC
    SBC f_i
    STA f_sx, X
    LDA f_i
    CMP #1
    LDA #$28
    ADC #0
  @BarSet:
    STA f_nt, X
    INX
    CPX #144-66
    BEQ @Done
    LDA f_n
    SEC
    SBC #4
    STA f_n
    BEQ @Done
    BCS @Bar
  @Done:
    RTS

;;  Clouds: three bands, the upper ones faster (as on the GBA: 1 1/2, 3/4 and 3/8 dots in a frame)
E_Storm:
    LDA f_x1
    CLC
    ADC #$80
    STA f_x1
    LDA f_x1+1
    ADC #1
    STA f_x1+1
    LDA f_x2
    CLC
    ADC #$C0
    STA f_x2
    BCC :+
      INC f_x2+1
  : LDA f_x3
    CLC
    ADC #$60
    STA f_x3
    BCC :+
      INC f_x3+1
  : RTS

;;  Sand: streaks across the desert
SandStart:
    LDX #SPARKS-1
    LDA #37
    STA f_n
  : LDA f_n
    STA f_px, X
    CLC
    ADC #97
    STA f_n
    TXA                         ; spread over the 128 lines
    ASL A
    ASL A
    ADC f_px, X
    AND #$7F
    CLC
    ADC #15
    STA f_py, X
    DEX
    BPL :-
E_Sand:
    LDX #SPARKS-1
    LDY #0
  @One:
    TXA
    AND #3
    CLC
    ADC #4                      ; 4 to 7 dots
    ADC f_px, X
    STA f_px, X
    STA oam_x, Y
    LDA f_py, X
    CLC
    ADC #2
    CMP #143
    BCC :+
      SBC #128
  : STA f_py, X
    STA oam_y, Y
    LDA #SPR_SAND
    STA oam_t, Y
    TXA
    AND #1
    STA oam_a, Y
    INY
    INY
    INY
    INY
    DEX
    BPL @One
    RTS

;;  The sea: its four tiles, one half every fourth frame
E_Sea:
    INC f_t
    LDA f_t
    AND #3
    BNE :+
      LDA f_sent                ; (not when a line of text is drawn)
      BNE @Later
      LDA f_t
      LSR A
      LSR A
      AND #$0F
      ORA #$80
      STA f_job
  : RTS
  @Later:
    DEC f_t
    RTS

SeaTiles:                       ; (in the blank) f_job: 8 pictures x 2 halves
    LDA f_job
    AND #$7F
    STA f_job
    LSR A                       ; which picture
    PHP
    LSR A                       ; * 64
    ROR A
    ROR A
    STA f_p                     ; (the bits 0, 1 at the top; bit 2 is the page)
    LDA f_job
    LSR A
    LSR A
    LSR A
    CLC
    ADC #>f_sea
    STA f_p+1
    LDA f_p
    AND #$C0
    PLP
    BCC :+
      ORA #$20
  : CLC
    ADC #<f_sea
    STA f_p
    BCC :+
      INC f_p+1
  : LDA f_job
    LSR A
    LDA #>(SEA_UP*16)
    LDX #<(SEA_UP*16)
    BCC :+
      LDA #>(SEA_LOW*16)
      LDX #<(SEA_LOW*16)
  : STA $2006
    STX $2006
    LDY #0
  : LDA (f_p), Y
    STA $2007
    INY
    CPY #32
    BNE :-
    RTS

;;  The four crystals go apart, around each other and together
E_Four:
    LDY #7
  : LDA (f_way), Y
    STA f_sx, Y                 ; (free here)
    DEY
    BPL :-
    LDA f_way                   ; the next frame; the last one stays
    CMP #<(f_ways + (WAY_N-1)*8)
    LDA f_way+1
    SBC #>(f_ways + (WAY_N-1)*8)
    BCS :+
      LDA f_way
      ADC #8
      STA f_way
      BCC :+
        INC f_way+1
  : LDA f_way                   ; colours: the order in front of each other is another one when they turn
    CMP #<(f_ways + (WAY_TURN+1)*8)
    LDA f_way+1
    SBC #>(f_ways + (WAY_TURN+1)*8)
    LDA #0
    ROL A
    ASL A
    ASL A
    STA f_p+1
    LDY #0
    LDX #0                      ; crystal * 2
  @Crystal:
    TXA
    PHA
    LDA f_sx, X
    STA f_n
    LDA f_sx+1, X
    STA f_i
    TXA
    LSR A
    ORA f_p+1
    TAX
    LDA t_four, X
    STA f_p                     ; its colours
    LDX #0
  @Sprite:
    LDA f_four, X
    CLC
    ADC f_i
    STA oam_y, Y
    LDA f_four+1, X
    STA oam_t, Y
    LDA f_p
    STA oam_a, Y
    LDA f_four+2, X
    CLC
    ADC f_n
    STA oam_x, Y
    INY
    INY
    INY
    INY
    INX
    INX
    INX
    CPX #FOUR_N*3
    BNE @Sprite
    PLA
    TAX
    INX
    INX
    CPX #8
    BNE @Crystal
    RTS
t_four:     .byte 0,2,1,3, 0,1,3,2       ; up, right, down, left: which one is the first, second...

E_Sparks:
    INC f_t
    LDX #SPARKS-1
    LDY #0
  @One:
    LDA f_py, X
    CMP #$F8
    BEQ @Gone
    LDA f_pxl, X
    CLC
    ADC f_spark, X
    STA f_pxl, X
    LDA f_px, X
    ADC f_spark+24, X
    STA f_px, X
    ROR A                       ; over the edge: the carry is not the sign of the speed
    EOR f_spark+24, X
    BMI @Off
    LDA f_pyl, X
    CLC
    ADC f_spark+48, X
    STA f_pyl, X
    LDA f_py, X
    ADC f_spark+72, X
    STA f_py, X
    CMP #8                      ; (not into the first and last lines: many screens hide them)
    BCC @Off
    CMP #224
    BCC @Show
  @Off:
    LDA #$F8
    STA f_py, X
  @Gone:
    LDA #$F8
  @Show:
    STA oam_y, Y
    LDA #SPR_STAR
    STA oam_t, Y
    LDA #0
    STA oam_a, Y
    LDA f_px, X
    STA oam_x, Y
    INY
    INY
    INY
    INY
    DEX
    BPL @One
    RTS

; ----------------------------------------------------------------------------------- the pictures
;;  Unpack: from f_p on (tools/pack.py) into the picture memory, until page f_top of f_heap is reached.  What is unpacked is
;;  kept at f_heap (the memory of the map, not in use yet), as later parts repeat earlier ones
;;  PowerOn: the memory is 0.  A console and each emulator have something else in it when they are switched on (QuickNES: $FF everywhere).
;;  The original cleared only a part of it, and its intro set the battle speed, which this film does not: with $FF each message of a
;;  battle was gone in four frames
PowerOn:
    LDY prg_bank
    LDA #0
    TAX
  : STA $0300, X
    STA $0400, X
    STA $0500, X
    STA $0600, X
    STA $0700, X
    INX
    BNE :-
    LDX #$7F                    ; and what is below the stack: where the cursors were (mem_menu) and the monsters of a battle
  : STA $0100, X
    DEX
    BPL :-
    LDX #<startintrocheck-1     ; ($F9 says that this was done)
  : STA $00, X
    DEX
    BNE :-
    STA $00
    STA respondrate
    STY prg_bank
    RTS

.segment "BANK_17"
Unpack:
    LDA $2002
    LDA f_d+1
    SEC
    SBC #>f_heap
    CLC
    ADC f_q
    STA $2006
    LDA f_d
    STA $2006
  @Next:
    LDY #0
    LDA (f_p), Y
    INC f_p
    BNE :+
      INC f_p+1
  : CMP #$40
    BCS @Again
      TAX                       ; bytes
    : LDA (f_p), Y
      STA (f_d), Y
      STA $2007
      INY
      DEX
      BPL :-
      TYA
      BNE @Read                 ; (always)
  @Again:
    CMP #$80
    BCS @Copy
      SBC #$40-3-1              ; (C is clear) a byte, n times
      TAX
      LDA (f_p), Y
    : STA (f_d), Y
      STA $2007
      INY
      DEX
      BNE :-
      LDA #1
  @Read:                        ; A bytes were read, Y were written
    CLC
    ADC f_p
    STA f_p
    BCC :+
      INC f_p+1
  : TYA
    CLC
    ADC f_d
    STA f_d
    BCC @Next
    INC f_d+1
    LDA f_d+1
    CMP f_top
    BCC @Next
    RTS
  @Copy:                        ; something from before
    STA f_m
    AND #$0F
    ORA #>f_heap
    STA f_m+1
    LDA f_m
    LSR A
    LSR A
    LSR A
    LSR A
    AND #7
    CMP #7
    BCS :+
      ADC #3
      TAX
      LDA (f_p), Y
      STA f_m
      LDA #1
      BNE @Bytes                ; (always)
  : LDA (f_p), Y
    STA f_m
    INY
    LDA (f_p), Y
    CLC
    ADC #10
    TAX
    LDA #2
  @Bytes:
    PHA
    LDY #0
  : LDA (f_m), Y
    STA (f_d), Y
    STA $2007
    INY
    DEX
    BNE :-
    PLA
    BNE @Read                   ; (always)

f_z1:       .incbin "gba/film_1.z"
f_z1n:      .incbin "gba/film_1n.z"
f_z2:       .incbin "gba/film_2.z"
f_z2n:      .incbin "gba/film_2n.z"
f_z3:       .incbin "gba/film_3.z"
f_z3n:      .incbin "gba/film_3n.z"
f_z0:       .incbin "gba/film_0.z"
f_z0n:      .incbin "gba/film_0n.z"
f_z0hi:     .incbin "gba/film_0hi.z"
f_z4:       .incbin "gba/film_4.z"
f_z4n:      .incbin "gba/film_4n.z"
f_zspr:     .incbin "gba/film_spr.z"
f_z5:       .incbin "gba/film_5.z"
f_z5n:      .incbin "gba/film_5n.z"
f_ztitle:   .incbin "gba/film_title.z"
f_ztitlen:  .incbin "gba/film_titlen.z"
f_zcrystal: .incbin "gba/film_crystal.z"
