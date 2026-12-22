;;  The game's letters, so that text can be written as "strings". (Codes, not
;;  characters: a character constant goes through the map itself.)
.repeat 26, i
  .charmap $41+i, $8A+i         ; A-Z
  .charmap $61+i, $A4+i         ; a-z
.endrepeat
.repeat 10, i
  .charmap $30+i, $80+i         ; 0-9
.endrepeat
.charmap $20, $FF               ; space
.charmap $2F, $7A               ; /
.charmap $27, $BE               ; '
.charmap $2C, $BF               ; ,
.charmap $2E, $C0               ; .
.charmap $2D, $C2               ; -
.charmap $21, $C4               ; !
.charmap $3F, $C5               ; ?
.charmap $25, $E0               ; %
.charmap $3A, $C6               ; :
.charmap $2B, $CD               ; +
.charmap $3E, $D4               ; > = an arrow
