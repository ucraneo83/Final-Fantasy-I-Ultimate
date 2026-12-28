;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  FF1 Ultimate: the 15 Puzzle (ult_puzzle.inc), the parts that are in bank 0D

;;  the pieces between the cursor and the empty place move, if they are in one line
U_PuzzleSlide:
    LDX #15
  : LDA puzzle, X
    BEQ :+
    DEX
    BPL :-
  : STX pz_empty
    TXA
    EOR cursor
    AND #3
    BEQ @Column
    TXA
    EOR cursor
    AND #$0C
    BNE @Never
      LDA #1
      BNE @Go
  @Never:
      LDA #%00111100            ; (the sound of the NES for it)
      LDX #%10001100
      LDY #$70
      JSR Sound
      LDA #0
      STA $4007
      RTS
  @Column:
    LDA #4
  @Go:                          ; A = from one to the next, away from the empty place
    LDY #0
    CPX cursor
    BCC :+
      EOR #$FF
      CLC
      ADC #1
      LDY #1
  : STA pz_step
    LSR A                       ; direction in which they slide: 0 = left, 1 = right, 2 = up, 3 = down
    BCS :+
      INY
      INY
  : STY pz_dir
    LDA #<-1
    LDX #3
  : STA pz_moved, X
    DEX
    BPL :-
    LDY #0
    LDX pz_empty
  @Piece:
    TXA
    CLC
    ADC pz_step
    STA pz_moved, Y
    INY
    STA pz_i
    TAX
    LDA puzzle, X               ; the next one comes here
    PHA
    TXA
    SEC
    SBC pz_step
    TAX
    PLA
    STA puzzle, X
    LDX pz_i
    CPX cursor
    BNE @Piece
    LDA #0
    STA puzzle, X

    LDA #<-1                    ; (all are seen while they move)
    STA cursor
    LDA #8
    STA pz_n
  @Frame:
    LDY #3
  : LDA pz_moved, Y
    BMI :+
    JSR @Shift
  : DEY
    BPL :--
    FARJSR U_PuzzleFrame
    DEC pz_n
    BNE @Frame
    LDA pz_empty                ; the cursor stays on a piece: on the one that came to the empty place
    STA cursor
    JMP Clack
  @Shift:                       ; the four sprites of slot A, two dots
    ASL A
    ASL A
    ASL A
    ASL A
    TAX
    TYA
    PHA
    LDY pz_dir
    LDA @Axis, Y
    STA pz_i
    TXA
    CLC
    ADC pz_i
    TAX
    LDA #4
    STA pz_i
  : LDA oam, X
    CLC
    ADC @By, Y
    STA oam, X
    INX
    INX
    INX
    INX
    DEC pz_i
    BNE :-
    PLA
    TAY
    RTS
  @Axis: .byte 3, 3, 0, 0
  @By:   .byte <-2, 2, <-2, 2

Clack:                          ; a piece has reached its place
    LDA #%10111000
    LDX #%10000100
    LDY #$60
Sound:
    STA $4004
    STX $4005
    STY $4006
    LDA #$10
    STA $4007
    STA sq2_sfx
    RTS

;;  from the solved puzzle 4096 steps of the empty place, as on the GBA
U_PuzzleShuffle:
    LDX #14
  : TXA
    CLC
    ADC #1
    STA puzzle, X
    DEX
    BPL :-
    LDA #0
    STA puzzle+15
    LDA #15
    STA pz_empty
    LDA #32
    STA pz_i
    LDX #0
    FARJSR StepRoll             ; (so that the number is not 0)
  @Frame:
    LDA #128
    STA pz_n
  @Step:
    LDA u_rnd+1                 ; the same numbers as the steps on the map (ult_steps.asm), here because there are many
    LSR A
    LDA u_rnd
    ROR A
    EOR u_rnd+1
    STA u_rnd+1
    ROR A
    EOR u_rnd
    STA u_rnd
    EOR u_rnd+1
    STA u_rnd+1
    AND #3
    TAX
    LDA pz_empty
    CPX #2
    BCS @Side
      AND #3                    ; left or right: not over the edge
      CMP @Edge, X
      BEQ @Next
      BNE @Do
  @Side:
      AND #$0C
      CMP @Edge, X
      BEQ @Next
  @Do:
    LDA pz_empty
    TAY
    CLC
    ADC @To, X
    STA pz_empty
    TAX
    LDA puzzle, X
    STA puzzle, Y
    LDA #0
    STA puzzle, X
  @Next:
    DEC pz_n
    BNE @Step
    FARJSR U_PuzzleFrame        ; (the music goes on)
    DEC pz_i
    BNE @Frame
    JSR U_PuzzleSolved
    BCC :+
      JMP U_PuzzleShuffle
  :
    LDX #0                      ; the cursor on a piece
    LDA puzzle
    BNE :+
      INX
  : STX cursor
    RTS
  @Edge: .byte 0, 3, 0, 12
  @To:   .byte <-1, 1, <-4, 4

