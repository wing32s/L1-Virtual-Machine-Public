' SPDX-License-Identifier: Apache-2.0
' The VIC-20's screen, color RAM and cursor color off its home (the design record,
' Part A step 4, the route; each one's class: docs/technical_specs/l1_chips.py, CELLS and vicink).
' Measured on the runners' VIC-20 with its ROMs (the plan's evidence, 2026-11-28_cell_route).
'
' A home's screen ($1E00) and color RAM ($9600) are cells, 22 x 23: an address less the base is
' the cell's number, its column the number MOD 22 and its row the number \ 22, the same cell on
' the target's screen. A number past 505 (or below 0) is a cell off the screen: a write is
' dropped, a read gives a space (32) or color RAM's 240.
' - The screen: a write is the cell's code, through SCREEN_TO_NATIVE (the home's screen set, the
'   object's case: the link maps it to the machine's), its color and auxiliary value kept; a read
'   is the cell's code back, through SCREEN_FROM_NATIVE.
' - Color RAM: a write is the cell's shown color, its low three bits' nearest (COLOR_TO_NATIVE, the
'   VIC's palette), and its auxiliary value, the whole nibble: bit 3, multicolor, is the cell's
'   state, kept, its rendering deferred. A read is the auxiliary value's low four bits, the upper
'   four 1s as the runners' VIC-20 reads them (a real VIC-20's float: declared).
' - The cursor color (646): a write is the target's text color (its low three bits' nearest) and
'   the ink's auxiliary value, the whole byte, so a character printed takes it (its color RAM then
'   reads its low four bits); a read is the ink, GFX_GETCELL's what 3, as a color code printed since
'   leaves it.
'
' VSSTART, called before the program's first statement (a CHIP_START mark), sets the VIC-20's
' editor policies (the plan's cell-state invariant, rules 5-7): the ink 6, the VIC-20's power-on
' cursor color; the eight color codes' inks, 0-7 (the C64's other eight change nothing); then the
' clear value 1, which starts every cell's: a cell showing a character the ink, the rest 1.
'
' Integers only: at its home (the VIC-20) a link cuts this library off, the start call with it.
DEFINT A-Z
DECLARE SUB VSSET ALIAS "GFX_SETCELL" (BYVAL COL AS INTEGER, BYVAL ROW AS INTEGER, BYVAL CODE AS INTEGER, BYVAL COLR AS INTEGER, BYVAL AUX AS INTEGER)
DECLARE FUNCTION VSGET ALIAS "GFX_GETCELL" (BYVAL COL AS INTEGER, BYVAL ROW AS INTEGER, BYVAL WHAT AS INTEGER)
DECLARE FUNCTION VSCODE ALIAS "SCREEN_TO_NATIVE" (BYVAL CODE AS INTEGER)
DECLARE FUNCTION VSBACK ALIAS "SCREEN_FROM_NATIVE" (BYVAL CODE AS INTEGER)
DECLARE FUNCTION VSCOLOR ALIAS "COLOR_TO_NATIVE" (BYVAL C AS INTEGER)
DECLARE SUB VSCOLORSET ALIAS "COLOR_SET" (BYVAL FIELD AS INTEGER, BYVAL VALUE AS INTEGER)
DECLARE SUB VSPOLICY ALIAS "GFX_EDITPOLICY" (BYVAL WHAT AS INTEGER, BYVAL VALUE AS INTEGER)

SUB VSSTART
    VSPOLICY 1, 6
    FOR K = 0 TO 7
        VSPOLICY 16 + K, K
    NEXT
    VSPOLICY 0, 1
END SUB

SUB VICSCREENW (R, V)
    IF R < 0 OR R > 505 THEN EXIT SUB
    VSSET R MOD 22, R \ 22, VSCODE(V AND 255), -1, -1
END SUB

FUNCTION VICSCREENR (R)
    IF R < 0 OR R > 505 THEN
        VICSCREENR = 32
        EXIT FUNCTION
    END IF
    VICSCREENR = VSBACK(VSGET(R MOD 22, R \ 22, 0))
END FUNCTION

SUB VICCOLORW (R, V)
    IF R < 0 OR R > 505 THEN EXIT SUB
    VSSET R MOD 22, R \ 22, -1, VSCOLOR(V AND 7), V AND 15
END SUB

FUNCTION VICCOLORR (R)
    IF R < 0 OR R > 505 THEN
        VICCOLORR = 240
        EXIT FUNCTION
    END IF
    VICCOLORR = (VSGET(R MOD 22, R \ 22, 2) AND 15) OR 240
END FUNCTION

SUB VICINKW (R, V)
    V = V AND 255                          ' (BPOKE's byte, as at home)
    VSCOLORSET 2, VSCOLOR(V AND 7)
    VSPOLICY 1, V
END SUB

FUNCTION VICINKR (R)
    VICINKR = VSGET(0, 0, 3)               ' (what 3: the ink, the cell not read)
END FUNCTION
