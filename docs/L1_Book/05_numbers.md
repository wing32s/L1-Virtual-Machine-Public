# 5. Numbers

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 5.1 Integers

Integers are cells, 16-bit two's complement. Baseline 2's rules, the same on every machine:

- **ADD, SUB and MUL wrap** silently: `32767 + 1` is -32768, and `300 * 300` is 24464, the low 16 bits.
- **DIV** is signed and truncates toward zero: `-7 / 2` is -3. **MOD** is the remainder of that division, with the dividend's sign: `-7 MOD 3` is -1. A zero divisor gives 0 for both, with no error. A language whose integer division by zero is an error MUST test for it before DIV. [L1-5.1-1] `-32768 / -1` wraps to -32768.
- **SETE, SETLT and SETGT** compare signed and push 1 or 0. **NOT** pushes 1 for 0 and 0 for anything else (logical). **BAND, BOR and BXOR** are bitwise. **AND and OR** (SYS `$E2`, `$E3`) are logical, but no front end uses them today.
- **LIC** pushes any 16-bit pattern; a negative integer is its two's-complement pattern.

Where a source language's rules differ (BASIC's ?ILLEGAL QUANTITY for `-32768`, QuickBASIC's error 6 on integer overflow), the front end implements them around these instructions. Baseline 2 has no instruction that traps on overflow.

## 5.2 Float cells

A **float** lives in a **float cell**: 6 bytes in memory, in the machine's own format. That's Microsoft's 5-byte float plus a zero byte on the Commodores, and BCD on the Atari. Bytecode MUST NOT read or write a float cell's bytes. [L1-5.2-1] It reaches floats only through the float instructions and natives, which take cell addresses (`float*`) or work on the **float accumulator**:

- **FITOF** loads the accumulator from a popped integer, **FINT** pushes it as an integer, **FLDP** and **FSTP** load and store it through a popped address.
- **The slot operations** (`$C1-$C9` for slots 0-255, `$D1-$D9` for 256-511) load (FLD), store (FST), combine (FADD, FSUB, FSUBR, FMUL, FDIV, FDIVR) or compare (FCMP) the accumulator with a **float slot**.

**The float slot table** is part of the data image, starting at image offset `code_length + low_data`: one little-endian word per slot, each a relocated image address of a float cell. Slot k is the cell its word k names, and several slots MAY name one cell. [L1-5.2-2]

The arithmetic is the machine's: its precision, its range, its rounding. Two machines MAY disagree in the last digit, and on values that look exact. [L1-5.2-3] `COS(0)` is a little under 1 in Microsoft's format, and `EXP(0)` in the Atari's, in each machine's own BASIC too. Out of range is OVERFLOW; dividing by zero is DIVISION BY ZERO.

## 5.3 Float constants

A float constant is stored twice in an object:

- as a **6-byte cell** in the data image (the first `float_constant_count` cells of the data);
- as an **IEEE binary64 value** in the container's metadata, in the same order.

The binary64 value is the portable one. The linker MUST rewrite each cell in the target's format from it, so the same object carries the same constants to every machine, each to its format's nearest value. [L1-5.3-1]

## 5.4 Conversions

There are three rules, and producers MUST pick the one their language needs: [L1-5.4-1]

| Converter | Rule | -3.5 gives | Out of range |
|---|---|---|---|
| FLOAT_TO_INT (native) | rounded down (floor), as BASIC assigns a float to an integer variable | -4 | the machine's BASIC's rule: ILLEGAL QUANTITY on the C64; a wrap on the Plus/4 (BASIC 3.5: `A%=40000` is -25536) |
| FLOAT_TO_INT_SAFE (native), FINT (instruction) | truncated toward zero: subscripts, FOR bounds, ON targets | -3 | ILLEGAL QUANTITY |
| FLOAT_TO_UINT16 (native) | 0 to 65535: an address or a 16-bit argument | | ILLEGAL QUANTITY below 0 or above 65535 |

INT_TO_FLOAT_SAFE and FITOF convert a signed integer exactly. FLOAT_INT is BASIC's INT(): rounded down, and kept a float of any size.

Commodore BASIC rounds subscripts down too. The FLOAT_TO_INT_SAFE rule differs from it only for a negative value that isn't whole, which is an error in a subscript anyway.

## 5.5 Numbers as text

PRINTI prints an integer as BASIC prints a number: a minus sign or a space, the digits, a space. INT_TO_STR writes the same without the trailing space.

FLOAT_TO_STR and FLOAT_PRINT_STR write a float in **the canonical form**, Commodore BASIC's, on every machine (plan B step 6, decision 3):
- a minus sign or a space;
- the float package's significant digits (Commodore's 9, the Atari's 10: the float kind's, plan C);
- fixed notation from .01 up to 1E9, else a mantissa and `E+nn` or `E-nn`;
- no 0 before a leading point, no trailing zeros, no `.0` before the E: .5 is " .5", 0.001 is " 1E-03".

A dialect that writes numbers otherwise restyles the canonical form with **NUM_STYLE** buf style, whose bits are no sign column (1), a 0 before a leading point (2), fixed notation up to 1E10 (4) and a one-digit mantissa written d.0 before an odd exponent (8). Atari BASIC's front end passes all four, so its numbers read as a real Atari's (`0.5`, `1.0E-03`, `1E+10`) on every machine.

## 5.6 Arrays

An array is reached through its **descriptor**, which ARRAY_ADDR, ARRAY_BOUND and DIM_ALLOC take:

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 2 | base: the first element's address (0 until a run-time array is DIM'd) |
| 2 | 2 | the element count |
| 4 | 1 | the dimension count n; bit 7 set when the array has lower bounds |
| 5 | 1 | an element's width in bytes (2 an integer or a string slot, 6 a float cell, a record's size) |
| 6 | 2n | each dimension's size: how many indices it has |
| 6 + 2n | 2n | with bit 7: each dimension's lower bound (signed), QuickBASIC's `DIM A(1 TO 10)` |

All words are little-endian. Elements are in row-major order. ARRAY_ADDR pops the n indices and the descriptor, and checks each index:
- an index below its lower bound (0 without bounds) or past its size is BAD SUBSCRIPT;
- without lower bounds, a negative index is ILLEGAL QUANTITY, as BASIC's.

The element's address is base + width × (the row-major offset of the indices less their lower bounds). ARRAY_BOUND gives a dimension's lower bound (LBOUND) or its lower bound plus its size less one (UBOUND).

## 5.7 Planned typed numeric extension

The planned [type/format specification](../technical_specs/type_spec.md) uses nine primary families: INTEGER, SINGLE, DOUBLE, BOOLEAN, CHARACTER, STRING, DATE, TIMESTAMP and DECIMAL, at family codes 0–8. Seven family slots (9–F) remain reserved. The high nibble selects the family; the low nibble selects a family-specific qualifier. INTEGER packs signedness and 8/16/32/64-bit width into that qualifier. SINGLE and DOUBLE retain distinct family identities. These fields belong to a new descriptor/header schema, not existing opcode bits or current baseline support.

Source-language declarations map to L1 semantic descriptors; the machine implements those descriptors in a declared native/software representation. QB INTEGER maps to I16 and LONG to I32. Fixed-width kinds retain their arithmetic meaning across hosts. SINGLE/DOUBLE format 0 selects IEEE and format 1 selects MBF: `10` IEEE binary32, `11` MBF single, `20` IEEE binary64, `21` MBF double. SINGLE additionally assigns `12` Commodore BASIC five-byte binary float and `13` Atari six-byte BCD float. QB45 maps to `10`/`20`; GW maps to `11`/`21`; Commodore/Atari BASIC ordinary floats map to `12`/`13`. SINGLE is a floating family whose qualifier determines format/width, not a universal four-byte type. SINGLE formats 4–E and DOUBLE formats 2–E are reserved; `1F`/`2F` require validated full descriptors. Format 0 is explicit IEEE, not a host default. These qualifiers select required numeric behavior as well as format; full profile rules still define rounding/conversion/errors and permitted adaptations. Sign remains inside the floating payload. Portable binary64 metadata, native workspace and record/file layouts are specified separately. Requested formats remain stable across targets; native float availability does not silently supply another format's semantics. These assignments leave the legacy six-byte cells described above unchanged.

Desired descriptors appear in constants, storage and extended typed operations/conversions; arrays/records compose them. I16/I32/etc. denote complete INTEGER descriptors rather than separate primary codes; BYTE is INTEGER plus unsigned eight-bit format. A small literal cannot determine its type. The first proof remains typed storage, then I16/MBF single/double for GW/8088 and I32. Baseline-1 FLOAT_* and cell arithmetic retain the rules above; Plan C controls reference/machine implementation claims.

DATE stores a continuous Julian Day Number in four packed bytes (LE signed I32): 2026-10-10 is 2461324. Its planned family/format is 6/0; it has no time or timezone. TIMESTAMP uses nine packed bytes: LE signed I64 instant plus U8 zone ID, with descriptor-defined epoch/units and zone mapping. Type markers are separate from those stored bytes. DECIMAL selects family 8 with sign qualifiers 0/1: value header `80` positive or `81` negative, U8 precision, U8 scale, followed by packed BCD magnitude digits. Digit payload is `ceil(precision / 2)` bytes, with a leading zero padding nibble for odd precision. Fields/arrays can share P/S but must retain each value's sign-bearing byte, giving stride `1 + ceil(precision / 2)`. Decimal sign is value data, not a distinct semantic type. Exact base-10 metadata accompanies retained binary64 floating metadata. Calendar/temporal/decimal execution remains unsupported until its contracts and evidence exist.

### 5.7.1 Extended typed operations (design)

**User decision, October 10:** operations carry the same type/format selectors and full descriptors as variables. The planned instruction shape is `[EXT opcode U8, operation selector U8, type_format U8, required descriptor/operation operands]`. Symbolically, `EXT ADD 02` requests I32 addition, `EXT ADD 12` Commodore floating addition and `EXT ADD 13` Atari BCD addition. These are design examples; prefix/operation bytes, instruction lengths and operand/result ABI remain to be allocated/frozen. [Extended operation contract](../technical_specs/type_spec.md#36-extended-typed-operations).

The frontend audience emits the operation's requested types and explicit source conversions. The bytecode-to-machine audience validates and implements those requirements, directly in an interpreter or through offline lowering to supported sequences/native helpers. Both use the same descriptor vocabulary. Compact forms require an explicitly declared policy context; format F references a full descriptor when the type byte cannot supply precision/scale, overflow or other required facts. Each operation declares its allowed operand/result types and exact stack effects; conversions identify both source and destination types. Decimal operand signs remain per-value data and are normalized out of operation/type identity.

Type selection belongs to the instruction; the design does not require a dynamic tag on every raw stack cell or a persistent numeric mode. Current ADD still means wrapping 16-bit addition. New descriptors/operations are designed independently of each machine's capability profile; an implementation preserves the request, applies an expressly permitted reported adaptation, or refuses it. Defining UTF-16/DECIMAL or another type does not require its immediate implementation.

### 5.7.2 Composite records, row schemas and enums (design)

The supplied DBFILTER.PAS shows structured nesting: TDBMatchCursor contains a Groups array of TDBMatchGroup; each group contains a Filters array of TDBFilterSpec; Mode and Kind have distinct enum types. A record descriptor references its field descriptors, and an array descriptor references bounds and its element descriptor. [Composite type contract](../technical_specs/type_spec.md#37-composite-records-row-schemas-and-enums).

The frontend emits these resolved identities and source semantics; the machine tools resolve offsets, strides, by-reference state access and permitted operations. Accessing `Cursor.Groups[g].Filters[f].Kind` retains each level's descriptor and index bounds. Inline recursive containment has no finite layout and is refused; reference-based recursion needs a separate lifetime contract. Source enum packing and bounded Pascal string storage are explicit profile decisions, not inferred QB layouts.

dBase row operations retain the field header/schema association, including column name, type, byte length, decimals and file offset. Shared metadata can accompany row bytes through a descriptor reference/schema argument without duplicating every field header. Filtering/copying preserves that association; projections/conversions produce their resulting schema. External file layout and internal typed layout remain separately declared.

An enum is a distinct semantic descriptor over an INTEGER carrier, with named members/ordinal mapping, valid domain and conversion/comparison policy. TDBFilterKind and TDBMatchMode remain distinct even if their stored ordinals overlap. Neither nesting nor enums allocate another primitive family here. Composite descriptor/reference encoding, enum layout/policies and row/schema lifetime remain design gates; runtime/frontend implementation is separate. This section replaces the earlier declaration-scope interpretation of the user's nesting requirement.
