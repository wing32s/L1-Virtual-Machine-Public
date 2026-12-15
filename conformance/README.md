# L1 conformance fixtures

These fixtures check that an implementation of L1 runs **L1 baseline 2** as its contract defines it:
[docs/technical_specs/l1_contract.py](../docs/technical_specs/l1_contract.py), with the generated
[opcode](../docs/technical_specs/opcode_spec.md) and [native](../docs/technical_specs/native_reference.md)
references. They depend on nothing else.

## What a fixture is

Each fixture in [baseline2/](baseline2/) is two files:

- `NAME.l1`: an L1 object, in the container format of [l1_file_spec.md](../docs/l1_file_spec.md). It is
  written instruction by instruction to exercise a few instructions or natives and their edge cases.
- `NAME.txt`: the exact console text it must print.
- `NAME.MACHINE.txt` (`NAME.atari.txt`): what it must print instead on a machine that prints an error
  number, an error report or a color its own way. A program sees the machine's error numbers, a machine
  reports an error as its own BASIC does (`error_report` in the contract), and a color tagged with a
  palette is the nearest of the machine's own (`l1_palettes.py`). `NAME.reference.txt` is the reference
  interpreter's, whose palette is VGA's.

A fixture's manifest entry can also carry:
- `portable`: its text is the same on every machine that has the service, so the reference runs it too,
  though a machine lacks the service;
- `typed` and `keys`: the keyboard's lines (INPUT) and keys (GET), typed on each machine;
- `screen`: the final screen's rows, compared instead of the console text (each machine captures
  controls its own way): letters as capitals, trailing spaces, blank rows and BASIC's `READY.` dropped.

[baseline2/fixtures.json](baseline2/fixtures.json) gives each fixture's description, the machines it is
claimed for, and the instructions and natives it covers.

A fixture prints its results as numbers, with PRINTI (BASIC's format: a minus sign or a space, the
digits, a space), and as characters whose codes are the same in ASCII, PETSCII and ATASCII: capitals,
digits, space and `/`. Most fixtures print `/` after each result. A fixture that ends in an error expects
the report `?MESSAGE ERROR IN LINE`, on a line of its own if anything was printed before it. On the
Atari it's `ERROR-   N AT LINE LINE`, always after a new line, with Atari BASIC's number.

The expected texts were worked out from the contract's rules, and from real Commodore and Atari BASIC
where a rule is theirs. They were not taken from running any interpreter.

## Running them

Run each object an implementation claims, on its own, from a fresh start, and compare its console
output with the `.txt` (the machine's own, where there is one), trailing newlines aside. A fixture
claimed for several machines expects the same text on each. Where machines really differ, there is one
fixture per behaviour, each claimed only where it holds: `cursor_column_commodore` and
`cursor_column_atari`. Where two languages differ, each rule is a native of its own, the same on every
machine: `to_int_range` (FLOAT_TO_INT, BASIC V2's: 40000 is an error) and `to_int_wraps`
(FLOAT_TO_INT35, BASIC 3.5's: 40000 wraps).

An object with value marks (version 6 and 7, [l1_file_spec.md](../docs/l1_file_spec.md) 4.1) is linked
for the machine first, which maps its marked error numbers and colors to the machine's; an
implementation that runs objects unlinked applies the marks itself, as
[the reference interpreter](reference/l1ref.py) does.

[run_fixtures.py](run_fixtures.py) does all of this, on the reference interpreter or on an
implementation of your own through its command interface: the object's path as an argument, the typed
lines on standard input and the keys in `L1_KEYS`, the console on standard output -- bytes, not text
(its own description gives the details):

    python conformance/run_fixtures.py
    python conformance/run_fixtures.py --run "CMD {object}" --implements CLAIMS.json [--machine NAME]

It runs the fixtures an implementation can claim: those whose coverage it implements, claimed for
every machine or declared portable. [examples/reference_target.py](../examples/reference_target.py) is
the reference interpreter behind that interface, as a new target would be.

## Claiming conformance

An implementation conforms to baseline 2 on a machine for an instruction or native when every fixture
that covers it, and is claimed for that machine, passes there. An instruction or native that no fixture
covers isn't proven by this suite on any machine. Most of those are machine services, such as sound,
graphics, disk files and LOAD/SAVE, whose effects aren't console text; they are listed as unproven, not
as supported. A claim follows the L1 book's 9.7.

## Changing them

The fixtures are generated in the specification's sources and published with each release
(`RELEASE.json` names the suite's revision by its files' hash). Propose a new fixture, or report one you
believe wrong, through an issue: an accepted change is made there and published in a later release.
