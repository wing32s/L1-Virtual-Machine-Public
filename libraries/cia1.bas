' SPDX-License-Identifier: Apache-2.0
' The C64's CIA 1 off its home (the design record,
' step 4a, part 2; each register's class: docs/technical_specs/l1_chips.py).
' Its behaviour is VICE 3.10's x64sc, real KERNAL and BASIC (the plan's
' commit 4 records the oracle's reads).
'
' Ports A and B read their latch where the data direction is output, a
' pulled-up 1 where it is input, and 0 where a joystick line pulls it low
' (CP_GETLINES: port A is control port 2, port B control port 1); the
' keyboard's rows read as no key. The latches and directions start as the
' KERNAL leaves them: $7F, 0, $FF, 0.
'
' The time of day starts stopped at 1:00:00.0 (as after reset), runs from a
' write of tenths, stops at a write of hours, latches all four at a read of
' hours until tenths are read or written (a write of hours, minutes or
' seconds leaves the latch), counts in BCD with the PM bit, and flips AM
' and PM when hours of 12 are written (the 6526's own quirk). It runs on
' L1's clock (TI_WORD), kept as jiffies since midnight in two 16-bit words.
'
' Declared differences: the keyboard's rows (no key); the interrupt mask
' (shadowed: it doesn't stop the target's clock or keys); the time of day's
' 50/60 Hz bit (shadowed: it keeps L1's time) and its alarm (shadowed, never
' firing); a time of day written in invalid BCD (read back normalized); a
' running timer's counter, which off home can't be known within a jiffy, so
' each read steps it down by a fixed amount, wrapping at its latch; the
' interrupt flags: timer A's reads 0 while its interrupt is enabled (the
' target's own handler has it, as a C64's KERNAL does), else 1 once a jiffy
' has passed since the last read; a one-shot timer's flag when its stepped
' counter runs out.
'
' Integers only: at its home (the C64) a link cuts this library off. Its
' arithmetic is L1's, 16 bits wrapping.
DEFINT A-Z
DECLARE FUNCTION CIATIW ALIAS "TI_WORD" (BYVAL N AS INTEGER)
DECLARE FUNCTION CIALINES ALIAS "CP_GETLINES" (BYVAL PORT AS INTEGER)
DIM SHARED CIAREG(15), CIASET, CIATA, CIATAL, CIATB, CIATBL, CIAFLAG
DIM SHARED CIANH, CIANL, CIALASTL
DIM SHARED CIATODH, CIATODL, CIABASEH, CIABASEL, CIATODRUN
DIM SHARED CIALATCH, CIALAT(3), CIACUR(3), CIAWH, CIAWL

SUB CIA1W (R, V)
    IF CIASET = 0 THEN CIASTART
    V = V AND 255                          ' (BPOKE's byte, as at home)
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 0, 1, 2, 3, 12
        CIAREG(R) = V
    CASE 4
        CIATAL = (CIATAL AND -256) OR V    ' (timer A's latch, low)
    CASE 5
        CIATAL = (CIATAL AND 255) OR V * 256
        IF (CIAREG(14) AND 1) = 0 THEN CIATA = CIATAL
    CASE 6
        CIATBL = (CIATBL AND -256) OR V
    CASE 7
        CIATBL = (CIATBL AND 255) OR V * 256
        IF (CIAREG(15) AND 1) = 0 THEN CIATB = CIATBL
    CASE 8, 9, 10, 11
        IF CIAREG(15) AND 128 THEN EXIT SUB    ' (the alarm: shadowed)
        CIATODW R, V
    CASE 13
        IF V AND 128 THEN
            CIAREG(13) = CIAREG(13) OR (V AND 31)
        ELSE
            CIAREG(13) = CIAREG(13) AND NOT (V AND 31)
        END IF
    CASE 14
        IF V AND 16 THEN CIATA = CIATAL    ' (force load)
        CIAREG(14) = V AND 239
    CASE 15
        IF V AND 16 THEN CIATB = CIATBL
        CIAREG(15) = V AND 239
    END SELECT
END SUB

FUNCTION CIA1R (R)
    IF CIASET = 0 THEN CIASTART
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 0
        CIA1R = (CIAREG(0) OR NOT CIAREG(2)) AND NOT CIALINES(1) AND 255
    CASE 1
        CIA1R = (CIAREG(1) OR NOT CIAREG(3)) AND NOT CIALINES(0) AND 255
    CASE 4, 5
        IF CIAREG(14) AND 1 THEN
            IF R = 4 THEN CIATA = CIASTEP(CIATA, CIATAL)
        END IF
        ' (the high byte: its low byte cleared first, as \ truncates toward zero -- QB 4.5:
        ' -1 \ 256 is 0 -- so a counter of $8000 or more reads its own)
        IF R = 4 THEN CIA1R = CIATA AND 255 ELSE CIA1R = ((CIATA AND -256) \ 256) AND 255
    CASE 6, 7
        IF CIAREG(15) AND 1 THEN
            IF R = 6 THEN
                CIATB = CIASTEP(CIATB, CIATBL)
                IF CIATB = CIATBL AND (CIAREG(15) AND 8) <> 0 THEN
                    CIAREG(15) = CIAREG(15) AND 254    ' (one-shot: run out, stopped)
                    CIAFLAG = CIAFLAG OR 2
                END IF
            END IF
        END IF
        IF R = 6 THEN CIA1R = CIATB AND 255 ELSE CIA1R = ((CIATB AND -256) \ 256) AND 255
    CASE 8, 9, 10, 11
        CIA1R = CIATODR(R)
    CASE 13
        CIACLOCK
        IF CIANL <> CIALASTL THEN
            CIALASTL = CIANL
            IF CIAREG(14) AND 1 THEN CIAFLAG = CIAFLAG OR 1
        END IF
        F = CIAFLAG AND NOT CIAREG(13)     ' (the enabled ones: the target's handler has them)
        CIAFLAG = 0
        CIA1R = F
    CASE ELSE
        CIA1R = CIAREG(R)
    END SELECT
END FUNCTION

FUNCTION CIASTEP (C, L)
    ' a running timer's counter, a read later: down a fixed step, from its
    ' latch again when it runs out (counted as unsigned 16 bits)
    N = C - 251
    IF (C XOR -32768) < (251 XOR -32768) THEN N = L
    CIASTEP = N
END FUNCTION

SUB CIASTART
    ' a C64's CIA 1 as its KERNAL's start leaves it (VICE)
    CIASET = 1
    CIAREG(0) = 127
    CIAREG(2) = 255
    CIAREG(13) = 1                         ' (timer A's interrupt enabled)
    CIAREG(14) = 1                         ' (timer A running, continuous)
    CIAREG(15) = 8                         ' (timer B stopped, one-shot)
    CIATAL = 16421                         ' ($4025: NTSC's 60 Hz)
    CIATA = CIATAL
    CIATBL = 1279                          ' ($04FF, as after a disk load)
    CIATB = CIATBL
    CIATODH = 3                            ' (1:00:00.0, stopped: 216,000 jiffies)
    CIATODL = 19392
    CIACLOCK
    CIALASTL = CIANL
END SUB

SUB CIACLOCK
    ' the jiffy clock now, as CIANH (its high word) and CIANL (its low)
    H = CIATIW(1)
    CIANL = CIATIW(0)
    CIANH = CIATIW(1)
    IF H <> CIANH THEN CIANL = CIATIW(0)
END SUB

SUB CIAADD (H, L)
    ' CIAWH:CIAWL plus H:L, 24 bits (L's 16 unsigned)
    S = CIAWL + L
    C = 0
    IF (S XOR -32768) < (CIAWL XOR -32768) THEN C = 1
    CIAWL = S
    CIAWH = CIAWH + H + C
END SUB

SUB CIASUB (H, L)
    ' CIAWH:CIAWL less H:L
    B = 0
    IF (CIAWL XOR -32768) < (L XOR -32768) THEN B = 1
    CIAWL = CIAWL - L
    CIAWH = CIAWH - H - B
END SUB

FUNCTION CIAGE (H, L)
    ' whether CIAWH:CIAWL >= H:L
    CIAGE = 0
    IF CIAWH > H THEN CIAGE = 1
    IF CIAWH = H THEN
        IF (CIAWL XOR -32768) >= (L XOR -32768) THEN CIAGE = 1
    END IF
END FUNCTION

SUB CIANOW
    ' the time of day now, as jiffies since midnight in CIAWH:CIAWL
    CIAWH = CIATODH
    CIAWL = CIATODL
    IF CIATODRUN = 0 THEN EXIT SUB
    CIACLOCK
    CIAADD CIANH, CIANL
    CIASUB CIABASEH, CIABASEL
    IF CIAWH < 0 THEN CIAADD 79, 6656      ' (TI past midnight: a day, 5,184,000)
    IF CIAGE(79, 6656) THEN CIASUB 79, 6656
END SUB

FUNCTION CIABCD (V)
    CIABCD = (V \ 10) * 16 + V MOD 10
END FUNCTION

FUNCTION CIABIN (B)
    CIABIN = (B \ 16) * 10 + (B AND 15)
END FUNCTION

SUB CIAFIELDS
    ' CIAWH:CIAWL as the four registers' values, into CIACUR(0-3): tenths,
    ' seconds, minutes, hours (1-12, bit 7 PM)
    HR = 0
    DO WHILE CIAGE(3, 19392)               ' (an hour: 216,000)
        CIASUB 3, 19392
        HR = HR + 1
    LOOP
    MN = 0
    DO WHILE CIAGE(0, 3600)                ' (a minute)
        CIASUB 0, 3600
        MN = MN + 1
    LOOP
    CIACUR(0) = (CIAWL MOD 60) \ 6
    CIACUR(1) = CIABCD(CIAWL \ 60)
    CIACUR(2) = CIABCD(MN)
    PM = 0
    IF HR >= 12 THEN PM = 128
    HR = HR MOD 12
    IF HR = 0 THEN HR = 12
    CIACUR(3) = CIABCD(HR) OR PM
END SUB

SUB CIASETTOD
    ' CIACUR(0-3) back as jiffies since midnight, the time of day stored
    HR = CIABIN(CIACUR(3) AND 31) MOD 12
    IF CIACUR(3) AND 128 THEN HR = HR + 12
    CIAWH = 0
    CIAWL = 0
    FOR K = 1 TO HR
        CIAADD 3, 19392
    NEXT
    FOR K = 1 TO CIABIN(CIACUR(2))
        CIAADD 0, 3600
    NEXT
    CIAADD 0, CIABIN(CIACUR(1)) * 60 + (CIACUR(0) AND 15) * 6
    CIATODH = CIAWH
    CIATODL = CIAWL
END SUB

FUNCTION CIATODR (R)
    ' a read of the time of day: hours latch all four until tenths are read or
    ' written (VICE: a write of hours, minutes or seconds leaves the latch)
    IF CIALATCH THEN
        CIATODR = CIALAT(R - 8)
    ELSE
        CIANOW
        CIAFIELDS
        CIATODR = CIACUR(R - 8)
        IF R = 11 THEN
            FOR K = 0 TO 3
                CIALAT(K) = CIACUR(K)
            NEXT
            CIALATCH = 1
        END IF
    END IF
    IF R = 8 THEN CIALATCH = 0
END FUNCTION

SUB CIATODW (R, V)
    ' a write of the time of day: hours stop it, tenths start it
    CIANOW
    CIAFIELDS
    IF R = 11 THEN
        IF (V AND 31) = 18 THEN V = V XOR 128  ' (12 o'clock flips AM and PM)
        CIACUR(3) = V
    ELSE
        CIACUR(R - 8) = V
    END IF
    CIASETTOD
    IF R = 8 THEN CIALATCH = 0          ' (only a write of tenths ends a latch)
    IF R = 11 THEN CIATODRUN = 0
    IF R = 8 THEN CIATODRUN = 1
    IF CIATODRUN THEN
        CIACLOCK
        CIABASEH = CIANH
        CIABASEL = CIANL
    END IF
END SUB
