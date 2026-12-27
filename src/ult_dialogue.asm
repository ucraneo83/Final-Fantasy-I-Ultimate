.include "Constants.inc"
.include "variables.inc"
.include "macros.inc"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  FF1 Ultimate: the script of Dawn of Souls   [banks 11 and 12]
;;
;;    tools/dos_text.py makes the data from the user's GBA ROM. Both banks have
;;  the same code at the same address: even dialogue numbers are in the first
;;  bank, odd ones in the second.
;;
;;  Text: 00 = end, 01 = next line, 02 = next page, 03 = item name (dlg_item),
;;  $7A and $80-$D3, $F7-$FF = tiles, the others stand for two codes each
;;  (which can again stand for two codes).
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

.include "gba/dlg.inc"

.import lut_NTRowStartLo, lut_NTRowStartHi
.export DlgBank_Line, DlgBank_Open

.macro DLGCODE flo, fhi, fdat

  ; +0: decode the next line of the page into dlg_line and work out where it goes
    JMP @Line

  ; +3: X = number / 2: start a dialogue
    LDA @Lo, X
    CLC
    ADC #<@Data
    STA text_ptr
    LDA @Hi, X
    ADC #>@Data
    STA text_ptr+1
    LDA #1
    STA dlg_state
    LSR A
    STA dlg_slot
    RTS

  @Line:
    LDX #DLG_COLS-1
    LDA #$FF
  : STA dlg_line, X
    DEX
    BPL :-
    INX
    STX dlg_col
    LDA dlg_state
    CMP #1
    BNE @Arrow              ; this page has no more lines: a blank one

  @Next:
    LDY #0
    LDA (text_ptr), Y
    INC text_ptr
    BNE :+
      INC text_ptr+1
  : CMP #4
    BCC @Control
    JSR @Emit
    JMP @Next

  @Control:
    CMP #3
    BEQ @Item
    STA dlg_state           ; 0 = end, 1 = line, 2 = page

  @Arrow:                   ; the last line shows if there is more to read
    LDA dlg_row
    CMP #DLG_ROWS-1
    BNE @Address
    LDA dlg_state
    BNE @Draw               ; (never 1 here: a page has at most 8 lines)
      LDA dlg_nextf
      BEQ @Address
  @Draw:
    LDA #DLG_ARROW
    STA dlg_line+DLG_COLS-1

  @Address:                 ; two runs, because the line can cross the edge of a
    LDA box_y               ;  nametable; both have at least one tile
    CLC
    ADC dlg_row
    CMP #30
    BCC :+
      SBC #30
  : TAY
    LDA box_x
    AND #$1F
    TAX
    ORA lut_NTRowStartLo, Y
    STA dlg_a1+1
    LDA box_x
    AND #$20
    BEQ :+
      LDA #$04
  : ORA lut_NTRowStartHi, Y
    STA dlg_a1
    CPX #32-DLG_COLS+1
    BCC @OneSide
      EOR #$04              ; goes on at the left edge of the other nametable
      STA dlg_a2
      LDA lut_NTRowStartLo, Y
      STA dlg_a2+1
      TXA
      EOR #$1F
      CLC
      ADC #1                ; 32 - column
      STA dlg_n1
      SEC
      SBC #DLG_COLS
      EOR #$FF
      CLC
      ADC #1
      STA dlg_n2
      RTS
  @OneSide:
    STA dlg_a2
    LDA dlg_a1+1
    CLC
    ADC #DLG_COLS-1
    STA dlg_a2+1
    LDA #DLG_COLS-1
    STA dlg_n1
    LDA #1
    STA dlg_n2
    RTS

  @Item:                    ; (the next one is 18 bytes on)
    LDY dlg_slot
    TYA
    CLC
    ADC #18
    STA dlg_slot
  : LDA dlg_item, Y
    BNE :+
      JMP @Next
  : JSR @Out
    INY
    BNE :--

  @Emit:                    ; one code -> its tiles
    CMP #$7A
    BCC @Pair
    CMP #$D4
    BCC @Out
    CMP #$F7
    BCS @Out
  @Pair:
    TAX
    LDA @Second, X
    PHA
    LDA @First, X
    JSR @Emit
    PLA
    JMP @Emit
  @Out:
    LDX dlg_col
    STA dlg_line, X
    INC dlg_col
    RTS

  @First:  .INCBIN "gba/dlg_pair1.bin"
  @Second: .INCBIN "gba/dlg_pair2.bin"
  @Lo:     .INCBIN flo
  @Hi:     .INCBIN fhi
  @Data:   .INCBIN fdat
.endmacro

.segment "BANK_11"
DlgBank_Line:
DlgBank_Open = DlgBank_Line + 3
    DLGCODE "gba/dlg0_lo.bin", "gba/dlg0_hi.bin", "gba/dlg0.bin"

.segment "BANK_12"
DlgBank_Second:
    .assert DlgBank_Second = DlgBank_Line, error, "the two dialogue banks must have the same layout"
    DLGCODE "gba/dlg1_lo.bin", "gba/dlg1_hi.bin", "gba/dlg1.bin"

;;  numbers from $200 on (the extra dungeons)
.segment "BANK_1D"
DlgBank_Third:
    .assert DlgBank_Third = DlgBank_Line, error, "the dialogue banks must have the same layout"
    DLGCODE "gba/dlg2_lo.bin", "gba/dlg2_hi.bin", "gba/dlg2.bin"

.segment "BANK_1E"
DlgBank_Fourth:
    .assert DlgBank_Fourth = DlgBank_Line, error, "the dialogue banks must have the same layout"
    DLGCODE "gba/dlg3_lo.bin", "gba/dlg3_hi.bin", "gba/dlg3.bin"
