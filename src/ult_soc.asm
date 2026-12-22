;;  FF1 Ultimate: Soul of Chaos.  The floors have map numbers from $80 on; the hooks are in
;;  bank 0F ("Soul of Chaos").  Called with FARJSR.
;;
;;    A visit has a seed: the order of the floors and which chests are there follow from it,
;;  so a save needs 7 bytes only (soc_seed... in variables.inc).

.include "variables.inc"
.include "macros.inc"
.include "Constants.inc"
.include "gba/dlg.inc"
.include "gba/soc_nums.inc"

.export U_SocEnter, U_SocMap, U_SocDress, U_SocTileset, U_SocObjects, U_SocStep, U_SocChest, U_SocTalk
.export soc_chr
.import FarJsr

SHRINE_ORDER  = 1               ; index in lut_SocFloors: 0 entrance, 1 last floor, 2-5 the others
SHRINE_POOL   = 4

T_CHEST = $64                   ; (tools/soc.py)
T_RCHEST = $65
T_SEALED = $6A

.segment "BANK_15"

  .include "gba/soc_floors.inc"
soc_maps: .incbin "gba/soc_maps.bin"
soc_sets: .incbin "gba/soc_sets.bin"
soc_items: .incbin "gba/soc_items.bin"      ; 4 for each floor, then the one of the last floor
soc_chr:  .incbin "gba/soc_chr.bin"         ; 2 KB for each set outdoors

lut_SetTile:  .byte $64, $14, $45           ; the tile of the world map with the right backdrop for battles
lut_Chests:   .byte 2, 2, 3, 4              ; how many a floor has (0x21B408 of the GBA)

;;  sp = the data of floor cur_map, after the map and the set
FloorPtr:
    LDA cur_map
    ASL A                       ; (bit 7 away)
    TAX
    LDA lut_SocFloors, X
    STA soc_p
    LDA lut_SocFloors+1, X
    STA soc_p+1
    LDY #2
    LDA (soc_p), Y
    STA soc_set
    INY
    RTS

;;  Y = the start of list number X of the floor: its count.  (starts, exits, chests, objects, seals)
List:
    STX soc_t
    JSR FloorPtr
    LDX #0
  @Loop:
    CPX soc_t
    BEQ @Done
    LDA (soc_p), Y              ; skip a list: count * size + 1
    STA soc_t+1
    INY
  @Skip:
    LDA soc_t+1
    BEQ @Next
    DEC soc_t+1
    TYA
    CLC
    ADC @Size, X
    TAY
    BNE @Skip
  @Next:
    INX
    BNE @Loop
  @Done:
    RTS
  @Size: .byte 2, 5, 2, 4, 2

;;  a number that follows from the seed: 0 to A-1
Rnd:
    STA soc_t+2
    LDX #8
  : LSR soc_r+1                 ; 16 bits, x^16 + x^14 + x^13 + x^11 + 1
    ROR soc_r
    BCC :+
      LDA soc_r+1
      EOR #$B4
      STA soc_r+1
  : DEX
    BNE :--
    LDA soc_r
  : CMP soc_t+2
    BCC :+
    SBC soc_t+2
    BCS :-
  : RTS

;;  start the numbers of this visit; A = which row of them
Seed:
    ASL A
    ASL A
    ASL A
    EOR soc_seed
    STA soc_r
    LDA soc_seed+1
    STA soc_r+1
    ORA soc_r
    BNE :+
      INC soc_r
  : RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_SocEnter: from the world map to the entrance: a new visit

U_SocEnter:
    LDA framecounter
    ADC battlecounter
    STA soc_seed
    LDA framecounter+1
    EOR play_time
    EOR play_time+1
    STA soc_seed+1
    LDA #0
    STA soc_floor
    STA soc_open
    STA soc_boss
    LDA #$80
    STA cur_map
    ; <- flow into

;;  a start of floor cur_map, by chance
Start:
    LDA #0
    STA inroom
    LDX #0
    JSR List
    LDA framecounter
    AND #$1F
  : CMP (soc_p), Y
    BCC :+
    SBC (soc_p), Y
    BCS :-
  : STA soc_t                   ; Y + 1 + 2 * A
    TYA
    SEC
    ADC soc_t
    ADC soc_t
    TAY
Place:                          ; the party at the coordinates at Y
    LDA (soc_p), Y
    SEC
    SBC #7
    AND #$3F
    STA sm_scroll_x
    INY
    LDA (soc_p), Y
    SEC
    SBC #7
    AND #$3F
    STA sm_scroll_y
    LDA #2
    STA cur_tileset
    LDX soc_set
    LDA lut_SetTile, X
    STA ow_tile
    RTS

;;  U_SocStep: on a stair, gate or crater.  C clear = out of the dungeon, C set = cur_map and
;;  the place are the new ones
U_SocStep:
    LDX #1
    JSR List
    LDA (soc_p), Y
    TAX
    INY
  @Exit:
    LDA sm_scroll_x
    CLC
    ADC #7
    AND #$3F
    CMP (soc_p), Y
    BNE @NotHere
    INY
    LDA sm_scroll_y
    CLC
    ADC #7
    AND #$3F
    CMP (soc_p), Y
    BEQ @Here
    DEY
  @NotHere:
    INY
    INY
    INY
    INY
    INY
    DEX
    BNE @Exit
    CLC                         ; (cannot be)
    RTS
  @Here:
    INY
    LDA (soc_p), Y
    BEQ @NextFloor
    CMP #1
    BEQ @Out
      INY                       ; to another place of this floor: a closed room
      JSR Place
      LDA #$81
      STA inroom
      SEC
      RTS
  @Out:
    CLC
    RTS

  @NextFloor:
    LDA #0
    STA soc_open
    INC soc_floor
    JSR FloorMap
    JSR Start
    SEC
    RTS

;;  cur_map = the map of floor soc_floor (1...)
FloorMap:
    LDA #0
    JSR Seed
    LDX #SHRINE_POOL-1          ; the floors, shuffled
  : TXA
    STA u_list, X
    DEX
    BPL :-
    LDY #SHRINE_POOL-1
  @Shuffle:
    TYA
    CLC
    ADC #1
    JSR Rnd
    TAX
    LDA u_list, X
    PHA
    LDA u_list, Y
    STA u_list, X
    PLA
    STA u_list, Y
    DEY
    BNE @Shuffle
    LDX soc_floor
    CPX #SHRINE_POOL+1
    BCS @Last
      LDA u_list-1, X
      CLC
      ADC #$82
      STA cur_map
      RTS
  @Last:
    LDA #$81
    STA cur_map
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  loading

;;  U_SocMap: tmp = the packed map, tmp+5 = its bank
U_SocMap:
    JSR FloorPtr
    LDY #0
    LDA (soc_p), Y
    STA tmp
    INY
    LDA (soc_p), Y
    STA tmp+1
    LDA #<.BANK(soc_maps)
    STA tmp+5
    RTS

;;  soc_here = a bit for each place of a chest that has one.  B5 always has its own
ChestMask:
    LDA #0
    STA soc_here
    LDA cur_map
    CMP #$81
    BEQ @Fixed
    LDX soc_floor
    BEQ @Exit                   ; (none at the entrance)
    LDA lut_Chests-1, X
    STA soc_t+3
    LDA soc_floor
    JSR Seed
    LDX #2
    JSR List
    LDA (soc_p), Y              ; how many places
    STA soc_t+4
    CMP soc_t+3
    BCS @Pick
      STA soc_t+3
  @Pick:
    LDA soc_t+4
    JSR Rnd
    TAX
    LDA lut_SocBit, X
    AND soc_here
    BNE @Pick                   ; (this one has it already)
    LDA lut_SocBit, X
    ORA soc_here
    STA soc_here
    DEC soc_t+3
    BNE @Pick
  @Exit:
    RTS
  @Fixed:
    INC soc_here
    RTS
lut_SocBit: .byte 1, 2, 4, 8, 16, 32, 64, 128

;;  soc_t+5 = the place of the map at (soc_p), Y (two coordinates)
Cell:
    INY                         ; $7000 + 64 * row + column
    LDA (soc_p), Y
    LSR A
    LSR A
    ORA #>mapdata
    STA soc_t+6
    LDA (soc_p), Y
    DEY
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ORA (soc_p), Y
    STA soc_t+5
    RTS

;;  U_SocDress: the chests of this visit, and the door that is shut after a boss
U_SocDress:
    JSR ChestMask
    LDX #2
    JSR List
    LDA (soc_p), Y
    STA soc_t+3
    INY
  @Chest:
    DEC soc_t+3
    BMI @Seal
    LSR soc_here
    BCC @NoChest
      JSR Cell
      TYA
      PHA
      LDX #T_CHEST
      LDA cur_map
      CMP #$81
      BNE :+
        INX                     ; (T_RCHEST: in a room)
    : TXA
      JSR SetCell
      PLA
      TAY
  @NoChest:
    INY
    INY
    BNE @Chest
  @Seal:
    ; <- flow into

;;  the door behind the boss that was defeated
Shut:
    LDA soc_boss
    BEQ @Exit
    LDX #4
    JSR List
    LDA (soc_p), Y
    BEQ @Exit
    LDA soc_boss
    ASL A
    STA soc_t+3                 ; Y + 1 + 2 * (boss - 1)
    TYA
    CLC
    ADC soc_t+3
    TAY
    DEY
    JSR Cell
    LDA #T_SEALED
    JMP SetCell
  @Exit:
    RTS

SetCell:                        ; tile A at soc_t+5
    LDY soc_t+5
    STY tmp+6
    LDY soc_t+6
    STY tmp+7
    LDY #0
    STA (tmp+6), Y
    RTS

;;  U_SocTileset: the properties, tiles and colours of the floor's set at $0400
U_SocTileset:
    JSR FloorPtr
    LDX soc_set
    LDA @Lo, X
    STA soc_p
    LDA @Hi, X
    STA soc_p+1
    LDA #0
    STA tmp+2
    LDA #>tileset_data
    STA tmp+3
    LDX #3
    LDY #0
  : LDA (soc_p), Y
    STA (tmp+2), Y
    INY
    BNE :-
    INC soc_p+1
    INC tmp+3
    DEX
    BNE :-
  : LDA (soc_p), Y
    STA (tmp+2), Y
    INY
    CPY #$B0
    BNE :-
    RTS
  @Lo: .byte <soc_sets, <(soc_sets+$3B0), <(soc_sets+$760)
  @Hi: .byte >soc_sets, >(soc_sets+$3B0), >(soc_sets+$760)

;;  U_SocObjects: 15 objects in the form of lut_MapObjects at u_list (number 0 = none)
U_SocObjects:
    LDA #0
    LDX #44
  : STA u_list, X
    DEX
    BPL :-
    LDX #3
    JSR List
    LDA (soc_p), Y
    STA soc_t+3
    INY
    LDX #0
  @Object:
    DEC soc_t+3
    BMI @Exit
    LDA (soc_p), Y              ; number, column, row, flags
    STA u_list, X
    INY
    LDA (soc_p), Y
    INY
    INY
    ORA (soc_p), Y
    ORA #$40                    ; (they stand still)
    STA u_list+1, X
    DEY
    LDA (soc_p), Y
    STA u_list+2, X
    INY
    INY
    LDA u_list, X
    CMP #OBJID_LUTEPLATE        ; what shuts the entrance: gone with the first Fiend
    BNE :+
      LDA orb_earth
      BEQ @Next
      BNE @Gone
  : CMP #$1B                    ; a boss: gone when it was defeated
    BNE @Next
      LDA @Third, X
      CMP soc_boss
      BNE @Next
  @Gone:
    LDA #0
    STA u_list, X
  @Next:
    INX
    INX
    INX
    BNE @Object
  @Exit:
    RTS
  @Third: .byte 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  talking

;;  U_SocChest: the chest at (tmp+4, tmp+5).  C set = it was opened before; else A = the item,
;;  soc_bit = what soc_open gets when it was taken
U_SocChest:
    LDX #2
    JSR List
    LDX #0
    INY
  @Chest:
    LDA (soc_p), Y
    CMP tmp+4
    BNE @No
    INY
    LDA (soc_p), Y
    DEY
    CMP tmp+5
    BEQ @Here
  @No:
    INY
    INY
    INX
    BNE @Chest
  @Here:
    LDA lut_SocBit, X
    STA soc_bit
    AND soc_open
    BNE @Open
    LDA cur_map
    CMP #$81
    BNE :+
      LDA soc_items+16
      CLC
      RTS
  : STX soc_t
    LDA soc_floor
    SEC
    SBC #1
    ASL A
    ASL A
    ORA soc_t
    TAX
    LDA soc_items, X
    CLC
    RTS
  @Open:
    SEC
    RTS

;;  U_SocTalk: object X of mapobj.  A = dialogue $100 + A; C set = a battle: Y = its formation
U_SocTalk:
    TXA                         ; its place in the list
    LSR A
    LSR A
    LSR A
    LSR A
    TAY
    LDA cur_map
    CMP #$81
    BEQ @Boss
    LDA #DLGX_SHRINE_SEAL
    CPY #0
    BNE :+
      LDA #DLGX_SHRINE_SHUT
      LDY orb_earth
      BEQ :+
        LDA #DLGX_SHRINE_OPEN
  : CLC
    RTS
  @Boss:
    INY
    STY soc_boss
    LDA #0
    STA mapobj_id, X            ; it is gone
    TYA
    PHA
    JSR Shut                    ; and the door is barred
    PLA
    TAY
    LDA @Text-1, Y
    PHA
    TYA
    CLC
    ADC #SOC_BOSSFORM-1
    TAY
    PLA
    SEC
    RTS
  @Text: .byte DLGX_SHRINE_BOSS1, DLGX_SHRINE_BOSS2, DLGX_SHRINE_BOSS3, DLGX_SHRINE_BOSS4
