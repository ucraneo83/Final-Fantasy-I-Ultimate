;;  the prizes of the 15 Puzzle
.include "text.inc"

U_PuzzleGive:                   ; a prize out of list A: to the bag, and its name to the line (pz_buf+8)
    TAY
    LDA PzFirst, Y
    PHA
    LDA PzFirst+1, Y
    SEC
    SBC PzFirst, Y
    STA pz_i                    ; so many are in it
  : LDA #16
    LDX #0
    FARJSR StepRoll
    CMP pz_i
    BCS :-
    STA pz_i
    PLA
    CLC
    ADC pz_i
    TAX
    LDA PzItems, X
    BEQ @Gil
    TAX
    LDA items, X
    CMP #99
    BCS :+
      INC items, X
  : TXA
    JSR ItemName
    LDX #0
  : LDA u_name, X
    BEQ :+
    STA pz_buf+8, X
    INX
    CPX #NAME_LEN
    BNE :-
  : RTS
  @Gil:
    LDX #6
  : LDA @Hundred, X
    STA pz_buf+8, X
    DEX
    BPL :-
    LDA #100
    STA tmp
    LDA #0
    STA tmp+1
    STA tmp+2
    JMP AddGPToParty
  @Hundred: .byte "100 gil"

PzFirst: .byte 0, 1, 6, 15, 23
PzItems:                        ; GBA 0x1DC328 (its item 1 = $16)
    .byte $1D                                               ; first: Megalixir
    .byte $1A, $1C, $1F, $31, $24                           ; second: Turbo Ether, Elixir, Remedy, Hermes' Shoes, Emergency Exit
    .byte $28, $29, $2A, $2B, $2D, $2E, $2F, $32, $33       ; third: Spider's Silk, fangs, curtains, Vampire Fang, Cockatrice Claw
    .byte $16, $20, $21, $19, $22, $23, $1E, 0              ; always: Potion, Antidote, Gold Needle, Ether, Eye Drops, Echo Grass, Phoenix Down, 100 gil


;;  is this one of the best three times?  It goes in, the slower ones move down
U_PuzzleRecord:
    LDX #0
    STX pz_rank
  @Place:                       ; slower than the one that is there?
    LDA pz_time
    CMP pz_best, X
    LDA pz_time+1
    SBC pz_best+1, X
    LDA pz_time+2
    SBC pz_best+2, X
    BCC @Here
    INX
    INX
    INX
    INC pz_rank
    CPX #9
    BNE @Place
    RTS
  @Here:
    STX pz_i
    LDY #5
  @Down:
    CPY pz_i
    BMI @Put
    LDA pz_best, Y
    STA pz_best+3, Y
    DEY
    BPL @Down
  @Put:
    LDY #0
  : LDA pz_time, Y
    STA pz_best, X
    INX
    INY
    CPY #3
    BNE :-
    RTS

