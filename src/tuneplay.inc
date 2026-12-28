;;  The player of ult_tunes.asm: once in each of the two banks with tunes, in a scope of its own.  TUNE_BANK = 1 or 2,
;;  lut_TuneLo, lut_TuneHi = where its tunes are

;;  one frame of it
Frame:
    INC play_time               ; (as PlayTimeAndMusic does with the original's)
    LDA play_time
    CMP #60
    BCC @Music
      LDA #0
      STA play_time
      INC play_time+1
      LDA play_time+1
      CMP #60
      BCC @Music
        LDA #0
        STA play_time+1
        INC play_time+2
        LDA play_time+2
        CMP #60
        BCC @Music
          LDA #0
          STA play_time+2
          INC play_time+3
  @Music:
    LDA music_track
    BEQ :+
      JSR Start
  : LDA t_third                 ; how many ticks have gone
    STA t_n
    CLC
    LDA t_frac
    ADC t_speed
    STA t_frac
    LDA t_n
    ADC t_speed+1
    CMP #3                      ; (three make a step)
    BCC @Same
      SBC #3
      STA t_third
      JSR Step
      JMP @Play
  @Same:
    STA t_third
  @Play:
    LDX #3
  : JSR Voice
    DEX
    BPL :-
    LDA sq2_sfx
    BEQ :+
      DEC sq2_sfx
  : RTS

Start:                          ; number A of the tunes ($60...)
    AND #TUNE_MASK
    TAX
    LDA lut_TuneLo, X
    STA t_base
    LDA lut_TuneHi, X
    STA t_base+1
    LDA #0
    STA music_track
    STA sq2_sfx
    LDX #$2F
  : STA $B0, X                  ; (not t_base)
    CPX #t_base+2-$B0
    BNE :+
      DEX
      DEX
  : DEX
    BPL :--
    LDA #TUNE_BANK
    STA tune_on
    LDX #3
  @Voice:
    TXA
    ASL A
    TAY
    CLC
    LDA (t_base), Y
    ADC t_base
    STA t_ptr, Y
    INY
    LDA (t_base), Y
    ADC t_base+1
    STA t_ptr, Y
    LDA #1
    STA t_len, X
    DEX
    BPL @Voice
    LDA #$FF
    STA t_old
    STA t_old+1
    STA t_old+2
    LDA #1                      ; the first beat begins
    STA t_bar
    LDA #$FF
    STA t_bars
    LDA #$30
    STA $4000
    STA $4004
    STA $400C
    LDA #$80
    STA $4008
    LDA #$08
    STA $4001
    STA $4005
    LDA #$0F
    STA $4015
    LDA #2                      ; the first step comes in the first frame
    STA t_third
    LDA #1
    STA t_speed+1
    RTS

Step:                           ; 3 ticks: the beats (for the speed), and the voices whose note is over
    DEC t_bar
    BNE @Notes
      LDA #8
      STA t_bar
      INC t_bars
      JSR Speed
  @Notes:
    LDX #3
  : DEC t_len, X
    BNE :+
      JSR Read
  : DEX
    BPL :--
    RTS

Speed:                          ; of beat t_bars: the last one that begins there or before (behind the addresses of the phrases)
    LDY #8
    LDA (t_base), Y
    ASL A
    ADC #10
    TAY
  @One:
    LDA (t_base), Y
    CMP #$FF
    BEQ @Exit
    CMP t_bars
    BEQ :+
    BCS @Exit
  : INY
    LDA (t_base), Y
    STA t_speed
    INY
    LDA (t_base), Y
    STA t_speed+1
    INY
    BNE @One                    ; (always)
  @Exit:
    RTS

Read:                           ; the next note of voice X
    TXA
    ASL A
    TAY
    LDA t_ptr, Y
    STA t_p
    LDA t_ptr+1, Y
    STA t_p+1
  @Next:
    LDY #0
    LDA (t_p), Y
    INC t_p
    BNE :+
      INC t_p+1
  : CMP #$40
    BCS :+
      JMP @Note
  :
    CMP #$80
    BCC @Length
    CMP #$C0
    BCC @Phrase
    CMP #$E0
    BCC @Sound
    BEQ @Back
      SEC                       ; the loop: so many bytes back from here ($E1)
      LDA t_p
      SBC #1
      STA t_n
      LDA t_p+1
      SBC #0
      STA t_n+1
      SEC
      LDA t_n
      SBC (t_p), Y
      PHA
      INY
      LDA t_n+1
      SBC (t_p), Y
      STA t_p+1
      PLA
      STA t_p
      CPX #0                    ; (the last voice to come here: the beats begin again, too)
      BNE @Next
      LDY #9
      LDA (t_base), Y
      STA t_bars
      CMP #$FF
      BNE :+                    ; (once: the music of the map again)
        LDA dlgmusic_backup
        STA music_track
        LDA #0
        STA tune_on
    : LDA #8
      STA t_bar
      JSR Speed
      JMP @Next
  @Length:
    AND #$3F
    CLC
    ADC #1
    STA t_new, X
    BNE @Next                   ; (always)
  @Sound:
    AND #$1F
    STA t_snd, X
    JMP @Next
  @Phrase:
    AND #$3F
    ASL A
    ADC #10
    PHA
    TXA
    ASL A
    TAY
    LDA t_p
    STA t_ret, Y
    LDA t_p+1
    STA t_ret+1, Y
    PLA
    TAY
    CLC
    LDA (t_base), Y
    ADC t_base
    STA t_p
    INY
    LDA (t_base), Y
    ADC t_base+1
    STA t_p+1
    JMP @Next
  @Back:                        ; the phrase is over
    TXA
    ASL A
    TAY
    LDA t_ret, Y
    STA t_p
    LDA t_ret+1, Y
    STA t_p+1
    JMP @Next
  @Note:
    CMP #$3F                    ; (the same goes on)
    BEQ :+
      STA t_note, X
      LDA #0
      STA t_age, X
      LDA #$FF
      CPX #3
      BEQ :+
        STA t_old, X
  : LDA t_new, X
    STA t_len, X
    TXA
    ASL A
    TAY
    LDA t_p
    STA t_ptr, Y
    LDA t_p+1
    STA t_ptr+1, Y
    RTS

Voice:                          ; voice X to its registers.  X kept
    CPX #3                      ; (the fourth only counts: the original's songs have no drums)
    BNE :+
      RTS
  : LDA t_note, X
    BEQ @Quiet
    LDA t_age, X                ; how loud: the original's curve (32 steps, the last one stays), at the speed of this one
    LSR A
    LSR A
    LSR A
    LDY t_snd, X
    CLC
    ADC lut_CurveAt, Y
    PHA
    LDA t_age, X
    CLC
    ADC lut_CurveSpeed, Y
    BCC :+
      LDA #$FF
  : STA t_age, X
    PLA
    TAY
    LDA lut_Curves, Y
    CPX #2
    BEQ @Tri
    ORA lut_Duty, X
    BNE @Write                  ; (always)
  @Tri:
    LDA #$FF
    BNE @Write
  @Quiet:
    LDA #$30
    CPX #2
    BNE @Write
      LDA #$80
  @Write:
    PHA
    CPX #1                      ; (a sound of the battle has the second square wave)
    BNE :+
    LDA sq2_sfx
    BEQ :+
      PLA
      LDA #$FF
      STA t_old+1
      RTS
  : TXA
    ASL A
    ASL A
    TAY
    PLA
    STA $4000, Y
    LDA t_note, X
    BEQ @Exit
    STY t_n                     ; the period: of the lowest octave, halved for each one above
    SEC
    SBC #1                      ; (key 33, number 1, is the first one in the table)
    LDY #$FF
  : INY
    SEC
    SBC #12
    BCS :-
    ADC #12
    STY t_p
    ASL A
    TAY
    LDA lut_Period+1, Y
    STA t_p+1
    LDA lut_Period, Y
    LDY t_p
    BEQ @Low
  : LSR t_p+1
    ROR A
    DEY
    BNE :-
    ADC #0                      ; (rounded)
    BCC @Low
      INC t_p+1
  @Low:
    SEC
    SBC #1
    BCS :+
      DEC t_p+1
  : LDY t_n
    STA $4002, Y
    LDA t_p+1                   ; (the high byte only if it is another one: it starts the wave anew)
    CMP t_old, X
    BEQ @Exit
      STA t_old, X
      ORA #$08
      STA $4003, Y
  @Exit:
    RTS

lut_Duty: .byte $70, $30        ; 25% and 12.5%, as in the original's songs
lut_Curves: .incbin "gba/tune_curves.bin"
lut_CurveAt = lut_Curves + 7*32
lut_CurveSpeed = lut_CurveAt + 12

lut_Period:                     ; keys 33-44 (A, 55 Hz...): 1789773 / 16 / frequency
    .word 2034, 1920, 1812, 1710, 1614, 1524, 1438, 1357, 1281, 1209, 1141, 1077
