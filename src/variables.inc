
story_dropinput = $07
inroom          = $0D ; bit 7 is the actual inroom flag.  $x1=entering room, $x2=entering locked room (different sprite vis), $x5=exiting room, $x6=exiting locked room
doorppuaddr     = $0E ; 2 bytes, PPU address of door drawing work

tmp             = $10 ; 16 bytes

mu_scoreptr     = tmp+8  ;2 bytes, shared tmp

dlgbox_row      = tmp+$C  ; shared tmp
palcyc_mode     = tmp+$C  ; shared tmp

joy             = $20
joy_ignore      = $21
joy_select      = $22
joy_start       = $23
joy_a           = $24
joy_b           = $25

sprindex        = $26

ow_scroll_x     = $27  ; X scroll of OW in tiles
ow_scroll_y     = $28  ; Y scroll in tiles

sm_scroll_x     = $29  ; ditto, but for standard maps
sm_scroll_y     = $2A

mapdraw_x       = $2B
mapdraw_y       = $2C
mapflags        = $2D  ; bit 0 set when in standard map.  bit 1 set to indicate column drawing instead of row drawing

scroll_y        = $2F  ; Y scroll in tiles (16x16).  range=0-E

mapdraw_nty     = $30
mapdraw_ntx     = $31
mapdraw_job     = $32  ; 0=no job, 1=draw attribs, 2=draw tiles

mg_slidedir     = $33  ; shared
facing          = $33  ; 1=R  2=L  4=D  8=U
move_speed      = $34  ; pixels to move per frame (map)
move_ctr_x      = $35  ; pixels between tiles (map movement -- 00-0F)
move_ctr_y      = $36  ; ditto but for Y axis

menustall       = $37       ; see MenuCondStall in bank F for explanation

theend_x        = $38
theend_y        = $39
theend_src      = $62
theend_drawbuf  = $7000     ; $700 bytes! (Ultimate: where the map is; $6800 has the saves)

box_x           = $38
box_y           = $39
box_wd          = $3C ; shared
box_ht          = $3D ; shared

dest_x          = $3A
dest_y          = $3B
dest_wd         = $3C
dest_ht         = $3D


image_ptr       = $3E ; shared
text_ptr        = $3E ; 2 bytes

spr_x           = $40
spr_y           = $41

mm_maprow       = $41 ; shared

vehicle         = $42 ;1=walking, 2=canoe, 4=ship, 8=airship

inforest        = $43 ; nonzero if in forest

tileprop        = $44 ; 2 bytes

vehicle_next    = $46 ; vehicle we're walking onto

vehchgpause     = $47 ; forced pause when changing vehicles
cur_map         = $48
cur_tileset     = $49

cur_mapobj      = $4A ; counter for updating which map object

music_track     = $4B
mu_chanprimer   = $4C
mu_chan         = $4D

entering_shop   = $50 ; nonzero = about to enter shop
shop_id         = $51

tileprop_now    = $52 ; special tile properties that we're on (tileprop isn't necessarily what we're standing on)

ow_tile         = $53

ppu_dest        = $54  ; 2 bytes

dlgflg_reentermap = $56  ; flag to indicate the map needs re-entering due to dialogue (Bahamut/class change)
cur_bank        = $57
ret_bank        = $58

format_buf      = $60  ; 7 bytes (5A-60) -- must not cross page bound

shutter_a       = $61  ; shared
shutter_b       = $62  ; shared

lu_cursor       = $61  ; shared
lu_cursor2      = $62  ; shared
lu_mode         = $63  ; shared
lu_joyprev      = $64  ; shared

mm_bplo         = $61  ; shared
mm_bphi         = $62  ; shared

intro_ataddr    = $62  ; shared
intro_atbyte    = $63  ; shared
intro_color     = $64  ; shared

dlg_itemid      = $61  ; shared
equipmenu_tmp   = $61  ; shared
joy_prevdir     = $61
cursor          = $62
cursor_max      = $63
cursor2         = $63  ; shared (secondary cursor)

mg_slidespr     = $64  ; shared, 3 bytes

namecurs_x      = $64
shopcurs_x      = $64  ; shared
eq_modecurs     = $64  ; shared
hp_recovery     = $64
mp_required     = $65
namecurs_y      = $65
shopcurs_y      = $65  ; shared
story_credits   = $65  ; shared

minimap_ptr     = $64  ; shared, 2 bytes

submenu_targ    = $66  ; shared with shop_type
shop_type       = $66
story_page      = $66  ; shared
equipoffset     = shop_type  ; MUST be shared with shop_type

story_timer     = $67  ; shared
draweq_stradd   = $67  ; shared
char_index      = $67
mm_pixrow       = $67  ; shared
talkobj         = $67  ; shared -- object you're talking to on SM

sm_player_x     = $68  ; player X/Y position on standard map.  Only used for NPC collision detection
sm_player_y     = $69

btlformation    = $6A
enCHRpage       = $6B

altareffect     = $6C  ; flag to indicate altar effect is to occur (screen shaking, monochrome diagonal window thing)

dlgmusic_backup = $7C  ; backup music track for restoring music after the dialogue box changes it
dlgsfx          = $7D  ; flag to indicate to play a sound effect after opening dialogue box.  0=no sfx, 1=fanfare, else=treasure

sq2_sfx         = $7E
descboxopen     = $7F

btlptr          = $80  ; ??? don't know how big

lvlup_curexp        = $80       ; 2 byte pointer to character's current EXP
lvlup_exptoadv      = $82       ; 2 byte pointer to EXP needed to advance
lvlup_chmagic       = $84       ; 2 byte pointer to character's magic data
lvlup_chstats       = $86       ; 2 byte pointer to character's OB stats


battlereward        = $88       ; 3 bytes.  Note that while this var is 3 bytes, this stop behaving properly
                                ;  if rewards ever exceed the 2-byte boundary, since the game assumes you
                                ;  will never receive more than 65535 XP/GP in any one battle.

btl_ib_charstat_ptr = $80
btl_ob_charstat_ptr = $82

btldraw_blockptrstart = $8C
btldraw_blockptrend   = $8E

btltmp          = $90  ; 16 bytes ?

btl_entityptr_ibram     = $90
btl_entityptr_obrom     = $92
btl_magdataptr          = $98

btldraw_src     = $90   ; source data
btldraw_dst     = $92   ; destination pointer
btldraw_subsrc  = $94   ; source pointer of substring
btldraw_max     = $9F   ; maximum characters to draw


btlsfx_frontseat    = $90   ; where battle sfx data is stored in zero page
btlsfx_backseat     = $6D97 ; where it is stored when not in zero page (it swaps between the two)

btlsfx_framectr     = $94   ; The total frame counter for the entire sound effect
btlsfxsq2_len       = $98
btlsfxnse_len       = $99
btlsfxsq2_framectr  = $9A
btlsfxnse_framectr  = $9B
btlsfxsq2_ptr       = $9C
btlsfxnse_ptr       = $9E


  ; for sound channels (between Bx-Dx)
  ;  see Constants.inc
  ch_scoreptr   = $0
  ch_envptr     = $2  ; ptr to start of env data
  ch_envpos     = $4  ; pos in env data (00-1F)
  ch_lenctr     = $5  ; counter for score data (note length)
  ch_frqtblptr  = $6  ; pointer to freq table (changes per octave)
  ch_lentblptr  = $8  ; pointer to length table (changes per tempo)
  ch_envrate    = $A  ; rate/speed of env table traversal
  ch_envrem     = $B  ; remaining "fraction" of env data (3 bits of fraction)
  ch_vol        = $C  ; output volume
  ch_loopctr    = $D  ; remaining loop counter
  ch_freq       = $E  ; output freq.  High bit set marks byte has been written (don't rewrite to reset duty)


framecounter    = $F0  ; 2 bytes!

npcdir_seed     = $F4  ; RNG seed for determining direction for NPCs to walk

battlestep      = $F5
battlestep_sign = $F6
battlecounter   = $F7  ; Ultimate: steps since the last battle, up to 15
battlerate      = $F8  ; X/256 chance of a random encounter occuring (SM only apparently)

startintrocheck = $F9
respondrate     = $FA

NTsoft2000      = $FD  ; same as soft2000, but used to track coarse NT scroll
unk_FE          = $FE
soft2000        = $FF

unk_0100        = $0100

tmp_hi          = $0110  ; 3? bytes

oam             = $0200  ; 256 bytes -- must be on page bound
oam_y           = oam
oam_t           = oam+1
oam_a           = oam+2
oam_x           = oam+3

puzzle          = $0300  ; shared
str_buf         = $0300  ; $39 bytes at least -- buffer must not cross page
item_box        = $0300  ; $20? bytes -- shares space with str_buf

ptygen          = $0300  ; $40 bytes, shared
 ptygen_class   = ptygen
 ptygen_name    = ptygen+2
 ptygen_name_x  = ptygen+6
 ptygen_name_y  = ptygen+7
 ptygen_class_x = ptygen+8
 ptygen_class_y = ptygen+9
 ptygen_spr_x   = ptygen+$A
 ptygen_spr_y   = ptygen+$B
 ptygen_box_x   = ptygen+$C
 ptygen_box_y   = ptygen+$D
 ptygen_curs_x  = ptygen+$E
 ptygen_curs_y  = ptygen+$F

shop_charindex  = $030A  ; shared
shop_spell      = $030B  ; shared
shop_curitem    = $030C  ; shared
shop_curprice   = $030E  ; 2 shared bytes

cur_pal         = $03C0       ; 32 bytes
inroom_pal      = cur_pal+$20 ; 16 bytes
tmp_pal         = $03F0       ; 16 bytes

tileset_data    = $0400  ; $400 bytes -- must be on page bound

mm_drawbuf      = $0500  ;$100 bytes, shared, should be on page bound, but don't think it's absolutely required
mm_mapbuf       = $0600  ; same
mm_mapbuf2      = $0700  ; same

tileset_prop    = tileset_data  ; 256 bytes, 2 bytes per tile
tsa_ul          = tileset_data+$100  ; 128 bytes
tsa_ur          = tileset_data+$180  ; 128
tsa_dl          = tileset_data+$200  ; 128
tsa_dr          = tileset_data+$280  ; 128
tsa_attr        = tileset_data+$300  ; 128
load_map_pal    = tileset_data+$380  ; $30  (shared with draw_buf -- hence only for loading)

draw_buf        = $0780  ; 128
draw_buf_ul     = draw_buf
draw_buf_ur     = draw_buf + $10
draw_buf_dl     = draw_buf + $20
draw_buf_dr     = draw_buf + $30
draw_buf_attr   = draw_buf + $40
draw_buf_at_hi  = draw_buf + $50
draw_buf_at_lo  = draw_buf + $60
draw_buf_at_msk = draw_buf + $70


unk_07D2        = $07D2



unsram          = $6000  ; $400 bytes
sram            = $6400  ; $400 bytes
sram_checksum   = sram + $FD
sram_assert_55  = sram + $FE
sram_assert_AA  = sram + $FF


ship_vis        = unsram + $00
ship_x          = unsram + $01
ship_y          = unsram + $02

airship_vis     = unsram + $04
airship_x       = unsram + $05
airship_y       = unsram + $06

bridge_vis      = unsram + $08
bridge_x        = unsram + $09
bridge_y        = unsram + $0A

canal_vis       = unsram + $0C
canal_x         = unsram + $0D
canal_y         = unsram + $0E

unsram_ow_scroll_x   = unsram + $10
unsram_ow_scroll_y   = unsram + $11

has_canoe            = unsram + $12 ; (not to be confused with item_canoe)
unsram_vehicle       = unsram + $14

bridgescene     = unsram + $16  ; 00=hasn't happened yet. 01=happens when move is complete, 80=already has happened

gold            = unsram + $1C   ; 3 bytes
items           = unsram + $20

item_lute       = items + $01
item_crown      = items + $02
item_crystal    = items + $03
item_herb       = items + $04
item_mystickey  = items + $05
item_tnt        = items + $06
item_adamant    = items + $07
item_slab       = items + $08
item_ruby       = items + $09
item_rod        = items + $0A
item_floater    = items + $0B
item_chime      = items + $0C
item_tail       = items + $0D
item_cube       = items + $0E
item_bottle     = items + $0F
item_oxyale     = items + $10
item_canoe      = items + $11
item_orb_start  = items + $12
  orb_fire        = item_orb_start + 0
  orb_water       = item_orb_start + 1
  orb_air         = item_orb_start + 2
  orb_earth       = item_orb_start + 3
item_qty_start  = items + I_POTION
item_tent       = items + I_BAG
item_cabin      = items + I_TENT
item_house      = items + I_COTTAGE
item_heal       = items + I_POTION
item_pure       = items + I_ANTIDOTE
item_soft       = items + I_NEEDLE
item_stop       = items + I_END

ch_stats        = unsram + $0100  ; MUST be on page bound.  Each character allowed $40 bytes, so use 00,40,80,C0 to index ch_stats

ch_class        = ch_stats + $00
ch_ailments     = ch_stats + $01
ch_name         = ch_stats + $02  ; 4 bytes

ch_exp          = ch_stats + $07  ; 3 bytes
ch_curhp        = ch_stats + $0A  ; 2 bytes
ch_maxhp        = ch_stats + $0C  ; 2 bytes

ch_str          = ch_stats + $10
ch_agil         = ch_stats + $11
ch_int          = ch_stats + $12
ch_vit          = ch_stats + $13
ch_luck         = ch_stats + $14

ch_exptonext    = ch_stats + $16  ; 2 bytes -- only for user display, not actually used.
ch_weapons      = ch_stats + $18  ; 4
ch_armor        = ch_weapons + 4  ; 4

ch_substats     = ch_stats + $20
ch_dmg          = ch_substats + $00
ch_hitrate      = ch_substats + $01
ch_absorb       = ch_substats + $02
ch_evade        = ch_substats + $03
ch_resist       = ch_substats + $04
ch_magdef       = ch_substats + $05

ch_level        = ch_stats + $26        ; OB this is 0 based, IB this is 1 based

game_flags      = unsram + $0200  ; must be on page bound

; Out of battle, spell data is stored stupidly so valid values are only 00-08, where 01 to 08 are actual spells
;   and 00 is 'empty'.  Each spell is conceptually in a "slot" that belongs to each spell level.  Therefore,
;   both CURE and LAMP are stored as '01' because they're both the first spell in their level, but because
;   they're in a different level slot, the game distinguishes them.
; In battle, fortunately, that is thrown out the window (why does it do it at all?) and the spells are stored
;   in a logical 1-based index where the level simply doesn't matter.

ch_magicdata    = unsram + $0300  ; must be on page bound
  ch_spells       = ch_magicdata
  ch_mp           = ch_magicdata + $20
  ch_curmp        = ch_mp + $00
  ch_maxmp        = ch_mp + $08
  
  
btl_chstats         = $0400  ; $12 bytes per character
  btlch_slotindex   = $00
  btlch_class       = $01
  btlch_ailments    = $02       ; appears not to be used?  OB always seems to be used
  btlch_hp          = $03       ; appears not to be used?  OB always seems to be used
  btlch_hitrate     = $05
  btlch_magdef      = $06
  btlch_evade       = $07
  btlch_absorb      = $08
  btlch_dmg         = $09
  btlch_elemresist  = $0A
  btlch_numhitsmult = $0B
  btlch_numhits     = $0C
  btlch_category    = $0D           ; always 0 since players have no category assigned
  btlch_elemweak    = $0E           ; always 0 (players can't have weaknesses)
  btlch_critrate    = $0F
  btlch_wepgfx      = $10
  btlch_wepplt      = $11

  
btl_turnorder       = $0448         ; $D entries (9 enemies + 4 characters)
  
;; Battle stuff
    MATHBUF_HITCHANCE           = 0
    MATHBUF_BASEDAMAGE          = 1
    MATHBUF_NUMHITS             = 2
    MATHBUF_MAGRANDHIT          = 2
    MATHBUF_CATEGORY            = 3
    MATHBUF_ELEMENT             = 4
    MATHBUF_RANDHIT             = 4
    MATHBUF_DMGCALC             = 5
    MATHBUF_CRITCHANCE          = 6
    MATHBUF_AILMENTCHANCE       = 7
    MATHBUF_MAGDEFENDERHP       = $12
    MATHBUF_DEFENDERHP          = $13
    MATHBUF_MAGDEFENDERMAXHP    = $15
    MATHBUF_TOTALDAMAGE         = $16
    
btl_mathbuf = $0456     ; $14 bytes?, 2 byte pairs, used as buffers for mathematical routines
    math_hitchance      = btl_mathbuf + (MATHBUF_HITCHANCE*2)   ; $6856
    math_basedamage     = btl_mathbuf + (MATHBUF_BASEDAMAGE*2)  ; $6858
    math_numhits        = btl_mathbuf + (MATHBUF_NUMHITS*2)     ; $685A
    math_magrandhit     = btl_mathbuf + (MATHBUF_MAGRANDHIT*2)  ; $685A
    math_category       = btl_mathbuf + (MATHBUF_CATEGORY*2)    ; $685C not really math... but whatever
    math_element        = btl_mathbuf + (MATHBUF_ELEMENT*2)     ; $685E not really math... but whatever
    math_randhit        = btl_mathbuf + (MATHBUF_RANDHIT*2)     ; $685E
    math_dmgcalc        = btl_mathbuf + (MATHBUF_DMGCALC*2)     ; $6860
    math_critchance     = btl_mathbuf + (MATHBUF_CRITCHANCE*2)  ; $6862
    math_ailmentchance  = btl_mathbuf + (MATHBUF_AILMENTCHANCE*2);$6864
    
eob_gp_reward               = $0476
eob_exp_reward              = $0478
    

battle_ailmentrandchance    = $0466

battle_hitsconnected        = $046A     ; number of hits actually connected
battle_critsconnected       = $046B
btl_attacker_strength       = $046C
btl_attacker_category       = $046D
btl_attacker_element        = $046E
btl_attacker_hitrate        = $046F
btl_attacker_numhitsmult    = $0470
btl_attacker_numhits        = $0471
btl_attacker_critrate       = $0472
btl_attacker_attackailment  = $0473

btl_defender_category       = $0476
btl_defender_elemweakness   = $0477
btl_defender_evade          = $0478
btl_defender_absorb         = $0479
btl_defender_magdef         = $047A
btl_defender_elemresist     = $047B
btl_defender_hp             = btl_mathbuf + (MATHBUF_DEFENDERHP*2)  ; $687C -- treated as part of math buffer by some code

btl_attacker_graphic        = $0480     ; the graphic used for an attack
btl_attacker_varplt         = $0481     ; The variable palette color used for an attack

battle_totaldamage          = btl_mathbuf + (MATHBUF_TOTALDAMAGE*2)  ; $6882 -- treated as part of math buffer by some code

;; Battle stuff for magical attacks

btlmag_spellconnected       = $045C
btlmag_defender_ailments    = $046D
btlmag_effect               = $046E
btlmag_hitrate              = $0470
btlmag_defender_magdef               = $0472
btlmag_defender_unknownRawInit0      = $0473
btlmag_effectivity          = $0474
btlmag_defender_elemweakness         = $0476
btlmag_defender_elemresist           = $0477
btlmag_element              = $0478

btlmag_attacker_unk686C     = $046C ; Enemy:  ailments              Player:  ailments
btlmag_attacker_unk6875     = $0475 ; Enemy:  ai                    Player:  damage
btlmag_attacker_unk6879     = $0479 ; Enemy:  high byte of GP       Player:  class
btlmag_attacker_unk6883     = $0483 ; Enemy:  0                     Player:  level
btlmag_attacker_unk6884     = $0484 ; Enemy:  damage                Player:  hit rate

btlmag_defender_hp          = btl_mathbuf + (MATHBUF_MAGDEFENDERHP*2)  ; $687A
btlmag_defender_numhitsmult = $047D
btlmag_defender_morale      = $047E
btlmag_defender_absorb      = $047F
btlmag_defender_hpmax       = btl_mathbuf + (MATHBUF_MAGDEFENDERMAXHP*2)  ; $6880
btlmag_defender_strength    = $0482

btlmag_defender_evade       = $0485  ; shared with battle_defender_index?  Is that not used for btlmag ?
btlmag_defender_category    = $0486

btlmag_fakeout_defindex     = $6D95 ; See Battle_DoTurn in bank C for a description of
btlmag_fakeout_ailments     = $6D94 ;   what these 'fakeout' vars are and how/why they're used
btlmag_fakeout_defplayer    = $6D96
                            
                                    ; These two are kind of redundant
battle_attacker_index       = $0484 ; ?? redundant??  why not just use btl_attacker?
battle_defender_index       = $0485 ; same... but this is necessary for output!  See Battle_DoTurn in bank C!!

battle_defenderisplayer     = $0487 ; nonzero if player is defending, zero if enemy is defending 
                                    ;   important for output!  See Battle_DoTurn in bank C

btl_attacker_ailments       = $0488
btl_defender_ailments       = $0489 ; important for output!

btl_rngstate = $6E72    ; State of RNG used for in-battle (and in the menus: not in the memory of the maps)

btltmp_divLo = $048B
btltmp_divHi = $048C
btltmp_divV  = $048D

btl_curturn         = $048E         ; current turn (index for btl_turnorder)

;  Buffers to hold character commands for battle.  These must be contiguious in memory
;  due to the way memory is cleared.  These buffers also contain a bit of redundant data.
;
;  btl_charcmdbuf contains 3 bytes (padded to 4) per character:
;    byte 0 = command
;    byte 1 = spell effect ID  (used for DRINK/MAGIC/ITEM).  FF if no effect
;    byte 2 = target.  8x are player targets 0x are enemy targets.  FF=target all enemies, FE=target all players.
;
;  Commands can be the following:
;    00 = no command -- if surprised/asleep/stunned
;    01 = no command -- if dead
;    02 = no command -- if stone
;    04 = attack
;    08 = drink potion
;    10 = use item
;    20 = run   ('target' would be the actual character running)
;    40 = magic
;    
;
;  btl_charcmditem contains 1 byte per character:  the ID of the item they're using.
;    This is only used when the command is '10'
;
;  btl_charcmdconsumetype contains 1 byte per character.  It will be 01 for magic and 02 for DRINK.
;       unused for other commands.
;
;  btl_charcmdconsumeid contains 1 byte per character.  If will be the potion index
;       for drink, or the spell level for magic

btl_charcmdbuf          = $048F
btl_charcmditem         = btl_charcmdbuf+$10        ; $689F
btl_charcmdconsumetype  = btl_charcmditem+4         ; $68A3
btl_charcmdconsumeid    = btl_charcmdconsumetype+4  ; $68A7

char_order_buf          = $049F

; These next 5 vars are all in temp memory, and are mostly just used for 
;  passing into BattleDraw8x8Sprite
btl8x8spr_x = $04AF ; X coord
                    ;  +1 used in drawing code as original position
btl8x8spr_y = $04B1 ; Y coord
                    ;  +1 used in drawing code as original position
btl8x8spr_a = $04B3 ; attribute
btl8x8spr_t = $04B4 ; tile ID
btl8x8spr_i = $04B5 ; slot to draw to (00-3F)
  
btl_tmpindex = $04B3    ; temporary holder for a current index
btl_tmpchar =  $04B4    ; temporary holder for a 0-based character index

btltmp_multA = $04B3    ; shared
btltmp_multB = $04B4    ; shared
btltmp_multC = $04B5


btltmp_boxleft   = $04B3
btltmp_boxcenter = $04B4
btltmp_boxright  = $04B5

btl_input        = $04B3

btl_soft2000 = $04B7    ; soft copy of $2000 used in battles
btl_soft2001 = $04B8    ; soft copy of $2001 used in battles

btlbox_blockdata    = $04BA
                    ; $68CF   ???

btl_msgbuffer = $051E   ; $180 bytes  ($0C rows * $20 bytes per row)
                        ; this buffer contains on-screen tiles to be drawn to ppu$2240
                        ; (note only $19 bytes are actually drawn, the remaining 7 bytes are padding)

btl_msgdraw_hdr     = $069E
btl_msgdraw_x       = $069F
btl_msgdraw_y       = $06A0
btl_msgdraw_width   = $06A1
btl_msgdraw_height  = $06A2
btl_msgdraw_srcptr  = $06A1  ; shared
                    ; $6AA2    above +1

btl_msgdraw_blockcount = $06A3      ; the number of blocks drawn

eobbox_slotid       = $06A6
eobbox_textid       = $06A7

btlinput_prevstate  = $06A6     ; prev state for input
inputdelaycounter   = $06A7     ; counter to delay multiple-input processing when holding a direction

btl_animatingchar   = $06A9     ; the character currently being animated (0-3)

btlcurs_x           = $06AA     ; battle cursor X position (menu position, not pixel position)
btlcurs_y           = $06AB     ; battle cursor Y position (menu position, not pixel position)
btlcurs             = $06AA
btlcurs_max         = $06AB     ; highest value for the cursor
btlcurs_positions   = $06AC     ; ?? bytes, 2 bytes per entry, each entry is the pixel coord of where the
                                ;   cursor should be drawn when its item is selected.

btl_drawflagsA = $06D1  ; bits 0-3 = set to indicate character should be drawn as dead
                        ; bit    4 = set to draw battle cursor
                        ; bit    5 = set to draw weapon attack graphic
                        ; bit    6 = set to draw magic graphic & flash BG.

btl_drawflagsB = $06D2  ; bits 0-4 = set to indicate character should be drawn as stone

btl_chardrawinfo = $06D3        ;$10 bytes, 4 bytes for each character
    btl_chardraw_x      = btl_chardrawinfo+0
    btl_chardraw_y      = btl_chardrawinfo+1
    btl_chardraw_gfxset = btl_chardrawinfo+2
    btl_chardraw_pose   = btl_chardrawinfo+3
    
btlcursspr_x        = $06E3
btlcursspr_y        = $06E4
btlattackspr_x      = $06E5
btlattackspr_y      = $06E6

btlattackspr_t      = $06E7     ; indicate which tile to draw for the weapon graphic
btlattackspr_pose   = $06E8     ; for weapons, 0 or 8 to indicate whether or not to flip it
                                ; for magic, 0 or ?4? to indicate which frame to draw
btlattackspr_gfx    = $06E9     ; copied to 't' prior to drawing.  Indicates which graphic to use
btlattackspr_wepmag = $06EA     ; 0 for drawing the weapon, 1 for drawing the magic

btlattackspr_hidell = $06ED     ; nonzero to hide the lower-left tile of the attack graphic
                                ;   This is done for the "behind the back" frame of weapon swing animation.
btlattackspr_nodraw = $06EE     ; nonzero to hide the weapon/magic sprite entirely.  This is
                                ;   Used when a non-BB player attacks without any weapon equipped
                                ;   Also used when using ITEMs to supress the magic flashing effect.

btltmp_targetlist   = $06EF     ; temporary buffer (9 entries) containing possible targets

btl_combatboxcount  = $06F8     ; the number of combat boxes that have been drawn

btl_unfmtcbtbox_buffer = $06FA  ; $80 bytes total, $10 bytes for each combat box.
                                ; houses the unformatted text for each combat box.
                                ; Additional bytes are used for other areas
                                
btlcmd_curchar      = $077A     ; the current character inputting battle commands (0-3)
btlcmd_target       = $077B     ; the current enemy slot that is being targetted

btlcmd_magicgfx     = $077E     ; 2 bytes per character.  [0] = graphic to draw, [1] = palette to use

btl_result          = $0786 ;   0 = keep battling
                            ;   1 = party defeated
                            ;   2 = all enemies defeated
                            ;   3 = party ran
                            ; $FF = wait for 2 seconds after fadeout before exiting (chaos defeated?)

btl_usepalette      = $0787 ; $20 bytes - the palette that is actually displayed (after fade effects)

btl_followupmusic   = $07A7 ; song to play in battle after current song finishes.  Moved to music_track
                            ;    once music_track has its high bit set  (does this ever happen?)

btl_charattrib      = $07A8 ; attributes to use when drawing charcters in battle  (4 bytes, 1 for each)

btl_responddelay    = $07AC

btl_strikingfirst   = $07AE ; nonzero if players are striking first.  Zero otherwise

btl_potion_heal     = $07AF ; battle containers for Heal/Pure potions.  Stored separately because
btl_potion_pure     = $07B0 ;  it can fall out of sync with the ACTUAL items (if a character trying
                            ;  to use one dies, for example)

battle_bank     = $07B1  ; The bank to jump back to for setting up battles
btl_smallslots  = $07B2             ; Number of small enemy slots available
btl_largeslots  = btl_smallslots+1  ; Number of large slots available.  Must immediately follow smallslots

btl_enemyeffect = $07B6     ; 0 to draw expolosion graphics as the effect
                            ;   nonzero to erase the enemy as the effect

btl_enemyIDs =    $07B7  ; 9 entries of enemy IDs
btl_enemygfxplt = $07C0  ; 9 entries of enemy graphic and palette assignment (graphic in high 2 bits, plt in low bit)

btl_enemyroster = $07C9  ; 4 bytes of enemy IDs printed in the main battle menu, showing enemies in the fight

btl_attacker_alt    = $07CD ; An EXTREMELY redundant and stupid copy of btl_attacker

btl_randomplayer    = $07CF ; set by GetRandomPlayerTarget  (0-3)

btl_enemystats =  $6BD3  ; $14 bytes per enemy - data does NOT match how it is stored in ROM
    en_romptr       = $00  ; 2 bytes - pointer to enemy stats in ROM
    en_hp           = $02  ; 2 bytes
    en_defense      = $04
    en_numhitsmult  = $05
    en_ailments     = $06
    en_aimagpos     = $07
    en_aiatkpos     = $08
    en_morale       = $09
    en_evade        = $0A
    en_strength     = $0B
    en_ai           = $0C
    en_exp          = $0D  ; 2 bytes
    en_gp           = $0F  ; 2 bytes
    en_enemyid      = $11
    en_unknown12    = $12  ; low byte of HP max
    en_unknown13    = $13  ; not initialized?  probably suppoed to be high byte of HP max

btl_tmppltassign = $6C88    ; temporary value to assign palette to enemies in a formation

btl_attacker            = $6C89
btl_defender            = $6C8A
btl_combatboxcount_alt  = $6C8B ; ANOTHER combatbox counter... this is totally redundant
btl_attackid            = $6C8C ; >= $42 for enemy attacks

btlmag_magicsource      = $6C8F ; 0=magic, 1=drink, 2=item
btlmag_ailment_orig     = $6C90 ; A backup of 
btl_battletype  = $6C92     ; 0=9 small, 1=4 large, 2=mix, 3=fiend, 4=chaos
btl_enemycount  = $6C93     ; count of the number of enemies being generated for a battle
btltmp_attr     = $6C94     ; $40 bytes of attribute data for the battle setup

; temporary space used by the lineup menu
lutmp_ch_stats  = $6C00
lutmp_ch_magic  = $6D00


bigstr_buf      = $6C00   ; $81 bytes?

btl_stringoutputbuf = $6CD4 ; output buffer where decoded strings are printed

explode_min_x   = $6D14
explode_min_y   = $6D15
explode_max_x   = $6D16
explode_max_y   = $6D17
explode_count   = $6D18

btltmp_altmsgbuffer     = $6D19
btltmp_attackerbuffer   = $6D2C

; ????          = $6D14   ; action buffer?  $20 bytes?  contents for combat boxes are placed here?

btl_palettes    = $6D34   ; $20 bytes

btl_stringbuf   = $6D54   ; $20 byte buffer to contain string data for printing

btltmp_backseat = $6D74   ; $10 byte buffer -- backup of btltmp


btl_formdata    = $6D84   ; $10 bytes (formation data as appears in ROM)
    btlform_type    = btl_formdata+$0   ; battle type (high 4 bits) -- low 4 bits are pattern table
    btlform_engfx   = btl_formdata+$1   ; graphic assignment (2 bits per enemy)
    btlform_enids   = btl_formdata+$2   ; enemy IDs (4 bytes)
    btlform_enqty   = btl_formdata+$6   ; enemy quantities (4 bytes)
    btlform_plts    = btl_formdata+$A   ; palettes for this battle (2 bytes)
    btlform_surprise= btl_formdata+$C   ; surprise rate
    btlform_enplt   = btl_formdata+$D   ; enemy palette assign (in high 4 bits)
    btlform_norun   = btlform_enplt     ; no run flag (in low bit)
    btlform_enqtyB  = btl_formdata+$E   ; enemy quantities for B formation (2 bytes)


; btlsfx_backseat   = $6D97

btlmag_playerhitsfx = $6DA7     ; sound effect to play when magic hits player
btltmp_smallslotpos = $6DB0

mapobj          = $6F00   ; $100 bytes -- page
 mapobj_id      = mapobj + $00  ; rearranging these is ill advised
 mapobj_flgs    = mapobj + $01  ;  because the loader is pretty rigid
 mapobj_physX   = mapobj + $02  ;  flags:  $80=inroom $40=don't move
 mapobj_physY   = mapobj + $03
 mapobj_gfxX    = mapobj + $04
 mapobj_gfxY    = mapobj + $05
 mapobj_ctrX    = mapobj + $06
 mapobj_ctrY    = mapobj + $07
 mapobj_spdX    = mapobj + $08
 mapobj_spdY    = mapobj + $09
 mapobj_rawid   = mapobj + $0A
 mapobj_movectr = mapobj + $0B
 mapobj_face    = mapobj + $0C
 mapobj_pl      = mapobj + $0D   ; bit 7 = talking to player (changes facing), other bits = being shoved by player
 mapobj_tsaptr  = mapobj + $0E

mapdata         = $7000   ; must be on $1000 byte bound (ie:  pretty much unmovable)

mm_decorchr     = $7000   ; $300 bytes -- should be on page bound, shared
mm_titlechr     = $7300   ; $280 bytes -- should be on page bound, shared

;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;;
;;  FF1 Ultimate

prg_bank        = $F2   ; the bank that is at $8000 now (SwapPRG)
prg_tmp         = $F3
far_ptr         = $FB   ; 2 bytes, FarJsr only

; $0340-$03BF and $6E00-$6EFF are not used by the original game (test/ram_free.py)
far_a           = $0340
far_x           = $0341
far_y           = $0342
far_p           = $0343

  ; Characters: bytes the original left unused. Gear: ch_weapons+0 is the weapon and
  ;  ch_armor+0..3 the body armor, shield, helmet and gloves in use (id | $80, or 0).
  ;  Everything else is in the shared bag: one count per item id, at 'items'.
ch_basehit      = ch_stats + $27    ; accuracy and evade without agility and gear
ch_baseevade    = ch_stats + $28
ch_curmp16      = ch_magicdata + $20    ; 2 bytes each: one MP pool
ch_maxmp16      = ch_magicdata + $22

bag_first       = TCITYPE_WEPSTART  ; first and last+1 item id kept in the bag
bag_stop        = TCITYPE_GPSTART
save_mark       = unsram + $F0      ; 4 bytes: "this save has the Ultimate format"

  ; battle, one per enemy slot
u_enint         = $0344     ; 9
u_enluck        = $034D     ; 9
u_enres         = $0356     ; 9  elemental resistance (XFER and the wall spells change it)
u_enhit         = $035F     ; 9  accuracy (SABR)

u_defhit        = $0368     ; accuracy of a spell's target
u_hit           = $0369     ; 2
u_atk           = $036B     ; 2
u_crit          = $036D
u_hits          = $036E
u_r             = $036F
u_ail           = $0370
u_acc           = $0371     ; 2, signed
u_int           = $0373
u_luck          = $0374
u_dmg           = $0375     ; 3
u_rn            = $0378     ; 2
u_rr            = $037A
u_rv            = $037B     ; 3
u_ma            = $037E
u_mb            = $037F
u_mc            = $0380     ; 2
u_t             = $0382     ; 8 scratch bytes
u_char          = $038A
u_idx           = $038B
u_itemid        = $038C
u_row           = $038D
u_col           = $038E
u_cblen         = $0390     ; combat boxes: length of the text,
u_cbedge        = $0391     ; 2: where the name box of each line ends,
u_cbsrc         = $0393     ; 2: the text,
u_cbid          = $0395     ;  and the box
u_pgmask        = $0396     ; entries per page of a battle list - 1
u_kind          = $0397     ; 0 = items, $80 = spells
u_cbcol         = $0398     ;  and the column of what stands right of the name
u_stats         = $039A     ; 8: the equip screen's comparison
u_next          = $03A2     ; 3
u_slot          = $03A5
u_page          = $03A6
u_count         = $03A7
u_cur           = $03A8
u_pend          = $03A9
u_dig           = $03AA     ; 3
u_keep          = $03AD

u_list          = $6E00     ; $60 item ids (menus and the battle lists)
u_name          = $6E60     ; NAME_LEN+1 = 17: the name that ItemName got (its end is at $6E70)
u_gains         = $06AC     ; 5: which stats went up (read by the level-up messages)

  ; dialogue box (shares the battle bytes above)
dlg_state       = $0344     ; 0 = the text is over, 1 = in a page, 2 = there is another page
dlg_bank        = $0345
dlg_col         = $0346
dlg_row         = $0347     ; line of the box, 0-7
dlg_a1          = $0348     ; where the line goes: PPU address (high, low) and length,
dlg_n1          = $034A     ;  twice
dlg_a2          = $034B
dlg_n2          = $034D
dlg_next        = $034E     ; another dialogue that follows this one...
dlg_nextf       = $034F     ;  0 = none, 1 = number $000+, 2 = number $100+
dlg_hi          = $0350     ; 1 = the dialogue number is $100+ (DLGX_...)
dlg_slot        = $0351     ; which of the item names is next (0, 18, 36)
dlg_line        = $0352     ; 25 tiles
dlg_item        = $036C     ; 18: item name for the chest text, 0 = end

  ; kept in the save
cfg_flags       = unsram + $F4      ; bit 0 = dash without B (B walks), bit 1 = the cursors remember, bit 7 = Game Clear data
cfg_speed       = unsram + $F5      ; battle speed + 1, 0 = never set
play_time       = unsram + $F7      ; frames, seconds, minutes, hours
pz_best         = unsram + $E7      ; 9: the 15 Puzzle: the three best times, in frames
pz_won          = unsram + $17      ; 2: how often it was solved,
pz_played       = unsram + $19      ; 2:  and played
cfg_color       = unsram + $1B      ; the colour of the windows: 0-25, 0 = blue as ever (lut_WindowColors)
WINDOW_COLORS   = 26

  ; where the party was, when the game was saved in the menu inside of a map: only
  ;  in the save, not while playing (bytes of the magic data that nothing uses)
sm_mark         = ch_magicdata + $24    ; $A5 = this save is inside of a map
sm_map          = ch_magicdata + $25
sm_x            = ch_magicdata + $26
sm_y            = ch_magicdata + $27
sm_inroom       = ch_magicdata + $28
sm_owtile       = ch_magicdata + $29
sm_levels       = ch_magicdata + $2A    ; how many maps lie between here and the overworld (10 at most)
sm_lx           = ch_magicdata + $2B    ;  and the place in each of them
sm_ly           = ch_magicdata + $35
sm_lroom        = ch_magicdata + $64
sm_lmap         = ch_magicdata + $6E
SM_MARK         = $A5
SM_MAXLEVELS    = 10

  ; where the battle cursor was (Config: Memory)
mem_cmd         = $03B5     ; 4: the command, by character
mem_list        = $03B9     ; 5: the entry of the spell list, by character, and of the item list
  ; where the cursor was in the menus (the same setting); below the stack
mem_menu        = $010A     ; 6: main menu, character, item, kind of items, slot of Equip, spell
MEM_MAIN        = 0
MEM_CHAR        = 1
MEM_ITEM        = 2
MEM_KIND        = 3
MEM_SLOT        = 4
MEM_SPELL       = 5

  ; buying and selling (the shop's own bytes are where strings are made)
sh_item         = $0344
sh_price        = $0345     ; 2
sh_total        = $0347     ; 3
sh_max          = $034A
sh_sell         = $034B     ; 1 = selling
sh_char         = $034C

ch_bonus        = ch_stats + $30        ; str, agi, int, vit that the gear adds (signed)
ch_orighp       = ch_stats + $34        ; max HP and MP before the tonics of this battle,
ch_origmp       = ch_stats + $36        ;  0 = no tonic. MP: bit 7 of the high byte says so (0 MP is a real maximum)
  ; battle, one for each fighter (0-8 the monsters, 9-12 the party): what spells and tonics add to the numbers (ult_gear.inc).
  ;  Below the stack, like the next one
bon_acc         = $0113     ; 13  accuracy
bon_atk         = $0120     ; 13  attack
bon_eva         = $012D     ; 13  evade: with bon_neg -255 to 255
bon_neg         = $013A     ; 13  $FF = below 0
bon_open        = $0147     ; 13  not 0 = Dispel: no wall holds any more
u_full          = $0154     ; 2: the attacker's attack with all of it
u_note          = $0156     ; a message after the damage, 0 = none
u_none          = $0157     ;  and the one if there is no damage
bt_ids          = $0101         ; 9: the monsters the battle started with (below the stack)

  ; shop: what the characters could do with the item at the cursor
sh_look         = $034D     ; 4: LOOK_...
sh_lookon       = $0351     ; 1 = show it
sh_last         = $0352     ; the line it was made for
sh_delay        = $0353     ; frames until the text of the shopkeeper gives way
sh_line         = $0354     ; 1: the table is ready, ShopFrame puts it on the screen together with the sprites
il_mode         = $0355     ; item menu: 0 = the items, 1 = the key items
LOOKBUF         = u_list    ; the table: 10 lines of 8 letters (and one place more)
LOOKLINE        = 9
LOOK_NO         = 0
LOOK_UP         = 1
LOOK_SAME       = 2
LOOK_DOWN       = 3
LOOK_WORN       = 4
LOOK_LEARN      = 5
LOOK_WAIT       = 6         ; (a message is being read: they just stand)

  ; kept while the game runs, and in the files
u_newail        = $6E73     ; 13 (to $6E7F): an ailment was inflicted on this fighter in this round (0-3 the party, 4-12 the monsters)
cur_file        = $6E71     ; 1-3: the save file in use, 0 = none yet
bestiary        = $6E80     ; 25: a bit for each monster that was defeated
u_rnd           = $6E99     ; 2: the random numbers of the steps (ult_steps.asm)

  ; Soul of Chaos.  Kept in the save (11 bytes):
soc_seed        = $6E9B     ; 2: the order of the floors and the chests of this visit follow from it
soc_floor       = $6E9D     ; 0 = the entrance, 1... = how deep
soc_open        = $6E9E     ; the chests of this floor that were opened
soc_flag        = $6E9F     ; 2: 16 marks of this floor: who was beaten, which door is open...
soc_veh         = $6EA1     ; on a floor that is a world: 0 = on foot, 2 = canoe, 4 = ship, 8 = airship
soc_shipx       = $6EA2     ; the ship there (places on the whole floor)
soc_shipy       = $6EA3
soc_airx        = $6EA4     ; the airship there ($FF = none)
soc_airy        = $6EA5
SOC_KEPT        = 11
SOC_KEPT2       = 8         ; and soc_gone, soc_side
  ; and only to work with:
soc_set         = $6EA6     ; how the floor looks: 0 = forest, 1 = desert, 2 = a world; then the sets of the NES (gba/soc_styles.inc)
SET_FOREST      = 0
SET_WORLD       = 2
soc_vnext       = $6EA7     ; soc_veh at the end of this step
soc_dun         = $6EA8     ; the dungeon: 0 = Earthgift Shrine, 1 = Hellfire Chasm
soc_bit         = $6EA9
soc_here        = $6EAA
soc_r           = $6EAB     ; 2
soc_ev          = $6EAD     ; 2: what is happening: the script that goes on (high byte 0: nothing)
soc_evobj       = $6EAF     ; the one it began with (number among the floor's people)
soc_ask         = $6EB0     ; 1 = the text is a question (A yes, B no), 2 = the answer was no
soc_people      = $6EB1     ; how many people this floor has
soc_wait        = $6EB2     ; frames of a pause in what is happening
soc_t           = $03AE     ; 7
soc_btl         = $6EB3     ; 1 = a battle with the monsters of Soul of Chaos
  ; floors of any size: the memory of the map (64 x 64) is a window of 4 x 4 blocks of 16 x 16 squares on it
big_w           = $6EB4     ; 8: the block of the floor in each column (4) and row (4) of the window
big_need        = $6EBC     ; 4: a bit for each row: blocks that have to be loaded, by column
big_half        = $6EC0     ; the block that is being loaded (row * 4 + column; $FF: none)
big_phase       = $6EC1     ; 1 = its second half is missing, 2 = its chests and people
big_p           = $6EC2     ; 2: where the second half is
big_last        = $6EC4
big_buf         = $6EC5     ; 3
big_size        = $6EC8     ; 2: blocks of the floor, across and down (0: it is all in the memory)
big_ptr         = $6ECA     ; 2: the addresses of its blocks,
big_bank        = $6ECC     ;  and their bank
big_x           = $6ECD     ; 2: where the party comes in, on the whole floor
big_y           = $6ECE
soc_enemy       = $6DC0     ; 4 * 16: the numbers 4-19 of the (new) monsters of the formation: HP, hits, weaknesses...
soc_pals        = $6EDF     ; 8: colours of the formation
soc_gfx         = $6EE7     ; 4: its pictures: small, small, large, large: page + $10 second + $20 large
soc_fx          = $6EEB     ; a place on the whole floor
soc_fy          = $6EEC
soc_cell        = $6EED     ; 2: a square in the memory of the map
soc_mask        = $6EEF     ; a bit for each place of a chest that has one
soc_home        = $6EF0     ; 15: which of the floor's people each of the 15 places of mapobj has ($FF: nobody)
soc_gone        = $6FF0     ; 4: (behind mapobj) a bit for each of the first 32 people: gone.  With soc_side: in room 2
soc_side        = $6FF4     ; 4: a bit for each: led into one of the rooms (1, with soc_gone 2)
soc_walk        = $6FF8     ; the one that was looked at last
soc_plist       = $6FF9     ; 2: where the floor's people are
soc_who         = $6FFB
u_ride          = $6FFD     ; the barrel in Onrac: $80 = the question is on the screen, 1 = the party gets in
u_lastmap       = $6FFE     ; the map that was loaded before
u_clear         = $6FFF     ; CLEAR_MARK = a file with Game Clear data was chosen: a new game that keeps the bestiary
CLEAR_MARK      = $5A
tune_on         = $6FFC     ; 1 = the music is one of ult_tunes.asm
big_pairs       = $6D00     ; 96 * 2: what the tokens $A0-$FF of the packed floors stand for (this page is free on a map)
mn_text         = $6C00     ; the world map: 40: the letters of the title: rows of 8, 8, 12 and 12
mn_name         = $6C30     ; 26
mn_raw          = $6C50     ; 26: the name as it is stored
mn_cur          = $6C70     ; the place: 0 = here, 1 = the ship, 2 = the airship, 3... = lut_MapPlaces
mn_dir          = $6C71
mn_x            = $6C72
mn_y            = $6C73
mn_t            = $6C74
mn_map          = $6C75     ; its map
big_copy        = $6C00     ; 129: a half of a block, packed (this page is free on a map)
soc_k           = $6CF0     ; U_SocSound: which one,
soc_e           = $6CF1     ;  the frames since it began,
soc_l           = $6CF2
soc_row         = $6CF3     ;  its row in the table (* 7),
soc_f           = $6CF4     ;  frames and
soc_n           = $6CF5     ;  times that are left
SOC_MONSTERS    = 67
soc_p           = tmp+8     ; pointer

NNAMES          = 25        ; names of the GBA that fit in 4 letters
