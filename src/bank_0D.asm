
.include "ult_puzzle_vars.inc"
.import U_GameClear, ItemName, AddGPToParty, StepRoll, U_PuzzleFrame
.export U_PuzzleSlide, U_PuzzleShuffle, U_PuzzleRecord, U_PuzzleGive, U_PuzzleSolved, U_PuzzleCursor, U_PuzzleBeep, U_PuzzleCount
.export EnterEndingScene, MusicPlay_L, EnterBridgeScene_L, __Nasir_CRC_High_Byte

.import DrawComplexString_L, DrawBox_L, UpdateJoy_L, DrawPalette_L
.import WaitForVBlank_L, lut_RNG

.include "variables.inc"
.include "Constants.inc"
.include "macros.inc"

BANK_THIS = $0D


.import FarJsr

.segment "BANK_0D"

;;
;; This bank seems to have a lot of unused space
;;



;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  LUT for score data  [$8000 :: 0x34010]
;;
;;    Score (music) data.  Starts with a pointer table.  Each song/track has 8 bytes.
;;  That 8 bytes is 3 2-byte pointer (one for each of the squares and the tri), followed
;;  by 2 bytes of padding.  After the pointer table is the music data
;;
;;  Music data format is as follows:
;;
;;  00-BF = play a note.  High 4 bits specify note to play:
;;            0x = C, 1x = C#, 2x = D, etc
;;            low 4 bits specify the length of the note (see below)
;;  C0-CF = rest.  Low 4 bits specify length of rest.  Only the triangle
;;            truely rests -- squares simply sustain their current note.
;;  D0    = infinite loop.  A 2 byte pointer follows the 'D0' byte, indicating
;;            where to loop back to
;;  D1-D7 = loop count.  Low bits specify number of times to loop.  2 byte
;;            pointer follows just like D0.  You cannot nest loops in loops, however
;;            you can nest a loop in an infinite loop.
;;  D8-DB = octave select.  Low bits select octave (4 octaves to choose from)
;;  DC-DF = unused (bugged octave select)
;;  E0-EF = envelope pattern select (low bits select which envelope pattern to use)
;;  F0-F7 = unused (does absolutly nothing)
;;  F8    = One byte follows this -- the low 4 bits of which select the envelope speed
;;  F9-FE = Tempo select.  Low bits select which tempo to use
;;  FF    = End of song marker -- stops all music playback.

 .ALIGN $100
lut_ScoreData:
  .INCBIN "bin/0D_8000_scoredata.bin"



.export MiniGame_LoadCHR
;;  the pieces of the puzzle to the pictures of the sprites (the screen is off).  They have 1 bit per dot: the piece
;;  without a number is the high bitplane of all of them.
MiniGame_LoadCHR:
    LDX #$0F
  : LDA lut_BridgeBGPal, X      ; the evening
    STA cur_pal, X
    DEX
    BPL :-
    INX                         ; the clock at 0: it is shown while the question stands, and this memory may hold anything
    STX pz_time
    STX pz_time+1
    STX pz_time+2
    LDA #>lut_MinigameCHR
    STA tmp+1
    STA tmp+3
    LDA $2002
    LDA #$10
    STA $2006
    LDA #$00
    STA $2006
    STA tmp
  @Tile:
      LDY #0
    : LDA (tmp), Y
      STA $2007
      INY
      CPY #8
      BCC :-
      LDA tmp
      AND #$1F
      STA tmp+2
      LDY #0
    : LDA (tmp+2), Y
      STA $2007
      INY
      CPY #8
      BCC :-
      LDA tmp
      CLC
      ADC #8
      STA tmp
      BNE @Tile
      INC tmp+1
      LDA tmp+1
      CMP #>(lut_MinigameCHR + $200)
      BCC @Tile
    RTS

    .RES $1E00 - (* - lut_ScoreData), $FF

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Minigame Puzzle piece CHR  [$9E00 : 0x35E10]
;;
;;    Must be on page boundary

  .ALIGN  $100
lut_MinigameCHR:
  .INCBIN "bin/0D_9E00_puzzle_1bpp.chr"
  
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  DrawFancyTheEndGraphic  [$A000 :: 0x36010]
;;
;;  data for the "The End" graphic.  See 'DrawFancyTheEndGraphic' below for details.
data_TheEndDrawData:
  .INCBIN "bin/0D_A000_theenddrawdata.bin"


  
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  DrawFancyTheEndGraphic  [$A400 :: 0x36410]
;;
;;    Pattern tables at $0800-$0EFF are cleared.  Tiles $80-$E3 are then drawn in a 10x10 box
;;  inside the 'story box' on the NT.
;;
;;    The "The End" graphic is then progressively drawn (one pixel per frame) to the pattern tables.
;;  The graphic is actually a 1-bit image... as only the low bitplane is set... the high bitplane
;;  is always zero.
;;
;;    The graphic is drawn in 2 phases:
;;
;;  PHASE ONE:
;;
;;    It draws the outline.  It does this by keeping track of a pixel position, and every frame, moving that
;;  position in a given direction on the x and/or y axis, "setting" or drawing a pixel each time it moves.
;;  The direction it moves is determined by the above 'data_TheEndDrawData' table.
;;
;;    Each byte in that table is one pixel of movement.  This routine will follow that movement by reading bytes
;;  and moving appropriately until it reaches a '00' termination byte, at which point drawing will be complete.
;;
;;    Each of the low 4 bits of the source byte tell it to move in a direction:
;;          bit 0 ($01) = move right
;;          bit 1 ($02) = move down
;;          bit 2 ($04) = move left
;;          bit 3 ($08) = move up
;;
;;    Any combination of bits may be present, allowing it to move in 8 directions.  In the case of opposing bits
;;  (Left+Right, for example), Left/Up take priority over Right/Down.  Therefore values of $01 and $05 will
;;  both move left.
;;
;;  PHASE TWO:
;;
;;    Once the outline has been traced and drawn, it will trace it AGAIN -- this time performing a sort of
;;  'flood fill'.  Values of $02, $03, or $07 (most downward movement) will result in a straight line being
;;  drawn to the left until it "hits a wall".
;;
;;    Since flood fill occurs on downward movement, this means the "The End" graphic must be drawn more-or-less
;;  in a clockwise fashion, or else the fill will occur on the outside of the graphic, rather than the inside.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

DrawFancyTheEndGraphic:
            @ppuaddr        = $61
    LDA #$00
    STA soft2000
    
    
    ; Clear CHR at $0800 to $0EFF  (tiles $80-EF)
    ;   clearing $80 bytes per frame (1 loop iteration = 1 frame)
    STA @ppuaddr            ;
    LDA #>$0800
    STA @ppuaddr+1          ; set @ppu addr to $0800
    
  @ClearCHRLoop:
        JSR WaitForVBlank_L     ; wait for VBlank
        
        LDA @ppuaddr+1          ; set ppu addr
        STA $2006
        LDA @ppuaddr
        STA $2006
        
        LDX #$80                ; clear $80 bytes
        LDA #$00
        : STA $2007
          DEX
          BNE :-

        LDA #$00                ; reset PPU addr (unnecessary, as we reset the scroll in a bit)
        STA $2006
        STA $2006
        
        JSR TheEnd_EndVblank    ; reset scroll, play music
        
        LDA @ppuaddr            ; Add $80 to low byte
        CLC
        ADC #$80
        STA @ppuaddr
        BNE @ClearCHRLoop       ; if carry...
        
        INC @ppuaddr+1          ; ...inc high byte
        LDA @ppuaddr+1
        CMP #$0F
        BCC @ClearCHRLoop       ; keep looping until high byte reaches $10
    
    
    
    ; Fill the story box (at $20A8) with unique tiles starting at $80
    ;   (that we just cleared).  That way to animate the "The End" graphic,
    ;   we just have to draw to CHR.
    ;
    ; This time, we draw one row of tiles each frame.
    ;   10 rows of tiles, each row has 10 tiles
    
                @drawtile       = $63
                @loopctr        = $64
    
    LDA #<$20A8
    STA @ppuaddr
    LDA #>$20A8
    STA @ppuaddr+1
    
    LDA #$80
    STA @drawtile
    LDA #10
    STA @loopctr
    
  @FillNTLoop:
        JSR WaitForVBlank_L         ; vblank

        LDA @ppuaddr+1              ; ppu addr
        STA $2006
        LDA @ppuaddr
        STA $2006
        
        LDX #10
        : LDA @drawtile             ; draw 10 tiles
          STA $2007
          INC @drawtile             ; (incrementing the tile each time so they're all unique)
          DEX
          BNE :-
          
        LDA #$00                    ; unneccesary ppu addr reset
        STA $2006
        STA $2006
        
        JSR TheEnd_EndVblank        ; scroll reset + music
        
        LDA @ppuaddr                ; move ppu addr down 1 row
        CLC
        ADC #$20
        STA @ppuaddr
        LDA @ppuaddr+1
        ADC #0
        STA @ppuaddr+1
        
        DEC @loopctr                ; loop 
        BNE @FillNTLoop
    
    ; Loop to change the attributes used to make the graphic use
    ;  palette 0.
    ;
    ; Since there are only $13 bytes of attribute data, this can all
    ;  be done in 1 frame
    
    JSR WaitForVBlank_L
    
    LDA #>$23CA                 ; attributes written to $23CA
    STA $2006
    LDA #<$23CA
    STA $2006
    
    LDX #$00
    : LDA lut_TheEnd_AttrTable, X
      STA $2007
      INX
      CPX #$13                  ; $13 bytes of data
      BCC :-
      
    JSR TheEnd_EndVblank
    
    
    ; Update the palette
    ;   This can be done in 1 frame
    LDA #$30
    STA cur_pal+1               ; white
    LDA #$16
    STA cur_pal+2               ; red (not used?)
    
    JSR WaitForVBlank_L
    JSR DrawPalette_L
    JSR TheEnd_EndVblank
    
    ;
    ;  Clear all the RAM in the draw buffer
    ;
    LDX #$00
    LDA #$00
    : STA theend_drawbuf       , X
      STA theend_drawbuf + $100, X
      STA theend_drawbuf + $200, X
      STA theend_drawbuf + $300, X
      STA theend_drawbuf + $400, X
      STA theend_drawbuf + $500, X
      STA theend_drawbuf + $600, X
      INX
      BNE :-
      
    JSR WaitForVBlank_L         ; since that loop took a bit of time -- do a frame just to keep
    JSR TheEnd_EndVblank        ;   the music going without interruption.
    
    
    ;
    ;  This is the start of the actual drawing
    ;
    
    LDA #$0C                    ; start drawing from position $C,$0
    STA theend_x
    LDA #$00
    STA theend_y
    
    LDA #<data_TheEndDrawData   ; init source pointer
    STA theend_src
    LDA #>data_TheEndDrawData
    STA theend_src+1
    
    ; Loop to draw the actual "The End" graphic
    :   LDY #$00
        LDA (theend_src), Y         ; Grab a source byte
        BEQ @StartFill              ; if zero, it's the terminator.  Exit to the @StartFill code
        
        JSR TheEnd_MoveAndSet       ; otherwise, use it to move and set pixel
        
        LDA theend_src              ; inc the source pointer
        CLC
        ADC #$01
        STA theend_src
        LDA theend_src+1
        ADC #$00
        STA theend_src+1
        
        JMP :-                      ; and keep looping until we find the terminator
        
@StartFill:
    ; The "Fill" effect works by re-traversing the outline of the graphic, and on certain
    ;  movements, doing a "fill" by setting all pixels to the left of it, until it finds another
    ;  set pixel
    
    ; Reset starting position
    LDA #$0C
    STA theend_x
    LDA #$00
    STA theend_y
    
    ; And source pointer
    LDA #<data_TheEndDrawData
    STA theend_src
    LDA #>data_TheEndDrawData
    STA theend_src+1
    
    ; The outer fill loop to trace the outline
  @FillLoop_Trace:
    LDY #$00
    LDA (theend_src), Y     ; get a source byte
    BNE :+                  ; if we hit the null...
      RTS                   ; ... we're done!  Exit!  This will actually RTS out of the entire "The End" routine.
    
    ; Otherwise... check the value to see if we should fill or not (see 'DrawFancyTheEndGraphic' above for details)
  : CMP #$02
    BEQ @DoFill         ; fill on values 2, 3, 7
    CMP #$03
    BEQ @DoFill
    CMP #$07
    BEQ @DoFill
    
    ;  For other values, just must the trace position and do nothing
    JSR TheEnd_MovePos      ; move position
                            ; flow into next iteration
  @FillLoop_Next:
    LDA theend_src      ; inc source pointer
    CLC
    ADC #$01
    STA theend_src
    LDA theend_src+1
    ADC #$00
    STA theend_src+1
    
    JMP @FillLoop_Trace ; loop until we hit the null
 
 
    ; Here, we actually want to start filling
  @DoFill:
                @filly      = $65       ; Y coord for filling
                @fillx      = $64       ; X coord for filling
                @fillppu    = $3E       ; ppu addr for filling
                @fillram    = $66       ; ram addr for filling
                
    LDX theend_y        ; backup this position
    STX @filly
    LDX theend_x
    STX @fillx
    
    JSR TheEnd_MovePos  ; move actual position
    
    LDX @filly                  ; check Y coord against gradient lut to see if
    LDA @lut_FillGradient, X    ;  we should fill on this row
    BEQ @FillLoop_Next          ; If zero, don't fill.  Skip.
    
    ;
    ;  This inner Fill loop will move left 1 pixel from the 'fill' position
    ;  and set it until we reach either the left-edge of the overall image
    ;  or until we come across another pixel that is set  (sort of like
    ;  a 1-directional flood fill)
    ;
@FillInnerLoop:
    LDA @fillx                  ; Move Left 1 pixel
    SEC
    SBC #$01
    BMI @FillLoop_Next          ; Abort if we've moved off the left edge!
    STA @fillx

    ;  Set PPU/RAM buffer pointers to access the current fill position pixel
    LDX @fillx
    LDY @filly
    LDA lut_TheEndPixelPosition_X, X
    CLC
    ADC lut_TheEndPixelPosition_Ylo, Y
    STA @fillppu
    STA @fillram
    LDA lut_TheEndPixelPosition_Yhi, Y
    ADC #$00
    STA @fillppu+1
    CLC
    ADC #>theend_drawbuf - $08  ; (Ultimate: the buffer is not at $6800 any more: the save files are there)
    STA @fillram+1
    
    ; Get the mask for this pixel
    TXA
    AND #$07
    TAX
    LDA lut_TheEndPixelMasks, X
    
    LDY #$00
    AND (@fillram), Y           ; check to see if the pixel is already set
    BNE @FillLoop_Next          ; if it was, we're done filling, as we've hit the "left wall"
    
    ; Otherwise... we want to draw this pixel to fill!
    JSR WaitForVBlank_L             ; have to draw in VBlank
    
    LDA lut_TheEndPixelMasks, X     ; get pixel mask again
    ORA (@fillram), Y               ; update RAM
    STA (@fillram), Y
    
    LDX @fillppu+1                  ; set pixel in PPU
    STX $2006
    LDX @fillppu
    STX $2006
    STA $2007
    
    JSR TheEnd_EndVblank            ; end VBlank (set scroll, update music)
    JMP @FillInnerLoop              ; keep looping until fill for this row is complete
    
    RTS         ; <- never reached
    
    
    ;
    ;  Not all rows are filled.  The game uses this LUT to selectively disable filling
    ;  for certain rows, producing a gradient effect.  There are $50 bytes in this lut,
    ;  one for each row.  If that byte is 1, filling is allowed.  If 0, no filling allowed.
    ;
  @lut_FillGradient:
  .BYTE 0, 0, 1, 0,  1, 0, 1, 0,     1, 0, 0, 1,  0, 0, 1, 0
  .BYTE 0, 1, 0, 1,  0, 1, 1, 1,     1, 1, 1, 1,  1, 1, 1, 1
  .BYTE 1, 1, 1, 1,  1, 1, 1, 1,     1, 1, 1, 1,  1, 1, 1, 1
  .BYTE 1, 1, 1, 1,  1, 1, 1, 1,     1, 1, 1, 1,  1, 1, 1, 1
  .BYTE 1, 1, 0, 1,  0, 1, 0, 1,     0, 1, 0, 1,  0, 1, 0, 1


  
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  TheEnd_MoveAndSet  [$A5E4 :: 0x365F4]
;;
;;  input:   A = source byte, indicating how to move
;;
;;  Moves the position, then sets the pixel.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

TheEnd_MoveAndSet:
    JSR TheEnd_MovePos          ; self explanitory
    JSR WaitForVBlank_L
    
    LDX theend_x
    LDY theend_y
    JSR TheEnd_SetPixel
    JMP TheEnd_EndVblank
    
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  TheEnd_EndVblank  [$A5F4 :: 0x36604]
;;
;;    Resets the scroll, resumes music
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

TheEnd_EndVblank:
    LDA soft2000
    STA $2000
    LDA #$00
    STA $2005
    STA $2005
    JMP MusicPlay_L

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  TheEnd_MovePos  [$A604 :: 0x36614]
;;
;;  input:  A = source byte to indicate how to move.  See 'DrawFancyTheEndGraphic' for details
;;
;;  in/out:  theend_x and theend_y
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

TheEnd_MovePos:
    STA tmp             ; back up the value
    
    AND #$05            ; see if Left/Right bits are set
    BEQ @CheckVert      ; if neither set, jump ahead to check up/down
    
      AND #$04              ; Check to see if the 'Right' bit is set
      BNE @Left             ; if yes, go to @Right, otherwise go @Left
      
    @Right:
        LDA theend_x        ; increment X position  (why doesn't he use INC?)
        CLC
        ADC #$01
        STA theend_x
        JMP @CheckVert
    
    @Left:
        LDA theend_x        ; move left (why doesn't he DEC?)
        SEC
        SBC #$01
        STA theend_x
    
    ; All values meet up here:
  @CheckVert:
    LDA tmp             ; restore backed up value
    
    AND #$0A            ; see if either Up/Down bits are set
    BEQ @Done           ; if not, exit
    
      AND #$08              ; otherwise, check to see if 'Up' bit is set
      BNE @Up
    
    @Down:
        LDA theend_y
        CLC
        ADC #$01
        STA theend_y
        RTS
    @Up:
        LDA theend_y
        SEC
        SBC #$01
        STA theend_y
    
  @Done:
    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  lut_TheEnd_AttrTable  [$A639 :: 0x36649]
;;
;;    These bytes are copied to the attribute table at $23CA
;;  The "The End" graphic is only 10x10 tiles, so only the 3x3
;;  block of attributes in the middle is interesting.  The rest
;;  is just there to make writing easier (it's a duplicate of what is
;;  already on the attribute table

lut_TheEnd_AttrTable:
  .BYTE             $0F, $0F, $CF,   $77, $55, $55
  .BYTE $55, $FF,   $00, $00, $CC,   $77, $55, $55
  .BYTE $55, $FF,   $F0, $F0, $FC
  ;                 ^ Interesting ^
  
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  TheEnd_SetPixel  [$A64C :: 0x3665C]
;;
;;  input:  X, Y = the X and Y pixel coord to set
;;
;;  Must be called during VBlank!
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

TheEnd_SetPixel:
                @bufaddr  = $66     ; local - points to pos in RAM
                @ppuaddr  = $3E     ; local - points to pos in PPU

    ; prep local pointers based on given X,Y position
    LDA lut_TheEndPixelPosition_X, X
    CLC
    ADC lut_TheEndPixelPosition_Ylo, Y
    STA @ppuaddr
    STA @bufaddr
    LDA lut_TheEndPixelPosition_Yhi, Y
    ADC #$00
    STA @ppuaddr+1
    CLC
    ADC #>theend_drawbuf - $08
    STA @bufaddr+1
    
    ; Then get the mask to the appropriate pixel
    TXA
    AND #$07
    TAX
    LDA lut_TheEndPixelMasks, X
    
    ; Draw this pixel to our RAM buffer
    LDY #$00
    ORA (@bufaddr), Y
    STA (@bufaddr), Y
    
    ; Draw it to the actual PPU
    LDX $2002
    
    LDX @ppuaddr+1
    STX $2006
    LDX @ppuaddr
    STX $2006
    STA $2007
    
    RTS
    
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Luts for 'The End' pixel coords conversion [$A681 :: 0x36691]
;;
;;    These luts let you get a ppu address from a X,Y position in pixels.
;;  0,0 is at PPU addr $0800 (beginning of drawable area for 'The End' graphic
;;
;;    The final 'lut_TheEndPixelMasks' table is 8 bytes, and gets the bitmask
;;  to the appropriate pixel

lut_TheEndPixelPosition_Ylo:                                    ; $A681
lut_TheEndPixelPosition_Yhi = lut_TheEndPixelPosition_Ylo + $50 ; $A6D1
lut_TheEndPixelPosition_X   = lut_TheEndPixelPosition_Yhi + $50 ; $A721
lut_TheEndPixelMasks        = lut_TheEndPixelPosition_X   + $50 ; $A771

  .INCBIN "bin/0D_A681_theendluts.bin"

  
; $A779 -- unused
  .BYTE $1F, $3F, $7F, $7F, $7C, $78, $78


.include "ult_puzzle4.inc"
    .RES $2800 - (* - lut_ScoreData), $FF

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story Text   [$A800 :: 0x36810]
;;
;;    Pointer table followed by text data for the story text.  Story
;;  text is used for Bridge and Ending scenes and is displayed one 'page'
;;  at a time.  Each string in this text cooresponds to one page.

lut_StoryText:
  .include "gba/story.inc"        ; (tools/dos_text.py)
  .res lut_StoryText + $600 - *, 0


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story "last page" numbers  [$AE00 :: 0x36E10]
;;
;;    These are the "last page" numbers for bridge and ending scene text.

  .include "gba/story_last.inc"



 ;; ?unused -- fragmented code?
 ;;   looks like some detached music driver code.  Starts with
 ;;  LDA music_track
 ;;  BPL xxx
 ;;   but the branch goes to some garbage address.  Probably left over garbage
 ;;   from earlier assemblies.

  .BYTE $A5, $4B, $10, $12
  .BYTE $C9, $80, $D0, $0D
  .BYTE $A9, $70, $8D, $00
  .BYTE $40, $8D

.include "ult_puzzle2.inc"

    .RES $2FAB - (* - lut_ScoreData), $FF

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  ClearOAM_BankD   [$AFAB, 0x36FBB]
;;
;;    This is simply a copy of the ClearOAM routine found in the fixed bank.
;;  It doesn't really need to be duplicated here since it could just call the main ClearOAM routine.
;;  My guess is there were assembler limitations that made it difficult to export routines so that they
;;  were visible in other banks (hence all the "_L" versions of routines).  Obviously today we don't
;;  have these limitations... so this seems kind of wasteful.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

ClearOAM_BankD:
    LDX #0
    STX sprindex
    LDA #$F8

  @Loop:
      STA oam, X
      INX
      BNE @Loop

    RTS

    .RES $3000 - (* - lut_ScoreData), $FF

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Another little _L jump table  [$B000 :: 0x37010]
;;

MusicPlay_L:    JMP PlayTimeAndMusic

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_NewSong  [$B003 :: 0x37013]
;;
;;    Called when music_track is nonzero, indicating a new track is to be played.
;;
;;  IN:  A = music_track
;;
;;    Bit 6 of the music track ($40) is set for the first call when a track is changed
;;  (all used track numbers have that bit set).  The idea behind this is that the game
;;  only prepares (or "primes") one channel at a time, rather than trying to do all
;;  3 channels in the same frame.  Why it doesn't do all 3 at the same time is beyond me...
;;  it does it in the normal music playback code, so there's no reason it couldn't do it here.
;;
;;    Anyway, if bit 6 is set, this routine clears it, then starts priming channels one
;;  at a time (using mu_chanprimer as a counter to keep track of which channel is next).
;;  Once all 3 channels have been prepped... then music_track is zero'd so that music playback
;;  can really begin.
;;
;;    The game never needs to call this routine directly (except from MusicPlay).  MusicPlay
;;  will call it as soon as it sees a nonzero value in music_track -- therefore all the game
;;  has to do to change tracks is to write the desired track number to music_track.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_NewSong:
    CMP #$40             ; see if bit 6 is set.  If it's set, we need to halt all channels
    BCC @PrimeChannel    ;  and begin priming channels.  If set, we already halted channels
                         ;  and began priming.  So jump ahead to resume priming
      AND #$3F             ; here if bit 6 was set.  Isolate the low bits (track number)
      STA music_track      ; and write back to the music track

      LDA #0
      STA mu_chanprimer   ; zero the channel primer

      LDA #0
      STA sq2_sfx         ; zero sq2_sfx (seems strange to do here)

      STA $4002           ; then zero each of the channels output freq (including noise)
      STA $4003           ; This in effect silences the squares
      STA $4006           ;  and SLOPPILY silences the tri (tri will pop)
      STA $4007           ;  but does not silence noise -- instead it just makes it crazy high pitched
      STA $400A
      STA $400B
      STA $400E

      LDA #$30            ; *then* set channel volumes to zero -- this will properly
      STA $4000           ;  silence the squares and noise... and will eventually silence
      STA $4004           ;  triangle (next linear counter clock).  
      STA $4008
      STA $400C

  @PrimeChannel:
    LDA music_track       ; get the music track to play
    SEC                   ; subtract 1 to make it zero based.  Had to be 1-based before
    SBC #1                ;  because a value of $00 means a song is in progress

    ASL A                 ; multiply by 8 to get the song pointer table index (8 bytes
    ASL A                 ;  of pointers per song)
    ASL A
    ORA mu_chanprimer     ; OR with the channel we're currently priming (only one is done per frame)
    STA tmp               ; this is the low byte of the pointer to the pointer table
    LDA #>lut_ScoreData   ; get the high byte
    STA tmp+1             ;  (tmp) now points to the pointer table for this track.

    LDX mu_chanprimer          ; get the channel we're priming
    LDA @lut_PrimerToChan, X   ; run that through a LUT to convert it to a usable channel index
    STA mu_chan                ; record that as our current channel
    TAX                        ; and put it in X for indexing

    LDY #0                ; read the pointer from the track's pointer table
    LDA (tmp), Y          ;   and set it as this channel's score pointer
    STA ch_scoreptr, X
    INY
    LDA (tmp), Y
    STA ch_scoreptr+1, X

    JSR Music_ChannelScore  ; Then do score processing to get the channel started

    LDA mu_chanprimer    ; inc the primer by 2 (2 bytes per pointer per channel)
    CLC
    ADC #2
    STA mu_chanprimer

    CMP #2*3             ; there are 3 channels to load/prime (2 squares + 1 tri).
    BCC @Exit            ; check to see if all 3 of these have been primed.  If not, just exit
                         ;  otherwise... all channels are primed -- music is all set for playback
      LDA #0
      STA music_track    ; zero music_track to indicate that a track is playing

      LDA #0                    ; zero loop counters for all channels
      STA ch_loopctr+CHAN_SQ1
      STA ch_loopctr+CHAN_SQ2
      STA ch_loopctr+CHAN_TRI
      STA ch_loopctr+CHAN_STOP  ; this must be intended to be noise -- but since noise isn't
                                ;  part of the music engine -- this is worthless

      LDA #%00001111
      STA $4015          ; make sure playback for all channels is enabled

      LDA #0             ; then zero sq2_sfx *again*
      STA sq2_sfx        ;  (again this seems silly to do here)

      STA $4002          ; and zero all channel freqs except noise
      STA $4003          ;  utterly pointless as they've already been zerod
      STA $4006
      STA $4007
      STA $400A
      STA $400B
  @Exit:
    RTS

 ;; LUT used to convert from primer index to chan index
  @lut_PrimerToChan:
  .BYTE CHAN_SQ1,  CHAN_SQ1
  .BYTE CHAN_SQ2,  CHAN_SQ2
  .BYTE CHAN_TRI,  CHAN_TRI
  .BYTE CHAN_STOP, CHAN_STOP  ; unused -- probably was supposed to be noise

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music Play  [$B099 :: 0x370A9]
;;
;;    Should be called every frame from the game (or rather, every frame where
;;  music is audible).  It traverses and parses musical score data to calculate
;;  what frequency/volume each channel is to output.  As these score data updates
;;  the freq/volume.. new tones are heard, which produces music!
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

MusicPlay:
    LDA music_track    ; check the music track
    BPL @Play          ; if high bit is set, song is over
    CMP #$80           ;  if low bit is set, channels are already silenced
    BNE @Exit          ;  so just exit

      LDA #$70         ; otherwise (low bit clear), channels need to be silenced
      STA $4000        ; silence square by setting their volume to zero
      STA $4004
      STA $4008        ; triangle silences eventually (once length or linear counter expires)

      INC music_track  ; set low bit of music track to mark channels as silenced.  Then exit

  @Exit:
    RTS

  @Play:
    BEQ @Resume        ; if the track was zero, resume a playing track
    JMP Music_NewSong  ; otherwise start a new song


@Resume:
  ;; First, update Square 1's regs to match output music data
  ;;  The high bit of the output F-value is checked to see if the frequency has changed.
  ;;  If there was no change, the frequency should not be written again because writing
  ;;  to the last channel reg ($4003 for sq1) to change the freq resets the duty.  If
  ;;  this is done every frame, the sound would crackle something fierce.

    LDA CHAN_SQ1 + ch_freq+1     ; get high bit of output F-value
    BMI @Sq1_NoFreqChange        ; if it's set, there's no change, so skip ahead

      LDA CHAN_SQ1 + ch_vol      ; get the output volume
      ORA #%01110000             ;  set bits to disable length and decay, and set duty to 25%
      STA $4000                  ;  output the volume/duty
      LDA #%01111111
      STA $4001                  ; disable sweep unit
      LDA CHAN_SQ1 + ch_freq
      STA $4002
      LDA CHAN_SQ1 + ch_freq+1
      STA $4003                  ; output frequency

      LDA #$80                   ; set high bit of freq to mark that it doesn't need to be updated
      STA CHAN_SQ1 + ch_freq+1   ;  anymore (that LDA should probalby be ORA, but it doesn't matter)
      JMP @Sq1_Done

    @Sq1_NoFreqChange:           ; if the freq is not to be changed...
      LDA CHAN_SQ1 + ch_vol      ; still update volume (same process as above)
      ORA #%01110000
      STA $4000
      LDA #%01111111             ; and disable sweep
      STA $4001

  @Sq1_Done:

  ;; Now we update Sq2's regs.  Since Sq2 is also used for some sound effects, we need
  ;;  to skip this step if Sq2 is busy playing a sound effect.
  ;;
  ;; Square 1 is fixed to output 25% duty all the time (or 75% -- but that's audibly identical)
  ;; Square 2 on the other hand has no duty bits explicitly set, which means the envelope pattern
  ;;  can also specify any duty cycle.  If no duty bits are set in the envelope pattern, it
  ;;  would be 12.5%.  This is the case in the original game, as no duty bits in the envelope tables
  ;;  are set.

    LDA sq2_sfx         ; is sq2 currently playing sfx?
    BEQ @Sq2_Update     ;  if not, update it normally
    DEC sq2_sfx         ; otherwise dec the sfx counter
    BNE @Sq2_Done       ; if it's still not zero (still playing), skip sq2 updating completely
    BEQ @Sq2_FreqChange ; otherwise, it's done, force an update to all sq2 regs (always branches)
                        ;   this ensures sq2 will resume playing music immediately, rather than
                        ;   waiting for the next note.
  @Sq2_Update:                  ;  if not playing a sound effect...
    LDA CHAN_SQ2 + ch_freq+1    ; check high bit of F value
    BMI @Sq2_NoFreqChange       ; if set... no freq change

   @Sq2_FreqChange:
      LDA CHAN_SQ2 + ch_vol     ; get volume
      ORA #%00110000            ; disable length/decay.  Don't set any duty bits (12.5% by default)
      STA $4004                 ; output
      LDA #%01111111
      STA $4005                 ; disable sweep

      LDA CHAN_SQ2 + ch_freq    ; output freq
      STA $4006
      LDA CHAN_SQ2 + ch_freq+1
      AND #$0F                  ; remove high bit flag from F-value (not necessary)
      STA $4007
      ORA #$80                  ; then set high bit to mark that it doesn't need updating
      STA CHAN_SQ2 + ch_freq+1  ; and write it back
      JMP @Sq2_Done             ; then sq2 is done!

   @Sq2_NoFreqChange:
      LDA CHAN_SQ2 + ch_vol     ; update vol/sweep just as above -- but don't update freq
      ORA #%00110000
      STA $4004
      LDA #%01111111
      STA $4005

  @Sq2_Done:

  ;; The same process one last time, but this time for the Triangle.
  ;;  Triangle also has the high byte of the freq as $FF if it is to be silenced.
  ;; This is probably because the triangle has no volume control and thus can't be silenced
  ;;  by just setting the volume to zero (even though that could work if coded that way -- but
  ;;  whatever).

    LDA CHAN_TRI + ch_freq+1    ; Get high byte of freq
    BMI @Tri_HighBitSet         ; if high bit of high byte set, skip ahead

      LDA #%10001111            ; otherwise, set linear counter to keep channel playing
      STA $4008                 ;  (keep it audible)
      LDA CHAN_TRI + ch_freq    ; set the freq
      STA $400A
      LDA CHAN_TRI + ch_freq+1
      STA $400B

      LDA #%10000000
      STA CHAN_TRI + ch_freq+1  ; then set high bit to indicate freq doesn't need updating
      JMP @Tri_Done

    @Tri_HighBitSet:            ; if high bit was set
      CMP #$FF                  ;  see if high byte = $FF
      BNE @Tri_Done             ; if not, do nothing
        LDA #%10000000          ;  otherwise, silence the tri by setting the linear counter reload
        STA $4008               ;  to zero.  This will silence the tri on the next linear counter clock.

  @Tri_Done:

  ;; Now that all 3 channels are playing the tones they're supposed to -- process music data
  ;;  to find what the channels are to play next frame

    LDA #CHAN_START          ; reset mu_chan to start at the first channel (square 1)
    STA mu_chan

@UpdateLoop:
    LDX mu_chan              ; put current channel in X for indexing

    DEC ch_lenctr, X         ; decrement the channel's len counter
    BNE @EnvStep             ; if it's nonzero -- a note is still playing, so update the env pattern

      JSR Music_ChannelScore ; otherwise, the note is done (len expired), so do more score processing
      LDA ch_envpos, X       ; put the env position in A (expected to be there in @UpdateVol)
      JMP @UpdateVol         ;  and jump ahead

  @EnvStep:            ; if a note is still playing... update the env pattern
    LDA ch_envrate, X      ; get the envelope rate
    CLC
    ADC ch_envrem, X       ; add to it the remaining "fraction"
    STA ch_envrem, X       ; and write that back as updated fraction

    CMP #8                 ; check to see if fraction >= 8 (take another step)
    BCC @UpdateNext        ; if not, no further work to be done for envelope.  Skip ahead

      STA tmp              ; otherwise (fraction >= 8), store fraction in tmp for later
      AND #7               ; isolate just the low bits (fraciton bits)
      STA ch_envrem, X     ;  and write those back as the channel's remaining fraction

      LDA tmp              ; then get all the full value back from tmp
      LSR A                ; right shift by 3 (removing fraction)
      LSR A
      LSR A
      CLC
      ADC ch_envpos, X     ; and add that to the envelope position

    @UpdateVol:
      CMP #$20             ; check to see if the envelope position is >= $20
      BCC :+               ;  if it is...
        LDA #$1F           ;  ... cap it at $1F ($1F is maximum)

:     STA ch_envpos, X     ; write back as current env pos
      TAY                  ; then put in Y for indexing

      LDA ch_envptr, X     ; copy the channel's env pointer to tmp
      STA tmp
      LDA ch_envptr+1, X
      STA tmp+1

      LDA (tmp), Y         ; then read the env byte to output
      STA ch_vol, X        ; and record that as channel's output volume

  @UpdateNext:        ; processing for this channel is done
    LDA mu_chan            ; so increment mu_chan to look at the next channel
    CLC
    ADC #CHAN_BYTES
    STA mu_chan

    CMP #CHAN_STOP         ; and keep looping until all channels processed
    BCC @UpdateLoop

    RTS                    ; then we're done!  exit!

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music Channel Score  [$B189 :: 0x37199]
;;
;;    Processes score (music) data for a channel.  All this does is copy
;;  the channel's score pointer to the general 'mu_scoreptr' var so that it can
;;  be properly indexed, then calls Music_DoScore, which does all the actual work.
;;
;;  IN:  X = index of channel to update
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_ChannelScore:
    LDA ch_scoreptr, X    ; copy the channel's score pointer
    STA mu_scoreptr       ;  to mu_scoreptr
    LDA ch_scoreptr+1, X
    STA mu_scoreptr+1

    JMP Music_DoScore     ; then call Music_DoScore

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music Do Score  [$B194 :: 0x371A4]
;;
;;    Processes score (music) data for a channel.  Updates the channel's data in RAM,
;;  but does not update any actual APU regs (that's not done until next frame)
;;
;;  IN:            X = Channel to update (CHAN_SQ1, etc -- should be = to mu_chan)
;;       mu_scoreptr = pointer to score data for the channel (should be copied from ch_scoreptr,X)
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;


Music_DoScore_IncByA:   ; entry point for resuming -- incs score pointer by A, then resumes
    CLC                   ; add A co ch_scoreptr
    ADC ch_scoreptr, X
    STA ch_scoreptr, X
    STA mu_scoreptr       ; and update mu_scoreptr as well to keep it synced

    LDA ch_scoreptr+1, X  ; include carry in high byte
    ADC #0
    STA ch_scoreptr+1, X
    STA mu_scoreptr+1

Music_DoScore:
    LDY #0
    LDA (mu_scoreptr), Y    ; get a byte from the score
    CMP #$C0                ;  see if it's >= $C0
    BCS @Code_C0_FF         ;  if it is, jump ahead to code processing

      JSR Music_Note        ; otherwise, it's a normal note -- so process it as a note
                            ;  and continue into @Done
  @Done:
    LDA ch_scoreptr, X      ; when done, increment the channel's score pointer by 1
    CLC                     ;  (to get it past the note/rest byte we just processed)
    ADC #1
    STA ch_scoreptr, X
    LDA ch_scoreptr+1, X
    ADC #0
    STA ch_scoreptr+1, X    ; and exit
    RTS                     ;  still don't understand why Nasir disliked INC so much

  @Code_C0_FF:
    CMP #$D0             ; check to see if score code is >= $D0
    BCS @Code_D0_FF      ; if is, jump ahead.

      JSR Music_Rest     ; otherwise it's $Cx, which is a rest.  Process as a rest
      JMP @Done          ;  and jump back to @Done

  @Code_D0_FF:
    CMP #$D8
    BCS @Code_D8_FF      ; next, see if code is >= $D8

      JSR Music_LoopCode  ; if here, it's $D0-D7 (loop/repeat code).  Process the loop
      JMP Music_DoScore   ;  then continue with normal processing (Music_LoopCode updates the
                          ;  score pointer)

  @Code_D8_FF:
    CMP #$E0
    BCS @Code_E0_FF      ; next check for >= $E0

      JSR Music_SetOctave        ; here if code $D8-DF (octave select).  Set octave
      LDA #1
      JMP Music_DoScore_IncByA   ; then resume score processing, adding 1 to score pointer

  @Code_E0_FF:
    CMP #$F0
    BCS @Code_F0_FF      ; >= $F0

      JSR Music_SetEnvPattern    ; here if $E0-EF (env pattern select).
      LDA #1                     ;  set env pattern, then add 1 to score pointer and resume
      JMP Music_DoScore_IncByA

  @Code_F0_FF:
    CMP #$FF             ; is code == $FF ?
    BNE @Code_F0_FE

      LDA #$80           ; If yes, write $80 to the music track to mark that the song is over
      STA music_track    ;  All channels will be silenced next frame
      RTS                ; RTS because no further score processing is needed if song is over

  @Code_F0_FE:
    CMP #$F8             ; is code == $F8 ?
    BNE @Code_Fx

      LDY #1                ; code is $F8 here (set envelope speed/rate)
      LDA (mu_scoreptr), Y  ;  get the byte following $F8 in the score
      AND #$0F              ;  mask out the low 4 bits
      TAY                   ;  throw in Y, and use it to index
      LDA lut_EnvSpeeds, Y  ;  the desired envelope speed
      STA ch_envrate, X     ;  record that for the channel

      LDA #2
      JMP Music_DoScore_IncByA  ; then resume processing -- incing by 2 (for $F8 and following byte)

  @Code_Fx:              ; here if $F0-F7, or $F9-FE
    CMP #$F9
    BCC @Code_F0_F7      ; see if $F0-F7

      JSR Music_SetTempo       ; here if $F9-FE -- Tempo select
      LDA #1
      JMP Music_DoScore_IncByA ; resume processing after incing by 1

  @Code_F0_F7:
    LDA #1                     ; $F0-F7 do absolutely nothing
    JMP Music_DoScore_IncByA   ;  just skip over this byte and continue processing


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_LoopCode  [$B217 :: 0x37227]
;;
;;    Called to process a loop/repeat command (code $D0-D7)
;;  Code $D0 is infinite loop, other codes $Dx repeat 'x' times.
;;
;;  IN:  A = code (as read from score)
;;       X = channel index
;;       mu_scoreptr
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_LoopCode:
    AND #$0F                ; get low bits (repeat count)
    STA tmp                 ; back it up for later

    LDA ch_loopctr, X       ; check the loop counter
    BEQ @StartLoop          ;  if loop counter is zero, this is a new loop -- start it
    DEC ch_loopctr, X       ; otherwise, dec the loop counter
    BNE @ResumeLoop         ;  if it's still nonzero (still looping), resume the loop
                            ; otherwise, this loop is done -- skip past it
      LDA ch_scoreptr, X
      CLC
      ADC #3
      STA ch_scoreptr, X    ; skip past the loop code by adding 3 to the score pointer
      STA mu_scoreptr       ; (3 = 2 byte loop address + 1 byte control code)
      LDA ch_scoreptr+1, X  ; update mu_scoreptr as well to keep it in sync
      ADC #0
      STA ch_scoreptr+1, X
      STA mu_scoreptr+1
      RTS

  @ResumeLoop:
    LDY #1
    LDA (mu_scoreptr), Y    ; to resume the loop, get low byte of loop address from the score
    STA ch_scoreptr, X      ;  record that as the new score pointer for the channel
    STA tmp                 ; store in tmp (don't change mu_scoreptr yet because we still need it
    INY                     ;   to get the high byte)
    LDA (mu_scoreptr), Y
    STA ch_scoreptr+1, X    ; get high byte
    STA mu_scoreptr+1
    LDA tmp
    STA mu_scoreptr         ; then set low byte of mu_scoreptr previously tmp'd
    RTS                     ; channel is now pointing to loop address -- exit

  @StartLoop:             ; to start a new loop...
    LDA tmp               ; get the number to times to repeat this loop
    STA ch_loopctr, X     ; record that as the loop counter
    JMP @ResumeLoop       ;  then resume the loop as normal


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_Note  [$B250 :: 0x37260]
;;
;;    Called to process a note score code ($00-BF)
;;
;;  IN:  A = code (as read from score)
;;       X = index to channel
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_Note:
    STA tmp+14               ; backup the code
    JSR Music_ApplyTone      ; apply the tone
    LDA tmp+14               ; restore the code
    JMP Music_ApplyLength    ; apply the length, and exit

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_Rest  [$B25A :: 0x3726A]
;;
;;    Called to process a rest score code ($C0-CF)
;;
;;  IN:           A = code (as read from score)
;;       mu_chan, X = index to channel
;;
;;    Note that rests silence the triangle, but do not change the output of the squares.
;;  As a result, rests are really only rests for the triangle, and are more like 'sustain
;;  note' for the squares, in that the squares will keep playing normally.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_Rest:
    JSR Music_ApplyLength_Rest   ; apply the length

    LDA mu_chan        ; see if this is the triangle
    CMP #CHAN_TRI
    BNE @Exit          ;  if it is, make the tri rest by marking that it needs to be silenced
      LDA #$FF         ; this is done by setting the high byte of the freq to $FF (only works with the tri)
      STA CHAN_TRI + ch_freq+1
  @Exit:
    RTS


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_ApplyTone  [$B268 :: 0x37278]
;;
;;    Loads/applies the desired freq for the given note.
;;
;;  IN:  A = code (as read from score).  High 4 bits are the note
;;       X = index to channel data
;;
;;    This routine seems to have remnants of support for the noise channel in
;;  music.  The noise channel does not take part in any music tracks (it's only
;;  used for sound effect outside of the music routines.  Therefore the noise
;;  section of this routine goes completely unused.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_ApplyTone:
    CPX #CHAN_STOP    ; see if this channel is noise
    BNE @NotNoise     ; if it's not noise, jump ahead

      LSR A           ; for noise (unused)
      LSR A
      LSR A           ; right-shift value to get the high bits (note/tone)
      LSR A
      CLC
      ADC #4          ; add 4 to that (change $0-B to $4-F)
      STA ch_freq, X  ;  use that as new F value
      LDA #0
      STA ch_freq+1, X  ; clear high byte of freq to mark freq needs updating
      RTS             ; exit

  @NotNoise:    ; other channels (squares, tri)
    LSR A            ; right shift code by 3 and isolate what previously was the high bits
    LSR A            ;  this is the same as right-shifting by 4 to get the high bits (note to play),
    LSR A            ;  then doubling that to get the index (2 bytes of F-data per note)
    AND #($F0 >> 3)
    TAY              ; put note*2 in Y for indexing

    LDA ch_frqtblptr, X    ; copy freq table pointer to tmp
    STA tmp
    LDA ch_frqtblptr+1, X
    STA tmp+1

    LDA (tmp), Y        ; read the new freq from that table
    STA ch_freq, X      ; and record it as the new freq for this channel to output
    INY
    LDA (tmp), Y
    STA ch_freq+1, X

    RTS              ; and exit


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_ApplyLength  [$B292 :: 0x372A2]
;;
;;    Applies the desired length to a note/rest.
;;
;;  IN:   A = code (as read from score) of the note/rest
;;        X = index to channel
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_ApplyLength:          ; for notes
    AND #$0F          ; isolate low bits (note length)
    TAY               ; put in Y for indexing

    LDA ch_lentblptr, X    ; copy channel's length table pointer to tmp
    STA tmp
    LDA ch_lentblptr+1, X
    STA tmp+1

    LDA (tmp), Y      ; get note length from lookup table
    STA ch_lenctr, X  ; record as channel's length counter

    LDA #0
    STA ch_envpos, X  ; reset the envelope counter (and env fraction) to restart
    STA ch_envrem, X  ;  the envelope pattern

    RTS               ; and exit


Music_ApplyLength_Rest:    ; for rests
    AND #$0F                 ; exact same process -- except don't restart envelope pattern
    TAY

    LDA ch_lentblptr, X
    STA tmp
    LDA ch_lentblptr+1, X
    STA tmp+1

    LDA (tmp), Y
    STA ch_lenctr, X

    RTS


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_SetTempo  [$B2B8 :: 0x372C8]
;;
;;    Called to process a tempo control code ($F9-FE).  It simply changes
;;  the LUT used for note length lookups.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;


Music_SetTempo:
    SEC               ; subtract 9 to make the low digit zero based ($F9-FE -> F0-F5)
    SBC #$09
    AND #$0F          ; isolate low bits (tempo ID)
    ASL A             ; multiply by 16 (16 bytes per length table)
    ASL A
    ASL A
    ASL A

    CLC
    ADC #<lut_NoteLengths  ; add the above to the start of the note length luts
    STA ch_lentblptr, X    ;  to get the pointer to the desired length table
    LDA #>lut_NoteLengths
    ADC #0
    STA ch_lentblptr+1, X  ; and record that length table for the channel

    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_SetOctave  [$B2CD :: 0x372DD]
;;
;;    Called to process octave control codes ($D8-DF)
;;  Note codes $DC-DF should not be used because the freq table is only
;;  4 octaves large.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_SetOctave:
    AND #$07                 ; isolate the low bits of the control code (the desired octave)
    TAY                      ;  put in Y for indexing

    LDA #<lut_NoteFreqs      ; take the pointer to the frequency table
    CLC                      ;  add to it the offset to the desired octave
    ADC lut_OctaveOffset, Y  ; and store the resulting pointer (which points to a 12-entry
    STA ch_frqtblptr, X      ;  table of notes at the desired octave) as the channel's
    LDA #>lut_NoteFreqs      ;  freq table pointer.
    ADC #0
    STA ch_frqtblptr+1, X

    RTS                      ; then exit

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Music_SetEnvPattern  [$B2DF :: 0x372EF]
;;
;;    Called to process envelope pattern control codes ($E0-EF)
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Music_SetEnvPattern:
    STY tmp+15            ; zero temp RAM (Y is assumed to be zero)
    ASL A                 ;  this is done so it can catch the carry
    ASL A
    ASL A                 ; multiply the desired env pattern (low 4 bits) by 32
    ASL A                 ;  (32 bytes per env pattern)
    ASL A
    ROL tmp+15            ; rotate high bit of carry into temp ram

    ADC #<lut_EnvPatterns  ; set the channel's envptr to the pointer to the
    STA ch_envptr, X       ; Env Pattern LUT + patternID*32
    LDA #>lut_EnvPatterns
    ADC tmp+15
    STA ch_envptr+1, X

    RTS                   ; and exit

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  LUT for octave changes   [$B2F3 :: 0x37303]
;;
;;    Values here are used as an additive to offset the below note freq table
;;  in order to select an octave.  Strangely, this table is 6 entries large, but the
;;  freq table is only 4 octaves large, which means the last 2 entries in this table
;;  are useless

lut_OctaveOffset:
  .BYTE 0*12*2     ; 12 notes per octave * 2 bytes of freq per note
  .BYTE 1*12*2
  .BYTE 2*12*2
  .BYTE 3*12*2
  .BYTE 4*12*2     ; last two entries are useless (note freq table isn't large enough)
  .BYTE 5*12*2

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  LUT for note freqs [$B2F9 :: 0x37309]
;;
;;    Values here are used to convert note IDs (C, C#, etc) to a usable F-value for
;;  output to the channel's registers.  There are 4 octaves, twelve notes per
;;  octave

lut_NoteFreqs:
  ;       C     C#    D     D#    E     F     F#    G     G#    A     A#    B
  .WORD $0357,$0327,$02FA,$02CF,$02A7,$0281,$025D,$023B,$021B,$01FC,$01E0,$01C5
  .WORD $01AB,$0193,$017D,$0167,$0153,$0140,$012E,$011D,$010D,$00FE,$00F0,$00E2
  .WORD $00D6,$00CA,$00BE,$00B4,$00AA,$00A0,$0097,$008F,$0087,$007F,$0078,$0071
  .WORD $006B,$0065,$005F,$005A,$0055,$0050,$004C,$0047,$0043,$0040,$003C,$0039


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  LUT for note/rest lengths  [$B359 :: 0x37369]
;;
;;    Values used here are used to convert the 'length' portion of a note rest
;;  code (the low 4 bits) into a usable duration in frames.

lut_NoteLengths:
  .BYTE $C0,$60,$30,$18,$0C,$90,$48,$24,$C0,$60,$30,$18,$0C,$90,$48,$24
  .BYTE $78,$3C,$1E,$0F,$07,$5A,$28,$14,$78,$3C,$1E,$0F,$07,$5A,$28,$14
  .BYTE $90,$60,$48,$30,$24,$18,$12,$0C,$09,$06,$03,$03,$04,$10,$08,$08
  .BYTE $78,$50,$3C,$28,$1E,$14,$0F,$0A,$07,$05,$03,$02,$0E,$0D,$07,$06
  .BYTE $6C,$48,$36,$24,$1B,$12,$0E,$09,$07,$04,$03,$03,$0E,$60,$40,$30
  .BYTE $60,$40,$30,$20,$18,$10,$0C,$08,$06,$04,$02,$02,$0B,$0A,$06,$05

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  LUT for music envelope speeds  [$B3B9 :: 0x373C9]
;;
;;    Values here are used as speeds for traversal through below envelope tables.
;;  Values are fixed point with 3 bits of fraction.  IE:  a speed of $0C would be 
;;  one and a half steps through the table every frame (3 steps every two frames)
;;
;;    Note that overflow when doing math with these values is not handled by the
;;  game, so none of these values should go above %11111000.  That will ensure that
;;  the addition of the existing 'fraction' will never cause an overflow.

lut_EnvSpeeds:
  .BYTE $80,$60,$40,$30,$20,$18,$10,$0C,$08,$06,$04,$03,$02,$01,$00,$00


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  LUTs for envelope patterns  [$B3C9 :: 0x373D9]
;;
;;    These are 16 tables, each table consisting of 32 entries.  These tables
;;  represent the envelope pattern that the channel is to take every note it plays.
;;  $0F is full volume, and $00 is silence.  The speed at which the channel traverses
;;  these tables depends on their envelope rate, which is determined in part by
;;  the above lut (lut_EnvSpeeds).  Once the channel reaches the end of the table, the
;;  last entry is sustained (infinitely repeated).
;;    Note that volume/envelope is only applicable to squares, as triangle has no volume
;;  control.

lut_EnvPatterns:
  .BYTE  $0F,$0F,$0E,$0E,$0D,$0D,$0C,$0C,$0B,$0B,$0A,$0A,$09,$09,$08,$08 ; pattern $E0
  .BYTE  $07,$07,$06,$06,$05,$05,$04,$04,$03,$03,$02,$02,$01,$01,$00,$00 ;  gradual decay from F

  .BYTE  $0C,$0C,$0C,$0B,$0B,$0B,$0A,$0A,$0A,$09,$09,$09,$08,$08,$08,$07 ; pattern $E1
  .BYTE  $07,$06,$06,$06,$05,$05,$04,$04,$03,$03,$02,$02,$01,$01,$00,$00 ;  gradual decay from C

  .BYTE  $08,$08,$08,$08,$07,$07,$07,$07,$06,$06,$06,$06,$05,$05,$05,$05 ; pattern $E2
  .BYTE  $04,$04,$04,$04,$03,$03,$03,$03,$02,$02,$02,$02,$01,$01,$00,$00 ;  gradual decay from 8

  .BYTE  $04,$04,$04,$04,$04,$04,$04,$04,$03,$03,$03,$03,$03,$03,$03,$03 ; pattern $E3
  .BYTE  $03,$03,$03,$03,$03,$03,$03,$02,$02,$02,$02,$02,$02,$00,$00,$00 ;  gradual decay from 4

  .BYTE  $0F,$0F,$0E,$0E,$0D,$0D,$0C,$0C,$0B,$0B,$0A,$0A,$09,$09,$08,$08 ; pattern $E4
  .BYTE  $08,$08,$09,$09,$0A,$0A,$0B,$0B,$0C,$0C,$0D,$0D,$0E,$0E,$0F,$0F ;  fade from F->8->F

  .BYTE  $0C,$0C,$0B,$0B,$0A,$0A,$09,$09,$08,$08,$07,$07,$06,$06,$05,$05 ; pattern $E5
  .BYTE  $04,$04,$05,$05,$06,$06,$07,$07,$08,$08,$09,$09,$0A,$0A,$0B,$0B ;  fade from C->4->B

  .BYTE  $08,$08,$07,$07,$06,$06,$05,$05,$04,$04,$03,$03,$02,$02,$01,$01 ; pattern $E6
  .BYTE  $01,$01,$02,$02,$03,$03,$04,$04,$05,$05,$06,$06,$07,$07,$08,$08 ;  fade from 8->1->8

  .BYTE  $0F,$0F,$0F,$0F,$0F,$0F,$0F,$0F,$0E,$0E,$0C,$0C,$0B,$0B,$0A,$0A ; pattern $E7
  .BYTE  $09,$09,$08,$08,$07,$07,$06,$06,$05,$05,$04,$04,$04,$03,$03,$03 ;  hold, then decay from F

  .BYTE  $0C,$0C,$0C,$0C,$0C,$0C,$0C,$0C,$0B,$0B,$0A,$0A,$09,$09,$08,$08 ; pattern $E8
  .BYTE  $06,$06,$05,$05,$04,$04,$04,$03,$03,$03,$02,$02,$02,$02,$02,$02 ;  hold, then decay from C

  .BYTE  $04,$04,$04,$04,$04,$04,$04,$04,$04,$03,$03,$03,$03,$03,$03,$03 ; pattern $E9
  .BYTE  $03,$03,$02,$02,$02,$02,$02,$02,$02,$02,$01,$01,$01,$01,$01,$01 ;  hold, then decay from 4

  .BYTE  $08,$08,$09,$09,$0A,$0A,$0B,$0B,$0C,$0C,$0D,$0D,$0E,$0E,$0F,$0F ; pattern $EA
  .BYTE  $0F,$0F,$0E,$0E,$0D,$0D,$0C,$0C,$0B,$0B,$0A,$0A,$09,$09,$08,$08 ;  fade from 8->F->8

  .BYTE  $04,$04,$05,$05,$06,$06,$07,$07,$08,$08,$09,$09,$0A,$0A,$0B,$0B ; pattern $EB
  .BYTE  $0C,$0B,$0A,$0A,$09,$09,$08,$08,$07,$07,$06,$06,$05,$05,$04,$04 ;  fade from 4->C->4

  .BYTE  $0F,$0E,$0D,$0C,$0B,$0A,$09,$08,$09,$0A,$0B,$0C,$0B,$0A,$09,$08 ; pattern $EC
  .BYTE  $07,$06,$05,$04,$05,$06,$07,$08,$07,$06,$05,$04,$03,$02,$01,$00 ;  decay from F with tremolo

  .BYTE  $0C,$0C,$0B,$0B,$0A,$0A,$09,$08,$09,$0A,$0B,$0C,$0B,$0A,$09,$08 ; pattern $ED
  .BYTE  $07,$06,$05,$04,$05,$06,$07,$08,$07,$06,$05,$04,$03,$02,$01,$00 ;  decay from C with tremolo

  .BYTE  $0C,$0B,$0A,$09,$08,$07,$06,$05,$04,$05,$06,$07,$08,$07,$06,$05 ; pattern $EE
  .BYTE  $04,$05,$06,$07,$08,$07,$06,$05,$04,$05,$06,$07,$08,$09,$0A,$0B ;  fade C->4->B with tremolo

  .BYTE  $01,$02,$03,$04,$05,$06,$07,$08,$09,$0A,$0B,$0C,$0B,$0A,$09,$08 ; pattern $EF
  .BYTE  $07,$06,$05,$04,$05,$06,$07,$08,$09,$08,$07,$06,$05,$04,$03,$01 ;  fade in then out with tremolo

;;;;;;;;;;;;;;;;;;;;;;
;;  unknown - unused  [$B5C9 :: 0x375D9]
  .INCBIN "bin/0D_B5C9_unknown.bin"

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  EnterBridgeScene_L  [$B800 :: 0x37810]
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

EnterBridgeScene_L:              JMP EnterBridgeScene


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  EnterEndingScene   [$B803 :: 0x37813]
;;
;;    Enters the ending scene (epilogue that appears after you
;;  kill chaos)
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

EnterEndingScene:
    LDA #$43
    STA music_track           ; start music track $43 (epilogue music)

    JSR Story_FillSecAttrib   ; fill secondary NT's attribute table (make it blue)
    JSR Ending_StartPPU       ; load BG palette and start up the PPU

    LDA #0
    STA story_credits         ; we won't be drawing credits, so clear that

    LDA lut_Bridge_LastPage   ; start drawing story pages from AFTER the bridge scene
    STA story_page            ;  (both bridge and ending scene text is stored together, bridge
                              ;  scene text is stored first).

  @StoryLoop:
      LDA story_page            ; see if we're to the last page
      CMP lut_Ending_LastPage
      BCS @StoryExit            ; if we are, exit this loop

      LDA #1
      STA story_dropinput     ; otherwise, ignore/drop user input

      JSR Story_DoPage        ; do a page of story
      JMP @StoryLoop          ; and keep looping

  @StoryExit:
    LDA #$04                  ; redraw the story box
    STA box_x                 ;  this erases its contents.
    STA box_y
    LDA #$12
    STA box_wd
    LDA #$0C
    STA box_ht
    JSR DrawBox_L

    JSR Story_OpenShutters      ; Do the shutter opening effect to reveal the empty story box

    JSR DrawFancyTheEndGraphic  ; Do the fancy "The End" drawing effect

    JMP TheEnd_Wait        ; then the game is over: until a button is pressed (at the end of this bank)
    .RES 6, $EA            ; (what follows must not move)


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Enter Bridge Scene  [$B847 :: 0x37857]
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;


EnterBridgeScene:
    JSR Story_FillSecAttrib    ; fill secondary NT's attribute table (make it blue)
    JSR Bridge_StartPPU        ; load the BG palette, and start up the PPU

    LDA #$42
    STA music_track         ; start music track $42 (bridge scene music)

    LDA #0
    STA story_credits       ; start with drawing story (not credits)
    STA story_page          ; and start on page zero

  ; this loop does the first few pages of the bridge scene (the story)

   @StoryLoop:
      LDA story_page           ; get current page
      CMP lut_Bridge_LastPage  ; see if we've reached the max story page for the bridge scene
      BCS @StoryExit           ; if we have, exit this loop

      LDA #0
      STA story_dropinput   ; set dropinput to zero (we don't want to ignore user input)
      JSR Story_DoPage      ; and do a page of story

      JMP @StoryLoop        ; and continue looping until all necessary pages have been done

  @StoryExit:
    LDA #0
    STA story_page          ; reset the page number to zero
    LDA #1
    STA story_credits       ; but this time, we're doing the credits

  ; this loop does the next few pages of the bridge scene (the credits)

  @CreditsLoop:
      LDA story_page        ; check page number
      CMP #4                ; there are 4 pages of credits
      BCS @CreditsExit      ; if we've done all 4, exit this loop

      LDA #0                ; otherwise, zero dropinput so we don't ignore user input
      STA story_dropinput
      JSR Story_DoPage      ; and do a page of credits

      JMP @CreditsLoop      ; and continue looping

  @CreditsExit:
    LDA #$80              ; mark the bridge scene as completed.. so it won't be activated again
    STA bridgescene       ;   if the user walks over the bridge again

  ; this last loop simply stalls a bit ($20 frames) before exiting so the exit
  ;  isn't so abrupt

    LDA #$20              ; downcounter for number of frames to stall.  ($20 frames)
   @StallLoop:
      PHA                 ; push down counter
      JSR Story_EndFrame  ; stall a frame
      PLA                 ; pull and decrement down counter
      SEC
      SBC #1
      BNE @StallLoop      ; and loop until it expires

    LDA #$01              ; then move the PPU over to the "closed" NT (even though it should be there
    STA soft2000          ;  already!)
    STA $2000

    RTS                   ; and exit

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - Fill Secondary Attribute Table  [$B899 :: 0x378A9]
;;
;;    This fills the top half of the secondary NT's ($2400) attribute table.
;;  Essentially, this makes the story box on the $2400 NT a blue color, but makes
;;  the story box on the $2000 NT a black color.  The game will then
;;  toggle between these NTs every few scanlines to do that shutter effect seen
;;  in the Story screens (Bridge and Ending scenes).
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Story_FillSecAttrib:
    LDA #0
    STA $2001             ; turn off PPU

    LDA #0
    STA story_page        ; reset story page to zero (totally unnecessary here)

    LDX #0                ; zero X for upcoming loop

    LDA $2002             ; reset PPU toggle
    LDA #$27
    STA $2006             ; set PPU Address to $27C0  (attribute table for nt@$2400)
    LDA #$C0
    STA $2006

  @Loop:
      LDA lut_StorySecondaryAttrib, X   ; copy byte from our attribute LUT
      STA $2007                         ; to the actual attribute table
      INX
      CPX #$20
      BCC @Loop           ; loop until $20 bytes copied (top half of attribute table)

    LDA #0             ; reset NT scroll to zero (seems weird to do here)
    STA soft2000
    STA $2000

    RTS                ; then exit


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - Start PPU  [$B8C4 :: 0x378D4]
;;
;;    Loads and draws the desired palette for the Bridge or Ending scene,
;;  then turns the PPU on and resets the scroll.
;;
;;    Two entry points.  One for the bridge scene, and one for the ending scene.
;;  The only difference between the two is a different palette is loaded.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

 ;; entry point for the Ending Scene

Ending_StartPPU:
    JSR Ending_LoadPalette   ; load ending palette
    JMP _Story_StartPPU      ;  then jump ahead to turn on PPU


 ;; entry point for the Bridge Scene

Bridge_StartPPU:
    JSR Bridge_LoadPalette   ; load bridge palette
                             ;  then flow into next section to turn on PPU


  _Story_StartPPU:
    JSR WaitForVBlank_L    ; wait for VBlank
    LDX #0                 ; zero X (completely pointless)
    JSR DrawPalette_L      ; draw the palette

    LDA #$0A
    STA $2001              ; turn on BG rendering (but leave sprites disabled)
    LDA #0
    STA $2005
    STA $2005              ; reset X and Y scroll
    RTS                    ; and exit



;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - Do Page  [$B8E3 :: 0x378F3]
;;
;;    Does one page of story.  Incuding the open and close shutter effects.
;;
;;  IN:   story_page, story_credits
;;
;;  OUT:  story_page = incremented by 1
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;


Story_DoPage:
    LDA #$01             ; switch to "closed" NT (shutters closed)
    STA soft2000
    STA $2000

    STA menustall        ; enable menu stalling (drawing is going to be done while PPU on)

    LDA #BANK_THIS       ; set current and return banks -- needed for
    STA cur_bank         ;  DrawComplexString, which is called from Story_DrawText
    STA ret_bank

    LDA #$04             ; redraw the story box at coords $04,$04
    STA box_x            ;  and with dims  $12,$0C
    STA box_y
    LDA #$12             ; this will erase the box's previous contents (the previous page)
    STA box_wd
    LDA #$0C
    STA box_ht

    JSR DrawBox_L            ; draw the box (erases contents)
    JSR Story_DrawText       ; draw this page of story text / credits
    JSR Story_OpenShutters   ; do the open shutter effect
    JSR Story_Wait           ; wait for user to read the text
    INC story_page           ;  then increment the story page
    JMP Story_CloseShutters  ; do the close shutter effect, then exit

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - Wait  [$B911 :: 0x37921]
;;
;;    Called when story/credit text is to be displayed.  Waits for user to
;;  read onscreen text before proceeding.
;;
;;    This waits for 512 frames (~8.5 seconds) maximum.  Or, if user input
;;  is not ignored, it exits when the user presses A or B (or after 512 frames
;;  if they never do).  User input is dropped/ignored for the ending scene, so the
;;  user has no choice but to wait.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Story_Wait:
    LDA #2
    STA story_timer     ; set story timer to 2 (2*256 frames to wait = 512 frames)
    LDA #0
    STA framecounter    ; reset frame counter to zero (so it can count up to 256)

    STA joy_a           ; clear A and B button catchers
    STA joy_b

  @Loop:
    JSR WaitForVBlank_L    ; wait for VBlank
    JSR MusicPlay_L        ; keep music playing
    JSR UpdateJoy_L        ; update joypad data

    LDA story_dropinput    ; see if we're to drop (ignore) user input
    BNE @CountFrame        ; if we are, skip ahead to @CountFrame

    LDA joy_a           ; check to see if the user pressed A or B
    ORA joy_b
    BNE @Exit           ;  if they did, exit.  Otherwise, count the frame

  @CountFrame:
    INC framecounter    ; increment the frame counter
    BNE @Loop           ; if it didn't wrap, continue looping
    DEC story_timer     ;  if it did wrap, decrement story_timer (story_timer decrements once
    BNE @Loop           ;  every 256 frames).  Loop until story_timer expires.  At which point, exit.

  @Exit:
    LDA #0              ; on exit, clear A and B button catchers
    STA joy_a
    STA joy_b
    RTS


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - Close Shutters  [$B93F :: 0x3794F]
;;
;;    This routine animates the shutter closing effect done by the story screens.
;;  For the most part, this routine is identical to Story_OpenShutters below, only
;;  with minor changes to do the process in reverse.  See that routine below for
;;  details of what this routine is doing -- comments here will be sparse and will
;;  just highlight the differences.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Story_CloseShutters:
    LDA #16
    STA shutter_a    ; shutter_a is the number of open scanlines
    LDA #1
    STA shutter_b    ; shutter_b is the number of closed scanline

  @Frame:
    LDA #$00         ; set soft2000 so remainder of previous frame has shutters opened
    STA soft2000

    JSR WaitForVBlank_L
    JSR WaitForShutterStart

    LDA #$07


  @ShutterLoop:
    PHA

    LDX shutter_b       ; wait for number of closed scanlines
   @ClosedLoop:
      JSR Wait100Cycs
      DEX
      BNE @ClosedLoop

    LDA #$00            ; then switch to open NT
    STA $2000

    LDX shutter_a
   @OpenLoop:           ; wait for number of open scanlines
      JSR Wait100Cycs
      DEX
      BNE @OpenLoop

    LDA #$01            ; then switch to closed NT
    STA $2000

    PLA
    SEC
    SBC #1
    BNE @ShutterLoop

  PAGECHECK @ShutterLoop

  ;; here, timing sensitive code is complete

    JSR MusicPlay_L

    INC framecounter
    LDA framecounter
    AND #$01
    BNE @Frame

    INC shutter_b   ; increment number of closed scanlines
    DEC shutter_a   ; decrement number of open scanlines
    BNE @Frame

    LDA #$01        ; once complete, switch to closed NT
    STA $2000       ;  so shutters remain closed.
    STA soft2000

    RTS

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - Open Shutters  [$B98D :: 0x3799D]
;;
;;    This routine animates the shutter opening effect done by the story screens.
;;  This is done with screen splitting and timing tricks.  See the big paragraphs
;;  in the routine for further details
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Story_OpenShutters:
    LDA #16           ; set the counter for the closed shutter portion of the effect.
    STA shutter_a     ;  16 to approximate 16 scanlines of closed shutters

    LDA #1            ; set the counter for the open shutter portion of the effect
    STA shutter_b     ;  1 to approximate 1 scanline of opened shutters
                  ; this may look like it would actually be 17 scanlines (16+1, right?)
                  ;  but because the loops are a little shorter than 1 scanline.. this
                  ;  works out to closer to 16 scanlines (a little less, actually, see notes below)

            ; once counters are prepped -- start doing frames of animation

  @Frame:
    LDA #$01             ; set soft2000 to use the closed NT ($2400 -- the one with closed shutter
    STA soft2000         ;  graphics).  This leaves the shutter closed for the remainder of the previous
                         ;  frame.

    JSR WaitForVBlank_L          ; wait for VBlank
    JSR WaitForShutterStart      ; then wait for the PPU to reach approx. shutter start time

    LDA #$07             ; A is our down counter, that counts how many different shutters
                         ;  we are going to animate.  There are 7 animations performed, but because
                         ; the first two are off the top of the text box, only 5 are visible

  ;;
  ;;  This is the loop which animates the shutters.  This animation is performed by having two
  ;;   NTs which are identical except for the text box:  The $2000 NT has the text and a black BG,
  ;;   so it's the "open" NT.  The $2400 NT has no text and a blue BG, so it's the "closed" BG.
  ;;  The game will split the screen multiple times during the frame to have the PPU switch between
  ;;   these nametables at different scanlines -- thus appearing to make the shutters gradually
  ;;   open, even though no NT or CHR changes are taking place (as complicated as this sounds, it
  ;;   really is the simplest way to do this effect -- the effect itself is quite advanced, even though
  ;;   it may not seem it).
  ;;
  ;;  1 scanline is 113.6667 (341/3) CPU cycles.  This loop will use shutter_a and shutter_b as
  ;;   down counters to approximate the number of scanlines to have the shutters opened (b) and closed
  ;;   (a).  However the loop that uses these down counters is 105 CPU cycles per iteration (less than
  ;;   1 scanline) -- so these are "not quite scanlines".  This results in the entire loop being a
  ;;   little shorter than you'd expect.. and means the timing isn't quite as tight as it could be.
  ;;
  ;;  I have counted the cycles for this loop, and given that shutter_a and shutter_b will always
  ;;   collectively sum 17, @ShutterLoop takes exactly 1814 cycles every iteration
  ;;   (1814*3/341 = 15.95 -- a little less than 16 scanlines).  This means that *eventually*
  ;;   this routine would desync and the shutters would become oblong -- but since there's only 7
  ;;   iterations, and since the scroll isn't REALLY changed until the PPU reloads the temp address
  ;;   (which doesn't occur until the end of the scanline), this timing is "good enough".  It
  ;;   will draw correctly without distortion.
  ;;
  ;;  Having called WaitForShutterStart above, the PPU is now ~8 scanlines into frame rendering.
  ;;   The story box appears at scanline 40, which means there are 32 scanlines until the shutters
  ;;   start becoming visible.  This is why the first two shutters are invisible and why there's
  ;;   7 shutters drawn instead of 5 (since only 5 are visible in the story box).
  ;;
  ;;  Also note that the length of these loops could be changed if the branch crosses a page boundary
  ;;   but that would only make the loops longer (and they're already short) -- so even if that
  ;;   happens, there wouldn't be any visible glitches.  If anything it would help tighten up the
  ;;   timing.
  ;;

  @ShutterLoop:
    PHA              ; push shutter counter to stack to back it up

    LDX shutter_a       ; load number of not-quite-scanlines shutters are to be closed
   @ClosedLoop:         ; and wait that long
      JSR Wait100Cycs
      DEX
      BNE @ClosedLoop   ; (each loop iteration = 105 cycles)

    LDA #$00         ; then switch the PPU over to the "open" NT
    STA $2000

    LDX shutter_b       ; load number of not-quite-scanlines shutters are to be opened
   @OpenLoop:           ; and wait that long
      JSR Wait100Cycs
      DEX
      BNE @OpenLoop

    LDA #$01         ; then close the shutters again by switching
    STA $2000        ;  the PPU over to the "closed" NT

    PLA              ; pull the loop counter from the stack
    SEC
    SBC #1           ; and count it down
    BNE @ShutterLoop ; keep repeating this loop (draw another shutter) until it expires
                     ;  7 iterations -- so 7 shutters are drawn (but only 5 visible)

  PAGECHECK @ShutterLoop   ; assert that loop doesn't cross a page boundary (would mess with timing)

  ;;
  ;; Once code reaches here... timing critical stuff has ended, and PPU changes for the frame
  ;;   are complete
  ;;

    JSR MusicPlay_L    ; keep the music playing

    INC framecounter   ; increment the fame counter
    LDA framecounter   ; and check the low bit
    AND #$01
    BNE @Frame         ; if the low bit is set, repeat the same frame we just did
                       ;  this means the shutters move 1 scanline every other frame

    INC shutter_b      ; increment the number of open scanlines to do
    DEC shutter_a      ; and decrement the number of closed scanline
    BNE @Frame         ; and keep looping until there are no more closed scanlines

  ;; once the number of closed scanlines reaches zero... shutter animation is complete,
  ;;  and shutters are fully opened.

    LDA #0             ; set the PPU to use the "open" NT
    STA $2000
    STA soft2000

    RTS                ; and exit!

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Wait 100 Cycles [$B9DB :: 0x379EB]
;;
;;    JSRing to this routine will burn exactly 100 CPU cycles.  This total
;;  includes the JSR.  This is used as a timing mechanism for the shutter effects
;;  in the Story screens.
;;
;;    It is important that this routine does not modify X!  It also does not modify
;;  A, but that isn't relied upon.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Wait100Cycs:
    LDY #17        ; +2 cycles
  @Loop:
      DEY            ; +2 cycles
      BNE @Loop      ; +3 cycles (5 cycle loop * 17 iterations = 85 - 1 = 84 cycles for loop)

  CRITPAGECHECK @Loop

    NOP            ; +2 cycles
    RTS            ; +6 cycles
                   ; = 2+84+2+6 = 94 cycles for this routine + 6 for the JSR = 100 cycles even

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Wait For Shutter Start [$B9E2 :: 0x379F2]
;;
;;    JSRing to this routine burns 3173 cycles.  If called after waiting for VBlank,
;;  this puts the CPU roughly 3209 cycles into the frame (*3/341 = ~28 scanlines from VBl start
;;  which is about ~8 scanlines into frame rendering).  Note that this is really probably closer
;;  to 7 scanlines into rendering... but since the PPU changes made by surrounding routines don't
;;  take effect until "HBlank" (end of scanline), write effectively get "pushed back" to the
;;  end of the scanline... so you basically "round up" when calculating the scanline.
;;
;;    The actual story box (where shutter effect is to apply) starts on scanline 40 -- which
;;  means from the time this routine ends, it will be approximately 32 scanlines until the
;;  story box is rendered.  Since the shutter effect is applied in groups of 16 scanlines,
;;  32 is a fine number to start with because it's a multiple of 16.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

WaitForShutterStart:
    LDA #0         ; +2
    STA $2005      ; +4    reset scroll
    STA $2005      ; +4

    LDX #30        ; +2
  @Loop:
      JSR Wait100Cycs   ; +100
      DEX               ; +2
      BNE @Loop         ; +3  (105 cycle loop * 30 iterations = 3150 - 1 = 3149 cycles for loop)

  PAGECHECK @Loop

    RTS            ; +6
                   ; = 2+4+4+2+3149+6 = 3167 cycles for this routine + 6 for the JSR = 3173 cycles

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Bridge Scene - Load Palette  [$B9F3 :: 0x37A03]
;;
;;    Loads the BG palette for the bridge scene
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Bridge_LoadPalette:
    LDX #$0F                  ; X is loop counter and index
  @Loop:
      LDA lut_BridgeBGPal, X  ; copy palette entry from lut
      STA cur_pal, X          ; to palette
      DEX
      BPL @Loop               ; and loop until X wraps ($10 iterations -- full BG palette)

    RTS          ; then exit



;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Ending Scene - Load Palette  [$B9FF :: 0x37A0F]
;;
;;    Loads the BG palette for the ending scene
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Ending_LoadPalette:
    LDX #$0F                  ; X is loop counter and index
  @Loop:
      LDA lut_EndingBGPal, X  ; copy palette entry from lut
      STA cur_pal, X          ; to palette
      DEX
      BPL @Loop               ;and loop until X wraps ($10 iterations -- full BG palette)

    RTS           ; then exit

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - Draw Text  [$BA0B :: 0x37A1B]
;;
;;    Loads and draws the text for the story screens (Bridge/Ending scenes).
;;
;;  IN:  story_credits, story_page
;;
;;    Credits and Story text are stored seperately, and are in totally different
;;  formats.  As such this routine has to split itself in two depending on which
;;  type of text is being drawn.
;;
;;    Story text is a normal Complex String (see DrawComplexString for nitty-gritty
;;  details) drawn inside the story box.
;;
;;    Credits text is different.  Rather than being a complex string, it's a series of 
;;  simple strings -- each of which has no support for DTE, or even simple control codes
;;  like line breaks!
;;
;;    Each such simple string is prefixed with a 2-byte address which specifies the
;;  PPU address that this string is to be drawn.  The string then continues until a
;;  $00 or $01 termination byte is found.
;;
;;    The $00 null terminator marks the end of the page (ie:  the end of this series of
;;  strings).  The $01 terminator marks the end of the individual string, but another
;;  string immediately follows it (the new string is prefixed by a new PPU address)
;;
;;    For an Example:
;;
;;  80 21 ...(string data to be drawn at $2180)... 01 A0 21 ... (data to be drawn
;;     at $21A0) ... 00    (end of page)
;;
;;
;;    The NASIR CRC:
;;  ?As an anitpiracy measure?, a checksum is in place which limits changes you can make
;;  to the credits part of the bridge scene.  It performs the checksum on the first few bytes
;;  of lut_CreditsText, however it does not use the lut_CreditsText address directly (presumably
;;  as an additional obfuscation measure to make the routine harder to crack?)  What it does
;;  instead is, it reads the high byte of the address from the middle of this routine, and
;;  uses that as the high byte for a pointer from which it reads the credits data.
;;    The @NasirCRCHighByte and __Nasir_CRC_High_Byte symbols in this routine are simply used
;;  as markers so that other routine can get the appropriate byte.
;;    See AssertNasirCRC in the fixed bank for further details.
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Story_DrawText:
    LDA story_credits    ; are we drawing credits?  or story text?
    BNE @DoCredits       ;  if credits... do them
      JMP @DoStory       ;  otherwise, do story

  @DoCredits:
    LDA story_page       ; get current page number
    ASL A                ; double it (2 bytes per pointer)
    TAX                  ; and throw in X for indexing

        @NasirCRCHighByte:       ; label unimportant to this routine -- has to do with CRC check -- see above
    LDA lut_CreditsText, X     ; load up the pointer to credits text
    STA text_ptr
    LDA lut_CreditsText+1, X
    STA text_ptr+1

  @StartSimpleString:
    JSR Story_EndFrame   ; end the frame (keeps music playing, and ensures we're in VBlank)
    LDA $2002            ; reset PPU toggle

    LDY #1               ; Y=1 because we're to load the high byte of the address first
    LDA (text_ptr), Y
    STA $2006            ; set high byte of PPU address
    DEY                  ; then load and set low byte
    LDA (text_ptr), Y    ;  This is funky because the address is stored low-byte first, but
    STA $2006            ;  $2006 must be written to high-byte first.

    LDA text_ptr         ; add 2 to our text pointer
    CLC
    ADC #2
    STA text_ptr
    LDA text_ptr+1       ;  catch carry
    ADC #0
    STA text_ptr+1

  @SimpleStringLoop:
    LDY #0               ; zero Y, our index (pointless here, Y is already zero)
    LDA (text_ptr), Y    ; fetch next byte in string
    BEQ @EndCreditsPage  ; if zero (null terminator), this page is complete

    INC text_ptr         ;  otherwise, increment our pointer to look at next byte in string
    BNE :+
      INC text_ptr+1     ;  inc high byte of pointer if low byte wrapped

:   CMP #$01
    BEQ @StartSimpleString   ; if this byte was $01, start a new simple string

    STA $2007              ; otherwise (normal byte), draw it
    JMP @SimpleStringLoop  ; and continue looping

  @EndCreditsPage:
    LDA #0
    STA $2005            ; reset scroll (but not NT scroll -- screen still scrolled to $2400)
    STA $2005
    RTS                  ; and exit

 ;;
 ;; called for story text (ie:  not credits)
 ;;

@DoStory:
    LDA story_page          ; get the current page of story we're to display
    ASL A                   ; double it (2 bytes per pointer)
    TAX                     ; and throw it in X

    LDA lut_StoryText, X    ; load up the pointer to this page of story text
    STA text_ptr
    LDA lut_StoryText+1, X
    STA text_ptr+1

    JMP DrawComplexString_L ; and draw it at a complex string.  Then exit


__Nasir_CRC_High_Byte = @NasirCRCHighByte+2   ; unimportant to this routine -- has to do with CRC check
                                              ;  see above description

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story - End Frame  [$BA70 :: 0x37A80]
;;
;;    This routine is used to end a frame by some of the story code (Bridge/Ending scenes)
;;  It simply resets the scroll, calls MusicPlay, then waits for another VBlank to happen.
;;  This assures the frame will be rendered properly, music will play correctly, and
;;  code will resume from this routine when VBlank has started (so further drawing can be done)
;;
;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;

Story_EndFrame:
    LDA #0
    STA $2005             ; reset scroll
    STA $2005

    JSR MusicPlay_L       ; play the music
    JSR WaitForVBlank_L   ; and wait for VBlank
    RTS                   ; then exit

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Story Secondary Attribute Table  [$BA7F :: 0x37A8F]
;;
;;    This is the top half of the attribute table for the secondary nametable ($2400)
;;  for the story screens (Bridge and Ending scenes).  All of it is the same as
;;  the normal attribute table ($2000) except for the box to contain the story, which uses
;;  palette set 0 instead of set 3.  This makes the empty box have a black body
;;  on the primary NT, and a blue body on the secondary NT.


lut_StorySecondaryAttrib:
  .BYTE $55,$55,$55,$55,$55,$55,$55,$55
  .BYTE $55,$00,$00,$00,$00,$44,$55,$55
  .BYTE $55,$00,$00,$00,$00,$44,$55,$55
  .BYTE $55,$00,$00,$00,$00,$44,$55,$55


 ; unused
  .BYTE 0

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Credits Text   [$BB00 :: 0x37B10]
;;
;;    Pointer table followed by text data for the credits text.  Credits
;;  text is displayed in the second half of the Bridge Scene.  It does not
;;  follow the same format as other bridge scene text (Story Text).  See
;;  Story_DrawText for a description of the format

  .ALIGN  $100
lut_CreditsText:
  .INCBIN "bin/0D_BB00_credittext.bin"


 ; $BB8E -- unknown/unused?  very, very strange.  More space for credit text?
  .INCBIN "bin/0D_BB8E_unknown.bin", 0, $72
  .assert * = lut_ItemPrices, error, "the prices have moved"
  .INCBIN "gba/prices.bin"                  ; prices of Dawn of Souls

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Bridge Scene palette [$BF00 :: 0x37F10]

lut_BridgeBGPal:
  .BYTE $0F,$00,$02,$30,  $0F,$3B,$11,$24,  $0F,$3B,$0B,$2B,  $0F,$00,$0F,$30


;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;
;;  Ending Scene (epilogue) palette  [$BF10 :: 0x37F20]

lut_EndingBGPal:
  .BYTE $0F,$00,$01,$30,  $0F,$32,$21,$30,  $0F,$2C,$2A,$1A,  $0F,$00,$0F,$30

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  FF1 Ultimate: the time played (the music is played once per frame)

PlayTimeAndMusic:
    INC play_time
    LDA play_time
    CMP #60
    BCC @Play
      LDA #0
      STA play_time
      INC play_time+1
      LDA play_time+1
      CMP #60
      BCC @Play
        LDA #0
        STA play_time+1
        INC play_time+2
        LDA play_time+2
        CMP #60
        BCC @Play
          LDA #0
          STA play_time+2
          LDA play_time+3
          CMP #99
          BCS @Play
            INC play_time+3
  @Play:
    JMP MusicPlay

.include "ult_puzzle3.inc"

TheEnd_Wait:
    LDA #0
    STA joy_a
    STA joy_start
  : JSR WaitForVBlank_L    ; keep the music playing by calling MusicPlay every frame
    JSR MusicPlay_L
    JSR UpdateJoy_L
    LDA joy_a
    ORA joy_start
    BEQ :-
    FARJSR U_GameClear     ; (it ends with the title)

lut_SpellPrices:
  .INCBIN "gba/spellprices.bin"
.export lut_SpellPrices
