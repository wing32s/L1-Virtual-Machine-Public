# SPDX-License-Identifier: Apache-2.0
"""A reference L1 interpreter, written from the L1 book (docs/L1_Book) and the
contract file alone -- never from an interpreter's source -- to find where the
specification is ambiguous or silent (the design record,
4.4). It runs on Python's own numbers and memory: a 64K bytearray, floats in
six-byte cells (an IEEE binary64 with its two low bytes dropped, this
"machine's" float format), a string heap that never needs to move.

    python conformance/reference/l1ref.py OBJECT.l1      run it; print what it prints

Its screen, keyboard, disk and printer are files (l1devices.py: plan B step 6,
decision 5).

What it implements is IMPLEMENTS (instructions, by contract name) and NATIVES;
the toolchain runs it as the machine 'reference' on the fixtures claimed
for every machine whose coverage it implements.

It runs objects as written, unlinked, so it does a link's one job that changes
values: the value marks (docs/l1_file_spec.md 4.1). It is a machine of its own
numbering and palette, the portable ones: L1's error numbers and VGA's colors.
"""
import math
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'docs', 'technical_specs'))
import l1_contract as C  # noqa: E402
import l1_charsets as CS  # noqa: E402
import l1devices as D  # noqa: E402
import l1_palettes as P  # noqa: E402
import l1_pitches as P2  # noqa: E402
import picture  # noqa: E402

BASE = 0x1000                  # where the image goes
STACK_TOP = 0xE000             # the value stack, down from here (book 1.3: the runtime's choice)
NATIVE_AREA = 0xF000           # native k is bound to NATIVE_AREA + 2k (book 6.2: the linker's choice)

RECORD = {}
for _r in C.INSTRUCTIONS:
    for _b in range(_r['first'], _r['last'] + 1):
        RECORD[_b] = _r
ORDINALS = [n['name'] for n in C.NATIVES]
NUMBERING, PALETTE = 'l1', 'vga'          # this machine's (the value marks map to them)
ERROR_RAISE, ERROR_COMPARE, COLOR_VALUE, COLOR_CALL, CHIP_WRITE, CHIP_READ, CHIP_LIBRARY = 0, 1, 2, 3, 4, 5, 6
NUMBERINGS = {0x90: 'l1', 0x91: 'commodore', 0x92: 'quickbasic', 0x93: 'atari'}   # (type_spec.md, family 9)
PALETTES = {0xA0: 'vga', 0xA1: 'vic2', 0xA2: 'vic', 0xA3: 'ted', 0xA4: 'gtia'}     # (family A)
SCREEN_VALUE, SCREEN_CALL = 7, 8
CHIP_START = 9                   # (a chip library's start: run as it is, as a call; the file spec 4.1)
CHIP_END = 10                    # (a chip library's end, where the program ends: the same)
SCREENS = {0x55: 'cbm-screen', 0x56: 'cbm-screen-lower', 0x57: 'atari-internal'}   # (family 5: a screen set)
SCREEN_FAMILY = 'commodore'               # this machine's cells: the Commodores' screen codes, in its case set


def screen_code(v, source, lower, back=False):
    """A screen code in `source`'s set as this machine's cell code (back: the reverse)."""
    target = CS.screen_target(source, SCREEN_FAMILY, lower)
    if source == target:
        return v
    forward = _SCREEN_TABLES.get((source, target))
    if forward is None:
        forward = _SCREEN_TABLES[source, target] = CS.screen_table(source, target)[0]
    return forward.index(v) if back else forward[v]


_SCREEN_TABLES = {}
DAY = 24 * 60 * 60 * 60                   # the clock's wrap: 24 hours of sixtieths


class L1Error(Exception):
    def __init__(self, name):
        self.name = name


class Halt(Exception):
    pass


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def pack_float(x):
    return struct.pack('<d', float(x))[2:]


def unpack_float(b):
    return struct.unpack('<d', b'\0\0' + bytes(b))[0]


def load(data):
    """The container (docs/l1_file_spec.md), read field by field."""
    if data[:4] != b'L1OB' or data[4] not in (4, 5, 6, 7):
        raise ValueError('not an L1 object, version 4 to 7')
    (_v, _flags, image_len, code_len, var_offset, var_size, n_reloc, n_native, n_natives, n_features,
     n_short, low_data, pack, _memtop, n_floats) = struct.unpack_from('<BBHHHHHHBBBHHBH', data, 4)
    p = 28
    natives = [ORDINALS[b] for b in data[p:p + n_natives]]
    p += n_natives
    for _ in range(n_features):
        p += 1 + data[p]
    p += 1 + data[p]                                  # machine-specific names
    relocs = [struct.unpack_from('<HB', data, p + 3 * k) for k in range(n_reloc)]
    p += 3 * n_reloc
    calls = [struct.unpack_from('<HB', data, p + 3 * k) for k in range(n_native)]
    p += 3 * n_native
    shorts = [ORDINALS[b] for b in data[p:p + n_short]]
    p += n_short
    floats = struct.unpack_from(f'<{n_floats}d', data, p)
    p += 8 * n_floats
    lower_case = False
    if data[4] >= 5:                                  # version 5's metadata: text, size hints, linked-for
        p += 1 + data[p]                              # source charset, then the case set it prints in
        lower_case = bool(data[p])
        p += 1
        n_marks = struct.unpack_from('<H', data, p)[0]
        p += 2 + 6 * n_marks
        n_hints = struct.unpack_from('<H', data, p + 1)[0]
        p += 3 + 3 * n_hints                          # float format, hint count, hints
        p += 1 + data[p]                              # linked-for machine
    marks = []
    if data[4] >= 6:                                  # version 6's value marks: offset, kind, type/format
        n_marks = struct.unpack_from('<H', data, p)[0]
        marks = [struct.unpack_from('<HBB', data, p + 2 + 4 * k) for k in range(n_marks)]
        p += 2 + 4 * n_marks
    home = None
    if data[4] >= 7:                                  # version 7's home: a reference has none of its own,
        home = data[p + 1:p + 1 + data[p]].decode('ascii') or None   # but INPUT is its home's editor's
        p += 1 + data[p]
    image = bytearray(data[p:p + image_len])
    return dict(image=image, code_len=code_len, var_offset=var_offset, var_size=var_size, relocs=relocs,
                calls=calls, shorts=shorts, floats=floats, low_data=low_data, natives=natives, marks=marks,
                pack=None if pack == 0xFFFF else pack, lower_case=lower_case, home=home)


class Machine:
    def __init__(self, obj, lines=(), keys='', files=None):
        self.m = bytearray(0x10000)
        img = obj['image']
        for off, kind in obj['relocs']:               # book 1.4: each relocated word += the base
            if kind == 0:
                v = (img[off] << 8 | img[off + 1]) + BASE
                img[off], img[off + 1] = (v >> 8) & 0xFF, v & 0xFF
            else:
                v = (img[off] | img[off + 1] << 8) + BASE
                img[off], img[off + 1] = v & 0xFF, (v >> 8) & 0xFF
        for off, ordinal in obj['calls']:             # book 6.2: the native's address over the operand
            a = NATIVE_AREA + 2 * ordinal
            img[off], img[off + 1] = a >> 8, a & 0xFF
        for k, v in enumerate(obj['floats']):         # book 5.3: each constant cell from its binary64
            at = obj['code_len'] + 6 * k
            img[at:at + 6] = pack_float(v)
        self.m[BASE:BASE + len(img)] = img
        self.code_end = BASE + obj['code_len']
        self.slot_table = BASE + obj['code_len'] + obj['low_data']
        self.shorts = obj['shorts']
        self.pc, self.sp, self.fp, self.line = BASE, STACK_TOP, 0, 0
        self.out = []
        self.facc = 0.0
        self.heap = None
        self.trap = 0
        self.in_trap = False
        self.err = (0xFFFF, 0xFFFF)                    # (no error yet: ER -1, EL 65535, as BASIC 7.0's)
        self.stmt = (BASE, STACK_TOP)                 # where the current statement started (book 7.3)
        self.trace = False                            # (TRACE: a statement trace)
        self.err_at = None
        self.dim_top = 0xE800                         # run-time arrays (DIM_ALLOC): above the stack
        self.clock = 0
        self.colors = {}                              # COLOR_SET's and GFX_COLORS' (no screen: kept)
        self.sound = Sound()                          # the SND_* natives' channels (no output: kept)
        self.pots = {}                                # CP_GETPOT's: (port, pot) -> 0-255, 255 unplugged
        self.lines = {}                               # CP_GETLINES's: port -> its lines, 1 closed (none: 0)
        self.elapsed = 0                              # sixtieths since the start (the clock may be set)
        self.marks = {BASE + off: (kind, fmt) for off, kind, fmt in obj.get('marks', ())}
        # INPUT edits a line as the program's editor does (the contract's HOMES 'editor'; an input field
        # for a program with no home: the design record)
        home = obj.get('home')
        editor = C.HOMES.get(home, {}).get('editor') if home else 'field'
        self.dev = D.Devices(lines, keys, files, editor=editor or 'cbm40')
        self.dev.screen.linked_lower = obj.get('lower_case', False)   # (the case its text was made for)
        # a home's screen (the contract's HOMES 'screen'): the program runs in it, the text window from
        # the start at the top-left corner, as every machine's link sets it off home
        # (the design record). The reference is no home's machine.
        screen = C.HOMES.get(home, {}).get('screen') if home else None
        if screen:
            self.dev.screen.window(0, 0, screen[0] - 1, screen[1] - 1)
        self.heap_start = self.roots = None
        self.gosubs = 0                                # (GOSUB frames on the stack: GRET's check, book 3.6)
        self.rng = __import__('random').Random(1)      # (its own sequence; a negative argument reseeds it)
        self.pack = None if obj.get('pack') is None else self.code_end + obj['pack']   # (the PRINT pair table)

    # -- memory and the stack ------------------------------------------------
    def word(self, a):
        return self.m[a & 0xFFFF] | self.m[(a + 1) & 0xFFFF] << 8

    def put(self, a, v):
        self.m[a & 0xFFFF], self.m[(a + 1) & 0xFFFF] = v & 0xFF, (v >> 8) & 0xFF

    def push(self, v):
        self.sp -= 2
        self.put(self.sp, v)

    def pop(self):
        v = self.word(self.sp)
        self.sp += 2
        return v

    def fetch(self):
        b = self.m[self.pc]
        self.pc += 1
        return b

    def fetch_word(self):                             # big-endian operand (book 1.5)
        return self.fetch() << 8 | self.fetch()

    def fget(self, a):
        return unpack_float(self.m[a:a + 6])

    def fset(self, a, x):
        if math.isinf(x) or math.isnan(x) or abs(x) > 1.7e38:
            raise L1Error('OVERFLOW')
        self.m[a:a + 6] = pack_float(x)

    # -- output ----------------------------------------------------------------
    def write(self, code):
        """A byte to the current output channel (book 8.2): the screen, a file or the printer."""
        if self.dev.out == D.SCREEN or self.dev.out not in self.dev.handles:
            self.out.append(chr(10) if code == 13 else chr(code))     # (13: this machine's newline)
        self.dev.write(code)

    @property
    def column(self):
        return self.dev.column()

    def text(self, s):
        for ch in s:
            self.write(ord(ch))

    def number_text(self, v):
        return (' ' if v >= 0 else '-') + str(abs(v))

    # -- running ---------------------------------------------------------------
    def run(self, budget=5_000_000):
        while budget:
            budget -= 1
            try:
                self.step()
            except Halt:
                return 'halted'
            except D.Waiting:
                return 'waiting for input'
            except L1Error as e:
                if self.trap and not self.in_trap:
                    self.err = (C.ERRORS[e.name]['l1'], self.line)
                    self.err_at = self.stmt
                    self.sp = self.stmt[1]
                    self.in_trap = True
                    self.pc = self.trap
                    continue
                self.dev.out, self.dev.inp = D.SCREEN, D.KEYBOARD       # (a report goes to the screen)
                if self.column:
                    self.write(13)
                self.text(f"?{MESSAGES[e.name]} ERROR IN {self.line}")
                self.write(13)
                return 'error'
        return 'budget exhausted'

    def step(self):
        at = self.pc
        self.execute()
        if at in self.marks:
            self.value_mark(at, *self.marks[at])

    def value_mark(self, at, kind, fmt):
        """The marked instruction's value, on top of the stack, as this
        machine's (file spec 4.1): what a link for it would have written. A
        chip mark is a home's: the reference is no machine's home, so its call
        runs as it is, into the chip's library; the libraries' mark is where
        a link at their home would cut them off, nothing to run."""
        if kind in (CHIP_WRITE, CHIP_READ, CHIP_LIBRARY, CHIP_START, CHIP_END):
            return
        op = RECORD[self.m[at]]['name']
        v = self.pop()
        if kind in (ERROR_RAISE, ERROR_COMPARE) and op.startswith('LIC'):
            v = C.map_error(v, NUMBERINGS[fmt], 'l1' if kind == ERROR_RAISE else NUMBERING)[0]
        elif kind == COLOR_VALUE and op.startswith('LIC'):
            v = P.nearest(PALETTES[fmt], v, PALETTE)
        elif kind == COLOR_CALL and op.startswith('CALL'):
            v = P.nearest(PALETTES[fmt], v & 0xFF, PALETTE)
        elif kind in (SCREEN_VALUE, SCREEN_CALL) and fmt in SCREENS and op.startswith(
                'LIC' if kind == SCREEN_VALUE else 'CALL'):
            target = self.m[at + 1] << 8 | self.m[at + 2]          # (a CALL's operand: big-endian)
            back = kind == SCREEN_CALL and ORDINALS[(target - NATIVE_AREA) // 2] == 'SCREEN_FROM_NATIVE'
            v = screen_code(v & 0xFF, SCREENS[fmt], self.dev.screen.linked_lower, back)
        else:
            raise ValueError(f'a value mark at {at - BASE:#x} on {op}')
        self.push(v)

    def execute(self):
        at = self.pc
        b = self.fetch()
        r = RECORD[b]
        if r['status'] != 'implemented' or r['name'] not in IMPLEMENTS:
            raise L1Error('SYNTAX')                    # book 2.3
        name = r['name']
        if b <= 0x0F:
            if b == 0x00:
                self.pc = self.fetch_word()
            elif b == 0x01:
                d = self.fetch()
                self.pc += d - 256 if d > 127 else d
            else:
                d = self.fetch() if b == 0x02 else b - 2
                self.line += d
                self.statement(at)
        elif b < 0x40:
            self.native(self.shorts[b - 0x10])
        elif b == 0x40:
            t = self.fetch_word()
            if self.pop():
                self.pc = t
        elif b == 0x41:
            d = self.fetch()
            if self.pop():
                self.pc += d - 256 if d > 127 else d
        elif b == 0x42:
            d = self.fetch()
            self.gosub(self.pc + (d - 256 if d > 127 else d))
        elif b < 0x80:
            self.push(self.code_end + ((b - 0x50) << 8 | self.fetch()))
        elif b < 0xA0:
            self.opr(name)
        elif b < 0xB0:
            self.push(b & 0x0F)
        elif b < 0xB8:
            self.push((b & 7) << 8 | self.fetch())
        elif b == 0xB8:
            self.push(self.fetch_word())
        elif b < 0xC0:
            self.facc_byte(name)
        elif b == 0xC0:
            self.push(self.fetch_word())
        elif b == 0xCF:
            self.push((self.fp + s16(self.fetch_word())) & 0xFFFF)
        elif b == 0xD0:
            t = self.fetch_word()
            if NATIVE_AREA <= t < NATIVE_AREA + 2 * len(ORDINALS):
                self.native(ORDINALS[(t - NATIVE_AREA) // 2])
            else:
                self.push(self.fp)
                self.push(self.pc)
                self.fp = self.sp
                self.pc = t
        elif b < 0xE0:
            k = self.fetch() + (256 if b > 0xD0 else 0)
            self.facc_slot(name.split()[0], self.word(self.slot_table + 2 * k))
        else:
            self.sys(name, at)

    def statement(self, at):
        self.stmt = (at, self.sp)
        if self.trace:                                # (TRON: book 7.3's statement starts)
            self.text(f'[{self.line}]')

    def gosub(self, target):
        self.gosubs += 1
        self.push(self.line)
        self.push(self.pc)
        self.pc = target

    def opr(self, name):
        if name == 'HALT':
            raise Halt
        if name in ('ADD', 'SUB', 'MUL', 'DIV', 'MOD', 'SETE', 'SETLT', 'SETGT'):
            b, a = self.pop(), self.pop()
            sa, sb = s16(a), s16(b)
            if name == 'ADD':
                v = a + b
            elif name == 'SUB':
                v = a - b
            elif name == 'MUL':
                v = a * b
            elif name in ('DIV', 'MOD'):
                if sb == 0:
                    v = 0
                else:
                    q = abs(sa) // abs(sb)
                    v = (-q if (sa < 0) != (sb < 0) else q) if name == 'DIV' else \
                        (-(abs(sa) % abs(sb)) if sa < 0 else abs(sa) % abs(sb))
            elif name == 'SETE':
                v = int(a == b)
            elif name == 'SETLT':
                v = int(sa < sb)
            else:
                v = int(sa > sb)
            self.push(v)
        elif name == 'NOT':
            self.push(int(self.pop() == 0))
        elif name == 'SWAP':
            b, a = self.pop(), self.pop()
            self.push(b)
            self.push(a)
        elif name == 'DUP':
            a = self.pop()
            self.push(a)
            self.push(a)
        elif name == 'RET':
            self.pc = self.pop()
            self.fp = self.pop()
        elif name == 'RAV':
            self.push(self.word(self.pop()))
        elif name == 'STO':
            v, a = self.pop(), self.pop()
            self.put(a, v)
        elif name == 'WRITE':
            self.pop()
            self.write(self.pop() & 0xFF)
        elif name == 'PRINTI':
            self.pop()
            self.text(self.number_text(s16(self.pop())) + ' ')
        elif name == 'GETIN':
            self.push(self.dev.key())
        elif name == 'CLOSE':
            self.push(self.dev.close(self.pop()))
        elif name == 'BPEEK':
            self.push(self.m[self.pop()])
        elif name == 'BPOKE':
            v, a = self.pop(), self.pop()
            self.m[a] = v & 0xFF
        else:
            raise L1Error('SYNTAX')

    def sys(self, name, at):
        if name in ('BAND', 'BOR', 'BXOR'):
            b, a = self.pop(), self.pop()
            self.push(a & b if name == 'BAND' else a | b if name == 'BOR' else a ^ b)
        elif name == 'IBR':
            self.pc = self.pop()
        elif name == 'WPEEK':
            self.push(self.word(self.pop()))
        elif name == 'WPOKE':
            v, a = self.pop(), self.pop()
            self.put(a, v)
        elif name in ('LINE', 'RELINE'):
            self.line = self.fetch_word()
            if name == 'LINE':
                self.statement(at)
        elif name == 'STMT':
            self.statement(at)
        elif name == 'NEXT':
            var, lim, step, target = (self.fetch_word() for _ in range(4))
            v = s16(self.word(var) + self.word(step))
            self.put(var, v)
            st = s16(self.word(step))
            if (st >= 0 and v <= s16(self.word(lim))) or (st < 0 and v >= s16(self.word(lim))):
                self.pc = target
        elif name == 'FNEXT':
            var, lim, step, target = (self.fetch_word() for _ in range(4))
            if self.float_next(var, lim, step):
                self.pc = target
        elif name == 'GOSUB':
            self.gosub(self.fetch_word())
        elif name == 'GRET':
            if not self.gosubs:
                raise L1Error('RETURN_WITHOUT_GOSUB')
            self.gosubs -= 1
            self.pc = self.pop()
            self.line = self.pop()
        elif name == 'ENTER':
            size, s = self.fetch_word(), self.fetch()
            self.push(0)                              # s is 0 until the slots are zeroed (book 3.3)
            floor = 0x9000 if self.heap is None else self.heap + 64
            if self.sp - size < floor and self.heap is not None:
                self.collect()                         # (before reserving: book 3.3, 4.3)
                floor = self.heap + 64
            if self.sp - size < floor:
                raise L1Error('OUT_OF_MEMORY')
            self.sp -= size
            self.m[self.sp:self.sp + size] = bytes(size)
            self.put(self.fp - 2, s)
        elif name == 'LEAVE':
            n = self.fetch()
            self.sp = self.fp
            self.pc = self.pop()
            self.fp = self.pop()
            self.sp += 2 * n
        elif name == 'READST':
            self.push(self.dev.status)
        elif name == 'CHKIN':
            self.dev.inp = self.pop()
        elif name == 'CHKOUT':
            self.dev.out = self.pop()
        elif name == 'CLRCHN':
            self.dev.out, self.dev.inp = D.SCREEN, D.KEYBOARD
        else:
            raise L1Error('SYNTAX')

    # -- the float accumulator (book 5.2) --------------------------------------
    def facc_byte(self, name):
        if name == 'FINT':
            self.push(self.to_int(self.facc, math.trunc))
        elif name == 'FITOF':
            self.facc = float(s16(self.pop()))
        elif name == 'FLDP':
            self.facc = self.fget(self.pop())
        elif name == 'FSTP':
            self.fset(self.pop(), self.facc)

    def facc_slot(self, op, cell):
        x = self.fget(cell) if op != 'FST' else None
        if op == 'FLD':
            self.facc = x
        elif op == 'FST':
            self.fset(cell, self.facc)
        elif op == 'FCMP':
            self.push((self.facc > x) - (self.facc < x))
        else:
            a, b = (x, self.facc) if op in ('FSUBR', 'FDIVR') else (self.facc, x)
            self.facc = self.arith(op.rstrip('R') if op in ('FSUBR', 'FDIVR') else op, a, b)

    def arith(self, op, a, b):
        if op in ('FDIV', 'FLOAT_DIV') and b == 0:
            raise L1Error('DIVISION_BY_ZERO')
        v = {'FADD': a + b, 'FSUB': a - b, 'FMUL': a * b}.get(op) if op in ('FADD', 'FSUB', 'FMUL') else a / b
        if abs(v) > 1.7e38:
            raise L1Error('OVERFLOW')
        return v

    def to_int(self, x, how):
        v = how(x)
        if not -32768 <= v <= 32767:
            raise L1Error('ILLEGAL_QUANTITY')
        return v & 0xFFFF

    def to_int_wrap(self, x):
        """FLOAT_TO_INT_WRAP's rule: rounded down, its low 16 bits; from 2^31
        in size, its sign."""
        if abs(x) >= 2 ** 31:
            return 0xFFFF if x < 0 else 0
        return math.floor(x) & 0xFFFF

    def float_next(self, var, lim, step):
        v = self.fget(var) + self.fget(step)
        self.fset(var, v)
        st, li = self.fget(step), self.fget(lim)
        return not ((st > 0 and v > li) or (st < 0 and v < li) or (st == 0 and v == li))

    # -- strings (book 4) ----------------------------------------------------------
    def string(self, ptr):
        if ptr == 0:
            return b''
        return bytes(self.m[ptr + 1:ptr + 1 + self.m[ptr]])

    def new_string(self, slot, data):
        if len(data) > 255:
            raise L1Error('STRING_TOO_LONG')
        if not data:
            self.put(slot, 0)
            return
        if self.heap + 1 + len(data) >= self.sp - 64:
            self.collect()
            if self.heap + 1 + len(data) >= self.sp - 64:
                raise L1Error('OUT_OF_MEMORY')
        p = self.heap
        self.m[p] = len(data)
        self.m[p + 1:p + 1 + len(data)] = data
        self.heap += 1 + len(data)
        self.put(slot, p)

    def root_slots(self):
        """Every string slot (book 4.2): the root table's -- plain runs, and
        run-time arrays' elements by their descriptors -- and every live
        frame's s slots, along the chain of frames from FP (book 3.3)."""
        slots, r = [], self.roots
        while r is not None:
            address, count = self.word(r), self.word(r + 2)
            if count == 0:
                break
            if count & 0x8000:                         # (a run-time array: its descriptor)
                base, n = self.word(address), self.word(address + 2)
                if base:
                    slots += [base + 2 * k for k in range(n)]
            else:
                slots += [address + 2 * k for k in range(count)]
            r += 4
        fp = self.fp
        while fp:
            slots += [fp - 4 - 2 * k for k in range(self.word(fp - 2))]
            fp = self.word(fp + 2)
        return slots

    def collect(self):
        """Move every reachable heap string together, each root slot after its
        own string; reclaim the rest (book 4.3)."""
        if self.heap_start is None:
            return
        slots = [a for a in self.root_slots() if self.heap_start <= self.word(a) < self.heap]
        moved, top = {}, self.heap_start
        for p in sorted({self.word(a) for a in slots}):
            n = 1 + self.m[p]
            self.m[top:top + n] = bytes(self.m[p:p + n])
            moved[p] = top
            top += n
        for a in slots:
            self.put(a, moved[self.word(a)])
        self.heap = top

    def cbuf(self, a):
        end = self.m.index(0, a)
        return bytes(self.m[a:end])

    def set_cbuf(self, a, data):
        self.m[a:a + len(data) + 1] = data + b'\0'

    # -- natives (book 6, the native reference) --------------------------------------
    def native(self, name):
        fn = NATIVES.get(name)
        if fn is None:
            raise L1Error('SYNTAX')                   # book 6.4: a native it doesn't provide
        fn(self)


def _args(m, n):
    vals = [m.pop() for _ in range(n)]
    return vals[::-1]


def _float_binary(op):
    def f(m):
        a, b, d = _args(m, 3)
        m.fset(d, m.arith(op, m.fget(a), m.fget(b)))
    return f


def _float_unary(fn, domain=None):
    def f(m):
        s, d = _args(m, 2)
        x = m.fget(s)
        if domain and not domain(x):
            raise L1Error('ILLEGAL_QUANTITY')
        m.fset(d, fn(x))
    return f


def _str_sub(m):
    dst, src, a, b, mode = _args(m, 5)
    s = m.string(m.word(src))
    a, b = s16(a), s16(b)
    if mode >= 3:                       # QuickBASIC's RTRIM$, LTRIM$, UCASE$, LCASE$ (its letters: ASCII's)
        r = {3: s.rstrip(b' '), 4: s.lstrip(b' '), 5: s.upper(), 6: s.lower()}[mode]
        m.new_string(dst, r)
        return
    if mode == 2 and a == 0 or a < 0 or a > 255 or b > 255 or b < 0:
        raise L1Error('ILLEGAL_QUANTITY')
    r = s[:a] if mode == 0 else (s[-a:] if a else b'') if mode == 1 else s[a - 1:a - 1 + b]
    m.new_string(dst, r)


def _str_cmp(m):
    a, b = _args(m, 2)
    x, y = m.string(m.word(a)), m.string(m.word(b))
    m.push(((x > y) - (x < y)) & 0xFFFF)


def _str_instr(m):
    a, b, n = _args(m, 3)
    hay, needle = m.string(m.word(a)), m.string(m.word(b))
    k = hay.find(needle, s16(n) - 1) if needle else -1   # (an empty string is found nowhere: 0)
    m.push(k + 1 if k >= 0 else 0)


def _str_midset(m):
    # (mod_str_midset.s: min(l, LEN(src)) characters from p; nothing to copy
    # is never an error; past the target's end, or p = 0, ILLEGAL QUANTITY)
    dst, p, l, src = _args(m, 4)
    s, r = bytearray(m.string(m.word(dst))), m.string(m.word(src))
    if p > 255 or l > 255:
        raise L1Error('ILLEGAL_QUANTITY')
    n = min(l, len(r))
    if n and (p == 0 or p - 1 + n > len(s)):
        raise L1Error('ILLEGAL_QUANTITY')
    s[p - 1:p - 1 + n] = r[:n]
    m.new_string(dst, bytes(s))


def _str_dec(m):
    s = m.string(m.pop()).replace(b' ', b'')
    try:
        if len(s) > 4:
            raise ValueError
        v = int(s, 16) if s else 0
    except ValueError:
        raise L1Error('ILLEGAL_QUANTITY')
    m.push(v)


def _descriptor(m, desc):
    """An array's descriptor (book 5.6): [base][count][dimensions, bit 7 when
    it has lower bounds][element width][each dimension's size][each lower bound]."""
    dims, flags = m.m[desc + 4] & 0x7F, m.m[desc + 4] & 0x80
    sizes = [m.word(desc + 6 + 2 * k) for k in range(dims)]
    lowers = [s16(m.word(desc + 6 + 2 * dims + 2 * k)) for k in range(dims)] if flags else [0] * dims
    return m.word(desc), dims, m.m[desc + 5], sizes, lowers


def _array_addr(m):
    desc = m.pop()
    base, dims, width, sizes, lowers = _descriptor(m, desc)
    idx = _args(m, dims)
    off = 0
    for i, size, lower in zip(idx, sizes, lowers):
        i = s16(i)
        if i < 0 and lower == 0:
            raise L1Error('ILLEGAL_QUANTITY')
        if not 0 <= i - lower < size:
            raise L1Error('BAD_SUBSCRIPT')
        off = off * size + i - lower
    m.push(base + width * off)


def _array_bound(m):
    desc, dim, which = _args(m, 3)
    _base, dims, _width, sizes, lowers = _descriptor(m, desc)
    if dim >= dims:
        raise L1Error('BAD_SUBSCRIPT')
    m.push((lowers[dim] if which == 0 else lowers[dim] + sizes[dim] - 1) & 0xFFFF)


def _dim_alloc(m):
    desc, count, width, _floor = _args(m, 4)
    if m.word(desc + 2):
        raise L1Error('REDIMD_ARRAY')
    n = count * width
    m.dim_top -= n
    m.m[m.dim_top:m.dim_top + n] = bytes(n)
    m.put(desc, m.dim_top)
    m.put(desc + 2, count)


def _input_float_field(m):
    """INPUT_FLOAT_FIELD: a number as VAL reads one, ending at a comma (stepped
    past) or the line's end; anything else after it, nothing stored and a 0
    cursor."""
    dest, cur = _args(m, 2)
    text = m.cbuf(cur)
    k = text.find(b',')
    field = (text if k < 0 else text[:k]).decode('latin-1').replace(' ', '').upper()
    num = re.fullmatch(r'([-+]?)(\d*\.?\d*)(?:E([-+]?\d*))?', field)
    if not num:
        m.push(0)
        return
    sign, mant, exp = num.groups()
    exp = exp if exp and exp.lstrip('+-') else '0'
    m.fset(dest, float(f'{sign}{mant}e{exp}') if mant.strip('.') else 0.0)
    m.push(cur + (len(text) if k < 0 else k + 1))


def _input_str_field(m, rules=15):
    """INPUT_TEXT_FIELD: one field by its rules -- 1 a comma ends it (and is
    stepped past), 2 a colon ends it, 4 a quoted field, 8 leading spaces
    skipped, 16 an unquoted field's trailing spaces dropped, 32 text but
    spaces after a closing quote, before the next comma or the end, pushes
    a 0 cursor, 64 a comma ending a field not stepped past (the cursor on
    it); none, the rest of the line. dest may be at or before cur: the line
    is read before the field is written."""
    dest, cur = _args(m, 2)
    text = m.cbuf(cur)
    p = 0
    while rules & 8 and p < len(text) and text[p] == 32:
        p += 1
    stops = (44,) * (rules & 1) + (58,) * (rules >> 1 & 1)
    if rules & 4 and p < len(text) and text[p] == 34:
        q = text.find(b'"', p + 1)
        closed = q >= 0
        q = len(text) if q < 0 else q
        field = text[p + 1:q]
        p = q + 1 if closed else q                    # (no closing quote: the cursor on the line's end)
        if rules & 32 and closed:
            while p < len(text) and text[p] == 32:
                p += 1
            if p < len(text) and text[p] != 44:
                m.set_cbuf(dest, field)
                m.push(0)
                return
        while p < len(text) and text[p] != 44:
            p += 1
    else:
        q = p
        while q < len(text) and text[q] not in stops:
            q += 1
        field = text[p:q]
        if rules & 16:
            field = field.rstrip(b' ')
        p = q
    m.set_cbuf(dest, field)
    if rules & 1 and not rules & 64 and p < len(text) and text[p] == 44:
        p += 1
    m.push(cur + p)


def _val(m, rules=0):
    """VAL_RULES: the longest number at the string's start -- a sign, digits,
    a point, an exponent E[+-]digits -- by its rules: 1, a space ends it
    (else spaces are skipped wherever they are); 2, no number is
    ILLEGAL_QUANTITY (else 0); 4, the exponent's digits stop at two."""
    s, d = _args(m, 2)
    text = m.string(s).decode('latin-1').lstrip(' ')
    text = text.split(' ')[0] if rules & 1 else text.replace(' ', '')
    num = re.match(r'[-+]?(\d*\.?\d*)(E[-+]?\d{1,2})?' if rules & 4 else r'[-+]?(\d*\.?\d*)(E[-+]?\d+)?',
                   text.upper())
    mant = num.group(1) if num else ''
    if rules & 2 and not mant.strip('.'):
        raise L1Error('ILLEGAL_QUANTITY')
    try:
        v = float(num.group(0)) if mant.strip('.') else 0.0
    except ValueError:
        v = float(num.group(0)[:num.start(2) - num.start(0)] or 0) if mant.strip('.') else 0.0
    m.fset(d, v)


def canonical_number(x):
    """A number's text in the canonical form (FLOAT_TO_STR's record, plan B
    step 6): a minus sign or a space; 9 significant digits; fixed from .01
    up to 1E9, else d.dddE+nn; no 0 before a leading point, no trailing
    zeros, no .0 before the E."""
    if x == 0:
        return ' 0'
    sign = '-' if x < 0 else ' '
    mant, exp = f'{abs(x):.8e}'.split('e')
    e, digits = int(exp), mant.replace('.', '').rstrip('0') or '0'
    if 0.01 <= float(mant + 'e' + exp) < 1e9:
        if e >= 0:
            whole, frac = digits[:e + 1].ljust(e + 1, '0'), digits[e + 1:]
            return sign + whole + ('.' + frac if frac else '')
        return sign + '.' + '0' * (-e - 1) + digits
    return sign + digits[0] + ('.' + digits[1:] if digits[1:] else '') + f'E{"+" if e >= 0 else "-"}{abs(e):02d}'


def _float_text(m):
    s, d = _args(m, 2)
    m.set_cbuf(d, canonical_number(m.fget(s)).encode('latin-1'))


def _num_style(m, style):
    """NUM_STYLE: the canonical text restyled by its bits -- 1 no sign
    column, 2 a 0 before a leading point, 4 fixed up to 1E10, 8 d.0 before
    an odd exponent."""
    a = m.pop()
    t = m.cbuf(a).decode('latin-1')
    if style & 1 and t.startswith(' '):
        t = t[1:]
    sign, t = (t[0], t[1:]) if t[:1] in ('-', ' ') else ('', t)
    w = re.fullmatch(r'(\d)(?:\.(\d*))?E\+09', t)
    if style & 4 and w:
        t = (w.group(1) + (w.group(2) or '')).ljust(10, '0')
    else:
        if style & 2 and t.startswith('.'):
            t = '0' + t
        e = re.fullmatch(r'(\d)(E[-+]\d\d)', t)
        if style & 8 and e and int(t[-1]) % 2:
            t = e.group(1) + '.0' + e.group(2)
    m.set_cbuf(a, (sign + t).encode('latin-1'))


def _astr_set(m):
    dst, cap, i, j, src = _args(m, 5)
    buf = m.word(dst)
    s = m.string(m.word(src))
    if not 1 <= i <= cap or j and not i <= j <= cap:
        raise L1Error('BAD_SUBSCRIPT')
    limit = j or cap
    n = min(len(s), limit - i + 1)
    if i - 1 + n > 255:
        raise L1Error('STRING_TOO_LONG')               # (an L1 string's length is a byte: book 4.1)
    p = m.word(src)
    for k in range(n):                  # (character by character, first to last, read as it goes:
        m.m[buf + i + k] = m.m[p + 1 + k]  # A$(2)=A$ repeats the first character, as Atari BASIC's)
    m.m[buf] = max(m.m[buf], i - 1 + n) if j else i - 1 + n


def _resume(m):
    target, mode = _args(m, 2)
    if m.err_at is None:
        raise L1Error('CANT_RESUME')
    m.in_trap = False
    m.err = (0xFFFF, 0xFFFF)            # (RESUME clears ER and EL, as BASIC 7.0's does)
    pc, sp = m.err_at
    m.sp = sp
    if mode == 0:
        m.pc = pc
    elif mode == 1:                     # the statement after it: run to the next statement start
        m.pc = pc
        _skip_to_next_statement(m)
    else:
        m.pc = target
    m.err_at = None


def _skip_to_next_statement(m):
    """From the failing statement's start, decode forward to the next LINE n
    or STMT (book 7.3: those are the statement starts)."""
    p = m.pc
    first = True
    while True:
        b = m.m[p]
        r = RECORD[b]
        if not first and r['name'] in ('LINE', 'STMT', 'LINE +k', 'LINE +n'):
            m.pc = p
            return
        first = False
        p += r['length']


def _fre(m):
    end = m.pop()
    m.collect()
    m.push(s16(m.sp - (end if m.heap is None else m.heap)) & 0xFFFF)


NATIVES = {
    'INT_TO_FLOAT_SAFE': lambda m: (lambda v, d: m.fset(d, float(s16(v))))(*_args(m, 2)),
    'FLOAT_TO_INT': lambda m: m.push(m.to_int(m.fget(m.pop()), math.floor)),
    'FLOAT_TO_INT_WRAP': lambda m: m.push(m.to_int_wrap(m.fget(m.pop()))),
    'FLOAT_TO_INT_SAFE': lambda m: m.push(m.to_int(m.fget(m.pop()), math.trunc)),
    'FLOAT_TO_UINT16': lambda m: (lambda x: m.push(int(x)) if 0 <= x < 65536 else (_ for _ in ()).throw(
        L1Error('ILLEGAL_QUANTITY')))(math.trunc(m.fget(m.pop()))),
    'FLOAT_ADD': _float_binary('FADD'), 'FLOAT_SUB': _float_binary('FSUB'),
    'FLOAT_MUL': _float_binary('FMUL'), 'FLOAT_DIV': _float_binary('FDIV'),
    'FLOAT_COPY': lambda m: (lambda s, d: m.fset(d, m.fget(s)))(*_args(m, 2)),
    'FLOAT_COMPARE': lambda m: (lambda a, b: m.push(((m.fget(a) > m.fget(b)) - (m.fget(a) < m.fget(b))) & 0xFFFF))(
        *_args(m, 2)),
    'FLOAT_INT': _float_unary(math.floor),
    'FLOAT_ABS': _float_unary(abs),
    'FLOAT_SGN': lambda m: (lambda x: m.push(((x > 0) - (x < 0)) & 0xFFFF))(m.fget(m.pop())),
    'FLOAT_POW': lambda m: _pow(m),
    'SIN': _float_unary(math.sin), 'COS': _float_unary(math.cos), 'TAN': _float_unary(math.tan),
    'ATN': _float_unary(math.atan), 'EXP': _float_unary(math.exp),
    'LOG': _float_unary(math.log, lambda x: x > 0), 'SQR': _float_unary(math.sqrt, lambda x: x >= 0),
    'FLOAT_NEXT': lambda m: m.push(int(m.float_next(*_args(m, 3)))),
    'VAL': _val, 'VAL_RULES': lambda m: _val(m, m.pop()),
    'FLOAT_TO_STR': _float_text, 'FLOAT_PRINT_STR': _float_text,
    'NUM_STYLE': lambda m: (lambda s: _num_style(m, s))(m.pop()),
    'INT_TO_STR': lambda m: (lambda v, d: m.set_cbuf(d, m.number_text(s16(v)).encode('latin-1')))(*_args(m, 2)),
    'PRINT_STR': lambda m: m.text(m.cbuf(m.pop()).decode('latin-1')),
    'STR_INIT': lambda m: (lambda h, r: (setattr(m, 'heap', h), setattr(m, 'heap_start', h),
                                         setattr(m, 'roots', r)))(*_args(m, 2)),
    'STR_FROM_C': lambda m: (lambda d, t: m.new_string(d, m.cbuf(t)))(*_args(m, 2)),
    'STR_CAT': lambda m: (lambda d, a, b: m.new_string(d, m.string(m.word(a)) + m.string(m.word(b))))(*_args(m, 3)),
    'STR_SUB': _str_sub,
    'STR_CHR': lambda m: (lambda d, c: m.new_string(d, bytes([c])) if c < 256 else (_ for _ in ()).throw(
        L1Error('ILLEGAL_QUANTITY')))(*_args(m, 2)),
    'STR_ASC': lambda m: (lambda s: m.push(s[0]) if s else (_ for _ in ()).throw(L1Error('ILLEGAL_QUANTITY')))(
        m.string(m.pop())),
    'STR_CMP': _str_cmp,
    'STR_LEN': lambda m: m.push(len(m.string(m.pop()))),
    'STR_PRINT': lambda m: m.text(m.string(m.pop()).decode('latin-1')),
    'STR_HEX': lambda m: (lambda d, v: m.new_string(d, b'%04X' % v))(*_args(m, 2)),
    'STR_DEC': _str_dec, 'STR_INSTR': _str_instr, 'STR_MIDSET': _str_midset,
    'STR_FILL': lambda m: (lambda d, n, c: m.new_string(d, bytes([c]) * n))(*_args(m, 3)),
    'STR_GET': lambda m: (lambda d, k: m.new_string(d, bytes([k]) if k else b''))(m.pop(), m.dev.key()),
    'GET_TIMEOUT': lambda m: _get_timeout(m),
    'FIX_GET': lambda m: (lambda d, a, n: m.new_string(d, bytes(m.m[a:a + n])))(*_args(m, 3)),
    'FIX_SET': lambda m: (lambda a, n, s: m.m.__setitem__(slice(a, a + n), m.string(s)[:n].ljust(n, b' ')))(
        *_args(m, 3)),
    'STR_SETRANGE': _astr_set,
    'FRE': _fre,
    'MEM_CLEAR': lambda m: (lambda a, n: m.m.__setitem__(slice(a, a + n), bytes(n)))(*_args(m, 2)),
    'MEM_COPY': lambda m: (lambda s, d, n: m.m.__setitem__(slice(d, d + n), bytes(m.m[s:s + n])))(*_args(m, 3)),
    'MEM_SWAP': lambda m: (lambda a, b, n: (lambda x, y: (m.m.__setitem__(slice(a, a + n), y),
                                                         m.m.__setitem__(slice(b, b + n), x)))(
        bytes(m.m[a:a + n]), bytes(m.m[b:b + n])))(*_args(m, 3)),
    'ARRAY_ADDR': _array_addr, 'ARRAY_BOUND': _array_bound, 'DIM_ALLOC': _dim_alloc,
    'INPUT_FLOAT_FIELD': _input_float_field, 'INPUT_TEXT_FIELD': lambda m: (lambda r: _input_str_field(m, r))(m.pop()),
    'PACE_PASS': lambda m: m.pop(),
    'READ_CHECK': lambda m: (lambda a: (_ for _ in ()).throw(L1Error('OUT_OF_DATA'))
                             if m.word(a) == m.word(a + 2) else None)(m.pop()),
    'LINE_ADDR': None,
    'ERR_RAISE': lambda m: (_ for _ in ()).throw(L1Error(ERROR_BY_NUMBER[m.pop()])),
    'TRAP_SET': lambda m: (setattr(m, 'trap', m.pop()), setattr(m, 'in_trap', False)),   # (re-arms: book 7.3)
    'RESUME': _resume,
    'ERR_INFO': lambda m: m.push(m.err[m.pop()]),
    'ERR_STR': lambda m: (lambda d, n: m.new_string(d, MESSAGES[ERROR_BY_NUMBER[n]].encode('latin-1')))(*_args(m, 2)),
    'RND_FLOAT': lambda m: _rnd(m),
    'GET_COLUMN': lambda m: m.push(m.column),
    'PRINT_COMMA': lambda m: (lambda c: [m.write(c) for _ in range(10 - m.column % 10)])(m.pop()),
    'PRINT_ZONE': lambda m: (lambda w, c: [m.write(c) for _ in range(w - m.column % w if w else 0)])(m.pop(), m.pop()),
    'TIME_WAIT': lambda m: _advance(m, m.pop()),
    'TI_GET': lambda m: m.fset(m.pop(), float(m.clock)),
    'TI_STR': lambda m: m.new_string(m.pop(), _hhmmss(m.clock)),
    'TI_STR_SET': lambda m: _ti_set(m, m.string(m.pop())),
    'TI_WORD': lambda m: (lambda n: m.push(m.clock & 0xFFFF if n == 0 else m.clock >> 16 if n == 1 else 0))(m.pop()),
    'COLOR_SET': lambda m: (lambda f, v: m.colors.__setitem__(f, v))(*_args(m, 2)),
    'GFX_COLORS': lambda m: m.colors.update(zip(('background', 'main', 'mc1', 'mc2', 'frame'), _args(m, 5))),
    'COLOR_TO_NATIVE': lambda m: None,
    'SND_TED_HZ': lambda m: m.push(P2.pitch4('ted', m.pop())),                # (the value mark on the call maps it: value_mark)
    'SND_SID_HZ': lambda m: m.push(P2.pitch4('sid', m.pop())),
    'CODE_TO_NATIVE': lambda m: None,                 # (a code in the machine's own set: left as it is)
    'CODE_FROM_NATIVE': lambda m: None,
    'SCREEN_TO_NATIVE': lambda m: None,                # (a screen code in this machine's set: left as it is)
    'SCREEN_FROM_NATIVE': lambda m: None,
}


def _advance(m, n):
    """The clock moves on n sixtieths; passing midnight it wraps (CLOCK)."""
    m.elapsed += n
    t = m.clock + n
    m.clock = t - DAY if m.clock < DAY <= t else t & 0xFFFFFF


def _hhmmss(t):
    s = t // 60
    return b'%02d%02d%02d' % (s // 3600 % 100, s // 60 % 60, s % 60)


def _ti_set(m, s):
    if len(s) != 6:
        raise L1Error('ILLEGAL_QUANTITY')
    h, mi, se = ((s[k] - 48) * 10 + (s[k + 1] - 48) for k in (0, 2, 4))
    m.clock = ((h * 60 + mi) * 60 + se) * 60 & 0xFFFFFF


def _rnd(m):
    a, d = _args(m, 2)
    x = m.fget(a)
    if x < 0:
        m.rng.seed(x)
    m.fset(d, m.rng.random())


def _pow(m):
    """^: a negative base only to a whole power (else ILLEGAL QUANTITY); 0 to
    any power but 0 is 0; the rest as the arithmetic is."""
    a, b, d = _args(m, 3)
    x, y = m.fget(a), m.fget(b)
    if x < 0 and y != int(y):
        raise L1Error('ILLEGAL_QUANTITY')
    if x == 0 and y != 0:
        m.fset(d, 0.0)
        return
    try:
        m.fset(d, x ** y)
    except OverflowError:
        raise L1Error('OVERFLOW')


def _line_addr(m):
    line, table = _args(m, 2)
    p = table
    while m.m[p + 1] != 0xFF:
        if m.word(p) == line:
            m.push(m.word(p + 2))
            return
        p += 4
    raise L1Error('UNDEFD_STATEMENT')


NATIVES['LINE_ADDR'] = _line_addr


# -- the devices' natives (book 8.2-8.4, 8.7; plan B step 6) -------------------------------

def _get_timeout(m):
    d, n = _args(m, 2)
    k = m.dev.key()
    if not k:
        _advance(m, n)
    m.new_string(d, bytes([k]) if k else b'')


def _input_rec(m):
    buf = m.pop()
    line = m.dev.line()
    while not line and m.dev.status != D.EOF_STATUS:             # (an empty record skipped)
        line = m.dev.line()
    if len(line) > 255:
        raise L1Error('STRING_TOO_LONG')
    m.set_cbuf(buf, line)


def _line_in(m):
    d, f = _args(m, 2)
    m.new_string(d, m.dev.line(D.KEYBOARD if f == 0 else f))


def _line_out(m):
    f, s, newline = _args(m, 3)
    out = m.dev.out
    m.dev.out = f
    for b in m.string(s) + (b'\r\n' if newline else b''):      # (a text file's line end: CR LF, a PC's)
        m.write(b)
    m.dev.out = out


def _file_eof(m):
    f, reset = _args(m, 2)
    ch = m.dev.handles.get(f)
    if ch is None:
        m.push(0)
        return
    if reset:
        ch.eof = False
    m.push(0xFFFF if ch.eof or (ch.kind == 4 and ch.pos >= len(m.dev.disk.get(ch.name, b''))) else 0)


def _file_open(m):
    kind, mode, name, size = _args(m, 4)

    def error(e):
        raise L1Error(e)
    m.push(m.dev.open(kind, mode, m.string(name), size, error))


def _rec_get(m):
    f, n, addr, length = _args(m, 4)
    ch, data, off = m.dev.record(f, n)
    rec = bytes(data[off:off + ch.size]).ljust(ch.size, b'\0')          # (never written: zeros)
    m.m[addr:addr + length] = rec[:length].ljust(length, b'\0')


def _rec_put(m):
    f, n, addr, length = _args(m, 4)
    ch, data, off = m.dev.record(f, n)
    if len(data) < off + ch.size:
        data.extend(bytes(off + ch.size - len(data)))
    data[off:off + ch.size] = bytes(m.m[addr:addr + length])[:ch.size].ljust(ch.size, b'\0')


def _rec_lof(m):
    f, _length = _args(m, 2)
    ch = m.dev.handles[f]
    m.push(len(m.dev.disk[ch.name]))


def _print_packed(m):
    """A literal's bytes up to its 0: a byte in the pair table's lo..hi with
    a left half is a pair, its halves printed the same way in turn (book 8.2)."""
    a = m.pop()
    lo, hi = m.m[m.pack], m.m[m.pack + 1]
    n = hi - lo + 1

    def put(code):
        if lo <= code <= hi and m.m[m.pack + 2 + code - lo]:
            put(m.m[m.pack + 2 + code - lo])
            put(m.m[m.pack + 2 + n + code - lo])
        else:
            m.write(code)
    while m.m[a]:
        put(m.m[a])
        a += 1


def _clr_reset(m):
    m.dev.close_all()
    m.dim_top = 0xE800
    m.sp, m.gosubs = STACK_TOP, 0                      # (the GOSUB frames emptied)
    m.trap = 0                                          # (and TRAP off: CLR_RESET's record)


def _gfx_clear(m):
    what, sc = m.pop(), m.dev.screen
    if what in (0, 1):
        sc.window(0, 0, D.COLS - 1, D.ROWS - 1)
    if what in (0, 1, 2):
        sc.clear()
        m.dev.console.append(147)


def _gfx_window(m):
    c1, r1, c2, r2, clear = _args(m, 5)
    if not (0 <= c1 <= c2 < D.COLS and 0 <= r1 <= r2 < D.ROWS):
        raise L1Error('ILLEGAL_QUANTITY')
    m.dev.screen.window(c1, r1, c2, r2)
    if clear:
        m.dev.screen.clear()
        m.dev.console.append(147)


def _gfx_textinfo(m):
    n, sc = m.pop(), m.dev.screen
    facts = {0: D.COLS, 1: D.ROWS, 2: sc.c1, 3: sc.r1, 4: sc.c2, 5: sc.r2, 6: sc.col - sc.c1, 7: sc.row - sc.r1,
             10: sc.r2 - sc.r1, 11: sc.c2 - sc.c1, 12: D.COLS}
    if n not in facts:
        raise L1Error('ILLEGAL_QUANTITY')                  # (any other n: GFX_TEXTINFO's record)
    m.push(facts[n])


def _num_picture(m):
    # a number to a picture: the L1 book, 8.9 (picture.py, written from it)
    chars = m.pop()
    pic = m.string(m.word(m.pop())).decode('latin-1')
    numeral = m.cbuf(m.pop()).decode('latin-1')
    c = m.string(m.word(chars)).decode('latin-1') if chars else ''
    m.text(picture.num_picture(numeral, pic, picture.characters(c)))


TED_POWER_ON = (0x71, 0x10, 0x36, 0x5B, 0x6E)     # (the Plus/4's colors at power-on: GFX_GETCOLOR_TED)


def _gfx_color_ted(m):
    # a color in the TED's terms: its checks, then the color (no screen colors: kept), and the
    # TED byte for GFX_GETCOLOR_TED
    source, color, lum, native = _args(m, 4)
    if not (0 <= source <= 4 and 1 <= color <= 16 and 0 <= lum <= 7):
        raise L1Error('ILLEGAL_QUANTITY')
    m.colors[f'ted.{source}'] = native
    m.colors[f'tedbyte.{source}'] = lum * 16 + color - 1


def _gfx_color_vic(m):
    # a color in the VIC-II's terms: its checks, then the color (no screen colors: kept)
    source, color, native = _args(m, 3)
    if not (0 <= source <= 6 and 1 <= color <= 16):
        raise L1Error('ILLEGAL_QUANTITY')
    m.colors[f'vic.{source}'] = native
    m.colors[f'vicbyte.{source}'] = color - 1


VIC_POWER_ON = (6, 0, 1, 2, 14, 14, 0)        # (a C64's colors at power-on: GFX_GETCOLOR_VIC)


def _gfx_getcolor_vic(m):
    source = m.pop()
    if not 0 <= source <= 6:
        raise L1Error('ILLEGAL_QUANTITY')
    m.push(m.colors.get(f'vicbyte.{source}', VIC_POWER_ON[source]) + 1)


def _gfx_getcolor_ted(m):
    source, lum = _args(m, 2)
    if not 0 <= source <= 4:
        raise L1Error('ILLEGAL_QUANTITY')
    b = m.colors.get(f'tedbyte.{source}', TED_POWER_ON[source])
    m.push(b >> 4 if lum else (b & 15) + 1)


def _gfx_charat(m):
    col, row, reverse, inwindow = _args(m, 4)
    sc = m.dev.screen
    cols, rows = (sc.c2 - sc.c1 + 1, sc.r2 - sc.r1 + 1) if inwindow else (D.COLS, D.ROWS)
    if not (0 <= col < cols and 0 <= row < rows):            # (TxCheck's)
        raise L1Error('ILLEGAL_QUANTITY')
    sc.col, sc.row = (col + sc.c1, row + sc.r1) if inwindow else (col, row)
    sc.rvs = bool(reverse)


def _cell_value(v):
    # a cell's code or color: -1 keeps it (None); past 0-255, ILLEGAL_QUANTITY (GFX_SETCELL's record)
    if v == 0xFFFF:
        return None
    if v > 255:
        raise L1Error('ILLEGAL_QUANTITY')
    return v


def _gfx_setcell(m):
    col, row, code, color, aux = _args(m, 5)
    halves = [_cell_value(v) for v in (code, color, aux)]       # (all checked before any is written)
    m.dev.screen.setcell(col, row, *halves)


def _gfx_getcell(m):
    col, row, what = _args(m, 3)
    if what not in (0, 1, 2, 3):
        raise L1Error('ILLEGAL_QUANTITY')
    # (3: the ink's auxiliary value, the cell not read: step 4, the route)
    m.push(m.dev.screen.aux_ink if what == 3 else m.dev.screen.getcell(col, row, what))


def _keyq_set(m):
    """KEYQ_SET: the keys waiting become these, as many as the queue holds (one step: nothing types
    meanwhile here)."""
    keys = m.string(m.pop())[:D.KEYQ_CAPACITY]
    m.dev.keyq[:] = keys
    m.push(len(keys))


def _keyq_take(m):
    """KEYQ_TAKE: the oldest key taken, then the refill's byte appended while the queue holds fewer
    than its capacity; -1 with none waiting, the queue left as it is."""
    refill = m.string(m.pop())
    if len(refill) > 1:
        raise L1Error('ILLEGAL_QUANTITY')          # (before anything is taken: the queue as it was)
    q = m.dev.keyq
    if not q:
        m.push(0xFFFF)
        return
    key = q.pop(0)
    if refill and len(q) < D.KEYQ_CAPACITY:
        q.append(refill[0])
    m.push(key)


def _gfx_editpolicy(m):
    what, value = _args(m, 2)
    if what == 2:                                  # the most rows in a logical line: 1 until a home needs more
        if value != 1:
            raise L1Error('UNIMPLEMENTED' if value <= 255 else 'ILLEGAL_QUANTITY')
        return
    if not (what in (0, 1) or 16 <= what <= 31):
        raise L1Error('ILLEGAL_QUANTITY')
    value = _cell_value(value) if what >= 16 else value
    if what < 16 and value > 255:
        raise L1Error('ILLEGAL_QUANTITY')
    m.dev.screen.policy(what, value)


def _gfx_fontselect(m):
    font = m.pop()
    if font not in (0, 1, 2):
        raise L1Error('ILLEGAL_QUANTITY')
    m.dev.screen.select_font(font)


def _glyph_args(code, row):
    if not (0 <= code <= 255 and 0 <= row <= 7):
        raise L1Error('ILLEGAL_QUANTITY')


def _gfx_glyphrow(m):
    code, row, value = _args(m, 3)
    _glyph_args(code, row)
    if not 0 <= value <= 255:                      # (all three checked before the row is written)
        raise L1Error('ILLEGAL_QUANTITY')
    m.dev.screen.font2[code][row] = value


def _gfx_getglyphrow(m):
    font, code, row = _args(m, 3)
    if font not in (0, 1, 2):
        raise L1Error('ILLEGAL_QUANTITY')
    _glyph_args(code, row)
    sc = m.dev.screen
    m.push(sc.font2[code][row] if font == 2 else D.synthetic_glyph_row(font, code, row))


class Sound:
    """The sound natives' state, with no output (the Portable Library's
    Music; LSR 1's SND_* entries): three channels, each off, timed (until
    `end`, in the machine's elapsed sixtieths) or held (D5: until SND_STOP),
    at a pitch in hertz x 16, with its timbre and envelope; the master
    volume; the filter as set. Bad arguments are ignored, as the natives'
    "return false". `log` keeps each change, (sixtieth, what, channel, ...),
    for a test to read."""
    CHANNELS = 3
    NOTE_HZ16 = (4186, 4435, 4699, 4978, 5274, 5588, 5920, 6272, 6645, 7040, 7459, 7902)   # (octave 4)

    def __init__(self):
        self.ch = [dict(on=False, held=False, end=0, hz16=0, timbre=0, env=(0, 0, 15, 0), filter=None)
                   for _ in range(self.CHANNELS)]
        self.volume = 15
        self.log = []

    def playing(self, m, c):
        k = self.ch[c]
        if k['on'] and not k['held'] and m.elapsed >= k['end']:
            k['on'] = False
        return k['on']

    def play(self, m, c, hz16, ms):
        k = self.ch[c]
        if ms == 0 and k['held'] and self.playing(m, c):
            k['hz16'] = hz16                    # (held again: the pitch alone, no new attack)
            self.log.append((m.elapsed, 'pitch', c, hz16))
            return
        jiffies = (ms * 60 + 500) // 1000 or (1 if ms else 0)
        k.update(on=True, held=ms == 0, end=m.elapsed + jiffies, hz16=hz16)
        self.log.append((m.elapsed, 'on', c, hz16, ms))

    def stop(self, m, c):
        k = self.ch[c]
        k.update(on=False, held=False)
        self.log.append((m.elapsed, 'off', c))


def _snd(fn, n):
    """A sound native of n arguments, its channel first and checked."""
    def native(m):
        a = _args(m, n)
        if 0 <= a[0] < Sound.CHANNELS:
            fn(m, m.sound, *a)
    return native


def _snd_note(m, s, c, note, octave, ms):
    if 0 <= note < 12 and 0 <= octave < 9 and 0 <= ms < 32768:
        s.play(m, c, s.NOTE_HZ16[note] << octave >> 4, ms)


def _snd_freq(m, s, c, hz, ms):
    if 20 <= hz <= 20000 and 0 <= ms < 32768:
        s.play(m, c, hz * 16, ms)


def _snd_volume(m, s, _c, v):
    if 0 <= v < 16:
        s.volume = v
        s.log.append((m.elapsed, 'volume', v))


def _snd_envelope(m, s, c, *adsr):
    if all(0 <= v < 16 for v in adsr):
        s.ch[c]['env'] = tuple(adsr)


def _snd_filter(m, s, c, mode, hz, res):
    if mode in (0, 1, 2, 4, 5):
        s.ch[c]['filter'] = None if mode == 0 else (mode, hz, res)
        s.log.append((m.elapsed, 'filter', c, mode, hz, res))


def _snd_rest(m):
    ms = m.pop()
    for c in range(Sound.CHANNELS):
        m.sound.stop(m, c)
    _advance(m, (ms * 60 + 500) // 1000)


NATIVES.update({
    'SND_NOTE': _snd(_snd_note, 4), 'SND_FREQ': _snd(_snd_freq, 3),
    'SND_STOP': _snd(lambda m, s, c: s.stop(m, c), 1),
    'SND_STOPALL': lambda m: [m.sound.stop(m, c) for c in range(Sound.CHANNELS)] and None,
    'SND_REST': _snd_rest,
    'SND_VOLUME': _snd(_snd_volume, 2),
    'SND_TIMBRE': _snd(lambda m, s, c, t: s.ch[c].update(timbre=t) if 0 <= t < 5 else None, 2),
    'SND_ENVELOPE': _snd(_snd_envelope, 5),
    'SND_FILTER': _snd(_snd_filter, 4),
    'SND_PLAYING': lambda m: (lambda c: m.push(int(0 <= c < Sound.CHANNELS and m.sound.playing(m, c))))(m.pop()),
    'SND_CHANNELS': lambda m: m.push(Sound.CHANNELS),
    'SND_GETDRIVER': lambda m: m.push(0),
    'SND_CANUSE': lambda m: m.push(int(m.pop() == 0)),
    # the control ports (docs/PortableLibrary/Input): a pot with nothing in its port reads 255
    'CP_GETPOT': lambda m: (lambda port, pot: m.push(m.pots.get((port, pot), 255)))(*_args(m, 2)),
    # ... and a port's five lines, a bit each, 1 closed: none with nothing in the port
    'CP_GETLINES': lambda m: m.push(m.lines.get(m.pop(), 0)),
})

NATIVES.update({
    # (an input field's line buffer holds 256 bytes, a line of at most 255; a home editor's, 89)
    'INPUT_STR': lambda m: m.set_cbuf(m.pop(), m.dev.line(capacity=255 if m.dev.editor == 'field' else 88)),
    'INPUT_REC': _input_rec,
    'LINE_IN': _line_in, 'LINE_OUT': _line_out, 'FILE_EOF': _file_eof, 'FILE_OPEN': _file_open,
    'REC_GET': _rec_get, 'REC_PUT': _rec_put, 'REC_LOF': _rec_lof,
    'PRINT_PACKED': _print_packed,
    'CLR_RESET': _clr_reset,
    'XLAT': lambda m: _args(m, 3) and None,          # (its file text and its screen's codes are both the text code)
    'GFX_SCREEN': lambda m: None if m.pop() == 0 else (_ for _ in ()).throw(L1Error('ILLEGAL_QUANTITY')),
    'GFX_WIDTH': lambda m: None if _args(m, 2) == [D.COLS, D.ROWS] else (_ for _ in ()).throw(
        L1Error('ILLEGAL_QUANTITY')),
    'GFX_WINDOW': _gfx_window,
    'GFX_WINDOWRESET': lambda m: m.dev.screen.window(0, 0, D.COLS - 1, D.ROWS - 1),
    'GFX_CLEAR': lambda m: _gfx_clear(m),
    'GFX_CURSOR': lambda m: (lambda c, r, sc: setattr(sc, 'col', sc.c1 + c) or setattr(sc, 'row', sc.r1 + r))(
        *_args(m, 2), m.dev.screen),
    'GFX_TEXTINFO': _gfx_textinfo,
    'GFX_CHARAT': _gfx_charat,
    'GFX_CHAREND': lambda m: setattr(m.dev.screen, 'rvs', False),
    'GFX_SETCELL': _gfx_setcell, 'GFX_GETCELL': _gfx_getcell, 'GFX_EDITPOLICY': _gfx_editpolicy,
    'GFX_FONTSELECT': _gfx_fontselect, 'GFX_GLYPHROW': _gfx_glyphrow, 'GFX_GETGLYPHROW': _gfx_getglyphrow,
    # (KEYQ_GET: the keys waiting to its destination slot, *dst, left waiting -- a native's string result
    # goes through a slot, as STR_GET's does: LSR 1 2.5)
    'KEYQ_GET': lambda m: m.new_string(m.pop(), bytes(m.dev.keyq)),
    'KEYQ_SET': _keyq_set, 'KEYQ_TAKE': _keyq_take,
    'GFX_COLOR_TED': _gfx_color_ted, 'GFX_GETCOLOR_TED': _gfx_getcolor_ted,
    'GFX_COLOR_VIC': _gfx_color_vic, 'GFX_GETCOLOR_VIC': _gfx_getcolor_vic,
    'TRACE': lambda m: setattr(m, 'trace', bool(m.pop())),
    'NUM_PICTURE': _num_picture, 'NUM_PICTURE_E': _num_picture,
})

# The messages: the contract's (the reference found them missing from it at
# first; book 7.2).
MESSAGES = {k: v['message'] for k, v in C.ERRORS.items()}
ERROR_BY_NUMBER = {v['l1']: k for k, v in C.ERRORS.items()}

IMPLEMENTS = {r['name'] for r in C.INSTRUCTIONS if r['status'] == 'implemented'} - {
    'OPEN', 'INPUT', 'SYSCALL', 'NATIVE', 'AND', 'OR', 'NOP', 'INC'}   # (raw OPEN, INPUT: machine-specific)


def run_object(data, lines=(), keys='', files=None, budget=5_000_000):
    """An object's bytes loaded and run once: the machine after its run, with how the run ended (what
    Machine.run returned) in its `status`. For a caller that runs a program and reads what it left."""
    m = Machine(load(data), lines=lines, keys=keys, files=files)
    m.status = m.run(budget)
    return m


def main():
    m = Machine(load(open(sys.argv[1], 'rb').read()))
    status = m.run()
    sys.stdout.write(''.join(m.out).replace('\r', '\n'))
    if status not in ('halted', 'error'):
        print(f'\n({status})')


if __name__ == '__main__':
    main()
