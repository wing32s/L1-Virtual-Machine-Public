# 10. Producing L1

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 10.1 Producers

A **producer** is a compiler, assembler or front end that writes L1 objects. This chapter gathers what a producer must do: the object's own rules (10.2-10.7), and the rules the other chapters give producers (10.8). A producer's claim, and the evidence it records, are chapter 9's (9.7).

**The object validator,** [conformance/producer/l1check.py](../../conformance/producer/l1check.py), checks every rule that can be checked from an object alone, and names the rule each failure breaks by its ID. It is written from this book, the object file and the contract's records, and shares no code with this repository's compiler. The rules that depend on what the program does when it runs (10.8) are checked by running it.

The terms are the object file's ([l1_file_spec.md](../l1_file_spec.md)): the header's fields, the blocks after it, the image. An **instruction start** is an offset where the code's decoding, from offset 0, begins an instruction.

## 10.2 The container

- The file MUST start with the magic `L1OB` and a version of 4 to 7. [L1-10.2-1]
- Every block MUST lie inside the file, in the object file's order, and the image MUST end the file: no bytes after it. [L1-10.2-2]
- The code, the data and the variables MUST come in that order: `code_length <= image_length <= var_offset`. [L1-10.2-3]
- The flags' bit 0 MUST be set exactly when the machine-specific names are present, and bits 1-7 MUST be 0. [L1-10.2-4]
- Each feature name MUST be a build feature the contract names: one an instruction or native record names, or one in its `FEATURES` list. [L1-10.2-5]
- In a version 5 or 6 object, the source charset MUST be one the contract names (`ENCODINGS`) or empty, the case byte 0 or 1, and each size hint's word MUST lie inside the variables. [L1-10.2-6]
- A producer's object MUST be unlinked: its linked-for name empty. A linked object is a machine's, made by a link. [L1-10.2-7]
- A version 7 object's home MUST be a home the contract names (`HOMES`: `c64`, `vic20`, `vic20-8k`, `plus4`, `c128`, `atari800`, `atarixl`, `pc`), one of its dialect's (`DIALECT_HOMES`). A producer SHOULD name the home: the machine model its listing was written for. [L1-10.2-8]

## 10.3 The code

- The code MUST decode, instruction by instruction from offset 0, to exactly `code_length`: no instruction runs past it. [L1-10.3-1]
- Every opcode MUST be a form the [instruction reference](../technical_specs/opcode_spec.md) marks **implemented**: never a placeholder, a retired or an undefined byte (chapter 2). [L1-10.3-2]
- Every branch target MUST be an instruction start: BR's, BNZ's and GOSUB's, their relative forms', NEXT's and FNEXT's, and an L1 procedure's CALL. [L1-10.3-3]
- A LAD data offset MUST lie inside the data or the variables, or at the variables' end (the string heap's start, 1.4). [L1-10.3-4]
- A float slot operation's slot MUST have its word inside the image: the float slot table, at `code_length + low_data`, holds that slot (5.2). [L1-10.3-5]

A short call must select a slot the short-call table has: rule L1-6.2-2.

## 10.4 Relocations

- A relocation's kind MUST be 0 (big-endian) or 1 (little-endian), and its word MUST lie inside the image. [L1-10.4-1]
- A big-endian relocation MUST be on a word operand in the code that can hold an image address (BR's, BNZ's, LAD's, CALL's, GOSUB's, NEXT's, FNEXT's or a LIC's; not LINE's, RELINE's, ENTER's or NATIVE's); a little-endian one MUST be in the data. [L1-10.4-2]
- Every word operand in the code that holds an image address MUST be relocated: BR's, BNZ's, LAD's, GOSUB's, NEXT's and FNEXT's four, and CALL's unless a native-call record binds it. A relocated LIC carries an image address too (a TRAP handler's). [L1-10.4-3]
- A relocated word's value MUST lie inside the image or its variables, or at the variables' end. [L1-10.4-4]

## 10.5 Natives

- A native-call record MUST be on a CALL's operand, with an ordinal the contract has, not retired. [L1-10.5-1]
- The required natives MUST be ordinals the contract has, not retired, and MUST include every native the code calls, by CALL or by slot. [L1-10.5-2]
- The short-call table MUST hold at most 48 natives the contract has, none retired. [L1-10.5-3]

## 10.6 The data

- The float constants' cells MUST fit in low data, and low data in the data: `6 × float_constant_count <= low_data <= image_length - code_length`. [L1-10.6-1]
- A pair table, if `pack_table` names one, MUST lie inside the data, its bounds `lo <= hi` and its `2 × (hi - lo + 1)` halves inside the image (8.2). [L1-10.6-2]

## 10.7 Marks

- A text mark MUST have a kind the object file names (0-4), lie inside the image, and have its kind's shape: TEXT_LIC one byte, a LIC medium's operand; the others in the data; TEXT_PLAIN and TEXT_PRINTED right after a length byte equal to the mark's length. [L1-10.7-1]
- A text mark's format MUST be a registered encoding: the text code (`$50`) or one of the contract's `ENCODINGS`. [L1-10.7-2]
- A value mark MUST be at the instruction its kind needs, with a type of the right family: ERROR_RAISE and ERROR_COMPARE on a LIC, family `$9n`; COLOR_VALUE on a LIC, and COLOR_CALL on a call of COLOR_TO_NATIVE, family `$An`; SCREEN_VALUE on a LIC, and SCREEN_CALL on a (long) call of SCREEN_TO_NATIVE or SCREEN_FROM_NATIVE, a screen set's `$5n` (`$55`-`$57`); CHIP_WRITE, CHIP_READ, CHIP_START and CHIP_END on a CALL into the program's own code (never a native's), family `$Bn`, n a chip the contract's `CHIPS` registers (1.6); CHIP_LIBRARY, at most one, on an instruction after every chip call, family `$Bn`. [L1-10.7-3]

That a mark's text is valid in its encoding is LSR 2's to check.

## 10.8 The rules from the other chapters

The other chapters give producers these rules. Each keeps its text, and its ID, where it is; this table refers to them (an ID in brackets states a rule, one without refers to it), and says how each is checked:

| Rule | What a producer must do | Checked |
|---|---|---|
| L1-3.3-3 | end every procedure that ENTERs with LEAVE | at run time |
| L1-4.3-3 | keep a heap string's pointer only in a root slot across a collection | at run time |
| L1-4.3-4 | pass an allocating native's source strings as slots | at run time |
| L1-5.1-1 | test for a zero divisor before DIV, where the language makes it an error | at run time |
| L1-5.2-1 | never read or write a float cell's bytes | at run time |
| L1-5.4-1 | convert floats by the rule its language needs | at run time |
| L1-6.2-2 | call only slots the short-call table has | `l1check` |
| L1-7.1-1 | use LINE n, not a stepped LINE, wherever a jump arrives | `l1check`: where a branch lands |
| L1-7.1-2 | use no stepped LINE in an object that sets TRAP | `l1check` |
| L1-8.4-1 | call FILE_EOF with reset 1 after opening a file to read | at run time |

One more, from the [native reference](../technical_specs/native_reference.md)'s DIM_ALLOC: a runtime may move the stack down to make room for a run-time array, so a producer MUST NOT hold a stack address, a frame's, across a DIM_ALLOC call. [L1-10.8-1]

"At run time" means a fixture that runs the program shows it, as for a consumer. The coverage report lists each rule with the tests that check it, and those no test checks yet.
