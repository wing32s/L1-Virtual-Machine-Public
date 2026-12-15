# 3. Procedures and frames

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 3.1 The frame pointer

An implementation keeps one more register besides the program counter and the stack: the **frame pointer**, FP, the frame of the running procedure. It is 0 when no procedure is running (the program's main part), and so at the start.

## 3.2 CALL and RET

**CALL** target (`$D0 hi lo`, the target an image address) does one of two things. Which one is fixed when the object is linked:

- **To a native** (the linker bound the target to one, chapter 6): the native runs, with its own stack picture.
- **To an L1 procedure**: push the caller's FP, then the return address (the instruction after the CALL); FP becomes the stack's top; continue at the target.

So, from FP:

```text
FP+4 ...   whatever the caller pushed before the CALL (the arguments)
FP+2       the caller's FP
FP+0       the return address
```

**RET** pops the return address and the caller's FP (into FP) and continues at the return address. Whatever the caller pushed before the CALL stays on the stack for it.

RET also serves as a computed jump into the program's main part: pushing 0 and an address, then RET, continues there with FP 0.

## 3.3 ENTER, LEAVE and LAD frame

A procedure with locals begins with **ENTER** size s (`$FC`, size a word, s a byte):

1. push s;
2. reserve `size` bytes below it and zero them. The first `s` words are **string slots** (chapter 4), so every call's strings start empty and its numbers at 0.

Before reserving, ENTER MUST make sure the stack will stay clear of the string heap, collecting strings first if it must. [L1-3.3-1] If there still isn't room, it stops with OUT OF MEMORY. **While collecting, the new frame's s MUST count as 0**: its slots aren't zeroed yet and hold whatever was on the stack before. [L1-3.3-2]

The frame, from FP down:

```text
FP-2              s, the number of string slots
FP-4 .. FP-2-2s   the string slots
below them        the other locals (size - 2s bytes)
```

**LAD frame** d (`$CF hi lo`, d a signed word) pushes FP + d: a local (d negative), a parameter or a result (d positive).

**LEAVE** n (`$FD n`) ends the procedure: the stack drops back to FP (the locals and s gone), then RET's two pops, then n more cells (the caller's arguments) are dropped. Every procedure that ENTERs MUST end with LEAVE. [L1-3.3-3]

## 3.4 Arguments and results

Baseline 2 passes every argument **by reference**. For each argument the caller pushes the address of a cell holding it: a variable's own address, or that of a temporary the caller filled with an expression's value. The last argument pushed is nearest FP, at FP+4; the one before it is at FP+6, and so on.

A **function** gets one more cell, pushed before the arguments: the address its result goes to. It sits above the arguments, and the function stores its result through it. Its LEAVE counts it: n is the number of arguments, plus one for a function.

An array argument is the address of its **descriptor** (chapter 5's ARRAY_ADDR), so the procedure reaches the caller's elements.

For the planned typed-storage extension, pointed-to numeric values may have profile-dependent widths while parameter/result pointer cells retain their baseline widths. ENTER sizes, local/result allocation and signed LAD-frame offsets therefore require linked layout information. The leading string-slot region and the collector's interpretation of it must remain valid. This is an extension requirement, not an implemented change to these frame rules.

## 3.5 Recursion

Each call has its own frame, so its own locals and strings. A procedure MAY call itself; how deep is limited only by the stack's room. [L1-3.5-1]

## 3.6 GOSUB and GRET

BASIC's GOSUB is not a procedure call: it has no frame and no arguments. **GOSUB** target pushes the current source line, then the return address, and continues at the target; **GRET** pops both, restoring the line and continuing after the GOSUB. A GRET with no GOSUB frame on the stack is an error, RETURN WITHOUT GOSUB. An implementation MUST check that in BASIC programs, and MAY skip the check where the source language makes it impossible. [L1-3.6-1]

## 3.7 Worked example: twice(n)

A procedure `twice(&n)` that doubles its argument through a local:

```text
caller:   C0 n.hi n.lo   LAD n          [&n]
          D0 tw.hi tw.lo CALL twice     (returns with [] : LEAVE 1 dropped &n)

twice:    FC 00 02 00    ENTER 2, 0     FP-2: s = 0; FP-4: local m = 0
          CF FF FC       LAD frame -4   [&m]
          CF 00 04       LAD frame +4   [&m &&n]       (the parameter: &n's cell)
          8D             RAV            [&m &n]
          8D             RAV            [&m n]
          A2             LIC 2          [&m n 2]
          83             MUL            [&m 2n]
          8E             STO            []             m = 2n
          CF 00 04       LAD frame +4   [&&n]
          8D             RAV            [&n]
          CF FF FC       LAD frame -4   [&n &m]
          8D             RAV            [&n m]
          8E             STO            []             n = m
          FD 01          LEAVE 1
```
