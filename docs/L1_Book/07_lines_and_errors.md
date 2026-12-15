# 7. Source lines and errors

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 7.1 The current source line

An implementation keeps the **current source line**, a 16-bit number, so an error can say where it happened. Only the line markers change it:

| Marker | Bytes | Effect |
|---|---|---|
| LINE n | `$F4 hi lo` | A source line's first statement starts here: the line is n |
| LINE +k | `$03-$0F` | The line steps by k = opcode - 2 (1-13) |
| LINE +n | `$02 n` | The line steps by n (1-255) |
| RELINE n | `$F6 hi lo` | Back in line n in mid-line (a GOSUB's return, a FOR loop's top): the line is n, but no statement starts |
| STMT | `$F5` | A further statement of the same line starts here |

A stepped LINE is only right where the line is entered by falling in from the line before it. A producer MUST use LINE n anywhere a jump can arrive. [L1-7.1-1] A producer MUST NOT use stepped LINEs in a program that uses TRAP, because RESUME runs a statement's marker again with the line already restored (7.3). [L1-7.1-2]

STMT changes nothing but marks a statement start for TRAP. A producer MAY leave it out of programs that don't use TRAP. [L1-7.1-3]

GOSUB saves the line with its return address, and GRET restores it (chapter 3). Natives keep it.

## 7.2 Errors

An **error** stops the program. The runtime reports it **as the machine's own BASIC does**. A Commodore puts it on a line of its own, starting a new line only if the cursor isn't at a line's start:

```text
?ILLEGAL QUANTITY ERROR IN 30
```

An Atari always starts a new line, and gives Atari BASIC's number:

```text
ERROR-   3 AT LINE 30
```

**Each error has a name** in the contract (ILLEGAL_QUANTITY, OUT_OF_MEMORY, SYNTAX...) and **one L1 number**: Commodore BASIC 7.0's 1-41. The [native reference](../technical_specs/native_reference.md#error-numbers) lists them with their messages and with each other numbering's number.

**A program sees the machine's numbers**, whatever its language: ER (QuickBASIC's ERR, Atari BASIC's PEEK(195)), ERR$'s argument and the report. A Commodore's are L1's. The Atari's are Atari BASIC's, and its interpreter maps L1's to them where a program sees one. An implementation on another machine MAY use its own numbering, but MUST map every contract name to one number and say which (`MACHINE_ERROR_NUMBERING` in the contract). [L1-7.2-1]

**Inside the runtime an error is always its L1 number:** what instructions and natives raise, what ERR_RAISE takes and what TRAP keeps.

Errors come from:
- instructions: SYNTAX for a byte not run (chapter 2), OUT OF MEMORY from ENTER, RETURN WITHOUT GOSUB from GRET;
- natives, each listing its errors;
- **ERR_RAISE** n, which raises L1 error n as if an instruction had (a language's own errors, such as ?FILE NOT FOUND).

### Error numbers in an object

A compiler keeps a source's error numbers in the source's own numbering, tagged, as it does characters (format 6, `l1obj.py`). Each tagged number is a LIC, marked with its kind and its numbering (type/format family 9: `$90` L1, `$91` Commodore, `$92` QuickBASIC, `$93` Atari BASIC):

- **ERROR_RAISE:** ERR_RAISE's argument. The link makes it L1's number.
- **ERROR_COMPARE:** a constant compared with an error value (`IF ERR = 53`). The link makes it the target's number.

The link maps each through its name and clears the marks. A number with no name (QuickBASIC's `ERROR 200`) keeps its value. A comparison the target can't tell apart is reported: the Atari's 11 is both OVERFLOW and DIVISION BY ZERO. Where the source's numbering is the target's, nothing changes.

## 7.3 TRAP and RESUME

A program can catch errors, as BASIC 3.5 and 7.0's TRAP does:

- **TRAP_SET** handler: from now on an error continues at `handler` (a code address) instead of stopping. 0 turns trapping off. TRAP_SET inside a handler turns trapping back on, so a handler may re-arm instead of resuming.
- When an error is caught:
  - the value stack goes back to how it was when the failing statement began (its half-evaluated values are dropped, GOSUB frames stay);
  - the error's number and line are kept (**ERR_INFO** 0 and 1, BASIC's ER and EL; ER in the machine's numbering);
  - trapping is off while the handler runs, until RESUME or a TRAP_SET, so an error there stops the program.
- **RESUME** target mode ends the handler, turns trapping back on and continues:
  - mode 0: the failing statement again;
  - mode 1: the statement after it (RESUME NEXT): the next statement start (LINE n or STMT) after the failing
    statement's, **in the code's order**, which is not always the next statement the program would have run;
  - mode 2: `target`.
  
  RESUME with no error to resume from is CAN'T RESUME. RESUME clears ER and EL.
- **Before any error**, and after RESUME, ER is -1 and EL 65535 (as BASIC 7.0's). CLR (CLR_RESET) turns trapping off.
- **ERR_STR** gives an error's message (ERR$), the error given in the machine's numbering.

A statement starts at each LINE n and each STMT. Those are the points RESUME returns to.

## 7.4 Worked example

```text
          LINE 10
          LIC handler (relocated)   TRAP_SET            errors go to handler
          LINE 20
          LIC 14                    ERR_RAISE           ?ILLEGAL QUANTITY, caught
          STMT
          ...                                           RESUME NEXT continues here
handler:  LIC 0     ERR_INFO        [14]                ER (3 on an Atari)
          LIC 1     ERR_INFO        [14 20]             EL
          ...
          LIC 0  LIC 1              RESUME              target unused, mode 1: NEXT
```
