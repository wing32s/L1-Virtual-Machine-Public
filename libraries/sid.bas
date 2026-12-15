' SPDX-License-Identifier: Apache-2.0
' The C64's SID off its home (the design record,
' step 4a, part 2; each register's class: docs/technical_specs/l1_chips.py).
'
' A shadow of its 25 written registers reads back what was written. Each
' voice is an L1 sound channel: its gate on starts a held tone (SND_FREQ with
' 0 ms) in its waveform (SND_TIMBRE), a new pitch while it sounds changes the
' pitch alone (D5), the gate off stops it. The frequency number becomes the
' nearest whole hertz at the SID's NTSC clock; below 20 Hz the voice is
' silent. Attack, decay, sustain and release are SND_ENVELOPE's, the volume
' SND_VOLUME's, the filter SND_FILTER's for each voice routed through it.
' The paddles are CP_GETPOT's (control port 1); OSC3 is a random number while
' voice 3 plays noise, ENV3 its sustain level while its gate is on.
'
' Declared differences: the pulse width (a pulse wave plays square), sync and
' ring modulation (played plain), a waveform changed during a note (heard
' from the next one), voice 3 switched off (it still sounds).
'
' Integers only: at its home (the C64) a link cuts this library off.
DEFINT A-Z
DECLARE SUB SIDFREQ ALIAS "SND_FREQ" (BYVAL CH AS INTEGER, BYVAL HZ AS INTEGER, BYVAL MS AS INTEGER)
DECLARE SUB SIDSTOP ALIAS "SND_STOP" (BYVAL CH AS INTEGER)
DECLARE SUB SIDWAVE ALIAS "SND_TIMBRE" (BYVAL CH AS INTEGER, BYVAL T AS INTEGER)
DECLARE SUB SIDADSR ALIAS "SND_ENVELOPE" (BYVAL CH AS INTEGER, BYVAL A AS INTEGER, BYVAL D AS INTEGER, BYVAL S AS INTEGER, BYVAL R AS INTEGER)
DECLARE SUB SIDVOL ALIAS "SND_VOLUME" (BYVAL CH AS INTEGER, BYVAL V AS INTEGER)
DECLARE SUB SIDFILT ALIAS "SND_FILTER" (BYVAL CH AS INTEGER, BYVAL M AS INTEGER, BYVAL HZ AS INTEGER, BYVAL Q AS INTEGER)
DECLARE FUNCTION SIDPOT ALIAS "CP_GETPOT" (BYVAL PORT AS INTEGER, BYVAL POT AS INTEGER)
DIM SHARED SIDREG(24), SIDGATE(2), SIDWAVES(2), SIDNOISE, SIDCOUNT

SUB SIDW (R, V)
    V = V AND 255                          ' (BPOKE's byte, as at home)
    IF R > 24 THEN EXIT SUB                ' (the read-only registers)
    OLD = SIDREG(R)
    SIDREG(R) = V
    SELECT CASE R                          ' (constants only: a jump table)
    CASE 0, 1, 7, 8, 14, 15                ' (a frequency)
        VOX = R \ 7
        IF SIDGATE(VOX) THEN SIDSOUND VOX
    CASE 4, 11, 18                         ' (a control: the gate)
        VOX = R \ 7
        IF (V AND 1) = 0 THEN
            IF SIDGATE(VOX) THEN SIDSTOP VOX
            SIDGATE(VOX) = 0
        ELSEIF SIDGATE(VOX) = 0 THEN
            SIDGATE(VOX) = 1
            SIDSOUND VOX
        END IF
    CASE 5, 6, 12, 13, 19, 20              ' (attack and decay, sustain and release)
        VOX = R \ 7
        A = SIDREG(VOX * 7 + 5)
        S = SIDREG(VOX * 7 + 6)
        SIDADSR VOX, A \ 16, A AND 15, S \ 16, S AND 15
    CASE 21, 22, 23
        SIDFILTERS
    CASE 24
        SIDVOL 0, V AND 15
        IF (V AND 112) <> (OLD AND 112) THEN SIDFILTERS
    END SELECT                             ' (the pulse widths: shadowed alone)
END SUB

SUB SIDSOUND (VOX)
    ' the voice's held tone: its waveform, then its pitch
    C = SIDREG(VOX * 7 + 4)
    T = 0
    IF C AND 128 THEN
        T = 4                              ' (noise)
    ELSEIF C AND 64 THEN
        T = 1                              ' (pulse: square)
    ELSEIF C AND 32 THEN
        T = 2                              ' (sawtooth)
    ELSEIF C AND 16 THEN
        T = 3                              ' (triangle)
    END IF
    HZ = SIDHZ(VOX)
    IF T = 0 OR HZ < 20 THEN
        SIDSTOP VOX
        EXIT SUB
    END IF
    IF T <> SIDWAVES(VOX) THEN
        SIDWAVES(VOX) = T
        SIDWAVE VOX, T
    END IF
    SIDFREQ VOX, HZ, 0
END SUB

FUNCTION SIDHZ (VOX)
    ' the frequency number in whole hertz at the NTSC clock (Hz = n x
    ' 1022727 / 2^24), worked in 16 bits: n's high byte 15.6056 Hz a step
    LO = SIDREG(VOX * 7)
    HI = SIDREG(VOX * 7 + 1)
    F = HI * 54 + (HI * 7) \ 100 + LO * 31 + (LO * 21) \ 100
    E = HI * 4 + F \ 64
    SIDHZ = HI * 15 + (E * 8 + (F AND 63) \ 8 + 32) \ 64
END FUNCTION

SUB SIDFILTERS
    ' the filter on each voice it routes: the cutoff number (0-2047) about
    ' 30 + 5.8 Hz a step; the mode's bits low, band, high pass
    N = SIDREG(22) * 8 + (SIDREG(21) AND 7)
    HZ = 30 + N * 5 + (N * 4) \ 5
    SELECT CASE (SIDREG(24) \ 16) AND 7
    CASE 1, 3
        M = 1                              ' (low, low and band)
    CASE 2
        M = 2                              ' (band)
    CASE 4, 6
        M = 4                              ' (high, band and high)
    CASE 5
        M = 5                              ' (low and high: the notch)
    CASE ELSE
        M = 0
    END SELECT
    B = 1
    FOR K = 0 TO 2
        IF SIDREG(23) AND B THEN
            SIDFILT K, M, HZ, SIDREG(23) \ 16
        ELSE
            SIDFILT K, 0, HZ, SIDREG(23) \ 16
        END IF
        B = B * 2
    NEXT
END SUB

FUNCTION SIDR (R)
    SELECT CASE R
    CASE 25, 26
        SIDR = SIDPOT(0, R - 25)           ' (the paddles of control port 1)
    CASE 27
        IF SIDREG(18) AND 128 THEN
            ' voice 3's noise: a 15-bit shift register, 8 steps a read
            IF SIDNOISE = 0 THEN SIDNOISE = 32760
            FOR K = 1 TO 8
                SIDNOISE = SIDNOISE \ 2 OR ((SIDNOISE XOR SIDNOISE \ 2) AND 1) * 16384
            NEXT
            SIDR = SIDNOISE AND 255
        ELSE
            SIDCOUNT = (SIDCOUNT + 1) AND 255
            SIDR = SIDCOUNT
        END IF
    CASE 28
        SIDR = 0
        IF SIDGATE(2) THEN SIDR = (SIDREG(20) \ 16) * 17
    CASE ELSE
        SIDR = SIDREG(R)
    END SELECT
END FUNCTION
