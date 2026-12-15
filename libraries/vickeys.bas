' SPDX-License-Identifier: Apache-2.0
' The VIC-20's keyboard queue off its home (the design record;
' each address's class: docs/technical_specs/l1_chips.py, vickeyn and vickeys). Measured on xvic with
' the VIC-20's ROMs (the plan's part 0: evidence/2026-12-04_keyboard_queue, oracle.json).
'
' The VIC-20 keeps the keys waiting at 631-640 and their count at 198, and its programs write both:
' keys into the storage, then the count, so BASIC's prompt runs them after the program ends. Off home
' the keys waiting are the target's own queue (KEYQ_GET, KEYQ_SET: GET and INPUT take them there),
' and this library keeps the VIC-20's storage, 631-642, VKB(0)-VKB(11), and its count, VKN:
' - A write of 198 publishes: the keys waiting become the storage's first n (KEYQ_SET), n 0-12. The
'   target's queue holds VKT of them (10 on the Commodores); an overflowed queue's 11th and 12th wait
'   here (GET and INPUT don't see them: declared). A count over 12 is ILLEGAL QUANTITY when it runs.
' - A write into the storage changes it, and within the target's keys republishes them.
' - A read of 198 is the count; a read of the storage is the storage, beyond the count too.
' - The storage is also reached by a FOR's address (CHIPS 'ranged': POKE630+I in FORI=1TOLEN(S$)),
'   so an address past 631-642 (where the VIC-20 has its memory pointers) is ILLEGAL QUANTITY here.
' - WAIT 198 loops over the read of 198 (a key typed is seen at the next sync).
' - Every access syncs first (VKSYNC): the target's queue against the keys last known there. The keys
'   taken since are the fewest that leave what's waiting starting with the rest; each is the VIC-20's
'   shift (ROM $E5CF: the count's bytes down one, so the byte past the queue is copied too, q1). The
'   keys typed since go in at the count's position while it's under 10 (ROM $EBC9). Within what the
'   target holds, the storage is then its queue, exactly; beyond it, with keys both taken and typed
'   between two accesses, the bytes keep the takes' shifts only (declared).
' - 641-642 start as an unexpanded VIC-20's (0, 16: its start of memory, $1000) and take the shifts;
'   VKB(12), the byte a shift brings in from 643, is that VIC-20's 0 (its top of memory's low byte).
'
' Strings: its chip declares them (l1_contract.CHIPS 'strings'). At its home (the VIC-20) a link cuts
' this library off, its strings and its heap start with it, and the PRG is the raw build's.
DEFINT A-Z
DECLARE FUNCTION VKGET$ ALIAS "KEYQ_GET"
DECLARE FUNCTION VKSET ALIAS "KEYQ_SET" (QUEUE AS STRING)
DECLARE SUB VKCUR ALIAS "GFX_CURSOR" (BYVAL COL AS INTEGER, BYVAL ROW AS INTEGER)
DECLARE FUNCTION VKTXI ALIAS "GFX_TEXTINFO" (BYVAL N AS INTEGER)
DECLARE SUB VKLOAD ALIAS "LOAD" (NAM AS STRING, BYVAL DEV AS INTEGER, BYVAL SA AS INTEGER)
DIM SHARED VKB(12), VKN, VKT, VKON, VKNOP

SUB VICKEYNW (R, V)
    VKSYNC
    N = V AND 255                          ' (BPOKE's byte, as at home)
    IF N > 12 THEN ERROR 5                 ' (ILLEGAL QUANTITY: the VIC-20 would read its pointers)
    VKN = N
    VKPUB
END SUB

FUNCTION VICKEYNR (R)
    VKSYNC
    VICKEYNR = VKN
END FUNCTION

SUB VICKEYSW (R, V)
    IF R < 0 OR R > 11 THEN ERROR 5        ' (a FOR's address past 631-642: the VIC-20's pointers)
    VKSYNC
    VKB(R) = V AND 255
    IF R < VKT THEN VKPUB                  ' (a key the target holds: its queue again)
END SUB

FUNCTION VICKEYSR (R)
    IF R < 0 OR R > 11 THEN ERROR 5
    VKSYNC
    VICKEYSR = VKB(R)
END FUNCTION

' Where the program ends (l1_contract.CHIPS 'end'; a CHIP_END call, deleted at home): END or its last
' line (VKEND), NEW (VKNEW). With keys still waiting, the restricted prompt takes them, as VIC-20
' BASIC's prompt would (the plan's part 4; oracle.json's e1-e5, n5, n6, q5): RETURN, READY. and
' RETURN, then each line through the home's own line input (LINE INPUT: the logical line under the
' cursor at RETURN; SHIFT-RUN/STOP expanded). It carries out LOAD"name",8 and RUN only:
' - LOAD prints SEARCHING FOR, LOADING and READY. and ends the line, as in direct mode; the file is
'   read at the RUN that follows (the LOAD native: chained to, started afresh), so a missing file or
'   a disk error shows there, not at the LOAD line (declared);
' - RUN with no LOAD before it runs this program again from its start, its variables cleared (QB's
'   RUN: CLR_RESET, the stack emptied, then the program's start -- never a call from inside here);
'   after NEW, no program: the line, then READY. and RETURN, as an empty program's end;
' - a LOAD no RUN follows, LOAD with another device or ,8,1, a program line, anything else:
'   UNIMPLEMENTED COMMAND (QuickBASIC's 73) when it runs.
' A queue past the target's (11 or 12 keys, the typed loaders): the SHIFT-RUN/STOP among them is the
' editor's to expand, and every key is already queued (the VIC-20 drops typed keys at 10 or more), so
' the library does what the editor would: the keys before it echoed, then LOAD, the cursor back where
' the input began, RETURN RUN RETURN waiting; RETURN then reads the logical line from its start. A
' tail a line needs with no 131 in it is UNIMPLEMENTED COMMAND (no corpus program has one). A key
' typed by hand meanwhile lands after RETURN RUN RETURN, where the VIC-20 drops it (declared).
SUB VKEND
    VKPROMPT
END SUB

SUB VKNEW
    VKNOP = 1
    VKPROMPT
END SUB

SUB VKPROMPT
    VKSYNC
    IF VKFULL = 0 THEN EXIT SUB           ' (no line waiting: the program ends, and the target's
                                          ' BASIC takes any keys, as the VIC-20's would)
    PRINT
    PRINT "READY."
    LDED = 0
    DO
        VKSYNC
        IF VKFULL = 0 THEN EXIT DO        ' (no line left: the keys ran out)
        VKLINE
        LINE INPUT L$
        LN = LEN(L$)
        P = 1
        DO WHILE P <= LN
            C = ASC(MID$(L$, P, 1))
            IF C = 32 OR C = 58 THEN
                P = P + 1
            ELSEIF C >= 48 AND C <= 57 THEN
                ERROR 73                  ' (a program line: a compiled program has no listing)
            ELSE
                K = VKWORD(L$, P, "LOAD")
                IF K > 0 THEN
                    PK = P + K
                    VKLD L$, PK, NAM$
                    PRINT                         ' (the KERNAL's message starts with RETURN: a
                    PRINT "SEARCHING FOR "; NAM$  '  row left empty after the line's own; xvic c1)
                    PRINT "LOADING"
                    PRINT "READY."
                    LDED = 1
                    EXIT DO               ' (a LOAD in direct mode ends the line)
                END IF
                K = VKWORD(L$, P, "RUN")
                IF K = 0 THEN ERROR 73
                IF LDED THEN VKLOAD NAM$, 8, 0
                IF VKNOP = 0 THEN RUN
                PRINT "READY."            ' (after NEW: an empty program's end)
                EXIT DO
            END IF
        LOOP
    LOOP
    IF LDED THEN ERROR 73                 ' (a LOAD no RUN followed: L1's LOAD can't load alone)
END SUB

' Whether the keys waiting hold a line: a RETURN, or a SHIFT-RUN/STOP (its LOAD and RUN).
FUNCTION VKFULL
    VKFULL = 0
    LAST = VKN - 1                        ' (a FOR's limit: an INTEGER first)
    FOR I = 0 TO LAST
        IF VKB(I) = 13 OR VKB(I) = 131 THEN VKFULL = 1
    NEXT
END FUNCTION

' The keyword W$ at P in L$, in full or by BASIC's abbreviation (its first letters, the last shifted:
' L{O} is LOAD, R{U} RUN): the characters it takes, or 0.
FUNCTION VKWORD (L$, P, W$)
    VKWORD = 0
    WL = LEN(W$)
    FOR I = 1 TO WL
        IX = P + I - 1
        IF IX > LEN(L$) THEN EXIT FUNCTION
        C = ASC(MID$(L$, IX, 1))
        IF C >= 96 AND C <= 127 THEN C = C + 96    ' (as the screen reads it back: $60-$7F, $C0-$DF)
        WC = ASC(MID$(W$, I, 1))
        IF C <> WC THEN
            WS = WC + 128                 ' (the letter shifted: an INTEGER first)
            IF I > 1 AND C = WS THEN VKWORD = I
            EXIT FUNCTION
        END IF
    NEXT
    VKWORD = WL
END FUNCTION

' LOAD's arguments from P: "name",8 (the device 8 only; ,8,1 and anything else refused).
SUB VKLD (L$, P, NAM$)
    LN = LEN(L$)
    Q = P
    DO WHILE Q <= LN AND MID$(L$, Q, 1) = " "
        Q = Q + 1
    LOOP
    IF Q > LN OR MID$(L$, Q, 1) <> CHR$(34) THEN ERROR 73
    Q1 = Q + 1                        ' (a sum: an INTEGER first)
    E = INSTR(Q1, L$, CHR$(34))
    IF E = 0 THEN E = LN + 1
    NL = E - Q1
    NAM$ = MID$(L$, Q1, NL)
    R$ = ""
    E1 = E + 1
    FOR I = E1 TO LN
        IF MID$(L$, I, 1) <> " " THEN R$ = R$ + MID$(L$, I, 1)
    NEXT
    IF R$ <> ",8" AND LEFT$(R$, 3) <> ",8:" THEN ERROR 73
END SUB

' Before each line: the queue's tail into the target's queue where there's room; a 131 in the tail
' resolved as the editor would (above).
SUB VKLINE
    IF VKN > VKT THEN VKPUB
    P = -1
    LAST = VKN - 1
    FOR I = 0 TO LAST
        IF P < 0 AND (VKB(I) = 13 OR VKB(I) = 131) THEN P = I
    NEXT
    IF VKN <= VKT OR (P >= 0 AND P < VKT) THEN EXIT SUB
    IF P < 0 THEN ERROR 73
    IF VKB(P) <> 131 THEN ERROR 73
    C0 = VKTXI(6)
    R0 = VKTXI(7)
    LAST = P - 1
    FOR I = 0 TO LAST
        PRINT CHR$(VKB(I));
    NEXT
    PRINT "LOAD";
    VKCUR C0, R0
    VKB(0) = 13
    VKB(1) = 82
    VKB(2) = 85
    VKB(3) = 78
    VKB(4) = 13
    VKN = 5
    VKPUB
END SUB

' The keys waiting become the storage's first VKN; the target's queue takes VKT of them.
SUB VKPUB
    P$ = ""
    LAST = VKN - 1                ' (a FOR's limit: an INTEGER first)
    FOR I = 0 TO LAST
        P$ = P$ + CHR$(VKB(I))
    NEXT
    VKT = VKSET(P$)
END SUB

SUB VKSYNC
    IF VKON = 0 THEN
        VKON = 1
        VKB(11) = 16
    END IF
    Q$ = VKGET$
    L = LEN(Q$)
    ' the keys taken: the fewest that leave what's waiting starting with the rest of what was
    TKN = 0
    DO WHILE TKN < VKT
        REST = VKT - TKN
        IF REST <= L THEN
            SAME = 1
            FOR I = 1 TO REST
                IX = TKN + I - 1
                IF VKB(IX) <> ASC(MID$(Q$, I, 1)) THEN SAME = 0
            NEXT
            IF SAME THEN EXIT DO
        END IF
        TKN = TKN + 1
    LOOP
    ' a SHIFT-RUN/STOP the editor took: it put LOAD RETURN RUN RETURN in place of the whole queue
    ' (the VIC-20's ROM: the count set to 9, the 9 keys copied in), so what waited past the target's
    ' keys is gone too (xvic: the typed shape's count one past its last key, 198 = 0 at the next start)
    LAST = TKN - 1                    ' (a FOR's limit: an INTEGER first)
    FOR I = 0 TO LAST
        IF VKB(I) = 131 THEN VKN = VKT
    NEXT
    ' each the VIC-20's shift: the count's bytes down one
    FOR S = 1 TO TKN
        LAST = VKN - 1                ' (a FOR's limit: an INTEGER first)
        FOR I = 0 TO LAST
            VKB(I) = VKB(I + 1)
        NEXT
        VKN = VKN - 1
    NEXT
    VKT = VKT - TKN
    ' the keys typed since: in at the count's position while it's under 10
    FIRST = VKT + 1               ' (a FOR's start: an INTEGER first)
    FOR I = FIRST TO L
        IF VKN < 10 THEN
            VKB(VKN) = ASC(MID$(Q$, I, 1))
            VKN = VKN + 1
        END IF
    NEXT
    ' within what the target holds, its queue
    FOR I = 1 TO L
        IX = I - 1
        VKB(IX) = ASC(MID$(Q$, I, 1))
    NEXT
    VKT = L
    IF VKN < L THEN VKN = L
END SUB
