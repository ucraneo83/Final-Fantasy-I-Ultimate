;;  the 15 Puzzle: small parts

;;  the pad moves the cursor, over the empty place (as on the NES)
U_PuzzleCursor:
    LDA joy
    AND #$0F
    CMP joy_prevdir
    BEQ @Exit
    STA joy_prevdir
    LDY #1
    CMP #1
    BEQ @Move
    LDY #<-1
    CMP #2
    BEQ @Move
    LDY #4
    CMP #4
    BEQ @Move
    LDY #<-4
    CMP #8
    BNE @Exit
  @Move:
    TYA
    CLC
    ADC cursor
    AND #$0F
    STA cursor
    TAX
    LDA puzzle, X
    BEQ @Move
    JMP U_PuzzleBeep
  @Exit:
    RTS

U_PuzzleBeep:
    LDA #%01111010              ; (PlaySFX_MenuMove)
    LDX #%10011011
    LDY #$20
    STA $4004
    STX $4005
    STY $4006
    LDA #$10
    STA $4007
    STA sq2_sfx
    RTS

;;  one more to the number at pz_won+X, up to 9999
U_PuzzleCount:
    LDA pz_won, X
    CMP #<9999
    BNE :+
    LDA pz_won+1, X
    CMP #>9999
    BEQ @Exit
  : INC pz_won, X
    BNE @Exit
      INC pz_won+1, X
  @Exit:
    RTS

;;  C set: 1-15 in their places
U_PuzzleSolved:
    LDX #14
  : TXA
    CLC
    ADC #1
    CMP puzzle, X
    BNE :+
    DEX
    BPL :-
    SEC
    RTS
  : CLC
    RTS

