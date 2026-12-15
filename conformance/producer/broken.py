# SPDX-License-Identifier: Apache-2.0
"""The object validator's own test objects (the design record):
a valid base object, written field by field from the object file's layout,
and a set of mutations of it, each breaking one rule of the book's chapter
10 and naming that rule's ID. l1check must find the base valid, and each
mutation broken by exactly its rule.

The base uses each structure a check looks at: a LINE and a stepped LINE,
a relocated LAD and BR, a native CALL and a short call, a LIC medium with a
text mark, a LIC with a value mark, a float slot operation, a relative
branch; in its data, a float constant, the float slot table, a string with
a text mark and a pair table. Like l1check, it imports only the contract.
"""
import copy
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'docs', 'technical_specs'))
import l1_contract as C  # noqa: E402

ORDINAL = {n['name']: i for i, n in enumerate(C.NATIVES)}

# The code (25 bytes), each instruction at its offset:
#    0  F4 00 0A   LINE 10
#    3  C0 00 21   LAD "HI"           (big-endian relocation at 4: image 33)
#    6  D0 00 00   CALL STR_PRINT     (native-call record at 7)
#    9  03         LINE +1            (entered only by falling in)
#   10  B0 41      LIC 'A'            (TEXT_LIC mark at 11)
#   12  10         CALL slot 0        (MEM_CLEAR)
#   13  A5         LIC 5              (COLOR_VALUE mark)
#   14  C1 00      FLD slot 0
#   16  41 03      BNZ rel to 21
#   18  00 00 15   BR 21              (big-endian relocation at 19)
#   21  F4 00 14   LINE 20            (the branches land on a LINE n)
#   24  80         HALT
# The data (15 bytes, image 25-39): a float cell (1.0, low data), the slot
# table's word (little-endian relocation at 31: image 25), the string "HI"
# (its length byte at 33, a TEXT_PLAIN mark on 34-35), a pair table at data
# offset 11 (image 36: lo $80, hi $80, its halves 'A', 'B').
CODE = bytes.fromhex('F4000A' 'C00021' 'D00000' '03' 'B041' '10' 'A5' 'C100' '4103' '000015' 'F40014' '80')
DATA = bytes([0x81, 0x00, 0x00, 0x00, 0x00, 0x00]) + bytes([25, 0]) + bytes([2]) + b'HI' + bytes([0x80, 0x80]) + b'AB'


def base():
    """The base object's fields."""
    return dict(
        magic=b'L1OB', version=6, flags=0,
        image=bytearray(CODE + DATA), code_length=len(CODE), var_offset=len(CODE) + len(DATA), var_size=4,
        natives=sorted([ORDINAL['STR_PRINT'], ORDINAL['MEM_CLEAR']]),
        features=['FACC', 'SHORT_CALLS', 'SYS_LINES'], names='',
        relocs=[(4, 0), (19, 0), (31, 1)], calls=[(7, ORDINAL['STR_PRINT'])], short=[ORDINAL['MEM_CLEAR']],
        low_data=6, pack_table=11, memtop=0, floats=[1.0],
        charset='petscii', case=0, text_marks=[(11, 1, 2, 0x51), (34, 2, 0, 0x51)],
        float_format=0, hints=[], linked_for='', value_marks=[(13, 2, 0xA0)], home='',
        trailing=b'',
    )


def serialize(f):
    """The fields as an .l1 file (docs/l1_file_spec.md sections 3 and 4)."""
    out = bytearray(f['magic'])
    out += struct.pack('<BBHHHHHHBBBHHBH', f['version'], f['flags'], len(f['image']), f['code_length'],
                       f['var_offset'], f['var_size'], len(f['relocs']), len(f['calls']), len(f['natives']),
                       len(f['features']), len(f['short']), f['low_data'], f['pack_table'], f['memtop'],
                       len(f['floats']))
    out += bytes(f['natives'])
    for name in f['features']:
        out += bytes([len(name)]) + name.encode('latin-1')
    out += bytes([len(f['names'])]) + f['names'].encode('latin-1')
    for off, kind in f['relocs']:
        out += struct.pack('<HB', off, kind)
    for off, o in f['calls']:
        out += struct.pack('<HB', off, o)
    out += bytes(f['short'])
    for v in f['floats']:
        out += struct.pack('<d', v)
    if f['version'] >= 5:
        out += bytes([len(f['charset'])]) + f['charset'].encode('latin-1') + bytes([f['case']])
        out += struct.pack('<H', len(f['text_marks']))
        for m in f['text_marks']:
            out += struct.pack('<HHBB', *m)
        out += bytes([f['float_format']]) + struct.pack('<H', len(f['hints']))
        for h in f['hints']:
            out += struct.pack('<HB', *h)
        out += bytes([len(f['linked_for'])]) + f['linked_for'].encode('latin-1')
    if f['version'] >= 6:
        out += struct.pack('<H', len(f['value_marks']))
        for m in f['value_marks']:
            out += struct.pack('<HBB', *m)
    if f['version'] >= 7:
        out += bytes([len(f['home'])]) + f['home'].encode('latin-1')
    return bytes(out + f['image'] + f['trailing'])


def poke(f, at, *values):
    f['image'][at:at + len(values)] = bytes(values)


def _set(**kw):
    def m(f):
        f.update(kw)
    return m


def _no_text_lic(f):
    poke(f, 10, 0x5F, 0xFF)              # LAD data $FFF in place of LIC 'A'
    f['text_marks'] = [m for m in f['text_marks'] if m[2] != 2]


# (name, the rule it breaks, how) -- a `cut` entry removes bytes from the file's end instead
MUTATIONS = [
    ('bad magic', 'L1-10.2-1', _set(magic=b'L1OC')),
    ('version 8', 'L1-10.2-1', _set(version=8)),
    ('a byte after the image', 'L1-10.2-2', _set(trailing=b'\0')),
    ('the image cut short', 'L1-10.2-2', 'cut'),
    ('variables inside the image', 'L1-10.2-3', _set(var_offset=36)),
    ('flags bit 0 with no names', 'L1-10.2-4', _set(flags=1)),
    ('an unknown feature', 'L1-10.2-5', lambda f: f['features'].append('NO_SUCH_PART')),
    ('an unknown charset', 'L1-10.2-6', _set(charset='ebcdic')),
    ('a size hint past the variables', 'L1-10.2-6', _set(hints=[(10, 0x01)])),
    ('linked for a machine', 'L1-10.2-7', _set(linked_for='c64')),
    ('an unknown home', 'L1-10.2-8', _set(version=7, home='amiga500')),
    ('an instruction past the code', 'L1-10.3-1', lambda f: poke(f, 24, 0xC0)),
    ('an undefined byte', 'L1-10.3-2', lambda f: poke(f, 24, 0x86)),
    ('a branch into an operand', 'L1-10.3-3', lambda f: poke(f, 19, 0x00, 0x16)),
    ('a LAD data past the variables', 'L1-10.3-4', _no_text_lic),
    ('a float slot past the image', 'L1-10.3-5', lambda f: poke(f, 15, 200)),
    ('a short call past the table', 'L1-6.2-2', lambda f: poke(f, 12, 0x11)),
    ('a branch to a stepped LINE', 'L1-7.1-1', lambda f: poke(f, 19, 0x00, 0x09)),
    ('a stepped LINE with TRAP', 'L1-7.1-2',
     lambda f: f.update(short=[ORDINAL['TRAP_SET']], natives=sorted([ORDINAL['STR_PRINT'], ORDINAL['TRAP_SET']]))),
    ('a relocation of kind 2', 'L1-10.4-1', _set(relocs=[(4, 0), (19, 0), (31, 2)])),
    ("a relocation on LINE's number", 'L1-10.4-2', _set(relocs=[(1, 0), (4, 0), (19, 0), (31, 1)])),
    ("a BR's word not relocated", 'L1-10.4-3', _set(relocs=[(4, 0), (31, 1)])),
    ('a relocated word past the variables', 'L1-10.4-4', lambda f: poke(f, 4, 0x00, 0xC8)),
    ('a native call with no such native', 'L1-10.5-1', _set(calls=[(7, 250)])),
    ('a called native not required', 'L1-10.5-2', _set(natives=[ORDINAL['MEM_CLEAR']])),
    ('a retired native required', 'L1-10.5-2',
     lambda f: f.update(natives=sorted(f['natives'] + [ORDINAL['REL_GET']]))),
    ('49 short calls', 'L1-10.5-3', lambda f: f.update(short=[ORDINAL['MEM_CLEAR']] * 49)),
    ('float cells past low data', 'L1-10.6-1', _set(low_data=4)),
    ('a pair table with lo > hi', 'L1-10.6-2', lambda f: poke(f, 36, 0x81, 0x80)),
    ('a text mark of kind 7', 'L1-10.7-1', _set(text_marks=[(11, 1, 2, 0x51), (34, 2, 7, 0x51)])),
    ('a text mark past the image', 'L1-10.7-1', _set(text_marks=[(11, 1, 2, 0x51), (34, 9, 3, 0x51)])),
    ('a text mark in no encoding', 'L1-10.7-2', _set(text_marks=[(11, 1, 2, 0x51), (34, 2, 0, 0x5E)])),
    ('a byte ASCII lacks, marked ASCII', 'TXT-6-1',
     lambda f: (poke(f, 35, 0x81), f.update(text_marks=[(11, 1, 2, 0x51), (34, 2, 0, 0x54)]))),
    ('a two-byte character cut off', 'TXT-6-2',
     lambda f: (poke(f, 35, 0x81), f.update(charset='cp932', text_marks=[(11, 1, 2, 0x51), (34, 2, 0, 0x5F)]))),
    ('the declared source, with none declared', 'TXT-6-3',
     _set(charset='', text_marks=[(11, 1, 2, 0x51), (34, 2, 0, 0x5F)])),
    ('a value mark on a short call', 'L1-10.7-3', _set(value_marks=[(12, 2, 0xA0)])),
    ('a color mark typed as an error', 'L1-10.7-3', _set(value_marks=[(13, 2, 0x90)])),
    ('a screen code typed as text, not a screen set', 'L1-10.7-3', _set(value_marks=[(13, 7, 0x51)])),
    ('a screen marker mark on another native', 'L1-10.7-3', _set(value_marks=[(6, 8, 0x55)])),
]


def objects():
    """[(name, rule, bytes)]: the base first (rule None), then each mutation."""
    out = [('base', None, serialize(base()))]
    for name, rule, how in MUTATIONS:
        f = copy.deepcopy(base())
        if how == 'cut':
            out.append((name, rule, serialize(f)[:-3]))
            continue
        how(f)
        out.append((name, rule, serialize(f)))
    return out
