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
.include "gba/soc_dun.inc"

.export U_SocEnter, U_SocMap, U_SocDress, U_SocTileset, U_SocObjects, U_SocStep, U_SocChest, U_SocTalk
.export U_SocTravel, U_SocBoard, U_SocAfter
.export soc_chr
.import FarJsr, U_ChestGil
.import lut_SocCaveX, lut_SocCaveY

T_RFLOOR = $2E                  ; (tools/soc.py) floor and chest in a room
T_CHEST = $64
T_RCHEST = $65
T_SEALED = $6A
BOSS = $1B                      ; the number of an object that is a boss
K_GRASS = 0                     ; what the squares of a world are (+ $80: an airship can land there)
K_RIVER = 4
K_SEA = 5
K_ROCK = 6
K_DOCK = 7
K_OTHER = 8

.segment "BANK_15"

  .include "gba/soc_floors.inc"
soc_items: .incbin "gba/soc_items.bin"      ; 5 for each depth, 2 bytes: item, $FF or gil (the first of a dungeon is at
                                            ;  lut_DunRow)
soc_depths: .incbin "gba/soc_depths.bin"    ; for each depth: the floor that is always there (0 = one of the pool),
                                            ;  how many chests
soc_kinds: .incbin "gba/soc_kinds.bin"      ; the tiles of the worlds: K_...
lut_DunOrb: .byte orb_earth-orb_fire, orb_fire-orb_fire, orb_water-orb_fire, orb_air-orb_fire
lut_SetTile:  .byte $6E, $14, $45, $64, $2B, 0     ; the tile of the world map with the right backdrop for battles
lut_KindTile: .byte 0, $45, $55, $14, $44, $17, 0, 0, 0     ; (and on the worlds)

;;  soc_dun = the dungeon that map cur_map belongs to
Dungeon:
    LDX #SOC_DUNGEONS
    LDA cur_map
    AND #$7F
  : DEX
    CMP lut_DunFirst, X
    BCC :-
    STX soc_dun
    RTS

;;  X = the row of this depth in soc_depths and soc_items
Row:
    JSR Dungeon
    LDA lut_DunRow, X
    CLC
    ADC soc_floor
    TAX
    DEX
    RTS

;;  sp = the data of floor cur_map, after the map and the set
FloorPtr:
    LDA cur_map
    ASL A                       ; (bit 7 away)
    TAX
    LDA lut_SocFloors, X
    STA soc_p
    LDA lut_SocFloors+1, X
    STA soc_p+1
    LDY #3                      ; (address and bank of the map)
    LDA (soc_p), Y
    STA soc_set
    LDY #5                      ; (4: number of its first boss)
    RTS

;;  Y = the start of list number X of the floor: its count.  (starts, exits, chests, objects, seals, more)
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
  @Size: .byte 2, 5, 2, 5, 2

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
    STA soc_veh
    LDX #SOC_DUNGEONS-1         ; which cave
  : LDA ow_scroll_x
    CLC
    ADC #7
    CMP lut_SocCaveX, X
    BNE :+
      LDA ow_scroll_y
      CLC
      ADC #7
      CMP lut_SocCaveY, X
      BEQ :++
  : DEX
    BNE :--
  : LDA lut_DunFirst, X
    ORA #$80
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
    STA soc_boss
    INC soc_floor
    JSR FloorMap
    JSR Vehicles
    JSR Start
    SEC
    RTS

;;  the ship and the airship of a world: where they are first
Vehicles:
    LDX #5
    JSR List
    LDA #0
    STA soc_veh
    STA soc_vnext
    LDA (soc_p), Y
    BEQ @Exit
    INY
    LDA (soc_p), Y
    STA soc_shipx
    INY
    LDA (soc_p), Y
    STA soc_shipy
    INY
    LDA (soc_p), Y
    STA soc_airx
    INY
    LDA (soc_p), Y
    STA soc_airy
    JSR Levistone
    BCS @Exit
      LDA #$FF
      STA soc_airx
  @Exit:
    RTS

Levistone:                      ; C set if the party has it, or had it
    LDA item_floater
    ORA airship_vis
    CMP #1
    RTS

;;  cur_map = the map of floor soc_floor (1...)
FloorMap:
    JSR Row
    TXA
    ASL A
    TAX
    LDA soc_depths, X
    BEQ @Pool
      ORA #$80
      STA cur_map
      RTS
  @Pool:
    LDY soc_floor               ; how many of the pool came before it
    LDA #0
    STA soc_t+4
  @Count:
    DEY
    BEQ @Counted
    DEX
    DEX
    LDA soc_depths, X
    BNE @Count
    INC soc_t+4
    BNE @Count
  @Counted:
    LDX soc_dun
    LDA lut_DunPoolN, X
    STA soc_t+3
    LDA #0
    JSR Seed
    LDX soc_t+3
    DEX
  : TXA                         ; the floors, shuffled
    STA u_list, X
    DEX
    BPL :-
    LDY soc_t+3
    DEY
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
    LDY soc_t+4
    LDX soc_dun
    LDA u_list, Y
    CLC
    ADC lut_DunPool, X
    ORA #$80
    STA cur_map
    JSR FloorPtr
    LDA soc_set
    CMP #SET_WORLD              ; a world: one of three
    BNE @Exit
      LDA #3
      JSR Rnd
      CMP #1
      BNE :+
        JSR Levistone           ; (the way out of the second one is by airship)
        LDA #1
        ADC #$FF                ; 1 with it, 0 without
    : CLC
      ADC cur_map
      STA cur_map
  @Exit:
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
    INY
    LDA (soc_p), Y
    STA tmp+5
    RTS

;;  soc_here = a bit for each place of a chest that has one
ChestMask:
    LDA #0
    STA soc_here
    LDA soc_floor
    BEQ @Exit                   ; (none at the entrance)
    JSR Row
    TXA
    ASL A
    TAX
    LDA soc_depths+1, X
    STA soc_t+3
    BEQ @Exit
    LDA soc_floor
    JSR Seed
    LDX #2
    JSR List
    LDA (soc_p), Y              ; how many places
    BEQ @Exit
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
      JSR GetCell
      CMP #T_RFLOOR
      BNE :+
        LDA #T_RCHEST
        BNE :++
    : LDA #T_CHEST
    : JSR SetCell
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
    JSR CellPtr
    STA (tmp+6), Y
    RTS
GetCell:
    JSR CellPtr
    LDA (tmp+6), Y
    RTS
  CellPtr:
    LDY soc_t+5
    STY tmp+6
    LDY soc_t+6
    STY tmp+7
    LDY #0
    RTS

;;  the object at place X: Y = its data at (soc_p).  C clear = there is none.  (Of more than
;;  15 people some are not there in this visit; on a world the first 6 places are for the ship...)
Object:
    LDA soc_set
    CMP #SET_WORLD
    BNE :+
      TXA
      SEC
      SBC #6
      TAX
      BCC @None
  : STX soc_t+3
    LDX #3
    JSR List
    LDA (soc_p), Y
    STA soc_t+4
    INY
    LDA soc_t+3
    CMP soc_t+4
    BCS @None
    LDX soc_t+4
    CPX #16
    BCC @This
      LDA soc_floor             ; many: from one of them on, every seventh
      ORA #$10
      JSR Seed
      LDA soc_t+4
      JSR Rnd
      LDX soc_t+3
      BEQ @This
    : CLC
      ADC #7
      CMP soc_t+4
      BCC :+
        SBC soc_t+4
    : DEX
      BNE :--
  @This:
    STA soc_t+5                 ; * 5
    ASL A
    ASL A
    ADC soc_t+5
    STA soc_t+5
    TYA
    ADC soc_t+5
    TAY
    SEC
    RTS
  @None:
    CLC
    RTS

;;  U_SocObjects: 15 objects in the form of lut_MapObjects at u_list (number 0 = none)
U_SocObjects:
    JSR Dungeon
    JSR FloorPtr
    LDA #0
    LDX #44
  : STA u_list, X
    DEX
    BPL :-
    LDA #0
  @Object:
    STA soc_here                ; the place
    TAX
    JSR Object
    BCC @Next
    LDA soc_here
    ASL A
    ADC soc_here
    TAX
    LDA (soc_p), Y              ; number, column, row, flags, text
    STA u_list, X
    CMP #OBJID_LUTEPLATE        ; what shuts the entrance: gone with the Fiend
    BNE :+
      JSR Orb
      BEQ @There
      BNE @Gone
  : CMP #BOSS                   ; a boss: gone when it was defeated
    BNE @There
      LDA soc_here
      CLC
      ADC #1
      CMP soc_boss
      BNE @There
  @Gone:
    LDA #0
    STA u_list, X
  @There:
    INY
    LDA (soc_p), Y
    INY
    INY
    ORA (soc_p), Y
    STA u_list+1, X
    DEY
    LDA (soc_p), Y
    STA u_list+2, X
  @Next:
    LDA soc_here
    CLC
    ADC #1
    CMP #15
    BNE @Object
    LDA soc_veh                 ; (after loading a file, too)
    STA soc_vnext
    RTS

;;  Z clear if the crystal of this dungeon shines.  X, Y kept
Orb:
    TYA
    PHA
    LDY soc_dun
    LDA lut_DunOrb, Y
    TAY
    LDA orb_fire, Y
    STA soc_t+5
    PLA
    TAY
    LDA soc_t+5
    RTS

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
    STX soc_t
    JSR Row                     ; (row * 5 + place) * 2
    LDA #0
    STA soc_p+1
    TXA
    STX soc_p
    ASL A
    ASL A
    ROL soc_p+1
    ADC soc_p
    BCC :+
      INC soc_p+1
      CLC
  : ADC soc_t
    BCC :+
      INC soc_p+1
  : ASL A
    ROL soc_p+1
    CLC
    ADC #<soc_items
    STA soc_p
    LDA soc_p+1
    ADC #>soc_items
    STA soc_p+1
    LDY #1
    LDA (soc_p), Y
    CMP #$FF
    BEQ :+
      TAX                       ; gil
      DEY
      LDA (soc_p), Y
      STA tmp
      TXA
      FARJSR U_ChestGil
      CLC
      RTS
  : DEY
    LDA (soc_p), Y
    CLC
    RTS
  @Open:
    SEC
    RTS

;;  U_SocTalk: object X of mapobj.  A = dialogue $100 + A; C set = a battle: Y = its formation
U_SocTalk:
    JSR Dungeon                 ; (X of before is in talkobj)
    LDA talkobj                 ; its place in the list
    LSR A
    LSR A
    LSR A
    LSR A
    STA soc_here
    TAX
    JSR Object
    LDA (soc_p), Y
    CMP #BOSS
    BEQ @Boss
    PHA
    INY
    INY
    INY
    INY
    LDA (soc_p), Y
    TAY
    PLA
    CMP #OBJID_LUTEPLATE
    BEQ @Text
    LDX soc_floor               ; who stands at the entrance knows about the Fiend: the next text
    BNE @Text
      JSR Orb
      BEQ @Text
        INY
  @Text:
    TYA
    CLC
    RTS
  @Boss:
    TYA
    PHA
    LDX soc_here
    INX
    STX soc_boss
    LDX talkobj
    LDA #0
    STA mapobj_id, X            ; it is gone
    JSR Shut                    ; and the door is barred
    LDY #4
    LDA (soc_p), Y              ; the first boss of this floor
    CLC
    ADC soc_boss
    TAX
    DEX
    PLA
    TAY
    INY
    INY
    INY
    INY
    LDA (soc_p), Y
    PHA
    TXA
    TAY
    PLA
    SEC
    RTS

;;  U_SocAfter: after a battle.  C set = something is said, dialogue $100 + A, and then there is
;;  another battle, formation Y: Scarmiglione rises again
U_SocAfter:
    LDA btlformation
    BNE @No
    JSR Dungeon
    CPX #1
    BNE @No
    LDA soc_boss
    BEQ @No                     ; (formation 0 is only his)
    LDA #DLGX_HELL_AGAIN
    LDY #4
    SEC
    RTS
  @No:
    CLC
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  the worlds: on foot, by canoe, ship and airship.  soc_veh = 0, 2, 4, 8 as in the original;
;;  soc_vnext = what it is at the end of the step

;;  C set, and A = what the square (tmp+4, tmp+5) is
Kind:
    LDA tmp+5
    LSR A
    LSR A
    ORA #>mapdata
    STA soc_p+1
    LDA tmp+5
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ORA tmp+4
    STA soc_p
    LDY #0
    LDA (soc_p), Y
    TAX
    LDA soc_kinds, X
    RTS

;;  X, Y = where the party is
Here:
    LDA sm_scroll_y
    CLC
    ADC #7
    AND #$3F
    TAY
    LDA sm_scroll_x
    CLC
    ADC #7
    AND #$3F
    TAX
    RTS

;;  U_SocTravel: may the party go to (tmp+4, tmp+5)?  A = 0: no; 1: yes, and nothing happens there;
;;  2: as far as this is concerned
U_SocTravel:
    LDA soc_vnext
    STA soc_veh
    CMP #8
    BNE :+
      LDA #1
      RTS
  : JSR Kind
    AND #$7F
    STA soc_t
    TAX
    LDA lut_KindTile, X
    STA ow_tile
    LDA soc_veh
    CMP #4
    BEQ @Ship
      LDA tmp+4                 ; the ship is there: on board
      CMP soc_shipx
      BNE :+
      LDA tmp+5
      CMP soc_shipy
      BNE :+
        LDA #4
        STA soc_vnext
        LDA #1
        RTS
    : CPX #K_SEA
      BEQ @No
      CPX #K_ROCK
      BEQ @No
      CPX #K_RIVER
      BNE @Land
        LDA item_canoe
        ORA has_canoe
        BEQ @No
        LDA #2
        STA soc_vnext
        BNE @Yes
  @Ship:
    CPX #K_SEA
    BEQ @Yes
    CPX #K_DOCK
    BEQ @Leave
    CPX #K_RIVER
    BNE @No
      LDA item_canoe
      ORA has_canoe
      BEQ @No
      JSR @Moor
      LDA #2
      BNE @Now
  @Leave:
    JSR @Moor
  @Land:
    LDA #0
  @Now:
    STA soc_veh
    STA soc_vnext
  @Yes:
    LDA #2
    RTS
  @No:
    LDA #0
    RTS
  @Moor:
    JSR Here
    STX soc_shipx
    STY soc_shipy
    RTS

;;  U_SocBoard: A was pressed, looking at (tmp+4, tmp+5).  C set = that was for the airship
U_SocBoard:
    LDA soc_vnext
    STA soc_veh
    CMP #8
    BEQ @Land
    CMP #0
    BNE @No
    JSR Here
    CPX soc_airx
    BNE @No
    CPY soc_airy
    BNE @No
      JSR Kind                  ; (a chest comes first)
      CPX #T_CHEST
      BEQ @No
      LDA #8
      BNE @Set
  @No:
    CLC
    RTS
  @Land:
    JSR Here
    STX tmp+4
    STY tmp+5
    JSR Kind
    BPL @Done                   ; not there
      JSR Here
      STX soc_airx
      STY soc_airy
      LDA #0
      STA ow_tile
  @Set:
    STA soc_veh
    STA soc_vnext
  @Done:
    SEC
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  the maps, and what they are drawn with

.segment "BANK_19"
  .incbin "gba/soc_maps0.bin"
.segment "BANK_1A"
  .incbin "gba/soc_maps1.bin"

.segment "BANK_18"
soc_chr:  .incbin "gba/soc_chr.bin"         ; 2 KB each: forest, desert, world
soc_sets: .incbin "gba/soc_sets.bin"

;;  U_SocTileset: the properties, tiles and colours of the floor's set (soc_set) at $0400
U_SocTileset:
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
  @Lo:
.repeat 6, k
    .byte <(soc_sets+k*$3B0)
.endrepeat
  @Hi:
.repeat 6, k
    .byte >(soc_sets+k*$3B0)
.endrepeat
