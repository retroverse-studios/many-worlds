; game.inc: Many Worlds, the whole game. The kit's room 0.
;
; Three states. Choosing: a carousel of pages, the title and then a cover
; for each deck; left and right turn it, fire plays the deck on show. On
; the title, up or down changes the picture between scanlines and solid.
; A card: a picture, a question and two answers; left or right picks one,
; fire commits it, and its effects move the four stats. An ending: a stat
; reached either end of its bar, or the story got to one of its own.
;
; The screen is the kit's picture, 96 dots by 80 rows:
;   rows  0-23  the four stats, six rows each, each in its own colour:
;               an icon, a name and a bar of 60 dots, 3 a point
;        24-48  the picture, 25 rows
;        50-66  the question, three lines
;        68-72  the left answer            74-78  the right answer
;
; Nothing is drawn all at once. Each kind of drawing has a count of what is
; left (dlab, dbar, dpic, dtxt), and SvWork does one piece at a time while
; the frame has time. Words and the picture are black until whole.
;
; The story. A deck's first card opens every run. After that an answer
; either leads to a card it names, or draws one from the pool: of the cards
; not yet shown whose flag (if they need one) is as they need it, the one
; picked by `lfsr`, a byte that every answer so far has been stirred into.
; The byte starts as the run's `tale`, the frame count when fire was pressed.
; So each run is another tale; within one, the same answers tell the same
; story, and one different answer sends the rest another way. After `left` draws comes the finale.
; tools/deck.py has the same rules in Python (class Run), and the layout of
; a deck's data.

ST_BROWSE = 0
ST_CARD   = 1
ST_END    = 2

STAT_MAX  = 20
I_LENGTH  = 13                  ; in a deck's info slice: draws a run, then the four stats at the start
I_ICONS   = 18                  ;   four icons of five rows
I_NAMES   = 40                  ;   the stats' names, six cells each
I_BLURB   = 64                  ;   the cover's five lines
I_ENDS    = 184                 ;   twelve endings of five lines. The title has none: its five lines for the solid picture are here
I_ENDPIC  = 1624                ;   each ending's picture
I_CARDINFO = 1640               ;   a byte a card: bit 7 in the pool, 6 needs a flag, 5 set, 0-2 which
BLOCK     = 120                 ; five lines of 24
PIC_SIZE  = 325                 ; a picture: 12 columns of 25, then 25 colours
NEXT_DRAW = $E0                 ; an answer's "next card" when the pool chooses
TXT_DONE  = 10                  ; dtxt when all ten half lines are drawn
TXT_LAST  = 8                   ; and when all but the last line are
HINT_FRAMES = 150               ; how long an ending's last line stays before it changes
LATE      = 4                   ; with this many draws left or fewer, every effect is bigger by `stakes`

L_MID     = $0A                 ; a stat's band: as it stands
L_HOT     = $0E                 ;   the chosen answer moves it
L_DIM     = $04                 ;   the chosen answer leaves it alone
C_HINT    = $1C                 ; a cover's last line, what the stick and fire do: the colour of the title's (title/page.toml)
C_ALARM   = $0E                 ;   and white, on and off, when it is 3 from either end

DRAW_TICKS = 14                 ; timer ticks one card of a draw may take: measured at 11.5, when it finds its card
LAB_TICKS = 26                  ; a stat's icon and name: measured at 23.2
BAR_TICKS = 38                  ; a bar, or the marks: measured at 34.2
PIC_TICKS = 16                  ; a column of the picture: measured at 12.5

ibuf    = mb                    ; five bytes of the kit's scratch, mb to t0: an icon on its way to the picture
bv      = mb                    ; and single bytes of it, free outside a multiply
bf      = pSL
bc      = pSH
bi      = pDL
by      = pDH

; ---------------------------------------------------------------- start
        SUBROUTINE
; Everything is 0 at power on: the title, and the picture in scanlines, since
; solid is hard on the eyes on a console. The other times are on the way back
; from the code for a phone (qr.inc), with the picture cleared: `state` says to what.
SvInit  lda state
        beq EnterBrowse
        ldx #$0F
        stx dlab
        ldx #$1F
        stx dbar
        ldx #$FF
        stx curpic
        cmp #ST_END
        bne .again
        lda ansend
        sta ansl
        lda ending
        jsr EnterEnd
        lda #0                  ; it has had its sound
        sta sfx
        rts
.again  jmp StartDeck
; EnterBrowse: show the carousel's page. A deck's cover shows its four
; stats too, at the values a run starts with.
EnterBrowse
        lda #ST_BROWSE
        sta state
        sta sel
        sta dq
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
        ldx page
        bne .words
        ldx flicker             ; the title has its words twice: they say which picture is on
        beq .words
        lda #I_ENDS
.words  sta blk
        lda #dh
        ldy #12
        jsr CopyTo              ; the deck's header
        jsr GetStart
        lda #$FF
        sta curpic              ; another deck: another set of pictures
        lda DH_COVER
        jsr LoadPic
        ldx #0
        ldy #$10                ; the title has no stats to draw. The marks, to clear what a run left
        lda page
        beq .title
        ldx #$0F
        ldy #$1F
.title  stx dlab
        sty dbar
; NewWords: draw the five lines again. Black until they are whole.
NewWords
        lda #0
        sta dtxt
        sta zc+Z_TEXT
        sta zc+Z_ANSL
        sta zc+Z_ANSR
        rts

; GetStart: the draws a run has, and the four stats as a run starts.
GetStart
        lda islice
        sta dslice
        lda #I_LENGTH
        sta sptr
        lda #$F0
        sta sptr+1
        lda #left
        ldy #4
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

; NewTale: a run of the deck on show, from a byte no player can choose: the
; frame count, as fire is pressed. StartDeck: the same tale from its start.
        SUBROUTINE
NewTale lda frame
        sta tale
StartDeck
        lda SWCHB               ; the left difficulty switch, read once a run: bit 6 is 1 at A
        asl
        asl                     ; into carry
        lda #1
        adc #0
        sta stakes
        jsr GetStart
        lda #0
        sta card
        sta flags
        sta ansh
        ldx #1
        stx ansl
        ldx #3
.c      sta seen,x
        dex
        bpl .c
        lda tale
        sta lfsr
        lda #$FF
        sta curpic
        lda #$1F
        sta dbar
        lda #SFX_GO
        jsr Play
; EnterCard: show the card.
EnterCard
        lda #ST_CARD
        sta state
        lda #0
        sta sel
        sta dq
        lda card                ; it has been shown now
        lsr
        lsr
        lsr
        tay
        lda card
        and #7
        tax
        lda seen,y
        ora Bit,x
        sta seen,y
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
        ldy #7
        jsr CopyTo
        lda H_PIC
        jsr LoadPic
        lda dbar
        ora #$10                ; no marks yet
        sta dbar
        jmp NewWords

; ---------------------------------------------------------------- the frame
; Called twice a frame by the kit, with A = 0 when the controls are new.
        SUBROUTINE
SvWork  cmp #0
        bne .late
        jsr Sound
        jsr Input
        jsr Bands
        jmp Units
.late   jsr Display
Units   lda dq
        beq .lab
        TIME_LEFT DRAW_TICKS
        bcc .out
        jsr DrawUnit
        jmp Units
.lab    lda dlab
        beq .bar
        TIME_LEFT LAB_TICKS
        bcc .out
        jsr LabUnit
        jmp Units
.out    rts
.bar    lda dbar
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
        cmp #TXT_DONE
        bcs .out
        TIME_LEFT TEXT_TICKS+3
        bcc .out
        jsr TextUnit
        jmp Units

; ---------------------------------------------------------------- the controls
        SUBROUTINE
Input   lda btnNew
        and #$02                ; SELECT: back to choosing a deck
        beq .nosel
        jmp EnterBrowse
.nosel  lda state
        bne .run
        jmp Browse
.run
        lda btnNew
        lsr                     ; RESET: the same tale again from its first card
        bcc .norst
        jmp StartDeck
.norst  lda dq                  ; nothing more until the card is all there
        ora dpic
        bne .wait
        lda state
        cmp #ST_END
        beq .end
        lda dtxt
        cmp #TXT_DONE
        bcc .wait
        lda joyNew
        asl                     ; right into carry, left into bit 7
        bcs .right
        bmi .left
        lda btnNew
        bpl .wait
        lda sel                 ; fire commits an answer, once one is chosen
        beq .wait
        jmp Commit
.wait   rts
.left   lda #1
        bne .pick
.right  lda #2
.pick   sta sel
        lda dbar
        ora #$10                ; the marks under the names
        sta dbar
        lda #SFX_TICK
        jsr Play
        jmp Recolour
.end    lda dtxt                ; on an ending, all but its last line must be there
        cmp #TXT_LAST
        bcc .out
        lda joyNew              ; right: the code for a phone
        bmi .phone
        lda btnNew
        bpl .hint               ; fire: another tale
        jmp NewTale
.phone  lda #ROOM_QR
        sta nextroom
        rts
.hint   dec de                  ; the last line, by turns the ending's own and what right does
        bne .out
        lda #HINT_FRAMES
        sta de
        lda #TXT_LAST
        sta dtxt
        lda blk+2
        cmp islice
        bne EndWords
        lda #<(HintText-96)     ; where the ending's first line would be, if this were its fifth
        sta blk
        lda #>(HintText-96)
        sta blk+1
        lda #SL_QRPATH
        sta blk+2
.out    rts

; EndWords: where the ending's words are.
EndWords
        ldx ending
        lda EndLo,x
        sta blk
        lda EndHi,x
        sta blk+1
        lda islice
        sta blk+2
        rts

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
        jmp NewTale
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

; Display: on the title, up or down changes the picture: solid, which
; flickers, or scanlines. Called after the picture, not with the other
; controls before it: the kit has already put the players where this
; frame's picture wants them.
        SUBROUTINE
Display lda page
        ora state
        bne .out
        lda joyNew
        and #$30
        beq .out
        lda flicker
        eor #1
        sta flicker
        lda blk                 ; the title's other words
        eor #I_BLURB^I_ENDS
        sta blk
        lda #6                  ; draw the last two lines again, where they stand
        cmp dtxt
        bcs .tick               ; the words are still being drawn, and have not got that far
        sta dtxt
.tick
        lda #SFX_TICK
        jmp Play
.out    rts

; Bands: each stat's colour, every frame. Its own hue, brighter if the
; chosen answer moves it and dimmer if not, and flashing white in a run
; when it is within 3 of either end. The title has no stats: all black.
        SUBROUTINE
Bands   ldx #3
.s      lda #0
        ldy page
        beq .put
        ldy dlab
        bne .put                ; nor has a deck whose names are still being drawn
        ldy state
        beq .mid                ; a cover
        ldy stats,x
        cpy #4
        bcc .alarm
        cpy #STAT_MAX-3
        bcc .calm
.alarm  lda frame
        and #$10
        beq .calm
        lda #C_ALARM
        bne .put
.calm   lda sel
        beq .mid
        jsr GetFx
        cmp #0
        beq .dim
        lda #L_HOT
        bne .hue
.dim    lda #L_DIM
        bne .hue
.mid    lda #L_MID
.hue    ora DH_HUES,x
.put    sta zc+Z_BAND,x
        dex
        bpl .s
        rts

; ---------------------------------------------------------------- an answer
; GetFx: the chosen answer's effect on stat X in A, -6 to 6 in the deck and
; up to 2 bigger either way in a run's last draws. X is kept.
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
.pos    tay
        beq .as                 ; a stat the answer leaves alone stays alone
        ldy left
        cpy #LATE+1
        bcs .as
        cmp #$80
        bcs .neg
        adc stakes              ; carry is clear
        rts
.neg    sbc stakes              ; carry is set
.as     rts

; Commit: the chosen answer's effects, then whatever follows.
        SUBROUTINE
Commit  lda sel                 ; keep the answer: carry is set for right
        cmp #2
        rol ansl
        rol ansh
        ldx #3
.s      jsr GetFx
        cmp #0
        beq .same
        pha
        lda Bit,x               ; its bar is to draw again
        ora dbar
        sta dbar
        pla
        clc
        adc stats,x
        bpl .nn
        lda #0
.nn     cmp #STAT_MAX+1
        bcc .ok
        lda #STAT_MAX
.ok     sta stats,x
.same   dex
        bpl .s
        ldx #0                  ; a stat at either end is the end
.d      lda stats,x
        beq .low
        cmp #STAT_MAX
        beq .high
        inx
        cpx #4
        bne .d
        lda H_SETS              ; the flag the answer sets, if it sets one
        ldx sel
        dex
        bne .rs
        lsr
        lsr
        lsr
        lsr
.rs     and #$0F
        cmp #8
        bcs .nf
        tax
        lda flags
        ora Bit,x
        sta flags
.nf     lda lfsr                ; the answer is stirred in: add it, then one turn of an LFSR
        clc
        adc sel
        lsr
        bcc .nx
        eor #$B8
.nx     sta lfsr
        lda #SFX_LEFT
        ldy sel
        cpy #1
        beq .snd
        lda #SFX_RIGHT
.snd    jsr Play
        ldy sel
        lda H_NEXT-1,y
        cmp #$F0
        bcs .story
        cmp #NEXT_DRAW
        beq .draw
        sta card
        jmp GateCard
.draw   lda left
        beq Finale
        lda #1                  ; draw from the pool: count first. DrawUnit does it, a card a piece
        sta dq
        lda #0
        sta dc
        sta de
        rts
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
        lda ansl
        sta ansend
        lda #HINT_FRAMES
        sta de
        lda #ST_END
        sta state
        jsr EndWords
        sta dslice
        txa                     ; the ending's picture
        clc
        adc #<($F000 + I_ENDPIC)
        sta sptr
        lda #>($F000 + I_ENDPIC)
        sta sptr+1
        lda #t0
        ldy #0
        jsr CopyTo
        lda t0
        jsr LoadPic
        lda #0
        sta sel
        sta dq
        lda dbar
        ora #$10
        sta dbar
        lda #SFX_DOOM
        ldx ending
        cpx #8
        bcc .snd2
        lda #SFX_WIN
.snd2   jsr Play
        jmp NewWords

; Finale: the card after the last draw.
Finale  lda DH_FINALE
        sta card
; GateCard: show `card`, or if it needs a flag the run has not got, the
; first card after it that fits.
GateCard
        ldx card
        jsr GetInfo
        jsr Fits
        bcs .go
        inc card
        bne GateCard
.go     jmp EnterCard

; GetInfo: card X's byte of the deck's card table, in A.
        SUBROUTINE
GetInfo txa
        clc
        adc #<($F000 + I_CARDINFO)
        sta sptr
        lda #>($F000 + I_CARDINFO)
        sta sptr+1
        lda islice
        sta dslice
        lda #t0
        ldy #0
        jsr CopyTo
        lda t0
        rts

; Fits: A = a card's byte. Carry set if it needs no flag, or its flag is as it needs.
        SUBROUTINE
Fits    sta t0
        and #$40
        beq .yes
        lda t0
        and #7
        tax
        lda flags
        and Bit,x
        beq .clear
        lda t0                  ; the flag is set: is that what the card needs?
        and #$20
        beq .no
.yes    sec
        rts
.clear  lda t0
        and #$20
        beq .yes
.no     clc
        rts

; DrawUnit: one card of a draw from the pool. Pass 1 counts the cards that
; can be shown: in the pool, not yet seen, their flag as they need it. Then
; lfsr picks one of that many, and pass 2 finds it.
        SUBROUTINE
DrawUnit
        ldx dc
        cpx DH_NCARDS
        bcs .end
        inc dc
        stx bi
        txa
        lsr
        lsr
        lsr
        tay
        txa
        and #7
        tax
        lda seen,y
        and Bit,x
        bne .skip               ; shown already
        ldx bi
        jsr GetInfo
        bpl .skip               ; not in the pool
        jsr Fits
        bcc .skip
        lda dq
        cmp #2
        beq .find
        inc de
.skip   rts
.find   lda de
        beq .found
        dec de
        rts
.found  lda bi
        sta card
        dec left
        jmp EnterCard
.end    lda dq
        cmp #2
        beq .none
        lda de
        beq .none
        lda lfsr                ; lfsr mod the count
.m      cmp de
        bcc .k
        sbc de
        bcs .m
.k      sta de
        lda #2
        sta dq
        lda #0
        sta dc
        rts
.none   jmp Finale              ; nothing left that fits

; ---------------------------------------------------------------- drawing, a piece at a time
; TextUnit: half a line of words, 12 cells.
        SUBROUTINE
TextUnit
        lda dtxt
        lsr                     ; the line, 0-4. Carry: its right half
        tax
        lda #0
        bcc .l
        lda #12
.l      sta tcol
        clc
        adc LineOff,x
        clc
        adc blk
        sta tptr
        lda blk+1
        adc #0
        sta tptr+1
        lda blk+2
        sta dslice
        lda LineRow,x
        sta trow
        lda #12
        sta tlen
        jsr SvStr
        inc dtxt
        lda dtxt
        cmp #TXT_DONE
        bne .out
; Recolour: the words their colours, the chosen answer its own.
Recolour
        lda DH_CTEXT
        sta zc+Z_TEXT
        lda DH_CIDLE
        tay
        ldx sel
        bne .chosen
        ldx state
        bne .set
        ldy #C_HINT             ; a cover, or the title
        bne .set
.chosen lda DH_CPICK            ; left chosen
        ldy DH_CDIM
        dex
        beq .set
        lda DH_CDIM             ; right chosen
        ldy DH_CPICK
.set    sta zc+Z_ANSL
        sty zc+Z_ANSR
.out    rts

LineOff .byte 0, 24, 48, 72, 96
LineRow .byte 50, 56, 62, 68, 74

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

; LabUnit: one stat's icon, in the first 8 dots of its band, and its name
; after it.
        SUBROUTINE
LabUnit ldx #0                  ; the lowest bit set
        lda dlab
.f      lsr
        bcs .got
        inx
        bne .f
.got    lda dlab
        and ClrBit,x
        sta dlab
        stx bi
        lda islice
        sta dslice
        lda Times5,x
        clc
        adc #I_ICONS
        sta sptr
        lda #$F0
        sta sptr+1
        lda #ibuf
        ldy #4
        jsr CopyTo
        ldx bi
        lda BandY,x
        sta by
        lda #0
        sta bc
.r      ldx bc
        lda ibuf,x
        ldx #0
        ldy by
        jsr SvPut
        dec by
        inc bc
        lda bc
        cmp #5
        bne .r
        ldx bi
        lda Times6,x
        sta trow
        clc
        adc #I_NAMES
        sta tptr
        lda #$F0
        sta tptr+1
        lda #2
        sta tcol
        lda #6
        sta tlen
        jmp SvStr

; BarUnit: one stat's bar, or the marks. A bar is the right 64 dots of the
; band: a wall at each end, and between them 60 dots, 3 for each point.
; Three rows, the middle one with a dotted track for the part not filled.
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
        lda BandY,x
        sec
        sbc #1
        sta by                  ; the bar's top row
        lda stats,x
        sta bv
        asl
        adc bv
        adc #2                  ; the bar's first two dots are the wall and a gap
        sta bv
        lda #0
        sta bi
.b      lda bv                  ; this byte's dots: 0 to 8 of what is left
        cmp #8
        bcc .lt
        lda #8
.lt     tax
        lda Fill,x
        ldx bi
        bne .nz
        and #$3F                ; the gap after the wall
.nz     ora Wall,x
        sta bf
        lda bv
        sec
        sbc #8
        bcs .ok
        lda #0
.ok     sta bv
        lda bi
        clc
        adc #4
        sta bc
        tax
        lda bf
        ldy by
        jsr SvPut
        ldx bi
        lda bf
        ora Track,x
        ldx bc
        ldy by
        dey
        jsr SvPut
        lda bf
        ldx bc
        ldy by
        dey
        dey
        jsr SvPut
        inc bi
        lda bi
        cmp #8
        bne .b
        rts

; Marks: under the name of each stat the chosen answer moves, a dash: 8 dots
; for 1 or 2, 16 for 3 or 4, and 24, the whole name, for 5 or more. It is the
; size the move will be, late raise and all. Which way is not shown.
        SUBROUTINE
Marks   ldx #3
.s      stx bi
        lda #0
        sta bf
        sta bv
        sta bc
        lda sel
        beq .put
        jsr GetFx
        cmp #$80
        bcc .pos
        eor #$FF
        adc #0                  ; carry is set: the size of a loss
.pos    cmp #0
        beq .put
        ldy #$FF                ; a short dash: 8 dots
        sty bf
        cmp #3
        bcc .put
        sty bv                  ; a long one: 16
        cmp #5
        bcc .put
        sty bc                  ; the longest: 24
.put    ldx bi
        lda BandY,x
        sec
        sbc #5
        sta by
        tay
        lda bf
        ldx #1
        jsr SvPut
        lda bv
        ldx #2
        ldy by
        jsr SvPut
        lda bc
        ldx #3
        ldy by
        jsr SvPut
        ldx bi
        dex
        bpl .s
        rts

Bit     .byte $01, $02, $04, $08, $10, $20, $40, $80
ClrBit  .byte $FE, $FD, $FB, $F7, $EF
Times5  .byte 0, 5, 10, 15
Times6  .byte 0, 6, 12, 18
BandY   .byte 79, 73, 67, 61    ; the kernel's index of each band's top row
Fill    .byte $00, $80, $C0, $E0, $F0, $F8, $FC, $FE, $FF
Wall    .byte $80, 0, 0, 0, 0, 0, 0, $01
Track   .byte $2A, $AA, $AA, $AA, $AA, $AA, $AA, $A8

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
