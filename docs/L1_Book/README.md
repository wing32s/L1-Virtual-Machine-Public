# The L1 book

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

**L1 baseline 2.** The definition of L1 bytecode, for anyone writing either side of it:

- **A producer**, a front end that compiles some language to L1 objects, needs chapters 1-7, chapter 10 (every rule it must keep, in one place) and the references.
- **A consumer**, an interpreter that runs L1 on a new processor or machine, needs all of it: chapter 8 says what the runtime must provide, and chapter 9 how to show that it does (for a producer too: 9.7).

The book is normative. **MUST**, **MUST NOT** and **MAY** have their usual meanings. Nothing in it depends on this repository's implementation. `l1interp.s` and `basic_compiler.py` are one consumer and one producer, and where they and the book disagree, the book is wrong or they are, and that is a bug. How a source language is compiled to L1 is the business of the *journey books* (BASIC 7.0 → L1, QuickBASIC → L1), and how one machine runs it is theirs too (L1 → C64, with the Plus/4 as a variant).

## Contents

1. [The machine model](01_machine_model.md): cells, the value stack, the image, addresses, relocation, byte order.
2. [Execution](02_execution.md): fetch and decode, the instruction classes, what an implementation does with a byte it doesn't run.
3. [Procedures and frames](03_procedures.md): CALL, ENTER, LEAVE, RET, the frame layout, parameters and results; GOSUB.
4. [Strings](04_strings.md): string slots, the heap, when collection runs and what it must preserve.
5. [Numbers](05_numbers.md): 16-bit integers; float cells; portable constants; conversions.
6. [Natives and binding](06_natives.md): ordinals, calling conventions, the short-call table, refusal.
7. [Source lines and errors](07_lines_and_errors.md): LINE, STMT and RELINE; error reports; TRAP and RESUME.
8. [Services](08_services.md): the console, input, files, the clock, colors, sound and the screen, as a runtime provides them.
9. [Conformance](09_conformance.md): the fixtures, and what claiming baseline 2 means, for a consumer and for a producer; a program's home machine, and the differences other machines may show (9.8).
10. [Producing L1](10_producing.md): the object's rules, checked by the object validator, and the other chapters' rules for producers, gathered.

References, generated from the [contract file](../technical_specs/l1_contract.py):

- [The instruction reference](../technical_specs/opcode_spec.md): every opcode byte, its encoding, stack effect and status, and every implemented form's details.
- [The native reference](../technical_specs/native_reference.md): every native's ordinal, stack picture, effect, heap use, errors and machines.
- [L1 baseline 2](../L1_baseline.md): what each machine supports, with the fixture that proves it.
- [The object file](../l1_file_spec.md): the `.l1` container.
- [Planned type and format specification](../technical_specs/type_spec.md): the separate typed-storage extension design; nine primary families and family-specific qualifiers, not baseline-1 runtime support.

Informative, not part of the book: this repository's toolchain, how its compiler and linker take a listing to a portable object and the object to each machine's program. It describes one producer and one set of consumers, and is kept current as they change.

## Versions

This is **baseline 2**, LSR 1 version 2.0, with its objects in **container format 7** ([the object file](../l1_file_spec.md)). What each of those numbers promises, and how they change, is [the specification process](../../spec/PROCESS.md), section 4 (erratum L1-E3):
- changing any contract record (an instruction's encoding or effect, a native's stack picture or errors) makes a new baseline number;
- adding an ordinal or assigning an unassigned byte is an extension, which a minor version lists.

The text code and its encodings are a specification of their own, [LSR 2](../../spec/README.md#lsr-2). The planned extensions are 64K banks (an address as 16 bits plus a bank) and flat addressing beyond 64K. None of baseline 2's rules assumes a 16-bit cell is permanent, but every one of them is stated for it.
