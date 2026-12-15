# Current L1 Opcode Specification

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

**Status:** L1 baseline 1: the instruction encoding. The tables are generated from the contract file, [l1_contract.py](l1_contract.py); edit that, then run `python the toolchain. A test fails while this document is out of date.
**Last reviewed:** October 9, 2026
**Scope:** The current compiler, packer and interpreters; wide jumps remain proposed

## 1. Sources and terminology

The contract file is the definition. l1asm.py (the encoder), l1native.py's decoder, l1disasm.py and the interpreters' dispatch tables are implementations of it, checked against it by the reference implementation. The portable container is documented in [l1_file_spec.md](../l1_file_spec.md). The former contents of this document are preserved as C64 Hardware and ROM Symbol Reference.

The separate [planned type/format specification](type_spec.md) defines nine primary families and family-specific qualifiers. Its byte belongs to a new descriptor/header schema and is an operand of the selected [extended typed operations](type_spec.md#36-extended-typed-operations), mirroring variable descriptors. The planned shape is `[EXT opcode, operation selector, type_format, required descriptor/operation operands]`; EXT and operation bytes remain unallocated. This does not reuse the opcode's high-nibble dispatch as a type field. Exact instruction lengths, descriptor references and stack contracts must be frozen before implementation; current generated opcode tables remain baseline 1.

There are **256 opcode bytes**, dispatched through 16 high-nibble classes. OPR and SYS each have **32 sub-operation slots** spanning two nibbles; the sub-operation is the opcode's low five bits, with no separate byte. Native ordinals and an object's short-call slots are separate numbering systems.

Lengths include the opcode. Instruction operands are big-endian; relative displacements are signed bytes measured from the instruction's end. An image address is relocated by the linker. Words in the data image are little-endian. The stack picture `[a b] -> [c]` lists cells bottom to top: `b` is the top before, `c` after.

A **placeholder** is assigned and reserved but not implemented; a **retired** byte was once defined and is never reused; an **undefined** byte has no instruction. None of the three may run: the linker refuses an object containing one, and an interpreter that meets one stops with ?SYNTAX ERROR and the line, as it does for an implemented form its build left out (the baseline plan, 3.3). A form marked *not emitted* is implemented but produced by no front end today; baseline 1's supported set is the implemented, emitted forms.

## 2. Allocation summary

<!-- generated: summary -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Space | Implemented | Placeholder | Retired | Undefined |
|---|---:|---:|---:|---:|
| All 256 bytes | 213 | 13 | 1 | 29 |
| OPR `$80-$9F` | 23 | 9 | 0 | 0 |
| SYS `$E0-$FF` | 25 | 4 | 1 | 2 |
<!-- end generated -->

## 3. Instruction byte map

<!-- generated: byte-map -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Opcode bytes | Instruction | Length | Operands | Stack | Status |
|---|---|---:|---|---|---|
| `$00` | BR | 3 | target:word | `[] -> []` | Implemented |
| `$01` | BR rel | 2 | d:rel8 | `[] -> []` | Implemented |
| `$02` | LINE +n | 2 | n:u8 | `[] -> []` | Implemented |
| `$03-$0F` | LINE +k | 1 | — | `[] -> []` | Implemented |
| `$10-$3F` | CALL slot | 1 | — | `the native's own` | Implemented |
| `$40` | BNZ | 3 | target:word | `[c] -> []` | Implemented |
| `$41` | BNZ rel | 2 | d:rel8 | `[c] -> []` | Implemented |
| `$42` | GOSUB rel | 2 | d:rel8 | `[] -> [line ret]` | Implemented |
| `$43-$4F` | unassigned | — | — | — | Undefined: refused |
| `$50-$7F` | LAD data | 2 | lo:u8 | `[] -> [a]` | Implemented |
| `$A0-$AF` | LIC small | 1 | — | `[] -> [k]` | Implemented |
| `$B0-$B7` | LIC medium | 2 | lo:u8 | `[] -> [n]` | Implemented |
| `$B8` | LIC | 3 | w:word | `[] -> [w]` | Implemented |
| `$B9` | FINT | 1 | — | `[] -> [i]` | Implemented |
| `$BA` | FITOF | 1 | — | `[i] -> []` | Implemented |
| `$BB` | FLDP | 1 | — | `[addr] -> []` | Implemented |
| `$BC` | FSTP | 1 | — | `[addr] -> []` | Implemented |
| `$BD-$BF` | undefined float byte | — | — | — | Undefined: refused |
| `$C0` | LAD | 3 | a:word | `[] -> [a]` | Implemented |
| `$C1` | FLD slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C2` | FST slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C3` | FADD slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C4` | FSUB slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C5` | FSUBR slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C6` | FMUL slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C7` | FDIV slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C8` | FDIVR slot | 2 | k:u8 | `[] -> []` | Implemented |
| `$C9` | FCMP slot | 2 | k:u8 | `[] -> [s]` | Implemented |
| `$CA-$CE` | undefined slot form | — | — | — | Undefined: refused |
| `$CF` | LAD frame | 3 | d:word | `[] -> [a]` | Implemented |
| `$D0` | CALL | 3 | target:word | `a procedure's or a native's` | Implemented |
| `$D1` | FLD slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D2` | FST slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D3` | FADD slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D4` | FSUB slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D5` | FSUBR slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D6` | FMUL slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D7` | FDIV slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D8` | FDIVR slot+256 | 2 | k:u8 | `[] -> []` | Implemented |
| `$D9` | FCMP slot+256 | 2 | k:u8 | `[] -> [s]` | Implemented |
| `$DA-$DF` | undefined slot form | — | — | — | Undefined: refused |
| `$80-$9F` | OPR | 1 | — | see section 4 | |
| `$E0-$FF` | SYS | varies | — | see section 5 | |
<!-- end generated -->

Short LAD offsets are relative to the code's end in the logical image; the linker gives the interpreter that address. LIC values are 16-bit bit patterns; negative integers are their two's-complement forms.

The LAD and CALL level forms (`$C1-$CF`, `$D1-$DF` as "levels 1-15") are retired: static-link level chasing was never implemented, and since October 7, 2026 those bytes are the float slot operations and the frame LAD (`$CF`). `l1asm.enc_lad`/`enc_call` still take a level argument; only level 0 is valid.

## 4. OPR `$80-$9F`

<!-- generated: opr -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Opcode | Sub | Mnemonic | Length | Stack | Effect | Build feature | Status |
|---|---|---|---:|---|---|---|---|
| `$80` | `$00` | HALT | 1 | `[] -> []` | End the program: return to the machine. | core | Implemented |
| `$81` | `$01` | ADD | 1 | `[a b] -> [a+b]` | a + b. | core | Implemented |
| `$82` | `$02` | SUB | 1 | `[a b] -> [a-b]` | a - b. | core | Implemented |
| `$83` | `$03` | MUL | 1 | `[a b] -> [a*b]` | The low 16 bits of a \* b (the same for signed and unsigned). | core | Implemented |
| `$84` | `$04` | DIV | 1 | `[a b] -> [a/b]` | Signed a / b, truncated toward zero. b = 0 gives 0 (no error: the front end tests for it). | core | Implemented |
| `$85` | `$05` | MOD | 1 | `[a b] -> [a mod b]` | The remainder of signed a / b, with a's sign (-7 MOD 3 = -1). b = 0 gives 0. | OPR_MOD | Implemented |
| `$86` | `$06` | NEG | — | — |  | — | Placeholder: refused |
| `$87` | `$07` | NOT | 1 | `[a] -> [a=0]` | 1 if a is 0, else 0 (logical, not bitwise). | core | Implemented |
| `$88` | `$08` | SETE | 1 | `[a b] -> [a=b]` | 1 if a = b, else 0. | core | Implemented |
| `$89` | `$09` | SETLT | 1 | `[a b] -> [a<b]` | 1 if a < b, else 0. | core | Implemented |
| `$8A` | `$0A` | SETGT | 1 | `[a b] -> [a>b]` | 1 if a > b, else 0. | core | Implemented |
| `$8B` | `$0B` | SWAP | 1 | `[a b] -> [b a]` | Exchange the top two cells. | core | Implemented |
| `$8C` | `$0C` | RET | 1 | `the frame's` | Return from an L1 procedure entered by CALL: back to the caller and its frame. | core | Implemented |
| `$8D` | `$0D` | RAV | 1 | `[addr] -> [*addr]` | Replace the address on top with the word stored there. | core | Implemented |
| `$8E` | `$0E` | STO | 1 | `[addr v] -> []` | Store v (a word) at addr. | core | Implemented |
| `$8F` | `$0F` | INC | 1 | `[n] -> [n uninitialized cells]` | Pop n; reserve n cells on the stack. | core | Implemented; not emitted |
| `$90` | `$10` | INB | — | — | Assigned to port input. | — | Placeholder: refused |
| `$91` | `$11` | OUTB | — | — | Assigned to port output. | — | Placeholder: refused |
| `$92` | `$12` | OPEN | 1 | `[file device secondary name] -> [ok]` | Open logical file `file` on `device` with `secondary` and the name (a string pointer, 0 for none). Push file on success, 0 on failure. The raw, machine-specific form (a Commodore's device numbers): a portable object opens by kind (FILE_OPEN). | OPR_OPEN | Implemented |
| `$93` | `$13` | CLOSE | 1 | `[handle] -> [ok]` | Close the handle (FILE_OPEN's, or a raw OPEN's file); push 1 on success, 0 on failure. | OPR_CLOSE | Implemented |
| `$94` | `$14` | READ | — | — |  | — | Placeholder: refused |
| `$95` | `$15` | WRITE | 1 | `[ch handle] -> []` | Write the character ch (low byte) to the current output channel. handle is ignored. | core | Implemented |
| `$96` | `$16` | LASTERROR | — | — |  | — | Placeholder: refused |
| `$97` | `$17` | GETIN | 1 | `[] -> [ch]` | Push the next character waiting on the current input channel, 0 if none (never waits). | OPR_GETIN | Implemented |
| `$98` | `$18` | PRINTI | 1 | `[v handle] -> []` | Print v on the current output channel as BASIC prints a number: a minus sign or a space, the decimal digits, then a space (-5 is "-5 ", 7 is " 7 "). handle is ignored. | core | Implemented |
| `$99` | `$19` | LOAD | — | — |  | — | Placeholder: refused |
| `$9A` | `$1A` | SAVE | — | — |  | — | Placeholder: refused |
| `$9B` | `$1B` | DUP | 1 | `[a] -> [a a]` | Push a copy of the top cell. | OPR_DUP | Implemented |
| `$9C` | `$1C` | VERIFY | — | — |  | — | Placeholder: refused |
| `$9D` | `$1D` | ALLOC | — | — |  | — | Placeholder: refused |
| `$9E` | `$1E` | BPEEK | 1 | `[addr] -> [byte]` | The byte at addr (machine address), zero-extended. | core | Implemented |
| `$9F` | `$1F` | BPOKE | 1 | `[addr byte] -> []` | Store the low byte at addr (machine address). | core | Implemented |
<!-- end generated -->

Similar functionality reached through a native routine does not make an OPR slot free.

## 5. SYS `$E0-$FF`

<!-- generated: sys -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Opcode | Sub | Mnemonic | Length | Stack | Effect | Build feature | Status |
|---|---|---|---:|---|---|---|---|
| `$E0` | `$00` | NOP | 1 | `[] -> []` | Nothing. | core | Implemented; not emitted |
| `$E1` | `$01` | FREE | — | — |  | — | Placeholder: refused |
| `$E2` | `$02` | AND | 1 | `[a b] -> [a&&b]` | 1 if both a and b are nonzero, else 0 (logical). | core | Implemented; not emitted |
| `$E3` | `$03` | OR | 1 | `[a b] -> [a\|\|b]` | 1 if a or b is nonzero, else 0 (logical). | core | Implemented; not emitted |
| `$E4` | `$04` | IBR | 1 | `[target] -> []` | Continue at the popped image address (a computed GOTO). | SYS_IBR | Implemented |
| `$E5` | `$05` | ICALL | — | — | Its encoder writes a level byte; no interpreter consumes it. | — | Placeholder: refused |
| `$E6` | `$06` | WPEEK | 1 | `[addr] -> [*addr]` | As RAV, for a computed address (an array element). | core | Implemented |
| `$E7` | `$07` | WPOKE | 1 | `[addr v] -> []` | As STO, for a computed address. | core | Implemented |
| `$E8` | `$08` | READST | 1 | `[] -> [st]` | Push the I/O status of the last input/output operation. | SYS_READST | Implemented |
| `$E9` | `$09` | FRE | — | — | FRE is the FRE native. | — | Placeholder: refused |
| `$EA` | `$0A` | BCOPY | — | — |  | — | Placeholder: refused |
| `$EB` | `$0B` | INPUT | 1 | `[] -> [i]` | Read a line from the current input channel; push it as a signed integer (a decimal fraction floors). | SYS_INPUT | Implemented; not emitted |
| `$EC` | `$0C` | CHKOUT | 1 | `[handle] -> []` | Make the handle the current output channel. | SYS_CHKOUT | Implemented |
| `$ED` | `$0D` | CLRCHN | 1 | `[] -> []` | Restore the console as the current input and output channels. | SYS_CLRCHN | Implemented |
| `$EE` | `$0E` | CHKIN | 1 | `[handle] -> []` | Make the handle the current input channel. | SYS_CHKIN | Implemented |
| `$EF` | `$0F` | BAND | 1 | `[a b] -> [a&b]` | Bitwise a AND b. | core | Implemented |
| `$F0` | `$10` | BXOR | 1 | `[a b] -> [a^b]` | Bitwise a XOR b. | core | Implemented |
| `$F1` | `$11` | SYSCALL | 1 | `[addr] -> []` | Run the machine code at addr (machine address) as a subroutine. | core | Implemented |
| `$F2` | `$12` | BOR | 1 | `[a b] -> [a\|b]` | Bitwise a OR b. | SYS_BOR | Implemented |
| `$F3` | `$13` | SOURCE | — | — | The first source marker (5 bytes, line:statement), September 27-30, 2026. Never reused. | — | Retired: refused, never reused |
| `$F4` | `$14` | LINE | 3 | `[] -> []` | A source line's first statement: the current source line = n. | SYS_LINES | Implemented |
| `$F5` | `$15` | STMT | 1 | `[] -> []` | A further statement of the current line starts here. | SYS_LINES | Implemented |
| `$F6` | `$16` | RELINE | 3 | `[] -> []` | Back in line n in mid-line (a GOSUB's return, a FOR loop's top): the current source line = n; not a statement start. | SYS_LINES | Implemented |
| `$F7` | `$17` | NEXT | 9 | `[] -> []` | An integer FOR loop's NEXT: var += step; continue at target while var <= limit (step >= 0) or var >= limit (step < 0), signed. | SYS_NEXT | Implemented |
| `$F8` | `$18` | FNEXT | 9 | `[] -> []` | The same for a float FOR loop: var, limit and step are floats. | SYS_FNEXT | Implemented |
| `$F9` | `$19` | NATIVE | 3 | `the translated code's` | Run the machine code at addr: a loop the link step translated; it continues the bytecode where it leaves. | core | Implemented; not emitted |
| `$FA` | `$1A` | GOSUB | 3 | `[] -> [line ret]` | Push the current source line and the return address; continue at the target. | SYS_GOSUB | Implemented |
| `$FB` | `$1B` | GRET | 1 | `[line ret] -> []` | Return from GOSUB: restore the source line, continue at ret. | SYS_GOSUB | Implemented |
| `$FC` | `$1C` | ENTER | 4 | `[] -> [s, size bytes of zeroed locals]` | A procedure's first instruction: push s, then reserve and zero `size` bytes of locals, the first s words string slots. Collects strings first if the stack would meet the heap. | FRAMES | Implemented |
| `$FD` | `$1D` | LEAVE | 2 | `the frame and n parameter cells` | Drop the locals, return to the caller and its frame, then drop the n parameter cells the caller pushed. | FRAMES | Implemented |
| `$FE` | `$1E` | unassigned | — | — | Extension space. | — | Undefined: refused |
| `$FF` | `$1F` | unassigned | — | — | Extension space. | — | Undefined: refused |
<!-- end generated -->

Inline operands are listed per instruction in section 6. SYSCALL (`$F1`) runs a user's machine code; it is distinct from a linked native CALL and from short-call slots. NATIVE (`$F9`) is written by a machine's link step (native-loop translation), never by a front end, so it never appears in a portable object.

## 6. Every implemented form

<!-- generated: details -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
### `$00` BR

Continue at the target.

- length 3; stack `[] -> []`; operands target (word); address: image; build feature: core.

### `$01` BR rel

Continue at the end of this instruction + d.

- length 2; stack `[] -> []`; operands d (rel8); address: code-rel; build feature: core.

### `$02` LINE +n

The current source line += n (n 1..255): a line entered only by falling in from the line before.

- length 2; stack `[] -> []`; operands n (u8); build feature: SYS_LINES.
- Never in a program that uses TRAP: RESUME re-runs a marker with the line already restored.

### `$03-$0F` LINE +k

The current source line += k, k = opcode - $02 (1..13).

- length 1; stack `[] -> []`; build feature: SYS_LINES.
- As LINE +n.

### `$10-$3F` CALL slot

Call the native in the object's short-call table at slot = opcode - $10 (0..47).

- length 1; stack `the native's own`; build feature: SHORT_CALLS.
- The table is the object's (its natives, most-called first); the linker binds each slot.

### `$40` BNZ

Pop c; if c is not 0, continue at the target.

- length 3; stack `[c] -> []`; operands target (word); address: image; build feature: core.

### `$41` BNZ rel

Pop c; if c is not 0, continue at the end of this instruction + d.

- length 2; stack `[c] -> []`; operands d (rel8); address: code-rel; build feature: core.

### `$42` GOSUB rel

As GOSUB, its target the end of this instruction + d.

- length 2; stack `[] -> [line ret]`; operands d (rel8); address: code-rel; build feature: SYS_GOSUB.

### `$50-$7F` LAD data

Push the address of data offset n = ((opcode - $50) << 8) \| byte (0..$2FFF): the code's end + n.

- length 2; stack `[] -> [a]`; operands lo (u8); address: data; build feature: core.

### `$80` HALT

End the program: return to the machine.

- length 1; stack `[] -> []`; build feature: core.

### `$81` ADD

a + b.

- length 1; stack `[a b] -> [a+b]`; integers: wrap16; build feature: core.

### `$82` SUB

a - b.

- length 1; stack `[a b] -> [a-b]`; integers: wrap16; build feature: core.

### `$83` MUL

The low 16 bits of a \* b (the same for signed and unsigned).

- length 1; stack `[a b] -> [a*b]`; integers: wrap16; build feature: core.

### `$84` DIV

Signed a / b, truncated toward zero. b = 0 gives 0 (no error: the front end tests for it).

- length 1; stack `[a b] -> [a/b]`; integers: signed16; build feature: core.
- -32768 / -1 wraps to -32768.

### `$85` MOD

The remainder of signed a / b, with a's sign (-7 MOD 3 = -1). b = 0 gives 0.

- length 1; stack `[a b] -> [a mod b]`; integers: signed16; build feature: OPR_MOD.

### `$87` NOT

1 if a is 0, else 0 (logical, not bitwise).

- length 1; stack `[a] -> [a=0]`; build feature: core.

### `$88` SETE

1 if a = b, else 0.

- length 1; stack `[a b] -> [a=b]`; build feature: core.

### `$89` SETLT

1 if a < b, else 0.

- length 1; stack `[a b] -> [a<b]`; integers: signed16; build feature: core.

### `$8A` SETGT

1 if a > b, else 0.

- length 1; stack `[a b] -> [a>b]`; integers: signed16; build feature: core.

### `$8B` SWAP

Exchange the top two cells.

- length 1; stack `[a b] -> [b a]`; build feature: core.

### `$8C` RET

Return from an L1 procedure entered by CALL: back to the caller and its frame.

- length 1; stack `the frame's`; build feature: core.
- Procedures with ENTER return with LEAVE, which also drops their parameters.

### `$8D` RAV

Replace the address on top with the word stored there.

- length 1; stack `[addr] -> [*addr]`; build feature: core.

### `$8E` STO

Store v (a word) at addr.

- length 1; stack `[addr v] -> []`; build feature: core.

### `$8F` INC

Pop n; reserve n cells on the stack.

- length 1; stack `[n] -> [n uninitialized cells]`; build feature: core; not emitted by today's front ends.

### `$92` OPEN

Open logical file `file` on `device` with `secondary` and the name (a string pointer, 0 for none). Push file on success, 0 on failure. The raw, machine-specific form (a Commodore's device numbers): a portable object opens by kind (FILE_OPEN).

- length 1; stack `[file device secondary name] -> [ok]`; build feature: OPR_OPEN.

### `$93` CLOSE

Close the handle (FILE_OPEN's, or a raw OPEN's file); push 1 on success, 0 on failure.

- length 1; stack `[handle] -> [ok]`; build feature: OPR_CLOSE.
- The Atari: a file's IOCB closed (the Atari's I/O, part 2).

### `$95` WRITE

Write the character ch (low byte) to the current output channel. handle is ignored.

- length 1; stack `[ch handle] -> []`; build feature: core.

### `$97` GETIN

Push the next character waiting on the current input channel, 0 if none (never waits).

- length 1; stack `[] -> [ch]`; build feature: OPR_GETIN.

### `$98` PRINTI

Print v on the current output channel as BASIC prints a number: a minus sign or a space, the decimal digits, then a space (-5 is "-5 ", 7 is " 7 "). handle is ignored.

- length 1; stack `[v handle] -> []`; integers: signed16; build feature: core.

### `$9B` DUP

Push a copy of the top cell.

- length 1; stack `[a] -> [a a]`; build feature: OPR_DUP.
- Formerly reserved for PUTC, which WRITE covers (the design record).

### `$9E` BPEEK

The byte at addr (machine address), zero-extended.

- length 1; stack `[addr] -> [byte]`; address: machine; build feature: core.

### `$9F` BPOKE

Store the low byte at addr (machine address).

- length 1; stack `[addr byte] -> []`; address: machine; build feature: core.
- A machine may protect addresses its interpreter depends on.

### `$A0-$AF` LIC small

Push k = opcode & $0F (0..15).

- length 1; stack `[] -> [k]`; build feature: core.

### `$B0-$B7` LIC medium

Push n = ((opcode & 7) << 8) \| byte (0..2047).

- length 2; stack `[] -> [n]`; operands lo (u8); build feature: core.

### `$B8` LIC

Push the 16-bit word w.

- length 3; stack `[] -> [w]`; operands w (word); build feature: core.

### `$B9` FINT

Push the float accumulator as an integer, truncated toward zero (-3.5 is -3): FLOAT_TO_INT_SAFE's rule.

- length 1; stack `[] -> [i]`; errors: ILLEGAL_QUANTITY; build feature: FACC.

### `$BA` FITOF

The float accumulator = the popped signed integer.

- length 1; stack `[i] -> []`; integers: signed16; build feature: FACC.

### `$BB` FLDP

The float accumulator = the float at addr.

- length 1; stack `[addr] -> []`; build feature: FACC.

### `$BC` FSTP

Store the float accumulator at addr.

- length 1; stack `[addr] -> []`; build feature: FACC.

### `$C0` LAD

Push the image address a.

- length 3; stack `[] -> [a]`; operands a (word); address: image; build feature: core.

### `$C1` FLD slot

The float accumulator = float slot k (0..255).

- length 2; stack `[] -> []`; operands k (u8); address: slot; build feature: FACC.

### `$C2` FST slot

Float slot k = the float accumulator.

- length 2; stack `[] -> []`; operands k (u8); address: slot; build feature: FACC.

### `$C3` FADD slot

The accumulator += slot k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$C4` FSUB slot

The accumulator -= slot k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$C5` FSUBR slot

The accumulator = slot k - the accumulator.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$C6` FMUL slot

The accumulator \*= slot k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$C7` FDIV slot

The accumulator /= slot k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW, DIVISION_BY_ZERO; build feature: FACC.

### `$C8` FDIVR slot

The accumulator = slot k / the accumulator.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW, DIVISION_BY_ZERO; build feature: FACC.

### `$C9` FCMP slot

Push the sign of (the accumulator - slot k): -1, 0 or 1.

- length 2; stack `[] -> [s]`; operands k (u8); address: slot; build feature: FACC.

### `$CF` LAD frame

Push the running procedure's frame + d (d signed): a local, a parameter, a result.

- length 3; stack `[] -> [a]`; operands d (word); address: frame; build feature: FRAMES.

### `$D0` CALL

Call the target: an L1 procedure (pushes the caller's frame and the return address; the frame becomes the stack top), or, when the linker bound the target to a native, that native.

- length 3; stack `a procedure's or a native's`; operands target (word); address: image; build feature: core.

### `$D1` FLD slot+256

The float accumulator = float slot 256 + k (256..511).

- length 2; stack `[] -> []`; operands k (u8); address: slot; build feature: FACC.

### `$D2` FST slot+256

Float slot 256 + k = the float accumulator.

- length 2; stack `[] -> []`; operands k (u8); address: slot; build feature: FACC.

### `$D3` FADD slot+256

The accumulator += slot 256 + k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$D4` FSUB slot+256

The accumulator -= slot 256 + k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$D5` FSUBR slot+256

The accumulator = slot 256 + k - the accumulator.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$D6` FMUL slot+256

The accumulator \*= slot 256 + k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW; build feature: FACC.

### `$D7` FDIV slot+256

The accumulator /= slot 256 + k.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW, DIVISION_BY_ZERO; build feature: FACC.

### `$D8` FDIVR slot+256

The accumulator = slot 256 + k / the accumulator.

- length 2; stack `[] -> []`; operands k (u8); address: slot; errors: OVERFLOW, DIVISION_BY_ZERO; build feature: FACC.

### `$D9` FCMP slot+256

Push the sign of (the accumulator - slot 256 + k): -1, 0 or 1.

- length 2; stack `[] -> [s]`; operands k (u8); address: slot; build feature: FACC.

### `$E0` NOP

Nothing.

- length 1; stack `[] -> []`; build feature: core; not emitted by today's front ends.

### `$E2` AND

1 if both a and b are nonzero, else 0 (logical).

- length 1; stack `[a b] -> [a&&b]`; build feature: core; not emitted by today's front ends.

### `$E3` OR

1 if a or b is nonzero, else 0 (logical).

- length 1; stack `[a b] -> [a||b]`; build feature: core; not emitted by today's front ends.

### `$E4` IBR

Continue at the popped image address (a computed GOTO).

- length 1; stack `[target] -> []`; address: image; build feature: SYS_IBR.

### `$E6` WPEEK

As RAV, for a computed address (an array element).

- length 1; stack `[addr] -> [*addr]`; build feature: core.

### `$E7` WPOKE

As STO, for a computed address.

- length 1; stack `[addr v] -> []`; build feature: core.

### `$E8` READST

Push the I/O status of the last input/output operation.

- length 1; stack `[] -> [st]`; build feature: SYS_READST.

### `$EB` INPUT

Read a line from the current input channel; push it as a signed integer (a decimal fraction floors).

- length 1; stack `[] -> [i]`; build feature: SYS_INPUT; not emitted by today's front ends.

### `$EC` CHKOUT

Make the handle the current output channel.

- length 1; stack `[handle] -> []`; build feature: SYS_CHKOUT.
- The Atari: a file's IOCB, its bytes written as they are (13 is 13).

### `$ED` CLRCHN

Restore the console as the current input and output channels.

- length 1; stack `[] -> []`; build feature: SYS_CLRCHN.

### `$EE` CHKIN

Make the handle the current input channel.

- length 1; stack `[handle] -> []`; build feature: SYS_CHKIN.
- The Atari: a file's IOCB; reading a line, its end of line (155) is a RETURN (13) too.

### `$EF` BAND

Bitwise a AND b.

- length 1; stack `[a b] -> [a&b]`; build feature: core.

### `$F0` BXOR

Bitwise a XOR b.

- length 1; stack `[a b] -> [a^b]`; build feature: core.

### `$F1` SYSCALL

Run the machine code at addr (machine address) as a subroutine.

- length 1; stack `[addr] -> []`; address: machine; build feature: core.

### `$F2` BOR

Bitwise a OR b.

- length 1; stack `[a b] -> [a|b]`; build feature: SYS_BOR.

### `$F4` LINE

A source line's first statement: the current source line = n.

- length 3; stack `[] -> []`; operands n (word); build feature: SYS_LINES.
- With TRAP, a statement start: the point RESUME returns to.

### `$F5` STMT

A further statement of the current line starts here.

- length 1; stack `[] -> []`; build feature: SYS_LINES.
- Emitted only in programs that use TRAP; otherwise nothing.

### `$F6` RELINE

Back in line n in mid-line (a GOSUB's return, a FOR loop's top): the current source line = n; not a statement start.

- length 3; stack `[] -> []`; operands n (word); build feature: SYS_LINES.

### `$F7` NEXT

An integer FOR loop's NEXT: var += step; continue at target while var <= limit (step >= 0) or var >= limit (step < 0), signed.

- length 9; stack `[] -> []`; operands var (word), limit (word), step (word), target (word); address: image; integers: wrap16; build feature: SYS_NEXT.

### `$F8` FNEXT

The same for a float FOR loop: var, limit and step are floats.

- length 9; stack `[] -> []`; operands var (word), limit (word), step (word), target (word); address: image; errors: OVERFLOW; build feature: SYS_FNEXT.

### `$F9` NATIVE

Run the machine code at addr: a loop the link step translated; it continues the bytecode where it leaves.

- length 3; stack `the translated code's`; operands addr (word); address: machine; build feature: core; not emitted by today's front ends.
- Written by a machine's link step (native-loop translation), never by a front end: not in a portable object.

### `$FA` GOSUB

Push the current source line and the return address; continue at the target.

- length 3; stack `[] -> [line ret]`; operands target (word); address: image; build feature: SYS_GOSUB.

### `$FB` GRET

Return from GOSUB: restore the source line, continue at ret.

- length 1; stack `[line ret] -> []`; errors: RETURN_WITHOUT_GOSUB; build feature: SYS_GOSUB.
- The check is made in BASIC programs (a RETURN with no GOSUB frame left).

### `$FC` ENTER

A procedure's first instruction: push s, then reserve and zero `size` bytes of locals, the first s words string slots. Collects strings first if the stack would meet the heap.

- length 4; stack `[] -> [s, size bytes of zeroed locals]`; operands size (word), s (u8); errors: OUT_OF_MEMORY; build feature: FRAMES.

### `$FD` LEAVE

Drop the locals, return to the caller and its frame, then drop the n parameter cells the caller pushed.

- length 2; stack `the frame and n parameter cells`; operands n (u8); build feature: FRAMES.
<!-- end generated -->

## 7. Extension space and wide control flow

Numeric source functions, native-call ownership, and the ABS/SGN portability gap are documented in [Function Calls and Runtime Ownership](../function_call_spec.md). A source function does not necessarily have a dedicated opcode or native ordinal.

The extension candidates are **SYS `$FE-$FF`** (two slots; `$FC-$FD` became ENTER and LEAVE on October 7, 2026) and **`$43-$4F`** (13 bytes). No BR32, BNZ32 or CALL32 encoding is assigned. A wide instruction can be added without changing the existing 16-bit operations.

*Proposed: Extended typed operations likewise need an explicitly allocated prefix/opcode and operation-selector namespace; none is assigned by this documentation decision. Their type/format operand selects the same complete descriptor used by storage, such as 02 I32, 12 Commodore float or 13 Atari BCD. Compact forms require declared policy context; format F references a full descriptor. Each operation defines allowed types, operand/result ABI and failure behavior. A linker may lower it to supported sequences/native helpers with correct layout remapping, or an extended interpreter may execute it directly. Both must satisfy the same semantic request or an explicitly permitted reported adaptation; unsupported operations/profiles are refused. No existing ADD or FLOAT_* meaning changes.*

`$BD-$BF`, `$CA-$CE` and `$DA-$DF` are undefined but are not clean extension space: they sit inside the float accumulator's classes. Until October 9, 2026 the C64/Plus/4 interpreter decoded `$BD-$BF` as FSTP and `$43-$4F` as BNZ rel; it now traps them, as it traps every refused byte.

A wide-control-flow implementation must update the encoder, interpreter, decoder, packer, disassembler and relocation model together. It also needs a wide program counter and full-width return state for calls. The current `L1OB` container has 16-bit image lengths and relocation offsets, and its relocation kinds describe only 16-bit words; a larger image needs a versioned container extension as well. Integer arithmetic and data addressing widths remain separate decisions.
