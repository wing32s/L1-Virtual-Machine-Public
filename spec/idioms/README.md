# The idiom tables

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Informative. [The registry](../README.md).

**Each home machine's chips, and what L1 does with every register a listing reaches by PEEK and
POKE.** A home's chips are emulated elsewhere by a chip library: L1 code compiled into a program
that touches the chip, never an interpreter (the book 1.6). These tables say which registers a
library carries, and how. The plan behind them is
home machines, step 4a, part 2.

## The files

| File | What it is |
|---|---|
| `HOME.json` | a home's chips: each one's index, base, size and library, and each register's class |

They are written by the toolchain from the contract: `l1_contract.CHIPS` (the chips) and
`docs/technical_specs/l1_chips.py` (the registers). Edit the contract, not these files; a test keeps
them current, and `--check` also checks the contract's rules (unique indices, every register
classed, no two chips of a home overlapping, each library present).

## A table

```json
{"home": "c64", "about": "the Commodore 64", "chips": [
  {"name": "vic2", "index": 3, "base": 53248, "size": 47, "about": "...", "library": null, "registers": [
   {"address": 53280, "offset": 32, "name": "BORDER", "class": "mapped", "about": "the border's color, ..."},
   {"address": 53265, "offset": 17, "name": "CONTROL1", "class": "declared", "about": "...",
    "fixed": {"mask": 96, "value": 0}}
  ]}
]}
```

- **`index`** is the chip's number: the low nibble of its call sites' value-mark type (family B,
  CHIP). It is fixed for good, since objects carry it.
- **`library`** is the QuickBASIC source compiled into a program that touches the chip, or `null`:
  no library yet, so a PEEK or POKE there stays raw and the program stays home.

## The classes

| Class | What L1 does |
|---|---|
| `mapped` | a portable service does what the register does: a color, a voice, a joystick line |
| `shadowed` | the register reads back what was written, with no effect anywhere: it has none a program can see off its home |
| `declared` | shadowed, with a declared difference: the effect is the home's alone (the screen's origin), or a read is made up (a raster line from the clock) |
| `unmapped` | no portable service yet: a program that uses it stays home |

**`fixed`** marks bits that must keep a value: a constant POKE whose bits under `mask` differ from
`value` is unmapped, so the program stays home (`POKE 53265,59` turns on the bitmap mode). A value
worked out while the program runs is checked by the chip's library then.

A register whose effect needs an unmapped one is shadowed: a sprite's position shows nothing while
no sprite is enabled, and enabling one is unmapped until the sprites' service exists.

## Which addresses reach a chip

- **A constant** (a literal, or a variable the program only ever sets to one), at a register that
  isn't unmapped.
- **A home's screen or colour RAM** (the VIC-20's): a constant base there plus an offset worked out
  while the program runs; the library makes the address a cell.
- **A FOR counter** with constant bounds that keep it inside a home's screen, colour RAM or
  character memory.
- **The VIC-20's keyboard storage** (631-642): a constant base plus a FOR counter whose start is
  constant and lands in it, whatever its limit (`FORI=1TOLEN(S$):POKE630+I,...`). Its library
  refuses an address past the storage when it runs (ILLEGAL QUANTITY).
- **`WAIT`** loops over the library's read, at a `mapped` register only: a shadowed or declared one
  reads back what was written, so a WAIT there could wait forever off home, and the program stays
  home.

Any other address form keeps every address in the program raw, so it stays home.
