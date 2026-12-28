;;  the 15 Puzzle: what its two parts share ($6C00: free on the world map)

PZ_TUNE     = $68               ; Build that Bridge!
PZ_WON      = $53               ; the victory after a battle
PZ_ERROR    = $14

pz_time     = $6C00             ; 3: frames of this game
pz_run      = $6C03             ; $80 = the clock runs, $40 = and is shown
pz_cur      = $6C05             ; the answer: 0 = Yes, 1 = No
pz_rank     = $6C06             ; 0-2: the record that was broken, 3 = none
pz_t        = $6C07             ; 3
pz_i        = $6C0A
pz_n        = $6C0B
pz_step     = $6C0C
pz_dir      = $6C0D
pz_buf      = $6C10             ; 27: a line of text, 0 = its end
pz_at       = $6C2C             ; 2: where it goes (PPU address, high and low)
pz_acc      = $6C2E             ; 2
pz_empty    = $6C30
pz_moved    = $6C31             ; 4: the slots whose pieces slide

