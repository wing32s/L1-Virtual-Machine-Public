' SPDX-License-Identifier: Apache-2.0
' The VIC-20's VIC (6560/6561) off its home (the design record;
' each register's class: docs/technical_specs/l1_chips.py). Its behaviour is xvic's (VICE 3.10,
' real ROMs): the plan's Progress records the reads and the pitches measured.
'
' A shadow of its 16 registers reads back what was written. The light pen reads 7 and 0 and the
' paddles CP_GETPOT's (L1 control port 0, the VIC-20's one), all three read only. The raster's
' two registers read a counter that each read steps (261 lines, NTSC's), so a loop waiting for
' a line always ends. 36879's background (bits 4-7) and border (bits 0-2) are COLOR_SET's
' colors, tagged with the VIC's palette (the link makes them the machine's nearest). 36869's
' character base 0 is the upper case and 2 the lower case (PRINT's case switch). In a program that
' needs its font (VCFONT 1: step 5, part 4), 15 is the program's font and any other base is
' UNIMPLEMENTED COMMAND, through libraries/vicfont.bas's VFBASE. In any other program VCFONT is 0,
' its `IF VCFONT THEN` line folds away (a library's constant IF), and every value 36869 is written
' keeps base 0 or 2 (the compiler proves it, else VCFONT is 1).
'
' The four voices (36874-36877: bass, alto, soprano, noise): bit 7 on starts a held tone
' (SND_FREQ for 0 ms; the noise SND_TIMBRE's noise, the others square), a new pitch while it
' sounds changes the pitch alone, bit 7 off stops it. A pitch is xvic's: the NTSC clock / 256,
' 128, 64 or 32 / (127 - n), n the register's low 7 bits (127 as 128), in whole hertz. A tone
' takes the lowest L1 channel free when it starts and the noise the machine's last (SND_CHANNELS:
' where the TED has its noise); a voice with no channel free is dropped (rule A, November 26).
' 36878's volume is SND_VOLUME's.
'
' Declared differences: the screen's origin, size and memory (36864-36867, and 36869's screen
' bits: the home's screen only; a value moving the screen is UNIMPLEMENTED COMMAND); 36879's
' reverse mode and 36878's auxiliary color (shadowed); a noise above 20,000 Hz (n = 126) is
' silent, above SND_FREQ's range; a voice beyond the machine's channels is dropped.
'
' Integers only: at its home (the VIC-20) a link cuts this library off.
DEFINT A-Z
CONST VCFONT = 0                           ' (1, by the compiler, for a program with a font)
DECLARE SUB COLORSET ALIAS "COLOR_SET" (BYVAL FIELD AS INTEGER, BYVAL VALUE AS INTEGER)
DECLARE FUNCTION VCCOLOR ALIAS "COLOR_TO_NATIVE" (BYVAL C AS INTEGER)
DECLARE SUB VCFREQ ALIAS "SND_FREQ" (BYVAL CH AS INTEGER, BYVAL HZ AS INTEGER, BYVAL MS AS INTEGER)
DECLARE SUB VCSTOP ALIAS "SND_STOP" (BYVAL CH AS INTEGER)
DECLARE SUB VCWAVE ALIAS "SND_TIMBRE" (BYVAL CH AS INTEGER, BYVAL T AS INTEGER)
DECLARE SUB VCVOL ALIAS "SND_VOLUME" (BYVAL CH AS INTEGER, BYVAL V AS INTEGER)
DECLARE FUNCTION VCCHANS ALIAS "SND_CHANNELS" ()
DECLARE FUNCTION VCPOT ALIAS "CP_GETPOT" (BYVAL PORT AS INTEGER, BYVAL POT AS INTEGER)
DECLARE SUB VFBASE (B AS INTEGER)          ' (libraries/vicfont.bas's, compiled in where VCFONT is 1)
DECLARE SUB VCRAISE ALIAS "ERR_RAISE" (BYVAL N AS INTEGER)
DIM SHARED VCREG(15), VCSET, VCLINE, VCLOWER, VCCH(3), VCUSED(7), VCK(3)

SUB VICW (R, V)
    IF VCSET = 0 THEN VCSTART
    V = V AND 255                          ' (BPOKE's byte, as at home)
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 2
        IF (V AND 128) = 0 THEN VCRAISE 40 ' (the screen moved from $1E00)
    CASE 5
        IF (V AND 240) <> 240 THEN VCRAISE 40
        B = V AND 15
        IF VCFONT THEN CALL VFBASE(B)      ' (libraries/vicfont.bas's)
        IF B = 0 AND VCLOWER THEN
            VCLOWER = 0
            PRINT CHR$(142);
        ELSEIF B = 2 AND VCLOWER = 0 THEN
            VCLOWER = 1
            PRINT CHR$(14);
        END IF
    CASE 6, 7, 8, 9
        EXIT SUB                           ' (the light pen and the paddles: read only)
    CASE 10, 11, 12, 13
        VCREG(R) = V
        VCVOICE R - 10
        EXIT SUB
    CASE 14
        VCVOL 0, V AND 15
    CASE 15
        COLORSET 0, VCCOLOR(V \ 16)
        COLORSET 1, VCCOLOR(V AND 7)
    END SELECT
    VCREG(R) = V
END SUB

FUNCTION VICR (R)
    IF VCSET = 0 THEN VCSTART
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 3, 4                              ' (either raster read steps it)
        VCLINE = VCLINE + 1
        IF VCLINE > 260 THEN VCLINE = 0
        IF R = 4 THEN
            VICR = VCLINE \ 2
        ELSE
            VICR = (VCLINE AND 1) * 128 OR (VCREG(3) AND 127)
        END IF
    CASE 6
        VICR = 7
    CASE 7
        VICR = 0
    CASE 8, 9
        VICR = VCPOT(0, R - 8)
    CASE ELSE
        VICR = VCREG(R)
    END SELECT
END FUNCTION

SUB VCVOICE (K)
    ' voice K (0 bass, 1 alto, 2 soprano, 3 noise) as its register now has it
    V = VCREG(10 + K)
    HZ = 0
    IF V AND 128 THEN
        D = 127 - (V AND 127)
        IF D = 0 THEN D = 128              ' (127: the counter wraps)
        HZ = (VCK(K) + D \ 2) \ D
        IF HZ > 20000 THEN HZ = 0          ' (above SND_FREQ's range: silent)
    END IF
    C = VCCH(K)
    IF HZ = 0 THEN
        IF C >= 0 THEN
            VCSTOP C
            VCUSED(C) = 0
            VCCH(K) = -1
        END IF
        EXIT SUB
    END IF
    IF C < 0 THEN
        N = VCCHANS
        IF K = 3 THEN
            C = N - 1                      ' (the noise: the machine's last channel)
            IF VCUSED(C) THEN EXIT SUB     ' (none free: dropped)
        ELSE
            C = 0
            DO WHILE C < N
                IF VCUSED(C) = 0 THEN EXIT DO
                C = C + 1
            LOOP
            IF C >= N THEN EXIT SUB        ' (none free: dropped)
        END IF
        VCCH(K) = C
        VCUSED(C) = 1
        IF K = 3 THEN VCWAVE C, 4 ELSE VCWAVE C, 1
    END IF
    VCFREQ C, HZ, 0
END SUB

SUB VCSTART
    ' a VIC-20's VIC after its KERNAL has started (xvic)
    VCSET = 1
    VCREG(0) = 12
    VCREG(1) = 38
    VCREG(2) = 150
    VCREG(3) = 46
    VCREG(5) = 240
    VCREG(6) = 7
    VCREG(8) = 255
    VCREG(9) = 255
    VCREG(15) = 27
    FOR K = 0 TO 3
        VCCH(K) = -1
    NEXT
    VCK(0) = 3995                          ' (1,022,727 Hz / 256: the bass's)
    VCK(1) = 7990                          ' (/ 128: the alto's)
    VCK(2) = 15980                         ' (/ 64: the soprano's)
    VCK(3) = 31960                         ' (/ 32: the noise's)
END SUB
