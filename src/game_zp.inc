; The game's variables, from the kit's ROOMZP. They fill it: 85 bytes.
; Four more sit in the kit's multiply pointers, which nothing else uses in a
; cartridge with KIT_NO_MULTIPLY: the game's scratch is their first bytes
; (game.inc), and these are their second. And one is the kit's cursor row: this
; cartridge shows no cursor.
ending  = pSL+1                 ; 0-7: stat n/2 ran out (even) or over (odd). 8-11: a story ending
tale    = pDL+1                 ; the byte this run was started from: the frame count when fire was pressed
stakes  = pDH+1                 ; what the last draws add to every effect: 1, or 2 with the left difficulty at A
ansh    = pSH+1                 ; the run's answers, for its report: a 1, then a bit each, 0 left and 1 right.
ansl    = cur                   ;   The last is the lowest bit. There is room for 15 (tools/deck.py checks)

; The colour of every row of the screen, by zone. The kernel reads it.
;   0-24  the picture's 25 rows, bottom row first
;   25-28 the four stats' bands: icon, name and bar
;   29    the question
;   30    the left answer        31  the right answer
zc      ds 32
Z_PIC   = 0
Z_BAND  = 25
Z_TEXT  = 29
Z_ANSL  = 30
Z_ANSR  = 31

state   ds 1                    ; 0 choosing a deck, 1 a card, 2 an ending
page    ds 1                    ; the carousel's page: 0 the title, then the decks
islice  ds 1                    ; the info slice of the deck on show
; The deck's header, copied from its info slice: see tools/deck.py.
dh      ds 13
DH_CARDS = dh+0                 ; the first card slice
DH_PICS  = dh+1                 ; the first picture slice
DH_CTEXT = dh+2                 ; colours: the question
DH_CPICK = dh+3                 ;   the chosen answer
DH_CIDLE = dh+4                 ;   the answers before one is chosen
DH_CDIM  = dh+5                 ;   the answer not chosen
DH_HUES  = dh+6                 ; the four stats' hues
DH_COVER = dh+10                ; the cover picture
DH_NCARDS = dh+11               ; how many cards
DH_FINALE = dh+12               ; the card after the last draw
left    ds 1                    ; draws from the pool still to come before the finale
stats   ds 4                    ; 0 to 20. At either end the run is over. Straight after `left`: read together
card    ds 1                    ; the card on show
ansend  = card                  ; at an ending, ansl: the kit sets cur when a room starts
; The card's first eight bytes.
hdr     ds 8
H_PIC   = hdr+0
H_FX    = hdr+1                 ; left: stats 1,2 then 3,4; right the same. A signed nibble each
H_NEXT  = hdr+5                 ; left, right: the next card, $E0 to draw one, $F0-$F3 a story ending
H_SETS  = hdr+7                 ; the flag each answer sets: left in the high nibble. 15: none
sel     ds 1                    ; the answer chosen: 0 none yet, 1 left, 2 right
blk     ds 3                    ; the 5 lines of words on show: address, slice
; Drawing is done a piece at a time, when a frame has time for a piece.
dlab    ds 1                    ; bit n: stat n's icon and name are to draw
dbar    ds 1                    ; bit n: stat n's bar is to draw. Bit 4: the marks
dpic    ds 1                    ; the picture: 13 not begun, 12-1 columns left and its colours, 0 done
dtxt    ds 1                    ; the next half line of words, 0-9. 10: done
curpic  ds 1                    ; the picture in the RAM, $FF for none
sptr    ds 2                    ; what the fixed slice's copies read
dslice  ds 1                    ; and the slice they read it from
sfx     ds 1                    ; the sound being played: its next step in SfxTab. 0: none
sfxt    ds 1                    ; frames left of the step
; The story so far.
seen    ds 4                    ; a bit a card: it has been shown this run
flags   ds 1                    ; the deck's 8 flags
lfsr    ds 1                    ; the tale, and every answer so far, stirred into a byte. It picks the next card
; Drawing a card from the pool takes two passes over the deck, a card a piece.
dq      ds 1                    ; 0 not drawing, 1 counting the cards that can be shown, 2 finding the one picked
dc      ds 1                    ; the card the pass has reached
de      ds 1                    ; pass 1: how many can be shown. Pass 2: how many to pass over
