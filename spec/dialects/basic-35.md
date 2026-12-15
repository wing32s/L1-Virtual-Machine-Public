# Commodore BASIC 3.5 to L1

> **Specification:** LSR 4, *Commodore BASIC 3.5 to L1*, version 1.0 (Public Review). Normative. [The registry](../README.md).

**What a Commodore BASIC 3.5 listing means in L1.** BASIC 3.5 is the Plus/4's BASIC (and the Commodore 16's): BASIC V2 with 50 more keywords, for structure, errors, sound, graphics, the disk and the editor. A 3.5 front end reads a listing and writes an L1 object ([LSR 1](../../docs/L1_Book/README.md)). This document says what that object must do. **The Plus/4 decides:** it is BASIC 3.5's home (LSR 1, the book 9.8), and where this document and a real Plus/4 disagree, the Plus/4 is right and this document has a bug.

**It builds on [LSR 3](basic-v2.md).** BASIC 3.5 keeps V2's 76 keywords, and each means what LSR 3 says unless a rule below says otherwise. LSR 3's rules are not repeated here; a rule that changes one names it.

**This is the language's meaning, not the Plus/4's conventions everywhere.** A 3.5 program's rules are 3.5's on every machine: how it computes, and the form of what it reads back. Its numbers are the machine's float package's, and its display is each machine's own (LSR 1, the book 9.8). The object prints exactly the Plus/4's text on the Plus/4. On any other machine it prints the same, but for LSR 1's declared differences and the ones this document lists (a sound's pitch and a color are the nearest the machine has).

The words MUST, MUST NOT, SHOULD and MAY are used as in [PROCESS.md](../PROCESS.md). Each rule has an ID, `[B35-n-k]`. The [dialect suite](#12-conformance) checks each rule; the coverage report shows which program checks which rule.

**How the suite checks a rule:** each suite program runs on the Plus/4's own ROMs (processor-runners' `run64`, through the reference implementation, boots its KERNAL and BASIC 3.5 and types RUN), and its text, or for a program marked `screen` its final screen, is the program's expected text. A front end's object for that program, run on L1, must print the same.

**The reference front end** is the reference implementation (its 3.5 dialect, `--dialect=3.5`). Where it doesn't yet do what a rule says, the suite records it as a known failure (xfail), listed in [section 13](#13-the-reference-front-ends-known-differences).

## 1. The listing

- A listing is as LSR 3's section 1 says (BV2-1-1 to BV2-1-5): its line numbers, its notation for keys, `?` for PRINT. [B35-1-1]
- Its keywords are V2's 76 and BASIC 3.5's 50: RGR, RCLR, RLUM, JOY, RDOT, DEC, HEX$, ERR$, INSTR, ELSE, RESUME, TRAP, TRON, TROFF, SOUND, VOL, AUTO, PUDEF, GRAPHIC, PAINT, CHAR, BOX, CIRCLE, GSHAPE, SSHAPE, DRAW, LOCATE, COLOR, SCNCLR, SCALE, HELP, DO, LOOP, EXIT, DIRECTORY, DSAVE, DLOAD, HEADER, SCRATCH, COLLECT, COPY, RENAME, BACKUP, DELETE, RENUMBER, KEY, MONITOR, USING, UNTIL, WHILE. They are found as the Plus/4's tokenizer finds them, in its table's order, anywhere outside a string, a REM's text and a DATA item: `DOG=1` is `DO G=1`, a syntax error. A word that isn't one of them is part of a name: `BANKS`, `PLAYER`, `SLEEPY` and `WIDTHS` are the variables BA, PL, SL and WI. [B35-1-2]

## 2. The program model

- The program model is LSR 3's section 2 (BV2-2-1 to BV2-2-10), but for B35-2-2 and B35-2-3. [B35-2-1]
- `ER` and `EL` are the last trapped error's number and line: -1 and 65535 before there is one. They are BASIC 3.5's, not variables: `ER=5` is a SYNTAX ERROR. `DS` and `DS$`, the disk's status, are reserved too (section 10). [B35-2-2]
- READ of an item that isn't a number into a numeric variable is TYPE MISMATCH, reported at the READ's line (V2: SYNTAX ERROR at the DATA's line, BV2-2-8). [B35-2-3]

## 3. Statements

V2's statements are LSR 3's (section 3), with BASIC 3.5's own forms below. **The L1 column is informative**, as in LSR 3.

| Statement | The reference front end's L1 | Checked by |
|---|---|---|
| IF ... THEN ... ELSE | the condition, BNZ to the first ELSE on the line | B35-3-2 |
| DO, LOOP, WHILE, UNTIL, EXIT | branches, as FOR's | B35-3-3 |
| TRAP, RESUME | TRAP_SET, RESUME; ER, EL, ERR$ from ERR_INFO, ERR_STR | B35-3-4 |
| GETKEY | STR_GET in a loop | B35-3-5 |
| RESTORE n | the DATA pool's pointer set | B35-3-6 |
| MID$(...) = | STR_MIDSET, its length the source's | B35-3-7 |
| SOUND | SND_TED, its parameters as written and its pitch in L1's hertz x 4 beside them (SND_TED_HZ for a computed value) | B35-3-8 |
| VOL | SND_VOLUME | B35-3-9 |
| COLOR | GFX_COLOR_TED, its color a TED-palette mark | B35-3-10 |
| GRAPHIC 0, SCNCLR | GFX_SCREEN, GFX_CLEAR | B35-3-11 |
| CHAR | GFX_CHARAT, a PRINT, GFX_CHAREND | B35-3-12 |
| AUTO, DELETE, RENUMBER | ERR_RAISE of DIRECT MODE ONLY | B35-3-13 |
| TRON, TROFF | TRACE; a statement marker at every statement start | B35-3-15 |
| PRINT USING, PRINT# USING | A literal format taken apart when compiling: its text as PRINTs, each number NUM_PICTURE or NUM_PICTURE_E with its field's picture, each string its blanks and characters; a computed format through a routine the front end puts in that program | B35-3-16 |
| PUDEF | A hidden string of the four characters, passed to each NUM_PICTURE (CLR and RUN empty it: `" ,.$"`) | B35-3-17 |

- V2's statements do what LSR 3's section 3 says (BV2-3-1 to BV2-3-11). [B35-3-1]
- `IF c THEN ... ELSE ...`: a false IF goes on after the first ELSE of its line (`:ELSE` or `ELSE`), or to the next line if there's none; a true one runs its THEN part and, reaching an ELSE, skips the rest of the line. `ELSE n` goes to line n. [B35-3-2]
- `DO [WHILE c | UNTIL c]` ... `LOOP [WHILE c | UNTIL c]` repeats while (or until) its conditions say; either end MAY have one. EXIT leaves the innermost DO, going on after its LOOP. [B35-3-3]
- `TRAP n` sends an error that a statement then raises to line n instead of stopping the program, setting ER and EL. `RESUME` runs the statement that failed again, `RESUME NEXT` the one after it, `RESUME n` goes to line n. `TRAP` with no line turns trapping off, and an error then stops the program. [B35-3-4]
- `GETKEY v$` waits for a key and takes it (GET waits for nothing). [B35-3-5]
- `RESTORE n` sets READ to the first DATA item at or after line n; line n must exist. [B35-3-6]
- `MID$(t$,p[,l])=s$` writes into t$ from position p, t$ keeping its length. BASIC 3.5 loses l (its `exten3.src` keeps it where evaluating s$ overwrites it), so the count written is s$'s whole length, or, when s$ is a concatenation, the length of the outermost `+`'s left operand: `MID$(T$,1,9)="XX"+("YYY"+"Z")` writes 2 characters, and `""+B$` writes none. A count that runs past t$'s end is ILLEGAL QUANTITY. l is evaluated all the same. [B35-3-7]
- `SOUND v,f,d`: voice 1 or 2 plays a square wave, voice 3 is voice 2 playing noise; f, 0 to 1023, is the Plus/4 TED's tone register; d, 0 to 65535, is how many of the Plus/4's interrupts it lasts, counted as on an NTSC Plus/4: sixtieths of a second on every machine (L1's standard for timings), 0 silencing the voice. A SOUND waits until its voice's last sound has ended. Anything else is ILLEGAL QUANTITY. On the Plus/4, f is written to the TED as it is; another machine plays the same pitch, read at the NTSC TED's clock, as near as its chip can. [B35-3-8]
- `VOL n`, 0 to 8, is the TED's volume for every voice; past 8, ILLEGAL QUANTITY. [B35-3-9]
- `COLOR s,c[,l]`: source s is 0 the background, 1 the foreground (and the text color), 2 and 3 the multicolors, 4 the border; c is a Plus/4 color, 1 to 16, and l its luminance, 0 to 7 (7 if left out). Anything else is ILLEGAL QUANTITY. The color is the TED's `l * 16 + c - 1`: exact on the Plus/4, the nearest color elsewhere (LSR 1, the book 8.6). [B35-3-10]
- `GRAPHIC 0` is the text screen; `SCNCLR` clears it. [B35-3-11]
- `CHAR s,x,y,t$[,r]` on the text screen puts t$ at column x, row y of the whole screen, as PRINT would print it (its control codes act), and leaves the cursor after it. A text window doesn't move it, and its reverse argument r does nothing there: BASIC 3.5 dropped it ("doesn't work", 1983); a `{RVS}` in t$ still reverses. A column past 39 or a row past 24 is ILLEGAL QUANTITY. The suite compares CHAR by the screen: BASIC 3.5 doesn't print it through CHROUT. [B35-3-12]
- AUTO, DELETE and RENUMBER edit the listing: in a running program each is DIRECT MODE ONLY when it runs. [B35-3-13]
- A word that isn't BASIC 3.5's is a SYNTAX ERROR when its statement runs, as BV2-3-11 says: `SLEEP 1` (BASIC 7.0's) is the variable SL and a syntax error on a Plus/4. [B35-3-14]
- `TRON` turns the trace on and `TROFF` off. While it is on, each statement prints `[n]` before it runs, n its line, with no spaces, to the current output (CMD's device too). That is every statement BASIC 3.5 runs as one: each between colons, the part after THEN (not THEN n's jump), IF ... GOTO's GOTO, the statement after ELSE that a false IF runs, an ELSE a true IF's THEN part reaches, a loop's statements on each pass, a GOSUB's. A null statement (`::`) prints nothing. TRON itself isn't traced; TROFF is. [B35-3-15]
- `PRINT [#f,] USING f$; v [, v ...] [;]` prints its values to the **format** f$: text with **fields**. Each value goes into the next field, the format's text before it printed as it is; at the format's end the search goes on from its start. After the last value comes the format's text up to its next field or its end (not going round), then a RETURN unless the statement ends with `;`. [B35-3-16]
  - **The next field:** from just after the last field (the format's start, for the first value), each character is printed until a field starts. A field starts at a `#`, or at one of `+ - . = >` when the characters after it, passing over any `. = >`, reach a `#` before the format's end; otherwise that character is printed. In the text after the last value, a `+ - . = >` whose search reaches the format's end isn't printed.
  - **A field** runs from its start while its characters are:
    - `,`;
    - `+` or `-`: its sign (a second is a SYNTAX ERROR);
    - `.`: its point (a second is a SYNTAX ERROR);
    - `#`, `=` or `>`: a digit position (`=` and `>` also align a string);
    - `$`: the first, its money sign; any other, a digit position;
    - four up-arrows (the listing's `^`): its exponent. Fewer is a SYNTAX ERROR. The field ends after them, with the next character in it if that is a sign (a second sign is a SYNTAX ERROR).

    Any other character ends it. Its width is its number of characters.
  - **A number** goes into its field through L1's NUM_PICTURE, or NUM_PICTURE_E with an exponent (LSR 1, the L1 book's 8.9), from its STR$ text, with PUDEF's characters (B35-3-17). The field's **picture** is the field with each `=` and `>`, and every `$` after the first, written `#`, and its four up-arrows written `E`. So a number is rounded half up to the field's places; a negative number with no sign in the field takes a digit position for its `-`; one below 1 gets a 0 before the point where there's room; with `^^^^` the digits fill every position before the point (one fewer for a `-`) and the exponent matches; one that doesn't fit, or an exponent past E+99, fills the field with `*`.
  - **A string** is printed in its field's width: blanks (spaces, not the fill) first, then its characters, then blanks to the width, all cut to the width. The first blanks are none, except for `>`, the width less the string's length, and for `=`, half of that, rounded up.
  - **Errors:** an empty format, or one with no `#`, is a SYNTAX ERROR before any value is evaluated. A field's own SYNTAX ERROR comes when its value is reached, after its value is evaluated and the format's text before it is printed.
- `PUDEF s$` sets the fill, separator (comma), point and money characters that PRINT USING passes to NUM_PICTURE: s$'s 1 to 4 characters replace the first of the current ones, `" ,.$"` at the start; empty, or longer, is ILLEGAL QUANTITY. CLR and RUN put back `" ,.$"`. [B35-3-17]

## 4. Functions

| Function | The reference front end's L1 | Checked by |
|---|---|---|
| DEC, HEX$, INSTR | STR_DEC, STR_HEX, STR_INSTR | B35-4-2 |
| ERR$ | ERR_STR | B35-4-3 |
| JOY | CP_GETLINES and a table | B35-4-4 |
| RCLR, RLUM | GFX_GETCOLOR_TED | B35-4-5 |

- V2's functions and operators are LSR 3's section 4 (BV2-4-1 to BV2-4-6). [B35-4-1]
- `DEC(h$)` is the number h$'s up to four hexadecimal digits make (spaces skipped), `HEX$(n)` n, 0 to 65535, as four hexadecimal digits, and `INSTR(a$,b$[,n])` where b$ first starts in a$, from position n (1 to 255; 0 is ILLEGAL QUANTITY), or 0; an empty b$ is 0. [B35-4-2]
- `ERR$(n)` is error n's message, for n from 1 to 36 (BASIC 3.5's numbers: V2's 1 to 30, then 31 CAN'T RESUME, 32 LOOP NOT FOUND, 33 LOOP WITHOUT DO, 34 DIRECT MODE ONLY, 35 NO GRAPHICS AREA, 36 BAD DISK); 0 is ILLEGAL QUANTITY. On another machine n is that machine's own number for the error, as ER is (LSR 1, the book 7.2). [B35-4-3]
- `JOY(n)` is control port n's joystick: 0 at rest, 1 (up) to 8 (up and left) going clockwise, plus 128 while its button is held. [B35-4-4]
- `RCLR(s)` is COLOR source s's color, 1 to 16, and `RLUM(s)` its luminance, read from where BASIC 3.5 keeps them (the TED's registers, its own fg and mc1) on the Plus/4; on another machine, what COLOR last set, the Plus/4's power-on colors before that. [B35-4-5]

## 5. Numbers

- Numbers are LSR 3's section 5 (BV2-5-1, BV2-5-5), with the Plus/4 as the home: there, arithmetic, the functions and number printing MUST give the Plus/4's results for the suite's programs (its float package is the C64's, Microsoft's). [B35-5-1]
- **BASIC 3.5's integer rule:** a value stored in an integer variable (a `%` variable, an array element, READ and INPUT into one) is rounded down and keeps its low 16 bits, as a two's-complement number: `A%=40000` is -25536, `A%=70000` is 4464, `A%=-.5` is -1. Only -32768 itself is ILLEGAL QUANTITY (BASIC 3.5's AYINT checks for it where V2's checks for everything else). From 2^31 in size a value is its sign: 0, or -1 below zero. [B35-5-2]
- Arithmetic is done in floats, as BV2-5-3 says, and its result stored by B35-5-2: `F%=32767:F%=F%+1` is -32768. A front end MAY use integer instructions where the result is the same. [B35-5-3]
- AND, OR and NOT take their operands by B35-5-2's rule: `32768 OR 0` is -32768, and `-32768 AND 1` is ILLEGAL QUANTITY. [B35-5-4]

## 6. Text: PRINT, INPUT and GET

- PRINT, INPUT and GET are LSR 3's section 6 (BV2-6-1 to BV2-6-6), the Plus/4 the home. PRINT USING is B35-3-16. [B35-6-1]

## 7. Errors

- An error is reported as LSR 3's section 7 says (BV2-7-1 to BV2-7-3): on the Plus/4, `?NAME ERROR IN n`. [B35-7-1]
- The errors are LSR 3's and BASIC 3.5's own: CAN'T RESUME, LOOP NOT FOUND, LOOP WITHOUT DO, DIRECT MODE ONLY, NO GRAPHICS AREA and BAD DISK, raised by name. A program sees them by BASIC 3.5's numbers (ER, ERR$) on the Plus/4 and by the machine's own elsewhere. [B35-7-2]

## 8. Machine-specific forms

- PEEK, POKE, SYS, WAIT and USR use the Plus/4's addresses, as LSR 3's BV2-8-1 says for the C64's: USR calls the routine at $0501-$0502. The object is marked machine-specific. [B35-8-1]
- Files are LSR 3's BV2-8-2: Commodore's devices, opened by kind. [B35-8-2]
- LOAD, SAVE and VERIFY are the Plus/4's, as BV2-8-3 says for the C64's; in a program VERIFY prints nothing (no `OK`). [B35-8-3]

## 9. Not supported

- NEW in a program ends it, as END does (BV2-9-1's rule). LIST, CONT, HELP and MONITOR are not supported in a compiled program: there's no listing to list or point at, no stopped program to continue, and no machine-code monitor. A front end MUST compile a listing that has them, and each such statement is a SYNTAX ERROR when it runs, with a compile warning that names it. [B35-9-1]

## 10. Not yet

- These are BASIC 3.5's, and a front end MAY not compile them yet. One that doesn't MUST refuse a listing that uses one, naming the word, rather than compile it to something else:
  - bitmap graphics: GRAPHIC 1 to 4, DRAW, BOX, CIRCLE, PAINT, LOCATE, SCALE, GSHAPE, SSHAPE, RGR, RDOT;
  - KEY as a statement (a function key's text);
  - the disk: DIRECTORY, DSAVE, DLOAD, HEADER, SCRATCH, COLLECT, COPY, RENAME, BACKUP, and DS and DS$.

  The reference front end refuses each so. [B35-10-1]

## 11. The object

- The object's text is the listing's, in the registry's `petscii` encoding (BV2-10-1): a front end MUST NOT translate it to the target's codes. [B35-11-1]
- The object MUST be one LSR 1 lets a producer write, and so pass `l1check` (BV2-10-2). [B35-11-2]

## 12. Conformance

**A 3.5 front end conforms to LSR 4** when, for each program of the dialect suite, its object:
1. passes `l1check`;
2. links for the Plus/4;
3. prints the program's expected text exactly on the Plus/4 build (its final screen, for a `screen` program), and the same, but for LSR 1's declared differences, on the reference interpreter (`conformance/reference/l1ref.py`).

A program marked `skip` for an implementation is not run there (the manifest says why). A known failure (xfail) is reported as one.

**The dialect suite** is the safe corpus's 3.5 programs (a sample program, CC0, its manifest's `b35` versions): BASIC 3.5's own, and V2 programs as BASIC 3.5 runs them. The expected texts come from the Plus/4's own BASIC 3.5 (`python the toolchain --expected`).

**The claim's runner:** `python the toolchain --dialect b35 --claim FILE`, as LSR 3's.

## 13. The reference front end's known differences

Each is a rule above that the reference implementation doesn't yet follow, with the suite program that shows it (xfail), or a difference no program's text can show. Each fix is its own plan.

| Rule | What the reference front end does | Program |
|---|---|---|
| B35-2-3 | READ of a word into a number reads 0 (with V2's, BV2-2-8: the READ-of-a-word plan) | test_read_word |
| B35-5-4 | AND, OR and NOT truncate an operand and keep its low 16 bits: `-32768 AND 1` is 0, and `-.5 AND 1` 0 (with V2's, BV2-5-4) | test_logic_range |
| B35-5-2 | Integer arithmetic whose result is exactly -32768, stored in a `%` variable, isn't refused; nor is -32768 stored in an integer array element | none yet |
| B35-4-3 | `ERR$(37)` to `ERR$(41)` are L1's own messages for its errors past BASIC 3.5's (BEND NOT FOUND ...), where the Plus/4 says ILLEGAL QUANTITY | none yet |
| B35-3-8, B35-3-9 | A SOUND's volume reaches the TED at the next interrupt, and between sounds the TED's volume reads 0 (L1's sound engine owns the register): PEEKs of the TED's sound registers differ for that jiffy, the sound doesn't | (no text) |
| B35-3-8 | On a PAL Plus/4 a SOUND lasts its count of interrupts, 50 a second; the reference front end's lasts sixtieths on every machine, as an NTSC Plus/4's (L1's standard for timings, October 29, 2026) | (no text) |
| B35-3-16 | Values separated by `;` (`PRINT USING F$;1;2`) are a SYNTAX ERROR before the statement prints anything; the Plus/4 prints the first value, then stops | none yet |
| B35-3-16 | BASIC 3.5 leaves the format's temporary string behind when a format's rest ends with + - . = or >, or when an error stops PRINT USING: a few such statements later it is FORMULA TOO COMPLEX. The reference front end's doesn't | (no text) |
| B35-11-1 | The object names `petscii`: a Plus/4 listing's color codes keep their codes, exact on the Plus/4; elsewhere they are the C64's colors, until the registry migration names `petscii-ted` | (no text) |
