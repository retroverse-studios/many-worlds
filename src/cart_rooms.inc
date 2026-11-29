; The kit's table of rooms. This cartridge has one: the game, with a
; kernel of its own in the fixed slice (cart_fixed.inc).
RoomSlice  .byte SL_MENU
RoomInitLo .byte <(SvInit-1)
RoomInitHi .byte >(SvInit-1)
RoomWorkLo .byte <(SvWork-1)
RoomWorkHi .byte >(SvWork-1)
RoomKernLo .byte <(SvKernel-1)
RoomKernHi .byte >(SvKernel-1)
