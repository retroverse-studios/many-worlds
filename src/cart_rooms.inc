; The kit's table of rooms: the game, with a kernel of its own in the fixed
; slice (cart_fixed.inc), and the code for a phone, with one in its slice (qr.inc).
RoomSlice  .byte SL_MENU, SL_QR
RoomInitLo .byte <(SvInit-1), <(QrInit-1)
RoomInitHi .byte >(SvInit-1), >(QrInit-1)
RoomWorkLo .byte <(SvWork-1), <(QrWork-1)
RoomWorkHi .byte >(SvWork-1), >(QrWork-1)
RoomKernLo .byte <(SvKernel-1), <(QrKernel-1)
RoomKernHi .byte >(SvKernel-1), >(QrKernel-1)
