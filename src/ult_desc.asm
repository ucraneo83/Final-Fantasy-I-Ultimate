;;  FF1 Ultimate: what the items, weapons and armor are (texts of Dawn of Souls)

.include "variables.inc"
.include "Constants.inc"

.export U_DescPtr

.segment "BANK_13"

;;  text_ptr = the text of item sh_item (a complex string of this bank).  X, Y kept
U_DescPtr:
    TYA
    PHA
    LDA #0
    STA text_ptr+1
    LDA sh_item                 ; (from the key items on)
    ASL A
    ROL text_ptr+1
    CLC
    ADC #<lut_Desc
    STA text_ptr
    LDA text_ptr+1
    ADC #>lut_Desc
    STA text_ptr+1
    LDY #0
    LDA (text_ptr), Y
    PHA
    INY
    LDA (text_ptr), Y
    STA text_ptr+1
    PLA
    STA text_ptr
    PLA
    TAY
    RTS

lut_Desc:
  .include "gba/geardesc.inc"           ; (tools/dos_text.py)
