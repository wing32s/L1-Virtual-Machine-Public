# Commodore BASIC V2 to L1

> **Specification:** LSR 3, *Commodore BASIC V2 to L1*, version 1.2 (Public Review). Normative. [The registry](../README.md).

**What a Commodore BASIC V2 listing means in L1.** BASIC V2 is the C64's BASIC (and the VIC-20's): Microsoft's 6502 BASIC as Commodore shipped it. A V2 front end reads a listing and writes an L1 object ([LSR 1](../../docs/L1_Book/README.md)). This document says what that object must do. **The C64 decides:** it is V2's home (LSR 1, the book 9.8), and where this document and a real C64 disagree, the C64 is right and this document has a bug.

**This is the language's meaning, not the C64's conventions everywhere.** A V2 program's rules are V2's on every machine: how it computes, and the form of what it reads back (`STR$`, a file). Its numbers are the machine's float package's, and its display is each machine's own (LSR 1, the book 9.8). The object prints exactly the C64's text on the C64. On any other machine it prints the same, but for LSR 1's declared differences: that machine's float digits, how it shows a number and reports an error, its random numbers and the rest. A rule below that names the C64's digits, number form or reports is a rule for the C64. An Atari runs a V2 program with its own BCD digits and `ERROR-` reports, and the error and its line are the same.

The words MUST, MUST NOT, SHOULD and MAY are used as in [PROCESS.md](../PROCESS.md). Each rule has an ID, `[BV2-n-k]`. The [dialect suite](#11-conformance) checks each rule; the coverage report shows which program checks which rule.

**How the suite checks a rule:** each suite program runs on the C64's own ROMs (processor-runners' `run64`, through the reference implementation, boots the KERNAL and BASIC V2 and types RUN), and its text is the program's expected text. A front end's object for that program, run on L1, must print the same text. The quirks below are what those texts show.

**The reference front end** is the reference implementation (its V2 dialect). Where it doesn't yet do what a rule says, the suite records it as a known failure (xfail), listed in [section 12](#12-the-reference-front-ends-known-differences).

## 1. The listing

A **listing** is the program as text, as LIST prints it and as type-in listings were published.

- A listing is text, one program line to a line: a line number from 0 to 63999, then the line's statements, separated by `:`. A front end MUST refuse a line number past 63999 (a C64 can't hold one). [BV2-1-1]
- A line number given twice keeps the later line, and the lines run in number order, whatever their order in the text (as typing them in does). [BV2-1-2]
- The listing's characters are the registry's `petscii`, the C64's upper-case and graphics set, and the object names that encoding ([LSR 2](../../docs/technical_specs/text_code.md)). A character the keyboard types as a key (a color, a cursor movement, a graphic) is written as its code in braces, `{147}`, in a string, a DATA item or a REM. In a string it may also be written in the type-in listings' shorthand: a name in parentheses, `(CLR)`, or a count and a name, `(3 DWN)`. The names are `CLR`, `DWN`, `RVS` (or `REV`), `OFF`, the colors `BLK`, `WHI`, `RED`, `CYN`, `PUR`, `GRN`, `BLU` and `YEL`, and the graphics `SHF-Q` and `SHF-S`. Parentheses around anything else are text: `"(FT.)"` is five characters. [BV2-1-3]
- Keywords are found as Commodore's tokenizer finds them: anywhere outside a string, a REM's text and a DATA item, even inside a name. `FORI=ATOB` is `FOR I=A TO B`. `TOTAL=5` is `TO TA=5`, a syntax error. Spaces outside strings mean nothing: `GO TO` is `GOTO`. [BV2-1-4]
- `?` is PRINT (the keyboard's abbreviation; Commodore's tokenizer stores PRINT's token). [BV2-1-5]

LSR 2's brace names (`{CLR}`, `{CBM-P}`) are not yet a listing's notation here: `"{CLR}"` is five characters. Reading them is the registry migration's (the linker and the front ends reading the registry), a later change to this document.

A listing has no length limit per line: LIST prints a typed line's abbreviations in full, so a listed line can be wider than the 80 characters a C64 lets you type.

**A tokenised program** (a `.prg` as SAVE writes it) is not a listing. A front end MAY read one by detokenising it first; the reference front end doesn't yet.

## 2. The program model

- A variable's name counts its first two characters, and its suffix: `ABC` and `ABD` are one variable, `AB`. A name with no suffix is a float, `%` a 16-bit integer, `$` a string. `A`, `A%`, `A$` and the array `A()` are four different variables. [BV2-2-1]
- Every variable starts as 0 or the empty string. RUN, and CLR, set them all so again. [BV2-2-2]
- `ST` is the last I/O operation's status, `TI` the clock in sixtieths of a second since it was set, and `TI$` the same clock as `HHMMSS`; setting `TI$` sets it. [BV2-2-3]
- An array's indices run from 0 to its DIM's size in each dimension. An array used before any DIM is DIM'd 10 in each dimension when first used. An index past the size, or below 0, is BAD SUBSCRIPT (or ILLEGAL QUANTITY, for a negative one). [BV2-2-4]
- An array is sized by the DIM that runs, wherever its line is in the listing: one used first in a line before its DIM's line, after the DIM has run (`10 GOSUB 1000` ... `1000 DIM A(20)`), is the DIM's size. A DIM's size MAY be any expression. [BV2-2-5]
- A DIM that runs when its array already exists, DIM'd or used, is REDIM'D ARRAY. Two DIM statements of one array in different branches are fine when only one runs. [BV2-2-6]
- DATA: every DATA item of the program, in line order, is one list. READ takes the next item, RESTORE goes back to the first, and reading past the last is OUT OF DATA. An item is the text between commas, its leading spaces dropped. A quoted item keeps its commas and spaces. [BV2-2-7]
- READ of an item that isn't a number into a numeric variable is SYNTAX ERROR, reported at the DATA's line. [BV2-2-8]
- DEF FN defines a one-parameter numeric function, once its DEF has run. A call before then, or of an FN no DEF defines, is UNDEF'D FUNCTION. A call keeps its parameter's variable: the variable has its old value again after the call. [BV2-2-9]
- A string is at most 255 characters; making a longer one is STRING TOO LONG. [BV2-2-10]

## 3. Statements

Each statement does what it does on the C64. The table lists the V2 statements, what the reference front end compiles each to (measured: the instructions and natives a statement adds to a program), and the rule or program that checks it. **The L1 column is informative:** a front end conforms by what its object prints, not by the instructions it chooses.

| Statement | The reference front end's L1 | Checked by |
|---|---|---|
| END | HALT (the program's end) | test_control |
| FOR, NEXT | the counter, limit and step in variables; SYS next / fnext (FLOAT_NEXT) | BV2-3-1 to BV2-3-4 |
| DATA, READ, RESTORE | a pool of items in the data; READ_CHECK, VAL | BV2-2-7 |
| INPUT, INPUT# | INPUT_STR, INPUT_FLOAT_FIELD; CHKIN, INPUT_REC | BV2-6-4 |
| DIM | storage in the variables, or DIM_ALLOC for a run-time size | BV2-2-4 to BV2-2-6 |
| LET | an assignment (LET optional) | test_statements |
| GOTO, GO TO | BR | test_statements, test_control |
| RUN, RUN n | CLR_RESET, then the first line or line n | BV2-3-7 |
| IF ... THEN, IF ... GOTO | the condition (FLOAT_COMPARE, SETE...), BNZ | BV2-3-5 |
| GOSUB, RETURN | SYS gosub, SYS gret | BV2-3-6 |
| REM | nothing | every program |
| STOP | PRINT of `BREAK IN n`, HALT | BV2-3-8 |
| ON ... GOTO, ON ... GOSUB | the value once, checked; a comparison per target | BV2-3-9 |
| WAIT | a BPEEK loop with BAND, BXOR | BV2-8-1 |
| LOAD, SAVE, VERIFY | the LOAD, SAVE and VERIFY natives | BV2-8-3 |
| DEF | nothing: each call is the body, inline | BV2-2-9 |
| POKE | BPOKE | BV2-8-1 |
| PRINT, PRINT# | PRINT_STR, printi, FLOAT_TO_STR, PRINT_COMMA...; CHKOUT, CLRCHN | BV2-6-1 to BV2-6-3 |
| CLR | CLR_RESET | BV2-2-2 |
| CMD | CHKOUT, then a PRINT of the rest of the statement | BV2-3-10 |
| SYS | SYSCALL | BV2-8-1 |
| OPEN, CLOSE | FILE_OPEN by kind, CLOSE | BV2-8-2 |
| GET, GET# | STR_GET; CHKIN, CLRCHN | BV2-6-5 |
| NEW | ends the program, as END does | BV2-9-1 |
| LIST, CONT | not supported | BV2-9-1 |

- FOR's variable is a float variable: FOR with an integer one (`FOR J%=1 TO 3`) is a SYNTAX ERROR. FOR evaluates its start, limit and step once. The loop's body runs at least once: NEXT adds the step and goes back while the counter isn't past the limit (above it for a step of 0 or more, below it for a negative step). After the loop, the counter is past the limit. [BV2-3-1]
- NEXT with a name closes that variable's loop, and drops the loops opened inside it. NEXT with no name closes the innermost loop. `NEXT K,J` is `NEXT K:NEXT J`. A loop may have more than one NEXT: whichever runs continues it. [BV2-3-2]
- A NEXT whose variable has no loop running is NEXT WITHOUT FOR. [BV2-3-3]
- FOR with the variable of a loop still running starts that loop again, and drops the loops opened inside it (their NEXT then has no FOR). [BV2-3-4]
- IF's condition is false when it is 0. A false IF skips the rest of its line. `THEN n` and `GOTO n` go to line n. IF of a string expression is undefined in V2 (the result depends on what the expression left behind); a front end MAY refuse it, or raise TYPE MISMATCH, as the reference front end does. [BV2-3-5]
- GOSUB goes to its line, and RETURN goes back to the statement after the GOSUB. A RETURN with no GOSUB is RETURN WITHOUT GOSUB. How deeply GOSUB and FOR nest is the implementation's: the C64's stack holds about two dozen GOSUBs, and an implementation MAY hold more. A program that counts on OUT OF MEMORY at a given depth isn't portable, and the suite doesn't test the depth. [BV2-3-6]
- RUN clears every variable (as CLR) and starts the program again; `RUN n` clears them and goes to line n. [BV2-3-7]
- STOP prints a RETURN, then `BREAK IN n` (n its line), and ends the program. END ends it with nothing printed. [BV2-3-8]
- ON evaluates its value once, as a byte: it is truncated, and a value below 0 or above 255 is ILLEGAL QUANTITY. A value of k goes to the list's k-th line (GOSUB comes back to the statement after the ON). 0, or a value past the list, goes on to the next statement. [BV2-3-9]
- CMD n sends the screen's output to file n, and then PRINTs the rest of its statement there: a bare `CMD n` sends a RETURN. [BV2-3-10]
- A statement that isn't V2 is a SYNTAX ERROR when it runs, not before: the lines before it run. So is any statement whose syntax is wrong. A front end MUST still compile such a listing, and SHOULD say which line will fail. [BV2-3-11]

## 4. Functions and operators

| Function | The reference front end's L1 | Checked by |
|---|---|---|
| SGN, INT, ABS | FLOAT_SGN, FLOAT_INT, FLOAT_ABS | test_floats |
| SQR, LOG, EXP, SIN, COS, TAN, ATN | SQR, LOG, EXP, SIN, COS, TAN, ATN | test_math |
| RND | RND_FLOAT | test_rnd |
| FRE, POS | FRE; GET_COLUMN | test_memory, test_print |
| PEEK, USR | BPEEK; USR | BV2-8-1 |
| LEN, STR$, VAL, ASC, CHR$ | STR_LEN, FLOAT_TO_STR, VAL, STR_ASC, STR_CHR (with CODE_FROM_NATIVE, CODE_TO_NATIVE) | test_strings |
| LEFT$, RIGHT$, MID$ | STR_SUB | test_strings |
| TAB(, SPC( | GET_COLUMN; a cursor right printed for each column on the screen, a space to a file | BV2-6-2 |
| + - * / ^ | FLOAT_ADD, FLOAT_SUB, FLOAT_MUL, FLOAT_DIV, FLOAT_POW (or integer instructions, BV2-5-3) | test_floats, test_integers |
| = < > <= >= <> | FLOAT_COMPARE or STR_CMP, then SETE, SETLT, SETGT | test_floats, test_strings |
| AND, OR, NOT | BAND, BOR on 16-bit values | BV2-5-4 |

- A comparison is -1 when true, 0 when false. Strings compare by their characters' codes, a shorter string first when it begins the longer. [BV2-4-1]
- INT rounds down (`INT(-2.5)` is -3). SGN is -1, 0 or 1. [BV2-4-2]
- STR$ of a number is what PRINT prints for it, without the space after (`STR$(7)` is `" 7"`). VAL reads a number from the string's start and stops at the first character that can't continue it: `VAL("12AB")` is 12, `VAL("X")` is 0. [BV2-4-3]
- MID$, LEFT$ and RIGHT$ take what there is: past the string's end is the empty string, a length past it the rest. A start of 0 for MID$, a negative length, or a count above 255 is ILLEGAL QUANTITY. [BV2-4-4]
- CHR$ takes 0 to 255, ASC a string of one character or more; anything else is ILLEGAL QUANTITY. [BV2-4-5]
- RND(x) for x > 0 is the next number of its sequence, in [0, 1). RND of a negative number reseeds the sequence from it, so the same negative number gives the same sequence. RND(0) takes its number from the machine (the C64: its timers). Only the shape is checked: the numbers are the implementation's. [BV2-4-6]

## 5. Numbers

- A number is a float. On the C64 it's Microsoft's five-byte float package, and arithmetic, the functions and number printing MUST give the C64's results, digit for digit, for the suite's programs. On another machine they are that machine's float package's (LSR 1, the book 5.2 and 9.8). Past the machine's float range is OVERFLOW (the C64's is about 1.7E38), and division by 0 is DIVISION BY ZERO. [BV2-5-1]
- An integer variable (`%`) holds -32768 to 32767. Storing a value outside that is ILLEGAL QUANTITY (`F%=32768`); a fraction is rounded down (`A%=-7/2` is -4). [BV2-5-2]
- Arithmetic is done in floats, including on integer variables: `A%+1` at 32767 is 32768, which is ILLEGAL QUANTITY only when stored in an integer variable. A front end MAY use integer instructions where it can show that the result is the same (a FOR counter whose bounds are integers, an integer variable's increment); these are optimizations, and MUST NOT change what a program prints or which error it stops with. [BV2-5-3]
- AND, OR and NOT work on the 16-bit two's-complement values of their operands, which must be -32768 to 32767 (else ILLEGAL QUANTITY). The result is a number from -32768 to 32767. [BV2-5-4]
- A front end MAY keep floats in the float accumulator or in cells, as it chooses (LSR 1, chapter 5); what a program prints MUST NOT change. [BV2-5-5]

## 6. Text: PRINT, INPUT and GET

- PRINT prints a number with a space before it (or its minus sign) and a space after. On the C64 it prints nine significant digits, and E notation outside 0.01 to 999999999 (`1E+09`, `1E-04`). On another machine, PRINT shows a number as that machine does (LSR 1, the book 9.8: number display); `STR$` stays V2's form everywhere (BV2-4-3). [BV2-6-1]
- In PRINT, `;` joins items, and `,` moves to the next 10-column zone. `TAB(n)` moves to column n if the cursor is before it, and `SPC(n)` moves n columns on. On the screen both move the cursor right over each column, leaving the cells they pass as they were; only to a file do they write spaces (the ROM's TAB( and SPC( step: the C64's $AB3B, the VIC-20's $CB3B, the Plus/4's BASIC 3.5 $90A6). A PRINT that ends with `;` or `,` doesn't end the line. [BV2-6-2]
- PRINT# writes to a file what PRINT would print on the screen, and ends its line with a RETURN alone. [BV2-6-3]
- INPUT prints its prompt and `? `, and reads a line typed in. A line with fewer fields than variables asks for the rest with `?? `; one with more prints `?EXTRA IGNORED`. A field that isn't a number, for a numeric variable, prints `?REDO FROM START` and asks again. A quoted field keeps its commas. INPUT# reads its fields from a file the same way, without prompts. [BV2-6-4]
- GET takes the next key pressed, or the empty string (0, for a numeric variable) if no key is waiting: it doesn't wait. GET# takes a file's next character. [BV2-6-5]
- A counted wait (`FOR J=1 TO 500:NEXT`, an empty loop with constant bounds) takes the time it takes on the C64, and leaves the counter as the C64 leaves it. A FOR loop of GET polls takes its time likewise. Only its time is the C64's: a front end MAY do it as a clock wait. [BV2-6-6]
- A program prints, and reads its INPUT lines, under its **home's screen editor**: a line that wraps links its rows as the home's editor links them, and RETURN, scrolling, the cursor keys, INST and DEL and the line INPUT reads follow the links (LSR 1, the book 8.2: L1-8.2-1). A VIC-20 home's four rows of 22 are its own on every machine that builds it. **Declared:** a C64 program on the Plus/4 has the Plus/4's editor, which leaves no blank row after a line of exactly 40 and scrolls by physical row (measured: of 147 C64 programs that link for the Plus/4, 8 print such lines, none of them differing before their first input); the bench and the C++ interpreter link no lines. [BV2-6-7]

## 7. Errors

- An error stops the program, at the same statement on every machine. It is reported as the machine's own BASIC reports it (LSR 1, the book 7.2 and 9.8). On the C64 that's `?NAME ERROR IN n` on a line of its own, starting a new line only if the cursor isn't at a line's start. [BV2-7-1]
- Each error V2 raises when a statement runs, the object raises, by its name, when that statement runs: BAD SUBSCRIPT, DIVISION BY ZERO, ILLEGAL QUANTITY, NEXT WITHOUT FOR, OUT OF DATA, OUT OF MEMORY, OVERFLOW, REDIM'D ARRAY, RETURN WITHOUT GOSUB, STRING TOO LONG, SYNTAX, TYPE MISMATCH, UNDEF'D FUNCTION, UNDEF'D STATEMENT, and the file errors. A front end raises an error of its own (ERR_RAISE) with its L1 number, tagged as L1's ($90): V2 has no error numbers a program can see. [BV2-7-2]
- An error a front end can find while compiling (a line that won't parse, a GOTO to a missing line, an FN no DEF defines) is still raised only when its statement runs (BV2-3-11). A front end SHOULD warn of it. [BV2-7-3]

## 8. Machine-specific forms

- PEEK, POKE, SYS, WAIT and USR use the addresses of the listing's **home**: the C64 unless the listing names another of V2's homes, the VIC-20 unexpanded (`vic20`) or with 8K added (`vic20-8k`) (LSR 1, the book 1.6 and 9.8; the object names it). A front end compiles them to L1's machine forms (BPEEK, BPOKE, SYSCALL, NATIVE), and the object is marked machine-specific: it runs on its home, and a link for another machine refuses it. The exception is a program whose every PEEK and POKE is at one of its home's chips with a library (the idiom tables, `spec/idioms/`: the VIC-20's VIC and VIAs, its screen and color RAM as cells, reached by a constant base plus an offset, its cursor color, 646, and its keyboard queue, 198 and 631-642, the storage reached by a FOR counter too, an address past it ILLEGAL QUANTITY when it runs; the C64's VIC-II, SID and CIA 1): it takes the chip route, each PEEK and POKE a call of the chip's library, and links anywhere (LSR 1, the book 1.6). WAIT a,m[,x] waits until (PEEK(a) XOR x) AND m isn't 0; on the chip route it reads through the library, at a mapped register only (a shadowed one would wait forever off home). USR calls the routine at 785-786 with its argument (on the VIC-20 too). [BV2-8-1]
- OPEN, CLOSE, PRINT#, INPUT#, GET# and CMD use Commodore's devices: 0 the keyboard, 1 the tape, 3 the screen, 4 and 5 printers, 8 to 11 disks, with the secondary address and file name. A front end opens each through a handle, by kind (LSR 1, the book 8.4), so a file program runs on a machine with the same kind of device. [BV2-8-2]
- **A VIC-20 home** is V2 as the VIC-20's own BASIC runs it, which differs from the C64's in what it prints: PRINT's comma zones are every 11 columns (two to its 22-column line), and an error report starts on a new line even at a line's start and breaks before ` ERROR` (`?DIVISION BY ZERO` / ` ERROR IN 70`). The comma zones are the program's on every machine; the report's form is the machine's display (LSR 1, the book 9.8). The expected texts of a VIC-20 home come from the VIC-20's own ROMs (run64's VIC-20). [BV2-8-4]
- LOAD, SAVE and VERIFY of program files are Commodore's. In a program, LOAD of a program file loads it and runs it from its start, its variables kept. SAVE and VERIFY write and compare the program. A machine with no Commodore program files refuses them. [BV2-8-3]

## 9. Not supported

- LIST and CONT are not supported in a compiled program: it has no listing to list, and no stopped program to continue. A front end MUST compile a listing that has them, and each such statement is a SYNTAX ERROR when it runs, with a compile warning that names it. NEW in a program ends it, as END does: what NEW clears, the program and its variables, is gone once the program ends. A compiled program's executable is not erased, so a RUN typed afterwards at the machine's own BASIC runs it again, where after NEW the VIC-20's runs nothing (measured: the design record) (declared). Where a library takes the keys still waiting when the program ends (the VIC-20's keyboard queue off its home: its restricted prompt), after NEW no program remains for a RUN there until a LOAD. That prompt starts only when a whole line is waiting (a RETURN, or SHIFT-RUN/STOP's LOAD and RUN), and carries out only `LOAD"name",8` and `RUN` (each in full or abbreviated), as the VIC-20's direct mode prints them; anything else is UNIMPLEMENTED COMMAND when it runs, as is a LOAD no RUN follows (declared). Its LOAD reads the file at the RUN that follows, not at the LOAD line, so a missing file or a disk error is reported at that RUN, where the VIC-20 reports it at the LOAD line, before READY.: the prompt is no general equivalent of direct-mode LOAD (declared). RUN with no LOAD before it starts the program again, its variables cleared and its stack empty. [BV2-9-1]

## 10. The object

- The object's text is the listing's, in the `petscii` encoding (BV2-1-3): a front end MUST NOT translate it to the target's codes. The link does that (LSR 2). [BV2-10-1]
- The object MUST be one LSR 1 lets a producer write (the book, chapter 10), and so pass the object validator, `l1check`. [BV2-10-2]

## 11. Conformance

**A V2 front end conforms to LSR 3** when, for each program of the dialect suite, its object:
1. passes `l1check`;
2. links for the C64;
3. prints the program's expected text exactly on the C64 build, and the same, but for LSR 1's declared differences (the book 9.8: a program's `tags` say which it may show), on the reference interpreter (`conformance/reference/l1ref.py`).

A program marked `skip` for an implementation is not run there (the manifest says why: a machine-specific form on the reference, say). A known failure (xfail) is reported as one.

**The dialect suite** is the safe corpus's V2 programs (a sample program, CC0, its manifest's `v2` versions), with the rules each checks (`checks` in the manifest). The expected texts come from the C64's own BASIC V2 (`python the toolchain --expected`).

**The claim's runner:** `python the toolchain --dialect v2 --claim FILE` runs the steps above for the reference front end and writes the evidence: each object's hash, the front end's identity, and each program's result. Packaging it to check another front end, outside this repository, is the spec process's step 5.

## 12. The reference front end's known differences

Each is a rule above that the reference implementation doesn't yet follow, with the suite program that shows it (xfail). Each fix is its own plan.

| Rule | What the reference front end does | Program |
|---|---|---|
| BV2-3-4 | FOR on a running loop's variable keeps the loops inside it: its loops are compiled from the listing's nesting, not a run-time stack | test_for_reuse |
| BV2-2-8 | READ of a word into a number reads 0 | test_read_word |
| BV2-2-6 | An array with one DIM statement is stored before the program runs: its DIM running after the array was used (`A(1)=1:DIM A(20)`) raises nothing. (A DIM that runs twice is REDIM'D ARRAY: its statement keeps a flag.) | none yet |
| BV2-5-3 | Integer arithmetic past 16 bits wraps: `A%+1` at 32767 is -32768 | test_integer_overflow |
| BV2-5-4 | AND, OR and NOT wrap an operand past 16 bits | test_logic_range |
| BV2-8-3 | A program that LOADs itself again keeps its variables; one that LOADs a different program starts it afresh, its variables not kept (a multi-part program's parts built together: the named common block, with QuickBASIC's CHAIN and COMMON) | none yet |
| BV2-2-9 | Only a call that comes before its DEF's line checks that the DEF has run: a call after the line, whose DEF a GOTO skipped, uses the DEF (no UNDEF'D FUNCTION) | none yet |
| BV2-6-6 | Timing is checked by its own tests (the reference implementation), not by the suite's texts | (no text to compare) |
