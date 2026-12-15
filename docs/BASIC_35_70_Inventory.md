# BASIC 3.5 and 7.0 inventory: new, modified, and left over from V2

> **Specification:** LSR 4, *Commodore BASIC 3.5 to L1*, version 1.0 (Public Review). Informative. [The registry](../spec/README.md).

Every keyword of Commodore BASIC 3.5 (Plus/4) and BASIC 7.0 (C128), sorted by
category, each marked by how it relates to BASIC V2 and with where the L1
compiler stands. The two HTML catalogs (`docs/BASIC 3.5/`, `docs/BASIC 7.0/`)
hold each command's detailed lowering notes; this page is the index that
spans both dialects.

**Change** is relative to BASIC V2:

- **New**: not in V2.
- **Modified**: a V2 keyword that gained a new form or meaning.
- **Leftover**: inherited from V2 unchanged (section 11).

**L1** is the state of the L1 compiler: *done* (implemented and tested),
*designed*, *planned*, *not yet*, or *front end* (an editing tool, not
compiled into programs).

## Sources

Everything below comes from the machines' own definitions, not from memory:

- **The ROM keyword tables** decide which words each dialect has. BASIC V2 has 76 keywords (C64 ROM, $A09E).
  BASIC 3.5 has 126: V2's 76 plus 50 (Plus/4 ROM, $818E). BASIC 7.0 has V2's 76, 49 of BASIC 3.5's 50 (all
  but RLUM), 9 functions behind the $CE prefix and 35 statements behind the $FE prefix, two of which (QUIT,
  OFF) are reserved but not implemented (VICE's C128 ROMs, `basiclo-318018-04`/`basichi-318019-04`).
- **The C128 System Guide's stars** mark BASIC 7.0 additions, in section 17 (statements, 104 entries) and 18
  (functions, 44). A star on part of an entry (IF/THEN/ELSE, RESTORE, RUN, SYS) means only that form is new.
- **The two HTML catalogs** and the Plus/4 Commands reference (pp. 118-163) cover BASIC 3.5's details.
- **The C128 Programmer's Reference Guide** (reserved words, p. 88) gives the reserved variables: DS, DS$, ER,
  EL, ST, TI, TI$.

Some forms are spelled with V2 tokens, not keywords of their own: GETKEY is GET KEY, GO64 is GO 64, PRINT
USING is PRINT + USING, and MID$ as an assignment is the MID$ token.

## Summary

| | BASIC 3.5 | BASIC 7.0 | Both |
|---|---|---|---|
| New statements and functions | 50 keywords | 91 keywords (+QUIT, OFF unimplemented) | 49 |
| Modified V2 statements | IF (ELSE), RESTORE line, MID$ assignment | the same, plus RUN "file" and SYS registers | |
| Left over from V2 | all 76 | all 76 | |

BASIC 3.5 only: RLUM. BASIC 7.0 only: 42 keywords (sprites, SID music, the D-prefixed DOS wrappers,
windows, C128 memory and speed control, and a few functions).

## 1. Structure and control flow

Pure language: compiles to branches, no interpreter code. Portable to every machine.

**Working 2026-09-30 (confirmed in VICE):** DO/LOOP and ELSE, in the BASIC 7.0 dialect (`basic_frontend.py
--basic7`, `run64.py --basic7`, `Compiler(dialect=BASIC70)`). That dialect has BASIC 7.0's keywords, found
inside names the way a C128 finds them: `DOG` is `DO G`. Keywords not supported yet stop compiling by name
(`BASIC 7.0 DOPEN is not supported yet`). V2 listings compile exactly as before.
a sample program and `test_else.txt` print the same on the C64 and the Plus/4. They also
print exactly what the real BASIC 3.5 ROM prints for the same listings: run64's Plus/4 mode now runs plain
BASIC programs, and `tests/test_basic7.py` compares the two. The same work fixed two V2 bugs:
- `IF X GOTO n:stmt` ran `stmt` even when X was false; a false IF now skips the rest of the line.
- `IF A THEN IF B THEN …` dropped B (Eliza's line 240).

In VICE, the compiled tests pass on the C64 (x64sc) and the Plus/4 (xplus4), and the plain-BASIC versions
give the same output on the Plus/4 and on the C128 (x128, BASIC 7.0). That confirms the ELSE rule
(`OUTER FALSE`) on BASIC 7.0 itself. On the C128, load a plain-BASIC `.prg` with `,8`, not `,8,1`: the
files are built for the Plus/4's BASIC start, $1001, and `,8` lets the C128 move them to its own, $1C01.

**Working 2026-09-30 (confirmed in VICE):** BEGIN/BEND and RESTORE *line*. The rules come from
Commodore's own C128 BASIC source (github.com/mist64/cbmsrc, `BASIC_C128_04/if.src` and `restore.src`):
- A false `IF … THEN BEGIN` skips to the matching BEND, maybe lines later, counting nested BEGIN/BEND and
  skipping quotes and REMs. Then it looks for an ELSE later on the BEND's line, or goes to the next line. So
  the statements after BEND on its line are skipped too.
- An ELSE reached by running the THEN part skips to the end of its line. `ELSE BEGIN` skips to its BEND,
  then to the end of that line. A false IF that runs `ELSE BEGIN … BEND:X` does run X, so the two paths
  differ there.
- BEND itself does nothing. BEGIN anywhere but right after THEN or ELSE is a ?SYNTAX ERROR.
- `RESTORE n` makes READ go on from the first DATA item at or after line n; line n must exist.

IF, ELSE, BEGIN and BEND now compile one statement at a time, the way the ROM runs them, instead of as one
nested IF. That fixed another V2 bug, `IF A THEN IF B THEN X:Y` running Y when B was false, and `THEN n`
is now a single branch, 6 bytes shorter. The compiler reports a missing BEND (?BEND NOT FOUND) and RESTORE to
a missing line before the program runs. `RESTORE` with a computed line number is not supported yet.
a sample program and `test_restore.txt` print the same on the C64 and the Plus/4, and
`test_restore` matches the real BASIC 3.5 ROM. BASIC 3.5 has no BEGIN/BEND, so `test_begin` can only be
checked against a C128: `test_begin_C128_BASIC.prg` is tokenized for BASIC 7.0 (`basic_to_prg.py
--basic7`) and loads at $1C01. In VICE, both tests pass on the C64 and Plus/4 (compiled) and on the C128
(plain BASIC 7.0), so the C128 itself agrees with the compiled BEGIN/BEND results.

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| IF … THEN … ELSE | ✓ | ✓ | Modified | **working (VICE)** | `:ELSE clause`, `ELSE n`, also after IF … GOTO. As in the C128 ROM, a false IF goes to the first ELSE on the line |
| BEGIN / BEND | | ✓ | New | **working (VICE)** | Multi-line blocks for IF/ELSE, rules from the C128 source |
| DO / LOOP / WHILE / UNTIL / EXIT | ✓ | ✓ | New | **working (VICE)** | Compiled like FOR/NEXT; the same meaning in QuickBASIC |
| RESTORE *line* | ✓ | ✓ | Modified | **working (VICE)** | A literal line number; a computed one not yet |
| RUN "filename" | | ✓ | Modified | not yet | Needs a rule for chaining compiled programs |

## 2. Error handling

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| TRAP | ✓ | ✓ | New | **done (simulator)** | `docs/TRAP_RESUME_Design.md`; the same output as the real BASIC 3.5 ROM |
| RESUME [NEXT \| line] | ✓ | ✓ | New | **done (simulator)** | |
| ER, EL (variables) | ✓ | ✓ | New | **done (simulator)** | -1 and 65535 when there's no error; only in the 3.5/7.0 dialect (V2 keeps them as variables) |
| ERR$(n) | ✓ | ✓ | New | **done (simulator)** | Each machine's own message table; the C64 adds 31 CAN'T RESUME |

## 3. Portable utilities, strings and numbers

**Working 2026-09-30 (confirmed in VICE on the C64, Plus/4 and C128):** GETKEY, SLEEP, DEC, HEX$, INSTR, XOR and MID$
assignment, each following Commodore's own source (BASIC_C128_04 `input.src`, `sleep.src`, `dec.src`,
`hexfunc.src`, `instring.src`, `xor.src`, `midequal.src`):
- HEX$ always gives four uppercase digits (`HEX$(10)` is `000A`). DEC skips spaces and allows up to four
  digits 0-9/A-F. XOR works on 16 bits. HEX$ and XOR take 0..65535 and anything else is ?ILLEGAL
  QUANTITY, as the ROMs' GETADR does (a new `FLOAT_TO_UINT16` native, which POKE, WAIT and SYS could use too).
  DEC and XOR return 0..65535, not a signed 16-bit number.
- INSTR(a$,b$[,n]) searches from position n (1..255; 0 is ?ILLEGAL QUANTITY), and an empty b$ gives 0.
- MID$(t$,p[,l])=s$ writes min(l, LEN(s$)) characters from p and never changes t$'s length; going past its
  end is ?ILLEGAL QUANTITY. The C128 changes t$ in place because it copies every string it assigns; here
  strings are shared (`B$=A$`), so t$ gets a new string with the same result.
  **BASIC 3.5 has a bug here:** it keeps the length in a zero-page temp that evaluating s$ overwrites, so a
  real Plus/4 ignores l (`MID$(A$,3,2)="XXX"` gives HEXXX; the C128 gives HEXXO). The compiler follows 7.0.
- GETKEY is GET followed by the KEY token. It waits for each variable's key. KEY on its own is not supported yet.
- SLEEP n waits until TI has counted 60n more. That's 60 a second on every machine: the Plus/4 KERNAL adds a
  tick every fifth jiffy on PAL (`KERNAL_TED_05/patches.src`). Compiled programs don't poll RUN/STOP at all
  yet, so SLEEP can't be broken out of, and a negative n returns at once (the C128 gives ?ILLEGAL QUANTITY).

HEX$, DEC, INSTR and MID$ assignment are native routines, assembled only into programs that use them. XOR,
GETKEY and SLEEP need no new interpreter code. a sample program gives the same output on
the C64, the Plus/4 and the real BASIC 3.5 ROM, and the ?ILLEGAL QUANTITY cases match the ROM too.
`test_utils.txt` (XOR, MID$ with a length, GETKEY, SLEEP) is BASIC 7.0 only. run64 now ticks TI 60 times a
simulated second, so SLEEP and TI can be tested there.

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| GETKEY (GET KEY) | ✓ | ✓ | New | **working (VICE)** | GET in a loop until a key comes |
| SLEEP | | ✓ | New | **working (VICE)** | Waits on TI: 60 a second on every machine |
| PRINT USING, PRINT# USING (USING) | ✓ | ✓ | New | not yet | A formatter; only in programs that use it |
| PUDEF | ✓ | ✓ | New | not yet | Only with PRINT USING |
| DEC(), HEX$(), INSTR() | ✓ | ✓ | New | **working (VICE)** | Small natives, only in programs that use them |
| XOR() | | ✓ | New | **working (VICE)** | A function, not an operator; the VM's own 16-bit XOR |
| MID$(…) = … | ✓ | ✓ | Modified | **working (VICE)** | Honors the length, as 7.0 does (3.5 loses it) |
| POINTER() | | ✓ | New | not yet | A variable's address: memory layout is the machine's |
| KEY | ✓ | ✓ | New | front end | Function-key strings (3.5: 128 characters, 7.0: 246) |

## 4. Text screen and windows

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| WINDOW | | ✓ | New | **working (VICE)** | As the C128 (window.src): checks, then HOME or CLR. The Plus/4's editor's own window; on the C64 the interpreter prints into it. HOME twice ends it |
| RWINDOW() | | ✓ | New | **working (VICE)** | 0 rows - 1, 1 columns - 1, 2 the width (40) |
| SCNCLR | ✓ | ✓ | New | **working (VICE)**, text | Clears the text window. Modes other than 0 come with bitmaps |
| CHAR | ✓ | ✓ | New | **working (VICE)**, text | Text screen: at the window's column and row (as the C128; BASIC 3.5's counts from the screen and drops the window), reverse; matches BASIC 3.5 with no window |

## 5. Graphics

One stable graphics service in L1; each machine supplies its own backend (TED on the Plus/4, VIC-II or VDC
on the C128, a cartridge-style backend on the C64).

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| GRAPHIC | ✓ | ✓ | New | **0 working (VICE)** | 0 (text, clear): done. 1-4 with bitmaps; 5 (the VDC) deferred |
| COLOR source,color | ✓ | ✓ | New | **working (VICE)** | 7.0's sources 0-6, colors 1-16 (the C128's); a third argument is a TED luminance (BASIC 3.5's). On the Plus/4 the 16 are its own color codes' colors. The V2 dialect keeps L1's 5-field COLOR |
| LOCATE, DRAW, BOX, CIRCLE, PAINT | ✓ | ✓ | New | not yet | |
| SCALE | ✓ | ✓ | New | not yet | 3.5: on/off with a fixed 0-1023 range; 7.0: programmable xmax, ymax |
| SSHAPE / GSHAPE | ✓ | ✓ | New | not yet | Bitmap to and from a string |
| WIDTH | | ✓ | New | not yet | Line width |
| RGR(), RCLR(), RDOT() | ✓ | ✓ | New | not yet | Graphics-state queries |
| RLUM() | ✓ | | New | not yet | TED luminance: the one BASIC 3.5 keyword 7.0 dropped |

## 6. Sprites (BASIC 7.0 only)

| Keyword | Change | L1 | Notes |
|---|---|---|---|
| SPRITE, MOVSPR, SPRCOLOR, SPRSAV | New | not yet | Only machines with sprites (C64, C128) |
| SPRDEF | New | front end | An interactive sprite editor |
| COLLISION | New | not yet | Calls a line on a collision |
| BUMP(), RSPCOLOR(), RSPPOS(), RSPRITE() | New | not yet | Sprite queries |

## 7. Sound

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| SOUND | ✓ | ✓ | New | **working (VICE)** | 7.0's form, on the portable sound library: waits for a busy voice, 0 = silence now, waveform and pulse width; the TED converts the SID value. The sweep (dir, m, s) as the C128's interrupt runs it (50 steps a second on PAL); heard in VICE |
| VOL | ✓ | ✓ | New | **working (VICE)** | 0-15 (7.0); the TED's 0-8 by scaling |
| PLAY, TEMPO, ENVELOPE | | ✓ | New | **working (VICE)** | PLAY strings compiled to the library's sequences, timed as the C128 plays them (PAL: 50 Hz, as a PAL C128); strings and ENVELOPE values must be written in the program. See docs/Portable_Library_Implementation.md, Music step 2 |
| FILTER | | ✓ | New | **done (simulator)** | As the C128: FILTER only sets; PLAY's X1/X0 routes the voice and puts the settings on the SID. The TED has no filter: notes over an octave outside the passband are dropped |

## 8. Input devices

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| JOY() | ✓ | ✓ | New | **done** (C64 confirmed in VICE with a controller: directions, fire = 128) | On the portable library's CONTROLPORT GETLINES and a 32-entry table, as the C128 reads the raw lines. JOY(1) is control port 1 |
| POT(), PEN() | | ✓ | New | not yet | Paddles, light pen |

## 9. Disk and files

Most are wrappers over OPEN, PRINT#, CLOSE and the disk command channel, which L1 already has. They should
share one small DOS service.

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| DIRECTORY, HEADER, SCRATCH, RENAME, COPY, COLLECT, BACKUP | ✓ | ✓ | New | not yet | Command-channel operations |
| DLOAD, DSAVE | ✓ | ✓ | New | not yet | Need a rule for what "program" means for a compiled L1 image |
| DS, DS$ (variables) | ✓ | ✓ | New | not yet | Disk status |
| DOPEN, DCLOSE, APPEND, RECORD, DCLEAR | | ✓ | New | not yet | Over OPEN/CLOSE; RECORD is the REL-file P command |
| CATALOG | | ✓ | New | not yet | The same as DIRECTORY |
| CONCAT, DVERIFY | | ✓ | New | not yet | |
| BLOAD, BSAVE, BOOT | | ✓ | New | not yet | Binary files to and from memory |

## 10. Program editing, debugging, and machine control

Editing and debugging commands belong to the editor or host, not to compiled programs.

| Keyword | 3.5 | 7.0 | Change | L1 | Notes |
|---|---|---|---|---|---|
| AUTO, DELETE, RENUMBER | ✓ | ✓ | New | front end | |
| HELP | ✓ | ✓ | New | front end | Could show the failing line from the line markers |
| TRON, TROFF | ✓ | ✓ | New | not yet | A debug-build feature: the line markers already know the line |
| MONITOR | ✓ | ✓ | New | front end | Also in BASIC 3.5 (the Plus/4's TEDMON), which the 3.5 catalog had missed |
| BANK, FETCH, STASH, SWAP | | ✓ | New | not yet | C128 memory banks and RAM expansion only |
| FAST, SLOW | | ✓ | New | not yet | C128 2 MHz mode |
| GO64 (GO 64) | | ✓ | New | not yet | C128 only |
| RREG | | ✓ | New | not yet | Registers after SYS |
| SYS address,a,x,y,s | | ✓ | Modified | not yet | V2's SYS is done; the register form is C128 only |
| QUIT, OFF | | reserved | | n/a | Tokens with no statement in BASIC 7.0 |

## 11. Left over from BASIC V2

All 76 V2 keywords are in both dialects. The unstarred V2 entries in the 7.0 guide confirm they're
unchanged. L1 compiles them all except NEW, LIST and CONT, left out by decision: a compiled program has no
BASIC text for them to act on (`docs/BASIC_V2_Command_Catalog.md`).

- **Statements:** END FOR NEXT DATA INPUT# INPUT DIM READ LET GOTO RUN IF RESTORE GOSUB RETURN REM STOP ON WAIT
  LOAD SAVE VERIFY DEF POKE PRINT# PRINT CONT LIST CLR CMD SYS OPEN CLOSE GET NEW, and GO (as in GO TO)
- **In statements:** TAB( TO FN SPC( THEN NOT STEP
- **Operators:** + - * / ^ AND OR > = <
- **Functions:** SGN INT ABS USR FRE POS SQR RND LOG EXP COS SIN TAN ATN PEEK LEN STR$ VAL ASC CHR$ LEFT$ RIGHT$
  MID$, and π
- **Variables:** ST, TI, TI$

Unchanged in syntax, but behaving the way each machine does:

| Keyword | Difference |
|---|---|
| FRE(x) | In 7.0, x selects a bank (0: program, 1: variables) |
| PEEK, POKE | In 7.0 they act on the bank BANK selected. BASIC 3.5's PEEK reads the RAM under the ROMs (L1's Plus/4 build does the same) |
| USR | The vector is at each machine's own address |
| POS | Counts from the text window's left edge |
| RND(0) | Reads each machine's own hardware clock |

## Implementation order

From the two catalogs, adjusted for what's done since:

1. **Structure, no interpreter code:** DO/LOOP/WHILE/UNTIL/EXIT (shared with the QuickBASIC front end), ELSE,
   BEGIN/BEND, RESTORE line.
2. **Cheap portable utilities:** GETKEY, SLEEP, DEC, HEX$, INSTR, XOR, MID$ assignment.
3. **Error handling:** TRAP/RESUME/ER/EL/ERR$ (done 2026-09-30 in the simulator).
4. **Screen and graphics service:** WINDOW/RWINDOW first (screen width), then GRAPHIC, COLOR, SCNCLR,
   LOCATE, DRAW, BOX, CIRCLE, PAINT, CHAR, SCALE, and the R* queries, with the TED backend.
5. **DOS wrappers:** one command-channel service.
6. **Sound, then sprites:** each behind its machine capability.
7. **Formatter:** PRINT USING/PUDEF.
8. **C128-only controls and editor commands:** when a program or the development environment needs them.
