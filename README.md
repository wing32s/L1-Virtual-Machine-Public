# L1: the specification

**This repository defines L1.** It holds everything an independent developer needs to implement it --
a front end that compiles a language to L1, or an interpreter that runs L1 on a machine -- without any
other source: the specifications, their machine-readable data, the conformance kits that establish
whether an implementation complies, and a reference interpreter.

L1 is a compact, hardware-independent bytecode architecture designed to support multiple programming
languages across memory-constrained vintage computers and modern systems. Programs are compiled into a
common object format and linked for their destination machine.

## One architecture, many languages and machines

```mermaid
flowchart TD
    V2["BASIC V2 front end"] --> L1
    V35["BASIC 3.5 front end"] --> L1
    V7["BASIC 7 front end"] --> L1
    QB["QuickBASIC front end"] --> L1
    Other["Other language front ends"] --> L1

    L1["L1 bytecode object (.l1)"] --> Link["Target-specific linking and runtime"]

    Link --> C64["Commodore 64"]
    Link --> Plus4["Commodore Plus/4"]
    Link --> Atari["Atari 8-bit"]
    Link --> Amiga["Amiga"]
    Link --> DOS["DOS PCs"]
    Link --> New["Other targets"]
```

The front end expresses the source language's behaviour in L1. Each target implements the L1
instruction set and the services it supports. New languages and targets can be added independently,
without requiring a separate compiler back end for every language and machine combination.
The diagram illustrates the architecture, not a list of currently supported implementations;
execution depends on the features and services required by the object and provided by the target.

## Terms

| Term | Responsibility |
|---|---|
| **Front end** | Understands the source language and expresses its behaviour in L1. |
| **Dialect specification** | Defines the source language's semantics and how they are represented in L1. |
| **L1 object** | Carries executable bytecode, data and the information required for linking. |
| **Chip library** | Expresses source-machine hardware behaviour through L1's portable services. |
| **Linker** | Resolves the object's requirements against the destination's implementation and prepares it for execution. |
| **Target** | Executes L1 instructions and implements the required native services using the destination's resources. |

**The source machine and the destination are different things.** A front end may know a great deal
about the *source* machine -- the home a listing was written for: its screen, keyboard, memory map and
hardware conventions. What it never needs to know is how the *destination* machine implements them.
That separation is what makes one compiled object portable.

- **A front end** compiles one source language to L1 objects, in four steps:
  1. **reads the source:** the language's lexicon (its keywords, tokens, literal and line-number rules)
     and its grammar;
  2. **gives it its meaning in L1:** each statement, function and operator mapped to L1's instructions
     and natives so that the program behaves as it did in its own language -- a FOR loop's passes, a
     number's printed form, an error and its message. This is the larger part of the work, and what the
     dialect specification writes down;
  3. **brings what the program needs:** where a listing reaches its source machine's hardware by PEEK
     and POKE, the chip libraries the idiom tables name, compiled in;
  4. **writes a valid object:** the container, its relocations, native bindings and marks, by the book's
     chapter 10, which `conformance/producer/l1check.py` checks.

  It generates no machine code. (A **producer** is anything that writes L1 objects: a front end, an
  assembler, a tool.)
- **A dialect specification** (`spec/dialects/`: BASIC V2's and BASIC 3.5's here, as examples) defines a
  source language's semantics and how each is represented in L1, rule by rule. Each dialect has its own
  conformance suite -- programs in the language and what they must print, distinct from the producer and
  consumer kits -- not yet published here; it will be.

**Three separate claims** a front end's author can make, each shown by its own kit:

| Conformance | What it establishes |
|---|---|
| **Dialect** | The front end preserves the source language's behaviour (the dialect's suite) |
| **Producer** | The front end writes valid L1 objects (`conformance/producer/`) |
| **Consumer** | A destination executes those objects correctly (`conformance/baseline2/`) |
- **An L1 object** (`.l1`, `docs/l1_file_spec.md`) carries the program's bytecode and data, and what a
  link needs: its relocations, the natives it calls, the build features it requires, its marks, and its
  home.
- **A chip library** (`libraries/`, named by `spec/idioms/`) expresses a source machine's hardware --
  a VIC-20's video chip, its VIAs, its screen and colour memory, its keyboard queue -- through L1's
  portable services, so a listing's POKE to 36879 changes the destination's colours. It is L1 code,
  compiled into the program by its front end, never part of an interpreter; at its home machine a link
  removes it and the POKE is the raw one again (the book's 1.6).
- **A linker** resolves the object's requirements against the destination's implementation: it places
  the image, binds its natives, maps its marks (error numbers, colours, screen codes, text) to the
  destination's own, and pairs it with an interpreter carrying the features it needs (the book's 1.6,
  `docs/l1_file_spec.md` section 4.1).
- **A target**, or **consumer**, executes L1 instructions and implements the native services it claims
  with the destination's resources (the book's chapters 1-8); the fixtures show its conformance
  (`conformance/`, the book's 9.7).
- **A home** is the source machine a listing was written for (the book's 1.6 and 9.8): the machine its
  PEEK and POKE addresses mean, and whose behaviour the program keeps on every destination.

## The specification takes precedence

The specifications are normative. The reference interpreter (`conformance/reference/`) and the chip
libraries (`libraries/`) are reference implementations, below them. The reference interpreter was written
from the L1 book alone, as evidence that the book suffices to build a working implementation; it is not
a production interpreter. **Where it and the specification disagree, the specification is right**, and
the discrepancy is resolved through the specification and conformance process (`spec/PROCESS.md`): an
erratum, a correction or a new version -- never by letting the reference implementation define the
architecture.

## How mature each specification is

Every document here is normative for the version its first line names. A specification's stage
(`spec/PROCESS.md`, section 3) says how settled that version is:
- **Public Review:** complete and open for review; a later version may still change it, and comments
  are welcome now.
- **Final**, and a **Maintenance Release** of a Final specification: formally released; it changes only
  by errata (which correct its text without changing what conforms) or by a new release, each listed.
- **Draft:** still being written; none is published here.

An implementation claims conformance to named versions -- each document's header and `RELEASE.json` give
them -- so a later version never changes what an earlier claim meant.

## What's here

| Path | What it is |
|---|---|
| `docs/L1_Book/` | **LSR 1, the L1 book**: the machine model, execution, procedures, strings, numbers, natives, lines and errors, services, conformance, producing L1 |
| `docs/technical_specs/opcode_spec.md`, `native_reference.md`, `type_spec.md` | every instruction, every native, the type and format bytes |
| `docs/l1_file_spec.md` | the object file (`.l1`): its container, its marks and what a link does with them |
| `docs/function_call_spec.md`, `docs/L1_baseline.md` | the calling convention; the baseline (informative) |
| `docs/technical_specs/text_code.md`, `glyph_spec.md`, `spec/encodings/` | **LSR 2, the text code** and its encoding tables |
| `docs/technical_specs/*.py`, `spec/data/contract.json` | the contract's data: instructions, natives, errors and their numberings, homes, chips, palettes, pitches, character sets -- as Python modules and as JSON |
| `spec/idioms/` | the home machines' idiom tables (a front end routing a listing's PEEK and POKE) |
| `spec/dialects/` | **worked examples**: Commodore BASIC V2 (LSR 3) and BASIC 3.5 (LSR 4) to L1 |
| `spec/PROCESS.md`, `spec/README.md`, `spec/registry.json` | how the specifications are owned, changed and versioned; the registry of those published here |
| `conformance/baseline2/`, `conformance/run_fixtures.py` | **the consumer kit**: fixtures (objects and the exact text each must print) and their runner |
| `conformance/producer/l1check.py` | **the producer kit**: the object validator (the book's chapter 10) |
| `conformance/encodings/` | the encoding tables' check |
| `conformance/reference/` | the reference interpreter |
| `libraries/` | the chip libraries: each home machine chip's routed behaviour (a POKE to the VIC-20's 36879 off its home), the reference implementation the idiom tables name -- QuickBASIC source, compiled into a program by its front end (the QuickBASIC front end's specification isn't published yet, so they are readable behaviour here before they are compilable) |
| `examples/` | a minimal front end written from the book; the reference interpreter driven as a new target would be |
| `tests/run_independence.py` | this repository's own acceptance: the three independence tests |

## Versions in this release

| LSR | Specification | Version | Stage |
|---|---|---|---|
| 1 | L1 bytecode | 2.6 | Maintenance Release |
| 2 | The L1 text code and encoding tables | 1.0 | Public Review |
| 3 | Commodore BASIC V2 to L1 (example) | 1.2 | Public Review |
| 4 | Commodore BASIC 3.5 to L1 (example) | 1.0 | Public Review |

Each document's first line names its LSR and version; `spec/registry.json` lists them with their
changes.

## Official implementations

Official compilers, linkers and target-machine builds are distributed separately, through this
repository's Releases section. Independent implementations do not require these tools: everything an
implementation needs is the specification and the conformance kits here. The reference interpreter in
`conformance/reference/` is evidence that the specification suffices, not one of those builds.

## Checking an implementation

Python 3.9 or later, nothing else:

```text
python tests/run_independence.py                     # this repository's acceptance
python conformance/run_fixtures.py                   # the fixtures on the reference interpreter
python conformance/run_fixtures.py --run "CMD {object}" --implements FILE
                                                     # ... on your own interpreter (the runner's help)
python conformance/producer/l1check.py OBJECT.l1     # an object your front end wrote, validated
```

A claim of conformance follows the book's 9.7: what is claimed, for which machines, and the kits'
results.

## Changes

This repository is generated from the specifications' sources; it isn't edited directly. Propose a
change, report a discrepancy or ask about an unclear sentence through an issue here; an accepted change
is made in the sources and published in a later release, by `spec/PROCESS.md`.

## Provenance

`RELEASE.json` records where this release came from: the source commit, the errata applied, each
specification's version and errata, the conformance suite's revision (`baseline2` and its fixtures'
hash). The contract's data is published twice: the Python modules in `docs/technical_specs/` are
**authoritative**; `spec/data/contract.json` is generated from them and checked equal at each release,
so a difference would be a defect in the release, resolved in the modules' favour.

## License

| What | License |
|---|---|
| The documents and specifications (`docs/`, `spec/`), and the normative data (`docs/technical_specs/*.py`, `spec/data/`, `spec/encodings/`, `spec/idioms/`) | Creative Commons Attribution 4.0 International (`LICENSE-docs`) |
| The conformance kits, the fixture runner, the reference interpreter, the chip libraries, the examples, the tests (each code file marked `SPDX-License-Identifier: Apache-2.0`) | Apache License 2.0 (`LICENSE`) |
| The fixtures' objects and expected texts (`conformance/baseline2/`) | Apache License 2.0, with the kits |

Anyone may implement L1 from this specification.
