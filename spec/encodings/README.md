# The L1 encoding registry

> **Specification:** LSR 2, *The L1 text code and encoding tables*, version 1.0 (Public Review). Informative. [The registry](../README.md).

**Every character of every registered encoding, tied to one Unicode identity**, and each machine's policy for showing them. The rules are LSR 2's, in [the text code](../../docs/technical_specs/text_code.md), sections 4 and 6; this page describes the files. The plan behind them is the encoding registry.

The architecture: **source code page and character → Unicode identity → target policy → target bytes.** L1 carries the original text. Unicode is the common language of the tables, not a form every execution path must take: where source and target use the same encoding and state, the bytes pass through unchanged.

## The files

| File | What it is |
|---|---|
| `NAME.json` | a registered encoding: every byte (and multi-byte character) and its identity |
| `l1-private.json` | L1's private identities: code points from U+F0000 (plane 15's Private Use Area), each with its name and meaning |
| `targets/MACHINE.json` | a machine's policy: what each identity becomes there, in each character-set state |

They are written by the toolchain from the contract (`docs/technical_specs/l1_charsets.py`, `l1_contract.py`, `l1_palettes.py`) and Python's codecs for the PC code pages. Edit the contract, not these files; a test keeps them current.

## A table

```json
{"name": "petscii", "format": "0x51", "family": "commodore", "machines": ["c64"], "case_set": "upper/graphics",
 "contract_baseline": 1, "characters": [
  {"bytes": "41", "unicode": "U+0041", "kind": "glyph", "name": "LATIN CAPITAL LETTER A"},
  {"bytes": "0E", "unicode": "U+F000B", "kind": "control", "private": "LOWER CASE SET", "switches_to": "petscii-lower"}
 ]}
```

Each entry is one of:
- **a character:** `bytes` (hex), `unicode` (its one identity), `kind` (`glyph`, `control` or `key`), and as it applies:
  - `name`: Unicode's name;
  - `private`: the private identity's name;
  - `switches_to`: the encoding the bytes after it are read in;
  - `face`: a control's glyph, shown after ESC (`inverse` if reversed);
  - `next_byte`: what an escape does with the byte after it;
- **`undefined`:** a byte that starts no character;
- **`lead`:** a byte that starts a two-byte character (cp932);
- **`source`:** in the L1 text code only, a value that means the declared source's own byte.

## A target policy

Each identity has an outcome in each of the machine's character-set states:
- `native`: its bytes (hex), two for a glyph shown behind ESC;
- `approximate`: a stand-in's bytes, and `as`: what it stands in with and why;
- `omit`: why it's left out;
- `state`: what it does to the characters that follow (the Atari's reverse video).

`identity_conversion` lists the machine's own encodings, whose bytes pass through unchanged. Consecutive identities with the same outcomes are one entry, from `unicode` `through` its last, `count` of them: each is still covered.

## Submitting an encoding

1. **A row in the contract** (`l1_contract.ENCODINGS`), and its characters' identities (`l1_charsets.py`), each tied to Unicode, or to a private identity added to `l1-private.json` with its meaning.
2. **Its table**, written by the toolchain.
3. **The checks:** `python conformance/encodings/check_table.py` must find every table whole. It enumerates every defined character and checks its identity, with no fallback logic and no special case for any encoding.

## Machine variants

Each machine's character set is its own encoding: the same byte can be a different character on another machine. Registered now are the ones checked on real ROMs:
- **The C64** (`petscii`, `petscii-lower`) and **the Plus/4** (`petscii-ted`, `petscii-ted-lower`): every control byte printed through each machine's own screen editor (run64's ROMs). Their colors differ: 150 is a C64's light red and a TED's yellow-green.
- **The Atari 400/800** (`atascii`): every byte printed through the OS's screen editor (runatari).

The glyphs' code points are Wikipedia's PETSCII and ATASCII articles' (October 2026).

**Known variants, not yet registered:**
- **The VIC-20:** no orange and no colors 149-155.
- **The C128:** in 40 and 80 columns; BELL (7), TAB (9), LINE FEED (10), case lock at 11 and 12, flash and underline on the 80-column screen.
- **The PET 2001 and 8032:** the 2001's shifted set swaps its letters' cases.
- **The XL/XE's international set,** and Israel's Hebrew set.

Each is registered once checked on its machine or in VICE. The PETSCII article's control table is wrong in three rows for the C64 and C16: 24 (TAB SET/CLEAR) and 130 and 132 (FLASH), which act only on the TED, and only 130 and 132.

## What's here

<!-- generated: summary -->
| Encoding | Format | Machines | Characters | Private identities | Undefined | Notes |
|---|---|---|---:|---:|---:|---|
| [`petscii`](petscii.json) | 0x51 | c64 | 256 | 62 | 0 | switches: 0E → petscii-lower |
| [`petscii-lower`](petscii-lower.json) | 0x52 | c64 | 256 | 62 | 0 | switches: 8E → petscii |
| [`petscii-ted`](petscii-ted.json) | 0x5F | plus4 | 256 | 62 | 0 | switches: 0E → petscii-ted-lower |
| [`petscii-ted-lower`](petscii-ted-lower.json) | 0x5F | plus4 | 256 | 62 | 0 | switches: 8E → petscii-ted |
| [`atascii`](atascii.json) | 0x53 | atari | 256 | 118 | 0 |  |
| [`cbm-screen`](cbm-screen.json) | 0x55 | vic20, c64, plus4 | 256 | 115 | 0 |  |
| [`cbm-screen-lower`](cbm-screen-lower.json) | 0x56 | vic20, c64, plus4 | 256 | 116 | 0 |  |
| [`atari-internal`](atari-internal.json) | 0x57 | atari | 256 | 113 | 0 |  |
| [`ascii`](ascii.json) | 0x54 | — | 128 | 0 | 128 |  |
| [`cp437`](cp437.json) | 0x5F | — | 256 | 0 | 0 |  |
| [`cp850`](cp850.json) | 0x5F | — | 256 | 0 | 0 |  |
| [`cp932`](cp932.json) | 0x5F | — | 9,800 | 0 | 0 | 60 lead bytes |
| [`l1-text-code`](l1-text-code.json) | 0x50 | — | 211 | 43 | 0 | 45 values that are the declared source's own |

| Machine | States | Identities | Native | Approximate | Omitted | A state |
|---|---|---:|---:|---:|---:|---:|
| [`c64`](targets/c64.json) | upper (petscii), lower (petscii-lower) | 9,849 | 384 | 441 | 18,873 | 0 |
| [`plus4`](targets/plus4.json) | upper (petscii-ted), lower (petscii-ted-lower) | 9,849 | 384 | 441 | 18,873 | 0 |
| [`atari`](targets/atari.json) | default (atascii) | 9,849 | 264 | 232 | 9,351 | 2 |

Counts for a machine are per state: an identity counts once in each.
<!-- end generated -->
