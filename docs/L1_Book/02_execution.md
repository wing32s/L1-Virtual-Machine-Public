# 2. Execution

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 2.1 The cycle

An implementation runs a program by repeating one step: fetch the opcode byte at the program counter, decode the instruction it begins (its length and operands are fixed by the opcode, the [instruction reference](../technical_specs/opcode_spec.md)), advance the counter past it, and carry it out. A branch, call or return then sets the counter.

**At the start**, the counter is at image offset 0, the value stack is empty, there is no running procedure (the frame, chapter 3, is 0), the current source line is 0, and no string heap exists until STR_INIT makes one. **HALT** ends the program and returns to whatever started it.

## 2.2 The classes

The opcode's high nibble selects its class:

| Bytes | Class | |
|---|---|---|
| `$00-$0F` | BR, BR rel, LINE +n, LINE +k | branches; a source line stepped from the one before |
| `$10-$3F` | CALL slot | a native through the object's short-call table |
| `$40-$4F` | BNZ, BNZ rel, GOSUB rel; `$43-$4F` undefined | |
| `$50-$7F` | LAD data | an address in the data, short form |
| `$80-$9F` | OPR | 32 operations, the low five bits selecting one |
| `$A0-$BF` | LIC, and the float accumulator's byte operations | |
| `$C0-$CF` | LAD, float slot operations 0-255, LAD frame | |
| `$D0-$DF` | CALL, float slot operations 256-511 | |
| `$E0-$FF` | SYS | 32 operations, the low five bits selecting one |

Each form's stack picture, effect, operands, errors and integer rule are in the reference. Two rules hold for every form:

- **Operands are read as the reference lays them out**, big-endian words and signed displacement bytes, whatever the processor's own byte order.
- **A relative branch counts from the end of the instruction.** BR rel with displacement 0 continues at the next instruction; -2 is itself.

## 2.3 What an implementation doesn't run

The reference gives each opcode byte a status: **implemented**, **placeholder** (assigned, not implemented), **retired** (once defined, never reused) or **undefined**. An implementation MAY also leave out an implemented form a program doesn't use (a *build feature*, chapter 6). [L1-2.3-1]

An implementation MUST NOT skip or reinterpret a byte it doesn't run. It MUST do one of these: [L1-2.3-2]

- **refuse the object** when loading or linking it, naming the instruction and its offset; or
- **stop the program** when it reaches the byte, with **SYNTAX** (`?SYNTAX ERROR`), reporting the current source line. That is what a corrupted BASIC program would do. TRAP (chapter 7) may catch it.

A linker that reads the whole object SHOULD refuse, so a program never starts with a byte it can't finish. [L1-2.3-3] The run-time stop catches what reaches an interpreter another way.

Undefined bytes are not free extension space unless the reference says so. `$43-$4F` and SYS `$FE-$FF` are the candidates for future instructions; the undefined forms inside the float accumulator's classes (`$BD-$BF`, `$CA-$CE`, `$DA-$DF`) are not.

## 2.4 Worked example: a counted loop

L1 provides [DUP (`$9B`)](../technical_specs/opcode_spec.md#9b-dup), which copies the top cell: `[a] -> [a a]`. This example keeps its loop counter in a variable and uses DUP to copy the variable's address before updating it:

```text
        C0 hi lo    LAD n             [&n]
        A3          LIC 3             [&n 3]
        8E          STO               []            n = 3
  top:  C0 hi lo    LAD n             [&n]
        8D          RAV               [n]
        A2          LIC 2             [n 2]
        98          PRINTI            []            prints " 3 ", " 2 ", " 1 "
        C0 hi lo    LAD n             [&n]
        9B          DUP               [&n &n]
        8D          RAV               [&n n]
        A1          LIC 1             [&n n 1]
        82          SUB               [&n n-1]
        8E          STO               []            n = n - 1
        C0 hi lo    LAD n             [&n]
        8D          RAV               [n]
        41 d        BNZ rel top       []            while n is not 0
        80          HALT
```

`hi lo` is n's image address, relocated by the linker; `d` is `top` minus the end of the BNZ rel instruction. For an integer FOR loop, NEXT does the step, the test and the branch in one instruction.
