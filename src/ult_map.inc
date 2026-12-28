;;  FF1 Ultimate: the pad on the world map (see ult_map.asm)
.include "gba/mapplaces.inc"            ; (tools/dos_data.py)
MN_ALL      = 3 + MAP_PLACES

;;  MapKeys: in each frame.  Z clear: there is another name (mn_text)
MapKeys:
    LDA #$0F                    ; the colour of the second mark
    STA cur_pal+$14
    LDA #$16
    STA cur_pal+$15
    LDA joy
    AND #$0F
    CMP joy_prevdir
    BEQ @Mark
    STA joy_prevdir
    TAX
    BEQ @Mark
    LDY #1
    AND #$05                    ; right, down
    BNE :+
      LDY #<-1
  : STY mn_dir
  @Step:
    LDA mn_cur
    CLC
    ADC mn_dir
    BPL :+
      LDA #MN_ALL-1
  : CMP #MN_ALL
    BCC :+
      LDA #0
  : STA mn_cur
    JSR Seen
    BCC @Step
    FARJSR U_MapName
    FARJSR U_MapMark
    LDA #1
    RTS
  @Mark:
    FARJSR U_MapMark
    LDA #0
    RTS

;;  C set: entry mn_cur is in the list.  Its place to mn_x, mn_y
Seen:
    LDA mn_cur
    BEQ @Yes                    ; here
    CMP #2
    BCS :+
      LDA ship_x
      LDY ship_y
      LDX ship_vis
      JMP @Craft
  : BNE @Place
      LDA airship_x
      LDY airship_y
      LDX airship_vis
  @Craft:
      STA mn_x
      STY mn_y
      CPX #1
      RTS
  @Place:
    SBC #3                      ; (C is set)
    STA mn_t
    ASL A
    ADC mn_t
    TAY
    LDA lut_MapPlaces+1, Y
    STA mn_x
    LDA lut_MapPlaces+2, Y
    STA mn_y
    LDX lut_MapPlaces, Y
    STX mn_map
    LDA game_flags, X
    AND #GMFLG_SEEN
    CMP #1
    RTS
  @Yes:
    SEC
    RTS

