# Planned L1 type and format specification

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Informative. [The registry](../../spec/README.md).

**Status:** Typed-storage extension design, revised October 10, 2026. The user selected INTEGER with width/signedness qualifiers and separate SINGLE/DOUBLE families with explicit IEEE/MBF and Commodore/Atari floating qualifiers. This document records descriptor-byte assignments for the planned extension; it does not change baseline-1 opcodes, native ordinals or object serialization. Implementation gates are in Plan C.

## 1. Type/format byte

```text
bits 7..4: primary family
bits 3..0: family-specific format qualifier

type_format = (family << 4) | format
```

This byte is a new descriptor/header field and an operand of the planned extended typed instructions in section 3.6. It does not replace an existing opcode: the opcode high nibble already dispatches instruction classes. Extended operations and inline typed literals need a separately allocated prefix/opcode and explicit length/stack contract.

| Family nibble | Family | Format/descriptor requirements |
|---|---|---|
| `0` | INTEGER | Signedness and 8/16/32/64-bit logical width; overflow/conversion policy |
| `1` | SINGLE | Floating representation and required precision/range/rounding |
| `2` | DOUBLE | Floating representation and required precision/range/rounding |
| `3` | BOOLEAN | Truth representation and conversion policy |
| `4` | CHARACTER | Encoding/repertoire and code-point versus code-unit semantics |
| `5` | STRING | Encoding, dynamic/fixed storage, length and indexing units |
| `6` | DATE | Four-byte signed Julian Day Number; calendar conversion/range declared |
| `7` | TIMESTAMP | Packed I64 instant plus U8 timezone ID: nine bytes; epoch/units and zone table declared |
| `8` | DECIMAL | Packed BCD coefficient with explicit precision/scale; arithmetic policy declared |
| `9` | ERROR CODE | An error number and its numbering: format 0 L1, 1 Commodore, 2 QuickBASIC, 3 Atari BASIC (plan B step 3: errors by name) |
| `A` | COLOR | A color and its palette: format 0 VGA's default 256 (L1's portable colors), 1 the VIC-II (C64), 2 the VIC (VIC-20), 3 the TED (Plus/4), 4 the Atari's GTIA; E direct RGB565, reserved for a truecolor backend (plan B step 5: COLOR and the clock; the palettes' RGB values in `l1_palettes.py`) |
| `B` | CHIP | A home's chip, whose register a marked call writes or reads: format n the chip's index in the contract's `CHIPS` (0 the VIC-20's VIC, 1 its VIA 1, 2 its VIA 2, 3 the C64's VIC-II, 4 its SID, 5 its CIA 1, 6 the VIC-20's screen, 7 its color RAM, 8 its cursor color, 9 its character RAM, 10 its character ROM, 11 BASIC's pointers 52-56; home machines, step 4a). Sixteen at most: the ceiling's decision is TODO section 6's |
| `C–F` | Reserved | Refuse until assigned by a versioned extension |

Twelve families are assigned and four slots remain reserved. ERROR CODE and COLOR tag a constant (or a computed color's COLOR_TO_NATIVE call), CHIP a chip library's call, and a screen set's STRING format a cell's code (a constant, or a SCREEN_TO_NATIVE or SCREEN_FROM_NATIVE call), as a text mark's STRING format tags text; no value is stored with it. The link maps each to the target's: its error numbers, its palette's nearest color, its screen set's code for the same glyph. Arrays/records compose full element/field descriptors. The old unimplemented 16-kind proposal is superseded, including its DATE/TIMESTAMP/DECIMAL numbers.

SINGLE and DOUBLE remain distinct even when a backend shares routines. Formats use separate namespaces per family. SINGLE/DOUBLE formats 0/1 (IEEE/MBF), SINGLE formats 2/3 (Commodore/Atari), DATE format 0 and DECIMAL qualifiers 0/1 (positive/negative packed BCD) are selected below. Concrete BOOLEAN/text/TIMESTAMP formats remain unassigned. Format `F` is proposed for a validated full-descriptor reference; its encoding is a schema gate. A missing descriptor cannot select a host default.

## 2. INTEGER format nibble

```text
bit 3: 0 for compact INTEGER formats
bit 2: 0 signed, 1 unsigned
bits 1..0: 00 = 8, 01 = 16, 10 = 32, 11 = 64 bits
```

| Format | Complete type | Type/format byte |
|---|---|---|
| `0` | I8 / SIGNED_BYTE | `00` |
| `1` | I16 | `01` |
| `2` | I32 / LONG | `02` |
| `3` | I64 | `03` |
| `4` | U8 / BYTE | `04` |
| `5` | U16 | `05` |
| `6` | U32 | `06` |
| `7` | U64 | `07` |
| `8–E` | Reserved INTEGER formats | Refuse |
| `F` | Full descriptor reference | `0F` plus its validated reference |

I16/I32 are complete descriptor shorthands, not separate families. Their logical width/signed range remains exact across processors. BYTE is U8 (0–255); SIGNED_BYTE is I8 (−128–127). Frontends map source spellings by meaning.

Compact qualifiers do not specify checked/wrapping arithmetic, physical alignment, memory order or file bytes. Those belong to policy/profile/schema contracts. Wider registers/software may implement an integer while preserving its semantics. Exceeding 16-bit range cannot silently convert an integer to floating-point.

## 3. Full descriptors and floating semantics

Constants, storage, expression results, array elements and record fields reference a full descriptor or an explicitly defined shared descriptor/policy context. Family/format bytes identify common shapes but do not replace the additional attributes. Descriptor-reference width, packing, validation and capability negotiation remain schema gates.

Floating descriptors retain SINGLE/DOUBLE precision intent and source arithmetic requirements. GW-BASIC uses MBF; QB45 uses IEEE. Native/software representation may vary while preserving required precision/range/rounding. An expressly permitted adaptation is reported; unsatisfied strict requirements are refused. Baseline-1 FLOAT_* and FACC semantics remain unchanged.

CHARACTER/STRING formats include separate PETSCII upper/graphics and lower/upper sets, ATASCII, ASCII, portable L1 text and proposed Unicode encodings. Preserve Plan B's source/object/runtime boundaries and per-mark case-set information. A byte and a character remain distinct. Unicode units, indexing and invalid-input behavior need contracts; an encoding label does not implement them.

DATE has no time-of-day and stores the selected integer Julian Day Number in four bytes, as specified below. Display strings and external date-file encodings are boundary conversions. TIMESTAMP's nine-byte layout is separate; its clock fields derive from instant and zone. Calendar/timezone services remain capabilities to be implemented and proved.

DECIMAL requires precision/scale and arithmetic rules; exact constants retain coefficient/scale or equivalent exact base-10 metadata. Binary64 remains portable floating metadata. DATE/TIMESTAMP/DECIMAL may remain unsupported during the initial GW/8088 proof.

### 3.0 SINGLE and DOUBLE format nibble

**User decision, October 10:** low-nibble format `0` selects IEEE and `1` selects Microsoft Binary Format (MBF), independently within SINGLE and DOUBLE. SINGLE format `2` selects Commodore BASIC's five-byte binary float and `3` selects Atari BASIC's six-byte BCD float. These assignments are part of the planned type contract:

| Family | Format | Type/format byte | Required numeric format | Format width |
|---|---|---|---|---:|
| SINGLE (`1`) | `0` | `10` | IEEE binary32 | 4 bytes |
| SINGLE (`1`) | `1` | `11` | MBF single | 4 bytes |
| SINGLE (`1`) | `2` | `12` | Commodore BASIC binary float | 5 bytes |
| SINGLE (`1`) | `3` | `13` | Atari BCD floating point | 6 bytes |
| DOUBLE (`2`) | `0` | `20` | IEEE binary64 | 8 bytes |
| DOUBLE (`2`) | `1` | `21` | MBF double | 8 bytes |
| SINGLE (`1`) | `4–E` | — | Reserved; refuse | — |
| DOUBLE (`2`) | `2–E` | — | Reserved; refuse | — |
| SINGLE / DOUBLE | `F` | `1F` / `2F` | Validated full-descriptor reference | Descriptor-defined |

QuickBASIC 4.5 SINGLE/DOUBLE map to `10`/`20`; GW-BASIC SINGLE/DOUBLE map to `11`/`21`. The family alone does not select IEEE. [QuickBASIC 4.5 Language Reference, chapter 2](https://www.pcjs.org/documents/books/mspl13/basic/qblang/), [GW-BASIC User's Guide, sections 6.2–6.3 and Appendix D](https://bitsavers.computerhistory.org/pdf/microsoft/gw-basic/410130001-320-R01-0686_Microsoft_GW-BASIC_Interpreter_Users_Guide_1986.pdf).

Commodore BASIC's ordinary floating variables map to `12`, including C64 and Plus/4; Atari BASIC's ordinary floating variables map to `13`. SINGLE here is the ordinary-precision floating family, not a universal four-byte or binary format. Commodore's requested format is one exponent byte plus four mantissa/sign bytes; Atari's is a sign/exponent byte plus five bytes holding ten BCD mantissa digits. Atari's exponent varies with the value, unlike fixed-scale DECIMAL(P,S). Stored digit capacity does not by itself prove parser or arithmetic precision; preserve and measure source-ROM conversion/rounding behavior through the declared profile. [Atari floating-point reference](https://www.atariarchives.org/cfn/05/07/0012.php).

These qualifiers name stable formats, not a request to use whichever BASIC ROM the host happens to have. An object requesting `12` still requests Commodore floating semantics on an Atari or 8088, and `13` still requests Atari floating semantics elsewhere. Cross-format conversion must follow the declared conversion/adaptation policy. A target with only its ordinary float does not thereby implement IEEE/MBF DOUBLE; DOUBLE qualifiers 2/3 remain reserved. No implicit reinterpretation of `20`/`21` as `12`/`13` is permitted.

The qualifier identifies required numeric format/precision/range, not just how to reinterpret bytes. Full descriptor/profile rules still define arithmetic rounding points, conversions, special values, errors and any expressly permitted adaptation. Floating sign remains in the payload; these low-nibble values do not carry a number's sign. Format 0 is an explicit IEEE request, never an unspecified host default.

The format widths above describe the requested representations. A backend's declared native/software workspace may differ only while satisfying the required semantics, or under an expressly permitted reported adaptation. It cannot claim MBF double support by using unqualified binary64 arithmetic. Unsupported formats/profiles are refused. Portable floating metadata remains eight-byte little-endian binary64, separate from the requested format and linked runtime representation; existing metadata precision-loss limits still apply. Inline literal byte order, memory/file layout and full-descriptor reference encoding remain explicit schema/ABI gates. These assignments do not implement floating operations or change legacy FLOAT_* cells/FACC, including the existing six-byte padded Commodore cell; a packed five-byte typed layout still requires coordinated layout/remapping work.

### 3.1 TIMESTAMP: packed nine-byte storage

**User decision, October 10:** store an I64 instant followed by one timezone byte. The packed L1 storage layout is:

| Byte offset | Bytes | Field | Encoding |
|---|---:|---|---|
| 0 | 8 | instant | Signed two's-complement I64, little-endian |
| 8 | 1 | timezone_id | Unsigned index into the declared zone table |

Packed size and array stride are nine bytes, without implicit padding. The type/format marker belongs to the descriptor or literal header and is not another byte per stored value. A machine may stage the instant in aligned workspace but must access/convert the packed layout explicitly, including odd-address array/record elements.

The descriptor declares epoch, time scale and tick unit (seconds, milliseconds or another specified unit). A timezone byte is an identifier, not an hour/minute offset. Proposed ID 0 means UTC; IDs 1–255 reference selected table entries such as `America/New_York`. Every stored value retains the timezone byte, replacing the earlier descriptor-only-zone optimization.

The scheme names at most 256 table identities. Freeze the table/registry identity, entries and rules version before use. A runtime can support a declared subset and must refuse unknown/unsupported IDs rather than substitute its local zone. Object/schema metadata or an explicitly compatible runtime registry supplies the mapping. Shared zone-table storage adds to the nine bytes per value.

Portable files cannot depend on a transient process-local zone handle: their schema must identify the mapping. Remapping IDs between registries is explicit; constants also reference the declared mapping.

This fixes stored field sizes/order, not the full temporal API or literal/call ABI. Epoch/unit formats, calendar conversion, timezone capabilities, local-time ambiguity, comparison/arithmetic and errors remain gates. No TIMESTAMP execution support is claimed.

### 3.2 DATE: four-byte Julian Day Number

**User selection, October 10:** use the continuous integer Julian Day Number (JDN), not YYYYDDD/YYDDD, fractional astronomical JD or MJD. The reference date 2026-10-10 maps to JDN **2461324**.

| Property | Planned contract |
|---|---|
| Family | `6` (DATE) |
| Format | `0` (signed 32-bit JDN); `1–E` reserved; `F` full descriptor |
| Type/format byte | `60`, in the new descriptor/header field |
| Stored value | One signed two's-complement I32 JDN |
| Byte order | Little-endian |
| Packed size / array stride | Four bytes, no implicit padding |
| Time/timezone | None |

```text
calendar date: 2026-10-10
JDN:           2461324 = 00258E8C
stored bytes:  8C 8E 25 00
```

The type marker is separate from the four stored bytes. Backends may use aligned native workspace but must access this packed layout correctly. A day offset increments/decrements JDN directly; subtraction of two DATE values yields their whole-day difference. Typed operation/result contracts must still specify checked overflow and supported calendar-domain bounds; month/year adjustments require calendar rules.

The carrier's range is signed 32-bit. The supported calendar conversion range, calendar convention and invalid-input/error rules remain to be frozen before execution. Preserve the selected JDN numbering, including the example above; do not silently use a shifted epoch, MJD, ordinal YYYYDDD or the fractional JD's noon boundary as the DATE value. No floating-point storage/conversion is required to retain a DATE.

The user's alternate representations of this date (YYYYDDD 2026283, YYDDD 26283, JD 2461323.5 and MJD 61323) remain distinct input/output formats. External files may still require eight-character date text or an ordinal field; convert at the specified boundary. YYYYDDD is not consecutive across years and YYDDD requires a century rule.

This selects the stored layout and DATE format 0 for the planned extension. It does not allocate an opcode, change current containers or implement calendar services. Refuse DATE where its profile/operations are not supplied.

### 3.3 UTF-8 validation contract

An explicitly UTF-8 CHARACTER/STRING format must validate input before decoding it as Unicode. Strict decoding rejects isolated continuation bytes (`80–BF`), invalid leading bytes, missing/non-continuation tails, truncated sequences, overlong forms, surrogate values U+D800–U+DFFF, and values above U+10FFFF. UTF-8 represents Unicode scalar values; an unassigned scalar is not malformed merely because the target cannot display it. [RFC 3629, sections 3–4](https://www.rfc-editor.org/rfc/rfc3629.html#section-3).

An encoded UTF-8 CHARACTER payload occupies one to four bytes, according to its leading byte: `0xxxxxxx` selects one, `110xxxxx` two, `1110xxxx` three and `11110xxx` four, subject to the validity restrictions below. The L1 type/format marker identifies CHARACTER plus UTF-8; the UTF-8 lead byte already supplies the sequence-length indication. No separate per-character byte-count marker is required by this proposal. The decoder validates every required continuation byte and the resulting scalar.

This is encoded payload length, not a commitment to a fixed four-byte character literal or to variable-size runtime slots. Inline bytecode decoding must account for the actual payload length once a typed-literal opcode/header is defined. Runtime scalar storage, arrays and frame/record strides remain separate layout contracts. A STRING's overall byte length or end-of-input boundary still needs to be known.

The valid byte-sequence ranges are:

| Lead byte | Second byte | Remaining bytes |
|---|---|---|
| `00–7F` | None | None |
| `C2–DF` | `80–BF` | None |
| `E0` | `A0–BF` | One `80–BF` |
| `E1–EC`, `EE–EF` | `80–BF` | One `80–BF` |
| `ED` | `80–9F` | One `80–BF` |
| `F0` | `90–BF` | Two `80–BF` |
| `F1–F3` | `80–BF` | Two `80–BF` |
| `F4` | `80–8F` | Two `80–BF` |

`C0/C1` and `F5–FF` are never valid leads. The special E0/F0 bounds prevent overlong forms; ED excludes surrogates and F4 excludes values above the scalar range. Do not decode surrogate halves individually or accept five/six-byte forms.

The planned strict decoder reports an encoding failure and the malformed sequence's start byte offset, without emitting a character for that sequence or reading beyond the declared input span. U+0000 is valid when present inside a length-delimited UTF-8 value; byte zero is not an implicit end marker for that format. Existing zero-terminated native buffer contracts remain distinct.

Streaming decoders may retain an incomplete sequence and request more input at a chunk boundary. Only an actual end-of-input with that pending sequence is truncation. Strict decoding does not silently switch to a native code page, discard bytes or insert a replacement character. An explicitly offered replacement mode requires its own byte-consumption/replacement/error-reporting contract; it is not assigned by this document.

Malformed UTF-8 and a valid scalar lacking a target glyph are separate cases: the former fails validation; the latter follows the declared conversion/fallback policy. Arbitrary raw bytes remain byte arrays rather than values asserted to be valid UTF-8.

Future conformance vectors must include:

- Valid boundaries: `00`, `7F`, `C2 80`, `DF BF`, `E0 A0 80`, `ED 9F BF`, `EE 80 80`, `EF BF BF`, `F0 90 80 80`, `F4 8F BF BF`.
- Invalid examples: `80`, `BF`, `C0 80`, `C1 BF`, `E0 80 80`, `F0 80 80 80`, `ED A0 80`, `ED BF BF`, `F4 90 80 80`, `F5 80 80 80`, `FF`, `C2 41`, `E2 82` at end-of-input.
- Every split point of a multibyte sequence, completion versus true end-of-input, prefixed malformed input for byte-offset checks, and unchanged sentinel bytes beyond a declared span.

The native/reference error identity and numeric mapping, decoder API and Unicode indexing units must be frozen before implementation. These are validation requirements, not a claim that current legacy string routines decode UTF-8.

### 3.4 UTF-16 code units, byte order and validation

UTF-16 CHARACTER/STRING formats must distinguish UTF-16LE and UTF-16BE explicitly; do not infer serialized order from the host CPU. Numeric format IDs remain unassigned. An encoded Unicode scalar occupies one or two 16-bit code units (two or four bytes). This is variable-length UTF-16, not fixed-width UCS-2. [Unicode Consortium UTF FAQ](https://www.unicode.org/faq/utf_bom.html).

| First code unit | Scalar-decoding rule |
|---|---|
| `0000–D7FF`, `E000–FFFF` | One code unit |
| `D800–DBFF` | High surrogate; require one following `DC00–DFFF` low surrogate |
| `DC00–DFFF` | Invalid at the start of a scalar; unpaired low surrogate |

A surrogate pair represents one supplementary scalar, not two characters. For example, U+0041 is unit `0041`; U+1F642 is pair `D83D DE42`. In LE byte form those are `41 00` and `3D D8 42 DE`; BE reverses bytes within each unit, not the order of the pair.

Strict scalar decoding rejects an unpaired high/low surrogate, a high surrogate followed by a non-low unit, and incomplete code units/pairs at actual end-of-input. Like UTF-8, incremental decoding can retain a partial unit/pair across chunks, must not over-read the declared span, and reports the malformed sequence's starting byte offset. U+0000 is valid inside length-delimited values. A replacement policy requires an explicit separate contract.

String length/index units must be declared: bytes, UTF-16 code units and Unicode scalar values are different counts. A source requiring code-unit operations may expose surrogate halves as units; its raw-unit storage/policy must be distinguished from strict Unicode scalar decoding. Such units cannot be independently converted to valid UTF-8 characters. Full source-language compatibility is not implied by adding UTF-16 labels.

Explicitly tagged LE/BE typed payloads do not need an extra BOM to choose order. Any BOM handling required by an external text-file schema belongs at that boundary; do not silently strip U+FEFF from an ordinary value. Surrogate structure supplies the per-scalar encoded-length indication after the type/format tag identifies UTF-16 and byte order. Runtime slot/frame/array layout remains a separate contract.

Conformance cases must cover unit boundaries (`0000`, `D7FF`, `E000`, `FFFF`), pairs `D800 DC00` and `DBFF DFFF`, both byte orders, lone/truncated/reversed surrogates, odd byte lengths, every unit/pair chunk split, error offsets and bounded reads. No UTF-16 decoder or native format ID is implemented by these requirements.

### 3.5 DECIMAL: packed BCD and declared scale

**User selection, October 10, revised:** DECIMAL uses a three-byte value header followed by packed-BCD magnitude digits. Its value is `signed coefficient * 10^(-scale)`. Family `8` identifies DECIMAL; the low nibble carries the sign: `0` positive (`80`), `1` negative (`81`). Qualifiers `2–E` are reserved; `F` remains the proposed full-descriptor reference. This replaces the earlier unimplemented binary-coefficient candidates and trailing BCD sign nibble.

**User requirement:** decimal size and decimal places must be explicit. Define size as **precision P** (total base-10 digits, excluding sign/decimal point) and decimal places as **scale S** (fractional digits in the initial fixed-scale form). `DECIMAL(P,S)` permits P−S integer digits and S fractional digits. This digit capacity is separate from the payload's byte size. A dBase text-field width is another property and can include sign, point and padding.

The self-contained descriptor-plus-value encoding is:

```text
[ byte 0: family/sign 80 or 81 ][ byte 1: precision P U8 ][ byte 2: scale S U8 ][ packed BCD digits ]
```

Require 1 <= P <= 255 and 0 <= S <= P, then check backend precision support. These metadata bounds do not promise 255-digit arithmetic. Negative or per-value scales require a separately specified extension. The digit payload length is `ceil(P / 2)` bytes; the complete header plus payload is `3 + ceil(P / 2)` bytes, without another length byte.

Examples, including the three-byte header:

```text
DECIMAL(5,2),  123.45: 80 05 02 01 23 45    (6 bytes total)
DECIMAL(5,2), -123.45: 81 05 02 01 23 45
DECIMAL(9,2),  123.45: 80 09 02 00 00 01 23 45
DECIMAL(4,2),   12.34: 80 04 02 12 34       (5 bytes total; no padding nibble)
```

The sign-bearing byte is per-value data, not a shared type property. Positive/negative headers denote the same DECIMAL(P,S) semantic type; type matching normalizes the sign qualifier, while constant identity retains the sign. A typed field/array can share P/S and the packed-BCD type descriptor, but each stored element must retain `[80 or 81][BCD digits]`; its packed stride is `1 + ceil(P / 2)`, without implicit padding. Sharing the complete sign-bearing header would lose independent signs. Self-contained literals use the complete three-byte header above; a full-descriptor-reference encoding needs its own per-value sign contract before use. No ambient scale or initializer magnitude determines the layout. No opcode or container version is allocated by selecting these bytes.

| Selected format | Type/format byte | Coefficient encoding | Stored payload bytes |
|---|---|---|---:|
| `0` | `80` | Positive packed-BCD magnitude | `ceil(precision / 2)` |
| `1` | `81` | Negative packed-BCD magnitude | `ceil(precision / 2)` |
| `2–E` | — | Reserved DECIMAL qualifiers | Refuse |
| `F` | `8F` | Full descriptor/reference | Defined by the validated descriptor |

Low-nibble meaning is family-specific: DECIMAL qualifiers 0/1 encode the value's sign, while INTEGER qualifiers 0/1 identify I8/I16 types. Sign is distinct from INTEGER signedness. These are selected storage bytes for the planned extension, not an implemented decimal backend.

Packed BCD places two magnitude digits per byte, most significant digit first, high nibble before low nibble. Leading zero digits fill unused declared precision. For odd P, add one zero padding nibble before the P digits; even P fills every payload nibble. Decimal point and scale are descriptor facts. Byte order does not depend on CPU endianness. This L1 layout moves the sign to the header; importing/exporting traditional packed decimal requires converting its trailing sign nibble. [IBM packed-decimal storage](https://www.ibm.com/docs/en/cobol-zos/6.3.0?topic=arithmetic-formats-numeric-data), [packed-decimal conversion](https://www.ibm.com/docs/en/iis/11.3.0?topic=codes-packed-decimal-conversion).

Moving the sign saves one byte for even P in a self-contained encoding and leaves odd-P size unchanged. With shared P/S, retaining the per-value sign byte gives the same element size as trailing-sign BCD for even P and one extra byte for odd P. This distinction must be included in array/record footprint reports.

Runtime arithmetic may use a proven exact binary-integer workspace, but that does not change the packed-BCD storage contract. Report descriptor/table overhead separately from payload size.

Precision/scale are mandatory; assignment/rescaling, multiplication/division result scale, rounding and overflow still need operation contracts before arithmetic. Intermediates may need greater precision than stored operands. Do not perform a wrapping integer or binary float operation and claim exact decimal results. Unsupported precision/operations are refused. A varying per-value scale requires a separate explicit layout contract.

Validate P/S, the exact payload span, header sign qualifier 0/1, digit nibbles 0–9 and the zero padding nibble for odd P. Reject invalid/truncated encodings without reading beyond the declared span. Define zero-sign normalization, malformed-data errors and conversion loss behavior before implementation. Exact decimal constants retain sign/digits/scale or equivalent exact base-10 metadata; binary64 remains the floating-constant metadata, not the decimal carrier.

dBase-style numeric text remains an external file schema: an adapter formats/parses its digits, sign, decimal point, padding and field width at the boundary. Compact internal decimal storage does not change those file bytes implicitly. No DECIMAL execution support is claimed by this storage selection.

### 3.6 Extended typed operations

**User decision, October 10:** express typed operations through an extended instruction carrying the same type/format selector and descriptor system used by variables, constants, array elements and record fields. This is the selected bytecode design; assigning actual opcode/operation bytes and implementing it remain separate gates.

The planned instruction shape is:

```text
[ EXT opcode: U8 ][ operation selector: U8 ][ type_format: U8 ]
[ descriptor-specific operands/reference and operation operands, as required ]
```

`EXT` and operation names below are symbolic; no opcode byte or numeric operation selector is allocated here. The type/format assignments are those already defined in this document. The instruction carries its selection explicitly, without changing a persistent numeric mode or requiring a type tag on every value-stack cell.

```text
EXT ADD 02                         ; I32 addition
EXT ADD 12                         ; Commodore floating addition
EXT ADD 13                         ; Atari BCD floating addition
EXT ADD 20                         ; IEEE binary64 addition
EXT ADD 8F <decimal_descriptor_ref>; DECIMAL addition, including P/S and policy
```

These illustrate type selection, not complete assembled instructions or a settled operand ABI. Compact selectors require an explicitly declared descriptor/policy context supplying any remaining rules; format F carries a validated full-descriptor reference. Use the same descriptor identity/encoding rules for storage and operations. A selector alone cannot supply integer overflow policy, decimal P/S, temporal epoch/units, string length/index units or other missing attributes. Descriptor-reference width, required trailing fields and exact instruction lengths must be frozen before emission/decoding.

For homogeneous arithmetic, the operation descriptor determines both operand types and the result type unless the operation's contract explicitly specifies otherwise. Source-language promotion is resolved by the frontend, with explicit conversions for differing types/profiles. Comparisons declare their result representation; conversions identify both source and destination descriptors. Typed loads/stores and literals use the same descriptor vocabulary. Each operation defines its permitted families, stack consumption/results, rounding, overflow, errors and failure state. Defining a type does not make every operation legal for it.

DECIMAL's sign-bearing value header is per-value data. Operation/type identity normalizes its 80/81 sign qualifiers: a DECIMAL addition handles both operand signs and computes its result sign. It must not interpret an instruction's type qualifier as a fixed sign for all operands. The full decimal descriptor supplies precision/scale and operation/result rules; floating sign remains in its payload as already specified.

The stack ABI remains a gate: it must specify whether an operation consumes addressed values or inline cells, exact cell counts/order, result placement, aliasing and error stack effects. The examples do not make an I32 one 16-bit stack cell or turn legacy RAV/STO into typed accesses. Existing ADD/SUB/MUL, FLOAT_* and FACC retain their baseline-1 meanings.

The two audiences share this boundary: a frontend emits an operation plus its requested descriptors; the reference interpreter and machine tools resolve and execute that defined operation. An offline linker may lower it to supported instruction sequences or bound native/software helpers, with layout/relocation remapping and the same declared semantics. An interpreter executing EXT directly must decode and validate the descriptor/operation combination. Every path declares capabilities and preserves the request, reports an expressly permitted adaptation, or refuses it. Unknown operations, missing descriptors and unsupported combinations cannot silently fall back to legacy arithmetic.

Before implementation, freeze prefix/sub-operation allocation, descriptor tails/references, literal/load/store/conversion forms, operand/result ABIs and version/capability rules. Coordinate encoder, decoder, packer, disassembler, linker/native translation and reference interpreter. Conformance must cover matching storage/operation descriptors, I32 cross-cell carries, each floating profile, explicit conversion, decimal sign normalization and P/S, reserved/truncated encodings, unsupported combinations and unchanged legacy behavior. This documents support in the design; individual interpreters may implement it later.

### 3.7 Composite records, row schemas and enums

**User clarification, October 10:** the requirement is structured state whose nested fields retain their type/schema information through operations. The user's `DBFILTER.PAS` supplies a concrete example of records containing arrays of other records and enum fields. This replaces the earlier declaration-scope interpretation of nesting; inheritance and parent/child casting are separate capabilities.

The source declares:

```pascal
TDBFilterKind = (fkExactStr, fkExactNum, fkRangeNum, fkStartsWith, fkFieldRange);
TDBMatchMode = (mmAny, mmAll);
TDBFilterSpecArray = array[1..8] of TDBFilterSpec;
TDBMatchGroupArray = array[1..4] of TDBMatchGroup;
```

`TDBMatchCursor.Groups` has type TDBMatchGroupArray; each group contains Mode, FilterCount and Filters; each filter contains Kind and its typed value/index fields. The descriptor graph is therefore:

```text
TDBMatchCursor
  Groups -> array[1..4] of TDBMatchGroup
    Mode -> TDBMatchMode
    Filters -> array[1..8] of TDBFilterSpec
      Kind -> TDBFilterKind
      ValueNum -> source LongInt / I32
      ValueStr -> source string[80] descriptor
```

**Frontend-to-L1 contract:** emit a record descriptor with ordered field identities and child descriptor references, and an array descriptor with explicit bounds and element descriptor. Preserve source enum identity, integer width, string length/storage semantics and parameter modes. The example's `var Cursor` is by-reference state; nested access such as `Cursor.Groups[g].Filters[f].Kind` must resolve each record field/array element without discarding its descriptor. The bounded Pascal strings require their declared source representation/conversion contract; they cannot be assumed to be QB fixed strings or generic heap strings merely from capacity.

**L1-to-machine contract:** resolve field offsets, array strides and total sizes from the complete descriptor graph and selected layout/profile. A nested field address combines the parent address, field offsets and each checked index times its declared stride. Preserve descriptor identity through calls, field selection, assignment/copy, filtering and serialization. Validate bounded offset/size calculations, descriptor references, array bounds and finite by-value layouts; reject recursive by-value containment. Reference-based recursion, allocation and lifetime require separate contracts. Raw MEM_COPY is valid only for a declared compatible layout/copy policy; fields with references or source-specific representation may require field-aware operations.

Records/arrays compose descriptors outside the primitive family nibble namespace. Nesting adds no new primitive type code. Composite descriptor/reference serialization and any EXT forms for whole-record/array operations remain schema/ABI gates; primitive format-F references must not be guessed to mean arbitrary composites. Source names can aid linkage/diagnostics, while implementations consume resolved identities.

**dBase row requirement:** the adjacent source `DBF.PAS` defines TDBFHeader.Fields as an array of TDBFColumn, whose fields include Name, FieldType, Length, Decimals and Offset. A row operation must retain its association with this complete schema, through a shared descriptor reference or explicit schema argument alongside its payload. Selecting/streaming/copying a row must not leave raw bytes without the metadata required to interpret its columns. Selecting a field retains the relevant field descriptor; a projection or conversion supplies the resulting schema. Sharing one schema across rows is permitted; carrying the association does not require duplicating every field header inside each row payload. Descriptor lifetime must cover all operations using the row.

Keep external field width, scale, text encoding and file offset separate from internal typed precision, representation and linked offsets. A DBF numeric text width is not automatically DECIMAL precision or BCD payload size. Convert only at the declared file boundary and preserve or explicitly regenerate the file schema. A schema known at compile/link time may be specialized; a schema read from a file at runtime requires explicitly supported descriptor validation/access and lifetime rules. This requirement does not alter existing DBF bytes or claim a complete DBF runtime.

### 3.7.1 Enum descriptors

An enum descriptor declares its own identity, named members/ordinal mapping, underlying INTEGER descriptor, valid domain and conversion/operation rules. Enum values use integer storage with these additional constraints; no new primitive family or nibble is assigned here. Identical carriers or ordinals do not make two enum types interchangeable. The frontend resolves names; runtime name strings need only be retained when an operation such as formatting requires them.

For the declaration-order ordinal model in the Pascal example, TDBFilterKind maps fkExactStr through fkFieldRange to 0–4, and TDBMatchMode maps mmAny/mmAll to 0/1. These logical ordinals do not choose their physical byte width: enum packing, record alignment and binary/source ABI must be declared and independently verified. A two-member enum is not implicitly BOOLEAN. Assignment, comparison, case selection, ordinal conversion and invalid-value handling follow the selected source policy; implicit arithmetic on arbitrary enum values is not authorized. Extended operations reference the complete enum descriptor when its identity/domain is needed, not just its INTEGER carrier byte.

Before implementation, freeze record/array/enum descriptor identities and serialization, source layout/enum policies, row/schema association and lifetime, operation support and reference validation. Conformance must cover the Cursor/Groups/Filters path, boundary indices and neighboring fields, independently updated nested state through by-reference calls, enum mappings and invalid/cross-enum conversions, whole-record copy policy and row/field schema preservation through filtering and file conversion. These are designed contracts; current nested-record/enum frontend support is not claimed.

## 4. Wide literal payload proposals

### 4.1 LONG / I32

I32 uses family `0`, signed-32 format `2`, and two raw 16-bit payload blocks:

```text
100000 = 000186A0
type/format: 02
high word:   0001
low word:    86A0
payload:     00 01 86 A0
```

The inline proposal is high-word first, bytes high-first inside each word. Signedness applies to their combined 32-bit pattern, not to each raw word separately. Marker plus payload occupies five bytes before any instruction prefix or required policy reference; no five-byte opcode is allocated here.

High-then-low pushes put low on top if the literal uses two 16-bit stack cells. Freeze that push/consume ABI before use. Address-based initialization is another possible effect. Existing LIC still pushes only one 16-bit cell.

### 4.2 64-bit DOUBLE

DOUBLE is family `2`: `20` selects IEEE binary64 and `21` selects MBF double. A 64-bit payload can be two raw 32-bit blocks or four 16-bit cells:

```text
IEEE binary64 1.0:
type/format:  20
high 32 bits: 3FF00000
low 32 bits:  00000000
16-bit parts: 3FF0 0000 0000 0000
```

These are floating bits, not conversion to integers. IEEE and MBF doubles have different layouts. Portable floating metadata remains eight-byte little-endian binary64; splitting it does not change that order. Inline payload format/order and four-cell stack effects need explicit definitions. Convert to the target's declared representation; splitting blocks does not restore earlier precision loss.

## 5. Versioning, refusal and scope

Refuse reserved family `C–F`, INTEGER format `8–E`, SINGLE format `4–E`, DOUBLE format `2–E`, DATE format `1–E`, DECIMAL qualifier `2–E`, missing format-F references and unsupported descriptors before execution. Do not silently narrow values, substitute floats or infer host defaults. Assigning a family/format does not require every interpreter to supply it.

No existing opcode bits, container fields or native ordinals are reassigned. Coordinate the new numeric schema with text format 5 and freeze its version/capability rules. Future families may use reserved slots through a versioned definition; never recycle an established meaning.

The initial proof remains typed storage, I16/MBF SINGLE/MBF DOUBLE for GW/8088, then I32/QB LONG. Wider addresses/program counters, managed object models and execution of every family are separate work. Plan C lists implementation surfaces, ABI/layout gates and evidence requirements.
