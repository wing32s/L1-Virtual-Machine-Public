# 8. Services

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

A runtime provides a machine's facilities to bytecode through a few instructions and many natives. This chapter says what each service is; how a machine provides it is that machine's journey book (L1 → C64, with the Plus/4 as a variant). Every native's exact contract is in the [native reference](../technical_specs/native_reference.md), and its machines column says where it runs.

## 8.1 Characters

**At run time, characters are the machine's own.** WRITE's byte, a string's bytes and a typed key are the running machine's codes: PETSCII on the Commodores, ATASCII on the Atari. No runtime routine converts text.

**Conversion happens before the program runs.** An object's text is in the [L1 text code](../technical_specs/text_code.md), or in runs kept in the listing's own encoding, every byte marked. The link converts it once to the machine's codes (plan B, 4.1). A computed `CHR$` or `ASC` crosses between the listing's numbering and the machine's through a table the linker proves (step 2).

**L1 assumes no US-ASCII** (plan B step 2c's rules, in the text code's last section):
- a character is its declared encoding plus its code;
- encodings are named in the contract;
- a conversion keeps the source's byte positions;
- letters and case belong to the source dialect;
- fonts are data;
- every fallback is reported, or refused with `--strict`;
- text typed while the program runs stays native.

XLAT translates bytes between a PC text file's ASCII and the Commodore screen's mixed-case codes. QuickBASIC's text files use it. On a machine whose letters are ASCII's (the Atari) there is nothing to translate, so it does nothing, and LINE_IN and LINE_OUT leave a line's letters alone.

## 8.2 Console output

There is one **current output channel**, the screen unless CHKOUT redirected it. WRITE (one byte), PRINTI (an integer, chapter 5), PRINT_STR (a 0-terminated buffer), STR_PRINT (a string), PRINT_PACKED (a compressed literal), PRINT_ZONE (to the next zone of a width the program gives, counted from where the line starts) and PRINT_COMMA (PRINT_ZONE's 10) all write to it.

**The screen** is a grid of character cells with a cursor; its size is the machine's (the C64's and Plus/4's 40 by 25, the Atari's 40 by 24 with a two-column margin). A byte written to it is a character placed at the cursor, which moves on and wraps at the line's (or text window's) right edge, the screen scrolling at its bottom; or one of the text code's controls, which acts as its name says ([text_code.md](../technical_specs/text_code.md)): RETURN to the next line's start (reverse video off), CLR clears and homes, HOME, the four cursor moves, RVS and OFF, INST and DEL, the case-set switches and the colors. Where every row is a line of its own (no home's editor policy links them, below), a row is a line at its longest, and INST and DEL follow the Commodore editors' rules for one: INST does nothing when the row's last cell isn't a space or the cursor is on it, and DEL at a row's start blanks the last cell of the row above and puts the cursor there (on the window's top row, nothing).

**The screen editor's logical lines: the home's policy.** The source environment decides the editing; the destination gives the display (the plan). A program off its home prints in its home's screen (a text window of that size) under its **home's editor policy**, fixed at link time from the contract's HOMES (`lines`); a program sets none itself. Four measured properties describe a policy:

| Property | VIC-20 | C64 | Plus/4 | Atari |
|---|---|---|---|---|
| the most rows in a logical line | 4 (88 characters) | 2 (80) | 5 or more | 3 (114) |
| a scroll with a wrapped line at the top | by logical line | by logical line | by physical row | by logical line |
| exactly the width printed, then RETURN | a blank linked row | the same | no blank row | a blank linked row |
| RETURN and the cursor keys | follow the links | the same | the same | by physical row |

Under a policy whose lines link: (1) printing past a row's end links the next row while the line is shorter than its longest, else goes on to the next line; (2) RETURN goes to the row after the whole logical line; (3) a scroll moves the top logical line out whole; (4) CLR resets every link; (5) DOWN, and RIGHT past a line's end, go to the next logical line; (6) a line read (8.3) is the logical line under the cursor; (7) DEL and INST work on the whole logical line, its rows' cells one run: DEL takes the cell left of the cursor, the rest moving left across the links and the last cell blank (at a continuation row's start, the row above's last cell goes); INST puts a space at the cursor when the line's last cell is a space and the cursor isn't on it, the rest moving right. INST when the line's last cell isn't a space does nothing; below the line's longest the KERNALs open a row instead (the VIC-20's $E839, read, not measured), which isn't reproduced (declared). (8) SHIFT-RUN/STOP, 8.3.

**Who reproduces which policy.** Only the VIC-20's is built off its home: on the reference, the C64 and the Plus/4 (each printing it in the C64's or the Plus/4's own text engine, since neither machine's editor gives it). A C64 program on the C64 has its KERNAL's own editor; on the Plus/4 it has the Plus/4's, its blank row and scroll differing (LSR 3, declared). The C64's policy is the reference's too; the Plus/4's and the Atari's are specified, not built. **The bench and the C++ interpreter reproduce no logical lines:** their console text never reaches their cells (8.7). That is a declared limit, never a pass: the logical-line fixtures are outside their profile, reported by name. [L1-8.2-1]

**PRINT_PACKED** text prints a literal stored compressed. The object's header names its **pair table** (`pack_table`, an offset past the code's end, [l1_file_spec.md](../l1_file_spec.md)): two bytes `lo` and `hi`, then the left halves of the codes `lo` to `hi`, then their right halves. The literal is bytes up to a 0. A byte from `lo` to `hi` whose left half isn't 0 stands for a pair: its left half, then its right half, each printed the same way in turn; any other byte is a character. A link for another machine translates the characters and gives each pair a code no character uses. Where they need a wider range than the table had, it writes a new table into the program's low data and the header's `pack_table` names it: a runtime reads the table where the header says. GET_COLUMN reads the cursor's column as the machine counts it: from the line's start on a Commodore, and from the screen's edge on the Atari (its two-column margin included, as its own programs see it).

## 8.3 Console input

GETIN pushes the key waiting, or 0, and never waits; STR_GET does the same as a string, and GET_TIMEOUT waits up to n jiffies. INPUT_STR reads a typed line into a buffer, and INPUT_FLOAT_FIELD and INPUT_TEXT_FIELD then read its fields; INPUT_TEXT_FIELD's rules (what ends a field, quotes, spaces, what after a closing quote is a field that isn't one, whether a comma is left for the caller) are the program's, so one language's INPUT reads a comma as the end of a field and another reads the rest of the line. Its field may be written in place over the line it reads, behind its own start, so a language that checks every field before it assigns any keeps them all in the line. These read the **current input channel**, the keyboard unless CHKIN redirected it. A line typed at the keyboard is echoed on the screen as it is typed, then RETURN, as every machine's screen editor does. How it is edited, and what is read back, is the program's editor's: a listing's, its home's (a Commodore's reads back the logical line the cursor is on when RETURN is pressed, its rows linked as its home's policy links them (8.2), from where the input began if it began on that line, so the cursor moved onto other text reads that text; the line ends at its last character that isn't a space); a QuickBASIC program's or one with no home's, an **input field**, which keeps the line typed in a buffer of its own: the screen shows it, wrapping where the screen's width says, but text on the screen that wasn't typed is never read, and the line is the buffer as typed, its trailing spaces kept. An input field holds 255 characters (INPUT_STR's buffer then 256 bytes; a key past it is dropped), a home's editor its own line's length. A runtime whose screen editor is the program's (the C64's for a C64, C128 or Plus/4 listing) may leave the line to it; elsewhere it edits the line itself. Only the keyboard is edited: a file or another device is read as it is. The Atari reads its keyboard through its OS: a typed line through the screen editor E:, a key through the keyboard device K: when the OS has one waiting.

The **keyboard queue** holds the keys typed ahead, which GETIN, STR_GET and INPUT_STR take first, oldest first; INPUT_STR takes them up to a RETURN, echoed as typed keys are, and leaves the rest waiting. KEYQ_GET writes the keys waiting, as a string, to its destination slot (`*dst`, as STR_GET does), without taking them; KEYQ_SET replaces them, as many as the queue holds; KEYQ_TAKE takes the oldest and appends a refill of at most one byte in one step, so a key typed meanwhile can't come between them. With none waiting KEYQ_TAKE gives -1 and leaves the queue as it is, its refill not appended; a refill longer than one byte is ILLEGAL QUANTITY, raised before anything is taken. A key typed joins the queue at its end while it holds fewer than its capacity, and is otherwise dropped. Each machine's queue is its own: a Commodore's is its KERNAL's, ten keys; the reference's, the bench's and C++'s hold ten ahead of their scripted keys and lines. The interpreter sees whole queues only: where a source machine kept its queue in memory, and what it left past the keys waiting, is a source library's to model. The Atari's isn't specified yet.

**SHIFT-RUN/STOP** (key 131) taken by a Commodore home's editor while it reads a line replaces the keys waiting with `LOAD`, RETURN, `RUN`, RETURN, the keys after it lost (the VIC-20's $E605-$E611, measured: a queue of `A`, 131, `B` reads `ALOAD` and leaves `RUN` and RETURN waiting). GETIN and STR_GET give 131 as it is, and an input field has no such key. What the keys then do once the program has ended is the restricted prompt's (the keyboard plan, part 4). [L1-8.3-1]

## 8.4 Files and devices: handles

**An object opens a device by kind, not by number** (plan B step 4). **FILE_OPEN** kind mode name size pushes a **handle**: an opaque, nonzero number for this device or file.

| Kind | Device | Modes |
|---|---|---|
| 1 | the keyboard | 0 |
| 2 | the screen | 0 |
| 3 | the printer | 0, or 1 for its lower-case set |
| 4 | a disk file named `name`: plain text, no drive and no type | 0 read, 1 write (replacing it), 2 append, 3 random with `size`-byte records |

**A disk file's modes, the file there or not:**

| Mode | The file exists | The file is missing |
|---|---|---|
| 0 read | read from its start | FILE NOT FOUND |
| 1 write | replaced: its old contents are gone | created |
| 2 append | written after its end | created |
| 3 random | its records kept; any record read or written | created |

These are L1's meanings on every machine. A runtime makes its file system give them:
- a Commodore drive refuses `,A` on a missing file, so the C64's runtime opens the file again to write;
- a Commodore listing's `"NAME,S,W"` replaces the file, where the drive alone would refuse an existing one.

TOO MANY FILES and DEVICE NOT PRESENT are errors too. The errors are the machine's to number (chapter 7).

**A handle is used the way a channel is:**
- CHKOUT and CHKIN make a handle the current output or input channel; CLRCHN restores the console;
- everything that prints or reads (8.2, 8.3) then uses it;
- CLOSE releases the handle;
- the text-file natives LINE_IN, LINE_OUT and FILE_EOF take a handle, and so do the random-access natives REC_GET, REC_PUT and REC_LOF;
- 1 and 2 are the keyboard's and the screen's own handles on a machine whose console needs no file.

**What a handle is, is the machine's.**
- On a Commodore it is a KERNAL logical file the runtime picks (2-13; a disk file's secondary address is the same number). The runtime builds the drive's name (`"@0:NAME,S,W"`, `",L,"` and the length) and owns the command channel.
- On the Atari (the Atari's I/O, part 2) the console's handles are 1 and 2. A file or the printer opens through its OS (CIO) on the first free IOCB of #1-#6, and the handle is the IOCB's number + 2 (3-8), so six are open at once, and a seventh is TOO MANY FILES. A disk file is `D:` and the name as DOS 2 takes it (capitals, `NAME.EXT`); the printer is `P:`. The modes are AUX1 4 (read), 8 (write), 9 (append) and 12 (random: update), and a missing file appended or opened for records is created. CIO's errors are reported by their names where L1 has one (170 FILE NOT FOUND, 138 and 139 DEVICE NOT PRESENT, 161 TOO MANY FILES); any other is reported as the Atari's own number, as Atari BASIC reports it. The run's end closes every file, as Atari BASIC's END does (DOS writes a file's last sector only at CLOSE).
- A CP/M runtime would map the same calls onto BDOS: open, make, random read and write, file size.

**Machine-specific forms** remain for what has no portable kind; an object that uses one carries the machine-specific flag:
- the raw **OPEN** file device secondary name: a Commodore's device numbers, for its command channel, tape, RS-232 or relative files by DOS syntax;
- **LOAD, SAVE and VERIFY:** a Commodore's program files.

**Text files** hold their bytes as written. LINE_OUT ends a line with RETURN and a line feed (13 10, a PC's text file, for QuickBASIC's); a PRINT to a file ends it with RETURN, which the link has made the machine's own (13 on a Commodore, the end of line 155 on the Atari, 8.1). LINE_IN and INPUT_REC read a line up to either, a line feed after a RETURN being part of the line end; the Atari's end of line ends one too, so a file Atari BASIC wrote reads. A byte read with GET, or written with WRITE, is the file's byte as it is. After opening a file to read, a producer MUST call FILE_EOF with reset 1, so the handle forgets a closed file's state (a runtime may reuse its number). [L1-8.4-1]

**Random files** (mode 3) hold records of `size` bytes, numbered from 1. A record never written reads as zeros, and LOF (REC_LOF) counts the bytes up to the last record ever written, whatever padding the drive keeps. A Commodore drive reaches a record by number (a relative file). Atari DOS 2 reaches a byte only by NOTE and POINT, a sector and an offset, so the Atari's runtime goes back to the file's start (NOTE'd at open) and reads past the records before it: a record far into a file is slower to reach. A record past the end is appended, after zeros for the records between, since DOS 2's update mode can't make a file longer.

READST pushes the last I/O status byte, which only I/O changes: its bit 6 (64) set once a read has reached a file's end, as a Commodore's (on the Atari, with the byte DOS 2 marks as the file's last, its status 3). Before a program's first I/O it is the machine's own (on a C64, 64: the end of the program's own load from disk). REL_GET, REL_PUT, REL_LOF and DISK_STATUS are retired: their ordinals are kept, and a link refuses them.

## 8.5 The clock

The clock counts **jiffies**, sixtieths of a second, on every machine. TI_GET reads it as a float, TI_STR and TI_STR_SET as six digits HHMMSS, and TIME_WAIT and GET_TIMEOUT wait n jiffies. It wraps at 24 hours (5,184,000 jiffies), as a Commodore's does; TI_STR_SET takes exactly six digits, each pair at most 99 (as Commodore's ROM: `TI$="006000"` is an hour).

Each runtime converts its own tick:

- **The C64 and the Plus/4:** the KERNAL's jiffy clock, 60 a second on PAL and NTSC machines alike.
- **The Atari:** RTCLOK counts frames: 60 a second on NTSC, 50 on PAL. A PAL machine (GTIA's `$D014` AND `$0E` = 0, the XL OS's own test) reads it times 6/5 and waits 5/6 as many frames, so a second is 60 everywhere. Its resolution there is a fiftieth of a second.

## 8.6 Colors

A color's meaning is its **palette**, tagged on the constant like a character's code page (family `A`, [type_spec.md](../technical_specs/type_spec.md)). L1's portable colors are indices into VGA's default 256-color palette, QuickBASIC's; a listing's own colors keep their machine's palette (a C64 listing's COLOR is the VIC-II's).

The link maps each tagged color to the running machine's palette, on the host:

- **the same palette:** left alone, so a C64 listing is byte-identical on a C64;
- **a constant color:** the machine's nearest by weighted RGB distance, written into its `LIC`;
- **a computed color:** its COLOR_TO_NATIVE call deleted (the same palette) or made a lookup in a 256-byte table, after MOD 256.

The link reports each mapped color. COLOR_SET and GFX_COLORS then take the machine's own color numbers. A machine's palette is **fixed** (the C64's 16, the TED's 121, the Atari's 128: mapped to the nearest) or **programmable** (VGA's 256 of 262,144, the Amiga's 32 of 4,096: a register loaded with each color the program uses, built with those ports).

## 8.7 Sound, the screen and the controllers

These are the portable library's: SND_* for sound (notes, sequences, filters, BASIC 7.0's SOUND, PLAY and TEMPO), GFX_* for the text screen and its window, and JOY_* and CP_* for joysticks and the control ports (docs/PortableLibrary). Their arguments are the library's units (notes, Hz, milliseconds, VGA colors: 8.6), each machine mapping them onto its chips. A machine whose chip lacks a channel or a color does what the library's specification says: the call does nothing or takes the nearest.

**A source chip's own terms.** A source written for one machine's chip keeps its parameters as written, in a native keyed by that chip, as a character keeps its code page: SND_TED for the TED's sound, GFX_COLOR_TED and GFX_GETCOLOR_TED for its colors; SND_SID and SND_FILTER_SID for the SID's sound and filter, GFX_COLOR_VIC and GFX_GETCOLOR_VIC for the VIC-II's colors; a sequence's SIDNOTE for a note in the SID's own number. The chip's own machine plays them as they are. Every other machine gives the nearest it can, with its real clock: a sound carries its pitch in L1's portable unit beside the chip's value, hertz x 4, and a color is a palette-tagged mark the link maps. A pitch is read at its chip's NTSC clock, and a counted duration at NTSC's sixtieths of a second, on every machine. The units' formulas are registered in `l1_pitches.py`, beside the palettes, with the approximation a machine without a SID gives its filter's cutoff. A machine that keeps no record of a chip's state gives back what the program last set (GFX_GETCOLOR_TED). [L1-8.7-1]

**A cell's code.** What a screen's cells hold is the machine's own **screen code**, not its character code: the Commodores' (the same on the VIC-20, the C64 and the Plus/4, two case sets) or the Atari's internal codes, each with reverse video in bit 7 (LSR 2's screen sets). A listing's screen code is tagged with its set, as a character is with its code page (a SCREEN_VALUE or SCREEN_CALL value mark), and the link maps it by glyph to the running machine's set: a Commodore listing on another Commodore is unchanged, and on the Atari each code takes the glyph's own code, or, with no equal, a code of its own that is reported. The reference's cells are the Commodores' screen codes, in the case set the object was made for.

**A cell, written and read.** GFX_SETCELL writes a cell's code and color, the machine's own numbers, and its auxiliary value, and GFX_GETCELL reads any of them back; column and row count from the screen's corner, not the text window's. Any half given as -1 is kept (a code written alone keeps the color and the auxiliary value), a value past 0-255 is ILLEGAL QUANTITY, a cell off the screen is dropped and reads as a space (32) on the screen's background, and the cursor, the window and reverse video are untouched. A listing's POKE to its home's screen or color RAM becomes one of them. Printed text lands in the cells too, as each machine's screen editor puts it there, so a cell read where text was printed gives that character's code: the reference models it, its printed character's code the one the C64's policy prints it as (`l1devices.py`). Two kinds of runtime keep less, declared: the Atari's text screen shows one color for every character, so it keeps its cells' colors unseen, each starting as the color its text shows, and reads them back; the bench and the C++ interpreter have a console and no screen, so they keep 40 by 25 cells of their own, starting as a C64's (spaces in light blue, on blue), that console text never reaches. [L1-8.7-2]

**A cell's state.** A cell's auxiliary value is the program's state, opaque to L1: its source library says what it means (a VIC-20 listing's whole color RAM nibble, its multicolor bit included). Whatever moves a cell's code moves its auxiliary value with it (a scroll, INST, DEL); a character printed, echoed or inserted takes the **ink**, a cell cleared the **clear value**, both the editor's policies a source library sets (GFX_EDITPOLICY), as its home has them; a read gives it back exactly, whatever the screen shows for it. **The cursor is an overlay, never a cell's state:** a cell reads the same with the cursor shown on it, hidden or moved away (the Atari's OS shows its cursor by flipping the code in screen memory, so its runtime reads and writes the code the OS keeps for that cell). A runtime keeps all of this only where a program needs it. [L1-8.7-3]

**A cell's glyph.** What a cell shows is its code's glyph in the **font** shown: eight rows of eight pixels, top to bottom, bit 7 the leftmost, a set bit in the cell's color, the rest its background. Fonts 0 and 1 are the machine's own (upper case and graphics; lower and upper case), read only, their codes 128-255 the reversed glyphs of 0-127; font 2 is the program's, 256 glyphs, starting as a copy of font 0. GFX_FONTSELECT shows one of the three, and every cell on the screen changes with it at once; GFX_GLYPHROW writes a row of font 2, and a cell showing that glyph changes at once if font 2 is shown; GFX_GETGLYPHROW reads a row of any of them. A glyph is named by the code a cell holds for it, the machine's own screen code, so a listing's code is mapped by the link (8.7, a cell's code) before it names a glyph. Fonts 0 and 1 are read from the machine's own ROM, never from a copy L1 carries, so the same character may be drawn differently from machine to machine: a listing's text already is, before it changes any glyph, and a source library copying its home's font gets its target's (declared, with the count of glyphs that differ). Where font 2 lives is each machine's own, and so is what its case switch does while font 2 is shown (the C64 places font 2 so that its own switch behaves as the VIC-20's does). The reference has no ROM: its fonts 0 and 1 are a **synthetic font**, row *r* of code *c* (0-127) in font *f* being (*c* + 16*r* + 64*f*) MOD 256 and code *c* + 128 that row inverted (255 minus it), so a program's copy of a font is checked as a copy. Any argument past its range is ILLEGAL QUANTITY, checked before anything is written. A runtime keeps a font of its own only where a program uses one. [L1-8.7-4]

## 8.8 What the runtime must provide

On every machine it claims, a runtime MUST provide the console output, the console input (the keyboard: 8.3), the clock, the string heap and the float arithmetic: the fundamental services. [L1-8.8-1] A runtime still links each one only into a program that uses it. It MUST provide every other service its natives' records claim for that machine, and stop with UNIMPLEMENTED COMMAND where a record says the service is stubbed. [L1-8.8-2]

## 8.9 Numbers to a picture

NUM_PICTURE and NUM_PICTURE_E print a number, laid out by a **picture**, to the current output, as PRINT_STR prints. They take the number's **numeral**: its decimal text, 0-terminated in a buffer, as FLOAT_TO_STR or INT_TO_STR writes it. They also take the picture (a string's slot) and the **characters** (a string's slot): the **fill**, **separator**, **point** and **money** sign. The characters are `" ,.$"`, except for the first n, which the string's n characters replace; a null slot address or an empty string leaves all four, and characters past the fourth are ignored. No machine and no dialect is in this service: a front end maps its own format language (BASIC 3.5's PRINT USING, QuickBASIC's, a printf) onto pictures. [L1-8.9-1]

**The picture** is a string of these characters. Each is one position of the output, except `E`, which is four: [L1-8.9-2]
- `#`: a **digit position**;
- `$`: the **money position**, at most one: a digit position that makes room for the money sign, which floats to just before the number's first digit (below);
- `,`: a separator;
- `.`: the **point**, at most one;
- `+` or `-`: the **sign position**, at most one: `+` prints `-` or `+`, and `-` prints `-` or the fill;
- `E`: the **exponent**: `E`, its sign and two digits. It occurs exactly once in NUM_PICTURE_E's picture, after its last digit position, and never in NUM_PICTURE's.

A picture has at least one `#`. Its **width** is its number of positions. B and A are its `#`s before and after its point (all of them are before it when it has none); the money position is neither. Any other character is reserved for a later version: another overflow policy (this version's only one is stars), an alignment, a longer exponent. A producer MUST pass only a picture like this, to the native that matches it (with or without `E`). A runtime need not check.

**The numeral** is text of this form: any spaces; an optional `-`; digits with at most one `.` among them, at least one digit; optionally `E`, `+` or `-`, and digits. FLOAT_TO_STR's and INT_TO_STR's texts are of this form; a producer MUST pass no other. The natives round the numeral's own decimal digits, never a binary value behind it, so a numeral and a picture always give the same text: digits past the numeral's last are 0, and a picture can show no more of a number than its numeral holds. Let D be its digits without leading zeros (`0` if there are none: zero). Let P (signed) be how many of them come before its point, with its E notation applied; P is 0 for zero, so zero prints as a fraction does. Let N say whether it is negative (zero never is, whatever its sign), and let m be 1 when N and the picture has no sign position, else 0. Its **kept digits** are the first n digits of a digit sequence (0s past its end), **rounded**: when the sequence has an (n+1)th digit of its own (not a 0 past its end) and it is 5 or more, the kept digits plus 1 (all 9s become 1, then 0s). [L1-8.9-3]

**NUM_PICTURE** (no exponent): the sequence is D, after −P 0s when P < 0, and v is the larger of P and 0. Keep v + A digits, rounded; a carry out of the first puts a 1 first and adds 1 to v. The **blanks** are B − v. The picture gets **stars** when that is negative, or when m and the blanks are 0, or when m and the blanks are 1 with A and v both 0. Otherwise, when v is 0 and the blanks less m are more than 0, one blank becomes a **zero** (a 0 before the point). [L1-8.9-4]

**NUM_PICTURE_E** (an exponent): for zero, every digit is 0, the exponent is 0 and there are no blanks. Otherwise r = B − m: stars when r < 0, or when r and A are both 0. The exponent is P − r. The sequence is D: keep r + A digits, rounded; a carry out of the first gives 1 then 0s, as many, and adds 1 to the exponent. Stars when the exponent is past 99 or −99. The blanks are B − r, and there are no zeros. [L1-8.9-5]

**Stars** are the picture's width of `*`, whatever the fill. Otherwise a money position adds one zero, and each of the picture's characters prints, in order: [L1-8.9-6]
- `,`: the separator once a digit, a zero or the money sign has printed, else the fill;
- `.`: the point;
- `+`: `-` if N, else `+`; `-`: `-` if N, else the fill;
- `E`: `E`, the exponent's sign (`+` for 0) and its two digits;
- a digit position (`#` or `$`): a blank while any remain, then a zero while any remain, then the next kept digit (`0` past the last).
  - A blank is the fill, except the last blank when the picture has no sign position: it first prints each `,` right after it as the fill, passing over it, then `-` if N, else the fill.
  - A zero is the money sign for the first one, if the picture has a money position, else `0`.
