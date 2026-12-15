# 1. The machine model

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 1.1 One address space

Baseline 2 has **one address space of 64K bytes, addressed by 16-bit values**. The program image, its variables, the value stack, the string heap and the machine's own memory (screen, I/O, ROM) all share it. An L1 address is a 16-bit unsigned value; address arithmetic wraps at 64K.

Two extensions are planned: **64K banks** (an address as 16 bits within a bank plus a bank selector, the model of the 8088's segments and the C128's banks) and **flat addressing beyond 64K**. Neither is part of baseline 2, and an implementation MUST NOT assume one. [L1-1.1-1]

The separate typed numeric/storage extension plans wider native numeric storage reached through addresses. It does not automatically widen baseline cells, pointers, the program counter or return state. Its layout/profile contracts are still being prepared.

## 1.2 Cells

A **cell** is 16 bits. It is the unit of the value stack, of integer arithmetic and of addresses. A cell is a bit pattern: an instruction that reads it as signed (two's complement, -32768..32767) or unsigned (0..65535) says so.

A cell stored in memory is **little-endian**: low byte at the lower address. That holds for variables, stack cells, array elements and data-image words. RAV, STO, WPEEK and WPOKE read and write cells this way.

## 1.3 The value stack

Instructions take their operands from the **value stack** and leave their results on it. The stack picture `[a b] -> [c]` lists cells bottom to top: `b` is the top before the instruction, `c` after it. The value stack MUST grow toward lower addresses, one cell (two bytes) per push. [L1-1.3-1] Bytecode depends on that, because procedure frames are addressed relative to it (chapter 3). A cell's address is the address of its low byte.

Where the stack starts, and how deep it may grow, is the runtime's business. It MUST leave the program image, its variables and its string heap intact, and SHOULD stop with OUT OF MEMORY rather than overrun them (ENTER does so explicitly). [L1-1.3-2]

## 1.4 The program image

A program is an **object** (the `.l1` container, [l1_file_spec.md](../l1_file_spec.md)), and its **image** is a sequence of bytes:

```text
image offset 0                      the code: execution starts here
image offset code_length            the data: constants, literals, tables
image offset code_length + low_data the float slot table (chapter 5)
image offset image_length           the image's end
image offset var_offset             the variables (var_size bytes, not in the file)
```

An **image address** is an offset from the image's start. The object lists every word in the image that holds one (its **relocations**, each big-endian or little-endian). When it places the image at a machine address `B`, the linker MUST turn each into `B + offset`. [L1-1.4-1] A runtime may instead place parts of the image apart (code here, data there), mapping each offset to its address. The bytecode is the same either way.

The variables follow the image. They are not stored in the object; startup code clears them (MEM_CLEAR). Nothing between `var_offset + var_size` and the stack belongs to the program except what the runtime gives it: the string heap and run-time arrays.

## 1.5 Byte order

- **Instruction operands** are **big-endian**: high byte first.
- **Words in memory** (data, variables, stack cells) are **little-endian**.
- **The container's own fields** are little-endian.

Each relocation says which order its word is in. An implementation on a big-endian processor MUST still read operands and memory words in these orders: it decodes bytewise, or converts. [L1-1.5-1]

## 1.6 Kinds of address

| Kind | Where | What it means |
|---|---|---|
| image | BR, BNZ, LAD, CALL, GOSUB, NEXT, FNEXT, a relocated LIC, a relocated data word | An image offset in the object; a machine address once linked |
| data | LAD data (`$50-$7F`) | An offset past the code's end, at most `$2FFF` |
| code-rel | BR rel, BNZ rel, GOSUB rel | A signed byte from the end of the instruction |
| frame | LAD frame (`$CF`) | A signed 16-bit offset from the running procedure's frame |
| slot | the float slot operations | A float slot number, 0-511 (chapter 5) |
| machine | BPEEK, BPOKE, SYSCALL, NATIVE | Whatever the address means on the machine: not portable |

An object that uses machine addresses (BASIC's PEEK, POKE, SYS, WAIT, USR) is marked **machine-specific** in its header. It runs only where those addresses mean what its author intended: on its **home**, the machine model its listing was written for, which a version 7 object names (the C64, the VIC-20 unexpanded or with 8K added, the Plus/4, the C128, the Atari 400/800 or XL/XE, the PC: the contract's `HOMES`). A link for another machine MUST refuse it, naming its home, unless asked to try anyway: there its raw addresses would write that machine's own memory. A home's known addresses can instead be compiled to portable services, by the home's registered tables.

A home's **chips** (the contract's `CHIPS`: the VIC-20's VIC and VIAs, the C64's VIC-II and SID) are emulated elsewhere by a **chip library**: L1 code, compiled into the program from QuickBASIC source on portable natives, never part of an interpreter. A PEEK or POKE of a chip with a library is then a CALL of the library's read or write, with BPEEK's or BPOKE's stack effect, marked CHIP_READ or CHIP_WRITE (the object file, 4.1). A link for the chip's home MUST make each marked call the BPEEK or BPOKE it stands for; a link for any other machine keeps it. A producer takes this route for a whole program or not at all: when every machine address in it is at a chip with a library, the object is not machine-specific and links anywhere; otherwise every address stays a machine address, as above. A home's **screen and color RAM** are chips of their own whose registers are **cells** (the VIC-20's $1E00 and $9600, 22 by 23): an address there is a constant base plus an offset the program works out while it runs, and their library makes it a cell, its column and row the home's (8.7). Their library starts the home screen's editor policies before the program's first statement, a CALL marked CHIP_START, which a link for the home MUST delete with the libraries. A library may also act where the program ends (END, running off its last line, NEW: the VIC-20's keyboard queue takes the keys still waiting there), a CALL marked CHIP_END before the halt, which a link for the home MUST delete the same way.

A home's **screen** stays the program's. A historical program keeps its home's logical screen geometry wherever it runs: where the contract names a home's screen (`HOMES` `'screen'`: the VIC-20's 22 by 23), a link for any other machine MUST make that screen the machine's text window from the program's start, at the screen's top-left corner, so the program prints, wraps and scrolls where it did at home and a cell's column and row are its home's. A destination's larger physical screen MUST NOT enlarge the program's logical screen. [L1-1.6-1] Only an application written to adapt may take its target's screen instead, by an explicit choice it makes, never by default. No means for that choice is specified yet, so no program takes it. At home a program keeps its machine's native screen behaviour: the window is the link's decision for another machine, and the object carries nothing for it, so a link for the home MUST leave the screen as the home has it. [L1-1.6-2] A machine that can't give the window, having no window or a smaller screen, MUST refuse the program rather than squeeze it. [L1-1.6-3] Declared: a program launched on its own starts with the window cleared, the rest of the screen blank, the cursor at its corner (at home a program starts below its RUN), and every row of the window a line of its own. A program started by a chain, a LOAD carried out while another program runs (a program-mode LOAD, or a restricted prompt's RUN after its LOAD), MUST start with the screen the chain left, as its home's does, where neither LOAD nor RUN sets any of it: the window's characters and colours, the home's logical lines over them, the cursor, reverse, quote and insert mode, the print colour, the case, and the keys waiting; nothing of these is set at its start. [L1-1.6-4] Declared there: a program's own font (font 2) and the sound chip are set again at a chained start as at any start (the home keeps both); a chain from a program whose error vector something other than the machine's ROM had hooked starts the next program on its own; a chain into a program that isn't an L1 program with a home window carries nothing. A home's logical lines spanning several rows (the VIC-20's four rows of 22) are kept by the reference only; no listing yet depends on them.

## 1.7 Worked example

```text
  code                     stack after
  B8 12 34   LIC $1234     [$1234]
  A2         LIC 2         [$1234 2]
  98         PRINTI        []              prints " 4660 "
  80         HALT
```

LIC pushes its operand, high byte first in the instruction. PRINTI pops the handle (2, ignored) and the value, and prints it as BASIC prints a number.
