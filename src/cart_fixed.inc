; This cartridge's own routines in the fixed slice: what must run while the
; cartridge's RAM, or a deck's slice, is in the window instead of the game.
;
;   SvKernel  the picture, with a colour for every row
;   SvCol     a column of a picture, from a deck's slice to the RAM
;   SvCopy    bytes from a deck's slice to zero page
;   SvStr     words from a deck's slice to the picture
;   SvPut     one byte to the picture

PIC_Y0  = 31                    ; the kernel's index of the picture's bottom row, row 48
PIC_H   = 25

; The zone of each row, by the kernel's index: 79 - row. First in the file,
; where the 80 bytes sit inside one page; the check below says if they stop.
; Rows 0-23 the four stats' bands, six rows each; 24-48 the picture; 49-67
; the question; 68-73 the left answer; 74-79 the right.
ZoneOf  ds 6, Z_ANSR
        ds 6, Z_ANSL
        ds 19, Z_TEXT
.z      SET 0
        REPEAT PIC_H
        .byte .z
.z      SET .z + 1
        REPEND
        ds 6, Z_BAND+3
        ds 6, Z_BAND+2
        ds 6, Z_BAND+1
        ds 6, Z_BAND
        IF >ZoneOf != >(ZoneOf + 79)
            ECHO "ZoneOf crosses a page: the kernel's ldx would take a cycle more"
            ERR
        ENDIF

; ---------------------------------------------------------------- the kernel
; The kit's 96 by 80 picture (B3/S23's: three copies of each player, six
; bytes a line, the other six on the next frame), with one more thing: the
; row's colour, set while the beam is still off the left of the picture.
; ZoneOf says which zone a row is in, and zc, in zero page, the zone's colour.
; There is no cursor here, which is where the time for the colour comes from.
;
; The writes land where the kit's do: the third at cycle 40 on even frames
; and 43 on odd, when the players sit 8 dots further right.
        MAC CLINE
        ldx ZoneOf,y            ; 4
        lda zc,x                ; 8
        sta COLUP0              ; 11
        IF {7}
        sta COLUP1              ; 14
        ELSE
        sta.w COLUP1            ; 15
        ENDIF
        lda {1},y               ; 18 / 19
        sta GRP0                ; 21 / 22
        lda {2},y               ; 25 / 26
        sta GRP1                ; 28 / 29
        ldx {5},y               ; 32 / 33
        IF {7}
        nop
        nop                     ; 36
        ENDIF
        lda {3},y               ; 37 even, 40 odd
        sta GRP0                ; 40 / 43
        lda {4},y               ; 44 / 47
        sta GRP1                ; 47 / 50
        stx GRP0                ; 50 / 53
        lda {6},y               ; 54 / 57
        sta GRP1                ; 57 / 60
        ENDM

; Entered from the kit early in the blank line before the picture. 160
; lines, then to the kit's HiEnd in the last of them.
SvKernel
        lda #RAM_PIC
        sta $3E
        ldy #79
        lda frame
        lsr
        bcs SvKB
SvKA    sta WSYNC
        CLINE COL0,COL2,COL4,COL6,COL8,COL10,0
        sta WSYNC
        CLINE COL0,COL2,COL4,COL6,COL8,COL10,0
        dey
        bpl SvKA
        jmp HiEnd
SvKB    sta WSYNC
        CLINE COL1,COL3,COL5,COL7,COL9,COL11,1
        sta WSYNC
        CLINE COL1,COL3,COL5,COL7,COL9,COL11,1
        dey
        bpl SvKB
        jmp HiEnd

; ---------------------------------------------------------------- copies
; SvCol: 25 bytes from sptr, in slice dslice, to column X (0-11) of the
; picture's rows. One byte at a time: the deck's slice in, read, the RAM in,
; write. The write never crosses a page: a column is 81 bytes in one page.
        SUBROUTINE
SvCol   lda ColWLo,x
        clc
        adc #PIC_Y0
        sta wp
        lda ColWHi,x
        sta wp+1
        ldy #PIC_H-1
.c      ldx dslice
        stx $3F
        lda (sptr),y
        ldx #RAM_PIC
        stx $3E
        sta (wp),y
        dey
        bpl .c
        bmi SvBack

; SvCopy: Y+1 bytes from sptr, in slice dslice, to the zero-page address in wp.
        SUBROUTINE
SvCopy  lda dslice
        sta $3F
.c      lda (sptr),y
        sta (wp),y
        dey
        bpl .c
SvBack  lda curslice
        sta $3F
        rts

; SvStr: tlen characters from tptr, in slice dslice, at tcol, trow.
; The kit's DrawStr puts curslice back after every pair, so for the length
; of the call curslice is the deck's.
        SUBROUTINE
SvStr   lda curslice
        pha
        lda dslice
        sta curslice
        sta $3F
        jsr DrawStr
        pla
        sta curslice
        sta $3F
        rts

; SvPut: byte A to column X (0-11), kernel index Y (79 - row).
        SUBROUTINE
SvPut   pha
        lda ColWLo,x
        sta wp
        lda ColWHi,x
        sta wp+1
        lda #RAM_PIC
        sta $3E
        pla
        sta (wp),y
        jmp SvBack
