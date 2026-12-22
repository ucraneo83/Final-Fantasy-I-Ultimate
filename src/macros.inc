

;;
;;  macro for LDAing an immediate value, then always branching
;;


.macro LDABRA v, lbl
    LDA #v
  .if v = 0
    BEQ lbl
  .else
    BNE lbl
  .endif
.endmacro


;;
;;  macro for quick page boundary assertions
;;

 ; for critical page checks (absolutely should cross page boundary)
.macro CRITPAGECHECK lbl
  .assert >* = >lbl, error, "Critical timing loop crosses page boundary"
.endmacro

 ; for noncritical page checks (crossing page boundary *might* be a problem)
.macro PAGECHECK lbl
  .assert >* = >lbl, warning, "Noncritical timing loop crosses page boundary"
.endmacro


;;  FF1 Ultimate: call a routine in another bank. A, X, Y and the flags go in
;;  and come out as with a JSR. Works from any bank, and can be nested.
;;  (Do not call routines this way that drop their own return address.)

.macro FARJSR lbl
    JSR FarJsr
    .WORD lbl
    .BYTE .BANKBYTE(lbl)
.endmacro
