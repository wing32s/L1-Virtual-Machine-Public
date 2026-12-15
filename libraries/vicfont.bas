' SPDX-License-Identifier: Apache-2.0
' The VIC-20's character memory off its home (the design record, part 4;
' each one's class: docs/technical_specs/l1_chips.py, BYTES). The glyphs' contract is LSR 1 2.4's
' (the book 8.7, a cell's glyph): font 0 and font 1 the machine's own sets, font 2 the program's.
'
' - Character RAM under base 15 ($1C00-$1DFF): codes 0-63 of font 2, 8 rows each. A byte's code is
'   its offset / 8 (through SCREEN_TO_NATIVE: the home's screen code for the glyph is the target's
'   code for the same one), its row the offset's low three bits. A write is GFX_GLYPHROW, a read
'   GFX_GETGLYPHROW of font 2.
' - Character ROM ($8000-$8FFF): font 0 below $8800, font 1 above, codes 0-255 in each 2K. A read
'   is GFX_GETGLYPHROW, the target's own glyph for the same character (decision A); a write changes
'   nothing, as for ROM.
' - 36869's character base, through the VIC's library (libraries/vic.bas, its `IF VCFONT THEN`
'   line), compiled in only for a program that needs it (l1_contract.CHIPS, the VIC's 'options'):
'   15 selects font 2; 0 and 2 select font 0 and font 1 again, before the case switch the VIC's
'   library makes; any other is UNIMPLEMENTED COMMAND (declared: on an unexpanded VIC-20 the other
'   RAM bases sit in BASIC's program area).
'
' Measured under base 15 (xvic, evidence/2026-11-29_glyphs, vic_base15): codes 128-255 show the
' ROM's normal glyph for the code less 128. So the first time font 2 is shown, its codes 128-255
' become font 0's 0-127. Codes 64-127 show the screen memory's own bytes on a VIC-20: not modelled,
' they keep font 2's copy of font 0 (declared).
'
' Integers only: at its home (the VIC-20) a link cuts this library off.
DEFINT A-Z
DECLARE SUB VFROW ALIAS "GFX_GLYPHROW" (BYVAL CODE AS INTEGER, BYVAL ROW AS INTEGER, BYVAL VALUE AS INTEGER)
DECLARE FUNCTION VFGET ALIAS "GFX_GETGLYPHROW" (BYVAL FONT AS INTEGER, BYVAL CODE AS INTEGER, BYVAL ROW AS INTEGER)
DECLARE SUB VFSELECT ALIAS "GFX_FONTSELECT" (BYVAL FONT AS INTEGER)
DECLARE FUNCTION VFCODE ALIAS "SCREEN_TO_NATIVE" (BYVAL CODE AS INTEGER)
DECLARE SUB VFRAISE ALIAS "ERR_RAISE" (BYVAL N AS INTEGER)
DIM SHARED VFON, VFHIGH

SUB VICFONTW (R, V)
    VFROW VFCODE(R \ 8), R AND 7, V AND 255
END SUB

FUNCTION VICFONTR (R)
    VICFONTR = VFGET(2, VFCODE(R \ 8), R AND 7)
END FUNCTION

SUB VICCHARW (R, V)
    EXIT SUB                               ' (ROM: a write changes nothing)
END SUB

FUNCTION VICCHARR (R)
    VICCHARR = VFGET(R \ 2048, VFCODE((R AND 2047) \ 8), R AND 7)
END FUNCTION

SUB VFBASE (B)
    ' 36869's character base B, from the VIC's library
    IF B = 15 THEN
        VFSHOW
        EXIT SUB
    END IF
    IF B <> 0 AND B <> 2 THEN VFRAISE 40   ' (a RAM base in BASIC's program area)
    IF VFON THEN
        VFON = 0
        VFSELECT B \ 2
    END IF
END SUB

SUB VFSHOW
    ' font 2 shown; the first time, its codes 128-255 font 0's 0-127, as base 15 shows them
    VFSELECT 2
    VFON = 1
    IF VFHIGH THEN EXIT SUB
    VFHIGH = 1
    FOR C = 0 TO 127
        FOR W = 0 TO 7
            VFROW C + 128, W, VFGET(0, C, W)
        NEXT
    NEXT
END SUB
