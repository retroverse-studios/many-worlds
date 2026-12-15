; Many Worlds, a SwipeVerse cartridge. A deck of dilemmas, two answers each, four stats to keep
; off both ends of their bars. One cartridge holds many decks.
;
; Built on the lab kit (kit/KIT.md): a 3E cartridge of 2K ROM slices with 1K
; of RAM for a picture of 96 by 80 dots. The game is the kit's room 0, in
; slice 0. The decks are data in the slices after the kit's own two, packed
; by tools/deck.py. docs/how-it-works.md has the whole design.

        processor 6502

SLICES          = 64            ; 128K. Each slice is 2K; the last is the kit's fixed slice
SL_MENU         = 0             ; room 0: here, the whole game
SL_DECKS        = 3             ; the decks start here: tools/deck.py's FIRST_SLICE. Slices 1 and 2 are empty

; What this cartridge takes from the kit, and what it leaves out (kit/KIT.md,
; "Scanlines, not flicker" and "Room for more rooms").
KIT_DISPLAY_SWITCH = 1          ; the picture solid or in scanlines: the variable `flicker`, set on the title
KIT_NO_MULTIPLY = 1             ; the game does not multiply,
KIT_NO_MULSA    = 1
KIT_NO_CELLS    = 1             ; shades no squares,
KIT_NO_DOTS     = 1             ; plots no dots: it draws words and whole bytes,
KIT_NO_HELP     = 1             ; and has no help pages

        include "kit_defs.inc"

        org ROOMZP
        include "game_zp.inc"
ZPEND
        IF ZPEND > $F4
            ECHO "the game's variables leave under 12 bytes for the stack"
            ERR
        ENDIF

        seg code

        org SL_MENU * $800
        rorg $F000
        include "game.inc"
        ECHO "slice 0, the game:", [$F800 - *]d, "bytes free"

; Slices 1 and 2 were the kit's multiply tables and help pages. They stay
; empty, so the decks are where they were.
        org $800
        rorg $F000
        ds (SL_DECKS - 1) * $800, $FF

        org SL_DECKS * $800
        rorg $F000
        incbin "decks.bin"

; The empty slices, up to the fixed one.
        org (SL_DECKS + SV_DECK_SLICES) * $800
        rorg $F000
        ds (SLICES - 1 - SL_DECKS - SV_DECK_SLICES) * $800, $FF

        include "kit_fixed.inc"
