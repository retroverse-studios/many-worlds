; The game's variables, from the kit's ROOMZP.

; The colour of every row of the screen, by zone. The kernel reads it.
;   0-35  the picture's 36 rows, bottom row first
;   36    the top line: stat names, or a deck's title
;   37    the four bars and the marks under them
;   38    the question
;   39    the left answer        40  the right answer
zc      ds 41
Z_PIC   = 0
Z_NAMES = 36
Z_BARS  = 37
Z_TEXT  = 38
Z_ANSL  = 39
Z_ANSR  = 40

state   ds 1                    ; 0 choosing a deck, 1 a card, 2 an ending
page    ds 1                    ; the carousel's page: 0 the title, then the decks
islice  ds 1                    ; the info slice of the deck on show
; The deck's header, copied from its info slice: see tools/deck.py.
dh      ds 9
DH_CARDS = dh+0                 ; the first card slice
DH_PICS  = dh+1                 ; the first picture slice
DH_CNAMES = dh+2                ; colours: stat names
DH_CBARS = dh+3                 ;   the bars
DH_CTEXT = dh+4                 ;   the question
DH_CPICK = dh+5                 ;   the chosen answer
DH_CIDLE = dh+6                 ;   the answers before one is chosen
DH_CDIM  = dh+7                 ;   the answer not chosen
DH_COVER = dh+8                 ; the cover picture
stats   ds 4                    ; 0 to 20. At either end the run is over
card    ds 1                    ; the card on show
; The card's first seven bytes.
hdr     ds 7
H_PIC   = hdr+0
H_FX    = hdr+1                 ; left: stats 1,2 then 3,4; right the same. A signed nibble each
H_NEXT  = hdr+5                 ; left, right: the next card, or $F0-$F3 for a story ending
sel     ds 1                    ; the answer chosen: 0 none yet, 1 left, 2 right
ending  ds 1                    ; 0-7: stat n/2 ran out (even) or over (odd). 8-11: a story ending
blk     ds 3                    ; the 5 lines of words on show: address, slice
; Drawing is done a piece at a time, when a frame has time for a piece.
dbar    ds 1                    ; bit n: stat n's bar is to draw. Bit 4: the marks
dpic    ds 1                    ; the picture: 13 not begun, 12-1 columns left and its colours, 0 done
dtxt    ds 1                    ; the next half line of words, 0-11. 12: done
curpic  ds 1                    ; the picture in the RAM, $FF for none
sptr    ds 2                    ; what the fixed slice's copies read
dslice  ds 1                    ; and the slice they read it from
sfx     ds 1                    ; the sound being played: its next step in SfxTab. 0: none
sfxt    ds 1                    ; frames left of the step
