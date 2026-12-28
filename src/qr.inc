; qr.inc: a run's report as a QR code, for a phone to take to the web page. The
; kit's room 1, with the squares' places in the slice after its own. It is
; HEXON's, which is ARCANON's and ASTRON's, with another message.
;
; tools/qr.py is the same thing in Python, and says how a code is made. The
; code of an empty message is copied to a bank of the cartridge's RAM. Then the
; message goes in, a byte at a time: each 1 in it turns one square over, and
; the block's correction bytes, in qec, take the byte in as well. So the code
; can be seen to settle.
;
; The message is the report's letters: tools/report.py. The ending waits
; underneath: qr_zp.inc says which of the game's variables this room uses.
;
; The squares are playfield, 4 dots wide and QR_LINES high, solid and dark on
; light, because a phone has to read them. The kernel runs from the RAM, beside
; the squares it reads: with them in the window no slice can be. It is taller
; than the kit's picture, so this room ends its picture-off work early.

QR_LINES = 5                    ; a square's height
QR_QUIET = 14                   ; light lines above and below
QR_EARLY = 8                    ; the picture starts this many turns of the timer early,
QR_OS    = 44                   ; and this is what is left for the work under it
QR_LIGHT = $0E
QR_DARK  = 0

QR_CHUNK = 32
QS_BASE  = 0                    ; copy the empty code,
QS_KERN  = 1                    ; and the kernel
QS_PACK  = 2                    ; the report's six bytes,
QS_LETTER = 3                   ; as eight letters
QS_CODE  = 4                    ; the bytes, one at a time
QS_DONE  = 5
        org SL_QR * $800
        rorg $F000

        SUBROUTINE
QrInit  lda #0
        sta AUDV0               ; the ending's sound stops here, if it was still going
        sta AUDV1
        sta qstep
        sta qi
        sta qready
        rts

        SUBROUTINE
QrWork  tax
        beq .first
        lda nextroom            ; on the way out: the variables are another room's
        bpl .out
        ldx #0
        lda qstep               ; the code is there from half way through a frame, never sooner
        cmp #QS_CODE
        bcc .m
        lda #1
        sta qready
        bne .m
.first  jsr QrInput
        lda nextroom
        bpl .out
        ldx qready
        beq .m
        ldx #QR_EARLY+4
.m      stx qmargin
.units  ldy qstep
        cpy #QS_DONE
        bcs .end
        lda INTIM
        bmi .end
        sec
        sbc qmargin
        bcc .end
        cmp QrNeed,y
        bcc .end
        jsr .do
        jmp .units
.end    lda qmargin             ; the first part, with a code on show: wait for the
        beq .out                ; same moment every frame, and stop the clock early
.w      lda INTIM
        cmp #QR_EARLY+2
        bne .w
        lda #1
        sta TIM64T
.out    rts
QrNeed  .byte 34, 34, 14, 14, 24           ; turns of the timer, for each qstep
.do     lda .hi,y
        pha
        lda .lo,y
        pha
        rts
.lo     .byte <(QrCopy-1), <(QrCopy-1), <(QrPack-1), <(QrLetter-1), <(QrByte-1)
.hi     .byte >(QrCopy-1), >(QrCopy-1), >(QrPack-1), >(QrLetter-1), >(QrByte-1)

; Fire, or the stick: back to the ending. RESET: the same tale again. SELECT:
; the worlds. SvInit reads `state` to see which.
        SUBROUTINE
QrInput lda btnNew
        ora joyNew
        beq .out
        lda btnNew
        lsr
        ldx #ST_CARD
        bcs .set
        lsr
        bcc .go
        ldx #ST_BROWSE
.set    stx state
.go     lda #0
        sta nextroom
.out    rts

; ---------------------------------------------------------------- the pieces
        SUBROUTINE
QrCopy  lda #0
        sta wp
        lda #>($F000+WOFF)      ; the kernel goes a page on
        clc
        adc qstep
        sta wp+1
        ldy qi
.c      lda qstep
        bne .k
        lda QrBase,y
        bcc .p
        bcs .p
.k      lda QrKern,y
.p      jsr QrPut
        iny
        ldx qstep
        tya
        cmp .len,x
        beq .next
        and #QR_CHUNK-1
        bne .c
        sty qi
        rts
.next   lda #0
        sta qi
        inc qstep
        rts
.len    .byte QR_N*6, QrKernEnd-QrKern

; The report's bytes, in the order tools/report.py gives them.
        SUBROUTINE
QrPack  inc qstep
        lda #EDITION
        sta qec
        ldx stakes              ; 1, or 2 at difficulty A
        dex
        txa
        ldx page                ; the title is page 0, so the first world is page 1
        dex
        beq .w
.sixteen
        clc
        adc #2                  ; the world is 16 a step, and the difficulty 8
        dex
        bne .sixteen
.w      asl
        asl
        asl
        sta qec+1
        lda tale
        sta qec+2
        lda ansh
        sta qec+3
        lda ansend
        sta qec+4
        lda #QR_CHECK
        ldx #4
.sum    clc
        adc qec,x
        dex
        bpl .sum
        sta qec+5
        lda #QR_VAR_HEAD << 4   ; the end of the letter before is in this byte already
        sta qv
        rts

; A letter: the next six bits. It lies across two bytes of the message.
        SUBROUTINE
QrLetter
        ldy #6
        lda #0
.b      asl qec+5
        rol qec+4
        rol qec+3
        rol qec+2
        rol qec+1
        rol qec
        rol
        dey
        bne .b
        tax
        lda QrSafe,x
        pha
        lsr
        lsr
        lsr
        lsr
        ldx qi
        ora qv,x
        sta qv,x
        pla
        asl
        asl
        asl
        asl
        sta qv+1,x              ; after the last, four noughts: no more
        inc qi
        cpx #7
        bne .out
        inc qstep
        lda #0
        sta qi
        sta qk
        sta qhalf
        ldx #QR_EC-1
.c      sta qec,x
        dex
        bpl .c
.out    rts

; Half of the work on one byte, qk of the message or of the correction: qhalf is
; 1 when the correction has it, and its squares are still to turn.
        SUBROUTINE
QrByte  dec qhalf
        beq .turn
        lda #1
        sta qhalf
        ldx qk
        cpx #QR_BLOCK
        bcc .data
        lda qec-QR_BLOCK,x
        sta qb
        rts
.data   lda QrData,x
        cpx #QR_VAR
        bcc .got
        cpx #QR_VAR+QR_VARS
        bcs .got
        lda qv-QR_VAR,x
.got    pha
        eor qec                 ; into the correction bytes: down one, and add the
        tax                     ; generator times what fell off
        lda QrLog,x
        sta bi
        stx bj
        ldx #0
.r      lda #0
        ldy bj
        beq .none
        lda QrGen,x
        clc
        adc bi
        adc #0                  ; less 255, if it is over
        tay
        lda QrExp,y
.none   cpx #QR_EC-1
        beq .top
        eor qec+1,x
        sta qec,x
        inx
        bne .r
.top    sta qec,x
        pla
        sta qb
        rts
.turn
        lda #SL_QRPATH
        sta dslice
        lda qk                  ; eight places a byte
        sta sptr
        lda #0
        asl sptr
        rol
        asl sptr
        rol
        asl sptr
        rol
        ora #>QrWhere
        sta sptr+1
        sta bj
        ldy #0
.b      asl qb
        bcc .no
        lda bj
        sta sptr+1
        jsr Peek
        sta bi
        lda sptr
        pha
        clc
        adc #<QrBit
        sta sptr
        lda bj
        adc #>(QrBit-QrWhere)
        sta sptr+1
        jsr Peek
        sta qmask
        pla
        sta sptr
        ldx bi
        sty bi
        jsr QrTurn
        ldy bi
.no     iny
        cpy #8
        bne .b
        inc qk
        lda qk
        cmp #QR_BYTES
        bcc .out
        inc qstep
.out    rts

; ---------------------------------------------------------------- the picture
        SUBROUTINE
QrKernel
        lda nextroom            ; on the way out, the variables are another room's
        bpl .none
        lda qready
        bne .q
.none   ldx #128                ; nothing yet: 128 dark lines, then the kit's two lines of text, empty
.d      sta WSYNC
        dex
        bne .d
        jmp HiTail
.q      jmp QrShow

; Copied to $F100 of the RAM and run there: nothing in it names a place of its own.
QrKern  lda #QR_DARK
        sta COLUPF
        ldx #QR_QUIET
        lda #QR_LIGHT
        sta WSYNC
        sta COLUBK
.above  sta WSYNC
        dex
        bne .above
        ldy #QR_N-1
.row    ldx #QR_LINES
.line   sta WSYNC
        lda $F000,y             ; 4
        sta PF0                 ; 7
        lda $F000+QR_N,y        ; 11
        sta PF1                 ; 14
        lda $F000+QR_N*2,y      ; 18
        sta PF2                 ; 21
        lda $F000+QR_N*3,y      ; 25
        nop
        nop                     ; 29
        sta PF0                 ; 32: after the left side's has gone by
        lda $F000+QR_N*4,y      ; 36
        bit bi                  ; 39
        sta PF1                 ; 42
        lda $F000+QR_N*5,y      ; 46
        nop
        nop                     ; 50
        sta PF2                 ; 53
        dex                     ; 55
        bne .line               ; 58
        dey
        bpl .row                ; 62
        sta WSYNC
        lda #0
        sta PF0
        sta PF1
        sta PF2
        ldx #QR_QUIET-1
.below  sta WSYNC
        dex
        bne .below
        sta WSYNC
        stx COLUBK
        lda #2
        sta VBLANK
        lda #QR_OS
        sta TIM64T
        jmp Overscan+9          ; the kit's work, with this timer in place of its own
QrKernEnd

        include "qr_base.inc"
        ALIGN 256
        include "qr_logs.inc"
        ECHO "slice 1, the code for a phone:", [$F800 - *]d, "bytes free"

        org SL_QRPATH * $800
        rorg $F000
        include "qr_path.inc"
HintText .byte "PUSH RIGHT FOR YOUR TALE"       ; the ending's last line, by turns with its own
