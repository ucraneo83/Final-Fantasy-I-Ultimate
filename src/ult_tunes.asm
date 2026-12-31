.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  FF1 Ultimate: the music that Dawn of Souls added: for battles (Mini Boss Battle, Boss Battle A and B, Last Boss), and Church,
;;  The Ruined Castle, Build that Bridge!, Restoration of the Crystals and Into the Depths.  (Inn, Game Over and The Lute are the original's
;;  own: the music of the shops, $52 and the Prelude)
;;
;;    tools/tunes.py arranges it for the voices of the original's songs, with their curves, and says how the data look.  music_track = $60-$6B starts one of them (a number
;;  below $60 is a track of the original, which ends it); CallMusicPlay comes here in every frame while one plays.  It uses the
;;  memory of the original's channels, which are silent then.

.export U_Tune, U_Tune2, U_BattleTrack

t_ptr       = $B0               ; 4 * 2: where each voice is
t_ret       = $B8               ; 4 * 2: where it goes on after a phrase (high byte 0: it is in none)
t_len       = $C0               ; 4: ticks left of its note (/ 3)
t_new       = $C4               ; 4: the length of the next notes
t_note      = $C8               ; 4
t_snd       = $CC               ; 4: its curve
t_age       = $D0               ; 4: how far it is in the curve (steps * 8)
t_old       = $D4               ; 3: the high byte of the period that was written last ($FF: write it again)
t_speed     = $D7               ; 2: ticks in a frame * 256
t_frac      = $D9
t_bar       = $DA               ; steps to the next beat (24 ticks)
t_bars      = $DB               ; beats
t_base      = $DC               ; 2
t_third     = $DE               ; ticks (0-2) that are not a whole step yet
t_p         = tmp               ; 2: (as the original's player: only what it uses, too, and never tmp+$A-$D,
                                ;  where the text box and the fading colours count while music plays)
t_n         = tmp+8             ; 2

.segment "BANK_15"

;;  U_BattleTrack: A = the music for battle btlformation
U_BattleTrack:
    LDA soc_btl
    BNE @Soc
    LDA btlformation
    AND #$7F
    SEC
    SBC #$73                    ; the fiends, Chaos, the vampire, Astos, (the pirates), Garland
    BCC @Common
    TAX
    LDA @Track, X
    RTS
  @Soc:                         ; (the bosses are the first ones of each dungeon)
    LDX soc_dun
    LDA btlformation
    CMP @Bosses, X
    BCS @Common
    LDA @Dungeon, X
    RTS
  @Common:
    LDA #$50
    RTS
  @Track:   .byte $61, $62, $61, $62, $62, $61, $62, $61, $63, $60, $60, $50, $60
  @Bosses:  .byte 4, 5, 5, 4    ; (in Lifespring Grotto the fifth is Gilgamesh, too)
  @Dungeon: .byte $61, $62, $61, $62

.scope TunesA
TUNE_BANK = 1
TUNE_MASK = 3
.include "tuneplay.inc"
lut_TuneLo: .byte <Tune0, <Tune1, <Tune2, <Tune3
lut_TuneHi: .byte >Tune0, >Tune1, >Tune2, >Tune3
.endscope
U_Tune:
    JMP TunesA::Frame

Tune0: .incbin "gba/tune_mini.bin"
Tune1: .incbin "gba/tune_boss_a.bin"
Tune2: .incbin "gba/tune_boss_b.bin"
Tune3: .incbin "gba/tune_last.bin"

.segment "BANK_14"
.scope TunesB
TUNE_BANK = 2
TUNE_MASK = 7
.include "tuneplay.inc"
lut_TuneLo: .byte <Tune8, 0, <TuneA, <TuneB, <Tune4, 0, <Tune6, 0      ; ($68-$6B, $64-$67; Inn, Game Over and the lute are the original's $4F, $52, $41)
lut_TuneHi: .byte >Tune8, 0, >TuneA, >TuneB, >Tune4, 0, >Tune6, 0
.endscope
U_Tune2:
    JMP TunesB::Frame

Tune4: .incbin "gba/tune_church.bin"
Tune6: .incbin "gba/tune_ruined.bin"
Tune8: .incbin "gba/tune_bridge.bin"
TuneA: .incbin "gba/tune_restore.bin"
TuneB: .incbin "gba/tune_depths.bin"
