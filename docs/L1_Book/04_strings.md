# 4. Strings

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 4.1 Strings and slots

A **string** is a length byte followed by that many bytes, any values (0 included), so 0 to 255 characters. Strings are reached through **string pointers**: the address of the length byte. The null pointer, 0, is the empty string.

A **string slot** is a cell that holds a string pointer: a string variable, a string-array element, a frame's string slot, a temporary. Natives that make strings take the address of the slot to fill (`slot*` in the [native reference](../technical_specs/native_reference.md)). Natives that only read a string take either the slot's address (`slot*`) or its pointer (`str`), as each one's stack picture says.

Bytecode never builds or changes a heap string's bytes itself. Only natives do that.

## 4.2 The heap

**STR_INIT** heap roots sets up the **string heap**: it starts at `heap` (normally the end of the variables) and grows toward the value stack. `roots` is the **root table**, a list of entries `[address][count]` (two little-endian words each), ended by an entry whose count is 0:

- a plain entry names `count` consecutive string slots at `address`;
- a count with bit 15 set names a **run-time array**: `address` is its descriptor (`[base][element count]...`), and the slots are its elements, none until it's DIM'd.

The roots, together with **the string slots of every live frame** (chapter 3: each frame's s slots, walked along the chain of callers' frames from FP), are all the slots the heap's strings can be reached from.

A pointer to a string that isn't in the heap, such as a literal in the data image or a fixed buffer, is valid in any slot. The heap leaves it alone.

## 4.3 Collection

When an allocation doesn't fit, the runtime **collects**: it finds every heap string reachable from a root, moves those strings together and rewrites every root slot that points at one. Strings no root reaches are reclaimed. A collection MUST preserve every reachable string's length and bytes, and leave every root slot pointing at its own string. [L1-4.3-1] Several slots may point at the same string; they still share it afterwards.

A collection MAY happen:

- inside any native whose heap entry is **allocates** or **collects** (FRE always collects);
- in **ENTER**, before a frame is reserved.

It MUST NOT happen anywhere else. [L1-4.3-2]

So a producer MUST observe two rules:

1. **Across any point where a collection may happen, keep a heap string's pointer only in a root slot.** A pointer copied to the value stack, or to a cell that is not a root, isn't updated when its string moves. A pointer pushed for a native that only reads (`str`) is safe when that native doesn't allocate. [L1-4.3-3]
2. **Pass a native's source strings as slots (`slot*`), not pointers, when it allocates**, so it reads them after any collection. The natives that allocate already take `slot*`, which is why they do. [L1-4.3-4]

If a collection can't make room, the native stops with OUT OF MEMORY. A string longer than 255 characters stops with STRING TOO LONG.

## 4.4 Worked example

```text
          ... STR_INIT &heap &roots ...
          C0 s0.hi s0.lo   LAD s0          [&s0]
          C0 ab.hi ab.lo   LAD ab          [&s0 &"AB\0"]
          call STR_FROM_C                  []          s0 = "AB" (on the heap)
          C0 s1.hi s1.lo   LAD s1          [&s1]
          C0 s0.hi s0.lo   LAD s0          [&s1 &s0]
          C0 s0.hi s0.lo   LAD s0          [&s1 &s0 &s0]
          call STR_CAT                     []          s1 = s0 + s0 = "ABAB"
          C0 s1.hi s1.lo   LAD s1          [&s1]
          8D               RAV             [ptr]       (safe: STR_PRINT doesn't allocate)
          call STR_PRINT                   []          prints ABAB
```

`s0` and `s1` must be in the root table. If they weren't, a collection inside STR_CAT could reclaim `s0`'s "AB" before it was read.
