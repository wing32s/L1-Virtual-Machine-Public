' SPDX-License-Identifier: Apache-2.0
' The C64's VIC-II off its home (the design record,
' step 4a, part 2; each register's class: docs/technical_specs/l1_chips.py).
'
' A shadow of its 47 registers reads back what was written, with the bits a
' real VIC-II reads as 1. The border and the background are COLOR_SET's
' colors, tagged with the VIC-II's palette (the link makes them the machine's
' nearest). 53272's character base 2 or 3 is the text case (PRINT's case
' switch); any other base is the glyph shadow, kept until part 4b draws it.
' A value worked out while the program runs that turns on what L1 has no
' service for yet (a sprite shown, a bitmap, multicolor or extended color
' mode, the screen moved) is UNIMPLEMENTED COMMAND. Reads of the raster
' step a counter, so a loop waiting for a line always ends.
'
' Integers only: at its home (the C64) a link cuts this library off.
DEFINT A-Z
DECLARE SUB COLORSET ALIAS "COLOR_SET" (BYVAL FIELD AS INTEGER, BYVAL VALUE AS INTEGER)
DECLARE FUNCTION VICCOLOR ALIAS "COLOR_TO_NATIVE" (BYVAL C AS INTEGER)
DECLARE SUB RAISE ALIAS "ERR_RAISE" (BYVAL N AS INTEGER)
DIM SHARED VICREG(46), VICSET, VICLINE, VICLOWER

SUB VIC2W (R, V)
    IF VICSET = 0 THEN VICSTART
    V = V AND 255                          ' (BPOKE's byte, as at home)
    SELECT CASE R
    CASE 17
        IF V AND 96 THEN RAISE 40          ' (bitmap, extended color)
    CASE 21
        IF V THEN RAISE 40                 ' (a sprite shown)
    CASE 22
        IF V AND 16 THEN RAISE 40          ' (multicolor)
    CASE 24
        IF (V AND 240) <> 16 THEN RAISE 40 ' (the screen moved from $0400)
        IF (V AND 14) = 4 AND VICLOWER THEN
            VICLOWER = 0
            PRINT CHR$(142);
        ELSEIF (V AND 14) = 6 AND VICLOWER = 0 THEN
            VICLOWER = 1
            PRINT CHR$(14);
        END IF
    CASE 30, 31
        EXIT SUB                           ' (the collisions: read only)
    CASE 32
        COLORSET 1, VICCOLOR(V AND 15)
    CASE 33
        COLORSET 0, VICCOLOR(V AND 15)
    END SELECT
    VICREG(R) = V
END SUB

FUNCTION VIC2R (R)
    IF VICSET = 0 THEN VICSTART
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 17                                ' (either raster read steps it)
        VICLINE = VICLINE + 1
        IF VICLINE > 262 THEN VICLINE = 0
        VIC2R = VICREG(17) AND 127
        IF VICLINE > 255 THEN VIC2R = VICREG(17) OR 128
    CASE 18
        VICLINE = VICLINE + 1
        IF VICLINE > 262 THEN VICLINE = 0
        VIC2R = VICLINE AND 255
    CASE 22
        VIC2R = VICREG(22) OR 192
    CASE 24
        VIC2R = VICREG(24) OR 1
    CASE 25
        VIC2R = VICREG(25) OR 112
    CASE 26
        VIC2R = VICREG(26) OR 240
    CASE 30, 31
        VIC2R = 0
    CASE 32 TO 46
        VIC2R = VICREG(R) OR 240
    CASE ELSE
        VIC2R = VICREG(R)
    END SELECT
END FUNCTION

SUB VICSTART
    ' a C64's registers after its KERNAL has started
    VICSET = 1
    VICREG(17) = 27
    VICREG(22) = 200
    VICREG(24) = 21
    VICREG(32) = 14
    VICREG(33) = 6
    VICREG(34) = 1
    VICREG(35) = 2
    VICREG(36) = 3
    VICREG(37) = 4
    FOR K = 1 TO 7
        VICREG(38 + K) = K
    NEXT
    VICREG(46) = 12
END SUB
