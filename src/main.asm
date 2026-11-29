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
SL_SQUARES      = 1             ; the kit's multiply tables. The game does not multiply; the kit needs the slice
SL_DATA         = 2             ; the kit's help pages. The game has none; the kit needs the labels
SL_DECKS        = 3             ; the decks start here: tools/deck.py's FIRST_SLICE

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

        org SL_SQUARES * $800
        rorg $F000
        include "squares.inc"   ; 2K exactly

        org SL_DATA * $800
        rorg $F000
HelpLo                          ; the kit's HelpStep reads these. Nothing calls it here
HelpHi  .byte 0

        org SL_DECKS * $800
        rorg $F000
        incbin "decks.bin"

; The empty slices, up to the fixed one.
        org (SL_DECKS + SV_DECK_SLICES) * $800
        rorg $F000
        ds (SLICES - 1 - SL_DECKS - SV_DECK_SLICES) * $800, $FF

        include "kit_fixed.inc"
