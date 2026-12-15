# The L1 text code

> **Specification:** LSR 2, *The L1 text code and encoding tables*, version 1.0 (Public Review). Normative. [The registry](../../spec/README.md).

**Status:** LSR 2, version 1.0, in public review (October 21, 2026; it was "L1 baseline 2 draft"), from the portability audit (plan B, 4.1). Text converts at its two edges: a listing's codes become these values at compile time, from the machine the listing declares; at load, the running machine turns them into its own codes, so RAM is always native. The transforms are the reference implementation. The tables are generated from [l1_contract.py](l1_contract.py)'s `TEXT_PRINTABLE` and `TEXT_NAMED`; edit those, then run `python the toolchain.
**Last reviewed:** October 25, 2026 (the registry: section 4, and section 6, with IDs)

What the bytes of an L1 object's text mean. **The object names what it means, and each machine supplies its own code.** The linker translates string and PRINT literals to the target's codes at link time. A front end maps a constant code from its source dialect (`CHR$(147)` is `{CLR}`). A computed code is translated at run time by an opt-in table, or the program is declared machine-specific.

- **32-126 are ASCII.** They are the same on every machine, except for the codes in the last table.
- **The named codes** are controls at PETSCII's own values (0-31, 128-159) and glyphs at PETSCII's upper-set graphics values (160-223). Those PETSCII lacks (the Atari's bell, tab and line controls) and the three PETSCII characters ASCII displaces (£, ↑, ←) sit at 224 and up, where a PETSCII listing has only duplicates.
- **A value with no name means the listing's machine's own code.** The object declares that machine. A load on the same character set passes the value through unchanged, so nothing in a listing is lost; a load anywhere else falls back and reports it.
- **Names are the listings' brace names**, as type-in listings printed them: `{CLR}`, `{RVS}`, `{SHIFT-S}`, `{CBM-P}`. Each also has other spellings in use, VICE's petcat's among them.
- **A machine's code "—"** means it has no equivalent. The linker uses the fallback (a character, or nothing) and reports it.
- **The Atari's reverse video** is a character's high bit, not a control. The linker sets that bit for the characters between `{RVS}` and `{OFF}` in a literal.

**The Commodore case set.** Letters depend on it:
- In the upper/graphics set (the default), PETSCII 65-90 are capitals and 193-218 are the SHIFT graphics.
- In the lower/upper set (after `{SWLC}`), 65-90 are lower case, 193-218 are capitals, and the SHIFT graphics are gone.

So an object declares its case set (its front end sees `{SWLC}`, `{SWUC}` or the POKE that switches it), and letters translate by it:
- capitals go to 65-90 in the upper set, or 193-218 in the lower set;
- lower case goes to 65-90 in the lower set, or to the capitals in the upper set, which has no lower case.

A program that switches sets as it runs has its literals checked one by one, or is declared machine-specific.

## 1. Controls

<!-- generated: text-controls -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Code | Name | Also written | Commodore | Atari | Fallback | Meaning |
|---:|---|---|---:|---:|---|---|
| 0 | `{NUL}` | `NULL` | 0 | — |  | the zero byte: nothing printed; a value programs use as data. A PC's byte 0 (plan B 2c.2). The Atari's 0 is the heart: no equivalent |
| 3 | `{STOP}` | `RUN/STOP` | 3 | — |  | RUN/STOP: a key GET reads |
| 5 | `{WHT}` | `WHITE`, `WHI` | 5 | — |  | text color white |
| 227 | `{BELL}` | `BEL` | — | 253 |  | the Atari's bell; nothing on the Commodores |
| 8 | `{DISH}` | `DISABLE SHIFT` | 8 | — |  | lock the case set (SHIFT+C= ignored) |
| 9 | `{ENSH}` | `ENABLE SHIFT` | 9 | — |  | unlock the case set |
| 13 | `{RETURN}` | `RET`, `CR` | 13 | 155 |  | the newline |
| 14 | `{SWLC}` | `LOWER`, `LOWERCASE` | 14 | — |  | the lower/upper case set (the Atari has both cases: nothing to do) |
| 228 | `{TAB}` |  | — | 127 |  | the Atari's tab; nothing on the Commodores |
| 17 | `{DOWN}` | `DWN`, `CRSR DN`, `CD` | 17 | 29 |  | cursor down |
| 18 | `{RVS}` | `RVON`, `REV`, `RVS ON` | 18 | reverse on |  | reverse video on (the Atari: the high bit of what follows) |
| 19 | `{HOME}` | `HOM` | 19 | — |  | the cursor to the top left. The Atari has no home code: its runtime moves the cursor itself (POSITION 0,0). |
| 20 | `{DEL}` | `DELETE`, `INST/DEL` | 20 | 126 |  | delete the character to the left |
| 229 | `{DELETE LINE}` |  | — | 156 |  | the Atari's; nothing on the Commodores |
| 230 | `{INSERT LINE}` |  | — | 157 |  | the Atari's; nothing on the Commodores |
| 231 | `{ESC}` | `ESCAPE` | — | 27 |  | the Atari's escape: the control after it prints as its glyph; nothing on the Commodores |
| 28 | `{RED}` |  | 28 | — |  | text color red |
| 29 | `{RIGHT}` | `RGHT`, `RT`, `CRSR RT` | 29 | 31 |  | cursor right |
| 30 | `{GRN}` | `GREEN` | 30 | — |  | text color green |
| 31 | `{BLU}` | `BLUE` | 31 | — |  | text color blue |
| 129 | `{ORANGE}` | `ORNG`, `ORG` | 129 | — |  | text color orange |
| 133 | `{F1}` |  | 133 | — |  | function key 1 (as GET reads it) |
| 134 | `{F3}` |  | 134 | — |  | function key 3 |
| 135 | `{F5}` |  | 135 | — |  | function key 5 |
| 136 | `{F7}` |  | 136 | — |  | function key 7 |
| 137 | `{F2}` |  | 137 | — |  | function key 2 |
| 138 | `{F4}` |  | 138 | — |  | function key 4 |
| 139 | `{F6}` |  | 139 | — |  | function key 6 |
| 140 | `{F8}` |  | 140 | — |  | function key 8 |
| 141 | `{SHIFT-RETURN}` | `SRET` | 141 | 155 |  | a new line without entering it |
| 142 | `{SWUC}` | `UPPER`, `UPPERCASE` | 142 | — |  | the upper/graphics case set |
| 144 | `{BLK}` | `BLACK` | 144 | — |  | text color black |
| 145 | `{UP}` | `CRSR UP`, `CU` | 145 | 28 |  | cursor up |
| 146 | `{OFF}` | `RVOF`, `RVS OFF` | 146 | reverse off |  | reverse video off |
| 147 | `{CLR}` | `CLEAR`, `SC`, `CLS` | 147 | 125 |  | clear the screen, the cursor home |
| 148 | `{INST}` | `INS`, `INSERT` | 148 | 255 |  | insert a space at the cursor |
| 149 | `{BROWN}` | `BRN` | 149 | — |  | text color brown |
| 150 | `{LIGHT RED}` | `LRED`, `LT RED` | 150 | — |  | text color light red |
| 151 | `{GRAY 1}` | `GRY1`, `DARK GRAY` | 151 | — |  | text color dark gray |
| 152 | `{GRAY 2}` | `GRY2`, `GRAY` | 152 | — |  | text color gray |
| 153 | `{LIGHT GREEN}` | `LGRN`, `LT GREEN` | 153 | — |  | text color light green |
| 154 | `{LIGHT BLUE}` | `LBLU`, `LT BLUE` | 154 | — |  | text color light blue |
| 155 | `{GRAY 3}` | `GRY3`, `LIGHT GRAY` | 155 | — |  | text color light gray |
| 156 | `{PUR}` | `PURPLE` | 156 | — |  | text color purple |
| 157 | `{LEFT}` | `LFT`, `CRSR LF`, `CL` | 157 | 30 |  | cursor left |
| 158 | `{YEL}` | `YELLOW` | 158 | — |  | text color yellow |
| 159 | `{CYN}` | `CYAN` | 159 | — |  | text color cyan |
<!-- end generated -->

## 2. Glyphs

Each glyph's character, and its ATASCII equivalent, come from Wikipedia's PETSCII and ATASCII tables, matched by Unicode code point (October 10, 2026).

- **An Atari code** means the same character, except for three labelled *nearest*: lines a pixel off center that look the same.
- **Two codes** mean an ESC before the glyph: ATASCII's arrows double as cursor controls.
- **No Atari code** means the Atari has no such character. The linker uses the fallback, or nothing, and reports it.

<!-- generated: text-glyphs -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Code | Name | Also written | Commodore | Atari | Fallback | Meaning |
|---:|---|---|---:|---:|---|---|
| 160 | `{SHIFT-SPACE}` |  | 160 | — | ` ` | no-break space (U+00A0) |
| 161 | `{CBM-K}` |  | 161 | 25 |  | left half block (U+258C) |
| 162 | `{CBM-I}` |  | 162 | 21 |  | lower half block (U+2584) |
| 163 | `{CBM-T}` |  | 163 | — |  | upper one eighth block (U+2594) |
| 164 | `{CBM-@}` |  | 164 | — |  | lower one eighth block (U+2581) |
| 165 | `{CBM-G}` |  | 165 | — |  | left one eighth block (U+258F) |
| 166 | `{CBM-+}` |  | 166 | — |  | medium shade (U+2592) |
| 167 | `{CBM-M}` |  | 167 | — |  | right one eighth block (U+2595) |
| 168 | `{CBM-POUND}` | `CBM-£` | 168 | — |  | lower half medium shade (U+1FB8F) |
| 169 | `{SHIFT-POUND}` | `SHIFT-£` | 169 | — |  | black upper left triangle (U+25E4) |
| 170 | `{CBM-N}` |  | 170 | 2 |  | right one quarter block (U+1FB87) |
| 171 | `{CBM-Q}` |  | 171 | 1 |  | box drawings light vertical and right (U+251C) |
| 172 | `{CBM-D}` |  | 172 | 9 |  | quadrant lower right (U+2597) |
| 173 | `{CBM-Z}` |  | 173 | 26 |  | box drawings light up and right (U+2514) |
| 174 | `{CBM-S}` |  | 174 | 5 |  | box drawings light down and left (U+2510) |
| 175 | `{CBM-P}` |  | 175 | 14 |  | lower one quarter block (U+2582) |
| 176 | `{CBM-A}` |  | 176 | 17 |  | box drawings light down and right (U+250C) |
| 177 | `{CBM-E}` |  | 177 | 24 |  | box drawings light up and horizontal (U+2534) |
| 178 | `{CBM-R}` |  | 178 | 23 |  | box drawings light down and horizontal (U+252C) |
| 179 | `{CBM-W}` |  | 179 | 4 |  | box drawings light vertical and left (U+2524) |
| 180 | `{CBM-H}` |  | 180 | 22 |  | left one quarter block (U+258E) |
| 181 | `{CBM-J}` |  | 181 | — |  | left three eighths block (U+258D) |
| 182 | `{CBM-L}` |  | 182 | — |  | right three eighths block (U+1FB88) |
| 183 | `{CBM-Y}` |  | 183 | 13 |  | upper one quarter block (U+1FB82) |
| 184 | `{CBM-U}` |  | 184 | — |  | upper three eighths block (U+1FB83) |
| 185 | `{CBM-O}` |  | 185 | — |  | lower three eighths block (U+2583) |
| 186 | `{SHIFT-@}` |  | 186 | — |  | right and lower one eighth block (U+1FB7F) |
| 187 | `{CBM-F}` |  | 187 | 15 |  | quadrant lower left (U+2596) |
| 188 | `{CBM-C}` |  | 188 | 11 |  | quadrant upper right (U+259D) |
| 189 | `{CBM-X}` |  | 189 | 3 |  | box drawings light up and left (U+2518) |
| 190 | `{CBM-V}` |  | 190 | 12 |  | quadrant upper left (U+2598) |
| 191 | `{CBM-B}` |  | 191 | — |  | quadrant upper left and lower right (U+259A) |
| 192 | `{SHIFT-*}` |  | 192 | 18 |  | box drawings light horizontal (U+2500) |
| 193 | `{SHIFT-A}` |  | 193 | 123 |  | black spade suit (U+2660) |
| 194 | `{SHIFT-B}` |  | 194 | 124 |  | vertical one eighth block-4 (U+1FB72). the nearest: ATASCII 124, the vertical bar |
| 195 | `{SHIFT-C}` |  | 195 | 18 |  | horizontal one eighth block-4 (U+1FB78). the nearest: ATASCII 18, the horizontal line |
| 196 | `{SHIFT-D}` |  | 196 | — |  | horizontal one eighth block-3 (U+1FB77) |
| 197 | `{SHIFT-E}` |  | 197 | — |  | horizontal one eighth block-2 (U+1FB76) |
| 198 | `{SHIFT-F}` |  | 198 | — |  | horizontal one eighth block-6 (U+1FB7A) |
| 199 | `{SHIFT-G}` |  | 199 | — |  | vertical one eighth block-3 (U+1FB71) |
| 200 | `{SHIFT-H}` |  | 200 | — |  | vertical one eighth block-6 (U+1FB74) |
| 201 | `{SHIFT-I}` |  | 201 | — |  | box drawings light arc down and left (U+256E) |
| 202 | `{SHIFT-J}` |  | 202 | — |  | box drawings light arc up and right (U+2570) |
| 203 | `{SHIFT-K}` |  | 203 | — |  | box drawings light arc up and left (U+256F) |
| 204 | `{SHIFT-L}` |  | 204 | — |  | left and lower one eighth block (U+1FB7C) |
| 205 | `{SHIFT-M}` |  | 205 | 7 |  | box drawings light diagonal upper left to lower right (U+2572) |
| 206 | `{SHIFT-N}` |  | 206 | 6 |  | box drawings light diagonal upper right to lower left (U+2571) |
| 207 | `{SHIFT-O}` |  | 207 | — |  | left and upper one eighth block (U+1FB7D) |
| 208 | `{SHIFT-P}` |  | 208 | — |  | right and upper one eighth block (U+1FB7E) |
| 209 | `{SHIFT-Q}` | `SHF-Q` | 209 | 20 |  | bullet (U+2022) |
| 210 | `{SHIFT-R}` |  | 210 | — |  | horizontal one eighth block-7 (U+1FB7B) |
| 211 | `{SHIFT-S}` | `SHF-S` | 211 | 0 |  | black heart suit (U+2665) |
| 212 | `{SHIFT-T}` |  | 212 | — |  | vertical one eighth block-2 (U+1FB70) |
| 213 | `{SHIFT-U}` |  | 213 | — |  | box drawings light arc down and right (U+256D) |
| 214 | `{SHIFT-V}` |  | 214 | — |  | box drawings light diagonal cross (U+2573) |
| 215 | `{SHIFT-W}` |  | 215 | — | `O` | white circle (U+25CB) |
| 216 | `{SHIFT-X}` |  | 216 | 16 |  | black club suit (U+2663) |
| 217 | `{SHIFT-Y}` |  | 217 | — |  | vertical one eighth block-7 (U+1FB75) |
| 218 | `{SHIFT-Z}` |  | 218 | 96 |  | black diamond suit (U+2666) |
| 219 | `{SHIFT-+}` |  | 219 | 19 |  | box drawings light vertical and horizontal (U+253C) |
| 220 | `{CBM--}` |  | 220 | — |  | left half medium shade (U+1FB8C) |
| 221 | `{SHIFT--}` |  | 221 | 124 |  | box drawings light vertical (U+2502). the nearest: ATASCII 124, the vertical bar |
| 222 | `{PI}` | `SHIFT-^`, `SHIFT-UP ARROW`, `π` | 222 | — | `P` | greek small letter pi (U+03C0) |
| 223 | `{CBM-*}` |  | 223 | — |  | black upper right triangle (U+25E5) |
| 224 | `{POUND}` | `£` | 92 | — | `L` | pound sign (U+00A3) |
| 225 | `{UP ARROW}` | `↑` | 94 | 27 28 | `^` | upwards arrow (U+2191). ATASCII 28 is a cursor control: the glyph only behind ESC |
| 226 | `{LEFT ARROW}` | `←`, `BACK ARROW` | 95 | 27 30 | `_` | leftwards arrow (U+2190). ATASCII 30 is a cursor control: the glyph only behind ESC |
| 232 | `{LOWER RIGHT TRIANGLE}` | `◢` | — | 8 | ` ` | black lower right triangle (U+25E2). PETSCII has only the upper triangles |
| 233 | `{LOWER LEFT TRIANGLE}` | `◣` | — | 10 | ` ` | black lower left triangle (U+25E3). PETSCII has only the upper triangles |
<!-- end generated -->

## 3. ASCII codes a machine can't show

<!-- generated: text-printable -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Code | ASCII | Commodore | Atari |
|---:|---|---|---|
| 92 | `\` | `/` (no backslash: the nearest) | itself |
| 94 | `^` | code 94 (the up arrow, where ASCII has ^) | itself |
| 95 | `_` | code 95 (the left arrow, where ASCII has _) | itself |
| 96 | `` ` `` | `'` (no backquote) | `'` (ATASCII 96 is the diamond) |
| 123 | `{` | `(` (no brace) | `(` (ATASCII 123 is the spade) |
| 124 | `\|` | code 221 (SHIFT--, the vertical line) | itself |
| 125 | `}` | `)` (no brace) | `)` (ATASCII 125 clears the screen) |
| 126 | `~` | `-` (no tilde) | `-` (ATASCII 126 is the backspace) |
<!-- end generated -->

## 4. The registry

From the encoding registry's plan (October 25, 2026). The registry is data, in [spec/encodings/](../../spec/encodings/README.md): each registered encoding's characters, each tied to Unicode, and each machine's target policy. Its architecture: source code page and character → Unicode identity → target policy → target bytes. L1 carries the original text; Unicode is the common language of the tables, not a form every execution path must take.

- **Completeness.** For every defined character in a registered source encoding, the L1 encoding registry SHALL provide a deterministic Unicode mapping. An encoding that cannot provide a complete mapping is not conformant. [TXT-4-1]
- **One identity.** Each defined character has exactly one identity: a Unicode scalar value, never a surrogate. Each byte, or byte sequence, has one entry; one that starts no character is listed as undefined. [TXT-4-2]
- **Private identities.** A character Unicode hasn't encoded, and a control that isn't genuinely one of Unicode's, has an L1 private identity: a code point from U+F0000 (plane 15's Private Use Area), published with its meaning in `spec/encodings/l1-private.json`. There is one per meaning, whichever encodings have it, and once given it is never reused. [TXT-4-3]
- **Genuine controls only.** Unicode's own control code points stand for a machine's control only where they are equivalent: NUL, RETURN (U+000D), TAB and BELL. Every other control (a cursor move, a color, a case switch, reverse video, a machine's ESC) has a registered private identity, never a near miss: CLR is not form feed. A PC code page's controls are its codec's. [TXT-4-4]
- **What it does printed.** A byte's identity is what it does when printed, read in the character-set state where it stands. Its other face is metadata: ATASCII 28 is "cursor up", and shows ↑ (U+2191) after ESC. [TXT-4-5]
- **Character-set state.** An entry that switches the character set says which encoding the bytes after it are read in (`switches_to`: PETSCII's `{SWLC}` and `{SWUC}`). A producer preserves the switches as the controls they are, or splits its text into runs, each marked with the encoding of its set. [TXT-4-6]
- **Each machine's own set.** Each machine's character set is its own registered encoding: the same byte may be a different character on another machine (PETSCII 150 is a C64's light red and a TED's yellow-green). [TXT-4-7]
- **The identity conversion.** When the source and target use the same registered encoding and character-set state, the consumer MAY preserve the original character bytes directly without consulting the Unicode conversion table. [TXT-4-8]
- **Byte preservation.** Linking a source encoding to an identical target encoding MUST preserve its original byte sequence. [TXT-4-9]
- **Target policies.** Each machine's policy, in `spec/encodings/targets/`, says for each identity in each state: native (its bytes), approximate (a stated stand-in, reported), omit (nothing, reported), or a state it sets (the Atari's reverse video). Fidelity is best effort; completeness doesn't depend on it. A link with `--strict` takes only native. [TXT-4-10]
- **The format.** A registered table follows the format [spec/encodings/README.md](../../spec/encodings/README.md) describes, and passes the registry's checks (`conformance/encodings/check_table.py`). [TXT-4-11]

## 5. Text no machine shares: the rules

From plan B step 2c. The L1 text code above is a shortcut for what machines share. It is not every character there is. L1 must never assume US-ASCII: a European or Japanese listing, or a French user typing at run time, must be a matter of adding data.

1. **A character is (declared encoding, code),** never "the byte read as ASCII". [TXT-5-1] A character the L1 code doesn't name travels as a run in the listing's own encoding, never dropped and never reinterpreted.
2. **Encodings are named.** A text mark's type/format byte is either `$50`, the L1 code, or `$51`-`$54`, one of the first encodings below, or `$5F`, the object's declared source encoding, whose name is the object's `source`. Adding an encoding is a row in the contract's `ENCODINGS`, not a new format byte. [TXT-5-2]
3. **Every listing has a declared source encoding.** A front end may use a default, but it reports the default whenever a byte outside the shared ASCII range depends on it. [TXT-5-3]
4. **A character is not a byte.** Text operations work on bytes, as the source BASICs do: `LEN` counts bytes. A conversion keeps the source's byte positions: an n-byte character that falls back becomes n bytes, and a mapped character shorter than its source is padded with spaces. Both are reported. [TXT-5-4]
5. **What counts as a letter, how case changes and how strings sort belong to the source dialect.** The target only says where its letters are. No interpreter routine hard-codes one encoding's letter ranges. [TXT-5-5]
6. **Fonts are profiles, which are data:** which glyph each code shows. A national ROM is one more profile. [TXT-5-6]
7. **Fallbacks are reported, never silent.** A link with `--strict` refuses them, for literals in the L1 code too. [TXT-5-7] **A fallback depends on how the text is used** (plan B 2c.2):
   - **Text only ever printed** (a `TEXT_PRINTED` constant, a packed PRINT literal, a printed LIC) takes the readable one: `é` becomes `e`, and `` ` `` becomes the Commodores' `'`.
   - **Text a program can compare** (any other constant, DATA, and the `CHR$`/`ASC` tables) takes an identity-first byte: one no exact character produces, which shows a glyph, one per distinct character, the same in literals and tables. On a C64 that is a free duplicate graphics code; on the Atari it is the readable character in inverse video. So `"café"` never equals `"cafe"`, and a backquote never equals an apostrophe.
   - **Exempt:** controls, and letters shown in their other case.
8. **Text typed while the program runs is native, and stays native.** It meets the program's source-numbered codes only at `ASC`/`CHR$`, letter and case operations, GET key codes, and files. [TXT-5-8]

**How a run in a source encoding converts at load:**
- On a machine with that encoding, it passes through byte for byte.
- A PETSCII or ATASCII run goes through the L1 code, as literals do.
- A run in a codec encoding (a PC code page) converts character by character, by Unicode identity:
  - ASCII stays itself;
  - a character the L1 code names maps exactly (cp437's `┼`, U+253C, is `{SHIFT-+}`: 219 on a Commodore, 19 on the Atari);
  - anything else falls back to its base letter (`é` to `e`, a full-width `Ａ` to `A`, `ß` to `s`) or `?`, reported.
  - No Unicode string exists at run time.

<!-- generated: text-encodings -->
<!-- (from docs/technical_specs/l1_contract.py, baseline 2: the toolchain writes it) -->
| Encoding | Family | Format byte | Characters | Written by | About |
|---|---|---|---|---|---|
| `petscii` | commodore | $51 | the L1 tables | basic | the Commodores' PETSCII, the upper/graphics case set |
| `petscii-lower` | commodore | $52 | the L1 tables | qb | the Commodores' PETSCII, the lower/upper case set |
| `atascii` | atari | $53 | the L1 tables | atari | the Atari's ATASCII |
| `cbm-screen` | commodore | $55 | the L1 tables | (declared only) | the Commodores' screen codes, the upper/graphics case set: what screen memory holds (the VIC-20's, the C64's and the Plus/4's alike, measured); 128-255 reversed |
| `cbm-screen-lower` | commodore | $56 | the L1 tables | (declared only) | the Commodores' screen codes, the lower/upper case set; 128-255 reversed |
| `atari-internal` | atari | $57 | the L1 tables | (declared only) | the Atari's internal codes: what screen memory holds (measured on its OS); 128-255 inverse |
| `ascii` | ascii | $54 | Python's `ascii` | (declared only) | 7-bit ASCII |
| `cp437` | pc | $5F (the declared source) | Python's `cp437` | (declared only) | the IBM PC's own code page (the US) |
| `cp850` | pc | $5F (the declared source) | Python's `cp850` | (declared only) | the PC code page for Western Europe |
| `cp932` | pc | $5F (the declared source) | Python's `cp932`, multi-byte | (declared only) | Japanese PCs' Shift-JIS: kanji in two bytes, half-width katakana in one |
<!-- end generated -->

## 6. Text in an object

What the object validator (`conformance/producer/l1check.py`) checks of a text mark's bytes, from the registry's tables alone:

- Every byte, or character, of a mark is defined in the encoding its format names, read in the state where it stands. In the L1 text code (`$50`), a value the code doesn't name means the declared source's own byte, so it needs a declared source; a packed literal's pair codes are pair codes. [TXT-6-1]
- No character is cut off at a mark's end. [TXT-6-2]
- A mark in the declared source's encoding (`$5F`) needs a declared source, and the source must be a registered encoding. [TXT-6-3]
