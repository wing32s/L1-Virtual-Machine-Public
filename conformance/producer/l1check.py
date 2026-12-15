# SPDX-License-Identifier: Apache-2.0
"""l1check: the L1 object validator, LSR 1's producer compatibility kit
(the L1 book, chapter 10; the design record).

    python conformance/producer/l1check.py FILE.l1 ...            check each object
           [--link c64,plus4,atari]                                 also: would it link there?
           [--evidence FILE.json]                                   record the results

It is written from the specification alone: the book, the object file
(docs/l1_file_spec.md) and the contract file's records
(docs/technical_specs/l1_contract.py), the specification's data. It reads
the container itself and imports nothing from the compiler, so a mistake
the compiler and the validator shared couldn't hide (the JCP's rule: the
compatibility kit is independent of the reference implementation).

Each failure names the assertion it breaks, as `[L1-10.3-2]`: the book's
IDs (chapter 10 lists every producer rule). Exit status 1 if any object
fails.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'docs', 'technical_specs'))
import l1_contract as C  # noqa: E402

VERSION = '1.1'        # (l1check's own: it changes when a check does)

# Each check: its assertion ID and the rule, as chapter 10 states it.
CHECKS = {
    'L1-10.2-1': 'the magic is L1OB and the version 4 to 7',
    'L1-10.2-2': 'every block lies inside the file, and the image ends it: no bytes after',
    'L1-10.2-3': 'code_length <= image_length <= var_offset: the code, the data, then the variables',
    'L1-10.2-4': 'flags bit 0 is set exactly when the machine-specific names are present; bits 1-7 are 0',
    'L1-10.2-5': 'each feature name is a build feature the contract names',
    'L1-10.2-6': 'version 5 and 6 metadata: a known source charset, a case byte of 0 or 1, hints inside the variables',
    'L1-10.2-7': "a producer's object is unlinked: its linked-for name is empty",
    'L1-10.2-8': 'a version 7 home is a home the contract names (HOMES)',
    'L1-10.3-1': 'the code decodes, instruction by instruction, to exactly code_length',
    'L1-10.3-2': 'every opcode is an implemented form (not a placeholder, retired or undefined)',
    'L1-10.3-3': "every branch target is the start of an instruction in the code",
    'L1-10.3-4': "a LAD data offset lies inside the data or the variables, or at their end",
    'L1-10.3-5': 'a float slot operation names a slot the float slot table has room for in the image',
    'L1-10.4-1': 'a relocation has kind 0 or 1, and its word lies inside the image',
    'L1-10.4-2': 'a big-endian relocation is on a word operand that can hold an address; a little-endian one is in '
                 'the data',
    'L1-10.4-3': 'every image-address word operand in the code is relocated (or, for CALL, bound to a native)',
    'L1-10.4-4': "a relocated word's value is inside the image or its variables",
    'L1-10.5-1': "a native-call record is on a CALL's operand, with an ordinal the contract has, not retired",
    'L1-10.5-2': 'the required natives are ordinals the contract has, not retired, and include every native the code calls',
    'L1-10.5-3': 'the short-call table holds at most 48 natives the contract has, not retired',
    'L1-10.6-1': 'the float constant cells fit in low data, and low data in the data',
    'L1-10.6-2': 'a pair table, if present, lies inside the data, its bounds lo <= hi',
    'L1-10.7-1': 'a text mark has a known kind, lies inside the image and has its kind\'s shape',
    'L1-10.7-2': "a text mark's format is a registered encoding",
    'L1-10.7-3': 'a value mark is on the instruction its kind needs, with a type of the right family',
    'L1-6.2-2': 'a short call selects a slot the table has',
    'L1-7.1-1': 'no branch target is a stepped LINE: LINE n wherever a jump arrives',
    'L1-7.1-2': 'no stepped LINE in an object that sets TRAP',
    'L1-6.4-1': 'linking: every native the object needs is provided on the machine',
    'TXT-6-1': "every byte of a text mark is defined in its encoding, in the state where it stands",
    'TXT-6-2': "no character is cut off at a text mark's end",
    'TXT-6-3': 'a mark in the declared source needs a declared, registered source',
}

NATIVES = C.NATIVES
ORDINAL = {n['name']: i for i, n in enumerate(NATIVES)}
FEATURES = ({r['feature'] for r in C.INSTRUCTIONS if r['feature']} | {n['feature'] for n in NATIVES}
            | set(C.FEATURES))
CHARSETS = {e['name'] for e in C.ENCODINGS} | {''}
HOMES = set(C.HOMES)
TEXT_FORMATS = {0x50, C.TEXT_SOURCE_FORMAT} | {e['format'] for e in C.ENCODINGS if e['format'] and not e['cells']}
SCREEN_FORMATS = {e['format'] for e in C.ENCODINGS if e['cells']}   # (a screen code mark's: a cell's set)
FORMAT_ENCODING = {0x50: 'l1-text-code'} | {e['format']: e['name'] for e in C.ENCODINGS if e['format']}
ENCODINGS_DIR = os.path.join(HERE, '..', '..', 'spec', 'encodings')     # (the registry: LSR 2's data)
_TABLES = {}


def encoding_table(name):
    """A registered encoding's characters, from its table in the registry: (single bytes defined,
    single bytes that are the declared source's own, lead bytes, two-byte characters, switches);
    None when the registry hasn't the encoding."""
    if name not in _TABLES:
        path = os.path.join(ENCODINGS_DIR, f'{name}.json')
        if not os.path.exists(path):
            _TABLES[name] = None
        else:
            with open(path, encoding='utf-8') as f:
                chars = json.load(f)['characters']
            singles, source, leads, pairs, switches = set(), set(), set(), set(), {}
            for e in chars:
                raw = bytes.fromhex(e['bytes'])
                if e.get('undefined'):
                    continue
                if len(raw) == 2:
                    pairs.add(raw)
                elif e.get('lead'):
                    leads.add(raw[0])
                elif e.get('source'):
                    source.add(raw[0])
                else:
                    singles.add(raw[0])
                    if 'switches_to' in e:
                        switches[raw[0]] = e['switches_to']
            _TABLES[name] = (singles, source, leads, pairs, switches)
    return _TABLES[name]
MACHINES = ('c64', 'plus4', 'atari')

OPCODE = {}
for _r in C.INSTRUCTIONS:
    for _b in range(_r['first'], _r['last'] + 1):
        OPCODE[_b] = _r
STEPPED_LINES = {r['first'] for r in C.INSTRUCTIONS if r['name'].startswith('LINE +')} | set(range(0x03, 0x10))
LICS = {b for b in range(0xA0, 0xB9)}
BRANCH_WORD = {0x00, 0x40, 0xFA}          # BR, BNZ, GOSUB: their word is a code target
BRANCH_REL = {0x01, 0x41, 0x42}           # BR rel, BNZ rel, GOSUB rel
CALL, LAD, LAD_DATA = 0xD0, 0xC0, range(0x50, 0x80)
NEXTS = {0xF7, 0xF8}
ADDRESS_WORDS = BRANCH_WORD | NEXTS | {CALL, LAD, 0xB8}   # (the forms whose words may hold an image address: LIC's too)
SLOT_OPS = set(range(0xC1, 0xCA)) | set(range(0xD1, 0xDA))


class Failure(Exception):
    pass


class Checker:
    def __init__(self, data, name='object'):
        self.data, self.name = data, name
        self.found = []                         # (id, where, what)

    def fail(self, ident, where, what):
        assert ident in CHECKS, ident
        self.found.append((ident, where, what))

    # -- the container --------------------------------------------------------------
    def take(self, n, what):
        if self.p + n > len(self.data):
            self.fail('L1-10.2-2', f'file offset {self.p}', f'{what}: {n} bytes past the file\'s end')
            raise Failure
        b = self.data[self.p:self.p + n]
        self.p += n
        return b

    def read(self):
        d = self.data
        if len(d) < 28 or d[:4] != b'L1OB' or d[4] not in (4, 5, 6, 7):
            self.fail('L1-10.2-1', 'file offset 0', f'magic {bytes(d[:4])!r}, version {d[4] if len(d) > 4 else None}')
            raise Failure
        (self.version, self.flags, self.image_length, self.code_length, self.var_offset, self.var_size,
         n_reloc, n_calls, n_natives, n_features, n_short, self.low_data, self.pack_table, self.memtop,
         n_floats) = struct.unpack_from('<BBHHHHHHBBBHHBH', d, 4)
        self.p = 28
        self.natives = list(self.take(n_natives, 'the required natives'))
        self.features = []
        for _ in range(n_features):
            n = self.take(1, 'a feature name')[0]
            self.features.append(bytes(self.take(n, 'a feature name')).decode('latin-1'))
        n = self.take(1, 'the machine-specific names')[0]
        self.names = bytes(self.take(n, 'the machine-specific names')).decode('latin-1')
        self.relocs = [struct.unpack('<HB', self.take(3, 'a relocation')) for _ in range(n_reloc)]
        self.calls = [struct.unpack('<HB', self.take(3, 'a native-call record')) for _ in range(n_calls)]
        self.short = list(self.take(n_short, 'the short-call table'))
        self.floats = [struct.unpack('<d', self.take(8, 'a float constant'))[0] for _ in range(n_floats)]
        self.text_marks, self.value_marks, self.hints = [], [], []
        self.charset, self.case, self.linked_for, self.float_format = '', 0, '', 0
        if self.version >= 5:
            n = self.take(1, 'the source charset')[0]
            self.charset = bytes(self.take(n, 'the source charset')).decode('latin-1')
            self.case = self.take(1, 'the case byte')[0]
            n = struct.unpack('<H', self.take(2, 'the text mark count'))[0]
            self.text_marks = [struct.unpack('<HHBB', self.take(6, 'a text mark')) for _ in range(n)]
            self.float_format = self.take(1, 'the float format')[0]
            n = struct.unpack('<H', self.take(2, 'the hint count'))[0]
            self.hints = [struct.unpack('<HB', self.take(3, 'a size hint')) for _ in range(n)]
            n = self.take(1, 'the linked-for name')[0]
            self.linked_for = bytes(self.take(n, 'the linked-for name')).decode('latin-1')
        if self.version >= 6:
            n = struct.unpack('<H', self.take(2, 'the value mark count'))[0]
            self.value_marks = [struct.unpack('<HBB', self.take(4, 'a value mark')) for _ in range(n)]
        self.home = ''
        if self.version >= 7:
            n = self.take(1, 'the home')[0]
            self.home = bytes(self.take(n, 'the home')).decode('latin-1')
        self.image = bytes(self.take(self.image_length, 'the image'))
        if self.p != len(d):
            self.fail('L1-10.2-2', f'file offset {self.p}', f'{len(d) - self.p} bytes after the image')

    def check_header(self):
        if not self.code_length <= self.image_length <= self.var_offset:
            self.fail('L1-10.2-3', 'header', f'code_length {self.code_length}, image_length {self.image_length}, '
                                             f'var_offset {self.var_offset}')
        if bool(self.flags & 1) != bool(self.names) or self.flags & 0xFE:
            self.fail('L1-10.2-4', 'header', f'flags ${self.flags:02X} with names {self.names!r}')
        for f in self.features:
            if f not in FEATURES:
                self.fail('L1-10.2-5', 'features', f'{f!r} is no build feature of the contract\'s')
        if self.charset not in CHARSETS or self.case not in (0, 1):
            self.fail('L1-10.2-6', 'metadata', f'charset {self.charset!r}, case byte {self.case}')
        for off, _t in self.hints:
            if off + 2 > self.var_size:
                self.fail('L1-10.2-6', 'size hints', f'a hint at variable offset {off}, past var_size {self.var_size}')
        if self.linked_for:
            self.fail('L1-10.2-7', 'metadata', f'linked for {self.linked_for}')
        if self.version >= 7 and self.home not in HOMES:
            self.fail('L1-10.2-8', 'metadata', f'home {self.home!r} is no home the contract names')

    # -- the code -----------------------------------------------------------------------
    def decode(self):
        """[(offset, opcode, record, operands)] for the whole code; stops at the first
        byte with no length."""
        im, out, p = self.image, [], 0
        while p < self.code_length:
            b = im[p]
            r = OPCODE.get(b)
            if r is None or r['status'] != 'implemented':
                status = r['status'] if r else 'undefined'
                self.fail('L1-10.3-2', f'code {p}', f'${b:02X} is {status}')
                if r is None or r['length'] is None:
                    return out, False
            if p + r['length'] > self.code_length:
                self.fail('L1-10.3-1', f'code {p}', f'{r["name"]} runs past the code\'s end ({self.code_length})')
                return out, False
            ops, q = [], p + 1
            for _n, kind in r['operands']:
                if kind == 'word':
                    ops.append(im[q] << 8 | im[q + 1])
                    q += 2
                elif kind == 'rel8':
                    ops.append(im[q] - 256 if im[q] > 127 else im[q])
                    q += 1
                else:
                    ops.append(im[q])
                    q += 1
            out.append((p, b, r, ops))
            p += r['length']
        return out, True

    def check_code(self, insns):
        starts = {p for p, *_ in insns}
        bound = {off for off, _o in self.calls}
        relocated = {off for off, _k in self.relocs}
        data_len = self.image_length - self.code_length
        n_slots = None
        for p, b, r, ops in insns:
            targets = []
            if b in BRANCH_WORD:
                targets.append(ops[0])
            elif b in BRANCH_REL:
                targets.append(p + r['length'] + ops[0])
            elif b in NEXTS:
                targets.append(ops[3])
            elif b == CALL and p + 1 not in bound:
                targets.append(ops[0])
            for t in targets:
                if t not in starts:
                    self.fail('L1-10.3-3', f'code {p}', f'{r["name"]} to {t}, not an instruction start')
                elif self.image[t] in STEPPED_LINES:
                    self.fail('L1-7.1-1', f'code {p}', f'{r["name"]} to {t}, a stepped LINE')
            if b in LAD_DATA:                        # (the data, or the variables after it, up to their
                n = (b - 0x50) << 8 | ops[0]         # end: the heap's start, 1.4 and 1.6)
                if self.code_length + n > max(self.var_offset + self.var_size, self.image_length):
                    self.fail('L1-10.3-4', f'code {p}', f'LAD data {n}, past the data and the variables')
            if b in SLOT_OPS:
                slot = ops[0] + (256 if b >= 0xD1 else 0)
                end = self.code_length + self.low_data + 2 * (slot + 1)
                if end > self.image_length:
                    self.fail('L1-10.3-5', f'code {p}', f'float slot {slot}: its table word ends at {end}, past the image')
            if 0x10 <= b <= 0x3F and b - 0x10 >= len(self.short):
                self.fail('L1-6.2-2', f'code {p}', f'short call slot {b - 0x10}, the table has {len(self.short)}')
            # every image-address word operand is relocated, or (CALL) bound to a native
            words = []
            if b in BRANCH_WORD or b == LAD:
                words = [p + 1]
            elif b == CALL:
                words = [] if p + 1 in bound else [p + 1]
            elif b in NEXTS:
                words = [p + 1, p + 3, p + 5, p + 7]
            for w in words:
                if w not in relocated:
                    self.fail('L1-10.4-3', f'code {p}', f'{r["name"]}: its word at {w} has no relocation')
        uses_trap = ORDINAL['TRAP_SET'] in self.called(insns)
        if uses_trap:
            for p, b, r, _ops in insns:
                if b in STEPPED_LINES:
                    self.fail('L1-7.1-2', f'code {p}', f'{r["name"]} in an object that sets TRAP')
                    break

    def called(self, insns):
        """The ordinals the code calls: by CALL record and by short call."""
        out = {o for _off, o in self.calls}
        for _p, b, _r, _ops in insns:
            if 0x10 <= b <= 0x3F and b - 0x10 < len(self.short):
                out.add(self.short[b - 0x10])
        return out

    # -- relocations --------------------------------------------------------------------
    def check_relocations(self, insns, decoded):
        words = {}                                   # address-word operand offset -> (instruction offset, record)
        for p, b, r, _ops in insns:
            if b not in ADDRESS_WORDS:               # (LINE's, ENTER's, NATIVE's words hold no image address)
                continue
            q = p + 1
            for _n, kind in r['operands']:
                if kind == 'word':
                    words[q] = (p, r)
                q += 2 if kind == 'word' else 1
        limit = self.var_offset + self.var_size
        for off, kind in self.relocs:
            if kind not in (0, 1) or off + 2 > self.image_length:
                self.fail('L1-10.4-1', f'relocation at {off}', f'kind {kind}, image_length {self.image_length}')
                continue
            if kind == 0 and decoded and off not in words:
                self.fail('L1-10.4-2', f'relocation at {off}', 'big-endian, but not on a word operand that can '
                                                               'hold an address')
            if kind == 1 and off < self.code_length:
                self.fail('L1-10.4-2', f'relocation at {off}', 'little-endian, but in the code')
            im = self.image
            value = im[off] << 8 | im[off + 1] if kind == 0 else im[off] | im[off + 1] << 8
            if value > limit:
                self.fail('L1-10.4-4', f'relocation at {off}', f'value {value}, past the variables\' end ({limit})')

    # -- natives ------------------------------------------------------------------------
    def bad_ordinal(self, o):
        return o >= len(NATIVES) or NATIVES[o]['status'] == 'retired'

    def check_natives(self, insns, decoded):
        starts = {p: b for p, b, _r, _o in insns}
        for off, o in self.calls:
            if decoded and starts.get(off - 1) != CALL:
                self.fail('L1-10.5-1', f'native call at {off}', 'not the operand of a CALL')
            if self.bad_ordinal(o):
                self.fail('L1-10.5-1', f'native call at {off}', f'ordinal {o}: {self.ordinal_text(o)}')
        for o in self.natives:
            if self.bad_ordinal(o):
                self.fail('L1-10.5-2', 'required natives', f'ordinal {o}: {self.ordinal_text(o)}')
        missing = sorted(o for o in self.called(insns) - set(self.natives) if not self.bad_ordinal(o))
        if missing:
            self.fail('L1-10.5-2', 'required natives',
                      'called but not required: ' + ', '.join(self.native_name(o) for o in missing))
        if len(self.short) > 48:
            self.fail('L1-10.5-3', 'short-call table', f'{len(self.short)} slots, at most 48')
        for k, o in enumerate(self.short):
            if self.bad_ordinal(o):
                self.fail('L1-10.5-3', f'short-call slot {k}', f'ordinal {o}: {self.ordinal_text(o)}')

    @staticmethod
    def native_name(o):
        return NATIVES[o]['name'] if o < len(NATIVES) else f'#{o}'

    @staticmethod
    def ordinal_text(o):
        return 'the contract has no such native' if o >= len(NATIVES) else f'{NATIVES[o]["name"]} is retired'

    # -- the data -------------------------------------------------------------------------
    def check_data(self):
        data_len = self.image_length - self.code_length
        if not 6 * len(self.floats) <= self.low_data <= data_len:
            self.fail('L1-10.6-1', 'header', f'{len(self.floats)} float cells, low_data {self.low_data}, '
                                             f'data {data_len} bytes')
        if self.pack_table != 0xFFFF:
            t = self.code_length + self.pack_table
            if t + 2 > self.image_length:
                self.fail('L1-10.6-2', 'header', f'pair table at {t}, past the image')
                return
            lo, hi = self.image[t], self.image[t + 1]
            if lo > hi or t + 2 + 2 * (hi - lo + 1) > self.image_length:
                self.fail('L1-10.6-2', f'pair table at {t}', f'bounds {lo}..{hi}')

    # -- marks ------------------------------------------------------------------------------
    def check_marks(self, insns, decoded):
        starts = {p: (b, r) for p, b, r, _o in insns}
        for off, length, kind, fmt in self.text_marks:
            where = f'text mark at {off}'
            if kind not in (0, 1, 2, 3, 4) or off + length > self.image_length or length == 0:
                self.fail('L1-10.7-1', where, f'kind {kind}, {length} bytes')
                continue
            if kind == 2:                            # one operand byte of a LIC medium
                if decoded and not (length == 1 and starts.get(off - 1, (None,))[0] in range(0xB0, 0xB8)):
                    self.fail('L1-10.7-1', where, 'TEXT_LIC, but not the operand byte of a LIC medium')
            elif off < self.code_length:
                self.fail('L1-10.7-1', where, f'kind {kind} is data, but the mark is in the code')
            elif kind in (0, 4) and self.image[off - 1] != length:   # (TEXT_PLAIN, TEXT_PRINTED)
                self.fail('L1-10.7-1', where, f'a string constant after a length byte of {self.image[off - 1]}, '
                                              f'not {length}')
            if fmt not in TEXT_FORMATS:
                self.fail('L1-10.7-2', where, f'format ${fmt:02X} is no registered encoding')
                continue
            self.check_text(off, length, kind, fmt, where)
        to_native = ORDINAL['COLOR_TO_NATIVE']
        screen_markers = {ORDINAL['SCREEN_TO_NATIVE'], ORDINAL['SCREEN_FROM_NATIVE']}
        bound = dict(self.calls)
        for off, kind, typ in self.value_marks:
            where = f'value mark at {off}'
            b, _r = starts.get(off, (None, None))
            if kind in (0, 1, 2):
                ok_insn, ok_type = b in LICS, (typ & 0xF0) == (0xA0 if kind == 2 else 0x90)
            elif kind == 3:
                ok_insn = (b == CALL and bound.get(off + 1) == to_native) or (
                    b is not None and 0x10 <= b <= 0x3F and b - 0x10 < len(self.short)
                    and self.short[b - 0x10] == to_native)
                ok_type = (typ & 0xF0) == 0xA0
            elif kind in (4, 5):
                # CHIP_WRITE / CHIP_READ: a call into the program's own code (a
                # chip library's procedure), never a native's; family B, a chip the
                # contract registers
                ok_insn = b == CALL and off + 1 not in bound
                ok_type = (typ & 0xF0) == 0xB0 and any(c['index'] == typ & 0x0F for c in C.CHIPS.values())
            elif kind == 6:
                # CHIP_LIBRARY: the first instruction of the chips' libraries,
                # which run to the code's end; one, after every chip call
                calls = [o for o, k, _t in self.value_marks if k in (4, 5, 9, 10)]
                ok_insn = b is not None and all(o < off for o in calls) and (
                    sum(k == 6 for _o, k, _t in self.value_marks) == 1)
                ok_type = (typ & 0xF0) == 0xB0 and any(c['index'] == typ & 0x0F for c in C.CHIPS.values())
            elif kind in (9, 10):
                # CHIP_START, CHIP_END: a call of a chip library's start, or its end where the program
                # ends, into the program's own code (never a native's), before the libraries; family
                # B, a chip the contract registers
                ok_insn = b == CALL and off + 1 not in bound
                ok_type = (typ & 0xF0) == 0xB0 and any(c['index'] == typ & 0x0F for c in C.CHIPS.values())
            elif kind == 7:
                # SCREEN_VALUE: a LIC, a constant screen code; family 5, a screen set
                ok_insn, ok_type = b in LICS, typ in SCREEN_FORMATS
            elif kind == 8:
                # SCREEN_CALL: a long CALL of SCREEN_TO_NATIVE or SCREEN_FROM_NATIVE
                ok_insn = b == CALL and bound.get(off + 1) in screen_markers
                ok_type = typ in SCREEN_FORMATS
            else:
                ok_insn = ok_type = False
            if decoded and not ok_insn or not ok_type:
                self.fail('L1-10.7-3', where, f'kind {kind}, type ${typ:02X}, on '
                                              f'{"no instruction" if b is None else f"${b:02X}"}')

    def check_text(self, off, length, kind, fmt, where):
        """LSR 2's rules for a mark's bytes (text_code.md, section 6), from the registry's tables."""
        if fmt == C.TEXT_SOURCE_FORMAT:
            name = self.charset
            if not name or encoding_table(name) is None:
                self.fail('TXT-6-3', where, f'in the declared source, but the source is {name!r}')
                return
        else:
            name = FORMAT_ENCODING[fmt]
        if encoding_table(name) is None:
            return                                   # (no table: the registry isn't here)
        pair = None
        if kind == 1 and self.pack_table != 0xFFFF:  # (a packed literal: its pair codes)
            t = self.code_length + self.pack_table
            pair = (self.image[t], self.image[t + 1])
        data, k = self.image[off:off + length], 0
        while k < len(data):
            singles, source, leads, pairs, switches = encoding_table(name)
            b = data[k]
            if pair and pair[0] <= b <= pair[1]:
                k += 1
                continue
            if b in leads:
                if k + 1 >= len(data):
                    self.fail('TXT-6-2', where, f'a character cut off at the mark\'s end: lead byte ${b:02X}')
                elif bytes(data[k:k + 2]) not in pairs:
                    self.fail('TXT-6-1', where, f'{bytes(data[k:k + 2]).hex().upper()} is no {name} character')
                k += 2
                continue
            if b in source:
                if not self.charset:
                    self.fail('TXT-6-1', where, f'${b:02X} means the declared source\'s byte, but there is none')
            elif b not in singles:
                self.fail('TXT-6-1', where, f'${b:02X} is not defined in {name}')
            name = switches.get(b, name)             # (a character-set switch: the bytes after it)
            k += 1

    # -- everything -------------------------------------------------------------------------
    def run(self):
        try:
            self.read()
        except Failure:
            return self.found
        self.check_header()
        insns, decoded = self.decode()
        self.check_code(insns)
        self.check_relocations(insns, decoded)
        self.check_natives(insns, decoded)
        self.check_data()
        self.check_marks(insns, decoded)
        self.insns = insns
        return self.found

    # -- linking (L1-6.4-1): from the contract's records alone ------------------------------
    def needs(self):
        """The natives the object needs: those it calls, and those its instructions run."""
        names = {self.native_name(o) for o in set(self.natives) | self.called(self.insns)}
        for _p, _b, r, _o in self.insns:
            names |= set(r['natives'])
        return names

    def link_problems(self, machine):
        """(what's missing, what's only a stub): a stub is provided, and stops the
        program with UNIMPLEMENTED COMMAND when it runs (6.4)."""
        recs = {n['name']: n for n in NATIVES}
        missing, stubs = [], []
        for name in sorted(self.needs()):
            n = recs.get(name)
            if n is None or n['status'] == 'retired':
                missing.append(f'{name} is retired')
            elif machine in n['stubbed']:
                stubs.append(name)
            elif machine not in n['machines']:
                missing.append(f'{machine} has no {name}')
        for p, _b, r, _o in self.insns:
            if machine in r['stubbed']:
                stubs.append(f'{r["name"]} (code {p})')
            elif machine not in r['machines']:
                missing.append(f'{machine} runs no {r["name"]} (code {p})')
        return missing, stubs


def check(data, name='object', link=()):
    """(failures, link verdicts): failures as (id, where, what); per machine,
    (what's missing, what's only a stub). It links where nothing is missing."""
    c = Checker(data, name)
    found = c.run()
    verdicts = {}
    if hasattr(c, 'insns'):
        for m in link:
            verdicts[m] = c.link_problems(m)
    return found, verdicts


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--link', default='')
    ap.add_argument('--evidence')
    a = ap.parse_args()
    machines = [m for m in a.link.split(',') if m]
    results, bad = [], 0
    for path in a.files:
        data = open(path, 'rb').read()
        found, verdicts = check(data, os.path.basename(path), machines)
        bad += bool(found)
        for ident, where, what in found:
            print(f'{path}: [{ident}] {where}: {what}')
        for m, (missing, stubs) in verdicts.items():
            if missing:
                print(f'{path}: no link for {m}: ' + '; '.join(missing))
            else:
                print(f'{path}: links for {m}' + (f' (stubbed there: {", ".join(stubs)})' if stubs else ''))
        if not found:
            print(f'{path}: valid')
        results.append({'object': path, 'sha256': hashlib.sha256(data).hexdigest(),
                        'failures': [{'id': i, 'where': w, 'what': t} for i, w, t in found],
                        'links': {m: {'links': not mi, 'missing': mi, 'stubbed': st}
                                  for m, (mi, st) in verdicts.items()}})
    if a.evidence:
        with open(a.evidence, 'w', encoding='utf-8') as f:
            json.dump({'l1check': VERSION, 'contract baseline': C.BASELINE, 'objects': results}, f, indent=1)
    print(f'{len(a.files)} objects, {bad} with failures')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
