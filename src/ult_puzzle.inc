;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  FF1 Ultimate: the 15 Puzzle as in Dawn of Souls (its code: 0x3C144-0x3E500).  On the ship: hold A, press B 23 times.
;;
;;  The NES had the puzzle with a fixed prize.  Dawn of Souls asks first, has a clock, keeps the three best times and
;;  how often one played and won, shows the pieces that are in their place in red, and gives a prize for a record
;;  and a small one for each time it is solved.  Included in the free part of bank 0A (data_banks.asm).

.include "text.inc"
.import FarJsr, WaitForVBlank_L, CallMusicPlay, UpdateJoy, ClearOAM, DrawBox, DrawPalette, DrawCursor, LoadBatSprCHRPalettes
.import MiniGame_LoadCHR, U_PuzzleSlide, U_PuzzleShuffle, U_PuzzleSolved, U_PuzzleCursor, U_PuzzleBeep, U_PuzzleCount, U_PuzzleRecord, U_PuzzleGive      ; (bank 0D, where the puzzle of the NES was)
.export U_Puzzle, U_PuzzleFrame

.include "ult_puzzle_vars.inc"

U_Puzzle:
    LDA #0
    STA $2001
    STA $4015
    STA menustall
    LDA #$08
    STA soft2000
    FARJSR LoadBatSprCHRPalettes       ; the hand
    FARJSR MiniGame_LoadCHR     ; the pieces, over the pictures of the classes, and the colours of the evening
    LDX #$0F
  : LDA @Colours, X
    STA cur_pal+$10, X
    DEX
    BPL :-
    LDA #2
    STA box_x
    STA box_y
    LDA #28
    STA box_wd
    LDA #14
    STA box_ht
    JSR DrawBox
    LDX #0                      ; the squares behind the box get the colours of the text
  @Attr:
    JSR @AttrAt
    LDA $2007
    LDA $2007
    ORA @Box, X
    PHA
    JSR @AttrAt
    PLA
    STA $2007
    INX
    CPX #32
    BNE @Attr
    LDA #0
    STA pz_run
    STA cursor
    JSR NoButtons
    LDX #<T_Clock
    LDY #>T_Clock
    JSR Line
    JSR WaitForVBlank_L
    JSR DrawPalette
    LDA soft2000
    STA $2000
    LDA #$1E
    STA $2001

  @Again:
    LDA #PZ_TUNE
    STA music_track
    LDX #<T_Play
    LDY #>T_Play
    LDA #0
    JSR Ask
    BCC :+
      RTS
  : JSR Clean
    LDA #0
    STA pz_time
    STA pz_time+1
    STA pz_time+2
    LDX #pz_played-pz_won
    FARJSR U_PuzzleCount
    FARJSR U_PuzzleShuffle
    LDA #$C0
    STA pz_run
    JSR Help
  @Loop:
    JSR Frame
    JSR Pieces
    FARJSR U_PuzzleCursor
    LDA joy_a
    BEQ @NoA
      LDA #0
      STA joy_a
      JSR AllPieces
      FARJSR U_PuzzleSlide
      FARJSR U_PuzzleSolved
      BCS @Won
  @NoA:
    LDA joy_start
    BEQ @NoStart
      LDA #$40                  ; the best times; the clock stands still
      STA pz_run
      JSR AllPieces
      JSR Table
      LDX #<T_Continue
      LDY #>T_Continue
      JSR Message
      JSR NoButtons
    : JSR Frame
      LDA joy_a
      ORA joy_start
      BEQ :-
      JSR Clean
      JMP @On
  @NoStart:
    LDA joy_b
    BEQ @Loop
      LDA #$40
      STA pz_run
      LDX #<T_Exit
      LDY #>T_Exit
      LDA #1
      JSR Ask
      BCS @On
      RTS
  @On:
    JSR NoButtons
    LDA #$C0
    STA pz_run
    JSR Help
    JMP @Loop

  @Won:
    LDA #PZ_WON
    STA music_track
    LDA #$40
    STA pz_run
    LDA #$80                    ; (no piece is at the cursor)
    STA cursor
    JSR Pieces
    LDX #0
    FARJSR U_PuzzleCount
    FARJSR U_PuzzleRecord
    JSR Table
    LDA pz_rank
    CMP #3
    BEQ @Small
      LDX #<T_Empty1            ; "You broke the 1st place"
      LDY #>T_Empty1
      JSR Message
      LDX #<T_Broke
      LDY #>T_Broke
      JSR Load
      LDA pz_rank
      ASL A
      TAX
      LDA T_Times, X
      STA tmp
      LDA T_Times+1, X
      STA tmp+1
      LDY #4
    : LDA (tmp), Y
      STA pz_buf+12, Y
      DEY
      CPY #2
      BCS :-
      JSR Show
      LDX #<T_Record
      LDY #>T_Record
      JSR Put
      JSR Wait
  @Small:
    JSR Prizes
    JSR Wait
    JMP @Again                  ; (the times stay on the screen)

  @AttrAt:
    LDA $2002
    LDA #$23
    STA $2006
    TXA
    ORA #$C0
    STA $2006
    RTS
  @Box:
    .byte $C0, $F0, $F0, $F0, $F0, $F0, $F0, $30
    .repeat 3
      .byte $CC, $FF, $FF, $FF, $FF, $FF, $FF, $33
    .endrepeat
  @Colours:
    .byte $0F,$0F,$15,$30,  $0F,$0F,$11,$30,  $0F,$0F,$0F,$30,  $0F,$30,$10,$00     ; in place, not in place, -, the hand


;;  one frame: sprites, the clock, the music, the pad
U_PuzzleFrame:
Frame:
    BIT pz_run
    BPL @Stop
      INC pz_time               ; (up to 99:59.98)
      BNE @Stop
      INC pz_time+1
      BNE @Stop
      INC pz_time+2
  @Stop:
    LDA pz_time+2
    CMP #^360000
    BCC @InTime
    LDA pz_time+1
    CMP #>360000
    BCC @InTime
    LDA pz_time
    CMP #<360000
    BCC @InTime
      LDA #<359999
      STA pz_time
      LDA #>359999
      STA pz_time+1
  @InTime:
    LDX #2
  : LDA pz_time, X
    STA pz_t, X
    DEX
    BPL :-
    LDX #0
    JSR Clock
    LDA #0
    STA pz_buf+8
    LDA #$20                    ; row 3, column 21
    STA pz_at
    LDA #$75
    STA pz_at+1
;;  the line pz_buf to pz_at, in the next vblank
Show:
    JSR WaitForVBlank_L
    LDA #>oam
    STA $4014
    LDA $2002
    LDA pz_at
    STA $2006
    LDA pz_at+1
    STA $2006
    LDX #0
  : LDA pz_buf, X
    BEQ :+
    STA $2007
    INX
    BNE :-
  : LDA #0
    STA $2006
    STA $2006
    LDA soft2000
    STA $2000
    LDA #0
    STA $2005
    STA $2005
    LDA #<.BANK(U_Puzzle)
    STA cur_bank
    JSR CallMusicPlay
    INC framecounter
    JMP UpdateJoy

;;  the text at Y,X (where, letters, 0) to the screen: Line in the buffer only and at once, Put in a frame
Line:
    JSR Load
    LDA $2002
    LDA pz_at
    STA $2006
    LDA pz_at+1
    STA $2006
    LDX #0
  : LDA pz_buf, X
    BEQ :+
    STA $2007
    INX
    BNE :-
  : RTS
Put:
    JSR Load
    JMP Show
Load:
    STX tmp
    STY tmp+1
    LDY #0
    LDA (tmp), Y
    STA pz_at
    INY
    LDA (tmp), Y
    STA pz_at+1
    INY
    LDX #0
  @Letter:
    LDA (tmp), Y
    CMP #32
    BCS @Put
    STA pz_i                    ; (so many spaces; 0 = the end)
    CMP #0
    BEQ @Put
      LDA #$FF
    : STA pz_buf, X
      INX
      DEC pz_i
      BNE :-
      INY
      BNE @Letter
  @Put:
    STA pz_buf, X
    INX
    INY
    CMP #0
    BNE @Letter
    RTS

;;  the first line of a message; the second one is emptied
Message:
    TXA
    PHA
    TYA
    PHA
    LDX #<T_Empty2
    LDY #>T_Empty2
    JSR Put
    LDX #<T_Empty1
    LDY #>T_Empty1
    JSR Put
    PLA
    TAY
    PLA
    TAX
    JMP Put

Help:
    LDX #<T_Help
    LDY #>T_Help
    JSR Message
    LDX #<T_Best
    LDY #>T_Best
    JMP Put

;;  the table of the best times goes away
Clean:
    LDA #7
    STA pz_n
  @Row:
    LDX #<T_Row
    LDY #>T_Row
    JSR Load
    JSR @At
    JSR Show
    DEC pz_n
    BNE @Row
    RTS
  @At:                          ; line pz_n (1-7) of the table: rows 5-11
    LDA pz_n
    CLC
    ADC #4
    STA pz_i
    LSR A
    LSR A
    LSR A
    ORA #$20
    STA pz_at
    LDA pz_i
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ORA #12
    STA pz_at+1
    RTS

;;  a question (text at Y,X), the hand on answer A.  C set = No, or B
Ask:
    STA pz_cur
    JSR NoButtons
    JSR Message
    LDA joy
    AND #$0F
    STA joy_prevdir
  @Loop:
    JSR ClearOAM
    LDA #104-4
    STA spr_y
    LDX pz_cur
    LDA @X, X
    STA spr_x
    JSR DrawCursor
    JSR Frame
    LDA joy
    AND #$0F
    CMP joy_prevdir
    BEQ :+
    STA joy_prevdir
    CMP #0
    BEQ :+
      LDA pz_cur
      EOR #1
      STA pz_cur
      FARJSR U_PuzzleBeep
  : LDA joy_b
    BNE @No
    LDA joy_a
    BEQ @Loop
    LDA pz_cur
    BNE @No
      CLC
      BCC @Done
  @No:
      SEC
  @Done:
    PHP
    JSR ClearOAM
    LDA #0
    STA joy_a
    STA joy_b
    PLP
    RTS
  @X: .byte 19*8, 25*8

NoButtons:
    LDA #0
    STA joy_a
    STA joy_b
    STA joy_start
    RTS

;;  until A
Wait:
    JSR NoButtons
  : JSR Frame
    LDA joy_a
    BEQ :-
    BNE NoButtons               ; (always)

InPlace:                        ; Z set = the piece in slot X is the right one
    TXA
    CLC
    ADC #1
    CMP puzzle, X
    RTS

;;  all pieces are seen (none of them blinks)
AllPieces:
    LDA cursor
    PHA
    LDA #$80
    STA cursor
    JSR Pieces
    PLA
    STA cursor
    RTS

;;  the sprites of the pieces: red numbers = in place; the one at the cursor blinks
Pieces:
    LDX #0
    STX pz_i
  @Slot:
    LDA pz_i
    AND #3
    ASL A
    ASL A
    ASL A
    ASL A
    ADC #3*8
    STA spr_x
    LDA pz_i
    AND #$0C
    ASL A
    ASL A
    ADC #4*8-1
    STA spr_y
    LDX pz_i
    LDA puzzle, X
    BNE :+
      LDA #$EF                  ; (the empty place: below the picture)
      STA spr_y
  : ASL A
    ASL A
    STA tmp                     ; its first picture
    JSR InPlace
    BEQ :+
      LDA #1
      BNE :++
  : LDA #0
  : CPX cursor
    BNE :+
      STA tmp+1
      LDA framecounter
      AND #4
      ASL A
      ASL A
      ASL A
      ORA tmp+1
  : STA tmp+1
    TXA
    ASL A
    ASL A
    ASL A
    ASL A
    TAX
    LDY #0
  @Quarter:
    LDA spr_y
    CLC
    ADC @Dy, Y
    STA oam_y, X
    LDA tmp
    STA oam_t, X
    INC tmp
    LDA tmp+1
    STA oam_a, X
    LDA spr_x
    CLC
    ADC @Dx, Y
    STA oam_x, X
    INX
    INX
    INX
    INX
    INY
    CPY #4
    BNE @Quarter
    INC pz_i
    LDA pz_i
    CMP #16
    BNE @Slot
    RTS
  @Dx: .byte 0, 8, 0, 8
  @Dy: .byte 0, 0, 8, 8

;;  best times, times won and played, win rate
Table:
    LDX #0
  @Time:
    STX pz_n
    LDY T_Times+1, X
    LDA T_Times, X
    TAX
    JSR Load
    LDX pz_n                    ; (0, 2, 4)
    TXA
    LSR A
    CLC
    ADC pz_n
    TAX                         ; 0, 3, 6
    LDY #0
  : LDA pz_best, X
    STA pz_t, Y
    INX
    INY
    CPY #3
    BNE :-
    LDX #9
    JSR Clock
    JSR Show
    LDX pz_n
    INX
    INX
    CPX #6
    BNE @Time
    LDX #<T_Won
    LDY #>T_Won
    JSR Load
    LDX #0
    JSR Number
    LDX #<T_Played
    LDY #>T_Played
    JSR Load
    LDX #pz_played-pz_won
    JSR Number
    LDX #<T_Rate                ; won * 100 / played
    LDY #>T_Rate
    JSR Load
    LDA #0
    STA pz_t
    STA pz_t+1
    STA pz_acc
    STA pz_acc+1
    LDA pz_played
    ORA pz_played+1
    BEQ @Rate
    LDX #100
  @Part:
    LDA pz_acc
    CLC
    ADC pz_won
    STA pz_acc
    LDA pz_acc+1
    ADC pz_won+1
    STA pz_acc+1
    LDA pz_acc
    SEC
    SBC pz_played
    TAY
    LDA pz_acc+1
    SBC pz_played+1
    BCC :+
      STA pz_acc+1
      STY pz_acc
      INC pz_t
  : DEX
    BNE @Part
  @Rate:
    LDX #12
    BNE Number3

;;  the number at pz_won+X into the line, columns 13-16
Number:
    LDA pz_won, X
    STA pz_t
    LDA pz_won+1, X
    STA pz_t+1
    LDX #13
Number3:                        ; pz_t, 4 digits from column X on; empty ones stay as they are
    STX pz_i
    LDY #0
    STY pz_step                 ; (nothing written yet)
  @Digit:
    LDX #0
  : LDA pz_t
    SEC
    SBC @Lo, Y
    PHA
    LDA pz_t+1
    SBC @Hi, Y
    BCC :+
    STA pz_t+1
    PLA
    STA pz_t
    INX
    BNE :-
  : PLA
    TXA
    ORA pz_step
    BNE :+
    CPY #3
    BNE @Skip                   ; (a 0 in front; the last one is written)
  : INC pz_step
    TXA
    LDX pz_i
    ORA #$80
    STA pz_buf, X
  @Skip:
    INC pz_i
    INY
    CPY #4
    BNE @Digit
    JMP Show
  @Lo: .byte <1000, <100, <10, <1
  @Hi: .byte >1000, >100, >10, >1

;;  pz_t (frames) as 00:00.00 to pz_buf+X
Clock:
    LDY #0
  : LDA pz_t                    ; minutes
    SEC
    SBC #<3600
    STA tmp
    LDA pz_t+1
    SBC #>3600
    STA tmp+1
    LDA pz_t+2
    SBC #0
    BCC :+
    STA pz_t+2
    LDA tmp
    STA pz_t
    LDA tmp+1
    STA pz_t+1
    INY
    BNE :-
  : JSR Two
    LDA #$C6                    ; :
    STA pz_buf-1, X
    LDY #0
  : LDA pz_t                    ; seconds
    SEC
    SBC #60
    STA tmp
    LDA pz_t+1
    SBC #0
    BCC :+
    STA pz_t+1
    LDA tmp
    STA pz_t
    INY
    BNE :-
  : JSR Two
    LDA #$C0                    ; .
    STA pz_buf-1, X
    LDY pz_t                    ; hundredths: frames * 5 / 3
    TYA
    ASL A
  : SEC
    SBC #3
    BCC Two
    INY
    BNE :-
Two:                            ; Y as two digits to pz_buf+X, X + 3
    LDA #$80
    STA pz_buf, X
    TYA
  : CMP #10
    BCC :+
    SBC #10
    INC pz_buf, X
    BNE :-
  : ORA #$80
    STA pz_buf+1, X
    INX
    INX
    INX
    RTS

;;  what one gets: for a record something from its list, and always something from the last one
Prizes:
    LDX #<T_Prizes
    LDY #>T_Prizes
    JSR Message
    LDX #<T_Prizes
    LDY #>T_Prizes
    JSR Load
    LDA pz_rank
    CMP #3
    BEQ @Small
      FARJSR U_PuzzleGive
      JSR Show
      LDX #<T_Prize2
      LDY #>T_Prize2
      JSR Load
  @Small:
    LDA #3
    FARJSR U_PuzzleGive
    JMP Show
.macro PZ_AT row, col
    .byte $20 | (row >> 3), <(row << 5) | col
.endmacro

;;  where, the letters; 1-31 = so many spaces, 0 = the end
T_Clock:    PZ_AT 3, 12
            .byte "Time", 0
T_Row:      PZ_AT 6, 12
            .byte 17, 0
T_First:    PZ_AT 5, 12
            .byte "1st", 14, 0
T_Second:   PZ_AT 6, 12
            .byte "2nd", 14, 0
T_Third:    PZ_AT 7, 12
            .byte "3rd", 14, 0
T_Won:      PZ_AT 9, 12
            .byte "Times Won", 8, 0
T_Played:   PZ_AT 10, 12
            .byte "Times Played", 5, 0
T_Rate:     PZ_AT 11, 12
            .byte "Win Rate", 8, "%", 0
T_Times:    .word T_First, T_Second, T_Third
T_Empty1:   PZ_AT 13, 3
            .byte 26, 0
T_Empty2:   PZ_AT 14, 3
            .byte 26, 0
T_Play:     PZ_AT 13, 3
            .byte "Play 15 Puzzle?", 3, "Yes", 3, "No", 0
T_Exit:     PZ_AT 13, 3
            .byte "Exit 15 Puzzle?", 3, "Yes", 3, "No", 0
T_Help:     PZ_AT 13, 3
            .byte "A: Confirm", 3, "B: Exit", 0
T_Best:     PZ_AT 14, 3
            .byte "START: Best", 0
T_Continue: PZ_AT 13, 3
            .byte "A: Continue", 0
T_Broke:    PZ_AT 13, 3
            .byte "You broke the", 5, "place", 0
T_Record:   PZ_AT 14, 3
            .byte "record!", 0
T_Prizes:   PZ_AT 13, 3
            .byte "Prizes:", 17, 0
T_Prize2:   PZ_AT 14, 3
            .byte 24, 0
