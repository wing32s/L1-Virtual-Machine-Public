# 9. Conformance

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 9.1 The fixtures

[conformance/](../../conformance/README.md) holds the **baseline 2 fixtures**: each an L1 object and the exact console text it must print, with a manifest of the machines it is claimed for and the instructions and natives it covers. They need nothing from this repository but the objects and the texts.

## 9.2 Claiming baseline 2: a consumer

An implementation **conforms to L1 baseline 2 on a machine** when:

1. it runs every fixture claimed for that machine and prints exactly its text (trailing newlines aside);
2. it refuses, or stops with SYNTAX on, every byte the [instruction reference](../technical_specs/opcode_spec.md) doesn't mark implemented (chapter 2);
3. it provides, or refuses, each native as its record claims for that machine (chapter 6).

An instruction or native with a passing fixture on a machine is **supported** there. One with no fixture is implemented, but not proven by this suite. The [baseline page](../L1_baseline.md) lists each, per machine, with the fixture and the run that proves it.

## 9.3 A reference interpreter

[conformance/reference/l1ref.py](../../conformance/reference/l1ref.py) is a small L1 interpreter in Python, written from this book and the contract file alone. Its floats are binary64 cut to six bytes, and its string heap never moves. It runs the portable fixtures whose coverage it implements (all but SYSCALL's, which needs a 6502) and passes them all. It is an example of a consumer, and a check that the book says enough. Writing it found four things the book and contract didn't say, now fixed: the error messages, FLOAT_TO_UINT16's rounding, where DIM_ALLOC's array goes, and which statement RESUME NEXT means.

## 9.4 Evidence

the toolchain --evidence FILE` records, for each fixture and machine:
- the object's SHA-256;
- the interpreter build's identity: its binary's SHA-256, its build features, the git commit and whether the tree had changes;
- the expected and actual text, and the result.

An implementation from elsewhere SHOULD record the same: the fixture's hash, its own build's identity and the text it printed. [L1-9.4-1]

## 9.5 Adding fixtures

A fixture's expected text MUST come from the contract's rule, or from the source language's own behaviour on real hardware or a faithful emulator, never from running the implementation under test. [L1-9.5-1] Where machines legitimately differ, as in a float package's digits or BASIC V2 against BASIC 3.5, there is one fixture per behaviour, each claimed only where it holds, and the contract says which machine does what.

## 9.6 Planned numeric-profile proof

Plan C proposes a separate typed-extension suite and explicit reference profiles before P3's 8088 execution. The current six-byte reference float is a legacy test representation, not an IEEE or MBF conformance backend. The reference loader currently accepts container version 4; Plan B's working format-5 text metadata must be reconciled before the new proof.

Typed evidence must identify contract/container/profile versions, required and reduced capabilities, source-oracle identity, independently specified numeric expectations, exact stored bytes and layout/failure observations. Reference passes establish contract execution on that profile; they do not establish GW-BASIC compatibility or 8088 execution. Existing baseline-1 evidence remains historical evidence for its recorded objects/builds.

## 9.7 A producer's claim

A producer **conforms to L1 baseline 2** when every object it writes passes the [object validator](../../conformance/producer/l1check.py) with no failure (chapter 10's rules), and links for each machine it claims, for the programs it names in its claim. [L1-9.7-1]

Chapter 10's rules that the validator can't see, those checked at run time (10.8), are shown by running the producer's objects: on the reference interpreter, or on the machines it claims, as the fixtures are run.

The evidence a producer records (`l1check.py --evidence FILE`) names, for each object:
- its SHA-256;
- the validator's version and the contract's baseline;
- each failure, by its rule's ID, and whether it links for each machine, and what only a stub provides there.

A producer from elsewhere SHOULD record the same, with its own build's identity. [L1-9.7-2]

## 9.8 A program's home, its values, and each machine's display

L1 makes two promises about one object:
- **the program's rules are its language's:** how it computes, and the form of what it can read back, are the same on every machine, as its dialect's LSR states them (LSR 3 for BASIC V2, for instance). A producer keeps them. A number's value is the machine's float package's (5.2), and that difference can travel: see L1-9.8-3;
- **the display is the machine's:** what only the user sees is shown as that machine shows it, so a program feels made for the machine it runs on. A consumer applies it.

A ported program is like an application moved to another desktop: its menus go where that desktop puts them, but its document doesn't change.

A program's **home** is the machine model its listing was written for: the one its object names (version 7), else the first its dialect's LSR names -- the C64 for BASIC V2, the Atari 400/800 for Atari BASIC. A dialect may have several (BASIC V2's: the C64 and the VIC-20, unexpanded or with 8K added; the contract's `DIALECT_HOMES`), and a listing names its own. Where no home machine runs here, it's the machine standing in for it, which that LSR names. A dialect LSR's expected texts are its home's own BASIC's output.

- **On its home,** an implementation MUST print exactly the expected text: the home's digits, error reports and all. A dialect LSR's rules that name its home machine ("the C64's digits") are rules for this case. [L1-9.8-1]
- **On any other machine,** an implementation MUST print what the home prints, but for the declared differences below. Each of those is the machine's display, or its float package; nothing else may differ. An Atari running a BASIC V2 program reports `ERROR-   3 AT LINE 30` where the C64 reports `?ILLEGAL QUANTITY ERROR IN 30`: the same error at the same line, in each machine's words. [L1-9.8-2]
- **Rules and forms are the dialect's on every machine; numeric results are the machine's.** The dialect decides how arithmetic, comparisons, conversions and errors work, and the form of a number's text as a program reads it (`STR$`) or writes it to a file. The numbers themselves come from the machine's float package (5.2), so they can differ in their last digits, in their range, and in what follows from those: a comparison of two results, the passes a loop with a fractional step makes, the length of `STR$` of a result, an OVERFLOW on one machine and a number on another. A program whose path depends on its numbers' last digits isn't portable. Integers, strings, and numbers that every float package holds exactly (whole numbers within its digits) are the same everywhere, and so is a file that holds only those. [L1-9.8-3]
- **Never silently wrong.** A machine that can't keep a program's meaning, because it lacks a service the program needs, MUST refuse the program when it links, or stop with UNIMPLEMENTED COMMAND where its interpreter has the native but not the service. It MUST NOT run on and print something else. [L1-9.8-4]

**The declared differences** are exactly these. [L1-9.8-5]
- *digits* (the float package): a float's significant digits and its last digits (Commodore's 9-digit binary, the Atari's 10-digit BCD, the reference's binary64: 5.2, 5.5). A result left with only those digits, such as a near-cancelling subtraction, may differ wholly. So may the range, and so where OVERFLOW comes: about 1.7E38 on a Commodore, 1E98 on the Atari.
- *number display:* how PRINT shows a number on the screen or a printer. A machine SHOULD show it in its own BASIC's form: its leading zero (`0.6` on an Atari, `.6` on a Commodore), its exponent's form and where E notation starts (an Atari writes `1000000000` where a Commodore writes `1E+09`), and its digit count. Positions after a number may shift with its width. The separators the dialect prints around a number (Commodore BASIC's space before and after) stay the dialect's. The C64, the Plus/4 and the Atari do, in `FLOAT_PRINT_STR`; the reference and the bench show Commodore's form. A number PRINT writes to a file is a value (L1-9.8-3), in its dialect's form.
- *error reports* and *error numbers:* each machine reports an error, and gives a program its number and its words, as its own BASIC does (7.2). The error and its line are the same.
- *RND:* each machine's own random sequence. A program whose path follows its random numbers is checked by its shape.
- *memory:* how much memory a program gets: whether and where it runs out (the same output up to there), and what FRE says.
- *status:* the I/O status before a program's first I/O.
- *glyphs:* a character the machine lacks shows as the link's reported fallback.
- *margin:* POS and TAB counted from the machine editor's left margin (the Atari's is 2).
- *timing:* a time the program measures from the clock and prints, within 5%.

**A machine-specific object** (1.6: PEEK, POKE, SYS, WAIT, USR, a raw OPEN, LOAD and SAVE) promises nothing off its home. [L1-9.8-6]

Timing, sound as heard, and colors beyond the nearest of each machine's palette are promised nowhere.

A program's suite entry names the differences that it may show (its `tags`: `digits`, `RND`, `margin`...). the toolchain and the toolchain compare a run with its home's text by these rules. The cross-machine promise shows, program by program, which are checked.
