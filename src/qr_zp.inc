; The variables of the code for a phone (qr.inc). The ending waits under it, so
; it uses the game's bytes that an ending can do without: the rows' colours, the
; last card's first bytes, and scratch. SvInit draws the ending again.
qec     = zc                    ; 26 bytes: the correction; before that, the report's six bytes
qstep   = zc+26                 ; what to do next
qi      = zc+27                 ; how far it has got
qready  = zc+28                 ; 1: there is a code to show
qk      = zc+29                 ; the byte of the message
qb      = zc+30                 ; and its bits, as they go
qmask   = zc+31                 ; the dots of a byte to turn over
qv      = hdr                   ; 9 bytes that change, over the card's 8 and sel
qmargin = pSL                   ; turns of the timer to leave
qhalf   = pSH                   ; 1: a byte's squares are still to turn
bj      = blk
        IF sel != hdr + 8
            ECHO "qv takes hdr's 8 bytes and sel"
            ERR
        ENDIF
