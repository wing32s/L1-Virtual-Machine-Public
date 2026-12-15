"""The L1 contract, as data: every opcode byte and every native routine.

L1 baseline 1 (the design record). This file is
the contract; the toolchain (the reference implementation, the reference implementation's
decoder, the reference implementation) and the interpreters are implementations of
it, checked against it by the reference implementation. The generated
tables in docs/technical_specs/opcode_spec.md come from here
(the toolchain); edit this file, not them.

Data only: no imports, no code but the two record helpers. Every
definition is stated in L1's own terms -- the value stack, the code and
data images, cells -- never as a label in one interpreter's source.

Terms:
  cell      a 16-bit value on the L1 value stack. Bit patterns; signed
            (two's complement) only where an instruction says so.
  stack     the value stack. `[a b] -> [c]`: b is the top before, c after.
  image     the program's code followed by its data, one logical address
            space. An *image address* is an offset from the image's start;
            the linker relocates it (the object's relocation list) to a
            machine address.
  data      the part of the image after the code: variables, strings,
            constants, the float slot table first.
  machine   a machine address: whatever it means on the target (PEEK,
            POKE, SYS, WAIT). Not portable; the object is marked
            machine-specific.
  word      16 bits. Instruction operands are big-endian (high byte
            first); words in the data image are little-endian.
  rel8      a signed byte, -128..127, from the end of the instruction.
  float     a float cell, 6 bytes in the data image, in the target's own
            format; reached only through float instructions and natives.

Status:
  implemented   defined; an interpreter that claims it runs it as stated.
  placeholder   assigned and reserved, not implemented: refused.
  retired       once defined, no longer: refused, never reused.
  undefined     no instruction: refused.
Refused: the linker won't link an object containing it, and an interpreter
that meets one anyway stops with SYNTAX (its line reported) -- as it does for
an implemented form its build left out. Never skipped, never misread.
`emitted` says whether today's front ends (BASIC V2/7.0, QuickBASIC,
Atari BASIC) produce the form; baseline 2 is the implemented forms that are
emitted (plan, 4.2).
"""

BASELINE = 2

ALL = ('atari', 'c64', 'plus4')
CBM = ('c64', 'plus4')


def insn(first, name, length, stack, effect, *, last=None, operands=(), status='implemented',
         emitted=True, feature=None, natives=(), address=None, errors=(), width=None, machines=None,
         stubbed=(), notes=''):
    """One instruction form: the byte (or bytes first..last) and its meaning.

    operands  ((name, kind), ...): the bytes after the opcode, in order.
              kinds: 'u8', 'rel8', 'word' (big-endian). A value carried in
              the opcode byte itself (a short form's) is in `effect`.
    stack     (pops, pushes, picture): counts of cells, None if variable.
    address   what an address operand or popped address means: 'image'
              (relocated), 'data' (an offset past the code's end), 'code-rel'
              (rel8 from the instruction end), 'frame' (signed offset from
              the running procedure's frame), 'machine', 'slot' (a float
              slot number), or None.
    feature   the interpreter build feature that provides the form (a
              build without it lacks the form), or None for the core.
    natives   the natives the form runs (its arithmetic is theirs): an
              interpreter that has the form has them, whether or not the
              object calls them itself.
    width     integer rule: 'wrap16' (two's complement, silent wrap),
              'signed16' (compares signed), 'unsigned16', or None.
    machines  the interpreters that run it (every one, unless named).
    stubbed   those that build it but whose service behind it is a stub:
              it stops with UNIMPLEMENTED COMMAND there.
    """
    return dict(first=first, last=first if last is None else last, name=name, length=length,
                operands=tuple(operands), pops=stack[0], pushes=stack[1], picture=stack[2],
                effect=effect, status=status, emitted=emitted, feature=feature, natives=tuple(natives),
                address=address,
                errors=tuple(errors), width=width, notes=notes,
                machines=tuple(machines) if machines else ('atari', 'c64', 'plus4'), stubbed=tuple(stubbed))


def reserved(first, name, *, last=None, status='placeholder', notes=''):
    """A byte (or range) with no instruction an interpreter may run."""
    return insn(first, name, None, (None, None, ''), '', last=last, status=status, emitted=False,
                notes=notes)


# -- the 16 classes, by the opcode's high nibble ----------------------------
# $0x BR / LINE step   $1x-$3x short CALL   $4x BNZ / GOSUB rel
# $5x-$7x short LAD    $8x-$9x OPR          $Ax-$Bx LIC / float bytes
# $Cx LAD / float slots / frame LAD         $Dx CALL / float slots 256+
# $Ex-$Fx SYS

# The natives a float slot operation runs.
SLOT_NATIVES = {'FADD': ('FLOAT_ADD',), 'FSUB': ('FLOAT_SUB',), 'FSUBR': ('FLOAT_SUB',),
                'FMUL': ('FLOAT_MUL',), 'FDIV': ('FLOAT_DIV',), 'FDIVR': ('FLOAT_DIV',),
                'FCMP': ('FLOAT_COMPARE',)}

# Build features that belong to no single instruction or native record (each
# record names its own): an object lists one when it needs that part of an
# interpreter built in (the design record: LSR 1.1).
FEATURES = {
    'RET_CHECK': "GRET's RETURN WITHOUT GOSUB check: built for BASIC programs that RETURN (the book, 3.6).",
    'STR_TRIM': "STR_SUB's modes 3 and 4: QuickBASIC's RTRIM$ and LTRIM$.",
    'STR_CASE': "STR_SUB's modes 5 and 6: QuickBASIC's UCASE$ and LCASE$.",
    'ARRAY_LBOUND': "Arrays with lower bounds (the descriptor's bit 7, the book 5.6): QuickBASIC's DIM A(1 TO 10).",
    'ARRAY_RECORDS': "Array elements of a record's width, not 2 or 6 bytes (the book 5.6): QuickBASIC's TYPE arrays.",
}

INSTRUCTIONS = [
    # ---- $00-$0F: branch, relative branch, LINE steps
    insn(0x00, 'BR', 3, (0, 0, '[] -> []'), 'Continue at the target.',
         operands=(('target', 'word'),), address='image'),
    insn(0x01, 'BR rel', 2, (0, 0, '[] -> []'), 'Continue at the end of this instruction + d.',
         operands=(('d', 'rel8'),), address='code-rel'),
    insn(0x02, 'LINE +n', 2, (0, 0, '[] -> []'),
         'The current source line += n (n 1..255): a line entered only by falling in from the line before.',
         operands=(('n', 'u8'),), feature='SYS_LINES',
         notes='Never in a program that uses TRAP: RESUME re-runs a marker with the line already restored.'),
    insn(0x03, 'LINE +k', 1, (0, 0, '[] -> []'), 'The current source line += k, k = opcode - $02 (1..13).',
         last=0x0F, feature='SYS_LINES',
         notes='As LINE +n.'),

    # ---- $10-$3F: short native call
    insn(0x10, 'CALL slot', 1, (None, None, 'the native\'s own'),
         'Call the native in the object\'s short-call table at slot = opcode - $10 (0..47).',
         last=0x3F, feature='SHORT_CALLS',
         notes='The table is the object\'s (its natives, most-called first); the linker binds each slot.'),

    # ---- $40-$4F: conditional branch, relative GOSUB
    insn(0x40, 'BNZ', 3, (1, 0, '[c] -> []'), 'Pop c; if c is not 0, continue at the target.',
         operands=(('target', 'word'),), address='image'),
    insn(0x41, 'BNZ rel', 2, (1, 0, '[c] -> []'), 'Pop c; if c is not 0, continue at the end of this instruction + d.',
         operands=(('d', 'rel8'),), address='code-rel'),
    insn(0x42, 'GOSUB rel', 2, (0, 2, '[] -> [line ret]'),
         'As GOSUB, its target the end of this instruction + d.',
         operands=(('d', 'rel8'),), address='code-rel', feature='SYS_GOSUB'),
    reserved(0x43, 'unassigned', last=0x4F, status='undefined',
             notes='Extension space (wide branches are candidates).'),

    # ---- $50-$7F: short LAD
    insn(0x50, 'LAD data', 2, (0, 1, '[] -> [a]'),
         'Push the address of data offset n = ((opcode - $50) << 8) | byte (0..$2FFF): the code\'s end + n.',
         last=0x7F, operands=(('lo', 'u8'),), address='data'),

    # ---- $80-$9F: OPR, sub-operation = opcode & $1F
    insn(0x80, 'HALT', 1, (0, 0, '[] -> []'), 'End the program: return to the machine.'),
    insn(0x81, 'ADD', 1, (2, 1, '[a b] -> [a+b]'), 'a + b.', width='wrap16'),
    insn(0x82, 'SUB', 1, (2, 1, '[a b] -> [a-b]'), 'a - b.', width='wrap16'),
    insn(0x83, 'MUL', 1, (2, 1, '[a b] -> [a*b]'), 'The low 16 bits of a * b (the same for signed and unsigned).',
         width='wrap16'),
    insn(0x84, 'DIV', 1, (2, 1, '[a b] -> [a/b]'),
         'Signed a / b, truncated toward zero. b = 0 gives 0 (no error: the front end tests for it).',
         width='signed16', notes='-32768 / -1 wraps to -32768.'),
    insn(0x85, 'MOD', 1, (2, 1, '[a b] -> [a mod b]'),
         'The remainder of signed a / b, with a\'s sign (-7 MOD 3 = -1). b = 0 gives 0.',
         width='signed16', feature='OPR_MOD'),
    reserved(0x86, 'NEG'),
    insn(0x87, 'NOT', 1, (1, 1, '[a] -> [a=0]'), '1 if a is 0, else 0 (logical, not bitwise).'),
    insn(0x88, 'SETE', 1, (2, 1, '[a b] -> [a=b]'), '1 if a = b, else 0.'),
    insn(0x89, 'SETLT', 1, (2, 1, '[a b] -> [a<b]'), '1 if a < b, else 0.', width='signed16'),
    insn(0x8A, 'SETGT', 1, (2, 1, '[a b] -> [a>b]'), '1 if a > b, else 0.', width='signed16'),
    insn(0x8B, 'SWAP', 1, (2, 2, '[a b] -> [b a]'), 'Exchange the top two cells.'),
    insn(0x8C, 'RET', 1, (None, 0, 'the frame\'s'),
         'Return from an L1 procedure entered by CALL: back to the caller and its frame.',
         notes='Procedures with ENTER return with LEAVE, which also drops their parameters.'),
    insn(0x8D, 'RAV', 1, (1, 1, '[addr] -> [*addr]'), 'Replace the address on top with the word stored there.'),
    insn(0x8E, 'STO', 1, (2, 0, '[addr v] -> []'), 'Store v (a word) at addr.'),
    insn(0x8F, 'INC', 1, (1, None, '[n] -> [n uninitialized cells]'),
         'Pop n; reserve n cells on the stack.', emitted=False),
    reserved(0x90, 'INB', notes='Assigned to port input.'),
    reserved(0x91, 'OUTB', notes='Assigned to port output.'),
    insn(0x92, 'OPEN', 1, (4, 1, '[file device secondary name] -> [ok]'),
         'Open logical file `file` on `device` with `secondary` and the name (a string pointer, 0 for none). '
         'Push file on success, 0 on failure. The raw, machine-specific form (a Commodore\'s device numbers): '
         'a portable object opens by kind (FILE_OPEN).', feature='OPR_OPEN', machines=CBM, stubbed=('atari',)),
    insn(0x93, 'CLOSE', 1, (1, 1, '[handle] -> [ok]'), 'Close the handle (FILE_OPEN\'s, or a raw OPEN\'s file); '
         'push 1 on success, 0 on failure.', feature='OPR_CLOSE',
         notes='The Atari: a file\'s IOCB closed (the Atari\'s I/O, part 2).'),
    reserved(0x94, 'READ'),
    insn(0x95, 'WRITE', 1, (2, 0, '[ch handle] -> []'),
         'Write the character ch (low byte) to the current output channel. handle is ignored.'),
    reserved(0x96, 'LASTERROR'),
    insn(0x97, 'GETIN', 1, (0, 1, '[] -> [ch]'),
         'Push the next character waiting on the current input channel, 0 if none (never waits).',
         feature='OPR_GETIN'),
    insn(0x98, 'PRINTI', 1, (2, 0, '[v handle] -> []'),
         'Print v on the current output channel as BASIC prints a number: a minus sign or a space, the decimal digits, then a space (-5 is "-5 ", 7 is " 7 "). handle is ignored.',
         width='signed16'),
    reserved(0x99, 'LOAD'),
    reserved(0x9A, 'SAVE'),
    insn(0x9B, 'DUP', 1, (1, 2, '[a] -> [a a]'), 'Push a copy of the top cell.', feature='OPR_DUP',
         notes='Formerly reserved for PUTC, which WRITE covers (the design record).'),
    reserved(0x9C, 'VERIFY'),
    reserved(0x9D, 'ALLOC'),
    insn(0x9E, 'BPEEK', 1, (1, 1, '[addr] -> [byte]'), 'The byte at addr (machine address), zero-extended.',
         address='machine'),
    insn(0x9F, 'BPOKE', 1, (2, 0, '[addr byte] -> []'), 'Store the low byte at addr (machine address).',
         address='machine', notes='A machine may protect addresses its interpreter depends on.'),

    # ---- $A0-$BF: LIC, float accumulator bytes
    insn(0xA0, 'LIC small', 1, (0, 1, '[] -> [k]'), 'Push k = opcode & $0F (0..15).', last=0xAF),
    insn(0xB0, 'LIC medium', 2, (0, 1, '[] -> [n]'), 'Push n = ((opcode & 7) << 8) | byte (0..2047).',
         last=0xB7, operands=(('lo', 'u8'),)),
    insn(0xB8, 'LIC', 3, (0, 1, '[] -> [w]'), 'Push the 16-bit word w.', operands=(('w', 'word'),)),
    insn(0xB9, 'FINT', 1, (0, 1, '[] -> [i]'), 'Push the float accumulator as an integer, truncated toward zero (-3.5 is -3): FLOAT_TO_INT_SAFE\'s rule.',
         feature='FACC', natives=('FLOAT_TO_INT_SAFE',), errors=('ILLEGAL_QUANTITY',)),
    insn(0xBA, 'FITOF', 1, (1, 0, '[i] -> []'), 'The float accumulator = the popped signed integer.',
         feature='FACC', natives=('INT_TO_FLOAT_SAFE',), width='signed16'),
    insn(0xBB, 'FLDP', 1, (1, 0, '[addr] -> []'), 'The float accumulator = the float at addr.', feature='FACC'),
    insn(0xBC, 'FSTP', 1, (1, 0, '[addr] -> []'), 'Store the float accumulator at addr.', feature='FACC'),
    reserved(0xBD, 'undefined float byte', last=0xBF, status='undefined',
             notes='Inside the float accumulator\'s class: not clean extension space.'),

    # ---- $C0-$CF: LAD, float slot operations, frame LAD
    insn(0xC0, 'LAD', 3, (0, 1, '[] -> [a]'), 'Push the image address a.', operands=(('a', 'word'),),
         address='image'),
    *[insn(0xC0 + k, f'{op} slot', 2, (st[0], st[1], st[2]), eff, operands=(('k', 'u8'),),
           address='slot', feature='FACC', errors=err, natives=SLOT_NATIVES.get(op, ()))
      for k, op, st, eff, err in (
          (1, 'FLD', (0, 0, '[] -> []'), 'The float accumulator = float slot k (0..255).', ()),
          (2, 'FST', (0, 0, '[] -> []'), 'Float slot k = the float accumulator.', ()),
          (3, 'FADD', (0, 0, '[] -> []'), 'The accumulator += slot k.', ('OVERFLOW',)),
          (4, 'FSUB', (0, 0, '[] -> []'), 'The accumulator -= slot k.', ('OVERFLOW',)),
          (5, 'FSUBR', (0, 0, '[] -> []'), 'The accumulator = slot k - the accumulator.', ('OVERFLOW',)),
          (6, 'FMUL', (0, 0, '[] -> []'), 'The accumulator *= slot k.', ('OVERFLOW',)),
          (7, 'FDIV', (0, 0, '[] -> []'), 'The accumulator /= slot k.', ('OVERFLOW', 'DIVISION_BY_ZERO')),
          (8, 'FDIVR', (0, 0, '[] -> []'), 'The accumulator = slot k / the accumulator.',
           ('OVERFLOW', 'DIVISION_BY_ZERO')),
          (9, 'FCMP', (0, 1, '[] -> [s]'), 'Push the sign of (the accumulator - slot k): -1, 0 or 1.', ()))],
    reserved(0xCA, 'undefined slot form', last=0xCE, status='undefined',
             notes='Formerly LAD levels 10-14 (static-link level chasing, never implemented: retired October 7, 2026).'),
    insn(0xCF, 'LAD frame', 3, (0, 1, '[] -> [a]'),
         'Push the running procedure\'s frame + d (d signed): a local, a parameter, a result.',
         operands=(('d', 'word'),), address='frame', feature='FRAMES'),

    # ---- $D0-$DF: CALL, float slot operations on slots 256-511
    insn(0xD0, 'CALL', 3, (None, None, 'a procedure\'s or a native\'s'),
         'Call the target: an L1 procedure (pushes the caller\'s frame and the return address; the frame '
         'becomes the stack top), or, when the linker bound the target to a native, that native.',
         operands=(('target', 'word'),), address='image'),
    *[insn(0xD0 + k, f'{op} slot+256', 2, (st[0], st[1], st[2]), eff.replace('(0..255)', '(256..511)')
           .replace('slot k', 'slot 256 + k'), operands=(('k', 'u8'),), address='slot', feature='FACC',
           errors=err, emitted=True, natives=SLOT_NATIVES.get(op, ()))
      for k, op, st, eff, err in (
          (1, 'FLD', (0, 0, '[] -> []'), 'The float accumulator = float slot k (0..255).', ()),
          (2, 'FST', (0, 0, '[] -> []'), 'Float slot k = the float accumulator.', ()),
          (3, 'FADD', (0, 0, '[] -> []'), 'The accumulator += slot k.', ('OVERFLOW',)),
          (4, 'FSUB', (0, 0, '[] -> []'), 'The accumulator -= slot k.', ('OVERFLOW',)),
          (5, 'FSUBR', (0, 0, '[] -> []'), 'The accumulator = slot k - the accumulator.', ('OVERFLOW',)),
          (6, 'FMUL', (0, 0, '[] -> []'), 'The accumulator *= slot k.', ('OVERFLOW',)),
          (7, 'FDIV', (0, 0, '[] -> []'), 'The accumulator /= slot k.', ('OVERFLOW', 'DIVISION_BY_ZERO')),
          (8, 'FDIVR', (0, 0, '[] -> []'), 'The accumulator = slot k / the accumulator.',
           ('OVERFLOW', 'DIVISION_BY_ZERO')),
          (9, 'FCMP', (0, 1, '[] -> [s]'), 'Push the sign of (the accumulator - slot k): -1, 0 or 1.', ()))],
    reserved(0xDA, 'undefined slot form', last=0xDF, status='undefined',
             notes='Formerly CALL levels 10-15 (retired October 7, 2026).'),

    # ---- $E0-$FF: SYS, sub-operation = opcode & $1F
    insn(0xE0, 'NOP', 1, (0, 0, '[] -> []'), 'Nothing.', emitted=False),
    reserved(0xE1, 'FREE'),
    insn(0xE2, 'AND', 1, (2, 1, '[a b] -> [a&&b]'), '1 if both a and b are nonzero, else 0 (logical).',
         emitted=False),
    insn(0xE3, 'OR', 1, (2, 1, '[a b] -> [a||b]'), '1 if a or b is nonzero, else 0 (logical).', emitted=False),
    insn(0xE4, 'IBR', 1, (1, 0, '[target] -> []'), 'Continue at the popped image address (a computed GOTO).',
         address='image', feature='SYS_IBR'),
    reserved(0xE5, 'ICALL', notes='Its encoder writes a level byte; no interpreter consumes it.'),
    insn(0xE6, 'WPEEK', 1, (1, 1, '[addr] -> [*addr]'), 'As RAV, for a computed address (an array element).'),
    insn(0xE7, 'WPOKE', 1, (2, 0, '[addr v] -> []'), 'As STO, for a computed address.'),
    insn(0xE8, 'READST', 1, (0, 1, '[] -> [st]'), 'Push the I/O status of the last input/output operation.',
         feature='SYS_READST'),
    reserved(0xE9, 'FRE', notes='FRE is the FRE native.'),
    reserved(0xEA, 'BCOPY'),
    insn(0xEB, 'INPUT', 1, (0, 1, '[] -> [i]'),
         'Read a line from the current input channel; push it as a signed integer (a decimal fraction floors).',
         feature='SYS_INPUT', emitted=False, machines=CBM, stubbed=('atari',)),
    insn(0xEC, 'CHKOUT', 1, (1, 0, '[handle] -> []'), 'Make the handle the current output channel.',
         feature='SYS_CHKOUT', notes='The Atari: a file\'s IOCB, its bytes written as they are (13 is 13).'),
    insn(0xED, 'CLRCHN', 1, (0, 0, '[] -> []'), 'Restore the console as the current input and output channels.',
         feature='SYS_CLRCHN'),
    insn(0xEE, 'CHKIN', 1, (1, 0, '[handle] -> []'), 'Make the handle the current input channel.',
         feature='SYS_CHKIN', notes='The Atari: a file\'s IOCB; reading a line, its end of line (155) is a '
                                       'RETURN (13) too.'),
    insn(0xEF, 'BAND', 1, (2, 1, '[a b] -> [a&b]'), 'Bitwise a AND b.'),
    insn(0xF0, 'BXOR', 1, (2, 1, '[a b] -> [a^b]'), 'Bitwise a XOR b.'),
    insn(0xF1, 'SYSCALL', 1, (1, 0, '[addr] -> []'), 'Run the machine code at addr (machine address) as a subroutine.',
         address='machine'),
    insn(0xF2, 'BOR', 1, (2, 1, '[a b] -> [a|b]'), 'Bitwise a OR b.', feature='SYS_BOR'),
    reserved(0xF3, 'SOURCE', status='retired',
             notes='The first source marker (5 bytes, line:statement), September 27-30, 2026. Never reused.'),
    insn(0xF4, 'LINE', 3, (0, 0, '[] -> []'), 'A source line\'s first statement: the current source line = n.',
         operands=(('n', 'word'),), feature='SYS_LINES',
         notes='With TRAP, a statement start: the point RESUME returns to.'),
    insn(0xF5, 'STMT', 1, (0, 0, '[] -> []'), 'A further statement of the current line starts here.',
         feature='SYS_LINES', notes='Emitted only in programs that use TRAP; otherwise nothing.'),
    insn(0xF6, 'RELINE', 3, (0, 0, '[] -> []'),
         'Back in line n in mid-line (a GOSUB\'s return, a FOR loop\'s top): the current source line = n; not a statement start.',
         operands=(('n', 'word'),), feature='SYS_LINES'),
    insn(0xF7, 'NEXT', 9, (0, 0, '[] -> []'),
         'An integer FOR loop\'s NEXT: var += step; continue at target while var <= limit (step >= 0) or '
         'var >= limit (step < 0), signed.',
         operands=(('var', 'word'), ('limit', 'word'), ('step', 'word'), ('target', 'word')),
         address='image', feature='SYS_NEXT', width='wrap16'),
    insn(0xF8, 'FNEXT', 9, (0, 0, '[] -> []'), 'The same for a float FOR loop: var, limit and step are floats.',
         operands=(('var', 'word'), ('limit', 'word'), ('step', 'word'), ('target', 'word')),
         address='image', feature='SYS_FNEXT', natives=('FLOAT_NEXT',), errors=('OVERFLOW',)),
    insn(0xF9, 'NATIVE', 3, (None, None, 'the translated code\'s'),
         'Run the machine code at addr: a loop the link step translated; it continues the bytecode where it leaves.',
         operands=(('addr', 'word'),), address='machine', emitted=False,
         notes='Written by a machine\'s link step (native-loop translation), never by a front end: not in a portable object.'),
    insn(0xFA, 'GOSUB', 3, (0, 2, '[] -> [line ret]'),
         'Push the current source line and the return address; continue at the target.',
         operands=(('target', 'word'),), address='image', feature='SYS_GOSUB'),
    insn(0xFB, 'GRET', 1, (2, 0, '[line ret] -> []'), 'Return from GOSUB: restore the source line, continue at ret.',
         feature='SYS_GOSUB', errors=('RETURN_WITHOUT_GOSUB',),
         notes='The check is made in BASIC programs (a RETURN with no GOSUB frame left).'),
    insn(0xFC, 'ENTER', 4, (0, None, '[] -> [s, size bytes of zeroed locals]'),
         'A procedure\'s first instruction: push s, then reserve and zero `size` bytes of locals, the first '
         's words string slots. Collects strings first if the stack would meet the heap.',
         operands=(('size', 'word'), ('s', 'u8')), feature='FRAMES', errors=('OUT_OF_MEMORY',)),
    insn(0xFD, 'LEAVE', 2, (None, 0, 'the frame and n parameter cells'),
         'Drop the locals, return to the caller and its frame, then drop the n parameter cells the caller pushed.',
         operands=(('n', 'u8'),), feature='FRAMES'),
    reserved(0xFE, 'unassigned', last=0xFF, status='undefined', notes='Extension space.'),
]

# -- errors (plan B step 3, the design record) ------------
# Every error has a name and one L1 number: Commodore BASIC 7.0's 1-41
# (BASIC_C128_04/errmsgs.src), the hub every other numbering maps through,
# as the text code is for characters. The message is what a Commodore
# report prints, `?MESSAGE ERROR IN line`, and what ERR$ gives.
#
# A numbering is a dialect's or a machine's own set of numbers. A program
# sees the TARGET's (user, October 16): on a C64 every program, whatever its
# language, gets Commodore numbers from ERR/ER and in the report. The
# compiler keeps a source's numbers tagged with their numbering (family 9,
# ERROR_FORMATS) and the linker maps each through its name.
#   l1, commodore  the same numbers (the C64's and Plus/4's ROMs)
#   quickbasic     QuickBASIC 4.5's run-time error codes (its manual's Table
#                  E.2, as docs/QuickBasic 4.5/QuickBASIC_Frontend.md maps
#                  them; errors QB reports only when compiling have none)
#   atari          Atari BASIC's (the Reference Manual's 2-21) and the OS's
#                  CIO statuses (128-171); measured on Rev. C with
#                  the reference implementation (the design record)
# None: the numbering has no such error.
ERRORS = {}


def _error(l1, name, message, quickbasic=None, atari=None, raised=True):
    ERRORS[name] = {'l1': l1, 'message': message, 'quickbasic': quickbasic, 'atari': atari,
                    'raised': raised}


_error(1, 'TOO_MANY_FILES', 'TOO MANY FILES', quickbasic=67, atari=161)
_error(2, 'FILE_OPEN', 'FILE OPEN', quickbasic=55, atari=129)
_error(3, 'FILE_NOT_OPEN', 'FILE NOT OPEN', quickbasic=52, atari=133)
_error(4, 'FILE_NOT_FOUND', 'FILE NOT FOUND', quickbasic=53, atari=170)
_error(5, 'DEVICE_NOT_PRESENT', 'DEVICE NOT PRESENT', quickbasic=68, atari=130)
_error(6, 'NOT_INPUT_FILE', 'NOT INPUT FILE', quickbasic=54, atari=131)
_error(7, 'NOT_OUTPUT_FILE', 'NOT OUTPUT FILE', quickbasic=54, atari=135)
_error(8, 'MISSING_FILE_NAME', 'MISSING FILE NAME', quickbasic=64, atari=165)
_error(9, 'ILLEGAL_DEVICE_NUMBER', 'ILLEGAL DEVICE NUMBER', quickbasic=68, atari=20)
_error(10, 'NEXT_WITHOUT_FOR', 'NEXT WITHOUT FOR', atari=13)
_error(11, 'SYNTAX', 'SYNTAX', quickbasic=2, atari=17)
_error(12, 'RETURN_WITHOUT_GOSUB', 'RETURN WITHOUT GOSUB', quickbasic=3, atari=16)
_error(13, 'OUT_OF_DATA', 'OUT OF DATA', quickbasic=4, atari=6)
_error(14, 'ILLEGAL_QUANTITY', 'ILLEGAL QUANTITY', quickbasic=5, atari=3)
_error(15, 'OVERFLOW', 'OVERFLOW', quickbasic=6, atari=11)
_error(16, 'OUT_OF_MEMORY', 'OUT OF MEMORY', quickbasic=7, atari=2)
_error(17, 'UNDEFD_STATEMENT', "UNDEF'D STATEMENT", atari=12)
_error(18, 'BAD_SUBSCRIPT', 'BAD SUBSCRIPT', quickbasic=9, atari=9)
_error(19, 'REDIMD_ARRAY', "REDIM'D ARRAY", quickbasic=10, atari=9)
_error(20, 'DIVISION_BY_ZERO', 'DIVISION BY ZERO', quickbasic=11, atari=11)
_error(21, 'ILLEGAL_DIRECT', 'ILLEGAL DIRECT', raised=False)
_error(22, 'TYPE_MISMATCH', 'TYPE MISMATCH', quickbasic=13)
_error(23, 'STRING_TOO_LONG', 'STRING TOO LONG', atari=5)
_error(24, 'FILE_DATA', 'FILE DATA', atari=8)
_error(25, 'FORMULA_TOO_COMPLEX', 'FORMULA TOO COMPLEX', quickbasic=16, atari=10)
_error(26, 'CANT_CONTINUE', "CAN'T CONTINUE", raised=False)
_error(27, 'UNDEFD_FUNCTION', "UNDEF'D FUNCTION")
_error(28, 'VERIFY', 'VERIFY')
_error(29, 'LOAD', 'LOAD', atari=21)
_error(30, 'BREAK', 'BREAK')
_error(31, 'CANT_RESUME', "CAN'T RESUME", quickbasic=20)
_error(32, 'LOOP_NOT_FOUND', 'LOOP NOT FOUND')
_error(33, 'LOOP_WITHOUT_DO', 'LOOP WITHOUT DO')
_error(34, 'DIRECT_MODE_ONLY', 'DIRECT MODE ONLY')         # BASIC 3.5's AUTO, DELETE, RENUMBER in a program
_error(35, 'NO_GRAPHICS_AREA', 'NO GRAPHICS AREA', quickbasic=5)
_error(36, 'BAD_DISK', 'BAD DISK', quickbasic=72)
_error(37, 'BEND_NOT_FOUND', 'BEND NOT FOUND')
_error(38, 'LINE_NUMBER_TOO_LARGE', 'LINE NUMBER TOO LARGE')
_error(39, 'UNRESOLVED_REFERENCE', 'UNRESOLVED REFERENCE')
_error(40, 'UNIMPLEMENTED', 'UNIMPLEMENTED COMMAND', quickbasic=73)
_error(41, 'FILE_READ', 'FILE READ', quickbasic=57)
ERROR_LAST = 41

# A program's HOME: the machine model its listing was written for (the book 1.6
# and 9.8; the design record). It decides what its
# machine-specific forms' addresses mean and whose text it prints at home.
# 'machine': the L1 machine that is that home (None: no L1 machine is it yet);
# 'comma': its BASIC's PRINT comma zones, where not every 10 columns (the
# VIC-20's every 11, two to its 22-column line; QuickBASIC's every 14 on a PC)
# -- the home's on every machine (PRINT_ZONE).
# 'editor': its screen editor's INPUT, as measured (the design record
# item 4): 'cbm40' the C64's (40 columns, two-row lines, the line read back from the screen), the
# C128's and the Plus/4's taken as it (two edge cases declared: CLR mid-line, a line past 80);
# 'cbm22' the VIC-20's (the same rule, 22 columns, four-row lines); 'field' an input field (QB's,
# and a program with no home). None: not measured. A machine whose ROM gives the program's editor
# keeps its INPUT; elsewhere the core reads the line (where its engine is).
# 'screen': (columns, rows) of its screen, where it's smaller than the targets': off its home a
# program runs in it, the target's text window from the start, its top-left corner
# (the design record; the user, November 27: "the original
# resolution should be maintained and not silently expanded"). Decided at the link, never in the
# object; a target that can't give it refuses the program.
# 'lines': its screen editor's logical lines, as measured (the book 8.2, L1-8.2-1;
# the design record): 'rows' the most in one line (None: no bound
# measured, 5 or more), 'scroll' 'line' (the top logical line out whole) or 'row', 'exact_blank'
# whether exactly the width then RETURN leaves a blank linked row, 'moves' 'links' (RETURN and the
# cursor keys follow them) or 'row'. Fixed at the link: a program sets none. Absent: no links
# (QuickBASIC), or not measured (the C128).
LINES_VIC20 = {'rows': 4, 'scroll': 'line', 'exact_blank': True, 'moves': 'links'}
LINES_ATARI = {'rows': 3, 'scroll': 'line', 'exact_blank': True, 'moves': 'row'}
HOMES = {
    'c64': {'about': 'the Commodore 64', 'machine': 'c64', 'editor': 'cbm40',
            'lines': {'rows': 2, 'scroll': 'line', 'exact_blank': True, 'moves': 'links'}},
    'vic20': {'about': 'the VIC-20, unexpanded (5K: BASIC at $1001, the screen at $1E00)', 'machine': None,
              'comma': 11, 'editor': 'cbm22', 'screen': (22, 23), 'lines': LINES_VIC20},
    'vic20-8k': {'about': 'the VIC-20 with 8K added (BASIC at $1201, the screen at $1000)', 'machine': None,
                 'comma': 11, 'editor': 'cbm22', 'screen': (22, 23), 'lines': LINES_VIC20},
    'plus4': {'about': 'the Commodore Plus/4', 'machine': 'plus4', 'editor': 'cbm40',
              'lines': {'rows': None, 'scroll': 'row', 'exact_blank': False, 'moves': 'links'}},
    'c128': {'about': 'the Commodore 128 (40 columns)', 'machine': None, 'editor': 'cbm40'},
    'atari800': {'about': 'the Atari 400/800 (OS Rev. B)', 'machine': 'atari', 'lines': LINES_ATARI},
    'atarixl': {'about': 'the Atari XL/XE, 64K (the XL OS): L1\'s Atari interpreter runs on it as on an 800, '
                         'so it links for the atari machine; its raw addresses are an XL\'s', 'machine': 'atari',
                'lines': LINES_ATARI},
    'pc': {'about': 'the IBM PC under DOS', 'machine': None, 'comma': 14, 'editor': 'field'},
}
# The machine-specific forms that use raw addresses: off its home, an object
# with any of them is refused (the book 1.6). The others an object may list
# (OPEN, LOAD, SAVE, VERIFY: Commodore's devices and program files) run on any
# machine with those devices; a machine without them lacks their natives.
RAW_ADDRESS_FORMS = ('PEEK', 'POKE', 'SYS', 'WAIT', 'USR', 'ADR')
# A home's chips (the design record): the
# registers a listing reaches by PEEK and POKE, emulated elsewhere by a chip
# LIBRARY, never by an interpreter (decision 3). 'index': the chip's number,
# the low nibble of its value marks' type byte (family B, CHIP: type_spec.md);
# append-only, never reused. 'base', 'size': its registers' addresses on its
# homes. 'library': the QuickBASIC source (under the repository's root) a
# program that touches the chip gets compiled in, defining SUB <NAME>W (R, V)
# and FUNCTION <NAME>R (R), R the register's number from 0; None: no library
# yet, so a PEEK or POKE there stays raw. 'palette' (if any): the chip's
# colors, the palette a library's COLOR_TO_NATIVE call is tagged with (a
# COLOR_CALL mark), so the link makes them the machine's nearest. Each register's class (mapped,
# shadowed, declared, unmapped) is l1_chips.py's; the toolchain
# writes both to spec/idioms/, one file per home.
CHIPS = {
    'vic': {'about': "the VIC-20's VIC (6560/6561): video, sound, light pen and paddles", 'index': 0,
            'homes': ('vic20', 'vic20-8k'), 'base': 0x9000, 'size': 16, 'library': 'libraries/vic.bas',
            'palette': 'vic',
            # its library is the unexpanded VIC-20's (its screen at $1E00); the 8K home's screen
            # is at $1000, out of the design record's scope: raw there
            'library_homes': ('vic20',),
            # 36869's character base 15, the program's font (step 5, part 4): its library's CONST
            # VCFONT is 1, and libraries/vicfont.bas compiled in, only where the program reaches
            # `reached`, or writes the register a value not a constant whose bits under `mask`
            # are one of `without` (a computed value counts as reaching it); else 0, and every
            # `IF VCFONT THEN` line folds away (a library's constant IF), so a program with no
            # font compiles as it did before
            'options': ({'const': 'VCFONT', 'library': 'libraries/vicfont.bas', 'reached': ('vicfont', 'vicchar'),
                         'register': 5, 'mask': 0x0F, 'without': (0, 2)},)},
    'via1': {'about': "the VIC-20's VIA 1 (6522 at $9110): the joystick's up, down, left and fire, the "
                      "serial bus, the NMI", 'index': 1,
             'homes': ('vic20', 'vic20-8k'), 'base': 0x9110, 'size': 16, 'library': 'libraries/via.bas'},
    'via2': {'about': "the VIC-20's VIA 2 (6522 at $9120): the keyboard matrix, the joystick's right, the "
                      "IRQ timer", 'index': 2,
             'homes': ('vic20', 'vic20-8k'), 'base': 0x9120, 'size': 16, 'library': 'libraries/via.bas'},
    'vic2': {'about': "the C64's VIC-II (6567/6569): video, sprites, raster", 'index': 3,
             'homes': ('c64',), 'base': 0xD000, 'size': 47, 'library': 'libraries/vic2.bas',
             'palette': 'vic2'},
    'sid': {'about': "the C64's SID (6581): three voices, the filter, the paddles", 'index': 4,
            'homes': ('c64',), 'base': 0xD400, 'size': 29, 'library': 'libraries/sid.bas'},
    'cia1': {'about': "the C64's CIA 1 (6526 at $DC00): the joysticks, the keyboard matrix, the timers and "
                      "the time of day", 'index': 5,
             'homes': ('c64',), 'base': 0xDC00, 'size': 16, 'library': 'libraries/cia1.bas'},
    # A home's screen and color RAM as cells (the design record, the
    # route): 'cells' (columns, rows), a cell's number its address less the base; reached by a
    # constant base plus an offset, every cell mappable (l1_chips.CELLS); and the cursor color. Their
    # library starts the home screen's editor policies before the program runs: 'start', a SUB of
    # no parameters the compiler calls at the program's first instruction (a CHIP_START mark).
    'vicscreen': {'about': "the VIC-20's screen ($1E00): 22 x 23 cells, each a screen code", 'index': 6,
                  'homes': ('vic20',), 'base': 0x1E00, 'size': 506, 'cells': (22, 23),
                  'library': 'libraries/vicscreen.bas', 'palette': 'vic', 'start': 'VSSTART'},
    'viccolor': {'about': "the VIC-20's color RAM ($9600): 22 x 23 cells, each a color's nibble (bits 0-2 "
                          "the color, bit 3 multicolor)", 'index': 7,
                 'homes': ('vic20',), 'base': 0x9600, 'size': 506, 'cells': (22, 23),
                 'library': 'libraries/vicscreen.bas', 'palette': 'vic', 'start': 'VSSTART'},
    'vicink': {'about': "the VIC-20's cursor color (646, a KERNAL variable): the ink a printed character "
                        "takes", 'index': 8,
               'homes': ('vic20',), 'base': 646, 'size': 1, 'library': 'libraries/vicscreen.bas',
               'palette': 'vic', 'start': 'VSSTART'},
    # A home's character memory (the design record, part 4): 'bytes',
    # a region whose every address is alike (one class, l1_chips.BYTES), reached by a constant, a
    # constant base plus an offset, or a FOR counter whose constant bounds keep it inside.
    'vicfont': {'about': "the VIC-20's character RAM under base 15 ($1C00-$1DFF): codes 0-63 of the program's "
                         "font, 8 rows each", 'index': 9,
                'homes': ('vic20',), 'base': 0x1C00, 'size': 512, 'bytes': True,
                'library': 'libraries/vicfont.bas'},
    'vicchar': {'about': "the VIC-20's character ROM ($8000-$8FFF): upper case and graphics, then lower and "
                         "upper case, 256 glyphs of 8 rows each", 'index': 10,
                'homes': ('vic20',), 'base': 0x8000, 'size': 4096, 'bytes': True,
                'library': 'libraries/vicfont.bas'},
    # BASIC's string bottom and memory top (52 and 56, the high bytes): a program lowers them to
    # protect its character RAM. Off home that protects nothing, because L1 places and protects the
    # font itself; that is why they're dropped here, not a rule that memory-top changes may be.
    'vicmemtop': {'about': "the VIC-20's BASIC pointers 52-56: the bottom of strings (52) and the top of "
                           "memory (56), high bytes", 'index': 11,
                  'homes': ('vic20',), 'base': 52, 'size': 5, 'library': 'libraries/vicmem.bas',
                  # (off home, the object's memory top from POKE 56 isn't applied: l1build.program_memtop)
                  'memtop': True},
    # The VIC-20's keyboard queue (the design record): its count
    # (198) and its storage (631-640, then 641-642 as an overflowed queue's 11th and 12th keys). Their
    # library keeps the storage and publishes the keys waiting to the target's own queue (KEYQ_GET,
    # KEYQ_SET): 'strings', a library with strings (its home build cut back to the raw one all the same).
    # An unexpanded VIC-20's: 641-642 start as its $1000 (0, 16), which an 8K one's aren't.
    # 'ranged': a constant base plus a FOR counter whose start is constant routes here when base
    # plus the start lies in the chip, whatever the limit (FORI=1TOLEN(S$):POKE630+I,...), the
    # library refusing an address past the chip when it runs (basic_compiler.ranged_chip).
    # 'end': (the END SUB, the NEW SUB), each of no parameters, which the compiler calls where the
    # program ends (END, running off its last line; NEW), a CHIP_END mark each, deleted at home: the
    # restricted prompt, which takes the keys still waiting (part 4).
    'vickeyn': {'about': "the VIC-20's keyboard queue's count (198, NDX): the keys waiting", 'index': 12,
                'homes': ('vic20',), 'base': 198, 'size': 1, 'library': 'libraries/vickeys.bas',
                'strings': True, 'end': ('VKEND', 'VKNEW')},
    'vickeys': {'about': "the VIC-20's keyboard queue's storage (631-640, KEYD), and 641-642 as an "
                         "overflowed queue's 11th and 12th keys", 'index': 13,
                'homes': ('vic20',), 'base': 631, 'size': 12, 'library': 'libraries/vickeys.bas',
                'strings': True, 'ranged': True, 'end': ('VKEND', 'VKNEW')},
}
# Each dialect's homes, its default first (a listing may name another of them).
DIALECT_HOMES = {
    'v2': ('c64', 'vic20', 'vic20-8k'),
    '3.5': ('plus4',),
    '7.0': ('c128',),
    'superexpander': ('vic20', 'vic20-8k'),
    'se64': ('c64',),
    'atari': ('atari800', 'atarixl'),
    'qb': ('pc',),
}

ERROR_NUMBERINGS = ('l1', 'commodore', 'quickbasic', 'atari')
# Each machine's numbering: what ERR/ER read and the report prints there.
MACHINE_ERROR_NUMBERING = {'c64': 'commodore', 'plus4': 'commodore', 'atari': 'atari', 'bench': 'commodore'}
# A source number that several names share maps back to this one (the
# others are reported where a comparison is linked for another numbering).
ERROR_CANONICAL = {
    'quickbasic': {5: 'ILLEGAL_QUANTITY', 54: 'NOT_INPUT_FILE', 68: 'DEVICE_NOT_PRESENT'},
    'atari': {9: 'BAD_SUBSCRIPT', 11: 'OVERFLOW'},
}
# Source numbers with no number of their own among the names: what each
# means in L1.
ERROR_ALIASES = {
    'quickbasic': {14: 'OUT_OF_MEMORY'},                  # out of string space
    'atari': {4: 'OUT_OF_MEMORY', 7: 'ILLEGAL_QUANTITY',  # too many variables; a line over 32767
              134: 'ILLEGAL_DEVICE_NUMBER', 138: 'DEVICE_NOT_PRESENT', 162: 'BAD_DISK'},
}


def error_number(name, numbering):
    """`name`'s number in `numbering`; where the numbering has none, its L1
    number (kept, as an unmapped character keeps its code)."""
    e = ERRORS[name]
    n = e['l1'] if numbering in ('l1', 'commodore') else e[numbering]
    return e['l1'] if n is None else n


def error_name(numbering, n):
    """The name of `numbering`'s error n, or None (a number with no name,
    such as QuickBASIC's ERROR 200: it keeps its value and its tag)."""
    if numbering in ('l1', 'commodore'):
        return next((k for k, e in ERRORS.items() if e['l1'] == n), None)
    if n in ERROR_CANONICAL.get(numbering, {}):
        return ERROR_CANONICAL[numbering][n]
    if n in ERROR_ALIASES.get(numbering, {}):
        return ERROR_ALIASES[numbering][n]
    name = next((k for k, e in ERRORS.items() if e[numbering] == n), None)
    if name is None and numbering in MACHINE_ERROR_NUMBERING.values():
        # a machine reports an error its numbering lacks by L1's number
        # (error_number), and reads it back the same way (the Atari's
        # AtErrFromMachine): 40, UNIMPLEMENTED, on the Atari
        name = next((k for k, e in ERRORS.items() if e['raised'] and error_number(k, numbering) == n), None)
    return name


def error_report(machine, name, line, at_line_start):
    """The text `machine` prints when error `name` ends a program at `line`:
    a Commodore's `?MESSAGE ERROR IN line`, on a new line only if the cursor
    isn't at a line's start; the Atari's `ERROR-   n AT LINE line`, Atari
    BASIC's number, always after a new line (measured on Rev. C)."""
    if MACHINE_ERROR_NUMBERING[machine] == 'atari':
        return f"\nERROR-   {error_number(name, 'atari')} AT LINE {line}"
    return ('' if at_line_start else '\n') + f"?{ERRORS[name]['message']} ERROR IN {line}"


def map_error(n, source, target):
    """Source numbering's error n as the target numbering's, through its
    name; (number, name). An unnamed number keeps its value (name None)."""
    name = error_name(source, n)
    return (n, None) if name is None else (error_number(name, target), name)


# -- the natives ---------------------------------------------------------------
# A native is reached by CALL (its target bound by the linker) or a short
# CALL slot, by its ordinal: NATIVES[k] is native k, append-only (a number
# is never reused). Its arguments are cells the caller pushed, first
# argument first (so the last is on top); its results are pushed in order.
#
# Argument kinds:
#   int     a 16-bit integer value (signed unless the effect says otherwise)
#   uint    a 16-bit value read as 0..65535
#   float*  the address of a float cell
#   slot*   the address of a string slot (a cell holding a string pointer)
#   str     a string pointer: [len][len bytes], 0 for ""
#   buf*    the address of a 0-terminated byte buffer
#   addr    an address of bytes in the data image
#   desc*   the address of an array descriptor
#   code    an image address in the code
#   file    a logical file number
#
# heap: None; 'allocates' (may collect: every string pointer in a slot may
# move, so a native reads its source slots only after allocating); 'init'
# (sets the heap up); 'collects'.
# stack: 'fixed' (pops len(args), pushes len(results)); 'variable' (the
# effect says how); 'no-return' (it never comes back the ordinary way: an
# error, a restart, a jump).
# machine_specific: its meaning is a machine's (a clock, a vector, a disk
# command); an object calling it is marked machine-specific.

# D5, the held tone (the design record, part 2):
# note-on and note-off, as a SID's gate, a VIC's voice and Atari BASIC's SOUND
HELD_TONE = 'The held tone, and its pitch changed in place, are LSR 1 2.1 (D5: home machines 4a, part 2).'


def native(name, args, results, effect, *, heap=None, errors=(), stack='fixed', feature=None,
           machine_specific=False, emitted=True, machines=ALL, stubbed=(), notes='', status='implemented'):
    """machines: the interpreters that run it; stubbed: those that build it
    but stub the service behind it (UNIMPLEMENTED COMMAND). Together, the
    ones it builds on (checked by assembling each). status 'retired': once
    defined, no longer -- its ordinal kept, never reused; a link refuses it."""
    if status == 'retired':
        machines, stubbed, emitted = (), (), False
    return dict(name=name, args=tuple(args), results=tuple(results), effect=effect, heap=heap,
                errors=tuple(errors), stack=stack, feature=feature or name,
                machine_specific=machine_specific, emitted=emitted, machines=tuple(machines),
                stubbed=tuple(stubbed), notes=notes, status=status)


CLOCK = ('A portable service (plan B step 5): sixtieths of a second on every machine, counted from midnight '
         'and wrapping at 24 hours; each runtime converts its own tick (the C64 exact; the Plus/4 60 a second on '
         'both standards; the Atari 50 frames a second on PAL, scaled 6/5). docs/Timing_Macro_Coverage.md.')
PROGRAM_FILES = ('A Commodore program file, by device number (plan B step 4): machine-specific, '
                 'not one of the portable kinds.')
RETIRED_HANDLES ='Retired October 16, 2026 (plan B step 4): files are opened by kind (FILE_OPEN) and reached by handle.'
RETIRED_AUDIT = ("Retired October 29, 2026, before any release (the design record): a "
                 "dialect's rule belongs to its front end, around a general native:")
RETIRED_USING = ('Retired October 28, 2026, before any release (the design record): '
                 'BASIC 3.5\'s format language belongs to its front end, which prints numbers through '
                 'NUM_PICTURE and NUM_PICTURE_E.')
CELLS = ('A listing' + "'" + 's POKE to its home' + "'" + 's screen or color RAM, by the compiler (the design record): its code tagged with its screen set (SCREEN_VALUE, SCREEN_CALL), '
         'its color with its chip' + "'" + 's palette (COLOR_VALUE, COLOR_CALL), both made the machine' + "'" + 's by the '
         'link. The Commodores: screen memory and color RAM (the C64' + "'" + 's colors 0-15, the Plus/4' + "'" + 's TED '
         'attribute byte). The Atari: its screen memory, 40 x 24; its text screen shows one color for every '
         'character, so its cells' + "'" + ' colors are kept unseen and read back, each starting as the color the text '
         'shows. The bench and C++ keep 40 x 25 cells in memory, spaces in the C64' + "'" + 's power-on text color, '
         'console text never landing in them (a half model). A cell' + "'" + 's auxiliary value moves with its code '
         'through every screen operation (the cell-state invariant: the plan, step 2); a program needing none '
         '(no auxiliary value written or read, no policy setting one) builds without them. On the C64 a '
         'program keeping them prints through the core' + "'" + 's own editor (the editor engine: one row a line, '
         'INST and DEL as the KERNALs have them for a line at its longest), so printing, CLR, a scroll, INST and '
         'DEL carry them; on the Plus/4 and the Atari, whose own editors print, only GFX_SETCELL and '
         'GFX_EDITPOLICY write them so far (declared, not final).')
KEYQ = ('The keyboard queue (the design record): the keys typed '
        'ahead, which GET and INPUT take first, each machine' + "'" + 's own. The C64' + "'" + 's and the Plus/4' + "'" + 's '
        'KERNAL queues (198 and 631-640, capacity 649; 239 and 1319-1328, capacity 1343: 10 at start-up on '
        'both, read from their ROMs); the reference, the bench and C++ a queue of 10 ahead of their scripted '
        'keys and lines, INPUT taking the keys waiting up to a RETURN, echoed, then its typed line. A typed '
        'key joins the queue at its end while it holds fewer than its capacity, else is dropped: the '
        'KERNALs' + "'" + ' rule. Only a source library' + "'" + 's storage models where a source machine kept '
        'its queue (a VIC-20' + "'" + 's 631-640, its bytes past the count); the interpreter sees whole queues. '
        'The Atari refuses them until its own part.')
GLYPHS = ('A listing' + "'" + 's character set, by the compiler (the design record): '
          'its home' + "'" + 's character ROM and character RAM routed to a source library, its character base the '
          'font shown. Three fonts: 0 and 1 the machine' + "'" + 's own (upper case and graphics; lower and upper '
          'case), read only, 128-255 the reversed glyphs; 2 the program' + "'" + 's, 256 glyphs, starting as a '
          'copy of font 0, its memory each machine' + "'" + 's own (the C64' + "'" + 's an odd 2K slot of its video bank, '
          'so its case switch leaves it as the VIC-20' + "'" + 's leaves its RAM base; the Plus/4' + "'" + 's under '
          'BASIC' + "'" + 's ROM). A glyph is named by the code its cells hold. Rows top to bottom, bit 7 the '
          'leftmost pixel, a set bit the cell' + "'" + 's color (LSR 2' + "'" + 's glyph resource). The reference has '
          'no ROM: its fonts 0 and 1 are the book' + "'" + 's synthetic font (8.7).')
ATARI_RECORDS = ("The Atari: through DOS 2's NOTE and POINT, from the file's start (a record far in is slower to "
                 "reach); one past the end appended after zeros (the Atari's I/O, part 2).")


# A Commodore service (its clock, its DOS) bound under a portable name, or a
# machine's own: the portability audit (plan B) decides which.

F_IN_OUT = (('src', 'float*'), ('dest', 'float*'))
F_BINARY = (('a', 'float*'), ('b', 'float*'), ('dest', 'float*'))

NATIVES = [
    native('RND_RANGE', [('k', 'int')], [('r', 'int')], 'A random integer from 1 to k.', emitted=False),
    native('RND_FLOAT', [('arg', 'float*'), ('dest', 'float*')], [],
           '*dest = a pseudo-random number, 0 <= r < 1, by *arg: positive, the next of the current sequence; '
           'negative, the first of a sequence seeded from *arg (the same *arg, the same sequence, on that '
           'machine); zero, one seeded afresh from the machine' + "'" + 's clock.',
           notes='A dialect whose RND(0) means something else (QuickBASIC' + "'" + 's: the last value again) or '
                 'ignores its argument (Atari BASIC) says so in its front end.'),
    native('GET_COLUMN', [], [('column', 'int')],
           'The cursor\'s column on the current output (POS), in L1\'s text grid (GFX_CURSOR\'s coordinates): '
           'counted from where a line starts -- the text window\'s left edge, or the Atari\'s left margin.'),
    native('FLOAT_ADD', F_BINARY, [], '*dest = *a + *b.', errors=('OVERFLOW',)),
    native('FLOAT_SUB', F_BINARY, [], '*dest = *a - *b.', errors=('OVERFLOW',)),
    native('FLOAT_MUL', F_BINARY, [], '*dest = *a * *b.', errors=('OVERFLOW',)),
    native('FLOAT_DIV', F_BINARY, [], '*dest = *a / *b.', errors=('OVERFLOW', 'DIVISION_BY_ZERO')),
    native('INT_TO_FLOAT_SAFE', [('value', 'int'), ('dest', 'float*')], [], '*dest = the signed integer value.'),
    native('FLOAT_TO_INT', [('src', 'float*')], [('i', 'int')],
           '*src as an integer, rounded down (floor: -3.5 is -4); past -32768..32767, ILLEGAL_QUANTITY, on '
           'every machine (FLOAT_TO_INT_WRAP keeps the low 16 bits instead).',
           errors=('ILLEGAL_QUANTITY',)),
    native('FLOAT_TO_INT_SAFE', [('src', 'float*')], [('i', 'int')],
           '*src as an integer where one is needed (a subscript, a FOR bound, an ON target), truncated '
           'toward zero (-3.5 is -3).',
           errors=('ILLEGAL_QUANTITY',),
           notes='Commodore BASIC rounds those down; the two differ only for a negative value that isn' + "'" + 't whole.'),
    native('FLOAT_COPY', F_IN_OUT, [], '*dest = *src.'),
    native('FLOAT_COMPARE', [('a', 'float*'), ('b', 'float*')], [('s', 'int')], '-1, 0 or 1 as *a <, = or > *b.'),
    native('FLOAT_TO_STR', [('src', 'float*'), ('dest', 'buf*')], [],
           '*src as text, 0-terminated at dest, in the canonical form: a minus sign or a space, then the '
           'machine' + "'" + 's float package' + "'" + 's digits, with no 0 before a leading point and no .0 before an E, and E '
           'notation outside .01 to 999999999 (.5 is " .5", 0.001 " 1E-03", 1E9 " 1E+09", on every machine). '
           'A value' + "'" + 's text (the book 9.8); NUM_STYLE restyles it.',
           notes='The canonical form is Commodore BASIC' + "'" + 's STR$; the digits themselves are the float kind' + "'" + 's '
                 '(plan C). Plan B step 6, decision 3; the number renderer.'),
    native('INPUT_STR', [('buf', 'buf*')], [],
           'Read a line from the current input channel into buf, 0-terminated; then a newline on the screen.',
           notes='buf holds 89 bytes: a line of at most 88 characters, its 0 after. For a program whose editor is '
                 'an input field (HOMES\' editor, or no home), 256 bytes: at most 255 characters, the field\'s '
                 'capacity, a key past it dropped (QuickBASIC\'s own past 255 unverified: the PC runner\'s typing '
                 'there is anomalous). LSR 1 2.3.'),
    native('SIN', F_IN_OUT, [], '*dest = SIN(*src), radians.'),
    native('COS', F_IN_OUT, [], '*dest = COS(*src), radians.'),
    native('TAN', F_IN_OUT, [], '*dest = TAN(*src), radians.', errors=('DIVISION_BY_ZERO',)),
    native('SQR', F_IN_OUT, [], '*dest = the square root of *src.', errors=('ILLEGAL_QUANTITY',)),
    native('ATN', F_IN_OUT, [], '*dest = ATN(*src), radians.'),
    native('EXP', F_IN_OUT, [], '*dest = e to the power *src.', errors=('OVERFLOW',)),
    native('LOG', F_IN_OUT, [], '*dest = the natural logarithm of *src.', errors=('ILLEGAL_QUANTITY',)),
    native('FLOAT_POW', [('base', 'float*'), ('power', 'float*'), ('dest', 'float*')], [],
           '*dest = *base to the power *power, negative and fractional powers included; a negative base only '
           'to a whole power, else ILLEGAL_QUANTITY; 0 to any power but 0 is 0 (a negative one too).',
           errors=('OVERFLOW', 'ILLEGAL_QUANTITY')),
    native('USR', F_IN_OUT, [], 'The machine code at the machine' + "'" + 's USR vector, *src in, *dest out.',
           machine_specific=True, machines=CBM),
    native('VAL', [('s', 'str'), ('dest', 'float*')], [], '*dest = the number the string starts with (0 if none): spaces skipped wherever they are; a sign, digits, a point, an exponent E, its sign and digits. VAL_RULES(s, dest, 0), in two arguments.'),
    native('INPUT_FLOAT_FIELD', [('dest', 'float*'), ('cursor', 'buf*')], [('cursor', 'buf*')],
           'Read one number of a typed line at cursor into *dest, as VAL reads one (spaces skipped wherever '
           'they are); the field ends at a comma, which the pushed cursor steps past, or at the line' + "'" + 's end, '
           'where it stays. Anything else after the number: nothing stored, and the cursor pushed is 0.'),
    native('INPUT_STR_FIELD', [('dest', 'buf*'), ('cursor', 'buf*')], [('cursor', 'buf*')],
           'INPUT_TEXT_FIELD(dest, cursor, 15), in two arguments.',
           notes='Retired in LSR 1 2.0 (deprecated in 1.11): INPUT_TEXT_FIELD.', status='retired'),
    native('FLOAT_INT', F_IN_OUT, [], '*dest = INT(*src): rounded down, kept a float.'),
    native('MEM_CLEAR', [('start', 'addr'), ('count', 'uint')], [], 'Zero count bytes from start.'),
    native('PRINT_STR', [('text', 'buf*')], [], 'Print the 0-terminated text on the current output channel.'),
    native('PRINT_COMMA', [('ch', 'int')], [],
           'PRINT_ZONE(ch, 10): the comma of the BASICs that zone every 10 columns, in one argument.'),
    native('STR_INIT', [('heap', 'addr'), ('roots', 'addr')], [],
           'Set up the string heap at heap, its roots the table at roots: entries [address, cell count], ended by a '
           'zero count (a count with bit 15 set names a run-time DIM\'d array\'s descriptor).', heap='init'),
    native('STR_CAT', [('dst', 'slot*'), ('a', 'slot*'), ('b', 'slot*')], [], '*dst = *a + *b.',
           heap='allocates', errors=('STRING_TOO_LONG', 'OUT_OF_MEMORY')),
    native('STR_SUB', [('dst', 'slot*'), ('src', 'slot*'), ('a', 'int'), ('b', 'int'), ('mode', 'int')], [],
           '*dst = part of *src: mode 0, its first a characters; 1, its last a; 2, b characters from position a '
           '(1-based; a 0 is ILLEGAL_QUANTITY); fewer where *src is shorter, none past its end; a or b outside '
           '0-255, ILLEGAL_QUANTITY. Mode 3, *src without its trailing spaces; 4, without its leading spaces; 5, '
           'its letters in upper case; 6, in lower case (the machine' + "'" + 's own letters: the text code' + "'" + 's are '
           'ASCII' + "'" + 's); a and b unused.',
           heap='allocates', errors=('ILLEGAL_QUANTITY', 'OUT_OF_MEMORY')),
    native('STR_CHR', [('dst', 'slot*'), ('code', 'int')], [], '*dst = CHR$(code), one character.',
           heap='allocates', errors=('ILLEGAL_QUANTITY', 'OUT_OF_MEMORY')),
    native('STR_FROM_C', [('dst', 'slot*'), ('text', 'buf*')], [], '*dst = a string of the 0-terminated text.',
           heap='allocates', errors=('OUT_OF_MEMORY',)),
    native('STR_CMP', [('a', 'slot*'), ('b', 'slot*')], [('s', 'int')],
           '-1, 0 or 1 as *a <, = or > *b, byte by byte (a prefix is less).'),
    native('STR_LEN', [('s', 'str')], [('n', 'int')], 'The string\'s length.'),
    native('STR_ASC', [('s', 'str')], [('code', 'int')], 'The first character\'s code.', errors=('ILLEGAL_QUANTITY',)),
    native('STR_PRINT', [('s', 'str')], [], 'Print the string on the current output channel.'),
    native('STR_GET', [('dst', 'slot*')], [], '*dst = the next key waiting, or "" (GET; never waits).',
           heap='allocates', errors=('OUT_OF_MEMORY',)),
    native('TI_GET', [('dest', 'float*')], [], '*dest = the jiffy clock (TI), sixtieths of a second.',
           notes=CLOCK),
    native('TI_STR', [('dst', 'slot*')], [], '*dst = the jiffy clock as six digits HHMMSS (TI$).', heap='allocates',
           errors=('OUT_OF_MEMORY',), notes=CLOCK),
    native('TI_STR_SET', [('s', 'str')], [], 'Set the jiffy clock from six characters HHMMSS: exactly six, '
           'else ILLEGAL_QUANTITY; each pair (c - "0") * 10 + (c - "0"), its characters unchecked; '
           'TI = ((hh * 60 + mm) * 60 + ss) * 60, in 24 bits.',
           errors=('ILLEGAL_QUANTITY',), notes=CLOCK),
    native('DIM_ALLOC', [('desc', 'desc*'), ('count', 'uint'), ('width', 'int'), ('floor', 'addr')], [],
           'DIM with a run-time size: count elements of width bytes (2 or 6), zeroed, their base and count '
           'into the descriptor. Where the array goes is the runtime\'s: a runtime that moves the stack down to '
           'make room changes every stack address, so a producer MUST NOT hold one (a frame\'s) across it.',
           stack='variable', heap='collects', errors=('REDIMD_ARRAY', 'OUT_OF_MEMORY')),
    native('CLR_RESET', [], [], 'The run-time state beyond the variables, reset: every file closed, the GOSUB '
           'frames emptied, run-time DIM space given back, TRAP off.', stack='variable'),
    native('READ_CHECK', [('ptr', 'addr')], [],
           'Before a READ: ptr holds [pointer][end of the DATA pool]; equal is an error.', errors=('OUT_OF_DATA',)),
    native('ARRAY_ADDR', [('i0', 'int'), ('...', 'int'), ('desc', 'desc*')], [('addr', 'addr')],
           'The address of element (i0, ..., i(n-1)) of the n-dimensional array at desc, each index checked. '
           'Pops n + 1 cells.', stack='variable', errors=('ILLEGAL_QUANTITY', 'BAD_SUBSCRIPT')),
    native('LOAD', [('name', 'str'), ('device', 'int'), ('sa', 'int'), ('restart', 'code')], [],
           'Load a program file by the machine' + "'" + 's own LOAD: over this program, chain to the loaded one; '
           'otherwise continue at restart with the '
           'stack emptied.', stack='no-return', notes=PROGRAM_FILES, machine_specific=True, machines=CBM),
    native('SAVE', [('name', 'str'), ('device', 'int'), ('sa', 'int')], [],
           'Save this program by the machine' + "'" + 's own SAVE.',
           notes=PROGRAM_FILES, machine_specific=True, machines=CBM),
    native('VERIFY', [('name', 'str'), ('device', 'int'), ('sa', 'int')], [],
           'Verify this program against a file by the machine' + "'" + 's own VERIFY.',
           notes=PROGRAM_FILES, machine_specific=True, machines=CBM),
    native('INPUT_REC', [('buf', 'buf*')], [], 'INPUT#: read the current input channel up to a carriage return '
           'into buf, 0-terminated (an empty record skipped).', errors=('STRING_TOO_LONG',)),
    native('FRE', [('end', 'addr')], [('free', 'int')],
           'Collect, then the bytes between the heap\'s top (or end, with no heap) and the stack.', heap='collects'),
    native('COLOR_SET', [('field', 'int'), ('value', 'int')], [],
           'A screen color set: field 0 the screen, 1 the border, 2 the characters, 3 the auxiliary color (a '
           'multicolor character' + "'" + 's fourth), to the machine' + "'" + 's own color number (its palette, '
           'MACHINE_PALETTE), which the link guarantees: a tagged color is mapped to it (plan B step 5).'),
    native('STR_HEX', [('dst', 'slot*'), ('value', 'uint')], [], '*dst = HEX$(value): four uppercase digits.',
           heap='allocates', errors=('OUT_OF_MEMORY',)),
    native('STR_DEC', [('s', 'str')], [('value', 'uint')], 'DEC: the hex string\'s value.', errors=('ILLEGAL_QUANTITY',)),
    native('STR_INSTR', [('a', 'slot*'), ('b', 'slot*'), ('n', 'int')], [('pos', 'int')],
           'Where *b first occurs in *a from position n (1-based), 0 if nowhere; an empty *b, 0.',
           errors=('ILLEGAL_QUANTITY',)),
    native('STR_MIDSET', [('dst', 'slot*'), ('p', 'int'), ('l', 'int'), ('src', 'slot*')], [],
           'MID$(*dst, p, l) = *src: min(l, LEN(*src)) of its characters replace *dst\'s from position p, *dst '
           'keeping its length. p or l above 255 is ILLEGAL_QUANTITY; so, when anything is to be copied, is p 0 '
           'or a copy past *dst\'s end. Nothing to copy is never an error.', heap='allocates',
           errors=('ILLEGAL_QUANTITY', 'OUT_OF_MEMORY')),
    native('FLOAT_TO_UINT16', [('src', 'float*')], [('u', 'uint')],
           '*src as 0..65535 (an address or 16-bit argument), truncated toward zero.',
           errors=('ILLEGAL_QUANTITY',)),
    native('TRAP_SET', [('handler', 'code')], [],
           'Errors go to handler from now on instead of stopping (0: off). Inside a handler (where trapping is '
           'off) it turns trapping back on.'),
    native('RESUME', [('target', 'code'), ('mode', 'int')], [],
           'RESUME (mode 0: the failing statement again), RESUME NEXT (1) or RESUME target (2).',
           stack='no-return', errors=('CANT_RESUME',)),
    native('ERR_INFO', [('which', 'int')], [('v', 'int')], 'The last error\'s number (which 0, ER: in the machine\'s numbering, '
           'MACHINE_ERROR_NUMBERING) or line (1, EL).'),
    native('ERR_STR', [('dst', 'slot*'), ('n', 'int')], [], '*dst = error n\'s message (ERR$; n in the machine\'s numbering).', heap='allocates',
           errors=('ILLEGAL_QUANTITY', 'OUT_OF_MEMORY')),
    native('JOY_AXIS', [('port', 'int'), ('axis', 'int')], [('angle', 'int')], 'A stick\'s direction: 0-359, 360 centered.', machines=CBM),
    native('JOY_BUTTONS', [('port', 'int')], [('mask', 'uint')], 'The device\'s buttons, one bit each.', machines=CBM),
    native('JOY_DEFLECTION', [('port', 'int'), ('axis', 'int')], [('v', 'int')], 'A stick\'s deflection, 0-255.', machines=CBM),
    native('JOY_TRIGGER', [('port', 'int'), ('trigger', 'int')], [('v', 'int')], 'A trigger\'s pressure, 0-255.', machines=CBM),
    native('CP_COUNT', [], [('n', 'int')], 'How many control ports.', machines=CBM),
    native('CP_SETDEVICE', [('port', 'int'), ('device', 'int')], [], 'The device the program expects on port.', machines=CBM),
    native('CP_GETDEVICE', [('port', 'int')], [('device', 'int')], 'The device set for port (0 by default).', machines=CBM),
    native('CP_CANATTACH', [('port', 'int'), ('device', 'int')], [('ok', 'int')], '1 if device can be read on port.', machines=CBM),
    native('CP_GETLINES', [('port', 'int')], [('lines', 'int')], 'The port\'s five lines, a bit each, 1 = closed.', machines=CBM),
    native('CP_GETPOT', [('port', 'int'), ('pot', 'int')], [('v', 'int')], 'A potentiometer, 0-255.', machines=CBM),
    native('SND_INIT', [], [], 'Every channel stopped, the defaults set.', emitted=False, machines=CBM),
    native('SND_SETDRIVER', [('driver', 'int')], [], 'Choose the sound chip (0: the default).', emitted=False, machines=CBM),
    native('SND_GETDRIVER', [], [('driver', 'int')], 'The sound chip in use.', machines=CBM),
    native('SND_CANUSE', [('driver', 'int')], [('ok', 'int')], '1 if the chip is present.', machines=CBM),
    native('SND_CHANNELS', [], [('n', 'int')], 'How many channels.', machines=CBM),
    native('SND_NOTE', [('channel', 'int'), ('note', 'int'), ('octave', 'int'), ('ms', 'int')], [],
           'Play note (0-11) in octave (0-8) for ms milliseconds; 0 holds it, as SND_FREQ does.',
           notes=HELD_TONE, machines=CBM),
    native('SND_FREQ', [('channel', 'int'), ('hz', 'int'), ('ms', 'int')], [],
           'Play hz (20-20000) for ms milliseconds. 0 ms holds the tone until SND_STOP; a channel held, held '
           'again, changes its pitch alone, with no new attack.', notes=HELD_TONE, machines=CBM),
    native('SND_VOLUME', [('channel', 'int'), ('v', 'int')], [], 'The volume, 0-15.', machines=CBM),
    native('SND_TIMBRE', [('channel', 'int'), ('t', 'int')], [], 'The waveform from the next note: 0 sine ... 4 noise.', machines=CBM),
    native('SND_ENVELOPE', [('channel', 'int'), ('attack', 'int'), ('decay', 'int'), ('sustain', 'int'),
                            ('release', 'int')], [], 'The channel\'s envelope.', machines=CBM),
    native('SND_STOP', [('channel', 'int')], [], 'Stop the channel.', machines=CBM),
    native('SND_STOPALL', [], [], 'Stop every channel.', machines=CBM),
    native('SND_REST', [('ms', 'int')], [], 'Every channel stopped, then a wait of ms milliseconds.', machines=CBM),
    native('SND_PLAYING', [('channel', 'int')], [('b', 'int')], '1 while the channel sounds.', machines=CBM),
    native('SND_RAW', [('channel', 'int'), ('freq', 'uint'), ('ticks', 'int'), ('wave', 'int'), ('pulse', 'int')], [],
           'BASIC 7.0\'s SOUND, in the chip\'s own frequency units.', errors=('ILLEGAL_QUANTITY',), notes='Retired in LSR 1 2.0 (deprecated in 1.7): SND_SID.', status='retired', machines=CBM),
    native('SND_PLAYSEQ', [('seq', 'addr'), ('wait', 'int')], [],
           'Queue a compiled sequence; wait 0 none, 1 until it has played, 2 until every last note has started.', machines=CBM),
    native('SND_SEQPENDING', [('channel', 'int')], [('n', 'int')], 'Events still queued on the channel.', machines=CBM),
    native('SND_STOPSEQ', [('channel', 'int')], [], 'Empty the channel\'s queue (255: every channel\'s).', machines=CBM),
    native('SND_SEQSPEED', [('percent', 'int')], [], 'The sequences' + "'" + ' speed, 0-6553 percent; 0 holds them '
           '(each sounding note and every wait stays as it is until a speed is set again); past 6553, nothing.',
           notes='The hold is Super Expander 64' + "'" + 's TEMPO 0 (LSR 1 1.8).', machines=CBM),
    native('SND_TEMPO7', [('n', 'int')], [], 'BASIC 7.0\'s TEMPO, 1-255.', errors=('ILLEGAL_QUANTITY',), notes='Retired in LSR 1 2.0 (deprecated in 1.7): SND_SEQSPEED, from the front end.', status='retired', machines=CBM),
    native('SND_FILTER', [('channel', 'int'), ('mode', 'int'), ('hz', 'int'), ('resonance', 'int')], [],
           'Route the channel through the filter: mode 0 off, 1 low, 2 band, 4 high, 5 notch; cutoff hz.', machines=CBM),
    native('SND_FILTER7', [('freq', 'int'), ('lp', 'int'), ('bp', 'int'), ('hp', 'int'), ('res', 'int'),
                           ('given', 'int')], [], 'BASIC 7.0\'s FILTER: the settings whose bits are set in given.',
           errors=('ILLEGAL_QUANTITY',), notes='Retired in LSR 1 2.0 (deprecated in 1.7): SND_FILTER_SID.', status='retired', machines=CBM),
    native('ERR_RAISE', [('n', 'int')], [], 'Raise L1 error n, as an instruction would (TRAP catches it).',
           stack='no-return'),
    native('SND_SWEEP7', [('dir', 'int'), ('min', 'int'), ('step', 'int')], [],
           'BASIC 7.0\'s SOUND sweep for the next note.', errors=('ILLEGAL_QUANTITY',), notes='Retired in LSR 1 2.0 (deprecated in 1.7): SND_SID.', status='retired', machines=CBM),
    native('FLOAT_NEXT', [('var', 'float*'), ('limit', 'float*'), ('step', 'float*')], [('again', 'int')],
           '*var += *step; 1 to loop again, 0 once past the limit (STEP 0 ends only on reaching it).',
           errors=('OVERFLOW',),
           notes='Today\'s objects list it only so FNEXT (which runs the same loop step) is built; none calls it.'),
    native('GFX_SCREEN', [('n', 'int')], [], 'Show screen n (0, the text screen).', machines=CBM),
    native('GFX_WIDTH', [('columns', 'int'), ('rows', 'int')], [], 'The text grid (the machine\'s own only).', machines=CBM),
    native('GFX_WINDOW', [('c1', 'int'), ('r1', 'int'), ('c2', 'int'), ('r2', 'int'), ('clear', 'int')], [],
           'The text window; the cursor to its corner, clearing it if clear is 1.', errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('GFX_WINDOWRESET', [], [], 'The whole screen as the text window.', machines=CBM),
    native('GFX_CLEAR', [('what', 'int')], [], 'Clear the screen (0, 1) or the text window (2); the cursor to its corner.', machines=CBM),
    native('GFX_CURSOR', [('column', 'int'), ('row', 'int')], [], 'The cursor, from the window\'s corner.', machines=CBM),
    native('GFX_TEXTINFO', [('n', 'int')], [('v', 'int')], 'A fact about the text screen: 0 its columns, 1 its '
           'rows; 2-5 the text window (left column, top row, right column, bottom row); 6-7 the cursor (column, '
           'row, from the window' + "'" + 's corner); 10 the window' + "'" + 's rows less one, 11 its columns less one, 12 '
           'the screen' + "'" + 's columns; any other n, ILLEGAL_QUANTITY.', errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('GFX_CHARAT', [('column', 'int'), ('row', 'int'), ('reverse', 'int'), ('inwindow', 'int')], [],
           'Text at a place: before a string is printed, the cursor to column and row -- counted from the text '
           'window' + "'" + 's corner (inwindow 1) or the screen' + "'" + 's (0), each below that one' + "'" + 's columns or rows, else '
           'ILLEGAL_QUANTITY -- and reverse video on unless reverse is 0.',
           errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('GFX_CHAREND', [], [], 'After text printed at a place (GFX_CHARAT): reverse video off.', machines=CBM),
    native('GFX_COLOR', [('background', 'int'), ('main', 'int'), ('mc1', 'int'), ('mc2', 'int'), ('frame', 'int')], [],
           'The screen\'s colors as RGB565, each the machine\'s nearest.',
           notes='Retired October 17, 2026 (plan B step 5): colors are VGA indices, mapped by the link. GFX_COLORS.',
           status='retired'),
    native('GFX_COLOR7', [('source', 'int'), ('color', 'int'), ('lum', 'int')], [], 'BASIC 7.0\'s COLOR.',
           errors=('ILLEGAL_QUANTITY',), notes='Retired in LSR 1 2.0 (deprecated in 1.7): GFX_COLOR_VIC.', status='retired', machines=CBM),
    native('INT_TO_STR', [('value', 'int'), ('dest', 'buf*')], [],
           'The signed integer as text, 0-terminated at dest: a minus sign or a space, then its digits (FLOAT_TO_STR' + "'" + 's '
           'canonical form).'),
    native('PRINT_PACKED', [('text', 'addr')], [], 'Print a compressed literal through the program\'s pair table.'),
    native('LINE_ADDR', [('line', 'int'), ('table', 'addr')], [('target', 'code')],
           'The code address of source line `line`, from the program\'s line table.', errors=('UNDEFD_STATEMENT',)),
    native('ASTR_SET', [('dst', 'slot*'), ('capacity', 'int'), ('i', 'int'), ('j', 'int'), ('src', 'slot*')], [],
           'STR_SETRANGE, under its first name.',
           errors=('STRING_TOO_LONG', 'BAD_SUBSCRIPT'),
           notes='Retired in LSR 1 2.0 (deprecated in 1.10): STR_SETRANGE.', status='retired'),
    native('ATARI_NUMFIX', [('buf', 'buf*')], [], 'NUM_STYLE(buf, 15), in one argument.',
           notes='Retired in LSR 1 2.0 (deprecated in 1.10): NUM_STYLE.', status='retired'),
    native('ATARI_VAL', [('s', 'str'), ('dest', 'float*')], [], 'VAL_RULES(s, dest, 7), in two arguments.',
           errors=('ILLEGAL_QUANTITY',),
           notes='Retired in LSR 1 2.0 (deprecated in 1.10): VAL_RULES.', status='retired'),
    native('FLOAT_PRINT_STR', [('src', 'float*'), ('dest', 'buf*')], [],
           '*src as PRINT writes it, 0-terminated at dest. On the screen or a printer, the machine\'s own '
           'display text, with a sign column (the book 9.8: the display is the machine\'s): a Commodore\'s is '
           'FLOAT_TO_STR\'s; the Atari\'s, 9 digits (0.6, 1000000000, 1.0E-03). In a file (PRINT#, CMD), the '
           'canonical form of PRINT\'s digits, which NUM_STYLE may restyle. The number renderer.'),
    native('PACE_FOR', [], [], 'One pass of an empty FOR loop, lasting as long as one on the running machine' + "'" + 's '
           'own BASIC.', emitted=False,
           notes='Retired in LSR 1 2.0 (deprecated in 1.11): PACE_PASS, the pace from the '
                 'front end.', status='retired'),
    native('TIME_WAIT', [('n', 'int')], [], 'Wait n jiffies (sixtieths of a second).', notes=CLOCK),
    native('GET_TIMEOUT', [('dst', 'slot*'), ('n', 'int')], [], '*dst = a key pressed within n jiffies, or "".',
           heap='allocates', errors=('OUT_OF_MEMORY',)),
    native('FLOAT_ABS', F_IN_OUT, [], '*dest = ABS(*src).'),
    native('FLOAT_SGN', [('src', 'float*')], [('s', 'int')], 'SGN(*src): -1, 0 or 1.'),
    native('ARRAY_BOUND', [('desc', 'desc*'), ('dimension', 'int'), ('which', 'int')], [('v', 'int')],
           'LBOUND (which 0) or UBOUND (1) of a dimension (from 0).', errors=('BAD_SUBSCRIPT',)),
    native('MEM_SWAP', [('a', 'addr'), ('b', 'addr'), ('width', 'int')], [], 'Exchange width bytes at a and b.'),
    native('FIX_GET', [('dst', 'slot*'), ('addr', 'addr'), ('n', 'int')], [], '*dst = a string of the n bytes at addr.',
           heap='allocates', errors=('OUT_OF_MEMORY',)),
    native('FIX_SET', [('addr', 'addr'), ('n', 'int'), ('s', 'str')], [],
           'The n bytes at addr = the string, cut to n or padded with spaces.'),
    native('MEM_COPY', [('src', 'addr'), ('dst', 'addr'), ('n', 'int')], [], 'Copy n bytes.'),
    native('REL_GET', [('file', 'file'), ('sa', 'int'), ('record', 'int'), ('addr', 'addr'), ('len', 'int')], [],
           'Read a random-access record into addr (one never written reads as zeros).', notes=RETIRED_HANDLES + ' REC_GET.',
           status='retired'),
    native('REL_PUT', [('file', 'file'), ('sa', 'int'), ('record', 'int'), ('addr', 'addr'), ('len', 'int')], [],
           'Write len bytes at addr as the record.', notes=RETIRED_HANDLES + ' REC_PUT.', status='retired'),
    native('REL_LOF', [('file', 'file'), ('sa', 'int'), ('len', 'int')], [('bytes', 'uint')],
           'LOF: the bytes up to the last record ever written.', notes=RETIRED_HANDLES + ' REC_LOF.', status='retired'),
    native('XLAT', [('addr', 'addr'), ('n', 'int'), ('mode', 'int')], [],
           'Translate n bytes in place: 0 file text to the screen\'s, 1 back, 2 to a file name\'s.',
           notes='The Atari: nothing to do (its letters are ASCII\'s, in a file and on its screen).'),
    native('STR_FILL', [('dst', 'slot*'), ('n', 'int'), ('code', 'int')], [], '*dst = n copies of the character code.',
           heap='allocates', errors=('ILLEGAL_QUANTITY', 'OUT_OF_MEMORY')),
    native('LINE_IN', [('dst', 'slot*'), ('file', 'file')], [],
           '*dst = the next line of the text file, by its handle (0: the keyboard), its line end dropped.', heap='allocates',
           errors=('OUT_OF_MEMORY',),
           notes='A line needs its own length in the heap: with less than 255 free after a collection, it is read '
                 'into what fits, and a longer line is OUT_OF_MEMORY (typed into an input field, at the key past '
                 'it); with 255 or more, characters past 255 are dropped. The Atari: a line ends at its end of '
                 'line (155) as well.'),
    native('FILE_EOF', [('file', 'file'), ('reset', 'int')], [('eof', 'int')],
           '-1 once the file\'s last byte has been read, else 0; reset 1 forgets the file\'s state.'),
    native('LINE_OUT', [('file', 'file'), ('s', 'str'), ('newline', 'int')], [],
           'Write the string to the text file, and a line end if newline is 1: RETURN and a line feed (13 10, '
           'a PC\'s text file).'),
    native('DISK_STATUS', [], [('n', 'int')], 'The number on the drive\'s error channel (0 OK, 62 file not found).',
           notes=RETIRED_HANDLES + ' FILE_OPEN raises FILE NOT FOUND itself.', status='retired'),
    native('CODE_TO_NATIVE', [('code', 'int')], [('native', 'int')],
           'A character code in the object\'s source character set, as this machine\'s own (CHR$\'s argument). '
           'A linker marker: input is a source byte after frontend coercion/validation. '
           'Dropped for identical encodings, or replaced by a proved single-byte table lookup. '
           'Unsupported repertoires/stateful output are refused (plan B, step 2b/2c).'),
    native('CODE_FROM_NATIVE', [('native', 'int')], [('code', 'int')],
           'This machine\'s character code, as the object\'s source character set has it (ASC\'s result). '
           'A linker marker, removed for identical encodings or replaced by a proved reverse table. '
           'The declared source codes must remain distinguishable; unknown input/collisions are refused.'),
    native('FILE_OPEN', [('kind', 'int'), ('mode', 'int'), ('name', 'str'), ('size', 'int')], [('handle', 'file')],
           'Open a device by kind and push its handle (plan B step 4): kind 1 the keyboard, 2 the screen, 3 the '
           'printer (mode 1: its lower-case set), 4 a disk file named `name` (plain text: no drive, no type) -- '
           'mode 0 read (missing: FILE NOT FOUND), 1 write (replacing it), 2 append, 3 random with `size`-byte '
           'records (missing, 1-3 create it: the L1 book, 8.4). The machine '
           'supplies its own facts (a Commodore: a logical file it picks, device 8, the drive\'s name syntax).',
           errors=('TOO_MANY_FILES', 'DEVICE_NOT_PRESENT', 'FILE_NOT_FOUND'), machines=ALL,
           notes='The Atari: the printer P: and a file D:NAME.EXT (DOS 2\'s capitals, at most 12 characters) '
                 'on IOCBs #1-#6, the handle the IOCB\'s number + 2 (the Atari\'s I/O, part 2).'),
    native('REC_GET', [('file', 'file'), ('record', 'int'), ('addr', 'addr'), ('len', 'int')], [],
           'Read a random file\'s record into addr, by its handle (one never written reads as zeros).',
           notes=ATARI_RECORDS),
    native('REC_PUT', [('file', 'file'), ('record', 'int'), ('addr', 'addr'), ('len', 'int')], [],
           'Write len bytes at addr as the record, by the random file\'s handle.', notes=ATARI_RECORDS),
    native('REC_LOF', [('file', 'file'), ('len', 'int')], [('bytes', 'uint')],
           'LOF: the bytes up to the last record ever written, by the random file\'s handle.',
           notes=ATARI_RECORDS),
    native('COLOR_TO_NATIVE', [('color', 'int')], [('native', 'int')],
           'A computed color in its tagged palette (a COLOR_CALL value mark), as this machine\'s own color '
           'number: a linker marker, removed for the same palette or replaced by a 256-byte nearest-color table.'),
    native('GFX_COLORS', [('background', 'int'), ('main', 'int'), ('mc1', 'int'), ('mc2', 'int'), ('frame', 'int')], [],
           'The screen\'s five colors (GRAPHIC COLOR), each the machine\'s own color number: the link maps the '
           'program\'s VGA colors to them (plan B step 5).', machines=CBM),
    native('FLOAT_TO_INT35', [('src', 'float*')], [('i', 'int')], "BASIC 3.5's integer rule.",
           notes=RETIRED_AUDIT + " FLOAT_TO_INT_WRAP, with its front end's check for -32768.", status='retired'),
    native('SND_TED35', [('voice', 'int'), ('value', 'int'), ('duration', 'uint')], [], "BASIC 3.5's SOUND.",
           notes=RETIRED_AUDIT + ' SND_TED, the TED\'s sound keyed by its chip.', status='retired'),
    native('GFX_COLOR35', [('source', 'int'), ('color', 'int'), ('lum', 'int'), ('native', 'int')], [],
           "BASIC 3.5's COLOR.", notes=RETIRED_AUDIT + " GFX_COLOR_TED, the TED's colors keyed by its chip.",
           status='retired'),
    native('GFX_RCOLOR35', [('source', 'int'), ('lum', 'int')], [('n', 'int')], "BASIC 3.5's RCLR and RLUM.",
           notes=RETIRED_AUDIT + ' GFX_GETCOLOR_TED.', status='retired'),
    native('TRACE', [('on', 'int')], [],
           'A statement trace, on (not 0) or off (0): while on, each statement start (a LINE or STMT marker, '
           'never RELINE) prints [n], n its source line, before the statement runs.'),
    native('USING_START', [('format', 'slot*')], [], 'BASIC 3.5\'s PRINT USING format.',
           notes=RETIRED_USING, status='retired'),
    native('USING_NUM', [('text', 'buf*')], [], 'A number into the format\'s next field.',
           notes=RETIRED_USING, status='retired'),
    native('USING_STR', [('src', 'slot*')], [], 'A string into the format\'s next field.',
           notes=RETIRED_USING, status='retired'),
    native('USING_END', [('semicolon', 'int')], [], 'The format\'s rest.',
           notes=RETIRED_USING, status='retired'),
    native('PUDEF', [('chars', 'slot*')], [], 'PRINT USING\'s four characters.',
           notes=RETIRED_USING, status='retired'),
    native('NUM_PICTURE', [('numeral', 'buf*'), ('picture', 'slot*'), ('chars', 'slot*')], [],
           'The number whose decimal text (0-terminated, as FLOAT_TO_STR writes it) is numeral, printed to the '
           'current output laid out by the picture (# $ , . + -; no E), with the fill, separator, point and money '
           'characters " ,.$" but for chars\'s first ones (a null slot address: none): the L1 book, 8.9. Rounded '
           'half up from the text\'s own digits; one that doesn\'t fit prints the picture\'s width of *. A '
           'picture that breaks 8.9\'s rules is the producer\'s error, unchecked.'),
    native('NUM_PICTURE_E', [('numeral', 'buf*'), ('picture', 'slot*'), ('chars', 'slot*')], [],
           'As NUM_PICTURE, the picture with one E after its last digit position: the digits fill every position '
           'before the point, and E, the exponent\'s sign and two digits follow (the L1 book, 8.9); an exponent '
           'past 99 prints stars.'),
    native('FLOAT_TO_INT_WRAP', [('src', 'float*')], [('i', 'int')],
           '*src rounded down (floor: -3.5 is -4), its low 16 bits kept as a signed integer (40000 is -25536, '
           '-32768 is -32768); from 2^31 in size, its sign (0, or -1 below zero). Never an error: FLOAT_TO_INT '
           'is the same within -32768..32767, and ILLEGAL_QUANTITY outside.'),
    native('SND_TED', [('voice', 'int'), ('value', 'int'), ('pitch', 'uint'), ('duration', 'uint')], [],
           'A sound in the TED\'s terms (the Plus/4\'s chip), its parameters as the source wrote them, with its '
           'pitch in L1\'s portable unit beside them: voice 1 or 2 a square tone, 3 voice 2 as noise; value '
           '0-1023, the TED\'s tone register; pitch the same pitch in hertz x 4 (SND_TED_HZ\'s); duration '
           '0-65535 sixtieths of a second, 0 silencing the voice at once; anything else ILLEGAL_QUANTITY. It '
           'waits for the voice\'s last sound. The Plus/4 plays value as it is, the TED\'s own; another '
           'machine plays pitch, the nearest it can with its real clock (the design record).',
           errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('SND_TED_HZ', [('value', 'uint')], [('pitch', 'uint')],
           'A pitch in the TED\'s terms (its tone register, read at its NTSC clock: Hz = 1789773 / 16 / (1023 - '
           'value); l1_pitches.py) in hertz x 4: (447443 + d / 2) / d with d = 1023 - value, both rounded down; '
           '65535 for a d of 0 or less, or past 65535. On the Plus/4, whose unit the TED\'s is, the link deletes '
           'its calls: there the value goes on as it is.', machines=CBM),
    native('GFX_COLOR_TED', [('source', 'int'), ('color', 'int'), ('lum', 'int'), ('native', 'int')], [],
           'A color in the TED\'s terms (the Plus/4\'s chip), as the source wrote it: source 0 the background, '
           '1 the foreground and the text color, 2 and 3 multicolor 1 and 2, 4 the border; color 1-16 and lum 0-7 '
           '(else ILLEGAL_QUANTITY); native, the TED color lum*16+color-1 made the machine\'s own by the link (a '
           'TED-palette mark): set where the machine keeps that color (the design record).',
           errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('GFX_GETCOLOR_TED', [('source', 'int'), ('lum', 'int')], [('n', 'int')],
           'A TED color read back, of source 0-4 (else ILLEGAL_QUANTITY): lum 0 its color, 1-16; lum 1 its '
           'luminance, 0-7. The Plus/4 reads its TED; another machine gives what GFX_COLOR_TED last set, the '
           'Plus/4\'s power-on colors before that (2/7, 1/1, 7/3, 12/5, 15/6).',
           errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('SND_SID', [('voice', 'int'), ('freq', 'uint'), ('pitch', 'uint'), ('duration', 'uint'), ('wave', 'int'),
                       ('pulse', 'int'), ('dir', 'int'), ('min', 'uint'), ('step', 'uint')], [],
           'A sound in the SID\'s terms (the C64\'s and the C128\'s chip), its parameters as the source wrote '
           'them, with its pitch in L1\'s portable unit beside them: voice 1-3; freq the SID\'s frequency number '
           '(read at its NTSC clock: Hz = freq x 1022727 / 2^24); pitch the same in hertz x 4 (SND_SID_HZ\'s); '
           'duration 0-65535 sixtieths of a second (0: the voice silenced at once); wave 0 triangle, 1 sawtooth, '
           '2 pulse, 3 noise; pulse 0-4095; a sweep when step is not 0 -- dir 0 up, 1 down, 2 both ways, from '
           'freq to min, step each sixtieth. Anything else ILLEGAL_QUANTITY. It waits for the voice\'s last '
           'sound. A SID plays freq as it is; another machine plays pitch (its sweep converted each step), the '
           'nearest it can with its real clock (the design record).',
           errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('SND_SID_HZ', [('value', 'uint')], [('pitch', 'uint')],
           'A pitch in the SID\'s terms (its frequency number, read at its NTSC clock) in hertz x 4: '
           '(value x 15980 + 32768) / 65536, rounded down. On a SID, whose unit it is, the link deletes its calls.',
           machines=CBM),
    native('SND_FILTER_SID', [('freq', 'int'), ('lp', 'int'), ('bp', 'int'), ('hp', 'int'), ('res', 'int'),
                              ('given', 'int')], [],
           'The SID\'s filter, in its own terms as the source wrote them: the cutoff number 0-2047, low, band and '
           'high pass 0 or 1, resonance 0-15, each set only when its bit is set in given (1, 2, 4, 8, 16); else '
           'ILLEGAL_QUANTITY. A SID sets them; a machine without one approximates the filter, the cutoff about '
           '30 + 5.8 x the number in hertz (l1_pitches.py): the book 8.7.', errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('GFX_COLOR_VIC', [('source', 'int'), ('color', 'int'), ('native', 'int')], [],
           'A color in the VIC-II\'s terms (the C64\'s and the C128\'s), as the source wrote it: source 0 the '
           'background, 1 the bitmap foreground, 2 and 3 multicolor 1 and 2, 4 the border, 5 the text color, 6 '
           'the 80-column background (none here: nothing); color 1-16 (else ILLEGAL_QUANTITY); native, the '
           'VIC-II color color-1 made the machine\'s own by the link (a VIC-II-palette mark).',
           errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('GFX_GETCOLOR_VIC', [('source', 'int')], [('color', 'int')],
           'A color in the VIC-II\'s terms read back: source 0-6 as GFX_COLOR_VIC numbers them (else '
           'ILLEGAL_QUANTITY); the VIC-II color + 1 (1-16) the source shows -- a machine with a VIC-II reads its '
           'chip (a POKE shows), another gives what GFX_COLOR_VIC last set, or a C64\'s power-on colors until '
           'then (6, 0, 1, 2, 14, 14, 0, each + 1). the design record.',
           errors=('ILLEGAL_QUANTITY',), machines=CBM),
    native('PRINT_ZONE', [('ch', 'int'), ('width', 'int')], [],
           'PRINT\'s comma: send ch until the cursor reaches the next multiple of width, counted from where '
           'the line starts (GET_COLUMN\'s column); at least one. width 1-255 (0: nothing). The width is the '
           'program\'s, the same on every machine; ch the machine\'s '
           'own (cursor right on a Commodore\'s screen, a space to a file and on the Atari).',
           notes='A VIC-20 home' + "'" + 's comma is every 11 columns; QuickBASIC' + "'" + 's, every 14.'),
    native('VAL_RULES', [('s', 'str'), ('dest', 'float*'), ('rules', 'int')], [],
           '*dest = the number the string starts with, read by the rules a front end passes, in bits: 1, a '
           'space ends the number (else spaces are skipped wherever they are); 2, a string that starts with no '
           'number is ILLEGAL_QUANTITY (else 0); 4, the exponent ends after two digits (else after its last). '
           'Leading spaces are skipped either way. (The Atari' + "'" + 's math pack reads two exponent digits whatever '
           'bit 4 says: its numbers end below 1E98.)', errors=('ILLEGAL_QUANTITY',)),
    native('STR_SETRANGE', [('dst', 'slot*'), ('capacity', 'int'), ('i', 'int'), ('j', 'int'), ('src', 'slot*')], [],
           'A string written into part of a fixed-capacity one: *src into characters i to j of the string at dst '
           '(j 0: to the capacity), copied character by character, first to last (so writing a string into '
           'itself from character 2 repeats its first character), its length then the furthest character set if '
           'that is longer (always, when j is 0); i (and j) outside 1 to the capacity, BAD_SUBSCRIPT; past 255 '
           'characters, STRING_TOO_LONG (an L1 string' + "'" + 's length is a byte).',
           errors=('STRING_TOO_LONG', 'BAD_SUBSCRIPT')),
    native('NUM_STYLE', [('buf', 'buf*'), ('style', 'int')], [],
           'A number' + "'" + 's text in the canonical form (FLOAT_TO_STR' + "'" + 's, 0-terminated at buf) restyled in place, by '
           'style' + "'" + 's bits: 1, no sign column for a number that isn' + "'" + 't negative (" 12" is "12"); 2, a 0 before a '
           'leading point ("-.5" is "-0.5"); 4, fixed notation up to 1E10, not 1E9 ("1.5E+09" is "1500000000"); '
           '8, a one-digit mantissa written d.0 before an odd exponent ("1E-03" is "1.0E-03", but "1E+10" stays). '
           'The text grows by at most two characters, or to the sign and 10 digits.'),
    native('PACE_PASS', [('us', 'uint')], [],
           'One pass of a timing loop (an empty FOR loop whose bounds are worked out while it runs) lasting us '
           'microseconds in all, the instructions around it included, by the machine' + "'" + 's clock: the loop lasts its '
           'passes times us, to a jiffy, on every machine; a pass that already takes longer doesn' + "'" + 't wait.',
           notes='The front end passes its home' + "'" + 's pace (the time one empty pass took on the machine its listing '
                 'was written for), as it does for TIME_WAIT when the bounds are constants. Timing is the '
                 'program' + "'" + 's, not the running machine' + "'" + 's (the design record).'),
    native('INPUT_TEXT_FIELD', [('dest', 'buf*'), ('cursor', 'buf*'), ('rules', 'int')], [('cursor', 'buf*')],
           'Read one text field of a typed line at cursor into dest, 0-terminated, by rules in bits: 1, a comma '
           'ends an unquoted field and the cursor steps past it; 2, a colon ends one, the cursor staying on it; '
           '4, a field that starts with a quote runs to the closing quote (commas and colons included, the quotes '
           'dropped), anything after it up to the next comma ignored; 8, leading spaces are skipped; 16, an '
           'unquoted field\'s trailing spaces are dropped; 32, text other than spaces between a closing quote and '
           'the next comma or the line\'s end pushes a 0 cursor (nothing ignored); 64, a comma that ends a field '
           'is not stepped past, the cursor pushed on it. With none, the field is the rest of the line as typed. '
           'Push the new cursor.',
           notes='dest may be at or before cursor, in the line: the field is then written in place, each byte read '
                 'before it is written. Before cursor, its 0 lands before the delimiter that ended it, so the '
                 'delimiter, the cursor pushed and the rest of the line are unchanged; at cursor, the 0 may land on '
                 'the delimiter. Rules 16, 32 and 64 are QuickBASIC 4.5\'s INPUT, measured (LSR 1 2.3).'),
    native('TI_WORD', [('n', 'int')], [('w', 'uint')],
           'The jiffy clock (TI_GET\'s, in 24 bits) as integers: n = 0 its low 16 bits, 1 the rest (0-79); '
           'any other n gives 0. A reader takes 1, then 0, then 1 again, and reads again if the high word '
           'changed. For code with no floats: a chip library (the design record, CIA 1).',
           notes=CLOCK),
    native('SCREEN_TO_NATIVE', [('code', 'int')], [('native', 'int')],
           'A computed screen code in its tagged screen set (a SCREEN_CALL value mark), as this machine\'s own: '
           'a linker marker, removed for the same set or replaced by a 256-byte table by glyph identity '
           '(the design record).'),
    native('SCREEN_FROM_NATIVE', [('native', 'int')], [('code', 'int')],
           'This machine\'s screen code (a cell\'s, read back), as the tagged screen set has it (a SCREEN_CALL '
           'value mark): a linker marker, removed for the same set or replaced by SCREEN_TO_NATIVE\'s table '
           'reversed.'),
    native('GFX_SETCELL', [('column', 'int'), ('row', 'int'), ('code', 'int'), ('color', 'int'), ('aux', 'int')], [],
           'A screen cell written: code the machine' + "'" + 's own screen code (reverse video its bit 7), color its '
           'own color number, aux its auxiliary value (the program' + "'" + 's state, 0-255, opaque: its source '
           'library' + "'" + 's to mean); -1 for any of the three keeps that half as it is, any other value past 0-255 '
           'is ILLEGAL_QUANTITY, all three checked before any is written. Column and row count from the '
           'screen' + "'" + 's corner, not the text window' + "'" + 's; a cell off the screen is dropped. The cursor, the '
           'text window and reverse video are untouched; a cursor shown on the cell stays an overlay.',
           errors=('ILLEGAL_QUANTITY',), notes=CELLS),
    native('GFX_GETCELL', [('column', 'int'), ('row', 'int'), ('what', 'int')], [('v', 'int')],
           'A screen cell read: what 0 its screen code, 1 its color, 2 its auxiliary value, as GFX_SETCELL '
           'takes them, never the cursor shown on it; a cell off the screen reads as a space (32), the '
           'screen' + "'" + 's background color and the clear value (GFX_EDITPOLICY); what 3 the ink' + "'" + 's '
           'auxiliary value (GFX_EDITPOLICY' + "'" + 's ink, as a color code printed changes it), the cell not read; '
           'any other what is ILLEGAL_QUANTITY.', errors=('ILLEGAL_QUANTITY',),
           notes=CELLS + ' What 3 is LSR 1 2.3 (the design record, the route: the '
                 'VIC-20' + "'" + 's 646 read back).'),
    native('GFX_EDITPOLICY', [('what', 'int'), ('value', 'int')], [],
           'One of the screen editor' + "'" + 's policies, set by a program' + "'" + 's source library at its start, as its '
           'home has them (the design record: the cell-state invariant): what 0 the '
           'clear value, the auxiliary value a cleared cell takes (CLR, a row a scroll opens), which also '
           'starts every cell' + "'" + 's, a cell showing a character taking the ink instead; 1 the ink, the value '
           'a character printed, echoed or inserted takes; 2 the most rows in a logical line (1, each row a '
           'line of its own; another is UNIMPLEMENTED COMMAND until a home needs it); 16-31 the ink a '
           'printed color code sets (16 + its VIC-II color: 144, 5, 28, 159, 156, 30, 31, 158, 129, 149-155), '
           '-1 leaving the ink as it is. A value past 0-255 (but -1 for 16-31), or any other what, is '
           'ILLEGAL_QUANTITY.', errors=('ILLEGAL_QUANTITY', 'UNIMPLEMENTED'), notes=CELLS),
    native('GFX_FONTSELECT', [('font', 'int')], [],
           'The font every cell shows: 0 or 1 the machine' + "'" + 's own (upper case and graphics; lower and upper '
           'case), 2 the program' + "'" + 's (GFX_GLYPHROW); the cells already on the screen change with it, and '
           'nothing else does (the cursor, the colors, the cells' + "'" + ' codes). The machine' + "'" + 's case switch '
           'stays its own: while font 2 is shown it is the machine' + "'" + 's to say what a case switch does. Any '
           'other font is ILLEGAL_QUANTITY.', errors=('ILLEGAL_QUANTITY',), machines=('c64', 'plus4'), notes=GLYPHS),
    native('GFX_GLYPHROW', [('code', 'int'), ('row', 'int'), ('value', 'int')], [],
           'A row of a glyph of the program' + "'" + 's font (font 2) written: code the machine' + "'" + 's own screen '
           'code, the glyph a cell holding it shows (0-255), row 0-7 from the top, value its eight pixels (bit 7 the '
           'leftmost, a set bit the cell' + "'" + 's color); a cell showing the glyph changes at once when font 2 is '
           'shown. Any of the three past its range is ILLEGAL_QUANTITY, all three checked before the row is '
           'written.', errors=('ILLEGAL_QUANTITY',), machines=('c64', 'plus4'), notes=GLYPHS),
    native('GFX_GETGLYPHROW', [('font', 'int'), ('code', 'int'), ('row', 'int')], [('v', 'int')],
           'A row of a glyph read: font 0, 1 or 2, code and row as GFX_GLYPHROW takes them; fonts 0 and 1 the '
           'machine' + "'" + 's own glyphs, read from its ROM (the reference' + "'" + 's: the book' + "'" + 's synthetic '
           'font), never a copy carried by L1. Any of the three past its range is ILLEGAL_QUANTITY.',
           errors=('ILLEGAL_QUANTITY',), machines=('c64', 'plus4'), notes=GLYPHS),
    native('KEYQ_GET', [('dst', 'slot*')], [],
           '*dst = the keys waiting in the machine' + "'" + 's keyboard queue, oldest first, as GET would return '
           'them; they stay waiting.', heap='allocates', errors=('OUT_OF_MEMORY',), machines=('c64', 'plus4'),
           notes=KEYQ),
    native('KEYQ_SET', [('keys', 'str')], [('n', 'int')],
           'The keys waiting become keys, oldest first, replacing any waiting, as many as the queue holds; '
           'n is how many were placed. "" empties the queue. Interrupts are masked while it is written, the '
           'previous state restored.', machines=('c64', 'plus4'), notes=KEYQ),
    native('KEYQ_TAKE', [('refill', 'str')], [('key', 'int')],
           'One step, interrupts masked and the previous state restored: the oldest key waiting taken (key, '
           '0-255), then refill' + "'" + 's byte appended while the queue holds fewer than its capacity. refill "" '
           'appends nothing; one byte appends it, 0 included; a longer one is ILLEGAL_QUANTITY, raised before '
           'anything is taken, so the queue is left as it was. An empty queue gives key -1 and is left as it is, '
           'refill not appended. What a key 0 means to a language is its front end' + "'" + 's.', errors=('ILLEGAL_QUANTITY',), machines=('c64', 'plus4'),
           notes=KEYQ),
]


# -- the bench (the design record) -----------------------
# A 6502 with RAM and four I/O ports, no ROM (the reference implementation): the core with
# nothing third-party, so a clone can test the interpreter's 6502 code. A
# Commodore for text and errors. It runs the natives below (measured: each
# builds alone there, tests/test_l1_contract.py), its floats through
# Microsoft's open-source math pack (the reference implementation,
# the design record); everything else needs a service it
# lacks -- sound, graphics, the controllers, colors, program files. A disk file
# opens nowhere on it (FILE_OPEN: the console's kinds only), so the
# random-access natives and FILE_EOF build but stop or mean nothing there.
BENCH = frozenset({
    'ARRAY_ADDR', 'ARRAY_BOUND', 'CLR_RESET', 'CODE_FROM_NATIVE', 'CODE_TO_NATIVE',
    'COLOR_TO_NATIVE', 'SCREEN_TO_NATIVE', 'SCREEN_FROM_NATIVE', 'GFX_SETCELL', 'GFX_GETCELL', 'GFX_FONTSELECT', 'GFX_GLYPHROW', 'GFX_GETGLYPHROW', 'GFX_EDITPOLICY', 'DIM_ALLOC', 'ERR_INFO', 'ERR_RAISE', 'ERR_STR', 'FILE_OPEN', 'FIX_GET',
    'FIX_SET', 'FRE', 'GET_COLUMN', 'INPUT_REC', 'INPUT_STR', 'INT_TO_STR', 'LINE_ADDR',
    'LINE_IN', 'LINE_OUT', 'MEM_CLEAR', 'MEM_COPY', 'MEM_SWAP', 'PRINT_COMMA', 'PRINT_PACKED', 'PRINT_ZONE', 'STR_SETRANGE', 'NUM_STYLE', 'PACE_PASS', 'INPUT_TEXT_FIELD',
    'PRINT_STR', 'READ_CHECK', 'RESUME', 'RND_RANGE', 'STR_ASC', 'STR_CAT', 'STR_CHR', 'STR_CMP', 'STR_DEC',
    'STR_FILL', 'STR_FROM_C', 'STR_GET', 'STR_HEX', 'STR_INIT', 'STR_INSTR', 'STR_LEN', 'STR_MIDSET',
    'STR_PRINT', 'STR_SUB', 'TRAP_SET', 'XLAT',
    'TRACE', 'NUM_PICTURE', 'NUM_PICTURE_E', 'KEYQ_GET', 'KEYQ_SET', 'KEYQ_TAKE',
    # the floats (msfloat.s under commodore_fp.s)
    'ATN', 'COS', 'EXP', 'FLOAT_ABS', 'FLOAT_ADD', 'FLOAT_COMPARE', 'FLOAT_COPY', 'FLOAT_DIV',
    'FLOAT_INT', 'FLOAT_MUL', 'FLOAT_NEXT', 'FLOAT_POW', 'FLOAT_PRINT_STR', 'FLOAT_SGN', 'FLOAT_SUB',
    'FLOAT_TO_INT', 'FLOAT_TO_INT_SAFE', 'FLOAT_TO_INT_WRAP', 'FLOAT_TO_STR', 'FLOAT_TO_UINT16',
    'INPUT_FLOAT_FIELD', 'INT_TO_FLOAT_SAFE', 'LOG', 'RND_FLOAT', 'SIN', 'SQR', 'TAN', 'VAL', 'VAL_RULES',
    # the clock (its jiffy port; TI$ the bench's own code)
    'GET_TIMEOUT', 'TIME_WAIT', 'TI_GET', 'TI_STR', 'TI_STR_SET', 'TI_WORD'})
BENCH_STUBBED = frozenset({'REC_GET', 'REC_PUT', 'REC_LOF', 'FILE_EOF'})   # (a disk file's: none here)
for _n in NATIVES:
    if _n['name'] in BENCH:
        _n['machines'] += ('bench',)
    elif _n['name'] in BENCH_STUBBED:
        _n['stubbed'] += ('bench',)
for _i in INSTRUCTIONS:                     # (an instruction runs there when its natives do)
    if _i['status'] == 'implemented' and _i['machines'] == ALL and set(_i['natives']) <= BENCH:
        _i['machines'] += ('bench',)
    elif _i['status'] == 'implemented' and _i['machines'] == CBM:
        _i['stubbed'] += ('bench',)          # (a Commodore's raw OPEN, its INPUT: the bench lacks the device)


# -- the portable text code (plan B, 4.1) -----------------------------------------
# What a string's bytes mean in an L1 object: the object names what it means and
# each machine supplies its own code (the design record).
# The linker translates literals; a front end maps constant codes (CHR$(147));
# a computed code is translated at run time, or the program is declared
# machine-specific.
#
#   32-126   ASCII, itself (TEXT_PRINTABLE gives each machine's exceptions)
#   named    controls at PETSCII's own values (0-31, 128-159), glyphs at PETSCII's
#            upper-set graphics values (160-223), and those PETSCII lacks at
#            224 and up, where PETSCII has only duplicates (TEXT_NAMED)
#   unnamed  a value with no name means the listing's machine's own code
#            (the object declares that machine): a load on the same character
#            set passes it through, any other falls back
#
# Names are the listings' brace names, as type-in listings printed them
# ({CLR}, {RVS}, {SHIFT-S}, {CBM-P}); `aliases` are other spellings in use,
# VICE's petcat's among them. A machine's code None: it has no equivalent --
# the linker uses `fallback` (another name or character, or nothing) and
# reports it.
#
# The Commodore case set. Letters depend on it: in the upper/graphics set
# (the default) PETSCII 65-90 are capitals, 193-218 the SHIFT graphics; in
# the lower/upper set (after SWLC) 65-90 are lower case, 193-218 capitals,
# and the SHIFT graphics are gone. So an object declares its case set (the
# front end sees SWLC/SWUC, or the POKE that switches it), and letters
# translate by it: capitals to 65-90 (upper set) or 193-218 (lower set),
# lower case to 65-90 (lower set) or, in the upper set, to capitals. A
# program that switches back and forth has its literals checked one by one,
# or is declared machine-specific.

def text(code, name, kind, *, aliases=(), petscii=None, atari=None, fallback=None, about='', notes=''):
    """One named code. kind: 'control' or 'glyph'. petscii: the code on the
    Commodores (upper set); atari: the ATASCII code, a sequence of codes (a
    glyph that needs ESC before it), 'reverse on'/'reverse off' for the
    Atari's high-bit inverse, or None."""
    return dict(code=code, name=name, kind=kind, aliases=tuple(aliases), petscii=petscii, atari=atari,
                fallback=fallback, about=about, notes=notes)


# ASCII 32-126 is itself on every machine, but for these.
TEXT_PRINTABLE = {
    'commodore': {92: ('/', 'no backslash: the nearest'), 94: (94, 'the up arrow, where ASCII has ^'), 95: (95, 'the left arrow, where ASCII has _'),
                  96: ("'", 'no backquote'), 123: ('(', 'no brace'), 124: (221, 'SHIFT--, the vertical line'),
                  125: (')', 'no brace'), 126: ('-', 'no tilde')},
    'atari': {96: ("'", 'ATASCII 96 is the diamond'), 123: ('(', 'ATASCII 123 is the spade'),
              125: (')', 'ATASCII 125 clears the screen'), 126: ('-', 'ATASCII 126 is the backspace')},
}

TEXT_NAMED = [
    # controls, at PETSCII's values
    text(0, 'NUL', 'control', aliases=('NULL',), petscii=0, about='the zero byte: nothing printed; a value programs use as data',
         notes="A PC's byte 0 (plan B 2c.2). The Atari's 0 is the heart: no equivalent"),
    text(3, 'STOP', 'control', aliases=('RUN/STOP',), petscii=3, about='RUN/STOP: a key GET reads'),
    text(5, 'WHT', 'control', aliases=('WHITE', 'WHI'), petscii=5, about='text color white'),
    text(227, 'BELL', 'control', aliases=('BEL',), atari=253, about="the Atari's bell; nothing on the Commodores"),
    text(8, 'DISH', 'control', aliases=('DISABLE SHIFT',), petscii=8, about='lock the case set (SHIFT+C= ignored)'),
    text(9, 'ENSH', 'control', aliases=('ENABLE SHIFT',), petscii=9, about='unlock the case set'),
    text(13, 'RETURN', 'control', aliases=('RET', 'CR'), petscii=13, atari=155, about='the newline'),
    text(14, 'SWLC', 'control', aliases=('LOWER', 'LOWERCASE'), petscii=14,
         about='the lower/upper case set (the Atari has both cases: nothing to do)'),
    text(228, 'TAB', 'control', atari=127, about="the Atari's tab; nothing on the Commodores"),
    text(17, 'DOWN', 'control', aliases=('DWN', 'CRSR DN', 'CD'), petscii=17, atari=29, about='cursor down'),
    text(18, 'RVS', 'control', aliases=('RVON', 'REV', 'RVS ON'), petscii=18, atari='reverse on',
         about='reverse video on (the Atari: the high bit of what follows)'),
    text(19, 'HOME', 'control', aliases=('HOM',), petscii=19, about='the cursor to the top left',
         notes='The Atari has no home code: its runtime moves the cursor itself (POSITION 0,0).'),
    text(20, 'DEL', 'control', aliases=('DELETE', 'INST/DEL'), petscii=20, atari=126, about='delete the character to the left'),
    text(229, 'DELETE LINE', 'control', atari=156, about="the Atari's; nothing on the Commodores"),
    text(230, 'INSERT LINE', 'control', atari=157, about="the Atari's; nothing on the Commodores"),
    text(231, 'ESC', 'control', aliases=('ESCAPE',), atari=27,
         about="the Atari's escape: the control after it prints as its glyph; nothing on the Commodores"),
    text(28, 'RED', 'control', petscii=28, about='text color red'),
    text(29, 'RIGHT', 'control', aliases=('RGHT', 'RT', 'CRSR RT'), petscii=29, atari=31, about='cursor right'),
    text(30, 'GRN', 'control', aliases=('GREEN',), petscii=30, about='text color green'),
    text(31, 'BLU', 'control', aliases=('BLUE',), petscii=31, about='text color blue'),
    text(129, 'ORANGE', 'control', aliases=('ORNG', 'ORG'), petscii=129, about='text color orange'),
    text(133, 'F1', 'control', petscii=133, about='function key 1 (as GET reads it)'),
    text(134, 'F3', 'control', petscii=134, about='function key 3'),
    text(135, 'F5', 'control', petscii=135, about='function key 5'),
    text(136, 'F7', 'control', petscii=136, about='function key 7'),
    text(137, 'F2', 'control', petscii=137, about='function key 2'),
    text(138, 'F4', 'control', petscii=138, about='function key 4'),
    text(139, 'F6', 'control', petscii=139, about='function key 6'),
    text(140, 'F8', 'control', petscii=140, about='function key 8'),
    text(141, 'SHIFT-RETURN', 'control', aliases=('SRET',), petscii=141, atari=155,
         about='a new line without entering it'),
    text(142, 'SWUC', 'control', aliases=('UPPER', 'UPPERCASE'), petscii=142, about='the upper/graphics case set'),
    text(144, 'BLK', 'control', aliases=('BLACK',), petscii=144, about='text color black'),
    text(145, 'UP', 'control', aliases=('CRSR UP', 'CU'), petscii=145, atari=28, about='cursor up'),
    text(146, 'OFF', 'control', aliases=('RVOF', 'RVS OFF'), petscii=146, atari='reverse off', about='reverse video off'),
    text(147, 'CLR', 'control', aliases=('CLEAR', 'SC', 'CLS'), petscii=147, atari=125, about='clear the screen, the cursor home'),
    text(148, 'INST', 'control', aliases=('INS', 'INSERT'), petscii=148, atari=255, about='insert a space at the cursor'),
    text(149, 'BROWN', 'control', aliases=('BRN',), petscii=149, about='text color brown'),
    text(150, 'LIGHT RED', 'control', aliases=('LRED', 'LT RED'), petscii=150, about='text color light red'),
    text(151, 'GRAY 1', 'control', aliases=('GRY1', 'DARK GRAY'), petscii=151, about='text color dark gray'),
    text(152, 'GRAY 2', 'control', aliases=('GRY2', 'GRAY'), petscii=152, about='text color gray'),
    text(153, 'LIGHT GREEN', 'control', aliases=('LGRN', 'LT GREEN'), petscii=153, about='text color light green'),
    text(154, 'LIGHT BLUE', 'control', aliases=('LBLU', 'LT BLUE'), petscii=154, about='text color light blue'),
    text(155, 'GRAY 3', 'control', aliases=('GRY3', 'LIGHT GRAY'), petscii=155, about='text color light gray'),
    text(156, 'PUR', 'control', aliases=('PURPLE',), petscii=156, about='text color purple'),
    text(157, 'LEFT', 'control', aliases=('LFT', 'CRSR LF', 'CL'), petscii=157, atari=30, about='cursor left'),
    text(158, 'YEL', 'control', aliases=('YELLOW',), petscii=158, about='text color yellow'),
    text(159, 'CYN', 'control', aliases=('CYAN',), petscii=159, about='text color cyan'),
    # glyphs: PETSCII's upper-set graphics, by the keys that type them. Each one's
    # character and its ATASCII equivalent are from Wikipedia's PETSCII and ATASCII
    # tables (docs/), by Unicode: an exact match, or one of three labelled nearest.
    # No Atari code: no equivalent -- the linker falls back and reports
    text(160, 'SHIFT-SPACE', 'glyph', petscii=160, fallback=' ', about='no-break space (U+00A0)'),
    text(161, 'CBM-K', 'glyph', petscii=161, atari=25, about='left half block (U+258C)'),
    text(162, 'CBM-I', 'glyph', petscii=162, atari=21, about='lower half block (U+2584)'),
    text(163, 'CBM-T', 'glyph', petscii=163, about='upper one eighth block (U+2594)'),
    text(164, 'CBM-@', 'glyph', petscii=164, about='lower one eighth block (U+2581)'),
    text(165, 'CBM-G', 'glyph', petscii=165, about='left one eighth block (U+258F)'),
    text(166, 'CBM-+', 'glyph', petscii=166, about='medium shade (U+2592)'),
    text(167, 'CBM-M', 'glyph', petscii=167, about='right one eighth block (U+2595)'),
    text(168, 'CBM-POUND', 'glyph', aliases=('CBM-£',), petscii=168, about='lower half medium shade (U+1FB8F)'),
    text(169, 'SHIFT-POUND', 'glyph', aliases=('SHIFT-£',), petscii=169, about='black upper left triangle (U+25E4)'),
    text(170, 'CBM-N', 'glyph', petscii=170, atari=2, about='right one quarter block (U+1FB87)'),
    text(171, 'CBM-Q', 'glyph', petscii=171, atari=1, about='box drawings light vertical and right (U+251C)'),
    text(172, 'CBM-D', 'glyph', petscii=172, atari=9, about='quadrant lower right (U+2597)'),
    text(173, 'CBM-Z', 'glyph', petscii=173, atari=26, about='box drawings light up and right (U+2514)'),
    text(174, 'CBM-S', 'glyph', petscii=174, atari=5, about='box drawings light down and left (U+2510)'),
    text(175, 'CBM-P', 'glyph', petscii=175, atari=14, about='lower one quarter block (U+2582)'),
    text(176, 'CBM-A', 'glyph', petscii=176, atari=17, about='box drawings light down and right (U+250C)'),
    text(177, 'CBM-E', 'glyph', petscii=177, atari=24, about='box drawings light up and horizontal (U+2534)'),
    text(178, 'CBM-R', 'glyph', petscii=178, atari=23, about='box drawings light down and horizontal (U+252C)'),
    text(179, 'CBM-W', 'glyph', petscii=179, atari=4, about='box drawings light vertical and left (U+2524)'),
    text(180, 'CBM-H', 'glyph', petscii=180, atari=22, about='left one quarter block (U+258E)'),
    text(181, 'CBM-J', 'glyph', petscii=181, about='left three eighths block (U+258D)'),
    text(182, 'CBM-L', 'glyph', petscii=182, about='right three eighths block (U+1FB88)'),
    text(183, 'CBM-Y', 'glyph', petscii=183, atari=13, about='upper one quarter block (U+1FB82)'),
    text(184, 'CBM-U', 'glyph', petscii=184, about='upper three eighths block (U+1FB83)'),
    text(185, 'CBM-O', 'glyph', petscii=185, about='lower three eighths block (U+2583)'),
    text(186, 'SHIFT-@', 'glyph', petscii=186, about='right and lower one eighth block (U+1FB7F)'),
    text(187, 'CBM-F', 'glyph', petscii=187, atari=15, about='quadrant lower left (U+2596)'),
    text(188, 'CBM-C', 'glyph', petscii=188, atari=11, about='quadrant upper right (U+259D)'),
    text(189, 'CBM-X', 'glyph', petscii=189, atari=3, about='box drawings light up and left (U+2518)'),
    text(190, 'CBM-V', 'glyph', petscii=190, atari=12, about='quadrant upper left (U+2598)'),
    text(191, 'CBM-B', 'glyph', petscii=191, about='quadrant upper left and lower right (U+259A)'),
    text(192, 'SHIFT-*', 'glyph', petscii=192, atari=18, about='box drawings light horizontal (U+2500)'),
    text(193, 'SHIFT-A', 'glyph', petscii=193, atari=123, about='black spade suit (U+2660)'),
    text(194, 'SHIFT-B', 'glyph', petscii=194, atari=124, about='vertical one eighth block-4 (U+1FB72)', notes='the nearest: ATASCII 124, the vertical bar'),
    text(195, 'SHIFT-C', 'glyph', petscii=195, atari=18, about='horizontal one eighth block-4 (U+1FB78)', notes='the nearest: ATASCII 18, the horizontal line'),
    text(196, 'SHIFT-D', 'glyph', petscii=196, about='horizontal one eighth block-3 (U+1FB77)'),
    text(197, 'SHIFT-E', 'glyph', petscii=197, about='horizontal one eighth block-2 (U+1FB76)'),
    text(198, 'SHIFT-F', 'glyph', petscii=198, about='horizontal one eighth block-6 (U+1FB7A)'),
    text(199, 'SHIFT-G', 'glyph', petscii=199, about='vertical one eighth block-3 (U+1FB71)'),
    text(200, 'SHIFT-H', 'glyph', petscii=200, about='vertical one eighth block-6 (U+1FB74)'),
    text(201, 'SHIFT-I', 'glyph', petscii=201, about='box drawings light arc down and left (U+256E)'),
    text(202, 'SHIFT-J', 'glyph', petscii=202, about='box drawings light arc up and right (U+2570)'),
    text(203, 'SHIFT-K', 'glyph', petscii=203, about='box drawings light arc up and left (U+256F)'),
    text(204, 'SHIFT-L', 'glyph', petscii=204, about='left and lower one eighth block (U+1FB7C)'),
    text(205, 'SHIFT-M', 'glyph', petscii=205, atari=7, about='box drawings light diagonal upper left to lower right (U+2572)'),
    text(206, 'SHIFT-N', 'glyph', petscii=206, atari=6, about='box drawings light diagonal upper right to lower left (U+2571)'),
    text(207, 'SHIFT-O', 'glyph', petscii=207, about='left and upper one eighth block (U+1FB7D)'),
    text(208, 'SHIFT-P', 'glyph', petscii=208, about='right and upper one eighth block (U+1FB7E)'),
    text(209, 'SHIFT-Q', 'glyph', aliases=('SHF-Q',), petscii=209, atari=20, about='bullet (U+2022)'),
    text(210, 'SHIFT-R', 'glyph', petscii=210, about='horizontal one eighth block-7 (U+1FB7B)'),
    text(211, 'SHIFT-S', 'glyph', aliases=('SHF-S',), petscii=211, atari=0, about='black heart suit (U+2665)'),
    text(212, 'SHIFT-T', 'glyph', petscii=212, about='vertical one eighth block-2 (U+1FB70)'),
    text(213, 'SHIFT-U', 'glyph', petscii=213, about='box drawings light arc down and right (U+256D)'),
    text(214, 'SHIFT-V', 'glyph', petscii=214, about='box drawings light diagonal cross (U+2573)'),
    text(215, 'SHIFT-W', 'glyph', petscii=215, fallback='O', about='white circle (U+25CB)'),
    text(216, 'SHIFT-X', 'glyph', petscii=216, atari=16, about='black club suit (U+2663)'),
    text(217, 'SHIFT-Y', 'glyph', petscii=217, about='vertical one eighth block-7 (U+1FB75)'),
    text(218, 'SHIFT-Z', 'glyph', petscii=218, atari=96, about='black diamond suit (U+2666)'),
    text(219, 'SHIFT-+', 'glyph', petscii=219, atari=19, about='box drawings light vertical and horizontal (U+253C)'),
    text(220, 'CBM--', 'glyph', petscii=220, about='left half medium shade (U+1FB8C)'),
    text(221, 'SHIFT--', 'glyph', petscii=221, atari=124, about='box drawings light vertical (U+2502)', notes='the nearest: ATASCII 124, the vertical bar'),
    text(222, 'PI', 'glyph', aliases=('SHIFT-^', 'SHIFT-UP ARROW', 'π'), petscii=222, fallback='P', about='greek small letter pi (U+03C0)'),
    text(223, 'CBM-*', 'glyph', petscii=223, about='black upper right triangle (U+25E5)'),
    # the PETSCII characters ASCII's \ ^ _ displace, in free codes
    text(224, 'POUND', 'glyph', aliases=('£',), petscii=92, fallback='L', about='pound sign (U+00A3)'),
    text(225, 'UP ARROW', 'glyph', aliases=('↑',), petscii=94, atari=(27, 28), fallback='^', about='upwards arrow (U+2191)', notes='ATASCII 28 is a cursor control: the glyph only behind ESC'),
    text(226, 'LEFT ARROW', 'glyph', aliases=('←', 'BACK ARROW'), petscii=95, atari=(27, 30), fallback='_', about='leftwards arrow (U+2190)', notes='ATASCII 30 is a cursor control: the glyph only behind ESC'),
    text(232, 'LOWER RIGHT TRIANGLE', 'glyph', aliases=('◢',), atari=8, fallback=' ',
         about='black lower right triangle (U+25E2)', notes='PETSCII has only the upper triangles'),
    text(233, 'LOWER LEFT TRIANGLE', 'glyph', aliases=('◣',), atari=10, fallback=' ',
         about='black lower left triangle (U+25E3)', notes='PETSCII has only the upper triangles'),
]


# -- encodings (plan B step 2c, rules 1-4: the design record) -----
# A character is (declared encoding, code), never "the byte read as ASCII". The
# L1 text code above names what machines share; anything else travels as a run
# in its listing's own encoding, its text mark's type/format byte saying which:
# $51-$54 name one of the first four below, $5F (TEXT_SOURCE_FORMAT) "the
# object's declared source encoding", whose name is the object's `source`.
# Adding an encoding is a row here, never a new format byte.
#
#   codec        Python's codec for its characters' Unicode identities (None:
#                the L1 tables above give them, PETSCII's and ATASCII's)
#   multibyte    a character can take more than one byte (a conversion keeps
#                the source's byte positions: rule 4)
#   front_ends   the front ends that write it today (none: declared data only)

TEXT_SOURCE_FORMAT = 0x5F


def encoding(name, family, *, codec=None, fmt=None, multibyte=False, front_ends=(), cells=False, about=''):
    """cells: a screen-code set, what a screen's cells hold (a SCREEN_VALUE or SCREEN_CALL value mark's
    type), not printed text."""
    return dict(name=name, family=family, codec=codec, format=fmt, multibyte=multibyte,
                front_ends=tuple(front_ends), cells=cells, about=about)


ENCODINGS = [
    encoding('petscii', 'commodore', fmt=0x51, front_ends=('basic',),
             about="the Commodores' PETSCII, the upper/graphics case set"),
    encoding('petscii-lower', 'commodore', fmt=0x52, front_ends=('qb',),
             about="the Commodores' PETSCII, the lower/upper case set"),
    encoding('atascii', 'atari', fmt=0x53, front_ends=('atari',), about="the Atari's ATASCII"),
    encoding('cbm-screen', 'commodore', fmt=0x55, cells=True,
             about="the Commodores' screen codes, the upper/graphics case set: what screen memory holds "
                   "(the VIC-20's, the C64's and the Plus/4's alike, measured); 128-255 reversed"),
    encoding('cbm-screen-lower', 'commodore', fmt=0x56, cells=True,
             about="the Commodores' screen codes, the lower/upper case set; 128-255 reversed"),
    encoding('atari-internal', 'atari', fmt=0x57, cells=True,
             about="the Atari's internal codes: what screen memory holds (measured on its OS); "
                   "128-255 inverse"),
    encoding('ascii', 'ascii', codec='ascii', fmt=0x54, about='7-bit ASCII'),
    encoding('cp437', 'pc', codec='cp437', about="the IBM PC's own code page (the US)"),
    encoding('cp850', 'pc', codec='cp850', about='the PC code page for Western Europe'),
    encoding('cp932', 'pc', codec='cp932', multibyte=True,
             about="Japanese PCs' Shift-JIS: kanji in two bytes, half-width katakana in one"),
]
