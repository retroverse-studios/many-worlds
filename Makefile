# Many Worlds. `make` builds the cartridge; `make test` runs every check
# that needs no person; `make release` copies the ROM to downloads/ for the
# web player. The framework is the lab kit, copied into kit/: see kit/KIT.md.

NAME     := many-worlds
KIT      := kit
ROM      := build/$(NAME).bin
GEN      := build/gen
DASM_INC := $(shell dirname $$(dirname $$(readlink -f $$(which dasm))))/machines/atari2600
PY       := python3
SRC      := $(wildcard src/*.asm src/*.inc $(KIT)/src/*.inc)
DECKS    := $(wildcard decks/*/deck.toml decks/*/art/*.png title/*)
TABLES   := $(GEN)/font.inc

all: $(ROM)

# The kit's tables.
# The font is the kit's with a wide M and W: tools/font.py.
$(GEN)/font.inc: tools/font.py $(KIT)/tools/make_font.py
	@mkdir -p $(GEN)
	$(PY) tools/font.py $@

# The decks: every decks/*/deck.toml and its pictures, packed into slices.
$(GEN)/decks.bin: $(DECKS) tools/deck.py tools/art.py tools/palette.py tools/font.py tools/icons.py
	@mkdir -p $(GEN)
	$(PY) tools/deck.py build $(GEN)

# The code for a phone: the empty code, its sums, and where its squares are.
$(GEN)/qr_base.inc: tools/qr.py tools/report.py
	@mkdir -p $(GEN)
	$(PY) tools/qr.py tables $(GEN)

# The ROM must be exactly 128K: 64 slices of 2K.
$(ROM): $(SRC) $(TABLES) $(GEN)/decks.bin $(GEN)/qr_base.inc
	dasm src/main.asm -Isrc -I$(KIT)/src -I$(GEN) -I$(DASM_INC) -f3 -v0 -o$@ -lbuild/$(NAME).lst -sbuild/$(NAME).sym
	@size=$$(wc -c < $@); if [ $$size -ne 131072 ]; then echo "FAIL: ROM is $$size bytes, not 131072"; exit 1; fi

# Every check. The first is that kit/ is as it was copied.
test: $(ROM)
	$(PY) $(KIT)/tools/vendor.py --check .
	$(PY) tools/art.py check title/logo.png decks/*/art/*.png
	$(PY) tests/test_game.py
	$(PY) tools/sim.py

# The scanline picture against the solid one, on an emulator's screen. Needs Node.
test-display: $(ROM)
	$(PY) tests/test_display.py

# The cartridge's own pictures, drawn again from tools/paint.py.
art:
	$(PY) tools/paint.py build/art-sheet.png

# Screenshots for the page, as the eye sees them: two frames laid over each other.
shots: $(ROM)
	$(PY) tools/shots.py

# The box front and the landing page's copies of the paintings.
box:
	$(PY) tools/box.py

# Box, labels, posters, manual and hint book, to print. Run it after a deck or the manual changes.
extras:
	$(PY) tools/extras.py

# The decks must be the edition the report page knows them by: tools/report.py.
release: $(ROM)
	$(PY) tools/report.py check
	@mkdir -p downloads
	cp $(ROM) downloads/$(NAME).bin

# Frame by frame in the 6507 model, with the longest time of each piece of work:
#   make run ARGS="--frames 600 right@30 fire@60 left@120 fire@150"
WATCH := DrawUnit@0,LabUnit@0,BarUnit@0,PicUnit@0,TextUnit@0,Input@0,Bands@0,Sound@0,SvCol,SvCopy,SvStr,SvPut,DrawStr
run: $(ROM)
	$(PY) $(KIT)/tools/run_rom.py $(ROM) build/$(NAME).sym --watch $(WATCH) $(ARGS)

.PHONY: all test test-display art shots box extras release run
.DELETE_ON_ERROR:
