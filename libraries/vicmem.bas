' SPDX-License-Identifier: Apache-2.0
' The VIC-20's BASIC pointers 52 and 56 off its home (the design record,
' part 4; each one's class: docs/technical_specs/l1_chips.py, vicmemtop). Measured on the runners'
' VIC-20 with its ROMs (evidence/2026-12-02_glyph_route, 'memtop'): an unexpanded VIC-20 reads 30
' at both, $1E00, the screen.
'
' A program lowers 52 (the bottom of strings) and 56 (the top of memory) to protect its character
' RAM, as Tunnel Run does with POKE 52,28 and POKE 56,28. Off home a write protects nothing: L1
' places and protects the program's font itself, so the target's memory is the link's. That is why
' they're dropped here; it is not a rule that a memory-top change may always be (December 2).
' A read gives back what was written, else 30. 53-55 have no library: a program that writes them
' stays home.
'
' Integers only: at its home (the VIC-20) a link cuts this library off.
DEFINT A-Z
DIM SHARED VMTOP(4), VMSET

SUB VICMEMTOPW (R, V)
    IF VMSET = 0 THEN VMSTART
    VMTOP(R) = V AND 255                   ' (BPOKE's byte, as at home)
END SUB

FUNCTION VICMEMTOPR (R)
    IF VMSET = 0 THEN VMSTART
    VICMEMTOPR = VMTOP(R)
END FUNCTION

SUB VMSTART
    VMSET = 1
    VMTOP(0) = 30
    VMTOP(4) = 30
END SUB
