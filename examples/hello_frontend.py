# SPDX-License-Identifier: Apache-2.0
"""A minimal L1 producer, written from this repository's documents alone: it writes an object that
prints HELLO and ends. The front-end independence test (tests/run_independence.py) validates it with
the producer kit (conformance/producer/l1check.py) and runs it on the reference interpreter.

    python examples/hello_frontend.py OUT.l1

Where each byte comes from:
- the instructions (docs/technical_specs/opcode_spec.md): LAD data `$50 + (n >> 8)`, n's low byte, the
  data's address n bytes past the code; CALL `$D0` and a word, the word bound to a native by a
  native-call record; HALT, the OPR `$80`;
- PRINT_STR, native 28 (docs/technical_specs/native_reference.md): `[text:buf*] -> []`, the 0-terminated
  text printed; RETURN (13) a new line;
- the container (docs/l1_file_spec.md, sections 3 and 4): the 28-byte header, then the blocks in their
  order, then the image; version 5, its text metadata block empty (no source charset, no marks, no
  size hints, unlinked);
- the book's chapter 10: the rules the object must keep, which l1check checks."""
import struct
import sys

PRINT_STR = 28


def hello_object(text=b'HELLO'):
    code = bytes([0x50, 0x00,            # LAD data 0: the text's address
                  0xD0, 0x00, 0x00,      # CALL, its word bound to PRINT_STR below
                  0x80])                 # HALT
    data = text + b'\r\0'
    image = code + data
    header = b'L1OB' + struct.pack('<BBHHHHHHBBBHHBH',
                                   5,                 # version
                                   0,                 # flags: no machine-specific statements
                                   len(image),        # image_length
                                   len(code),         # code_length
                                   len(image),        # var_offset: the variables after the image
                                   0,                 # var_size
                                   0,                 # relocations
                                   1,                 # native-call patches
                                   1,                 # required natives
                                   0,                 # features
                                   0,                 # short-call slots
                                   0,                 # low_data
                                   0xFFFF,            # pack_table: none
                                   0,                 # memtop: the machine's
                                   0)                 # float constants
    blocks = bytes([PRINT_STR])                       # 1: the required natives
    blocks += b''                                     # 2: no features
    blocks += b'\x00'                                 # 3: the machine-specific names: none
    blocks += b''                                     # 4: no relocations
    blocks += struct.pack('<HB', 3, PRINT_STR)        # 5: CALL's word, at image offset 3
    blocks += b''                                     # 6, 7: no short calls, no floats
    blocks += (b'\x00'                                # 8: the source charset: none
               + b'\x00'                              #    the case: upper
               + struct.pack('<H', 0)                 #    text marks: none
               + b'\x00' + struct.pack('<H', 0)       #    size hints: no float type, none
               + b'\x00')                             #    linked for: none
    return header + blocks + image


def main():
    with open(sys.argv[1], 'wb') as f:
        f.write(hello_object())


if __name__ == '__main__':
    main()
