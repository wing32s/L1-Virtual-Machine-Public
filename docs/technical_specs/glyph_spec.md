# Planned L1 8x8 glyph resources

> **Specification:** LSR 2, *The L1 text code and encoding tables*, version 1.0 (Public Review). Informative. [The registry](../../spec/README.md).

**Status:** Design selected October 12, 2026. Serialization, frontend emission, execution and cross-machine rendering remain TODOs. Current `L1OB` versions 4/5 are unchanged. No opcode, native ordinal, container version or section tag is allocated here.

## 1. Purpose

A frontend can preserve a custom character's bitmap and source-code associations in the `.l1` program object. A backend can recognize that rendering requirement without inferring it from arbitrary POKEs. This serves both frontend-to-L1 and L1-to-machine audiences.

The resource is an **8x8, one-bit-per-pixel glyph**, independent of text encoding, Unicode identity, target font addresses and hardware slots. It is constant data carried with bytecode, rather than a new primitive CHARACTER type or executable instruction. Including it does not activate a font.

The initial design covers single-byte source character codes and screen codes. Multicolor glyphs, other dimensions, sprites/player-missile graphics and Unicode-sized binding keys require separate extensions. Ink/background colors remain display state, not bitmap bytes.

## 2. Location in the object

A future versioned metadata section before the program image contains a **glyph-resource directory**. Entries point to resource blocks in initialized image data. Bitmaps travel in the same `.l1` file as the program; no font sidecar is required.

The directory payload starts with `schema_revision U8 = 1`, then `set_count U16 LE`, followed by that many entries:

| Field | Planned encoding | Meaning |
|---|---|---|
| `glyph_set_id` | U16 LE | Object-local resource identity; not a hardware bank |
| `image_offset` | U16 LE | First resource byte, relative to image byte 0 |
| `byte_length` | U16 LE | Bounded resource block length |
| `source_encoding` | U8 byte length + ASCII name | Source character encoding, including case context where needed |
| `source_font_profile` | U8 byte length + ASCII name | Source base font, screen-code/slot mapping and font context |

Fields are packed without padding. Names are nonempty and unterminated; set IDs are unique. Profile names must identify documented semantics. An unknown profile cannot authorize rendering; registering profile names is an implementation gate.

Allocate section framing/tag and the new container version alongside the other planned schema extensions. **Do not append this directory to version 5 or reinterpret an existing header field.** These proposed bytes are not accepted by current tools.

Resource blocks are raw data: no STRING marker, text mark, PRINT packing or charset localization. They cannot overlap float cells, text-marked spans or other resources. Values such as `00`, `0D`, `93` and `FF` retain their bits exactly.

Packing/link rewrites must remap directory image offsets and bounds. These metadata references are not current BE/LE address-relocation records; instruction/data pointers into resources use ordinary address relocation separately. Targets may copy/reformat bitmap data into suitable font memory, independently of this on-disk layout.

## 3. Resource block layout

All fields are packed:

```text
schema_revision  U8 = 1
width           U8 = 8
height          U8 = 8
bits_per_pixel  U8 = 1
glyph_count     U16 LE
glyphs          glyph_count records: glyph_id U16 LE, rows[8] U8
binding_count   U16 LE
bindings        binding_count records: domain U8, source_code U8, glyph_id U16 LE
```

Length is exactly `8 + 10 * glyph_count + 4 * binding_count`. At least one glyph is defined. Glyph IDs are unique within the set and have no hardware-slot meaning. Bindings reference glyphs in that set. Multiple source codes may share a glyph without merging their numeric identities.

Rows run top to bottom. Bit 7 is the leftmost pixel, bit 0 the rightmost. Set bits select foreground ink; clear bits select background. There is no sign, terminator, encoding conversion or row padding.

Binding domains belong to this planned resource schema:

| Domain byte | Meaning |
|---:|---|
| 0 | Source character byte, interpreted by `source_encoding` in this font context |
| 1 | Source screen-cell code, interpreted by `source_font_profile` |
| 2-255 | Reserved; refuse |

Each `(domain, source_code)` key is unique within a set. Character byte 45 and screen code 45 are independent bindings; neither implicitly means hardware slot 45. The frontend resolves source font-slot writes through the profile and records the associations.

Example: glyph ID 1 with rows `18 3C 7E DB FF 24 5A A5` has record bytes:

```text
01 00 18 3C 7E DB FF 24 5A A5
```

A character-byte-45 binding is `00 2D 01 00`; a separate screen-code-45 binding is `01 2D 01 00`. Include either only when the source profile establishes that association. This identifies a custom bitmap, not Unicode U+002D. Operations requiring source-code identity still observe source code 45.

## 4. Base font and execution state

The profile identifies the base font and context in which overrides apply. Unlisted glyphs retain that declared base-font behavior; they are not zero-filled or silently replaced with target defaults. Copying a source ROM font and changing two glyphs does not prove that untouched source glyphs exist on another target.

The resource describes initial definitions. Loading it into a writable font, selecting that font, changing rows and restoring an earlier font are distinct execution effects. Future operations may reference `(glyph_set_id, glyph_id)` and raw eight-byte row data. `LoadGlyphSet`, `SelectGlyphSet` and `DefineGlyph8` are symbolic design vocabulary only; instruction/native encodings, operands, stack contracts and errors remain unallocated.

A loaded mutable font needs explicit identity and lifetime. Updates or font selection affect already displayed cells using that font, not only future output. Separate instances must not accidentally share mutable rows. Freeze load/clone/update/restore behavior before implementing execution.

Raw PEEK/POKE/SYS sequences remain machine-specific until a frontend recognizes and lowers their complete font behavior. Resource declarations neither translate those writes nor remove machine-specific flags. Same-machine runs can retain existing raw implementations; storing the resource is not proof of another target's support.

## 5. Capabilities and implementation TODOs

Encoding and writable-font support are separate capabilities. A backend must account for dimensions/modes, available slots, font-memory size/alignment/access, selection state, inverse behavior and existing-cell updates. Custom bindings supplement ordinary encoding tables; the standard glyph associated with a source byte must not replace its custom definition.

The implementation must distinguish used resources from unused data and require rendering support for every used set. Unused resources may remain without activation. An exact requirement must be refused if unsupported; explicitly permitted approximations identify affected set/glyph and reported loss. Current links do not implement or validate these requirements.

- [ ] Allocate the container section/version and implement bounded serialization/reading; coordinate with planned descriptors and preserve versions 4/5 compatibility rules.
- [ ] Register source encoding/font profiles and frontend lowering, including ROM copying, computed writes, character/screen bindings and restoration.
- [ ] Implement resource-offset remapping in packing/link rewriting, including hidden-RAM placement and safe bitmap access/copying.
- [ ] Freeze and implement load/select/update/restore operations, instance lifetime and source-code/string behavior.
- [ ] Implement target rendering: Commodore/Atari writable fonts, supported PC loadable text fonts, or explicitly selected software rendering. Cross-machine slot allocation, base-font translation, mode/inverse handling and redraw remain deferred.
- [ ] Prove portability with ALFABUG and an Atari RAM-font example, including already displayed cells, multiple sets, mutation, restoration, capacity failures and an unsupported target.

Future validation rejects truncated blocks, inconsistent lengths, duplicate IDs/keys, dangling glyph references, reserved domains, unknown revisions and out-of-data offsets. Conformance verifies eight-row orientation and unchanged binary values through text localization. These are future acceptance requirements, not passing runtime checks claimed by this documentation change.
