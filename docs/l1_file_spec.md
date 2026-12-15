# Current L1 Object File Specification

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../spec/README.md).

**Status:** LSR 1's object file, the container, format 7 (erratum L1-E2: it was "working serializer format"). Published baseline-1 evidence records its own objects' versions.

**File extension:** `.l1`

**Magic:** `L1OB`

**Writer format version:** 7 for an object with a home, else 6 for one with value marks, else 5; toolchain reader accepts 4 to 7

**Last reviewed:** October 25, 2026 (LSR 1.1: the validity rules moved to the book's chapter 10; erratum L1-E4)

## 1. Purpose and implementation sources

An `.l1` file is a relocatable program object. It contains bytecode, constant data, and the metadata needed to build a machine-specific executable. The linker assembles an interpreter containing the required features, places the program, resolves native calls, and encodes float constants for the target machine. Current configured targets are C64, Plus/4, and Atari; Atari output is XEX, while Commodore output is PRG.

The implemented format is defined by l1obj.py, especially `L1Object.to_bytes()`, `from_bytes()`, and `located()`. Linking is implemented by l1build.py, with the command-line interface in l1link.py. Instruction encodings are defined in l1asm.py.

The separate dual-endian bytecode proposal describes `L1LE` and `L1BE`. Those formats are not the current `.l1` serialization.

Format 5 is Plan B's text-metadata addition in the October 10 working tree: the text marks, the numeric size hints and the linked-for field (section 4). It retains version 4's header and numeric representation.

Format 7 names the program's **home** (October 30, the design record): the machine model its listing was written for, whose addresses its machine-specific statements use and whose text it prints at home (the book 1.6 and 9.8). It is version 6 plus one string after the value marks, and the value-mark count is always present in it (0 when there are none). An object with no home is still written as version 6 or 5, byte for byte. A compiled listing always has one.

Format 6 is Plan B's value marks (October 16-17): error numbers and colors tagged with their numbering or palette, mapped by a link to the target's (section 4.1). It is version 5 plus one block; an object with no value marks is still written as version 5, byte for byte. The independent reference interpreter reads versions 4 to 7 (erratum L1-E9: this said 4, 5 and 6), applying the value marks as a machine of its own (L1's error numbers, VGA's palette) and ignoring the rest of the metadata. Typed storage is a planned extension, not a feature of either current version.

## 2. Byte order and offset conventions

All multi-byte **container metadata integers** are unsigned and little-endian. Float values in metadata are IEEE binary64, little-endian. Native ordinals, counts stored in one byte, and string lengths have no byte-order distinction.

The program image uses mixed byte orders: full instruction address operands are big-endian, while relocated data pointers are little-endian. Each relocation explicitly records the word's byte order. A little-endian container does not imply little-endian bytecode operands.

File offsets identify positions in the serialized file. Image offsets identify positions relative to the first byte of the program image; image byte 0 is the bytecode entry. Data-relative offsets identify positions relative to `code_length`. The header's `pack_table` uses a data-relative offset; `var_offset` and relocation/native patch locations use image offsets.

## 3. Fixed header

The fixed header is **28 bytes**. There is no explicit entry-point, load-address, image-file-offset, or checksum field.

| File offset | Hex | Bytes | Field | Meaning |
|---:|---:|---:|---|---|
| 0 | `$00` | 4 | magic | Literal bytes `4C 31 4F 42` (`L1OB`) |
| 4 | `$04` | 1 | version | Writer emits `07` for an object with a home, else `06` when there are value marks, else `05`; a reader accepts `04` to `07` (erratum L1-E9: this said `05` or `06`, and `04` to `06`) |
| 5 | `$05` | 1 | flags | Bit 0: machine-specific statement names are present |
| 6 | `$06` | 2 | image_length | Serialized program image size |
| 8 | `$08` | 2 | code_length | First `code_length` image bytes are instructions |
| 10 | `$0A` | 2 | var_offset | Variables' start, relative to image byte 0 |
| 12 | `$0C` | 2 | var_size | Runtime variable storage size |
| 14 | `$0E` | 2 | relocation_count | Number of 3-byte relocation records |
| 16 | `$10` | 2 | native_call_count | Number of 3-byte native-call patch records |
| 18 | `$12` | 1 | native_requirement_count | Required native ordinal count |
| 19 | `$13` | 1 | feature_count | Required interpreter feature name count |
| 20 | `$14` | 1 | short_call_count | Short-call slot count; instruction set supports at most 48 |
| 21 | `$15` | 2 | low_data | Initial data bytes kept accessible to ROM routines in a hidden-RAM link |
| 23 | `$17` | 2 | pack_table | PRINT pair-table offset from code end; `$FFFF` means absent |
| 25 | `$19` | 1 | memtop | Requested top-of-memory page; 0 selects the machine default |
| 26 | `$1A` | 2 | float_constant_count | Number of binary64 metadata values |

The serializer packs bytes 4 through 27 using Python `struct` format `<BBHHHHHHBBBHHBH`. Bits 1 through 7 of flags are not emitted by the current writer. The reader reads the flags byte but reconstructs machine-specific usage from the following names string.

## 4. Variable-length records

Starting at file offset 28, records occur in exactly this order. No padding or alignment bytes separate them.

| Order | Record block | Encoding |
|---:|---|---|
| 1 | Required natives | `native_requirement_count` ordinal bytes, sorted numerically by the writer |
| 2 | Interpreter features | `feature_count` strings, each a one-byte byte length followed by ASCII; writer sorts names |
| 3 | Machine-specific statements | One byte length, then ASCII comma-separated names; writer sorts names; empty block is `00` |
| 4 | Relocations | `relocation_count` records: two-byte LE image offset, one-byte kind |
| 5 | Native-call patches | `native_call_count` records: two-byte LE image offset, one-byte native ordinal |
| 6 | Short-call slots | `short_call_count` ordinal bytes, in slot order |
| 7 | Float constant values | `float_constant_count` IEEE binary64 LE values, eight bytes each |
| 8 | Version 5 metadata | Source charset string, case byte, text marks, numeric size hints and the linked-for machine; see below |
| 9 | Version 6 value marks | A two-byte LE count, then that many `<HBB` records; section 4.1 |
| 10 | Version 7 home | A length byte, then the home's ASCII name, one of the contract's `HOMES` (`c64`, `vic20`, `vic20-8k`, `plus4`, `c128`, `atari800`, `atarixl`, `pc`) |
| 11 | Program image | Exactly `image_length` bytes |

The machine-specific statements length byte is always present, even if flag bit 0 is clear. Lengths describe encoded bytes, exclude their own prefix, and strings have no terminator. Native names are represented by ordinals; feature and statement names are ASCII text.

If `N`, `F`, `R`, `C`, `S`, and `Q` are the native, feature, relocation, native-call, short-call, and float counts, and `M` is the machine-specific string length, the image starts at:

```text
image_file_offset = 28 + N + sum(1 + feature_length[i], i=0..F-1)
                       + 1 + M + 3*R + 3*C + S + 8*Q
file_size_written = image_file_offset + image_length
```

That formula is the version-4 image offset. Version 5 additionally inserts:

```text
text_metadata_size = 1 + source_charset_length + 1 + 2 + 6*text_mark_count
                   + 1 + 2 + 3*size_hint_count + 1 + linked_for_length
image_file_offset_v5 = image_file_offset_v4 + text_metadata_size
image_file_offset_v6 = image_file_offset_v5 + 2 + 4*value_mark_count
```

The block contains, in order:

- a one-byte ASCII charset-name length and its bytes (`petscii`, `petscii-lower`, `atascii` or `ascii`; an empty name means no declared source);
- one case byte (0 upper, 1 lower);
- a two-byte LE mark count, and that many `<HHBB` records: image offset, byte length, mark kind and type/format byte;
- the numeric size hints: one byte, the source's float type/format (0: none), a two-byte LE hint count, and that many `<HB` records, each a variable's offset from `var_offset` and its type/format byte;
- the linked-for machine: a one-byte length and its ASCII bytes (`c64`, `plus4`, `atari`; length 0 means unlinked).

Names have no terminator. The current reader treats any nonzero case byte as true; the writer emits only 0/1. The mark's type/format byte is a STRING `$5n` (`$50` the L1 text code, `$51` PETSCII upper, `$52` PETSCII lower, `$53` ATASCII, `$54` ASCII); a run in its source's own encoding passes through a link for a machine of that encoding and is refused otherwise. The size hints use [type_spec.md](technical_specs/type_spec.md)'s bytes (`$01` I16, `$02` I32, `$10` SINGLE IEEE, `$12` Commodore, `$13` Atari BCD, `$20` DOUBLE IEEE) and are advisory: no instruction or loader reads them, and a link only reports a mismatch with its machine. A link for a machine stamps the linked-for name; a link for another is refused.

| Text mark | Kind byte | Marked region |
|---|---:|---|
| TEXT_PLAIN | 0 | Literal character bytes, after their length byte |
| TEXT_PACKED | 1 | Packed PRINT literal bytes, including its pair tokens |
| TEXT_LIC | 2 | One operand byte of a kept two-byte LIC |
| TEXT_DATA | 3 | DATA item's character bytes; its length also determines READ stride |
| TEXT_PRINTED | 4 | A string constant only ever printed: as TEXT_PLAIN (literal bytes after their length byte), but a character the target lacks may take a readable fallback (Plan B 2c.2; erratum L1-E4: this table had stopped at kind 3) |

The marks describe text conversion, not numeric storage types. See [the text-code reference](technical_specs/text_code.md) and Plan B. Conversion keeps image offsets stable: shortened plain/packed text is filled in place, and DATA padding preserves its traversal stride. Version 4 has no text block; the toolchain leaves its text unchanged. A reader must branch on the container version before locating the image.

Requirements are embedded in the object. Reading and linking this format does not require a `.req` or `.needs` sidecar.

### 4.1 Value marks (version 6)

A value mark tags one instruction in the code with the meaning of the value it carries, as a text mark tags text. Each record is `<HBB`: the instruction's image offset (its opcode byte), the mark's kind and a [type_spec.md](technical_specs/type_spec.md) type/format byte. A reader must not assume any order.

| Value mark | Kind byte | Marked instruction | Type/format |
|---|---:|---|---|
| ERROR_RAISE | 0 | A LIC: the error number ERR_RAISE raises | ERROR CODE `$9n`: `$90` L1, `$91` Commodore, `$92` QuickBASIC, `$93` Atari BASIC |
| ERROR_COMPARE | 1 | A LIC: a constant compared with an error value (ERR_INFO's) | ERROR CODE `$9n`, the source's numbering |
| COLOR_VALUE | 2 | A LIC: a constant color | COLOR `$An`: `$A0` VGA's default 256, `$A1` VIC-II, `$A2` VIC, `$A3` TED, `$A4` GTIA (`$AE`, direct RGB565, reserved) |
| COLOR_CALL | 3 | A call of COLOR_TO_NATIVE: a computed color, the value on the stack | COLOR `$An` |
| CHIP_WRITE | 4 | A call of a chip library's write (BPOKE's stack effect): a POKE of one of the home's chips | CHIP `$Bn`: the chip's index in the contract's `CHIPS` (`$B0` the VIC-20's VIC, `$B1` VIA 1, `$B2` VIA 2, `$B3` the C64's VIC-II, `$B4` its SID, `$B5` its CIA 1, `$B6` the VIC-20's screen, `$B7` its color RAM, `$B8` its cursor color, 646, `$B9` its character RAM, `$BA` its character ROM, `$BB` BASIC's pointers 52-56) |
| CHIP_READ | 5 | A call of a chip library's read (BPEEK's stack effect): a PEEK of one of the home's chips | CHIP `$Bn` |
| CHIP_LIBRARY | 6 | The first instruction of the chips' libraries, which run to the code's end, their variables the variable region's last | CHIP `$Bn`: the first library's chip |
| SCREEN_VALUE | 7 | A LIC: a constant screen code, a cell's | STRING `$5n`, a screen set: `$55` the Commodores' (upper/graphics), `$56` theirs (lower/upper), `$57` the Atari's internal codes |
| SCREEN_CALL | 8 | A call of SCREEN_TO_NATIVE (a computed code into a cell) or SCREEN_FROM_NATIVE (a cell's code back), the value on the stack | STRING `$5n`, a screen set |
| CHIP_START | 9 | A call of a chip library's start, a SUB of no parameters, at the program's first instruction: what the library sets before anything runs (a home screen's editor policies) | CHIP `$Bn`: the first of its chips the program reaches |
| CHIP_END | 10 | A call of a chip library's end, a SUB of no parameters, where the program ends (END, running off its last line, NEW): what the library does with what the program leaves (the keys still waiting: the restricted prompt) | CHIP `$Bn`: the first of its chips the program reaches |

A link maps each to the target machine and drops the block (a linked object has no value marks):

- **ERROR_RAISE:** the number becomes L1's, through its contract name; ERR_RAISE takes L1 numbers.
- **ERROR_COMPARE:** the number becomes the target's numbering (the numbers its programs see from ERR_INFO). A number with no contract name is kept as it is.
- **COLOR_VALUE:** the color becomes the nearest of the machine's palette (`l1_palettes.py`'s `nearest`), or stays as it is on the same palette.
- **COLOR_CALL:** the call is deleted on the same palette; otherwise it becomes `LIC 256, MOD, LAD table, ADD, BPEEK`, a 256-byte table of nearest colors in low data.
- **CHIP_WRITE, CHIP_READ:** on the object's home, when the home is the machine linked for and the chip is the home's, the call becomes BPOKE or BPEEK (three bytes to one, moving every later address); on any other machine the call stays, into the chip's library compiled into the program (the L1 book, 1.6). The reference interpreter is no machine's home: it runs the call. A home's screen or color RAM (a chip with `cells`) is reached by a constant base there plus an offset worked out while the program runs; the library makes the address a cell (GFX_SETCELL, GFX_GETCELL), at home the plain POKE or PEEK. A machine without the core's editor engine refuses them, its plane not kept through every screen operation yet.
- **CHIP_START:** on the home, the call is deleted, with the libraries (CHIP_LIBRARY); elsewhere it stays and runs before the program's first statement. The reference runs it.
- **CHIP_END:** on the home, the call is deleted, with the libraries; elsewhere it stays and runs where the program ends, before its halt. The reference runs it.
- **SCREEN_VALUE, SCREEN_CALL:** the code becomes the machine's own by glyph identity (`l1_charsets.screen_table`): its set is the source's where the machine's family has it (a Commodore listing on any Commodore: nothing changes), else the family's set for the case the object prints in. A constant is rewritten in its LIC; a marker call is deleted on the same set, otherwise it becomes `LIC 256, MOD, LAD table, ADD, BPEEK`, SCREEN_FROM_NATIVE's table the reverse of SCREEN_TO_NATIVE's. A code with no equal takes a byte no equal produces (its own number if free, else the lowest free in its half), so the table is a permutation and a cell read back tells every code apart; each is reported, or with `--strict` the link is refused.
- **CHIP_LIBRARY:** on the home, once every chip call there is BPOKE or BPEEK, every instruction from the mark to the code's end is deleted, and the variables from the lowest one those instructions name to the region's end; an address the rest of the program names at the old region's end becomes the new end. The program is then its raw build, byte for byte (no growth at home: the libraries and their variables are a routed program's only difference). Elsewhere the mark is dropped and the libraries stay. A library is integers only (no strings: no heap) unless its chip declares strings (the contract's `CHIPS` `strings`), and its arrays are addressed directly, with no descriptor in the data. A library with strings has its string slots last among the variables, so they go with them; its own texts and their literal slots as one block just before the GC's root table; and its slots' entry as the table's last. Where only the libraries allocate, their heap is set up by a library start of their own (a call marked CHIP_START) and the whole table is theirs. The link at home deletes the block and the entry, or the whole table, and moves the data after them down, so nothing of a library is left behind.

A LIC whose new value needs a longer form is widened, moving every later address as the linker's other rewrites do. COLOR_TO_NATIVE itself, called unlinked, returns its value unchanged.

### 4.2 Planned glyph-resource metadata

The [planned 8x8 glyph-resource contract](technical_specs/glyph_spec.md) places a directory in a future versioned metadata section, pointing to raw bitmap/binding blocks in initialized image data. Each glyph has eight row bytes; source character and screen-code bindings are separate from target font slots. Bitmap blocks are neither text-marked nor localized. Declarations do not activate a font or translate raw POKEs. Section/version allocation, serialization, execution and cross-machine rendering remain TODOs; versions 4/5 contain no such directory.

## 5. Native ordinals and short calls

The zero-based index in `NATIVE_ORDINALS` in l1obj.py is the native's on-disk ordinal. That ordered list is part of the file ABI: entries are append-only, existing entries cannot be reordered or reused, and a retired native retains its ordinal. For example, 0 is `RND_RANGE`, 3 is `FLOAT_ADD`, and 52 is `COLOR_SET`.

Required natives specify routines the tailored interpreter needs. Native-call patch records specify where to write their target-specific addresses. A patch offset points to the first byte of a two-byte big-endian address operand, rather than to its preceding opcode. The linker resolves the ordinal to a routine name and then to that routine's assembled address.

Short-call instructions `$10` through `$3F` select slot `opcode - $10`. The ordered short-call block maps each slot to a native ordinal. The linker builds this object's slot table into the interpreter. Slot numbers are object-specific; native ordinals have fixed meanings. A valid short-call instruction must select an existing slot.

## 6. Image and runtime storage

The image consists of bytecode followed by initialized data:

```text
image offset 0                       bytecode entry
image offset code_length             initialized data starts
image offset code_length + low_data  float slot table starts
image offset image_length            serialized image ends
image offset var_offset              runtime variables start
```

The compiler's `object_bytes()` serializes code and data only. Variable storage is described by `var_offset` and `var_size`; program startup code initializes it. Relocated addresses can reference variable storage beyond the serialized image.

Float constants occupy the first `6 * float_constant_count` bytes of data. `low_data` includes those cells and can also include constant blobs. The float slot table contains little-endian address words with relocation records. Its entry count is not stored separately in the header.

Other data can include string literals, packed PRINT literals, pair tables, source/line tables, and other compiler-generated structures. The container does not tag each data item with a type or length. Their interpretation follows the instructions and runtime routines that use them.

`pack_table`, when present, identifies a PRINT decoding table at image offset `code_length + pack_table`. The table starts with its inclusive token bounds `lo, hi`, followed by `hi - lo + 1` left bytes and then that many right bytes. The linker patches the interpreter's packed-PRINT bounds and table addresses from this data.

## 7. Relocation and placement

Relocation kind 0 (`BE`) describes a big-endian word; kind 1 (`LE`) describes a little-endian word. The record offset identifies the word's first byte. The word's original value is an address relative to image byte 0, including references to runtime variables.

For contiguous placement at runtime base `B`:

```text
target = (B + original_word) & $FFFF
```

The linker writes `target` back using the relocation's byte order. Native-call patches are then resolved independently using native routine addresses. Relative branch displacements and short LAD data offsets do not receive ordinary absolute-address relocation.

Placement can also use a mapping `where(image_offset)` rather than a single base. The current C64 hidden-RAM linker can place code, low data, remaining data, and variables in separate regions. Relocation targets pass through that mapping; this does not change the on-disk format. The linker also patches the interpreter's data, float-slot, and short-LAD bases.

## 8. Floating-point representation

Versions 4 and 5 store each float constant twice for different purposes:

- The image contains a six-byte runtime cell: the Commodore five-byte Microsoft float followed by an unused zero byte.
- The metadata contains the constant's value as an eight-byte little-endian IEEE binary64, in the same order as the cells.

For an Atari link, `in_float_format()` replaces those six-byte cells with six-byte Atari BCD values derived from the metadata. Cell size stays six bytes, preserving offsets. Variables and temporaries also use six-byte cells. Conversion occurs at link time. The metadata binary64 is not an extra runtime cell.

Encoding details are implemented by `encode_c64_float()` in basic_compiler.py and floatfmt.py. Runtime results depend on target arithmetic and precision; the container's portability does not promise identical floating-point results across targets.

### 8.1 Agreed direction for the 16-bit format

Portable float constants retain **eight-byte IEEE binary64 values**, little-endian in the `.l1` metadata. Using a standard representation avoids a custom encoding and rounding contract. Conversion to native format remains a link-time operation.

The intended linked program image uses **five bytes for Microsoft floating point**, without padding, or **six bytes for Atari BCD**. Versions 4 and 5 still use six-byte image cells for both targets; removing Microsoft padding is a planned layout change, not implemented behavior.

| Representation | Versions 4 and 5 | Intended layout |
|---|---|---|
| Portable constant value | 8-byte binary64 metadata | 8-byte binary64 metadata |
| Linked Microsoft constant | 5 native bytes + 1 padding byte | 5 native bytes |
| Linked Atari constant | 6-byte BCD | 6-byte BCD |

Removing Microsoft padding saves one byte per constant in the linked image. It changes subsequent data offsets, so the linker must rebuild the affected layout and map addresses consistently, including relocation targets and patch sites, float slot pointers, short LAD offsets, low-data size, and PRINT pair-table location. The current linker only replaces equal-size cells and cannot implement this by dropping padding bytes alone.

The approved Plan C extends native-width layout to kinds carried by variables, temporaries, arrays, record fields and frame storage. Versions 4 and 5 still reserve six bytes for floats and do not carry that structural type/layout information. Typed storage requires identities/fixups for widths, offsets, strides and allocation sizes as well as ordinary address relocation.

Retaining binary64 alone requires no file-format change. An incompatible typed layout/schema requires a new coordinated version; version 5 is already text metadata. No typed serializer or linker behavior is implemented here.

### 8.2 Type width, immediate encoding, and alignment

These are independent properties. **Type width** determines how many bytes a variable or array element occupies and the arithmetic range. **Immediate encoding** determines how many instruction bytes describe a constant value. **Alignment** determines the permitted or required starting address for a stored object. Byte order determines the order of bytes within that object; it does not determine its width or alignment.

For example, in a C target profile where `int` and `long` are both 32-bit, `int x = 5;` and `long o = 77;` each allocate four bytes. Their small initializer values do not reduce the variables' widths. An instruction may encode the literal compactly, but storing it must write the destination's declared width, with the appropriate conversion or extension.

| Item | Stored width | Immediate / file encoding | Alignment consideration |
|---|---|---|---|
| Current L1 integer | 2 bytes | LIC uses 1, 2, or 3 instruction bytes according to value | Current bytewise handlers do not require an even address |
| C `short` in a typical 32-bit profile | 2 bytes | Small initializer may use a compact instruction | Follow the selected C ABI when using native C storage |
| C `int` in a typical 32-bit profile | 4 bytes | `5` can be compactly encoded; the variable still occupies 4 bytes | Follow the selected C ABI |
| C `long` in a typical 32-bit profile | 4 bytes | `77` can be compactly encoded; the variable still occupies 4 bytes | Follow the selected C ABI |
| Binary64 / C `double` in a binary64 profile | 8 bytes | Portable `.l1` float metadata uses 8 bytes | Native storage alignment is ABI-specific |
| Microsoft native float | 5 bytes without padding (planned); 6-byte cells currently | Portable source value remains binary64 | Padding and access strategy are target-specific |
| Atari native BCD float | 6 bytes | Portable source value remains binary64 | Follow the target runtime's access requirements |
| Wide branch target (proposed) | 4-byte instruction operand | Independent of integer variable width | Bytecode decoding must handle the operand's actual position |

C type sizes are properties of the selected the reference implementation, not guarantees supplied by the CPU name. For example, [DJGPP's 32-bit model](https://www.delorie.com/djgpp/doc/ug/basics/32bit.html.en) uses two-byte `short`, four-byte `int` and `long`, and four-byte pointers. [GCC's x86 options](https://gcc.gnu.org/onlinedocs/gcc/x86-Options.html) likewise specify 32-bit `int`, `long`, and pointers for `-m32`. An Amiga target must explicitly select its the reference implementation and verify its sizes and alignment rules.

The original 68000 requires word and longword accesses to begin at an **even address**; this concerns address alignment, not a rule that every numeric representation must have an even byte count. See the [Motorola M68000 User's Manual, section 2.4](https://www.nxp.com/docs/en/reference-manual/MC68000UM.pdf). Compact bytecode operands can start at odd addresses, so an interpreter must decode them bytewise or use an aligned internal representation. Byte order alone does not permit direct native word loads.

The frontend and linker must therefore agree on type widths, storage alignment, array stride, padding, and load/store widths for each target profile. A five-byte representation does not guarantee a five-byte array stride if native accesses require aligned elements. Compact immediate encodings and separate wide-jump instructions must not silently change declared variable sizes or existing arithmetic semantics. Versions 4 and 5 do not carry general type/alignment metadata for target-dependent layout.

### 8.3 Planned typed-schema coordination

The planned [type/format specification](technical_specs/type_spec.md) defines nine primary families at high-nibble codes 0–8, plus ERROR CODE (9) and COLOR (A), which tag value marks (section 4.1); B–F are reserved. INTEGER low-nibble formats encode signedness and 8/16/32/64-bit width; SINGLE and DOUBLE remain separate families. DATE/TIMESTAMP/DECIMAL now occupy family codes 6/7/8. A type/format byte does not replace full descriptors for policies, float semantics, strings/encoding, temporal rules, decimal scale or composite elements/fields. The numeric schema must freeze descriptor references, full-descriptor format F, constants, layout fixups and validation. Exact decimal constants must not first pass through binary64. Preserve correct mappings for patch sites/targets, array/record/frame descriptors, ENTER sizes, short LAD, slots, text marks, PRINT tables and fixed-image/modules. Existing versions do not carry this schema.

Keep source-fidelity/strict-capability requests separate from literal precision loss: binary64 cannot preserve every MBF double constant. Existing baseline native ordinals/semantics remain unchanged. The family/INTEGER qualifier assignments remain planned new-schema fields; no numeric container version, implemented encoding or serialized record shapes are allocated by this documentation pass.

The selected [extended typed instruction design](technical_specs/type_spec.md#36-extended-typed-operations) mirrors variable descriptors: `[EXT opcode U8, operation selector U8, type_format U8, required descriptor/operation operands]`. Operation and storage references use the same type/format/full-descriptor vocabulary and explicit policy context. Exact prefix/operation allocation, descriptor tails/reference widths, instruction lengths, operand/result ABIs and numeric version remain gates. Objects must declare the required operation/type/profile combinations; defined-but-unsupported combinations are refused or explicitly adapted under policy. A linker lowering EXT to supported sequences/helper calls must remap layout/relocations and preserve requested semantics. Current versions do not implement EXT; the type byte does not overwrite an existing opcode field or require per-cell tags.

The [composite row/enum design](technical_specs/type_spec.md#37-composite-records-row-schemas-and-enums) preserves record field descriptors, array bounds/element descriptors and enum identity/domain over an INTEGER carrier. Record/array nesting resolves offsets/strides through the descriptor graph; source enum packing and bounded-string representation require explicit profiles. Row operations retain a valid field-schema association alongside payload bytes, by shared reference or schema argument; selecting/projecting/converting rows preserves or explicitly produces the relevant schema. External field length/decimals/file offsets remain separate from internal typed precision/storage/layout. Composite/enum descriptor identity/reference serialization, runtime-loaded schema capabilities, lifetime and whole-composite EXT forms remain gates; current containers do not implement these extensions. No additional primitive type nibble is assigned for nesting or enums.

SINGLE/DOUBLE low-nibble format 0 selects IEEE and 1 selects MBF: descriptor bytes `10` IEEE binary32, `11` MBF single, `20` IEEE binary64 and `21` MBF double. SINGLE additionally assigns `12` Commodore BASIC binary float (five-byte requested format) and `13` Atari BCD floating point (six-byte requested format). QB45 requests `10`/`20`; GW requests `11`/`21`; Commodore/Atari BASIC ordinary floats request `12`/`13`, independently of execution target. SINGLE formats 4–E and DOUBLE formats 2–E are reserved; `1F`/`2F` require validated full-descriptor references. The qualifier declares numeric format/radix/precision/range, with source conversion/arithmetic/error policies supplied by the full descriptor/profile; it does not carry the floating sign. Portable binary64 constant metadata remains distinct from the requested format and linked representation. Cross-format conversion/adaptation must be explicit. Literal order, typed layout and reference serialization remain gates; current containers do not implement these descriptor fields or change their six-byte legacy cells through these assignments.

CHARACTER/STRING qualifiers can identify portable text, the two PETSCII case sets, ATASCII, ASCII or UTF-8, with additional descriptor facts. Source charset, portable payload encoding and linked runtime representation remain distinct and compose with version 5's text marks. These concrete format IDs and Unicode length/indexing rules remain gates. Family-format F refers to a full descriptor rather than a host default. The qualifier is not an existing opcode field.

TIMESTAMP's selected future packed value layout is nine bytes: signed I64 instant (eight-byte LE) followed by one U8 zone-table ID. Epoch/unit and zone mapping/rule identity need descriptor/object or file-schema metadata; the byte is not a portable process-local handle. Type/format markers are separate from stored value bytes. Current container versions do not implement this layout.

DATE's selected future layout is four-byte LE signed I32 Julian Day Number, family 6/format 0 (type byte 60). The reference 2026-10-10 is JDN 2461324, stored as `8C 8E 25 00`. The descriptor/header marker is separate from those bytes. DATE has no time/timezone; calendar text/ordinal/file representations convert at their boundaries. Current containers do not implement DATE format 0.

DECIMAL's selected future encoding is family 8 with low-nibble sign qualifiers 0/1: a three-byte value header `[80 positive or 81 negative, precision U8, scale U8]` followed by packed BCD magnitude digits, most significant first. Digit payload size is `ceil(precision / 2)`; odd precision requires a leading zero padding nibble. For example, 123.45 at precision 5/scale 2 is `80 05 02 01 23 45`; negative uses `81`. Typed fields/arrays can share P/S but retain a sign-bearing byte per element, giving stride `1 + ceil(precision / 2)`. Sign does not change semantic type identity. Qualifiers 2–E are reserved. External numeric text and traditional trailing-sign BCD require separate boundary conversions. Current containers do not implement this encoding.

## 9. Minimal serialized example

This legacy version-4 object contains one HALT instruction (`80`), no data, no variables, and no requirements. The toolchain still accepts it. It illustrates serialization independently of a compiler-generated startup sequence.

```text
File offset  Bytes                    Meaning
$00          4C 31 4F 42              L1OB
$04          04 00                    Version 4, flags 0
$06          01 00 01 00              Image length 1, code length 1
$0A          01 00 00 00              Variable offset 1, size 0
$0E          00 00 00 00              No relocations or native-call patches
$12          00 00 00                 No required natives, features, or short calls
$15          00 00 FF FF              Low data 0, no PRINT pair table
$19          00 00 00                 Default memory top, no float constants
$1C          00                       Empty machine-specific names string
$1D          80                       Image: HALT
```

The header ends at `$1C` exclusive. The empty names prefix occupies one byte, so the image begins at `$1D`, and the complete file is 30 bytes.

The writer's version-5 equivalent has `05` at `$04` and eight extra zero bytes at `$1D-$24`: empty source charset, upper-case flag, a zero LE mark count, no float format, a zero LE hint count and an empty linked-for name. HALT moves to `$25`; the file is 38 bytes. The declared `image_length` remains 1, because metadata is not part of the image.

## 10. Compatibility, limits, and reader behavior

The toolchain reader requires magic `L1OB` and version 4 to 7; other versions are refused. The reference consumer reads versions 4 to 7: it applies version 6's value marks as a machine of its own, and ignores the rest of the version-5 metadata and version 7's home (erratum L1-E1: this said 4 or 5). Counts and lengths are limited by their header widths, ASCII strings by their one-byte lengths, and native ordinals by one byte. Runtime addresses remain 16-bit. A valid image and its allocated storage must fit the selected target's actual memory layout; field widths alone do not establish that fit.

**The rules a valid object keeps** are the book's [chapter 10, Producing L1](L1_Book/10_producing.md), each with its ID (LSR 1.1): the container (10.2), the code (10.3), relocations (10.4), natives (10.5), the data (10.6) and the marks (10.7). The object validator, [conformance/producer/l1check.py](../conformance/producer/l1check.py), checks them. They replace this section's earlier summary of them.

The toolchain's reader is not the validator. `from_bytes()` explicitly checks magic, version, and that the declared image is available. It does not perform comprehensive structural validation, enforce every semantic limit, or reject trailing bytes; malformed metadata may instead raise Python indexing, decoding, or unpacking errors. `located()` treats any relocation kind other than 0 as little-endian, although only kinds 0 and 1 are defined.

The linker additionally rejects the retired `SYS_SOURCE` feature and checks target memory constraints. Unsupported target names fail at link time. Machine-specific statements are recorded for portability reporting; their raw hardware addresses do not become portable through ordinary relocation.
