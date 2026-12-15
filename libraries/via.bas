' SPDX-License-Identifier: Apache-2.0
' The VIC-20's two VIAs (6522: VIA 1 at $9110, VIA 2 at $9120) off their home
' (the design record; each register's class:
' docs/technical_specs/l1_chips.py). Their behaviour is xvic's (VICE 3.10, real ROMs, the PAL
' KERNAL, the program injected rather than loaded over the serial bus): the plan's Progress
' records the reads.
'
' A port reads its latch where its data direction is output and its pins where input. The pins
' are high but for the joystick (CP_GETLINES, L1 control port 0, the VIC-20's one): up, down and
' left on VIA 1's port A bits 2-4, fire on bit 5, right on VIA 2's port B bit 7, each low while
' closed. The data directions, ACR, PCR, the shift registers and the timers' latches read back
' what was written, from the values the KERNAL's start leaves (VIA 1: DDRA 128, timer 1's latch
' $DFFF; VIA 2: port B 247, DDRB 255, timer 1's latch $4826, its 60 Hz). An interrupt enable
' reads back with bit 7 set.
'
' Declared differences: the serial bus's lines (VIA 1's port A bits 0-1) read released, no drive;
' a running timer's counter, which off home can't be known within a jiffy, so each read of its
' low byte steps it down by a fixed amount, from its latch again when it runs out (timer 2 from
' $FFFF, as a 6522's does); the interrupt flags read 0 (the target's interrupts are its own, as
' the KERNAL's handler leaves them on a VIC-20); VIA 2's port A, the keyboard's rows, is
' unmapped: a constant address keeps the program at home, a computed one is UNIMPLEMENTED COMMAND.
'
' Integers only: at its home (the VIC-20) a link cuts this library off. Its arithmetic is L1's,
' 16 bits wrapping.
DEFINT A-Z
DECLARE FUNCTION VALINES ALIAS "CP_GETLINES" (BYVAL PORT AS INTEGER)
DECLARE SUB VARAISE ALIAS "ERR_RAISE" (BYVAL N AS INTEGER)
' VAREG: VIA 1's registers at 0-15, VIA 2's at 16-31; VAT2L: each one's timer 2 latch, low byte
DIM SHARED VAREG(31), VAT2L(1), VASET

SUB VIA1W (R, V)
    IF VASET = 0 THEN VASTART
    V = V AND 255                          ' (BPOKE's byte, as at home)
    IF R = 15 THEN R = 1                   ' ($911F: port A without the handshake)
    VAWRITE 0, R, V
END SUB

FUNCTION VIA1R (R)
    IF VASET = 0 THEN VASTART
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 0                                 ' (the user port: nothing on its pins)
        VIA1R = VAPORT(VAREG(0), VAREG(2), 255)
    CASE 1, 15
        L = VALINES(0)                     ' (up, down, left, right, fire: bits 0-4, 1 = closed)
        PINS = 255 AND NOT ((L AND 7) * 4 OR (L AND 16) * 2)
        VIA1R = VAPORT(VAREG(1), VAREG(3), PINS)
    CASE 4, 8
        VIA1R = VASTEP(0, R)
    CASE 13
        VIA1R = 0                          ' (the interrupt flags: the target's own)
    CASE 14
        VIA1R = VAREG(14) OR 128
    CASE ELSE
        VIA1R = VAREG(R)
    END SELECT
END FUNCTION

SUB VIA2W (R, V)
    IF VASET = 0 THEN VASTART
    V = V AND 255
    IF R = 15 THEN R = 1
    VAWRITE 16, R, V
END SUB

FUNCTION VIA2R (R)
    IF VASET = 0 THEN VASTART
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 0                                 ' (the keyboard's columns; bit 7 the joystick's right)
        PINS = 255
        IF VALINES(0) AND 8 THEN PINS = 127
        VIA2R = VAPORT(VAREG(16), VAREG(18), PINS)
    CASE 1, 15
        VARAISE 40                         ' (the keyboard's rows: unmapped)
    CASE 4, 8
        VIA2R = VASTEP(16, R)
    CASE 13
        VIA2R = 0
    CASE 14
        VIA2R = VAREG(30) OR 128
    CASE ELSE
        VIA2R = VAREG(16 + R)
    END SELECT
END FUNCTION

FUNCTION VAPORT (LATCH, DDR, PINS)
    ' a 6522 port's read: its latch where the direction is output (1), its pins where input
    VAPORT = (LATCH AND DDR OR PINS AND NOT DDR) AND 255
END FUNCTION

SUB VAWRITE (B, R, V)
    ' register R of the VIA whose registers start at VAREG(B), written: timer 1's counter low (4)
    ' goes to its latch, its high (5) to the latch and loads the counter; timer 2's low (8) to its
    ' latch, its high (9) loads the counter from it; the interrupt enable (14) sets (bit 7 on) or
    ' clears the bits given; a flag written (13) is acknowledged: none are kept
    SELECT CASE R
    CASE 4
        VAREG(B + 6) = V
    CASE 5
        VAREG(B + 7) = V
        VAREG(B + 4) = VAREG(B + 6)
        VAREG(B + 5) = V
    CASE 8
        VAT2L(B \ 16) = V
    CASE 9
        VAREG(B + 8) = VAT2L(B \ 16)
        VAREG(B + 9) = V
    CASE 13
        EXIT SUB
    CASE 14
        IF V AND 128 THEN
            VAREG(B + 14) = VAREG(B + 14) OR (V AND 127)
        ELSE
            VAREG(B + 14) = VAREG(B + 14) AND NOT (V AND 127)
        END IF
    CASE ELSE
        VAREG(B + R) = V
    END SELECT
END SUB

FUNCTION VASTEP (B, R)
    ' a running timer's counter, its low byte read (R 4: timer 1, 8: timer 2): down a fixed step,
    ' from its latch again when it runs out (timer 2, with no latch to reload, from $FFFF)
    C = VAREG(B + R) OR VAREG(B + R + 1) * 256
    N = C - 251
    IF (C XOR -32768) < (251 XOR -32768) THEN
        IF R = 4 THEN N = VAREG(B + 6) OR VAREG(B + 7) * 256 ELSE N = -1
    END IF
    VAREG(B + R) = N AND 255
    VAREG(B + R + 1) = ((N AND -256) \ 256) AND 255
    VASTEP = N AND 255
END FUNCTION

SUB VASTART
    ' the VIAs as a VIC-20's KERNAL leaves them (xvic)
    VASET = 1
    VAREG(3) = 128                         ' (VIA 1: DDRA)
    VAREG(4) = 255                         ' (timer 1, counter and latch: $DFFF)
    VAREG(5) = 223
    VAREG(6) = 255
    VAREG(7) = 223
    VAREG(11) = 64                         ' (ACR)
    VAREG(12) = 254                        ' (PCR)
    VAREG(14) = 2                          ' (IER: CA1, the RESTORE key)
    VAREG(16) = 247                        ' (VIA 2: port B, the keyboard column the KERNAL drives)
    VAREG(18) = 255                        ' (DDRB)
    VAREG(20) = 38                         ' (timer 1, counter and latch: $4826, the 60 Hz)
    VAREG(21) = 72
    VAREG(22) = 38
    VAREG(23) = 72
    VAREG(27) = 64                         ' (ACR)
    VAREG(28) = 222                        ' (PCR, as the KERNAL's reset sets it)
    VAREG(30) = 64                         ' (IER: timer 1)
END SUB
