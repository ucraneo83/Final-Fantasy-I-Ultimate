# FF1 Ultimate. make ROM=<your Final Fantasy (USA).nes> GBA=<your Dawn of Souls (USA).gba>
ROM ?= $(HOME)/ff1-roms/ff1.nes
GBA ?= $(HOME)/ff1-roms/ff12dos.gba
O := build/u
ASM := $(sort $(wildcard src/*.asm))
OBJ := $(ASM:src/%.asm=$(O)/%.o)

all: rom/Final\ Fantasy\ -\ Ultimate.nes

src/bin/.done: tools/rip.py $(ROM)
	python3 -I tools/rip.py "$(ROM)" src/bin && touch $@

src/gba/.done: tools/dos_data.py tools/dos_text.py tools/dos_film.py tools/pack.py tools/maps.py tools/soc.py tools/soc_monsters.py tools/soc_art.py tools/bridge_art.py tools/soc_people.py tools/soc_pack.py tools/tunes.py tools/ride.py $(ROM) $(GBA)
	python3 -I tools/dos_data.py "$(ROM)" "$(GBA)" src/gba
	python3 -I tools/dos_text.py "$(ROM)" "$(GBA)" src/gba
	python3 -I tools/dos_film.py "$(ROM)" "$(GBA)" src/gba/font.bin src/gba
	python3 -I tools/tunes.py "$(ROM)" "$(GBA)" src/gba
	python3 -I tools/ride.py "$(GBA)" src/gba
	python3 -I tools/maps.py "$(ROM)" src/gba && touch $@

$(O)/%.o: src/%.asm $(wildcard src/*.inc) src/bin/.done src/gba/.done
	@mkdir -p $(O)
	cd src && ca65 -g -l ../$(O)/$*.lst $*.asm -o ../$@

$(O)/ff1-ult.bin: $(OBJ) src/ult.cfg
	ld65 -C src/ult.cfg -m $(O)/ff1-ult.map --dbgfile $(O)/ff1-ult.dbg -Ln $(O)/ff1-ult.lbl -o $@ $(OBJ)

rom/Final\ Fantasy\ -\ Ultimate.nes: $(O)/ff1-ult.bin tools/mkrom.py
	@mkdir -p rom
	python3 -I tools/mkrom.py $< "$(ROM)" "$@" "rom/Final Fantasy - Ultimate.bps"

clean:
	rm -rf build rom/Final\ Fantasy\ -\ Ultimate.*

.PHONY: all clean
