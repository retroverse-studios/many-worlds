; game.inc: SwipeVerse 2600, the whole game. The kit's room 0.
;
; Three states. Choosing: a carousel of pages, the title and then a cover
; for each deck; left and right turn it, fire plays the deck on show.
; A card: a picture, a question and two answers; left or right picks one,
; fire commits it, and its effects move the four stats. An ending: a stat
; reached either end of its bar, or the story got to one of its own.
;
; The screen is the kit's picture, 96 dots by 80 rows:
;   rows  0-4   a line of words: a deck's title, or the four stats' names
;         6-8   four bars, 20 dots each     9  marks: which stats an answer moves
;        11-46  the picture, 36 rows
;        48-64  the question, three lines
;        67-71  the left answer            73-77  the right answer
;
; Nothing is drawn all at once. Each kind of drawing has a count of what is
; left (dbar, dpic, dtxt), and SvWork does one piece at a time while the
; frame has time. Words and the picture are black until whole.
;
; Where a deck's data is, and its layout: tools/deck.py.

ST_BROWSE = 0
ST_CARD   = 1
ST_END    = 2

STAT_MAX  = 20
I_START   = 9                   ; in a deck's info slice: the stats at the start
I_TITLE   = 16                  ;   the title line
I_NAMES   = 40                  ;   the stat names line
I_BLURB   = 64                  ;   the cover's five lines
I_ENDS    = 184                 ;   twelve endings of five lines
I_ENDPIC  = 1624                ;   each ending's picture
BLOCK     = 120                 ; five lines of 24
PIC_SIZE  = 468                 ; a picture: 12 columns of 36, then 36 colours

Y_BAR     = 79 - 6              ; the kernel's index of the bars' top row
Y_MARK    = 79 - 9              ; and of the marks

BAR_TICKS = 18                  ; timer ticks a bar, or the marks, may take: measured at 15.1
PIC_TICKS = 20                  ; a column of the picture: measured at 17.3

; ---------------------------------------------------------------- start
        SUBROUTINE
SvInit  lda #0
        sta page
; EnterBrowse: show the carousel's page.
EnterBrowse
        lda #ST_BROWSE
        sta state
        sta sel
        sta dbar
        sta zc+Z_BARS           ; no bars on a cover
        ldx page
        lda PageSlice,x
        sta islice
        sta dslice
        sta blk+2
        lda #0
        sta sptr
        lda #$F0
        sta sptr+1
        sta blk+1
        lda #I_BLURB
        sta blk
        lda #dh
        ldy #8
        jsr CopyTo              ; the deck's header
        lda #$FF
        sta curpic              ; another deck: another set of pictures
        lda DH_COVER
        jsr LoadPic
        lda #0
; NewWords: draw the words again from half line A: 0 for all six lines, 2
; to keep the top line. Black until they are whole.
NewWords
        sta dtxt
        tax
        lda #0
        sta zc+Z_TEXT
        sta zc+Z_ANSL
        sta zc+Z_ANSR
        cpx #0
        bne .keep
        sta zc+Z_NAMES
.keep   rts

; CopyTo: Y+1 bytes from sptr in dslice to zero page at A.
CopyTo  sta wp
        lda #0
        sta wp+1
        jmp SvCopy

; LoadPic: picture A of the deck. Nothing to do if it is the one on show.
        SUBROUTINE
LoadPic cmp curpic
        beq .same
        sta curpic
        lda #0
        ldx #PIC_H-1
.b      sta zc+Z_PIC,x          ; black until it is whole
        dex
        bpl .b
        lda #13
        sta dpic
.same   rts

; StartDeck: a new run of the deck on show.
        SUBROUTINE
StartDeck
        lda islice
        sta dslice
        lda #I_START
        sta sptr
        lda #$F0
        sta sptr+1
        lda #stats
        ldy #3
        jsr CopyTo
        lda #$FF
        sta curpic
        lda #0
        sta card
        lda #SFX_GO
        jsr Play
        lda #0                  ; the stat names too
; EnterCard: show the card. A = the first half line to draw.
EnterCard
        pha
        lda #ST_CARD
        sta state
        lda #0
        sta sel
        lda card                ; sixteen cards to a slice, 128 bytes each
        lsr
        lsr
        lsr
        lsr
        clc
        adc DH_CARDS
        sta dslice
        sta blk+2
        lda card
        and #$0F
        lsr
        ora #$F0
        sta sptr+1
        sta blk+1
        lda #0
        ror                     ; 0 or $80
        sta sptr
        ora #8                  ; its words are 8 bytes in
        sta blk
        lda #hdr
        ldy #6
        jsr CopyTo
        lda H_PIC
        jsr LoadPic
        lda #$1F                ; all four bars, and no marks
        sta dbar
        pla
        jmp NewWords

; ---------------------------------------------------------------- the frame
; Called twice a frame by the kit, with A = 0 when the controls are new.
        SUBROUTINE
SvWork  cmp #0
        bne Units
        jsr Sound
        jsr Input
Units   lda dbar
        beq .pic
        TIME_LEFT BAR_TICKS
        bcc .out
        jsr BarUnit
        jmp Units
.pic    lda dpic
        beq .txt
        TIME_LEFT PIC_TICKS
        bcc .out
        jsr PicUnit
        jmp Units
.txt    lda dtxt
        cmp #12
        bcs .out
        TIME_LEFT TEXT_TICKS+3
        bcc .out
        jsr TextUnit
        jmp Units
.out    rts

; ---------------------------------------------------------------- the controls
        SUBROUTINE
Input   lda btnNew
        and #$02                ; SELECT: back to choosing a deck
        beq .nosel
        jmp EnterBrowse
.nosel  lda state
        beq Browse
        lda btnNew
        lsr                     ; RESET: the deck again from its first card
        bcc .norst
.again  jmp StartDeck
.norst  lda dtxt                ; nothing more until the card is all there
        cmp #12
        bcc .out
        lda dpic
        bne .out
        lda state
        cmp #ST_END
        beq .end
        lda joyNew
        asl                     ; right into carry, left into bit 7
        bcs .right
        bmi .left
        lda btnNew
        bpl .out
        lda sel                 ; fire commits an answer, once one is chosen
        beq .out
        jmp Commit
.left   lda #1
        bne .pick
.right  lda #2
.pick   sta sel
        lda dbar
        ora #$10                ; the marks under the bars
        sta dbar
        lda #SFX_TICK
        jsr Play
        jmp Recolour
.end    lda btnNew
        bmi .again
.out    rts

        SUBROUTINE
Browse  lda btnNew
        lsr                     ; RESET: back to the title
        bcc .norst
        ldx #0
        beq .set
.norst  lda joyNew
        asl
        bcs .next
        bmi .prev
        lda btnNew
        bpl .out
        lda page                ; fire on the title turns to the first deck
        beq .next
        jmp StartDeck
.next   ldx page
        inx
        cpx #NPAGES
        bcc .set
        ldx #0
        beq .set
.prev   ldx page
        dex
        bpl .set
        ldx #NPAGES-1
.set    stx page
        lda #SFX_TICK
        jsr Play
        jmp EnterBrowse
.out    rts

; ---------------------------------------------------------------- an answer
; GetFx: the chosen answer's effect on stat X, -6 to 6, in A. X is kept.
        SUBROUTINE
GetFx   lda sel
        and #2                  ; left 0, right 2
        sta t0
        txa
        lsr                     ; stats 0,1 in one byte, 2,3 in the next; carry: the low nibble
        ora t0
        tay
        lda H_FX,y
        bcs .low
        lsr
        lsr
        lsr
        lsr
.low    and #$0F
        cmp #8
        bcc .pos
        ora #$F0
.pos    rts

; Commit: the chosen answer's effects, then whatever follows.
        SUBROUTINE
Commit  ldx #3
.s      jsr GetFx
        clc
        adc stats,x
        bpl .nn
        lda #0
.nn     cmp #STAT_MAX+1
        bcc .ok
        lda #STAT_MAX
.ok     sta stats,x
        dex
        bpl .s
        ldx #0                  ; a stat at either end is the end
.d      lda stats,x
        beq .low
        cmp #STAT_MAX
        beq .high
        inx
        cpx #4
        bne .d
        ldy sel
        lda H_NEXT-1,y
        cmp #$F0
        bcs .story
        sta card
        lda #SFX_LEFT
        cpy #1
        beq .snd
        lda #SFX_RIGHT
.snd    jsr Play
        lda #2
        jmp EnterCard
.story  and #3
        ora #8
        bne EnterEnd
.high   txa
        asl
        ora #1
        bne EnterEnd
.low    txa
        asl
; EnterEnd: ending A.
EnterEnd
        sta ending
        tax
        lda #ST_END
        sta state
        lda EndLo,x
        sta blk
        lda EndHi,x
        sta blk+1
        lda islice
        sta blk+2
        sta dslice
        txa                     ; the ending's picture
        clc
        adc #<($F000 + I_ENDPIC)
        sta sptr
        lda #>($F000 + I_ENDPIC)
        sta sptr+1
        lda #pSL                ; one byte, into the kit's scratch
        ldy #0
        jsr CopyTo
        lda pSL
        jsr LoadPic
        lda #0
        sta sel
        lda #$1F
        sta dbar
        lda #SFX_DOOM
        ldx ending
        cpx #8
        bcc .snd2
        lda #SFX_WIN
.snd2   jsr Play
        lda #2
        jmp NewWords

; ---------------------------------------------------------------- drawing, a piece at a time
; TextUnit: half a line of words, 12 characters.
        SUBROUTINE
TextUnit
        lda dtxt
        lsr                     ; the line, 0-5. Carry: its right half
        tax
        lda #0
        bcc .l
        lda #12
.l      sta tcol
        cpx #0
        bne .blk
        lda #I_TITLE            ; the top line: a title when choosing, else the stats' names
        ldy state
        beq .t
        lda #I_NAMES
.t      sta tptr
        lda #$F0
        sta tptr+1
        lda islice
        bne .go                 ; a slice is never 0 here: 0 is the game's
.blk    lda blk
        clc
        adc LineOff-1,x
        sta tptr
        lda blk+1
        adc #0
        sta tptr+1
        lda blk+2
.go     sta dslice
        lda tptr
        clc
        adc tcol
        sta tptr
        bcc .n
        inc tptr+1
.n      lda LineRow,x
        sta trow
        lda #12
        sta tlen
        jsr SvStr
        inc dtxt
        lda dtxt
        cmp #12
        bne .out
; Recolour: every zone of words its colour, the chosen answer its own.
Recolour
        lda DH_CNAMES
        sta zc+Z_NAMES
        lda DH_CTEXT
        sta zc+Z_TEXT
        lda #0
        ldx state
        beq .nb
        lda DH_CBARS
.nb     sta zc+Z_BARS
        lda DH_CIDLE
        tay
        ldx sel
        beq .set
        lda DH_CPICK            ; left chosen
        ldy DH_CDIM
        dex
        beq .set
        lda DH_CDIM             ; right chosen
        ldy DH_CPICK
.set    sta zc+Z_ANSL
        sty zc+Z_ANSR
.out    rts

LineOff .byte 0, 24, 48, 72, 96 ; lines 1-5 within the five
LineRow .byte 0, 48, 54, 60, 67, 73

; PicUnit: the next column of the picture, or at the last its colours.
        SUBROUTINE
PicUnit lda curpic              ; four pictures to a slice
        lsr
        lsr
        clc
        adc DH_PICS
        sta dslice
        ldx dpic
        cpx #13
        bne .col
        lda curpic
        and #3
        tay
        lda PicLo,y
        sta sptr
        lda PicHi,y
        sta sptr+1
.col    dex
        stx dpic
        beq .cols
        txa                     ; 12 to 1 left: column 0 to 11
        eor #$FF
        sec
        adc #12
        tax
        jsr SvCol
        lda sptr
        clc
        adc #PIC_H
        sta sptr
        bcc .r
        inc sptr+1
.r      rts
.cols   lda #zc+Z_PIC           ; after the twelfth column come the colours
        ldy #PIC_H-1
        jmp CopyTo

PicLo   .byte <$F000, <($F000+PIC_SIZE), <($F000+2*PIC_SIZE), <($F000+3*PIC_SIZE)
PicHi   .byte >$F000, >($F000+PIC_SIZE), >($F000+2*PIC_SIZE), >($F000+3*PIC_SIZE)

; BarUnit: one stat's bar, or the marks. A bar is 20 dots in a cell of 24:
; three rows, the middle one with a dotted track for the part not filled.
bv      = mb                    ; the kit's scratch, free outside a multiply
bf      = pSL
bc      = pSH
bi      = pDL
        SUBROUTINE
BarUnit ldx #0                  ; the lowest bit set
        lda dbar
.f      lsr
        bcs .got
        inx
        bne .f
.got    lda dbar
        and ClrBit,x
        sta dbar
        cpx #4
        beq Marks
        lda stats,x
        sta bv
        txa
        asl
        adc Zero3,x             ; carry is clear: 3 x stat
        sta bc
        lda #0
        sta bi
.b      lda bv                  ; this byte's dots: 0 to 8 of what is left
        cmp #8
        bcc .lt
        lda #8
.lt     tax
        lda Fill,x
        sta bf
        lda bv
        sec
        sbc #8
        bcs .ok
        lda #0
.ok     sta bv
        lda bf
        ldx bc
        ldy #Y_BAR
        jsr SvPut
        lda bf
        ldx bc
        ldy #Y_BAR-2
        jsr SvPut
        ldx bi
        lda Track,x
        ora bf
        ldx bc
        ldy #Y_BAR-1
        jsr SvPut
        inc bc
        inc bi
        lda bi
        cmp #3
        bne .b
        rts

; Marks: under each stat the chosen answer moves, a dash; a long one for 3
; or more. Which way it moves is not shown.
        SUBROUTINE
Marks   ldx #3
.s      stx bi
        lda #0
        sta bf
        sta bv
        lda sel
        beq .put
        jsr GetFx
        cmp #$80
        bcc .pos
        eor #$FF
        adc #0                  ; carry is set: the size of a loss
.pos    cmp #0
        beq .put
        ldy #$F0                ; a short dash: dots 8-11 of the cell
        sty bv
        cmp #3
        bcc .put
        ldy #$FF                ; a long one: dots 4-15
        sty bv
        ldy #$0F
        sty bf
.put    lda bi
        asl
        adc bi
        sta bc
        tax
        lda bf
        ldy #Y_MARK
        jsr SvPut
        ldx bc
        inx
        lda bv
        ldy #Y_MARK
        jsr SvPut
        ldx bi
        dex
        bpl .s
        rts

Zero3   .byte 0, 1, 2, 3
ClrBit  .byte $FE, $FD, $FB, $F7, $EF
Fill    .byte $00, $80, $C0, $E0, $F0, $F8, $FC, $FE, $FF
Track   .byte $AA, $AA, $A0

; The twelve endings' words in the info slice.
EndLo
.e      SET 0
        REPEAT 12
        .byte <($F000 + I_ENDS + .e * BLOCK)
.e      SET .e + 1
        REPEND
EndHi
.e      SET 0
        REPEAT 12
        .byte >($F000 + I_ENDS + .e * BLOCK)
.e      SET .e + 1
        REPEND

; ---------------------------------------------------------------- sound
; One voice. A sound is a list of steps: tone, pitch, frames. 0 frames ends it.
        SUBROUTINE
Play    sta sfx
        lda #0
        sta sfxt
        rts

        SUBROUTINE
Sound   lda sfxt
        beq .next
        dec sfxt
        rts
.next   ldx sfx
        beq .out
        lda SfxTab+2,x
        beq .stop
        sta sfxt
        lda SfxTab,x
        sta AUDC0
        lda SfxTab+1,x
        sta AUDF0
        lda #6
        sta AUDV0
        inx
        inx
        inx
        stx sfx
        rts
.stop   sta AUDV0
        sta sfx
.out    rts

SfxTab  .byte 0
SFX_TICK  = * - SfxTab
        .byte 4, 17, 2,   0, 0, 0
SFX_LEFT  = * - SfxTab          ; a commit to the left falls, to the right rises
        .byte 12, 14, 4,  12, 19, 6,   0, 0, 0
SFX_RIGHT = * - SfxTab
        .byte 12, 19, 4,  12, 14, 6,   0, 0, 0
SFX_GO    = * - SfxTab
        .byte 4, 29, 5,   4, 23, 5,   4, 19, 8,   0, 0, 0
SFX_DOOM  = * - SfxTab
        .byte 7, 14, 8,   7, 19, 8,   7, 25, 10,  7, 31, 24,  0, 0, 0
SFX_WIN   = * - SfxTab
        .byte 4, 29, 6,   4, 23, 6,   4, 19, 6,   4, 14, 18,  0, 0, 0

        include "deck_dir.inc"
