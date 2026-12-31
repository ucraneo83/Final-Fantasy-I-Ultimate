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

.export U_SocRate, WorldRow
.export U_SocEnter, U_SocMap, U_SocArt, U_SocTrack, U_SocTileset, U_SocObjects, U_SocStep, U_SocChest, U_SocTalk
.export U_SocStyle, U_SocSpecial, U_BigAll, U_BigStep, U_SocMark, U_ToWindow, U_SocOpened, U_SocLook, U_SocRun
.import LoadSingleMapObject, FarCopy
.export U_SocTravel, U_SocBoard
.export soc_chr
.import lut_TilesetMusicTrack, U_Barrel, lut_2x2MapObj_Right, lut_2x2MapObj_Up, lut_2x2MapObj_Left, DrawMapPalette
.import FarJsr, U_ChestGil, U_SocPick, U_SocBattle, WaitForVBlank_L, SetSMScroll, CallMusicPlay
.import lut_SocCaveX, lut_SocCaveY

T_CHEST = $64                   ; (tools/soc.py) a chest, and one in a room
T_RCHEST = $65
T_SEALED = $6A
T_OCHEST = $6D                  ; the same, opened
T_ORCHEST = $6E
K_GRASS = 0                     ; what the squares of a world are (+ $80: an airship can land there)
K_RIVER = 4
K_SEA = 5
K_ROCK = 6
K_DOCK = 7
K_OTHER = 8

.segment "BANK_0F"

SOC_TEXT = $100 + DLGX_COUNT     ; (the texts of the scripts follow the others: tools/dos_text.py)
  .include "gba/soc_floors.inc"
soc_items: .incbin "gba/soc_items.bin"      ; 10 for each depth, 2 bytes: item, $FF or gil (the first of a dungeon is at
                                            ;  lut_DunRow)
soc_depths: .incbin "gba/soc_depths.bin"    ; for each depth: the floor that is always there (0 = one of the pool),
                                            ;  how many chests
soc_kinds: .incbin "gba/soc_kinds.bin"      ; the tiles of the worlds: K_...
lut_DunOrb: .byte orb_earth-orb_fire, orb_fire-orb_fire, orb_water-orb_fire, orb_air-orb_fire
  .include "gba/soc_styles.inc"
soc_special: .incbin "gba/soc_special.bin"  ; 7 bytes for each square of our own: properties, corners, palette
lut_KindTile: .byte 0, $45, $55, $14, $44, $17, 0, 0, 0     ; (and on the worlds)

;;  U_SocRate: A = the row of the steps of floor cur_map, + 1 (0: no battles); a world: 1 (the squares decide)
U_SocRate:
    LDA cur_map
    AND #$7F
    TAX
    LDA soc_steps, X
    RTS
soc_steps: .incbin "gba/soc_steps.bin"
lut_MapTrack: .incbin "gba/map_tracks.bin"        ; for the 61 maps of the original: other music, or 0

;;  WorldRow: A = the row + 1 for the square (tmp+4, tmp+5) of a world.  Z set: this floor is no world
WorldRow:
    LDA soc_set
    CMP #SET_WORLD
    BNE :+
      JSR Kind
      AND #$0F
      TAX
      LDA @Row, X
      RTS
  : LDA #0
    RTS
  @Row: .byte 3, 5, 4, 2, 5, 6, 3, 3, 3         ; grass, sand, marsh, wood, river, sea, rock, dock, other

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
    INY                         ; (5, 6: its blocks)
    LDA (soc_p), Y
    STA soc_people
    LDY #7
    LDA (soc_p), Y
    STA soc_plist
    INY
    LDA (soc_p), Y
    STA soc_plist+1
    LDY #22                     ; (9, 10: their pictures, 11-16: their colours, 17, 18: how many chests by depth (0: as in
                                ;  soc_depths), 19, 20: what happens first, 21: the music)
    RTS

;;  Y = the start of list number X of the floor: its count.  (starts, exits, chests, squares, looks, ships)
List:
    STX soc_t
    JSR FloorPtr
    LDX #0
  @Loop:
    CPX soc_t
    BEQ @Done
    LDA (soc_p), Y              ; skip a list: count * size + 1
    AND #$7F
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
  @Size: .byte 2, 5, 2, 4, 4, 2
L_STARTS = 0
L_EXITS = 1
L_CHESTS = 2
L_SQUARES = 3
L_LOOKS = 4
L_SHIPS = 5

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

;;  the squares of the world the original does not have, and the pictures of the ring in the sea (the screen is off)
.export U_SocWorld
;;  Leader: the scene at the bridge: the party has the picture of a man of the NES (16 tiles at $1000; the screen is off)
Leader:
    LDA #$10
    STA $2006
    LDA #0
    STA $2006
    LDA #<(lut_MapObjCHR+$100*LEADER)
    STA tmp+6
    LDA #>(lut_MapObjCHR+$100*LEADER)
    STA tmp+7
    JSR @Half
    LDA tmp+6
    EOR #$80
    STA tmp+6
  @Half:
    LDA #BANK_MAPCHR
    LDX #128
    JSR FarCopy
    LDX #0
  : LDA big_copy, X
    STA $2007
    INX
    BPL :-
    RTS
LEADER = 8

;;  U_Scene: the party has left a map for the world.  C set = first the bridge is built (cur_map and the place are set): when it leaves
;;  the castle and the king has given the order
.export U_Scene
U_Scene:
    LDA cur_map
    CMP #8                      ; (Castle Cornelia)
    BNE @No
    LDA bridge_vis
    BEQ @No
    LDA bridgescene             ; (it was crossed in an older build)
    BNE @No
    LDA game_flags+$33          ; (nobody has this number)
    AND #2
    BNE @No
    LDA game_flags+$33
    ORA #2
    STA game_flags+$33
    LDA #0
    STA soc_open
    STA soc_flag
    STA soc_flag+1
    STA soc_ev+1
    STA soc_ask
    STA soc_veh
    STA soc_wait
    LDX #1
    STX soc_floor
    JSR AllHere
    LDA #$80 | SOC_SCENE
    STA cur_map
    JSR Start
    JSR FloorPtr
    LDY #ENTER
    LDA (soc_p), Y
    STA soc_ev
    INY
    LDA (soc_p), Y
    STA soc_ev+1
    SEC
    RTS
  @No:
    CLC
    RTS

U_SocWorld:
    LDX #0
  : LDA tsa_ul+$2F, X           ; $7C is a cave like $2F
    STA tsa_ul+$7C, X
    TXA
    CLC
    ADC #$80
    TAX
    BNE :-
    LDA tsa_dl+$2F
    STA tsa_dl+$7C
    LDA tsa_dr+$2F
    STA tsa_dr+$7C
    LDA tsa_attr+$2F
    STA tsa_attr+$7C
    LDX #$F9
    STX tsa_ul+$7A
    INX
    STX tsa_ur+$7A
    INX
    STX tsa_dl+$7A
    INX
    STX tsa_dr+$7A
    LDA tsa_attr+$17            ; (the colours of the sea)
    STA tsa_attr+$7A
    LDA #$0E
    STA tileset_prop+2*$7C
    LDA #$0B                    ; only the ship comes here
    STA tileset_prop+2*$7A
    LDA #$80 | 30               ; (SOC_TELE)
    STA tileset_prop+2*$7C+1
    STA tileset_prop+2*$7A+1
    LDA $2002
    LDA #$0F
    STA $2006
    LDA #$90
    STA $2006
    LDX #0
  : LDA Ring, X
    STA $2007
    INX
    CPX #64
    BNE :-
    RTS
Ring:
    .incbin "gba/soc_ring.bin"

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
    STA soc_flag
    STA soc_flag+1
    STA soc_ev+1
    STA soc_ask
    STA soc_veh
    JSR AllHere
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
    LDX #L_STARTS
    JSR List
    LDA (soc_p), Y              ; ($80: always the first one; the others are for ways from other maps)
    ASL A
    LDA #0
    BCS StartNo
    LDA framecounter
    AND #$1F
  : CMP (soc_p), Y
    BCC StartNo
    SBC (soc_p), Y
    BCS :-
StartNo:                        ; start number A
    STA soc_t                   ; Y + 1 + 2 * A
    TYA
    SEC
    ADC soc_t
    ADC soc_t
    TAY
Place:                          ; the party at the coordinates at Y
    LDA (soc_p), Y
    STA big_x
    INY
    LDA (soc_p), Y
    STA big_y
    LDX soc_set
    LDA lut_SetTile, X
    STA ow_tile
    RTS

;;  U_SocStep: on a stair, gate, crater...  A = 0: out of the dungeon, 1: cur_map and the place are the new ones, 2: the
;;  party stays (and soc_ev may go on)
U_SocStep:
    JSR Here
    LDX #L_EXITS
    JSR List
    LDA (soc_p), Y
    TAX
    BEQ @Stay
    INY
  @Exit:
    LDA soc_fx
    CMP (soc_p), Y
    BNE @NotHere
    INY
    LDA soc_fy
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
  @Stay:
    LDA #2
    RTS
  @Here:
    INY
    LDA (soc_p), Y
    BEQ NextFloor
    INY
    CMP #1
    BEQ @Out
    CMP #2
    BEQ @Room
    CMP #3
    BEQ @Script
    CMP #5
    BEQ @Open
      LDA (soc_p), Y            ; another map, at its start number b
      ORA #$80
      STA cur_map
      INY
      LDA (soc_p), Y
      PHA
      LDA #0
      STA inroom
      LDX #L_STARTS
      JSR List
      PLA
      JSR StartNo
      LDA #1
      RTS
  @Open:                        ; another place of this floor
      JSR Place
      LDA #0
      STA inroom
      LDA #1
      RTS
  @Room:                        ; the same: a closed room
      JSR Place
      LDA #$81
      STA inroom
      LDA #1
      RTS
  @Script:
      LDA (soc_p), Y
      STA soc_ev
      INY
      LDA (soc_p), Y
      STA soc_ev+1
      LDA #2
      RTS
  @Out:
    LDA #0
    RTS

NextFloor:
    LDA #0
    STA soc_open
    STA soc_flag
    STA soc_flag+1
    JSR AllHere
    INC soc_floor
    JSR FloorMap
    JSR Vehicles
    JSR Start
    JSR FloorPtr                ; what happens first
    LDY #ENTER
    LDA (soc_p), Y
    STA soc_ev
    INY
    LDA (soc_p), Y
    STA soc_ev+1
    BEQ :+
      JSR U_SocRun              ; (only marks)
  : LDA #1
    RTS

;;  the ship and the airship of a world: where they are first
Vehicles:
    LDX #L_SHIPS
    JSR List
    LDA #0
    STA soc_veh
    STA soc_vnext
    LDA #$FF
    STA soc_shipx
    STA soc_airx
    LDX soc_set                 ; (these places mean something else on other floors)
    CPX #SET_WORLD
    BNE @Exit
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
    LDA soc_flag                ; (it is under the sand until mark 1 is set: C_Air)
    AND #2
    BNE @Exit
      LDA #$FF
      STA soc_airx
  @Exit:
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
    LDA soc_dun
    CMP #1
    BNE @Exit
      LDA #3
      JSR Rnd
      CLC
      ADC cur_map
      STA cur_map
  @Exit:
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  loading

PAL_PEOPLE = 11                 ; places in the data of a floor
COUNTS = 17
ENTER = 19
TRACK = 21

;;  U_SocMap: floor cur_map, the party at big_x, big_y: the window around it (its blocks: U_BigAll)
U_SocMap:
    JSR Dungeon
    JSR FloorPtr
    LDX soc_set
    LDA lut_StyleSet, X
    STA cur_tileset
    JSR Pairs
    JSR FloorPtr
    LDY #5
    LDA (soc_p), Y
    STA big_size
    INY
    LDA (soc_p), Y
    STA big_size+1
    LDY #0
    LDA (soc_p), Y
    STA big_ptr
    INY
    LDA (soc_p), Y
    STA big_ptr+1
    INY
    LDA (soc_p), Y
    STA big_bank
    LDA big_x
    SEC
    SBC #7
    AND #$3F
    STA sm_scroll_x
    LDA big_y
    SEC
    SBC #7
    AND #$3F
    STA sm_scroll_y
    LDX #$E0                    ; nobody yet
  : LDA #0
    STA mapobj, X
    TXA
    SEC
    SBC #$10
    TAX
    BCS :-
    LDA soc_veh                 ; (after loading a file, too)
    STA soc_vnext
    JSR ChestMask
    LDA soc_here
    STA soc_mask
    JSR Nobody
    LDA #$FF
    STA big_half
    LDX #3
  : TXA
    STA big_w, X
    STA big_w+4, X
    DEX
    BPL :-
    LDA big_y
    LDX #4
    JSR First
    LDA big_x
    LDX #0
    JSR First
    LDX #3
    LDA #$0F
  : STA big_need, X
    DEX
    BPL :-
    RTS

;;  what the tokens for two of the floors with this set are (a battle or a menu takes this memory)
Pairs:
    LDX soc_set
    LDA lut_SocPairsLo, X
    STA tmp+6
    LDA lut_SocPairsHi, X
    STA tmp+7
    LDA lut_SocPairsBank, X
    LDX #192
    JSR FarCopy
    LDX #192
  : LDA big_copy-1, X
    STA big_pairs-1, X
    DEX
    BNE :-
    RTS

;;  U_BigAll: all blocks around the party
U_BigAll:
    JSR Piece
    BCS U_BigAll
    JMP Everybody

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  floors that are larger than the memory.  That is a window which goes round at its edges, so the game works with
;;  places from 0 to 63 as ever.  When the party goes on, the blocks behind it are replaced by the ones that come

b_dst       = tmp+2             ; 2
b_up        = tmp+4             ; 2: the row above
b_c         = tmp+8             ; column and row of the window
b_r         = tmp+9
b_n         = tmp+10            ; rows left
b_run       = tmp+11
b_axis      = tmp+8             ; 0 = columns, 4 = rows
b_pc        = tmp+9
b_at        = tmp+10
b_dim       = tmp+11
b_depth     = tmp+6             ; (while a block is unpacked)
b_save      = tmp+7

;;  the window for a party at A (a column, X = 0, or a row, X = 4, of the floor)
First:
    PHA
    AND #$3F
    LSR A
    LSR A
    LSR A
    LSR A
    STX b_axis
    ORA b_axis
    TAX
    PLA
    PHA
    LSR A
    LSR A
    LSR A
    LSR A
    STA big_w, X
    PLA
    AND #$3F
    LDX b_axis
    PHA
    JSR Axis
    PLA
    AND #$0F
    CMP #6
    BCC :+
      LDX #2                    ; the fourth one, in any case
      TXA
      JMP Want
  : RTS

;;  U_BigStep: in every frame: what has to be there, and a part of a block
U_BigStep:
    LDA soc_people
    BEQ :+
      JSR People
  :
    LDA sm_scroll_x
    CLC
    ADC #7
    AND #$3F
    LDX #0
    JSR Axis
    LDA sm_scroll_y
    CLC
    ADC #7
    AND #$3F
    LDX #4
    JSR Axis
    JMP Piece

;;  A = where the party is in the window, X = 0 (columns) or 4 (rows): which blocks have to be around it
Axis:
    STX b_axis
    PHA
    LSR A
    LSR A
    LSR A
    LSR A
    STA b_pc
    ORA b_axis
    TAX
    LDA big_w, X
    STA b_at
    LDA b_axis
    LSR A
    LSR A
    TAX
    LDA big_size, X
    STA b_dim
    LDX #1                      ; the next one, and the one before
    LDA #1
    JSR Want
    LDX #3
    LDA #$FF
    JSR Want
    PLA
    AND #$0F
    CMP #10                     ; the fourth: on the side that is nearer (between them, as it was)
    BCC :+
      LDX #2
      TXA
      BNE Want                  ; (always)
  : CMP #6
    BCS :+
      LDX #2
      LDA #$FE
      BNE Want                  ; (always)
  : RTS

;;  block b_at + A has to be in column (row) b_pc + X
Want:
    CLC
    ADC b_at
    BPL :+
      CLC
      ADC b_dim
  : CMP b_dim
    BCC :+
      SBC b_dim
  : PHA
    TXA
    CLC
    ADC b_pc
    AND #3
    ORA b_axis
    TAX
    PLA
    CMP big_w, X
    BEQ @Exit
    STA big_w, X
    LDY big_half                ; (a block that is not finished begins anew)
    BMI :+
      STX tmp+14
      TYA
      LSR A
      LSR A
      TAX
      TYA
      AND #3
      TAY
      LDA big_need, Y
      ORA lut_SocBit, X
      STA big_need, Y
      LDA #$FF
      STA big_half
      LDX tmp+14
  : TXA
    AND #4
    BNE @Row
      LDA #$0F
      STA big_need, X
      RTS
  @Row:
    TXA
    AND #3
    TAX
    LDY #3
  : LDA big_need, Y
    ORA lut_SocBit, X
    STA big_need, Y
    DEY
    BPL :-
  @Exit:
    RTS

;;  a part of a block: its first half, its second half, its chests and people.  C clear = nothing is left to do
Piece:
    LDA big_half
    BMI @New
    PHA
    AND #3
    STA b_c
    PLA
    LSR A
    LSR A
    STA b_r
    LDA big_phase
    CMP #2
    BEQ @Finish
    INC big_phase
    LDA big_p
    STA tmp+6
    LDA big_p+1
    STA tmp+7
    JSR Place16
    INC b_dst+1
    INC b_dst+1
    LDX #0
    JMP @Unpack
  @Finish:
    LDA b_c
    PHA
    LDA b_r
    PHA
    JSR Dress
    PLA
    PLA
    LDA #$FF
    STA big_half
    SEC
    RTS
  @New:
    LDX #3
  : LDA big_need, X
    BNE @Found
    DEX
    BPL :-
    CLC
    RTS
  @Found:
    STX b_c
    LDY #0
  : LSR A
    BCS :+
    INY
    BNE :-                      ; (always)
  : STY b_r
    LDA big_need, X
    EOR lut_SocBit, Y
    STA big_need, X
    TYA
    ASL A
    ASL A
    ORA b_c
    STA big_half
    LDA #1
    STA big_phase
    LDA big_ptr                 ; block (column big_w, row big_w+4) of the floor: where it is
    STA tmp+6
    LDA big_ptr+1
    STA tmp+7
    LDX b_r
    LDY big_w+4, X
    LDX b_c
    LDA big_w, X
  : DEY
    BMI :+
    CLC
    ADC big_size
    BCC :-                      ; (always: at most 256 blocks)
  : ASL A
    BCC :+
      INC tmp+7
  : CLC
    ADC tmp+6
    STA tmp+6
    BCC :+
      INC tmp+7
  : LDX #2
    LDA big_bank
    JSR FarCopy
    CLC                         ; (counted from the beginning of the floor)
    LDA big_copy
    ADC big_ptr
    STA tmp+6
    LDA big_copy+1
    ADC big_ptr+1
    STA tmp+7
    CLC
    LDA tmp+6
    ADC #1
    STA big_p
    LDA tmp+7
    ADC #0
    STA big_p+1
    JSR Place16
    LDX #1                      ; (behind the length of the first half)
  @Unpack:
    TXA
    PHA
    LDX #129
    LDA big_bank
    JSR FarCopy
    PLA
    TAX
    BEQ :+
      LDA big_copy              ; the second half
      CLC
      ADC big_p
      STA big_p
      BCC :+
      INC big_p+1
  : JSR Unpack
    SEC
    RTS

;;  b_dst = the corner of block (b_c, b_r) of the window
Place16:
    LDA b_c
    ASL A
    ASL A
    ASL A
    ASL A
    STA b_dst
    LDA b_r
    ASL A
    ASL A
    ORA #>mapdata
    STA b_dst+1
    RTS

;;  8 rows of 16 squares to b_dst, from big_copy, X on
Unpack:
    LDA b_dst
    SEC
    SBC #64
    STA b_up
    LDA b_dst+1
    SBC #0
    STA b_up+1
    LDA #8
    STA b_n
    LDY #0
    STY b_depth
  @Next:
    LDA b_depth                 ; the second one of a pair waits?
    BEQ @Read
      DEC b_depth
      PLA
      JMP @Have
  @Pair:                        ; two tokens
    STX b_save
    TAX
    LDA big_pairs+96-$A0, X
    PHA
    LDA big_pairs-$A0, X
    LDX b_save
    INC b_depth
    BNE @Have                   ; (always)
  @Read:
    LDA big_copy, X
    INX
  @Have:
    CMP #$A0
    BCS @Pair
    CMP #$90
    BCS @Above
    CMP #$80
    BCS @Again
      STA (b_dst), Y            ; a square
      STA big_last
      INY
      CPY #16
      BCC @Next
      JSR NextRow
      BNE @Next
      RTS
  @Again:                       ; the last one again
    AND #$0F
    STA b_run
  : LDA big_last
    STA (b_dst), Y
    INY
    CPY #16
    BCC :+
      JSR NextRow
      BEQ @Done
  : DEC b_run
    BPL :--
    BMI @Next                   ; (always)
  @Above:                       ; as above
    AND #$0F
    STA b_run
  : LDA (b_up), Y
    STA (b_dst), Y
    INY
    CPY #16
    BCC :+
      STA big_last
      JSR NextRow
      BEQ @Done
      LDA big_last
  : DEC b_run
    BPL :--
    STA big_last
    BMI @Next                   ; (always)
  @Done:
    RTS

NextRow:                        ; Y = 0.  Z set = that was the last one
    LDY #0
    LDA b_dst
    STA b_up
    CLC
    ADC #64
    STA b_dst
    LDA b_dst+1
    STA b_up+1
    ADC #0
    STA b_dst+1
    DEC b_n
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  the people of a floor: up to 254 of them, of which 15 can be there at a time: those near the party.  A record is
;;  8 bytes: row of the picture * 16, number, x, y, flags, condition, script (2)

p_x         = tmp               ; 2: the party
p_dim       = tmp+2             ; 2: how large the floor is
p_edge      = tmp+4             ; not 0: beyond the edge of the screen
p_ring      = tmp+5             ; not 0: only where the player does not see it
p_n         = tmp+10
NEAR = 10

AllHere:                        ; a new floor: nobody is gone
    LDA #0
    LDX #7
  : STA soc_gone, X
    DEX
    BPL :-
    RTS

Nobody:                         ; the 15 places are free
    LDX #14
    LDA #$FF
    STA soc_walk
  : STA soc_home, X
    DEX
    BPL :-
    RTS

;;  soc_p = the record of person A (a copy)
Person:
    STA soc_p
    LDA #0
    STA soc_p+1
    ASL soc_p
    ROL soc_p+1
    ASL soc_p
    ROL soc_p+1
    ASL soc_p
    ROL soc_p+1
    CLC
    LDA soc_p
    ADC soc_plist
    STA tmp+6
    LDA soc_p+1
    ADC soc_plist+1
    STA tmp+7
    LDA #<.BANK(SocPeople0)
    LDX #8
Fetch:                          ; X bytes from tmp+6 in bank A: soc_p = where they are now
    JSR FarCopy
    LDA #<big_copy
    STA soc_p
    LDA #>big_copy
    STA soc_p+1
    RTS

;;  bit soc_who of the 4 bytes at soc_gone + Y (0 or 4), as Z.  (Those from 32 on have none.)  X = the byte, A = the bit
WhoBit:
    LDA soc_who
    AND #7
    TAX
    LDA lut_SocBit, X
    PHA
    LDA soc_who
    LSR A
    LSR A
    LSR A
    CMP #4
    BCS @None
    STY soc_t+6
    ADC soc_t+6
    TAX
    PLA
    PHA
    AND soc_gone, X
    BEQ :+
      PLA
      PHA                       ; (Z clear)
      LDY #1
      PLA
      CPY #0
      RTS
  : PLA
    LDY #0
    RTS
  @None:
    PLA
    LDY #0
    LDA #0
    RTS

;;  C set if person soc_who (soc_p) is on this floor now.  soc_t+5 = 0: at home, 1, 2: in one of the rooms
Valid:
    LDY #4
    JSR WhoBit
    STY soc_t+5
    BNE @Room
    LDY #0
    JSR WhoBit
    BNE @No
    BEQ @Ask                    ; (always)
  @Room:
    LDY #0
    JSR WhoBit
    BEQ @Ask
      INC soc_t+5
  @Ask:
    LDY #5
    LDA (soc_p), Y
    LDX soc_t+5
    STX soc_t+4
    JSR Cond
    LDX soc_t+4
    STX soc_t+5
    RTS
  @No:
    CLC
    RTS

;;  soc_fx, soc_fy = where person soc_who is at first (after Valid)
Where:
    LDX soc_t+5
    BNE @Room
    LDY #2
    LDA (soc_p), Y
    STA soc_fx
    INY
    LDA (soc_p), Y
    STA soc_fy
    RTS
  @Room:                        ; ten in a row
    LDA soc_p
    PHA
    LDA soc_p+1
    PHA
    TXA
    PHA
    LDX #L_SHIPS
    JSR List
    PLA
    TAX
    DEX
    BEQ :+
      INY
      INY
  : INY
    LDX #$FF
    LDA soc_who
    SEC
  : INX
    SBC #10
    BCS :-
    ADC #10
    CLC
    ADC (soc_p), Y
    STA soc_fx
    INY
    TXA
    CLC
    ADC (soc_p), Y
    STA soc_fy
    PLA
    STA soc_p+1
    PLA
    STA soc_p
    RTS

;;  the party's place and the size of the floor
Around:
    JSR Here
    LDA soc_fx
    STA p_x
    LDA soc_fy
    STA p_x+1
    LDX #1
  : LDA big_size, X
    BNE :+
      LDA #4                    ; (a small floor: 64)
  : ASL A
    ASL A
    ASL A
    ASL A
    STA p_dim, X
    DEX
    BPL :--
    RTS

;;  C set if place A is not further than NEAR from the party (X = 0: across, 1: down); p_edge
Near:
    SEC
    SBC p_x, X
    BCS :+
      ADC p_dim, X
  : CMP #NEAR+1
    BCC @More
    SEC
    SBC p_dim, X
    CMP #256-NEAR
    BCC @No
    CMP #256-8
    BCS @Yes
    BCC @Edge                   ; (always)
  @More:
    CMP #9
    BCC @Yes
  @Edge:
    INC p_edge
  @Yes:
    SEC
    RTS
  @No:
    CLC
    RTS

;;  everybody who belongs here now, and nobody else
Everybody:
    JSR Around
    LDX #14
  @Out:
    LDA soc_home, X
    STA soc_who
    CMP #$FF
    BEQ @Next
    TXA
    PHA
    LDA soc_who
    JSR Person
    JSR Valid
    PLA
    TAX
    BCS @Next
      JSR Away
  @Next:
    DEX
    BPL @Out
    LDA #0
    STA p_ring
    LDX soc_people
    BEQ @Done
  @In:
    DEX
    TXA
    PHA
    JSR Come
    PLA
    TAX
    BNE @In
  @Done:
    RTS

Away:                           ; whoever has place X goes
    LDA #$FF
    STA soc_home, X
    TXA
    ASL A
    ASL A
    ASL A
    ASL A
    TAY
    LDA #0
    STA mapobj, Y
    RTS

;;  Things: what moves by itself, or does not move at all: objects $1B-$1D (tools/soc_people.py).  Every 8 frames the next picture,
;;  as on the GBA
Things:
    LDA framecounter
    AND #7
    BNE @Exit
    LDX #14*16
  @One:
    LDA mapobj_id, X
    SEC
    SBC #$1B
    CMP #3
    BCS @Next
    ASL A
    ASL A
    ASL A
    STA soc_t
    LDA framecounter
    LSR A
    LSR A
    LSR A
    AND #7
    ORA soc_t
    TAY
    LDA @Pictures, Y
    STA soc_t
    LDA mapobj_flgs, X          ; (who stands still walks in place: DrawMapObject adds 8 in 16 of 32 frames)
    AND #$40
    BEQ :+
      LDA framecounter
      AND #$10
      LSR A
  : EOR #$FF
    SEC
    ADC soc_t
    CLC
    ADC #<(lut_2x2MapObj_Right-8)
    STA mapobj_tsaptr, X
    LDA #>(lut_2x2MapObj_Right-8)
    ADC #0
    STA mapobj_tsaptr+1, X
  @Next:
    TXA
    SEC
    SBC #16
    TAX
    BCS @One
  @Exit:
    RTS
  @Pictures:                    ; (8 +) 48 the first, 32 the second, 16 and 24 the last two
    .byte 56, 56, 56, 56, 56, 56, 56, 56        ; a thing
    .byte 56, 40, 24, 32, 56, 40, 24, 32        ; a flame
    .byte 24, 24, 32, 32, 24, 24, 32, 32        ; two pictures

;;  in every frame: one of the 15 may be too far away; four others may be near
People:
    JSR Around
    JSR Things
    LDA framecounter
    AND #$0F
    TAX
    CPX #15
    BCS @In
    LDA soc_home, X
    CMP #$FF
    BEQ @In
      TXA
      PHA
      ASL A
      ASL A
      ASL A
      ASL A
      TAY
      LDX mapobj_physX, Y
      LDA mapobj_physY, Y
      TAY
      JSR ToFloor
      LDX #0
      LDA soc_fx
      JSR Near
      BCC @Far
      INX
      LDA soc_fy
      JSR Near
      BCS @Stays
    @Far:
      PLA
      TAX
      JSR Away
      JMP @In
    @Stays:
      PLA
  @In:
    LDA #1
    STA p_ring
    LDA #4
    STA p_n
  : LDX soc_walk
    INX
    CPX soc_people
    BCC :+
      LDX #0
  : STX soc_walk
    TXA
    JSR Come
    DEC p_n
    BNE :--
    RTS

;;  person A comes, if they are near and not there yet, and if there is a place
Come:
    STA soc_who
    JSR Person
    LDA soc_side
    ORA soc_side+1
    ORA soc_side+2
    ORA soc_side+3
    BNE @Slow
    LDY #2                      ; (most are far away)
    LDX #0
    LDA (soc_p), Y
    JSR Near
    BCC @Far
    INY
    INX
    LDA (soc_p), Y
    JSR Near
    BCC @Far
    JMP @Slow
  @Far:
    RTS
  @Slow:
    LDA soc_who
    LDX #14
  : CMP soc_home, X
    BEQ @No
    DEX
    BPL :-
    JSR Valid
    BCC @Far
    JSR Where
    LDA #0
    STA p_edge
    LDX #0
    LDA soc_fx
    JSR Near
    BCC @Far
    INX
    LDA soc_fy
    JSR Near
    BCC @Far
    LDA p_ring
    BEQ :+
    LDA p_edge                  ; (where the player sees it nobody comes out of nothing; only now and then, when there was no
    BNE :+                      ;  place for them before)
    LDA framecounter
    AND #$7F
    CMP #24
    BCS @Far
  : JSR ToWindow
    BCC @Far
    STX big_buf+1
    STY big_buf+2
    LDA #$FF                    ; a place
    LDX #14
  : CMP soc_home, X
    BEQ @Free
    DEX
    BPL :-
    LDA p_edge
    BNE @No
    LDX #14                     ; all are taken: one of those whom the player does not see goes
  @Unseen:
    STX soc_t+6
    TXA
    ASL A
    ASL A
    ASL A
    ASL A
    TAY
    LDX mapobj_physX, Y
    LDA mapobj_physY, Y
    TAY
    JSR ToFloor
    LDX #0
    LDA soc_fx
    JSR Near
    LDX #1
    LDA soc_fy
    JSR Near
    LDX soc_t+6
    LDA p_edge
    BNE @Goes
    DEX
    BPL @Unseen
  @No:
    RTS
  @Goes:
    JSR Away
  @Free:
    LDA soc_who
    STA soc_home, X
    TXA
    ASL A
    ASL A
    ASL A
    ASL A
    STA tmp+14
    LDA #>mapobj
    STA tmp+15
    LDY #4
    LDA (soc_p), Y              ; (flags)
    ORA big_buf+1
    STA big_buf+1
    LDA soc_t+5                 ; (in one of the rooms they stay where they are)
    BEQ :+
      LDA big_buf+1
      ORA #$40
      STA big_buf+1
  : LDA tmp+14
    PHA
    LDA #<big_buf
    STA tmp+12
    LDA #>big_buf
    STA tmp+13
    LDY #0
    LDA (soc_p), Y
    PHA
    INY
    LDA (soc_p), Y
    JSR LoadSingleMapObject
    PLA
    TAY
    PLA
    TAX
    TYA
    STA mapobj_rawid, X         ; (for DrawMapObject: its pictures)
    RTS

;;  the square (X, Y) of the window: soc_fx, soc_fy = on the floor
ToFloor:
    TXA
    AND #$0F
    STA soc_fx
    TXA
    LSR A
    LSR A
    LSR A
    LSR A
    TAX
    LDA big_w, X
    ASL A
    ASL A
    ASL A
    ASL A
    ORA soc_fx
    STA soc_fx
    TYA
    AND #$0F
    STA soc_fy
    TYA
    LSR A
    LSR A
    LSR A
    LSR A
    TAX
    LDA big_w+4, X
    ASL A
    ASL A
    ASL A
    ASL A
    ORA soc_fy
    STA soc_fy
    RTS

;;  U_ToWindow: soc_fx, soc_fy: X, Y = in the window.  C clear = it is not there
U_ToWindow:
ToWindow:
    LDA soc_fy
    LSR A
    LSR A
    LSR A
    LSR A
    LDX #3
  : CMP big_w+4, X
    BEQ :+
    DEX
    BPL :-
  @No:
    CLC
    RTS
  : TXA
    ASL A
    ASL A
    ASL A
    ASL A
    STA soc_cell
    LDA soc_fy
    AND #$0F
    ORA soc_cell
    TAY
    LDA soc_fx
    LSR A
    LSR A
    LSR A
    LSR A
    LDX #3
  : CMP big_w, X
    BEQ :+
    DEX
    BPL :-
    BMI @No
  : TXA
    ASL A
    ASL A
    ASL A
    ASL A
    STA soc_cell
    LDA soc_fx
    AND #$0F
    ORA soc_cell
    TAX
    SEC
    RTS

;;  U_SocMark: sm_x, sm_y (for the save) = the place on the whole floor
U_SocMark:
    JSR Here
    LDA soc_fx
    STA sm_x
    LDA soc_fy
    STA sm_y
    RTS

;;  soc_here = a bit for each place of a chest that has one
ChestMask:
    LDA #0
    STA soc_here
    LDA soc_floor
    BEQ @Exit                   ; (none at the entrance)
    JSR FloorPtr
    LDY #COUNTS
    LDA (soc_p), Y
    TAX
    INY
    LDA (soc_p), Y
    BEQ :+
      STX soc_p                 ; how many: by depth
      STA soc_p+1
      LDY soc_floor
      DEY
      LDA (soc_p), Y
      JMP :++
  : JSR Row
    TXA
    ASL A
    TAX
    LDA soc_depths+1, X
  : STA soc_t+3
    TAX
    BEQ @Exit
    LDA soc_floor
    JSR Seed
    LDX #L_CHESTS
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

;;  soc_cell = the place of the map for the two coordinates at (soc_p), Y.  C clear = not in the window.  Y kept
Cell:
    LDA (soc_p), Y
    STA soc_fx
    INY
    LDA (soc_p), Y
    STA soc_fy
    DEY
    TYA
    PHA
    JSR ToWindow
    BCC @No
    STX soc_cell                ; $7000 + 64 * row + column
    TYA
    LSR A
    LSR A
    ORA #>mapdata
    STA soc_cell+1
    TYA
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ASL A
    ORA soc_cell
    STA soc_cell
    SEC
  @No:
    PLA
    TAY
    RTS

;;  the chests of this visit, as far as they are in the window, and the door that is shut after a boss
Dress:
    LDX #L_CHESTS
    JSR List
    LDA (soc_p), Y
    STA soc_t+3
    INY
    LDX #0
  @Chest:
    CPX soc_t+3
    BCS @Seal
    LDA soc_mask
    AND lut_SocBit, X
    BEQ @NoChest
      TXA
      PHA
      JSR Cell
      PLA
      TAX
      BCC @NoChest
      JSR Square
  @NoChest:
    INY
    INY
    INX
    BNE @Chest                  ; (always)
  @Seal:
    ; <- flow into

;;  the squares that depend on a mark: a door that is shut or open...
Squares:
    LDX #L_SQUARES
    JSR List
    LDA (soc_p), Y
    STA soc_t+3
    INY
  @One:
    DEC soc_t+3
    BMI @Exit
    LDA (soc_p), Y
    INY
    JSR Cond
    BCC @No
    JSR Cell
    BCC @No
    INY
    INY
    LDA (soc_p), Y
    STY soc_t+4
    JSR SetCell
    LDY soc_t+4
    INY
    BNE @One                    ; (always)
  @No:
    INY
    INY
    INY
    BNE @One                    ; (always)
  @Exit:
    RTS

;;  C set if condition A holds: $FF = always, n = mark n is not set, $40 = the crystal of the dungeon shines, $30 = the one
;;  who speaks is not in one of the rooms, $50 + n = a die with 3 sides shows n (always the same in one visit of a floor);
;;  + $80 = the opposite.  X, Y kept
Cond:
    CMP #$FF
    BNE :+
      SEC
      RTS
  :
    STA soc_t+5
    STX soc_t+6
    AND #$70
    BEQ @Mark
    CMP #$40
    BEQ @Orb
    CMP #$50
    BEQ @Die
      TYA
      PHA
      LDA soc_evobj
      STA soc_who
      LDA soc_t+5
      PHA
      LDA soc_t+6
      PHA
      LDY #4
      JSR WhoBit
      PLA
      STA soc_t+6
      PLA
      STA soc_t+5
      TYA                       ; 1 = in a room
      BEQ :+
        LDA #1
    : STA soc_t+3
      PLA
      TAY
      LDA soc_t+3
      JMP @Test
  @Orb:
    LDA soc_t+5
    PHA
    JSR Orb
    TAX
    PLA
    STA soc_t+5
    CPX #1                      ; (0 = it does not shine)
    LDA #0
    ROL A
    EOR #1
    JMP @Test
  @Die:
    LDA soc_t+5
    PHA
    LDA #3
    JSR Dice
    STA soc_t+3
    PLA
    STA soc_t+5
    AND #$0F
    EOR soc_t+3
    JMP @Test
  @Mark:
    LDA soc_t+5
    AND #$0F
    JSR Mark
    AND soc_flag, X
  @Test:                        ; A = 0: the condition without $80 holds
    LDX soc_t+6
    CMP #1
    BIT soc_t+5
    BMI @Done
    BCC @Yes
    CLC
  @Done:
    RTS
  @Yes:
    SEC
    RTS

;;  A = 0 to A-1, always the same on one visit of a floor (other numbers have another die).  X, Y kept
Dice:
    STA soc_t+3
    LDA soc_floor
    ASL A
    ASL A
    ASL A
    CLC
    ADC soc_seed
    EOR soc_seed+1
    ADC soc_t+3
    ASL A
    ADC #0
    ADC soc_seed+1
  : CMP soc_t+3
    BCC :+
      SBC soc_t+3
      BCS :-
  : RTS

Mark:                           ; mark A (0-15): X = its byte, A = its bit
    PHA
    LSR A
    LSR A
    LSR A
    TAX
    PLA
    AND #7
    STY soc_cell                ; (free here)
    TAY
    LDA lut_SocBit, Y
    LDY soc_cell
    RTS

;;  chest X at soc_cell, open or not, in a room or not.  X, Y kept
Square:
    TYA
    PHA
    STX soc_t+4
    LDX soc_set
    JSR GetCell
    LDY #0
    CMP lut_StyleRoom, X
    BEQ @Room
    CMP #T_RCHEST
    BEQ @Room
    CMP #T_ORCHEST
    BNE :+
  @Room:
      INY
  : LDX soc_t+4
    LDA lut_SocBit, X
    AND soc_open
    BEQ :+
      INY
      INY
  : LDA @Tile, Y
    JSR SetCell
    PLA
    TAY
    RTS
  @Tile: .byte T_CHEST, T_RCHEST, T_OCHEST, T_ORCHEST

;;  U_SocOpened: the chest that was just opened looks so in the memory of the map
U_SocOpened:
    JMP Dress

SetCell:                        ; tile A at soc_cell
    JSR CellPtr
    STA (tmp+6), Y
    RTS
GetCell:
    JSR CellPtr
    LDA (tmp+6), Y
    RTS
  CellPtr:
    LDY soc_cell
    STY tmp+6
    LDY soc_cell+1
    STY tmp+7
    LDY #0
    RTS

;;  U_SocObjects: the 15 people whose pictures this floor has, at u_list, one in 3 bytes
U_SocObjects:
    LDX #44
    LDA #0
  : STA u_list, X
    DEX
    BPL :-
    JSR FloorPtr
    LDY #9
    LDA (soc_p), Y
    TAX
    INY
    LDA (soc_p), Y
    STA soc_p+1
    STX soc_p
    LDY #0
    LDX #0
  @One:
    LDA (soc_p), Y
    STA u_list, X
    INX
    INX
    INX
    INY
    CPY #15
    BCC @One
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
    LDX tmp+4
    LDY tmp+5
    JSR ToFloor
    LDX #L_CHESTS
    JSR List
    LDX #0
    INY
  @Chest:
    LDA (soc_p), Y
    CMP soc_fx
    BNE @No
    INY
    LDA (soc_p), Y
    DEY
    CMP soc_fy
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
    JSR Row                     ; (row * 5 * 2 + place) * 2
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
  : ASL A
    ROL soc_p+1
    ADC soc_t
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

;;  U_SocTalk: to object talkobj of mapobj: its script begins
U_SocTalk:
    JSR Dungeon
    LDA talkobj
    LSR A
    LSR A
    LSR A
    LSR A
    TAX
    LDA soc_home, X
    STA soc_evobj
    JSR Person
    LDY #6
    ; <- flow into

Begin:                          ; the script at (soc_p), Y
    LDA (soc_p), Y
    STA soc_ev
    INY
    LDA (soc_p), Y
    STA soc_ev+1
    LDA #0
    STA soc_wait                ; (a reset in the middle of a pause or a walk leaves it: battery RAM)
    RTS

;;  U_SocLook: A was pressed in front of the square (tmp+4, tmp+5).  C set = something happens
U_SocLook:
    BIT cur_map
    BMI :+
      FARJSR U_Barrel
      RTS
  : JSR Look
    LDA #0
    RTS
Look:
    LDX tmp+4
    LDY tmp+5
    JSR ToFloor
    LDX #L_LOOKS
    JSR List
    LDA (soc_p), Y
    TAX
    BEQ @None
    INY
  @One:
    LDA (soc_p), Y
    INY
    CMP soc_fx
    BNE @No
    LDA (soc_p), Y
    CMP soc_fy
    BNE @No
      INY
      JSR Begin
      SEC
      RTS
  @No:
    INY
    INY
    INY
    DEX
    BNE @One
  @None:
    CLC
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  U_SocRun: what happens goes on, up to something that the game has to do.  A = 0: it is over, 1: text X ($100 * Y),
;;  2: a battle against formation X, 3: to another place, 4: out of the dungeon, 5: the map is drawn anew, 6: shop X
;;  (1 and 5 go on afterwards, 2 when it is won)

U_SocRun:
    LDA #0
    STA tileprop
    STA tileprop+1
    JSR Dungeon
Command:                        ; the next one, and its numbers (at most 47), are copied from the bank of the scripts
    LDA soc_ev
    STA tmp+6
    LDA soc_ev+1
    STA tmp+7
    LDA #<.BANK(Ev0)
    LDX #49
    JSR Fetch
    LDY #0
    LDA (soc_p), Y
    TAX
    LDA lut_CmdHi, X
    PHA
    LDA lut_CmdLo, X
    PHA
    INY                         ; (Y = 1: its first number)
    RTS

lut_CmdLo: .byte <(C_End-1), <(C_Text-1), <(C_Battle-1), <(C_Set-1), <(C_Clr-1), <(C_If-1), <(C_Goto-1), <(C_Give-1), <(C_Gil-1), <(C_Ask-1)
           .byte <(C_Leave-1), <(C_Next-1), <(C_Place-1), <(C_Shop-1), <(C_Draw-1), <(C_Heal-1), <(C_Jingle-1), <(C_Has-1), <(C_Rnd-1)
           .byte <(C_Gone-1), <(C_AllGone-1), <(C_Deal-1), <(C_Switch-1), <(C_Speak-1), <(C_Side-1), <(C_Lines-1), <(C_Check-1), <(C_Fight-1), <(C_Home-1), <(C_Mark-1), <(C_Unmark-1), <(C_Wild-1), <(C_Air-1), <(C_Sound-1), <(C_Wait-1), <(C_Walk-1)
lut_CmdHi: .byte >(C_End-1), >(C_Text-1), >(C_Battle-1), >(C_Set-1), >(C_Clr-1), >(C_If-1), >(C_Goto-1), >(C_Give-1), >(C_Gil-1), >(C_Ask-1)
           .byte >(C_Leave-1), >(C_Next-1), >(C_Place-1), >(C_Shop-1), >(C_Draw-1), >(C_Heal-1), >(C_Jingle-1), >(C_Has-1), >(C_Rnd-1)
           .byte >(C_Gone-1), >(C_AllGone-1), >(C_Deal-1), >(C_Switch-1), >(C_Speak-1), >(C_Side-1), >(C_Lines-1), >(C_Check-1), >(C_Fight-1), >(C_Home-1), >(C_Mark-1), >(C_Unmark-1), >(C_Wild-1), >(C_Air-1), >(C_Sound-1), >(C_Wait-1), >(C_Walk-1)

More:                           ; A bytes were read: the next command
    JSR Stop
    JMP Command
Stop:                           ; A bytes were read; it goes on there (now or later)
    CLC
    ADC soc_ev
    STA soc_ev
    BCC :+
      INC soc_ev+1
  : RTS

C_End:
    LDA #0
    STA soc_ev+1
    RTS
C_Text:                         ; number (2)
    LDA (soc_p), Y
    PHA
    INY
    LDA (soc_p), Y
    PHA
    LDY #3                      ; a question follows?
    LDA (soc_p), Y
    CMP #9
    BNE :+
      LDA #0
      STA joy_b                 ; (B from before the text does not count)
      LDA #1
      STA soc_ask
  : LDA #3
    JSR Stop
    PLA
    TAY
    PLA
    TAX
    LDA #1
    RTS
C_Wild:                         ; one of the battles of this floor
    FARJSR U_SocPick
    STA btlformation
    FARJSR U_SocBattle
    LDA #1
    JSR Stop
    LDX btlformation
    LDA #2
    RTS
C_Sound:                        ; which
    LDA (soc_p), Y
    FARJSR U_SocSound
    LDA #<.BANK(C_Sound)
    STA cur_bank
    LDA #2
    JMP More
C_Walk:                         ; direction (0 right, 1 up, 2 left), squares: who spoke walks there; 0 = only turns
    FARJSR U_SocWalk
    LDA #3
    BCC :+
      JMP More
  : LDA #0
    RTS
C_Wait:                         ; frames: people go on walking; hammers in the first half of the bridge scene
    LDX soc_wait
    BNE :+
      LDA (soc_p), Y
      STA soc_wait
      TAX
  : DEX
    STX soc_wait
    BEQ @Over
    LDA soc_flag
    LSR A
    BCS @Quiet
    LDA (soc_p), Y              ; an odd number of frames: they hurry
    LSR A
    TXA
    LDY #6                      ; (4-6: a round of 32 frames; 0-3: of 64)
    BCS :+
      LDY #3
      AND #$3F
      BPL @Tap                  ; (always)
  : AND #$1F
    ORA #$80
  @Tap:
    CMP @When, Y
    BEQ @Blow
    DEY
    BPL @Tap
  @Quiet:
    LDA #0
    RTS
  @Blow:
    LDA #7
    STA sq2_sfx                 ; (so long the music leaves it alone)
    LDA #$81
    STA $4004
    LDA @Pitch, Y
    STA $4006
    LDA #$08
    STA $4005
    STA $4007
    LDA #0
    RTS
  @When:  .byte 60, 53, 42, 32, $80+29, $80+20, $80+13  ; the frames count down
  @Pitch: .byte $32, $42, $32, $42, $3B, $2F, $21       ; metal: 2200 and 1670 Hz in turn; 1860, 2330 and 3300 when they hurry (as on the GBA)
  @Over:
    LDA #2
    JMP More
C_Air:                          ; the airship comes up from the sands: the ground shakes
    LDA #<.BANK(C_Air)
    STA cur_bank                ; (CallMusicPlay comes back to it)
    LDA #90
  @Frame:
    PHA
    JSR WaitForVBlank_L
    LDA #>oam
    STA $4014
    PLA
    PHA
    AND #2
    STA move_ctr_x
    JSR SetSMScroll
    LDA #0
    STA move_ctr_x
    LDA #$38
    STA $400C
    LDA #$0E
    STA $400E
    STA $400F
    JSR CallMusicPlay
    PLA
    SEC
    SBC #1
    BNE @Frame
    LDA #$30
    STA $400C
    LDX #L_SHIPS
    JSR List
    INY
    INY
    INY
    LDA (soc_p), Y
    STA soc_airx
    INY
    LDA (soc_p), Y
    STA soc_airy
    LDA #1
    JMP More
C_Battle:                       ; formation
    LDA (soc_p), Y
    PHA
    LDA #2
    JSR Stop
    PLA
    TAX
    LDA #2
    RTS
C_Set:                          ; mark
    LDA (soc_p), Y
    STA soc_bit
    JSR Mark
    ORA soc_flag, X
    BNE :+                      ; (always)
C_Clr:
    LDA (soc_p), Y
    STA soc_bit
    JSR Mark
    EOR #$FF
    AND soc_flag, X
  : STA soc_flag, X
    JSR Change
    LDX #L_SQUARES              ; does a square depend on it?
    JSR List
    LDA (soc_p), Y
    TAX
    BEQ @No
    INY
  @One:
    LDA (soc_p), Y
    AND #$7F
    CMP soc_bit
    BEQ @Yes
    INY
    INY
    INY
    INY
    DEX
    BNE @One
  @No:
    LDA #2
    JMP More
  @Yes:                         ; then their blocks come once more, and the screen is drawn anew
    LDX #L_SQUARES
    JSR List
    LDA (soc_p), Y
    STA soc_t+3
  @Block:
    INY
    INY
    LDA (soc_p), Y
    STA soc_fx
    INY
    LDA (soc_p), Y
    STA soc_fy
    INY
    TYA
    PHA
    JSR ToWindow
    BCC :+
      TXA
      LSR A
      LSR A
      LSR A
      LSR A
      TAX
      TYA
      LSR A
      LSR A
      LSR A
      LSR A
      TAY
      LDA big_need, X
      ORA lut_SocBit, Y
      STA big_need, X
  : PLA
    TAY
    DEC soc_t+3
    BNE @Block
  : JSR Piece
    BCS :-
    JSR Everybody
    LDA #2
    JSR Stop
    LDA #5
    RTS
C_Mark:                         ; the same, but nobody sees it now (before the floor is there, or if another one follows)
    LDA (soc_p), Y
    JSR Mark
    ORA soc_flag, X
    BNE :+                      ; (always)
C_Unmark:
    LDA (soc_p), Y
    JSR Mark
    EOR #$FF
    AND soc_flag, X
  : STA soc_flag, X
    LDA #2
    JMP More
C_If:                           ; condition, where to go if it does not hold (2)
    LDA (soc_p), Y
    JSR Cond
    BCC Jump
    LDA #4
    JMP More
C_Goto:                         ; where (2)
    DEY
Jump:                           ; to the address behind the byte at Y
    INY
    LDA (soc_p), Y
    STA soc_ev
    INY
    LDA (soc_p), Y
    STA soc_ev+1
    JMP Command
C_Give:                         ; item, amount
    LDA (soc_p), Y
    TAX
    INY
    LDA (soc_p), Y
    CLC
    ADC items, X
    CMP #100
    BCC :+
      LDA #99
  : STA items, X
    LDA #3
    JMP More
C_Gil:                          ; amount (3) more
    LDX #0
    CLC
  : LDA gold, X
    ADC (soc_p), Y
    STA gold, X
    INY
    INX
    TXA
    EOR #3
    BNE :-
    LDA gold+2                  ; (999,999 at most)
    CMP #^1000000
    BCC @Fine
    BNE @Most
    LDA gold+1
    CMP #>1000000
    BCC @Fine
    BNE @Most
    LDA gold
    CMP #<1000000
    BCC @Fine
  @Most:
      LDA #<999999
      STA gold
      LDA #>999999
      STA gold+1
      LDA #^999999
      STA gold+2
  @Fine:
    LDA #4
    JMP More
C_Ask:                          ; (behind a text) where to go after a no (2)
    LDA soc_ask
    LDX #0
    STX soc_ask
    CMP #2
    BNE :+
      JMP C_Goto
  : LDA #3
    JMP More
C_Leave:
    JSR C_End
    LDA #4
    RTS
C_Next:
    JSR C_End
    JSR NextFloor
    LDA #3
    RTS
C_Place:                        ; floor, start
    LDA (soc_p), Y
    ORA #$80
    STA cur_map
    INY
    LDA (soc_p), Y
    PHA
    LDA #3
    JSR Stop
    LDA #0
    STA inroom
    LDX #L_STARTS
    JSR List
    PLA
    JSR StartNo
    LDA #3
    RTS
C_Shop:                         ; number
    LDA (soc_p), Y
    PHA
    LDA #2
    JSR Stop
    PLA
    TAX
    LDA #6
    RTS
C_Draw:
    LDA #1
    JSR Stop
    LDA #5
    RTS
C_Heal:                         ; what: 0 all the HP, 1 all the MP, 2 only 1 HP, 3 no MP, 4 HP, MP and ailments
    LDA (soc_p), Y
    STA soc_t+3
    LDX #0
  @One:
    LDA soc_t+3
    CMP #4
    BEQ @All
    CMP #1
    BCC @HP
    BEQ @MP
    TAY
    LDA ch_ailments, X          ; (the dead stay dead, stones stay stones)
    AND #AIL_DEAD | AIL_STONE
    BNE @Next
    CPY #3
    BEQ @NoMP
      LDA #1
      STA ch_curhp, X
      LDA #0
      STA ch_curhp+1, X
      BEQ @Next
  @NoMP:
    LDA #0
    STA ch_curmp16, X
    STA ch_curmp16+1, X
    BEQ @Next
  @All:
    LDA #0
    STA ch_ailments, X
    JSR @Full
    JMP @MP
  @HP:
    LDA ch_ailments, X
    AND #AIL_DEAD | AIL_STONE
    BNE @Next
    JSR @Full
    JMP @Next
  @MP:
    LDA ch_maxmp16, X
    STA ch_curmp16, X
    LDA ch_maxmp16+1, X
    STA ch_curmp16+1, X
  @Next:
    TXA
    CLC
    ADC #$40
    TAX
    BNE @One
    LDA #2
    JMP More
  @Full:
    LDA ch_maxhp, X
    STA ch_curhp, X
    LDA ch_maxhp+1, X
    STA ch_curhp+1, X
    RTS
C_Jingle:                       ; which: with the next text
    LDA (soc_p), Y
    STA dlgsfx
    LDA #2
    JMP More
C_Has:                          ; item, where to go if the party has none (2)
    LDA (soc_p), Y
    TAX
    LDA items, X
    BNE :+
      JMP Jump
  : LDA #4
    JMP More
C_Rnd:                          ; of how many; then an address (2) for each: one of them
    LDA (soc_p), Y
    PHA
    STA soc_t+2
    LDA framecounter
  : CMP soc_t+2
    BCC :+
    SBC soc_t+2
    BCS :-
  : STA soc_t+2
    PLA
    LDA soc_t+2
    ASL A
    CLC
    ADC #1
    TAY
    JMP Jump

Change:                         ; who is there, and which squares, can be others now
    LDA soc_p
    PHA
    LDA soc_p+1
    PHA
    JSR Everybody
    JSR Dress
    PLA
    STA soc_p+1
    PLA
    STA soc_p
    RTS

C_Gone:                         ; whom ($FF: the one who spoke): not there any more
    LDA (soc_p), Y
    CMP #$FF
    BNE :+
      LDA soc_evobj
  : STA soc_who
    LDY #0
    JSR WhoBit
    ORA soc_gone, X
    STA soc_gone, X
    JSR Change
    LDA #2
    JMP More
C_AllGone:                      ; how many, where to go if not all of the first so many people are gone (2)
    LDA (soc_p), Y
    TAX
  @One:
    DEX
    BMI @Yes
    STX soc_who
    TXA
    PHA
    LDY #0
    JSR WhoBit
    PLA
    TAX
    TYA
    BNE @One
    LDY #1
    JMP Jump
  @Yes:
    LDA #4
    JMP More
C_Deal:                         ; of how many (n); then an address (2) for each: another one for each of the people
    LDA (soc_p), Y
    JSR Dice                    ; (soc_t+3 = n)
    LDX soc_evobj
    BEQ @This
  : CLC
    ADC #7
    CMP soc_t+3
    BCC :+
      SBC soc_t+3
  : DEX
    BNE :--
  @This:
    JMP OneOf
C_Switch:                       ; of how many; then an address (2) for each: always the same on one visit
    LDA (soc_p), Y
    JSR Dice
OneOf:
    ASL A
    CLC
    ADC #1
    TAY
    JMP Jump
C_Speak:                        ; number (2) of the text of person 0; the others have the next ones
    LDA (soc_p), Y
    CLC
    ADC soc_evobj
    PHA
    INY
    LDA (soc_p), Y
    ADC #0
    PHA
    LDA #3
    JSR Stop
    PLA
    TAY
    PLA
    TAX
    LDA #1
    RTS
C_Side:                         ; the one who spoke goes: 0 = home, 1, 2 = to this room
    LDA soc_evobj
    STA soc_who
    LDA (soc_p), Y
    PHA
    LDY #0
    JSR WhoBit
    EOR #$FF
    STA soc_t+3
    AND soc_gone, X
    STA soc_gone, X
    LDA soc_side, X
    AND soc_t+3
    STA soc_side, X
    LDA soc_t+3
    EOR #$FF
    TAY
    PLA
    BEQ @Home
    LSR A
    BCS @One
      TYA
      ORA soc_gone, X
      STA soc_gone, X
  @One:
    TYA
    ORA soc_side, X
    STA soc_side, X
  @Home:
    LDX #14                     ; (the place on the screen: anew)
    LDA soc_evobj
  : CMP soc_home, X
    BEQ :+
    DEX
    BPL :-
    BMI @Done                   ; (always)
  : JSR Away
  @Done:
    JSR Change
    LDA #2
    JMP More
C_Home:                         ; everybody goes home
    JSR AllHere
    JSR Nobody
    LDX #$E0
  : LDA #0
    STA mapobj, X
    TXA
    SEC
    SBC #$10
    TAX
    BCS :-
    JSR Change
    LDA #1
    JMP More
C_Fight:                        ; the first of nine battles, one for three people each
    LDA soc_evobj
    LDX #$FF
    SEC
  : INX
    SBC #3
    BCS :-
    TXA
    ADC (soc_p), Y              ; (C clear)
    PHA
    LDA #2
    JSR Stop
    PLA
    TAX
    LDA #2
    RTS

;;  how many people are in room A (1, 2)
InRoom:
    STA soc_cell+1
    LDX #31
    LDA #0
    STA soc_cell
  @One:
    STX soc_who
    TXA
    PHA
    LDY #4
    JSR WhoBit
    TYA
    BEQ @Next
    LDY #0
    JSR WhoBit
    INY
    CPY soc_cell+1
    BNE @Next
      INC soc_cell
  @Next:
    PLA
    TAX
    DEX
    BPL @One
    LDA soc_cell
    RTS

;;  how many of the three people of kind A are gone
OfKind:
    STA soc_cell
    ASL A
    ADC soc_cell
    TAX
    LDA #0
    STA soc_cell
    LDA #3
    STA soc_cell+1
  @One:
    STX soc_who
    TXA
    PHA
    LDY #0
    JSR WhoBit
    TYA
    CLC
    ADC soc_cell
    STA soc_cell
    PLA
    TAX
    INX
    DEC soc_cell+1
    BNE @One
    LDA soc_cell
    RTS

;;  the task of Bahamut: X = 0-2: Y = the kind of dragon, A = how many are left
Task:
    STX soc_t+4
    LDA #10
    JSR Dice
    JSR @Row
    LDA soc_kindrows, Y
    PHA                         ; the kind
    JSR OfKind
    STA soc_t
    LDA #11                     ; (another die: which row of numbers)
    JSR Dice
    CMP #10
    BCC :+
      LDA #0
  : JSR @Row
    LDA soc_countrows, Y
    SEC
    SBC soc_t
    BCS :+
      LDA #0
  : STA soc_t
    PLA
    TAY
    LDX soc_t+4
    LDA soc_t
    RTS
  @Row:                         ; Y = A * 3 + soc_t+4
    STA soc_t+3
    ASL A
    ADC soc_t+3
    ADC soc_t+4
    TAY
    RTS
soc_kindrows:   .incbin "gba/soc_kindrows.bin"
soc_countrows:  .incbin "gba/soc_countrows.bin"
soc_kindnames:  .incbin "gba/soc_kindnames.bin"     ; 16 bytes each

;;  the numbers of beavers for the rooms: X = 0, 1: 1-10
Beavers:
    TXA
    CLC
    ADC #20                     ; (dice of their own)
    JSR Dice
  : CMP #10                     ; (the second die has 21 sides: 20 is 0, too)
    BCC :+
      SBC #10
      BCS :-
  : ADC #1
    RTS

C_Lines:                        ; 0 = two numbers for the beavers, 1 = the dragons, for the next text; 2 = those that are
    LDA soc_p                   ;  left: then an address (2) for 1, 2 and 3 lines
    PHA
    LDA soc_p+1
    PHA
    LDA (soc_p), Y
    STA soc_bit
    BNE @Dragons
    LDX #1
    JSR Beavers
    LDY #0
    JSR Digits
    LDA #0
    STA dlg_item, Y
    LDX #0
    JSR Beavers
    LDY #18
    JSR Digits
    LDA #0
    STA dlg_item, Y
    BEQ @Back
  @Dragons:
    LDX #0
    STX soc_r+1                 ; lines
  @One:
    JSR Task
    BEQ @Next
    STA soc_here
    TYA
    ASL A
    ASL A
    ASL A
    ASL A
    STA soc_r                   ; (9 names)
    TXA
    PHA
    LDX soc_r+1
    LDY @Line, X
    INC soc_r+1
    LDX soc_r
    LDA #15
    STA soc_r
  : LDA soc_kindnames, X
    BEQ :+
      STA dlg_item, Y
      INY
      INX
      DEC soc_r
      BNE :-
  : LDA #DLG_COLON
    STA dlg_item, Y
    INY
    LDA #$FF
    STA dlg_item, Y
    INY
    LDA soc_here
    JSR Digits
    LDA #0
    STA dlg_item, Y
    PLA
    TAX
  @Next:
    INX
    CPX #3
    BCC @One
  @Back:
    PLA
    STA soc_p+1
    PLA
    STA soc_p
    LDA soc_bit
    CMP #2
    BEQ :+
      LDA #2
      JMP More
  : LDA soc_r+1
    ASL A
    TAY                         ; (1: the first address)
    DEY
    JMP Jump
  @Line: .byte 0, 18, 36
Digits:                         ; number A (1-99) at dlg_item + Y
    LDX #0
    SEC
  : SBC #10
    BCC :+
    INX
    BNE :-
  : ADC #10
    PHA
    TXA
    BEQ :+
      ORA #$80
      STA dlg_item, Y
      INY
  : PLA
    ORA #$80
    STA dlg_item, Y
    INY
    RTS

C_Check:                        ; what: 0 = the beavers are where they should be, 1 = the dragons are beaten; where to go if
    LDA soc_p                   ;  not (2)
    PHA
    LDA soc_p+1
    PHA
    LDA (soc_p), Y
    BNE @Dragons
    LDA #1                      ; (room 1 is on the left, 2 on the right)
    JSR InRoom
    STA soc_t+4
    LDX #0
    JSR Beavers
    CMP soc_t+4
    BNE @No
    LDA #2
    JSR InRoom
    STA soc_t+4
    LDX #1
    JSR Beavers
    CMP soc_t+4
    BNE @No
  @Yes:
    PLA
    STA soc_p+1
    PLA
    STA soc_p
    LDA #4
    JMP More
  @Dragons:
    LDX #2
  : JSR Task
    BNE @No
    DEX
    BPL :-
    BMI @Yes                    ; (always)
  @No:
    PLA
    STA soc_p+1
    PLA
    STA soc_p
    LDY #1
    JMP Jump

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

;;  X, Y = where the party is in the window; soc_fx, soc_fy = on the floor
Here:
    LDA sm_scroll_y
    CLC
    ADC #7
    AND #$3F
    PHA
    TAY
    LDA sm_scroll_x
    CLC
    ADC #7
    AND #$3F
    PHA
    TAX
    JSR ToFloor
    PLA
    TAX
    PLA
    TAY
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
      TXA                       ; the ship is there: on board
      PHA
      LDX tmp+4
      LDY tmp+5
      JSR ToFloor
      PLA
      TAX
      LDA soc_fx
      CMP soc_shipx
      BNE :+
      LDA soc_fy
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
    LDA soc_fx
    STA soc_shipx
    LDA soc_fy
    STA soc_shipy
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
    LDA soc_fx
    CMP soc_airx
    BNE @No
    LDA soc_fy
    CMP soc_airy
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
      LDA soc_fx
      STA soc_airx
      LDA soc_fy
      STA soc_airy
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

.segment "BANK_1E"

;;  U_SocSound: sound A of the scripts.  Each: 0 = the noise ($400C-F), 1 = square 2 ($4004-7); four values; frames until it comes again
;;  (or the script goes on); how often
; Fitted to recordings of the GBA's: length, how the loudness goes, pitch.  The fourth value has $08 = the longest time of the chip's own
; counter: with 0 (up to build 30) it cut the sounds off after 0.08 seconds, and with $18 after 0.02
lut_Sounds: .byte 0, $02, $00, $0E, $08,  5, 2      ; a lock opens: two low clicks
            .byte 0, $04, $00, $0D, $08, 20, 1      ; a way opens: a third of a second
            .byte 1, $8F, $08, $19, $08, 30, 1      ; a part fits: a bell of 4300 Hz
            .byte 0, $03, $00, $08, $08,  5, 2      ; a bite: two crunches
            .byte 0, $0F, $00, $07, $08, 45, 1      ; a roar: a second
            .byte 0, $0F, $00, $0D, $08, 38, 2      ; the Titan's voice: a low rumble, a second and a half
            .byte 1, $81, $08, $54, $08, 30, 1      ; "!" over the head of who spoke: a short blip of 1300 Hz
            .byte 0, $30, $00, $00, $08, 62, 1      ; the ruby rises from the party to the Titan: silence
            .byte 1, $8D, $8D, $2F, $08, 30, 1      ; and sparkles: up from 2300 Hz, and it rings
            .byte 1, $8F, $BC, $4F, $08, 42, 2      ; healed: from 1400 Hz up to 7000, two times; the screen goes white and comes back
            .byte 1, $8F, $BC, $4F, $08, 42, 2      ; the same, but it goes dark
SHOW_NOTE = 6
SHOW_RUBY = 7
SHOW_SPARK = 8
SHOW_WHITE = 9
SHOW_DARK = 10
U_SocSound:
    STA soc_k
    ASL A
    ASL A
    ASL A
    SEC
    SBC soc_k
    STA soc_row                 ; (* 7)
    TAX
    LDA lut_Sounds+6, X
    STA soc_n
    LDA #0
    STA soc_e
    LDA #<.BANK(U_SocSound)
    STA cur_bank                ; (CallMusicPlay comes back to it)
  @Again:
    LDX soc_row
    LDA lut_Sounds, X
    BEQ :+
      LDA lut_Sounds+5, X
      STA sq2_sfx               ; (so long the music leaves it alone)
      LDA #<-8
  : CLC
    ADC #$0C
    TAY
    LDA lut_Sounds+1, X
    STA $4000, Y
    LDA lut_Sounds+2, X
    STA $4001, Y
    LDA lut_Sounds+3, X
    STA $4002, Y
    LDA lut_Sounds+4, X
    STA $4003, Y
    LDA lut_Sounds+5, X
    STA soc_f
  @Wait:
    JSR WaitForVBlank_L
    LDA #>oam
    STA $4014
    LDA soc_k
    CMP #SHOW_WHITE
    BCS @Fade
    CMP #SHOW_NOTE
    BCC @Drawn
      FARJSR U_SocTiles
  @Drawn:
    JSR SetSMScroll
    JSR CallMusicPlay
    LDA soc_k
    CMP #SHOW_NOTE
    BCC :+
      FARJSR U_SocShow
  : INC soc_e
    DEC soc_f
    BNE @Wait
    DEC soc_n
    BNE @Again
    RTS
  @Fade:                        ; to white or black in 32 frames, and back in 32: a step every 8 frames
    LDA soc_e
    AND #7
    BNE @Drawn
    LDA soc_e
    LSR A
    LSR A
    LSR A
    CMP #8
    BCS @Drawn
    CMP #4
    BCC :+
      EOR #7                    ; 3, 2, 1, 0
      BCS :++
  : ADC #1                      ; 1, 2, 3, 4
  : ASL A
    ASL A
    ASL A
    ASL A
    BNE :+
      JSR DrawMapPalette        ; (as it was)
      JMP @Drawn
  : STA soc_l
    LDA $2002
    LDA #$3F
    STA $2006
    LDX #0
    STX $2006
    LDY soc_k
  @Colour:
    LDA cur_pal, X
    CPY #SHOW_DARK
    BEQ @Dark
      CMP #$0F
      BNE :+
        LDA #$F0                ; (black: one step below the dark grey)
    : CLC
      ADC soc_l
      CMP #$40
      BCC @Put
      LDA #$30
      BNE @Put
  @Dark:
    SEC
    SBC soc_l
    BCS @Put
      LDA #$0F
  @Put:
    STA $2007
    INX
    CPX #32
    BNE @Colour
    JMP @Drawn

.segment "BANK_1D"
;;  U_SocShow: the pictures of a sound, with the last four sprites, for the next frame: "!" over the head of who spoke; the ruby between the
;;  party and the Titan, who stands to its right
U_SocShow:
    LDA soc_k
    CMP #SHOW_WHITE
    BCS @Rts
    CMP #SHOW_NOTE
    BNE @Ruby
    LDX #14
  : LDA soc_home, X
    CMP soc_evobj
    BEQ :+
      DEX
      BPL :-
  @Rts:
    RTS
  : TXA
    ASL A
    ASL A
    ASL A
    ASL A
    TAX                         ; where he is on the screen (as in DrawMapObject)
    LDA mapobj_gfxX, X
    SEC
    SBC sm_scroll_x
    ASL A
    ASL A
    ASL A
    ASL A
    CLC
    ADC mapobj_ctrX, X
    STA soc_l
    LDA mapobj_gfxY, X
    SEC
    SBC sm_scroll_y
    ASL A
    ASL A
    ASL A
    ASL A
    CLC
    ADC mapobj_ctrY, X
    TAY
    LDX #12
  @One:
    TYA
    CLC
    ADC @Note, X
    STA oam+$F0, X
    LDA @Note+1, X
    STA oam+$F1, X
    LDA @Note+2, X
    STA oam+$F2, X
    LDA soc_l
    CLC
    ADC @Note+3, X
    STA oam+$F3, X
    DEX
    DEX
    DEX
    DEX
    BPL @One
    RTS
  @Note:                        ; up, tile, attributes, across
    .byte <-16, $F0, $00, 0,  <-16, $F0, $40, 8,  <-8, $F1, $00, 0,  <-8, $F1, $40, 8
  @Ruby:
    LDA soc_e                   ; a pixel up and one across in 4 frames, 8 times
    LSR A
    LSR A
    CMP #8
    BCC :+
      LDA #8
  : LDX soc_k
    CPX #SHOW_SPARK
    BNE :+
      LDA #8
  : STA soc_l
    CLC
    ADC #$78
    STA oam+$F3
    LDA #$65
    SEC
    SBC soc_l
    STA oam+$F0
    LDA #$F2
    STA oam+$F1
    LDA #0
    STA oam+$F2
    RTS

.segment "BANK_1C"
;;  the pictures of the outdoor floors: first in the bank, as LoadTilesetAndMenuCHR takes them by whole pages (ADC #>soc_chr).  (In builds
;;  31 to 34 the routine below stood before them, and every one of these floors was scrambled.)
soc_chr:  .incbin "gba/soc_chr.bin"         ; 2 KB each: forest, desert, world
.assert <soc_chr = 0, lderror, "soc_chr has to begin on a page"

;;  U_SocTiles: in the first frame, during VBlank: the pictures of U_SocShow, in the tiles of the last of the 15 people (this floor has 12)
U_SocTiles:
    LDX soc_e
    BNE @Rts
    LDA $2002
    LDA #$1F
    STA $2006
    STX $2006
  : LDA @Tiles, X
    STA $2007
    INX
    CPX #48
    BNE :-
  @Rts:
    RTS
  @Tiles:
    .byte $0F, $3F, $7E, $7E, $7E, $7E, $7F, $7E, $00, $0F, $3F, $3F, $3F, $3F, $3F, $3F   ; the balloon, its left half (the right one is its mirror picture)
    .byte $3F, $1F, $03, $01, $00, $00, $00, $00, $0F, $03, $01, $00, $00, $00, $00, $00   ; below that
    .byte $00, $3C, $62, $E1, $81, $42, $24, $18, $00, $00, $3C, $7E, $7E, $3C, $18, $00   ; the star ruby

.segment "BANK_15"
;;  U_SocWalk: C_Walk's numbers are at (soc_p)+1.  A square takes 32 frames, as for everybody (AnimateAndDrawMapObject moves them).  C set = it is over
U_SocWalk:
    LDX #14
  : LDA soc_home, X
    CMP soc_evobj
    BEQ :+
      DEX
      BPL :-
      SEC                       ; (nobody)
      RTS
  : TXA
    ASL A
    ASL A
    ASL A
    ASL A
    TAX
    LDA mapobj_spdX, X
    ORA mapobj_spdY, X
    BNE @On                     ; between two squares
    LDA soc_wait
    BNE :+
      LDY #2
      LDA (soc_p), Y
      STA soc_wait
      INC soc_wait
  : LDY #1
    LDA (soc_p), Y
    TAY
    LDA @Lo, Y
    STA mapobj_tsaptr, X
    LDA @Hi, Y
    STA mapobj_tsaptr+1, X
    DEC soc_wait
    SEC
    BEQ @Rts
    LDA #$05                    ; a dull step
    STA $400C
    LDA #$0F
    STA $400E
    LDA #$08
    STA $400F
    STA mapobj_face, X          ; (not 0: he is on his way)
    DEY
    BEQ @Up
    BPL @Left
      INC mapobj_physX, X
      LDA #1
      STA mapobj_spdX, X
      BNE @On
  @Up:
    DEC mapobj_physY, X
    DEC mapobj_gfxY, X
    LDA #$0F
    STA mapobj_ctrY, X
    LDA #<-1
    STA mapobj_spdY, X
    BNE @On
  @Left:
    DEC mapobj_physX, X
    DEC mapobj_gfxX, X
    LDA #$0F
    STA mapobj_ctrX, X
    LDA #<-1
    STA mapobj_spdX, X
  @On:
    CLC
  @Rts:
    RTS
  @Lo: .byte <lut_2x2MapObj_Right, <lut_2x2MapObj_Up, <lut_2x2MapObj_Left
  @Hi: .byte >lut_2x2MapObj_Right, >lut_2x2MapObj_Up, >lut_2x2MapObj_Left

.segment "BANK_1C"
soc_sets: .incbin "gba/soc_sets.bin"

;;  U_SocTileset: a floor with a set of its own (soc_set): properties, tiles and colours at $0400, C set.
;;  Else C clear
U_SocTileset:
    LDX soc_set
    CPX #SOC_OWN
    BCC :+
      CLC
      RTS
  : LDA @Lo, X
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
    SEC
    RTS                         ; (a floor of the first two dungeons, or a world)
  @Lo:
.repeat SOC_OWN, k
    .byte <(soc_sets+k*$3B0)
.endrepeat
  @Hi:
.repeat SOC_OWN, k
    .byte >(soc_sets+k*$3B0)
.endrepeat

.segment "BANK_0F"

;;  U_SocTrack: A = the music of the floor (of the original's maps: A stays, or what Dawn of Souls plays there)
U_SocTrack:
    BIT cur_map
    BMI :+
      LDX cur_tileset
      LDA lut_TilesetMusicTrack, X
      LDX cur_map
      LDY lut_MapTrack, X
      BEQ @Exit
      TYA
    @Exit:
      RTS
  : JSR FloorPtr
    LDY #TRACK
    LDA (soc_p), Y
    RTS

;;  tmp+6 = the set with art of its own of this floor, big_copy = how it begins: how many squares, how many pictures, 9
;;  colours.  C clear: it has none
ArtHead:
    LDA soc_set
    CMP #SOC_ART
    BCC @None
    JSR @At
    LDX #11
    JSR FarCopy
    LDX soc_set
    JSR @At
    SEC
  @None:
    RTS
  @At:
    LDX soc_set
    LDA lut_SocArtLo-SOC_ART, X
    STA tmp+6
    LDA lut_SocArtHi-SOC_ART, X
    STA tmp+7
    LDA lut_SocArtBank-SOC_ART, X
    RTS

;;  tmp+6 + A
Further:
    CLC
    ADC tmp+6
    STA tmp+6
    BCC :+
      INC tmp+7
  : RTS

;;  U_SocArt: its pictures ($0000 on; the screen is off).  C clear: the floor has the pictures of the NES
U_SocArt:
    JSR ArtHead
    BCS :+
      RTS
  : LDA big_copy+1
    STA soc_r                   ; pictures - 1
    DEC soc_r
    LDX big_copy                ; behind 11 bytes and 5 for each square
    LDA #11
    JSR Further
  : LDA #5
    JSR Further
    DEX
    BNE :-
    LDA $2002
    LDA #0
    STA $2006
    STA $2006
    LDX #16                     ; the first one is empty
  : STA $2007
    DEX
    BNE :-
  @Tile:                        ; each picture packed: for both planes a bit for each row (1 = a new one follows, 0 = as above)
    LDX soc_set
    LDA lut_SocArtBank-SOC_ART, X
    LDX #18
    JSR FarCopy
    LDX #0
    LDA #2
    STA soc_t
  @Plane:
    LDA big_copy, X
    INX
    STA soc_t+1
    LDY #8
    LDA #0
  @Row:
    ASL soc_t+1
    BCC :+
      LDA big_copy, X
      INX
  : STA $2007
    DEY
    BNE @Row
    DEC soc_t
    BNE @Plane
    TXA
    JSR Further
    DEC soc_r
    BNE @Tile
  @Done:
    SEC
    RTS

;;  the same floor's squares: properties, corners, colours at $0400
ArtSquares:
    JSR ArtHead
    LDX #0                      ; everything is a wall at first
  : LDA lut_Class
    STA tileset_prop, X
    LDA lut_Class+1
    STA tileset_prop+1, X
    INX
    INX
    BNE :-
    LDX #11                     ; colours: twice (the second time for the inside of rooms)
    LDY #8
  : LDA big_copy+2, Y
    STA load_map_pal, X
    STA load_map_pal+$20, X
    DEY
    DEX
    TXA
    AND #3
    BNE :-
    LDA #$0F
    STA load_map_pal, X
    STA load_map_pal+$20, X
    DEX
    BPL :-
    LDX #15
  : LDA lut_People, X
    STA load_map_pal+$10, X
    DEX
    BPL :-
    LDX #3
  : LDA lut_People, X           ; (the box for texts: as everywhere)
    LDA lut_BoxPal, X
    STA load_map_pal+$0C, X
    STA load_map_pal+$2C, X
    DEX
    BPL :-
    LDA big_copy
    STA soc_r                   ; squares left
    LDA #0
    STA soc_r+1                 ; the number of the next one
    LDA #11
    JSR Further
  @Some:                        ; 25 at a time
    LDX soc_set
    LDA lut_SocArtBank-SOC_ART, X
    LDX #125
    JSR FarCopy
    LDX #0
  @Square:
    LDY soc_r                   ; (the last two are the chests)
    CPY #3
    BCS :+
      LDA lut_Chests-1, Y
      STA soc_r+1
  : LDY soc_r+1
    LDA big_copy, X
    STA tsa_ul, Y
    LDA big_copy+1, X
    STA tsa_ur, Y
    LDA big_copy+2, X
    STA tsa_dl, Y
    LDA big_copy+3, X
    STA tsa_dr, Y
    LDA big_copy+4, X
    PHA
    AND #3                      ; its palette, for all four corners
    STX soc_cell
    TAX
    LDA lut_Four, X
    STA tsa_attr, Y
    PLA
    LSR A                       ; what it is, * 2
    AND #$0E
    TAX
    TYA
    ASL A
    TAY
    LDA lut_Class, X
    STA tileset_prop, Y
    LDA lut_Class+1, X
    STA tileset_prop+1, Y
    LDX soc_r+1                 ; ($60-$6F are for the squares of our own)
    INX
    CPX #$60
    BNE :+
      LDX #$70
  : STX soc_r+1
    LDA soc_cell
    CLC
    ADC #5
    TAX
    DEC soc_r
    BEQ @Done
    CPX #125
    BNE @Square
    TXA
    JSR Further
    JMP @Some
  @Done:
    RTS
lut_Chests: .byte T_OCHEST, T_CHEST
lut_Four: .byte $00, $55, $AA, $FF

;;  U_SocFinish: the last thing when the set is there: the tokens for the floor, the colours of its people
.export U_SocFinish
U_SocFinish:
    JSR Pairs
    LDA cur_map
    CMP #$80 | SOC_SCENE
    BNE :+
      JSR Leader
  :     LDA soc_set
    CMP #SET_WORLD
    BEQ @Exit
    JSR FloorPtr
    LDX #$19
    LDY #PAL_PEOPLE
  : LDA (soc_p), Y
    STA load_map_pal, X
    INY
    INX
    CPX #$1C
    BNE :+
      INX
  : CPX #$20
    BNE :--
  @Exit:
    RTS

;;  U_SocStyle: A = the map of the NES whose colours the floor has
U_SocStyle:
    LDX soc_set
    LDA lut_StyleMap, X
    RTS

;;  U_SocSpecial: the squares of our own (stairs, chests...) into the set of the NES that is at $0400
U_SocSpecial:
    LDX soc_set
    CPX #SOC_ART
    BCC :+
      JMP ArtSquares
  :
    LDY lut_StyleOwn, X
    LDA #<soc_special
    STA soc_p
    LDA #>soc_special
    STA soc_p+1
  : DEY
    BMI :+
    LDA soc_p
    CLC
    ADC #7*SOC_SPECIAL
    STA soc_p
    BCC :-
    INC soc_p+1
    BNE :-                      ; (always)
  : LDX #SOC_SPECIAL-1
  @Square:
    TXA
    PHA
    LDY @From, X
    LDA lut_Special, X
    PHA
    ASL A
    TAX
    LDA (soc_p), Y
    STA tileset_prop, X
    INY
    LDA (soc_p), Y
    STA tileset_prop+1, X
    INY
    PLA
    TAX
    LDA (soc_p), Y
    STA tsa_ul, X
    INY
    LDA (soc_p), Y
    STA tsa_ur, X
    INY
    LDA (soc_p), Y
    STA tsa_dl, X
    INY
    LDA (soc_p), Y
    STA tsa_dr, X
    INY
    LDA (soc_p), Y
    STA tsa_attr, X
    PLA
    TAX
    DEX
    BPL @Square
    LDX #15
  : LDA lut_People, X
    STA load_map_pal+$10, X
    DEX
    BPL :-
    RTS
  @From:
.repeat SOC_SPECIAL, k
    .byte 7*k
.endrepeat
